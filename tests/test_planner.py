from src.agent import planner
from src.agent.schemas import CompanyCandidate, SectionName

COMPANY = CompanyCandidate(name="Acme Corp", description="Makes anvils")


def test_fallback_covers_every_section():
    plan = planner.fallback_queries("Acme Corp")
    assert set(plan.keys()) == set(SectionName)


def test_plan_fills_missing_sections(monkeypatch):
    # Pretend the AI only answered for one section
    fake = {"text": '{"overview": ["what is Acme"]}', "input_tokens": 5, "output_tokens": 5}
    monkeypatch.setattr(planner, "ask_llm", lambda *a, **k: fake)
    plan, _ = planner.make_plan(COMPANY)
    assert len(plan.items) == len(SectionName)
    assert plan.items[0].queries == ["Acme Corp what is Acme"]  # company name was added


def test_plan_survives_llm_crash(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("model down")

    monkeypatch.setattr(planner, "ask_llm", boom)
    plan, _ = planner.make_plan(COMPANY)
    assert len(plan.items) == len(SectionName)