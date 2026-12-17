# Olist report source

Open **Olist.pbip** in a recent Power BI Desktop for Windows with project and enhanced report format support. Keep the Report and SemanticModel folders together. The report points to the local semantic model by relative path. This is an import project using a TMSL model.bim, Power Query M and PBIR visuals. No PBIX or imported data cache is included.

1. Generate the CSVs with `python pipeline.py` from the repository root. If using the bundled archive, the seven BI extracts are already in `data/processed`.
2. Open the project. In **Transform data → Edit parameters**, change **DataFolder** from `C:/olist/data/processed` to the absolute folder containing FactOrders.csv. Use forward slashes without a trailing separator. If prompted for a location before opening, edit the DataFolder expression in model.bim with Desktop closed.
3. Apply and refresh. Use the same local privacy level for the CSVs. Confirm the Date column is the date key. Compare the unfiltered executive cards with the README and March 2018 with Q37. On the customer page the last incomplete month must be blank. On the sales page filter by health_beauty and check R$1,233,131.72 before clearing filters.
4. Test the state-to-city drill and cross-highlighting in Desktop before saving a PBIX or taking screenshots.

## Filter design

| Page | Grain and intended interactions |
| --- | --- |
| Executive Overview | Year filters a continuous date dimension covering complete calendar years. Month growth compares adjacent months and returns blank when the base is absent. |
| Sales and Product Intelligence | Category and product filter item prices only. Revenue share respects the selected product set. Product IDs rank by item revenue. |
| Customer Intelligence | DimCustomer holds the one-row RFM and observed value snapshot. Repeat means two qualifying orders in context. Historical Customer Value is the mean observed spend of selected customer rows. A disconnected Age axis lets the matrix display true zeros, with incomplete months blank. Colour thresholds are 0%, 0.5% and 1%. |
| Delivery and Customer Experience | Order fields drive SLA and score metrics. Select state then drill to city. Missing estimates stay outside both rates. |

Single-direction relationships from Date and Customer reach both facts. Product and Seller reach items only. Do not combine product filters with order-only measures such as AOV or freight. New Customers uses first purchase dates in the selected date set. RFM assignments are fixed at the extract date. For the matrix, the denominator is the original cohort after customer filters. Use one cohort and age per cell. Month zero is 100% only for observable, complete months.

## Validation boundary

The PBIP, PBIR and PBISM files declaring Microsoft schemas were checked against their JSON schemas. Automated tests also check visual field bindings, page bounds and relationship endpoints. Desktop was unavailable. These checks cannot validate DAX semantics, M refresh, rendering or conditional formatting in the Desktop engine. The [Microsoft report project reference](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report) describes the report structure.
