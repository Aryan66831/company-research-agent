from types import SimpleNamespace

from src.agent import llm


class FakeBusyError(Exception):
    code = 503


class FakeClient:
    """Fails twice with 503, then works."""
    def __init__(self):
        self.calls = 0
        self.models = SimpleNamespace(generate_content=self._generate)

    def _generate(self, **kwargs):
        self.calls += 1
        if self.calls <= 2:
            raise FakeBusyError("503 UNAVAILABLE high demand")
        return SimpleNamespace(
            text="hello",
            usage_metadata=SimpleNamespace(prompt_token_count=3, candidates_token_count=2),
        )


def test_ask_llm_retries_on_503(monkeypatch):
    client = FakeClient()
    monkeypatch.setattr(llm, "_get_client", lambda: client)
    monkeypatch.setattr(llm, "get_model", lambda: "fake-model")
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)  # don't really wait in tests
    out = llm.ask_llm("hi")
    assert out["text"] == "hello"
    assert client.calls == 3


def test_ask_llm_does_not_retry_bad_key(monkeypatch):
    class BadKey(Exception):
        code = 400

    def boom(**kwargs):
        raise BadKey("API key not valid")

    client = SimpleNamespace(models=SimpleNamespace(generate_content=boom))
    monkeypatch.setattr(llm, "_get_client", lambda: client)
    monkeypatch.setattr(llm, "get_model", lambda: "fake-model")
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    try:
        llm.ask_llm("hi")
        assert False, "should have raised"
    except BadKey:
        pass
