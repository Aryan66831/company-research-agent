from src.agent import verify
from src.agent.research import ResearchResult
from src.agent.schemas import BriefSection, Claim, ClaimStatus, SectionName, Source

URL1, URL2 = "https://a.com", "https://b.com"
PAGE = "Infosys was founded in 1981 by seven engineers. It has about 330000 employees."
RESEARCH = ResearchResult(company_name="Infosys", sources={
    URL1: Source(url=URL1, text=PAGE),
    URL2: Source(url=URL2, text="Infosys has 300000 staff."),
})


def claim(cid, text, url=URL1):
    return Claim(id=cid, section=SectionName.OVERVIEW, text=text, source_urls=[url],
                 supporting_quote="founded in 1981 by seven engineers")


def section(*claims):
    return BriefSection(name=SectionName.OVERVIEW, claims=list(claims))


def run(monkeypatch, fake_answer, *claims):
    monkeypatch.setattr(verify, "_ask", lambda prompt, usage: fake_answer)
    sections, report, _ = verify.verify_sections([section(*claims)], RESEARCH)
    return sections[0], report


def test_partial_claim_is_corrected(monkeypatch):
    fake = {"results": [{"id": "c1", "verdict": "partial",
                         "corrected": "Infosys was founded in 1981 by seven engineers.", "reason": "no Pune"}]}
    sec, report = run(monkeypatch, fake, claim("c1", "Founded July 2, 1981 in Pune by seven engineers."))
    assert sec.claims[0].text == "Infosys was founded in 1981 by seven engineers."
    assert sec.claims[0].status == ClaimStatus.SUPPORTED
    assert "Original claim" in sec.claims[0].verifier_note
    assert report["corrected"] == 1


def test_unsupported_claim_is_removed(monkeypatch):
    fake = {"results": [{"id": "c1", "verdict": "unsupported", "corrected": None, "reason": "not stated"}]}
    sec, report = run(monkeypatch, fake, claim("c1", "Infosys has 5 million staff."))
    assert sec.claims == [] and sec.found is False
    assert report["removed"] == 1


def test_year_guard_downgrades_generous_verifier(monkeypatch):
    fake = {"results": [{"id": "c1", "verdict": "supported", "corrected": None, "reason": "ok"}]}
    sec, _ = run(monkeypatch, fake, claim("c1", "Infosys launched Finacle in 1999."))
    assert sec.claims[0].status == ClaimStatus.UNVERIFIED


def test_no_verifier_answer_means_unverified(monkeypatch):
    sec, report = run(monkeypatch, None, claim("c1", "Infosys was founded in 1981."))
    assert sec.claims[0].status == ClaimStatus.UNVERIFIED
    assert report["unverified"] == 1


def test_conflicting_values_are_both_kept(monkeypatch):
    fake = {"conflicts": [{"topic": "Employee count", "claim_ids": ["c1", "c2"]}]}
    monkeypatch.setattr(verify, "_ask", lambda prompt, usage: fake)
    sec = section(claim("c1", "Infosys has about 330000 employees.", URL1),
                  claim("c2", "Infosys has 300000 staff.", URL2))
    sections, _ = verify.find_conflicts([sec], RESEARCH)
    assert len(sections[0].claims) == 2
    assert len(sections[0].conflicts[0].values) == 2


def test_ids_with_brackets_still_match(monkeypatch):
    fake = {"results": [{"id": "[c1]", "verdict": "supported", "corrected": None, "reason": "ok"}]}
    sec, _ = run(monkeypatch, fake, claim("c1", "Infosys was founded by seven engineers."))
    assert sec.claims[0].status == ClaimStatus.SUPPORTED


def test_results_matched_by_position_when_ids_are_wrong(monkeypatch):
    fake = {"results": [{"id": "1", "verdict": "unsupported", "corrected": None, "reason": "no"}]}
    sec, report = run(monkeypatch, fake, claim("c1", "Infosys has 5 million staff."))
    assert sec.claims == [] and report["removed"] == 1


def test_verdict_with_capital_letters_is_understood(monkeypatch):
    fake = {"results": [{"id": "c1", "verdict": "Supported.", "reason": "ok"}]}
    sec, _ = run(monkeypatch, fake, claim("c1", "Infosys was founded by seven engineers."))
    assert sec.claims[0].status == ClaimStatus.SUPPORTED


def test_missing_answers_are_rechecked(monkeypatch):
    answers = [
        {"results": [{"id": "c1", "verdict": "supported", "reason": "ok"}]},
        {"results": [{"id": "c2", "verdict": "unsupported", "reason": "not stated"}]},
    ]
    monkeypatch.setattr(verify, "_ask", lambda prompt, usage: answers.pop(0))
    both = section(claim("c1", "Infosys was founded by seven engineers."),
                   claim("c2", "Infosys has 5 million staff."))
    sections, report, _ = verify.verify_sections([both], RESEARCH)
    assert len(sections[0].claims) == 1
    assert report["removed"] == 1


def test_passage_is_found_even_when_quote_punctuation_differs():
    page = "x " * 3000 + "| Headquarters | Bengaluru, Karnataka, India | " + "y " * 3000
    passage = verify.passage_for("Headquarters Bengaluru Karnataka India", page)
    assert "Bengaluru" in passage and len(passage) < 3000
