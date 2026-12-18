"""Constrained AI strategy proposals, chronological evaluation and research-only signals."""
from datetime import datetime, timedelta, timezone
from decimal import ROUND_DOWN
import math
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .memory import source_allowed
from .policy import D, instant
from .store import DomainError, digest, now

VERSION = "strategy-lab-v1"
OPTIONS_TEMPLATES = {
    "bull_call_debit_spread": "Buy the lower-strike call and sell the higher-strike call, with the same underlying, expiry and equal contract quantities. Verify multiplier and settlement compatibility. No strikes or premiums are selected here.",
    "bear_put_debit_spread": "Buy the higher-strike put and sell the lower-strike put, with the same underlying, expiry and equal contract quantities. Verify multiplier and settlement compatibility. No strikes or premiums are selected here.",
    "no_options_proposal": "No options structure is proposed. Remain flat until an independently evaluated design and eligible contract data exist.",
}


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Bar(Strict):
    open_at: str
    close_at: str
    available_at: str
    open: str
    high: str
    low: str
    close: str
    volume: str


class Dataset(Strict):
    source_id: str
    symbol: str = Field(min_length=1, max_length=100, pattern=r"^[A-Z0-9_:./!\-]+$")
    asset_class: Literal["stock", "crypto"]
    quantity_step: str = "1"
    bars: list[Bar] = Field(min_length=360, max_length=5000)


class Rule(Strict):
    name: str = Field(min_length=1, max_length=80)
    family: Literal["trend", "mean_reversion"]
    fast: int = Field(ge=3, le=30)
    slow: int = Field(ge=10, le=100)
    threshold_bps: int = Field(ge=0, le=300)
    thesis: str = Field(min_length=10, max_length=1200)
    falsification: str = Field(min_length=10, max_length=1200)

    @model_validator(mode="after")
    def window_order(self):
        if self.fast >= self.slow:
            raise ValueError("Fast window must be shorter than slow window")
        return self


class Design(Strict):
    research_summary: str = Field(min_length=10, max_length=2000)
    evidence_ids: list[str] = Field(min_length=1, max_length=10)
    candidates: list[Rule] = Field(min_length=1, max_length=3)
    options_structure: Literal["bull_call_debit_spread", "bear_put_debit_spread", "no_options_proposal"]
    options_thesis: str = Field(min_length=10, max_length=1200)


class ResearchRequest(Strict):
    objective: str = Field(default="Design and falsify a cost-aware directional strategy and assess a defined-risk options alternative.", min_length=10, max_length=2000)
    dataset_id: str | None = None
    one_way_cost_bps: str = "10"


def check_rights(tx, source_id, model=False, display=False):
    uses = ["analysis", "storage"] + (["model_processing"] if model else []) + (["display"] if display else [])
    if not all(source_allowed(tx, source_id, use) for use in uses):
        raise DomainError("SOURCE_RIGHTS", "Dataset source permissions do not cover this operation", 403)


def validate_bars(bars):
    previous = None
    for bar in bars:
        opened, closed, available = (instant(bar[k]) for k in ["open_at", "close_at", "available_at"])
        if not opened < closed <= available or available > instant(now()):
            raise DomainError("INVALID_BAR_TIME", "Require open < close <= available, with no future availability")
        if previous and (opened <= previous[0] or previous[1] > opened):
            raise DomainError("UNALIGNED_BARS", "Bars must be chronological and available before the next bar opens")
        o, h, l, c, volume = (D(bar[k]) for k in ["open", "high", "low", "close", "volume"])
        if min(o, h, l, c) <= 0 or volume < 0 or not l <= min(o, c) <= max(o, c) <= h:
            raise DomainError("INVALID_BAR", "Positive OHLC prices, a valid high/low range and nonnegative volume are required")
        previous = (closed, available)


def import_dataset(tx, body):
    check_rights(tx, body["source_id"])
    if tx.get("source",body["source_id"]).get("transport") == "fixture":
        raise DomainError("INVALID_DATASET_SOURCE", "Use an entitled import source; the built-in fixture source cannot authorise imported market data")
    validate_bars(body["bars"])
    if not 0 < D(body["quantity_step"]) <= 1:
        raise DomainError("INVALID_QUANTITY_STEP", "Provide a positive research quantity step no greater than one")
    record = dict(id=str(uuid4()), **body, created_at=now(), data_mode="imported_historical_reconstruction",
                  data_hash=digest(body), source_version=tx.get("source", body["source_id"])["version"])
    tx.put("strategy_dataset", record, immutable=True)
    tx.audit("StrategyDatasetImported", dict(dataset_id=record["id"], data_hash=record["data_hash"], source_id=record["source_id"]))
    return {k:v for k,v in record.items() if k != "bars"} | {"bar_count":len(record["bars"])}


