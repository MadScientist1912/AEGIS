from copy import deepcopy
from datetime import date, timedelta

import pytest

from aegis.config import WORKSPACE
from aegis.paper_trial import check_day, convert, create, equity, new_book, replay, rule, run_due, view
from aegis.policy import D
from aegis.price_forecast import ECB, initialize
from aegis.store import DomainError, digest


def seed(store):
    points=[dict(date=(date(2023,1,1)+timedelta(days=i)).isoformat(),close=str(D(1)+D(i)/10000)) for i in range(1000)]
    key=digest(points)
    row=dict(id=key,source_id=ECB,source_version=2,symbol="EUR/USD",unit="USD per EUR",points=points,data_hash=key,
        created_at="2026-12-05T15:00:00Z",received_at="2026-12-05T15:00:00Z",data_mode="reference_rate_historical_reconstruction")
    # Align final point to the prior workday, preserving a full valid prefix.
    for i,p in enumerate(points):p["date"]=(date(2026,12,4)-timedelta(days=999-i)).isoformat()
    with store.transaction(WORKSPACE) as tx:
        initialize(tx)
        tx.put("price_dataset",row,immutable=True)
        tx.put("price_refresh_state",dict(id=ECB,dataset_ids=[key],checked_at="2026-12-05T15:00:00Z"))
        trial=create(tx,"2026-12-05T16:00:00Z")
    return trial,row


def advanced(row,day,price="1.5",receipt=None):
    updated=deepcopy(row)
    updated["points"].append(dict(date=day,close=price))
    updated["id"]=updated["data_hash"]=digest(updated["points"])
    updated["received_at"]=receipt or day+"T17:29:00Z"
    return updated


def put_row(tx,row):
    tx.put("price_dataset",row,immutable=True)
    tx.put("price_refresh_state",dict(id=ECB,dataset_ids=[row["id"]],checked_at=row["received_at"]))


@pytest.mark.parametrize("exit_price",["0.00000001","0.01","1","1000"])
def test_reserve_and_currency_postings_survive_large_price_moves(exit_price):
    book=new_book()
    buy=convert(book,"BUY","1.1")
    assert D(book["usd"]) >= 800
    assert D(buy["notional"])+D(buy["fee"])<=200
    assert equity(book,exit_price)>=800
    sell=convert(book,"SELL",exit_price)
    assert D(book["usd"])>=800 and D(book["eur"])==0
    for fill in [buy,sell]:
        for c in ["USD","EUR"]:assert sum((D(p["amount"]) for p in fill["postings"] if p["currency"]==c),D(0))==0


def test_repeat_losses_cannot_spend_reserved_cash():
    book=new_book()
    for _ in range(30):
        convert(book,"BUY","1.1")
        convert(book,"SELL","0.01")
        assert D(book["usd"])>=800
    assert not convert(book,"BUY","1.1")
    assert equity(book,"1.1")>=800


def test_start_is_one_mandate_with_real_capital_and_frozen_backtest(store):
    trial,row=seed(store)
    assert (trial["start_date"],trial["end_date"],trial["next_check_at"])==("2026-12-06","2026-12-25","2026-12-06T17:30:00+00:00")
    assert trial["initial_usd"]=="1000.00" and trial["book"]["reserve_usd"]=="800.00"
    with store.transaction(WORKSPACE) as tx:
        assert create(tx,"2026-12-07T16:00:00Z")==trial
        assert len(tx.list("paper_journal"))==1
    original=replay(row["points"])
    changed=deepcopy(row["points"])
    changed[-1]["close"]="0.1"
    # Last point's price cannot change earlier fills or decisions.
    assert replay(changed)["fills"][:-1]==original["fills"][:-1]


def test_forward_decision_then_later_capture_fill_and_daily_dedup(store):
    trial,row=seed(store)
    with store.transaction(WORKSPACE) as tx:
        sunday=check_day(tx,trial,date(2026,12,6),row=row,at="2026-12-06T17:30:00Z")
        assert sunday["status"]=="no_new_data" and not tx.list("paper_fill")
        monday=advanced(row,"2026-12-07")
        put_row(tx,monday)
        day=check_day(tx,trial,date(2026,12,7),row=monday,at="2026-12-07T17:30:00Z")
        assert day["decision"]=="BUY" and not tx.list("paper_fill")
        tuesday=advanced(monday,"2026-12-08","1.4")
        put_row(tx,tuesday)
        result=check_day(tx,trial,date(2026,12,8),row=tuesday,at="2026-12-08T17:30:00Z")
        assert result["fill_id"] and len(tx.list("paper_fill"))==1
        assert D(trial["book"]["usd"])>=800 and D(trial["book"]["eur"])>0
        assert check_day(tx,trial,date(2026,12,8),row=tuesday,at="2026-12-08T18:00:00Z")==result
        assert len(tx.list("paper_fill"))==1
        assert result["observation_date"] > monday["points"][-1]["date"]


