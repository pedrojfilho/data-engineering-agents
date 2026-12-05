# Data platform: mobile telemetry

## Stack
- Databricks on AWS, Unity Catalog, Delta Lake, PySpark jobs deployed with Databricks Asset Bundles.
- Runtime 15.4 LTS (Spark 3.5). Adaptive query execution is on (runtime default); no Spark settings are overridden in the jobs.

## Environments
| Environment | Catalog |
|---|---|
| QA | `qa_telemetry` |
| PROD | `prod_telemetry` |

Jobs receive two parameters: `env` (`qa` or `prod`) and `run_date` (`YYYY-MM-DD`).

## Tables used by `jobs/device_sessions.py`
| Table | Grain | Volume and layout |
|---|---|---|
| `bronze.app_events` | one row per event | ~40 billion rows, ~150 million per day; partitioned by `event_date` |
| `silver.devices` | one row per registered device | ~4 million rows; every `device_id` in `bronze.app_events` exists here |
| `silver.dim_app_version` | one row per app version | ~900 rows |
| `gold.device_sessions` | one row per session | new table; analysts filter it by `session_date` and `country` |

- `bronze.app_events.event_ts` is the event time in UTC. `event_date` is filled by the ingestion job with the UTC date of `event_ts`; it is a regular column, not a generated column.
- About 4 million distinct devices send events each day.
- A session is a run of events of one device with no gap longer than 30 minutes.

## Job
`device_sessions` runs every day at 04:00 UTC for the previous day (`run_date`) and must finish by 07:00. It currently takes about five hours and has failed twice this month with driver out-of-memory errors.
