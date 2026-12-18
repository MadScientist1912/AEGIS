# Implementation plan

For company sources, historical backfill, live synchronisation, training eligibility and rights withdrawal, implement [company memory and learning](16_COMPANY_MEMORY_AND_LEARNING.md).

For the current founder machine use the [32 GB Intel development profile](00_INTEL_WORKSTATION.md) first. Larger-model hardware figures refer to subsequent deployments.

## Institutional release sequence

| Track | Dependency | Working output |
| --- | --- | --- |
| IN0 | Start immediately | Install offline, run a real local model, authenticate two desks, prove retrieval and render permissions, demonstrate recovery. |
| TD0 | IN0 for institutional acceptance | First business application: entitled market stream or labelled replay, portfolio/strategy reasoning, deterministic risk and paper reconciliation. |
| WF1 | IN0 | Research, legal and operations jobs, shared report schema, native files and internal BI. First deliver the morning risk packet. |
| FM1 | IN0 | Corpus with rights, local baselines, specialist adapter and comparative model card. Tuning can proceed independently of BI and external feeds. |
| General platform M0–M9 | Reuse completed components | Extend research breadth and deployment scale. Select separate customer approval for live execution. |

Business workflows may be developed on fixture inputs while external or local-model acceptance remains open.

## Working method

Implement a runnable slice, verify its normal entry points and update BUILD_STATE.md before moving on. The plan has dependency gates and measurable outputs. Calendar estimates follow M0 hardware and staffing assessment plus the first working slice. Continue independent work when a provider or later decision is unavailable.

Each task uses contracts/backlog.json for its identifier, dependencies and acceptance cases. The specification's requested commands become real application commands as the corresponding capability is built.

## TD0 deliver the first business workflow

1. Start the [live market data worker](00_LIVE_MARKET_DATA.md) and its open-session probe. Freeze input, clock, data rights, training labels, mandate, model and decision contracts. Implement the minimal shared application foundation and a quote/event replay worker.
2. Implement the reference policy, risk reservations, order outbox, broker emulator, fill ledger and the end-to-end deterministic round trip. Exercise recovery, abstentions and simultaneous decisions.
3. Implement the price and earnings baselines, experimental model, calibrated error allowance, walk-forward tests and exact same order path for historical and prospective decisions.
4. Integrate an independent quote source with suitable rights and one broker's paper API. Reconcile fills and cash. Test what an operator actually sees through their matching TradingView connection. Keep separate evidence for external checks.
5. Issue the readiness report. Proceed with the broader roadmap when independent tasks are ready. Reuse TD0 code in M0, M1, M2, M5, M6 and M9. A blocked external test must remain clearly open.

## M0 establish a reproducible foundation

Inspect the repository and identify existing implementation, user changes and instructions. Record the host OS, runtime versions, CPU, RAM, storage and any GPU. Select compatible pinned dependency versions and create the local development setup. Establish migrations, workspace/session context, structured logs and health endpoints. Validate the bundled contracts and fixtures.

Deliver a working web/API/database startup, a doctor command, lockfiles, migrations and a repeatable test command. Create BUILD_STATE.md with observed setup results. Verify installation in a clean environment or container and report the exact commands.

## M1 implement persistent financial memory

Implement source registration, import manifests, immutable captures, structured observation/fact imports, revisions, temporal query modes and the outbox. Build a source page and memory timeline with current and historical queries. Use the included revision dataset to prove different historical modes return different expected results.

Deliver an import-to-query workflow with a visible original record, revision, source evidence and restart persistence. Test duplicate requests, malformed timestamps, unknown historical availability, revision cycles and late arrival. This broadens TD0’s trading-specific memory into a general research workflow.

## M2 connect sources and establish identity

Implement canonical entities, instruments, listings, calendars and time-bounded aliases. Add SEC, user import and the configured market-stream adapter. Add macro-vintage and ECB adapters through the same contract. Implement rate limits, provider cursors, overlap windows, gap recovery, quarantine and source-health states.

Demonstrate at least one external current-data source and one historical import when network/configuration permit. Store the exact observed provider responses in permitted test fixtures. Integration reports distinguish live smoke tests from recorded fixtures. Test reconnect, duplicates, late data and source revisions.

## M3 implement grounded investigations

