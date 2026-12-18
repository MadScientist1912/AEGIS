# Financial memory and time semantics

For company sources, historical backfill, live synchronisation, training eligibility and rights withdrawal, implement [company memory and learning](16_COMPANY_MEMORY_AND_LEARNING.md).

## Record lifecycle

Every incoming item passes capture, validation, normalization, identity resolution and publication. Preserve the original bytes where permitted. Invalid records enter quarantine with a machine-readable reason and a repair path. Reprocessing creates a new extraction version while preserving earlier outputs and their dependencies.

Canonical records are immutable after publication. Correcting a value appends a revision with `revision_of`. Retraction appends an explicit state change. Current projections can change, and a historical query reconstructs the appropriate state from the record log. Legal removal or retention expiry uses a documented purge process and a non-content tombstone.

## Core data objects

| Object | Required information |
| --- | --- |
| Source | Provider, dataset, geography, instrument coverage, cadence, rights version, credentials reference and health |
| Capture | Byte hash, permitted storage location, fetch metadata, receipt time and source version |
| Entity | Stable ID, type, names, identifiers, resolution decisions and temporal aliases |
| Instrument | Asset class, issuer, contract details, currencies, units, venue, listing history and calendar |
| Observation | Instrument or series, event time, value or bar, source availability, receipt and revision chain |
| Financial fact | Entity, metric, units, fiscal period, accounting basis, filing context and original disclosure |
| Document | Immutable content version, publication, retrieval, author/source, extraction version and rights |
| Evidence span | Document/capture version, page/table/character locator, exact excerpt or cell value and digest |
| Assertion | Subject, predicate, object/value, validity interval, evidence, uncertainty and verification state |
| Knowledge reference | Edition, author, publication, topic, licence and cited passages |
| Hypothesis | Competing explanation, measurable predictions, horizon, failure conditions and probability status |
| Experience | Pre-decision state, proposed/taken action, matured outcome, evaluation and model versions |
| Snapshot | Immutable manifest of eligible records, code/model versions and selection parameters |

JSON Schema in [domain.schema.json](../contracts/domain.schema.json) defines the initial wire representation. Database tables may normalize the representation while preserving its semantics. Application validation enforces cross-record invariants and access checks.

## Time fields

| Field | Meaning |
| --- | --- |
| `event_time` | Time of a trade, release event or other measured occurrence |
| `valid_from`, `valid_to` | Period over which a relationship or state applies, using a half-open interval |
| `source_available_at` | Conservative eligibility instant when this exact version was publicly or contractually available |
| `availability_precision` | `exact`, `date_only`, `upper_bound` or `unknown` |
| `availability_basis` | Publisher timestamp, release vintage, capture time, user attestation or unknown |
| `received_at` | Time AEGIS first received this exact version |
| `stored_at` | Time the normalized version entered AEGIS's usable canonical state |
| `revision_of` | Prior canonical version corrected or superseded by this record |

Preserve the original timestamp text, timezone and timestamp evidence in capture metadata. A month-end reporting period can precede publication by weeks. Financial feature eligibility follows availability, with the reporting period stored separately.

For a source supplying only a release date, derive a conservative upper bound at the next local midnight and mark `date_only`. Store that derivation. A source with a verified release time can use the exact instant. Unknown availability stays null and is excluded from strict historical reconstruction. Current retrieval may use the record after receipt with its uncertainty visible.

## Query modes

`current` selects the latest usable records at query time and reports source freshness. Current access policy and rights always apply.

`market_as_of` reconstructs information available from the source at time T. Select records with non-null `source_available_at <= T`, then resolve revisions eligible at T. A record imported later can qualify if its version and historical availability are evidenced. Mark the response as reconstructed history. Archive coverage and model contamination still require evaluation.

`system_as_of` replays what AEGIS could use at T. A record must have `stored_at <= T`. A graph assertion or summary must also have existed by T in its recorded version. Source availability in the future is ineligible. Records with unknown publisher timing can be eligible after their actual capture and storage, with that limitation reported.

Querying a relationship's validity is a separate filter from knowledge eligibility. A future scheduled earnings event may be known today. Preserve the distinction between knowledge time and the date the event applies to.

