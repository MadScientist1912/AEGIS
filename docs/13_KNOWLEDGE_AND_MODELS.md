# Financial knowledge and model responsibilities

The [AEGIS model programme](15_MODEL_PROGRAMME.md) defines the specialist checkpoint, training rights, attribution, hardware sizing and release evidence.

## Knowledge coverage

AEGIS needs structured financial concepts as well as market observations. Maintain a catalogue of knowledge areas, available source editions, geographic scope, applicable dates and coverage gaps. Users can inspect which material supports an answer and add permitted reference documents to expand the catalogue.

| Knowledge area | Initial content | Tools or reasoning supported |
| --- | --- | --- |
| Accounting and statements | Statements, fiscal periods, units, cash flow, restatements and accounting context | Reconcile financial metrics and compare periods |
| Corporate finance | Capital structure, investment, distributions, dilution and financing | Link corporate events to value and exposure hypotheses |
| Valuation | Discounting, comparable multiples, enterprise/equity value and scenario assumptions | Reproducible valuation calculations |
| Macroeconomics | Inflation, labour, growth, rates, currencies and release revisions | Interpret original releases and competing macro explanations |
| Market mechanics | Orders, venues, sessions, auctions, spreads and settlement | Validate executable assumptions and costs |
| Instruments | Equities, ETFs, spot FX, digital assets and later contract-specific products | Correct quantities, cash flows and risk calculations |
| Quantitative methods | Statistics, forecasting, portfolio optimization and experimental design | Select methods and interpret model limitations |
| Risk | Concentration, liquidity, leverage, drawdown, scenarios and model uncertainty | Evaluate mandates and portfolio consequences |
| Industries | Revenue drivers, input costs, supply chains and operating exposures | Interpret relationships with source evidence |
| Geopolitics and policy | Public events, trade restrictions, infrastructure and policy announcements | Construct dated scenario hypotheses |
| Financial history | Documented episodes, contemporaneous evidence and later analysis | Retrieve analogues with explicit differences |
| Research methods | Published studies, datasets, replication details and rejected hypotheses | Support reproducible strategy research |

## Concept records

A concept record contains `concept_id`, preferred name, aliases, definition, assumptions, units, applicable instruments, prerequisites, formula/tool references, source edition, publication date, jurisdiction where relevant and evidence spans. Distinguish a definition from a disputed economic proposition. Multiple definitions can coexist with their contexts.

Start with at least 100 curated concepts spanning the initial supported areas. This is a proposed content target for M3 and M7. Concepts can be authored with evidence and reviewed during implementation. They must be accurate, source-linked and useful for the actual workflows. Coverage reporting should show both count and evaluated use.

Reference materials can include permitted public official publications, exchange contract documents, open-access research and owner-provided licensed materials. Record processing/storage rights for each source. A citation to a paper does not automatically grant ingestion of unrelated publisher content.

## Historical episodes

An episode includes event timeline, relevant instruments/entities, contemporaneous source versions, outcomes and retrospective interpretations. Availability dates attach to each component. A retrospective explanation becomes eligible only from its own publication date in historical analysis.

Analogue retrieval compares measurable features, market conditions, horizon and data quality. It returns similarities and differences, including changes in institutions, liquidity, policy and instrument structure. Record the selection method and the full candidate set used by an experiment. A visually compelling historical comparison remains a hypothesis until tested.

## Calculation catalogue

Create a registry of deterministic financial tools with name, version, input types, units, preconditions, formula, output, evidence dependencies and tests. Initial tools include period-over-period change, total and price return, statement ratios, currency conversion, volatility, covariance, portfolio exposure, drawdown and fee/cost aggregation.

Every tool validates period comparability, units and missing values. Division by zero produces an explicit undefined result with a reason. Ratios derived from mismatched currencies or accounting contexts require a declared conversion/reconciliation step. Forecast and valuation tools expose assumptions and scenario sensitivity.

The language model selects tools through typed requests and explains returned results. The stored calculation trace allows independent recomputation. Financial values shown in charts and conversation use the same underlying tool results.

## Model roles

| Role | Input | Output and evaluation |
| --- | --- | --- |
| Document extraction | Permitted document spans | Typed facts/claims, extraction accuracy and locator validity |
| Embedding | Eligible chunks | Retrieval vectors, recall and latency |
| Answer synthesis | Retrieved evidence and calculated values | Supported statements, citations and uncertainty |
| Hypothesis proposal | Events, relationships and references | Testable predictions and falsification rules |
| Forecasting | Temporally eligible numerical/text features | Predictive distributions, error and calibration |
| Evidence selection | Hypotheses, portfolio and candidate queries | Estimated decision value and resource use |
| Allocation | Forecast scenarios and mandate | Feasible proposed positions and costs |

Select models through a small measured bake-off on the target hardware and labelled cases. Record quality, latency, memory, licensing and actual cost. Freeze a selected version for each reproducible experiment. A fallback model creates a recorded change in run metadata and is evaluated for the capability it serves.

## Training programme

Begin with retrieval and deterministic calculations, then the interpretable forecast and evidence-value baselines. Train specialized estimators on accumulated eligible examples once label quality and sample coverage justify it. Training data contains timestamps, source rights, sample selection and outcome maturity. Each training run records its manifest, code, parameters, seed and evaluation windows.

Fine-tuning can target reliable structured extraction, financial tool selection or a narrow forecasting task after measuring a baseline. Broad foundation-model pretraining would require a separately scoped corpus, compute budget and evaluation programme. It is outside the assumed initial local resource profile.

## Content acceptance

For each knowledge area evaluate definitions, calculations, source attribution, temporal interpretation and handling of conflicting interpretations. Include questions that require joining reference knowledge with live or historical facts. M7 reports concept coverage, evaluated tasks and remaining content gaps.
