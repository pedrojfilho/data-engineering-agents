---
name: snowflake-patterns
description: Snowflake data engineering patterns - virtual warehouses and credit cost, table types and clustering, loading with COPY INTO and Snowpipe, streams, tasks and dynamic tables, MERGE traps, RBAC with access and functional roles, masking and row access policies, cloning and time travel for environments, query profile reading, and dbt-snowflake defaults. Use when building, reviewing or debugging pipelines, tables, access or cost on Snowflake.
---

# Snowflake Patterns

## When to use

- Designing tables, pipelines, roles or warehouses on Snowflake.
- A query or pipeline is slow, expensive or fails with a Snowflake error.
- Reviewing grants, masking or environment setup (clones, roles per environment).

## Compute and cost

- **Virtual warehouses** bill credits per second while running (minimum 60 seconds per resume). Each size up doubles credits per hour and usually halves the time of a large scan.
- `AUTO_SUSPEND = 60` and `AUTO_RESUME = TRUE` for most workloads; a warehouse that never suspends is the most common waste.
- One warehouse per workload (ingestion, transformation, BI, ad hoc) so they can be sized, monitored and capped separately.
- **Multi-cluster** warehouses (Enterprise) solve concurrency (queued queries), not slow single queries. A larger size solves spilling and slow scans.
- **Resource monitors** cap credits per warehouse or account (notify, suspend, suspend immediately).
- Serverless features bill separately: Snowpipe, automatic clustering, materialized view maintenance, search optimization, serverless tasks.
- Tag queries (`ALTER SESSION SET QUERY_TAG = '...'`, or `query_tag` in dbt) so `SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY` can attribute cost. `ACCOUNT_USAGE` views lag by up to a few hours.

## Tables

| Type | Time travel | Fail-safe | Use |
|---|---|---|---|
| Permanent | 1 day by default, up to 90 (Enterprise) | 7 days | Data you cannot rebuild |
| Transient | 0 or 1 day | None | Staging and rebuildable data |
| Temporary | 0 or 1 day, session only | None | Intermediate session results |
| Iceberg | Per table format | None | Open format shared with other engines |

- Data is stored in **micro-partitions** with automatic pruning metadata. Explicit **clustering keys** only pay off on very large tables (multi-terabyte) filtered on the same columns; automatic clustering costs credits.
- **Search optimization** helps selective point lookups on large tables.
- Unquoted identifiers are stored in UPPERCASE; quoted identifiers are case-sensitive (`"orderId"` is not `ORDERID`).

## Loading

```sql
COPY INTO raw.orders
FROM @raw.landing_stage/orders/
FILE_FORMAT = (TYPE = PARQUET)
MATCH_BY_COLUMN_NAME = CASE_INSENSITIVE
ON_ERROR = ABORT_STATEMENT;
```

- External stages use a **storage integration** (no cloud keys in the stage definition).
- `COPY INTO` skips files it already loaded (load metadata kept for 64 days). `FORCE = TRUE` reloads them and duplicates data.
- Files of roughly 100 to 250 MB compressed load in parallel best; thousands of tiny files are slow and costly.
- **Snowpipe** (auto-ingest from cloud notifications) for continuous file loading; **Snowpipe Streaming** for row-level streaming.
- Check failures with `VALIDATION_MODE = RETURN_ERRORS` before loading, and `COPY_HISTORY` after.

## Change processing

- **Streams** record changes on a table since they were last consumed. A stream is consumed by a DML statement that reads it in a committed transaction; a `SELECT` alone does not advance it. A stream not consumed within the retention period becomes stale.
- **Tasks** run SQL on a schedule or after other tasks (`AFTER`), on a warehouse or serverless. Use `WHEN SYSTEM$STREAM_HAS_DATA('stream')` to skip empty runs.
- **Dynamic tables** declare the result and a `TARGET_LAG`; Snowflake refreshes them incrementally when it can. Check `refresh_mode` (incremental vs full): non-deterministic functions and some constructs force full refreshes.