Derived historical features in `market_as_of` can be recomputed today only from a frozen eligible evidence snapshot with an explicit algorithm version. They are labelled reconstructed. Replaying an actual historical decision uses its stored features, model version and original decision record.

## Revision example

The fixture contains a synthetic metric for a fictional company. The original value is 100, available on 6 January and ingested on 10 January. A revision to 90 becomes available on 3 February and is ingested that day.

| Query | Expected value |
| --- | --- |
| `market_as_of` on 8 January | 100 with reconstructed-history status |
| `system_as_of` on 8 January | Missing because AEGIS had not ingested the record |
| Either historical mode on 15 January | 100 |
| Either historical mode on 4 February | 90 |
| Re-run the 15 January query after February | 100 |

The exact fixtures and timestamps are in [memory_records.json](../examples/memory_records.json) and [temporal_expectations.json](../examples/temporal_expectations.json).

## Revision selection algorithm

Select eligible versions before choosing the newest revision. Partition by a stable logical observation key containing source, entity or instrument, metric, units, measurement period and dimensional context. Walk `revision_of` chains within the same workspace, source and logical key. Reject cycles and missing predecessor references unless a documented archival import declares a partial chain. Select the latest eligible terminal revision in that chain. Resolve competing provider claims as separate evidence records.

An original observation and a later restatement of the same fiscal period must remain separately retrievable. XBRL facts retain taxonomy, units, period, dimensions, form and accession. Choose financial-statement comparisons with explicit accounting contexts and record the chosen filings.

## Identity and graph

An issuer, a security and a listing receive separate IDs. A ticker is a time-bounded alias qualified by venue. A currency pair stores base and quote currencies, and each instrument stores price and quantity units. Identifier reuse, delistings, mergers and venue changes require explicit resolution events.

First graph predicates include `ISSUED_BY`, `LISTED_ON`, `OPERATES_IN`, `SUPPLIES`, `OWNS`, `EXPOSED_TO`, `DENOMINATED_IN`, `HELD_BY`, `DERIVED_FROM`, `CONTRADICTS` and `SUPPORTS`. All assertions have evidence and validity metadata. Graph expansion is constrained by permissions, time, predicate and depth. Record path evidence and avoid treating repeated citations of one original source as independent corroboration.

Keep `evidence_class` separate from `verification_state`. The first describes observed, inferred, user-entered or synthetic content. The second describes proposed, verified, disputed or retracted claims. Confidence is labelled by method. A language model's expressed certainty is stored as an uncalibrated score until empirical calibration supports a probability interpretation.

## Retrieval and response construction

1. Resolve workspace, permissions, source rights, query mode, time and instrument/entity identity.
2. Select eligible record versions and permitted content.
3. Route exact numerical questions to typed analytical tools. Route documentary questions to lexical and semantic retrieval, and relationship questions to bounded graph traversal.
4. Combine candidates through a documented ranking method, deduplicate by underlying source event and retain contradictory evidence.
5. Build an evidence bundle with version IDs and locators, then generate structured claims.
6. Verify cited records exist, are accessible, are temporally eligible and support the stated claim. Recalculate numerical answers with deterministic code.
7. Return claims, calculations, uncertainty, coverage, citations and an investigation version.

Suggested initial fusion is reciprocal-rank fusion over lexical, vector and exact-entity results, with parameters recorded in retrieval traces. This is a baseline method. Evaluate recall and latency before adding another retrieval layer.

An evidence bundle records exact inputs and short rationales. Persist the evidence, decisions and calculations needed for audit. Responses do not require storing private model chain-of-thought.

## Learning and memory updates

Ingestion immediately updates eligible knowledge projections and schedules affected analyses. Training jobs are separately versioned processes. They consume eligible datasets with matured outcomes, create candidate models, run evaluation and produce reviewable promotion records. The application can answer from new records without retraining its language model.

Use a provider-neutral model interface for `embed`, `extract`, `answer` and `propose_hypotheses`. Record provider, model identifier, model revision if available, prompt version, decoding settings, input hashes, output and token/compute usage. A changed local checkpoint or adapter receives a new recorded run identity.
