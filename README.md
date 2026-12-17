# Olist Brazil | Delivery delays and customer reviews

**Where should Olist investigate delivery delays first?** São Paulo and Rio de Janeiro accounted for 3,315 of 6,534 late orders (50.7%). Among orders with reviews, late deliveries averaged **2.27 out of 5**, compared with **4.29** for on-time deliveries.

![Monthly sales peaked in November 2017. São Paulo and Rio de Janeiro had the most late orders.](docs/dashboard.svg)

[Business results](docs/analysis.md) · [Data quality audit](docs/audit_results.md) · [SQL queries](sql/analysis.sql) · [Excel cross-check](excel/revenue_check.xlsx)

## What the numbers suggest

| Business question | Evidence | Next step |
| --- | --- | --- |
| Where could an intervention reach the most buyers? | São Paulo had 1,820 late orders and Rio de Janeiro had 1,495. Alagoas had the highest rate at 21.41%, based on 85 of 397 orders. | Review the highest-volume routes in SP and RJ. Investigate AL separately for recurring delays. |
| How closely do ratings track delays? | 6,381 late and 89,443 on-time orders had reviews. The gap was 2.02 points. | Compare similar products, regions and purchase months before attributing the gap to lateness. |
| Which products bring in the most sales? | Health and beauty led with R$1.23M, followed by watches and gifts at R$1.17M. | Compare these categories by delivery reliability before expanding promotions. |
| How common were repeat purchases? | 2,801 of 93,350 customers ordered more than once (3.00%). | Compare cohorts with equal follow-up time. Recent buyers had less time to return. |

These findings describe historical purchases from September 2016 through August 2018. The earliest months are sparse. November 2016 has no qualifying orders, so December has no month-over-month comparison.

## Reproduce the analysis

Use Python 3.11 or 3.12. SQLite is included with Python. Run commands from the repository root.

```bash
git clone https://github.com/mullaimaruthua23/ecommerce-analytics.git
cd ecommerce-analytics
python -m venv .venv
```

Activate the environment with `source .venv/bin/activate` on macOS or Linux, or `.venv\Scripts\Activate.ps1` in Windows PowerShell.

```bash
python -m pip install -r requirements.txt
python -m unittest -v
```

The tests use small in-memory examples. For the full run, download the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) and extract the CSVs directly into `data/raw/`. Check that `data/raw/olist_orders_dataset.csv` exists. The pipeline uses eight files and skips geolocation.

```bash
python pipeline.py
```

The run replaces the project's raw and analytical tables, rebuilds indexes and writes these local outputs under `data/processed/`. The files in `docs/` are saved snapshots.

| Output | Contents |
| --- | --- |
| `olist.db` | Default SQLite database with eight source tables and three analytical tables |
| `fact_orders.csv` | 96,470 orders with delivery, sales, payment and review metrics |
| `fact_items.csv` | 110,189 order lines with translated product categories |
| `rfm.csv` | 93,350 customers with recency, frequency, monetary value and segment |
| `dashboard.svg` | Standalone chart that opens in a browser |
| `analysis.md` and `data_quality.md` | Eight business queries and 28 audit queries, previewing up to 25 rows per query |

**Optional MySQL 8 setup** — Create a dedicated database named `olist` and set `MYSQL_USER` and `MYSQL_PASSWORD` in a local `.env` file for localhost. A SQLAlchemy `DATABASE_URL` overrides these settings. Use a dedicated schema because reruns replace tables. Keep credentials out of Git. The published results were generated with SQLite.

## How the pipeline protects the totals

1. [Load](load_raw.py) the original CSVs. Of 99,441 orders, 96,478 were delivered. Eight lacked delivery dates, leaving 96,470 with a recorded delivery and at least one item.
2. [Build](build_master.py) separate order and item tables. A direct left join to reviews would add 551 rows to the raw orders. Aggregating reviews, payments and items separately preserves one row per order.
3. [Reconcile](sql/data_quality.sql) item sales across the raw data, order table, item table and customer table. All four totals equal **R$13,220,248.93**. The original Excel workbook also matched all 96,470 order IDs, sales to the cent and late flags.
4. [Analyze](sql/analysis.sql) sales trends with LAG, rank products within each category and compare delivery outcomes. [Run the reports](run_audit.py) independently after a build with `python run_audit.py sql/analysis.sql data/processed/analysis.md`.

## Metric definitions and limitations

- **Sales** sum item prices in Brazilian reais. Freight is separate. Average order value is sales divided by qualifying orders. The dataset does not establish platform profit.
- **Payments** can include multiple methods. Audit Q27 found 303 orders with differences above one cent among 98,665 raw orders with both items and payments. The check rounds differences to cents before applying the threshold.
- **Late** means delivery after the promised calendar date. Missing estimates are excluded from the rate. Reviews are averaged within each order, then across reviewed orders. The 646 orders without a score are excluded from the ratings comparison.
- **Customer identity** uses `customer_unique_id` across purchases. The RFM snapshot is one day after the last qualifying purchase. Recency and spending use percentile bands with equal scores for ties. Frequency counts orders, capped at five for scoring.
- **Segments** use scores from 1 to 5. Recent buyers score 4–5 for recency. Champions are recent repeat buyers with spending scores of 4–5. Other repeat buyers with recency of at least 3 are Loyal. Recent single buyers are New / Recent. Recency scores of 1–2 are At Risk for high spenders and Inactive otherwise. The remaining group is Needs Attention. These are descriptive rules, not churn predictions.

Source credit goes to [Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). See the dataset page for usage terms. The downloaded CSVs and local database stay outside version control.
