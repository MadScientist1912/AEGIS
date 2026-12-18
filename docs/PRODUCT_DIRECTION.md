# AEGIS: AI research and strategy system

## Company memory • 6 December 2026

The supplied v4.2 design adds a customer-operated finance workspace that can reconstruct an institution’s policies and positions, serve each desk according to its current permissions, and evaluate new learning on later outcomes. Markets and paper trading remain the first business application. The first local implementation uses an explicitly synthetic company and the existing Ollama runtime. [Company memory specification](16_COMPANY_MEMORY_AND_LEARNING.md) · [Verified implementation](BUILD_STATE.md).

## Confirmed product objective — 5 December 2026

The owner wants AI that investigates markets, understands evidence, designs trading algorithms, tests them, and produces explained buy/sell/hold opportunities. Both general directional signals and options-contract strategies are in scope. Bloomberg Terminal and Palantir are ambition/benchmark references, not a claim of present equivalence or superiority.

The product is intended for commercial multi-user use, with global market scope and free TradingView widgets for chart display. The owner selected local Ollama for AI and public crypto data **where permitted** as the first real-data track. Repository component checks and the terminal interface support this objective; they are not its acceptance criterion.

The owner further defined AEGIS as a **financial brain** with persistent historical knowledge, continuous permitted-source ingestion and learning from measured future outcomes. The first operational keyless knowledge source is now US Treasury Fiscal Data. Historical source memory, experimental macro challenger updates, research experience and trading promotion remain separate. See [financial brain implementation and owner setup](FINANCIAL_BRAIN.md).

## Core experience

1. Give AEGIS a mandate: instrument/universe, question, horizon, allowed actions, capital and risk constraints.
2. Acquire permitted data and primary evidence. Preserve exact sources, timestamps, versions, source-use permissions and gaps. Retrieve eligible evidence before ranking.
3. Develop competing explanations. Separate supported observations, causal interpretations, hypotheses and unknowns. Every numerical input must resolve to eligible evidence or an explicit assumption.
4. Propose algorithms using typed rules and bounded experiments. Version the hypothesis, feature definitions, model and strategy. Isolate any future generated-code execution from secrets and execution controls.
5. Evaluate using chronological splits, costs, suitable instrument mechanics and baselines. Preserve failures. Add nested walk-forward selection, multiple-testing controls and prospective testing before claiming an edge.
6. Explain a proposed action, horizon, invalidation, uncertainty, costs, risk, data age and reasons to abstain. Hard risk controls remain deterministic.
7. Monitor changes, research outcomes and paper execution. Promotion to any account-specific execution mandate is separate from algorithm generation.

## Working increment in this build

**Strategy lab** now calls local Ollama to propose up to three trend/mean-reversion candidate rules, their theses and falsification conditions, and an unpriced options hypothesis. Its restricted schema is a first strategy language, not unrestricted code generation or a general autonomous scientist.

The numerical evaluator uses daily-style cash-equity/spot observations, an explicit quantity step, long/flat positions and a 10% cash sleeve. It executes signals at the following bar open, charges one-way proportional costs, reserves terminal exit cost, selects on validation data and tests only the selected rule on a holdout. It compares a same-sleeve buy/hold reference and doubles costs. Failed gates produce a reason-coded rejection. Historical rule action and live eligibility remain separate; live action is always ABSTAIN in this unpromoted research route.

Datasets may be imported only under a source with current storage and analysis permission. Local model processing and report display are checked separately. Data must have at least 360 chronological OHLCV observations, with availability before the next open. Imported archives are labelled historical reconstructions because operational first-receipt history has not been established. The default 420-observation tape is explicitly synthetic.

Options designs currently have **no priced legs or options backtest**. They may name a bull-call debit spread, bear-put debit spread or no options proposal, with a rationale. They must abstain until eligible chains, quotes, expiry/strike/lot/settlement metadata, volatility/Greeks, costs and assignment/exercise controls exist. A spot backtest cannot validate option returns.

## Research quality and competitive acceptance

Measure the product against predeclared tasks and baselines rather than describing it as better by assumption:

- Exact-source answer accuracy, citation validity, temporal correctness and explicit unknowns.
- Time from research question to a reproducible, reviewable strategy experiment.
- Stability across assets, market regimes, walk-forward windows and prospective paper observations.
- Net results after realistic costs, drawdowns, turnover, uncertainty calibration and failed-variant reporting.
- Reliable data freshness, outages/recovery, portfolio reconciliation and risk rejections.
- Tenant isolation, entitlement enforcement, auditability, reproducibility and operating cost.

No comparative user study, institutional data-coverage benchmark, profitable strategy acceptance or commercial-readiness gate has passed yet.

## Next implementation tracks

1. Obtain a crypto source whose rights explicitly cover the intended commercial AI research. Add a source-specific connector, provenance mapping and open-session capture. Do not reuse TradingView chart data as model input.
2. Connect grounded memory/news/event evidence to local research agents and strategy experiments; the current new lab uses price statistics only. Integrate upstream engines at their documented boundaries rather than combining incompatible applications.
3. Extend from the first constrained rule families to event-driven models, portfolio-aware hypotheses, a proper experiment registry and nested walk-forward/cost stress tests.
4. Implement options-chain ingestion, instrument registry, defined-risk multi-leg simulation, volatility/Greeks and expiry/assignment handling, then prospective paper validation.
5. Implement hosted identity, workspace memberships, isolation and entitlements before commercial multi-user deployment.

## Public data rights findings

Checked 5 December 2026. No restricted market data was downloaded or passed to the model in these checks.

- [Coinbase Market Data Terms](https://www.coinbase.com/legal/market_data), updated 7 August 2026: include restrictions on third-party distribution and AI-related use without written consent. Its public candle endpoint alone is not a suitable entitlement for this commercial AI workflow.
- [Binance Vision Dataset Terms](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md), updated 26 August 2026: state a non-commercial dataset licence and a separate commercial agreement requirement. The repository's software licence is not a commercial dataset grant.
- [Coin Metrics archive licence](https://github.com/coinmetrics/data/blob/master/LICENSE): CC BY-NC 4.0.
- [CoinPaprika plans](https://coinpaprika.com/api): free access is personal; commercial and redistribution rights are distinct paid/contract arrangements.

These findings explain the blocked sources reviewed; they do not assert that no suitable public source exists. Owner-supplied rights must identify the dataset and permitted use. Commercial rollout and live signal generation remain separate acceptance gates.
