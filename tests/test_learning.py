from copy import deepcopy
from datetime import date,timedelta
import json
import math
from uuid import uuid4

import pytest

from aegis import brain
from aegis.config import WORKSPACE
from aegis.learning import fit_macro,learn_macro,mature_forecasts
from aegis.store import DomainError


def history():
    return [dict(record_id=str(uuid4()),period_end=(date(2025,1,1)+timedelta(days=i)).isoformat(),
        value=str(1000000+i*1000+int(500*math.sin(i/6)))) for i in range(180)]


def test_challenger_selection_and_scaling_ignore_holdout():
    rows=history()
    first=fit_macro(rows)
    modified=deepcopy(rows)
    for row in modified[160:]:row["value"]=str(int(row["value"])+50000)
    changed=fit_macro(modified)
    assert first["selected_alpha"]==changed["selected_alpha"]
    assert first["coefficient"]==changed["coefficient"]
    assert first["means"]==changed["means"]
    assert first["candidates"]==changed["candidates"]
    assert first["windows"]["training_last_label"]<first["windows"]["validation_first_label"]
    assert first["windows"]["validation_last_label"]<first["windows"]["holdout_first_label"]
    assert first["promotion"]=="not_approved"
    assert not first["foundation_weights_changed"]


def test_same_snapshot_reuses_frozen_model_and_rights_apply(store,settings):
    rows=history()
    payload=json.dumps(dict(data=[dict(record_date=r["period_end"],tot_pub_debt_out_amt=r["value"]) for r in rows]))
    brain.ingest_treasury(store,WORKSPACE,settings.storage,lambda:payload)
    first=learn_macro(store,WORKSPACE)
    repeat=learn_macro(store,WORKSPACE)
    assert first["id"]==repeat["id"]
    with store.transaction(WORKSPACE) as tx:
        assert len(tx.list("learning_evaluation"))==1
        source=tx.get("source",brain.TREASURY)
        source["permissions"]["model_processing"]=False
        tx.put("source",source)
    with pytest.raises(DomainError):learn_macro(store,WORKSPACE)


def test_forward_outcome_is_judged_only_after_receipt_and_only_once(store):
    evaluation=fit_macro(history())
    evaluation["forecast"].update(as_of="2026-01-01T12:00:00Z",last_observation="2025-06-29",last_value_usd="100",predicted_next_balance_usd="102")
    future=dict(record_id=str(uuid4()),period_end="2025-06-30",received_at="2026-01-02T12:00:00Z",value="103")
    with store.transaction(WORKSPACE) as tx:
        brain.initialize(tx)
        tx.put("learning_evaluation",evaluation,immutable=True)
        before=deepcopy(future);before["received_at"]="2026-01-01T11:59:59Z"
        mature_forecasts(tx,[before])
        assert tx.list("experience")==[]
        mature_forecasts(tx,[future])
        mature_forecasts(tx,[future])
        experiences=tx.list("experience")
        assert len(experiences)==1
        assert experiences[0]["absolute_error_usd"]=="1"
        assert experiences[0]["persistence_error_usd"]=="3"
