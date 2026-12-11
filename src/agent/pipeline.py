"""The orchestrator: identify -> plan -> (research -> extract -> verify) per section -> brief.

Features required by the assignment:
- Budget: stops gracefully at max tokens / cost / seconds and returns a PARTIAL brief.
- Resume: state is saved after every step in runs/<run_id>/state.json; a crashed or stopped
  run continues without repeating finished sections.
- Trace: every step is appended to runs/<run_id>/trace.jsonl.
- Progress: messages are stored in the state (the UI polls them) and passed to a callback.
"""
import os
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from pydantic import BaseModel, Field

from src.agent import extract, identify, planner, research, verify
from src.agent.render import brief_to_markdown
from src.agent.research import ResearchResult
from src.agent.schemas import (BriefSection, CompanyIdentity, ResearchBrief, RunRequest,
                               RunStatus, TraceStep, Usage)

RUNS_DIR = Path(os.getenv("RUNS_DIR", "runs"))
# Assumed prices in USD per 1M tokens (change in .env if your model costs differ)
PRICE_PER_M_INPUT = float(os.getenv("PRICE_PER_M_INPUT", "0.10"))
PRICE_PER_M_OUTPUT = float(os.getenv("PRICE_PER_M_OUTPUT", "0.40"))


class RunState(BaseModel):
    """Everything needed to resume a run. Saved to disk after every step."""
    run_id: str
    request: RunRequest
    status: str = "running"            # running | finished | failed
    identity: Optional[CompanyIdentity] = None
    plan: Optional[planner.ResearchPlan] = None
    research: Optional[ResearchResult] = None
    done_sections: dict[str, BriefSection] = Field(default_factory=dict)
    input_tokens: int = 0
    output_tokens: int = 0
    seconds_used: float = 0.0
    progress: list[str] = Field(default_factory=list)
    verify_totals: dict = Field(default_factory=dict)
    stop_reason: Optional[str] = None
    error: Optional[str] = None
    brief: Optional[ResearchBrief] = None


# ---------------- saving and loading ----------------

