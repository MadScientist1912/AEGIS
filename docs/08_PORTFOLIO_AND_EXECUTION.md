# Portfolio simulation and execution

TD0 implements the USD equity subset and broker paper adapter in [the trading design](00_TRADING_ALGORITHM_AND_AUTOMATION.md) first. Later milestones generalize the same services.

## Shared simulator

Implement one first-party event-driven simulator used by historical experiments and forward paper operation. Event input, clock and fill model are adapters. Strategy logic, accounting and risk checks use the same domain operations in both modes.

The first mechanics cover cash equities, ETFs, spot FX and spot digital assets with explicit quantities, currencies and trading calendars. Model spot FX as a conversion between two cash balances with a recorded rate and fee. Derivative contracts enter the simulator only after their contract-specific mechanics are implemented and tested in M8.

## Event ordering

Use a deterministic ordering of simulated time, event phase, provider sequence when available and stable event ID. Define phases for source availability, corporate actions, marks, strategy decisions, policy evaluation and fills. A decision based on a completed bar becomes executable at the next permitted execution event. The same bar's final values cannot determine an earlier fill.

An event log includes all inputs, seeds and ordering parameters. Replay must reproduce ledger entries exactly and numerical model outputs within documented tolerance. Strategy modules receive a read-only snapshot and a typed proposal interface.

## Fill assumptions

The first bar model executes market orders at the next eligible bar open with configured spread and slippage. Limit orders require a documented intrabar rule. When bar high/low cannot establish event order, apply a declared conservative rule or defer the fill. Apply an explicit participation cap to bar volume and carry unfilled quantity forward until expiry.

Forward paper mode can use quotes or trades where the source supports them. Model fee schedule, minimum order size, tick size, lot size, settlement assumptions and unavailable liquidity. Record each fill-model version. Source outages and stale marks produce a deterministic hold or rejection according to the mandate.

## Ledger design

Use decimal arithmetic with explicit rounding policies. Store transaction IDs, portfolio, instrument/currency, posting date, account, debit, credit, quantity, source event and reversal links. Every journal transaction balances by currency and accounting unit. Cross-currency conversions use clearing accounts with explicit FX amounts and rates, balancing each currency's postings separately.

Maintain cash accounts, asset-cost accounts, fee expense, realized profit/loss, dividends and FX clearing. Keep position quantity and cost basis in a reconciled subledger. Mark-to-market valuation is a separate versioned valuation record. State the cost-basis method and apply it consistently.

For a purchase of 10 shares at 20 currency units with a fee of 1, debit the asset-cost account 200 and fee expense 1, then credit cash 201. Position quantity increases by 10. Under a later mark of 22, unrealized gain is 20 and portfolio value reflects cash plus marked assets. Sell and reversal fixtures must reconcile realized gain, cash and remaining basis.

Maintain portfolio base currency, native-currency cash and holdings, historical FX rates and valuation timestamps. Each NAV links to marks and FX observations. A stale mark results in an explicit valuation status and the configured risk behaviour.

## Corporate actions and historical universes

Splits update quantity and per-share basis while preserving total basis. Dividends create receivable/cash events with declared timing. Delistings and mergers require explicit outcomes. Retain point-in-time universe membership and identifier changes. Total-return analysis and execution accounting must declare their treatment of distributions.

## Risk decisions

Evaluate source permission, price availability, source freshness, strategy state, position size, concentration, gross/net exposure, currency exposure, leverage, available cash, liquidity and portfolio halt state. Policy versions contain values and units. All defaults in fixture profiles are test settings, and the owner supplies the research mandate for a real portfolio dataset.

Evaluate the current portfolio plus outstanding order reservations. Reserve cash/exposure atomically when accepting a paper order. Lock or version the portfolio during check-and-reserve so concurrent individually valid orders cannot exceed the joint limit. Release reservations on cancellation, rejection or expiry. Recheck relevant limits when delayed orders reach execution.

Record allow/deny, policy version, evaluated inputs, reason codes and any authorised override with expiry. Learned models can propose actions. The deterministic policy service owns the final admissibility decision.

## Research and promotion

Strategies first pass reproducibility, temporal validity, cost modelling and baseline comparisons. Paper promotion binds a strategy version, model version, universe, mandate and source set. A changed strategy version requires a new evaluation record. Multi-user review uses a reviewer distinct from the author. A local owner-only profile records an explicit self-review and identifies its review mode without manufacturing another identity.

## Live activation after paper integration

TD0 implements broker execution using paper credentials. M9 enables real-money operation for a specifically selected broker and owner mandate. Account credentials stay inside a broker adapter. Model tools receive only typed proposal capabilities. Broker-specific work includes sandbox integration, account-state reconciliation, unique client order IDs, partial fills, cancellations, market-session rules and recovery from ambiguous submission outcomes.

On a submission timeout, reconcile by the broker's order identifier before retrying. Real execution introduces broker, jurisdiction, account-permission and operating requirements to resolve for the selected deployment. The M9 acceptance report records those concrete decisions and the explicit execution authorization.

## Required invariants

Every fill has one logical effect even when replayed. Cash and position changes reconcile to journal entries. Open-order reservations are included in exposure. Currency conversions use eligible rate versions. Reversal records preserve the original event. Portfolio halts survive service restart. Stored experimental results retain their original snapshot when source data is corrected.
