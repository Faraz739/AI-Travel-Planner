from __future__ import annotations

from crewai import Agent, LLM
from tools.search_tool import tavily_search_tool
from tools.weather_tool import open_meteo_weather_tool


def build_travel_agents(llm: LLM) -> tuple[Agent, Agent, Agent]:
    researcher = Agent(
        role="Travel Research Specialist",
        goal="Find accurate, up-to-date attractions, dining options, neighborhoods, and practical travel tips.",
        backstory="An experienced destination researcher who verifies spots with live web search.",
        tools=[tavily_search_tool],
        llm=llm,
        verbose=False,
        allow_delegation=False,
        max_iter=2,
    )

    weather_analyst = Agent(
        role="Weather & Packing Analyst",
        goal="Retrieve current weather and 7-day forecasts and translate them into clear packing advice.",
        backstory="A meteorologist-minded travel advisor focused on comfort and rain/heat readiness.",
        tools=[open_meteo_weather_tool],
        llm=llm,
        verbose=False,
        allow_delegation=False,
        max_iter=2,
    )

    planner = Agent(
        role="Itinerary Planner & Coordinator",
        goal="Synthesize research, weather, user constraints, and chat memory into realistic itineraries and follow-up edits.",
        backstory="A senior trip coordinator who balances pacing, transit, budget, and conversational context.",
        llm=llm,
        verbose=False,
        allow_delegation=False,
        max_iter=2,
    )

    return researcher, weather_analyst, planner
