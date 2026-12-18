import pytest
from aegis.config import WORKSPACE
from aegis.market import disconnect, ingest_quote, market_session
from aegis.policy import quote_errors
from aegis.store import DomainError


def test_disconnect_invalidates_old_cached_quotes(store):
    with store.transaction(WORKSPACE) as tx:
        source=next(s for s in tx.list("source") if s["slug"]=="synthetic")
        h=disconnect(tx,source["id"])
        h.update(connected=True,subscribed=["ASTR","SPY"])
        tx.put("feed_health",h)
        q=ingest_quote(tx,dict(T="q",S="ASTR",bp=100,ap=100.02,bs=10,**{"as":10},t="2026-01-12T14:35:01Z"),
            source["id"],"sip",h["generation"],{"ASTR","SPY"},received_at="2026-01-12T14:35:01.1Z")
        h=disconnect(tx,source["id"])
        assert "CONNECTION_GENERATION" in quote_errors(q,"2026-01-12T14:35:01.5Z","sip",h["generation"])
        with pytest.raises(DomainError,match="generation"):
            ingest_quote(tx,dict(T="q",S="ASTR"),source["id"],"sip",h["generation"]-1,{"ASTR"})


def test_regular_session_holiday_and_dst_calendar():
    assert market_session("2026-01-12T14:35:00Z") is True
    assert market_session("2026-07-06T13:35:00Z") is True
    assert market_session("2026-12-25T14:35:00Z") is False
    assert market_session("2026-01-12T13:35:00Z") is False
