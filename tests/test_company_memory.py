from dataclasses import replace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from aegis.api import create_app
from aegis.company_memory import TENANT

PREFIX = "/v1/company-memory"
RATES = PREFIX + "/desks/rates"
CREDIT = PREFIX + "/desks/credit"
OWNER = {"Authorization": "Bearer test-owner-session-secret"}
TOKENS = {k: {"Authorization": "Bearer test-desk-" + k} for k in ("rates", "credit")}


def app_for(settings):
    return create_app(replace(settings, company_rates_token="test-desk-rates", company_credit_token="test-desk-credit"))


def api_data(response):
    assert response.status_code == 200, response.text
    return response.json()["data"]


def post(client, path, body, key=None):
    return client.post(PREFIX + "/operator/" + path, json=body,
                       headers={**OWNER, "Idempotency-Key": key or str(uuid4())})


def sync(client, limit=100):
    state = api_data(client.get(PREFIX + "/operator", headers=OWNER))
    return api_data(post(client, "sync", {"cursor": state["cursor"], "limit": limit}))


@pytest.fixture
def desks(settings):
    with TestClient(app_for(settings)) as client:
        sync(client)
        yield client


def test_scope_and_point_in_time(desks):
    assert desks.get(RATES + "/review").status_code == 401
    assert desks.get(RATES + "/review", headers=TOKENS["credit"]).status_code == 404
    assert desks.get(PREFIX + "/operator", headers=TOKENS["rates"]).status_code == 403
    assert desks.get("/v1/workspace", headers=TOKENS["rates"]).status_code == 401
    assert desks.get(RATES + "/review", headers={**TOKENS["rates"], "X-Workspace-ID": "other"}).status_code == 403
    rates = api_data(desks.get(RATES + "/review", headers=TOKENS["rates"]))
    assert rates["previous_limit"]["usd"] == "100000" and rates["current_limit"]["usd"] == "80000"
    positions = rates["positions"]
    assert [(p["instrument"], p["status"]) for p in positions] == [
        ("UST2", "over_limit"), ("UST5", "within_limit"), ("UST10", "stale_mark"), ("SWAP7", "missing_mark")]
    assert positions[0]["price_usd"] == "86" and positions[0]["excess_usd"] == "6000"
    assert positions[1]["value_usd"] == "49500" and positions[2]["value_usd"] is None
    later = api_data(desks.get(RATES + "/review?cutoff=2026-12-04T15:00:06Z", headers=TOKENS["rates"]))
    assert later["positions"][0]["excess_usd"] == "15000"
    credit = api_data(desks.get(CREDIT + "/review", headers=TOKENS["credit"]))
    assert credit["current_limit"]["usd"] == "60000" and credit["positions"][0]["position_id"] == "C-01"
    assert desks.get(CREDIT + "/evidence/rates-policy-limit-v2", headers=TOKENS["credit"]).status_code == 404
    assert api_data(desks.get(CREDIT + "/search?q=rates", headers=TOKENS["credit"])) == []
    own = api_data(desks.get(RATES + "/review?mode=system_as_of", headers=TOKENS["rates"]))
    assert own["citations"] == [] and own["status"] == "insufficient_evidence"
    assert desks.get(RATES + "/evidence/marks-UST2-v2", headers=TOKENS["rates"]).status_code == 404
    assert desks.get(RATES + "/review?cutoff=2026-12-04", headers=TOKENS["rates"]).status_code == 422


