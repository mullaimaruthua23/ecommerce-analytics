"""Expand the styled Excel template with streamed facts, native pivot parts and formula caches."""

import re
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

import pandas as pd

OUT = Path("data/processed")
HERE = Path(__file__).parent
NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"


def read(name):
    return pd.read_csv(OUT / (name + ".csv"))


def sheets():
    """Link order, customer and line controls directly to detailed rows."""
    f, i, r = map(read, ["fact_orders", "fact_items", "rfm"])
    m = read("Q37")
    q = read("quality")

    def col(name, k, df):
        return f"'{name}'!${k}$6:${k}${len(df) + 5}"

    def fo(k):
        return col("Fact Orders", k, f)

    def fi(k):
        return col("Fact Items", k, i)

    def rf(k):
        return col("Buyers", k, r)

    summary = [
        (
            "Item revenue",
            ("SUM(" + fo("J") + ")", f.revenue.sum(), 11),
            "BRL from delivered orders, excluding freight",
        ),
        ("Orders", ("COUNTA(" + fo("A") + ")", len(f), 12), "Distinct qualifying orders"),
        ("Average order value", ("B6/B7", f.revenue.mean(), 11), "Revenue divided by orders"),
        ("Customers", ("COUNTA(" + rf("A") + ")", len(r), 12), "Unique customer identifiers"),
        (
            "Repeat purchase rate",
            (f'COUNTIF({rf("B")},">1")/B9', r.frequency.gt(1).mean(), 13),
            "Share of buyers with two or more orders",
        ),
        (
            "Late orders",
            ("SUM(" + fo("I") + ")", f.is_late.sum(), 12),
            "Delivery after the promised calendar date",
        ),
        (
            "Late rate",
            ("B11/COUNT(" + fo("I") + ")", f.is_late.mean(), 13),
            "Among orders with a known promise",
        ),
        (
            "On-time mean rating",
            (f"AVERAGEIF({fo('I')},0,{fo('O')})", f.loc[f.is_late == 0, "review_score"].mean(), 14),
            "Reviewed orders only, scale of 1 to 5",
        ),
        (
            "Late mean rating",
            (f"AVERAGEIF({fo('I')},1,{fo('O')})", f.loc[f.is_late == 1, "review_score"].mean(), 14),
            "Reviewed orders only, scale of 1 to 5",
        ),
        (
            "Sales gap to lines",
            (f"ROUND(B6-SUM({fi('F')}),2)", round(f.revenue.sum() - i.price.sum(), 2), 11),
            "Expect zero after rounding to cents",
        ),
        (
            "Sales gap to buyers",
            (f"ROUND(B6-SUM({rf('C')}),2)", round(f.revenue.sum() - r.monetary.sum(), 2), 11),
            "Expect zero after rounding to cents",
        ),
    ]
    months = []
    for n, row in enumerate(m.itertuples(), 6):
        rev = row.revenue if row.orders else 0
        prev = months[-1][1][1] if months else 0
        months.append(
            [
                row.order_month,
                (f"SUMIF({fo('F')},A{n},{fo('J')})", rev, 11),
                (f"COUNTIF({fo('F')},A{n})", row.orders, 12),
                (f'IF(C{n}>0,B{n}/C{n},"")', row.aov, 11),
                None
                if n == 6
                else (
                    f'IF(AND(B{n - 1}>0,C{n}>0),B{n}/B{n - 1}-1,"")',
                    rev / prev - 1 if prev and row.orders else None,
                    13,
                ),
            ]
        )
    category = []
    for n, (key, group) in enumerate(
        i.groupby("category").price.sum().sort_values(ascending=False).items(), 6
    ):
        category.append(
            [
                key,
                (f"SUMIF({fi('J')},A{n},{fi('F')})", group, 11),
                (f"B{n}/'Executive Summary'!B6", group / f.revenue.sum(), 13),
                (f"COUNTIF({fi('J')},A{n})", int(i.category.eq(key).sum()), 12),
            ]
        )
    products = (
        i.groupby(["product_id", "category"])
        .agg(sales=("price", "sum"), units=("price", "size"), orders=("order_id", "nunique"))
        .reset_index()
        .sort_values("sales", ascending=False)
    )
    states = [
        [
            s.customer_state,
            (f'COUNTIFS({fo("D")},A{n},{fo("I")},"<>")', s.eligible, 12),
            (f"SUMIF({fo('D')},A{n},{fo('I')})", s.late_orders, 12),
            (f'IF(B{n}>0,C{n}/B{n},"")', s.late_orders / s.eligible if s.eligible else None, 13),
            s.median_days,
            s.p90_days,
        ]
        for n, s in enumerate(read("Q47").itertuples(), 6)
    ]
    groups = []
    for n, (segment, v) in enumerate(r.groupby("segment"), 6):
        groups.append(
            [
                segment,
                (f"COUNTIF({rf('H')},A{n})", len(v), 12),
                (f"SUMIF({rf('H')},A{n},{rf('C')})", v.monetary.sum(), 11),
                (f"C{n}/B{n}", v.monetary.mean(), 11),
                (f'COUNTIFS({rf("H")},A{n},{rf("B")},">1")', sum(v.frequency > 1), 12),
            ]
        )
    heat = (
        read("cohorts")
        .pivot(index=["cohort", "size"], columns="age", values="retention")
        .reindex(columns=range(1, 13))
        .reset_index()
    )
    tabs = {
        "Executive Summary": summary,
        "Monthly Revenue": months,
        "Product and Category": category,
        "Products": products,
        "Delivery Performance": states,
        "Customer RFM": groups,
        "Cohort Retention": heat,
        "Data Quality": q,
        "Fact Orders": f,
        "Fact Items": i,
        "Buyers": r,
        "Sales Pivot": [[s[0], s[1][1]] for s in months] + [["Grand Total", f.revenue.sum()]],
    }
    info = [
        "Check sales against both item and buyer totals",
        "Compare monthly sales, volume and order values",
        "Identify leading categories and their sales share",
        "Filter by product or category",
        "Compare late volumes, rates and delivery days",
        "Check observed segment value and frequency",
        "Read M1 to M12 as calendar months after acquisition",
        "Review exceptions before interpreting results",
        "One row per qualifying delivered order",
        "One row per order and item sequence",
        "One row per customer at the last snapshot",
        "Refresh the monthly totals with Excel",
    ]
    notes = [
        "Live formulas",
        "Purchase month, BRL",
        "Item prices only",
        "Snapshot from order items",
        "State quantiles from SQL Q47",
        "Static RFM assignments, live sums",
        "Distinct active buyers / original cohort size",
        "Pipeline snapshot",
        "Review scores averaged before joins",
        "Freight separate from sales",
        "Customer ID means customer_unique_id",
        "Local source, Monthly Revenue columns A and B",
    ]
    return {
        "Read Me": [[name, text, note] for name, text, note in zip(tabs, info, notes)]
        + [
            [
                "Source",
                "Olist Brazilian E-Commerce Public Dataset",
                "kaggle.com/datasets/olistbr/brazilian-ecommerce",
            ],
            [
                "Refresh",
                "Run pipeline.py and then python excel/build.py",
                "Cohort and quality snapshots require a rebuild.",
            ],
        ],
        **tabs,
    }


