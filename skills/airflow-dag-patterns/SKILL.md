---
name: airflow-dag-patterns
description: Patterns for Airflow DAGs on any deployment (open source, Astronomer, Cloud Composer, MWAA) - DAG definition rules, config-driven DAGs from YAML, environment-specific references (connections, Databricks job names, tables), cross-DAG dependencies with datasets/assets and sensors, idempotent tasks using the data interval, DAG integrity tests and a pre-deployment checklist. Use when creating, reviewing or debugging DAGs, or preparing DAGs for QA and PROD.
---

# Airflow DAG Patterns

## When to use

- Creating a DAG, often from parameters or YAML provided by another team.
- Reviewing or debugging a DAG that fails, runs at the wrong time, or points to the wrong job or table.
- Preparing a DAG for QA or PROD.

## DAG definition rules

```python
from datetime import timedelta

import pendulum
from airflow import DAG
from airflow.providers.databricks.operators.databricks import DatabricksRunNowOperator

with DAG(
    dag_id="sales__silver_orders",
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),   # static, never datetime.now()
    schedule="0 5 * * *",
    catchup=False,                                         # explicit
    max_active_runs=1,
    default_args={
        "owner": "sales-data",
        "retries": 2,
        "retry_delay": timedelta(minutes=10),
    },
    tags=["sales", "silver"],
    doc_md="Loads silver.orders from bronze. Owner: sales-data.",
) as dag:
    run_silver_orders = DatabricksRunNowOperator(
        task_id="run_silver_orders",
        databricks_conn_id="databricks_default",
        job_name="silver_orders",                          # resolved per environment, see below
        execution_timeout=timedelta(hours=2),
    )
```

- No heavy work at module level (database calls, API calls, `Variable.get` in loops): the scheduler parses DAG files constantly.
- Tasks are idempotent and use the **data interval** (`{{ data_interval_start }}`, `{{ ds }}`), never "now".
- Every task has retries, a timeout and an owner.

## Config-driven DAGs

When DAGs are generated from YAML (often provided by other teams), validate the YAML before generating anything:

```yaml
# dags/config/sales__silver_orders.yml
dag_id: sales__silver_orders
owner: sales-data
schedule: "0 5 * * *"
databricks_job_name: silver_orders
target_table:
  schema: silver
  table: orders
upstream: []
```

```yaml
# dags/config/environments/qa.yml
catalog: sales_qa
databricks_conn_id: databricks_qa
```

Rules:
- Required keys present and typed; unknown keys rejected (catches typos such as `shedule`).
- Environment-specific values (catalog, connection, workspace) live in environment files or Airflow variables/connections, **never** in the DAG YAML or code.
- The same DAG YAML deploys to QA and PROD unchanged.

## Environment-specific references

| Reference | Risk | Check |
|---|---|---|
| Databricks job name or id | Job ids differ per workspace; dev bundle jobs get a name prefix | Use job names; confirm the job exists in the target workspace |
| Catalog / schema / table | QA DAG writing to PROD | Resolve from environment config; print resolved values in task logs |
| Connection id | Wrong workspace or credentials | One connection per environment, same id name across deployments |
| Schedule | QA running on the PROD schedule against shared sources | Environment-specific schedules or paused DAGs in QA |

## Dependencies between DAGs

Prefer **data-aware scheduling** (Datasets in Airflow 2.4+, Assets in Airflow 3) over time offsets:

```python
from airflow.datasets import Dataset

silver_orders = Dataset("databricks://sales/silver/orders")

# producer task
DatabricksRunNowOperator(task_id="run_silver_orders", job_name="silver_orders", outlets=[silver_orders])

# consumer DAG
with DAG(dag_id="sales__gold_fct_orders", schedule=[silver_orders], ...):
    ...
```

If sensors are needed (`ExternalTaskSensor`):
- `mode="reschedule"` and a `timeout`, so they do not hold worker slots forever.
- The logical dates of both DAGs must line up (`execution_delta` or `execution_date_fn`), otherwise the sensor waits for a run that never exists.

Trigger rules: default `all_success`; use `all_done` only for cleanup and notification tasks.

## Testing

```python
from airflow.models import DagBag


def test_no_import_errors():
    assert not DagBag(include_examples=False).import_errors


def test_dags_follow_conventions():
    for dag_id, dag in DagBag(include_examples=False).dags.items():
        assert dag.default_args.get("owner"), f"{dag_id}: missing owner"
        assert dag.default_args.get("retries", 0) >= 1, f"{dag_id}: no retries"
        assert dag.catchup is False, f"{dag_id}: catchup must be explicit and false"
```

- Astronomer: `astro dev parse` and `astro dev pytest`.
- Any deployment: `airflow dags test <dag_id> <date>` against a non-production environment.

## Pre-deployment checklist (per environment)

- [ ] DAG parses with no import errors.
- [ ] Required parameters present; YAML validated.
- [ ] Databricks job (or other target) exists in this environment with the expected name.
- [ ] Catalog, schema and tables resolve to this environment.
- [ ] Connections exist and point to this environment.
- [ ] Upstream dependencies exist and are scheduled before (or trigger) this DAG.
- [ ] Schedule, catchup and `max_active_runs` as intended; paused state as intended.
- [ ] Alerts on failure configured.

## Anti-patterns

- `start_date=datetime.now()` or dynamic start dates.
- Dependencies by time ("upstream usually finishes by 05:00").
- Hard-coded job ids, catalogs or workspace URLs in DAG code.
- Sensors in `poke` mode without timeout.
- Large data passed through XCom.
- One giant DAG for unrelated pipelines.

## References

- Airflow best practices: https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html
- Data-aware scheduling: https://airflow.apache.org/docs/apache-airflow/stable/authoring-and-scheduling/datasets.html
- Databricks provider: https://airflow.apache.org/docs/apache-airflow-providers-databricks/stable/
