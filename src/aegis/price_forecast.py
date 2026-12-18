"""Versioned reference-price forecasts and causal, explicitly simulated chart signals."""
import csv
from datetime import date, timedelta
import io
import math
from uuid import uuid4
import zipfile

import httpx

from .brain import require
from .policy import D, instant
from .store import DomainError, digest, now
from .strategy_lab import check_rights, fixture_dataset, validate_bars

ECB = "46461059-5112-55ec-a712-4c0934c562fe"
URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip"
HOME = "https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html"
RIGHTS = "https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html"
CURRENCIES = ("USD", "GBP", "JPY", "CHF", "INR", "AUD", "CAD", "NZD")
VERSION = "price-research-v1"


def initialize(tx):
    source = tx.get("source", ECB)
    # Adopt only the untouched registry default. Never overwrite an owner's rights decision.
    if source["version"] == 1 and not source.get("rights_attestation"):
        source.update(version=2, status="configured_not_observed", dataset_scope="ECB direct euro reference-rate CSV; selected currencies only",
            permissions={k: True for k in ["storage", "analysis", "model_processing", "display", "export", "redistribution"]},
            rights_attestation="ECB copyright permits free use with accurate attribution, modified-data disclosure and notice that the original is free, including in sold documents.",
            rights_reference=RIGHTS, rights_checked_at="2026-12-05", permission_status="publisher_conditional_free_reuse")
        tx.put("source", source)


def fetch_ecb():
    with httpx.Client(timeout=45, trust_env=False, follow_redirects=False) as client:
        with client.stream("GET", URL) as response:
            response.raise_for_status()
            raw = bytearray()
            for chunk in response.iter_bytes():
                raw.extend(chunk)
                if len(raw) > 2_000_000:
                    raise DomainError("SOURCE_RESPONSE_SIZE", "ECB archive exceeds the 2 MB limit")
    return bytes(raw)


def parse_ecb(raw, received):
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            info = archive.getinfo("eurofxref-hist.csv")
            if info.file_size > 4_000_000: raise ValueError()
            content = archive.read(info).decode("utf-8-sig")
        rows = list(csv.DictReader(io.StringIO(content), skipinitialspace=True))
        values = {currency: {} for currency in CURRENCIES}
        for row in rows:
            day = date.fromisoformat(row["Date"])
            if day > instant(received).date(): raise ValueError()
            for currency in CURRENCIES:
                value = row.get(currency, "").strip()
                if value in {"", "N/A"}: continue
                amount = D(value)
                if not 0 < amount < D("1000000"): raise ValueError()
                if day.isoformat() in values[currency]: raise ValueError()
                values[currency][day.isoformat()] = str(amount)
        if any(len(points) < 500 for points in values.values()): raise ValueError()
    except (ValueError, KeyError, TypeError, zipfile.BadZipFile, UnicodeError):
        raise DomainError("INVALID_SOURCE_PAYLOAD", "ECB archive did not contain valid, unique daily reference prices") from None
    return content, values


