# AEGIS v4.2 | Institutional finance AI

**Company onboarding.** Read [company memory and learning](docs/16_COMPANY_MEMORY_AND_LEARNING.md). Run `python reference/company_memory_demo.py` for the offline historical backfill, live correction, access change and research training example.

**Current machine: 32 GB RAM, 1 TB storage, integrated Intel graphics.** Begin with the [CPU workstation setup and choice of model](docs/00_INTEL_WORKSTATION.md). The first workstation milestone is a measured local 4B inference run and a reproducible finance task.

6 December 2026. Build a customer-operated open-weight finance model and workforce on the institution’s own network. Markets and trading remain the first business workflow. Supply reproducible internal work products and the evidence an institution needs to assess the deployment.

1. Read [the institutional product and deployment design](docs/00_INSTITUTIONAL_PLATFORM.md) and [the model development programme](docs/15_MODEL_PROGRAMME.md).
2. Give Codex [the first implementation assignment](CODEX_START_PROMPT.md). Start with IN0, the private deployment foundation. Run TD0, the first markets and trading workflow, on that foundation. Model development and operations/BI work proceed on the same foundation.
3. See [the ordered plan](docs/09_IMPLEMENTATION_PLAN.md), [backlog](contracts/backlog.json), [acceptance catalogue](contracts/acceptance_cases.json), [deployment profiles](config/institutional_profiles.json), [live feed rules](docs/00_LIVE_MARKET_DATA.md) and [trading design](docs/00_TRADING_ALGORITHM_AND_AUTOMATION.md).
4. For an immediately inspectable example open [the Excel scenario](examples/institutional_packet/Scenario.xlsx), [desk memo](examples/institutional_packet/Desk_memo.docx) and [editable slide](examples/institutional_packet/Risk_brief.pptx). The same synthetic run produced all three. Run `python reference/render_risk_packet.py /path/to/empty/output` with the local packages listed in reference/risk_packet_requirements.txt. No trained model generated this fixture.
5. The remaining docs preserve the earlier data, temporal memory, financial research, strategy, accounting and recovery designs. The v4 institutional boundary governs all of them. External probes are for approved gateways or separate labs only.

## Document map

| File | Purpose |
| --- | --- |
| [Product requirements](docs/01_PRODUCT_REQUIREMENTS.md) | Full ambition, first useful release, users and capability requirements |
| [Architecture](docs/02_ARCHITECTURE.md) | Components, storage, event processing, repository layout and deployment |
| [Financial memory](docs/03_FINANCIAL_MEMORY.md) | Schemas, availability time, revisions, graph construction and retrieval |
| [Data acquisition](docs/04_DATA_ACQUISITION.md) | Initial connectors, history capture, source rights and source-health behaviour |
| [Research algorithm](docs/05_RESEARCH_ALGORITHM.md) | Implementable baseline, experimental extension, learning and evaluation |
| [APIs and contracts](docs/06_API_AND_CONTRACTS.md) | Commands, responses, event envelopes and workflow state machines |
| [Workspace experience](docs/07_WORKSPACE_EXPERIENCE.md) | Screens, conversational behaviour, evidence interactions and usability |
| [Portfolio and execution](docs/08_PORTFOLIO_AND_EXECUTION.md) | Simulation, accounting, risk decisions and later brokerage integration |
| [Implementation plan](docs/09_IMPLEMENTATION_PLAN.md) | Dependency-ordered milestones, tasks and completion evidence |
| [Acceptance and evaluation](docs/10_ACCEPTANCE_AND_EVALUATION.md) | Required tests, research benchmarks and meaningful quality targets |
| [Operations and security](docs/11_OPERATIONS_AND_SECURITY.md) | Permissions, budgets, isolation, backup and failure recovery |
| [Decisions and sources](docs/12_DECISIONS_AND_SOURCES.md) | Assumptions, decisions still needed, prior work and source links |
| [Knowledge and models](docs/13_KNOWLEDGE_AND_MODELS.md) | Financial concept catalogue, historical episodes and specialized model responsibilities |
| [Model instructions](docs/14_MODEL_INSTRUCTIONS.md) | Application prompt templates, typed research tools and output verification |
| [Machine-readable contracts](contracts/domain.schema.json) | JSON Schema for initial record and command types |
| [Source configuration](config/source_registry.json) | Initial connector catalogue with activation conditions |
| [Example dataset](examples/memory_records.json) | Clearly synthetic, schema-valid historical revision fixtures |
| [Expected temporal results](examples/temporal_expectations.json) | Exact expected answers for replay and revision tests |
| [Evidence-value examples](examples/evidence_policy_cases.json) | Exact synthetic research-policy calculations |
| [Backlog](contracts/backlog.json) | Milestones, dependencies, implementation tasks and acceptance IDs |
| [Acceptance catalogue](contracts/acceptance_cases.json) | Machine-readable descriptions of the required acceptance cases |
| [Environment variables](.env.example) | Configuration names and safe starting values |
