import csv
import psycopg2

conn = psycopg2.connect(
    host="localhost",
    port=5432,
    dbname="airquality",
    user="Nandha",
    password="123456789",
)
cur = conn.cursor()

# Create the table (if it doesn't exist yet)
cur.execute("""
    CREATE TABLE IF NOT EXISTS air_quality (
        city TEXT,
        time TIMESTAMP,
        pm2_5 DOUBLE PRECISION,
        pm10 DOUBLE PRECISION,
        PRIMARY KEY (city, time)
    )
""")

# Read the CSV and insert each row
with open("air_quality.csv") as f:
    reader = csv.DictReader(f)
    for row in reader:
        pm25 = float(row["pm2_5"]) if row["pm2_5"] else None
        pm10 = float(row["pm10"]) if row["pm10"] else None
        cur.execute(
            """
            INSERT INTO air_quality (city, time, pm2_5, pm10)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (city, time) DO NOTHING
            """,
            (row["city"], row["time"], pm25, pm10),
        )

conn.commit()
cur.close()
conn.close()
print("Loaded data into Postgres")