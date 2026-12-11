import pytest

from src.agent import identify
from src.agent.search import SearchUnavailable

RESULT = {"title": "Acme Corp", "url": "https://acme.com", "snippet": "Acme makes anvils"}


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr(identify.time, "sleep", lambda s: None)


def test_search_engine_failure_is_not_reported_as_company_not_found(monkeypatch):
    def broken(*a, **k):
        raise SearchUnavailable("rate limited")
    monkeypatch.setattr(identify, "web_search", broken)
    with pytest.raises(RuntimeError) as err:
        identify.identify_company("Freshworks")
    assert "does NOT mean the company does not exist" in str(err.value)


def test_search_that_finds_nothing_means_not_found(monkeypatch):
    monkeypatch.setattr(identify, "web_search", lambda *a, **k: [])
    identity, _ = identify.identify_company("Zorblax")
    assert identity.exists is False and identity.chosen is None


def test_one_failed_query_does_not_stop_identification(monkeypatch):
    calls = {"n": 0}

    def flaky(query, **k):
        calls["n"] += 1
        if calls["n"] == 1:
            raise SearchUnavailable("blip")
        return [RESULT]
    monkeypatch.setattr(identify, "web_search", flaky)
    monkeypatch.setattr(identify, "ask_llm", lambda *a, **k: {
        "text": '{"exists": true, "reason": "r", "candidates": [{"name": "Acme Corp", "description": "anvils"}]}',
        "input_tokens": 1, "output_tokens": 1})
    identity, _ = identify.identify_company("Acme")
    assert identity.chosen.name == "Acme Corp"


def test_prompt_tells_the_model_to_list_every_company_sharing_the_name():
    prompt = identify._build_prompt("Mercury", None, None, [RESULT])
    assert "SHARE the name" in prompt