def test_frozen_review_citations_export_and_revocation(desks):
    def read(suffix):
        return desks.get(RATES + suffix, headers=TOKENS["rates"])
    key = api_data(desks.post(RATES + "/reports", json={}, headers=TOKENS["rates"]))["id"]
    assert api_data(desks.post(RATES + "/reports", json={}, headers=TOKENS["rates"]))["id"] == key
    assert read("/reports/" + key + "/export").json()["current_limit"]["usd"] == "80000"
    api_data(post(desks, "change", {"action": "amend"}))
    sync(desks)
    assert api_data(read("/review"))["current_limit"]["usd"] == "90000"
    assert api_data(read("/reports/" + key))["current_limit"]["usd"] == "80000"
    assert len(api_data(read("/search?q=hedge"))) == 3
    assert api_data(read("/evidence/rates-policy-limit-v2"))["content"]["limit_usd"] == "80000"
    assert desks.get(CREDIT + "/reports/" + key, headers=TOKENS["credit"]).status_code == 404
    api_data(post(desks, "change", {"action": "revoke_policy"}))
    assert api_data(read("/review"))["status"] == "insufficient_evidence"
    assert api_data(read("/search")) == [] and api_data(read("/reports")) == []
    for path in ("/evidence/rates-policy-limit-v2", "/reports/" + key, "/reports/" + key + "/export"):
        assert read(path).status_code == 404
    assert desks.post(RATES + "/reports", headers=TOKENS["rates"], json={}).status_code == 409
    assert api_data(desks.get(CREDIT + "/review", headers=TOKENS["credit"]))["status"] == "ready"


def test_checkpoint_and_changes_racing_backfill(settings):
    with TestClient(app_for(settings)) as client:
        first = post(client, "sync", {"cursor": 0, "limit": 1}, "fixed")
        assert api_data(first)["cursor"] == 1
        assert api_data(post(client, "sync", {"cursor": 0, "limit": 1}, "fixed"))["cursor"] == 1
        assert post(client, "sync", {"cursor": 0, "limit": 1}).status_code == 409
        api_data(post(client, "change", {"action": "amend"}))
        api_data(post(client, "change", {"action": "remove_policy"}))
        assert not api_data(client.get(RATES + "/search", headers=TOKENS["rates"]))
    with TestClient(app_for(settings)) as restarted:
        assert api_data(restarted.get(PREFIX + "/operator", headers=OWNER))["cursor"] == 1
        sync(restarted)
        state = api_data(restarted.get(PREFIX + "/operator", headers=OWNER))
        assert state["cursor"] == state["head"] and state["head"] == state["watermark"] + 2
        assert state["excluded"] == 2 and state["query_only"] == 2
        assert api_data(post(restarted, "change", {"action": "grant_policy"}))["changed"] is False
        assert not api_data(restarted.get(RATES + "/search", headers=TOKENS["rates"]))


def test_sync_rolls_back_on_gap(settings):
    app = app_for(settings)
    with TestClient(app) as client:
        with app.state.store.transaction(TENANT) as tx:
            from sqlalchemy import delete
            from aegis.store import objects
            tx.c.execute(delete(objects).where(objects.c.workspace == TENANT, objects.c.kind == "journal", objects.c.id == "3"))
        assert post(client, "sync", {"cursor": 0, "limit": 4}).status_code == 409
        state = api_data(client.get(PREFIX + "/operator", headers=OWNER))
        assert state["cursor"] == 0 and state["indexed"] == 0


def test_training_rights_maturity_holdout_and_quarantine(desks):
    def fit():
        return api_data(desks.post(RATES + "/studies", headers=TOKENS["rates"]))
    result = fit()
    assert result["id"] == fit()["id"]
    assert (result["baseline"]["count"], result["challenger"]["count"], result["holdout_count"]) == (4, 6, 3)
    ids = [x["version_id"] for x in result["manifest"]["challenger"]]
    assert "outcomes-case-12-v1" not in ids and "outcomes-case-15-v1" not in ids
    assert result["baseline"]["mae_bp"] == pytest.approx(5 / 3, abs=1e-6)
    assert result["promotion"] == "research_only"
    assert desks.get(CREDIT + "/studies/" + result["id"], headers=TOKENS["credit"]).status_code == 404
    api_data(post(desks, "change", {"action": "withdraw_training"}))
    assert desks.get(RATES + "/studies/" + result["id"], headers=TOKENS["rates"]).status_code == 404
    assert api_data(desks.get(RATES + "/evidence/outcomes-case-11-v1", headers=TOKENS["rates"]))
    refit = fit()
    assert refit["baseline"] == result["baseline"] and refit["challenger"]["count"] == 4
    assert "outcomes" not in refit["manifest"]["rights_versions"]
    api_data(post(desks, "change", {"action": "grant_training"}))
    assert desks.get(RATES + "/studies/" + result["id"], headers=TOKENS["rates"]).status_code == 404


