import os
from datetime import datetime, timedelta

from airflow import DAG
from airflow.providers.databricks.operators.databricks import DatabricksRunNowOperator

ENV = os.environ["DEPLOYMENT_ENV"]

with DAG(
    dag_id="finance_daily",
    schedule="0 7 * * *",
    start_date=datetime(2023, 1, 1),
    default_args={"owner": "finance-data", "retries": 1, "retry_delay": timedelta(minutes=15)},
    tags=["finance"],
) as dag:
    build_revenue = DatabricksRunNowOperator(
        task_id="build_revenue_mart",
        databricks_conn_id="databricks_default",
        job_name=f"finance_revenue_{ENV}",
        job_parameters={"run_date": "{{ ds }}"},
    )
