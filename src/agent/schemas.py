"""Data models for the Company Research Agent.

Every other part of the project (planner, verifier, API, UI) passes these
objects around, so they are defined once, here.
"""
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


# ---------- Enums: fixed lists of allowed values ----------

class ClaimStatus(str, Enum):
    PENDING = "pending"          # extracted, not yet checked
    SUPPORTED = "supported"      # verifier found it in the source text
    UNSUPPORTED = "unsupported"  # verifier could not find it (removed/corrected)
    UNVERIFIED = "unverified"    # could not check (e.g. page failed); shown with a warning


class RunStatus(str, Enum):
    COMPLETED = "completed"
    PARTIAL = "partial"                        # budget or time ran out
    NEEDS_CLARIFICATION = "needs_clarification"  # several companies share the name
    NOT_FOUND = "not_found"                    # company does not seem to exist
    FAILED = "failed"


class SectionName(str, Enum):
    OVERVIEW = "overview"
    PRODUCTS = "products_and_services"
    BUSINESS_MODEL = "business_model_and_customers"
    LEADERSHIP = "founders_and_leadership"
    FUNDING = "funding_and_financials"
    NEWS = "recent_news"
    COMPETITORS = "competitors"
    RISKS = "risks_and_red_flags"


# ---------- Input ----------

class RunRequest(BaseModel):
    """What the user sends to start a run."""
    company_name: str = Field(min_length=1)
    website: Optional[str] = None
    country: Optional[str] = None
    max_tokens: int = 200_000
    max_cost_usd: float = 0.50
    max_seconds: int = 300


# ---------- Company identification ----------

class CompanyCandidate(BaseModel):
    """One possible company that matches the name the user typed."""
    name: str
    website: Optional[str] = None
    country: Optional[str] = None
    description: str
    evidence_urls: list[str] = Field(default_factory=list)


class CompanyIdentity(BaseModel):
    """Result of the identification step."""
    chosen: Optional[CompanyCandidate] = None     # None if not found / ambiguous
    alternatives: list[CompanyCandidate] = Field(default_factory=list)
    reason: str                                    # WHY it was picked, or why not
    exists: bool = True


# ---------- Sources and claims ----------

class Source(BaseModel):
    url: str
    title: Optional[str] = None
    fetched_at: datetime = Field(default_factory=now_utc)
    published_date: Optional[str] = None
    text: str = ""   # cleaned page text, saved so the verifier can re-check it


class Claim(BaseModel):
    """ONE factual statement plus the evidence behind it."""
    id: str
    section: SectionName
    text: str
    source_urls: list[str] = Field(min_length=1)   # a claim without a source is invalid
    supporting_quote: Optional[str] = None         # exact words copied from the source
    status: ClaimStatus = ClaimStatus.PENDING
    verifier_note: Optional[str] = None


class ConflictValue(BaseModel):
    value: str
    source_url: str
    source_date: Optional[str] = None


class Conflict(BaseModel):
    """Used when sources disagree: we show ALL values instead of picking one."""
    topic: str                      # e.g. "Total funding raised"
    values: list[ConflictValue] = Field(min_length=2)


# ---------- The brief ----------

class BriefSection(BaseModel):
    name: SectionName
    found: bool = True              # False means "no information could be found"
    claims: list[Claim] = Field(default_factory=list)
    conflicts: list[Conflict] = Field(default_factory=list)
    note: Optional[str] = None      # e.g. "No public financial data found."


class Usage(BaseModel):
    """Cost tracking for one run."""
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost_usd: float = 0.0
    seconds_taken: float = 0.0

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


class ResearchBrief(BaseModel):
    """The final output. Saved as JSON and also rendered as Markdown."""
    run_id: str
    status: RunStatus
    status_message: Optional[str] = None
    request: RunRequest
    identity: Optional[CompanyIdentity] = None
    sections: list[BriefSection] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)
    usage: Usage = Field(default_factory=Usage)
    created_at: datetime = Field(default_factory=now_utc)


# ---------- Trace: one line per step of the run ----------

class TraceStep(BaseModel):
    run_id: str
    step_no: int
    name: str                       # e.g. "plan", "search", "fetch", "verify"
    tool: Optional[str] = None      # e.g. "tavily_search"
    input_summary: str = ""
    output_summary: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    duration_seconds: float = 0.0
    error: Optional[str] = None
    timestamp: datetime = Field(default_factory=now_utc)
