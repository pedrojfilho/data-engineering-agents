---
name: environment-comparison
description: How to compare tables between environments (QA vs PROD, old vs new pipeline, before vs after a change) - schema diff, row counts, key-level differences, aggregates per day to find history gaps, freshness, Delta and time-travel history - batch validation of many tables, and classifying expected differences vs real problems in a report. Use when validating an ingestion or migration, promoting to PROD, or explaining why two environments differ.
---

# Environment Comparison

## When to use

- Validating that an ingestion or migration produced the expected result.
- Checking QA against PROD before or after a release.
- Explaining differences between two versions of a table.

## Order of checks

Cheap to expensive; stop when the cause is clear:

1. **Existence and schema**: same columns, same types.
2. **Freshness**: latest load timestamp on each side.
3. **Volume**: total rows and rows per day.
4. **Keys**: keys missing on either side, duplicates on either side.
5. **Values**: aggregates per day or per segment; row-level diff only where needed.
6. **History**: table history explains gaps (overwrites, restores, failed loads).

## Queries (Databricks, both catalogs in the same metastore)

### Schema diff
```sql
SELECT coalesce(a.column_name, b.column_name) AS column_name,
       a.data_type AS qa_type, b.data_type AS prod_type
FROM (SELECT column_name, data_type FROM qa_sales.information_schema.columns
      WHERE table_schema = 'silver' AND table_name = 'orders') a
FULL OUTER JOIN
     (SELECT column_name, data_type FROM prod_sales.information_schema.columns
      WHERE table_schema = 'silver' AND table_name = 'orders') b
  ON a.column_name = b.column_name
WHERE a.column_name IS NULL OR b.column_name IS NULL OR a.data_type <> b.data_type;
```

### Rows per day (finds history gaps)
```sql
WITH a AS (SELECT CAST(order_ts AS DATE) AS d, COUNT(*) AS n FROM qa_sales.silver.orders GROUP BY 1),
     b AS (SELECT CAST(order_ts AS DATE) AS d, COUNT(*) AS n FROM prod_sales.silver.orders GROUP BY 1)
SELECT coalesce(a.d, b.d) AS day, a.n AS qa_rows, b.n AS prod_rows
FROM a FULL OUTER JOIN b ON a.d = b.d
WHERE coalesce(a.n, 0) <> coalesce(b.n, 0)
ORDER BY day;
```

### Keys missing on either side
```sql
SELECT 'only_in_qa' AS side, COUNT(*) AS keys FROM (
  SELECT order_id FROM qa_sales.silver.orders EXCEPT SELECT order_id FROM prod_sales.silver.orders)
UNION ALL
SELECT 'only_in_prod', COUNT(*) FROM (
  SELECT order_id FROM prod_sales.silver.orders EXCEPT SELECT order_id FROM qa_sales.silver.orders);
```

### Freshness and history
```sql
SELECT 'qa' AS env, max(_ingested_at) AS last_load FROM qa_sales.silver.orders
UNION ALL
SELECT 'prod', max(_ingested_at) FROM prod_sales.silver.orders;

DESCRIBE HISTORY qa_sales.silver.orders LIMIT 20;   -- operation, timestamp, operationMetrics
```

An overwrite or `CREATE OR REPLACE` in the history often explains missing old data. Time travel (`VERSION AS OF`, `TIMESTAMP AS OF`) lets you compare with an earlier state.

### Other platforms
- **BigQuery**: `` `project.dataset.INFORMATION_SCHEMA.COLUMNS` `` for schemas; cross-project queries work if the identity can read both; `FOR SYSTEM_TIME AS OF` for earlier states.
- **Snowflake**: `database.INFORMATION_SCHEMA.COLUMNS`; `AT(TIMESTAMP => ...)` for earlier states.
- **Different metastores, projects or accounts** that cannot be joined: compute the same aggregates (counts per day, key counts, sums) on each side and compare the results instead of rows.

## Many tables at once (Databricks notebook)

```python
tables = ["silver.orders", "silver.customers", "silver.payments"]
rows = []
for t in tables:
    a, b = f"qa_sales.{t}", f"prod_sales.{t}"
    r = spark.sql(f"""
        SELECT (SELECT COUNT(*) FROM {a}) AS qa_rows,
               (SELECT COUNT(*) FROM {b}) AS prod_rows,
               (SELECT MAX(_ingested_at) FROM {a}) AS qa_last,
               (SELECT MAX(_ingested_at) FROM {b}) AS prod_last
    """).first()
    rows.append((t, *r))

spark.createDataFrame(
    rows, "table STRING, qa_rows LONG, prod_rows LONG, qa_last TIMESTAMP, prod_last TIMESTAMP"
).display()
```

## Classify every difference

| Expected difference (explain, no action) | Real problem (needs action) |
|---|---|
| QA loaded at a different time or with a shorter history window by design | History missing for a period that should exist |
| QA uses masked, sampled or synthetic data | Schema drift not caused by a planned change |
| A planned change is deployed in QA but not yet in PROD | Duplicated keys or keys missing without reason |
| Reference data maintained separately per environment | Table stale beyond its SLA |

## Report format

```
Scope: 12 silver tables, QA vs PROD, compared on 2026-03-02
Summary: 8 match, 3 minor differences (expected), 1 problem

| Table | Status | Finding | Classification | Action |
|---|---|---|---|---|
| silver.orders | ✅ match | - | - | - |
| silver.payments | ⚠️ difference | QA has 2 fewer days (loaded later) | expected | none |
| silver.customers | ❌ problem | no rows before 2025-06 in QA; overwrite in history v42 | real | backfill QA from 2024-01 |
```

## Checklist

- [ ] Schema, freshness, volume and keys compared for every table in scope.
- [ ] History checked for tables with gaps.
- [ ] Every difference classified as expected or real, with the reason.
- [ ] Report lists actions and owners for real problems.

## References

- Delta table history: https://docs.databricks.com/aws/en/delta/history
