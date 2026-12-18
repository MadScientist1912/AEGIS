"""Explicitly synthetic deterministic operational fixtures; never live market data."""
from datetime import datetime, timedelta, timezone
import json
from uuid import uuid4

from .brokers import FixtureBroker, process_order
from .config import ROOT, WORKSPACE
from .memory import commit_import, preview_import
from .policy import D
from .store import Store, digest, now
from .trading import account_create, decision, fill, portfolio, reserve_order


def bootstrap(store, workspace=WORKSPACE):
    with store.transaction(workspace) as tx:
        registry = json.loads((ROOT / "config/source_registry.json").read_text(encoding="utf-8"))
        for source in registry["sources"]:
            if not tx.get("source", source["source_id"], False):
                tx.put("source", dict(source, id=source["source_id"], version=1,
                    status="ready" if source["slug"] == "synthetic" else "unconfigured"))
        if not tx.get("setting", "initialised", False):
            records = json.loads((ROOT / "examples/memory_records.json").read_text(encoding="utf-8"))
            preview = preview_import(tx, records)
            commit_import(tx, preview["id"], preview["preview_hash"])
            account_create(tx)
            tx.put("setting", dict(id="initialised", at=now(), fixtures="bundled-synthetic-v1"))


def quote(symbol, at, mid="100.01", feed="fixture", generation=1):
    mid = D(mid)
    return dict(id=str(uuid4()), symbol=symbol, bid=str(mid - D("0.01")), ask=str(mid + D("0.01")),
        bid_size="100", ask_size="100", event_at=at, received_at=at,
        feed=feed, generation=generation, subscribed=True, conditions=[], data_mode="synthetic")


def proposal(account_id, cutoff, mu="32", symbol="ASTR", **kwargs):
    return dict(account_id=account_id, symbol=symbol, cutoff=cutoff, forecast_bps=mu,
        uncertainty_bps="10", cost_bps="4", exit_cost_bps="4", margin_bps="0", input_mode="fixture",
        event_available_at="2026-01-09T21:00:00Z", event_stored_at="2026-01-09T21:00:01Z",
        model_version="reference-fixture-v1", event_age_sessions=1, features_complete=True,
        median_dollar_volume="10000000", **kwargs)


def golden_step(store, workspace, job_id):
    with store.transaction(workspace) as tx:
        job = tx.get("job", job_id)
        checkpoint = job.get("checkpoint", 0)
        if checkpoint == 0:
            account = account_create(tx, "Golden round-trip · synthetic", "10000.00")
            account["mandate"]["name_cap"] = "0.11"
            tx.put("account", account)
            job["account_id"] = account["id"]
            d = decision(tx, proposal(account["id"], "2026-01-12T14:35:00Z"))
            order = reserve_order(tx, d["id"], quote("ASTR", "2026-01-12T14:35:01Z"),
                quote("SPY", "2026-01-12T14:35:01Z", "600"), "2026-01-12T14:35:01.500000Z", max_quantity=10)
            job["buy_order_id"] = order["id"]
            job.update(checkpoint=1, progress=20)
            tx.put("job", job)
            return job
    if checkpoint == 1:
        process_order(store, workspace, job["buy_order_id"], FixtureBroker(store, workspace))
        with store.transaction(workspace) as tx:
            fill(tx, job["buy_order_id"], f"{job_id}:buy:1", "4", "100.00", "1", "2026-01-12T14:35:02Z")
            fill(tx, job["buy_order_id"], f"{job_id}:buy:2", "6", "100.10", "0", "2026-01-12T14:35:03Z")
            fill(tx, job["buy_order_id"], f"{job_id}:buy:1", "4", "100.00", "1", "2026-01-12T14:35:02Z")
            job.update(checkpoint=2, progress=45, entry_cash=tx.get("account", job["account_id"])["cash"])
            tx.put("job", job)
            tx.audit("FixtureRestartCheckpoint", dict(job_id=job_id, account_id=job["account_id"]))
            return job
    if checkpoint == 2:
        with store.transaction(workspace) as tx:
            d = decision(tx, proposal(job["account_id"], "2026-01-13T14:35:00Z", mu="-9"))
            order = reserve_order(tx, d["id"], quote("ASTR", "2026-01-13T14:35:01Z", "101"),
                quote("SPY", "2026-01-13T14:35:01Z", "601"), "2026-01-13T14:35:01.500000Z")
            job["sell_order_id"] = order["id"]
            job.update(checkpoint=3, progress=65)
            tx.put("job", job)
        process_order(store, workspace, job["sell_order_id"], FixtureBroker(store, workspace, lose_response=True))
        return job
    if checkpoint == 3:
        process_order(store, workspace, job["sell_order_id"], FixtureBroker(store, workspace))
        with store.transaction(workspace) as tx:
            fill(tx, job["sell_order_id"], f"{job_id}:sell:1", "10", "101.00", "1", "2026-01-13T14:35:03Z")
            result = portfolio(tx, job["account_id"])
            cash = sum((D(p["amount"]) for f in result["fills"] for p in f["postings"] if p["account"] == "cash"), D(0))
            reconciled = D(result["cash"]) == D(result["initial_cash"]) + cash
            assert D(result["cash"]) == D("10007.40") and D(result["positions"]["ASTR"]["quantity"]) == 0
            job.update(checkpoint=4, progress=100, state="succeeded", finished_at=now(), result=dict(
                account_id=job["account_id"], cash="10007.40", realized="7.40", positions="0", orders=2, fills=3,
                fees="2.00", entry_cash=job["entry_cash"], reconciled=reconciled, mode="synthetic_fixture",
                restart="Reloaded from the committed worker checkpoint", unknown_submission="Resolved using the original client order identifier"))
            tx.put("job", job)
            tx.audit("GoldenReplayCompleted", dict(job_id=job_id, **job["result"]))
            return job
    return job


def synthetic_training_rows():
    import numpy as np
    rng = np.random.default_rng(7)
    rows = []
    start = datetime(2024, 1, 2, 14, 35, tzinfo=timezone.utc)
    days = [start + timedelta(days=i) for i in range(300) if (start + timedelta(days=i)).weekday() < 5]
    for cutoff in days:
        for symbol in ("ASTR", "NOVA", "ORBT"):
            earnings, reaction, amendment = rng.normal(0, 30), rng.normal(0, 20), rng.normal(0, 4)
            label = .4 * earnings - .2 * reaction + .5 * amendment + rng.normal(0, 25)
            rows.append(dict(symbol=symbol, cutoff=cutoff.isoformat(), features_available_at=cutoff.isoformat(),
                label_available_at=(cutoff + timedelta(days=9)).isoformat(), label_bps=str(label),
                earnings_change_bps=str(earnings), reaction_bps=str(reaction), amendment_bps=str(amendment),
                event_age=str(rng.integers(0, 5)), volatility_bps="120", spread_bps="4", log_dollar_volume="17"))
    return rows
