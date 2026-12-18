# Acceptance tests and research evaluation

TD0 acceptance cases TR01–TR14 are in [the catalogue](../contracts/acceptance_cases.json). Evaluate both operational correctness and the independent hypothesis tests in [the trading design](00_TRADING_ALGORITHM_AND_AUTOMATION.md). A case can report an unsupported display capability, but only an observed match establishes TradingView visibility.

## Acceptance catalogue

Implement the following cases with appropriate unit, property, integration, API and UI tests. The machine-readable catalogue uses the same IDs and expected outcomes.

| ID | Case | Required outcome |
| --- | --- | --- |
| T01 | Clean install and migration | Documented commands start web, API and database with health and version output |
| T02 | Configuration diagnostics | Missing model or provider configuration identifies the affected capability |
| T03 | Source import | Valid rows persist with source, digest, units and availability metadata |
| T04 | Invalid import | Invalid rows are quarantined with reasons and commit does not silently discard them |
| T05 | Revision retention | Both original and revised records remain accessible |
| T06 | Historical reconstruction | The supplied market-as-of fixture returns the eligible original version |
| T07 | Own-history replay | A record received after the requested time is absent from system-as-of |
| T08 | Unknown/date-only availability | Unknown time is excluded from strict reconstruction and date-only uses its conservative bound |
| T09 | Idempotent import | Repeated input/key creates one logical import and one set of records |
| T10 | Restart durability | Committed records survive API/worker restart and uncommitted work is safely recovered |
| T11 | Revision validation | Cross-source chains, cycles and inconsistent logical keys are rejected |
| T12 | Identifier history | Venue-qualified aliases resolve correctly across symbol changes and delistings |
| T13 | Connector recovery | Duplicate, late and disconnected feed events recover without silent gaps |
| T14 | Rate limits and cursor | Shared throttling applies and cursor advancement follows durable commit |
| T15 | Source freshness | Heartbeats, market closures, delays and stale observations display correctly |
| T16 | Evidence locators | A citation opens its exact stored document version and location |
| T17 | Numerical grounding | Displayed financial calculations reproduce from eligible inputs and stated units |
| T18 | Retrieval eligibility | Inaccessible and future evidence is excluded before ranking and after retrieval |
| T19 | Permission change | Revoked rights invalidate affected cache/export paths and cannot leak through summaries |
| T20 | Injection resistance | A malicious document cannot invoke privileged tools, access secrets or change policy |
| T21 | Persistent investigation | Reopening preserves question, evidence, output and version history |
| T22 | Graph provenance | Relationship paths retain temporal validity, source evidence and inferred labels |
| T23 | Correlated evidence | Repeated copies of one origin do not multiply independent corroboration |
| T24 | Correction propagation | A revision updates current dependencies and annotates frozen investigations |
| T25 | Monitor operation | Scheduled checks persist, deduplicate notifications and respect budgets |
| T26 | Hypothesis validation | Predictions, horizons, failure rules and probability-family semantics are validated |
| T27 | Evidence-value arithmetic | Synthetic query score equals 19 basis points and becomes -1 when cost is 30 |
| T28 | Research termination | Jobs stop at time/token/cost limits and resume safely from checkpoints |
| T29 | Experiment reproducibility | Fixed inputs reproduce accounting exactly and models within recorded tolerance |
| T30 | Future-data exclusion | Features, graph edges, revisions and labels respect historical availability |
| T31 | Trial accounting | Failed trials, dataset windows and repeated holdout exposure are recorded |
| T32 | Fill causality | Completed-bar information cannot create an earlier or same-close optimistic fill |
| T33 | Accounting balance | Double-entry, quantities, cost basis and NAV reconcile after trades and fees |
| T34 | Corporate actions | Split/dividend/delisting fixtures produce declared quantity and cash effects |
| T35 | FX valuation | Native balances and base NAV use correctly directed eligible FX rates |
| T36 | Risk and staleness | Disallowed exposure or stale inputs create a durable rejection with reasons |
| T37 | Concurrent orders | Combined reservations enforce limits under concurrent acceptance |
| T38 | Duplicate/cancelled fills | Replay, partial fills, cancellation and reversal preserve consistent state |
| T39 | Halt and promotion | Halts survive restart and model/strategy promotion respects workspace roles |
| T40 | Backup and restore | A fresh instance restores memory, ledgers, manifests and audit references |
| T41 | Retention and export | Content permissions apply to source, derived outputs and export packages |
| T42 | Resource benchmarks | Latency, memory, disk and source lag are measured on a recorded workload |
| T43 | UI accessibility | Core workflows work by keyboard and at desktop/narrow widths |
| T44 | Research evaluation | Equal-budget baselines, component-removal results and uncertainty are reported |
| T45 | Model contamination | Historical evaluation reports training-data limitations and a prospective protocol |
| T46 | Extended instruments | Each new asset mechanic passes pricing, cash-flow and settlement fixtures |
| T47 | Voice and intranet operation | Voice uses persisted commands and intranet access isolates workspaces |
| T48 | Broker recovery | Sandbox order lifecycle and ambiguous-timeout reconciliation pass before real activation |
| T49 | Market coverage | First complete release demonstrates permitted data for three asset classes across two market regions with actual delay and coverage shown |
| T50 | Financial knowledge | The curated concept catalogue and historical episodes support source-linked definitions and calculations with evaluated coverage |

