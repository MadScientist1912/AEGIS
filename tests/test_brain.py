from copy import deepcopy
import json

import pytest

from aegis import brain, local_ai
from aegis.config import WORKSPACE
from aegis.memory import query_records
from aegis.store import DomainError


def payload(amount="100.25"):
    return json.dumps(dict(data=[dict(record_date="2026-01-02",tot_pub_debt_out_amt=amount),
                                 dict(record_date="2026-01-01",tot_pub_debt_out_amt="99.25")]))


def test_public_capture_deduplicates_and_preserves_revision_and_time(store,settings):
    first=brain.ingest_treasury(store,WORKSPACE,settings.storage,lambda:payload())
    assert first["new_versions"]==2
    repeated=brain.ingest_treasury(store,WORKSPACE,settings.storage,lambda:payload())
    assert repeated["new_versions"]==0
    revised=brain.ingest_treasury(store,WORKSPACE,settings.storage,lambda:payload("101.25"))
    assert revised["new_versions"]==1
    with store.transaction(WORKSPACE) as tx:
        rows=[r for r in tx.list("record") if r["source_id"]==brain.TREASURY and r["record_type"]=="financial_fact"]
        versions=[r for r in rows if r["period_end"]=="2026-01-02"]
        assert len(versions)==2
        assert versions[1]["revision_of"]==versions[0]["record_id"]
        assert versions[0]["value"]=="100.25"
        assert versions[1]["value"]=="101.25"
        assert versions[0]["availability_precision"]=="upper_bound"
        # Observation date is not fabricated into a historical release timestamp.
        historical=query_records(tx,"market_as_of","2026-01-03T00:00:00Z")
        assert not any(r["source_id"]==brain.TREASURY for r in historical)
        record=versions[1]
        document=tx.get("record",record["evidence_ids"][0])
        assert document["source_url"]==brain.ENDPOINT
        assert document["evidence_class"]=="observed"
        assert document["content_text"]==payload("101.25")


def test_revoked_source_does_not_fetch_or_publish(store,settings):
    with store.transaction(WORKSPACE) as tx:
        brain.initialize(tx)
        source=tx.get("source",brain.TREASURY)
        source["permissions"]["storage"]=False
        tx.put("source",source)
    called=[]
    with pytest.raises(DomainError,match="permissions"):
        brain.ingest_treasury(store,WORKSPACE,settings.storage,lambda:called.append(1))
    assert called==[]


def test_malformed_or_conflicting_source_payload_is_not_published(store,settings):
    conflicting=json.loads(payload())
    conflicting["data"].append(dict(record_date="2026-01-02",tot_pub_debt_out_amt="999"))
    with pytest.raises(DomainError): brain.ingest_treasury(store,WORKSPACE,settings.storage,lambda:json.dumps(conflicting))
    with store.transaction(WORKSPACE) as tx:
        assert not [r for r in tx.list("record") if r["source_id"]==brain.TREASURY]


def test_brain_api_authenticated_persistent_and_rights_checked(client,monkeypatch):
    monkeypatch.setattr(brain,"fetch_treasury",payload)
    assert client.get("/v1/brain",headers={"Authorization":""}).status_code==401
    first=client.post("/v1/brain/refresh",headers={"Idempotency-Key":"source-refresh"})
    second=client.post("/v1/brain/refresh",headers={"Idempotency-Key":"source-refresh"})
    assert first.json()["data"]["id"]==second.json()["data"]["id"]
    state=client.get("/v1/brain").json()["data"]
    assert state["source"]["status"]=="ready"
    assert state["observed_versions"]==3
    assert not state["polling"]["runtime_enabled"]
    def interpret(question,facts):
        return dict(interpretations=[dict(text="These observations record debt balances, not a causal market forecast.",evidence_ids=[facts[0]["id"]])],
                    unknowns=["Original release timestamps are unknown"],next_research=["Compare release vintages"]),dict(digest="local-model")
    monkeypatch.setattr(local_ai,"brain_interpret",interpret)
    response=client.post("/v1/brain/research",json=dict(question="What do these debt observations establish?"),headers={"Idempotency-Key":"brain-question"})
    job=client.get("/v1/jobs/"+response.json()["data"]["id"]).json()["data"]
    assert job["state"]=="succeeded"
    report=client.get("/v1/brain/research/"+job["result_id"]).json()["data"]
    assert report["review_status"]=="unreviewed_interpretation"
    with client.app.state.store.transaction(WORKSPACE) as tx:
        source=tx.get("source",brain.TREASURY)
        source["permissions"]["display"]=False
        tx.put("source",source)
    assert client.get("/v1/brain/research/"+report["id"]).status_code==403
    assert client.get("/v1/brain").json()["data"]["briefs"]==[]


def test_citation_escape_is_rejected(store,settings,monkeypatch):
    brain.ingest_treasury(store,WORKSPACE,settings.storage,payload)
    monkeypatch.setattr(local_ai,"brain_interpret",lambda *args:(dict(interpretations=[dict(text="Unsupported",evidence_ids=["invented"])]),{}))
    with pytest.raises(DomainError,match="outside the frozen snapshot"):
        brain.run_brief(store,WORKSPACE,"Explain the observed debt series")


def test_polling_policy_prevents_scheduled_work(client,settings,monkeypatch):
    monkeypatch.setattr(brain,"fetch_treasury",lambda:pytest.fail("Disabled scheduler must not fetch"))
    response=client.post("/v1/brain/policy",json={"enabled":False},headers={"Idempotency-Key":"pause-public-feed"})
    assert response.status_code==200
    brain.schedule_once(settings)
    assert client.get("/v1/brain").json()["data"]["polling"]["enabled"] is False


def test_latest_is_not_invented_as_maximum_and_mixed_moves_are_preserved():
    facts=[dict(id="first",source_id="source",metric="balance",unit="USD",period_end="2026-01-01",value="100.01"),
           dict(id="peak",source_id="source",metric="balance",unit="USD",period_end="2026-01-02",value="110.02"),
           dict(id="latest",source_id="source",metric="balance",unit="USD",period_end="2026-01-03",value="105.03")]
    result=brain.verified_observations(facts)[0]
    assert result["latest_value"]=="105.03"
    assert result["maximum_value"]=="110.02"
    assert result["maximum_date"]=="2026-01-02"
    assert result["net_change"]=="5.02"
    assert result["direction"]=="mixed_increases_and_decreases"
    original=dict(facts=facts,interpretation={"text":"Incorrect model: latest is the highest"})
    view=brain.brief_view(original)
    assert view["verified_observations"][0]["maximum_value"]=="110.02"
    assert original["interpretation"]==view["interpretation"]
    assert "Unreviewed" in view["interpretation_gate"]


def test_comparisons_do_not_mix_different_entities():
    facts=[dict(id="a",source_id="same-provider",entity_id="company-a",metric="revenue",unit="USD",period_end="2025-01-01",value="100"),
           dict(id="b",source_id="same-provider",entity_id="company-b",metric="revenue",unit="USD",period_end="2026-01-01",value="1000")]
    result=brain.verified_observations(facts)
    assert len(result)==2
    assert all(r["observation_count"]==1 and r["net_change"]=="0" for r in result)