def test_local_model_sees_only_desk_and_rechecks_before_release(desks, monkeypatch):
    from aegis import company_model
    observed = []

    def model(packet):
        observed.append(packet)
        assert "C-01" not in str(packet)
        result = company_model.Reading(current_policy_id="rates-policy-limit-v2", over_limit=["R-01"], uncovered=["R-03", "R-04"])
        return result, {"model": "synthetic-test-double", "digest": "fixture"}, 0.01

    monkeypatch.setattr(company_model, "infer", model)
    assert api_data(desks.post(RATES + "/model-check", headers=TOKENS["rates"], json={}))["matched"]

    def racing(packet):
        api_data(post(desks, "change", {"action": "revoke_policy"}))
        return model(packet)

    monkeypatch.setattr(company_model, "infer", racing)
    assert desks.post(RATES + "/model-check", headers=TOKENS["rates"], json={}).status_code == 409
    assert desks.post(RATES + "/model-check", headers=TOKENS["rates"], json={}).status_code == 409
    assert len(observed) == 2


def test_old_backup_cannot_restore_removed_policy(settings, tmp_path):
    import os
    import subprocess
    import sys

    archive = tmp_path / "before-removal.zip"
    env = dict(os.environ, AEGIS_DATABASE_URL=settings.database_url, AEGIS_STORAGE_ROOT=str(settings.storage),
               AEGIS_OWNER_SESSION_SECRET=settings.token)

    def cli(*args, environment=env):
        subprocess.run([sys.executable, "-m", "aegis.cli", *map(str, args)],
                       env=environment, check=True, capture_output=True, timeout=30)

    with TestClient(app_for(settings)) as client:
        sync(client)
        key = api_data(client.post(RATES + "/reports", json={}, headers=TOKENS["rates"]))["id"]
        cli("backup", archive)
        api_data(post(client, "change", {"action": "remove_policy"}))
    for name, authority in (("same", settings.database_url), ("missing", f"sqlite:///{tmp_path / 'absent.db'}")):
        restored = tmp_path / name
        cli("restore", archive, restored, environment=dict(env, AEGIS_DATABASE_URL=authority))
        with TestClient(app_for(replace(settings, database_url=f"sqlite:///{restored / 'aegis.db'}"))) as client:
            assert api_data(client.get(RATES + "/search", headers=TOKENS["rates"])) == []
            assert client.get(RATES + "/reports/" + key + "/export", headers=TOKENS["rates"]).status_code == 404
            credit = api_data(client.get(CREDIT + "/review", headers=TOKENS["credit"]))
            assert credit["status"] == ("ready" if name == "same" else "insufficient_evidence")
            if name == "missing":
                status = api_data(client.get(PREFIX + "/operator", headers=OWNER))
                assert post(client, "sync", {"cursor": status["cursor"]}).status_code == 409


def test_institutional_deployment_requires_its_runtime(monkeypatch):
    from aegis.config import Settings
    monkeypatch.setenv("AEGIS_DEPLOYMENT_PROFILE", "restricted_intranet")
    with pytest.raises(ValueError, match="fixture deployment profile"):
        Settings.load()


def test_existing_v1_database_is_upgraded_once(tmp_path):
    from sqlalchemy import create_engine, insert, inspect, select
    from aegis.store import commands, events, metadata, migrations, objects, Store
    url = f"sqlite:///{tmp_path / 'v1.db'}"
    original = create_engine(url)
    with original.begin() as connection:
        metadata.create_all(connection, tables=[objects, commands, events, migrations])
        connection.execute(insert(migrations).values(version=1))
        connection.execute(insert(objects).values(workspace="old", kind="sentinel", id="kept",
                           body={"id": "kept", "value": "1000.00"}, created_at="2026-12-01T00:00:00Z"))
    original.dispose()
    for _ in range(2):
        updated = Store(url)
        with updated.transaction("old") as tx:
            assert list(tx.c.execute(select(migrations.c.version).order_by(migrations.c.version)).scalars()) == [1, 2]
            assert inspect(tx.c).has_table("company_positions")
            assert tx.get("sentinel", "kept")["value"] == "1000.00"
        updated.close()