def refresh(store, workspace, storage, fetch=None, job_id=None, fence=None):
    with store.transaction(workspace) as tx:
        initialize(tx)
        require(tx, ECB, ["analysis", "storage", "display"])
        previous = tx.get("price_refresh_state", ECB, False)
        if previous and (instant(now())-instant(previous["checked_at"])).total_seconds() < 300:
            return previous | {"cached": True}
    raw = (fetch or fetch_ecb)()
    received = now()
    content, currencies = parse_ecb(raw, received)
    with store.transaction(workspace) as tx:
        require(tx, ECB, ["analysis", "storage", "display"])
        if job_id:
            job = tx.get("job", job_id)
            if job["fence"] != fence: raise DomainError("JOB_LEASE_LOST", "Price refresh lease changed")
            if job["cancel_requested"]: return {"cancelled": True}
        from .captures import document_capture
        snapshot = digest(content)
        capture = tx.get("price_capture", snapshot, False)
        if not capture:
            document = document_capture(tx, storage, source_id=ECB, title="ECB original reference-rate CSV (decompressed)",
                content=content, source_available_at=received, availability_precision="upper_bound", availability_basis="capture_time",
                evidence_class="observed", data_mode="historical", source_url=URL)
            from hashlib import sha256
            capture = dict(id=snapshot, document_id=document["id"], zip_sha256=sha256(raw).hexdigest(), received_at=received)
            tx.put("price_capture", capture, immutable=True)
        ids = []
        for currency, values in currencies.items():
            points = [dict(date=day, close=value) for day, value in sorted(values.items())][-1000:]
            key = digest(dict(symbol="EUR/"+currency, points=points))
            row = tx.get("price_dataset", key, False)
            if not row:
                row = dict(id=key, source_id=ECB, source_version=tx.get("source", ECB)["version"], symbol="EUR/"+currency,
                    unit=currency+" per EUR", points=points, data_hash=key, created_at=received, received_at=received,
                    document_id=capture["document_id"], data_mode="reference_rate_historical_reconstruction",
                    cadence="ECB working-day reference observations", last_observation=points[-1]["date"])
                tx.put("price_dataset", row, immutable=True)
            ids.append(key)
        source = tx.get("source", ECB)
        source.update(status="ready", last_sync=received, last_observation=max(p[-1]["date"] for p in [tx.get("price_dataset", i)["points"] for i in ids]))
        tx.put("source", source)
        state = dict(id=ECB, checked_at=received, dataset_ids=ids, snapshot_hash=snapshot)
        tx.put("price_refresh_state", state)
        tx.audit("ReferencePricesCaptured", dict(source_id=ECB, snapshot_hash=snapshot, dataset_ids=ids))
        return state


def dataset(tx, key):
    if key == "synthetic-bars-v1":
        row = fixture_dataset(tx)
    else:
        row = tx.get("price_dataset", key, False) or tx.get("strategy_dataset", key)
    check_rights(tx, row["source_id"], model=True, display=True)
    if "bars" in row:
        validate_bars(row["bars"])
        row = row | dict(points=[dict(date=b["close_at"], close=b["close"]) for b in row["bars"]],
            unit="dataset quote units", cadence="dataset observations", received_at=row.get("created_at"))
    return row


def catalogue(tx):
    initialize(tx)
    current = tx.get("price_refresh_state", ECB, False)
    keys = (current or {}).get("dataset_ids", []) + [r["id"] for r in tx.list("strategy_dataset")]
    rows = []
    for key in keys + ["synthetic-bars-v1"]:
        try:
            row = dataset(tx, key)
        except DomainError as error:
            if error.code == "SOURCE_RIGHTS": continue
            raise
        rows.append({k: v for k, v in row.items() if k not in {"points", "bars"}} | {"observations": len(row["points"])})
    reports = []
    for report in tx.list("price_forecast"):
        try: check_rights(tx, report["source_id"], model=True, display=True)
        except DomainError: continue
        reports.append({k: report[k] for k in ["id", "dataset_id", "symbol", "created_at", "horizon", "data_mode"]})
    return dict(datasets=rows, reports=reports, source=tx.get("source", ECB), refresh=current)


def reference_watchlist(tx):
    """Read the most recent captured ECB archive without running a refresh or forecast."""
    state = tx.get("price_refresh_state", ECB, False)
    result = dict(source="European Central Bank", source_url=HOME, captured_at=None, series=[])
    if not state:
        return result
    check_rights(tx, ECB, display=True)
    result["captured_at"] = state["checked_at"]
    for key in state["dataset_ids"]:
        row = tx.get("price_dataset", key)
        if row["source_id"] != ECB or not row["points"]:
            continue
        # One observation per reference date. A leap year and its starting date fit in 367.
        result["series"].append(dict(id=key, symbol=row["symbol"], unit=row["unit"],
                                     points=row["points"][-367:]))
    return result


