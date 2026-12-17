
import { useEffect, useState } from "react";

import {
  getCities,
  getCityHistory,
  getAnalytics
} from "./api";

import {
  Wind,
  Activity,
  RefreshCw,
  MapPin,
  AlertTriangle
} from "lucide-react";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
  Legend
} from "recharts";

function App() {
  const [cities, setCities] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [selectedCity, setSelectedCity] = useState("Chennai");
  const [selectedDays, setSelectedDays] = useState(7);
  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState("");

  const [analytics, setAnalytics] = useState(null);
  const [analyticsDays, setAnalyticsDays] = useState(7);
  const [analyticsLoading, setAnalyticsLoading] = useState(false);
  const [analyticsError, setAnalyticsError] = useState("");

  async function loadData() {
    try {
      setError("");
      const data = await getCities();
      setCities(data);

      if (data.length > 0) {
        setSelectedCity(current =>
          data.some(city => city.city === current)
            ? current
            : data[0].city
        );
      }
    } catch (error) {
      setError("Unable to connect to the AirPulse API.");
      console.error(error);
    } finally {
      setLoading(false);
    }
  }

  async function loadAnalytics() {
    try {
      setAnalyticsLoading(true);
      setAnalyticsError("");

      const data = await getAnalytics(analyticsDays);
      setAnalytics(data);
    } catch (error) {
      console.error(error);
      setAnalyticsError("Unable to load advanced analytics.");
    } finally {
      setAnalyticsLoading(false);
    }
  }

  useEffect(() => {
    loadData();

    const interval = setInterval(loadData, 60000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    if (!selectedCity) return;

    let cancelled = false;

    async function loadHistory() {
      setHistoryLoading(true);
      setHistoryError("");

      try {
        const result = await getCityHistory(
          selectedCity,
          selectedDays
        );

        if (!cancelled) {
          const formatted = result.history.map(item => ({
            ...item,
            time: new Date(item.recorded_at).toLocaleString(
              "en-IN",
              {
                day: "2-digit",
                month: "short",
                hour: "2-digit",
                minute: "2-digit"
              }
            )
          }));

          setHistory(formatted);
        }
      } catch (error) {
        if (!cancelled) {
          setHistory([]);
          setHistoryError("Unable to load historical data.");
          console.error(error);
        }
      } finally {
        if (!cancelled) {
          setHistoryLoading(false);
        }
      }
    }

    loadHistory();

    return () => {
      cancelled = true;
    };
  }, [selectedCity, selectedDays]);

  useEffect(() => {
    loadAnalytics();
  }, [analyticsDays]);

  function getStatus(value) {
    if (value <= 30) return "Good";
    if (value <= 60) return "Moderate";
    if (value <= 90) return "Poor";
    if (value <= 120) return "Very Poor";
    return "Severe";
  }

  function downloadCSV() {
    if (!analytics) return;

    const headers = [
      "City",
      "Average PM2.5",
      "Minimum PM2.5",
      "Maximum PM2.5",
      "Average PM10",
      "Records"
    ];

    const rows = analytics.city_statistics.map(city => [
      city.city,
      city.avg_pm25,
      city.min_pm25,
      city.max_pm25,
      city.avg_pm10,
      city.total_records
    ]);

    const csv = [
      headers,
      ...rows
    ].map(row => row.join(",")).join("\n");

    const blob = new Blob([csv], {
      type: "text/csv;charset=utf-8;"
    });

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = "airpulse-city-analytics.csv";
    link.click();

    URL.revokeObjectURL(url);
  }

  return (
    <div className="app">

      <header className="header">
        <div className="brand">
          <Wind size={30} />
          <div>
            <h1>AirPulse India</h1>
            <p>Air Quality Monitoring Platform</p>
          </div>
        </div>

        <button onClick={loadData} className="refresh">
          <RefreshCw size={17} /> Refresh
        </button>
      </header>

      <main className="container">

        <section className="welcome">
          <div>
            <h2>India Air Quality Dashboard</h2>
            <p>Monitor air pollution levels across Indian cities.</p>
          </div>
          <Activity size={45} />
        </section>

        {loading && <p>Loading air quality data...</p>}

        {error && (
          <p className="error">
            <AlertTriangle size={18} /> {error}
          </p>
        )}

        {!loading && !error && (
          <>

            <div className="section-title">
              <h2>City Overview</h2>
              <span>{cities.length} Cities</span>
            </div>

            <div className="city-grid">
              {cities.map(city => (
                <div className="city-card" key={city.city}>

                  <div className="city-heading">
                    <MapPin size={18} />
                    <h3>{city.city}</h3>
                  </div>

                  <p className="label">Average PM2.5</p>
                  <h2>{city.avg_pm25 ?? "N/A"}</h2>

                  <span className="status">
                    {city.avg_pm25 == null
                      ? "No data"
                      : getStatus(Number(city.avg_pm25))}
                  </span>

                  <div className="details">
                    <p>
                      PM10: <strong>{city.avg_pm10 ?? "N/A"}</strong>
                    </p>
                    <p>
                      Records: <strong>{city.total_records}</strong>
                    </p>
                  </div>

                  <p className="timestamp">
                    Latest:{" "}
                    {city.latest_reading
                      ? new Date(city.latest_reading).toLocaleString()
                      : "Unavailable"}
                  </p>

                </div>
              ))}
            </div>

            {/* CITY COMPARISON CHARTS */}
            <section className="charts-section">
              <h2>Pollution Analytics</h2>

              <p className="chart-description">
                Average particulate matter comparison across cities.
              </p>

              <div className="chart-grid">

                <div className="chart-card">
                  <h3>PM2.5 Comparison (µg/m³)</h3>

                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={cities}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="city" />
                      <YAxis />
                      <Tooltip />
                      <Bar
                        dataKey="avg_pm25"
                        name="Average PM2.5"
                        fill="#168cce"
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>

                <div className="chart-card">
                  <h3>PM10 Comparison (µg/m³)</h3>

                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={cities}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="city" />
                      <YAxis />
                      <Tooltip />
                      <Bar
                        dataKey="avg_pm10"
                        name="Average PM10"
                        fill="#16a085"
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>

              </div>
            </section>

            {/* HISTORICAL POLLUTION TRENDS */}
            <section className="charts-section history-section">

              <h2>Historical Pollution Trends</h2>

              <p className="chart-description">
                Explore historical PM2.5 and PM10 readings by city.
              </p>

              <div className="history-filters">

                <div>
                  <label htmlFor="city-select">Select City</label>
                  <select
                    id="city-select"
                    value={selectedCity}
                    onChange={e => setSelectedCity(e.target.value)}
                  >
                    {cities.map(city => (
                      <option key={city.city} value={city.city}>
                        {city.city}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="days-select">Time Period</label>
                  <select
                    id="days-select"
                    value={selectedDays}
                    onChange={e =>
                      setSelectedDays(Number(e.target.value))
                    }
                  >
                    <option value={7}>Last 7 days</option>
                    <option value={14}>Last 14 days</option>
                    <option value={30}>Last 30 days</option>
                  </select>
                </div>

              </div>

              <div className="chart-card history-chart">

                <h3>{selectedCity} - Pollution History</h3>

                {historyLoading && (
                  <p>Loading historical readings...</p>
                )}

                {historyError && (
                  <p className="error">{historyError}</p>
                )}

                {!historyLoading && !historyError && history.length > 0 && (
                  <>
                    <p className="chart-description">
                      {history.length} historical records available
                    </p>

                    <ResponsiveContainer width="100%" height={350}>
                      <LineChart data={history}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="time" minTickGap={35} />
                        <YAxis />
                        <Tooltip />
                        <Legend />

                        <Line
                          type="monotone"
                          dataKey="pm25"
                          name="PM2.5"
                          stroke="#168cce"
                          strokeWidth={2}
                          dot={false}
                        />

                        <Line
                          type="monotone"
                          dataKey="pm10"
                          name="PM10"
                          stroke="#16a085"
                          strokeWidth={2}
                          dot={false}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </>
                )}

                {!historyLoading &&
                  !historyError &&
                  history.length === 0 && (
                    <p>No historical records available for this period.</p>
                  )}

              </div>
            </section>

            {/* PHASE 5 - ADVANCED ANALYTICS */}
            <section className="charts-section">

              <h2>Advanced Analytics</h2>

              <p className="chart-description">
                Statistical analysis of pollution across Indian cities.
              </p>

              <div className="history-filters">
                <div>
                  <label htmlFor="analytics-days">
                    Analysis Period
                  </label>

                  <select
                    id="analytics-days"
                    value={analyticsDays}
                    onChange={e =>
                      setAnalyticsDays(Number(e.target.value))
                    }
                  >
                    <option value={7}>Last 7 days</option>
                    <option value={14}>Last 14 days</option>
                    <option value={30}>Last 30 days</option>
                  </select>
                </div>
              </div>

              {analyticsLoading && <p>Loading analytics...</p>}

              {analyticsError && (
                <p className="error">{analyticsError}</p>
              )}

              {analytics && !analyticsLoading && (
                <>

                  <div className="analytics-highlight">

                    <div className="analytics-card">
                      <h3>Highest Pollution</h3>
                      <h2>
                        {analytics.highest_pollution_city?.city ?? "N/A"}
                      </h2>
                      <p>
                        PM2.5:{" "}
                        {analytics.highest_pollution_city?.avg_pm25 ?? "N/A"}
                        {" "}µg/m³
                      </p>
                    </div>

                    <div className="analytics-card">
                      <h3>Cities Analysed</h3>
                      <h2>{analytics.city_statistics.length}</h2>
                      <p>Based on available database records</p>
                    </div>

                    <div className="analytics-card">
                      <h3>Analysis Period</h3>
                      <h2>{analytics.period_days} Days</h2>
                      <p>Selected historical period</p>
                    </div>

                  </div>

                  <div className="chart-card">
                    <h3>City Pollution Ranking</h3>

                    <p className="chart-description">
                      Lowest to highest average PM2.5
                    </p>

                    <ResponsiveContainer width="100%" height={320}>
                      <BarChart data={analytics.city_statistics}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="city" />
                        <YAxis />
                        <Tooltip />

                        <Bar
                          dataKey="avg_pm25"
                          name="Average PM2.5"
                          fill="#168cce"
                        />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>

                  <div className="chart-card">
                    <h3>Daily Pollution Summary</h3>

                    <ResponsiveContainer width="100%" height={320}>
                      <LineChart data={analytics.daily_summary}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="date" />
                        <YAxis />
                        <Tooltip />
                        <Legend />

                        <Line
                          type="monotone"
                          dataKey="avg_pm25"
                          name="PM2.5"
                          stroke="#168cce"
                          strokeWidth={2}
                        />

                        <Line
                          type="monotone"
                          dataKey="avg_pm10"
                          name="PM10"
                          stroke="#16a085"
                          strokeWidth={2}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>

                  <div className="chart-card">
                    <h3>City Statistics</h3>

                    <div className="analytics-table-wrapper">
                      <table className="analytics-table">
                        <thead>
                          <tr>
                            <th>City</th>
                            <th>Avg PM2.5</th>
                            <th>Min PM2.5</th>
                            <th>Max PM2.5</th>
                            <th>Avg PM10</th>
                            <th>Records</th>
                          </tr>
                        </thead>

                        <tbody>
                          {analytics.city_statistics.map(city => (
                            <tr key={city.city}>
                              <td>{city.city}</td>
                              <td>{city.avg_pm25}</td>
                              <td>{city.min_pm25}</td>
                              <td>{city.max_pm25}</td>
                              <td>{city.avg_pm10}</td>
                              <td>{city.total_records}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>

                    <button
                      className="refresh"
                      onClick={downloadCSV}
                    >
                      Download CSV
                    </button>
                  </div>

                </>
              )}

            </section>

          </>
        )}

        <footer>
          <p>
            AirPulse India | Data powered by Open-Meteo and Neon PostgreSQL
          </p>

          <small>
            PM2.5 and PM10 values are database averages, not official AQI
            classifications. Open-Meteo provides model-based estimates.
          </small>
        </footer>

      </main>
    </div>
  );
}

export default App;
