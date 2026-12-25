# Third-party notices

## SchXslt 1.10.1

Copyright (c) 2018-2021 David Maus

The [SchXslt distribution](processor/vendor/schxslt-1.10.1/README.md) includes its own [MIT licence and disclaimer](processor/vendor/schxslt-1.10.1/LICENSE). All 20 files retain their original notices. The [SVRL pipeline](processor/vendor/schxslt-1.10.1/2.0/pipeline-for-svrl.xsl) uses the neighbouring stylesheets.

[Original XSLT archive](https://repo.maven.apache.org/maven2/name/dmaus/schxslt/schxslt/1.10.1/schxslt-1.10.1-xslt-only.zip) · SHA-256 `b5d5956e78750a2fcd954bee1719c7a3c7ecda18f3e9bdd55d024744f27af762`

## Design acknowledgement

Philip Helger’s [ph-schematron](https://github.com/phax/ph-schematron) (Apache License 2.0), in particular SchematronResourceSchXslt_XSLT2 and SchematronResourceXSLT, informed the separation of rule compilation from stylesheet execution and the reuse of compiled stylesheets. No Java port or comparison with that implementation was performed. It is not bundled.

## Separate downloads

Users obtain saxonche 13.1.1 and lxml 6.1.1 via [requirements.txt](processor/requirements.txt) under their respective terms. Obtain OpenPeppol JP PINT resources and OASIS UBL schemas from the [sources and checksums](processor/README.md). No wheels, DLLs, official rules, samples, code lists or derived validation reports are included in the distribution.

The [project MIT licence](LICENSE.md) covers the office’s original contributions to schproc.py, the dependency list, the two experimental Schematron rules, 67 independently constructed test invoices and project documentation. It grants no rights over third-party material, external dependencies, private evidence or earlier inputs of uncertain origin.
