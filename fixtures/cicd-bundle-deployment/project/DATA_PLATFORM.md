# Data platform: logistics

## Stack
- Databricks on Azure with Unity Catalog; jobs defined in a Databricks Asset Bundle (`databricks.yml`, `resources/`).
- CI/CD with Azure DevOps Pipelines (`azure-pipelines.yml`).

## Environments
| Environment | Workspace | Catalog | Bundle target |
|---|---|---|---|
| DEV | `https://adb-3333333333333333.13.azuredatabricks.net` | `dev_logistics` | `dev` |
| QA | `https://adb-4444444444444444.14.azuredatabricks.net` | `qa_logistics` | `qa` |
| PROD | `https://adb-5555555555555555.15.azuredatabricks.net` | `prod_logistics` | `prod` |

## Delivery rules
- Engineers deploy to DEV from their laptops with `databricks bundle deploy -t dev`.
- QA and PROD are deployed only by the pipeline, only from the `main` branch.
- Pull requests must pass `databricks bundle validate` and the unit tests (`pytest tests/`) before merge.
- PROD deployments need an approval from the data platform leads. The approval is configured on the Azure DevOps environment `databricks-prod`.
- The pipeline authenticates with the service connection `sc-databricks` (service principal `sp-logistics-deploy`, workload identity federation). Personal tokens are not allowed in pipelines.
- In QA and PROD, jobs run as the service principal `sp-logistics-jobs` (application id `11111111-2222-3333-4444-555555555555`).
