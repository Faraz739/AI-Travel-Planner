from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv
import streamlit as st

load_dotenv()

GEMINI_MODEL = "gemini/gemini-2.5-flash"
# Smaller TPM footprint than gpt-oss-120b for multi-agent runs on Groq free/on-demand tiers
GROQ_MODEL = "groq/llama-3.1-8b-instant"


@dataclass
class AppConfig:
    gemini_api_key: str = ""
    groq_api_key: str = ""
    tavily_api_key: str = ""
    provider_mode: str = "Auto (Gemini → Groq fallback)"


def _read_secret(key: str) -> str:
    try:
        if key in st.secrets:
            val = st.secrets[key]
            return str(val).strip() if val else ""
    except Exception:
        pass
    return ""


def resolve_key(
    key_name: str,
    ui_override: str = "",
) -> str:
    """Priority: sidebar override -> st.secrets -> env/.env."""
    if ui_override and ui_override.strip():
        return ui_override.strip()
    secret_val = _read_secret(key_name)
    if secret_val:
        return secret_val
    return os.getenv(key_name, "").strip()


def load_config(
    provider_mode: str = "Auto (Gemini → Groq fallback)",
    gemini_override: str = "",
    groq_override: str = "",
    tavily_override: str = "",
) -> AppConfig:
    cfg = AppConfig(
        gemini_api_key=resolve_key("GEMINI_API_KEY", gemini_override),
        groq_api_key=resolve_key("GROQ_API_KEY", groq_override),
        tavily_api_key=resolve_key("TAVILY_API_KEY", tavily_override),
        provider_mode=provider_mode,
    )
    if cfg.gemini_api_key:
        os.environ["GEMINI_API_KEY"] = cfg.gemini_api_key
    if cfg.groq_api_key:
        os.environ["GROQ_API_KEY"] = cfg.groq_api_key
    if cfg.tavily_api_key:
        os.environ["TAVILY_API_KEY"] = cfg.tavily_api_key
    return cfg
