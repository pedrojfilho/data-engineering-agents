from datetime import datetime, timedelta

from airflow import DAG
from airflow.providers.databricks.operators.databricks import DatabricksRunNowOperator

default_args = {
    "owner": "sales-data",
    "retries": 2,
    "retry_delay": timedelta(minutes=10),
}

with DAG(
    dag_id="sales_daily",
    schedule="0 5 * * *",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    default_args=default_args,
    tags=["sales"],
) as dag:
    run_sales_job = DatabricksRunNowOperator(
        task_id="run_sales_daily_job",
        databricks_conn_id="databricks_default",
        job_name="sales_daily_prod",
        job_parameters={"run_date": "{{ ds }}"},
    )
