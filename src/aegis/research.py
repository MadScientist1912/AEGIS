"""Point-in-time research, chronological model fitting, and bounded evidence policy."""
from datetime import timedelta
from decimal import Decimal
import json
from uuid import uuid4
import math

from .memory import citation, eligible, query_records, search, source_allowed
from .policy import D, instant
from .store import DomainError, digest, now


def evidence_value(query_cost):
    # A favourable signal (p=.5) supports an 80/20 return estimate: .5*(60-2)=29 bp.
    benefit = D("0.5") * (D("0.8") * 100 + D("0.2") * -100 - 2)
    value = benefit - D(query_cost)
    return dict(expected_before="0", expected_after=str(benefit), query_cost=str(D(query_cost)),
                evidence_value=str(value), action="investigate" if value > 0 else "maintain_cash",
                units="basis_points_of_fixed_test_NAV", data_mode="synthetic", version="evidence-value-v1")


def investigate(tx, request):
    question = request["question"].strip()
    if not question or len(question) > 4000:
        raise DomainError("QUESTION_SIZE", "Use a question between 1 and 4,000 characters")
    temporal = request.get("temporal", {"mode": "current"})
    found = search(tx, question, temporal, entity_ids=request.get("entity_ids"))
    records = found["records"]
    comparison = any(word in question.lower() for word in ("compare", "revision", "revised", "changed", "original"))
    if comparison:
        keys = {r["logical_key"] for r in records}
        records = [r for r in query_records(tx, temporal.get("mode", "current"), temporal.get("as_of"), all_versions=True)
                   if r["logical_key"] in keys]
        found["snapshot_hash"] = digest(sorted(r["record_id"] for r in records))
    claims, citations, dependencies = [], {}, set()
    for record in records:
        if record.get("record_type") == "financial_fact":
            ids = record.get("evidence_ids", [])
            available_ids = []
            for id in ids:
                document = citation(tx, id)
                if not eligible(document, temporal.get("mode", "current"), instant(temporal.get("as_of") or now())):
                    raise DomainError("INELIGIBLE_CITATION", "A claim depends on evidence unavailable at the requested cutoff")
                available_ids.append(id)
                citations[id] = dict(id=id, title=document.get("title", document["logical_key"]),
                    source_available_at=document["source_available_at"], received_at=document["received_at"],
                    locator="Stored document; exact version", content_hash=document.get("content_hash"))
            dependencies.update([record["record_id"], *ids])
            claims.append(dict(type="grounded_fact", text=f"{record['metric'].replace('_', ' ').title()}: {record['value']} {record['unit']}",
                value=record["value"], unit=record["unit"], record_id=record["record_id"], evidence_ids=available_ids))
        elif record.get("record_type") == "document":
            dependencies.add(record["record_id"])
            citations[record["record_id"]] = dict(id=record["record_id"], title=record["title"],
                source_available_at=record["source_available_at"], received_at=record["received_at"],
                locator="Stored document; exact version", content_hash=record["content_hash"])
    if comparison:
        fact_groups = {}
        for record in records:
            if record["record_type"] == "financial_fact":
                fact_groups.setdefault(record["logical_key"], []).append(record)
        for group in fact_groups.values():
            group.sort(key=lambda r:r["stored_at"])
            if len(group) >= 2 and D(group[0]["value"]) != 0:
                first, last = group[0], group[-1]
                change = (D(last["value"]) - D(first["value"])) / abs(D(first["value"])) * 100
                claims.append(dict(type="calculation", text=f"{last['metric'].title()} revision: {change}%",
                    value=str(change), unit="%", record_id=last["record_id"],
                    evidence_ids=list(dict.fromkeys(first.get("evidence_ids", []) + last.get("evidence_ids", []))),
                    formula="(revised - original) / abs(original) × 100", inputs=[first["record_id"], last["record_id"]]))
    result = tx.put("investigation", dict(id=str(uuid4()), question=question, temporal=temporal,
        title=question[:100], state="completed", created_at=now(), claims=claims,
        citations=list(citations.values()), dependency_ids=sorted(dependencies), snapshot_hash=found["snapshot_hash"],
        coverage=found["coverage"], model="deterministic-grounded-v1", reconstructed=found["reconstructed"],
        answer=("The eligible stored evidence supports the following facts. " if claims else "No eligible stored fact supports an answer to this question. ")
               + ("This is reconstructed history, not an actual historical model decision." if found["reconstructed"] else ""),
        limitations=["Synthetic fixtures are not market observations.", "This grounded baseline retrieves and calculates; a language model is not connected."],
        version=1, parent_id=request.get("parent_id")))
    tx.audit("InvestigationCompleted", dict(investigation_id=result["id"], snapshot_hash=result["snapshot_hash"]))
    return result


