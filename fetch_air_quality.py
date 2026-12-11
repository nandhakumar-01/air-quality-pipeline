import requests

url = "https://air-quality-api.open-meteo.com/v1/air-quality"
params = {
    "latitude": 13.08,
    "longitude": 80.27,
    "hourly": "pm2_5,pm10",
    "timezone": "Asia/Kolkata",
}

response = requests.get(url, params=params, timeout=30)
data = response.json()

times = data["hourly"]["time"]
pm25 = data["hourly"]["pm2_5"]

for i in range(5):
    print(times[i], "PM2.5:", pm25[i])