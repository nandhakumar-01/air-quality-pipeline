
import os
import ssl
import requests

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

# -----------------------------------
# 1. DATABASE CONNECTION
# -----------------------------------

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL missing in .env")

db_url = make_url(DATABASE_URL)

db_url = db_url.set(
    drivername="postgresql+pg8000",
    query={
        key: value
        for key, value in db_url.query.items()
        if key.lower() not in ("sslmode", "channel_binding")
    }
)

engine = create_engine(
    db_url,
    connect_args={
        "ssl_context": ssl.create_default_context()
    }
)

# -----------------------------------
# 2. CITY CONFIGURATION
# -----------------------------------

cities = {
    "Chennai": {
        "state": "Tamil Nadu",
        "latitude": 13.0827,
        "longitude": 80.2707
    },
    "Coimbatore": {
        "state": "Tamil Nadu",
        "latitude": 11.0168,
        "longitude": 76.9558
    },
    "Erode": {
        "state": "Tamil Nadu",
        "latitude": 11.3410,
        "longitude": 77.7172
    },
    "Bengaluru": {
        "state": "Karnataka",
        "latitude": 12.9716,
        "longitude": 77.5946
    },
    "Hyderabad": {
        "state": "Telangana",
        "latitude": 17.3850,
        "longitude": 78.4867
    },
    "Mumbai": {
        "state": "Maharashtra",
        "latitude": 19.0760,
        "longitude": 72.8777
    },
    "Delhi": {
        "state": "Delhi",
        "latitude": 28.6139,
        "longitude": 77.2090
    }
}

API_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

IST = ZoneInfo("Asia/Kolkata")

# -----------------------------------
# 3. CREATE DUPLICATE PROTECTION
# -----------------------------------

with engine.begin() as connection:
    connection.execute(text("""
        CREATE UNIQUE INDEX IF NOT EXISTS
        uq_air_quality_city_recorded_at
        ON air_quality_readings(city, recorded_at);
    """))

# -----------------------------------
# 4. FETCH DATA FROM API
# -----------------------------------

def fetch_city_data(city, details):

    params = {
        "latitude": details["latitude"],
        "longitude": details["longitude"],
        "hourly": "pm2_5,pm10",
        "timezone": "Asia/Kolkata",
        "past_days": 1,
        "forecast_days": 1
    }

    response = requests.get(
        API_URL,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    data = response.json()
    hourly = data["hourly"]

    times = hourly["time"]
    pm25 = hourly["pm2_5"]
    pm10 = hourly["pm10"]

    now = datetime.now(IST).replace(
        minute=0, second=0, microsecond=0
    )

    start_time = now - timedelta(hours=24)

    records = []

    for i, timestamp in enumerate(times):

        recorded_at = datetime.strptime(
            timestamp, "%Y-%m-%dT%H:%M"
        ).replace(tzinfo=IST)

        # Only store the past 24 hours.
        # Do not mix forecasts into historical readings.
        if start_time <= recorded_at <= now:

            if pm25[i] is None and pm10[i] is None:
                continue

            records.append({
                "city": city,
                "state": details["state"],
                "pm25": pm25[i],
                "pm10": pm10[i],
                "recorded_at": recorded_at
            })

    return records


# -----------------------------------
# 5. INSERT DATA INTO NEON
# -----------------------------------

insert_query = text("""
    INSERT INTO air_quality_readings
    (city, state, pm25, pm10, recorded_at)
    VALUES
    (:city, :state, :pm25, :pm10, :recorded_at)
    ON CONFLICT (city, recorded_at) DO NOTHING
""")

total_inserted = 0
total_fetched = 0

try:

    print("\nAIRPULSE INDIA - MULTI CITY PIPELINE")
    print("=" * 45)

    for city, details in cities.items():

        try:

            records = fetch_city_data(city, details)

            total_fetched += len(records)

            if records:

                with engine.begin() as connection:
                    result = connection.execute(
                        insert_query, records
                    )

                inserted = result.rowcount
                total_inserted += inserted

                print(
                    f"{city}: {inserted} new records "
                    f"({len(records)} fetched)"
                )

            else:
                print(f"{city}: No historical records available")

        except requests.RequestException as error:
            print(f"{city}: API error - {error}")

        except Exception as error:
            print(f"{city}: Database error - {error}")

    print("=" * 45)
    print("PIPELINE COMPLETED")
    print("Total fetched:", total_fetched)
    print("Total inserted:", total_inserted)

except Exception as error:
    print("Pipeline failed:", error)

finally:
    engine.dispose()
