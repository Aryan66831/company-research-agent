"""Download a web page and extract clean text."""
import httpx
import trafilatura

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; CompanyResearchAgent/0.1)"}
WIKI_HEADERS = {
    "User-Agent": "CompanyResearchAgent/0.1 (student project; https://github.com/Aryan66831/company-research-agent)"
}


def fetch_page(url: str, timeout: float = 10.0, max_chars: int = 20000) -> dict:
    """Return {url, ok, text, error}. Never raises, so one bad page can't crash a run."""
    try:
        headers = WIKI_HEADERS if "wikipedia.org" in url else HEADERS
        r = httpx.get(url, headers=headers, timeout=timeout, follow_redirects=True)
        r.raise_for_status()
        text = trafilatura.extract(r.text) or ""
        if len(text) < 200:
            return {"url": url, "ok": False, "text": "", "error": "page had too little text (paywall or blocked?)"}
        return {"url": url, "ok": True, "text": text[:max_chars], "error": None}
    except Exception as e:
        return {"url": url, "ok": False, "text": "", "error": f"{type(e).__name__}: {e}"}