"""Web search using DuckDuckGo (no API key needed)."""
import time

from ddgs import DDGS


def web_search(query: str, max_results: int = 5, retries: int = 2) -> list[dict]:
    """Return a list of {title, url, snippet}. Returns [] if search keeps failing."""
    for attempt in range(retries + 1):
        try:
            raw = DDGS().text(query, max_results=max_results)
            return [
                {
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", ""),
                }
                for r in raw
                if str(r.get("href", "")).startswith("http")  # drop ad/redirect links
            ]
        except Exception:
            time.sleep(1.5 * (attempt + 1))  # wait a bit longer each retry
    return []
