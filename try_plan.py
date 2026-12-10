from src.agent.identify import identify_company
from src.agent.planner import make_plan

identity, _ = identify_company("Infosys")
plan, usage = make_plan(identity.chosen)

for item in plan.items:
    print(f"\n[{item.section.value}]")
    print("  Q:", item.question)
    for q in item.queries:
        print("  search:", q)
print("\nTokens:", usage)