def _run_dir(run_id: str) -> Path:
    return RUNS_DIR / run_id


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.parent / (path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    for attempt in range(5):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:  # Windows: a reader has the file open for a moment
            time.sleep(0.05 * (attempt + 1))
    path.write_text(text, encoding="utf-8")


def _save(state: RunState) -> None:
    _write_atomic(_run_dir(state.run_id) / "state.json", state.model_dump_json())


def load_state(run_id: str) -> Optional[RunState]:
    path = _run_dir(run_id) / "state.json"
    for _ in range(3):
        if not path.exists():
            return None
        try:
            return RunState.model_validate_json(path.read_text(encoding="utf-8"))
        except Exception:
            time.sleep(0.1)
    return None


def read_trace(run_id: str) -> list[dict]:
    import json
    path = _run_dir(run_id) / "trace.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


class Tracer:
    """Appends one JSON line per step to trace.jsonl."""

    def __init__(self, run_id: str):
        self.run_id = run_id
        self.path = _run_dir(run_id) / "trace.jsonl"
        self.n = len(self.path.read_text(encoding="utf-8").splitlines()) if self.path.exists() else 0

    def step(self, name: str, started: float, tool: Optional[str] = None, input_summary: str = "",
             output_summary: str = "", usage: Optional[dict] = None, error: Optional[str] = None) -> None:
        usage = usage or {}
        self.n += 1
        rec = TraceStep(
            run_id=self.run_id, step_no=self.n, name=name, tool=tool,
            input_summary=input_summary[:300], output_summary=output_summary[:300],
            input_tokens=int(usage.get("input_tokens", 0) or 0),
            output_tokens=int(usage.get("output_tokens", 0) or 0),
            duration_seconds=round(time.monotonic() - started, 2), error=error)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(rec.model_dump_json() + "\n")


# ---------------- budget ----------------

def estimated_cost(state: RunState) -> float:
    return (state.input_tokens * PRICE_PER_M_INPUT + state.output_tokens * PRICE_PER_M_OUTPUT) / 1_000_000


def limit_hit(state: RunState) -> Optional[str]:
    """Return a human-readable reason if any budget limit is reached, else None."""
    req = state.request
    if state.input_tokens + state.output_tokens >= req.max_tokens:
        return f"token limit reached ({req.max_tokens})"
    if estimated_cost(state) >= req.max_cost_usd:
        return f"cost limit reached (${req.max_cost_usd:.2f})"
    if state.seconds_used >= req.max_seconds:
        return f"time limit reached ({req.max_seconds}s)"
    return None


# ---------------- finishing ----------------

def _finish(state: RunState, status: RunStatus, message: Optional[str], final: str = "finished") -> ResearchBrief:
    sections = []
    if state.plan:
        for item in state.plan.items:
            done = state.done_sections.get(item.section.value)
            if done:
                sections.append(done)
            else:
                why = state.stop_reason or "the run did not reach this section"
                sections.append(BriefSection(name=item.section, found=False, note=f"Not researched: {why}."))

    urls: list[str] = []
    for s in sections:
        for c in s.claims:
            urls += c.source_urls
        for conflict in s.conflicts:
            urls += [v.source_url for v in conflict.values]
    sources = []
    if state.research:
        for u in dict.fromkeys(urls):
            if u in state.research.sources:
                sources.append(state.research.sources[u].model_copy(update={"text": ""}))  # keep JSON small

    brief = ResearchBrief(
        run_id=state.run_id, status=status, status_message=message, request=state.request,
        identity=state.identity, sections=sections, sources=sources,
        usage=Usage(input_tokens=state.input_tokens, output_tokens=state.output_tokens,
                    estimated_cost_usd=round(estimated_cost(state), 6),
                    seconds_taken=round(state.seconds_used, 1)))
    d = _run_dir(state.run_id)
    _write_atomic(d / "brief.json", brief.model_dump_json(indent=2))
    _write_atomic(d / "brief.md", brief_to_markdown(brief))
    state.status, state.brief = final, brief
    _save(state)
    return brief


# ---------------- creating and running ----------------

def create_run(request: RunRequest) -> str:
    run_id = datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    _save(RunState(run_id=run_id, request=request))
    return run_id


def run(request: RunRequest, progress: Optional[Callable[[str], None]] = None,
        max_sections: Optional[int] = None) -> ResearchBrief:
    return execute(create_run(request), progress=progress, max_sections=max_sections)


def execute(run_id: str, progress: Optional[Callable[[str], None]] = None,
            max_sections: Optional[int] = None, overrides: Optional[dict] = None) -> ResearchBrief:
    """Run (or resume) a run. Finished sections are never repeated."""
    state = load_state(run_id)
    if state is None:
        raise ValueError(f"unknown run: {run_id}")
    if overrides:
        state.request = state.request.model_copy(update=overrides)
    if state.status == "finished" and state.brief and state.brief.status != RunStatus.PARTIAL:
        return state.brief  # already complete: nothing to do
    state.status, state.error, state.stop_reason = "running", None, None

    tracer = Tracer(run_id)
    base, t0 = state.seconds_used, time.monotonic()

    def tick() -> None:
        state.seconds_used = base + (time.monotonic() - t0)

    def say(msg: str) -> None:
        state.progress = (state.progress + [msg])[-60:]
        tick()
        _save(state)
        if progress:
            progress(msg)

    def charge(usage: dict) -> None:
        state.input_tokens += int(usage.get("input_tokens", 0) or 0)
        state.output_tokens += int(usage.get("output_tokens", 0) or 0)

    try:
        req = state.request

        # 1. Who is the company?
        if state.identity is None:
            say(f"identifying company: {req.company_name}")
            t = time.monotonic()
            identity, u = identify.identify_company(req.company_name, req.website, req.country)
            state.identity = identity
            charge(u)
            tracer.step("identify", t, tool="web_search+llm", input_summary=req.company_name,
                        output_summary=identity.reason, usage=u)
            tick()
            _save(state)
        identity = state.identity
        if identity.chosen is None:
            if identity.alternatives:
                say("several companies share this name: waiting for the user to choose")
                return _finish(state, RunStatus.NEEDS_CLARIFICATION, identity.reason)
            say("company not found")
            return _finish(state, RunStatus.NOT_FOUND, identity.reason)
        company = identity.chosen

        # 2. Plan
        if state.plan is None:
            say("planning the research")
            t = time.monotonic()
            plan, u = planner.make_plan(company)
            if max_sections:
                plan.items = plan.items[:max_sections]
            state.plan = plan
            charge(u)
            tracer.step("plan", t, tool="llm", input_summary=company.name,
                        output_summary=f"{len(plan.items)} sections planned", usage=u)
            _save(state)
        if state.research is None:
            state.research = ResearchResult(company_name=company.name)

        # 3. One section at a time, so a stop or crash never loses finished work
        for item in state.plan.items:
            key = item.section.value
            if key in state.done_sections:
                continue
            reason = limit_hit(state)
            if reason:
                state.stop_reason = reason
                say(f"stopping: {reason}")
                break
            one = planner.ResearchPlan(company_name=company.name, items=[item])

            say(f"researching: {key}")
            t = time.monotonic()
            research.research_company(company, one, progress=say, existing=state.research)
            ru = state.research.usage
            charge(ru)
            tracer.step(f"research:{key}", t, tool="web_search+fetch+llm", input_summary="; ".join(item.queries),
                        output_summary=f"{len(state.research.section_urls.get(key, []))} pages used, "
                                       f"{ru.get('searches', 0)} searches, {ru.get('pages_fetched', 0)} pages fetched",
                        usage=ru)

            t = time.monotonic()
            secs, u = extract.extract_claims(company, one, state.research, progress=say)
            charge(u)
            tracer.step(f"extract:{key}", t, tool="llm", output_summary=f"{u.get('claims_kept', 0)} claims kept, "
                        f"{u.get('claims_dropped', 0)} dropped (quote not on page)"
                        + (f" e.g. {u['dropped_examples'][:2]}" if u.get("dropped_examples") else ""), usage=u)

            t = time.monotonic()
            n_claims = sum(len(s.claims) for s in secs)
            say(f"verifying {n_claims} claims: {key}")
            secs, report, u = verify.verify_sections(secs, state.research, progress=say)
            charge(u)
            for k in ("checked", "supported", "corrected", "removed", "unverified"):
                state.verify_totals[k] = state.verify_totals.get(k, 0) + report[k]
            tracer.step(f"verify:{key}", t, tool="llm", output_summary=str({k: v for k, v in report.items()
                        if k != "removed_claims"}), usage=u)

            t = time.monotonic()
            secs, u = verify.find_conflicts(secs, state.research, progress=say)
            charge(u)
            tracer.step(f"conflicts:{key}", t, tool="llm",
                        output_summary=f"{sum(len(s.conflicts) for s in secs)} conflicts", usage=u)

            state.done_sections[key] = secs[0]
            tick()
            _save(state)

        if state.stop_reason:
            return _finish(state, RunStatus.PARTIAL,
                           f"Stopped early: {state.stop_reason}. Sections not reached are marked.")
        say("done")
        return _finish(state, RunStatus.COMPLETED, None)

    except Exception as e:  # crash: keep everything finished so far, allow resume
        tick()
        state.error = f"{type(e).__name__}: {e}"
        return _finish(state, RunStatus.FAILED, state.error, final="failed")
