-- ============================================================================
-- Marketplace Metrics — Business Query Library (Q01–Q20)
-- Engine: MySQL 8 / MariaDB 11.8 (utf8mb4). Database: marketplace_metrics
-- Convention: every query is self-contained; results exported verbatim to
--             data/audit/query_results/Qxx.csv and cited by ID across the
--             dashboard, memo and verification ledger.
-- Revenue convention (Q-16): GMV = SUM(price + freight_value) on DELIVERED
--             orders unless the query states otherwise.
-- ============================================================================

-- @QUERY Q01
-- MODULE A (Revenue health)
-- QUESTION: How much revenue did the marketplace clear in the window?
-- USE: headline GMV in README/dashboard.
SELECT
    ROUND(SUM(price), 2)        AS gmv_price_brl,
    ROUND(SUM(freight_value),2) AS gmv_freight_brl,
    ROUND(SUM(price + freight_value), 2) AS gmv_total_brl,
    COUNT(*)                    AS delivered_items
FROM fact_order_items i
JOIN fact_orders o USING (order_id)
WHERE o.order_status = 'delivered';

-- @QUERY Q02
-- MODULE A
-- QUESTION: What is the average order value (AOV) for delivered orders?
SELECT
    ROUND(SUM(gmv_total) / COUNT(*), 2) AS aov_brl,
    COUNT(*)                            AS delivered_orders
FROM fact_orders
WHERE order_status = 'delivered';

-- @QUERY Q03
-- MODULE A
-- QUESTION: What is the monthly revenue trend and month-over-month growth?
SELECT
    d.yr_month,
    ROUND(SUM(f.gmv_total), 2) AS revenue_brl,
    COUNT(*)                   AS orders,
    ROUND(100 * (SUM(f.gmv_total) - LAG(SUM(f.gmv_total)) OVER (ORDER BY d.yr_month))
              / LAG(SUM(f.gmv_total)) OVER (ORDER BY d.yr_month), 2) AS mom_growth_pct
FROM fact_orders f
JOIN dim_dates d ON d.date_key = f.purchase_date_key
WHERE f.order_status = 'delivered'
GROUP BY d.yr_month
ORDER BY d.yr_month;

-- @QUERY Q04
-- MODULE A
-- QUESTION: How seasonal is demand across the calendar year?
SELECT
    d.mo,
    ROUND(AVG(m.revenue_brl), 2) AS avg_monthly_revenue_brl
FROM (
    SELECT purchase_date_key, SUM(gmv_total) AS revenue_brl
    FROM fact_orders WHERE order_status = 'delivered'
    GROUP BY purchase_date_key
) x
JOIN dim_dates d ON d.date_key = x.purchase_date_key
JOIN (
    SELECT d2.yr_month, SUM(f2.gmv_total) AS revenue_brl
    FROM fact_orders f2 JOIN dim_dates d2 ON d2.date_key = f2.purchase_date_key
    WHERE f2.order_status = 'delivered' AND d2.yr IN (2017, 2018)
    GROUP BY d2.yr_month
) m ON m.yr_month = d.yr_month
WHERE d.yr IN (2017, 2018)
GROUP BY d.mo ORDER BY d.mo;

-- @QUERY Q05
-- MODULE A
-- QUESTION: How do customers pay, and how far do they stretch installments?
SELECT
    p.payment_type,
    ROUND(SUM(p.payment_value), 2)      AS paid_brl,
    ROUND(100 * SUM(p.payment_value)
              / (SELECT SUM(p2.payment_value) FROM fact_order_payments p2
                 JOIN fact_orders o2 USING (order_id) WHERE o2.order_status = 'delivered'), 2) AS paid_share_pct,
    ROUND(AVG(p.payment_installments), 2) AS avg_installments,
    MAX(p.payment_installments)          AS max_installments
FROM fact_order_payments p
JOIN fact_orders o USING (order_id)
WHERE o.order_status = 'delivered'
GROUP BY p.payment_type
ORDER BY paid_brl DESC;