def forecast_log(logs, origin, horizon, window):
    # Only mature observations through origin. Persistence is a first-class candidate.
    drift = 0 if window == 0 else (logs[origin]-logs[origin-window])/window
    value = logs[origin]+drift*horizon
    if not math.isfinite(value) or not -690 < value < 690:
        raise DomainError("NUMERICAL_RANGE", "Prices exceed the supported numerical forecast range")
    return value


def quantile(values, fraction=.9):
    ordered = sorted(values)
    return ordered[min(len(ordered)-1, math.ceil((len(ordered)+1)*fraction)-1)]


def signal_path(points, start, one_way_cost_bps):
    """Fixed 20/60 trend rule. Decide after observation; fill at NEXT reference, never the same one."""
    closes = [float(p["close"]) for p in points]
    cost = float(D(one_way_cost_bps)/10000)
    cash, units, pending = 1., 0., None
    events, curve, baseline = [], [], closes[start]
    for i in range(start, len(points)):
        if pending == "BUY": units, cash = cash/(closes[i]*(1+cost)), 0.
        elif pending == "SELL": cash, units = units*closes[i]*(1-cost), 0.
        fast, slow = sum(closes[i-19:i+1])/20, sum(closes[i-59:i+1])/60
        held = units > 0
        desired = True if fast/slow-1 > cost*2 else False if fast/slow-1 < -cost*2 else held
        action = "BUY" if desired and not held else "SELL" if not desired and held else "HOLD"
        events.append(dict(date=points[i]["date"], price=points[i]["close"], action=action,
            fill_date=points[i+1]["date"] if i+1 < len(points) and action != "HOLD" else None,
            reason="20/60 observation trend, two-way cost deadband; SELL closes simulated long exposure"))
        pending = action if action != "HOLD" else None
        nav = cash+units*closes[i]
        curve.append(nav)
    terminal = cash+units*closes[-1]*(1-cost)
    peak, drawdown = 1., 0.
    for nav in curve:
        peak = max(peak, nav)
        drawdown = max(drawdown, (peak-nav)/peak)
    return dict(events=events, next_action=events[-1]["action"], net_return_percent=str((terminal-1)*100),
        buy_hold_percent=str((closes[-1]*(1-cost)/(baseline*(1+cost))-1)*100), max_drawdown_percent=str(drawdown*100),
        completed_trades=sum(e["action"] == "SELL" and e["fill_date"] is not None for e in events),
        assumptions="Illustrative full-notional long/flat reference-rate simulation, no leverage/shorts; next observation execution proxy, proportional costs and terminal exit reserve. No executable FX bid/ask, financing, spread/market-impact, venue or contract model.")


