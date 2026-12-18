# APIs and workflow contracts

## Common rules

Use `/v1` JSON APIs with generated OpenAPI and a generated TypeScript client. Require an authenticated workspace context for user data. Encode decimal quantities as strings, UTC timestamps as RFC 3339 strings and IDs as UUIDs. Paginate with opaque cursors. Return stable ordering and a maximum page size.

Every result includes `request_id`, `workspace_id`, `data` and `meta`. Data-dependent metadata includes query mode, as-of time, snapshot hash when frozen, coverage, freshness and warnings. Error responses use `application/problem+json` with `type`, `title`, `status`, `detail`, `instance`, `request_id` and stable `reason_code`.

Mutations require an idempotency key. Bind it to authenticated principal, workspace, route and request-body hash. Reusing a key with different content returns 409. Retrying the same request returns the original operation or job. Portfolio operation keys and resulting order identifiers remain durably linked. General job-key retention is documented and exposed in API metadata.

Long-running commands return HTTP 202 with `job_id`, `status_url` and `events_url`. Jobs persist independently of their client connection. Cancellation is authorized and idempotent. A retry creates a new attempt on the same logical job unless the user requests a new experiment.

## Endpoint catalogue

| Method and route | Input or query | Result |
| --- | --- | --- |
| `GET /v1/health` | None | Component status with safe public fields |
| `GET /v1/sources` | Coverage/status filters | Configured sources and rights metadata |
| `POST /v1/sources` | Source definition | Validated source configuration |
| `POST /v1/sources/{id}/activate` | Configuration version | Preflight result or activation job |
| `POST /v1/sources/{id}/sync` | Bounded date range or cursor | Ingestion job |
| `GET /v1/sources/{id}/health` | None | Transport, freshness, gaps and remediation |
| `POST /v1/imports` | File and manifest | Validation/preview job |
| `POST /v1/imports/{id}/commit` | Preview hash | Duplicate-safe import job |
| `GET /v1/instruments` | Query, venue, as-of | Canonical instruments and aliases |
| `GET /v1/entities/{id}` | Temporal context | Entity and relevant versions |
| `GET /v1/observations` | Instrument/series, time range, query mode | Eligible observations and revisions metadata |
| `GET /v1/facts` | Entity, metric, fiscal context, query mode | Eligible financial facts |
| `POST /v1/search` | SearchRequest | Ranked evidence with temporal and access checks |
| `GET /v1/evidence/{id}` | Source locator | Exact accessible evidence version |
| `GET /v1/graph/neighbors` | Entity, predicates, depth, temporal context | Bounded graph with path provenance |
| `POST /v1/investigations` | Question, scope, mandate and budget | Persistent investigation job |
| `GET /v1/investigations/{id}` | Version or latest | Claims, calculations, citations and coverage |
| `POST /v1/investigations/{id}/rerun` | Changed evidence or parameters | New investigation version |
| `POST /v1/monitors` | Question, universe, cadence and budget | Saved in-app monitor |
| `POST /v1/hypotheses` | Hypothesis specification | Versioned proposed hypothesis |
| `POST /v1/experiments` | Frozen research specification | Experiment job |
| `GET /v1/experiments/{id}` | None | Metrics, artefacts and trial lineage |
| `POST /v1/paper/portfolios` | Base currency and mandate | Paper portfolio |
| `POST /v1/paper/decisions` | DecisionProposal | Deterministic decision and accepted paper-order IDs |
| `GET /v1/paper/portfolios/{id}` | Valuation time | Cash, positions, exposures and NAV |
| `POST /v1/paper/portfolios/{id}/halt` | Reason | Immediate halt event |
| `POST /v1/policies/{id}/versions` | Policy specification and expected version | Authorized policy revision |
| `GET /v1/jobs/{id}` | None | Durable state, progress and attempts |
| `GET /v1/jobs/{id}/events` | Last event ID | Resumable server-sent events |
| `POST /v1/jobs/{id}/cancel` | Reason | Cancellation acknowledgement |
| `POST /v1/exports/audit` | Investigation or experiment ID | Rights-filtered audit export job |

## Query request

`SearchRequest` contains question/query, entity and instrument filters, query mode, `as_of`, optional validity range, evidence classes and a bounded result count. Both historical modes require `as_of`. A missing time produces a validation error. A current query resolves server time once and records it in the response.

