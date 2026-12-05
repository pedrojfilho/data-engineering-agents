---
name: platform-equivalents
description: Side-by-side equivalents of data platform concepts and SQL dialect differences across Databricks, BigQuery, Snowflake, Microsoft Fabric and AWS (Glue, Athena, Redshift) - storage and compute, table layout, MERGE, time travel, change capture, ingestion, orchestration, governance, masking, sharing, quality, cost drivers, and dialect traps such as null-safe equality, date functions, safe casts and identifier case. Use when translating advice or code between platforms, or reviewing multi-platform projects.
---

# Platform Equivalents

## When to use

- Translating a pattern from one platform to another.
- Reviewing code that must run on more than one warehouse (for example dbt with several adapters).
- Explaining a concept to someone who knows a different platform.

## Concepts

| Concept | Databricks | BigQuery | Snowflake |
|---|---|---|---|
| Object path | `catalog.schema.table` | `project.dataset.table` | `database.schema.table` |
| Table format | Delta Lake (Iceberg via UniForm) | Native storage; BigLake for Iceberg | Native; Iceberg tables |
| Compute | Job compute, SQL warehouses, serverless | Slots (on-demand or capacity) | Virtual warehouses |
| Cost driver | DBUs by compute time | Bytes scanned or slot time | Credits by warehouse size and time |
| Layout | Liquid clustering, partitions, Z-order | Partitioning + clustering (up to 4 columns) | Micro-partitions + clustering keys |
| Upsert | `MERGE INTO` (supports `UPDATE SET *`) | `MERGE` (list columns) | `MERGE` (list columns) |
| Time travel | `VERSION AS OF` / `TIMESTAMP AS OF`, limited by retention | `FOR SYSTEM_TIME AS OF`, 2 to 7 days | `AT` / `BEFORE`, 1 day default, up to 90 |
| Table history | `DESCRIBE HISTORY` | `INFORMATION_SCHEMA.JOBS` | `QUERY_HISTORY`, `ACCESS_HISTORY` |
| Change capture | Change Data Feed | Datastream (source CDC) | Streams |
| File ingestion | Auto Loader | Load jobs, Data Transfer Service | Snowpipe |
| Declarative pipelines | Lakeflow Declarative Pipelines (DLT) | Dataform | Dynamic tables |
| Orchestration | Lakeflow Jobs | Cloud Composer, Workflows | Tasks (or external Airflow) |
| Deployment as code | Asset Bundles, Terraform | Terraform | Terraform, migration tools |
| Governance | Unity Catalog | IAM + Dataplex | RBAC + Horizon |
| Column masking | Column masks | Policy tags + data masking | Masking policies |
| Row filtering | Row filters | Row access policies | Row access policies |
| Lineage | Unity Catalog lineage, `system.access.table_lineage` | Dataplex lineage | `ACCESS_HISTORY` (Enterprise edition) |
| Data quality | Expectations, Lakehouse Monitoring | Dataplex data quality | Data metric functions |
| Sharing | Delta Sharing | Analytics Hub | Secure Data Sharing |
| dbt adapter | `dbt-databricks` | `dbt-bigquery` | `dbt-snowflake` |

## Dialect traps

| Topic | Databricks | BigQuery | Snowflake |
|---|---|---|---|
| Null-safe equality | `a <=> b`, `IS NOT DISTINCT FROM` | `IS NOT DISTINCT FROM` | `IS NOT DISTINCT FROM`, `EQUAL_NULL(a, b)` |
| Add days | `date_add(d, 7)` or `dateadd(DAY, 7, d)` | `DATE_ADD(d, INTERVAL 7 DAY)` | `DATEADD(day, 7, d)` |
| Safe cast | `try_cast(x AS INT)` | `SAFE_CAST(x AS INT64)` | `TRY_CAST(x AS INT)` (string input) |
| String type | `STRING` | `STRING` | `VARCHAR` |
| Identifier quoting | backticks | backticks | double quotes |
| Identifier case | Case-insensitive, stored lowercase | Case-sensitive table names, case-insensitive columns | Unquoted identifiers stored UPPERCASE |
| MD5 output | hex string | `BYTES` (use `TO_HEX`) | hex string |
| `QUALIFY` | Supported | Supported (needs a WHERE, GROUP BY or HAVING in some contexts) | Supported |

## Microsoft Fabric and AWS

| Concept | Microsoft Fabric | AWS |
|---|---|---|
| Object path | `lakehouse_or_warehouse.schema.table` within a workspace | `database.table` in the Glue catalog; `database.schema.table` in Redshift |
| Table format | Delta Parquet in OneLake | Parquet or Iceberg on S3; Redshift native storage |
| Compute | Capacity (F SKU) shared by Spark, SQL, pipelines and reports | Glue DPUs, Athena (serverless), Redshift nodes or RPUs, EMR |
| Cost driver | Capacity size and time it runs | Data scanned (Athena), DPU-hours (Glue), node- or RPU-hours (Redshift) |
| Layout | V-Order, partitions, `OPTIMIZE` | S3 partitions, Iceberg compaction; Redshift distribution and sort keys |
| Upsert | Spark `MERGE INTO` on Delta; T-SQL in Warehouse | `MERGE` on Iceberg (Athena, Spark); Redshift `MERGE` |
| Time travel | Delta time travel; Warehouse `FOR TIMESTAMP AS OF` | Iceberg `FOR TIMESTAMP AS OF`; Redshift snapshots |
| Change capture | Mirroring; Delta Change Data Feed | DMS, zero-ETL integrations, Kinesis |
| File ingestion | Pipeline copy activity, Spark, shortcuts | Glue jobs, Data Firehose, Redshift `COPY` |
| Orchestration | Data Factory pipelines | MWAA, Step Functions, EventBridge |
| Deployment as code | Git integration, deployment pipelines, Terraform | Terraform, CloudFormation, CDK |
| Governance | Workspace roles, item permissions, OneLake security, Purview | IAM + Lake Formation |
| Column and row security | SQL CLS, RLS and dynamic masking; OneLake security | Lake Formation column and row filters; Redshift masking and RLS |
| Data quality | Notebook checks, Purview data quality | Glue Data Quality |
| Sharing | Shortcuts, external data sharing | Lake Formation cross-account, Redshift data sharing |
| dbt adapter | `dbt-fabric`, `dbt-fabricspark` | `dbt-athena`, `dbt-redshift`, `dbt-glue` |

| Dialect topic | Fabric Warehouse (T-SQL) | Athena (Trino) | Redshift |
|---|---|---|---|
| Add days | `DATEADD(day, 7, d)` | `date_add('day', 7, d)` | `DATEADD(day, 7, d)` |
| First rows | `TOP 10` | `LIMIT 10` | `LIMIT 10` |
| `QUALIFY` | Not supported: filter a subquery | Not supported: filter a subquery | Supported |
| Identifier quoting | `[name]` or `"name"` | `"name"` (backticks in DDL) | `"name"`, folded to lowercase unless configured otherwise |

In dbt, prefer the cross-database macros (`dbt.dateadd`, `dbt.safe_cast`, `dbt.hash`, `dbt.concat`) to hide these differences.

## Checklist

- [ ] Advice translated to the platform actually in use.
- [ ] Dialect traps checked when code moves between platforms.
- [ ] Hashing and casting produce identical results on every platform involved.

## References

- Databricks SQL reference: https://docs.databricks.com/aws/en/sql/language-manual/
- BigQuery SQL reference: https://cloud.google.com/bigquery/docs/reference/standard-sql/
- Snowflake SQL reference: https://docs.snowflake.com/en/sql-reference
