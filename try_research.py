from src.agent.identify import identify_company
from src.agent.planner import make_plan
from src.agent.research import research_company

identity, _ = identify_company("Infosys")
plan, _ = make_plan(identity.chosen)
plan.items = plan.items[:2]  # just overview + products for this test

result = research_company(identity.chosen, plan, progress=print)

print("\n--- RESULT ---")
for section, urls in result.section_urls.items():
    print(section, "->", len(urls), "pages")
    for u in urls:
        print("   ", u, f"({len(result.sources[u].text)} chars)")
print("Rejected pages:", len(result.failed))
for u, why in result.failed.items():
    print("   ", u, "->", why)
print("Usage:", result.usage)