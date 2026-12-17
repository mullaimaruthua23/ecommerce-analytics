-- Q37: Which months grew versus last month and last year?
-- One row per calendar month. A missing sales month breaks growth comparisons.
WITH m AS (
 SELECT c.order_month, COUNT(f.order_id) AS orders, SUM(revenue) AS sales
 FROM calendar_months c LEFT JOIN fact_orders f ON f.order_month=c.order_month
 GROUP BY c.order_month
), w AS (
 SELECT m.*, LAG(sales) OVER(ORDER BY order_month) AS prior_sales,
 LAG(sales,12) OVER(ORDER BY order_month) AS year_ago,
 SUM(sales) OVER(ORDER BY order_month) AS cumulative FROM m
)
SELECT order_month,orders,ROUND(sales,2) AS revenue,ROUND(sales/NULLIF(orders,0),2) AS aov,
ROUND(100.0*(sales-prior_sales)/NULLIF(prior_sales,0),2) AS mom_pct,
ROUND(100.0*(sales-year_ago)/NULLIF(year_ago,0),2) AS yoy_pct,ROUND(cumulative,2) AS running_sales
FROM w ORDER BY order_month;

-- Q38: How concentrated is the category mix?
-- One row per category. Cumulative share quantifies exposure to leading categories.
WITH c AS (SELECT category,SUM(ROUND(price*100)) AS sales FROM fact_items GROUP BY category)
SELECT category,ROUND(sales/100.0,2) AS revenue,
ROUND(100.0*sales/SUM(sales) OVER(),3) AS share_pct,
ROUND(100.0*SUM(sales) OVER(ORDER BY sales DESC,category)/SUM(sales) OVER(),3) AS cumulative_pct
FROM c ORDER BY sales DESC,category;

-- Q39: Which sellers combine high sales and frequent late arrivals?
-- One row per seller. Collapse multi-line seller orders before counting outcomes.
WITH s AS (SELECT seller_id,order_id,SUM(price) AS sales FROM fact_items GROUP BY seller_id,order_id),
v AS (SELECT s.seller_id,COUNT(*) AS orders,ROUND(SUM(s.sales),2) AS revenue,
SUM(f.is_late) AS late_orders,ROUND(100*AVG(f.is_late),2) AS late_pct
FROM s JOIN fact_orders f ON s.order_id=f.order_id GROUP BY s.seller_id)
SELECT v.*,DENSE_RANK() OVER(ORDER BY revenue DESC) AS sales_rank FROM v ORDER BY sales_rank,seller_id;
