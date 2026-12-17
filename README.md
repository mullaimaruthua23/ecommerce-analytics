# Olist E-Commerce Intelligence: Revenue, Customer Retention & Delivery Experience

**How can an e-commerce business protect revenue and customer trust by understanding what sells, who returns and where fulfilment performance breaks down?**

Start with Rio de Janeiro. Its **1,495 late orders** affected 12.11% of deliveries, nearly three times São Paulo's 4.49%. São Paulo had more delays in absolute terms. Together the two states accounted for 50.7% of all late orders.

![Olist delivered order sales, monthly trend, reviews and late volumes](docs/dashboard.svg)

[Power BI project](powerbi/) · [Excel workbook build](excel/) · [Analysis notebooks](notebooks/) · [Methods and dictionary](docs/methods.md) · [Quality controls](reports/findings/quality.md) · [Model evaluation](reports/findings/model.md)

## Three decisions supported by the data

| Observed result | Interpretation | Recommended next step |
| --- | --- | --- |
| Health and beauty, watches and gifts, and bed, bath and table goods generated 25.89% of sales. Median order value was R$86.50 against a mean of R$137.04. | Large baskets raise the average. Category revenue alone says little about margins. | Review delivery reliability and unit volume alongside sales before prioritising a promotion. |
| 2,801 of 93,350 buyers repeated within observed history. Of 69,404 with a full 90 days of follow-up, 1,627 returned within 90 days (2.34%). | Follow-up time changes the question. Same-day orders may include split baskets. | Test a second-purchase campaign against a holdout. Track incremental 90-day purchases separately from same-day repeats. |
| Among reviewed orders, mean ratings fell from 4.29 on time to 3.29 at 1–3 days late and 1.70 at 8+ days late. | The association is large, but route, product mix and review participation can affect both measures. | Compare matched routes in RJ and SP, then pilot changes to fulfilment or promise setting. Track late volume, ratings and promised lead time together. |

![State delay volume and late share](reports/figures/states.svg)

### Customer retention

The cohort denominator stays fixed at the original buyer count. The next-calendar-month return rate was **390 of 81,260 eligible buyers (0.48%)**. It excludes returns in the acquisition month and allows buyers to skip months and reappear. White cells lack full follow-up.

![Cohort return rate after acquisition by month](reports/figures/retention.svg)

The highest-spending tenth of customers generated **41.10% of observed sales**. RFM uses tied percentile ranks for recency and spending and capped order frequency. A buyer needs at least two orders for Loyal or Champions. Requiring three would remove 1,647 of the 1,804 buyers currently in those groups. [See the comparison, value distribution and rank test](reports/findings/evidence.md).

### Would a late-delivery alert work?

The model uses checkout information and estimates lateness conditional on eventual recorded delivery. Logistic regression had the highest validation average precision among four candidates. The fixed February–March threshold flagged 6,191 June–July orders. Only **224 were late**. The late share fell from 16.56% in validation to 2.28% in the holdout.

| Holdout orders | Precision | Recall | F1 | ROC AUC | PR AUC | Average precision |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 12,252 | 3.62% | 80.29% | 0.069 | 0.727 | 0.060 | 0.061 |

**Keep this as a ranking experiment.** The 5,967 false alerts make automatic outreach hard to justify. Measure the cost of interventions and validate a capacity limit on newer orders before a pilot. [Chronological splits, confusion counts, baselines and feature importance](reports/findings/model.md).

## How the analysis is built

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

The full build reproduced the original branch's **99,441 raw orders → 96,478 delivered → 96,470 with delivery dates**. All 110,189 analytical items, the order fact, the buyer snapshot and the independent raw SQL reconstruction reconcile to **R$13,220,248.93**. The six RFM counts were unchanged. The pipeline compares every SQL cohort cell to Python. It preserves unusual records for inspection and blocks ambiguous keys.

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

The data cover observed delivered purchases from September 2016 through August 2018. Early coverage is sparse and the final month is incomplete. Revenue excludes freight and does not establish profit. Observed spend cannot establish future lifetime value, acquisition cost or churn. This is a historical portfolio analysis with no claimed deployment or measured intervention impact.
