# Intraday paper mandate and broker-data setup

## Revised owner instruction

The owner clarified that AEGIS should day trade, select among markets rather than be tied to EUR/USD, use a USD 1,000 paper fund, target profit strictly above USD 300 and control cumulative loss at USD 200. There is **no USD 800 cash lock**. The USD 800 equity level is a loss-control trigger, not a guaranteed liquidation floor. The new numeric policy uses USD 10 planned stopped loss per trade and USD 50 daily loss as starting experimental limits, no leverage/shorts, and a flatten instruction five minutes before an instrument's session close. A stop/gap or stale data can produce losses beyond the planned budget. Profit above 30% is an aggressive objective, not a promise or a validated forecast.

Applying the revision archives the previous daily-reference mandate, preserves actual capital/journals/dates/results and disables its ECB conversions. It does not reset the fund or relabel daily-reference history as intraday performance. The previous daily experiment is superseded. An eligible live-feed/session/valuation adapter must be verified before intraday forward simulation becomes active. Current execution status is awaiting intraday data, with all real/broker order routes disabled.

For an existing intraday trial, run `python -m aegis.cli paper-daily` to check the fund's readiness. The command skips legacy ECB conversions. Any recurring status checks are local to the installation.

## Angel One SmartAPI: owner setup

1. Open [Angel One SmartAPI](https://smartapi.angelone.in/) and register/sign in with your Angel One account. Complete any account verification yourself.
2. Create the API application required by the current portal and follow its authentication/TOTP and applicable IP-registration requirements. Exact portal steps can change; use the official interface and [documentation](https://smartapi.angelone.in/docs/MarketData).
3. Through the official session/login flow obtain the app API key and current JWT. Login requires your client code, PIN and TOTP; **AEGIS's read-only data adapter does not collect or store your PIN or TOTP seed**. Session renewal remains an owner step; documented sessions end at midnight or logout.
4. In the existing ignored `aegis/.env`, configure the fields below, matching your actual local/public IP and MAC information required by SmartAPI. Do not copy sample network identifiers from SDK code, and never paste credentials in chat.
5. Restart AEGIS. In Day trading record the permitted local data-use scope. API access is not a blanket commercial/multi-user data licence. Customer display/redistribution remains disabled pending separate rights.

```dotenv
AEGIS_ANGEL_API_KEY=
AEGIS_ANGEL_API_BASE=https://apiconnect-v2.angelone.in
AEGIS_ANGEL_JWT=
AEGIS_ANGEL_LOCAL_IP=
AEGIS_ANGEL_PUBLIC_IP=
AEGIS_ANGEL_MAC=
```

The adapter supports two fixed read-only data routes on the configured official Angel One host. It defaults to apiconnect-v2.angelone.in, with no automatic fallback. Only that host and the official IPv4 host are allowed; arbitrary URLs cannot receive the credentials. The [v2 documentation](https://smartapi.angelone.in/docs/MarketData) says to configure IPv6 as a primary/secondary app IP when using v2. Verify the actual network identifiers and registered public address locally.

POST /v1/broker-data/angelone/candles accepts exchange NSE/BSE/NFO/BFO/MCX, numeric symboltoken, ONE_MINUTE/FIVE_MINUTE/FIFTEEN_MINUTE, and fromdate/todate in provider-local `YYYY-MM-DD HH:MM` format, limited to five days. POST /v1/broker-data/angelone/quotes forwards schema-validated FULL/OHLC/LTP requests with 1–50 unique exchange/token pairs to `https://apiconnect-v2.angelone.in/rest/secure/angelbroking/market/v1/quote/`. It preserves fetched and unfetched results separately in the capture and reports their counts. A response or successful snapshot is not proof of fresh two-sided quotes, subscription health, permission to trade or an operational intraday loop.

Both capture routes require recorded storage/analysis/display permission. Symbol tokens and account exchange permissions must be verified against the provider. They store the provider response and return safe capture summaries, not credentials or an account profile. Retrieval has a sixty-second application cooldown, deliberately more conservative than the provider's documented quote limit; this manual capture route is not a one-second streaming loop.

Prices remain in their provider-native currency and are not silently treated as USD. Angel One Indian-market data normally needs INR valuation/contract/tick/lot/cost inputs and a suitable FX input before USD paper sizing. Historical capture is not a connected live stream. Live subscription, clock health, session calendars, quote freshness/spreads, outage recovery and actual prospective paper execution remain integration/acceptance work.

## Trading 212

Create an API key in the Trading 212 account's API settings if available for your account. Select **metadata/read scope only**; no order permission is needed. Save key and secret locally. Choose demo or live explicitly, then restart AEGIS:

```dotenv
AEGIS_T212_ENV=demo
AEGIS_T212_API_KEY=
AEGIS_T212_API_SECRET=
```

The read-only adapter uses HTTP Basic authentication and GET /api/v0/equity/metadata/instruments. It captures the accessible catalogue, including native currency/type metadata, subject to your account's permissions. [Official instrument endpoint](https://docs.trading212.com/api/instruments/instruments). A catalogue is not a price history or live feed. No Trading 212 intraday candle or quote route is implemented or claimed. [Official API documentation](https://docs.trading212.com/).

## Current scanner and risk helpers

Day trading → Scan available universe screens every currently permitted imported price dataset plus the connected ECB reference series. It reports actual scope, counts and exclusions. Minute-bar imports can be prioritised by trailing 5/20-bar momentum for research; this is not a profitability estimate. All current imports remain historical research. Daily ECB observations are excluded from intraday entries. An instrument catalogue can expand discovery but cannot count as a price scan. Stocks/ETFs, crypto and forex require eligible feeds; commodities/futures/options additionally require dedicated contract simulators. No claim to have scanned every global asset is made.

The numerical risk-plan helper limits estimated stopped loss, including assumed round-trip costs, by the per-trade, daily and cumulative budgets and cash buying power. The exit guard prioritises cumulative/daily halts, the strictly-above-30% target and the session flatten cutoff. These helpers are tested components; they are not yet an observed live paper execution loop. They do not enforce a fictitious reserve or hide gap losses by clipping equity to USD 800.

Authenticated APIs: GET /v1/day-trading, POST /v1/day-trading/revise, POST /v1/day-trading/scan, and the two fixed broker-data capture routes. Secrets remain server-side. No generic broker URL, order endpoint, token refresh, login/PIN collection or proxy is exposed. Malformed/error responses are sanitised to avoid echoing sensitive provider details. No new dependency is needed beyond the pinned HTTPX runtime.
