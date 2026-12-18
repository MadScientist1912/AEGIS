<p align="center">
  <img src="apps/web/public/aegis-logo.svg" width="320" alt="AEGIS">
</p>

# AEGIS

AEGIS is a local financial research workspace for exploring market history, testing trading ideas and tracing a decision back to its evidence. It pairs a Next.js dashboard with a Python API and a local database.

You can start with the built-in synthetic portfolio and company records without a broker account, an AI model or API keys. For historical FX research, the app can fetch eight daily euro reference-rate series from the European Central Bank.

**Current release · 0.2.0** runs on a single owner's computer. Simulated orders use a local broker emulator. The intraday scanner reports `ABSTAIN` until the required market data and execution checks are available. [Build status](docs/BUILD_STATE.md) · [Quick start](#quick-start) · [First walkthrough](#first-walkthrough)

## What you can explore

| Question | Where to look | What you'll see |
| --- | --- | --- |
| How did a currency pair move? | **Day trading** | A watchlist, selectable price ranges and the observations behind each chart. |
| How reliable was a projection? | **Charts → AEGIS forecasts & signals** | Historical prices, a projected range, holdout errors and simulated buy/sell markers. |
| What changed after a policy amendment? | **Company memory** | Two synthetic desks, versioned policies, exposure calculations and the records used at a selected time. |
| How does a strategy handle costs? | **Strategy lab** | Hypotheses, chronological validation, simulated costs and reasons a strategy failed a check. |
| What did the system know at the time? | **Memory**, **Investigations** and **Audit trail** | Original and revised records, citations, receipt times and a history of actions. |
| Do the simulated trades reconcile? | **Overview** and **Portfolio** | Orders, fills, fees, positions and the resulting cash balance. |

## Quick start

Use **Python 3.12**, **Node.js 22.15 or later** with npm, and Git. Run the commands from a new checkout. The default configuration creates a SQLite database and a local owner token in `var/` on first startup.

```sh
git clone https://github.com/MadScientist1912/AEGIS.git
cd AEGIS
```

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
npm --prefix apps/web ci
.\Start-Aegis.ps1 -Build
```

Open [the workspace](http://127.0.0.1:3140/) or [the API documentation](http://127.0.0.1:8765/docs). Use `.\Stop-Aegis.ps1` to stop both services. On subsequent starts, run `.\Start-Aegis.ps1` and add `-Build` after changing the web app.

### macOS and Linux

In the first terminal, install the dependencies and start the API.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
npm --prefix apps/web ci
npm --prefix apps/web run build
.venv/bin/python -m aegis.cli serve --port 8765
```

In a second terminal, run this command from the repository root.

```sh
npm --prefix apps/web start
```

Open [the workspace](http://127.0.0.1:3140/) and use Ctrl+C in each terminal to stop the services. The optional upstream component exercises use Windows Python environment paths.

## First walkthrough

1. **Reconcile a trade.** Open **Overview → Run fixture replay**, then **Portfolio**. The synthetic account starts at $10,000. The simulation buys ten shares in two fills, sells them in one fill and charges $2 in fees. Expect **$10,007.40** in final cash and zero shares. This fixed example checks accounting and recovery after a duplicate fill notification.
2. **Trace a revision.** Open **Company memory → Sample archive → Sync sample archive**. Compare Rates and Credit. Apply the Rates amendment and move the time cutoff. **Source history** uses publication time. **Known to this installation** also checks when AEGIS indexed the record.
3. **Explore historical FX prices.** With an internet connection, open **Charts → AEGIS forecasts & signals → Refresh free ECB history**. Choose EUR/USD, set a horizon and select **Generate forecast & signals**. Compare the projected range with the held-out errors. Use **Day trading → View data** to inspect individual observations.

Press **Ctrl+K** or **Cmd+K** to search views. The **?** button reopens the guided tour.

## Interpreting results

AEGIS tests statistical price models in chronological order. It selects a candidate on validation data, estimates an error range on a separate calibration period and scores the result on a later holdout. A forecast horizon counts future observations. Buy and sell markers represent historical simulations. [Forecast method](docs/PRICE_FORECASTS.md)

The **intraday paper trial** has a separate $1,000 starting balance, a $200 cumulative loss trigger, zero locked cash and a profit objective above $300. The objective is experimental. Price gaps and execution costs can take equity below the $800 trigger. A fresh checkout starts without the original installation's trial history.

The scanner checks only configured, permitted inputs. Daily ECB rates support historical analysis. TradingView provides external charts. Angel One supports historical candle requests and Trading 212 provides instrument metadata. Intraday simulation requires a verified live feed, session checks and currency valuation. Options strategies also need contract pricing and simulation. [Intraday setup](docs/DAY_TRADING_SETUP.md) · [Strategy lab](docs/STRATEGY_LAB.md)

## Optional setup

- **Local AI.** Start Ollama on `127.0.0.1:11434` and run `ollama pull qwen3:4b`. Open **Integrations → Exercise local research**. Ollama can interpret evidence and propose hypotheses. The statistical models calculate the price projections. [Local AI](docs/LOCAL_AI.md)
- **Data sources.** Use [the local configuration template](.env.local.example) to create a private `.env` at the repository root. Set only the fields you need, restart AEGIS and check **Sources** for data-use permissions and freshness. [Source catalogue](docs/FINANCIAL_BRAIN.md)
- **Research repositories.** The Integrations view checks for ten optional sibling checkouts, including TradingAgents, OpenBB, Qlib and Chronos. Each runs a specific component exercise in its own environment. The main installation works independently of these checkouts. [Integration scope and prerequisites](docs/REPOSITORY_INTEGRATIONS.md)

## Development and verification

Run these commands from the repository root with the virtual environment activated.

```sh
python -m pytest
python -m aegis.cli doctor
npm --prefix apps/web run typecheck
npm --prefix apps/web run build
```

For the browser walkthrough tests, start the workspace, refresh the ECB history and install Playwright Chromium from `apps/web` with `npx playwright install chromium`. Run `npm run test:tour` there. For local web development, use `npm --prefix apps/web run dev` while the API is running and port 3140 is free.

| Directory | Contents |
| --- | --- |
| [src/aegis](src/aegis) | FastAPI routes, evidence storage, forecasting, research jobs, risk controls and the simulated ledger |
| [apps/web](apps/web) | Next.js interface, charts, guided tour and server-side API proxy |
| [config](config) and [contracts](contracts) | Source definitions, configuration profiles, schemas and API contracts |
| [tests](tests) and [examples](examples) | Automated checks, synthetic datasets and example research documents |
| [docs](docs) | Implementation notes, protocols and the longer-term design |

## Local data and recovery

Keep the app on loopback. The web server reads the owner token from local storage and authenticates API requests. Keep `.env`, `var/`, account credentials, data captures and backups private. Use a data source only within the permissions granted by its provider.

For the default SQLite installation, run `python -m aegis.cli backup var/backup.zip`. Restore into an empty directory with `python -m aegis.cli restore var/backup.zip var/restored`. Backups can contain imported records and are unencrypted. [Operations and security](docs/11_OPERATIONS_AND_SECURITY.md) · [Architecture](docs/02_ARCHITECTURE.md) · [Deployment status](docs/COMMERCIAL_CONFIGURATION.md)
