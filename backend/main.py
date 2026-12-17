from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, Query
from dotenv import load_dotenv
import os
import psycopg
from psycopg.rows import dict_row

load_dotenv(override=True)

DATABASE_URL = os.getenv("DATABASE_URL")

app = FastAPI(
    title="AirPulse India API",
    description="Air quality data for Indian cities",
    version="1.0"
)
allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]

frontend_url = os.getenv("FRONTEND_URL")

if frontend_url:
    allowed_origins.append(frontend_url.rstrip("/"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_connection():
    if not DATABASE_URL:
        raise ValueError("DATABASE_URL is missing in .env")
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


@app.get("/")
def home():
    return {
        "message": "Welcome to AirPulse India API",
        "status": "running"
    }


@app.get("/health/db")
def database_health():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT version();")
            result = cur.fetchone()

    return {
        "database": "connected",
        "version": result["version"]
    }


@app.get("/api/cities")
def get_cities():
    query = """
        SELECT
            city,
            COUNT(*) AS total_records,
            ROUND(AVG(pm25)::numeric, 2) AS avg_pm25,
            ROUND(AVG(pm10)::numeric, 2) AS avg_pm10,
            MAX(recorded_at) AS latest_reading
        FROM air_quality_readings
        GROUP BY city
        ORDER BY city;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query)
            return cur.fetchall()
        
@app.get("/api/history/{city}")
def get_city_history(
    city: str,
    days: int = Query(default=7, ge=1, le=30)
):
    query = """
        SELECT
            city,
            pm25,
            pm10,
            recorded_at
        FROM air_quality_readings
        WHERE LOWER(city) = LOWER(%s)
          AND recorded_at >= NOW() - (%s * INTERVAL '1 day')
        ORDER BY recorded_at ASC;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (city, days))
            records = cur.fetchall()

    return {
        "city": city,
        "days": days,
        "total_records": len(records),
        "history": records
    }

@app.get("/api/analytics")
def get_analytics(
    days: int = Query(default=7, ge=1, le=30)
):
    city_query = """
        SELECT
            city,
            COUNT(*) AS total_records,

            ROUND(AVG(pm25)::numeric, 2) AS avg_pm25,
            ROUND(MIN(pm25)::numeric, 2) AS min_pm25,
            ROUND(MAX(pm25)::numeric, 2) AS max_pm25,

            ROUND(AVG(pm10)::numeric, 2) AS avg_pm10,
            ROUND(MIN(pm10)::numeric, 2) AS min_pm10,
            ROUND(MAX(pm10)::numeric, 2) AS max_pm10

        FROM air_quality_readings

        WHERE recorded_at >= NOW() - (%s * INTERVAL '1 day')

        GROUP BY city
        ORDER BY AVG(pm25) ASC;
    """

    daily_query = """
        SELECT
            DATE(recorded_at) AS date,
            ROUND(AVG(pm25)::numeric, 2) AS avg_pm25,
            ROUND(AVG(pm10)::numeric, 2) AS avg_pm10

        FROM air_quality_readings

        WHERE recorded_at >= NOW() - (%s * INTERVAL '1 day')

        GROUP BY DATE(recorded_at)
        ORDER BY date ASC;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute(city_query, (days,))
            city_stats = cur.fetchall()

            cur.execute(daily_query, (days,))
            daily_summary = cur.fetchall()

    highest_city = (
        max(city_stats, key=lambda x: float(x["avg_pm25"]))
        if city_stats else None
    )

    return {
        "period_days": days,
        "city_statistics": city_stats,
        "highest_pollution_city": highest_city,
        "daily_summary": daily_summary
    }

