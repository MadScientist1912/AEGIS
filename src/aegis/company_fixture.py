"""Bounded, invented desk records for the v4.2 company-memory replay."""
from datetime import datetime, timedelta, timezone

REPLAY_AT = "2026-12-04T15:00:00Z"
BASE_FIT_AT = "2026-11-10T18:00:00Z"
CHALLENGER_FIT_AT = "2026-11-16T18:00:00Z"
EVALUATION_AT = "2026-11-24T18:00:00Z"

# Separate purpose grants. Every row in this file is synthetic.
SOURCES = {
    "rates-policy": ("Rates policy library", "policy", ["rates"], []),
    "credit-policy": ("Credit policy library", "policy", ["credit"], []),
    "rates-book": ("Rates portfolio view", "portfolio", ["rates"], []),
    "credit-book": ("Credit portfolio view", "portfolio", ["credit"], []),
    "marks": ("Internal marks replay", "mark", ["rates", "credit"], []),
    "history": ("Reviewed historical examples", "sample", ["rates"], ["rates"]),
    "outcomes": ("Reviewed desk outcomes", "sample", ["rates"], ["rates"]),
}


def version(source, native_id, revision, effective, available, anchor, **body):
    return dict(id=f"{source}-{native_id}-v{revision}", source=source, native_id=native_id,
                revision=revision, kind=SOURCES[source][1], effective_at=effective,
                available_at=available, anchor=anchor, body=body)


def policy(desk, revision, effective, available, limit):
    name = desk.capitalize()
    return version(f"{desk}-policy", "limit", revision, effective, available,
                   f"{name} hedge policy §2.1 • per-position limit",
                   title=f"{name} hedge limit", limit_usd=limit,
                   text=f"Flag each position whose absolute USD market value exceeds ${limit}.")


def amendment():
    return policy("rates", 3, "2026-12-04T12:00:00Z", "2026-12-04T12:05:00Z", "90000")


def mark(instrument, revision, observed, available, price):
    return version("marks", instrument, revision, observed, available,
                   f"Marks tape / {instrument} / tick {revision}", instrument=instrument, price_usd=price)


def sample(source, day, x, y, feature_delay=0, label_delay=1):
    decision = datetime(2026, 11, day, 12, tzinfo=timezone.utc)
    def stamp(days):
        return (decision + timedelta(days=days)).isoformat().replace("+00:00", "Z")
    return version(source, f"case-{day}", 1, stamp(0), stamp(label_delay),
                   f"Reviewed replay / case {day}", decision_at=stamp(0), feature_at=stamp(feature_delay),
                   label_at=stamp(label_delay), shock_bp=str(x), realised_cost_bp=str(y))


def archive():
    book_at, book_available = "2026-12-04T14:50:00Z", "2026-12-04T14:51:00Z"
    return [
        policy("rates", 1, "2026-12-01T00:00:00Z", "2026-11-30T17:00:00Z", "100000"),
        policy("credit", 1, "2026-12-01T00:00:00Z", "2026-11-30T17:00:00Z", "60000"),
        policy("rates", 2, "2026-12-04T08:00:00Z", "2026-12-03T18:00:00Z", "80000"),
        version("rates-book", "holdings", 1, book_at, book_available, "Rates book / closing review",
                rows=[("R-01", "UST2", "1000"), ("R-02", "UST5", "-500"),
                      ("R-03", "UST10", "400"), ("R-04", "SWAP7", "200")]),
        version("credit-book", "holdings", 1, book_at, book_available, "Credit book / closing review",
                rows=[("C-01", "CREDIT1", "300")]),
        mark("UST2", 1, "2026-12-04T14:59:10Z", "2026-12-04T14:59:11Z", "86"),
        mark("UST2", 2, "2026-12-04T14:59:58Z", "2026-12-04T15:00:05Z", "95"),
        mark("UST5", 1, "2026-12-04T14:59:40Z", "2026-12-04T14:59:41Z", "99"),
        mark("UST10", 1, "2026-12-04T13:20:00Z", "2026-12-04T13:20:01Z", "102"),
        mark("CREDIT1", 1, "2026-12-04T14:59:00Z", "2026-12-04T14:59:10Z", "110"),
        *[sample("history", d, x, y) for d, x, y in
          [(1, 1, 2), (3, 2, 4), (5, 3, 6), (7, 4, 8), (18, 2, 5), (20, 4, 11), (22, 3, 7)]],
        sample("outcomes", 11, 3, 9), sample("outcomes", 13, 4, 11),
        sample("outcomes", 12, 5, 80, feature_delay=1),
        sample("outcomes", 15, 6, 70, label_delay=11),
    ]
