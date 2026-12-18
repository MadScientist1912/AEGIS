# Price forecasts and chart signals

Open Charts → AEGIS forecasts & signals at http://127.0.0.1:3140/. Refresh free ECB history, select a dataset and generate a forecast. TradingView charts remain a separate tab. AEGIS never extracts prices from the TradingView widget.

## Real source and permissions

The keyless ECB historical euro reference-rate archive supplies EUR/USD, EUR/GBP, EUR/JPY, EUR/CHF, EUR/INR, EUR/AUD, EUR/CAD and EUR/NZD. Each dataset retains its latest 1,000 observations as exact decimal strings and cites the decompressed original CSV capture. Captures retain the archive SHA-256 and first receipt. Unchanged snapshots reuse their immutable datasets; corrections create new snapshots and preserve old reports. Refreshes have a five-minute server cooldown. Refresh is manual in this slice; the Treasury scheduler does not refresh prices.

The [ECB reuse conditions](https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html) permit free reuse with attribution, accurate reproduction, modified-data disclosure and notice to purchasers that the original is free. These notices appear in the chart. This applies to direct ECB statistical data, not named-author papers or an inferred blanket licence for other feeds. Reviewed 5 December 2026.

[ECB reference rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html) normally update around 16:00 CET on working days. They are informational reference observations; the publisher discourages using them for transactions. This implementation does not claim real-time executable FX quotes, provider tick data, crypto/stocks/options coverage, or original historical first-receipt timestamps. Imported permitted stock/spot OHLC datasets from Strategy lab can also be selected. Synthetic inputs remain explicitly labelled and are never silently substituted.

## Forecast protocol

Choose 1, 5 or 20 future observations. Future x-axis steps are observation counts, not fabricated trading dates. Prices are produced by deterministic statistical models, not language-model prose. Candidates are persistence and trailing log-return drift with 20/60/120-observation windows. The first 60% is initial history, the next 10% selects the candidate on MAE, the next 15% calibrates an empirical absolute log-error allowance, and the last 15% is a holdout. Each origin sees only its already observed prefix. Horizon labels crossing a split boundary are excluded from the preceding segment. Calibration never uses holdout targets.

The chart shows the latest-origin projection and nominal 90% empirical error ranges for each step. The page reports actual holdout MAE, persistence MAE and observed range coverage. Financial time series are dependent/nonstationary, and overlapping horizons are dependent: these bands are not guaranteed coverage or investment confidence. Forecast values and statistical estimates are approximate floating-point calculations; source prices remain exact strings.

## Signals and simulation

Markers are historical decisions of a separately specified fixed 20/60 moving-average trend rule, with a two-way-cost deadband. They are not orders and do not claim to be derived from the displayed forecast. BUY enters a simulated long, SELL exits it, and HOLD preserves state. The state begins flat at holdout start. A decision follows the observed reference value; its illustrative fill uses the next observation, never the same observation. Costs apply on both sides and terminal exit costs are reserved. The final marker may have no subsequent fill.

The simulated sleeve uses full notional without leverage or shorting. There is no executable FX spread/venue/contract, financing, market-impact, dividends/splits or options model. Compare this illustrative rule with cash and a cost-matched buy/hold reference. Insufficient trades, poor net performance, a forecast failing to beat persistence or poor range coverage produce ABSTAIN. All results remain unpromoted and the live action is always ABSTAIN until a separately validated real-time feed, strategy and mandate exist. Do not equate simulated reference-price returns with achievable FX account returns.

## Persistence and access

Authenticated APIs: GET /v1/prices; POST /v1/prices/refresh; POST /v1/prices/forecast; GET /v1/prices/forecast/{id}. Refresh uses durable fenced jobs. Forecast mutations require idempotency keys, preserve data/model/protocol versions and survive restart. Current source storage/analysis/model/display permissions are checked; revocation hides dependent reports, including repeated idempotent requests. Hosted tenant authentication remains separate work.

No paid account, secret or broker connection is required for this ECB slice. Actual stock, crypto, derivatives and live executable quotes still require suitable permitted sources and connector work.
