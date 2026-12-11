import pytest
from pydantic import ValidationError

from src.agent.schemas import Claim, ClaimStatus, ResearchBrief, RunRequest, RunStatus, SectionName


def test_claim_requires_a_source():
    with pytest.raises(ValidationError):
        Claim(id="c1", section=SectionName.OVERVIEW, text="Acme was founded in 2010", source_urls=[])


def test_claim_defaults_to_pending():
    c = Claim(id="c1", section=SectionName.OVERVIEW, text="Acme was founded in 2010",
              source_urls=["https://example.com/about"])
    assert c.status == ClaimStatus.PENDING


def test_brief_roundtrip_json():
    req = RunRequest(company_name="Acme")
    brief = ResearchBrief(run_id="r1", status=RunStatus.NOT_FOUND, request=req)
    restored = ResearchBrief.model_validate_json(brief.model_dump_json())
    assert restored.run_id == "r1"
