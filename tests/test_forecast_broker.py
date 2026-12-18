from datetime import timedelta
import json

import httpx
import pytest

from aegis.brokers import AlpacaPaperBroker
from aegis.config import WORKSPACE
from aegis.fixtures import synthetic_training_rows
from aegis.policy import D, instant
from aegis.research import FEATURES, forecast_candidate, train_trial
from aegis.store import DomainError, now


def test_fitted_candidate_forecast_uses_frozen_parameters(store):
    trial=train_trial(synthetic_training_rows(),data_mode="synthetic")
    features={key:synthetic_training_rows()[-1][key] for key in FEATURES}
    cutoff=(instant(now())+timedelta(seconds=1)).isoformat()
    with store.transaction(WORKSPACE) as tx:
        tx.put("experiment",trial,immutable=True)
        result=forecast_candidate(tx,trial["id"],features,cutoff,cutoff,"ASTR")
        assert D(result["forecast_bps"]).is_finite()
        assert result["execution_eligibility"]=="fixture_only"
        assert result["model_version"]==trial["model_version"]
        with pytest.raises(DomainError,match="earlier"):
            forecast_candidate(tx,trial["id"],features,"2020-01-01T00:00:00Z","2020-01-01T00:00:00Z","ASTR")


def test_real_paper_adapter_contract_with_mock_transport():
    requests=[]
    def handle(request):
        requests.append(request)
        assert request.url.host=="paper-api.alpaca.markets"
        assert request.headers["APCA-API-KEY-ID"]=="fixture-key"
        if request.method=="POST":
            body=json.loads(request.content)
            assert body["client_order_id"]=="stable-child-id"
            assert body["type"]=="limit" and body["time_in_force"]=="day"
            return httpx.Response(200,json={"id":"paper-order","status":"accepted"})
        return httpx.Response(200,json={"id":"paper-order","status":"accepted"})
    broker=AlpacaPaperBroker(key="fixture-key",secret="fixture-secret",transport=httpx.MockTransport(handle))
    result=broker.submit(dict(mode="broker_paper",input_mode="live",execution_mandate_id="test-only",
        entitlement_id="test-only",symbol="AAPL",quantity="1",side="buy",limit_price="100",client_order_id="stable-child-id"))
    assert result["broker_order_id"]=="paper-order"
    assert broker.lookup("stable-child-id")["broker_order_id"]=="paper-order"
    assert len(requests)==2


def test_broker_transport_timeout_is_unknown_not_a_resubmit():
    def failure(request):
        raise httpx.ReadTimeout("test",request=request)
    broker=AlpacaPaperBroker(key="fixture",secret="fixture",transport=httpx.MockTransport(failure))
    with pytest.raises(TimeoutError,match="reconcile"):
        broker.lookup("original-client-id")