FEATURES = ["earnings_change_bps", "reaction_bps", "amendment_bps", "event_age", "volatility_bps", "spread_bps", "log_dollar_volume"]


def forecast_candidate(tx, experiment_id, features, cutoff, features_available_at, symbol):
    trial=tx.get("experiment",experiment_id)
    if instant(features_available_at)>instant(cutoff):
        raise DomainError("FEATURE_AFTER_CUTOFF","Forecast inputs were not available at the cutoff")
    if instant(trial["created_at"])>instant(cutoff):
        raise DomainError("MODEL_NOT_EFFECTIVE","A newly fitted model cannot be replayed as an earlier operational decision")
    model=next(c for c in trial["candidates"] if c["name"]=="combined")
    values=[float(D(features[name])) for name in FEATURES]
    values += [values[0]*values[1],values[2]*values[3]]
    if not all(math.isfinite(v) for v in values):
        raise DomainError("INVALID_FEATURE","Features and their interactions must be finite")
    predicted=model["intercept"]+sum(((v-mean)/scale)*weight for v,mean,scale,weight in
        zip(values,model["means"],model["scales"],model["coefficients"]))
    result=tx.put("forecast",dict(id=str(uuid4()),experiment_id=experiment_id,symbol=symbol,
        cutoff=cutoff,features_available_at=features_available_at,features=features,forecast_bps=str(predicted),
        uncertainty_bps=str(model["uncertainty_bps"]),model_version=trial["model_version"],
        data_mode=trial["data_mode"],execution_eligibility="fixture_only",created_at=now()),immutable=True)
    tx.audit("ForecastCreated",dict(forecast_id=result["id"],experiment_id=experiment_id,data_mode=trial["data_mode"]))
    return result


