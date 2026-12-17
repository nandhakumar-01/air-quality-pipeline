
import os
import ssl
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

database_url = os.getenv("DATABASE_URL")

if not database_url:
    raise ValueError("DATABASE_URL not found in .env")

# Use pg8000 driver
database_url = database_url.replace(
    "postgresql://",
    "postgresql+pg8000://",
    1
)

# Remove unsupported connection parameters
parts = urlsplit(database_url)
blocked = {"sslmode", "channel_binding"}

params = [
    (key, value)
    for key, value in parse_qsl(parts.query)
    if key.lower() not in blocked
]

database_url = urlunsplit((
    parts.scheme,
    parts.netloc,
    parts.path,
    urlencode(params),
    parts.fragment
))

engine = create_engine(
    database_url,
    connect_args={"ssl_context": ssl.create_default_context()}
)

create_table_query = """
CREATE TABLE IF NOT EXISTS air_quality_readings (
    id BIGSERIAL PRIMARY KEY,
    city VARCHAR(100) NOT NULL,
    state VARCHAR(100),
    aqi INTEGER,
    pm25 NUMERIC(10, 2),
    pm10 NUMERIC(10, 2),
    temperature NUMERIC(6, 2),
    humidity NUMERIC(6, 2),
    recorded_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
"""

try:
    with engine.begin() as connection:
        connection.execute(text(create_table_query))

    print("Air quality table created successfully!")

except Exception as error:
    print("Table creation failed:", error)

finally:
    engine.dispose()
