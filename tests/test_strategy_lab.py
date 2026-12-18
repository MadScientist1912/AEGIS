from copy import deepcopy

import pytest
from pydantic import ValidationError

from aegis import local_ai
from aegis.config import WORKSPACE
from aegis.store import DomainError
from aegis.strategy_lab import Design, Rule, OPTIONS_TEMPLATES, evaluate, evidence_packet, fixture_dataset, run_research, simulate, validate_bars


def design(evidence_id):
    return dict(research_summary="A falsifiable comparison of trend and reversion on training data only.",evidence_ids=[evidence_id],
        candidates=[dict(name="Trend",family="trend",fast=5,slow=20,threshold_bps=20,thesis="Persistent price trends may continue across adjacent bars.",falsification="Reject when costs overwhelm returns or held-out performance fails."),
                    dict(name="Reversion",family="mean_reversion",fast=3,slow=10,threshold_bps=50,thesis="Large deviations may revert toward the trailing average.",falsification="Reject when persistent trends cause continued drawdown.")],
        options_structure="no_options_proposal",options_thesis="No chain or expiry data is present to justify priced option contracts.")


def fixture(store):
    with store.transaction(WORKSPACE) as tx: return fixture_dataset(tx)


def test_no_same_bar_fill_and_costs_are_recorded(store):
    dataset = fixture(store)
    bars = dataset["bars"]
    rule = Rule(**design(dataset["id"])["candidates"][0])
    result = simulate(bars,rule,252,336,"10")
    assert result["fills"]
    for fill in result["fills"]:
        i = next(i for i,b in enumerate(bars) if b["open_at"] == fill["at"])
        assert bars[i-1]["available_at"] < fill["at"]
        assert fill["price"] == bars[i]["open"]
        assert float(fill["cost"]) > 0


def test_training_packet_and_selection_do_not_read_holdout(store):
    dataset = fixture(store)
    changed = deepcopy(dataset)
    # Replace the held-out tape with a different valid tape; training and selection must remain identical.
    for bar in changed["bars"][336:]:
        bar.update(open="300",high="301",low="299",close="300")
    proposal = Design(**design(dataset["id"]))
    original = evaluate(dataset,proposal,"10")
    revised = evaluate(changed,proposal,"10")
    assert original["selected_rule"] == revised["selected_rule"]
    assert original["candidates"] == revised["candidates"]
    assert evidence_packet(dataset,252) == evidence_packet(changed,252)
    assert original["windows"]["validation_end"] < original["windows"]["holdout_start"]


def test_bad_timing_and_prices_are_rejected(store):
    bars = fixture(store)["bars"]
    late = deepcopy(bars)
    late[0]["available_at"] = late[2]["open_at"]
    with pytest.raises(DomainError,match="chronological"): validate_bars(late)
    broken = deepcopy(bars)
    broken[0]["high"] = "1"
    with pytest.raises(DomainError,match="OHLC"): validate_bars(broken)
    duplicate = deepcopy(bars)
    duplicate[1] = duplicate[0]
    with pytest.raises(DomainError,match="chronological"): validate_bars(duplicate)


def test_model_is_constrained_and_cannot_claim_unknown_evidence(store):
    dataset = fixture(store)
    malicious = design(dataset["id"])
    malicious["candidates"][0]["python_code"] = "import os"
    with pytest.raises(ValidationError): Design(**malicious)
    malicious = design(dataset["id"])
    malicious["evidence_ids"] = ["invented-source"]
    with pytest.raises(DomainError,match="training evidence"):
        run_research(dataset,dict(objective="Test algorithm",one_way_cost_bps="10"),lambda *args:(malicious,{}))


def test_rejected_candidates_do_not_produce_trade_recommendation(store):
    dataset = fixture(store)
    flat = deepcopy(dataset)
    for bar in flat["bars"]: bar.update(open="100",high="101",low="99",close="100")
    output = evaluate(flat,Design(**design(flat["id"])),"10")
    assert output["selected_rule"] is None
    assert output["holdout"] is None
    assert output["signal"]["action"] == "ABSTAIN"
    assert output["options"]["action"] == "ABSTAIN"
    assert output["promotion"] == "not_approved"


