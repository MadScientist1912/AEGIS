"""Local company-memory replay. The fixture tenant has separate storage and access rules."""
from datetime import timedelta
from uuid import NAMESPACE_URL, uuid4, uuid5

from sqlalchemy import insert, select

from . import company_fixture as fixture
from .policy import D, instant
from .store import DomainError, company_positions, digest, now

TENANT = str(uuid5(NAMESPACE_URL, "aegis/company-memory/fixture-v1"))
MAX_MARK_AGE_SECONDS = 300


def initialise(tx):
    if tx.get("control", "archive", False):
        return
    records = fixture.archive()
    for source, (title, kind, readers, trainers) in fixture.SOURCES.items():
        boundary = max(i for i, r in enumerate(records, 1) if r["source"] == source)
        model = readers if kind in ("policy", "portfolio", "mark") else []
        tx.put("collection", dict(id=source, title=title, kind=kind, read=readers, export=readers, model=model,
                                  train=trainers, removed=False, revision=1, versions=[], boundary=boundary))
    for seq, record in enumerate(records, 1):
        tx.put("journal", dict(id=str(seq), op="upsert", record=record), immutable=True)
    tx.put("control", dict(id="archive", installation_id=str(uuid4()), cursor=0, watermark=len(records), head=len(records),
                           archive_hash=digest(records), last_sync=None, excluded=0, access_epoch=1))


def coverage(tx):
    state = tx.get("control", "archive")
    sources = tx.list("collection")
    indexed = sum(len(s["versions"]) for s in sources if s["kind"] != "portfolio" and not s["removed"])
    structured = sum(len(s["versions"]) for s in sources if s["kind"] == "portfolio" and not s["removed"])
    return dict(**state, indexed=indexed, query_only=structured, pending=state["head"] - state["cursor"],
                phase="backfill" if state["cursor"] < state["watermark"] else
                      "catch_up" if state["cursor"] < state["head"] else "caught_up",
                collections=[{k: s[k] for k in ("id", "title", "kind", "read", "train", "removed")}
                             for s in sources])


def index_record(tx, record):
    source = tx.get("collection", record["source"])
    if source["removed"]:
        return False
    if record["id"] in source["versions"]:
        previous = tx.get("version", record["id"])
        if previous["sha256"] != digest(record):
            raise DomainError("SOURCE_CONFLICT", "The source reused a revision ID with different content", 409)
        return True
    at = now()
    payload = dict(record["body"])
    if record["kind"] == "portfolio":
        rows = payload.pop("rows")
        tx.c.execute(insert(company_positions), [
            dict(workspace=tx.workspace, book_revision=record["id"], position_id=key,
                 instrument=instrument, quantity=quantity) for key, instrument, quantity in rows])
    tx.put("version", dict(record, body=payload, sha256=digest(record), received_at=at,
                           indexed_at=at, source_timezone="UTC"), immutable=True)
    source["versions"].append(record["id"])
    tx.put("collection", source)
    return True


def sync_page(tx, expected_cursor, limit):
    state = tx.get("control", "archive")
    if state.get("reconciliation_required"):
        raise DomainError("ACL_RECONCILIATION", "Restore against this installation's current source journal first.", 409)
    if state["cursor"] != expected_cursor:
        raise DomainError("STALE_CURSOR", "The archive advanced. Refresh its checkpoint before continuing.", 409)
    end = min(state["cursor"] + limit, state["head"])
    for seq in range(state["cursor"] + 1, end + 1):
        event = tx.get("journal", str(seq), False)
        if event is None:
            raise DomainError("JOURNAL_GAP", "A journal page is missing. Reconcile the source before advancing.", 409)
        if event["op"] == "upsert" and not index_record(tx, event["record"]):
            state["excluded"] += 1
    if end > state["cursor"]:
        state.update(cursor=end, last_sync=now())
        tx.put("control", state)
        tx.audit("CompanyArchiveCheckpoint", dict(cursor=end, watermark=state["watermark"]))
    return {"cursor": end}


def change_fixture(tx, action):
    state = tx.get("control", "archive")
    if state.get("reconciliation_required"):
        raise DomainError("ACL_RECONCILIATION", "Restore against this installation's current source journal first.", 409)
    seq = state["head"] + 1
    if action == "amend":
        if tx.get("control", "amendment", False):
            return {"changed": False}
        if tx.get("collection", "rates-policy")["removed"]:
            raise DomainError("SOURCE_REMOVED", "This sample policy has been removed", 409)
        event = dict(id=str(seq), op="upsert", record=fixture.amendment())
        source = tx.get("collection", "rates-policy")
        source["boundary"] = seq
        tx.put("collection", source)
        tx.put("control", dict(id="amendment", sequence=seq), immutable=True)
    else:
        training = action in ("withdraw_training", "grant_training")
        source = tx.get("collection", "outcomes" if training else "rates-policy")
        if source["removed"]:
            return {"changed": False}
        if action == "remove_policy":
            source.update(removed=True, read=[], export=[], train=[])
        else:
            purpose = "train" if training else "read"
            grants = ["rates"] if action in ("grant_training", "grant_policy") else []
            if source[purpose] == grants:
                return {"changed": False}
            source[purpose] = grants
            if purpose == "read":
                source["export"] = grants
        source["revision"] += 1
        tx.put("collection", source)
        state["access_epoch"] += 1
        event = dict(id=str(seq), op="access", source=source["id"], revision=source["revision"])
    tx.put("journal", event, immutable=True)
    state["head"] = seq
    tx.put("control", state)
    tx.audit("CompanyFixtureChanged", dict(action=action, sequence=seq))
    return {"changed": True, "sequence": seq}