def fixture_dataset(tx):
    source = next(s for s in tx.list("source") if s.get("slug") == "synthetic")
    bars = []
    start = datetime(2024, 1, 1, 9, tzinfo=timezone.utc)
    previous = 100.
    for i in range(420):
        close = 100 + i * .015 + 7 * math.sin(i / 12) + 1.3 * math.sin(i / 3)
        opened = previous + .2 * math.sin(i)
        at = start + timedelta(days=i)
        bars.append(dict(open_at=at.isoformat(), close_at=(at + timedelta(hours=7)).isoformat(),
            available_at=(at + timedelta(hours=7, seconds=1)).isoformat(), open=f"{opened:.4f}",
            high=f"{max(opened,close)+.5:.4f}", low=f"{min(opened,close)-.5:.4f}", close=f"{close:.4f}", volume="100000"))
        previous = close
    return dict(id="synthetic-bars-v1", source_id=source["id"], symbol="SYNTHETIC", asset_class="stock", bars=bars,
                data_mode="synthetic", data_hash=digest(bars), source_version=source["version"])


def evidence_packet(dataset, train_end):
    bars = dataset["bars"][:train_end]
    closes = [D(b["close"]) for b in bars]
    moves = [float(closes[i]/closes[i-1]-1) for i in range(1,len(closes))]
    mean = sum(moves)/len(moves)
    return dict(id=dataset["id"], symbol=dataset["symbol"], data_mode=dataset["data_mode"],
        scope="Training window only; validation and holdout are withheld", observations=len(bars),
        start=bars[0]["close_at"], end=bars[-1]["close_at"],
        price_change_percent=str((closes[-1]/closes[0]-1)*100),
        mean_bar_return=str(mean), bar_return_std=str(math.sqrt(sum((r-mean)**2 for r in moves)/len(moves))))


def target(rule, closes, index, held):
    if index + 1 < rule.slow:
        return held
    fast = sum(closes[index-rule.fast+1:index+1])/rule.fast
    slow = sum(closes[index-rule.slow+1:index+1])/rule.slow
    gap = (fast/slow-1)*10000
    if rule.family == "trend":
        return 1 if gap > rule.threshold_bps else 0 if gap < -rule.threshold_bps else held
    return 1 if gap < -rule.threshold_bps else 0 if gap >= 0 else held


def simulate(bars, rule, start, end, cost_bps="10", benchmark=False, quantity_step="1"):
    """Signal on a mature close, fill at the following bar open. Long/flat cash sleeve."""
    cash, shares, peak, worst = D("10000"), D(0), D("10000"), D(0)
    cost = D(cost_bps)/10000
    step = D(quantity_step)
    closes = [D(b["close"]) for b in bars]
    fills, curve = [], []
    for i in range(start, end):
        desired = 1 if benchmark else target(rule, closes, i-1, int(shares > 0))
        price = D(bars[i]["open"])
        if desired and not shares:
            # A fixed ten-percent research sleeve; whole units, no leverage, no shorting.
            shares = ((cash*D("0.10"))/(price*(1+cost))/step).to_integral_value(rounding=ROUND_DOWN)*step
            if shares:
                cash -= shares*price*(1+cost)
                fills.append(dict(side="BUY", at=bars[i]["open_at"], price=str(price), quantity=str(shares), cost=str(shares*price*cost)))
        elif not desired and shares:
            cash += shares*price*(1-cost)
            fills.append(dict(side="SELL", at=bars[i]["open_at"], price=str(price), quantity=str(shares), cost=str(shares*price*cost)))
            shares = D(0)
        nav = cash+shares*closes[i]
        peak = max(peak,nav)
        worst = max(worst,(peak-nav)/peak)
        curve.append(dict(at=bars[i]["close_at"], nav=str(nav.quantize(D(".01")))))
    # Reserve the cost of closing the terminal holding so open positions don't hide exit costs.
    terminal = cash+shares*closes[end-1]*(1-cost)
    desired = target(rule,closes,end-1,int(shares>0)) if rule else 1
    action = "BUY" if desired and not shares else "SELL" if not desired and shares else "HOLD" if shares else "STAY_FLAT"
    return dict(net_return_percent=str(((terminal/10000-1)*100).quantize(D(".0001"))),
        max_drawdown_percent=str((worst*100).quantize(D(".0001"))), fills=fills,
        closed_trades=sum(f["side"]=="SELL" for f in fills), final_cash=str(cash), open_quantity=str(shares),
        terminal_exit_cost_reserved=str(shares*closes[end-1]*cost), curve=curve, next_action=action)


