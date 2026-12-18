from concurrent.futures import ThreadPoolExecutor
import json
import os
import subprocess
import sys
from uuid import uuid4

import pytest

from aegis.brokers import AlpacaPaperBroker, FixtureBroker, process_order
from aegis.config import ROOT, WORKSPACE
from aegis.fixtures import proposal, quote
from aegis.jobs import drain, enqueue, tick
from aegis.policy import D, quote_errors, score
from aegis.store import DomainError, Store, digest
from aegis.trading import account_create, decision, fill, halt, portfolio, reserve_order

POLICIES = json.loads((ROOT / "examples/trading_policy_cases.json").read_text())


@pytest.mark.parametrize("case", POLICIES, ids=lambda c:c["name"])
def test_production_policy_matches_eight_reference_cases(case):
    result = score(*case["input"])
    assert [result["score_flat"], result["score_long"], result["action"]] == case["expected"]


def test_golden_round_trip_through_normal_api(client):
    response = client.post("/v1/demos/round-trip", headers={"Idempotency-Key":"golden"})
    assert response.status_code == 202
    job = client.get("/v1/jobs/"+response.json()["data"]["id"]).json()["data"]
    assert job["state"] == "succeeded"
    assert job["result"]["cash"] == "10007.40"
    assert job["result"]["orders"] == 2 and job["result"]["fills"] == 3
    result = client.get("/v1/paper/portfolios/"+job["result"]["account_id"]).json()["data"]
    assert D(result["cash"]) == D("10007.40")
    assert D(result["realized"]) == D("7.40")
    assert D(result["positions"]["ASTR"]["quantity"]) == 0
    assert D(result["fees"]) == 2
    for execution in result["fills"]:
        assert sum(D(p["amount"]) for p in execution["postings"]) == 0
    again = client.post("/v1/demos/round-trip", headers={"Idempotency-Key":"golden"})
    assert again.json()["data"]["id"] == job["id"]


def test_actual_worker_process_restart(store, settings):
    with store.transaction(WORKSPACE) as tx:
        job = enqueue(tx, "golden_round_trip", {})
    tick(store, WORKSPACE, job["id"])
    tick(store, WORKSPACE, job["id"])
    store.close()
    environment = dict(os.environ, AEGIS_DATABASE_URL=settings.database_url,
        AEGIS_STORAGE_ROOT=str(settings.storage), AEGIS_OWNER_SESSION_SECRET=settings.token)
    code = f"from aegis.jobs import drain; from aegis.config import WORKSPACE; r=drain({settings.database_url!r}, WORKSPACE, {job['id']!r}); assert r['result']['cash']=='10007.40'"
    subprocess.run([sys.executable, "-c", code], env=environment, check=True, timeout=60)
    reopened = Store(settings.database_url)
    with reopened.transaction(WORKSPACE) as tx:
        assert tx.get("job", job["id"])["result"]["fills"] == 3
    reopened.close()


def make_order(store, cash="10000", symbol="ASTR"):
    with store.transaction(WORKSPACE) as tx:
        account = account_create(tx, cash=cash)
        account["mandate"]["name_cap"] = "0.11"
        tx.put("account", account)
        d = decision(tx, proposal(account["id"], "2026-01-12T14:35:00Z", symbol=symbol))
        order = reserve_order(tx, d["id"], quote(symbol, "2026-01-12T14:35:01Z"),
            quote("SPY", "2026-01-12T14:35:01Z", "600"), "2026-01-12T14:35:01.5Z", max_quantity=10)
        return account, d, order


def test_lost_submit_response_never_resubmits(store):
    account, d, order = make_order(store)
    broker = FixtureBroker(store, WORKSPACE, lose_response=True)
    pending = process_order(store, WORKSPACE, order["id"], broker)
    assert pending["status"] == "unknown"
    reconciled = process_order(store, WORKSPACE, order["id"], FixtureBroker(store, WORKSPACE))
    assert reconciled["status"] == "accepted"
    with store.transaction(WORKSPACE) as tx:
        assert len(tx.list("broker_order")) == 1


