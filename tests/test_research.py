from src.agent import research
from src.agent.planner import PlanItem, ResearchPlan
from src.agent.schemas import CompanyCandidate, SectionName

COMPANY = CompanyCandidate(name="Acme Corp", description="Makes anvils")
FAKE_AI = {"text": '{"selected":[1],"enough":true,"refined_queries":[]}', "input_tokens": 1, "output_tokens": 1}


def _plan(*sections):
    items = [PlanItem(section=s, question="q", queries=["acme anvils"]) for s in sections]
    return ResearchPlan(company_name="Acme Corp", items=items)


def _patch(monkeypatch, page_text, fetch_log, url="https://acme.com/about"):
    monkeypatch.setattr(research, "ask_llm", lambda *a, **k: FAKE_AI)
    monkeypatch.setattr(research, "web_search", lambda *a, **k: [
        {"title": "About", "url": url, "snippet": "s"}])

    def fake_fetch(url, **k):
        fetch_log.append(url)
        return {"url": url, "ok": True, "text": page_text, "error": None}

    monkeypatch.setattr(research, "fetch_page", fake_fetch)


def test_page_about_another_company_is_rejected(monkeypatch):
    _patch(monkeypatch, "A page about frogs and nothing else.", [], url="https://frogfacts.net/about")
    result = research.research_company(COMPANY, _plan(SectionName.OVERVIEW))
    assert result.sources == {}
    assert "https://frogfacts.net/about" in result.failed


def test_same_page_is_downloaded_only_once(monkeypatch):
    log = []
    _patch(monkeypatch, "Acme Corp makes anvils.", log)
    result = research.research_company(COMPANY, _plan(SectionName.OVERVIEW, SectionName.PRODUCTS))
    assert len(log) == 1  # reused for the second section
    assert result.section_urls["overview"] == result.section_urls["products_and_services"]


def test_existing_result_is_extended_not_restarted(monkeypatch):
    log = []
    _patch(monkeypatch, "Acme Corp makes anvils.", log)
    first = research.research_company(COMPANY, _plan(SectionName.OVERVIEW))
    second = research.research_company(COMPANY, _plan(SectionName.PRODUCTS), existing=first)
    assert second is first
    assert len(log) == 1
    assert set(first.section_urls) == {"overview", "products_and_services"}


def test_broader_queries_are_tried_when_search_finds_nothing(monkeypatch):
    monkeypatch.setattr(research, "ask_llm", lambda *a, **k: FAKE_AI)
    monkeypatch.setattr(research.time, "sleep", lambda s: None)

    def search(query, **k):
        if query == "acme anvils":   # the planned query finds nothing
            return []
        return [{"title": "About", "url": "https://acme.com/about", "snippet": "s"}]

    monkeypatch.setattr(research, "web_search", search)
    monkeypatch.setattr(research, "fetch_page", lambda url, **k: {
        "url": url, "ok": True, "text": "Acme Corp makes anvils.", "error": None})
    result = research.research_company(COMPANY, _plan(SectionName.OVERVIEW))
    assert result.section_urls["overview"] == ["https://acme.com/about"]


def test_company_own_website_is_accepted_even_without_the_name_in_text(monkeypatch):
    monkeypatch.setattr(research, "ask_llm", lambda *a, **k: FAKE_AI)
    monkeypatch.setattr(research, "web_search", lambda *a, **k: [
        {"title": "Founders", "url": "https://www.acmecorp.com/founders", "snippet": "s"}])
    monkeypatch.setattr(research, "fetch_page", lambda url, **k: {
        "url": url, "ok": True, "text": "Our founders: Jane and John.", "error": None})
    result = research.research_company(COMPANY, _plan(SectionName.LEADERSHIP))
    assert "https://www.acmecorp.com/founders" in result.sources
