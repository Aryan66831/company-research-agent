"""Command-line tool.   python -m src.cli "Infosys" --max-seconds 900
Resume a stopped run (optionally with a bigger budget):
    python -m src.cli --resume RUN_ID --max-seconds 900"""
import argparse

from src.agent import pipeline
from src.agent.schemas import RunRequest


def main() -> None:
    p = argparse.ArgumentParser(description="Company Research Agent")
    p.add_argument("company", nargs="?", help="company name")
    p.add_argument("--website")
    p.add_argument("--country")
    p.add_argument("--max-tokens", type=int, help="default 200000")
    p.add_argument("--max-cost", type=float, help="USD, default 0.50")
    p.add_argument("--max-seconds", type=int, help="default 300")
    p.add_argument("--resume", metavar="RUN_ID")
    args = p.parse_args()

    limits = {}
    if args.max_tokens is not None:
        limits["max_tokens"] = args.max_tokens
    if args.max_cost is not None:
        limits["max_cost_usd"] = args.max_cost
    if args.max_seconds is not None:
        limits["max_seconds"] = args.max_seconds

    if args.resume:
        run_id = args.resume
        brief = pipeline.execute(run_id, progress=lambda m: print("  ..", m), overrides=limits or None)
    else:
        if not args.company:
            p.error("give a company name or --resume RUN_ID")
        req = RunRequest(company_name=args.company, website=args.website, country=args.country, **limits)
        run_id = pipeline.create_run(req)
        print("run id:", run_id)
        brief = pipeline.execute(run_id, progress=lambda m: print("  ..", m))

    print("\nstatus:", brief.status.value, "|", brief.status_message or "")
    print("tokens:", brief.usage.input_tokens + brief.usage.output_tokens,
          "| cost: $%.4f" % brief.usage.estimated_cost_usd, "| time: %.0fs" % brief.usage.seconds_taken)
    print("files:", pipeline.RUNS_DIR / run_id / "brief.md", "and brief.json, trace.jsonl")


if __name__ == "__main__":
    main()