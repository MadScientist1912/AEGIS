"""Execution credentials are confined to the paper adapter, never the research model."""
from datetime import timedelta
import os
from uuid import uuid4

import httpx

from .policy import instant
from .store import DomainError, now


class FixtureBroker:
    """Durable emulator. Acceptance and transport response are separate events."""
    def __init__(self, store, workspace, lose_response=False):
        self.store, self.workspace, self.lose_response = store, workspace, lose_response

    def lookup(self, client_id):
        with self.store.transaction(self.workspace) as tx:
            return tx.get("broker_order", client_id, False)

    def submit(self, order):
        if order["mode"] != "fixture":
            raise DomainError("BROKER_MODE", "The fixture adapter accepts fixture orders only", 403)
        with self.store.transaction(self.workspace) as tx:
            previous = tx.get("broker_order", order["client_order_id"], False)
            broker = previous or tx.put("broker_order", dict(id=order["client_order_id"],
                broker_order_id="fixture-" + str(uuid4()), client_order_id=order["client_order_id"],
                status="accepted", symbol=order["symbol"], quantity=order["quantity"], side=order["side"]))
        if self.lose_response and not previous:
            raise TimeoutError("Fixture: broker accepted, response intentionally lost")
        return broker

    def cancel(self, client_id):
        with self.store.transaction(self.workspace) as tx:
            order = tx.get("broker_order", client_id, False)
            if not order:
                return None
            order["status"] = "cancelled"
            return tx.put("broker_order", order)


class AlpacaPaperBroker:
    HOST = "https://paper-api.alpaca.markets"

    def __init__(self, *, host=HOST, key=None, secret=None, transport=None):
        if host != self.HOST:
            raise DomainError("LIVE_HOST_FORBIDDEN", "This adapter is compiled for the Alpaca paper host only", 403)
        key = key or os.getenv("APCA_API_KEY_ID")
        secret = secret or os.getenv("APCA_API_SECRET_KEY")
        if not key or not secret:
            raise DomainError("BROKER_UNCONFIGURED", "Paper broker credentials are not configured", 503)
        self.client = httpx.Client(base_url=self.HOST, timeout=10, follow_redirects=False,
            transport=transport, headers={"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret})

    def _request(self, method, path, **kwargs):
        try:
            response = self.client.request(method, path, **kwargs)
        except (httpx.TimeoutException, httpx.TransportError):
            raise TimeoutError("Paper broker outcome is ambiguous; reconcile the original client identifier") from None
        if response.status_code == 404:
            return None
        if response.status_code >= 500:
            raise TimeoutError("Paper broker temporarily unavailable; reconcile before retrying")
        if response.status_code >= 400:
            raise DomainError("BROKER_REJECTED", f"Paper broker returned HTTP {response.status_code}", 502)
        return response.json() if response.content else {"status": "cancel_pending"}

    def submit(self, order):
        if order["mode"] != "broker_paper" or order.get("input_mode") != "live":
            raise DomainError("MODE_MISMATCH", "Only entitled live inputs may reach the paper broker", 403)
        if not order.get("execution_mandate_id") or not order.get("entitlement_id"):
            raise DomainError("MANDATE_REQUIRED", "An account-specific paper mandate and entitlement are required", 403)
        result = self._request("POST", "/v2/orders", json=dict(symbol=order["symbol"], qty=order["quantity"],
            side=order["side"], type="limit", limit_price=order["limit_price"], time_in_force="day",
            client_order_id=order["client_order_id"]))
        return dict(result, broker_order_id=result["id"])

    def lookup(self, client_id):
        result = self._request("GET", "/v2/orders:by_client_order_id", params={"client_order_id": client_id})
        return dict(result, broker_order_id=result["id"]) if result else None

    def cancel(self, broker_id):
        return self._request("DELETE", f"/v2/orders/{broker_id}")

    def account(self):
        return self._request("GET", "/v2/account")

    def positions(self):
        return self._request("GET", "/v2/positions")


def process_order(store, workspace, order_id, broker):
    """Persist attempt before network I/O; an unknown submission is never resubmitted."""
    with store.transaction(workspace) as tx:
        order = tx.get("order", order_id)
        job = tx.get("outbox", order_id)
        if order["status"] in {"filled", "cancelled", "expired", "rejected"}:
            return order
        if job.get("lease_until") and instant(job["lease_until"]) > instant(now()):
            return order
        if order["status"] == "accepted" or order["status"] == "partially_filled":
            return order
        if order["status"] == "cancel_pending":
            action = "cancel"
        else:
            action = "lookup" if order["status"] in {"submitting", "unknown"} else "submit"
        job.update(attempts=job["attempts"] + 1, fence=job.get("fence", 0) + 1,
                   state="running", lease_until=(instant(now()) + timedelta(seconds=20)).isoformat())
        fence = job["fence"]
        if action == "submit":
            order["status"] = "submitting"
        tx.put("outbox", job)
        tx.put("order", order)
        tx.audit("BrokerAttempt", dict(order_id=order_id, action=action, attempt=job["attempts"]))
    result, error = None, None
    try:
        if action == "cancel":
            result = broker.cancel(order["client_order_id"] if isinstance(broker, FixtureBroker) else order["broker_order_id"])
        else:
            result = broker.submit(order) if action == "submit" else broker.lookup(order["client_order_id"])
    except TimeoutError:
        error = "UNKNOWN_SUBMISSION"
    except DomainError as e:
        error = e.code
    with store.transaction(workspace) as tx:
        latest = tx.get("outbox", order_id)
        if latest["fence"] != fence:
            return tx.get("order", order_id)
        order = tx.get("order", order_id)
        latest["lease_until"] = None
        if error or not result:
            order.update(status="unknown" if action != "cancel" else "cancel_pending",
                         exception=error or "LOOKUP_INCONCLUSIVE")
            latest["state"] = "reconcile"
        elif action == "cancel":
            order.update(status="cancelled", reserved_cash="0")
            latest["state"] = "succeeded"
        else:
            order.update(status="accepted", broker_order_id=result["broker_order_id"], exception=None)
            latest["state"] = "succeeded"
        tx.put("outbox", latest)
        tx.put("order", order)
        tx.audit("BrokerReconciled", dict(order_id=order_id, status=order["status"], client_order_id=order["client_order_id"]))
        return order
