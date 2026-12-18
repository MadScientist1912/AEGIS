"""Twenty calendar-day, unlevered EUR/USD shadow experiment with a locked USD reserve.

No broker adapter is used. ECB observations are informational execution proxies.
"""
import asyncio
from datetime import datetime, time, timedelta
from decimal import ROUND_DOWN, ROUND_UP
from uuid import uuid4
from zoneinfo import ZoneInfo

from .brain import require
from .config import WORKSPACE
from .policy import D, instant
from .price_forecast import ECB, create_forecast, dataset, initialize, refresh
from .store import DomainError, Store, digest, now

ZONE = ZoneInfo("Europe/London")
VERSION = "reserve-paper-v1"
CENT = D(".01")


def money(value, rounding=ROUND_DOWN):
    return str(D(value).quantize(CENT, rounding=rounding))


def equity(book, price):
    gross = (D(book["eur"])*D(price)).quantize(CENT, rounding=ROUND_DOWN)
    fee = min(gross, (gross*D(book["cost_bps"])/10000).quantize(CENT, rounding=ROUND_UP))
    return D(book["usd"])+gross-fee


def rule(points, held, cost_bps):
    if len(points) < 60: return "HOLD"
    prices = [D(p["close"]) for p in points[-60:]]
    gap = (sum(prices[-20:])/20)/(sum(prices)/60)-1
    band = D(cost_bps)*2/10000
    desired = True if gap > band else False if gap < -band else held
    return "BUY" if desired and not held else "SELL" if not desired and held else "HOLD"


def convert(book, side, price):
    """The same decimal conversion and risk path is used for replay and forward operation."""
    price, cost = D(price), D(book["cost_bps"])/10000
    if price <= 0: raise DomainError("INVALID_PRICE", "Positive reference price required")
    usd, eur, reserve = D(book["usd"]), D(book["eur"]), D(book["reserve_usd"])
    if side == "BUY":
        if eur: return None
        budget = min(D(book["max_entry_usd"]), usd-reserve).quantize(CENT, rounding=ROUND_DOWN)
        if budget <= CENT: return None
        notional = (budget/(1+cost)).quantize(CENT, rounding=ROUND_DOWN)
        quantity = (notional/price).quantize(D(".00000001"), rounding=ROUND_DOWN)
        notional = (quantity*price).quantize(CENT, rounding=ROUND_UP)
        fee = (notional*cost).quantize(CENT, rounding=ROUND_UP)
        if not quantity or notional+fee > budget: return None
        usd -= notional+fee
        eur += quantity
        postings = [("cash", "USD", -(notional+fee)), ("fx_clearing", "USD", notional), ("fees", "USD", fee),
                    ("cash", "EUR", quantity), ("fx_clearing", "EUR", -quantity)]
    elif side == "SELL":
        if not eur: return None
        quantity = eur
        notional = (quantity*price).quantize(CENT, rounding=ROUND_DOWN)
        fee = min(notional, (notional*cost).quantize(CENT, rounding=ROUND_UP))
        usd += notional-fee
        eur = D(0)
        postings = [("cash", "USD", notional-fee), ("fx_clearing", "USD", -notional), ("fees", "USD", fee),
                    ("cash", "EUR", -quantity), ("fx_clearing", "EUR", quantity)]
    else: return None
    if usd < reserve or eur < 0:
        raise DomainError("RESERVE_BREACH", "The simulated USD cash reserve cannot be spent", 409)
    for currency in ["USD", "EUR"]:
        if sum((amount for _, c, amount in postings if c == currency), D(0)):
            raise DomainError("UNBALANCED_LEDGER", "FX conversion does not balance by currency", 500)
    book.update(usd=money(usd), eur=str(eur), fees=money(D(book["fees"])+fee))
    return dict(side=side, price=str(price), quantity=str(quantity), notional=money(notional), fee=money(fee),
        postings=[dict(account=a, currency=c, amount=str(v)) for a,c,v in postings])


