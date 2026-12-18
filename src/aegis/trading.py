"""One transactional execution path for fixture decisions, reservations and fills."""
from datetime import timedelta
from decimal import ROUND_HALF_EVEN
from uuid import uuid4

from .policy import D, execution_cost, instant, price_limit, quote_errors, score, sized_quantity
from .store import DomainError, digest, now

ACTIVE = {"requested", "submitting", "unknown", "accepted", "partially_filled", "cancel_pending"}


def account_create(tx, name="Research paper account", cash="10000.00"):
    if D(cash) < 0:
        raise DomainError("NEGATIVE_CASH", "Starting capital cannot be negative")
    account = tx.put("account", dict(id=str(uuid4()), name=name, currency="USD", cash=str(D(cash)),
        initial_cash=str(D(cash)), positions={}, realized="0", fees="0", halted=False,
        mandate=dict(version="pilot-v1", name_cap="0.10", portfolio_budget="0.50",
                     participation="0.001", max_quote_age=2, max_spread_bps="30", feed="sip"),
        mode="fixture", created_at=now(), reconciliation="reconciled"))
    tx.audit("PortfolioCreated", dict(account_id=account["id"], cash=account["cash"]))
    return account


def portfolio(tx, account_id):
    account = tx.get("account", account_id)
    orders = [o for o in tx.list("order") if o["account_id"] == account_id]
    reserved = sum((D(o["reserved_cash"]) for o in orders if o["status"] in ACTIVE), D(0))
    equity = sum((D(p["quantity"]) * D(p.get("mark", p["average_cost"])) for p in account["positions"].values()), D(0))
    return dict(account, reserved_cash=str(reserved), available_cash=str(D(account["cash"]) - reserved),
                equity=str(equity), nav=str(D(account["cash"]) + equity), orders=orders,
                fills=[f for f in tx.list("fill") if f["account_id"] == account_id])


def decision(tx, body):
    account = tx.get("account", body["account_id"])
    symbol = body["symbol"]
    cutoff = body["cutoff"]
    instant(cutoff)
    key = digest(dict(account=account["id"], symbol=symbol, cutoff=cutoff,
                      snapshot=body.get("snapshot_id"), strategy=body.get("strategy_version", "earnings-v1")))
    previous = tx.get("decision", key, False)
    if previous:
        if previous.get("input_hash") != digest(body):
            raise DomainError("DECISION_CONFLICT", "This frozen strategy snapshot already has a different forecast", 409)
        return previous
    position = account["positions"].get(symbol, {"quantity": "0"})
    current = int(D(position["quantity"]) > 0)
    result = score(current, body["forecast_bps"], body["uncertainty_bps"], body["cost_bps"],
                   body["exit_cost_bps"], body.get("margin_bps", "0"))
    reasons = []
    if body.get("event_available_at") and instant(body["event_available_at"]) > instant(cutoff):
        reasons.append("EVENT_AFTER_CUTOFF")
    if body.get("event_stored_at") and instant(body["event_stored_at"]) > instant(cutoff):
        reasons.append("RECEIPT_AFTER_CUTOFF")
    if body.get("model_effective_at") and instant(body["model_effective_at"]) > instant(cutoff):
        reasons.append("MODEL_NOT_EFFECTIVE")
    if not body.get("features_complete", True):
        reasons.append("MISSING_FEATURE")
    if body.get("event_age_sessions", 0) >= 5:
        result.update(target=0, action="SELL" if current else "STAY_FLAT")
    if body.get("input_mode", "fixture") == "fixture" and account["mode"] != "fixture":
        reasons.append("MODE_MISMATCH")
    if account["halted"] and result["action"] == "BUY":
        reasons.append("RISK_HALT")
    if account["reconciliation"] != "reconciled":
        reasons.append("RECONCILIATION_REQUIRED")
    if any(o["account_id"] == account["id"] and o["symbol"] == symbol and o["status"] in ACTIVE for o in tx.list("order")):
        reasons.append("OUTSTANDING_ORDER")
    if reasons:
        result.update(action="SKIP", target=current)
    row = tx.put("decision", {**body, **result, "id": key, "key": key, "input_hash":digest(body), "current_state": current,
        "reasons": reasons or ["NET_EDGE" if result["action"] in {"BUY", "SELL"} else "RETAIN_CURRENT_STATE"],
        "model_version": body.get("model_version", "reference-output-boundary"),
        "snapshot_id": body.get("snapshot_id", digest(body)), "created_at": now(), "status": "evaluated"}, immutable=True)
    tx.audit("DecisionEvaluated", dict(decision_id=key, action=row["action"], reasons=row["reasons"]))
    return row


