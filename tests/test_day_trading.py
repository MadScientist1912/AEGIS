import json

import httpx
import pytest

from aegis import broker_data
from aegis.config import WORKSPACE
from aegis.day_trading import POLICY, exit_guard, revise, risk_plan, scan
from aegis.policy import D
from aegis.store import DomainError


def prior(tx,eur="0"):
    row=dict(id="existing-paper-fund",equity="997.50",initial_usd="1000.00",status="scheduled",
        book=dict(usd="997.50",eur=eur,fees="2.50",reserve_usd="800.00",max_entry_usd="200.00",cost_bps="10"),
        start_date="2026-12-06",end_date="2026-12-25",scheduler_enabled=True,next_check_at="2026-12-06T17:30:00Z",pending=None)
    tx.put("paper_trial",row)
    return row


def test_revision_removes_lock_without_refilling_fund_and_archives_history(store):
    with store.transaction(WORKSPACE) as tx:
        old=prior(tx)
        changed=revise(tx)
        assert changed["book"]["reserve_usd"]=="0.00" and changed["book"]["max_entry_usd"]=="1000.00"
        assert changed["book"]["usd"]==old["book"]["usd"] and changed["equity"]=="997.50"
        assert not changed["scheduler_enabled"] and changed["next_check_at"] is None
        assert changed["policy"]["profit_target_equity"]=="1300.01"
        assert tx.list("paper_mandate_revision")[0]["prior_state"]==old
        assert revise(tx)==changed and len(tx.list("paper_mandate_revision"))==1


def test_open_old_position_cannot_be_silently_relabelled(store):
    with store.transaction(WORKSPACE) as tx:
        prior(tx,"1")
        with pytest.raises(DomainError):revise(tx)
        assert not tx.list("paper_mandate_revision")


def plan(**kwargs):
    return risk_plan(**(dict(cash="1000",equity="1000",day_start_equity="1000",entry="100",stop="99.9",quantity_step=".001")|kwargs))


def test_buying_power_is_unlocked_but_planned_loss_is_sized():
    result=plan()
    assert result["action"]=="ALLOW_SIMULATION"
    assert D(result["notional_usd"])>800 and D(result["planned_loss_usd"])<=10
    assert D(result["notional_usd"])*D("1.001")<=1000
    result=plan(equity="805",day_start_equity="805")
    assert D(result["planned_loss_usd"])<=5


@pytest.mark.parametrize("overrides",[dict(equity="800"),dict(equity="950"),dict(equity="1300.01"),dict(halted=True)])
def test_risk_halts_do_not_increase_position_to_force_target(overrides):
    assert plan(**overrides)["action"]=="BLOCK"


def test_session_exit_and_profit_target_boundaries():
    params=dict(equity="1000",day_start_equity="1000",at="2026-12-07T15:54:59Z",session_close="2026-12-07T16:00:00Z")
    assert exit_guard(**params)["action"]=="MONITOR"
    assert exit_guard(**(params|dict(at="2026-12-07T15:55:00Z")))["action"]=="FLATTEN"
    assert exit_guard(**(params|dict(equity="1300")))["action"]=="MONITOR"
    assert exit_guard(**(params|dict(equity="1300.01")))["action"]=="EXIT_AND_LOCK_PROFIT"
    assert exit_guard(**(params|dict(equity="700")))["action"]=="EXIT_AND_HALT"
    # A real gap can breach $800: do not clip it or claim the budget is guaranteed.
    assert plan(equity="700")["quantity"]=="0"


def test_api_auth_revision_retry_and_live_scan_scope(client):
    with client.app.state.store.transaction(WORKSPACE) as tx:prior(tx)
    h={"Idempotency-Key":"revised-once"}
    first=client.post("/v1/day-trading/revise",json={},headers=h)
    repeated=client.post("/v1/day-trading/revise",json={},headers=h)
    assert first.status_code==repeated.status_code==200
    assert first.json()["data"]==repeated.json()["data"]
    state=client.get("/v1/day-trading").json()["data"]
    assert state["trial"]["execution_mode"]=="intraday"
    assert state["scan"]["selection"]=="ABSTAIN" and state["scan"]["live_candidates"]==0
    assert not state["scan"]["rows"]
    assert client.get("/v1/day-trading",headers={"Authorization":"Bearer bad"}).status_code==401
    job=client.post("/v1/paper-trial/check",json={},headers={"Idempotency-Key":"intraday-guard"}).json()["data"]
    assert client.get("/v1/jobs/"+job["id"]).json()["data"]["summary"]["status"]=="awaiting_intraday_feed"


def configure(tx,provider):
    broker_data.initialize(tx)
    source=tx.get("source",broker_data.IDS[provider]);source["permissions"].update(storage=True,analysis=True,display=True);tx.put("source",source)


