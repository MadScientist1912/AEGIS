"""Append-only evidence, conservative temporal selection, and exact citations."""
from hashlib import sha256
import json
import re
from uuid import UUID, uuid4

from jsonschema import Draft202012Validator, FormatChecker

from .config import ROOT
from .policy import D, instant
from .store import DomainError, digest, now

SCHEMA = json.loads((ROOT / "contracts/domain.schema.json").read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())


def source_allowed(tx, source_id, use="analysis"):
    source = tx.get("source", source_id, False)
    if not source or not source.get("permissions", {}).get(use, False):
        return False
    expiry = source.get("expires_at")
    return not expiry or instant(expiry) > instant(now())


def validate_record(tx, record, predecessors=None):
    if record.get("record_type") not in {"document", "observation", "financial_fact", "assertion"}:
        raise DomainError("INVALID_RECORD_TYPE", "Only canonical evidence records may be imported")
    errors = list(VALIDATOR.iter_errors(record))
    if errors:
        raise DomainError("SCHEMA_INVALID", errors[0].message[:350])
    if record["workspace_id"] != tx.workspace:
        raise DomainError("WORKSPACE_MISMATCH", "Imported records must belong to this workspace", 403)
    if not source_allowed(tx, record["source_id"], "storage"):
        raise DomainError("SOURCE_RIGHTS", "Source storage permission is missing", 403)
    if instant(record["stored_at"]) < instant(record["received_at"]):
        raise DomainError("INVALID_TIME_ORDER", "Storage cannot precede receipt")
    if record.get("availability_precision") == "unknown" and record.get("source_available_at"):
        raise DomainError("INVALID_AVAILABILITY", "Unknown source availability must remain null")
    prior_id = record.get("revision_of")
    if prior_id:
        prior = (predecessors or {}).get(prior_id) or tx.get("record", prior_id, False)
        if not prior:
            raise DomainError("MISSING_PREDECESSOR", "A revision must reference an existing version")
        for field in ("workspace_id", "source_id", "logical_key", "record_type", "unit", "metric"):
            if prior.get(field) != record.get(field):
                raise DomainError("REVISION_SCOPE", "Revision source, logical key and units must match")
        if instant(record["stored_at"]) < instant(prior["stored_at"]):
            raise DomainError("REVISION_TIME", "A revision cannot precede its predecessor")
        if prior_id == record["record_id"]:
            raise DomainError("REVISION_CYCLE", "Self revisions are invalid")
        siblings = list((predecessors or {}).values()) + tx.list("record")
        if any(r.get("revision_of") == prior_id and r.get("record_id") != record["record_id"] for r in siblings):
            raise DomainError("REVISION_BRANCH", "Conflicting branches require an explicit resolution")


def preview_import(tx, records):
    if not 0 < len(records) <= 1000:
        raise DomainError("IMPORT_SIZE", "Import between one and 1,000 records")
    valid, quarantine, predecessors = [], [], {}
    for index, record in enumerate(records):
        try:
            validate_record(tx, record, predecessors)
            valid.append(record)
            predecessors[record["record_id"]] = record
        except DomainError as e:
            quarantine.append(dict(row=index, record_id=record.get("record_id"), reason=e.code, detail=e.detail))
    job = tx.put("import", dict(id=str(uuid4()), records=valid, quarantine=quarantine,
        count=len(records), preview_hash=digest(records), state="previewed", created_at=now()))
    tx.audit("ImportPreviewed", dict(import_id=job["id"], valid=len(valid), quarantined=len(quarantine)))
    return {k: v for k, v in job.items() if k != "records"}


