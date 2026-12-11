"""HTTP API. Start with:  uvicorn src.api.main:app --reload"""
from typing import Optional

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from src.agent import pipeline
from src.agent.schemas import RunRequest

app = FastAPI(title="Company Research Agent")


class ResumeOverrides(BaseModel):
    """Optional new limits when resuming a run that stopped on its budget."""
    max_tokens: Optional[int] = None
    max_cost_usd: Optional[float] = None
    max_seconds: Optional[int] = None


def _state(run_id: str):
    state = pipeline.load_state(run_id)
    if state is None:
        raise HTTPException(status_code=404, detail="unknown run id")
    return state


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/research", status_code=202)
def start_research(request: RunRequest, background: BackgroundTasks):
    run_id = pipeline.create_run(request)
    background.add_task(pipeline.execute, run_id)
    return {"run_id": run_id}


@app.get("/runs/{run_id}")
def get_run(run_id: str):
    s = _state(run_id)
    return {
        "run_id": s.run_id,
        "status": s.status,
        "progress": s.progress[-15:],
        "stop_reason": s.stop_reason,
        "error": s.error,
        "tokens": s.input_tokens + s.output_tokens,
        "estimated_cost_usd": round(pipeline.estimated_cost(s), 6),
        "seconds_used": round(s.seconds_used, 1),
        "sections_done": len(s.done_sections),
        "brief": s.brief.model_dump(mode="json") if s.brief else None,
    }


@app.get("/runs/{run_id}/trace")
def get_trace(run_id: str):
    _state(run_id)
    return pipeline.read_trace(run_id)


@app.get("/runs/{run_id}/markdown", response_class=PlainTextResponse)
def get_markdown(run_id: str):
    path = pipeline.RUNS_DIR / run_id / "brief.md"
    if not path.exists():
        raise HTTPException(status_code=404, detail="brief not ready yet")
    return path.read_text(encoding="utf-8")


@app.post("/runs/{run_id}/resume", status_code=202)
def resume_run(run_id: str, background: BackgroundTasks, overrides: Optional[ResumeOverrides] = None):
    _state(run_id)
    new_limits = overrides.model_dump(exclude_none=True) if overrides else None
    background.add_task(pipeline.execute, run_id, None, None, new_limits)
    return {"run_id": run_id, "resuming": True}
