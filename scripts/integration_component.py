"""Fixed offline exercises run only by the local AEGIS adapter. Not an OS sandbox."""
import json
from pathlib import Path
import re
import socket
import sys


def denied(*args, **kwargs):
    raise PermissionError("Network is disabled for this component exercise")


socket.socket.connect = denied
socket.socket.connect_ex = denied
socket.create_connection = denied
name, checkout = sys.argv[1], Path(sys.argv[2])


def run():
    if name == "TradingAgents":
        from tradingagents.default_config import DEFAULT_CONFIG
        from tradingagents.graph.trading_graph import TradingAgentsGraph
        return {"operation": "Research graph import and default configuration", "graph": TradingAgentsGraph.__name__,
                "provider": DEFAULT_CONFIG.get("llm_provider"), "external_research": "not_run"}
    if name == "OpenBB":
        from openbb import obb
        namespaces = [n for n in ["equity", "derivatives", "crypto", "currency", "economy", "fixedincome"] if hasattr(obb, n)]
        return {"operation": "Load installed provider routing", "namespaces": namespaces, "market_requests": 0}
    if name == "qlib":
        import pandas as pd
        from qlib.contrib.evaluate import risk_analysis
        result = risk_analysis(pd.Series([.01, -.02, .015, -.005, .008]), N=252, freq=None, mode="product")
        return {"operation": "Synthetic compounded-return risk analysis", "observations": 5,
                "metrics": {str(k): str(v) for k, v in result["risk"].items()}}
    if name == "ai-hedge-fund":
        from hedge_fund.models import Signal, QuantSignals
        signal = Signal(model_name="aegis-synthetic", ticker="SYNTHETIC", date="2026-01-01", value=.25,
                        reasoning="Fixture contract validation; no investment recommendation", horizon_days=5)
        result = QuantSignals(ticker=signal.ticker, date=signal.date, signals={signal.model_name: signal})
        return {"operation": "Validate upstream signal envelope", "signals": result.model_dump(), "model_execution": "not_run"}
    if name == "freqtrade":
        import pandas as pd
        from freqtrade.data.metrics import calculate_max_drawdown
        data = pd.DataFrame({"close_date": pd.date_range("2026-01-01", periods=5, tz="UTC"), "profit_abs": [100, -200, 150, -50, 80]})
        result = calculate_max_drawdown(data, starting_balance=10000)
        return {"operation": "Synthetic trade drawdown evaluation", "drawdown_abs": str(result.drawdown_abs),
                "relative_drawdown": str(result.relative_account_drawdown), "trades": 5}
    if name == "RD-Agent":
        from rdagent.core.proposal import Hypothesis
        item = Hypothesis("Synthetic fixture hypothesis", "Adapter exercise", "Fixture", "No market observations", "Contract check", "Not evaluated")
        return {"operation": "Construct upstream research hypothesis", "hypothesis": item.hypothesis, "experiment_execution": "not_run"}
    if name == "nautilus_trader":
        import nautilus_trader
        from nautilus_trader.model import Price, Quantity
        return {"operation": "Native instrument precision exercise", "version": nautilus_trader.__version__,
                "price": str(Price.from_str("101.25")), "quantity": str(Quantity.from_str("2.000"))}
    if name == "lse-data":
        from lse.client import Tick
        from lse.data3 import MARKETS
        tick = Tick("SYNTHETIC", 100.0, timestamp="2026-01-01T12:00:00Z", replay=True)
        return {"operation": "Decode replay tick and read SDK market catalogue", "event_time": tick.datetime.isoformat(),
                "sdk_markets": list(MARKETS), "coverage": "SDK declarations only; provider access unverified"}
    if name == "chronos-forecasting":
        import torch
        from chronos.chronos import ChronosConfig, MeanScaleUniformBins
        config = ChronosConfig("MeanScaleUniformBins", {}, 16, 2, 4096, 2, 0, 1, True, "seq2seq", 1, 1.0, 50, 1.0)
        tokenizer = MeanScaleUniformBins(-15.0, 15.0, config)
        tokens, mask, scale = tokenizer.context_input_transform(torch.tensor([[100., 101., 99., 102.]]))
        return {"operation": "Tokenize synthetic time series with upstream Chronos", "token_count": tokens.numel(),
                "scale": str(scale.item()), "valid_tokens": int(mask.sum()), "forecast": "not_run; pretrained weights required"}
    if name == "awesome-systematic-trading":
        text = (checkout / "README.md").read_text(encoding="utf-8")
        links = [{"title": title[:200], "url": url} for title, url in re.findall(r"\[([^\]\n]+)\]\((https://[^\s)]+)\)", text)]
        return {"operation": "Index upstream research references", "reference_count": len(links), "references": links[:30],
                "evidence_status": "Unreviewed references; no endorsement or data-use rights inferred"}
    raise ValueError("Unknown integration")


if __name__ == "__main__":
    print("AEGIS_RESULT=" + json.dumps(run(), allow_nan=False))
