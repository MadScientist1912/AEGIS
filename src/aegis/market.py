"""Read-only entitled quote capture, connection generations and conservative health."""
import asyncio
from datetime import datetime, timezone
import json
import os
import time
from uuid import uuid4

from .policy import D, instant, quote_errors
from .store import DomainError, now


def market_session(at):
    import exchange_calendars as xcals
    import pandas as pd
    calendar = xcals.get_calendar("XNYS")
    minute = pd.Timestamp(instant(at)).floor("min")
    return bool(calendar.is_open_on_minute(minute))


def disconnect(tx, source_id, reason="disconnected"):
    health = tx.get("feed_health", source_id, False) or dict(id=source_id, generation=0)
    health.update(connected=False, subscribed=[], generation=health["generation"] + 1,
                  reason=reason, gap_start=now(), clock_healthy=False)
    tx.put("feed_health", health)
    tx.audit("SourceHealthChanged", dict(source_id=source_id, connected=False, reason=reason))
    return health


def ingest_quote(tx, message, source_id, feed, generation, subscribed, received_at=None, monotonic=None):
    if message.get("T") != "q":
        return None
    health = tx.get("feed_health", source_id, False)
    if not health or not health.get("connected") or health["generation"] != generation:
        raise DomainError("CONNECTION_GENERATION", "Quote belongs to an invalid connection generation")
    received_at = received_at or now()
    quote = dict(id=str(uuid4()), symbol=message["S"], bid=str(message["bp"]), ask=str(message["ap"]),
        bid_size=str(message["bs"]), ask_size=str(message["as"]), size_unit="provider_quote_units",
        event_at=message["t"], received_at=received_at, monotonic_receipt=monotonic or time.monotonic(),
        source_id=source_id, feed=feed, generation=generation,
        subscribed=message["S"] in subscribed, conditions=message.get("c", []), data_mode="live")
    errors = quote_errors(quote, received_at, feed, generation)
    quote["quality_errors"] = errors
    tx.put("quote", dict(quote, id=f"{source_id}:{message['S']}"))
    source = tx.get("source", source_id)
    if source["permissions"].get("storage"):
        tx.put("quote_capture", quote, immutable=True)
    health.update(last_receipt=received_at, subscribed=sorted(subscribed), feed=feed)
    tx.put("feed_health", health)
    return quote


async def stream_quotes(store, workspace, source_id, feed, symbols, stop=None, connect=None):
    import websockets
    if feed not in {"iex", "sip"}:
        raise DomainError("INVALID_FEED", "Explicitly choose iex or sip. There is no fallback.")
    key, secret = os.getenv("APCA_API_KEY_ID"), os.getenv("APCA_API_SECRET_KEY")
    if not key or not secret:
        raise DomainError("FEED_UNCONFIGURED", "APCA_API_KEY_ID and APCA_API_SECRET_KEY are required", 503)
    with store.transaction(workspace) as tx:
        source = tx.get("source", source_id)
        if not source["permissions"].get("analysis"):
            raise DomainError("SOURCE_RIGHTS", "Configure automated-use rights before streaming", 403)
    stop = stop or asyncio.Event()
    connector, delay = connect or websockets.connect, 1
    while not stop.is_set():
        with store.transaction(workspace) as tx:
            health = disconnect(tx, source_id, "connecting")
            generation = health["generation"]
        try:
            async with connector(f"wss://stream.data.alpaca.markets/v2/{feed}", max_queue=128,
                                 ping_interval=20, ping_timeout=10) as socket:
                await socket.send(json.dumps(dict(action="auth", key=key, secret=secret)))
                subscribed, authenticated = set(), False
                while not stop.is_set():
                    batch = json.loads(await asyncio.wait_for(socket.recv(), timeout=30))
                    for message in batch:
                        if message.get("T") == "error":
                            raise DomainError("FEED_AUTH_OR_SUBSCRIPTION", f"Provider rejected stream (code {message.get('code')})", 503)
                        if message.get("T") == "success" and message.get("msg") == "authenticated":
                            authenticated = True
                            await socket.send(json.dumps(dict(action="subscribe", quotes=sorted(symbols), trades=sorted(symbols))))
                        elif message.get("T") == "subscription" and authenticated:
                            subscribed = set(message.get("quotes", [])) & set(symbols)
                            with store.transaction(workspace) as tx:
                                health = tx.get("feed_health", source_id)
                                health.update(connected=True, subscribed=sorted(subscribed), reason=None,
                                    clock_healthy=False, trading_status="unknown", feed=feed)
                                tx.put("feed_health", health)
                        elif message.get("T") == "q" and message.get("S") in subscribed:
                            with store.transaction(workspace) as tx:
                                ingest_quote(tx, message, source_id, feed, generation, subscribed)
                        elif message.get("T") == "t" and message.get("S") in symbols:
                            with store.transaction(workspace) as tx:
                                source = tx.get("source", source_id)
                                if source["permissions"].get("storage"):
                                    tx.put("trade_capture", dict(id=str(uuid4()), source_id=source_id,
                                        feed=feed, generation=generation, received_at=now(), message=message), immutable=True)
                    delay = 1
        except DomainError:
            with store.transaction(workspace) as tx:
                disconnect(tx, source_id, "provider_rejected")
            raise  # Authentication never silently falls back to another feed.
        except (OSError, TimeoutError, websockets.ConnectionClosed):
            with store.transaction(workspace) as tx:
                disconnect(tx, source_id, "stream_gap")
            try:
                await asyncio.wait_for(stop.wait(), delay)
            except TimeoutError:
                pass
            delay = min(delay * 2, 30)
        finally:
            with store.transaction(workspace) as tx:
                disconnect(tx, source_id, "stream_stopped")
