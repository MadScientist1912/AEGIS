from copy import deepcopy
from datetime import date, timedelta
import io
import zipfile

import pytest

from aegis.config import WORKSPACE
from aegis.price_forecast import (CURRENCIES, ECB, calculate, catalogue, create_forecast,
    dataset, initialize, parse_ecb, refresh, signal_path)
from aegis.store import DomainError, now


def archive():
    start = date(2020, 1, 1)
    lines = ["Date,"+",".join(CURRENCIES)]
    for i in range(1000):
        lines.append((start+timedelta(days=i)).isoformat()+","+",".join(str(1+i/10000) for _ in CURRENCIES))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("eurofxref-hist.csv", "\n".join(lines))
    return out.getvalue()


def test_capture_dedup_evidence_and_preserved_revisions(store, settings):
    raw = archive()
    first = refresh(store, WORKSPACE, settings.storage, fetch=lambda:raw)
    second = refresh(store, WORKSPACE, settings.storage, fetch=lambda:pytest.fail("Must use cooldown"))
    assert second["cached"] and first["dataset_ids"] == second["dataset_ids"]
    with store.transaction(WORKSPACE) as tx:
        assert len(tx.list("price_dataset")) == 8
        original = tx.get("price_dataset", first["dataset_ids"][0])
        doc = tx.get("record", original["document_id"])
        assert doc["availability_basis"] == "capture_time"
        assert doc["source_available_at"] > original["last_observation"]
        tx.put("price_refresh_state", first | {"checked_at":"2020-01-01T00:00:00Z"})
    # A correction creates new datasets without mutating the frozen original.
    with zipfile.ZipFile(io.BytesIO(raw)) as z: text = z.read("eurofxref-hist.csv").decode()
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as z: z.writestr("eurofxref-hist.csv", text.replace("1.0999", "1.5"))
    changed = refresh(store, WORKSPACE, settings.storage, fetch=lambda:output.getvalue())
    assert changed["dataset_ids"] != first["dataset_ids"]
    with store.transaction(WORKSPACE) as tx:
        assert tx.get("price_dataset", original["id"]) == original


def test_invalid_archive_and_future_dates_rejected():
    with pytest.raises(DomainError, match="archive"):
        parse_ecb(b"bad zip", now())
    with pytest.raises(DomainError, match="archive"):
        parse_ecb(archive(), "2020-01-01T00:00:00Z")


def test_holdout_cannot_select_model_or_calibrate(store):
    with store.transaction(WORKSPACE) as tx: row = dataset(tx, "synthetic-bars-v1")
    original = calculate(row, 5, "10")
    changed = deepcopy(row)
    for p in changed["points"][357:]: p["close"] = "300"
    revised = calculate(changed, 5, "10")
    assert original["model"] == revised["model"]
    # Relative calibration widths are frozen even when terminal price changes.
    ratio = lambda e: float(e["future"][-1]["upper"])/float(e["future"][-1]["price"])
    assert ratio(original) == pytest.approx(ratio(revised))
    assert original["windows"]["calibration_end"] < original["windows"]["holdout_start"]


def test_signals_do_not_see_future_and_fill_next_observation(store):
    with store.transaction(WORKSPACE) as tx: row = dataset(tx, "synthetic-bars-v1")
    points = row["points"]
    full = signal_path(points, 250, "10")
    prefix = signal_path(points[:390], 250, "10")
    assert [{k:v for k,v in e.items() if k != "fill_date"} for e in full["events"][:140]] == [
        {k:v for k,v in e.items() if k != "fill_date"} for e in prefix["events"]]
    assert any(e["action"] == "BUY" for e in full["events"])
    assert any(e["action"] == "SELL" for e in full["events"])
    for e in full["events"]:
        if e["fill_date"]: assert e["fill_date"] > e["date"]
    changed = deepcopy(points)
    for p in changed[390:]: p["close"] = "1"
    assert signal_path(changed, 250, "10")["events"][:139] == full["events"][:139]


