"""Run the agent on the evaluation set and print/save the metrics.

    python -m evaluation.evaluate                      (all companies, takes a long time)
    python -m evaluation.evaluate --only Infosys,Apollo --max-sections 3
Results go to evaluation/results.json and evaluation/results.md
"""
import argparse
import json
import time
from pathlib import Path

from src.agent import pipeline
from src.agent.extract import quote_in_text
from src.agent.schemas import ClaimStatus, RunRequest, RunStatus

HERE = Path(__file__).parent
OK_STATUSES = {
    "found": {RunStatus.COMPLETED, RunStatus.PARTIAL},
    "ambiguous": {RunStatus.NEEDS_CLARIFICATION},
    "not_found": {RunStatus.NOT_FOUND},
    "obscure": {RunStatus.COMPLETED, RunStatus.PARTIAL, RunStatus.NOT_FOUND, RunStatus.NEEDS_CLARIFICATION},
}


def evaluate_one(item: dict, args) -> dict:
    req = RunRequest(company_name=item["name"], website=item.get("website"), country=item.get("country"),
                     max_seconds=args.max_seconds, max_cost_usd=args.max_cost)
    started = time.monotonic()
    try:
        brief = pipeline.run(req, max_sections=args.max_sections)
    except Exception as e:  # the pipeline should not raise, but never lose the whole evaluation
        return {"name": item["name"], "kind": item["kind"], "expect": item["expect"], "status": "crashed",
                "correct": False, "error": f"{type(e).__name__}: {e}", "claims": 0, "citation_valid": 0,
                "supported": 0, "unverified": 0, "removed": 0, "cost": 0.0, "seconds": time.monotonic() - started}

    state = pipeline.load_state(brief.run_id)
    sources = state.research.sources if state and state.research else {}
    claims = [c for s in brief.sections for c in s.claims]
    # A citation is valid when the URL is real, was actually fetched, and the quote is on that page
    valid = sum(1 for c in claims
                if c.source_urls[0].startswith("http") and c.source_urls[0] in sources
                and c.supporting_quote and quote_in_text(c.supporting_quote, sources[c.source_urls[0]].text))
    totals = state.verify_totals if state else {}
    return {
        "name": item["name"], "kind": item["kind"], "expect": item["expect"], "status": brief.status.value,
        "correct": brief.status in OK_STATUSES[item["expect"]], "run_id": brief.run_id,
        "claims": len(claims), "citation_valid": valid,
        "supported": sum(1 for c in claims if c.status == ClaimStatus.SUPPORTED),
        "unverified": sum(1 for c in claims if c.status == ClaimStatus.UNVERIFIED),
        "removed": totals.get("removed", 0), "corrected": totals.get("corrected", 0),
        "cost": brief.usage.estimated_cost_usd, "seconds": brief.usage.seconds_taken,
        "tokens": brief.usage.input_tokens + brief.usage.output_tokens,
    }


def summarise(rows: list[dict]) -> dict:
    def rate(num, den):
        return round(num / den, 3) if den else None

    claims = sum(r["claims"] for r in rows)
    not_found = [r for r in rows if r["expect"] == "not_found"]
    ambiguous = [r for r in rows if r["expect"] == "ambiguous"]
    found = [r for r in rows if r["expect"] == "found"]
    checked = claims + sum(r["removed"] for r in rows)
    return {
        "companies": len(rows),
        "identification_accuracy (all)": rate(sum(r["correct"] for r in rows), len(rows)),
        "not_found_accuracy": rate(sum(r["correct"] for r in not_found), len(not_found)),
        "ambiguity_detection": rate(sum(r["correct"] for r in ambiguous), len(ambiguous)),
        "known_company_success": rate(sum(r["correct"] for r in found), len(found)),
        "citation_validity_rate": rate(sum(r["citation_valid"] for r in rows), claims),
        "claim_support_rate (kept claims marked supported)": rate(sum(r["supported"] for r in rows), claims),
        "claims_removed_by_verifier_share": rate(sum(r["removed"] for r in rows), checked),
        "avg_cost_usd": round(sum(r["cost"] for r in rows) / len(rows), 5) if rows else None,
        "avg_seconds": round(sum(r["seconds"] for r in rows) / len(rows), 1) if rows else None,
    }


def save(rows: list[dict]) -> dict:
    summary = summarise(rows)
    (HERE / "results.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=2), encoding="utf-8")
    lines = ["# Evaluation results", "", "## Metrics", ""] + [f"- **{k}**: {v}" for k, v in summary.items()]
    lines += ["", "## Per company", "", "| Company | Kind | Expected | Got | OK | Claims | Valid cites | Supported | Removed | Cost $ | Sec |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['name']} | {r['kind']} | {r['expect']} | {r['status']} | {'yes' if r['correct'] else 'NO'} | "
                     f"{r['claims']} | {r['citation_valid']} | {r['supported']} | {r.get('removed', 0)} | "
                     f"{r['cost']:.4f} | {r['seconds']:.0f} |")
    (HERE / "results.md").write_text("\n".join(lines), encoding="utf-8")
    return summary


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--only", help="comma-separated company names to run")
    p.add_argument("--skip-done", action="store_true", help="skip companies already in results.json")
    p.add_argument("--max-sections", type=int, default=None, help="research only the first N sections (cheaper)")
    p.add_argument("--max-seconds", type=int, default=300)
    p.add_argument("--max-cost", type=float, default=0.30)
    args = p.parse_args()

    all_items = json.loads((HERE / "companies.json").read_text(encoding="utf-8"))
    items = all_items
    if args.only:
        wanted = {n.strip().lower() for n in args.only.split(",")}
        items = [i for i in items if i["name"].lower() in wanted]

    # Results are merged with earlier runs and saved after EVERY company, so Ctrl+C or a crash loses nothing
    results_file = HERE / "results.json"
    done: dict[str, dict] = {}
    if results_file.exists():
        done = {r["name"]: r for r in json.loads(results_file.read_text(encoding="utf-8")).get("rows", [])}
    if args.skip_done:
        items = [i for i in items if i["name"] not in done]

    for n, item in enumerate(items, 1):
        print(f"[{n}/{len(items)}] {item['name']} (expect: {item['expect']}) ...", flush=True)
        row = evaluate_one(item, args)
        print(f"    -> {row['status']}  correct={row['correct']}  claims={row['claims']}  "
              f"${row['cost']:.4f}  {row['seconds']:.0f}s", flush=True)
        done[item["name"]] = row
        order = {i["name"]: k for k, i in enumerate(all_items)}
        save(sorted(done.values(), key=lambda r: order.get(r["name"], 999)))

    order = {i["name"]: k for k, i in enumerate(all_items)}
    summary = save(sorted(done.values(), key=lambda r: order.get(r["name"], 999)))
    print("\n" + "\n".join(f"{k}: {v}" for k, v in summary.items()))
    print("\nSaved evaluation/results.json and evaluation/results.md")


if __name__ == "__main__":
    main()
