from src.agent import search


class FakeDDGS:
    def text(self, query, max_results=5):
        return [
            {"title": "ad", "href": "/go/v1/abc123", "body": "x"},
            {"title": "real", "href": "https://acme.com", "body": "y"},
        ]


def _failing(message):
    class Failing:
        def text(self, query, max_results=5):
            raise RuntimeError(message)
    return Failing


def test_search_drops_relative_links(monkeypatch):
    monkeypatch.setattr(search, "DDGS", FakeDDGS)
    urls = [r["url"] for r in search.web_search("acme")]
    assert urls == ["https://acme.com"]


def test_rate_limit_is_a_failure_when_asked_to_raise(monkeypatch):
    monkeypatch.setattr(search, "DDGS", _failing("202 Ratelimit"))
    monkeypatch.setattr(search.time, "sleep", lambda s: None)
    assert search.web_search("acme") == []                      # old behaviour kept by default
    try:
        search.web_search("acme", raise_on_failure=True)
        assert False, "should have raised"
    except search.SearchUnavailable:
        pass


def test_genuinely_empty_result_is_not_a_failure(monkeypatch):
    monkeypatch.setattr(search, "DDGS", _failing("No results found."))
    monkeypatch.setattr(search.time, "sleep", lambda s: None)
    assert search.web_search("zorblax", raise_on_failure=True) == []
