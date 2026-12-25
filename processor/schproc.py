"""Local Schematron CLI. Only run trusted schemas and stylesheets."""
import argparse
import csv
import hashlib
import json
import sys
import zipfile
from pathlib import Path
from collections import Counter
from lxml import etree as ET
from saxonche import PySaxonProcessor

HOME = Path(__file__).resolve().parent
PIPELINE = HOME / 'vendor/schxslt-1.10.1/2.0/pipeline-for-svrl.xsl'
SCH = '{http://purl.oclc.org/dsdl/schematron}'
SV = '{http://purl.oclc.org/dsdl/svrl}'
PINT = {'PINT': 'PINT-UBL-validation-preprocessed',
        'JP': 'PINT-jurisdiction-aligned-rules'}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse(path):
    parser = ET.XMLParser(load_dtd=False, resolve_entities=False, no_network=True)
    doc = ET.parse(str(path), parser)
    if doc.docinfo.doctype:
        raise ValueError(f'DOCTYPE is not supported: {path.name}')
    return doc


def compile_rule(proc, source, target, phase, bind_xsd=False):
    root = parse(source).getroot()
    if root.tag != SCH + 'schema' or root.get('queryBinding', '').lower() not in ('xslt2', 'xslt3'):
        raise ValueError('Expected ISO Schematron queryBinding="xslt2" or "xslt3"')
    needs_xsd = any('xsd:' in value and 'urn:oasis:' not in value
                    for n in root.iter() for value in n.attrib.values())
    if bind_xsd and needs_xsd and not root.xpath('./sch:ns[@prefix="xsd"]', namespaces={'sch':SCH[1:-1]}):
        ET.SubElement(root, SCH+'ns', prefix='xsd', uri='http://www.w3.org/2001/XMLSchema')
        # Preserve the original base URI when copying the source for compilation.
        if not root.get('{http://www.w3.org/XML/1998/namespace}base'):
            root.set('{http://www.w3.org/XML/1998/namespace}base', source.as_uri())
        source = target.with_suffix('.bound.sch')
        root.getroottree().write(str(source), encoding='UTF-8', xml_declaration=True)
    compiler = proc.new_xslt30_processor().compile_stylesheet(stylesheet_file=str(PIPELINE))
    compiler.set_parameter('phase', proc.make_string_value(phase))
    compiler.set_parameter('schxslt.compile.metadata', proc.make_boolean_value(False))
    compiler.transform_to_file(source_file=str(source), output_file=str(target))
    return source


def read_svrl(path):
    root = parse(path).getroot()
    if root.tag != SV + 'schematron-output':
        raise ValueError('Output is not SVRL')
    hits = []
    for node in root.iter(SV+'failed-assert', SV+'successful-report'):
        kind = ET.QName(node).localname
        level = (node.get('flag') or node.get('role') or '').strip().lower()
        if level in ('warning', 'warn'):
            severity = 'warning'
        elif level in ('info', 'information', 'notice'):
            severity = 'info'
        elif level in ('fatal', 'error') or kind == 'failed-assert':
            severity = 'error'
        else:
            severity = 'info'
        msg = ' '.join(''.join(n.itertext()) for n in node if n.tag in
                       (SV+'text', SV+'diagnostic-reference', SV+'property-reference'))
        hits.append(dict(kind=kind, id=node.get('id',''), severity=severity,
                         flag=node.get('flag',''), role=node.get('role',''),
                         location=node.get('location',''), test=node.get('test',''),
                         message=' '.join(msg.split())))
    return len(list(root.iter(SV+'fired-rule'))), hits


def csv_file(path, rows, fields):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)


def rule_sources(args, out):
    if args.pint:
        folder = out / 'source'
        folder.mkdir()
        with zipfile.ZipFile(args.pint) as z:
            for label, stem in PINT.items():
                for ext in ('sch','xslt'):
                    name = stem + '.' + ext
                    path = folder / name
                    path.write_bytes(z.read('trn-invoice/schematron/' + name))
                    yield label + '-' + ext, path
    for i, path in enumerate(args.rules, 1):
        yield f'R{i:02d}-' + path.stem, path.resolve()


