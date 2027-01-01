from __future__ import annotations

import os
from crewai.tools import tool
from tavily import TavilyClient


@tool("Tavily Travel Search")
def tavily_search_tool(query: str) -> str:
    """Search the web for tourist attractions, restaurants, neighborhoods, and travel tips."""
    api_key = os.getenv("TAVILY_API_KEY", "").strip()
    if not api_key:
        return "Tavily search unavailable: TAVILY_API_KEY is not configured."

    try:
        client = TavilyClient(api_key=api_key)
        response = client.search(query=query, max_results=5, search_depth="basic")
        results = response.get("results", []) if isinstance(response, dict) else []
        if not results:
            return f"No web results found for: {query}"

        lines = []
        for item in results[:5]:
            title = item.get("title", "Result")
            url = item.get("url", "")
            snippet = (item.get("content") or "").strip().replace("\n", " ")[:320]
            lines.append(f"- **{title}**: {snippet} ({url})")
        return "\n".join(lines)
    except Exception as exc:
        return f"Tavily search error: {exc}"
