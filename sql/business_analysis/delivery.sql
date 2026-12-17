-- Q45: When did promised-date performance deteriorate?
-- One purchase month per row. Unknown estimates stay outside the SLA denominator.
SELECT order_month,COUNT(is_late) AS eligible,SUM(is_late) AS late_orders,
ROUND(100*AVG(1-is_late),2) AS on_time_pct,ROUND(AVG(delivery_days),2) AS mean_days
FROM fact_orders GROUP BY order_month ORDER BY order_month;

-- Q46: How does review coverage and score vary with the size of a delay?
-- One row per bucket. Ratings are averaged per order before this comparison.
WITH b AS (SELECT review_score,CASE WHEN delay_days IS NULL THEN 'Unknown'
WHEN delay_days<=0 THEN '0 On time' WHEN delay_days<=3 THEN '1–3 days'
WHEN delay_days<=7 THEN '4–7 days' ELSE '8+ days' END AS bucket FROM fact_orders)
SELECT bucket,COUNT(*) AS orders,COUNT(review_score) AS reviewed,
ROUND(AVG(review_score),3) AS mean_score, ROUND(100*AVG(review_score<=2),2) AS low_score_pct
FROM b GROUP BY bucket ORDER BY bucket;

-- Q47: Where is the long tail of delivery time?
-- One row per state. First duration at or above each cumulative share is the empirical quantile.
WITH d AS (SELECT customer_state,delivery_days,is_late,
CUME_DIST() OVER(PARTITION BY customer_state ORDER BY delivery_days) AS p FROM fact_orders)
SELECT customer_state,COUNT(is_late) AS eligible,SUM(is_late) AS late_orders,ROUND(100*AVG(is_late),2) AS late_pct,
MIN(CASE WHEN p>=0.5 THEN delivery_days END) AS median_days,
MIN(CASE WHEN p>=0.9 THEN delivery_days END) AS p90_days
FROM d GROUP BY customer_state ORDER BY late_orders DESC,customer_state;