def run(args, proc):
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    xslt = proc.new_xslt30_processor()
    if args.command == 'compile':
        target = out / (args.schema.stem + '.xslt')
        compile_rule(proc, args.schema.resolve(), target, args.phase, args.bind_xsd)
        xslt.compile_stylesheet(stylesheet_file=str(target))
        print(target)
        return 0
    files = []
    for p in args.inputs:
        if p.is_dir():
            files.extend(sorted(x.resolve() for x in p.iterdir() if x.is_file() and x.suffix.lower()=='.xml'))
        else:
            files.append(p.resolve())
    if not files or not (args.rules or args.pint):
        raise ValueError('Provide XML documents and --rules or --pint')
    xsd = ET.XMLSchema(parse(args.xsd.resolve())) if args.xsd else None
    meta = dict(engine=proc.version, compiler='SchXslt 1.10.1', phase=args.phase, bind_xsd=args.bind_xsd,
                rules={}, documents={}, pint_zip_sha256=digest(args.pint) if args.pint else None,
                xsd_sha256=digest(args.xsd) if args.xsd else None)
    engines = {}
    for label, source in rule_sources(args, out):
        target = effective = source
        if source.suffix.lower()=='.sch':
            target = out / (label + '.xslt')
            effective = compile_rule(proc, source, target, args.phase, args.bind_xsd)
        elif source.suffix.lower() not in ('.xsl','.xslt'):
            raise ValueError(f'Unsupported rule file: {source}')
        elif args.phase != '#DEFAULT':
            raise ValueError('A phase can only be selected for .sch rules')
        engines[label] = xslt.compile_stylesheet(stylesheet_file=str(target))
        meta['rules'][label] = dict(file=source.name, sha256=digest(source),
                                    xsd_binding_added=effective != source,
                                    effective_sha256=digest(effective), xslt_sha256=digest(target))
    results, findings, comparisons = [], [], []
    rc = 0
    for i, path in enumerate(files, 1):
        key = f'{i:04d}-{path.stem}'
        dest = out / key
        dest.mkdir()
        base = dict(document=key, file=path.name)
        try:
            meta['documents'][key] = digest(path)
            doc = parse(path)
            if xsd is not None:
                xsd.assertValid(doc)
            if args.pint and doc.getroot().tag != '{urn:oasis:names:specification:ubl:schema:xsd:Invoice-2}Invoice':
                raise ValueError('--pint expects UBL Invoice-2')
        except Exception as exc:
            results.append(dict(**base, rule='INPUT', status='INPUT_ERROR', detail=str(exc)))
            rc = 2
            continue
        signatures = {}
        for label, engine in engines.items():
            svrl = dest / (label + '.svrl.xml')
            row = dict(**base, rule=label)
            try:
                engine.transform_to_file(source_file=str(path), output_file=str(svrl))
                fired, hits = read_svrl(svrl)
                counts = Counter(h['severity'] for h in hits)
                for hit in hits:
                    findings.append(dict(**row, **hit))
                status = ('FAIL' if counts['error'] else 'WARN' if counts['warning']
                          else 'INFO' if hits else 'NO_RULE_FIRED' if not fired else 'PASS')
                row.update(status=status, fired=fired, errors=counts['error'], warnings=counts['warning'],
                           info=counts['info'], svrl=svrl.relative_to(out).as_posix())
                if status=='NO_RULE_FIRED':
                    rc = 2
                else:
                    signatures[label] = Counter((h['kind'],h['id'],h['flag'],h['role']) for h in hits)
                if status=='FAIL' or (args.strict and status=='WARN'):
                    rc = max(rc, 1)
            except Exception as exc:
                row.update(status='PROCESSING_ERROR', detail=str(exc))
                rc = 2
            results.append(row)
        if args.pint:
            for label in PINT:
                a, b = (signatures.get(label+'-'+ext) for ext in ('sch','xslt'))
                state = 'INCOMPLETE' if None in (a,b) else 'MATCH' if a==b else 'DIFFER'
                comparisons.append(dict(**base, rule=label, comparison=state))
                if state!='MATCH':
                    rc=2
    csv_file(out/'summary.csv', results, 'document file rule status fired errors warnings info svrl detail'.split())
    csv_file(out/'findings.csv', findings, 'document file rule kind id severity flag role location test message'.split())
    if args.pint:
        csv_file(out/'comparison.csv', comparisons, 'document file rule comparison'.split())
    report = dict(metadata=meta, results=results, findings=findings, comparisons=comparisons, exit_code=rc)
    (out/'results.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(out, dict(Counter(r['status'] for r in results)), 'exit', rc)
    return rc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest='command', required=True)
    comp = cmds.add_parser('compile', help='Compile a .sch to XSLT')
    comp.add_argument('schema', type=Path)
    check = cmds.add_parser('validate', help='Run Schematron or SVRL-producing XSLT')
    check.add_argument('inputs', nargs='+', type=Path, help='XML files or directories')
    check.add_argument('-r','--rules', action='append', default=[], type=Path, help='Repeat for each .sch/.xslt')
    check.add_argument('--pint', type=Path, help='JP PINT resources.zip, compare SCH and XSLT')
    check.add_argument('--xsd', type=Path, help='Optional local XSD 1.0, stops invalid inputs')
    check.add_argument('--strict', action='store_true', help='Warnings also set failure exit code')
    for sub in (comp,check):
        sub.add_argument('-o','--out', required=True, type=Path, help='New output folder')
        sub.add_argument('--bind-xsd', action='store_true', help='Add missing xsd namespace on a copy')
        sub.add_argument('--phase', default='#DEFAULT')
    args = parser.parse_args()
    try:
        with PySaxonProcessor(license=False) as proc:
            proc.set_configuration_property('http://saxon.sf.net/feature/allowedProtocols','file')
            return run(args, proc)
    except Exception as exc:
        print('PROCESSING_ERROR:', exc, file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
