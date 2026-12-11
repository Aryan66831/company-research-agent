from src.agent.render import brief_to_markdown
from src.agent.schemas import (BriefSection, Claim, ClaimStatus, CompanyCandidate, CompanyIdentity, Conflict,
                               ConflictValue, ResearchBrief, RunRequest, RunStatus, SectionName)

URL1, URL2 = "https://a.com/x", "https://b.com/y"


def _brief(status=RunStatus.COMPLETED, **kw):
    cand = CompanyCandidate(name="Acme Corp", description="Anvils", website="https://acme.com")
    sec = BriefSection(name=SectionName.OVERVIEW, claims=[
        Claim(id="o1", section=SectionName.OVERVIEW, text="Acme makes anvils.", source_urls=[URL1],
              status=ClaimStatus.SUPPORTED),
        Claim(id="o2", section=SectionName.OVERVIEW, text="Acme was founded in 1999.", source_urls=[URL2],
              status=ClaimStatus.UNVERIFIED)],
        conflicts=[Conflict(topic="Employee count", values=[
            ConflictValue(value="About 300 staff", source_url=URL1, source_date="2026-01-01"),
            ConflictValue(value="About 500 staff", source_url=URL2, source_date="2026-02-01")])])
    empty = BriefSection(name=SectionName.FUNDING, found=False, note="No public data.")
    return ResearchBrief(run_id="r1", status=status, request=RunRequest(company_name="Acme"),
                         identity=CompanyIdentity(chosen=cand, reason="Single match."),
                         sections=[sec, empty], **kw)


def test_every_claim_has_a_link_and_unverified_is_marked():
    md = brief_to_markdown(_brief())
    assert "Acme makes anvils. [1](https://a.com/x)" in md
    assert "unverified" in md
    assert "Sources disagree: Employee count" in md and "300" in md and "500" in md
    assert "No information found" in md


def test_partial_brief_is_clearly_marked():
    md = brief_to_markdown(_brief(RunStatus.PARTIAL, status_message="time limit reached"))
    assert "PARTIAL BRIEF" in md


def test_not_found_brief_has_no_report():
    b = ResearchBrief(run_id="r2", status=RunStatus.NOT_FOUND, status_message="no results",
                      request=RunRequest(company_name="Zorblax"))
    md = brief_to_markdown(b)
    assert "No report was generated" in md
