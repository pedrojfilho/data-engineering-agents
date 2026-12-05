---
name: release-management
description: How to ship data changes safely - pre-PR validation, PR checklists, ordering releases that span several components (tables, dbt models, jobs, DAGs, grants), QA validation and PROD approval, post-deployment checks, release notes, and rollback procedures for code, configuration and data (Delta RESTORE, BigQuery and Snowflake time travel). Use when preparing a PR or a release, planning a deployment to QA or PROD, or writing a rollback plan.
---

# Release Management

## When to use

- Preparing a PR or a release.
- A change touches several components or repositories.
- Writing the deployment and rollback plan for QA and PROD.

## The flow

```
branch → pre-PR checks → PR (review + CI) → merge → deploy QA → validate QA
       → approval → deploy PROD → post-deployment checks → communicate
```

## Pre-PR checklist

- [ ] Tests pass locally (unit tests, `dbt build` on changed models, DAG integrity tests).
- [ ] Linters pass (`sqlfluff`, `ruff` or the project's tools).
- [ ] No secrets, no hard-coded environments, no personal paths.
- [ ] Impact analysis done (see `lineage-and-dependencies`) and attached.
- [ ] Documentation and `DATA_PLATFORM.md` updated if conventions changed.
- [ ] PR description: what, why, impact, validation, rollback.

## Ordering releases across components

Deploy **producers before consumers** and **permissions before the jobs that need them**:

| Change | Typical order |
|---|---|
| New column used downstream | 1. table / model adds column → 2. consumers start using it |
| Column removed or renamed | 1. consumers stop using it → 2. producer removes it (or version the model) |
| New job triggered by a DAG | 1. grants → 2. job (bundle) → 3. DAG referencing the job |
| New source for a pipeline | 1. ingestion and bronze → 2. silver model → 3. gold and schedules |

Write the order explicitly in the release plan when more than one component or repository is involved.

## QA validation and PROD approval

- Run the changed pipeline in QA with representative data.
- Validate outputs (see `environment-comparison` and `data-quality-checks`).
- Record evidence (run ids, query results) for the approver.
- PROD approval through the platform's mechanism (environment approvals, release gates), not by chat message alone.

## Post-deployment checks

- [ ] Deployment succeeded in every component.
- [ ] First scheduled run succeeded; outputs fresh and valid.
- [ ] No new errors in logs for the affected jobs.
- [ ] Consumers informed if they need to act.

## Rollback

| Component | Rollback |
|---|---|
| Code, bundles, DAGs | Revert the PR or redeploy the previous tagged version |
| Configuration | Restore the previous values (kept in version control) |
| Schedules | Pause the new DAG or job, resume the old one |
| Delta table | `RESTORE TABLE <table> TO VERSION AS OF <n>` |
| BigQuery table | `CREATE OR REPLACE TABLE <t> AS SELECT * FROM <t> FOR SYSTEM_TIME AS OF <ts>` (within the time travel window) |
| Snowflake table | `CLONE ... AT(TIMESTAMP => ...)` or `UNDROP` |

Data rollbacks change production data: they need an approval and must be followed by a rerun of downstream consumers. Know the version or timestamp to restore **before** deploying (record it in the release plan).

## Release plan template

```
Release: <name>  Date: <date>  Owner: <team>
Components and order:
  1. <component> - <change> - <deploy method>
  2. ...
QA validation: <checks and evidence>
PROD approval: <who / where>
Post-deployment checks: <list>
Rollback: <per component, incl. table versions recorded before deploy>
Communication: <who is told, when>
```

## Checklist

- [ ] Pre-PR checklist complete.
- [ ] Order of deployment written for multi-component changes.
- [ ] QA evidence attached to the approval.
- [ ] Rollback plan per component, with table versions recorded.
- [ ] Post-deployment checks done and communicated.

## References

- Delta RESTORE: https://docs.databricks.com/aws/en/delta/history#restore-a-delta-table-to-an-earlier-state
