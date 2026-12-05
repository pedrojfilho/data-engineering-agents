---
name: medallion-architecture
description: Reference for the medallion (bronze / silver / gold) lakehouse architecture on any platform - what belongs in each layer, common variants (landing, raw/staging/marts, platinum or semantic layer), how layers map to dbt, Data Vault, dimensional models and data products, naming on Databricks, BigQuery and Snowflake, and layer anti-patterns. Use when designing a pipeline, deciding where logic belongs, or reviewing layer responsibilities.
---

# Medallion Architecture

## When to use

- Designing where data lands and how it flows.
- Deciding in which layer a cleaning rule, join or aggregation belongs.
- Reviewing a pipeline or dbt project that mixes responsibilities across layers.

## The layers

| Layer | Purpose | Typical content | Load pattern |
|---|---|---|---|
| **Bronze** | Raw, replayable history | Source data as received, plus ingestion metadata | Append-only |
| **Silver** | Clean, conformed, integrated | Typed columns, business keys, deduplicated rows, history (SCD2 or Data Vault) | MERGE / incremental |
| **Gold** | Business-ready | Facts, dimensions, aggregates, OBTs, feature tables, data product output ports | MERGE or partition overwrite |

### Bronze
- Keep data as close to the source as possible; no filters, no dropped columns.
- Add metadata: `_ingested_at`, `_source_file` or source system and offset, `_batch_id`.
- Append-only, so later layers can be rebuilt by replaying bronze.
- Keep raw types as strings when the source schema is unreliable; type them in silver.

### Silver
- A documented grain and business key per table.
- Cast types, standardize names (`snake_case`), trim and normalize values, convert to UTC.
- Deduplicate on the business key with a reliable ordering column.
- Integrate sources (conformed keys); keep history where needed.
- Run quality checks here; quarantine bad rows instead of dropping them silently.

### Gold
- Model for consumption: star schemas, OBTs, aggregates, metrics.
- Business naming that analysts understand.
- The only layer exposed to BI tools, other domains and broad audiences.

## Common variants

| Variant | What it adds |
|---|---|
| **Landing zone** before bronze | Files as delivered (CSV, JSON, Parquet) in storage, before being loaded to tables |
| **raw / staging / intermediate / marts** | The dbt naming of the same idea |
| **Platinum or semantic layer** after gold | Metrics definitions (dbt Semantic Layer, Databricks metric views, Looker) so KPIs are defined once |
| **Sandbox / lab** | Exploration area, never read by production pipelines |

The names matter less than the rules: replayable raw history, one place for cleaning and integration, one place for business logic, and a clear consumer-facing layer.

## Mapping to other approaches

| Medallion | dbt | Data Vault | Dimensional | Data products |
|---|---|---|---|---|
| Bronze | sources | staging (hard rules, hash keys) | – | internal |
| Silver | staging + intermediate | raw vault + business vault | 3NF / integrated entities | internal |
| Gold | marts | information marts, PIT, bridges | facts and dimensions, OBT | output ports |

## Naming per platform

Keep the environment in the top-level container, never inside table names, so code is identical across environments.

| Platform | Pattern | Example |
|---|---|---|
| Databricks Unity Catalog | `<catalog>.<schema>.<table>` | `prod_sales.silver.orders` |
| BigQuery | `<project>.<dataset>.<table>` | `acme-sales-prod.silver.orders` |
| Snowflake | `<database>.<schema>.<table>` | `SALES_PROD.SILVER.ORDERS` |

Alternatives: one schema/dataset per layer (`silver`), or per domain and layer (`sales_silver`). Pick one and apply it everywhere.

## Anti-patterns

- **Business logic in bronze**: filtering or transforming on ingestion makes raw history unreplayable.
- **Gold reading bronze**: skipping silver duplicates cleaning logic in many places.
- **Silver without a declared grain**: duplicates downstream and inflated metrics.
- **Overwriting bronze**: loses the ability to reprocess after a bug.
- **BI or other domains reading silver**: internal tables become accidental contracts.
- **Metrics defined in every dashboard**: several versions of the same KPI; use a semantic layer.
- **Environment in table names** (`orders_prod`): forces code changes between environments.

## Checklist

- [ ] Bronze is append-only, replayable and has ingestion metadata.
- [ ] Every silver table has a documented grain and business key.
- [ ] Quality checks run before data reaches gold.
- [ ] Gold is the only layer exposed to consumers.
- [ ] Environment lives in the catalog, project or database name.
- [ ] Layer rules are written down and the same in every domain.

## References

- Databricks, medallion lakehouse architecture: https://docs.databricks.com/aws/en/lakehouse/medallion
- dbt, how we structure our projects: https://docs.getdbt.com/best-practices/how-we-structure/1-guide-overview
