from src.agent import extract
from src.agent.planner import PlanItem, ResearchPlan
from src.agent.research import ResearchResult
from src.agent.schemas import CompanyCandidate, SectionName, Source

COMPANY = CompanyCandidate(name="Acme Corp", description="Makes anvils")
URL = "https://acme.com/about"
PAGE = "Acme Corp was founded in 2010 in Ohio.  It makes   anvils for cartoon characters."


def _inputs(section=SectionName.OVERVIEW, with_source=True):
    plan = ResearchPlan(company_name="Acme Corp",
                        items=[PlanItem(section=section, question="q", queries=["x"])])
    research = ResearchResult(company_name="Acme Corp",
                              section_urls={section.value: [URL]},
                              sources={URL: Source(url=URL, text=PAGE)} if with_source else {})
    return plan, research


def test_quote_check_ignores_case_and_spacing():
    assert extract.quote_in_text("it makes anvils for cartoon characters", PAGE)
    assert not extract.quote_in_text("Acme was founded in 1999 in Texas", PAGE)


def test_invented_quote_is_dropped(monkeypatch):
    fake = {"claims": [
        {"text": "Acme was founded in 2010.", "source": 1, "quote": "Acme Corp was founded in 2010 in Ohio."},
        {"text": "Acme has 5,000 staff.", "source": 1, "quote": "Acme Corp employs 5,000 people worldwide."},
    ]}
    monkeypatch.setattr(extract, "_ask", lambda prompt, usage: fake)
    plan, research = _inputs()
    sections, usage = extract.extract_claims(COMPANY, plan, research)
    assert len(sections[0].claims) == 1
    assert sections[0].claims[0].source_urls == [URL]
    assert usage["claims_dropped"] == 1


def test_section_without_sources_is_marked_not_found():
    plan, research = _inputs(with_source=False)
    sections, _ = extract.extract_claims(COMPANY, plan, research)
    assert sections[0].found is False


def test_quote_check_ignores_punctuation_and_table_pipes():
    table = "| Headquarters | Bengaluru, Karnataka, India |\n| Founded | 1981 |"
    assert extract.quote_in_text("Headquarters Bengaluru Karnataka India", table)
    assert not extract.quote_in_text("Headquarters Mumbai Maharashtra India", table)
