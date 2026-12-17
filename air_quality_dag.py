from datetime import datetime

import psycopg2
import requests
from airflow.sdk import dag, task

URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

CITIES = {
    "Chennai": (13.08, 80.27),
    "Delhi": (28.61, 77.21),
    "Mumbai": (19.08, 72.88),
    "Bengaluru": (12.97, 77.59),
}


@dag(
    dag_id="air_quality_pipeline",
    schedule="@hourly",
    start_date=datetime(2026, 12, 1),
    catchup=False,
    tags=["air-quality"],
)
def air_quality_pipeline():

    @task(retries=2)
    def extract():
        rows = []
        for city, (lat, lon) in CITIES.items():
            params = {
                "latitude": lat,
                "longitude": lon,
                "hourly": "pm2_5,pm10",
                "timezone": "Asia/Kolkata",
            }
            response = requests.get(URL, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()["hourly"]
            for t, a, b in zip(data["time"], data["pm2_5"], data["pm10"]):
                rows.append([city, t, a, b])
        return rows

    @task
    def load(rows):
        # host.docker.internal lets this container reach Postgres on your PC
        conn = psycopg2.connect(
            host="host.docker.internal",
            port=5432,
            dbname="airquality",
            user="admin",
            password="admin",
        )
        cur = conn.cursor()
        for city, t, a, b in rows:
            cur.execute(
                """
                INSERT INTO air_quality (city, time, pm2_5, pm10)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (city, time)
                DO UPDATE SET pm2_5 = EXCLUDED.pm2_5, pm10 = EXCLUDED.pm10
                """,
                (city, t, a, b),
            )
        conn.commit()
        cur.close()
        conn.close()
        print(f"Loaded {len(rows)} rows")

    load(extract())


air_quality_pipeline()