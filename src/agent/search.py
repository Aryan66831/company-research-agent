"""Web search using DuckDuckGo (no API key needed)."""
import time

from ddgs import DDGS


class SearchUnavailable(Exception):
    """The search engine failed (rate limit, network). Different from 'it found nothing'."""


def web_search(query: str, max_results: int = 5, retries: int = 2, raise_on_failure: bool = False) -> list[dict]:
    """Return a list of {title, url, snippet}.

    A search that genuinely finds nothing returns [].
    A search that FAILS (rate limit, network) returns [] too, unless raise_on_failure=True,
    in which case SearchUnavailable is raised so the caller can tell the difference."""
    last_error = None
    for attempt in range(retries + 1):
        try:
            raw = DDGS().text(query, max_results=max_results)
        except Exception as e:
            if "no results" in str(e).lower():  # the library signals an empty result this way
                return []
            last_error = e
            time.sleep(1.5 * (attempt + 1))  # wait a bit longer each retry
            continue
        return [
            {
                "title": r.get("title", ""),
                "url": r.get("href", ""),
                "snippet": r.get("body", ""),
            }
            for r in raw
            if str(r.get("href", "")).startswith("http")  # drop ad/redirect links
        ]
    if raise_on_failure:
        raise SearchUnavailable(f"{type(last_error).__name__}: {last_error}")
    return []
