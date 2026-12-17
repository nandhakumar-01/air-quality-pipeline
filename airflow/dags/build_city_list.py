import csv
import io
import zipfile

import requests

URL = "https://download.geonames.org/export/dump/cities5000.zip"

response = requests.get(URL, timeout=120)
response.raise_for_status()

cities = []
with zipfile.ZipFile(io.BytesIO(response.content)) as z:
    with z.open("cities5000.txt") as f:
        text = io.TextIOWrapper(f, encoding="utf-8")
        reader = csv.reader(text, delimiter="\t", quoting=csv.QUOTE_NONE)
        for row in reader:
            cities.append({
                "geoname_id": row[0],
                "city": row[2],
                "latitude": row[4],
                "longitude": row[5],
                "country": row[8],
                "population": int(row[14] or 0),
                "timezone": row[17],
            })

# Biggest cities first
cities.sort(key=lambda c: c["population"], reverse=True)

with open("cities.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=cities[0].keys())
    writer.writeheader()
    writer.writerows(cities)

print("Saved", len(cities), "cities to cities.csv")