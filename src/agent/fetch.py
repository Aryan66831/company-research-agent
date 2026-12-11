"""Download a web page and extract clean text."""
import httpx
import trafilatura

from src.agent.injection import strip_injections

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; CompanyResearchAgent/0.1)"}
WIKI_HEADERS = {
    "User-Agent": "CompanyResearchAgent/0.1 (student project; https://github.com/Aryan66831/company-research-agent)"
}


def fetch_page(url: str, timeout: float = 10.0, max_chars: int = 20000) -> dict:
    """Return {url, ok, text, error, flags}. Never raises, so one bad page can't crash a run.
    `flags` lists any prompt-injection sentences that were removed from the page."""
    try:
        headers = WIKI_HEADERS if "wikipedia.org" in url else HEADERS
        r = httpx.get(url, headers=headers, timeout=timeout, follow_redirects=True)
        r.raise_for_status()
        text = trafilatura.extract(r.text) or ""
        if len(text) < 200:
            return {"url": url, "ok": False, "text": "", "flags": [],
                    "error": "page had too little text (paywall, PDF or blocked?)"}
        text, flags = strip_injections(text)
        return {"url": url, "ok": True, "text": text[:max_chars], "error": None, "flags": flags}
    except Exception as e:
        return {"url": url, "ok": False, "text": "", "flags": [], "error": f"{type(e).__name__}: {e}"}
