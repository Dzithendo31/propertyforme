"""Tavily web-search tool wrapper.

Uses the current ``langchain-tavily`` package (``TavilySearch``). Falls back to
the deprecated community tool if that package is not installed, so the agent
still runs on older environments.
"""
import config

# Ensure the key is visible to the Tavily client (it reads TAVILY_API_KEY).
import os

if config.TAVILY_API_KEY:
    os.environ.setdefault("TAVILY_API_KEY", config.TAVILY_API_KEY)

_MAX_RESULTS = 8

try:
    from langchain_tavily import TavilySearch

    search_tool = TavilySearch(max_results=_MAX_RESULTS, topic="general")
except ImportError:  # pragma: no cover - fallback path
    from langchain_community.tools.tavily_search import TavilySearchResults

    search_tool = TavilySearchResults(max_results=_MAX_RESULTS)