def new_book():
    return dict(usd="1000.00", eur="0", fees="0.00", reserve_usd="800.00", max_entry_usd="200.00", cost_bps="10")


def replay(points):
    """Last twenty observed dates; this is a reconstructed backtest, never forward evidence."""
    book, pending, fills, curve = new_book(), None, [], []
    start = len(points)-20
    for i in range(start, len(points)):
        price = points[i]["close"]
        if pending:
            fill = convert(book, pending, price)
            if fill: fills.append(fill | {"date":points[i]["date"], "decision_date":points[i-1]["date"]})
        nav = equity(book, price)
        curve.append(dict(date=points[i]["date"], equity=money(nav), usd=book["usd"], eur=book["eur"]))
        action = rule(points[:i+1], D(book["eur"])>0, book["cost_bps"])
        pending = action if action != "HOLD" else None
    return dict(mode="historical_reconstruction", observations=20, start=points[start]["date"], end=points[-1]["date"],
        initial_usd="1000.00", final_equity=curve[-1]["equity"], net_pnl=money(D(curve[-1]["equity"])-1000),
        minimum_equity=min(curve, key=lambda p:D(p["equity"]))["equity"], fills=fills, curve=curve,
        note="Starts flat. Same reserve and next-observation conversion path; no broker fills or prospective performance evidence.")


def create(tx, at=None):
    at = at or now()
    initialize(tx)
    require(tx, ECB, ["analysis", "storage", "model_processing", "display"])
    existing = tx.list("paper_trial")
    if existing: return existing[0]  # This mandate creates one account, never a reset.
    current = tx.get("price_refresh_state", ECB, False)
    if not current: raise DomainError("PRICE_HISTORY_REQUIRED", "Refresh ECB history before starting the paper test", 409)
    row = next((dataset(tx, key) for key in current["dataset_ids"] if tx.get("price_dataset", key)["symbol"] == "EUR/USD"), None)
    if not row: raise DomainError("PRICE_HISTORY_REQUIRED", "EUR/USD history is required", 409)
    local = instant(at).astimezone(ZONE)
    start = local.date()+timedelta(days=1)
    end = start+timedelta(days=19)
    first = datetime.combine(start, time(17,30), ZONE)
    record = dict(id=str(uuid4()), created_at=at, source_id=ECB, status="scheduled", protocol_version=VERSION,
        start_date=start.isoformat(), end_date=end.isoformat(), timezone="Europe/London", daily_check="17:30", days=20,
        next_check_at=first.isoformat(), initial_usd="1000.00", book=new_book(), snapshot_id=row["id"],
        policy=dict(symbol="EUR/USD", fast=20, slow=60, cash_reserve_usd="800.00", risk_budget_usd="200.00", max_loss_percent="20",
            leverage="0", shorts=False, model_processing="Numerical forecasts only", strategy_version="fixed-20-60-trend-v1",
            purpose="User-authorised experimental shadow test despite failed historical research gates; no promotion or broker route"),
        last_observation=row["points"][-1]["date"], mark=row["points"][-1]["close"], equity="1000.00", peak_equity="1000.00",
        max_drawdown_percent="0", pending=None, frozen_rule_hash=digest(dict(fast=20,slow=60,version=VERSION,cost_bps="10",reserve_usd="800.00")),
        baseline=replay(row["points"]), scheduler_enabled=True, last_check_at=None, loss_limit_breached=False)
    tx.put("paper_trial", record)
    tx.put("paper_journal", dict(id=record["id"]+":capital", trial_id=record["id"], at=at,
        postings=[dict(account="cash",currency="USD",amount="1000.00"),dict(account="capital",currency="USD",amount="-1000.00")]), immutable=True)
    tx.audit("PaperTrialStarted", dict(trial_id=record["id"], start_date=record["start_date"], end_date=record["end_date"],
        initial_usd="1000.00", reserve_usd="800.00", policy_hash=record["frozen_rule_hash"], execution="reference_shadow_only"))
    return record


