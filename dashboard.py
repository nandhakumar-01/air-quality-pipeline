import pandas as pd
import psycopg2
import streamlit as st

st.set_page_config(page_title="Air Quality Dashboard", layout="wide")
st.title("Air Quality Dashboard")


@st.cache_data(ttl=300)
def load_data():
    conn = psycopg2.connect(
        host="localhost", port=5432,
        dbname="airquality", user="admin", password="admin",
    )
    cur = conn.cursor()
    cur.execute("SELECT city, time, pm2_5, pm10 FROM air_quality ORDER BY time")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return pd.DataFrame(rows, columns=["city", "time", "pm2_5", "pm10"])


df = load_data()
all_cities = sorted(df["city"].unique())

cities = st.multiselect("Cities", all_cities, default=all_cities)
pollutant = st.radio("Pollutant", ["pm2_5", "pm10"], horizontal=True)

filtered = df[df["city"].isin(cities)]

st.subheader("Trend over time")
st.line_chart(filtered.pivot(index="time", columns="city", values=pollutant))

st.subheader("Average by city")
avg = filtered.groupby("city")[pollutant].mean().round(1).sort_values(ascending=False)
st.bar_chart(avg)

st.subheader("Latest readings")
st.dataframe(filtered.sort_values("time", ascending=False).head(50))