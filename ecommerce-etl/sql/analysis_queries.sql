-- Business analysis queries.
-- Only 'Completed' orders count as revenue (cancelled / returned are excluded).
-- The "-- name:" lines are used by src/analysis.py to split this file. Keep them.

-- name: total_revenue
SELECT
    COUNT(*)                                   AS total_orders,
    SUM(quantity)                              AS units_sold,
    ROUND(SUM(total_amount), 2)                AS total_revenue,
    ROUND(AVG(total_amount), 2)                AS avg_order_value
FROM sales
WHERE status = 'Completed';

-- name: monthly_sales
SELECT
    order_month,
    COUNT(*)                    AS orders,
    ROUND(SUM(total_amount), 2) AS revenue
FROM sales
WHERE status = 'Completed'
GROUP BY order_month
ORDER BY order_month;

-- name: top_products
SELECT
    p.product_name,
    p.category,
    SUM(s.quantity)             AS units_sold,
    ROUND(SUM(s.total_amount), 2) AS revenue
FROM sales s
JOIN products p ON p.product_id = s.product_id
WHERE s.status = 'Completed'
GROUP BY p.product_name, p.category
ORDER BY units_sold DESC, revenue DESC
LIMIT 10;

-- name: top_customers
SELECT
    c.customer_id,
    c.name,
    c.country,
    COUNT(*)                      AS orders,
    ROUND(SUM(s.total_amount), 2) AS total_spent
FROM sales s
JOIN customers c ON c.customer_id = s.customer_id
WHERE s.status = 'Completed'
GROUP BY c.customer_id, c.name, c.country
ORDER BY total_spent DESC
LIMIT 10;

-- name: category_revenue
SELECT
    p.category,
    COUNT(*)                      AS orders,
    ROUND(SUM(s.total_amount), 2) AS revenue,
    -- window function: each category's share of the grand total
    ROUND(100 * SUM(s.total_amount) / SUM(SUM(s.total_amount)) OVER (), 2) AS revenue_share_pct
FROM sales s
JOIN products p ON p.product_id = s.product_id
WHERE s.status = 'Completed'
GROUP BY p.category
ORDER BY revenue DESC;