def check_day(tx, trial, day, row=None, error=None, at=None):
    at = at or now()
    key = trial["id"]+":"+day.isoformat()
    existing = tx.get("paper_day", key, False)
    if existing: return existing
    # A missed date is a gap, never an opportunity to simulate a retroactive fill.
    local_day = instant(at).astimezone(ZONE).date()
    missed = day < local_day
    before = trial["equity"]
    reason, decision, fill, forecast = "No new ECB reference observation", "HOLD", None, None
    status = "no_new_data"
    trial["status"] = "active"
    if missed:
        status, reason = "missed_check", "Application/runner did not perform this day's check; no retrospective order or fill"
        trial["pending"] = None
    elif error:
        status, reason = "data_unavailable", error
        trial["pending"] = None
    elif row:
        points = row["points"]
        newer = [p for p in points if p["date"] > trial["last_observation"] and p["date"] >= trial["start_date"]]
        fresh = (points[-1]["date"] == day.isoformat()
            and instant(trial["created_at"]) < instant(row["received_at"]) <= instant(at))
        if newer and fresh:
            status = "observed"
            price = points[-1]["close"]
            pending = trial["pending"]
            if len(newer) > 1:
                pending = None
                reason = "Unobserved reference interval; cancelled the pending conversion and used only the current observation"
            else: reason = "Fresh reference captured; fixed policy evaluated after the observation"
            if pending and points[-1]["date"] > pending["observation_date"] and instant(row["received_at"]) > instant(pending["created_at"]):
                fill = convert(trial["book"], pending["side"], price)
                if fill:
                    fill.update(id=key+":fill", trial_id=trial["id"], at=at, observation_date=points[-1]["date"],
                        decision_id=pending["id"], dataset_id=row["id"], mode="reference_shadow_only")
                    tx.put("paper_fill", fill, immutable=True)
                    tx.put("paper_journal", dict(id=fill["id"], trial_id=trial["id"], at=at, postings=fill["postings"]), immutable=True)
            trial.update(mark=price, last_observation=points[-1]["date"], snapshot_id=row["id"])
            trial["equity"] = money(equity(trial["book"], price))
            if D(trial["equity"]) <= 800:
                decision = "SELL" if D(trial["book"]["eur"]) else "HOLD"
                reason = "Loss budget exhausted; new entries disabled"
            else: decision = rule(points, D(trial["book"]["eur"])>0, trial["book"]["cost_bps"])
            forecast = create_forecast(tx, row["id"], 5, trial["book"]["cost_bps"])["id"]
            trial["pending"] = dict(id=key+":decision", side=decision, observation_date=points[-1]["date"], created_at=at) if decision != "HOLD" else None
        elif newer:
            status, reason = "stale_reference", "Latest reference is not from this check date; no stale-price conversion"
            trial["pending"] = None
    trial["peak_equity"] = money(max(D(trial["peak_equity"]), D(trial["equity"])))
    dd = (1-D(trial["equity"])/D(trial["peak_equity"]))*100
    trial["max_drawdown_percent"] = str(max(D(trial["max_drawdown_percent"]), dd))
    trial["loss_limit_breached"] = D(trial["equity"]) < 800 or D(trial["book"]["usd"]) < 800
    last = day.isoformat() == trial["end_date"]
    if last:
        trial["status"] = "completed_unliquidated" if D(trial["book"]["eur"]) else "completed"
        trial["pending"] = None
        trial["scheduler_enabled"] = False
        trial["next_check_at"] = None
    else:
        trial["next_check_at"] = datetime.combine(day+timedelta(days=1),time(17,30),ZONE).isoformat()
    trial["last_check_at"] = at
    daily = dict(id=key, trial_id=trial["id"], date=day.isoformat(), checked_at=at, status=status, reason=reason,
        equity=trial["equity"], daily_pnl=money(D(trial["equity"])-D(before)), net_pnl=money(D(trial["equity"])-1000),
        usd=trial["book"]["usd"], eur=trial["book"]["eur"], mark=trial["mark"], observation_date=trial["last_observation"],
        valuation="current_reference" if status=="observed" else "last_known_reference; not refreshed", decision=decision,
        fill_id=fill["id"] if fill else None, forecast_id=forecast, snapshot_id=trial["snapshot_id"],
        loss_limit_breached=trial["loss_limit_breached"], max_drawdown_percent=trial["max_drawdown_percent"])
    tx.put("paper_day", daily, immutable=True)
    tx.put("paper_trial", trial)
    tx.audit("PaperDailyCheck",dict(trial_id=trial["id"],date=daily["date"],status=status,equity=daily["equity"],decision=decision))
    return daily


