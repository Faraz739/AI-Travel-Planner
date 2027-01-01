from __future__ import annotations

import requests
from crewai.tools import tool

WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    80: "Rain showers",
    95: "Thunderstorm",
}


@tool("Open-Meteo Weather Forecast")
def open_meteo_weather_tool(city: str) -> str:
    """Fetch current weather and a 7-day forecast for a city using Open-Meteo (no API key required)."""
    try:
        geo_resp = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1, "language": "en", "format": "json"},
            timeout=10,
        )
        geo_resp.raise_for_status()
        geo_results = geo_resp.json().get("results") or []
        if not geo_results:
            return f"Could not geocode destination: {city}"

        place = geo_results[0]
        lat = place["latitude"]
        lon = place["longitude"]
        resolved_name = f"{place.get('name', city)}, {place.get('country', '')}".strip(", ")

        wx_resp = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,weather_code,wind_speed_10m",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                "timezone": "auto",
                "forecast_days": 7,
            },
            timeout=10,
        )
        wx_resp.raise_for_status()
        payload = wx_resp.json()

        current = payload.get("current", {})
        curr_temp = current.get("temperature_2m", "N/A")
        curr_code = current.get("weather_code", -1)
        curr_desc = WEATHER_CODES.get(curr_code, f"Code {curr_code}")

        daily = payload.get("daily", {})
        dates = daily.get("time", [])
        tmax = daily.get("temperature_2m_max", [])
        tmin = daily.get("temperature_2m_min", [])
        precip = daily.get("precipitation_probability_max", [])
        codes = daily.get("weather_code", [])

        forecast_lines = [
            f"Weather for **{resolved_name}** ({lat:.2f}, {lon:.2f})",
            f"Current: {curr_temp}°C, {curr_desc}, wind {current.get('wind_speed_10m', 'N/A')} km/h",
            "7-Day Forecast:",
        ]
        for i in range(min(len(dates), 7)):
            desc = WEATHER_CODES.get(codes[i] if i < len(codes) else -1, "Variable")
            p = precip[i] if i < len(precip) and precip[i] is not None else 0
            forecast_lines.append(
                f"  - {dates[i]}: {tmin[i]}°C to {tmax[i]}°C | {desc} | Precip chance: {p}%"
            )
        return "\n".join(forecast_lines)
    except Exception as exc:
        return f"Weather lookup failed for '{city}': {exc}"