def reserve_order(tx, decision_id, quote, proxy_quote, dispatch_at, feed="fixture", generation=1,
                  clock_healthy=True, session_open=True, trading_status="trading", max_quantity=None):
    proposal = tx.get("decision", decision_id)
    snapshot = tx.get("snapshot", proposal.get("snapshot_id", ""), False)
    if snapshot:
        feed, generation = snapshot["feed"], snapshot["generation"]
    account = tx.get("account", proposal["account_id"])
    if proposal["action"] not in {"BUY", "SELL"}:
        raise DomainError("NO_ORDER", "This decision does not request a position change", 409)
    existing = [o for o in tx.list("order") if o["decision_id"] == decision_id]
    if existing:
        return existing[0]
    errors = quote_errors(quote, dispatch_at, feed, generation, received_after=proposal["cutoff"])
    errors += quote_errors(proxy_quote, dispatch_at, feed, generation, received_after=proposal["cutoff"])
    if quote and quote.get("symbol") != proposal["symbol"]:
        errors.append("SYMBOL_MISMATCH")
    if proxy_quote and proxy_quote.get("symbol") != "SPY":
        errors.append("PROXY_MISMATCH")
    if not clock_healthy:
        errors.append("CLOCK_UNHEALTHY")
    if not session_open:
        errors.append("SESSION_CLOSED")
    if trading_status != "trading":
        errors.append("HALT_STATUS")
    if account["halted"] and proposal["action"] == "BUY":
        errors.append("RISK_HALT")
    if account["reconciliation"] != "reconciled":
        errors.append("RECONCILIATION_REQUIRED")
    if any(o["account_id"] == account["id"] and o["symbol"] == proposal["symbol"] and o["status"] in ACTIVE for o in tx.list("order")):
        errors.append("OUTSTANDING_ORDER")
    refreshed = None
    if not errors:
        cost = max(D(proposal["cost_bps"]), execution_cost(quote))
        refreshed = score(proposal["current_state"], proposal["forecast_bps"], proposal["uncertainty_bps"],
            cost, proposal["exit_cost_bps"], proposal.get("margin_bps", "0"))
        if proposal.get("event_age_sessions", 0) >= 5 and proposal["action"] == "SELL":
            refreshed["action"] = "SELL"
        if refreshed["action"] != proposal["action"]:
            errors.append("EDGE_LOST_AT_DISPATCH")
        midpoint = (D(quote["ask"]) + D(quote["bid"])) / 2
        if (D(quote["ask"]) - D(quote["bid"])) / midpoint * 10000 > D(account["mandate"]["max_spread_bps"]):
            errors.append("SPREAD_LIMIT")
    if errors:
        rejection = tx.put("risk", dict(id=str(uuid4()), decision_id=decision_id, outcome="rejected",
                                        reasons=sorted(set(errors)), created_at=now()))
        tx.audit("DecisionRejected", rejection)
        return rejection
    side = "buy" if proposal["action"] == "BUY" else "sell"
    limit = price_limit(quote, side)
    state = portfolio(tx, account["id"])
    if side == "buy":
        qty = sized_quantity(state["nav"], state["available_cash"],
            max(D(0), D(state["nav"]) * D(account["mandate"]["portfolio_budget"]) - D(state["equity"]) - D(state["reserved_cash"])),
            limit, proposal.get("median_dollar_volume", "10000000"), name_cap=account["mandate"]["name_cap"])
        if max_quantity is not None:
            qty = min(qty, int(max_quantity))
    else:
        held = int(D(account["positions"].get(proposal["symbol"], {"quantity": "0"})["quantity"]))
        reserved = sum(int(o["quantity"]) - int(o["filled_quantity"]) for o in state["orders"]
            if o["symbol"] == proposal["symbol"] and o["side"] == "sell" and o["status"] in ACTIVE)
        qty = held - reserved
    if qty <= 0:
        rejection = tx.put("risk", dict(id=str(uuid4()), decision_id=decision_id,
            outcome="rejected", reasons=["ZERO_ELIGIBLE_SIZE"], created_at=now()))
        tx.audit("DecisionRejected", rejection)
        return rejection
    order = tx.put("order", dict(id=str(uuid4()), decision_id=decision_id, account_id=account["id"],
        client_order_id="aegis-" + decision_id[:28], symbol=proposal["symbol"], side=side,
        quantity=str(qty), filled_quantity="0", limit_price=limit, time_in_force="day", status="requested",
        reserved_cash=str(D(limit) * qty + 1) if side == "buy" else "0", mode=account["mode"],
        quote_id=quote.get("id"), quote_received_at=quote["received_at"], submitted_after=dispatch_at,
        expires_at=(instant(dispatch_at) + timedelta(seconds=30)).isoformat(), broker_order_id=None,
        created_at=now(), refreshed_policy=refreshed))
    tx.put("outbox", dict(id=order["id"], type="submit_order", order_id=order["id"], state="queued", attempts=0))
    tx.audit("PaperOrderReserved", dict(order_id=order["id"], reservation=order["reserved_cash"]))
    return order


