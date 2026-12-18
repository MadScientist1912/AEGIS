# AEGIS financial brain

## Confirmed direction

The owner clarified on 5 December 2026 that AEGIS is to be a persistent financial intelligence system: historical knowledge, incoming live evidence, learning from measured outcomes, algorithm research and better-grounded decisions. Use useful free resources wherever their actual terms permit the intended use. This does not authorise paid contracts, external messages or account-specific trading.

The brain is a versioned state assembled from source evidence and experience. It is not just a chat history, nor is every new observation an instruction to rewrite a foundation model. Knowledge acquisition, model updating, research evaluation and trading promotion are distinct stages.

## Implemented working slice

- Financial brain is now the default local workspace view.
- A real keyless US Treasury Debt to the Penny connector captured 1,000 historical observations, plus their exact source response. Source terms explicitly permit free commercial reuse. A refresh skips unchanged values; a correction appends a new version rather than overwriting history.
- The application checks the public source hourly while it is running. Source release cadence is business-day macro data, **not a real-time trade/quote feed**. A pause control disables future scheduled checks; stopping the app stops its scheduler. Durable next-poll state prevents an app restart from resetting the cadence.
- Canonical facts retain observation dates, exact decimal values, source/capture IDs, revisions and a conservative capture-time availability upper bound. Original publication time remains unknown. An archived observation dated years ago is not eligible as something AEGIS knew then.
- Local Ollama can interpret a frozen snapshot of the latest model-permitted financial facts, with exact evidence IDs, explicit unknowns and next research questions. Model prose remains unreviewed; stored source values are separate. This current brief route uses the latest eligible facts, not a full multi-source semantic research planner.
- The first real-data brief wrongly called the latest observation the sample maximum and described mixed moves as a consistent increase. Its original output is retained for audit, not accepted as a fact. Latest/minimum/maximum, net changes and direction are now computed with exact decimal operations within a single entity/metric/unit group. Default research output shows these checked calculations; unreviewed model prose is collapsed separately. The prompt includes the deterministic comparisons under financial-brain-v2. A valid citation proves record identity, not semantic correctness.
- Strategy experiment verdicts and reasons become immutable, scoped experience records. These are not universal trading rules or retroactive historical features.
- A numerical macro challenger is refitted for a changed source snapshot and reused for an unchanged snapshot. It predicts the next observed debt-balance change using lagged changes and compares Ridge candidates with a persistence baseline on a chronological training/validation/holdout split. Coefficients, transforms, source IDs, errors and a new experimental forecast are versioned.
- A future observation captured after a forecast was created can mature that forecast into an immutable error/persistence-comparison experience. Existing historical rows cannot manufacture a forward outcome. First captured target versions remain distinct from subsequent revisions.
- Neither this macro model nor a brain interpretation can dispatch an order or promote a trading strategy. Foundation-model weights remain unchanged. An improving macro error metric is not evidence of profitable asset selection.

## How to run

To enable scheduled ingestion, set `AEGIS_BRAIN_INGESTION_ENABLED=true` in your private `.env` and restart the API. `Start-Aegis.ps1` starts the API scheduler. The Financial brain page shows its actual runtime/policy state and next check. Polling does not continue with the machine/app stopped; it does not silently fill missed historical first-receipt times after recovery.

Manual ingestion is available through `python -m aegis.cli brain-refresh` or the page's refresh button. The API exposes authenticated `/v1/brain`, `/v1/brain/refresh`, `/v1/brain/policy`, `/v1/brain/research`, `/v1/brain/research/{id}` and `/v1/brain/learn` routes. Mutations require idempotency keys. All new worker tasks, source refreshes, model evaluations and experience records are audited.

Current permissions are checked before ingestion/model use and before showing derived evidence. Revoking a source's display rights hides dependent briefs and evaluations. Revoking model-processing permission prevents model work while permitted source capture can continue. The fixed Treasury connector has no user-controlled URL, API secret, proxy or redirect. Responses are bounded to 2 MB and 1,000 rows per capture.

## Free-source expansion

The 16-entry, reviewed catalogue is in `config/free_resources.json` and the Financial brain interface. It covers Treasury; SEC EDGAR/XBRL; FRED/ALFRED; ECB/ESCB; Eurostat; World Bank; BLS; BEA; ONS; Bank of England; CFTC COT; EIA; Companies House; GDELT; public crypto data; and open-access financial research.