def test_flat_prices_select_persistence_and_abstain(store):
    with store.transaction(WORKSPACE) as tx: row = dataset(tx, "synthetic-bars-v1")
    for p in row["points"]: p["close"] = "100"
    result = calculate(row, 20, "10")
    assert result["model"]["window"] == 0
    assert result["research_action"] == result["live_action"] == "ABSTAIN"
    assert all(float(p["price"]) == pytest.approx(100) and p["price"] == p["lower"] == p["upper"] for p in result["future"])


@pytest.mark.parametrize("price", ["0", "-1", "1e-400", "1e400", "NaN"])
def test_unusable_numerical_prices_fail_closed(store, price):
    with store.transaction(WORKSPACE) as tx: row = dataset(tx, "synthetic-bars-v1")
    row["points"][-1]["close"] = price
    with pytest.raises(DomainError): calculate(row, 5, "10")


def test_api_auth_idempotency_restart_and_revocation(client, settings):
    path = "/v1/prices/forecast"
    body = dict(dataset_id="synthetic-bars-v1", horizon=5, one_way_cost_bps="10")
    headers = {"Idempotency-Key":"price-first"}
    first = client.post(path, json=body, headers=headers)
    assert first.status_code == 200, first.text
    report = first.json()["data"]
    assert report == client.post(path, json=body, headers=headers).json()["data"]
    assert report["evaluation"]["live_action"] == "ABSTAIN"
    assert client.get("/v1/prices").status_code == 200
    assert client.post(path, json=body, headers={"Authorization":"Bearer wrong"}).status_code == 401
    from aegis.store import Store
    separate = Store(settings.database_url)
    with separate.transaction(WORKSPACE) as tx:
        assert tx.get("price_forecast", report["id"]) == report
        source = tx.get("source", report["source_id"])
        source["permissions"]["display"] = False
        tx.put("source", source)
    separate.close()
    assert client.get(path+"/"+report["id"]).status_code == 403
    assert not client.get("/v1/prices").json()["data"]["reports"]
    # Idempotency replay must not leak a now-forbidden saved report.
    assert client.post(path, json=body, headers=headers).status_code == 403


def test_refresh_uses_worker_and_revocation_stops_network(client, monkeypatch):
    from aegis import price_forecast
    monkeypatch.setattr(price_forecast, "fetch_ecb", archive)
    response = client.post("/v1/prices/refresh", json={}, headers={"Idempotency-Key":"ecb-first"})
    assert response.status_code == 202
    job = client.get("/v1/jobs/"+response.json()["data"]["id"]).json()["data"]
    assert job["state"] == "succeeded", job
    state = client.get("/v1/prices").json()["data"]
    assert len([d for d in state["datasets"] if d["source_id"] == ECB]) == 8
    assert client.post("/v1/prices/forecast", json=dict(dataset_id=state["datasets"][0]["id"], horizon=20), headers={"Idempotency-Key":"real-forecast"}).status_code == 200
    with client.app.state.store.transaction(WORKSPACE) as tx:
        source = tx.get("source", ECB)
        source["permissions"]["analysis"] = False
        tx.put("source", source)
    monkeypatch.setattr(price_forecast, "fetch_ecb", lambda:pytest.fail("Revoked source must not fetch"))
    assert client.post("/v1/prices/refresh", json={}, headers={"Idempotency-Key":"revoked-refresh"}).status_code == 403


def test_terminal_watchlist_is_read_only_and_respects_current_rights(client, settings):
    path = "/v1/prices/watchlist"
    assert client.get(path, headers={"Authorization": ""}).status_code == 401
    assert client.get(path).json()["data"]["series"] == []
    store = client.app.state.store
    refresh(store, WORKSPACE, settings.storage, fetch=archive)
    data = client.get(path).json()["data"]
    assert len(data["series"]) == len(CURRENCIES)
    with store.transaction(WORKSPACE) as tx:
        for item in data["series"]:
            row = tx.get("price_dataset", item["id"])
            assert item["points"] == row["points"][-367:] and item["symbol"] == row["symbol"]
        assert tx.list("price_forecast") == [] and tx.list("job") == []
        source = tx.get("source", ECB)
        source["permissions"]["display"] = False
        tx.put("source", source)
    assert client.get(path).status_code == 403