def fill(tx, order_id, fill_id, quantity, price, fee, at):
    order = tx.get("order", order_id)
    key = digest(dict(account=order["account_id"], fill_id=fill_id))
    previous = tx.get("fill", key, False)
    if previous:
        if any(D(previous[k]) != D(v) for k, v in {"quantity": quantity, "price": price, "fee": fee}.items()) or previous["order_id"] != order_id:
            raise DomainError("FILL_CONFLICT", "A fill identifier was reused with different economics", 409)
        return previous
    qty, px, fees = map(D, (quantity, price, fee))
    if qty <= 0 or qty != qty.to_integral_value() or px <= 0 or fees < 0:
        raise DomainError("INVALID_FILL", "Fills require positive whole shares, price and a nonnegative fee")
    if instant(at) <= instant(order["submitted_after"]):
        raise DomainError("FILL_CAUSALITY", "A fill must occur strictly after the dispatch snapshot")
    remaining = D(order["quantity"]) - D(order["filled_quantity"])
    if qty > remaining:
        raise DomainError("OVERFILL", "Fill quantity exceeds the outstanding logical order", 409)
    if (order["side"] == "buy" and px > D(order["limit_price"])) or (order["side"] == "sell" and px < D(order["limit_price"])):
        raise DomainError("LIMIT_VIOLATION", "An execution cannot violate its order's limit price")
    account = tx.get("account", order["account_id"])
    position = account["positions"].get(order["symbol"], dict(quantity="0", cost="0", average_cost="0", mark=str(px)))
    net = qty * px
    if order["side"] == "buy":
        if net + fees > D(account["cash"]):
            raise DomainError("INSUFFICIENT_CASH", "Fill exceeds available account cash", 409)
        account["cash"] = str(D(account["cash"]) - net - fees)
        position["cost"] = str(D(position["cost"]) + net)
        account["realized"] = str(D(account["realized"]) - fees)
        position["quantity"] = str(D(position["quantity"]) + qty)
        position["average_cost"] = str(D(position["cost"]) / D(position["quantity"]))
        postings = [("cash", -(net + fees)), ("inventory", net), ("fees", fees)]
    else:
        held = D(position["quantity"])
        if qty > held:
            raise DomainError("SHORT_FORBIDDEN", "A sell cannot exceed confirmed holdings", 409)
        basis = D(position["cost"]) * qty / held
        realized = net - fees - basis
        account["realized"] = str(D(account["realized"]) + realized)
        account["cash"] = str(D(account["cash"]) + net - fees)
        position["quantity"] = str(held - qty)
        position["cost"] = str(D(position["cost"]) - basis)
        position["average_cost"] = str(D(position["cost"]) / (held - qty)) if held > qty else "0"
        postings = [("cash", net - fees), ("inventory", -basis), ("realized_pnl", -(net - basis)), ("fees", fees)]
    position["mark"] = str(px)
    account["positions"][order["symbol"]] = position
    account["fees"] = str(D(account["fees"]) + fees)
    order["filled_quantity"] = str(D(order["filled_quantity"]) + qty)
    if D(order["filled_quantity"]) == D(order["quantity"]):
        order.update(status="filled", reserved_cash="0")
    else:
        order["reserved_cash"] = str((D(order["quantity"]) - D(order["filled_quantity"])) * D(order["limit_price"]) + 1) if order["side"] == "buy" else "0"
        if order["status"] not in {"cancelled", "expired"}:
            order["status"] = "partially_filled"
        else:
            order["reserved_cash"] = "0"
    tx.put("account", account)
    tx.put("order", order)
    row = tx.put("fill", dict(id=key, broker_fill_id=fill_id, order_id=order_id, account_id=account["id"],
        symbol=order["symbol"], side=order["side"], quantity=str(qty), price=str(px), fee=str(fees), at=at,
        mode=order["mode"], postings=[dict(account=a, amount=str(v), currency="USD") for a, v in postings]), immutable=True)
    if sum((D(p["amount"]) for p in row["postings"]), D(0)) != 0:
        raise DomainError("UNBALANCED_LEDGER", "Ledger postings do not balance", 500)
    tx.audit("PaperFillRecorded", dict(fill_id=key, order_id=order_id, quantity=str(qty), fee=str(fees)))
    return row


def halt(tx, account_id, reason, enabled=True):
    account = tx.get("account", account_id)
    account.update(halted=enabled, halt_reason=reason)
    tx.put("account", account)
    if enabled:
        for order in tx.list("order"):
            if order["account_id"] == account_id and order["side"] == "buy" and order["status"] in ACTIVE:
                order["status"] = "cancel_pending"
                tx.put("order", order)
    tx.audit("RiskHaltActivated" if enabled else "RiskHaltReleased", dict(account_id=account_id, reason=reason))
    return account