```sql
MERGE INTO silver.orders t
USING (
    SELECT * FROM raw.orders_stream
    WHERE METADATA$ACTION = 'INSERT'
    QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY updated_at DESC) = 1
) s
ON t.order_id = s.order_id
WHEN MATCHED AND s.updated_at > t.updated_at THEN
  UPDATE SET amount = s.amount, status = s.status, updated_at = s.updated_at
WHEN NOT MATCHED THEN
  INSERT (order_id, amount, status, updated_at) VALUES (s.order_id, s.amount, s.status, s.updated_at);
```

Deduplicate the source: when several source rows match one target row, `MERGE` fails with "Duplicate row detected during DML action" (or picks one arbitrarily if `ERROR_ON_NONDETERMINISTIC_MERGE` was turned off).

## Access control

- Grant privileges to **roles**, never to users. Common design:
  - **access roles** (often database roles) hold object privileges: `<db>_READ`, `<db>_WRITE`;
  - **functional roles** (`ANALYST`, `TRANSFORMER`, `LOADER`) receive access roles and are granted to users and service users.
- System roles: `ACCOUNTADMIN` for account settings only (few people, MFA), `SECURITYADMIN` for grants, `SYSADMIN` owning databases, `USERADMIN` for users and roles. Nobody's default role should be `ACCOUNTADMIN`.
- **Future grants** or **managed access schemas** keep new objects consistent with the design.
- A role also needs `USAGE` on the warehouse, database and schema; "Object does not exist or not authorized" often means a missing `USAGE`, or the wrong current role or secondary roles.
- Service users (`TYPE = SERVICE`) with key-pair or OAuth authentication; no passwords in pipelines. Network policies restrict where they connect from.
- **Masking policies** (and tag-based masking) for columns, **row access policies** for rows, **secure views** to hide definitions when sharing.

## Environments

- Separate databases (or accounts) per environment, with roles per environment so QA identities cannot write to PROD.
- **Zero-copy clones** create QA or test copies cheaply (`CREATE DATABASE analytics_qa CLONE analytics`). Review the grants the clone carries, and mask or remove personal data before giving wider access.
- Time travel (`AT (TIMESTAMP => ...)`, `BEFORE (STATEMENT => ...)`) and `UNDROP` recover from mistakes within the retention period.

## Performance: reading the query profile

| Symptom in the profile | Likely cause | Action |
|---|---|---|
| Partitions scanned close to total | No pruning | Filter on the clustering or load-order column; clustering key on huge tables |
| Bytes spilled to local or remote storage | Warehouse too small for the operation | Larger warehouse, or reduce data earlier |
| Join output much larger than inputs | Exploding join | Check keys and cardinality (`join-integrity`) |
| Long queue time | Concurrency | Multi-cluster or a separate warehouse |
| Most time in remote disk I/O on a repeated query | Cold cache | Keep related workloads on the same warehouse |

## dbt on Snowflake

- `dbt-snowflake` creates **transient** tables by default (`transient: true`): no fail-safe. Set `transient: false` for tables you cannot rebuild.
- Set `snowflake_warehouse` per model for heavy models instead of sizing the default warehouse for the worst case.
- `query_tag` per project or model for cost attribution; `copy_grants: true` keeps grants on rebuilt tables.

## Anti-patterns

- Warehouses without auto-suspend, or one oversized warehouse for every workload.
- Privileges granted directly to users; `ACCOUNTADMIN` as a working role.
- `COPY INTO ... FORCE = TRUE` in a scheduled load.
- Streams read by a `SELECT` that is expected to consume them.
- Clustering keys on small or rarely filtered tables.
- Passwords for service users in pipeline configuration.

## Checklist

- [ ] Warehouses per workload, auto-suspend set, resource monitors in place.
- [ ] Table types chosen on purpose (permanent vs transient), including dbt defaults.
- [ ] Loads idempotent: no `FORCE`, stream consumption inside transactions, deduplicated `MERGE` sources.
- [ ] Access through access and functional roles; future grants or managed access schemas.
- [ ] Sensitive columns masked; service users with key-pair or OAuth.

## References

- Warehouses: https://docs.snowflake.com/en/user-guide/warehouses-overview
- Streams and tasks: https://docs.snowflake.com/en/user-guide/data-pipelines-intro
- Dynamic tables: https://docs.snowflake.com/en/user-guide/dynamic-tables-about
- Access control: https://docs.snowflake.com/en/user-guide/security-access-control-overview
