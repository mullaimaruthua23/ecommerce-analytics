# Excel analysis

The original revenue_check.xlsx is preserved, including its monthly PivotTable and fact_orders sheet. Its cache uses an external connection. The expanded workbook builds a local PivotTable over the monthly schedule, so it does not require that connection.

Run these commands from the repository root after the full pipeline. Use the local SQLite build for the independent verification.

```bash
python excel/build.py
python excel/verify.py
```

Open **Olist_Intelligence.xlsx** and start with the linked Read Me tab. The styled layout.xlsx is a template. The builder streams the full order, item, product and buyer rows into the template, expands table filters and writes formula caches, two charts, conditional formatting and the native monthly pivot. Do not use the template as an analytical output.

Executive Summary, Monthly Revenue, Product and Category, Delivery Performance and Customer RFM contain linked formulas. Products, cohort retention, state quantiles and quality controls reflect the pipeline snapshot. Regenerate the workbook when source data change. Sales Pivot checks the monthly schedule and can be refreshed in Excel.

The verifier independently compares the saved detail totals and key cached formula results with SQLite. It checks the PivotTable total, file integrity and summary XML. It does not simulate an Excel calculation engine. Native recalculation, PivotTable refresh and chart rendering require Excel. The generated file is excluded from source control. See the [workbook build runs](https://github.com/mullaimaruthua23/ecommerce-analytics/actions/workflows/workbook.yml) for available artifacts.
