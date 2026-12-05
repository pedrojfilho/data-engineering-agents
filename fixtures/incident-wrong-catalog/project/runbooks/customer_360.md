# Runbook: customer_360_daily

- Owner: CRM data team.
- Schedule: 05:00 UTC, triggered by the Airflow DAG `crm_daily`. Must finish by 06:30 UTC.
- Alerts: `#crm-data-alerts` and `crm-data-alerts@example.com`.

## Tasks
| Task | What it does |
|---|---|
| `load_customer_360` | Merges the customers changed on `run_date` into `gold.customer_360` (key `customer_id`). |
| `publish_snapshot` | Writes the content of `gold.customer_360` to `gold.customer_360_snapshots` with `snapshot_date = run_date`. |

## When the job fails
1. Open the failed run in Databricks and read the error of the failed task.
2. Fix the cause.
3. Run the whole job again with **Run now with different parameters**, using the same `run_date`.
4. Check that every task of the new run succeeded.

## Known errors
| Error | Cause | Action |
|---|---|---|
| `[DELTA_CONCURRENT_APPEND]` on `gold.customer_360` | The weekly `OPTIMIZE` ran at the same time | Run the job again after `OPTIMIZE` finishes. |
| `Cluster ... terminated. Reason: CLOUD_PROVIDER_LAUNCH_FAILURE` | No capacity for the node type in the availability zone | Run the job again; if it fails twice, change the node type in QA first. |