def test_source_future_receipt_gap_and_error_block_conversions(store):
    trial,row=seed(store)
    with store.transaction(WORKSPACE) as tx:
        future=advanced(row,"2026-12-06",receipt="2026-12-06T18:00:00Z")
        result=check_day(tx,trial,date(2026,12,6),row=future,at="2026-12-06T17:30:00Z")
        assert result["status"]=="stale_reference" and not tx.list("paper_fill")
        trial["pending"]=dict(id="prior",side="BUY",observation_date="2026-12-04",created_at="2026-12-05T16:00:00Z")
        gap=advanced(advanced(row,"2026-12-07"),"2026-12-08")
        put_row(tx,gap)
        result=check_day(tx,trial,date(2026,12,8),row=gap,at="2026-12-08T17:30:00Z")
        assert "Unobserved" in result["reason"] and not tx.list("paper_fill")
        result=check_day(tx,trial,date(2026,12,9),error="outage",at="2026-12-09T17:30:00Z")
        assert result["status"]=="data_unavailable" and trial["pending"] is None


def test_missed_days_never_backfill_and_schedule_stops_at_twenty(store,settings,monkeypatch):
    trial,row=seed(store)
    monkeypatch.setattr("aegis.paper_trial.refresh",lambda *args,**kwargs:None)
    result=run_due(settings,at="2026-12-27T18:00:00Z")
    assert result["days_recorded"]==20
    with store.transaction(WORKSPACE) as tx:
        report=view(tx)
        assert len(report["days"])==20 and all(d["status"]=="missed_check" for d in report["days"])
        assert not report["fills"] and report["trial"]["equity"]=="1000.00"
        assert report["trial"]["status"]=="completed" and not report["trial"]["scheduler_enabled"]
    assert run_due(settings,at="2026-12-28T18:00:00Z")["status"]=="completed"


def test_revoked_source_blocks_fetch_and_new_prices(store,settings,monkeypatch):
    trial,row=seed(store)
    with store.transaction(WORKSPACE) as tx:
        source=tx.get("source",ECB);source["permissions"]["analysis"]=False;tx.put("source",source)
    def reject(*args,**kwargs):raise DomainError("SOURCE_RIGHTS","Revoked",403)
    monkeypatch.setattr("aegis.paper_trial.refresh",reject)
    result=run_due(settings,at="2026-12-06T17:30:00Z")
    assert result["last_day"]["status"]=="data_unavailable"
    with store.transaction(WORKSPACE) as tx:
        assert not tx.list("paper_fill")
        with pytest.raises(DomainError):view(tx)


def test_terminal_open_position_remains_visible_without_fabricated_exit(store):
    trial,row=seed(store)
    with store.transaction(WORKSPACE) as tx:
        convert(trial["book"],"BUY","1.1")
        result=check_day(tx,trial,date(2026,12,25),row=row,at="2026-12-25T17:30:00Z")
        assert trial["status"]=="completed_unliquidated"
        assert not trial["pending"] and not trial["scheduler_enabled"]
        assert not result["fill_id"] and not tx.list("paper_fill")


def test_api_and_worker_are_authenticated_idempotent_and_do_not_run_early(client,settings,monkeypatch):
    seed(client.app.state.store)
    monkeypatch.setattr("aegis.paper_trial.run_due",lambda settings,**kwargs:run_due(settings,at="2026-12-05T17:30:00Z",**kwargs))
    path="/v1/paper-trial/start"
    response=client.post(path,json={},headers={"Idempotency-Key":"paper-start"})
    assert response.status_code==200
    assert response.json()["data"]==client.post(path,json={},headers={"Idempotency-Key":"paper-start"}).json()["data"]
    assert client.get("/v1/paper-trial",headers={"Authorization":"Bearer wrong"}).status_code==401
    job=client.post("/v1/paper-trial/check",json={},headers={"Idempotency-Key":"early-check"}).json()["data"]
    state=client.get("/v1/jobs/"+job["id"]).json()["data"]
    assert state["state"]=="succeeded" and state["summary"]["status"]=="not_due"
    assert not client.get("/v1/paper-trial").json()["data"]["days"]


def test_twenty_daily_cycles_reconcile_and_never_refill_capital(store,settings,monkeypatch):
    trial,row=seed(store)
    current={"row":row}
    monkeypatch.setattr("aegis.paper_trial.refresh",lambda *args,**kwargs:None)
    for i in range(20):
        day=(date(2026,12,6)+timedelta(days=i)).isoformat()
        # Controlled positive prices with a severe adverse move, not an owner's market record.
        current["row"]=advanced(current["row"],day,"1.5" if i<2 else "0.01")
        with store.transaction(WORKSPACE) as tx:put_row(tx,current["row"])
        first=run_due(settings,at=day+"T17:30:00Z")
        assert first["days_recorded"]==1
        assert run_due(settings,at=day+"T17:31:00Z")["status"] in {"not_due","completed","completed_unliquidated"}
        with store.transaction(WORKSPACE) as tx:
            report=view(tx)
            assert len(report["days"])==i+1
            assert D(report["trial"]["book"]["usd"])>=800 and D(report["trial"]["equity"])>=800
            for currency,field in [("USD","usd"),("EUR","eur")]:
                postings=sum((D(p["amount"]) for j in report["journal"] for p in j["postings"] if p["currency"]==currency and p["account"]=="cash"),D(0))
                assert postings==D(report["trial"]["book"][field])
    assert report["trial"]["initial_usd"]=="1000.00" and not report["trial"]["scheduler_enabled"]
    assert len(report["days"])==20 and report["fills"]
