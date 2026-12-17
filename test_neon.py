
import os
import ssl
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL not found in .env")

# Switch to pg8000
DATABASE_URL = DATABASE_URL.replace(
    "postgresql://",
    "postgresql+pg8000://",
    1
)

# Remove parameters unsupported by pg8000
parts = urlsplit(DATABASE_URL)

blocked_params = {"sslmode", "channel_binding"}

query_params = [
    (key, value)
    for key, value in parse_qsl(parts.query)
    if key.lower() not in blocked_params
]

DATABASE_URL = urlunsplit((
    parts.scheme,
    parts.netloc,
    parts.path,
    urlencode(query_params),
    parts.fragment
))

# Secure SSL connection
ssl_context = ssl.create_default_context()

engine = create_engine(
    DATABASE_URL,
    connect_args={"ssl_context": ssl_context}
)

try:
    with engine.connect() as connection:
        result = connection.execute(text("SELECT version()"))
        print("Neon PostgreSQL Connected Successfully!")
        print(result.fetchone()[0])

except Exception as error:
    print("Connection failed:", error)

finally:
    engine.dispose()
