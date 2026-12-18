"""Intraday mandate, loss-based sizing and honest universe coverage. No broker orders."""
from datetime import timedelta
from decimal import ROUND_DOWN
from uuid import uuid4

from .memory import source_allowed
from .policy import D, instant
from .store import DomainError, digest, now

POLICY = dict(mode="intraday_paper", initial_usd="1000.00", max_loss_usd="200.00", loss_floor_usd="800.00",
    profit_target_percent="30", profit_target_equity="1300.01", target_operator="strictly_greater_than_1300",
    cash_lock_usd="0.00", max_notional_fraction="1.0", risk_per_trade_usd="10.00", max_daily_loss_usd="50.00",
    leverage=False, shorts=False, overnight=False, flatten_before_close_minutes=5,
    universe="All eligible provider instruments with permitted intraday data; no fixed symbol",
    limitations="Profit is a target, not a forecast. Gaps, stale data and execution costs can exceed planned loss limits.",
    version="intraday-loss-budget-v2")


def revise(tx):
    trials=tx.list("paper_trial")
    if not trials: raise DomainError("TRIAL_REQUIRED","Create the paper fund before revising its mandate",409)
    trial=trials[0]
    if trial.get("execution_mode")=="intraday": return trial
    if D(trial["book"]["eur"]):
        raise DomainError("OPEN_LEGACY_POSITION","Resolve the existing EUR holding before changing execution modes",409)
    archive=dict(id=str(uuid4()), trial_id=trial["id"], archived_at=now(), prior_state=trial,
        reason="Owner clarified: no cash reserve, maximum $200 initial-capital loss, profit above 30%, intraday and asset-independent selection")
    tx.put("paper_mandate_revision",archive,immutable=True)
    trial.update(execution_mode="intraday", protocol_version=POLICY["version"], status="awaiting_intraday_feed",
        scheduler_enabled=False, next_check_at=None, pending=None, policy=POLICY,
        frozen_rule_hash=digest(POLICY), intraday_revision_id=archive["id"], revised_at=now(),
        loss_limit_breached=D(trial["equity"])<800, profit_target_met=D(trial["equity"])>1300)
    # Preserve real fund cash, capital journal, dates and historical results; never refill it.
    trial["book"].update(reserve_usd="0.00",max_entry_usd="1000.00")
    tx.put("paper_trial",trial)
    tx.audit("PaperMandateRevised",dict(trial_id=trial["id"],revision_id=archive["id"],policy=POLICY,execution="blocked_until_feed_ready"))
    return trial


def risk_plan(*, cash, equity, day_start_equity, entry, stop, quantity_step="1", cost_bps="10", halted=False):
    cash,equity,day_start_equity,entry,stop,step,cost=map(D,[cash,equity,day_start_equity,entry,stop,quantity_step,cost_bps])
    if min(cash,equity,day_start_equity)<0 or not 0<stop<entry or step<=0 or not 0<cost<=100:
        raise DomainError("INVALID_RISK_INPUT","Use nonnegative account values, positive step, stop below entry and 0–100 positive cost bp")
    reasons=[]
    if halted: reasons.append("Risk halt remains latched")
    if equity<=800: reasons.append("Initial-capital $200 loss budget exhausted")
    if day_start_equity-equity>=50: reasons.append("$50 daily loss limit reached")
    if equity>1300: reasons.append("Profit target above 30% reached; preserve realised cash")
    if reasons: return dict(action="BLOCK",quantity="0",reasons=reasons)
    # Include assumed entry and exit costs in the planned stopped loss. A gap can still exceed it.
    remaining=min(D(10),equity-800,D(50)-(day_start_equity-equity))
    fee=cost/10000
    per_unit_loss=entry-stop+(entry+stop)*fee
    quantity=min(cash/(entry*(1+fee)),equity/entry,remaining/per_unit_loss)
    quantity=(quantity/step).to_integral_value(rounding=ROUND_DOWN)*step
    return dict(action="ALLOW_SIMULATION" if quantity>0 else "BLOCK",quantity=str(quantity),
        notional_usd=str(quantity*entry),planned_loss_usd=str(quantity*per_unit_loss),stop_price=str(stop),
        reasons=[] if quantity>0 else ["Insufficient buying power or risk budget for one quantity step"],
        cash_lock_usd="0.00",gap_risk="Stop execution and a hard $800 floor are not guaranteed")


