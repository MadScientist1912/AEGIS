"""Measured macro-model challengers; no foundation-model fine-tuning or trading promotion."""
from uuid import uuid4

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .brain import TREASURY, require
from .policy import D,instant
from .store import DomainError, digest, now


def fit_macro(rows):
    ordered=sorted(rows,key=lambda r:r["period_end"])
    if len(ordered)<120: raise DomainError("INSUFFICIENT_HISTORY","At least 120 observed Treasury dates are needed for this macro challenger")
    values=np.asarray([float(D(r["value"])/D("1000000000")) for r in ordered])
    changes=np.diff(values)
    features=[];targets=[];labels=[]
    for i in range(5,len(changes)):
        features.append(list(changes[i-5:i]))
        targets.append(changes[i])
        labels.append(ordered[i+1]["period_end"])
    x,y=np.asarray(features),np.asarray(targets)
    train_end=int(len(y)*.7);valid_end=int(len(y)*.85)
    candidates=[];models={}
    for alpha in (.1,1.,10.):
        model=make_pipeline(StandardScaler(),Ridge(alpha=alpha))
        model.fit(x[:train_end],y[:train_end])
        errors=model.predict(x[train_end:valid_end])-y[train_end:valid_end]
        candidates.append(dict(alpha=str(alpha),validation_mae_usd=str(float(np.abs(errors).mean())*1e9)))
        models[str(alpha)]=model
    chosen=min(candidates,key=lambda c:D(c["validation_mae_usd"]))
    model=models[chosen["alpha"]]
    prediction=model.predict(x[valid_end:])
    actual=y[valid_end:]
    challenger_mae=float(np.abs(prediction-actual).mean())*1e9
    # Predicting zero balance change is persistence, not a fabricated profitable strategy.
    baseline_mae=float(np.abs(actual).mean())*1e9
    next_delta=float(model.predict(np.asarray([changes[-5:]]))[0])*1e9
    snapshot=digest([{k:r[k] for k in ["record_id","period_end","value"]} for r in ordered])
    return dict(id=str(uuid4()),created_at=now(),source_id=TREASURY,version="macro-ridge-delta-v1",snapshot_hash=snapshot,
        source_record_ids=[r["record_id"] for r in ordered],data_mode="reconstructed_macro_history",target="Next observed Treasury total-debt balance change; not a tradable instrument return",
        counts=dict(history=len(ordered),training=train_end,validation=valid_end-train_end,holdout=len(y)-valid_end),candidates=candidates,
        selected_alpha=chosen["alpha"],windows=dict(training_last_label=labels[train_end-1],validation_first_label=labels[train_end],
            validation_last_label=labels[valid_end-1],holdout_first_label=labels[valid_end],holdout_last_label=labels[-1]),
        holdout_mae_usd=str(challenger_mae),persistence_mae_usd=str(baseline_mae),
        verdict="challenger_better_on_this_holdout" if challenger_mae<baseline_mae else "challenger_not_better_than_persistence",
        coefficient=model[-1].coef_.tolist(),intercept=float(model[-1].intercept_),means=model[0].mean_.tolist(),scales=model[0].scale_.tolist(),
        forecast=dict(as_of=now(),last_observation=ordered[-1]["period_end"],last_value_usd=ordered[-1]["value"],predicted_change_usd=str(next_delta),
            predicted_next_balance_usd=str(D(ordered[-1]["value"])+D(str(next_delta))),status="experimental_unverified_forecast"),
        promotion="not_approved",foundation_weights_changed=False,
        limitations=["Reconstructed historical archive, not a historic operational forecast replay", "One split, one macro target and no trading-return evaluation",
            "Float-based statistical estimates are approximate; source dollar values remain exact decimal strings", "No uncertainty calibration, causal claim or automatic strategy promotion"])


def learn_macro(store,workspace):
    with store.transaction(workspace) as tx:
        require(tx,TREASURY,["analysis","storage","model_processing"])
        rows=[r for r in tx.list("record") if r["source_id"]==TREASURY and r["record_type"]=="financial_fact"]
        mature_forecasts(tx,rows)
        superseded={r["revision_of"] for r in rows if r.get("revision_of")}
        rows=[r for r in rows if r["record_id"] not in superseded]
        snapshot=digest([{k:r[k] for k in ["record_id","period_end","value"]} for r in sorted(rows,key=lambda r:r["period_end"])])
        existing=next((r for r in tx.list("learning_evaluation") if r["snapshot_hash"]==snapshot and r["version"]=="macro-ridge-delta-v1"),None)
        if existing: return existing
    result=fit_macro(rows)
    with store.transaction(workspace) as tx:
        require(tx,TREASURY,["analysis","storage","model_processing"])
        for current in tx.list("learning_evaluation"):
            if current["snapshot_hash"]==result["snapshot_hash"] and current["version"]==result["version"]: return current
        tx.put("learning_evaluation",result,immutable=True)
        tx.audit("MacroLearningEvaluated",dict(evaluation_id=result["id"],snapshot_hash=result["snapshot_hash"],verdict=result["verdict"],promotion="not_approved"))
    return result


def mature_forecasts(tx,rows):
    for evaluation in tx.list("learning_evaluation"):
        id="macro-forecast:"+evaluation["id"]
        if tx.get("experience",id,False):continue
        forecast=evaluation["forecast"]
        eligible=[r for r in rows if r["period_end"]>forecast["last_observation"] and instant(r["received_at"])>instant(forecast["as_of"])]
        if not eligible:continue
        # Judge against the first captured version of the next observation, preserving later revisions separately.
        actual=min(eligible,key=lambda r:(r["period_end"],r["received_at"],r["record_id"]))
        error=abs(D(forecast["predicted_next_balance_usd"])-D(actual["value"]))
        baseline=abs(D(forecast["last_value_usd"])-D(actual["value"]))
        tx.put("experience",dict(id=id,kind="macro_forecast_outcome",source_id=TREASURY,created_at=now(),evaluation_id=evaluation["id"],
            actual_record_id=actual["record_id"],data_mode="forward_observed_outcome",verdict="measured_outcome",absolute_error_usd=str(error),
            persistence_error_usd=str(baseline),reasons=["Observed macro-forecast error USD "+str(error)+"; persistence error USD "+str(baseline)],
            lesson_scope="One observed macro forecast outcome; not trading performance",model_updated=False),immutable=True)
        tx.audit("MacroForecastOutcomeObserved",dict(experience_id=id,evaluation_id=evaluation["id"],actual_record_id=actual["record_id"]))
