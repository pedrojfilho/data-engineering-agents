---
name: join-integrity
description: How to detect and prevent join problems - fan-out and duplicated rows, many-to-many and chasm traps, orphans and lost rows, null and blank keys, type and format mismatches, LEFT JOIN turned into INNER, SCD2 joins without validity ranges, UNNEST fan-out, skewed keys - with validation queries for Databricks, BigQuery and Snowflake and dbt tests. Use when writing, reviewing or debugging any query or model with joins, or when totals look inflated or rows are missing.
---

# Join Integrity

## When to use

- Totals are higher than expected (fan-out) or rows are missing (lost joins).
- Reviewing a model or query with several joins.
- Before trusting a new join between two sources.

## Declare the cardinality first

For every join, write down the expected relationship and test it:

| Relationship | Means | Must be true |
|---|---|---|
| N:1 | Many facts to one dimension row | Right side unique on the key |
| 1:1 | One to one | Both sides unique on the key |
| 1:N | One header to many lines | Aggregate the N side before joining if the output grain is the 1 side |
| N:M | Many to many | Needs a bridge table or aggregation; never join directly |

## Validation queries

Replace table and key names. These run on Databricks, BigQuery and Snowflake unless noted.

### Is the "one" side unique?
```sql
SELECT customer_id, COUNT(*) AS n
FROM dim_customer
GROUP BY customer_id
HAVING COUNT(*) > 1;
```

### Did the join change the row count?
```sql
SELECT
  (SELECT COUNT(*) FROM fct_orders) AS rows_before,
  (SELECT COUNT(*) FROM fct_orders f
     LEFT JOIN dim_customer d ON f.customer_id = d.customer_id) AS rows_after;
```
For an N:1 left join, `rows_after` must equal `rows_before`.

### Orphans (facts without a dimension row)
```sql
SELECT COUNT(*) AS orphans,
       COUNT(*) * 1.0 / (SELECT COUNT(*) FROM fct_orders) AS orphan_rate
FROM fct_orders f
LEFT JOIN dim_customer d ON f.customer_id = d.customer_id
WHERE d.customer_id IS NULL;
```

### Null and blank keys
```sql
SELECT
  SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END)        AS null_keys,
  SUM(CASE WHEN TRIM(customer_id) = '' THEN 1 ELSE 0 END)     AS blank_keys
FROM fct_orders;
```

### Format mismatches (leading zeros, case, spaces)
```sql
SELECT f.customer_id
FROM fct_orders f
LEFT JOIN dim_customer d ON f.customer_id = d.customer_id
WHERE d.customer_id IS NULL
  AND EXISTS (SELECT 1 FROM dim_customer d2
              WHERE UPPER(TRIM(d2.customer_id)) = UPPER(TRIM(f.customer_id)));
```
Rows returned here would match after normalization: fix the keys in silver.

## Pitfalls

| Pitfall | Symptom | Fix |
|---|---|---|
| **Fan-out**: right side not unique | Sums inflated | Deduplicate or aggregate the right side; test uniqueness |
| **Chasm trap**: two 1:N joins from the same parent (orders → payments, orders → shipments) | Each payment repeated per shipment | Aggregate each child to the parent grain, then join |
| **Many-to-many** without bridge | Explosive row counts | Bridge table with allocation weights |
| **NULL keys** | Rows silently lost in inner joins; `NULL = NULL` is not true | Unknown member, or null-safe equality when intended: `<=>` (Databricks), `IS NOT DISTINCT FROM` (BigQuery, Snowflake, Databricks) |
| **Type mismatch** (`'00123'` vs `123`) | Implicit casts drop leading zeros or fail | Cast both sides to the same type in silver |
| **Case / whitespace** | Orphans that "look" equal | `UPPER(TRIM(...))` once, in silver |
| **Filter on the right table in WHERE** | LEFT JOIN behaves as INNER | Move the condition into `ON` |
| **SCD2 joined on key only** | Each fact repeated per version | Join with `event_ts >= valid_from AND event_ts < valid_to` |
| **Overlapping SCD2 intervals** | Duplicates even with interval join | Test for overlaps per key |
| **UNNEST / explode** (BigQuery `CROSS JOIN UNNEST`, Spark `explode`) | Parent rows multiplied; parents with empty arrays disappear | Aggregate after unnesting; use `LEFT JOIN UNNEST` or `explode_outer` to keep parents |
| **Time zone or date vs timestamp** | Rows near midnight join to the wrong day | Convert to the same type and zone first |
| **`DISTINCT` to "fix" duplicates** | Hides the real fan-out; wrong when rows legitimately repeat | Find and fix the non-unique side |
| **Skewed keys** (nulls, `-1`, defaults) in Spark | One task runs for hours | Filter or salt hot keys; enable AQE skew join |

## dbt tests

```yaml
models:
  - name: fct_orders
    data_tests:
      - dbt_utils.unique_combination_of_columns:
          combination_of_columns: [order_id, order_line]
    columns:
      - name: customer_id
        data_tests:
          - relationships: {to: ref('dim_customer'), field: customer_id}
```

`dbt_utils.equal_rowcount` and `dbt_expectations.expect_table_row_count_to_equal_other_table` compare row counts before and after a join step.

## Checklist

- [ ] Expected cardinality written for every join.
- [ ] "One" sides tested for uniqueness.
- [ ] Row counts before and after joins compared.
- [ ] Orphans counted and handled (unknown member or quarantine).
- [ ] Keys normalized (type, case, whitespace) in silver.
- [ ] No `DISTINCT` used to hide duplicates.

## References

- dbt_utils tests: https://github.com/dbt-labs/dbt-utils
