---
name: bigquery-patterns
description: BigQuery and GCP data engineering patterns - partitioning and clustering, cost control (on-demand vs capacity, bytes scanned), loading and CDC options, MERGE with partition pruning, IAM and service accounts, authorized views, policy tags and row access policies, orchestration with Composer, Dataform, dbt and Dataflow, and Dataplex for quality and lineage. Use when building, reviewing or debugging pipelines and tables on BigQuery.
---

# BigQuery Patterns

## When to use

- Designing tables, pipelines or access on BigQuery.
- A query or pipeline is slow or expensive.
- Reviewing IAM, sharing or sensitive data on GCP.

## Table design

```sql
CREATE TABLE silver.orders (
  order_id    STRING NOT NULL,
  customer_id STRING,
  order_ts    TIMESTAMP,
  amount      NUMERIC,
  updated_at  TIMESTAMP
)
PARTITION BY DATE(order_ts)
CLUSTER BY customer_id
OPTIONS (require_partition_filter = TRUE);
```

- Partition by the date most queries filter on (time-unit column, ingestion time, or integer range).
- Cluster on up to four frequently filtered or joined columns.
- `require_partition_filter` stops accidental full scans.
- Prefer partitioned tables over date-sharded tables (`events_20260101`, `events_20260102`).
- Nested and repeated fields (`STRUCT`, `ARRAY`) avoid joins, but unnesting multiplies rows (see `join-integrity`).

## Cost control

| Model | You pay for | Optimize by |
|---|---|---|
| On-demand | Bytes scanned per query | Partition filters, clustering, selecting only needed columns |
| Capacity (editions, slots) | Reserved or autoscaled slots | Workload management, reservations per workload |

- `SELECT *` scans every column; `LIMIT` does not reduce bytes scanned.
- Check cost before running: dry run (`bq query --dry_run`) shows bytes processed.
- Set `maximum_bytes_billed` on scheduled queries and in dbt profiles.
- Materialized views and BI Engine for repeated dashboard queries.

## Loading and change capture

| Need | Option |
|---|---|
| Batch files from GCS | Load jobs (`bq load`, `LOAD DATA`) |
| Streaming | Storage Write API |
| CDC from operational databases | Datastream |
| SaaS and scheduled transfers | Data Transfer Service |
| Complex streaming or batch transforms | Dataflow (Apache Beam) |
| Spark workloads | Dataproc or Serverless for Apache Spark |

## MERGE with partition pruning

```sql
MERGE silver.orders t
USING staging.orders_batch s
ON t.order_id = s.order_id
   -- prunes target partitions; only safe if updates never arrive for orders older than 7 days
   AND DATE(t.order_ts) >= DATE_SUB(CURRENT_DATE(), INTERVAL 7 DAY)
WHEN MATCHED AND s.updated_at > t.updated_at THEN
  UPDATE SET customer_id = s.customer_id, amount = s.amount, updated_at = s.updated_at
WHEN NOT MATCHED THEN
  INSERT ROW;
```

BigQuery has no `UPDATE SET *`: list the columns. Prefer fewer, larger DML statements over many small ones.

## Access control

- Grant predefined roles at dataset or table level: `roles/bigquery.dataViewer`, `roles/bigquery.dataEditor`; `roles/bigquery.jobUser` on the project where queries run.
- Avoid basic roles (Owner, Editor, Viewer) for data access.
- One service account per pipeline; no service account keys; Workload Identity Federation for CI.
- **Authorized views / datasets** share a subset without access to the source tables.
- **Policy tags** (Data Catalog / Dataplex taxonomies) for column-level security and dynamic masking.
- **Row access policies**:

```sql
CREATE ROW ACCESS POLICY pt_only
ON gold.fct_orders
GRANT TO ('group:sales-pt@example.com')
FILTER USING (country = 'PT');
```

## Orchestration and transformation

| Tool | Use |
|---|---|
| Cloud Composer (managed Airflow) | Cross-system orchestration |
| Dataform or dbt-bigquery | SQL transformations with dependencies and tests |
| Workflows | Lightweight service orchestration |
| Scheduled queries | Simple single-query schedules (avoid chains of them) |

## Governance and quality

- Dataplex data quality scans and data profiling.
- Dataplex data lineage (automatic for BigQuery jobs) and `INFORMATION_SCHEMA.JOBS` for who read and wrote what (see `lineage-and-dependencies`).
- Time travel (2 to 7 days) to query or restore previous table states.

## Anti-patterns

- Date-sharded tables instead of partitions.
- Queries without partition filters on large tables.
- `SELECT *` in production queries and models.
- Many single-row DML statements.
- Chains of scheduled queries with time offsets instead of real dependencies.
- Service account keys stored in CI or code.

## Checklist

- [ ] Large tables partitioned and clustered; partition filter required.
- [ ] Bytes billed capped for scheduled workloads.
- [ ] Access by dataset-level predefined roles to groups and service accounts.
- [ ] Sensitive columns protected with policy tags; row policies where needed.
- [ ] Dependencies orchestrated, not time-chained.

## References

- Partitioned tables: https://cloud.google.com/bigquery/docs/partitioned-tables
- Cost best practices: https://cloud.google.com/bigquery/docs/best-practices-costs
- Row-level security: https://cloud.google.com/bigquery/docs/row-level-security-intro