def calculate(row, horizon, cost_bps):
    points = row["points"]
    if not 360 <= len(points) <= 5000: raise DomainError("INSUFFICIENT_HISTORY", "Use 360–5,000 mature observations")
    prices = [float(D(p["close"])) for p in points]
    if any(not math.isfinite(v) or not 1e-100 < v < 1e100 for v in prices):
        raise DomainError("INVALID_PRICE", "Finite positive prices within numerical range are required")
    logs = [math.log(v) for v in prices]
    n = len(points)
    train, validation, calibration = int(n*.60), int(n*.70), int(n*.85)
    # Windows are selected using labels ending strictly before the validation boundary.
    candidates = []
    for window in [0, 20, 60, 120]:
        errors = [abs(math.exp(forecast_log(logs, i, horizon, window))-math.exp(logs[i+horizon]))
                  for i in range(train, validation-horizon)]
        candidates.append(dict(window=window, validation_mae=str(sum(errors)/len(errors))))
    window = min(candidates, key=lambda c: float(c["validation_mae"]))["window"]
    widths = {}
    for h in range(1, horizon+1):
        errors = [abs(logs[i+h]-forecast_log(logs, i, h, window)) for i in range(validation, calibration-h)]
        if len(errors) < 30: raise DomainError("INSUFFICIENT_CALIBRATION", "This horizon needs more calibration observations")
        widths[h] = quantile(errors)
    test = []
    for i in range(calibration, n-horizon):
        predicted = forecast_log(logs, i, horizon, window)
        test.append(dict(origin=points[i]["date"], target=points[i+horizon]["date"],
            predicted=str(math.exp(predicted)), actual=points[i+horizon]["close"],
            error=abs(math.exp(predicted)-math.exp(logs[i+horizon])), baseline=abs(math.exp(logs[i])-math.exp(logs[i+horizon])),
            covered=abs(logs[i+horizon]-predicted) <= widths[horizon]))
    mae = sum(t["error"] for t in test)/len(test)
    baseline = sum(t["baseline"] for t in test)/len(test)
    coverage = sum(t["covered"] for t in test)/len(test)
    future = []
    for h in range(1, horizon+1):
        predicted = forecast_log(logs, n-1, h, window)
        future.append(dict(step=h, price=str(math.exp(predicted)), lower=str(math.exp(predicted-widths[h])), upper=str(math.exp(predicted+widths[h]))))
    signals = signal_path(points, calibration, cost_bps)
    reasons = []
    if window == 0 or mae >= baseline: reasons.append("Forecast did not beat persistence on the holdout")
    if coverage < .8: reasons.append("Empirical holdout range coverage is below 80%")
    if D(signals["net_return_percent"]) <= max(D(0), D(signals["buy_hold_percent"])): reasons.append("Signal simulation did not beat cash and buy/hold after assumed costs")
    if signals["completed_trades"] < 2: reasons.append("Fewer than two completed simulated holdout trades")
    latest = future[-1]
    reference = float(points[-1]["close"])
    direction = "UP" if float(latest["price"]) > reference else "DOWN" if float(latest["price"]) < reference else "FLAT"
    return dict(model=dict(name="Persistence" if window == 0 else f"Rolling log-return drift ({window} observations)", window=window,
            candidates=candidates, selection="Validation MAE only; calibration and holdout withheld"),
        windows=dict(training_end=points[train-1]["date"], validation_start=points[train]["date"], validation_end=points[validation-1]["date"],
            calibration_start=points[validation]["date"], calibration_end=points[calibration-1]["date"], holdout_start=points[calibration]["date"], holdout_end=points[-1]["date"]),
        holdout=dict(observations=len(test), mae=str(mae), persistence_mae=str(baseline), range_coverage=str(coverage), target_coverage="0.90",
            note="Overlapping horizons are dependent. Empirical calibration is not a coverage guarantee."),
        future=future, direction=direction, signals=signals, rejection_reasons=reasons,
        research_action=signals["next_action"] if not reasons else "ABSTAIN", live_action="ABSTAIN", promotion="not_approved")


def create_forecast(tx, key, horizon, cost):
    if horizon not in {1, 5, 20}: raise DomainError("INVALID_HORIZON", "Choose 1, 5 or 20 observations")
    if not 0 < D(cost) <= 100: raise DomainError("INVALID_COST", "Use a positive one-way assumed cost up to 100 bp")
    row = dataset(tx, key)
    report = dict(id=str(uuid4()), dataset_id=key, source_id=row["source_id"], source_version=tx.get("source", row["source_id"])["version"],
        symbol=row["symbol"], unit=row["unit"], data_mode=row["data_mode"], data_hash=row["data_hash"], created_at=now(),
        as_of=row["points"][-1]["date"], received_at=row.get("received_at"), horizon=horizon, one_way_cost_bps=str(D(cost)),
        protocol_version=VERSION, history=row["points"], evaluation=calculate(row, horizon, cost))
    tx.put("price_forecast", report, immutable=True)
    tx.audit("PriceForecastCreated", dict(report_id=report["id"], dataset_id=key, data_hash=row["data_hash"], promotion="not_approved"))
    return report