The API interprets time before query execution. Access and temporal filters apply at database/index candidate selection and are rechecked on returned evidence. Semantic similarity cannot override eligibility. Retrieval traces identify which search routes contributed each result.

## Investigation output

An investigation contains a versioned question, resolved scope, temporal context, selected evidence IDs, claims, numerical calculations, hypothesis references, conclusions, alternatives, uncertainties, source coverage and a run manifest. Each material factual claim has supporting evidence IDs and exact locators. A speculative claim carries its type and assumptions.

Numerical calculations identify input records, units, formula or tool version and output. A user can follow a number to its source and recompute it. Store short decision rationales and provenance sufficient for audit.

## Event envelope

The event schema requires `event_id`, `schema_version`, `event_type`, `workspace_id`, `occurred_at`, `recorded_at`, `actor_id`, `correlation_id`, `causation_id`, `payload` and `payload_hash`. Hash the payload's documented canonical JSON serialization. Use one canonicalization implementation across producers and consumers and verify it with fixtures.

Initial event types are `CaptureStored`, `RecordsPublished`, `EvidenceRevised`, `SourceHealthChanged`, `AssertionProposed`, `AssertionVerified`, `InvestigationRequested`, `InvestigationUpdated`, `HypothesisUpdated`, `ExperimentCompleted`, `DecisionRequested`, `DecisionRejected`, `PaperOrderAccepted`, `PaperFillRecorded`, `NavCalculated`, `RiskHaltActivated` and `PermissionChanged`.

An event carries IDs and necessary immutable metadata. Large source content stays in object storage. Consumer compatibility is declared by event schema version. Unknown incompatible versions enter a recoverable error state.

## Workflow states

An investigation moves through `queued`, `collecting`, `analysing`, `verifying` and `completed`. It can enter `waiting_for_source`, `failed` or `cancelled`. Resuming after new evidence creates a new version and retains previous results.

A hypothesis moves through `proposed`, `testable`, `testing`, `supported`, `weakened`, `rejected` or `expired`. Support remains scoped to evidence and evaluation windows. A later contradictory observation can weaken a previously supported hypothesis.

A strategy moves through `draft`, `testing`, `validation_failed`, `candidate`, `reviewed`, `paper_approved`, `paper_active`, `suspended` and `retired`. A trained model promotion records evaluator, metrics, datasets and reviewer. A role policy controls who can promote it in the workspace.

Paper orders use `requested`, `rejected`, `accepted`, `partially_filled`, `filled`, `cancelled` and `expired`. Fills are immutable. Corrections use reversal and replacement events. Concurrent partial fills and cancellation use row versions and a unique event key.

## Database constraints

The supplied JSON Schema defines initial source-record, search, investigation, hypothesis, experiment, decision and event types. Codex must generate the remaining request/response schemas from the implemented Pydantic models and keep OpenAPI and the client synchronized. Record paths use normalized relative paths under the configured storage root.

Application checks also enforce timestamp ordering, period ordering, revision references, confidence semantics, strictly positive quantities, valid instrument prices, experiment-window ordering, workspace identity and currently effective policy versions. An event payload hash is verified against its actual canonical bytes. JSON Schema establishes shape and local field rules, and these application checks establish cross-record semantics.

Enable runtime validators for date-time, date, UUID and URI formats. Some JSON Schema libraries treat format as an annotation unless the corresponding checker is explicitly installed or enabled. Regression tests must include malformed timestamps and identifiers.

Create uniqueness constraints for source record versions, event-consumer receipts, command idempotency keys, provider trade IDs within products and fill IDs within portfolios. Enforce foreign keys, workspace consistency, revision-chain validity and non-overlapping canonical aliases where the identifier's domain requires uniqueness.

Recommended indexes cover `(workspace_id, source_id, source_available_at)`, `(workspace_id, stored_at)`, observation logical keys and event time, entity/metric/period facts, graph subject/predicate and object/predicate, document content hashes, job status/next_run, and portfolio order/fill keys.

Migrations start with workspaces/users/sources/entitlements, then canonical memory and provenance, jobs/outbox/audit, retrieval/graph, investigations/models/experiments, and paper accounts/ledger. Back up before destructive migrations and test upgrades with existing fixtures. A rollback plan can use a forward repair migration where a downgrade would discard data.
