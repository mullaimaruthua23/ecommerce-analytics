-- Q40: What share of buyers and sales comes from each purchase frequency?
-- One row per frequency. Compare sales share to customer share.
SELECT frequency, COUNT(*) AS customers,ROUND(SUM(monetary),2) AS revenue,
ROUND(100.0*COUNT(*)/SUM(COUNT(*)) OVER(),3) AS customer_pct,
ROUND(100.0*SUM(monetary)/SUM(SUM(monetary)) OVER(),3) AS sales_pct
FROM rfm GROUP BY frequency ORDER BY frequency;

-- Q41: How much monthly revenue comes from previously acquired customers?
-- One row per month and customer type. All orders in the acquisition month count as new.
WITH firsts AS (SELECT customer_unique_id, MIN(order_month) AS acquisition FROM fact_orders GROUP BY customer_unique_id)
SELECT f.order_month,CASE WHEN acquisition=order_month THEN 'New' ELSE 'Returning' END AS buyer_type,
COUNT(DISTINCT f.customer_unique_id) AS customers, ROUND(SUM(revenue),2) AS revenue
FROM fact_orders f JOIN firsts a ON f.customer_unique_id=a.customer_unique_id
GROUP BY f.order_month,buyer_type ORDER BY f.order_month,buyer_type;

-- Q42: How long do observed repeat buyers wait between purchases?
-- One row per purchase sequence. Missing next purchases have unknown intervals.
WITH seq AS (SELECT customer_unique_id,order_purchase_timestamp AS purchased,
ROW_NUMBER() OVER(PARTITION BY customer_unique_id ORDER BY order_purchase_timestamp,order_id) AS purchase_number,
LEAD(order_purchase_timestamp) OVER(PARTITION BY customer_unique_id ORDER BY order_purchase_timestamp,order_id) AS following_date
FROM fact_orders)
SELECT purchase_number,COUNT(*) AS buyers,COUNT(following_date) AS returned,
ROUND(AVG(DATEDIFF(following_date,purchased)),2) AS mean_days_to_next
FROM seq GROUP BY purchase_number ORDER BY purchase_number;

-- Q43: What fraction of each acquisition cohort was active in each subsequent month?
-- One row per observable cohort month. Distinct buyers, fixed denominator, final month censored.
WITH firsts AS (SELECT customer_unique_id, MIN(order_month) AS cohort FROM fact_orders GROUP BY customer_unique_id),
sizes AS (SELECT cohort,COUNT(*) AS cohort_size FROM firsts GROUP BY cohort),
activity AS (SELECT a.cohort,f.order_month,COUNT(DISTINCT f.customer_unique_id) AS active,
SUM(ROUND(f.revenue*100)) AS amount FROM fact_orders f JOIN firsts a ON a.customer_unique_id=f.customer_unique_id
GROUP BY a.cohort,f.order_month)
SELECT s.cohort,m.order_month,s.cohort_size,COALESCE(a.active,0) AS active,
CASE WHEN m.order_month < (SELECT MAX(order_month) FROM calendar_months)
THEN 1.0*COALESCE(a.active,0)/s.cohort_size END AS retention,
ROUND(COALESCE(a.amount,0)/100.0,2) AS revenue
FROM sizes s JOIN calendar_months m ON m.order_month>=s.cohort
LEFT JOIN activity a ON s.cohort=a.cohort AND m.order_month=a.order_month
ORDER BY s.cohort,m.order_month;

-- Q44: How concentrated is observed spending across customers?
-- One row per buyer decile. Deterministic ID tie break for equal-size groups only.
WITH d AS (SELECT monetary,NTILE(10) OVER(ORDER BY monetary DESC,customer_unique_id) AS decile FROM rfm)
SELECT decile,COUNT(*) AS customers,ROUND(SUM(monetary),2) AS revenue,
ROUND(100.0*SUM(monetary)/SUM(SUM(monetary)) OVER(),2) AS share_pct FROM d GROUP BY decile ORDER BY decile;