Add document extraction, page/character evidence, lexical search, embeddings through a provider adapter and hybrid retrieval. Add typed calculation tools for ratios, returns, comparisons and financial statement metrics. Build persistent conversations and investigations with evidence panels and temporal controls.

Demonstrate current and historical questions, exact citations, numerical recomputation, source limitations and saved investigation reopening. Evaluate retrieval on a labelled dataset and test access/temporal filtering before ranking. A local model runs through a common adapter, while fixture mode uses labelled deterministic outputs.

## M4 connect evidence and maintain investigations

Implement temporal relationship assertions, evidence grouping, entity-resolution review, contradictions and dependency invalidation. Add event timeline/map, portfolio-exposure query interfaces, monitored questions and in-app notifications. Add budgets and deduplicated monitor scheduling.

Use explicitly imported holdings snapshots for exposure queries at this milestone. M6 connects those interfaces to the authoritative paper ledger and validates their consistency.

Demonstrate a source correction updating the current investigation while retaining its earlier frozen version. Show a graph path with sources and a monitor triggered by a material change. Include permission changes and retraction in invalidation tests.

## M5 implement the original research programme

Implement executable hypothesis specifications, measurable predictions, probability-family validation, model registry and baseline forecast services. Implement the synthetic evidence-value fixture, bounded query selection, budget accounting and saved research states. Add the experimental learned evidence-value estimator only after the baseline and evaluation contract work.

M5 evaluates its policy against explicit portfolio-state fixtures and a scenario-utility interface. It can therefore validate evidence selection before M6 supplies the production paper-ledger and simulator adapters. Integration tests in M6 verify the policy against those authoritative portfolio states.

Demonstrate why one query is selected, why another is rejected on cost and how evidence changes a proposal. Store the exact policy version and evaluated inputs. Report baseline results and the experimental method's status without claiming market advantage from synthetic cases.

## M6 implement backtesting and paper portfolios

Build the shared first-party simulator, instrument mechanics, transaction costs, fill assumptions, corporate actions, multi-currency ledger, reservations and Sentinel. Add experiment creation, frozen snapshots, replay, evaluation windows and paper promotion. Connect the Portfolio and Research screens.

Demonstrate a reproducible experiment, a passing paper decision, an excessive-exposure rejection, a stale-data rejection and reconciled cash/positions/NAV. Test concurrent orders, duplicate fills, partial fills, cancellations, splits, dividends and FX conversion.

## M7 evaluate and harden the first complete release

Run the labelled question suite, temporal leakage tests, research-policy comparisons, component-removal experiments and prospective paper protocol. Implement operational dashboards, budget enforcement, rights-aware export, backup/restore, retention and failure recovery. Inspect all normal user journeys at desktop and narrow widths.

Deliver measured results, active coverage, actual resource costs, a runbook and a release report. Record limitations for each tested provider and model. Complete acceptance cases T01–T45 plus T49 and T50. An unexercised external integration remains an outstanding acceptance item with its exact prerequisite recorded. The first complete research release includes M0–M7.

## M8 expand financial coverage and interaction

Add futures, options, bonds and credit incrementally with dedicated contract/pricing/settlement tests. Extend market regions, source histories and knowledge references. Add OCR, audio/transcripts and voice interaction. Extend institutional authentication, workspace isolation and collaboration when that deployment is selected.

Each extension has a separate capability matrix and observed integration evidence. Multi-asset completion requires valid calculations and accounting for the actual mechanics of each supported contract. Voice must share the same persisted investigations and typed commands.

## M9 add authorised broker execution

Select the broker, operating jurisdiction, account, execution permissions and initial capital limits with the owner. Extend the TD0 paper adapter for the separately authorised live account. Revalidate order lifecycle, reconciliation, ambiguous-timeout recovery, operational alerts and the execution mandate in the deployment scope. Validate paper-to-broker parity for the selected instrument types. Record authorization before enabling real orders.

## Completion record

BUILD_STATE.md records current commit or source hash, environment, active milestone, completed task IDs, commands/tests run, screenshots or observations used for UI QA, live providers exercised, data/model versions, material limitations and the next dependency-ready task. A task is complete when its behaviour and required verification pass.

## Session instructions

Keep progress reports focused on working outcomes and material findings. A recoverable failure triggers diagnosis and repair. A missing external secret is described precisely and the corresponding adapter remains visibly unconfigured. Do not invent a calendar commitment from the milestone count. Keep implementation work moving through available dependencies.