def test_incorrect_model_options_prose_cannot_change_contract_template(store):
    dataset = fixture(store)
    proposed = design(dataset["id"])
    proposed.update(options_structure="bull_call_debit_spread",options_thesis="Incorrect model prose: buy the higher call and sell the lower call.")
    output = evaluate(dataset,Design(**proposed),"10")
    assert output["options"]["canonical_construction"] == OPTIONS_TEMPLATES["bull_call_debit_spread"]
    assert "Buy the lower-strike call" in output["options"]["canonical_construction"]
    assert output["options"]["model_rationale_review"].startswith("unreviewed")
    assert output["options"]["action"] == "ABSTAIN"


def test_research_job_saved_idempotent_and_rights_revocation_applies(client, monkeypatch):
    monkeypatch.setattr(local_ai,"propose_strategy",lambda objective,packet:(design(packet["id"]),dict(digest="test-model",name="test-local")))
    headers = {"Idempotency-Key":"single-strategy"}
    path = "/v1/strategy/research"
    first = client.post(path,json={},headers=headers)
    assert first.status_code == 202
    repeated = client.post(path,json={},headers=headers)
    assert first.json()["data"]["id"] == repeated.json()["data"]["id"]
    job = client.get("/v1/jobs/"+first.json()["data"]["id"]).json()["data"]
    assert job["state"] == "succeeded"
    result = client.get(path+"/"+job["result_id"]).json()["data"]
    assert result["data_mode"] == "synthetic"
    assert result["evaluation"]["signal"]["live_action"] == "ABSTAIN"
    assert result["model"]["digest"] == "test-model"
    app = client.app
    with app.state.store.transaction(WORKSPACE) as tx:
        source = tx.get("source",result["source_id"])
        source["permissions"]["display"] = False
        tx.put("source",source)
    assert client.get(path+"/"+result["id"]).status_code == 403
    assert client.get(path).json()["data"] == []


def test_import_cannot_use_fixture_source_or_unentitled_source(client, store):
    data = fixture(store)
    body = {k:data[k] for k in ["source_id","symbol","asset_class","bars"]}
    rejected = client.post("/v1/strategy/datasets",json=body,headers={"Idempotency-Key":"fixture-import"})
    assert rejected.status_code == 422, rejected.json()
    body["source_id"] = "470522bb-d154-5b37-91be-ca73a74f744b"
    assert client.post("/v1/strategy/datasets",json=body,headers={"Idempotency-Key":"unentitled"}).status_code == 403


def test_entitled_import_runs_and_is_labelled_reconstruction(client, store, monkeypatch):
    data = fixture(store)
    source_id = "470522bb-d154-5b37-91be-ca73a74f744b"
    configured = client.post("/v1/sources/"+source_id+"/configure",headers={"Idempotency-Key":"test-source"},json=dict(
        expected_version=1,permissions=dict(storage=True,analysis=True,display=True,model_processing=True),
        rights_attestation="Test-only synthetic input with explicitly granted research uses",dataset_scope="Synthetic bars for import acceptance"))
    assert configured.status_code == 200
    body = dict(source_id=source_id,symbol="TEST:CRYPTO",asset_class="crypto",quantity_step="0.000001",bars=data["bars"])
    imported = client.post("/v1/strategy/datasets",json=body,headers={"Idempotency-Key":"imported-bars"})
    assert imported.status_code == 200
    dataset_id = imported.json()["data"]["id"]
    assert imported.json()["data"]["data_mode"] == "imported_historical_reconstruction"
    monkeypatch.setattr(local_ai,"propose_strategy",lambda objective,packet:(design(packet["id"]),dict(digest="test-model",name="test-local")))
    job = client.post("/v1/strategy/research",json={"dataset_id":dataset_id},headers={"Idempotency-Key":"imported-research"}).json()["data"]
    saved = client.get("/v1/jobs/"+job["id"]).json()["data"]
    assert saved["state"] == "succeeded"
    report = client.get("/v1/strategy/research/"+saved["result_id"]).json()["data"]
    assert report["data_mode"] == "imported_historical_reconstruction"
    assert report["design"]["evidence_ids"] == [dataset_id]
    assert report["training_packet"]["end"] < report["evaluation"]["windows"]["validation_start"]
