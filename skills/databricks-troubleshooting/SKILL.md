---
name: databricks-troubleshooting
description: How to investigate Databricks failures - reading job and task run errors, finding the first error in a stack trace, Unity Catalog access and wrong-catalog problems, QA vs PROD differences, Delta Lake errors (MERGE with duplicate matches, concurrent writes, schema mismatch), out-of-memory and cluster issues, library problems, with CLI commands and system table queries. Use when a Databricks job, notebook, pipeline or query fails or behaves differently between environments.
---

# Databricks Troubleshooting

## When to use

- A job, task, notebook or Lakeflow pipeline fails.
- A query fails with permission, "not found" or schema errors.
- The same code behaves differently in QA and PROD.

## Read the error properly

1. Open the **failed task**, not only the job run: multi-task jobs fail at one task and skip the rest.
2. Find the **first** exception. Spark wraps errors many times; the root is usually the innermost `Caused by:` or the first error class in square brackets (`[TABLE_OR_VIEW_NOT_FOUND]`).
3. Note the **context**: workspace, job and run id, task, compute (cluster or serverless), runtime version, run-as identity, parameters.
4. Compare with the **last successful run**: what changed in code, parameters, data, runtime or permissions?

```bash
databricks jobs list --output json                 # find the job id by name
databricks jobs list-runs --job-id <job_id> --limit 10
databricks jobs get-run <run_id> --output json     # tasks, states, parameters, cluster
databricks jobs get-run-output <task_run_id>       # error and trace of a task run
```

## Find failures across jobs (system tables)

```sql
-- failed or errored runs in the last 24 hours (check column names for your workspace version)
SELECT r.job_id, j.name AS job_name, r.run_id, r.result_state, r.termination_code,
       r.period_start_time, r.period_end_time
FROM system.lakeflow.job_run_timeline r
LEFT JOIN (
  SELECT job_id, name FROM system.lakeflow.jobs
  QUALIFY row_number() OVER (PARTITION BY job_id ORDER BY change_time DESC) = 1
) j ON r.job_id = j.job_id
WHERE r.period_start_time >= current_timestamp() - INTERVAL 24 HOURS
  AND r.result_state IS NOT NULL
  AND r.result_state <> 'SUCCEEDED'
ORDER BY r.period_start_time DESC;
```

## Common problems

### Access and environment
| Error or symptom | Likely cause | Check |
|---|---|---|
| `PERMISSION_DENIED`, `INSUFFICIENT_PERMISSIONS`, missing `USE CATALOG` / `USE SCHEMA` | The run-as identity lacks a privilege somewhere on the path | `SHOW GRANTS ON CATALOG ...`, schema and table; confirm the run-as identity |
| `TABLE_OR_VIEW_NOT_FOUND` | Wrong catalog or schema resolved, table not created in this environment, or no `USE` privilege | `SELECT current_catalog(), current_schema()` in the task; print resolved parameters |
| Job reads or writes another environment's catalog | Parameter, bundle variable, dbt target or wrapper default not set for this environment | Job parameters, bundle target, wrapper code, dbt `debug` |
| Catalog not visible in a workspace | Catalog bound to other workspaces | Workspace bindings of the catalog |

### Delta Lake
| Error or symptom | Likely cause | Fix |
|---|---|---|
| `MERGE` fails because multiple source rows match the same target row | Source not unique on the merge key | Deduplicate the source before `MERGE` |
| `ConcurrentAppendException`, `ConcurrentModificationException` | Two writers touching the same files or partitions | Serialize writers, partition the writes, or narrow the `MERGE` condition |
| "A schema mismatch detected when writing to the Delta table" | Source columns or types changed | Decide explicitly: fix the source, cast, or enable schema evolution for this write |
| Table history missing old data | A full overwrite or `CREATE OR REPLACE` replaced the table | `DESCRIBE HISTORY <table>` to find the operation and version |

### Compute and libraries
| Error or symptom | Likely cause | Fix |
|---|---|---|
| `OutOfMemoryError`, "The spark driver has stopped unexpectedly" | `collect()` / `toPandas()` on large data, huge broadcast, too many small files listed on the driver | Keep data distributed; reduce broadcast; bigger driver only as last resort |
| One task much slower than the others | Data skew on a join or group key | AQE skew join, salt hot keys, filter null keys |
| `ModuleNotFoundError`, version conflicts | Library missing or different on this compute or runtime | Pin library versions in the job or environment definition |
| Works in QA, fails in PROD | Different runtime, compute policy, data volume, permissions or parameters | Compare the two run definitions side by side |

## Investigation plan template

```
Context: job <name> (<env>), run <id>, task <task>, started <time>, run-as <identity>
First error: <error class / message> at <file:line or notebook cell>
Last success: <run id, date>; changes since: <code / params / data / runtime / grants>
Hypotheses (ranked):
1. ... - confirm with: ...
2. ... - confirm with: ...
```

## Checklist

- [ ] Failed task and first error identified.
- [ ] Run context recorded (environment, identity, parameters, compute, runtime).
- [ ] Compared with the last successful run.
- [ ] Each hypothesis has a read-only check.
- [ ] Fix validated with a run in QA.

## References

- Jobs system tables: https://docs.databricks.com/aws/en/admin/system-tables/jobs
- Databricks error classes: https://docs.databricks.com/aws/en/error-messages/
