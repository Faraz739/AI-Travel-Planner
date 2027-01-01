from __future__ import annotations

import streamlit as st
from streamlit_folium import st_folium
from config import load_config
from crew import run_travel_crew
from tools.map_utils import build_itinerary_map

st.set_page_config(
    page_title="TravelMate AI",
    page_icon="🧭",
    layout="wide",
)

STARTER_PROMPTS = [
    "Plan a 4-day trip to Istanbul on a moderate budget with food and history.",
    "What's the weather like in Tokyo this week and what should I pack?",
    "Create a 3-day relaxed coastal itinerary for Lisbon.",
    "Suggest budget-friendly hidden gems in Kyoto for 2 days.",
]

if "messages" not in st.session_state:
    st.session_state.messages = []
if "latest_locations" not in st.session_state:
    st.session_state.latest_locations = []
if "latest_itinerary_md" not in st.session_state:
    st.session_state.latest_itinerary_md = ""

with st.sidebar:
    st.title("🧭 TravelMate AI")
    st.caption("Multi-agent travel planner (CrewAI + Gemini/Groq + Tavily + Open-Meteo)")

    provider_mode = st.selectbox(
        "LLM Provider",
        ["Auto (Gemini → Groq fallback)", "Gemini", "Groq"],
        index=0,
    )

    with st.expander("API Keys (optional override)", expanded=False):
        gemini_ui = st.text_input("GEMINI_API_KEY", type="password")
        groq_ui = st.text_input("GROQ_API_KEY", type="password")
        tavily_ui = st.text_input("TAVILY_API_KEY", type="password")

    config = load_config(
        provider_mode=provider_mode,
        gemini_override=gemini_ui,
        groq_override=groq_ui,
        tavily_override=tavily_ui,
    )

    st.markdown("**Status**")
    st.write(f"- Gemini: {'Ready' if config.gemini_api_key else 'Missing'}")
    st.write(f"- Groq: {'Ready' if config.groq_api_key else 'Missing'}")
    st.write(f"- Tavily: {'Ready' if config.tavily_api_key else 'Missing'}")

    st.divider()
    st.subheader("Trip Preferences")
    dest_pref = st.text_input("Destination (optional)", placeholder="e.g., Kyoto")
    days_pref = st.number_input("Duration (days)", min_value=0, max_value=21, value=0)
    budget_pref = st.selectbox("Budget", ["", "Budget", "Moderate", "Luxury"])
    style_pref = st.selectbox(
        "Travel Style",
        ["", "Adventure", "Culture", "Foodie", "Relaxed", "Family"],
    )

    if st.button("Clear Conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.latest_locations = []
        st.session_state.latest_itinerary_md = ""
        st.rerun()

    if st.session_state.latest_itinerary_md:
        st.download_button(
            "Download Itinerary (.md)",
            data=st.session_state.latest_itinerary_md,
            file_name="travelmate_itinerary.md",
            mime="text/markdown",
            use_container_width=True,
        )

st.header("TravelMate AI – Intelligent Travel Planning Agent")

chat_col, map_col = st.columns([1.35, 1.0], gap="large")

with chat_col:
    if not st.session_state.messages:
        st.info("Start with a prompt below or type your own travel question.")
        cols = st.columns(2)
        for idx, prompt in enumerate(STARTER_PROMPTS):
            if cols[idx % 2].button(prompt, key=f"starter_{idx}", use_container_width=True):
                st.session_state.pending_prompt = prompt
                st.rerun()

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_input = st.chat_input("Ask for an itinerary, weather check, or follow-up edit...")
    if "pending_prompt" in st.session_state and st.session_state.pending_prompt:
        user_input = st.session_state.pending_prompt
        st.session_state.pending_prompt = None

    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        preferences = {
            "destination": dest_pref,
            "days": f"{days_pref} days" if days_pref > 0 else "",
            "budget": budget_pref,
            "style": style_pref,
        }

        with st.chat_message("assistant"):
            with st.spinner("Researching attractions, weather, and building your plan..."):
                result = run_travel_crew(
                    user_message=user_input,
                    messages=st.session_state.messages[:-1],
                    preferences=preferences,
                    config=config,
                )
            reply = result["reply"]
            if result.get("provider_used"):
                reply = f"{reply}\n\n*Model used: `{result['provider_used']}`*"
            st.markdown(reply)

        st.session_state.messages.append({"role": "assistant", "content": reply})
        st.session_state.latest_itinerary_md = reply
        if result.get("locations"):
            st.session_state.latest_locations = result["locations"]
        st.rerun()

with map_col:
    st.subheader("Interactive Route Map")
    fmap = build_itinerary_map(
        st.session_state.latest_locations,
        destination_hint=dest_pref,
    )
    if fmap is not None:
        st_folium(fmap, height=520, use_container_width=True, key="travelmate_map")
    else:
        st.caption("Locations from your generated itinerary will appear here automatically.")
