# AEGIS product requirements

Version 4.0 • 6 December 2026

## First product decision

IN0 establishes the private runtime and validates entitlements. TD0 is the first desk workflow. See [the institutional product requirements](00_INSTITUTIONAL_PLATFORM.md) and [model requirements](15_MODEL_PROGRAMME.md). The first operator sees a forecast turn into an automatically executed and reconciled paper buy or sell, with a separate check for TradingView visibility. The full decision, broker route and research design are in [the trading specification](00_TRADING_ALGORITHM_AND_AUTOMATION.md). The matrix below also identifies the milestones that expand each capability across the platform.

## Product objective

AEGIS maintains a persistent, continuously updated representation of financial information and research experience. Users can investigate current developments, inspect historical evidence, trace relationships, challenge investment assumptions and evaluate portfolio decisions from one workspace. Coverage expands source by source with visible availability and quality.

The aspiration to surpass Bloomberg and Palantir translates into measured improvements on selected workflows. Product comparisons use task accuracy, completion time, evidence quality and operating effort. Investment evaluation uses appropriate strategies and portfolio baselines. The research objective is an original method for updating financial beliefs and allocating research effort alongside portfolio decisions.

## Primary users and jobs

| User | Job | Result |
| --- | --- | --- |
| Owner or independent researcher | Follow a universe, question events and test a thesis | Reproducible investigation with evidence and explicit uncertainty |
| Analyst | Compare companies and connect events to exposures | Source-linked analysis with calculated financial metrics |
| Portfolio operator | Inspect exposures and assess candidate allocations | Simulated decisions, risk outcomes and reconciled portfolio state |
| Data administrator | Add sources and diagnose missing coverage | Observable ingestion, source rights, revisions and repair tools |
| Reviewer | Evaluate experiments and policy changes | Versioned evidence, test results and approval history |

## Shared knowledge

The memory contains source observations, documents, financial facts, entities, relationships, knowledge references, hypotheses, forecasts, experiments and decisions. Every screen uses this common representation. Conversations link to persistent investigations, and users can reopen an investigation with its original evidence versions.

Five knowledge families must be supported.

| Family | Examples | Behaviour |
| --- | --- | --- |
| Historical evidence | Prices, original macro releases, filings, statements and past news | Preserve publication and revision histories |
| Current evidence | Connected quotes, new releases, filings and permitted feeds | Update incrementally and expose actual delay |
| Relationships | Issuers, suppliers, currencies, facilities, industries and holdings | Store provenance, valid periods and verification state |
| Financial reference knowledge | Accounting, economics, market mechanics and research papers | Version, cite and retrieve with publication dates |
| Experience | Forecasts, experiments, decisions, corrections and outcomes | Evaluate after outcomes mature and feed reviewed learning |

## Capability requirements

| ID | Requirement | First milestone |
| --- | --- | --- |
| REQ-01 | Register sources with coverage, update cadence, rights and credentials reference | M1 |
| REQ-02 | Import structured files and documents with provenance and validation | M1 |
| REQ-03 | Preserve immutable observations and append revisions | M1 |
| REQ-04 | Query current information, public information available at a historical time and information AEGIS actually held then | M1 |
| REQ-05 | Run restartable incremental ingestion with health and freshness | M2 |
| REQ-06 | Reconcile entities, listings and changing identifiers | M2 |
| REQ-07 | Search exact facts, documents and temporal relationships | M3 |
| REQ-08 | Answer with evidence citations and auditable calculations | M3 |
| REQ-09 | Retain investigations, conversations and user mandates | M3 |
| REQ-10 | Connect events to companies, assets and portfolio exposures | M4 |
| REQ-11 | Identify contradictions and invalidate affected derived outputs | M4 |
| REQ-12 | Monitor saved questions and deliver in-app updates | M4 |
| REQ-13 | Maintain competing, testable hypotheses and predictive distributions | M5 |
| REQ-14 | Select bounded investigations using a versioned evidence-value policy | M5 |
| REQ-15 | Reproduce cost-aware historical experiments with fixed snapshots | M6 |
| REQ-16 | Maintain a simulated multi-currency ledger and risk-gated decisions | M6 |
| REQ-17 | Measure forecast calibration, source contribution and policy performance | M7 |
| REQ-18 | Restore the full memory, audit trail and portfolio after failure | M7 |
| REQ-19 | Expand financial instruments, markets and knowledge coverage | M8 |
| REQ-20 | Add voice interaction and collaborative deployment | M8 |
| REQ-22 | Automate a point-in-time strategy, orders, reconciliation and broker-linked display verification | TD0 |
| REQ-21 | Integrate brokerage execution under an explicit owner mandate | M9 |

## User journeys

J1 asks what changed overnight. AEGIS resolves the user's watchlist and portfolio, checks active feed coverage, retrieves changes since the previous briefing, calculates exposure and produces an evidence-linked update. A source outage appears in the report's coverage information.

J2 asks what was known on a particular date. The user chooses historical reconstruction or replay of AEGIS's own record. Retrieval, graph traversal, calculations and citations all use the chosen time. The result exposes late arrivals, unknown timestamps and reconstruction assumptions.

J3 investigates a company announcement. AEGIS links the exact document to structured facts, earlier guidance, relevant relationships and competing interpretations. The user can challenge a claim, inspect the source and save a thesis with observable failure conditions.

J4 investigates a macro or geopolitical event. The map and event timeline link to entities and exposures. Scenario outputs carry assumptions, estimated ranges and model versions. Causal interpretations remain hypotheses with their supporting evidence.

J5 tests a strategy. AEGIS freezes the hypothesis, universe, data snapshot, availability policy, cost assumptions and evaluation windows. It runs the simulator, compares baselines, records every trial and creates a reviewable paper-allocation proposal.

J6 reacts to a correction. A source revision triggers targeted updates to dependent claims, graph views, investigations and future calculations. Historical experiment results retain their original snapshot and receive a visible correction annotation.

## First release and later expansion

TD0 delivers the initial automated paper workflow. M0–M4 then deliver the financial memory and working intelligence workspace. M5–M7 deliver the first research and paper-portfolio release. M8 expands coverage and interaction. M9 adds broker execution with account-specific operating rules.

Global identifiers, currencies, calendars and regional source metadata are required from the beginning. Initial external sources are SEC filings, macro vintages where configured, ECB reference data where accessible and a configurable public market feed. User-provided permitted datasets support additional markets. Source configuration determines actual coverage.

The first executable instrument mechanics cover cash equities, ETFs, spot FX and spot digital assets. Futures, options, bonds and credit require their own pricing, cash-flow, settlement and risk tests in M8. Commodity exposure can initially be represented through supported instruments, with instrument type and basis made explicit.

## Success measures

Measure time to a verified answer, factual and citation accuracy, temporal correctness, source freshness, retrieval recall, operator repair effort and repeatability. Measure forecast quality and portfolio behaviour separately from explanation quality. Record actual data and compute costs per completed investigation.

Research experiments compare the proposed policy with fixed retrieval, random evidence selection, relevance-ranked retrieval and established forecast baselines. Claims of improved decision quality require untouched evaluation periods and forward observation. Detailed thresholds and test design are in [acceptance and evaluation](10_ACCEPTANCE_AND_EVALUATION.md).

## Completion evidence

The first complete release demonstrates J1–J6, source restart and gap recovery, historical reconstruction, own-history replay, a revised claim, reproducible experiments and reconciled paper positions. All data-dependent screens expose source coverage and update status. The release report identifies active providers and measured resource use.
