from __future__ import annotations

from typing import Any
from crewai import Crew, LLM, Process
from agents.travel_agents import build_travel_agents
from config import AppConfig, GEMINI_MODEL, GROQ_MODEL
from tasks.travel_tasks import build_travel_tasks
from tools.map_utils import extract_locations_json


def format_memory(messages: list[dict[str, str]], max_turns: int = 8) -> str:
    recent = messages[-max_turns:]
    if not recent:
        return "None"
    return "\n".join(f"{m['role'].capitalize()}: {m['content'][:500]}" for m in recent)


def _candidate_models(config: AppConfig) -> list[tuple[str, str]]:
    mode = config.provider_mode
    candidates: list[tuple[str, str]] = []

    if mode == "Gemini":
        if config.gemini_api_key:
            candidates.append((GEMINI_MODEL, config.gemini_api_key))
    elif mode == "Groq":
        if config.groq_api_key:
            candidates.append((GROQ_MODEL, config.groq_api_key))
    else:
        if config.gemini_api_key:
            candidates.append((GEMINI_MODEL, config.gemini_api_key))
        if config.groq_api_key:
            candidates.append((GROQ_MODEL, config.groq_api_key))
    return candidates


def run_travel_crew(
    user_message: str,
    messages: list[dict[str, str]],
    preferences: dict[str, Any],
    config: AppConfig,
) -> dict[str, Any]:
    candidates = _candidate_models(config)
    if not candidates:
        return {
            "reply": (
                "No LLM API key is configured. Add **GEMINI_API_KEY** or **GROQ_API_KEY** "
                "in `.env`, Streamlit Secrets, or the sidebar."
            ),
            "locations": [],
            "provider_used": None,
        }

    memory_context = format_memory(messages)
    prefs_text = ", ".join(f"{k}: {v}" for k, v in preferences.items() if v) or "None"

    last_error: Exception | None = None
    for model_name, api_key in candidates:
        try:
            llm = LLM(model=model_name, api_key=api_key, temperature=0.4)
            researcher, weather_analyst, planner = build_travel_agents(llm)
            tasks = build_travel_tasks(
                researcher=researcher,
                weather_analyst=weather_analyst,
                planner=planner,
                user_message=user_message,
                memory_context=memory_context,
                preferences_summary=prefs_text,
            )
            crew = Crew(
                agents=[researcher, weather_analyst, planner],
                tasks=tasks,
                process=Process.sequential,
                verbose=False,
            )
            raw_output = str(crew.kickoff())
            clean_reply, locations = extract_locations_json(raw_output)
            return {
                "reply": clean_reply,
                "locations": locations,
                "provider_used": model_name,
            }
        except Exception as exc:
            last_error = exc
            continue

    return {
        "reply": f"Unable to complete the request after trying available LLM providers. Last error: {last_error}",
        "locations": [],
        "provider_used": None,
    }
