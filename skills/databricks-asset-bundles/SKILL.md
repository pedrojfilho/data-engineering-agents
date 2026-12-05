---
name: databricks-asset-bundles
description: Patterns for Databricks Asset Bundles - project layout, targets per environment, variables, run_as service principals, job definitions, permissions and the validate / deploy / run workflow. Use when creating, migrating or reviewing a bundle (databricks.yml and resource files).
---

# Databricks Asset Bundles

## When to use

- Moving jobs and pipelines created in the UI into version-controlled code.
- Setting up environment promotion for a Databricks project.
- Reviewing `databricks.yml` and `resources/*.yml`.

## Project layout

```
my_project/
├── databricks.yml          # bundle name, includes, variables, targets
├── resources/
│   ├── ingest_orders.job.yml
│   └── silver_orders.job.yml
├── src/                    # notebooks, Python packages, SQL
└── tests/
```

## Patterns

### Targets and variables

```yaml
bundle:
  name: sales_pipelines

include:
  - resources/*.yml

variables:
  catalog:
    description: Target catalog for this environment
  job_sp:
    description: Service principal application id that runs jobs

targets:
  dev:
    mode: development
    default: true
    workspace:
      host: https://adb-dev.example.azuredatabricks.net
    variables:
      catalog: dev_sales

  prod:
    mode: production
    workspace:
      host: https://adb-prod.example.azuredatabricks.net
      root_path: /Workspace/Shared/.bundle/${bundle.name}/${bundle.target}
    variables:
      catalog: prod_sales
    run_as:
      service_principal_name: ${var.job_sp}
```

### Job using variables and job compute

```yaml
resources:
  jobs:
    silver_orders:
      name: silver_orders
      tasks:
        - task_key: merge_orders
          notebook_task:
            notebook_path: ../src/silver/merge_orders.py
            base_parameters:
              catalog: ${var.catalog}
          job_cluster_key: small
      job_clusters:
        - job_cluster_key: small
          new_cluster:
            spark_version: 15.4.x-scala2.12
            node_type_id: Standard_D4ds_v5
            autoscale: {min_workers: 1, max_workers: 4}
      permissions:
        - group_name: sales-engineers
          level: CAN_VIEW
```

`mode: development` prefixes resource names with the user and pauses schedules, so developers do not collide or trigger production-like runs.

### Workflow

```bash
databricks bundle validate -t dev
databricks bundle deploy   -t dev
databricks bundle run      -t dev silver_orders
```

QA and PROD deploys run only from CI/CD, from the main branch.

## Anti-patterns

- Copy-pasting resource files per environment instead of using variables.
- Hard-coded catalog or schema names in notebooks; pass them as parameters.
- Production deploys from a laptop or with a personal token.
- All-purpose clusters referenced by production jobs.
- Schedules active in dev.

## Checklist

- [ ] One target per environment; dev in `mode: development`, prod in `mode: production`.
- [ ] Environment-specific values are variables.
- [ ] Prod `run_as` is a service principal.
- [ ] Jobs use job clusters or serverless.
- [ ] Permissions declared in the bundle.
- [ ] `bundle validate` runs on every PR.

## References

- Databricks Asset Bundles: https://docs.databricks.com/aws/en/dev-tools/bundles/
- Bundle configuration reference: https://docs.databricks.com/aws/en/dev-tools/bundles/settings
