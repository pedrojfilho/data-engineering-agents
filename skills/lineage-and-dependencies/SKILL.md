---
name: lineage-and-dependencies
description: How to trace lineage and validate dependencies so pipelines run in the right order - upstream and downstream discovery with dbt, Unity Catalog lineage system tables, Delta history, BigQuery INFORMATION_SCHEMA.JOBS and Dataplex, Snowflake ACCESS_HISTORY, OpenLineage for Airflow, building a dependency map, checking orchestration order against data dependencies, and impact analysis before changes. Use before changing a table, model or job, when data is missing or stale downstream, or when validating orchestration.
---

# Lineage and Dependencies

## When to use

- Before changing a table, column, model or job: who will be affected?
- Data is stale or missing downstream: which upstream did not run, or ran late?
- Validating that the orchestration order matches the real data dependencies.

## Build a dependency map

For the pipeline in scope, fill this table from code and lineage sources:

| Table | Produced by (job / DAG / model) | Schedule or trigger | Read by | Freshness SLA |
|---|---|---|---|---|
| silver.orders | DAG `sales__silver_orders` → job `silver_orders` | 05:00 daily | `fct_orders`, `int_orders__payments` | 06:00 |
| gold.fct_orders | dbt model `fct_orders` | after silver.orders | Sales dashboard | 07:00 |

Then check:
- Every table **read** has a **producer** that runs (or triggers) before its consumers.
- No table has two producers writing the same rows.
- No dependency relies only on time offsets.
- No cycles across DAGs or jobs.

## Lineage sources

### dbt
```bash
dbt ls --select +fct_orders          # everything upstream
dbt ls --select fct_orders+          # everything downstream
dbt ls --select fct_orders+ --resource-type exposure   # dashboards and apps that depend on it
```
`target/manifest.json` holds the full graph (`depends_on` per node).

### Databricks Unity Catalog
```sql
-- who writes into this table, and from which sources (last 30 days)
SELECT source_table_full_name, entity_type, entity_id, max(event_time) AS last_seen
FROM system.access.table_lineage
WHERE target_table_full_name = 'prod_sales.gold.fct_orders'
  AND event_date >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL;

-- who reads from this table
SELECT target_table_full_name, entity_type, entity_id, max(event_time) AS last_seen
FROM system.access.table_lineage
WHERE source_table_full_name = 'prod_sales.silver.orders'
  AND event_date >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL;
```
`system.access.column_lineage` gives the same at column level. `DESCRIBE HISTORY <table>` shows every write with its operation, user and job, useful to see which job last wrote and when.

### BigQuery
```sql
SELECT destination_table.dataset_id, destination_table.table_id,
       ref.dataset_id AS source_dataset, ref.table_id AS source_table,
       COUNT(*) AS jobs, MAX(creation_time) AS last_seen
FROM `region-eu`.INFORMATION_SCHEMA.JOBS, UNNEST(referenced_tables) AS ref
WHERE creation_time > TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 30 DAY)
  AND destination_table.table_id = 'fct_orders'
GROUP BY 1, 2, 3, 4;
```
Dataplex data lineage shows the same graph in the console and through its API.

### Snowflake
`SNOWFLAKE.ACCOUNT_USAGE.ACCESS_HISTORY` (Enterprise edition) records objects read (`base_objects_accessed`) and written (`objects_modified`) per query.

### Airflow
- Datasets/Assets declared as `outlets` and schedules form a data-aware graph visible in the UI.
- The OpenLineage provider emits lineage events from supported operators to a lineage backend.

## Impact analysis before a change

1. List downstream tables, models, jobs and dashboards (dbt `+`, lineage tables).
2. For each, note owner and how it uses the changed object (columns used).
3. Classify the change: additive (safe), behavioural (values change), breaking (rename, type change, removal).
4. For breaking changes: version, migrate consumers, or coordinate a release.
5. Attach the impact list to the PR.

## Diagnosing stale or missing data

1. Check the freshness of the table and of each direct upstream (latest `_ingested_at`, `DESCRIBE HISTORY`, `INFORMATION_SCHEMA` last modified).
2. Find the first upstream that is late or empty: that is where to look.
3. Check whether its producer ran, failed, or ran against another environment.
4. Check whether the consumer is triggered by data or by time (time-based consumers run on stale data silently).

## Anti-patterns

- Dependencies that exist only in people's heads.
- Consumers scheduled "a bit later" than producers.
- Multiple jobs writing the same table.
- Changing columns without checking downstream lineage.

## Checklist

- [ ] Dependency map built for the pipeline in scope.
- [ ] Every consumer runs after, or is triggered by, its producers.
- [ ] Single writer per table (or documented partition ownership).
- [ ] Impact analysis attached to changes.

## References

- Unity Catalog lineage system tables: https://docs.databricks.com/aws/en/admin/system-tables/lineage
- BigQuery INFORMATION_SCHEMA.JOBS: https://cloud.google.com/bigquery/docs/information-schema-jobs
- OpenLineage for Airflow: https://airflow.apache.org/docs/apache-airflow-providers-openlineage/stable/
