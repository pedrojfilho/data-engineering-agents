# Data platform: sales and finance orchestration

## Stack
- Orchestration: Astronomer, Airflow **2.10** (`catchup_by_default` is not changed in the deployments).
- Processing: Databricks jobs deployed with Databricks Asset Bundles (`databricks/databricks.yml`).
- Airflow triggers Databricks jobs by name with `DatabricksRunNowOperator`.

## Environments
| Environment | Astronomer deployment | Databricks workspace | Bundle target |
|---|---|---|---|
| QA | `retail-qa` | QA workspace | `qa` |
| PROD | `retail-prod` | PROD workspace | `prod` |

- Each Astronomer deployment defines the connection `databricks_default` pointing to its own workspace.
- Each deployment sets the environment variable `DEPLOYMENT_ENV` (`qa` or `prod`).
- The same DAG files are deployed to both deployments.

## Pipelines
| DAG | Databricks job | Reads | Writes |
|---|---|---|---|
| `sales_daily` | `sales_daily` | `silver.orders` | `gold.daily_sales_by_store` |
| `finance_daily` | `finance_revenue` | `gold.daily_sales_by_store` | `gold.revenue_mart` |

- `sales_daily` usually takes 40 to 90 minutes and up to 3 hours at month end.
- `finance_daily` must use the sales of the same day; finance reports are sent at 09:00.
- `finance_daily` was created in January 2023 and has been backfilled already; it is being moved to this repository now.
