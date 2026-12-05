INSERT INTO raw_vault.hub_customer (hk_customer, customer_number, country_code, load_ts, record_source)
WITH staged AS (
  SELECT
    TO_HEX(MD5(CONCAT(
      UPPER(TRIM(customer_number)), '||', UPPER(TRIM(country_code))
    ))) AS hk_customer,
    customer_number,
    country_code
  FROM staging.crm_customers
)
SELECT DISTINCT
  s.hk_customer,
  s.customer_number,
  s.country_code,
  CURRENT_TIMESTAMP() AS load_ts,
  'crm' AS record_source
FROM staged s
WHERE NOT EXISTS (
  SELECT 1
  FROM raw_vault.hub_customer h
  WHERE h.hk_customer = s.hk_customer
);
