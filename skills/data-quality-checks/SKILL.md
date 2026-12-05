---
name: data-quality-checks
description: Catalog of data quality checks (uniqueness, not null, referential integrity, accepted values, freshness, volume, reconciliation, SCD2 integrity) with ready-to-use SQL and dbt examples. Use when adding validations to a table or model, or reviewing whether existing checks are enough.
---

# Data Quality Checks

## When to use

- A table or model has no tests, or only `not_null` on the id.
- Choosing where a check should run and whether it should block the pipeline.
- Investigating why bad data reached consumers.

## Severity

- **error**: stop the pipeline; publishing this data would be wrong (duplicate keys, broken grain, empty load).
- **warn**: alert and continue; the data is usable but suspicious (volume slightly off, rare unknown values).

## Checks

Each check is written as "query returns failing rows": zero rows means pass.

### Uniqueness of the business key
```sql
SELECT order_id, COUNT(*) AS n
FROM silver.orders
GROUP BY order_id
HAVING COUNT(*) > 1;
```

### Not null on required columns
```sql
SELECT * FROM silver.orders
WHERE order_id IS NULL OR customer_id IS NULL OR order_ts IS NULL;
```

### Referential integrity
```sql
SELECT f.customer_id
FROM gold.fct_orders f
LEFT JOIN gold.dim_customer d ON f.customer_id = d.customer_id
WHERE d.customer_id IS NULL;
```

### Accepted values and ranges
```sql
SELECT * FROM silver.orders
WHERE status NOT IN ('created', 'paid', 'shipped', 'cancelled')
   OR amount < 0
   OR order_ts > current_timestamp();
```

### Freshness
```sql
SELECT max(_ingested_at) AS last_load
FROM bronze.orders_raw
HAVING max(_ingested_at) < current_timestamp() - INTERVAL 6 HOURS;
```

### Volume compared with recent loads
```sql
WITH daily AS (
  SELECT order_date, COUNT(*) AS n FROM silver.orders
  WHERE order_date >= current_date() - 8 GROUP BY order_date
)
SELECT * FROM daily
WHERE order_date = current_date() - 1
  AND n < 0.5 * (SELECT avg(n) FROM daily WHERE order_date < current_date() - 1);
```

### Reconciliation between layers
```sql
SELECT b.cnt AS bronze_rows, s.cnt AS silver_rows
FROM (SELECT COUNT(DISTINCT order_id) cnt FROM bronze.orders_raw WHERE load_date = :d) b,
     (SELECT COUNT(*) cnt FROM silver.orders WHERE load_date = :d) s
WHERE b.cnt <> s.cnt;
```

### SCD2 integrity
```sql
SELECT customer_id FROM silver.customers_history
WHERE is_current GROUP BY customer_id HAVING COUNT(*) <> 1;
```

## dbt equivalents

```yaml
models:
  - name: fct_orders
    columns:
      - name: order_id
        tests: [unique, not_null]
      - name: customer_id
        tests:
          - not_null
          - relationships:
              to: ref('dim_customer')
              field: customer_id
      - name: status
        tests:
          - accepted_values:
              values: ['created', 'paid', 'shipped', 'cancelled']
              config: {severity: warn}
```

## Delta constraints

Cheap, enforced on every write:

```sql
ALTER TABLE silver.orders ALTER COLUMN order_id SET NOT NULL;
ALTER TABLE silver.orders ADD CONSTRAINT positive_amount CHECK (amount >= 0);
```

## Anti-patterns

- **Only testing the surrogate id**: the business key can still be duplicated.
- **Checks that only count**: store failing rows so someone can investigate.
- **Every check as error**: alert fatigue leads to people disabling checks.
- **Checking gold only**: problems are cheaper to catch and explain in silver.

## Checklist

- [ ] Grain and business key documented and tested for uniqueness.
- [ ] Required columns not null.
- [ ] Foreign keys tested against dimensions.
- [ ] Freshness and volume monitored.
- [ ] Each check has a severity and an owner.

## References

- dbt data tests: https://docs.getdbt.com/docs/build/data-tests
- Delta constraints: https://docs.databricks.com/aws/en/tables/constraints
