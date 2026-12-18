"""Freeze eligible inputs before evaluating a model or constructing a target."""
from .memory import eligible, source_allowed
from .policy import instant, quote_errors
from .store import DomainError, digest, now


def freeze(tx, symbol, cutoff, quotes, event_ids, feed, generation, mode="fixture"):
    at = instant(cutoff)
    if mode not in {"fixture", "live", "historical"}:
        raise DomainError("SNAPSHOT_MODE", "Snapshot input mode is not supported")
    if symbol == "SPY":
        raise DomainError("PROXY_COLLISION", "The issuer and market proxy must be distinct")
    by_symbol = {q["symbol"]:q for q in quotes}
    reasons = []
    for required in (symbol, "SPY"):
        reasons.extend(quote_errors(by_symbol.get(required), cutoff, feed, generation))
    records = []
    for id in event_ids:
        record = tx.get("record", id)
        if not source_allowed(tx, record["source_id"]) or not eligible(record, "system_as_of", at):
            reasons.append("EVENT_UNAVAILABLE_AT_CUTOFF")
        else:
            records.append(record)
    if not event_ids:
        reasons.append("MISSING_EVIDENCE")
    if reasons:
        raise DomainError("SNAPSHOT_INELIGIBLE", ", ".join(sorted(set(reasons))), 409)
    body = dict(symbol=symbol, cutoff=cutoff, quotes=quotes, event_ids=event_ids,
                feed=feed, generation=generation, input_mode=mode)
    id = digest(body)
    existing=tx.get("snapshot",id,False)
    if existing:
        return existing
    return tx.put("snapshot", dict(id=id, snapshot_hash=id, **body, created_at=now()), immutable=True)
