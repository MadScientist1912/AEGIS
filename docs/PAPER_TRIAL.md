# Twenty-day paper experiment

**Superseded by the owner's intraday clarification.** The locked-reserve daily ECB mode below is archived history, not the current mandate. See [day-trading setup](DAY_TRADING_SETUP.md): no cash lock, maximum USD 200 loss control, profit target above USD 300, asset-independent selection and awaiting eligible intraday data. The daily ECB conversion runner is disabled for the revised fund.

The owner requested daily paper testing for the next twenty days with USD 1,000 and a maximum 20% loss relative to starting capital. This is interpreted as twenty **calendar** days, with checks at 17:30 Europe/London. The campaign starts the day after creation. A campaign created on 5 December 2026 covers 6–25 December, including weekends and Christmas. These are not twenty trading sessions.

## What runs

The default Paper trading view shows the actual campaign, next-check countdown, daily equity records, risk budget, conversion journal and a separate historical replay. The existing Charts view retains price forecasts and markers. The paper mandate freezes a fixed 20/60-observation EUR/USD trend policy with a two-way-cost deadband, a ten-basis-point fee per side and no leverage/shorts. It is an experimental shadow test despite the prior research rejection; it does not promote the model or route broker orders. No real money is deposited or spent.

The initial historical comparison replays the latest twenty **observations** from a flat USD 1,000 account. It uses the same conversion/risk functions as forward operation. A prior close determines the next reference-observation fill. That reconstructed backtest is separate from the prospective calendar-day record. It cannot establish future results or promise profitability; a flat result with no trades is not evidence of an edge.

Each due daily cycle refreshes the keyless direct ECB archive, evaluates current source rights and captures an eligible fresh observation. Numerical forecasts are saved alongside a daily record when new data exists. Trading decisions are the frozen trend rule, not language-model outputs or the newly selected forecast model. The next new reference observation may fill a prior pending decision; the same observation cannot both trigger and fill it. Prices, quantities, fee rounding and cash use Decimal. Currency-conversion postings balance independently in USD and EUR through FX clearing accounts.

## The loss control

USD 800 is locked in USD cash. Entry budget, including fees, is the smaller of USD 200 and cash above that reserve. Only positive EUR holdings are permitted; no borrowing, shorts or external charges exist. Net liquidation estimates reserve the capped exit fee. Under these positive-price, bounded-fee simulation assumptions, the reserve cannot be spent and equity cannot fall below USD 800. The account can lose the entire deployable USD 200. The 20% limit is relative to **initial** capital, not the highest later equity; peak drawdown is reported separately. This mathematical simulator constraint is not a guarantee for a real broker, leveraged FX, credit/custody risk or unmodelled charges. Risk tests cover repeated losses and severe price gaps.

## Quiet days, gaps and the end

ECB rates are informational daily reference data, not executable bid/ask quotes. The ECB normally releases on working days, so weekend/holiday checks can record no new data. Last-known valuations remain explicitly labelled and their observation dates stay visible. A stale reference does not create a fill. Source failure/rights revocation blocks new model work and conversions and creates an operational failure record. Missed daily checks are marked missed during recovery; no backdated fills are manufactured. A multi-observation capture gap cancels the pending conversion rather than pretending to execute at an unobserved historic price.

The runner stops after the twentieth scheduled date. It cancels pending decisions. If EUR remains and no fresh terminal observation exists, the result is `completed_unliquidated`: holdings and the last-known net liquidation estimate remain visible. It does not invent a terminal broker fill. A forward result cannot be known on the setup date.

## Scheduling and operations

The API's internal minute loop checks due campaign dates while `AEGIS_PAPER_SCHEDULER_ENABLED=true` (default in Settings.load). It does nothing before the next due instant, and the persistent date key makes overlapping runner/API calls idempotent. The independent one-shot runner is:

```powershell
# Run from the repository root.
.\.venv\Scripts\python.exe -m aegis.cli paper-daily
```

The command reads the local database even when the web app is closed. Scheduling is specific to each installation. Under the revised intraday policy, this command reports readiness and skips daily ECB conversions.

Authenticated API endpoints are GET /v1/paper-trial, POST /v1/paper-trial/start and POST /v1/paper-trial/check. Mutation idempotency keys are required. Repeated start requests return the same mandate and cannot refill/reset the fund. Source rights are rechecked on idempotent start replay. The worker is fenced; a cancellation before publication blocks the daily update. Ledger, daily records and fills survive restart. Tests use separate temporary databases and do not advance the owner's actual twenty-day campaign.

Source: [ECB reference-rate publication and informational-use notice](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html). Original data is available free from the ECB; AEGIS valuations, simulations and forecasts are modified calculations. [Reuse conditions](https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html).
