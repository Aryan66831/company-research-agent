from pathlib import Path

from src.agent.extract import extract_claims
from src.agent.identify import identify_company
from src.agent.planner import make_plan
from src.agent.research import ResearchResult, research_company

CACHE = Path("runs/try_research.json")

identity, _ = identify_company("Infosys")
company = identity.chosen
plan, _ = make_plan(company)
plan.items = plan.items[:2]  # overview + products only

if CACHE.exists():
    research = ResearchResult.model_validate_json(CACHE.read_text(encoding="utf-8"))
    print("Loaded saved research from", CACHE)
else:
    research = research_company(company, plan, progress=print)
    CACHE.write_text(research.model_dump_json(), encoding="utf-8")

sections, usage = extract_claims(company, plan, research, progress=print)

for s in sections:
    print(f"\n=== {s.name.value} (found={s.found}) ===")
    for c in s.claims:
        print(f"- {c.text}")
        print(f"    quote: {c.supporting_quote}")
        print(f"    source: {c.source_urls[0]}")
    if s.note:
        print("  note:", s.note)
print("\nUsage:", usage)