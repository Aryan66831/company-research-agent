from src.agent import research
from src.agent.planner import PlanItem, ResearchPlan
from src.agent.schemas import CompanyCandidate, SectionName

COMPANY = CompanyCandidate(name="Acme Corp", description="Makes anvils")
FAKE_AI = {"text": '{"selected":[1],"enough":true,"refined_queries":[]}', "input_tokens": 1, "output_tokens": 1}


def _plan(*sections):
    items = [PlanItem(section=s, question="q", queries=["acme anvils"]) for s in sections]
    return ResearchPlan(company_name="Acme Corp", items=items)


def _patch(monkeypatch, page_text, fetch_log):
    monkeypatch.setattr(research, "ask_llm", lambda *a, **k: FAKE_AI)
    monkeypatch.setattr(research, "web_search", lambda *a, **k: [
        {"title": "About", "url": "https://acme.com/about", "snippet": "s"}])

    def fake_fetch(url, **k):
        fetch_log.append(url)
        return {"url": url, "ok": True, "text": page_text, "error": None}

    monkeypatch.setattr(research, "fetch_page", fake_fetch)


def test_page_about_another_company_is_rejected(monkeypatch):
    _patch(monkeypatch, "A page about frogs and nothing else.", [])
    result = research.research_company(COMPANY, _plan(SectionName.OVERVIEW))
    assert result.sources == {}
    assert "https://acme.com/about" in result.failed


def test_same_page_is_downloaded_only_once(monkeypatch):
    log = []
    _patch(monkeypatch, "Acme Corp makes anvils.", log)
    result = research.research_company(COMPANY, _plan(SectionName.OVERVIEW, SectionName.PRODUCTS))
    assert len(log) == 1  # reused for the second section
    assert result.section_urls["overview"] == result.section_urls["products_and_services"]