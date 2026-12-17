
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import requests

from airflow.sdk import dag, task
from airflow.providers.postgres.hooks.postgres import PostgresHook


URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

CITIES = {
    "Chennai": ("Tamil Nadu", 13.0827, 80.2707),
    "Coimbatore": ("Tamil Nadu", 11.0168, 76.9558),
    "Erode": ("Tamil Nadu", 11.3410, 77.7172),
    "Bengaluru": ("Karnataka", 12.9716, 77.5946),
    "Hyderabad": ("Telangana", 17.3850, 78.4867),
    "Mumbai": ("Maharashtra", 19.0760, 72.8777),
    "Delhi": ("Delhi", 28.6139, 77.2090),
}

IST = ZoneInfo("Asia/Kolkata")


@dag(
    dag_id="air_quality_pipeline",
    start_date=datetime(2026, 12, 1, tzinfo=IST),
    schedule="@hourly",
    catchup=False,
    tags=["air-quality", "india"],
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=5),
    },
)
def air_quality_pipeline():

    @task
    def extract_transform_load():

        now = datetime.now(IST)
        cutoff = now - timedelta(hours=24)

        hook = PostgresHook(
            postgres_conn_id="neon_postgres"
        )

        conn = hook.get_conn()
        cursor = conn.cursor()

        total_inserted = 0

        try:
            for city, details in CITIES.items():

                state, latitude, longitude = details

                params = {
                    "latitude": latitude,
                    "longitude": longitude,
                    "hourly": "pm2_5,pm10",
                    "timezone": "Asia/Kolkata",
                    "past_days": 1,
                    "forecast_days": 1,
                }

                response = requests.get(
                    URL,
                    params=params,
                    timeout=30,
                )
                response.raise_for_status()

                data = response.json()
                hourly = data["hourly"]

                for i, timestamp in enumerate(hourly["time"]):

                    recorded_at = datetime.fromisoformat(
                        timestamp
                    ).replace(tzinfo=IST)

                    if recorded_at < cutoff or recorded_at > now:
                        continue

                    pm25 = hourly["pm2_5"][i]
                    pm10 = hourly["pm10"][i]

                    if pm25 is None or pm10 is None:
                        continue

                    cursor.execute(
                        """
                        INSERT INTO air_quality_readings
                        (city, state, pm25, pm10, recorded_at)
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (city, recorded_at)
                        DO UPDATE SET
                            state = EXCLUDED.state,
                            pm25 = EXCLUDED.pm25,
                            pm10 = EXCLUDED.pm10
                        """,
                        (
                            city,
                            state,
                            pm25,
                            pm10,
                            recorded_at,
                        ),
                    )

                    total_inserted += 1

            conn.commit()

            print("AIRPULSE INDIA PIPELINE SUCCESSFUL")
            print(f"Records processed: {total_inserted}")

        except Exception:
            conn.rollback()
            raise

        finally:
            cursor.close()
            conn.close()

    extract_transform_load()


air_quality_pipeline()
