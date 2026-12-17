
const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

// Fetch city-wise air quality data
export async function getCities() {
  try {
    const response = await fetch(`${API_URL}/api/cities`);

    if (!response.ok) {
      throw new Error("Failed to fetch air quality data");
    }

    return await response.json();
  } catch (error) {
    console.error("API connection error:", error);
    throw error;
  }
}

// Fetch historical pollution data
export async function getCityHistory(city, days = 7) {
  try {
    const response = await fetch(
      `${API_URL}/api/history/${encodeURIComponent(city)}?days=${days}`
    );

    if (!response.ok) {
      throw new Error("Failed to fetch historical data");
    }

    return await response.json();
  } catch (error) {
    console.error("Historical API error:", error);
    throw error;
  }
}

// Fetch analytics data
export async function getAnalytics(days = 7) {
  try {
    const response = await fetch(
      `${API_URL}/api/analytics?days=${days}`
    );

    if (!response.ok) {
      throw new Error("Failed to fetch analytics");
    }

    return await response.json();
  } catch (error) {
    console.error("Analytics API error:", error);
    throw error;
  }
}
