-- Orders, revenue and average order value from the orders mart.
SELECT
    COUNT(*)                                   AS orders,
    ROUND(SUM(order_value), 2)                 AS revenue,
    ROUND(SAFE_DIVIDE(SUM(order_value), COUNT(*)), 2) AS average_order_value
FROM {{ ref('fct_orders') }}
