import pytest

from src.agent import pipeline
from src.agent.planner import PlanItem, ResearchPlan
from src.agent.schemas import (BriefSection, Claim, ClaimStatus, CompanyCandidate, CompanyIdentity,
                               RunRequest, RunStatus, SectionName, Source)

SECTIONS = [SectionName.OVERVIEW, SectionName.PRODUCTS, SectionName.NEWS]
CAND = CompanyCandidate(name="Acme Corp", description="Anvils", website="https://acme.com")


class Fakes:
    """Replaces every network/LLM step so the pipeline logic can be tested offline."""

    def __init__(self, identity=None, crash_on_call=None):
        self.identity = identity or CompanyIdentity(chosen=CAND, reason="Single match.")
        self.crash_on_call = crash_on_call
        self.research_calls = []

    def install(self, monkeypatch):
        monkeypatch.setattr(pipeline.identify, "identify_company",
                            lambda *a, **k: (self.identity, {"input_tokens": 10, "output_tokens": 5}))
        monkeypatch.setattr(pipeline.planner, "make_plan", lambda company: (ResearchPlan(
            company_name=company.name,
            items=[PlanItem(section=s, question="q", queries=["x"]) for s in SECTIONS]),
            {"input_tokens": 10, "output_tokens": 5}))
        monkeypatch.setattr(pipeline.research, "research_company", self._research)
        monkeypatch.setattr(pipeline.extract, "extract_claims", self._extract)
        monkeypatch.setattr(pipeline.verify, "verify_sections",
                            lambda secs, res, progress=None: (secs, {"checked": 1, "supported": 1, "corrected": 0,
                                                                     "removed": 0, "unverified": 0,
                                                                     "removed_claims": []},
                                                              {"input_tokens": 5, "output_tokens": 5}))
        monkeypatch.setattr(pipeline.verify, "find_conflicts",
                            lambda secs, res, progress=None: (secs, {"input_tokens": 1, "output_tokens": 1}))

    def _research(self, company, plan, progress=None, existing=None):
        key = plan.items[0].section.value
        self.research_calls.append(key)
        if self.crash_on_call and len(self.research_calls) == self.crash_on_call:
            raise RuntimeError("simulated crash")
        url = f"https://acme.com/{key}"
        existing.sources[url] = Source(url=url, text="Acme Corp makes anvils.")
        existing.section_urls[key] = [url]
        existing.usage = {"input_tokens": 100, "output_tokens": 0, "searches": 1, "pages_fetched": 1}
        return existing

    def _extract(self, company, plan, research, progress=None):
        s = plan.items[0].section
        claim = Claim(id=f"{s.value}-1", section=s, text=f"Fact about {s.value}.",
                      source_urls=[research.section_urls[s.value][0]], supporting_quote="Acme Corp makes anvils.",
                      status=ClaimStatus.PENDING)
        return [BriefSection(name=s, claims=[claim])], {"input_tokens": 5, "output_tokens": 5,
                                                         "claims_kept": 1, "claims_dropped": 0}


@pytest.fixture(autouse=True)
def tmp_runs(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "RUNS_DIR", tmp_path)


def test_full_run_completes_and_writes_files(monkeypatch, tmp_path):
    Fakes().install(monkeypatch)
    brief = pipeline.run(RunRequest(company_name="Acme"))
    assert brief.status == RunStatus.COMPLETED
    assert [s.name for s in brief.sections] == SECTIONS
    assert all(s.claims for s in brief.sections)
    assert brief.sources and brief.sources[0].text == ""        # JSON stays small
    d = tmp_path / brief.run_id
    assert (d / "brief.json").exists() and (d / "brief.md").exists() and (d / "trace.jsonl").exists()
    assert len(pipeline.read_trace(brief.run_id)) >= 1 + 1 + 3 * 4   # identify, plan, 4 steps per section
    assert brief.usage.input_tokens > 0 and brief.usage.estimated_cost_usd > 0


def test_unknown_company_returns_not_found_without_a_report(monkeypatch):
    Fakes(identity=CompanyIdentity(exists=False, reason="no results")).install(monkeypatch)
    brief = pipeline.run(RunRequest(company_name="Zorblax"))
    assert brief.status == RunStatus.NOT_FOUND
    assert brief.sections == []