def run_due(settings, at=None, fetch=None, job_id=None, fence=None):
    explicit_at = at is not None
    at = at or now()
    store = Store(settings.database_url)
    try:
        with store.transaction(WORKSPACE) as tx:
            trials = tx.list("paper_trial")
            if not trials: return dict(status="not_started")
            trial = trials[0]
            if trial.get("execution_mode")=="intraday":
                return dict(status=trial["status"],reason="Intraday mandate: daily ECB conversions disabled; broker data and live session controls required")
            if not trial["scheduler_enabled"] or not trial["next_check_at"]: return dict(status=trial["status"])
            if instant(at) < instant(trial["next_check_at"]): return dict(status="not_due", next_check_at=trial["next_check_at"])
            # Permissions are enforced again before publication in the same daily transaction.
        error, row = None, None
        try:
            refresh(store, WORKSPACE, settings.storage, fetch=fetch)
            with store.transaction(WORKSPACE) as tx:
                state = tx.get("price_refresh_state", ECB)
                row = next(dataset(tx,k) for k in state["dataset_ids"] if tx.get("price_dataset",k)["symbol"]=="EUR/USD")
        except Exception as exc:
            error = getattr(exc,"detail","ECB price refresh unavailable; no conversion permitted")
        if not explicit_at: at = now()  # Decision follows actual source receipt, not request start.
        with store.transaction(WORKSPACE) as tx:
            trial = tx.get("paper_trial",trial["id"])
            if job_id:
                job=tx.get("job",job_id)
                if job["fence"]!=fence: raise DomainError("JOB_LEASE_LOST","Paper check lease changed")
                if job["cancel_requested"]: return dict(status="cancelled")
            if not trial["scheduler_enabled"]: return dict(status=trial["status"])
            # Block derived work when rights were revoked, while retaining an operational failure record.
            try: require(tx, ECB, ["storage","analysis","model_processing","display"])
            except DomainError: row, error = None, "Source permissions revoked; no model, mark update or conversion"
            results = []
            while trial["next_check_at"] and instant(trial["next_check_at"]) <= instant(at):
                day = instant(trial["next_check_at"]).astimezone(ZONE).date()
                results.append(check_day(tx,trial,day,row=row,error=error,at=at))
            return dict(status=trial["status"], days_recorded=len(results), last_day=results[-1] if results else None)
    finally: store.close()


def view(tx):
    trials = tx.list("paper_trial")
    if not trials: return dict(trial=None, days=[], fills=[], journal=[])
    trial = trials[0]
    require(tx, trial["source_id"], ["analysis","display"])
    days = [d for d in tx.list("paper_day") if d["trial_id"]==trial["id"]]
    return dict(trial=trial, days=days, fills=[f for f in tx.list("paper_fill") if f["trial_id"]==trial["id"]],
        journal=[j for j in tx.list("paper_journal") if j["trial_id"]==trial["id"]],
        summary=dict(completed_days=len(days), observed_days=sum(d["status"]=="observed" for d in days),
            missing_days=sum(d["status"] in {"missed_check","data_unavailable","stale_reference"} for d in days),
            net_pnl=money(D(trial["equity"])-1000), remaining_loss_budget=money(max(D(0),D(trial["equity"])-800)),
            loss_percent=str(max(D(0),(1000-D(trial["equity"]))/10))))


async def poll_loop(settings):
    while True:
        try: await asyncio.to_thread(run_due,settings)
        except Exception: pass  # Failed cycles remain due; never fabricate completion or reset capital.
        await asyncio.sleep(60)