## Data and answer benchmark

Build a versioned labelled suite with factual questions, numerical calculations, cross-document comparisons, temporal reconstruction, contradiction detection, graph relationships and deliberately unanswerable questions. Include source locators, expected values, units, eligibility times and grading rules. Keep a held-out set that model/prompt development does not inspect.

Proposed initial engineering targets are at least 95% correct exact-value answers on the deterministic fixture suite, at least 90% retrieval recall at 20 on the labelled corpus, and complete provenance for material factual claims in acceptance scenarios. Temporal and access invariants must pass every regression case. These targets are proposed acceptance criteria to measure, with sample counts and uncertainty reported.

Use human review for a sample of semantic claims. Automated citation existence checks are supplemented by whether the cited passage actually supports the statement. Evaluate the answer's uncertainty and handling of missing evidence. Measure calculation correctness separately from textual fluency.

## Research-policy benchmark

Compare the proposed policy against a price-only forecast, a fixed research schedule, random query choice, relevance-ranked retrieval, a financial language-model baseline and component-removed AEGIS variants. Use the same eligible data, portfolio constraints, cost model and resource budget. Published frameworks are optional reproducible baselines after compatibility and rights review.

Evaluate forecast error, probability calibration, evidence cost, completion time, turnover, fees, drawdown, return and expected-shortfall estimates. Record the return convention, sampling interval, annualisation, cash/risk-free assumption and FX treatment. Use time-aware uncertainty estimation such as a predeclared block bootstrap where suitable.

Economic improvement requires results on untouched periods and subsequent paper observation. Backtests report selection bias, trial count and data gaps. A prospective paper run fixes the policy before observation, records all decisions and accounts for missed or failed orders. Run duration and sample requirements depend on strategy frequency and the predeclared evaluation design.

## Contamination and historical reconstruction

Timestamp filtering does not establish that a pretrained language model never saw later events. Record training-cutoff information where available, use anonymized or controlled tasks where appropriate and reserve forward observations. TIEM specifically examines temporal leakage and training contamination in financial forecasting. [TIEM paper](https://arxiv.org/abs/2608.13024)

## Performance targets

For the architecture's initial benchmark workload, propose warm exact-fact queries under 500 ms p95 and ordinary metadata search under 2 seconds p95 on the recorded target host. Report cold and warm runs, concurrency, index state and hardware. LLM investigation duration is measured by provider/model and budget. Establish streaming lag targets per source from actual cadence and transport.

Targets are implementation goals, with measured results published in the release report. The user can trade latency, hardware and coverage based on those measurements.

## Failure injection

Kill a worker between capture and commit, between outbox processing and acknowledgement, during a ledger transaction and during backup. Simulate provider 429/500 responses, malformed records, expired entitlements, missing blobs, model timeout, disk pressure and websocket gaps. Verify recovery preserves the recorded invariants and provides actionable state.

## Release evidence

The release report includes test results, coverage matrix, provider smoke-test times, model identifiers, dataset hashes, performance measurements, source-rights decisions and outstanding capability prerequisites. Separate observations from proposals and empirical findings from research hypotheses.
