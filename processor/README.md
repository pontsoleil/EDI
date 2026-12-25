# Schematron Processor 0.1.0

[EDI (English)](../README.md) · [EDI（日本語）](../ja/README.md) · [MIT License](../LICENSE.md) · [Third-party notices](../THIRD_PARTY_NOTICES.md) · [Processor（日本語）](ja/README.md)



This project explores electronic data interchange through local validation of UBL invoices. The unofficial Schematron Processor 0.1.0 compares JP PINT releases and tests experimental tax rules.

These fictitious invoices are for local experiments only. Never use them in real transactions, send them over the Peppol network or upload them to external validation services. Identifiers have not been checked against live registers. Reproducing a blog experiment does not establish tax obligations. These operating precautions do not amend the MIT licence.

The project MIT licence covers original contributions by SAMBUICHI PROFESSIONAL ENGINEERS OFFICE to the processor, dependency list, two experimental rules, 67 new test XML files and documentation. SchXslt 1.10.1 retains its separate MIT licence (David Maus). External downloads, third-party files and private validation material are outside the project grant.

## Reproduce the tests

Run PowerShell from `processor/` with CPython 3.13.17 AMD64 on Windows 11. The tested environment uses saxonche 13.1.1, lxml 6.1.1 and bundled SchXslt 1.10.1. Skip installation if already configured. Save the archives outside the project under `$HOME/edi-input` as shown. These URLs served the versions below on 25 December 2026 and may change. Stop if hashes differ.