def test_ambiguous_name_asks_the_user(monkeypatch):
    alts = [CAND, CompanyCandidate(name="Acme Hospitals", description="Hospitals")]
    Fakes(identity=CompanyIdentity(alternatives=alts, reason="2 companies")).install(monkeypatch)
    brief = pipeline.run(RunRequest(company_name="Acme"))
    assert brief.status == RunStatus.NEEDS_CLARIFICATION
    assert len(brief.identity.alternatives) == 2


def test_token_budget_gives_a_partial_brief(monkeypatch):
    Fakes().install(monkeypatch)
    brief = pipeline.run(RunRequest(company_name="Acme", max_tokens=50))
    assert brief.status == RunStatus.PARTIAL
    assert "token limit" in brief.status_message
    assert brief.sections[0].claims                       # first section was finished
    assert "Not researched" in brief.sections[-1].note    # later sections are marked, not invented


def test_time_budget_gives_a_partial_brief(monkeypatch):
    Fakes().install(monkeypatch)
    rid = pipeline.create_run(RunRequest(company_name="Acme", max_seconds=30))
    state = pipeline.load_state(rid)
    state.seconds_used = 31.0
    pipeline._save(state)
    brief = pipeline.execute(rid)
    assert brief.status == RunStatus.PARTIAL and "time limit" in brief.status_message


def test_crashed_run_resumes_without_repeating_finished_sections(monkeypatch):
    fakes = Fakes(crash_on_call=2)             # crashes while researching the 2nd section
    fakes.install(monkeypatch)
    rid = pipeline.create_run(RunRequest(company_name="Acme"))
    crashed = pipeline.execute(rid)
    assert crashed.status == RunStatus.FAILED
    assert pipeline.load_state(rid).status == "failed"
    assert list(pipeline.load_state(rid).done_sections) == ["overview"]

    fakes.crash_on_call = None
    fakes.research_calls.clear()
    resumed = pipeline.execute(rid)
    assert resumed.status == RunStatus.COMPLETED
    assert fakes.research_calls == ["products_and_services", "recent_news"]   # overview NOT repeated


def test_partial_run_can_be_resumed_with_a_bigger_budget(monkeypatch):
    fakes = Fakes()
    fakes.install(monkeypatch)
    rid = pipeline.create_run(RunRequest(company_name="Acme", max_tokens=50))
    assert pipeline.execute(rid).status == RunStatus.PARTIAL
    fakes.research_calls.clear()
    final = pipeline.execute(rid, overrides={"max_tokens": 100_000})
    assert final.status == RunStatus.COMPLETED
    assert fakes.research_calls == ["products_and_services", "recent_news"]


def test_finished_run_is_not_repeated(monkeypatch):
    fakes = Fakes()
    fakes.install(monkeypatch)
    brief = pipeline.run(RunRequest(company_name="Acme"))
    fakes.research_calls.clear()
    again = pipeline.execute(brief.run_id)
    assert again.status == RunStatus.COMPLETED and fakes.research_calls == []


def test_progress_messages_are_reported(monkeypatch):
    Fakes().install(monkeypatch)
    seen = []
    pipeline.run(RunRequest(company_name="Acme"), progress=seen.append)
    assert any("researching: overview" in m for m in seen)
    assert any("verifying" in m for m in seen)


def test_search_outage_gives_failed_not_not_found_and_can_be_resumed(monkeypatch):
    fakes = Fakes()
    fakes.install(monkeypatch)
    good_identify = pipeline.identify.identify_company

    def outage(*a, **k):
        raise RuntimeError("The search engine failed on every attempt")
    monkeypatch.setattr(pipeline.identify, "identify_company", outage)
    rid = pipeline.create_run(RunRequest(company_name="Freshworks"))
    brief = pipeline.execute(rid)
    assert brief.status == RunStatus.FAILED and "search engine" in brief.status_message
    assert pipeline.load_state(rid).identity is None            # identification will be retried

    monkeypatch.setattr(pipeline.identify, "identify_company", good_identify)
    assert pipeline.execute(rid).status == RunStatus.COMPLETED
