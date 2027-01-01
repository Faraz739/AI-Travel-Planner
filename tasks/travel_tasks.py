from __future__ import annotations

from crewai import Agent, Task


def build_travel_tasks(
    researcher: Agent,
    weather_analyst: Agent,
    planner: Agent,
    user_message: str,
    memory_context: str,
    preferences_summary: str,
) -> list[Task]:
    research_task = Task(
        description=(
            f"User request: {user_message}\n"
            f"Preferences: {preferences_summary}\n"
            "Use Tavily Travel Search to gather top attractions, local food spots, "
            "neighborhoods, and practical tips for the relevant destination(s)."
        ),
        expected_output="Concise bulleted research summary with place names, categories, and tips.",
        agent=researcher,
    )

    weather_task = Task(
        description=(
            f"User request: {user_message}\n"
            f"Preferences: {preferences_summary}\n"
            "Use Open-Meteo Weather Forecast for the destination city and provide "
            "temperature ranges, rain risk, and packing recommendations."
        ),
        expected_output="Weather summary and concise packing checklist.",
        agent=weather_analyst,
    )

    planning_task = Task(
        description=(
            f"Recent conversation memory:\n{memory_context}\n\n"
            f"Current user message: {user_message}\n"
            f"Preferences: {preferences_summary}\n\n"
            "Combine the research and weather findings to answer the user's request or apply "
            "requested follow-up edits. Return a well-structured Markdown response.\n"
            "Use pure Markdown links like [Open Route](https://...) — NEVER output raw HTML tags like <a href=...>.\n"
            "At the very end, include ONE fenced JSON block for map plotting:\n"
            "```json\n"
            '{"locations": [{"name": "Place Name", "day": 1, "note": "Short note", "lat": 0.0, "lon": 0.0}]}\n'
            "```\n"
            "Use real coordinates when known, or omit lat/lon so the app can geocode."
        ),
        expected_output="Markdown travel response followed by a single JSON locations block.",
        agent=planner,
        context=[research_task, weather_task],
    )
        agent=planner,
        context=[research_task, weather_task],
    )

    return [research_task, weather_task, planning_task]