def test_broker_status_never_exposes_secrets_and_routes_are_read_only(store,monkeypatch):
    for env in broker_data.ENV["trading212"]:monkeypatch.setenv(env,"SENSITIVE_TEST_VALUE")
    monkeypatch.setenv("AEGIS_T212_ENV","demo")
    with store.transaction(WORKSPACE) as tx:
        assert "SENSITIVE_TEST_VALUE" not in json.dumps(broker_data.status(tx))
    with pytest.raises(DomainError,match="metadata only"):broker_data.request("trading212","place_order")
    seen=[]
    original=httpx.Client
    def handler(request):
        seen.append((request.method,str(request.url)))
        return httpx.Response(200,json=[dict(ticker="TEST_US_EQ",currencyCode="USD",type="STOCK")])
    monkeypatch.setattr(httpx,"Client",lambda **kwargs:original(**kwargs,transport=httpx.MockTransport(handler)))
    assert broker_data.request("trading212","instruments")[0]["ticker"]=="TEST_US_EQ"
    assert seen==[("GET","https://demo.trading212.com/api/v0/equity/metadata/instruments")]


def test_rights_checked_before_and_after_broker_capture(store,monkeypatch,settings):
    with pytest.raises(DomainError):broker_data.capture(store,WORKSPACE,"trading212","instruments")
    with store.transaction(WORKSPACE) as tx:configure(tx,"trading212")
    def response(*args):
        with store.transaction(WORKSPACE) as tx:
            source=tx.get("source",broker_data.IDS["trading212"]);source["permissions"]["display"]=False;tx.put("source",source)
        return []
    monkeypatch.setattr(broker_data,"request",response)
    with pytest.raises(DomainError):broker_data.capture(store,WORKSPACE,"trading212","instruments")
    with store.transaction(WORKSPACE) as tx:assert not tx.list("broker_data_capture")


def test_provider_error_does_not_echo_response_secrets(monkeypatch):
    for env in broker_data.ENV["angelone"]:monkeypatch.setenv(env,"SENSITIVE_TEST_VALUE")
    original=httpx.Client
    def handler(request):return httpx.Response(401,json=dict(message="SENSITIVE_TEST_VALUE"))
    monkeypatch.setattr(httpx,"Client",lambda **kwargs:original(**kwargs,transport=httpx.MockTransport(handler)))
    with pytest.raises(DomainError) as error:broker_data.request("angelone","candles",{})
    assert "SENSITIVE_TEST_VALUE" not in str(error.value)


def test_angel_v2_quote_url_payload_and_auth_stay_on_official_host(monkeypatch):
    for env in broker_data.ENV["angelone"]:monkeypatch.setenv(env,"TEST_SECRET")
    monkeypatch.setenv("AEGIS_ANGEL_API_BASE","https://apiconnect-v2.angelone.in")
    original=httpx.Client
    payload=dict(mode="FULL",exchangeTokens={"NSE":["123"]})
    def handler(request):
        assert str(request.url)=="https://apiconnect-v2.angelone.in/rest/secure/angelbroking/market/v1/quote/"
        assert request.method=="POST" and json.loads(request.content)==payload
        assert request.headers["Authorization"]=="Bearer TEST_SECRET"
        return httpx.Response(200,json=dict(status=True,data=dict(fetched=[],unfetched=[])))
    monkeypatch.setattr(httpx,"Client",lambda **kwargs:original(**kwargs,transport=httpx.MockTransport(handler)))
    assert broker_data.request("angelone","quotes",payload)["status"]
    monkeypatch.setenv("AEGIS_ANGEL_API_BASE","https://invalid.example")
    with pytest.raises(DomainError,match="official"):broker_data.request("angelone","quotes",payload)


def test_quote_tokens_bounded_and_snapshot_is_not_live_feed(client,monkeypatch):
    for payload in [dict(exchangeTokens={"NSE":[]}),dict(exchangeTokens={"NSE":["1"]*51}),dict(exchangeTokens={"NSE":["1","1"]}),dict(exchangeTokens={"FAKE":["1"]})]:
        assert client.post("/v1/broker-data/angelone/quotes",json=payload).status_code==422
    with client.app.state.store.transaction(WORKSPACE) as tx:configure(tx,"angelone")
    monkeypatch.setattr(broker_data,"request",lambda *args:dict(status=True,data=dict(fetched=[dict(symbolToken="123",ltp="100")],unfetched=[dict(symbolToken="456")])) )
    response=client.post("/v1/broker-data/angelone/quotes",json=dict(mode="FULL",exchangeTokens={"NSE":["123","456"]}))
    assert response.status_code==200
    data=response.json()["data"]
    assert data["items"]==1 and data["unfetched"]==1 and not data["live_feed_verified"]