def pivot(z, months):
    """Build a local monthly PivotTable without the original proprietary external connection."""
    count = len(months)
    vals = "".join(f'<s v="{m[0]}"/>' for m in months)
    fields = f'<cacheField name="Month"><sharedItems count="{count}">{vals}</sharedItems></cacheField><cacheField name="Revenue"><sharedItems containsString="0" containsNumber="1" count="0"/></cacheField>'
    z.writestr(
        "xl/pivotCache/pivotCacheDefinition1.xml",
        f'<pivotCacheDefinition xmlns="{NS}" xmlns:r="{REL}" r:id="rCache" recordCount="{count}" refreshOnLoad="1" createdVersion="6" refreshedVersion="6" minRefreshableVersion="3"><cacheSource type="worksheet"><worksheetSource ref="A5:B{5 + count}" sheet="Monthly Revenue"/></cacheSource><cacheFields count="2">{fields}</cacheFields></pivotCacheDefinition>',
    )
    records = "".join(f'<r><x v="{k}"/><n v="{m[1][1]}"/></r>' for k, m in enumerate(months))
    z.writestr(
        "xl/pivotCache/pivotCacheRecords1.xml",
        f'<pivotCacheRecords xmlns="{NS}" count="{count}">{records}</pivotCacheRecords>',
    )
    items = "".join(f'<item x="{n}"/>' for n in range(count))
    rows = "".join(f'<i><x v="{n}"/></i>' for n in range(count))
    z.writestr(
        "xl/pivotTables/pivotTable1.xml",
        f'<pivotTableDefinition xmlns="{NS}" name="MonthlySalesCheck" cacheId="1" dataCaption="Values" createdVersion="6" updatedVersion="6" minRefreshableVersion="3"><location ref="A5:B{6 + count}" firstHeaderRow="1" firstDataRow="1" firstDataCol="1"/><pivotFields count="2"><pivotField axis="axisRow" showAll="0"><items count="{count + 1}">{items}<item t="default"/></items></pivotField><pivotField dataField="1" showAll="0"/></pivotFields><rowFields count="1"><field x="0"/></rowFields><rowItems count="{count + 1}">{rows}<i t="grand"><x/></i></rowItems><colItems count="1"><i t="data"><x/></i></colItems><dataFields count="1"><dataField name="Sum of sales" fld="1" subtotal="sum" numFmtId="4"/></dataFields><pivotTableStyleInfo name="PivotStyleMedium9" showRowHeaders="1" showColHeaders="1" showRowStripes="0" showColStripes="0" showLastColumn="1"/></pivotTableDefinition>',
    )
    for folder, file, kind, to in [
        ("worksheets", "sheet13", "pivotTable", "../pivotTables/pivotTable1.xml"),
        (
            "pivotTables",
            "pivotTable1",
            "pivotCacheDefinition",
            "../pivotCache/pivotCacheDefinition1.xml",
        ),
        ("pivotCache", "pivotCacheDefinition1", "pivotCacheRecords", "pivotCacheRecords1.xml"),
    ]:
        z.writestr(
            f"xl/{folder}/_rels/{file}.xml.rels",
            f'<Relationships xmlns="{PKG}"><Relationship Id="rCache" Type="{REL}/{kind}" Target="{to}"/></Relationships>',
        )


