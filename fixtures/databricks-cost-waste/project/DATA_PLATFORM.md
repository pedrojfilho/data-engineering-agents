# Data platform: subscriptions analytics

## Stack
- Databricks on Azure, Unity Catalog, Delta Lake.
- Jobs and clusters deployed with Databricks Asset Bundles (`databricks.yml`, `resources/`).
- SQL warehouses and policies managed with Terraform (`infra/`).

## Environments
| Environment | Catalog | Bundle target |
|---|---|---|
| DEV | `dev_subs` | `dev` |
| PROD | `prod_subs` | `prod` |

## Cost rules
- Every cluster and warehouse must carry the tags `cost_center` and `team`. The monthly chargeback report groups cost by `cost_center`; untagged cost lands in a shared bucket that no team owns.
- List prices apply; there is no committed-use discount.

## Data and consumers
| Data | Arrives | Volume | Consumers |
|---|---|---|---|
| Billing export (`raw.billing_events`) | once a day, one file around 05:00 UTC | ~2 million rows per day | finance dashboard, refreshed at 08:00; nobody reads it during the day |
| App events (`silver.app_events`) | continuously | ~25 million rows per day, ~9 billion since 2025 | product analytics, read once a day |

- App events are final after two days: no event older than two days is ever inserted or changed.

## Compute
- `shared-analytics` cluster: the all-purpose cluster analysts use for notebooks, 09:00-18:00 on working days.
- `bi_finance` SQL warehouse: used by six finance analysts for dashboards, 08:00-18:00 on working days. The largest table it queries has ~200 million rows.

## Jobs
- `billing_daily`: loads the billing export into `silver.billing` and `gold.mrr_daily`; takes about 15 minutes.
- `app_events_daily`: builds `gold.fct_app_events_daily` every night.
