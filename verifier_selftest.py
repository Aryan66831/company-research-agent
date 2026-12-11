"""Proof that the verifier can say NO.

Takes real claims from your latest run, then adds two deliberately WRONG claims that point at the
same real quote, and runs the real verifier (uses your Gemini key, a few cents at most).
Expected: the original is kept as 'supported'; the altered and the invented claims are removed,
corrected, or marked 'unverified'.

    python verifier_selftest.py            (uses the latest run)
"""
import json
import re
import sys
from pathlib import Path

from src.agent.research import ResearchResult
from src.agent.schemas import BriefSection
from src.agent.verify import verify_sections

runs = Path("runs")
run_dir = runs / sys.argv[1] if len(sys.argv) > 1 else sorted(d for d in runs.iterdir() if d.is_dir())[-1]
state = json.loads((run_dir / "state.json").read_text(encoding="utf-8"))
research = ResearchResult.model_validate(state["research"])

original = None
for sec in state["done_sections"].values():
    for c in sec["claims"]:
        if re.search(r"\d", c["text"]) and c["status"] == "supported":
            original = c
            break
    if original:
        break
if not original:
    raise SystemExit("No supported claim with a number found in this run.")

altered_text = re.sub(r"\d[\d,\.]*", lambda m: "9" + m.group(0)[::-1][:6], original["text"], count=1)
tests = [
    ("CONTROL (real claim)", original["text"], "id-control"),
    ("ALTERED NUMBER", altered_text, "id-altered"),
    ("INVENTED FACT", "The company was acquired by Microsoft in 2005 for $4 billion.", "id-invented"),
]
claims = []
for label, text, cid in tests:
    c = dict(original)
    c.update(id=cid, text=text, status="pending", verifier_note=None)
    claims.append(c)

section = BriefSection.model_validate({"name": original["section"], "claims": claims})
sections, report, usage = verify_sections([section], research)
kept = {c.id: c for c in sections[0].claims}

print("Source quote:", original["supporting_quote"][:120], "\n")
for label, text, cid in tests:
    print(label)
    print("   claim:", text)
    if cid in kept:
        c = kept[cid]
        print("   RESULT:", c.status.value.upper(), "|", (c.verifier_note or "")[:110])
        if c.text != text:
            print("   rewritten to:", c.text)
    else:
        print("   RESULT: REMOVED by verifier")
    print()
print("Report:", {k: v for k, v in report.items() if k != "removed_claims"})
