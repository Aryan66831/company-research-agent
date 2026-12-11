from pathlib import Path

from src.agent.extract import extract_claims
from src.agent.identify import identify_company
from src.agent.planner import make_plan
from src.agent.research import ResearchResult
from src.agent.verify import find_conflicts, verify_sections

CACHE = Path("runs/try_research.json")
if not CACHE.exists():
    raise SystemExit("Run `python try_extract.py` first. It saves the research to runs/.")

identity, _ = identify_company("Infosys")
company = identity.chosen
plan, _ = make_plan(company)
plan.items = plan.items[:2]
research = ResearchResult.model_validate_json(CACHE.read_text(encoding="utf-8"))

sections, _ = extract_claims(company, plan, research)
sections, report, vusage = verify_sections(sections, research, progress=print)
print("Verifier usage:", vusage)
sections, _ = find_conflicts(sections, research, progress=print)

for s in sections:
    print(f"\n=== {s.name.value} ===")
    for c in s.claims:
        print(f"[{c.status.value}] {c.text}")
        if c.verifier_note:
            print("      note:", c.verifier_note)
    for conflict in s.conflicts:
        print("CONFLICT:", conflict.topic)
        for v in conflict.values:
            print("   -", v.value, "|", v.source_url, "|", v.source_date)

print("\nReport:", {k: v for k, v in report.items() if k != "removed_claims"})
for r in report["removed_claims"]:
    print("REMOVED:", r["claim"], "->", r["reason"])