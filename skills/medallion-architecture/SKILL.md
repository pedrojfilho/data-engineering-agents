---
name: medallion-architecture
description: Reference for the bronze / silver / gold (medallion) lakehouse architecture - what belongs in each layer, naming, and common mistakes. Use when designing a new pipeline, deciding where a transformation belongs, or reviewing layer responsibilities.
---

# Medallion Architecture

## When to use

- Designing where data lands and how it flows through the lakehouse.
- Deciding in which layer a cleaning rule, join or aggregation belongs.
- Reviewing a pipeline that mixes responsibilities across layers.

## The layers

| Layer | Purpose | Typical content | Load pattern |
|---|---|---|---|
| **Bronze** | Raw, replayable history | Source data as received, plus ingestion metadata | Append-only |
| **Silver** | Clean, conformed, deduplicated | Typed columns, business keys, deduplicated rows, SCD history | MERGE / incremental |
| **Gold** | Business-ready | Facts, dimensions, aggregates, feature tables | MERGE or partition overwrite |

### Bronze
- Keep data as close to the source as possible; do not drop columns or filter rows.
- Add metadata: `_ingested_at`, `_source_file` (or source system and offset), `_batch_id`.
- Append-only, so any later layer can be rebuilt by replaying bronze.
- Store raw types as strings when the source schema is unreliable; type them in silver.

### Silver
- One row per business entity version at a documented grain.
- Cast types, standardize names (`snake_case`), trim and normalize values, convert to UTC.
- Deduplicate on the business key, keeping the latest record by a reliable ordering column.
- Apply quality checks here; quarantine bad rows instead of dropping them silently.

### Gold
- Model for consumption: star schema, wide tables, aggregates, KPIs.
- Business logic and naming that analysts understand.
- Only gold is exposed to BI tools and broad audiences.

## Naming

```
<catalog per environment>.<layer or domain>.<table>
dev_sales.bronze.orders_raw
prod_sales.silver.orders
prod_sales.gold.fct_orders
prod_sales.gold.dim_customer
```

Keep the environment in the catalog name, never inside table names, so code is identical across environments.

## Anti-patterns

- **Business logic in bronze**: filtering or transforming on ingestion makes the raw history unreplayable.
- **Gold reading bronze**: skipping silver duplicates cleaning logic in many gold tables.
- **Silver without a declared grain**: leads to duplicates downstream and inflated metrics.
- **Overwriting bronze**: loses the ability to reprocess after a bug.
- **One giant "silver" notebook**: split by entity so each table has its own owner, checks and SLA.

## Checklist

- [ ] Bronze is append-only and has ingestion metadata.
- [ ] Every silver table has a documented grain and business key.
- [ ] Quality checks run before data is promoted to gold.
- [ ] Gold is the only layer exposed to BI and broad audiences.
- [ ] Environment lives in the catalog, not in table names.

## References

- Databricks: What is the medallion lakehouse architecture? https://docs.databricks.com/aws/en/lakehouse/medallion
