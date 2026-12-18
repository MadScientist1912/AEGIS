import json

import pytest

from aegis import local_ai
from aegis.store import DomainError


def test_unavailable_model_fails_without_inference(monkeypatch):
    monkeypatch.setattr(local_ai, "status", lambda: {"state":"model_missing"})
    with pytest.raises(DomainError, match="Start local Ollama"):
        local_ai.exercise()


@pytest.mark.parametrize("citations,accepted", [(["synthetic-original", "synthetic-revision"], True),
                                                (["synthetic-original", "synthetic-original"], False)])
def test_local_transport_fixed_endpoint_and_exact_citations(monkeypatch, citations, accepted):
    monkeypatch.setattr(local_ai, "status", lambda: dict(state="ready", digest="pinned-model-digest"))
    class Response:
        def raise_for_status(self): pass
        def json(self): return {"message":{"content":json.dumps(dict(summary="Revenue declined.", citations=citations))}}
    class Client:
        def __init__(self, **kwargs):
            assert kwargs["base_url"] == "http://127.0.0.1:11434"
            assert kwargs["trust_env"] is False
            assert kwargs["follow_redirects"] is False
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def post(self, path, **kwargs):
            assert path == "/api/chat"
            assert "tools" not in kwargs["json"]
            assert "synthetic-original" in kwargs["json"]["messages"][-1]["content"]
            return Response()
    monkeypatch.setattr(local_ai.httpx, "Client", Client)
    if not accepted:
        with pytest.raises(DomainError, match="Model citations"):
            local_ai.exercise()
    else:
        result = local_ai.exercise()
        assert result["deterministic_change_percent"] == "-10"
        assert result["model_digest"] == "pinned-model-digest"
        assert result["review_status"] == "unreviewed_model_interpretation"
        assert result["execution"] == "no_orders"