def train_trial(rows, name="Five-session earnings study", data_mode="imported"):
    """Train/calibrate/hold out chronologically. Fit transforms only on training rows."""
    import numpy as np
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.metrics import mean_absolute_error
    if len(rows) < 60 or len(rows) > 100000:
        raise DomainError("TRAINING_SIZE", "A trial requires 60–100,000 explicitly supplied labelled rows")
    excluded, valid = [], []
    for i, row in enumerate(rows):
        cutoff = instant(row["cutoff"])
        if instant(row["features_available_at"]) > cutoff or instant(row["label_available_at"]) <= cutoff:
            excluded.append(dict(row=i, reason="TEMPORAL_INELIGIBILITY"))
            continue
        values = [float(D(row[k])) for k in FEATURES + ["label_bps"]]
        if not all(np.isfinite(values)):
            raise DomainError("INVALID_FEATURE", "Training inputs must be finite")
        valid.append(row)
    dates = sorted({r["cutoff"] for r in valid})
    if len(dates) < 30:
        raise DomainError("INSUFFICIENT_DATES", "At least 30 distinct chronological cutoffs are required")
    calibration_start, test_start = dates[int(len(dates) * .6)], dates[int(len(dates) * .8)]
    # Ten calendar days is a conservative embargo beyond five sessions for these pilot fixtures.
    embargo = timedelta(days=10)
    train = [r for r in valid if instant(r["cutoff"]) < instant(calibration_start) - embargo
             and instant(r["label_available_at"]) < instant(calibration_start) - embargo]
    calibration = [r for r in valid if instant(calibration_start) <= instant(r["cutoff"]) < instant(test_start) - embargo
                   and instant(r["label_available_at"]) < instant(test_start) - embargo]
    test = [r for r in valid if r["cutoff"] >= test_start and instant(r["label_available_at"]) <= instant(now())]
    if min(len(train), len(calibration), len(test)) < 5:
        raise DomainError("PURGED_SAMPLE_TOO_SMALL", "Insufficient mature labels remain after purging and embargo")

    def matrix(group, feature_names):
        raw = np.asarray([[float(D(r[k])) for k in feature_names] for r in group])
        if feature_names == FEATURES:
            raw = np.column_stack([raw, raw[:, 0] * raw[:, 1], raw[:, 2] * raw[:, 3]])
        return raw

    candidates, predictions = [], {}
    groups = {"price_only": ["reaction_bps", "volatility_bps", "spread_bps"],
              "earnings_only": ["earnings_change_bps", "event_age"], "combined": FEATURES,
              "without_amendment": [f for f in FEATURES if f != "amendment_bps"]}
    for candidate, feature_names in groups.items():
        pipeline = make_pipeline(StandardScaler(), Ridge(alpha=10))
        y_train = np.asarray([float(D(r["label_bps"])) for r in train])
        pipeline.fit(matrix(train, feature_names), y_train)
        calibration_pred = pipeline.predict(matrix(calibration, feature_names))
        allowance = max(0., float(np.quantile(calibration_pred - [float(D(r["label_bps"])) for r in calibration], .8)))
        predicted = pipeline.predict(matrix(test, feature_names))
        predictions[candidate] = predicted
        candidates.append(dict(name=candidate, mae_bps=float(mean_absolute_error([float(D(r["label_bps"])) for r in test], predicted)),
            uncertainty_bps=allowance, calibration_coverage=float(np.mean(calibration_pred - allowance <= [float(D(r["label_bps"])) for r in calibration])),
            features=feature_names, coefficients=pipeline[-1].coef_.tolist(), intercept=float(pipeline[-1].intercept_),
            means=pipeline[0].mean_.tolist(), scales=pipeline[0].scale_.tolist()))
    # Date-block bootstrap of prediction error improvement, not a fictitious portfolio return.
    y = np.asarray([float(D(r["label_bps"])) for r in test])
    improvement = abs(predictions["price_only"] - y) - abs(predictions["combined"] - y)
    by_date = {}
    for row, value in zip(test, improvement):
        by_date.setdefault(row["cutoff"], []).append(float(value))
    daily = np.asarray([np.mean(by_date[d]) for d in sorted(by_date)])
    rng = np.random.default_rng(42)
    intervals = {}
    for block in (5, 10):
        values = []
        for _ in range(300):
            starts = rng.integers(0, max(1, len(daily) - block + 1), size=max(1, (len(daily) + block - 1) // block))
            sample = np.concatenate([daily[s:s + block] for s in starts])[:len(daily)]
            values.append(float(sample.mean()))
        intervals[str(block)] = [float(v) for v in np.quantile(values, [.025, .975])]
    return dict(id=str(uuid4()), name=name, created_at=now(), state="experimental", data_mode=data_mode,
        data_hash=digest(rows), model_version="ridge-earnings-v1", seed=42,
        windows=dict(train_end=max(r["cutoff"] for r in train), calibration_start=calibration_start,
            test_start=test_start, embargo_calendar_days=10), counts=dict(training=len(train), calibration=len(calibration), test=len(test), excluded=len(excluded)),
        candidates=candidates, exclusions=excluded, block_intervals=intervals,
        predictions=[dict(symbol=r["symbol"], cutoff=r["cutoff"], actual_bps=r["label_bps"],
            forecast_bps=str(float(predictions["combined"][i]))) for i, r in enumerate(test)],
        metric="Held-out forecast absolute error; NOT portfolio performance", promotion="not_approved",
        limitations=["No prospective broker-paper validation", "Sealed holdout governance and market-data rights need an external dataset",
                      "No claim of profitability; execution-cost stress and ledger backtests are separate evidence"])
