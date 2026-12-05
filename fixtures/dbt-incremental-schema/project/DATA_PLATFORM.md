# Data platform: product analytics (dbt)

## Stack
- dbt Core with the `dbt-databricks` adapter, Unity Catalog, Delta tables.
- Raw data is ingested into one catalog per environment: `dev_raw`, `qa_raw`, `prod_raw`. dbt reads it through the source `app.events`, whose catalog comes from the `DBT_RAW_CATALOG` environment variable set for each target.
- dbt builds every environment in the catalog `analytics`; environments are separated **by schema**.

## dbt targets and schemas
| Target | `target.schema` | Staging schema | Marts schema |
|---|---|---|---|
| `dev` (each developer) | `dbt_<user>` | `dbt_<user>_staging` | `dbt_<user>_marts` |
| `qa` | `qa` | `qa_staging` | `qa_marts` |
| `prod` | `prod` | `staging` | `marts` |

Only the `prod` target may write to `staging` and `marts`; dashboards read `marts`.

## Data
- `app.events`: one row per event, may contain duplicates (same `event_id` delivered twice); `_ingested_at` is the ingestion time.
- Mobile events arrive **up to 3 days late** (offline devices).
- `fct_events_daily`: one row per `event_date` and `user_id`; built every hour.
