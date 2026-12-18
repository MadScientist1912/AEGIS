# Data acquisition and coverage

For company sources, historical backfill, live synchronisation, training eligibility and rights withdrawal, implement [company memory and learning](16_COMPANY_MEMORY_AND_LEARNING.md).

The institutional deployment uses local open weights, internal identity and policy-scoped tools. External model endpoints are unavailable. Core workers use only approved internal services. Provider examples apply in an isolated lab or in an approved gateway zone. See [institutional deployment profiles](00_INSTITUTIONAL_PLATFORM.md). The bank’s internal data relay and OMS take precedence over lab provider defaults. TradingView visibility is an optional lab/account test. The institutional application uses an internal trade view.

TD0 uses the US equities source and feed-specific entitlement rules in [Live market data](00_LIVE_MARKET_DATA.md). The spot digital asset adapter serves the later coverage expansion.

## Connector contract

Every connector implements `describe`, `validate_configuration`, `backfill`, `poll_or_stream`, `checkpoint` and `health`. Each batch returns captures, normalized candidate records, provider cursor, coverage interval and quality warnings. Persist the new cursor only after the batch is durably committed. Deduplicate by source record identifier and content digest, with provider sequence rules where applicable.

The source registry records dataset, provider, access route, market scope, history start, latency class, expected cadence, current rights version, permitted processing, attribution, storage retention and budget. Credentials are references to a secret store or environment variable. A successful HTTP response establishes connectivity. It does not establish content quality or permitted downstream use.

## Initial adapters

| Adapter | Initial use | Configuration and behaviour |
| --- | --- | --- |
| `user_import` | CSV/JSON market observations, structured facts and permitted documents | Required import manifest, preview, row validation and duplicate-safe commit |
| `sec_edgar` | Filing metadata, company facts and selected filing documents | Declared contact user agent, bounded requests and accession-aware revisions |
| `fred_alfred` | Economic time series and available vintage history | Owner-provided API key, explicit vintage selection and series-level metadata |
| `ecb_sdmx` | Exchange-rate reference data and selected macro series | SDMX series discovery and validated dimensions, with release cadence shown |
| `coinbase_market` | Configurable spot market stream for the live-data workflow | Public market feed adapter, product discovery, heartbeat and gap repair |
| `permitted_rss` | News and release discovery | Configured permitted feeds, article URL, publication metadata and rights-aware storage |

The catalogue in [source_registry.json](../config/source_registry.json) contains initial configuration. Activation is an application action with a source-specific preflight. One unavailable provider leaves the rest of the system usable.

## Verified provider facts

SEC exposes unauthenticated JSON interfaces for submission history and extracted XBRL facts. Its public API documents also explain source update behaviour and lack of CORS support, so access belongs in the backend. Preserve accession and filing context when extracting facts. [SEC APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)

SEC's current access guidance specifies a maximum of 10 requests per second and a declared user agent. Start AEGIS at a configurable 2 requests per second across all SEC jobs and share the limiter across workers. Use bulk routes for large historical acquisition when appropriate. [SEC access guidance](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data)

FRED/ALFRED supports historical real-time periods and vintage selection. A current historical series can contain revisions, so preserve selected vintages and their availability evidence. Date-granular vintage metadata requires the conservative timing rules in the memory specification. [Real-time periods](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html) [Observation API](https://fred.stlouisfed.org/docs/api/fred/series_observations.html)

ECB publishes a SDMX API for statistical data and metadata. Its exact series selection and response parsing must be verified during implementation. Reference exchange rates are labelled by publication cadence and intended analytical use. The documentation search resolved the provider guidance, while direct page access was unavailable during preparation of this pack. [ECB API overview](https://data.ecb.europa.eu/help/api/overview)

Coinbase documents a public market WebSocket endpoint and a separately authenticated direct endpoint. Implement the public market-data adapter against the current message contract and review applicable data-use terms for the intended deployment. Feed documentation alone does not grant redistribution rights. [Coinbase WebSocket overview](https://docs.cdp.coinbase.com/exchange/websocket-feed/overview)

## Ingestion sequence

Discover source metadata and configured products. Fetch a bounded batch or subscribe to chosen products. Validate transport and message shape. Record raw captures and receipt times. Parse with a pinned parser version. Resolve identity and timestamps. Run quality checks. Commit canonical records, source cursor and outbox events. Build analytical partitions and retrieval indexes asynchronously.

Provider corrections append versions. Re-fetch overlap windows to catch late records, using deduplication to preserve correctness. Historical backfill and incremental ingestion share the same normalization and validation code. A live socket reconnect resumes through a provider-supported recovery route, or records an explicit gap and performs a bounded backfill.

Apply sequence checks according to the selected channel's documented semantics. A filtered subscription can legitimately omit global sequence values. Use the provider's channel-specific heartbeat, trade identifiers or snapshot recovery mechanism to distinguish actual missing data from messages outside the subscription.

## Source freshness

Represent transport, completeness and timeliness independently. Transport states are connected, disconnected, throttled and unconfigured. Timeliness is current, delayed, stale or unknown. Completeness describes coverage gaps and invalid records. Market closure and weekends use instrument calendars so an inactive market is interpreted correctly.

`age_seconds` is measured from the last eligible source event or publication. Store expected delay and cadence separately. Heartbeats prove transport activity, while observations establish market-data freshness. Display timestamps and feed status on charts and analysis outputs.

## Import manifest

Require source name, dataset description, market and instrument identifiers, timezone, units, availability column or derivation, licence/use declaration, date range, file digest and data mode. Preview parsing and show rejected rows before committing. A file with unknown historical availability can support current descriptive analysis with visible limitations. Strict historical experiments use eligible timestamped versions.

PDF/HTML/text imports produce document versions and page or character spans. Table extraction preserves row/column headers, units and source page. OCR results carry extraction confidence and a pointer to the original image. Start with text PDFs and HTML, then add scanned pages and audio transcripts in M8.

## Quality checks

Validate timestamp ordering, timezone interpretation, currency and units, bar high/low consistency, duplicate keys, identifier coverage, revision integrity and source cadence. Price rules depend on asset mechanics because some contracts can have zero or negative values. Apply positive-price validation to the initial spot/equity mechanics only.

For corporate actions, keep unadjusted prices, action events and explicit adjustment factors. Derive adjusted series for a named purpose. Backtest fills use tradable prices and explicit cash/share events. Index constituents and listing histories need historical membership to evaluate a historical universe.

## Coverage expansion

Expose a searchable catalogue of active instruments, earliest usable observations, document coverage, source gaps and rights. Add market adapters through the same contract. A future region can activate independently after identity, calendar, timestamp, permission and quality checks pass.

Full text, model processing, storage and redistribution are separate source permissions. News discovery can retain permitted metadata and link to a publisher when full-text storage is unavailable. Source expiry updates access and derived-cache eligibility. Current permissions apply to historical data queries and exports.
