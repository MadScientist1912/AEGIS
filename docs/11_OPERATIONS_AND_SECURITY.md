# Operations and security

The institutional deployment uses local open weights, internal identity and policy-scoped tools. External model endpoints are unavailable. Core workers use only approved internal services. Provider examples apply in an isolated lab or in an approved gateway zone. See [institutional deployment profiles](00_INSTITUTIONAL_PLATFORM.md). The bank’s internal data relay and OMS take precedence over lab provider defaults. TradingView visibility is an optional lab/account test. The institutional application uses an internal trade view.

## Access and source rights

Use explicit workspace membership and roles. Roles include owner, researcher, portfolio operator, reviewer and data administrator. User-visible queries require workspace authorization. Role checks apply to commands, jobs, exports, object retrieval and model tools. Restrict raw database credentials to backend services.

Source permissions cover storage, analysis, model processing, display, export and redistribution. Track permission versions and expiry. Derived claims retain their source dependencies and the applicable use restrictions. Apply current rights even when querying historical evidence. A permission change invalidates relevant cached and indexed outputs.

## Model and tool boundaries

Treat external documents, feed content and extracted text as untrusted input. Construct typed evidence bundles and allowlisted tools. Validate output schemas and source references. Separate credentials from model context and execute calculations through bounded application services.

Prompt injection can arrive through external content, and retrieval or fine-tuning alone does not eliminate it. Restrict model privileges, validate requested tool operations and test malicious documents through the normal ingestion and research path. [OWASP prompt injection guidance](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)

Connector egress is restricted to configured source hosts. Resolve and validate destinations to prevent access to loopback, private networks and cloud metadata endpoints through imported URLs. Recheck redirects and DNS resolution. Imported file paths are normalized beneath an allocated storage root. Restrict file size, archive expansion, MIME types, parser time and memory.

## Strategy execution

Execute generated research code in a separate sandbox process or container with bounded CPU, RAM, wall time and filesystem access. Provide read-only snapshots and a bounded output directory. Default to disabled network and no secrets. A declarative strategy specification is the initial execution interface. Any later arbitrary-code capability has a dedicated threat model and test suite.

Model proposals cannot directly mutate policies, approvals, ledger balances or source rights. Deterministic services validate and apply typed commands. The portfolio gate evaluates the current policy and outstanding reservations inside its transaction boundary.

## Budgets

Reserve budget before each external/model job and reconcile actual usage after completion. Use workspace, user, investigation and provider limits. Bound concurrent jobs, query depth, retrieved chunks, graph traversal, model tokens, retries, backfill periods and storage. A restart retains reservations and reconciles abandoned attempts.

Store internal chargeback assumptions, electricity and hardware allocation as versioned inputs. Local compute tracks duration and resource usage. The owner can disable a source, model or monitor independently.

## Operational metrics

Record source lag, missing coverage, invalid rows, retries, queue age, worker leases, ingestion throughput, retrieval latency, model errors, citation failures, budget use, disk growth, portfolio reconciliation and risk rejections. Logs carry request/correlation IDs and contain safe metadata. Credentials, private document bodies and account tokens are redacted.

Use an audit event for imports, source revisions, permission changes, model promotions, strategy promotions, policy changes, paper decisions, halts and exports. Append-only application logs and hashes provide traceability. Strong tamper resistance requires deployment-specific access controls and durable off-host retention, which must be described accurately.

## Backup and restore

A backup binds a transaction-consistent PostgreSQL dump or snapshot to the referenced immutable object and Parquet manifests. Record software/migration versions and hashes. Keep files referenced by the backup until its retention expires. Encrypt backups when they contain private data and store encryption keys separately.

Restore into an empty target, verify hashes, apply compatible migrations, rebuild derived indexes and run the memory/ledger reconciliation suite. A proposed local goal is daily backup with recovery from the last successful snapshot. Measure actual recovery time and document the data-loss window. Higher availability and recovery targets require a selected deployment plan.

## Retention and removal

Retention is source- and content-class-specific. Keep experiment and audit metadata sufficient to explain past actions while respecting removal obligations. A purge removes raw content and derived embeddings/caches where required and leaves a permitted non-content tombstone. A historical investigation then reports evidence unavailable under the current policy. Avoid pretending a hash can reconstruct deleted content.

## Intranet deployment

Before exposing the service to a network, configure authentication, TLS, allowed origins, CSRF protection where cookies authenticate mutations, secure session cookies and upload limits. Test authorization between separate workspaces, including indirect graph results and exports. Restrict database administrative credentials and bind internal services to private interfaces.

## Operational runbooks to implement

Provide tested steps for provider outage, expired key, stale feed, data correction, corrupted object, failed experiment, model timeout, budget exhaustion, disk pressure, ledger mismatch, restoration and emergency halt. Each runbook identifies the visible symptom, diagnostic command, recovery operation and verification result.