This is an expandable catalogue, not a claim to have discovered or ingested every free resource. Treasury is implemented and observed. The subsequent [price chart slice](PRICE_FORECASTS.md) also connects eight direct ECB reference FX series through a manually refreshed archive; broader ECB SDMX/macro remains pending. The other entries explicitly distinguish pending connectors, configuration and rights review. Free availability does not automatically authorise storage, AI processing, model training, redistribution or a commercial customer product. FRED series can be third-party copyrighted; papers and linked news articles retain their own rights. Original research/strategy catalogues are discovery aids rather than evidence of strategy performance.

Useful official references:

- [Treasury API and reuse licence](https://fiscaldata.treasury.gov/api-documentation/)
- [SEC developer resources and fair access](https://www.sec.gov/about/developer-resources)
- [FRED data-rights terms](https://fred.stlouisfed.org/docs/api/terms_of_use.html)
- [ECB copyright and reuse](https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html)
- [Eurostat reuse](https://ec.europa.eu/eurostat/help/copyright-notice)
- [World Bank default CC BY and metadata exceptions](https://data.worldbank.org/summary-terms-of-use)
- [BLS registration](https://www.bls.gov/developers/api_faqs.htm)
- [BEA API](https://www.bea.gov/open-data)
- [EIA Open Data](https://www.eia.gov/opendata/)
- [Companies House API registration](https://developer.company-information.service.gov.uk/get-started/)

## Resources and decisions needed from the owner

| Priority | Resource or decision | Purpose / current status |
| --- | --- | --- |
| Next free connector | Organisation/application name and a contact email configured as `AEGIS_SEC_USER_AGENT` | SEC request identity; do not invent or send someone else's contact details |
| Next free connector | FRED API registration/key in `AEGIS_FRED_API_KEY` | FRED/ALFRED access; verify application/user key policy and rights for each selected series |
| Optional expansion | Free BEA, EIA and Companies House keys; optional BLS registered key | Set planned variables from `.env.local.example`; adding keys does not itself implement or activate those connectors |
| Continuous operation | Always-on local machine or selected server/cloud, region, storage/backup limits and spending ceiling | The current loop runs only while this local app is alive; no cloud account or paid service has been provisioned |
| Real-time strategies | Provider agreement/dataset rights covering historical and live prices, non-display analysis, AI use, retention and commercial customer output | Macro/reference data and TradingView widgets cannot replace entitled trade/quote inputs |
| Options | Entitled historical/current chains, bid/ask, underlying prices, contract metadata, expiries, multipliers and settlement/assignment rules | Priced options research and validated recommendations remain blocked on this data and their dedicated simulator |
| Research mandate | Priorities within the confirmed global scope: horizons, research frequency, permitted instruments/strategies and risk limits | Current lab assumptions are experimental defaults, not a capital mandate |
| Commercial multi-user deployment | Identity provider/login methods, private/shared workspace policy, hosting/domain and expected users | Tenant isolation, hosted identity and operational acceptance remain implementation work |
| Broader knowledge | Licensed research documents, books, historical datasets or existing provider accounts you wish to connect | Every item retains provenance and per-use permissions; no blanket full-text scraping |

Configure secrets locally in ignored `.env` or the future deployment secret manager; never paste them into chat. No paid purchase, external outreach, binding agreement or actual trade was performed.

## Limits and next learning track

The implemented challenger is a single macro-series experiment. There is no evidence yet that its error metrics generalise, improve trading returns or justify promotion. The source's historical capture is reconstructed and the numerical estimates are approximate floating-point statistics, distinct from exact source dollars. Forward outcome support is implemented and tested; an externally observed future release/maturity still needs elapsed time and a later capture.

The next track is additional permitted connectors and entity/event relationships, evidence-linked research planning, quality-scored experiment memory, price/market-regime models, nested walk-forward evaluation and prospective paper outcomes. Full financial knowledge graphs, broad historical corpora, autonomous research orchestration, options evaluation and hosted multi-user controls remain open. Source errors must stay visible; data growth alone is not a quality benchmark.
