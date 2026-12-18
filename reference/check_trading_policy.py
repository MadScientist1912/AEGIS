"""Offline arithmetic reference for AEGIS v3.1. Inputs are synthetic forecasts in bp."""
from decimal import Decimal
from pathlib import Path
import json


def transition(current, forecast, uncertainty, change_cost, exit_cost, switch_margin):
    if current not in (0, 1):
        raise ValueError("Position state must be flat or long")
    values = [Decimal(str(v)) for v in (forecast, uncertainty, change_cost, exit_cost, switch_margin)]
    if any(not v.is_finite() for v in values) or min(values[1:]) < 0:
        raise ValueError("Invalid forecast, cost, allowance or margin")
    mu, allowance, cost, exit_allowance, margin = values
    flat = -current * cost
    long = mu - allowance - (1 - current) * cost - exit_allowance
    advantage = long - flat if current == 0 else flat - long
    target = 1 - current if advantage > margin else current
    action = {(0, 0): "STAY_FLAT", (0, 1): "BUY", (1, 1): "HOLD", (1, 0): "SELL"}[current, target]
    return [str(flat.copy_abs()) if flat == 0 else str(flat), str(long), action]


if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1] / "examples/trading_policy_cases.json"
    cases = json.loads(path.read_text())
    for case in cases:
        got = transition(*case["input"])
        if got != case["expected"]:
            raise SystemExit(f"{case['name']}: expected {case['expected']}, got {got}")
        print(f"{case['name']}: {got[-1]}")
    print(f"{len(cases)} synthetic policy cases passed")
