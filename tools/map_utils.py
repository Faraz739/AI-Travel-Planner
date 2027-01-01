from __future__ import annotations

import json
import re
from typing import Any
import folium
import requests

DAY_COLORS = [
    "blue",
    "green",
    "purple",
    "orange",
    "red",
    "cadetblue",
    "darkgreen",
]


def _clean_json_str(raw: str) -> str:
    """Remove trailing commas that LLMs sometimes emit."""
    return re.sub(r",\s*([}\]])", r"\1", raw.strip())


def extract_locations_json(text: str) -> tuple[str, list[dict[str, Any]]]:
    """Extract a locations JSON block even if the LLM omits the 'json' fence tag."""
    patterns = [
        re.compile(r"```(?:json)?\s*(\{.*?\"locations\".*?\})\s*```", re.DOTALL | re.IGNORECASE),
        re.compile(r"(\{\s*\"locations\"\s*:\s*\[.*?\]\s*\})", re.DOTALL),
    ]

    for pattern in patterns:
        for match in pattern.finditer(text):
            raw = _clean_json_str(match.group(1))
            try:
                data = json.loads(raw)
                if isinstance(data, dict) and isinstance(data.get("locations"), list):
                    locations = [
                        loc for loc in data["locations"]
                        if isinstance(loc, dict) and loc.get("name")
                    ]
                    clean_text = (text[: match.start()] + text[match.end() :]).strip()
                    # Also strip stray headings like "### Map Plotting" left behind
                    clean_text = re.sub(
                        r"#{1,4}\s*(?:JSON|Map Plotting|Locations JSON).*$",
                        "",
                        clean_text,
                        flags=re.IGNORECASE | re.MULTILINE,
                    ).strip()
                    return clean_text, locations
            except json.JSONDecodeError:
                continue

    return text, []


def geocode_place(name: str, destination_hint: str = "") -> tuple[float, float] | None:
    query = f"{name}, {destination_hint}".strip(", ") if destination_hint else name
    for candidate in (query, name):
        try:
            resp = requests.get(
                "https://geocoding-api.open-meteo.com/v1/search",
                params={"name": candidate, "count": 1, "language": "en", "format": "json"},
                timeout=8,
            )
            resp.raise_for_status()
            results = resp.json().get("results") or []
            if results:
                return float(results[0]["latitude"]), float(results[0]["longitude"])
        except Exception:
            continue
    return None


def build_itinerary_map(
    locations: list[dict[str, Any]],
    destination_hint: str = "",
) -> folium.Map | None:
    plotted: list[dict[str, Any]] = []
    for loc in locations:
        lat = loc.get("lat")
        lon = loc.get("lon")
        if lat is None or lon is None:
            coords = geocode_place(str(loc["name"]), destination_hint)
            if not coords:
                continue
            lat, lon = coords
        try:
            lat_f, lon_f = float(lat), float(lon)
        except (TypeError, ValueError):
            continue
        plotted.append({
            "name": str(loc.get("name", "Stop")),
            "day": int(loc.get("day") or 1),
            "note": str(loc.get("note", "")),
            "lat": lat_f,
            "lon": lon_f,
        })

    if not plotted:
        return None

    avg_lat = sum(p["lat"] for p in plotted) / len(plotted)
    avg_lon = sum(p["lon"] for p in plotted) / len(plotted)
    fmap = folium.Map(location=[avg_lat, avg_lon], zoom_start=12, tiles="OpenStreetMap")

    # Group stops by day to draw route lines
    by_day: dict[int, list[dict[str, Any]]] = {}
    bounds: list[list[float]] = []

    for idx, p in enumerate(plotted, start=1):
        color = DAY_COLORS[(p["day"] - 1) % len(DAY_COLORS)]
        popup_html = f"<b>{idx}. {p['name']}</b><br>Day {p['day']}<br>{p['note']}"
        folium.Marker(
            location=[p["lat"], p["lon"]],
            popup=folium.Popup(popup_html, max_width=260),
            tooltip=f"Day {p['day']}: {p['name']}",
            icon=folium.Icon(color=color, icon="info-sign"),
        ).add_to(fmap)
        bounds.append([p["lat"], p["lon"]])
        by_day.setdefault(p["day"], []).append(p)

    # Draw PolyLine routes connecting each day's stops in order
    for day, stops in sorted(by_day.items()):
        if len(stops) >= 2:
            color = DAY_COLORS[(day - 1) % len(DAY_COLORS)]
            coords = [[s["lat"], s["lon"]] for s in stops]
            folium.PolyLine(
                locations=coords,
                color=color,
                weight=4,
                opacity=0.8,
                tooltip=f"Day {day} Route",
            ).add_to(fmap)

    if len(bounds) > 1:
        fmap.fit_bounds(bounds, padding=(25, 25))
    return fmap
