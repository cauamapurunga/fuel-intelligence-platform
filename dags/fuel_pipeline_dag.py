from datetime import timedelta

import pendulum

from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator


with DAG(
    dag_id="fuel_intelligence_pipeline",
    description="Pipeline de preços de combustíveis da ANP",
    start_date=pendulum.datetime(
        2026, 12, 8, tz="America/Fortaleza"
    ),
    schedule="0 6 * * *",
    catchup=False,
    max_active_runs=1,
    default_args={
        "owner": "data_engineering",
        "retries": 2,
        "retry_delay": timedelta(minutes=5)
    },
    tags=["anp", "etl", "fuel"]
) as dag:

    run_pipeline = BashOperator(
        task_id="run_etl",
        bash_command="fuel-pipeline",
        cwd="/opt/fuel",
        do_xcom_push=False
    )