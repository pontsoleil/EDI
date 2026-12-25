<sch:schema xmlns:sch="http://purl.oclc.org/dsdl/schematron"
            queryBinding="xslt2">
  <sch:ns prefix="xs" uri="http://www.w3.org/2001/XMLSchema"/>
  <sch:ns prefix="cac" uri="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"/>
  <sch:ns prefix="cbc" uri="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"/>

  <sch:pattern id="example-jp-rate">
    <sch:rule context="cac:InvoiceLine">
      <sch:let name="tax" value="cac:Item/cac:ClassifiedTaxCategory
        [cac:TaxScheme/cbc:ID = 'VAT']"/>
      <sch:let name="code" value="normalize-space($tax[1]/cbc:ID)"/>
      <sch:let name="rate" value="$tax[1]/cbc:Percent"/>
      <sch:let name="start" value="cac:InvoicePeriod/cbc:StartDate"/>
      <sch:let name="end" value="cac:InvoicePeriod/cbc:EndDate"/>
      <sch:let name="day" value="
        if ($start castable as xs:date and $end castable as xs:date)
        then (if (xs:date($start) eq xs:date($end))
              then xs:date($start) else ())
        else ()"/>
      <sch:let name="from" value="xs:date('2027-04-01')"/>
      <sch:let name="until" value="xs:date('2029-04-01')"/>

      <sch:let name="expected" value="
        if ($code = 'AAA') then 1
        else if ($code = 'AA') then 8
        else if ($code = 'S') then 10
        else ()"/>
      <sch:report id="EX-JP-DATE" flag="warning"
        test="$code = ('S','AA','AAA') and empty($day)">
        明細 <sch:value-of select="cbc:ID"/> の取引日を特定できません。
        元の取引記録を確認してください。
      </sch:report>

      <sch:report id="EX-JP-TERM" flag="warning"
        test="$code = 'AAA' and exists($day)
          and ($day lt $from or $day ge $until)">
        明細 <sch:value-of select="cbc:ID"/> はAAAの適用期間外です。
        元取引日と適用条件を確認してください。
      </sch:report>

      <sch:report id="EX-JP-RATE" flag="warning"
        test="exists($expected) and $day ge $from and $day lt $until
          and (if ($rate castable as xs:decimal)
               then xs:decimal($rate) ne $expected else false())">
        明細 <sch:value-of select="cbc:ID"/> の税区分
        <sch:value-of select="$code"/> に対し、記載税率は
        <sch:value-of select="$rate"/>％です。
        この期間の想定税率 <sch:value-of select="$expected"/>％と異なります。
      </sch:report>
    </sch:rule>
  </sch:pattern>
</sch:schema>
