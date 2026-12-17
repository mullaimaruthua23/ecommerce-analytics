# Olist E-Commerce Analytics | Do Customers Come Back After a Late Delivery?

A marketplace operations team has enough capacity to investigate one delivery problem this month. Should it start in **São Paulo**, where the most orders arrived late, or **Rio de Janeiro**, where a much larger share of orders arrived late?

This project uses **96,470 delivered orders** from Olist’s Brazilian marketplace to help that team decide where to investigate, how to measure customer impact and whether a prediction model could support proactive outreach.

**The recommendation is to investigate Rio de Janeiro first.** Its late delivery rate was 12.11%, compared with 4.49% in São Paulo. Late orders in Rio averaged just 1.91 out of 5 among buyers who left a review. If the sole objective is to reach the largest number of affected orders, São Paulo takes priority.

[Delivery analysis](reports/findings/delivery.md) · [Customer cohorts](notebooks/03_cohort_retention.ipynb) · [Power BI report source](powerbi/) · [Excel workbook](excel/) · [Prediction results](reports/findings/model.md) · [Reproduce the analysis](#reproduce-the-work)

![Olist sales, order volume, review scores and delayed orders by state](docs/dashboard.svg)

## Why measure repeat purchases after delivery?

A customer can place another order while the first package is still in transit. That purchase tells us little about how the customer responded to the delivery experience.

In Olist’s data, **933 of the 1,627 buyers who reordered within 90 days of their first purchase placed their second order before the first package arrived**. Starting the clock at checkout would mix those orders with decisions made after delivery.

To answer the title question, I started a separate 90-day window when the first order arrived. I included buyers only if the full window ended before August 2018, the last incomplete purchase month.

| First order | Buyers with full follow-up | Bought again within 90 days of delivery | Return rate |
| --- | ---: | ---: | ---: |
| On time | 61,703 | 708 | **1.15%** |
| Late | 4,846 | 37 | **0.76%** |

Buyers whose first order arrived late returned less often in this sample. The difference was **about four fewer returning buyers per 1,000**. Only 37 buyers in the late group returned, and the groups may differ in location, purchase month and product mix. The data cannot establish how many customers a faster delivery would have retained.

<details>
<summary>Reproduce the post-delivery comparison in SQLite</summary>

Run this query against `data/processed/olist.db` after the pipeline finishes. The first order is the earliest qualifying purchase for each cross-order customer ID. Any subsequent qualifying purchase inside the window counts once per buyer, including a third order if the second was already in transit.

```sql
WITH purchases AS (
    SELECT f.customer_unique_id, f.order_purchase_timestamp, f.is_late,
           o.order_delivered_customer_date AS delivered_at,
           ROW_NUMBER() OVER (
               PARTITION BY f.customer_unique_id
               ORDER BY f.order_purchase_timestamp, f.order_id
           ) AS seq
    FROM fact_orders f
    JOIN raw_orders o ON o.order_id = f.order_id
), buyers AS (
    SELECT a.customer_unique_id, a.is_late,
           MAX(CASE WHEN b.order_purchase_timestamp > a.delivered_at
                     AND b.order_purchase_timestamp <= datetime(a.delivered_at, '+90 days')
                    THEN 1 ELSE 0 END) AS returned
    FROM purchases a
    LEFT JOIN purchases b ON a.customer_unique_id = b.customer_unique_id AND b.seq > 1
    WHERE a.seq = 1 AND a.is_late IS NOT NULL
      AND datetime(a.delivered_at, '+90 days') < '2018-08-01'
    GROUP BY a.customer_unique_id, a.is_late
)
SELECT is_late, COUNT(*) AS buyers, SUM(returned) AS returned_buyers,
       ROUND(100.0 * AVG(returned), 2) AS return_pct
FROM buyers GROUP BY is_late;
```

The [customer cohort analysis](reports/findings/evidence.md) answers a different question. Its 2.34% repeat rate starts at **purchase**, includes same-day orders and uses 69,404 eligible buyers. Both measures count purchases that ultimately qualified as delivered.

</details>

## How a marketplace team could use this

### 1. Choose where to investigate late deliveries

| Destination | Delivered orders | Late orders | Late rate | 90th percentile delivery time | Mean review on late orders |
| --- | ---: | ---: | ---: | ---: | ---: |
| São Paulo | 40,494 | 1,820 | 4.49% | 16 days | 2.55 / 5 |
| Rio de Janeiro | 12,350 | 1,495 | 12.11% | 29 days | 1.91 / 5 |

Together, the two states accounted for **50.7% of late orders**. Across Brazil, delayed orders represented **R$985,924.34 in merchandise sales**. That figure measures the value of orders affected by delays. It does not measure lost revenue or refunds.

**Weekly operations review.** Start with Rio, drill from state to city in the delivery report and compare similar seller routes. Check whether long transit times or short delivery promises explain the gap. Track both actual delivery days and the late rate so extending promises alone cannot look like faster service.

![Late volume and late rate by Brazilian state](reports/figures/states.svg)

### 2. Decide when customer support should intervene

Among reviewed orders, average ratings fell from **4.29** for on-time deliveries to **3.29** for delays of one to three days and **1.70** for delays of eight days or more.

![Mean review score by days beyond the promised date](reports/figures/ratings.svg)

**Support pilot.** Test proactive updates for orders already past their promised date. Randomly assign eligible customers to the new update or standard communication. Compare review participation, low ratings and repeat purchases after delivery. The historical data show an association. A controlled pilot would measure whether the communication helps.

[Delay buckets and review coverage](reports/findings/Q46.csv) · [Statistical test and first-order sensitivity check](reports/findings/evidence.md)

### 3. Decide whether to send warnings at checkout

The prediction experiment tests an earlier intervention. Could a support team identify likely delays at checkout, before a package is overdue?

Logistic regression ranked first by validation average precision among four candidates. On 12,252 later orders, the selected threshold caught **224 of 279 delays** but also flagged **5,967 on-time orders**. That is roughly 27 false warnings for each correct one.

| Holdout precision | Recall | F1 | ROC AUC | PR AUC | Average precision |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 3.62% | 80.29% | 0.069 | 0.727 | 0.060 | 0.061 |

**Do not automate checkout warnings at this threshold.** The delay rate fell from 16.56% in validation to 2.28% in the holdout. A team with limited capacity could evaluate a short daily review queue on newer data before contacting customers. [Model design, leakage controls and confusion counts](reports/findings/model.md)

## What sales and customer teams can learn

| Question | Finding | Business use |
| --- | --- | --- |
| Which categories matter most? | Health and beauty, watches and gifts, and bed, bath and table goods generated 25.89% of merchandise sales. | Check inventory and delivery reliability in these categories before a promotion. |
| What does a typical basket look like? | Median order value was R$86.50, well below the R$137.04 mean. | Evaluate a proposed free-shipping threshold against the basket distribution. |
| How concentrated is customer spending? | The highest-spending tenth of buyers generated 41.10% of observed sales. | Separate high-value one-time buyers from repeat buyers when designing campaigns. |
| How often do buyers return next month? | 390 of 81,260 eligible buyers purchased in the next calendar month (0.48%). | Compare acquisition cohorts at the same age. Leave incomplete follow-up blank. |

![Monthly retention by first qualifying purchase month. White cells lack full follow-up.](reports/figures/retention.svg)

The [RFM segmentation](docs/methods.md#rfm-decision-table) uses recency, frequency and monetary value. Customers need at least two purchases to qualify as Loyal or Champions. Requiring three would remove 1,647 of the 1,804 buyers in those groups. See the [segment comparison](reports/findings/evidence.md) before using these labels for targeting.

## What the project delivers

| Component | What it does |
| --- | --- |
| [Python pipeline](pipeline.py) | Checks eight source files, records exclusions and builds separate order, item and customer tables. |
| [SQL analysis](sql/) | Answers 47 business and quality questions using joins, window functions and independent reconciliation checks. |
| [Four notebooks](notebooks/) | Explore sales, buyer behaviour, retention and delivery outcomes with pandas, SciPy and Matplotlib. |
| [Power BI source](powerbi/README.md) | Four report pages connect executive metrics, product sales, customer segments and delivery performance. |
| [Excel analysis](excel/README.md) | A 13-sheet workbook links summary formulas to detail rows and includes a monthly PivotTable. |
| [Machine learning](src/olist_analytics/prediction.py) | Compares checkout-time classifiers using chronological validation and a later holdout. |

## How the pipeline prevents double counting

Joining every review directly to orders would create **551 extra rows**. The pipeline aggregates reviews and payments separately before combining them with order totals. It also keeps individual product lines available for category and seller analysis.

### Data flow

```mermaid
flowchart TD
  A[Eight Olist CSVs] --> B[Validate keys, schema and cents]
  B --> C[Raw tables and exclusion ledger]
  B --> D[Aggregate items, payments and reviews]
  D --> E[Order fact]
  B --> F[Item fact]
  E --> G[Buyer snapshot and cohorts]
  C --> H[SQL and accounting checks]
  E --> H
  F --> H
  G --> H
  H --> I[SQLite, CSV and Excel]
  H --> J[Power BI star schema]
  H --> K[Notebooks and charts]
  E --> L[Checkout feature allow-list]
  L --> M[Chronological evaluation]
```

Of **99,441 raw orders**, 96,478 were delivered. Eight lacked a delivery date, leaving **96,470 orders** for analysis. All 110,189 analytical items, the order fact, the buyer snapshot and the independent raw SQL reconstruction reconcile to **R$13,220,248.93**. The pipeline compares every SQL cohort cell to Python. It preserves unusual records for inspection and blocks ambiguous keys.

[Original analysis](docs/analysis.md) · [Audit Q9–Q36](docs/audit_results.md) · [Revenue and sellers](reports/findings/sales.md) · [Customer SQL](reports/findings/retention.md) · [Delivery SQL](reports/findings/delivery.md) · [All ten figures](reports/figures/)

## Reproduce the work

Use Python 3.12. SQLite is the default. Run from the repository root.

```bash
git clone --branch portfolio-finalization https://github.com/mullaimaruthua23/ecommerce-analytics.git
cd ecommerce-analytics
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -v
```

On Windows PowerShell activate with `.venv\Scripts\Activate.ps1`. Tests use isolated synthetic data and need no download. Download the [Olist public archive](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) and extract directly to `data/raw/`, or use the following shell commands.

```bash
mkdir -p data/raw
curl -fLsS https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce -o data/olist.zip
unzip -q data/olist.zip -d data/raw
python pipeline.py
python -m src.olist_analytics.prediction
python -m src.olist_analytics.analysis
python excel/build.py
python excel/verify.py
```

- **Data engineering** — `load_raw.py`, `build_master.py` and `pipeline.py` use pandas and SQLAlchemy. The default run stages the SQLite database, CSVs, query results, dashboard and quality reports under `data/processed/`. Rebuilds replace generated files. For MySQL 8 use a dedicated disposable database with `DATABASE_URL` and `ALLOW_DB_REPLACE=1` in a local `.env`. The standalone loaders replace tables directly. [Read the database limitations](docs/methods.md).
- **Analysis** — `sql/` contains 47 numbered questions. The base 36 remain in their original files. Run `python run_audit.py sql/business_analysis/sales.sql data/processed/sales.md` for a single report. The Python modules use NumPy, SciPy, Matplotlib, Seaborn and scikit-learn. Open the four [notebooks](notebooks/) in Jupyter or VS Code after the build. The fitted pipeline and threshold are saved locally as `data/processed/late_delivery.joblib`.
- **Excel** — [Build instructions](excel/README.md) cover the 13-sheet workbook and the preserved [original PivotTable workbook](excel/revenue_check.xlsx). The generated workbook stays out of Git. The [workbook workflow](https://github.com/mullaimaruthua23/ecommerce-analytics/actions/workflows/workbook.yml) provides a downloadable artifact on successful runs.
- **Power BI** — Open [Olist.pbip](powerbi/Olist.pbip), set the DataFolder parameter and refresh. [Report guide](powerbi/README.md) describes the four pages, 30 visuals, DAX measures and filter scope. Desktop rendering and refresh remain unverified. The charts in this README are Python outputs.
- **Checks** — [CI](.github/workflows/ci.yml) runs Ruff and the offline tests. The full build was tested on SQLite. MySQL and native Excel recalculation were unavailable.

## Source and limits

[Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) provides the historical Brazilian marketplace dataset. Follow its usage terms. The [MIT license](LICENSE) covers the project's original code and documentation. Source CSVs and private credentials are excluded from Git.

This is a historical case study. The data cover delivered purchases from September 2016 through August 2018. Early coverage is sparse and the final month is incomplete. Revenue excludes freight and does not establish profit. Observed spend cannot establish future lifetime value, acquisition cost or churn. The proposed weekly reviews and pilots have not been deployed or evaluated in a live business.
