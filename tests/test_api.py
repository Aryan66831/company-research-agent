from fastapi.testclient import TestClient

from src.agent import pipeline
from src.api.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"ok": True}


def test_start_status_and_unknown_run(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "RUNS_DIR", tmp_path)
    monkeypatch.setattr(pipeline, "execute", lambda *a, **k: None)   # don't run the real agent
    r = client.post("/research", json={"company_name": "Acme"})
    assert r.status_code == 202
    run_id = r.json()["run_id"]

    status = client.get(f"/runs/{run_id}").json()
    assert status["status"] == "running" and status["brief"] is None
    assert client.get(f"/runs/{run_id}/trace").json() == []
    assert client.get("/runs/does-not-exist").status_code == 404
    assert client.get(f"/runs/{run_id}/markdown").status_code == 404   # no brief yet
    assert client.post(f"/runs/{run_id}/resume", json={}).status_code == 202


def test_bad_request_is_rejected():
    assert client.post("/research", json={"company_name": ""}).status_code == 422
