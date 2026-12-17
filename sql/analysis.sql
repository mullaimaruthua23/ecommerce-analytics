-- ============================================================
-- OLIST E-COMMERCE ANALYTICS
-- Q1–Q8: BUSINESS ANALYSIS
-- ============================================================


-- Q1: Overall order and revenue KPIs
SELECT
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(
        SUM(revenue) / COUNT(DISTINCT order_id), 2
    ) AS average_order_value
FROM fact_orders;


-- Q2: Revenue by month
SELECT
    order_month,
    ROUND(SUM(revenue), 2) AS monthly_revenue
FROM fact_orders
GROUP BY order_month
ORDER BY order_month;


-- Q3: Month-over-month revenue growth using LAG
WITH monthly_sales AS (
    SELECT
        order_month,
        SUM(revenue) AS monthly_revenue
    FROM fact_orders
    GROUP BY order_month
), previous AS (
    SELECT order_month, monthly_revenue,
           LAG(monthly_revenue) OVER (ORDER BY order_month) AS prior_sales,
           LAG(order_month) OVER (ORDER BY order_month) AS prior_month
    FROM monthly_sales
)
SELECT order_month, ROUND(monthly_revenue, 2) AS monthly_revenue,
       CASE WHEN (SUBSTR(order_month, 1, 4) - SUBSTR(prior_month, 1, 4)) * 12
                 + SUBSTR(order_month, 6, 2) - SUBSTR(prior_month, 6, 2) = 1
            THEN ROUND(100.0 * (monthly_revenue - prior_sales) / NULLIF(prior_sales, 0), 2)
       END AS mom_growth_pct
FROM previous
ORDER BY order_month;


-- Q4: Top 10 product categories by revenue
SELECT
    category,
    ROUND(SUM(price), 2) AS total_revenue
FROM fact_items
GROUP BY category
ORDER BY total_revenue DESC
LIMIT 10;


-- Q5: Late delivery percentage by state
SELECT
    customer_state,
    COUNT(*) AS total_orders,
    SUM(is_late) AS late_orders,
    ROUND(AVG(is_late) * 100, 2) AS late_delivery_pct
FROM fact_orders
WHERE is_late IS NOT NULL
GROUP BY customer_state
ORDER BY late_delivery_pct DESC;


-- Q6: Average review score — late vs on-time delivery
SELECT
    CASE
        WHEN is_late = 1 THEN 'Late'
        ELSE 'On-Time'
    END AS delivery_status,
    COUNT(*) AS total_orders,
    ROUND(AVG(review_score), 2) AS average_review_score
FROM fact_orders
WHERE review_score IS NOT NULL AND is_late IS NOT NULL
GROUP BY is_late
ORDER BY is_late;


-- Q7: Top 5 products per category by revenue
WITH product_revenue AS (
    SELECT
        category,
        product_id,
        ROUND(SUM(price), 2) AS total_revenue
    FROM fact_items
    GROUP BY category, product_id
),
ranked_products AS (
    SELECT
        category,
        product_id,
        total_revenue,
        RANK() OVER (
            PARTITION BY category
            ORDER BY total_revenue DESC
        ) AS product_rank
    FROM product_revenue
)
SELECT
    category,
    product_id,
    total_revenue,
    product_rank
FROM ranked_products
WHERE product_rank <= 5
ORDER BY category, product_rank, product_id;


-- Q8: Revenue by RFM customer segment
SELECT
    segment,
    COUNT(*) AS customers,
    ROUND(SUM(monetary), 2) AS total_revenue,
    ROUND(AVG(monetary), 2) AS average_customer_revenue
FROM rfm
GROUP BY segment
ORDER BY total_revenue DESC;