def evaluate(dataset, design, cost_bps):
    bars = dataset["bars"]
    n = len(bars)
    train_end, validation_end = int(n*.6), int(n*.8)
    step = dataset.get("quantity_step","1")
    validate_bars(bars)
    validation = []
    for rule in design.candidates:
        result = simulate(bars,rule,train_end,validation_end,cost_bps,quantity_step=step)
        reasons = []
        if result["closed_trades"] < 2: reasons.append("Fewer than two completed validation trades")
        if D(result["net_return_percent"]) <= 0: reasons.append("Nonpositive validation return after costs")
        if D(result["max_drawdown_percent"]) > 5: reasons.append("Validation drawdown exceeds the research threshold")
        validation.append(dict(rule=rule.model_dump(), metrics=result, rejection_reasons=reasons))
    eligible = [c for c in validation if not c["rejection_reasons"]]
    selected = max(eligible,key=lambda c:D(c["metrics"]["net_return_percent"])) if eligible else None
    tested = simulate(bars,Rule(**selected["rule"]),validation_end,n,cost_bps,quantity_step=step) if selected else None
    stressed = simulate(bars,Rule(**selected["rule"]),validation_end,n,str(D(cost_bps)*2),quantity_step=step) if selected else None
    baseline = simulate(bars,None,validation_end,n,cost_bps,benchmark=True,quantity_step=step)
    rejection = []
    if not selected:
        rejection.append("No candidate passed the validation gates")
    else:
        if tested["closed_trades"] < 2: rejection.append("Fewer than two completed holdout trades")
        if D(tested["net_return_percent"]) <= 0: rejection.append("Nonpositive held-out return after costs")
        if D(tested["net_return_percent"]) <= D(baseline["net_return_percent"]): rejection.append("Did not outperform the same-sleeve buy/hold baseline")
        if D(stressed["net_return_percent"]) <= 0: rejection.append("Nonpositive holdout return at double costs")
        if D(tested["max_drawdown_percent"]) > 5: rejection.append("Holdout drawdown exceeds the research threshold")
    return dict(protocol_version=VERSION, selection="Validation net return, subject to predeclared trade-count/drawdown gates; holdout never selects the winner",
        windows=dict(training_end=bars[train_end-1]["close_at"], validation_start=bars[train_end]["open_at"],
            validation_end=bars[validation_end-1]["close_at"], holdout_start=bars[validation_end]["open_at"], holdout_end=bars[-1]["close_at"]),
        counts=dict(training=train_end,validation=validation_end-train_end,holdout=n-validation_end),
        candidates=validation, selected_rule=selected["rule"] if selected else None, holdout=tested, double_cost_holdout=stressed,
        verdict="rejected" if rejection else "candidate_for_further_testing", rejection_reasons=rejection,
        buy_hold_baseline=baseline, signal=dict(action=tested["next_action"] if tested and not rejection else "ABSTAIN",
            raw_rule_action=tested["next_action"] if tested else None, as_of=bars[-1]["close_at"],
            status="historical_research_only", live_action="ABSTAIN", reason="No validated live data/mandate; this experiment is not promoted"),
        options=dict(structure=design.options_structure, thesis=design.options_thesis, status="unpriced_hypothesis", action="ABSTAIN",
            canonical_construction=OPTIONS_TEMPLATES[design.options_structure], template_version="options-structure-v1",
            model_rationale_review="unreviewed; never use model prose as contract construction instructions",
            missing=["Entitled historical and current contract chains", "Expiry/strike/lot and settlement metadata", "Two-sided quotes and spread costs", "Implied volatility and Greeks", "Assignment/exercise and multi-leg execution checks"]),
        assumptions=["Single cash-equity/spot sleeve at ten percent of cash; quantity increment "+str(step)+"; long or flat", "Next-bar-open fills with explicit proportional costs; no market impact model", "Terminal exit cost reserved; no financing, dividends, splits or tax model"],
        limitations=["Synthetic tests establish mechanics, not an investment edge" if dataset["data_mode"]=="synthetic" else "Imported archive is a reconstructed history, not operational first-receipt replay",
                    "One chronological split; no nested walk-forward, universe, survivorship or multiple-testing correction", "No options backtest or futures/forex contract simulator in this version"], promotion="not_approved")


def run_research(dataset, request, propose=None):
    from .local_ai import propose_strategy
    check_cost = D(request["one_way_cost_bps"])
    if not 0 < check_cost <= 100:
        raise DomainError("INVALID_COST", "Use a positive one-way research cost up to 100 bp")
    validate_bars(dataset["bars"])
    packet = evidence_packet(dataset,int(len(dataset["bars"])*.6))
    proposed, model = (propose or propose_strategy)(request["objective"],packet)
    design = Design.model_validate(proposed)
    if set(design.evidence_ids) != {dataset["id"]}:
        raise DomainError("INVALID_MODEL_CITATIONS", "Strategy design must cite only its supplied training evidence")
    return dict(id=str(uuid4()), created_at=now(), objective=request["objective"], dataset_id=dataset["id"],
        source_id=dataset["source_id"], source_version=dataset["source_version"], symbol=dataset["symbol"],
        data_mode=dataset["data_mode"], data_hash=dataset["data_hash"], training_packet=packet,
        protocol_version=VERSION, model=model, model_output_review_status="unreviewed_hypotheses", design=design.model_dump(), design_hash=digest(design.model_dump()),
        costs=dict(one_way_bps=str(check_cost)), evaluation=evaluate(dataset,design,str(check_cost)))
