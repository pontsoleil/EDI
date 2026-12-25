# Schematron Processor 0.1.0

[EDI (English)](../../README.md) · [EDI（日本語）](../../ja/README.md) · [MIT License](../../LICENSE.md) · [Third-party notices](../../THIRD_PARTY_NOTICES.md) · [Processor (English)](../README.md)



電子データ交換の検証例として、UBL請求書をローカルで検証します。非公式のSchematron Processor 0.1.0でJP PINTの版別比較と税に関する試作規則の実験ができます。

架空の請求書はローカル実験専用です。実取引での使用、Peppolネットワークへの送信、外部検証サービスへの投入は禁止します。識別値の実在照会はしていません。記事の再現結果は税務判断の根拠にはなりません。この運用上の注意はMITの許諾条件を変更しません。

事務所が許諾可能なProcessor・依存定義の自作部分、独自作成の試作規則2件、新規テストXML67件、説明書にMITを適用します。SchXslt 1.10.1はDavid Maus氏の別のMIT表示を維持します。外部取得物、第三者資料、非公開の検証資料は事務所の許諾対象外です。英語の許諾原文と第三者表示は上記リンクを参照してください。

## 再現手順

Windows 11のCPython 3.13.17 AMD64で、`processor/` 直下からPowerShellを実行します。確認環境はsaxonche 13.1.1、lxml 6.1.1、同梱のSchXslt 1.10.1です。導入済みならインストールは省略します。プロジェクト外の `$HOME/edi-input` に下記の構成で別々に保存してください。URLは2026年12月25日の取得先で、配布内容が変わることがあります。ハッシュ不一致なら中止します。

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


新規ディレクトリに解凍し、UBLの階層を維持して入口XSDと規則8件を照合します。検証にはJPの元ZIPを使います。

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


出力はローカル保管とします。配布XSLTとSchematronから変換したXSLTを比較します。--bind-xsd は必要時に作業コピーへ不足した接頭辞の宣言を追加します。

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


## 結果の読み方

各出力先のresults.json、summary.csv、SVRLを確認します。基本34＋27件には意図的な違反があり、JP両版は検証エラーで終了1となります。各版でUBL適合61件と評価244件の完走を確認してください。経路間は各122組一致します。表は片経路でエラーのある文書数です。

| JP PINT | PINT | JP |
|---|---:|---:|
| 1.1.3 | 0 | 39 |
| 1.2.0 | 2 | 17 |

試作規則とXSLT直接実行は各90 PASS・32 WARN（警告43件）。追加6件は別集計です。食品分類3か所を1%のままAAAからAAにしたF00-AAはUBL及び1.2.0両規則群に適合します。試作税率規則はD1・D4でEX-JP-TERM各1件、D2・D3は警告なし、D5はEX-JP-DATE 3件です。
