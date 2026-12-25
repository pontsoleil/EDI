<sch:schema xmlns:sch="http://purl.oclc.org/dsdl/schematron"
            xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
            xmlns:xs="http://www.w3.org/2001/XMLSchema"
            xmlns:f="urn:example:jp:subtotal"
            xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"
            xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
            queryBinding="xslt2">
  <sch:ns prefix="ubl" uri="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"/>
  <sch:ns prefix="cac" uri="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"/>
  <sch:ns prefix="cbc" uri="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"/>
  <sch:ns prefix="xs" uri="http://www.w3.org/2001/XMLSchema"/>
  <sch:ns prefix="f" uri="urn:example:jp:subtotal"/>

  <xsl:function name="f:tax" as="element()*">
    <xsl:param name="n" as="element()"/>
    <xsl:sequence select="($n/cac:Item/cac:ClassifiedTaxCategory | $n/cac:TaxCategory)
      [upper-case(normalize-space(cac:TaxScheme/cbc:ID)) = 'VAT']"/>
  </xsl:function>
  <xsl:function name="f:code" as="xs:string">
    <xsl:param name="n" as="element()"/>
    <xsl:sequence select="normalize-space(f:tax($n)[1]/cbc:ID)"/>
  </xsl:function>
  <xsl:function name="f:key" as="xs:string">
    <xsl:param name="n" as="element()"/>
    <xsl:variable name="c" select="f:code($n)"/>
    <xsl:variable name="r" select="f:tax($n)/cbc:Percent"/>
    <xsl:sequence select="
      if (count(f:tax($n)) ne 1 or $c = '') then ''
      else if ($c = 'O') then (if (empty($r)) then 'O/-' else '')
      else if ($r castable as xs:decimal)
           then concat($c, '/', xs:decimal($r)) else ''"/>
  </xsl:function>

  <sch:pattern id="jp-subtotal">
    <sch:let name="doc" value="/ubl:Invoice"/>
    <sch:let name="ccy" value="$doc/cbc:DocumentCurrencyCode"/>
    <sch:let name="src" value="$doc/cac:InvoiceLine | $doc/cac:AllowanceCharge"/>
    <sch:let name="sub" value="$doc/cac:TaxTotal[cbc:TaxAmount/@currencyID = $ccy]/cac:TaxSubtotal"/>
    <sch:let name="bad" value="($src | $sub)[f:key(.) = '']"/>
    <sch:rule context="ubl:Invoice/cac:InvoiceLine | ubl:Invoice/cac:AllowanceCharge">
      <sch:let name="k" value="f:key(.)"/>
      <sch:let name="c" value="f:code(.)"/>
      <sch:let name="first" value=". is ($src[f:key(.) = $k])[1]"/>
      <sch:report id="EX-INPUT" flag="warning" test="$k = ''">
        集計キーを特定できません。税区分・税率を確認してください。
        税区分 <sch:value-of select="$c"/>
      </sch:report>
      <sch:report id="EX-MISSING" flag="warning"
        test="$first and $k != '' and empty($sub[f:key(.) = $k])
          and empty($sub[f:key(.) = '' and f:code(.) = ($c,'')])">
        必要な税小計がありません。<sch:value-of select="$k"/>
      </sch:report>
    </sch:rule>

    <sch:rule context="ubl:Invoice/cac:TaxTotal/cac:TaxSubtotal">
      <sch:let name="k" value="f:key(.)"/>
      <sch:let name="c" value="f:code(.)"/>
      <sch:let name="same" value="$sub[f:key(.) = $k]"/>
      <sch:let name="group" value="$src[f:key(.) = $k]"/>
      <sch:let name="first" value="$k != '' and (. is $same[1])"/>
      <sch:let name="ready" value="$first and empty($bad[f:code(.) = ($c,'') or count(f:tax(.)) gt 1])"/>
      <sch:let name="lines" value="$group[self::cac:InvoiceLine]"/>
      <sch:let name="adj" value="$group[self::cac:AllowanceCharge]"/>
      <sch:let name="charges" value="$adj[cbc:ChargeIndicator = true()]"/>
      <sch:let name="discounts" value="$adj[cbc:ChargeIndicator = false()]"/>
      <sch:let name="amounts" value="($lines/cbc:LineExtensionAmount,
        $adj/cbc:Amount, cbc:TaxableAmount)"/>
      <sch:let name="valid" value="count($amounts) = count($group) + 1 and
        (every $a in $amounts satisfies ($a/@currencyID = $ccy and $a castable as xs:decimal))"/>
      <sch:let name="expected" value="if ($valid) then
        sum($lines/cbc:LineExtensionAmount/xs:decimal(.))
        + sum($charges/cbc:Amount/xs:decimal(.))
        - sum($discounts/cbc:Amount/xs:decimal(.)) else ()"/>
      <sch:report id="EX-SUB-INPUT" flag="warning"
        test="exists(. intersect $sub) and ($k = '' or not($valid))">
        税小計の税区分・税率、金額・通貨を確認してください。<sch:value-of select="$k"/>
      </sch:report>
      <sch:report id="EX-DUPLICATE" flag="warning" test="$first and count($same) gt 1">
        税小計が重複しています。<sch:value-of select="$k"/>
        件数 <sch:value-of select="count($same)"/>
      </sch:report>
      <sch:report id="EX-EXTRA" flag="warning" test="$ready and empty($group)">
        対応する明細・値引き・追加料金がありません。<sch:value-of select="$k"/>
      </sch:report>
      <sch:report id="EX-AMOUNT" flag="warning"
        test="$ready and count($same) = 1 and exists($group) and $valid
          and $expected ne xs:decimal(cbc:TaxableAmount)">
        課税対象額が一致しません。<sch:value-of select="$k"/>
        再計算 <sch:value-of select="$expected"/>
        記載 <sch:value-of select="cbc:TaxableAmount"/>
        <sch:value-of select="$ccy"/>
      </sch:report>
    </sch:rule>
  </sch:pattern>
</sch:schema>