def test_cancel_fill_race_and_duplicate(store):
    account, d, order = make_order(store)
    process_order(store, WORKSPACE, order["id"], FixtureBroker(store, WORKSPACE))
    with store.transaction(WORKSPACE) as tx:
        fill(tx, order["id"], "partial", "4", "100", "1", "2026-01-12T14:35:02Z")
        halt(tx, account["id"], "test halt")
    process_order(store, WORKSPACE, order["id"], FixtureBroker(store, WORKSPACE))
    with store.transaction(WORKSPACE) as tx:
        fill(tx, order["id"], "late-fill", "2", "100", "0", "2026-01-12T14:35:03Z")
        fill(tx, order["id"], "late-fill", "2", "100", "0", "2026-01-12T14:35:03Z")
        result = portfolio(tx, account["id"])
        assert D(result["positions"]["ASTR"]["quantity"]) == 6
        assert D(result["reserved_cash"]) == 0
        assert tx.get("order", order["id"])["status"] == "cancelled"
        assert D(tx.get("order", order["id"])["reserved_cash"]) == 0
        assert len(result["fills"]) == 2


@pytest.mark.parametrize("mutation,reason", [
    ({"feed":"iex"},"FEED_MISMATCH"), ({"generation":0},"CONNECTION_GENERATION"),
    ({"subscribed":False},"SUBSCRIPTION_MISSING"), ({"bid":"101"},"INVALID_QUOTE"),
    ({"event_at":"2026-01-12T14:34:50Z"},"STALE_QUOTE"),
    ({"received_at":"2026-01-12T14:35:05Z"},"FUTURE_QUOTE"), ({"conditions":["R"]},"QUOTE_CONDITION")])
def test_quote_quality_is_per_symbol(mutation, reason):
    q = quote("ASTR", "2026-01-12T14:35:01Z", feed="sip")
    q.update(mutation)
    assert reason in quote_errors(q,"2026-01-12T14:35:02Z","sip",1)


def test_wider_spread_loses_edge_and_missing_proxy_blocks(store):
    with store.transaction(WORKSPACE) as tx:
        account = account_create(tx)
        d = decision(tx, proposal(account["id"],"2026-01-12T14:35:00Z",mu="20"))
        q = quote("ASTR","2026-01-12T14:35:01Z")
        q.update(bid="99.85",ask="100.15")
        result = reserve_order(tx,d["id"],q,quote("SPY","2026-01-12T14:35:01Z"),"2026-01-12T14:35:01.5Z")
        assert "EDGE_LOST_AT_DISPATCH" in result["reasons"]
        result = reserve_order(tx,d["id"],q,None,"2026-01-12T14:35:01.5Z")
        assert "MISSING_QUOTE" in result["reasons"]


def test_future_evidence_abstains_and_halt_persists(store, settings):
    with store.transaction(WORKSPACE) as tx:
        account = account_create(tx)
        p = proposal(account["id"],"2026-01-12T14:35:00Z")
        p["event_available_at"] = "2026-01-13T15:00:00Z"
        assert decision(tx,p)["action"] == "SKIP"
        halt(tx,account["id"],"persist across restart")
    other=Store(settings.database_url)
    with other.transaction(WORKSPACE) as tx:
        assert tx.get("account",account["id"])["halted"]
    other.close()


def test_simultaneous_reservations_cannot_double_spend(store):
    with store.transaction(WORKSPACE) as tx:
        account = account_create(tx,cash="1000")
        account["mandate"].update(name_cap="1", portfolio_budget="1")
        tx.put("account",account)
    def entry(symbol):
        with store.transaction(WORKSPACE) as tx:
            d=decision(tx,proposal(account["id"],"2026-01-12T14:35:00Z",symbol=symbol))
            return reserve_order(tx,d["id"],quote(symbol,"2026-01-12T14:35:01Z"),quote("SPY","2026-01-12T14:35:01Z"),"2026-01-12T14:35:01.5Z")
    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes=list(executor.map(entry,["ASTR","NOVA"]))
    with store.transaction(WORKSPACE) as tx:
        state=portfolio(tx,account["id"])
        assert D(state["available_cash"]) >= 0
        assert D(state["reserved_cash"]) <= D(state["cash"])
        assert len([o for o in outcomes if o.get("outcome") == "rejected"]) == 1


def test_no_same_cutoff_or_over_limit_fill(store):
    account,d,order=make_order(store)
    with store.transaction(WORKSPACE) as tx:
        with pytest.raises(DomainError,match="strictly after"):
            fill(tx,order["id"],"badtime","1","100","0",order["submitted_after"])
        with pytest.raises(DomainError,match="limit"):
            fill(tx,order["id"],"badprice","1","200","0","2026-01-12T14:35:02Z")


def test_paper_adapter_rejects_live_hosts_and_fixture_inputs():
    with pytest.raises(DomainError,match="paper host"):
        AlpacaPaperBroker(host="https://api.alpaca.markets",key="test",secret="test")
    broker=AlpacaPaperBroker(key="test",secret="test")
    with pytest.raises(DomainError,match="entitled live inputs"):
        broker.submit({"mode":"fixture"})
