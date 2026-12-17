# Analytical specification and data dictionary

## Grain and coverage

The source is the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Each order belongs to a checkout customer. Each item identifies a product and a seller. Each payment is an instalment or tender record, each review a response. The category translation table supplies English labels. The million-row geolocation extract is unnecessary for state analysis. Source hashes describe the original download, including that optional file.

| Relation | Key | Main fields and meaning |
| --- | --- | --- |
| raw_orders | order_id | Status and local purchase, approval, pickup, actual and estimated delivery timestamps |
| raw_customers | customer_id | customer_unique_id links purchases by buyer. City, state and postal prefix identify destination |
| raw_order_items | order_id, order_item_id | One unit, product_id, seller_id, price, freight_value and shipping deadline |
| raw_products, raw_sellers | product_id or seller_id | Category and physical attributes, or seller location |
| raw_order_reviews | order_id, review_id | Integer 1–5 score, optional comments and timestamps |
| raw_order_payments | order_id, payment_sequential | Payment value, type and instalment count |
| raw_product_category_name_translation | product_category_name | English label when supplied |
| fact_orders | order_id | Cross-order buyer key, location, purchase timestamp, order_month, delivery_days, delay_days, is_late, revenue, freight, n_items, payment_value, payment_type and review_score |
| fact_items | order_id, order_item_id | Item attributes plus English category, state and purchase month |
| rfm | customer_unique_id | Days, order count, observed item spend, three scores and segment |
| customer_value | customer_unique_id | First purchase, frequency, days to second order, cohort, nullable 90-day repeat indicator and historical revenue |
| cohorts | cohort, order_month | Original size, distinct active buyers, month age, retention fraction and BRL sales |
| calendar_months | order_month | Every calendar month from first to last qualifying purchase |
| exclusions.csv | order_id | Disjoint disposition of every excluded order |

## Accounting and coverage controls

Reject duplicate keys, invalid links, missing required fields, impossible scores and money below cent precision before writing. The staged build sums integer centavos and exposes BRL amounts. Q32 independently rebuilds from the raw item join. Adding raw payments, items and reviews in one join would multiply value. Collapse payments to totals and mark mixed tenders. Average reviews within order, then give each reviewed order equal weight. The unweighted review join would add 551 rows. No score is imputed.

The pipeline rebuilt 99,441 raw orders. Of these, 2,963 were outside delivered status. Eight of 96,478 delivered orders lacked delivery dates, leaving 96,470 orders and 110,189 lines. The 1,559 unknown-category items retain R$175,967.21. The 166 pickup-before-purchase and 23 delivery-before-pickup records are flags, not mutually exclusive exclusions. They make carrier-duration analysis unreliable. Purchase-to-delivery uses calendar dates and does not depend on pickup.

Q27 compares 98,665 matched orders across **all statuses**. Of those, 303 differ by more than R$0.01 after rounding. The net paid amount exceeds merchandise plus freight by R$2,870.39 across all matches. A previous unrounded comparison was sensitive to floating-point noise. The available fields do not establish why the remaining discrepancies occurred. Keep these separate from delivered sales and request settlement records before attributing them to refunds or fraud.

## Measurement rules

- Sales sum item price. AOV divides by qualifying orders. Freight is summed separately. Profit, customer acquisition cost and net settlement cannot be derived here.
- A delivery is late if its actual calendar date exceeds its promised date. An order delivered later on the promised day is on time. Denominators exclude unknown promises. Duration spans purchase to delivery. The 646 unreviewed orders stay in operational metrics.
- Repeat purchase is the share of buyers with at least two distinct qualifying orders. Same-day orders count. Of 2,801 repeat buyers, 829 had a zero-day first gap. Split baskets are possible. Median return time among returners is conditional, so it cannot describe nonreturners.
- Assign each buyer to the first observed qualifying purchase month. Age is the calendar-month difference. At each age divide distinct active buyers by the original size. Buyers need not shop continuously. This is delivered-order retention by purchase month. Missing months inside the window have zero activity. Months beyond observation are absent. August 2018 has activity and sales but no retention estimate because purchases end on August 29. Sparse early cohorts are unstable and the start of history can hide earlier purchases.
- For the fixed-horizon indicator require a full 90 days through July 31, then test whether the second purchase falls within 90 calendar days inclusive. Even known early returns from immature cohorts stay outside that denominator. Compare cohorts at equal ages.
- Observed customer value sums item sales within available history. With few repeats, unequal follow-up and no margin or acquisition costs, a lifetime projection would rely heavily on unsupported extrapolation. No projected CLV is reported.

## RFM decision table

The snapshot is August 30, 2018, one calendar day after the latest purchase. Score days since last purchase in descending order and observed spend in ascending order. Assign tied observations the mean percentile rank. Bands end at 20%, 40%, 60%, 80% and 100%, inclusive. Frequency is min(order count, 5). Thresholds use at least two purchases, so the cap does not change membership. Use this table in priority order.

| Segment | Rule | Existing and rebuilt buyers | Suggested experiment |
| --- | --- | ---: | --- |
| Champions | R ≥ 4, F ≥ 2, M ≥ 4 | 931 | Test early access against a holdout |
| Loyal | Remaining R ≥ 3 and F ≥ 2 | 873 | Compare replenishment reminders with no contact |
| New / Recent | R ≥ 4 and F = 1 | 36,112 | Test second-order onboarding |
| At Risk (High Value) | R ≤ 2 and M ≥ 4 | 14,433 | Review service history before win-back outreach |
| Inactive | Remaining R ≤ 2 | 22,954 | Test a low-cost reactivation message |
| Needs Attention | Remaining buyers | 18,047 | Compare follow-up timing |

The original and rebuilt counts match. A three-order rule leaves 113 Champions and 44 Loyal, moving 1,647 buyers into a separate two-order group. Retain the two-order rule given the small repeat share. Track third purchases as a separate outcome. The labels describe historical behavior and have no validated churn probabilities.

## SQL reading guide

Q1–Q8 cover sales, adjacent-month growth, category and product rankings, state rates, reviewed orders and RFM contribution. RANK includes ties. Q9–Q36 document controls, exclusions and reconciliation. The extended queries include a grain and interpretation comment before each statement.

| Queries | Decision and interpretation |
| --- | --- |
| Q37–Q39 | Compare volume, AOV and prior-year sales on a complete monthly spine. Read cumulative category exposure and seller ranks. Multi-seller orders count once per participating seller, so seller order counts are nonadditive. |
| Q40–Q42 | Compare sales share to buyer share, separate new and prior cohorts and use ordered purchase events to measure observed gaps. Order ID breaks timestamp ties. |
| Q43–Q44 | Check the dense cohort grid against Python and read cumulative exposure across equally sized spending groups. NTILE can split equal spend for this table only. |
| Q45–Q47 | Monitor purchase-month SLA, review coverage and low ratings by delay. State median and P90 are first observed durations meeting the cumulative threshold. |

All query result previews stop at 25 rows. The pipeline also writes complete Q37–Q47 CSVs. DATEDIFF is registered on the application's SQLite connection. MySQL 8 supplies it natively. The default SQLite build validates a temporary database before replacing local files individually. External database writes replace named tables in place and are not an atomic database swap. Use a disposable schema. Do not run simultaneous refreshes against one destination.