def commit_import(tx, id, preview_hash, accept_quarantine=False):
    job = tx.get("import", id)
    if preview_hash != job["preview_hash"]:
        raise DomainError("PREVIEW_CHANGED", "Commit must reference the validated preview hash", 409)
    if job["quarantine"] and not accept_quarantine:
        raise DomainError("QUARANTINED_ROWS", "Review invalid rows and explicitly acknowledge quarantine", 409)
    if job["state"] == "committed":
        return dict(import_id=id, published=len(job["records"]), state="committed")
    for record in job["records"]:
        validate_record(tx, record, {r["record_id"]: r for r in job["records"]})
        stored = dict(record, id=record["record_id"])
        if record.get("record_type") == "document":
            # The bundled fixture path is an explicit allowlist, never an arbitrary local file.
            allowed = {"examples/aster_original.txt", "examples/aster_revised.txt"}
            if record.get("content_path") in allowed:
                raw = (ROOT / record["content_path"]).read_bytes()
                if sha256(raw).hexdigest() != record["content_hash"]:
                    raise DomainError("CONTENT_HASH", "Stored source bytes do not match their digest")
                stored["content_text"] = raw.decode("utf-8")
        tx.put("record", stored, immutable=True)
        if record.get("revision_of"):
            tx.audit("EvidenceRevised", dict(record_id=record["record_id"], revision_of=record["revision_of"]))
            for investigation in tx.list("investigation"):
                if record["revision_of"] in investigation.get("dependency_ids", []):
                    investigation["revision_notice"] = "New evidence is available. This saved version remains frozen."
                    tx.put("investigation", investigation)
    job["state"] = "committed"
    tx.put("import", job)
    tx.audit("RecordsPublished", dict(import_id=id, record_ids=[r["record_id"] for r in job["records"]]))
    return dict(import_id=id, published=len(job["records"]), state="committed", quarantined=len(job["quarantine"]))


def eligible(record, mode, at):
    available = record.get("source_available_at")
    if available and instant(available) > at:
        return False
    if mode == "market_as_of":
        return available is not None and instant(available) <= at
    return instant(record["stored_at"]) <= at


def query_records(tx, mode="current", as_of=None, logical_key=None, all_versions=False, use="analysis"):
    if mode not in {"current", "market_as_of", "system_as_of"}:
        raise DomainError("INVALID_QUERY_MODE", "Choose current, market_as_of or system_as_of")
    if mode != "current" and not as_of:
        raise DomainError("AS_OF_REQUIRED", "Historical queries require an as-of time")
    at = instant(as_of if mode != "current" else now())
    rows = [r for r in tx.list("record") if (not logical_key or r["logical_key"] == logical_key)
            and source_allowed(tx, r["source_id"], use) and source_allowed(tx, r["source_id"], "display") and eligible(r, mode, at)]
    if not all_versions:
        superseded = {r["revision_of"] for r in rows if r.get("revision_of")}
        rows = [r for r in rows if r["record_id"] not in superseded]
    return sorted(rows, key=lambda r: (r["logical_key"], r["stored_at"], r["record_id"]))


def search(tx, query, temporal, limit=30, entity_ids=None):
    if not 1 <= limit <= 100:
        raise DomainError("QUERY_LIMIT", "Search limit must be between 1 and 100")
    rows = query_records(tx, temporal.get("mode", "current"), temporal.get("as_of"))
    if entity_ids:
        rows = [r for r in rows if r.get("entity_id") in entity_ids or set(r.get("entity_ids", [])) & set(entity_ids)]
    words = set(re.findall(r"[a-z0-9]+", query.lower()))
    scored = []
    for row in rows:
        terms = set(re.findall(r"[a-z0-9]+", " ".join(str(row.get(k, "")) for k in
            ("title", "content_text", "logical_key", "metric", "predicate")).lower()))
        rank = len(words & terms)
        if rank or not words:
            scored.append((rank, row))
    scored.sort(key=lambda v: (-v[0], v[1]["logical_key"], v[1]["record_id"]))
    records = [r for _, r in scored[:limit]]
    return dict(records=records, temporal=temporal, snapshot_hash=digest([r["record_id"] for r in records]),
                reconstructed=temporal.get("mode") == "market_as_of",
                coverage="Bundled synthetic evidence" if records and all(r.get("data_mode") == "synthetic" for r in records)
                         else "Imported evidence only; missing coverage is not inferred")


def citation(tx, record_id):
    record = tx.get("record", record_id)
    if not source_allowed(tx, record["source_id"], "display"):
        raise DomainError("SOURCE_RIGHTS", "This source is unavailable under current display rights", 403)
    return record
