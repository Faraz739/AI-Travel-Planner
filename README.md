# TravelMate AI

Multi-agent travel planning chatbot built with **Streamlit**, **CrewAI**, **Gemini / Groq**, **Tavily**, **Open-Meteo**, and **Folium**.

## Local Setup
1. Create and activate a virtual environment (`python -m venv .venv`).
2. Install dependencies: `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and add `GEMINI_API_KEY`, `GROQ_API_KEY`, and `TAVILY_API_KEY`.
4. Run: `streamlit run app.py`

## Streamlit Community Cloud Deployment
1. Push the repository to GitHub (excluding `.env` and `.streamlit/secrets.toml`).
2. In Streamlit Community Cloud, create a new app pointing to `app.py`.
3. Add `GEMINI_API_KEY`, `GROQ_API_KEY`, and `TAVILY_API_KEY` under **App Settings → Secrets**.