def permitted(source, desk, purpose="read"):
    return (source.get("acl_current", True) and not source["removed"] and
            desk in source["read"] and desk in source.get(purpose, []))


def eligible(tx, source, desk, cutoff, mode, purpose="read"):
    if not permitted(source, desk, purpose):
        return []
    result = []
    for key in source["versions"]:
        version = tx.get("version", key)
        if instant(version["effective_at"]) > cutoff or instant(version["available_at"]) > cutoff:
            continue
        if mode == "system_as_of" and instant(version["indexed_at"]) > cutoff:
            continue
        result.append(version)
    return result


def latest(versions):
    return max(versions, key=lambda v: (instant(v["effective_at"]), instant(v["available_at"]), v["revision"]),
               default=None)


def cite(version):
    return {k: version[k] for k in ("id", "source", "revision", "anchor", "effective_at", "available_at",
                                      "indexed_at", "sha256")}


def positions(tx, version):
    cols = company_positions.c
    statement = select(cols.position_id, cols.instrument, cols.quantity).where(
        cols.workspace == tx.workspace, cols.book_revision == version["id"]).order_by(cols.position_id)
    return [dict(row) for row in tx.c.execute(statement).mappings()]


def evidence(tx, desk, key, cutoff, mode):
    for source in tx.list("collection"):
        if not permitted(source, desk) or key not in source["versions"]:
            continue
        for row in eligible(tx, source, desk, cutoff, mode):
            if row["id"] == key:
                body = positions(tx, row) if row["kind"] == "portfolio" else row["body"]
                return dict(**cite(row), content=body, source_timezone="UTC", received_at=row["received_at"])
    raise unavailable()


def unavailable():
    return DomainError("UNAVAILABLE", "This item is unavailable for this desk and cutoff.", 404)


def search(tx, desk, query, cutoff, mode):
    terms = query.casefold().split()
    matches = []
    for source in tx.list("collection"):
        if source["kind"] != "policy":
            continue
        for row in eligible(tx, source, desk, cutoff, mode):
            body = row["body"]
            text = (body["title"] + " " + body["text"] + " " + row["anchor"]).casefold()
            if all(term in text for term in terms):
                matches.append(dict(**cite(row), title=body["title"], excerpt=body["text"]))
    return sorted(matches, key=lambda row: (row["effective_at"], row["revision"]), reverse=True)


def desk_review(tx, desk, cutoff, mode):
    policy = tx.get("collection", desk + "-policy")
    book = tx.get("collection", desk + "-book")
    tape = tx.get("collection", "marks")
    previous = latest(eligible(tx, policy, desk, cutoff - timedelta(days=1), mode))
    current = latest(eligible(tx, policy, desk, cutoff, mode))
    portfolio = latest(eligible(tx, book, desk, cutoff, mode))
    dependencies = {}

    def reference(row):
        dependencies[row["id"]] = cite(row)
        return row["id"]

    def limit(row):
        return dict(usd=row["body"]["limit_usd"], evidence_id=reference(row)) if row else None

    result = dict(desk=desk, cutoff=cutoff.isoformat(), mode=mode, previous_limit=limit(previous),
                  current_limit=limit(current), positions=[], citations=[], status="insufficient_evidence",
                  book_at=None, max_mark_age_seconds=MAX_MARK_AGE_SECONDS, currency="USD", synthetic=True)
    cursor = tx.get("control", "archive")["cursor"]
    if any(permitted(s, desk) and cursor < s["boundary"] for s in (policy, book, tape)):
        result["status"] = "sync_pending"
    elif current and portfolio and permitted(tape, desk):
        reference(portfolio)
        result.update(book_at=portfolio["effective_at"], status="ready")
        marks = eligible(tx, tape, desk, cutoff, mode)
        for holding in positions(tx, portfolio):
            row = latest([m for m in marks if m["native_id"] == holding["instrument"]])
            position = dict(**holding, status="missing_mark", mark_at=None, price_usd=None, value_usd=None,
                            excess_usd=None, evidence_id=None)
            if row:
                position.update(mark_at=row["effective_at"], evidence_id=reference(row))
                if (cutoff - instant(row["effective_at"])).total_seconds() > MAX_MARK_AGE_SECONDS:
                    position["status"] = "stale_mark"
                else:
                    price = D(row["body"]["price_usd"])
                    value = abs(D(holding["quantity"]) * price)
                    excess = max(D(0), value - D(current["body"]["limit_usd"]))
                    position.update(status="over_limit" if excess else "within_limit", price_usd=str(price),
                                    value_usd=str(value), excess_usd=str(excess))
            result["positions"].append(position)
    result["citations"] = list(dependencies.values())
    return result


def save_review(tx, desk, cutoff, mode):
    report = desk_review(tx, desk, cutoff, mode)
    if report["status"] != "ready":
        raise DomainError("INCOMPLETE_REVIEW", "A current policy, portfolio and permitted mark source are required.", 409)
    key = digest(report)
    tx.put("report", dict(id=key, desk=desk, report=report), immutable=True)
    return {"id": key}


def read_report(tx, desk, key, purpose="read"):
    saved = tx.get("report", key, False)
    if not saved or saved["desk"] != desk:
        raise unavailable()
    report = saved["report"]
    sources = {"marks", desk + "-book", desk + "-policy"} | {c["source"] for c in report["citations"]}
    if not all(permitted(tx.get("collection", source), desk, purpose) for source in sources):
        raise unavailable()
    return report