- [OpenPeppol JP PINT 1.1.3](https://docs.peppol.eu/poac/jp/pint-jp/resources.zip)
- [OpenPeppol JP PINT 1.2.0](https://docs.peppol.eu/poac/jp/upcoming/pint-jp/resources.zip)
- [OASIS UBL 2.1](https://docs.oasis-open.org/ubl/os-UBL-2.1/UBL-2.1.zip)

~~~powershell
$Py = (Get-Command python).Source
& $Py -m pip install -r ./requirements.txt
$Data = Join-Path $HOME 'edi-input'
$JP113 = Join-Path $Data '113/resources.zip'
$JP120 = Join-Path $Data '120/resources.zip'
$UBL = Join-Path $Data 'UBL-2.1.zip'
Get-FileHash -Algorithm SHA256 -LiteralPath $JP113,$JP120,$UBL
~~~



| Version | File | SHA-256 |
|---|---|---|
| 1.1.3 | resources.zip | `2d0bb36c14106649f8c14c3e2377c0bd027fb434bd908afeb06900ee620aa570` |
| 1.2.0 | resources.zip | `d1524ad528701ef5aa1ebc2ff462f65f094bc58d23d1d56371671e5432bb5a2a` |
| 2.1 | UBL-2.1.zip | `60b80d76394a8a2add90723ecb8e0e2e9d826775de9749df37a72d60703f86ed` |
| 2.1 | xsd/maindoc/UBL-Invoice-2.1.xsd | `40fae8cb436f3a9506d7acce65ba162caef3b0bed4d5cbc0992b2153ded4edf4` |
| 1.1.3 | `trn-invoice/schematron/PINT-UBL-validation-preprocessed.sch` | `4e66ec0e7659e82ca98f3b57f653583fba4697c99e9b79d29ce7c46aa81ed010` |
| 1.1.3 | `trn-invoice/schematron/PINT-UBL-validation-preprocessed.xslt` | `1b239af213b29f1127099bc0af7335689cfe45c6e6b11144f1316c52a0fed381` |
| 1.1.3 | `trn-invoice/schematron/PINT-jurisdiction-aligned-rules.sch` | `222df76439f04fcfdc531889b281d01cc6f924a017a8394cedef24da8fffd9c0` |
| 1.1.3 | `trn-invoice/schematron/PINT-jurisdiction-aligned-rules.xslt` | `1f10e9d7b81db047f9158005c008c4cad025ea08cea903caf025bdf6084ead7d` |
| 1.2.0 | `trn-invoice/schematron/PINT-UBL-validation-preprocessed.sch` | `486e625b20ba0a89e9d6c6f093aebba846047218c50477b1ec5dca4dc6757989` |
| 1.2.0 | `trn-invoice/schematron/PINT-UBL-validation-preprocessed.xslt` | `cfcfd08ab024d2caf3d8cdad4f8927a96aa1cf873cf238ddd83c41ff52c625ce` |
| 1.2.0 | `trn-invoice/schematron/PINT-jurisdiction-aligned-rules.sch` | `65187e338653b31e6bc41d3178e0174f68ed79d2bf5756fd797542bea66d04f4` |
| 1.2.0 | `trn-invoice/schematron/PINT-jurisdiction-aligned-rules.xslt` | `e99cc68f55ab84a9ece2669c96600d4fd1c631fdd6601bbcfcbb41312984be36` |


Extract to fresh directories. Keep the UBL tree intact and compare the invoice schema and eight rule files above. Use the original JP archives for validation.

~~~powershell
Expand-Archive -LiteralPath $UBL -DestinationPath (Join-Path $Data 'ubl')
$Xsd = (Get-ChildItem (Join-Path $Data 'ubl') -Recurse -Filter UBL-Invoice-2.1.xsd).FullName
Get-FileHash -LiteralPath $Xsd -Algorithm SHA256
foreach ($v in '113','120') {
  $dest = Join-Path $Data "$v/check"
  Expand-Archive -LiteralPath (Join-Path $Data "$v/resources.zip") -DestinationPath $dest
  Get-ChildItem $dest -Recurse -File | Where-Object { $_.Extension -in '.sch','.xslt' } | Get-FileHash -Algorithm SHA256 | Format-List
}
~~~


Keep output local. Compare the supplied XSLT with stylesheets compiled from Schematron. The --bind-xsd option adds a missing prefix binding on a working copy when necessary.

~~~powershell
$Evidence = Join-Path $HOME ('edi-results-' + (Get-Date -Format yyyyMMdd-HHmmss))
$Rate = './examples/rules/JP_PINT_Rate_Example.sch'
$Subtotal = './examples/rules/JP_PINT_Subtotal_Example.sch'

& $Py -B ./schproc.py validate ./tests/xml ./tests/common --pint $JP113 --bind-xsd --xsd $Xsd -o (Join-Path $Evidence 'jp113')
$Exit113 = $LASTEXITCODE
& $Py -B ./schproc.py validate ./tests/xml ./tests/common --pint $JP120 --bind-xsd --xsd $Xsd -o (Join-Path $Evidence 'jp120')
$Exit120 = $LASTEXITCODE
& $Py -B ./schproc.py validate ./tests/xml ./tests/common -r $Rate -r $Subtotal -o (Join-Path $Evidence 'trial')
$ExitTrial = $LASTEXITCODE
& $Py -B ./schproc.py validate ./tests/blog/F00-AA.xml --pint $JP120 --bind-xsd --xsd $Xsd -o (Join-Path $Evidence 'food')
$ExitFood = $LASTEXITCODE
& $Py -B ./schproc.py validate ./tests/blog/dates -r $Rate -o (Join-Path $Evidence 'dates')
$ExitDates = $LASTEXITCODE
$X1 = Join-Path $Evidence 'trial/R01-JP_PINT_Rate_Example.xslt'
$X2 = Join-Path $Evidence 'trial/R02-JP_PINT_Subtotal_Example.xslt'
& $Py -B ./schproc.py validate ./tests/xml ./tests/common -r $X1 -r $X2 -o (Join-Path $Evidence 'direct')
$ExitDirect = $LASTEXITCODE
~~~


## Reading the results

Inspect results.json, summary.csv and SVRL in each output directory. The 34 + 27 base cases include deliberate violations. Both JP runs return 1 for validation errors. Check that all 61 invoices passed UBL validation and all 244 evaluations completed per release. Each release has 122 matched route pairs. The table counts invoices with errors on one route.

| JP PINT | PINT | JP |
|---|---:|---:|
| 1.1.3 | 0 | 39 |
| 1.2.0 | 2 | 17 |

The experimental rules and direct XSLT each yield 90 PASS and 32 WARN (43 warnings). Six further cases are separate. F00-AA changes three food classifications from AAA to AA at 1% and passes UBL and both 1.2.0 rule groups. The rate rule gives EX-JP-TERM once each for D1 and D4, no warnings for D2 or D3 and EX-JP-DATE three times for D5.
