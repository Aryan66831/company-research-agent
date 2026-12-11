"""Print a compact summary of the latest run (or the run id given)."""
import json
import sys
from pathlib import Path

runs = Path("runs")
if len(sys.argv) > 1:
    run_dir = runs / sys.argv[1]
else:
    run_dir = sorted(d for d in runs.iterdir() if d.is_dir())[-1]
print("RUN:", run_dir.name)

print("\n--- TRACE ---")
for line in (run_dir / "trace.jsonl").read_text(encoding="utf-8").splitlines():
    t = json.loads(line)
    err = f"  ERROR: {t['error']}" if t["error"] else ""
    print(f"{t['step_no']:>2} {t['name']:<42} {t['duration_seconds']:>6}s  {t['output_summary']}{err}")

state = json.loads((run_dir / "state.json").read_text(encoding="utf-8"))
res = state.get("research") or {}

print("\n--- PAGES REJECTED ---")
for url, why in res.get("failed", {}).items():
    print("-", url[:90], "->", why[:80])

print("\n--- INJECTION SENTENCES REMOVED ---")
for url, found in res.get("flags", {}).items():
    print("-", url[:70], "->", found)

print("\n--- VERIFIER TOTALS ---")
print(state.get("verify_totals"))

print("\n--- SECTIONS ---")
for name, sec in state["done_sections"].items():
    print(f"{name:<32} claims={len(sec['claims'])}  found={sec['found']}  {sec.get('note') or ''}")