def exit_guard(*, equity, day_start_equity, at, session_close, stop_hit=False, halted=False):
    value=D(equity)
    if halted or value<=800: return dict(action="EXIT_AND_HALT",reason="Cumulative loss control",latched=True)
    if D(day_start_equity)-value>=50: return dict(action="EXIT_FOR_DAY",reason="Daily loss control",latched=True)
    if value>1300: return dict(action="EXIT_AND_LOCK_PROFIT",reason="Profit above 30%",latched=True)
    if instant(at)>=instant(session_close)-timedelta(minutes=5):
        return dict(action="FLATTEN",reason="Intraday session exit; no intended overnight exposure",latched=False)
    if stop_hit: return dict(action="EXIT",reason="Position stop",latched=False)
    return dict(action="MONITOR",reason="Within experimental risk limits",latched=False)


def scan(tx, cutoff=None):
    cutoff=cutoff or now()
    rows=[]
    # Research-only screening of actual configured datasets. Do not turn catalogue metadata into prices.
    for row in tx.list("strategy_dataset"):
        if not all(source_allowed(tx,row["source_id"],u) for u in ["analysis","model_processing","display"]):continue
        bars=[b for b in row["bars"] if instant(b["available_at"])<=instant(cutoff)]
        reasons=[]
        if not bars or any(not 0<(instant(b["close_at"])-instant(b["open_at"])).total_seconds()<=900 for b in bars):
            reasons.append("Needs 1–15 minute intraday bars")
        if len(bars)<60:reasons.append("Fewer than 60 available bars")
        if bars and (instant(cutoff)-instant(bars[-1]["close_at"])).total_seconds()>120:reasons.append("Not a fresh live feed")
        # All current imports are reconstructed historical research, never a live subscription.
        reasons.append("Historical import; live receipt/session/spread/FX controls not verified")
        score=None
        if len(bars)>=60 and "Needs 1–15 minute intraday bars" not in reasons:
            closes=[D(b["close"]) for b in bars[-60:]]
            fast=sum(closes[-5:])/5;slow=sum(closes[-20:])/20
            score=str((fast/slow-1)*10000)
        rows.append(dict(symbol=row["symbol"],asset_class=row["asset_class"],dataset_id=row["id"],source_id=row["source_id"],
            bars=len(bars),momentum_bps=score,eligibility="research_only",reasons=reasons))
    state=tx.get("price_refresh_state","46461059-5112-55ec-a712-4c0934c562fe",False)
    if state and all(source_allowed(tx,state["id"],u) for u in ["analysis","display"]):
        for key in state["dataset_ids"]:
            row=tx.get("price_dataset",key)
            rows.append(dict(symbol=row["symbol"],asset_class="forex",dataset_id=key,source_id=row["source_id"],bars=len(row["points"]),
                momentum_bps=None,eligibility="excluded",reasons=["ECB daily reference rates cannot support day trading"]))
    rows.sort(key=lambda r:float(r["momentum_bps"] or "-1e100"),reverse=True)
    return dict(id=str(uuid4()),created_at=now(),cutoff=cutoff,rows=rows,price_series_screened=len(rows),live_candidates=0,
        selection="ABSTAIN",reason="No verified intraday feed; no eligible live entry",ranking="Trailing 5/20-bar momentum for research prioritisation, not predicted profit",
        coverage=[dict(asset_class=c,status="intraday_feed_required") for c in ["Stocks / ETFs","Crypto","Forex"]]+
                 [dict(asset_class=c,status="feed_and_contract_simulator_required") for c in ["Commodities","Futures","Options"]],
        scope="Only configured permitted price series are screened; this is not every global asset")


def save_scan(tx):
    report=scan(tx)
    tx.put("intraday_scan",report,immutable=True)
    tx.audit("IntradayUniverseScreened",dict(scan_id=report["id"],series=report["price_series_screened"],live_candidates=0))
    return report


def view(tx):
    from .broker_data import status
    trial=next(iter(tx.list("paper_trial")),None)
    if trial:
        trial={k:v for k,v in trial.items() if k in {"id","created_at","initial_usd","equity","book","execution_mode","status","start_date","end_date","policy","intraday_revision_id"}}
    scans=tx.list("intraday_scan")
    # Rebuild the current display after permission changes; frozen scan evidence is retained separately.
    return dict(policy=POLICY,trial=trial,scan=scan(tx),last_saved_scan_at=scans[-1]["created_at"] if scans else None,
        providers=status(tx),execution="blocked_until_permitted_live_feed_and_session_controls",broker_orders="disabled")
