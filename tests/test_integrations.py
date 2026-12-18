import json
from types import SimpleNamespace

import pytest

from aegis import integrations
from aegis.config import WORKSPACE
from aegis.store import DomainError


def test_catalogue_is_fixed_and_paths_cannot_be_supplied():
    assert len(integrations.CATALOG) == 10
    for name in ("../TradingAgents", "C:/Windows", "TradingAgents;exit", "unknown"):
        with pytest.raises(DomainError):
            integrations.repository(name)


def test_component_environment_does_not_inherit_secrets(monkeypatch, tmp_path):
    monkeypatch.setenv("APCA_API_SECRET_KEY", "never-send-this")
    monkeypatch.setenv("OPENAI_API_KEY", "never-send-this-either")
    python = tmp_path / "python.exe"
    python.touch()
    monkeypatch.setattr(integrations, "python_path", lambda name: python)
    calls = []
    def run(args, **kwargs):
        calls.append((args, kwargs))
        return SimpleNamespace(returncode=0, stdout='upstream chatter\nAEGIS_RESULT={"operation":"test"}\n')
    monkeypatch.setattr(integrations.subprocess, "run", run)
    result = integrations.run_component("qlib")
    assert result["state"] == "component_verified"
    args, options = calls[0]
    assert "-c" not in args
    assert options["timeout"] == 90
    assert "APCA_API_SECRET_KEY" not in options["env"]
    assert "OPENAI_API_KEY" not in options["env"]
    assert options["env"]["HF_HUB_OFFLINE"] == "1"
    assert options.get("shell", False) is False


def test_failure_does_not_publish_upstream_logs(monkeypatch, tmp_path):
    python = tmp_path / "python.exe"
    python.touch()
    monkeypatch.setattr(integrations, "python_path", lambda name: python)
    monkeypatch.setattr(integrations.subprocess, "run", lambda *a, **kw: SimpleNamespace(returncode=1, stdout="secret-value"))
    result = integrations.run_component("qlib")
    assert result["state"] == "failed"
    assert "secret-value" not in json.dumps(result)


def test_exercise_is_authenticated_idempotent_and_saved(client, monkeypatch):
    calls = []
    def exercise(name):
        calls.append(name)
        return dict(id="saved-report", repository=name, revision="abc", state="component_verified", result={"operation":"fixture"})
    monkeypatch.setattr(integrations, "exercise", exercise)
    assert client.get("/v1/integrations", headers={"Authorization":""}).status_code == 401
    assert client.get("/v1/integrations", headers={"X-Workspace-ID":"other"}).status_code == 403
    path = "/v1/integrations/qlib/exercise"
    assert client.post(path).status_code == 400
    headers = {"Idempotency-Key":"single-exercise"}
    first = client.post(path, headers=headers).json()["data"]
    repeated = client.post(path, headers=headers).json()["data"]
    assert first["id"] == repeated["id"]
    assert calls == ["qlib"]
    state = client.get("/v1/jobs/" + first["id"]).json()["data"]
    assert state["state"] == "succeeded"
    report = client.get("/v1/integrations").json()["data"]["reports"][0]
    assert report["id"] == "saved-report"
    assert client.post("/v1/integrations/not-registered/exercise", headers=headers).status_code == 404
    assert any(e["event_type"] == "IntegrationComponentExercised" for e in client.get("/v1/audit").json()["data"])
