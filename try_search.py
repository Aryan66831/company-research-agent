from src.agent.fetch import fetch_page
from src.agent.search import web_search

results = web_search("Infosys company overview", max_results=3)
for r in results:
    print(r["title"], "->", r["url"])

if results:
    page = fetch_page(results[0]["url"])
    print("\nFetch ok:", page["ok"], "| error:", page["error"])
    print(page["text"][:300])