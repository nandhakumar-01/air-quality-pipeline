
from airflow.sdk import dag, task
from airflow.providers.postgres.hooks.postgres import PostgresHook
from datetime import datetime


@dag(
    dag_id="test_neon_connection",
    start_date=datetime(2026, 12, 1),
    schedule=None,
    catchup=False,
    tags=["test", "neon"],
)
def test_neon_connection():

    @task
    def check_connection():
        hook = PostgresHook(
            postgres_conn_id="neon_postgres"
        )

        conn = hook.get_conn()
        cursor = conn.cursor()

        cursor.execute("SELECT version()")
        result = cursor.fetchone()

        print("NEON CONNECTION SUCCESSFUL!")
        print(result[0])

        cursor.close()
        conn.close()

    check_connection()


test_neon_connection()