-- @QUERY Q06
-- MODULE B (Customers)
-- QUESTION: What share of customers ever order twice? (repeat customer rate)
-- NOTE: a person is customer_unique_id; each order carries a fresh customer_id
--       (Q-11), so the person-level order count must count DISTINCT customer_id.
SELECT
    COUNT(*)                                                    AS unique_customers,
    SUM(CASE WHEN orders_cnt > 1 THEN 1 ELSE 0 END)             AS repeat_customers,
    ROUND(100 * SUM(CASE WHEN orders_cnt > 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS repeat_rate_pct
FROM (
    SELECT c.customer_unique_id, COUNT(DISTINCT o.customer_id) AS orders_cnt
    FROM fact_orders o
    JOIN dim_customers c USING (customer_id)
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
) u;

-- @QUERY Q07
-- MODULE B
-- QUESTION: How much revenue comes from customers who ordered more than once?
SELECT
    ROUND(SUM(CASE WHEN rep.is_repeat = 1 THEN f.gmv_total ELSE 0 END), 2) AS repeat_revenue_brl,
    ROUND(SUM(f.gmv_total), 2)                                             AS total_revenue_brl,
    ROUND(100 * SUM(CASE WHEN rep.is_repeat = 1 THEN f.gmv_total ELSE 0 END) / SUM(f.gmv_total), 2) AS repeat_share_pct
FROM fact_orders f
JOIN (
    SELECT c.customer_id, MAX(u.cnt > 1) AS is_repeat
    FROM fact_orders fo
    JOIN dim_customers c USING (customer_id)
    JOIN (
        SELECT c2.customer_unique_id, COUNT(DISTINCT fo2.customer_id) AS cnt
        FROM fact_orders fo2
        JOIN dim_customers c2 USING (customer_id)
        WHERE fo2.order_status = 'delivered'
        GROUP BY c2.customer_unique_id
    ) u ON u.customer_unique_id = c.customer_unique_id
    GROUP BY c.customer_id
) rep USING (customer_id)
WHERE f.order_status = 'delivered';

-- @QUERY Q08
-- MODULE B
-- QUESTION: Do customers return in later months? (cohort retention matrix)
SELECT
    d0.yr_month                                AS cohort_month,
    TIMESTAMPDIFF(MONTH, d0.dt, d.dt)          AS months_since,
    COUNT(DISTINCT f.customer_id)              AS active_customers
FROM fact_orders f
JOIN dim_dates d ON d.date_key = f.purchase_date_key
JOIN dim_customers c USING (customer_id)
JOIN (
    SELECT fo.customer_id, MIN(fo.purchase_date_key) AS first_key
    FROM fact_orders fo
    WHERE fo.order_status = 'delivered'
    GROUP BY fo.customer_id
) firsts ON firsts.customer_id = f.customer_id
JOIN dim_dates d0 ON d0.date_key = firsts.first_key
WHERE f.order_status = 'delivered'
GROUP BY d0.yr_month, TIMESTAMPDIFF(MONTH, d0.dt, d.dt)
ORDER BY cohort_month, months_since;

-- @QUERY Q09
-- MODULE B / E
-- QUESTION: Where do the customers and the revenue sit? (top states)
SELECT
    c.state,
    COUNT(DISTINCT f.order_id)  AS orders,
    COUNT(DISTINCT c.customer_unique_id) AS customers,
    ROUND(SUM(f.gmv_total), 2)  AS revenue_brl,
    ROUND(100 * SUM(f.gmv_total) / (SELECT SUM(gmv_total) FROM fact_orders WHERE order_status='delivered'), 2) AS revenue_share_pct
FROM fact_orders f
JOIN dim_customers c USING (customer_id)
WHERE f.order_status = 'delivered'
GROUP BY c.state
ORDER BY revenue_brl DESC;

-- @QUERY Q10
-- MODULE B
-- QUESTION: How is customer lifetime spend distributed? (decile cuts)
WITH cs AS (
    SELECT c.customer_unique_id, SUM(f.gmv_total) AS spend
    FROM fact_orders f
    JOIN dim_customers c USING (customer_id)
    WHERE f.order_status = 'delivered'
    GROUP BY c.customer_unique_id
),
deciles AS (
    SELECT spend, NTILE(10) OVER (ORDER BY spend) AS spend_decile
    FROM cs
)
SELECT
    spend_decile,
    COUNT(*)              AS customers,
    ROUND(MIN(spend), 2)  AS min_spend_brl,
    ROUND(AVG(spend), 2)  AS avg_spend_brl,
    ROUND(MAX(spend), 2)  AS max_spend_brl,
    ROUND(SUM(spend), 2)  AS decile_spend_brl
FROM deciles
GROUP BY spend_decile
ORDER BY spend_decile;

-- @QUERY Q11
-- MODULE C (Operations)
-- QUESTION: What share of delivered orders arrive on or before the promised
--           date, and how does that move month to month?
SELECT
    d.yr_month,
    COUNT(*) AS delivered_orders,
    SUM(CASE WHEN f.delivered_on_time = 'Yes' THEN 1 ELSE 0 END) AS on_time,
    ROUND(100 * SUM(CASE WHEN f.delivered_on_time = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS on_time_pct
FROM fact_orders f
JOIN dim_dates d ON d.date_key = f.purchase_date_key
WHERE f.order_status = 'delivered' AND f.delivered_at IS NOT NULL AND f.estimated_at IS NOT NULL
GROUP BY d.yr_month
ORDER BY d.yr_month;

-- @QUERY Q12
-- MODULE C
-- QUESTION: How long do deliveries actually take, by customer region?
SELECT
    c.state,
    COUNT(*)                          AS orders,
    ROUND(AVG(f.delivery_days), 2)    AS avg_delivery_days,
    ROUND(AVG(f.est_days), 2)         AS avg_promised_days
FROM fact_orders f
JOIN dim_customers c USING (customer_id)
WHERE f.order_status = 'delivered' AND f.delivered_at IS NOT NULL
GROUP BY c.state
ORDER BY avg_delivery_days DESC;

-- @QUERY Q13
-- MODULE C / D
-- QUESTION: What does lateness do to review scores?
SELECT
    f.delivered_on_time,
    COUNT(*)                          AS orders,
    ROUND(AVG(f.review_score), 2)     AS avg_review_score,
    ROUND(100 * SUM(CASE WHEN f.review_score <= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS low_score_pct
FROM fact_orders f
WHERE f.order_status = 'delivered' AND f.delivered_at IS NOT NULL AND f.review_score IS NOT NULL
GROUP BY f.delivered_on_time;

-- @QUERY Q14
-- MODULE C
-- QUESTION: What does logistics cost relative to the basket, by customer state?
SELECT
    c.state,
    ROUND(SUM(f.freight_total) / SUM(f.price_total), 4) AS freight_to_price_ratio,
    SUM(f.freight_total)                                AS freight_brl
FROM fact_orders f
JOIN dim_customers c USING (customer_id)
WHERE f.order_status = 'delivered'
GROUP BY c.state
ORDER BY freight_to_price_ratio DESC;

-- @QUERY Q15
-- MODULE D (Products & reviews)
-- QUESTION: Which product categories earn the most, and how satisfied are
--           their buyers?
SELECT
    p.category_en,
    COUNT(DISTINCT i.order_id)        AS orders,
    ROUND(SUM(i.price + i.freight_value), 2) AS revenue_brl,
    ROUND(AVG(f.review_score), 2)     AS avg_review_score
FROM fact_order_items i
JOIN fact_orders f USING (order_id)
JOIN dim_products p USING (product_id)
WHERE f.order_status = 'delivered'
GROUP BY p.category_en
ORDER BY revenue_brl DESC
LIMIT 15;

-- @QUERY Q16
-- MODULE D
-- QUESTION: How are review scores distributed, split by delivery timeliness?
SELECT
    f.review_score,
    SUM(CASE WHEN f.delivered_on_time = 'Yes' THEN 1 ELSE 0 END) AS on_time_orders,
    SUM(CASE WHEN f.delivered_on_time = 'No'  THEN 1 ELSE 0 END) AS late_orders
FROM fact_orders f
WHERE f.order_status = 'delivered' AND f.delivered_at IS NOT NULL AND f.review_score IS NOT NULL
GROUP BY f.review_score
ORDER BY f.review_score DESC;

-- @QUERY Q17
-- MODULE D
-- QUESTION: Per category: volume, revenue and satisfaction together (the raw
--           material for the revenue-vs-satisfaction correlation).
SELECT
    p.category_en,
    COUNT(DISTINCT i.order_id)               AS orders,
    ROUND(SUM(i.price + i.freight_value), 2) AS revenue_brl,
    ROUND(AVG(f.review_score), 3)            AS avg_review_score
FROM fact_order_items i
JOIN fact_orders f USING (order_id)
JOIN dim_products p USING (product_id)
WHERE f.order_status = 'delivered' AND p.category_en IS NOT NULL
GROUP BY p.category_en
HAVING COUNT(DISTINCT i.order_id) >= 50
ORDER BY revenue_brl DESC;

-- @QUERY Q18
-- MODULE E (Sellers & geography)
-- QUESTION: How concentrated is revenue among sellers? (decile cut)
SELECT
    seller_decile,
    COUNT(*) AS sellers,
    ROUND(SUM(dec_rev), 2) AS revenue_brl,
    ROUND(100 * SUM(dec_rev) / SUM(SUM(dec_rev)) OVER (), 2) AS revenue_share_pct
FROM (
    SELECT s.seller_id,
           NTILE(10) OVER (ORDER BY seller_rev.rev) AS seller_decile,
           seller_rev.rev AS dec_rev
    FROM (
        SELECT i.seller_id, SUM(i.price + i.freight_value) AS rev
        FROM fact_order_items i
        JOIN fact_orders f USING (order_id)
        WHERE f.order_status = 'delivered'
        GROUP BY i.seller_id
    ) seller_rev
    JOIN dim_sellers s USING (seller_id)
) t
GROUP BY seller_decile
ORDER BY seller_decile;

-- @QUERY Q19
-- MODULE E
-- QUESTION: Where do sellers sit, and how much revenue flows through each state?
SELECT
    s.state,
    COUNT(DISTINCT s.seller_id) AS sellers,
    ROUND(SUM(i.price + i.freight_value), 2) AS revenue_brl,
    ROUND(100 * SUM(i.price + i.freight_value)
              / (SELECT SUM(price + freight_value) FROM fact_order_items i2
                 JOIN fact_orders f2 USING (order_id) WHERE f2.order_status='delivered'), 2) AS revenue_share_pct
FROM fact_order_items i
JOIN fact_orders f USING (order_id)
JOIN dim_sellers s USING (seller_id)
WHERE f.order_status = 'delivered'
GROUP BY s.state
ORDER BY revenue_brl DESC;

-- @QUERY Q20
-- MODULE C
-- QUESTION: How generous is the delivery promise? (share arriving early, avg
--           buffer between promise and reality)
SELECT
    COUNT(*) AS delivered_orders,
    ROUND(100 * SUM(CASE WHEN f.delay_days < 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS arrived_early_pct,
    ROUND(100 * SUM(CASE WHEN f.delay_days = 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS arrived_on_day_pct,
    ROUND(AVG(f.est_days - f.delivery_days), 2) AS avg_promise_buffer_days
FROM fact_orders f
WHERE f.order_status = 'delivered' AND f.delivered_at IS NOT NULL AND f.estimated_at IS NOT NULL;
