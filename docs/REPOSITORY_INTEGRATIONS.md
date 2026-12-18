# Upstream repository workbench

The user confirmed all ten repositories on 5 December 2026. Each remains in its existing sibling checkout and separate dependency environment. AEGIS calls an allowlisted, fixed component exercise in that environment and persists the result, Git revision and licence-file hash. These are component integrations, not ten complete trading systems connected to customer accounts.

Open **Integrations** in the local app. Inspect saved outputs or select **Exercise all repositories**. The API is authenticated under the same local workspace as other AEGIS operations. Jobs and audit entries survive restart; idempotency keys prevent duplicate job creation. No browser credential or broker key is passed to a repository process.

| Repository | Exercised operation | Remaining end-to-end workflow |
| --- | --- | --- |
| TradingAgents | Research graph import and default configuration | Connect local model configuration to graph, entitled source tools, bounded research evaluation |
| OpenBB | Load installed cross-asset router namespaces | Provider-specific entitled data acquisition and AEGIS provenance mapping |
| qlib | Actual compounded-return risk statistics on five synthetic returns | Point-in-time dataset, training/backtest benchmark and promotion evaluation |
| ai-hedge-fund | Validate upstream Signal/QuantSignals envelopes | Local model protocol adapter, supplied datasets, signal/risk workflow evaluation |
| freqtrade | Actual max-drawdown calculation on synthetic trade P&L | Historical exchange data and selected strategy backtesting; no bot dispatch connected |
| RD-Agent | Construct upstream research Hypothesis | Local model configuration, dataset and isolated experiment executor |
| nautilus_trader | Native Price/Quantity precision exercise | Instrument/event adapters and full event-driven simulation |
| lse-data | Decode timestamped replay Tick and read SDK market declarations | Provider key, account rights, verified subscriptions and raw-event mapping |
| chronos-forecasting | Actual upstream tokenizer transformation | Download/version pretrained weights; forecast/evaluate entitled time series |
| awesome-systematic-trading | Index local README HTTPS research links | Review linked sources individually; the catalogue is not executable trading software |

All ten operations passed through the persistent worker on 5 December. Installed dependency checks from the original setup remain in the parent `.local/repository-setup`; no incompatible dependencies were merged into AEGIS.

```powershell
.\.venv\Scripts\python.exe scripts\exercise_integrations.py
# Or select specific registered names:
.\.venv\Scripts\python.exe scripts\exercise_integrations.py qlib freqtrade
```

The fixed child script denies Python socket connections, receives an explicit non-secret environment, uses a temporary home/cwd, and has a 90-second subprocess timeout. It does not run arbitrary commands or user strategies. This is a local execution boundary, **not an OS sandbox**: production model/code execution still requires containers or equivalent account/network isolation. The two-process limit applies within one local worker process, not across a hosted cluster. Raw upstream logs are not exposed by the API.

Upstream licence labels are displayed from the reviewed checkout and licence hashes retained. Original notices remain in each checkout. This does not resolve redistribution obligations or grant data/model rights. The installed Nautilus wheel is a separate official build; the component report includes its actual version alongside the source checkout revision. A source revision alone does not assert source/wheel equivalence.
