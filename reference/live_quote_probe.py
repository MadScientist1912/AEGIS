"""Read-only Alpaca US-equity WebSocket probe. No broker/order interface."""
import argparse
import asyncio
from datetime import datetime, timezone
import json
import math
import os
import sys


def usable_quote(message, symbols, now, max_age):
    if message.get("T") != "q" or message.get("S") not in symbols:
        return None
    try:
        bid, ask = float(message["bp"]), float(message["ap"])
        if not (0 < bid < ask and math.isfinite(ask) and message["bs"] > 0 and message["as"] > 0):
            return None
        timestamp = datetime.fromisoformat(message["t"].replace("Z", "+00:00"))
        if timestamp.tzinfo is None:
            return None
        age = (now - timestamp).total_seconds()
        if not 0 <= age <= max_age:
            return None
    except (KeyError, TypeError, ValueError, OverflowError, AttributeError):
        return None
    return dict(symbol=message["S"], event_time=message["t"], received_at=now.isoformat(),
                age_ms=round(age*1000), bid=bid, ask=ask)


async def observe(socket, key, secret, feed, symbols, max_age):
    authorized = subscribed = False
    latest = {}
    while True:
        batch = json.loads(await socket.recv())
        received = datetime.now(timezone.utc)
        for event in batch:
            kind = event.get("T")
            if kind == "error":
                raise RuntimeError(f"Provider rejected request (code {event.get('code')})")
            if kind == "success" and event.get("msg") == "connected":
                await socket.send(json.dumps(dict(action="auth", key=key, secret=secret)))
            elif kind == "success" and event.get("msg") == "authenticated":
                authorized = True
                await socket.send(json.dumps(dict(action="subscribe", quotes=sorted(symbols))))
            elif authorized and kind == "subscription":
                if not symbols.issubset(event.get("quotes", [])):
                    raise RuntimeError("Required symbols missing from subscription")
                subscribed = True
            elif subscribed:
                quote = usable_quote(event, symbols, received, max_age)
                if quote:
                    ticker = quote["symbol"]
                    stamp = datetime.fromisoformat(quote["event_time"].replace("Z", "+00:00"))
                    if ticker not in latest or stamp > latest[ticker][0]:
                        latest[ticker] = stamp, quote
        now = datetime.now(timezone.utc)
        if set(latest) == symbols and all(0 <= (now-stamp).total_seconds() <= max_age for stamp, _ in latest.values()):
            return dict(feed=feed, observed_at=now.isoformat(), quotes=[latest[s][1] for s in sorted(symbols)])


async def run(args, key, secret):
    from websockets.asyncio.client import connect
    async with connect("wss://stream.data.alpaca.markets/v2/"+args.feed, open_timeout=10, close_timeout=2) as socket:
        result = await asyncio.wait_for(observe(socket, key, secret, args.feed, set(args.symbols), 2), timeout=args.seconds)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feed", required=True, choices=["iex", "sip"])
    parser.add_argument("--symbols", nargs="+", default=["AAPL", "SPY"])
    parser.add_argument("--seconds", type=int, default=60, choices=range(1, 301), metavar="1..300")
    args = parser.parse_args()
    credentials = [os.environ.get(k) for k in ("APCA_API_KEY_ID", "APCA_API_SECRET_KEY")]
    if not all(credentials):
        sys.exit("Market data credentials are unconfigured.")
    try:
        asyncio.run(run(args, *credentials))
    except TimeoutError:
        sys.exit("No complete fresh snapshot before timeout. Check market hours, subscriptions and feed health.")
    except (RuntimeError, OSError, ImportError) as exc:
        sys.exit(str(exc))
