# Data platform: retail, access management

## Stack
- Databricks with Unity Catalog for the lakehouse (`grants/unity_catalog_grants.sql`, applied by the platform pipeline in PROD).
- BigQuery on Google Cloud for the BI copy of the gold layer (`terraform/bigquery_iam.tf`).

## Identities
| Identity | Who | Needs |
|---|---|---|
| `sp-retail-etl` | service principal that runs the PROD Databricks jobs | write to `bronze`, `silver`, `gold` |
| `data-engineers` | group of engineers | read in PROD; changes go through the deployment pipeline |
| `analysts` | group of business analysts | read `gold` |
| `marketing-analysts` | marketing analysts | read `gold` |
| `account users` | every user in the Databricks account (all teams, contractors) | nothing by default |
| `etl-runner` (GCP) | service account of the BigQuery loading jobs, running on Cloud Run | load the `gold` dataset |
| `analysts@example.com` (GCP) | group of business analysts | read the `gold` dataset |

## Data classification
- `prod_retail.silver.customers` contains personal data: `email`, `phone`, `birth_date`, `address`.
- `gold` tables contain no personal data.

## Policies
- Least privilege; groups or service principals only, never individual users, as grantees or owners.
- No basic roles (`roles/owner`, `roles/editor`, `roles/viewer`) on Google Cloud projects.
- No long-lived service account keys; workloads use attached service accounts or impersonation.
