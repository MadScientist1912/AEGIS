"""Deterministic score, cost, sizing, and quote eligibility. No model tools."""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_DOWN, ROUND_UP
import math

from .store import DomainError


def D(value):
    try:
        result = Decimal(str(value))
        if not result.is_finite():
            raise ValueError()
        return result
    except (InvalidOperation, ValueError, TypeError):
        raise DomainError("INVALID_DECIMAL", "A finite decimal value is required") from None


def instant(value):
    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if result.tzinfo is None:
            raise ValueError()
        return result.astimezone(timezone.utc)
    except (ValueError, TypeError):
        raise DomainError("INVALID_TIMESTAMP", "Use a timezone-aware RFC3339 timestamp") from None


def score(current, mu, uncertainty, cost, exit_cost, margin="0"):
    if current not in (0, 1):
        raise DomainError("INVALID_STATE", "The initial strategy is long or flat")
    mu, uncertainty, cost, exit_cost, margin = map(D, (mu, uncertainty, cost, exit_cost, margin))
    if min(uncertainty, cost, exit_cost, margin) < 0:
        raise DomainError("INVALID_COST", "Costs, uncertainty and margin cannot be negative")
    flat = -D(current) * cost
    long = mu - uncertainty - D(1 - current) * cost - exit_cost
    target = current
    if long > flat and current == 0 and long - flat > margin:
        target = 1
    elif flat > long and current == 1 and flat - long > margin:
        target = 0
    action = {(0, 0): "STAY_FLAT", (0, 1): "BUY", (1, 1): "HOLD", (1, 0): "SELL"}[current, target]
    return dict(score_flat=str(flat), score_long=str(long), target=target, action=action,
                advantage=str(abs(long - flat)), policy_version="net-edge-v1")


def quote_errors(quote, at, expected_feed, generation, max_age=2, received_after=None):
    errors = []
    if not quote:
        return ["MISSING_QUOTE"]
    at = instant(at)
    if quote.get("feed") != expected_feed:
        errors.append("FEED_MISMATCH")
    if quote.get("generation") != generation:
        errors.append("CONNECTION_GENERATION")
    if not quote.get("subscribed"):
        errors.append("SUBSCRIPTION_MISSING")
    bid, ask = D(quote["bid"]), D(quote["ask"])
    if bid <= 0 or ask <= bid or min(D(quote.get("bid_size", 0)), D(quote.get("ask_size", 0))) <= 0:
        errors.append("INVALID_QUOTE")
    for field in ("event_at", "received_at"):
        age = (at - instant(quote[field])).total_seconds()
        if age < 0:
            errors.append("FUTURE_QUOTE")
        elif age > max_age:
            errors.append("STALE_QUOTE")
    if received_after and instant(quote["received_at"]) <= instant(received_after):
        errors.append("NEW_QUOTE_REQUIRED")
    if quote.get("conditions"):
        errors.append("QUOTE_CONDITION")
    return sorted(set(errors))


def execution_cost(quote, fee_bps="0", slippage_bps="1"):
    midpoint = (D(quote["bid"]) + D(quote["ask"])) / 2
    return ((D(quote["ask"]) - D(quote["bid"])) / midpoint * 5000
            + D(fee_bps) + D(slippage_bps))


def sized_quantity(nav, cash, budget, price, median_dollar_volume, name_cap="0.10", participation="0.001", fee="1"):
    spending = min(D(nav) * D(name_cap), D(cash), D(budget), D(median_dollar_volume) * D(participation))
    return max(0, int(((spending - D(fee)) / D(price)).to_integral_value(rounding=ROUND_DOWN)))


def price_limit(quote, side, collar_bps="10", tick="0.01"):
    mid = (D(quote["bid"]) + D(quote["ask"])) / 2
    bound = mid * (1 + D(collar_bps) / 10000 * (1 if side == "buy" else -1))
    price = (bound / D(tick)).to_integral_value(rounding=ROUND_DOWN if side == "buy" else ROUND_UP) * D(tick)
    if (side == "buy" and price < D(quote["ask"])) or (side == "sell" and price > D(quote["bid"])):
        raise DomainError("NON_MARKETABLE_COLLAR", "The spread exceeds the allowed marketable price collar")
    return str(price)