def rowxml(n, values, styles):
    cells = []
    for j, (v, style) in enumerate(zip(values, styles)):
        formula = ""
        if isinstance(v, tuple):
            expr, v, style = v
            formula = "<x:f>" + escape(expr) + "</x:f>"
        if v is None or (not isinstance(v, str) and pd.isna(v)):
            if not formula:
                continue
            v = ""
        kind = "str" if isinstance(v, str) else "n"
        val = escape(str(v)) if kind == "str" else str(round(float(v), 10))
        cells.append(
            f'<x:c r="{chr(65 + j)}{n}" s="{style}" t="{kind}">{formula}<x:v>{val}</x:v></x:c>'
        )
    return f'<x:row r="{n}" ht="19" customHeight="1">' + "".join(cells) + "</x:row>"


def main():
    tabs = sheets()
    target = HERE / "Olist_Intelligence.xlsx"
    lengths = [
        len(v) + 5
        for k, v in tabs.items()
        if k not in ("Read Me", "Executive Summary", "Cohort Retention", "Sales Pivot")
    ]
    with (
        ZipFile(HERE / "layout.xlsx") as src,
        ZipFile(target.with_suffix(".tmp"), "w", ZIP_DEFLATED, compresslevel=5) as z,
    ):
        for p in src.namelist():
            xml = src.read(p).decode()
            if p.startswith("xl/worksheets/sheet"):
                idx = int(re.search(r"sheet(\d+)", p)[1]) - 1
                name = list(tabs)[idx]
                data = tabs[name]
                styles = re.findall(r'<x:c r="[A-Z]6" s="(\d+)"', xml)
                before = xml.split('<x:row r="6"')[0]
                after = "</x:sheetData>" + xml.split("</x:sheetData>")[1]
                if idx == 0:
                    links = "".join(
                        f'<x:hyperlink ref="A{n}" location="&apos;{k}&apos;!A1"/>'
                        for n, k in enumerate(list(tabs)[1:], 6)
                    )
                    after = after.replace(
                        "</x:worksheet>", f"<x:hyperlinks>{links}</x:hyperlinks></x:worksheet>"
                    )
                with z.open(p, "w") as stream:
                    stream.write(before.encode())
                    rows = (
                        data.itertuples(name=None, index=False)
                        if isinstance(data, pd.DataFrame)
                        else data
                    )
                    for n, row in enumerate(rows, 6):
                        if len(row) > len(styles):
                            raise ValueError(name)
                        stream.write(rowxml(n, row, styles).encode())
                    stream.write(after.encode())
                continue
            if p.startswith("xl/tables/"):
                last = lengths[int(re.search(r"table(\d+)", p)[1]) - 1]
                ref = re.search('ref="(A5:[A-Z])6"', xml)[1] + str(last)
                xml = re.sub('ref="A5:[A-Z]6"', f'ref="{ref}"', xml).replace(
                    "<x:tableColumns ", f'<x:autoFilter ref="{ref}"/><x:tableColumns '
                )
            if p.startswith("xl/drawings/charts/"):
                rows = (
                    tabs["Monthly Revenue"] if "chart1" in p else tabs["Product and Category"][:8]
                )
                xml = xml.replace("$29", f"${len(rows) + 5}")
                for col in [0, 1]:
                    pts = "".join(
                        f'<c:pt idx="{idx}"><c:v>{escape(str(r[0] if not col else r[1][1]))}</c:v></c:pt>'
                        for idx, r in enumerate(rows)
                    )
                    xml = xml.replace(
                        '<c:ptCount val="0" />', f'<c:ptCount val="{len(rows)}"/>' + pts, 1
                    )
            if p == "xl/workbook.xml":
                xml = xml.replace(
                    "</x:workbook>",
                    f'<x:calcPr fullCalcOnLoad="1"/><x:pivotCaches xmlns:r="{REL}"><x:pivotCache cacheId="1" r:id="rPivot"/></x:pivotCaches></x:workbook>',
                )
            if p == "xl/_rels/workbook.xml.rels":
                xml = xml.replace(
                    "</Relationships>",
                    f'<Relationship Id="rPivot" Type="{REL}/pivotCacheDefinition" Target="pivotCache/pivotCacheDefinition1.xml"/></Relationships>',
                )
            if p == "[Content_Types].xml":
                for kind in ["pivotTable", "pivotCacheDefinition", "pivotCacheRecords"]:
                    folder = "pivotTables" if kind == "pivotTable" else "pivotCache"
                    xml = xml.replace(
                        "</Types>",
                        f'<Override PartName="/xl/{folder}/{kind}1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.{kind}+xml"/></Types>',
                    )
            z.writestr(p, xml)
        pivot(z, tabs["Monthly Revenue"])
    target.with_suffix(".tmp").replace(target)


if __name__ == "__main__":
    main()
