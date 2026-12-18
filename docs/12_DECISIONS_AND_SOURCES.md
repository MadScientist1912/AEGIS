# Decisions and supporting sources

## Confirmed product direction

The user wants a financial brain containing live and archived information, original AEGIS algorithms, a unified research and trading experience and a long-term ambition to outperform selected Bloomberg and Palantir workflows. The source documents establish traceability, historical correctness, independent risk controls and a research/paper-first initial release.

## Proposed engineering defaults

| Decision | Proposed default | Reason and next check |
| --- | --- | --- |
| Deployment | Local workspace first | Keeps the first data and research workflow operable on one machine |
| Stack | Python/FastAPI, TypeScript/Next.js, PostgreSQL and Parquet/DuckDB | Continues the source architecture with explicit domain boundaries |
| Graph | PostgreSQL assertions | Measure traversal before adding infrastructure |
| Initial scope | Financial memory followed by research and paper portfolios | Implements the user's latest clarified foundation |
| Core implementation | First-party domain, research policy and simulator | Follows the ground-up product direction |
| Model runtime | Local signed open weights with an internal serving API | Select against hardware and evaluation results |
| Initial sources | Imports, SEC, configured macro/reference and market feeds | Provides useful history and a current-data workflow |
| Research horizon | Daily decisions and horizons of days to weeks initially | Proposed tractable evaluation scope |
| Frontend | Neutral dark/light workspace with Persian-blue accents | Proposed visual default with accessible financial tables |
| Hardware target | 8 cores, 32 GB RAM, SSD | Capacity-planning assumption to validate in M0 |
| Funding/cost | Optional paid services | Preserves a locally operable path and explicit budgets |
| Originality | Research hypothesis | Requires prior-art comparison and empirical evidence |

## Decisions required when they become dependencies

Record the actual machine, preferred model provider, first market universe, permitted data sources, owner mandate, retention/storage budget and intended number of users. Ask for a credential only when the corresponding connector is being configured. TD0 selects the paper broker, account environment and feed. Live account, jurisdiction, capital limits and execution authority become necessary for live activation.

The local owner can act as researcher and reviewer using an explicit owner-only review mode. Collaborative deployments use distinct reviewer authority. This preserves a usable personal workflow while recording its actual review arrangement.

## Changes from the uploaded documents

The PRD v2.0 and SAD v1.0 were read from the attached files. This pack retains the global schema, point-in-time data, evidence citations, governance, virtual ledger and original acceptance intent. It adds precise temporal replay semantics, persistent knowledge/reference/experience memory, a proposed evidence-value policy, machine-readable starting contracts and a milestone-based Codex handoff.

This pack changes the original adoption-first approach for core research/simulation into first-party implementation, following the user's clarification. Standard infrastructure dependencies remain available. The prior 18-week estimate is not carried forward as a commitment.

## External sources checked on 16 November 2026

These references informed the specifications. Provider integrations and model performance still require implementation-time testing. External documentation and terms can change.

| Source | Use in this pack |
| --- | --- |
| [Codex repository instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md) | Repository-root AGENTS.md and persistent implementation guidance |
| [Bloomberg AI](https://professional.bloomberg.com/products/bloomberg-terminal/ai/) | Competitive baseline for conversational research and quantitative coding |
| [Palantir AIP](https://www.palantir.com/docs/foundry/aip) | Competitive baseline for ontology-connected AI workflows |
| [Palantir scenarios](https://www.palantir.com/docs/foundry/ontology/overview-ontology-scenario) | Competitive baseline for scenario analysis |
| [TradingAgents](https://arxiv.org/abs/2412.20138) | Prior work on financial agent collaboration |
| [RD-Agent](https://arxiv.org/abs/2505.15155) | Prior work on automated quantitative research |
| [TIEM](https://arxiv.org/abs/2608.13024) | Prior work on temporal evidence and experience memory |
| [SEC APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) | Filing and XBRL connector design |
| [SEC access guidance](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) | Request rate and user-agent behaviour |
| [FRED real-time periods](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html) | Historical vintage semantics |
| [FRED observations](https://fred.stlouisfed.org/docs/api/fred/series_observations.html) | Vintage selection and observation parameters |
| [ECB API overview](https://data.ecb.europa.eu/help/api/overview) | Candidate SDMX connector, direct access verification outstanding |
| [Coinbase market WebSocket](https://docs.cdp.coinbase.com/exchange/websocket-feed/overview) | Public market-stream transport |
| [PostgreSQL SELECT](https://www.postgresql.org/docs/current/sql-select.html) | Job claiming and row-lock behaviour |
| [OWASP prompt injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) | Threat model for external documents and model tools |

## Research claims and limitations

This review establishes relevant prior work and current product capabilities. It is an initial targeted literature review, and a complete patent or prior-art search remains outstanding. The proposed decision policy combines established concepts and requires a precise empirical contribution before being described as a novel algorithm.

The synthetic examples validate implementation behaviour. They provide no evidence of financial performance. Provider smoke tests, model selection, exact dependency versions, hardware benchmarks and the prospective research programme are implementation deliverables.

## Source document fingerprints

The bundle manifest records SHA-256 digests of the uploaded PRD and SAD for provenance. Original documents are available separately in the conversation. The implementation requirements are the current files in this pack, together with the user's latest instructions.
