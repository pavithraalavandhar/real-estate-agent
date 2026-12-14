"""
Thin wrapper around the Tavily Search API (https://api.tavily.com/search).
Kept generic on purpose: every property-portal search needs different query
phrasing and domain filters, so each *site tool* is responsible for building
its own query string and extracting fields from the returned page snippets.
This module only handles the HTTP mechanics + token/timeout/error handling
in one place.

Docs: https://docs.tavily.com/documentation/api-reference/endpoint/search
"""
from typing import Any, Dict, List, Optional

import requests

from app.config import settings

TAVILY_BASE_URL = "https://api.tavily.com"
DEFAULT_TIMEOUT = 20  # ceiling per search call — callers should fall back fast, not hang


class TavilyNotConfigured(Exception):
    """Raised when no API key is set, so callers can fall back cleanly."""


def search(
    query: str,
    include_domains: Optional[List[str]] = None,
    max_results: int = 10,
    search_depth: str = "basic",
    timeout: int = DEFAULT_TIMEOUT,
) -> List[Dict[str, Any]]:
    """Run a Tavily web search and return its `results` list.

    Each result is a dict with (at least) `title`, `url`, `content`
    (an extracted text snippet) and `score`.

    Raises TavilyNotConfigured if TAVILY_API_KEY isn't set, and
    requests.RequestException (or a ValueError on a non-2xx status) on
    failure — callers should catch broadly and fall back to mock data.
    """
    if not settings.tavily_api_key:
        raise TavilyNotConfigured("TAVILY_API_KEY is not set")

    url = f"{TAVILY_BASE_URL}/search"
    headers = {
        "Authorization": f"Bearer {settings.tavily_api_key}",
        "Content-Type": "application/json",
    }
    payload: Dict[str, Any] = {
        "query": query,
        "search_depth": search_depth,
        "max_results": max_results,
        "include_answer": False,
        "include_raw_content": False,
    }
    if include_domains:
        payload["include_domains"] = include_domains

    resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
    if resp.status_code >= 400:
        raise ValueError(
            f"Tavily search for '{query}' returned {resp.status_code}: {resp.text[:500]}"
        )
    return resp.json().get("results", [])
