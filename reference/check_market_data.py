"""Offline checks only. No network or broker calls."""
import asyncio
import json
from datetime import datetime, timedelta, timezone
import unittest
from live_quote_probe import observe, usable_quote


class MarketChecks(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(timezone.utc)
        self.q = dict(T="q", S="A", bp=11, ap=12, bs=1, **{"as":1}, t=self.now.isoformat())

    def evaluate(self, **overrides):
        return usable_quote(self.q | overrides, {"A"}, self.now, 2)

    def test_current(self):
        self.assertEqual(self.evaluate()["bid"], 11)

    def test_stale(self):
        self.assertIsNone(self.evaluate(t=(self.now-timedelta(seconds=3)).isoformat()))

    def test_future(self):
        self.assertIsNone(self.evaluate(t=(self.now+timedelta(seconds=1)).isoformat()))

    def test_locked(self):
        self.assertIsNone(self.evaluate(bp=12))

    def test_size(self):
        self.assertIsNone(self.evaluate(bs=0))

    def test_wrong_symbol(self):
        self.assertIsNone(self.evaluate(S="B"))

    def test_protocol(self):
        batches = [[{"T":"success","msg":"connected"}],[{"T":"success","msg":"authenticated"}],
                   [{"T":"subscription","quotes":["A","B"]}],[self.q],[self.q | {"S":"B"}]]
        sent = []
        class Socket:
            async def recv(self):
                return json.dumps(batches.pop(0))
            async def send(self, message):
                sent.append(json.loads(message)["action"])
        out = asyncio.run(observe(Socket(), "fixture", "fixture", "iex", {"A","B"}, 2))
        self.assertEqual(sent, ["auth", "subscribe"])
        self.assertEqual([r["symbol"] for r in out["quotes"]], ["A","B"])


if __name__ == "__main__":
    unittest.main()
