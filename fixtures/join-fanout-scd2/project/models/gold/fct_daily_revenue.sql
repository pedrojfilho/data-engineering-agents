-- Daily revenue per customer segment and product category.
CREATE OR REPLACE TABLE gold.fct_daily_revenue AS
SELECT
    o.order_date,
    c.segment,
    p.category,
    COUNT(DISTINCT o.order_id)        AS orders,
    SUM(oi.quantity * oi.unit_price)  AS gross_revenue,
    SUM(pay.amount)                   AS paid_amount,
    SUM(r.refund_amount)              AS refunded_amount
FROM silver.orders o
JOIN silver.order_items oi
  ON oi.order_id = o.order_id
LEFT JOIN silver.payments pay
  ON pay.order_id = o.order_id
LEFT JOIN gold.dim_customer c
  ON c.customer_id = o.customer_id
LEFT JOIN gold.dim_product p
  ON p.product_id = oi.product_id
LEFT JOIN silver.refunds r
  ON r.order_id = o.order_id
WHERE o.status <> 'cancelled'
  AND r.refund_status = 'approved'
GROUP BY o.order_date, c.segment, p.category;
