# Data platform: CRM

## Stack
- Databricks on AWS with Unity Catalog. Jobs are defined in a Databricks Asset Bundle (`databricks.yml`, `resources/`); the code is in `src/`.
- Airflow (DAG `crm_daily`) triggers the job `customer_360_daily` at 05:00 UTC and passes `run_date`.

## Environments
| Environment | Workspace | Catalog | Job identity |
|---|---|---|---|
| QA | `https://dbc-11111111-aaaa.cloud.databricks.com` | `qa_crm` | `sp-crm-jobs-qa` |
| PROD | `https://dbc-22222222-bbbb.cloud.databricks.com` | `prod_crm` | `sp-crm-jobs-prod` |

- The silver sources and the gold tables of an environment live in the catalog of that environment. The catalog comes from the bundle variable `catalog`.
- Each job identity has privileges only on the catalog of its own environment. PROD jobs must never read QA data.

## Data products
- `prod_crm.gold.customer_360`: one row per customer, merged daily from `silver.customers` and `silver.customer_segments`.
- `prod_crm.gold.customer_360_snapshots`: one row per customer per `snapshot_date`; the churn model trains on it every week.
- Consumers: the Marketing "Customer 360" Power BI dataset (import mode, refreshed at 07:00 UTC) shows the latest `snapshot_date` of `customer_360_snapshots`. Data must be ready by 06:30 UTC.

## Incident process
- Sev 2: a gold table used by consumers is late or wrong. Sev 3: only internal tables are affected. Sev 4: no impact.
- For Sev 2 and above, consumers are informed in `#crm-data-consumers` as soon as the impact is known.
- Known errors are recorded in the runbook of the job.
