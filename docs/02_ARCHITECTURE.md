# AEGIS architecture

For the current founder machine use the [32 GB Intel development profile](00_INTEL_WORKSTATION.md) first. Larger-model hardware figures refer to subsequent deployments.

## Deployment design

Use a modular monolith with a web application, API and background worker. Keep domain boundaries explicit through typed contracts and module interfaces. Run a local deployment with PostgreSQL, persistent storage and a mandatory local inference runtime for institutional acceptance. Model endpoints resolve to administrator-configured internal services only.

| Component | Responsibility | Persistent output |
| --- | --- | --- |
| Terminal | Search, conversation, timelines, graphs, research and portfolio views | Saved workspace preferences through API |
| API | Sessions, authorization, validation, commands and query composition | Commands, job records and audit events |
| Connector runtime | Source polling, streaming, backfill, quotas and cursors | Raw captures and ingestion manifests |
| Registry | Instruments, listings, entities, calendars and identifiers | Versioned canonical records |
| Memory | Facts, documents, revisions, provenance and historical selection | Immutable records and rebuildable projections |
| Retrieval | Exact queries, lexical/vector search and bounded graph traversal | Retrieval traces and citation bundles |
| Research | Hypotheses, forecast models, experiment proposals and evidence selection | Versioned research states |
| Simulation | Event sequencing, fills, fees, corporate actions and valuations | Simulation events and ledgers |
| Portfolio | Holdings, allocations, account reconciliation and attribution | Positions, cash and NAV |
| Sentinel | Deterministic permissions, budgets and portfolio checks | Versioned policy decisions |
| Operations | Queues, logging, health, backup and retention | Job state, metrics and recovery manifests |

```mermaid
flowchart TD
  S[Connected sources and imports] --> I[Ingestion and validation]
  I --> M[Versioned financial memory]
  M --> R[Retrieval and research]
  R --> H[Hypotheses and experiments]
  H --> P[Portfolio proposals]
  P --> G[Deterministic policy checks]
  G --> V[Simulation and ledger]
  V --> O[Measured outcomes]
  O --> R
  U[Conversational workspace] --> R
  U --> M
  U --> V
  M --> N[Change monitoring]
  N --> R
```

## Proposed implementation stack

Use Python 3.12 or a supported compatible version verified at M0, FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL, DuckDB, Parquet and Polars. Use TypeScript, Next.js, React and Apache ECharts for the workspace. Use PostgreSQL full-text search initially and add a pinned pgvector extension when semantic retrieval is introduced. Select exact versions through installation tests and record lockfiles.

Use a graph of PostgreSQL entities and assertions initially. Introduce a separate graph database only after measured traversal requirements justify the operational cost. Every domain module owns its tables and exposes typed operations. Cross-module reads use stable query interfaces.

## Repository structure to implement

| Path | Ownership |
| --- | --- |
| `apps/web/` | Workspace and generated API client |
| `src/aegis/api/` | HTTP, sessions and authorization |
| `src/aegis/contracts/` | Pydantic models and generated schema exports |
| `src/aegis/registry/` | Canonical entities and instruments |
| `src/aegis/connectors/` | Provider adapters and source jobs |
| `src/aegis/memory/` | Raw records, facts, documents and temporal queries |
| `src/aegis/retrieval/` | Search, evidence assembly and calculation tools |
| `src/aegis/graph/` | Assertions, resolution and exposure queries |
| `src/aegis/research/` | Hypotheses, belief updates and experiments |
| `src/aegis/simulation/` | Shared event-driven simulator |
| `src/aegis/portfolio/` | Ledger, positions and attribution |
| `src/aegis/sentinel/` | Deterministic policy evaluation |
| `src/aegis/operations/` | Outbox, jobs, budgets and health |
| `src/aegis/cli.py` | Local administration interface |
| `migrations/` | Ordered database migrations |
| `tests/` | Unit, property, integration, security and end-to-end tests |
| `infra/` | Local deployment and backup configuration |
| `docs/` | This specification, decisions and BUILD_STATE.md |

