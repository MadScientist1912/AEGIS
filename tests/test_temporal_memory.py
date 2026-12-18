import copy
import json
from uuid import uuid4

import pytest

from aegis.config import ROOT, WORKSPACE
from aegis.memory import commit_import, preview_import, query_records, search, validate_record
from aegis.store import DomainError

CASES = json.loads((ROOT / "examples/temporal_expectations.json").read_text())


@pytest.mark.parametrize("case", CASES, ids=lambda c:c["case_id"])
def test_bundled_temporal_contract(store, case):
    with store.transaction(WORKSPACE) as tx:
        rows = query_records(tx, case["temporal"]["mode"], case["temporal"]["as_of"], case["logical_key"])
        assert (rows[0]["value"] if rows else None) == case["expected_value"]
        assert (rows[0]["record_id"] if rows else None) == case["expected_record_id"]


def test_revision_is_immutable_and_scoped(store):
    with store.transaction(WORKSPACE) as tx:
        original = next(r for r in tx.list("record") if r["record_type"] == "financial_fact" and not r["revision_of"])
        changed = dict(original, value="900")
        with pytest.raises(DomainError, match="overwritten"):
            tx.put("record", changed, immutable=True)
        wire = {k:v for k,v in original.items() if k != "id"}
        wire.update(record_id=str(uuid4()), revision_of=original["record_id"], source_id=str(uuid4()))
        with pytest.raises(DomainError):
            validate_record(tx, wire)


def test_quarantine_does_not_silently_discard(store):
    with store.transaction(WORKSPACE) as tx:
        preview = preview_import(tx, [{"record_type":"document", "title":"malformed"}])
        assert len(preview["quarantine"]) == 1
        with pytest.raises(DomainError, match="quarantine"):
            commit_import(tx, preview["id"], preview["preview_hash"])
        result = commit_import(tx, preview["id"], preview["preview_hash"], True)
        assert result["published"] == 0


def test_current_rights_apply_to_historical_retrieval(store):
    with store.transaction(WORKSPACE) as tx:
        source = next(s for s in tx.list("source") if s["slug"] == "synthetic")
        source["permissions"]["display"] = False
        tx.put("source", source)
        assert query_records(tx, "market_as_of", "2026-02-04T12:00:00Z") == []
        assert search(tx, "Aster revenue", {"mode":"current"})["records"] == []


def test_missing_historical_time_is_rejected(store):
    with store.transaction(WORKSPACE) as tx:
        with pytest.raises(DomainError, match="as-of"):
            query_records(tx, "market_as_of")


def test_no_cross_workspace_evidence(store):
    with store.transaction(str(uuid4())) as tx:
        assert query_records(tx) == []
