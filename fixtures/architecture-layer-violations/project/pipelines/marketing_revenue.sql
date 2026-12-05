CREATE OR REPLACE TABLE gold.marketing.campaign_revenue AS
SELECT
  c.campaign_id,
  c.campaign_name,
  CAST(o.order_ts AS DATE)            AS order_date,
  COUNT(DISTINCT o.order_id)          AS orders,
  SUM(ol.quantity * ol.unit_price)    AS revenue
FROM bronze.marketing.shop_orders AS o
JOIN bronze.marketing.shop_orders AS ol
  ON ol.order_id = o.order_id
 AND ol.record_type = 'line'
JOIN silver.crm.campaigns AS c
  ON o.utm_campaign = c.utm_code
WHERE o.record_type = 'order'
  AND o.status <> 'cancelled'
GROUP BY c.campaign_id, c.campaign_name, CAST(o.order_ts AS DATE);