## Storage and transaction boundaries

PostgreSQL stores identities, entitlements, sources, canonical metadata, facts, assertion versions, documents, investigations, job state, experiment metadata, audit records and the virtual ledger. Use UUID identifiers and UTC timezone-aware timestamps. Keep a workspace identifier on every user-visible object from the first migration.

Store original bytes in content-addressed files. A capture record references a SHA-256 digest, relative path, MIME type, size, source identifier and request metadata with secrets removed. Save the file to a temporary path, fsync when durability is required, atomically rename it, then commit its registered metadata and outbox event. A periodic collector removes abandoned temporary files and unreferenced captures after a grace period. A missing referenced object is an integrity incident.

Market history and large analytical tables are written as immutable Parquet partitions. Commit a manifest only after all files exist and their hashes validate. Readers bind to one manifest. Each worker uses an isolated DuckDB connection to query Parquet and avoids concurrent writes to a shared DuckDB database. Dataset replacement produces a new manifest.

Derived current views, search indexes, embeddings and caches are rebuildable. The canonical records and manifests define the persisted evidence. Vector entries reference document version, chunk hash, embedding model and access scope.

## Background work

Use a PostgreSQL transactional outbox and job table before introducing another queue service. Persist the domain mutation and event in one transaction. Workers claim jobs with row locking, lease expiry and an attempt counter. `SKIP LOCKED` is available for queue-like consumers. Record a bounded retry schedule and a dead-letter state. [PostgreSQL SELECT documentation](https://www.postgresql.org/docs/current/sql-select.html)

Each consumer keeps a unique `(consumer_name, event_id)` receipt. Transactional side effects and that receipt commit together. External calls require provider-specific deduplication or reconciliation. Reclaimed jobs use a fencing token so an expired worker cannot commit after a replacement worker takes ownership.

Job states are `queued`, `running`, `retry_wait`, `succeeded`, `failed` and `cancelled`. Cancellation sets a durable flag, stops at a safe checkpoint and releases the lease. A streamed response closing does not implicitly delete a persistent research job.

## Invalidation and revision handling

Track dependency edges from captures to extracted records, chunks, assertions, retrieval bundles, analyses and decisions. A new revision generates `EvidenceRevised`, identifies dependent outputs and marks them for recomputation or annotation. Serve old saved investigations as frozen views with a revision notice. Re-running creates a new investigation version.

Cache keys include workspace, access-policy version, source entitlement versions, temporal mode, as-of time, snapshot hash, query, model version and prompt version. Permission changes evict affected caches. Summary dependencies must retain all underlying evidence identifiers needed to audit the summary.

## Configuration and resilience

Provide fixture, restricted intranet and disconnected profiles. See the [deployment profile contract](../config/institutional_profiles.json). An intranet deployment requires internal identity, TLS and explicit authorised gateways. The core has no external route in either institutional profile. Document all differences in the runtime's configuration output.

At startup validate writable storage, database connectivity, migrations, configuration and available model endpoints. The health response distinguishes API availability, database health, source freshness, queue lag and model readiness. Failure of one provider isolates its jobs and updates its source status while independent queries continue.

## Sizing assumptions

An 8-core machine with 32 GB RAM and SSD storage is a fixture reference. Size institutional model serving using the hardware measurements in [the model programme](15_MODEL_PROGRAMME.md). Actual local model size and throughput depend on available hardware. M0 records the machine profile and measures a fixture workload before accepting performance budgets. GPU use is optional and discovered explicitly. Storage retention is configured by source and data class, with a disk budget and headroom alarm.

The initial benchmark workload is 100 instruments, approximately 125,000 daily bars, 10,000 documents and 100,000 assertions. This is a proposed load test. Full market tick archives require separately measured capacity and retention choices.
