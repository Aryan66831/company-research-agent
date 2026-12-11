from src.agent import search


class FakeDDGS:
    def text(self, query, max_results=5):
        return [
            {"title": "ad", "href": "/go/v1/abc123", "body": "x"},
            {"title": "real", "href": "https://acme.com", "body": "y"},
        ]


def test_search_drops_relative_links(monkeypatch):
    monkeypatch.setattr(search, "DDGS", FakeDDGS)
    urls = [r["url"] for r in search.web_search("acme")]
    assert urls == ["https://acme.com"]
