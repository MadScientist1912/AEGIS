# Strategy lab: runnable research workflow

Open Strategy lab at the local AEGIS workspace. Start Ollama with `Start-LocalAI.ps1` if the model is unavailable. Enter a research objective, select the explicitly synthetic tape or an entitled imported dataset, specify positive one-way costs, and select **Design and test strategy**.

The current local model proposes up to three typed trend/mean-reversion rules. Each includes its parameters, thesis, falsification condition and training-evidence ID. It may suggest an **unpriced** defined-risk options structure, or decline one. No generated Python is executed. This is an initial restricted strategy language, not general algorithm synthesis.

The default input contains 420 synthetic observations. The split is 252 training, 84 validation and 84 holdout. The LLM sees only training-window statistics and identity, never validation/holdout prices or returns. The selected candidate maximizes validation net return subject to at least two closed validation trades, positive net return and no more than 5% full-account drawdown. These are provisional research gates, not a capital mandate.

For each period the simulator begins with 10,000 cash units, enters a ten-percent cash sleeve, respects the supplied quantity step and permits long/flat positions only. It computes signals from the preceding mature close and fills at the following bar open. Fees/spread/slippage are represented as the supplied proportional one-way cost. Open terminal holdings reserve an exit cost. Validation and holdout each start flat; this split-reset convention is explicit and is not a continuous production portfolio replay.

The selected rule is then tested on holdout at normal and doubled costs. A same-sleeve buy/hold reference is shown. A nonpositive holdout, fewer than two closed holdout trades, failure to outperform the reference, nonpositive doubled-cost result or drawdown over 5% causes rejection. Even a passing candidate is only a candidate for further testing. Historical rule action is distinct from the live action, which is ABSTAIN throughout this research route.

## Dataset import

POST `/v1/strategy/datasets` or use the JSON file picker. Required fields:

| Field | Meaning |
| --- | --- |
| source_id | Existing source with current storage and analysis rights; built-in fixture source cannot authorize uploads |
| symbol | Instrument identifier, up to 100 characters |
| asset_class | `stock` or `crypto` in this initial cash/spot evaluator |
| quantity_step | Decimal string, positive and no greater than 1; defaults to `1` |
| bars | 360–5,000 observations in increasing time order |

Each observation contains `open_at`, `close_at`, `available_at` as timezone-aware timestamps, and `open`, `high`, `low`, `close`, `volume` as decimal strings. Open must precede close; availability cannot precede close or lie in the future. Every observation must be available before the next opens. Prices must be positive with valid high/low bounds, volume nonnegative. Duplicate/unordered or late-available bars are rejected. Missing historical availability must not be invented to satisfy this contract; use a future adapter that explicitly models unknown availability instead.

The import is immutable and hashed. It is labelled `imported_historical_reconstruction`, because vendor/archive availability alone does not establish AEGIS's historical receipt. Local-model processing requires the source's current `model_processing` permission in addition to analysis/storage. Result access rechecks current permissions, including display. Revocation removes the result from listings and blocks direct retrieval. No API or model credential belongs in an uploaded dataset.

Start a run with POST `/v1/strategy/research`: `objective`, optional `dataset_id` (null selects synthetic), and `one_way_cost_bps`. Poll the returned `/v1/jobs/{id}` and retrieve `/v1/strategy/research/{result_id}`. Lists are available at `/v1/strategy/datasets` and `/v1/strategy/research`. Mutations use authenticated owner context and idempotency keys. The persistent job/audit system records accepted, failed, cancelled and completed runs.

## Reproducibility and limits

The result freezes data hash, source version, training packet, model digest, prompt/protocol version, exact design/hash, costs, split windows, fills, curves, rejection reasons and assumptions. Repeated research can still cause selection bias: a single visible holdout is not sealed governance or nested walk-forward. No confidence probability, statistical significance or expected live profitability is inferred.

Volume/liquidity/impact constraints, dividends, splits, delisting universes, financing, tax, shorts, leveraged futures/FX mechanics and actual venue lot/min-notional constraints are absent from this first lab evaluator. Its standalone simulated cash sleeve is not the authoritative account ledger. Ledger/broker validation remains on the existing guarded paper-execution route. No strategy-lab result can automatically dispatch there.

Options output is hypothesis-only. Contract selection, premiums, volatility, Greeks, expiry/exercise/assignment, margin and multi-leg fills need separate data and evaluation. See [Options Industry Council strategies](https://www.optionseducation.org/strategies/all-strategies). A spot backtest is not evidence for an option's outcome.

The first browser-observed model run reversed the legs of a bull-call spread in its rationale. That raw output remains in its immutable audit record. The product now uses fixed first-party construction templates instead of model prose for option legs, labels interpretations unreviewed, and separates the actual compiled numerical rule from the model's proposed falsification narrative. The prompt was advanced to strategy-designer-v2. This regression is tested with deliberately incorrect model rationale. References: [bull-call spread](https://www.optionseducation.org/strategies/all-strategies/bull-call-spread-debit-call-spread), [bear-put spread](https://www.optionseducation.org/strategies/all-strategies/bear-put-spread).

Commercial-data and product acceptance requirements are in [PRODUCT_DIRECTION.md](PRODUCT_DIRECTION.md). The public Coinbase/Binance sources reviewed were not activated or downloaded for this AI workflow because their published terms do not cover the requested use without additional rights.
