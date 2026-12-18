# AEGIS build state

## Standalone checkout — 18 December 2026

A clean Windows checkout initially failed the document integrity check because Git converted the sample files to CRLF. The repository now preserves LF endings. Both SHA-256 digests matched and the synthetic replay closed in cash at USD 10,007.40 after USD 2.00 in fees. All 132 Python tests passed with six dependency warnings. The web dependency install, TypeScript check and production build passed. The [quick start](../README.md#quick-start) covers local setup without broker credentials.

The next local check is to start the dashboard and follow the [first walkthrough](../README.md#first-walkthrough). Live execution remains disabled.

## Workspace identity and first-use guide • 7 December 2026

The AEGIS signature combines a faceted silver A with upright inscriptional capitals on royal-blue enamel. The hallmark and wordmark share a rising crossbar. The desktop sidebar uses the full signature. The phone header and workspace guide use the SVG’s wordmark view for legibility at small sizes. The browser tab uses the hallmark. The master artwork is available in [SVG](../apps/web/public/aegis-logo.svg) and as a [1408 × 472 PNG](../apps/web/public/aegis-logo.png).

Day trading has a responsive wireframe header, expandable account figures and a direct link to forecasts and historical signals. The currency selector and watchlist control the same price chart. The header artwork is decorative. Displayed prices come from the stored dataset.

The guide opens on a first visit, follows the selected view and remembers completion or dismissal in browser storage. The question mark and sidebar guide reopen it. The tour preserves the current route, returns keyboard focus and respects reduced motion. Its steps use the existing page without issuing API writes. The application still uses a local owner preview, so guide preferences are specific to the browser profile.

The production build passed. Chromium verified skip, completion, replay, keyboard focus and Escape, direct entry on Sources, both themes, account details and chart selection. The responsive checks covered 1440-, 390- and 320-pixel widths, including a failed account request and recovery using Try again. To repeat the checks, run `npm run test:tour` from `apps/web` against the running preview with Playwright Chromium installed, or set `AEGIS_BROWSER_EXECUTABLE` to the local Chromium executable.

## Financial terminal interface • 6 December 2026

Day trading now opens a dark chart-led terminal with the paper ledger, risk controls, scanner and an interactive FX watchlist. The new authenticated watchlist route reads the latest stored ECB capture, checks current storage, display and analysis permissions, and returns at most 367 observations per series. Selecting a pair or period is read-only. The market monitor and watchlist label their historical reference basis. Normal dashboard rendering uses local artwork, fonts and data.

The shared shell groups views by function, supports Ctrl/Cmd+K navigation, retains the light theme and honours reduced-motion preferences. Sources supports search and status filtering. Company memory visualises each valued position against its permitted desk limit. The production build passed and 132 Python tests passed with six existing deprecation warnings. Chromium exercised the chart, data table, desk switching, source inspector, theme toggle and navigation at 1440-pixel desktop and 390-pixel phone widths.

## Company memory and learning • 6 December 2026

Application 0.2.0 adopts the v4.2 specification. All 48 members match the sizes and SHA-256 digests in the supplied manifest. The archive digest is `40954877bca1d5461035bd0339f923dd88b471d080665c5859b4e473b257e966`. Each replaced file matched its previous pack digest. This update added the new material in place alongside existing application code and operating documentation.

Open [Company memory](http://127.0.0.1:3140/#company-memory) for the runnable workflow. The local owner previews two desks. The direct API also accepts separate Rates and Credit identities. Only the owner can manage the sample archive. All company records are synthetic and live in a dedicated workspace in the existing database. The normal trading and public-source tools still run in the local development installation.

| Capability | Observed in the local implementation |
| --- | --- |
| Archive and recovery | A fixed 21-entry source snapshot spans seven collections. Each page commits its records and cursor together. An amendment or permission change can arrive during backfill. Replaying a command or restarting mid-page preserves history. A gap rolls back the page. Operator coverage distinguishes indexed revisions, query-only portfolio snapshots and pending events. |
| Historical desk review | At 15:00 UTC on 4 December the Rates limit was USD 80,000, down from USD 100,000 the previous day. One position was USD 6,000 over its limit, one was within its limit, one mark was stale and one was missing. The later USD 95 quote became eligible at 15:00:05 UTC. The Credit desk saw its own book. Installation-time replay at the historical cutoff abstained because the archive arrived later. |
| Source and report access | Citations open the exact policy, book or quote revision. Revocation blocks search, citations, prior saved reviews and JSON export. In the CLI restore test, a newer source tombstone blocked access through an older backup. Without the matching authoritative journal, the restored company workspace withholds desk access pending reconciliation. Existing downloaded copies remain with their recipients. |
| Forecast learning | A four-example historical fit and a six-example challenger used the same three later synthetic execution-cost observations for evaluation. Mean absolute error was 1.666667 bp and 0.634146 bp respectively. Frozen manifests contain source hashes, audience, rights versions and temporal cutoffs. Revoking training rights blocks the original study and excludes those rows from the next fit. The fitted models are research artifacts. |
| Local inference | The installed Ollama `qwen3:4b` matched the current policy citation, the over-limit positions and the uncovered positions on the Rates fixture. Measured requests took 13.22 and 4.47 seconds. The server rechecks current permissions and the input snapshot before releasing results. The deterministic desk calculation also runs with Ollama offline. |
| Browser | The production build passed TypeScript checks. Chromium exercised Rates and Credit, both evidence clocks, exact citations, saving, reopening, JSON download, model inference and the challenger comparison. Desktop and 390-pixel layouts were inspected. The company view requested only loopback resources during this run. |
| Offline Office reference | The pack's three pinned report-generator dependencies are installed in the project environment. A temporary regeneration reconciled the two scenario values across the Excel formulas and cached values, Word table and editable PowerPoint chart. The source files under `examples/institutional_packet` retain their original manifest hashes. |

The full Python suite passed 131 tests, with six dependency deprecation warnings. It includes upgrading an existing schema 1 database and reopening schema 2, concurrent permission-change checks during inference, and restoration of a backup from before a source was removed. The implemented OpenAPI contract contains 67 paths.

The new workflow makes no broker requests. The existing USD 1,000 intraday paper account reported `awaiting_intraday_feed` during verification. For a company pilot, the next inputs are an approved read-only source namespace and portfolio view, identity-to-desk and effective-permission mappings, retention and use rights, and a permitted market replay or internal relay. Institutional network isolation, production identity and connectors, licensed feeds, packaged offline delivery, and a reviewed private language adapter still require implementation or external acceptance. The fixture deployment rejects requests to start in an unimplemented institutional profile.

## Observed build — 3 December 2026

Host observed: Windows 11, Python 3.12.16, 22 logical processors and approximately 31 GB usable RAM.
No GPU execution was used or required. CPU-based synthetic model training was exercised.

**Working deliverable:** a local, runnable AEGIS workspace and the independently testable TD0
execution slice, with shared memory and research foundations. This is not a claim that all
M0–M9 requirements or external TD0 acceptance gates are complete.

The user supplied `AEGIS_v3_2_Live_Market_Data_Codex_Pack.zip`. The pack was extracted into
`aegis/` alongside the ten cloned upstream repositories. Their source was not copied into the
execution engine. AEGIS's memory, policy, risk, reservations, fill accounting and worker behavior
are first-party components.

## Running components

| Component | Implemented and exercised |
| --- | --- |
| Workspace | Next.js/React terminal, eight working views, dark/light theme, responsive layout, evidence inspector |
| API | FastAPI `/v1`, owner authorization, workspace isolation, body validation, idempotency/body conflicts, problem responses |
| Storage | Durable SQLite WAL local profile, SQLAlchemy transaction boundaries, schema 1, hash-linked audit; PostgreSQL configuration provided |
| Memory | Supplied schema validation, import preview/quarantine/commit, immutable versions, source rights before selection, conservative temporal modes |
| Captures | Bounded text capture, SHA-256 objects, atomic file replacement, exact stored version and source locator |
| Research | Saved grounded investigations, cited revision comparison and exact percentage arithmetic; no language model connected |
| Algorithm | Exact eight-case policy, matched issuer/proxy quote quality checks, new dispatch quote and spread/cost recheck |
| Execution | Stable decision/client IDs, atomic cash/share reservations, durable outbox, separate broker emulator, UNKNOWN reconciliation, partial/duplicate/cancel-race fills |
| Ledger | Decimal strings, whole shares, actual commissions, balanced postings, cost basis, realised result and current NAV |
| Emergency control | Persisted new-risk halt, working-entry cancellation request, no implied liquidation |
| Model | Real chronological Ridge fitting with training-only transforms, mature labels, conservative ten-calendar-day embargo, calibration allowance, baselines and ablation |
| Forecast | Frozen candidate coefficients/scalers used for inference; cutoff and model-effective checks; provenance to experiment and optional fixture decision |
| Operations | Durable jobs, fencing, checkpoint recovery, CLI doctor/worker, consistent SQLite backup and fresh-target restore |
| Market adapter | Read-only Alpaca stream: explicit IEX/SIP selection, auth/subscription handling, receipt/event timestamps, connection generations and reconnect gaps |
| Broker adapter | Fixed Alpaca paper host, stable client IDs, timeout-to-UNKNOWN behavior, mocked HTTP tests; no public real-order route |

## Verification evidence

The checked suite is in `tests/`. The observed result before final packaging is **56 passed**,
including a separate-process worker restart and a fresh-directory backup restore.
The latest machine-readable results are `var/pytest.xml` and `var/acceptance.json`.
The supplied reference policy's eight cases and the quote probe's offline checks were exercised separately.
Next.js production build and TypeScript compilation passed. `uv pip check` reported compatible packages.

Browser observations used the actual running web/API application at the default desktop viewport
and 390×844. Verified: ledger-derived NAV display; source revision citation; original-version
navigation; historical query selector returning the earlier value; stacked phone layout and navigation.
Final UI verification and any later test result are recorded in the local logs rather than inferred
from the existence of a screenshot or build artifact.

The final packaged instance also passed UI-driven fixture replay, actual synthetic study execution,
policy BUY-to-STAY_FLAT cost changes, a 100→90 revenue comparison with a cited −10% calculation,
mobile navigation, and keyboard Enter/Escape evidence access. The saved PowerShell launcher was
stopped and restarted successfully with its database intact. It leaves the user application running
at port 3140 independently of the temporary QA command sessions.

`var/source-manifest.json` records the SHA-256 of every application/test/lockfile and a combined
source hash for this tested build. Canonicalization sorts paths and uses compact JSON separators.

Golden fixture result: entry cash **8998.40**, final cash **10007.40**, zero ASTR shares,
net realised **7.40**, fees **2.00**, two logical orders and three distinct fills. The sell
acknowledgment was deliberately lost; the worker reconciled the original client ID without
submitting a second sell.

## Reproducible commands

See `../README.md` and `../Start-Aegis.ps1` for startup and clean installation.

```powershell
.\.venv\Scripts\python.exe -m pytest --junitxml=var/pytest.xml
.\.venv\Scripts\python.exe scripts/record_acceptance.py
.\.venv\Scripts\python.exe scripts/export_contracts.py
cd apps/web
npm run contracts
npm run build
```

The implemented OpenAPI contract is `contracts/openapi.json`. The supplied domain schema and
acceptance catalogue remain specification inputs. Generated client types must match the
implemented OpenAPI, not an unimplemented route from the catalogue.

## Explicit deviations and limits

- SQLite is the tested default so the local build runs without an external service. PostgreSQL's
  schema/transaction path and Docker configuration exist, but Docker Desktop's engine was not
  running on this machine, so PostgreSQL integration is not marked passed.
- Schema 1 uses domain-identified JSON payloads with database uniqueness, serialized transactions
  and explicit domain checks. It does not yet implement the specification's final normalized
  tables, Alembic migration history, full-text/vector indexes or Parquet/DuckDB analytical plane.
- Hosted authentication, multiple users/roles, collaboration and voice are not implemented.
  The owner-token boundary is for a loopback, single-owner application, not hostile local users.
- The grounded research baseline is deterministic. Hosted/local LLM and embedding adapters,
  broad concept catalogue, monitored investigations, relationship exploration and the broader
  M2–M5 connector/retrieval programme remain open.
- Text captures and canonical records persist; arbitrary PDFs/OCR/audio and general archive
  import are not implemented. Imported URLs are metadata and are not fetched.
- The model's synthetic training study validates a method and forecast calculations. It is not
  a market strategy backtest, a sealed financial holdout, evidence of alpha, or a promotion.
  Date-effective universe construction, corporate-action-adjusted label building, economic
  baseline returns, cost stress and independent-engine comparison remain open TR09/TR10 work.
- The simple current ledger covers USD, whole-share, long-or-flat cash equities. Multi-currency,
  settlement calendars, corporate actions and other instruments require their dedicated M6/M8 tests.
- Jobs have bounded input sizes and lease/fencing controls. General process-isolated model
  execution, hard CPU/memory budgets and a full monitor scheduler are not delivered.
- Backups are local, consistency-checked and unencrypted. Sensitive-data encryption, off-host
  retention, PostgreSQL recovery and measured production RPO/RTO remain operations work.
- The paper adapter is implemented and mock-tested. The application deliberately exposes only
  fixture dispatch. Real broker-paper lifecycle/reconciliation, execution stream fill corrections,
  account-specific mandates, live halt/clock checks and 09:35 scheduling need integration and external testing.
- The live worker leaves clock and trading status unverified; an active socket never establishes
  eligibility. There is no real-capital activation path.

## External acceptance gates still open

| Gate | Actual status | Required evidence |
| --- | --- | --- |
| TR15 entitled live quotes | Not observed; APCA credentials were absent | Explicit feed rights, issuer and proxy subscriptions/freshness in an open session |
| TR11 broker paper | Not exercised | Recorded account-specific paper mandate, adapter dispatch and execution-stream reconciliation |
| TR12 TradingView | Unverified | Matching supported account/environment and observed API-order/fill visibility |
| TR14 prospective promotion | Not started | Frozen candidate, risk mandate, forward coverage, costs and operational discrepancies |
| M9 live capital | Disabled | Separate later account-specific owner instruction and fully revalidated controls |

## Next dependency-ready work

Complete the TD0 historical data/feature pipeline and cost-aware ledger evaluation on an entitled
point-in-time dataset, then integrate the recorded paper mandate, scheduled cutoff and broker
execution stream. Credentials affect only their corresponding external acceptance gates.
Broader M1–M7 memory, graph, monitor and retrieval tasks can continue independently. Do not
mark a gate passed using a fixture or a successful import alone.

## TradingView charts and commercial direction — 3 December 2026

Added the Charts view with cross-origin TradingView embedding, symbol and interval controls, stocks/futures/options/crypto/forex selection, explicit options-contract entry, attribution, fallback links and mobile layout. Production build/TypeScript checks pass. Browser checks verified stocks (delayed badge), crypto and indicative forex rendering, malformed-input rejection, options empty state and 390px layout. The sample CME futures symbol was unavailable in the widget. Futures/options and target-exchange live coverage remain unverified. No backend tests rerun for this frontend-only change.

Commercial multi-user use is the confirmed target, not delivered deployment readiness. The local owner session is unchanged. See [commercial configuration](COMMERCIAL_CONFIGURATION.md) for owner inputs, official references and remaining hosted authentication, tenant isolation and entitlement work. This display integration does not close TR12 broker order/fill visibility.


## Global scope, repository workbench and local AI — 5 December 2026

Confirmed global market scope, free TradingView widgets, all ten upstream repositories and local Ollama. Added regional stock shortcuts across North America, India, Europe, Asia Pacific, Middle East/Africa and Latin America while retaining custom exchange-qualified symbols and explicit availability caveats. These shortcuts do not establish live exchange coverage.

Added authenticated integrations and local-AI endpoints, durable worker jobs, idempotency, saved component outputs, Git/licence provenance and a desktop/mobile workbench. All ten allowlisted upstream component exercises passed through the persistent worker. Full end-to-end research/strategy integrations remain distinct; see REPOSITORY_INTEGRATIONS.md for each actual operation and remaining workflow.

Downloaded and checksum-verified official portable Ollama 0.40.21 and Qwen3 4B. The local model is ready and a browser-triggered synthetic revenue interpretation completed with schema validation, exact citation IDs, model digest and separately calculated -10 percent change. Output remains an unreviewed interpretation, without order tools. Startup/shutdown helpers and LOCAL_AI.md document configuration. Complete upstream agent/model pipeline connections remain pending.

Validation: 63 Python tests passed (6 existing deprecation warnings); production Next.js/TypeScript build passed; generated OpenAPI includes 33 routes. Browser verified ten saved component results, local-model execution and exact citations, India region/preset selection, desktop and 390px mobile workbench layout. Hosted multi-user authentication, entitlement enforcement, full workflows, Chronos pretrained inference and external live/broker acceptance remain open.


## AI research → strategy → evaluation — 5 December 2026

User clarified the core product: AI-led market investigation, algorithm design and explained directional signals, including options-contract strategies, with Bloomberg Terminal/Palantir as ambition rather than established comparisons. Public crypto is the first real-data track only where its rights permit the intended use. See PRODUCT_DIRECTION.md for the confirmed target and measurable acceptance framework.

Delivered Strategy lab: local Ollama proposes constrained trend/mean-reversion rules and falsification narratives from a training-only evidence packet. The deterministic evaluator splits training/validation/holdout chronologically, selects before holdout, uses next-bar-open fills, a 10-percent cash sleeve, quantity increments and explicit costs, compares a buy/hold reference, stress-tests doubled costs and preserves failed candidates. Data/source/model/design hashes, split windows, fills and decision reasons are saved. Historical research action and live eligibility are separate; live remains ABSTAIN and no lab result dispatches an order. Authenticated entitled-dataset JSON import and permission checks are implemented; imported history remains labelled reconstructed.

Browser acceptance used actual local Qwen3 4B inference. It generated two candidates on the 420-observation synthetic tape. Neither passed the validation gate (insufficient completed trades; reversion also lost after costs), so no selected strategy was run on the holdout and the result correctly abstained. The saved run survived server restart. A factual model error reversed option legs in its unreviewed rationale; the original record is preserved, product construction now uses deterministic options templates, and a targeted regression verifies incorrect model prose cannot override them. Prompt advanced to strategy-designer-v2. Options remain unpriced hypotheses with missing chain/IV/Greeks/expiry/assignment inputs, not validated recommendations.

Validation: 72 Python tests passed, six existing warnings; production Next.js/TypeScript build passed; API contract contains 36 distinct paths. Desktop and 390px UI inspected, including saved rejection, fixed options construction and unreviewed-model labels. Tests cover future/late/unordered inputs, next-bar execution, holdout isolation, schema/code rejection, cost records, abstention, authenticated idempotent jobs, entitled import and rights revocation.

No restricted public crypto data was downloaded. Current Coinbase terms restrict AI-related use without consent; Binance Vision and Coin Metrics public archives use non-commercial terms, and CoinPaprika free access is personal. Documented reviewed source findings do not imply all public sources are unusable. Suitable commercial AI-data rights remain an external dependency. Full autonomous evidence gathering, additional strategy families, nested walk-forward/selection-bias controls, live signals, priced options, broker integration and hosted tenant isolation remain open. STRATEGY_LAB.md records the runnable protocol, assumptions and limits.

## Financial brain: historical memory and measured learning — 5 December 2026

Delivered the default Financial brain view and a keyless Treasury Fiscal Data connector. Observed 1,000 real Debt to the Penny records, retaining exact decimal values, response evidence, observation dates, capture times and immutable revisions. Historical dates do not imply AEGIS possessed those observations at the time. Hourly polling is enabled locally and runs only while the application is running; pause/resume, durable scheduling and idempotent refresh were verified. Sixteen source families are catalogued with official links and access/rights/setup status; only Treasury is connected by this change. See FINANCIAL_BRAIN.md for the owner resource and permission list.

Strategy experiment outcomes now enter scoped experience memory. A separate numerical Treasury challenger uses training-only scaling and fitting, validation selection and a chronological holdout against a persistence baseline. The observed challenger had lower error on this holdout, which establishes neither trading profitability nor general predictive improvement. Repeated unchanged snapshots reuse the immutable evaluation. Future forecasts can acquire one-time outcomes only from subsequently received observations; that maturity rule is tested, but no later external release has yet matured this first forecast. Foundation-model weights are unchanged and no candidate is promoted to trading.

An actual local-Ollama brief completed with cited source facts. Review caught incorrect claims about the maximum and trend. The original output is preserved. Default output now uses exact deterministic latest/min/max/change comparisons within each source/entity/metric/unit group, while model prose is collapsed and labelled unreviewed. Citation identity is not semantic verification. No model interpretation becomes a canonical financial fact.

Validation: 83 Python tests passed with six existing warnings; production Next.js/TypeScript build passed. Desktop and 390px layouts, source refresh, saved research, deterministic observations and polling controls were checked. API contracts and acceptance/source evidence were regenerated. Current service remains a local owner prototype. Global price feeds, options chains, broader retrieval, full upstream agent workflows, prospective strategy evaluation and hosted tenant isolation remain open; free chart widgets and macro observations do not supply those capabilities.

## Price forecasts and chart signals — 5 December 2026

Delivered Charts → AEGIS forecasts & signals alongside the existing TradingView tab. A keyless direct ECB reference-rate archive was actually downloaded (644,536 ZIP bytes; 1,936,725 decompressed CSV bytes), with observations through 4 December 2026. The connector preserves 1,000 observations for each of eight euro currency pairs, exact source decimals, first capture, original CSV evidence and archive hash. Corrections produce immutable new dataset snapshots. Refresh uses authenticated durable fenced jobs with a five-minute cooldown and is manual in this slice. ECB attribution, modified-data disclosure and original-free notices appear in the chart. CoinLore and Kraken were also reviewed; no data was downloaded from them because the reviewed commercial reuse conditions did not establish the intended permission.

Forecasts support 1/5/20 future observations and compare persistence with rolling log-return drift candidates. Validation selects the window; a separate calibration segment estimates empirical error ranges, and a final holdout reports MAE, persistence error and actual coverage. Overlapping labels across segment boundaries are excluded. Chart projections are deterministic statistical estimates, separate from local-model prose. A fixed 20/60 trend rule generates historical BUY/HOLD/SELL decisions using only observed prefixes; illustrative fills use the next reference observation. Terminal exit cost is reserved and results are compared with cash and cost-matched buy/hold. These are informational reference prices, not executable live FX quotes; no live or broker action is enabled.

Browser-triggered real EUR/USD forecasts at 5 and 20 observations completed and were saved. The five-observation result did not beat persistence (MAE approximately 0.00680 versus 0.00673); its reference-price simulation lost approximately 6.25% after assumed costs. AEGIS correctly abstained and retained the failed result, while displaying historical BUY/SELL markers. Saved records survived a service restart. Desktop and 390px chart controls and rendering were inspected; a narrow-screen legend overlap was corrected. Production Next.js/TypeScript build passed. The full 95-test suite passed with zero failures/errors and six existing warnings, including rights revocation on idempotent replay, source corrections, numerical input rejection, held-out model/calibration isolation and causal next-observation simulation. OpenAPI now contains 46 implemented paths.

See PRICE_FORECASTS.md for the runnable protocol and assumptions. Statistical estimates use approximate floating-point arithmetic, while original prices remain exact strings. Manual daily-reference updates, reconstructed historical availability, a single split and illustrative full-notional reference fills limit this result. This is not validated global live buy/sell advice. Stocks/crypto/options data, executable FX feeds, futures/options simulators, broader models and prospective paper evaluation remain work.

## Twenty-day USD 1,000 paper experiment and dynamic UI — 5 December 2026

The initial daily simulator ran a twenty-calendar-day protocol with a USD 1,000 synthetic account. Its EUR/USD trend rule and USD 800 cash reserve are archived. The intraday revision below supersedes both.

Added first-party Decimal currency conversions with balanced USD/EUR clearing postings, idempotent daily records, causal next-reference fills, source snapshots, error/missed-day handling and terminal unliquidated-position disclosure. Forward decisions require a newly received current-date reference; capture gaps cancel pending conversions. No future date can run early, no missed day backfills a trade and no repeated start resets the fund. The internal API loop checks due dates once per minute; `python -m aegis.cli paper-daily` is the independent one-shot runner.

The historical comparison finished in cash at USD 1,000 with zero conversions. This result establishes no edge. The dashboard displayed equity, risk, a status calendar, the conversion ledger and separate historical and forward views. See [the archived daily protocol](PAPER_TRIAL.md).

A controlled twenty-day test used temporary storage to check one effect per date, an adverse price move, journal reconciliation, reserve bounds, stale data, rights revocation and missed checks. The suite passed 108 tests with six warnings. The production web build passed.

## Intraday paper mandate and data setup — 5 December 2026

The revised paper trial uses a USD 1,000 fund, zero locked cash, a USD 200 cumulative loss trigger and a profit objective strictly above USD 300. Applying the revision preserves the ledger and deactivates daily ECB conversions. The scanner needs a qualified intraday data feed to leave the waiting state.

Added deterministic loss-based sizing and exit-guard components: planned USD 10 stopped loss per trade, USD 50 daily loss, USD 200 cumulative loss trigger, strictly-above-30% profit target and a five-minute session flatten cutoff, without leverage or shorts. Gap losses are not clipped to USD 800 and no hard loss/return guarantee is made. These are tested planning components; live feed/session/quote freshness/valuation integration and a prospective intraday execution loop remain implementation and external acceptance work.

The new default Day trading view shows revised capital/targets, source setup, an account-data rights form and a coverage-aware scanner. An actual saved scan checked eight available ECB price series and excluded them as daily-reference data: zero eligible live candidates, ABSTAIN. There is no claim that every global asset was price-screened. Permitted imported intraday histories can be prioritised for research by trailing momentum; historical imports are never promoted to live subscriptions. Instrument catalogue discovery remains distinct from price/strategy screening.

Added two allowlisted read-only HTTP adapters without new dependencies: Angel One historical candles and Trading 212 instrument metadata. They require locally configured credentials and explicit permitted-use scope, preserve captured responses, enforce an atomic one-minute request cooldown and recheck current source rights before publication. They contain no order, generic URL/proxy, PIN/TOTP seed or token-refresh path. Provider errors are sanitised. The checks used mocked data. No live account access was tested. Native INR or other prices are not silently valued as USD. DAY_TRADING_SETUP.md and .env.local.example contain the exact local fields and official references.

The CLI returned awaiting_intraday_feed and confirmed that the daily conversion route stays disabled. The 120 Python tests and the production web build passed. Browser checks covered mandate revision, scan results, zero locked cash, source configuration states and desktop and mobile layouts. Live feeds and broker operation remain unverified.

## Angel One v2 quote route and local environment — 5 December 2026

Owner supplied the official apiconnect-v2 quote endpoint and requested .env configuration. Added the fixed POST quote route with FULL/OHLC/LTP modes, bounded 1–50 unique numeric exchange/token pairs, safe fetched/unfetched counts and native-currency snapshot captures. Both quotes and candles use the configured official base host, defaulting to v2; arbitrary hosts and silent fallback are disallowed. Snapshot success still does not establish a fresh live subscription or intraday execution readiness. The authenticated local API exposes POST /v1/broker-data/angelone/quotes, bringing OpenAPI to 55 implemented paths.

Use the [broker setup guide](DAY_TRADING_SETUP.md) and the local environment template to configure the quote adapter. Account details, network identifiers and session credentials belong in the ignored local environment file. No authenticated provider call or live-market acceptance test was performed.

Focused tests passed for the exact v2 URL/auth/payload, official-host allowlist, request bounds, safe quote snapshot handling and existing rights/error controls. API types and contracts were regenerated; no frontend source changed in this slice.
