import csv
import requests

URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

# City name -> (latitude, longitude)
cities = {
    "Chennai": (13.08, 80.27),
    "Delhi": (28.61, 77.21),
    "Mumbai": (19.08, 72.88),
    "Bengaluru": (12.97, 77.59),
}

rows = []

for city, (lat, lon) in cities.items():
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "pm2_5,pm10",
        "timezone": "Asia/Kolkata",
    }
    response = requests.get(URL, params=params, timeout=30)
    data = response.json()

    times = data["hourly"]["time"]
    pm25 = data["hourly"]["pm2_5"]
    pm10 = data["hourly"]["pm10"]

    for t, a, b in zip(times, pm25, pm10):
        rows.append([city, t, a, b])

# Save everything to a CSV file
with open("air_quality.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["city", "time", "pm2_5", "pm10"])
    writer.writerows(rows)

print("Saved", len(rows), "rows to air_quality.csv")