---
name: aws-data-platform
description: AWS data engineering patterns - S3 data lake layout and file sizing, Glue Data Catalog, crawlers and Iceberg tables, Glue ETL jobs, workers and job bookmarks, Athena cost per data scanned, partition projection and workgroups, Redshift distribution and sort keys, COPY, Spectrum and Serverless, Lake Formation permissions, IAM roles and secrets, and orchestration with MWAA, Step Functions and EventBridge. Use when building, reviewing or debugging pipelines, tables, access or cost on AWS.
---

# AWS Data Platform

## When to use

- Designing or reviewing a data lake or warehouse on AWS (S3, Glue, Athena, Redshift, EMR).
- A Glue job, Athena query or Redshift query is slow, expensive or failing.
- Reviewing IAM, Lake Formation or encryption for data access.

## Storage: S3 data lake

- One prefix (or bucket) per layer and environment: `s3://<lake>-<env>/bronze/<source>/<table>/`. Never mix environments in one prefix.
- Columnar formats (Parquet) with compression; **Iceberg** tables when you need `MERGE`, `UPDATE`, `DELETE`, schema evolution or time travel on S3.
- Hive-style partitions (`dt=2026-01-15/`) on the column queries filter on; avoid high-cardinality partitions (per customer, per hour over many years).
- Aim for files of roughly 128 MB to 1 GB. Many small files make Athena, Glue and Spark slow and add S3 request cost; compact them (Iceberg `OPTIMIZE`, or a compaction job).
- Block Public Access on, encryption with KMS, versioning on buckets that hold raw data, lifecycle rules for old raw files and temporary results.

## Glue

- **Data Catalog**: the metastore for Athena, Glue, EMR and Redshift Spectrum. Prefer explicit table definitions (DDL, Iceberg, infrastructure as code) over **crawlers** for curated layers: crawlers can change types, add unexpected partitions or create a table per folder.
- **ETL jobs** (Spark): billed per DPU-hour. Choose the worker type (`G.1X`, `G.2X`...) and enable auto scaling; set a timeout and maximum retries so a stuck job does not run for days.
- **Job bookmarks** track what was already processed for incremental runs. They only work when sources are read with a `transformation_ctx` and the job commits (`job.commit()`). Resetting or disabling a bookmark reprocesses everything and can duplicate data downstream.
- Write idempotently (overwrite partitions or `MERGE` into Iceberg), so a retried job does not append the same data twice (see `incremental-loading`).
- **Glue Data Quality** (DQDL rules) for checks inside jobs or on catalog tables.

## Athena

- Serverless SQL (Trino engine); on-demand pricing is per amount of data scanned. Partition filters, columnar formats and selecting only needed columns reduce cost.
- **Partition projection** computes partitions from table properties instead of `MSCK REPAIR TABLE` or crawlers; much faster for many partitions.
- **Workgroups** separate teams and environments: result location, encryption, and a per-query data scanned limit.
- `UPDATE`, `DELETE` and `MERGE` work on Iceberg tables only; plain Hive tables are append or overwrite.
- `CREATE TABLE AS SELECT` and `UNLOAD` write results as Parquet for downstream use.

## Redshift

- **Provisioned (RA3)** or **Serverless** (billed by RPU-hours while queries run).
- **Distribution style**: `AUTO` by default; `KEY` on the column large tables are joined on, `ALL` for small dimensions, `EVEN` when no join pattern dominates. A skewed distribution key puts most rows on one slice.
- **Sort keys** on the columns used in range filters (usually dates).
- Load with `COPY` from S3, many files in parallel; avoid row-by-row `INSERT`. Use `MERGE` (or staging table + delete/insert) for upserts.
- **Spectrum** queries S3 tables in the Glue catalog; **data sharing** gives other clusters or workgroups read access without copies; **zero-ETL integrations** replicate some operational databases.
- Diagnose with `SVV_TABLE_INFO` (skew, unsorted rows, stale statistics), `STL_ALERT_EVENT_LOG`, `SYS_QUERY_HISTORY` and the query plan (watch for nested loops and broadcast of large tables).

## Access and security

- **IAM roles** for jobs, clusters and CI; no long-lived access keys in code, notebooks or pipeline variables. CI uses OIDC federation to assume a role.
- One role per pipeline, scoped to its buckets, prefixes, tables and KMS keys.
- **Lake Formation** for table-, column-, row- and cell-level permissions and LF-tags across Athena, Glue, EMR and Redshift Spectrum. Check whether a location is governed by Lake Formation or by IAM alone (hybrid access mode): both must allow access.
- **Secrets Manager** for database passwords and API tokens; CloudTrail for auditing who accessed what.
- `AccessDenied` checklist: identity-based policy, bucket policy, KMS key policy, Lake Formation grants, and service control policies.

## Orchestration and streaming

| Need | Option |
|---|---|
| Airflow DAGs | Amazon MWAA |
| AWS-native workflows with retries and branching | Step Functions |
| Schedules and event triggers | EventBridge (Scheduler, rules on S3 or Glue events) |
| Simple Glue-only chains | Glue workflows and triggers |
| Streaming ingestion | Kinesis Data Streams, Data Firehose, Amazon MSK |
| Stream processing | Managed Service for Apache Flink, Glue streaming, Spark on EMR |

## Cost watch points

- Athena scans without partition filters, and `SELECT *` on wide tables.
- Glue jobs with too many workers, no auto scaling, or no timeout.
- Small files (S3 requests, slow queries) and forgotten temporary data.
- Data transfer across regions, and NAT gateway charges for jobs running in private subnets.
- Redshift clusters sized for peaks; consider Serverless or pause and resume for intermittent use.

## Anti-patterns

- Crawlers maintaining curated tables in production.
- Access keys in Glue job parameters, notebooks or code.
- Environments sharing buckets or catalog databases.
- Appending in retried jobs without idempotency.
- One IAM role with `s3:*` on every bucket for all pipelines.

## Checklist

- [ ] Layer and environment separated in S3 prefixes and catalog databases.
- [ ] Parquet or Iceberg, sensible partitions, files of reasonable size.
- [ ] Glue jobs idempotent, with timeouts, retries and right-sized workers.
- [ ] Athena workgroups with scan limits; Redshift distribution and sort keys reviewed.
- [ ] IAM roles per pipeline, Lake Formation grants where used, secrets in Secrets Manager.

## References

- Glue job bookmarks: https://docs.aws.amazon.com/glue/latest/dg/monitor-continuations.html
- Athena partition projection: https://docs.aws.amazon.com/athena/latest/ug/partition-projection.html
- Redshift table design: https://docs.aws.amazon.com/redshift/latest/dg/c_designing-tables-best-practices.html
- Lake Formation permissions: https://docs.aws.amazon.com/lake-formation/latest/dg/lake-formation-permissions.html
