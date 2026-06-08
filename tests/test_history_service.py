"""Unit tests for HistoryService cache + dispatch."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from PySide6.QtCore import QThreadPool

from stock_pulse.domain.models import Candle, Quote, Range
from stock_pulse.services.history_service import HistoryService


class _FakeProvider:
    """Tiny provider stub — counts calls per ``(symbol, range)``."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, Range]] = []

    def quotes(self, symbols: Sequence[str]) -> Mapping[str, Quote]:
        return {}

    def history(self, symbol: str, range_: Range) -> Sequence[Candle]:
        self.calls.append((symbol, range_))
        return [
            Candle(
                timestamp=datetime(2026, 5, 10, tzinfo=UTC),
                open=Decimal("10"),
                high=Decimal("11"),
                low=Decimal("9"),
                close=Decimal("10.5"),
                volume=1000,
            )
        ]


@pytest.mark.gui
def test_request_dispatches_then_caches(qt_app):
    provider = _FakeProvider()
    pool = QThreadPool()  # isolated pool per test
    service = HistoryService(provider, thread_pool=pool)

    received: list[tuple[str, Range, list[Candle]]] = []
    service.history_ready.connect(lambda s, r, c: received.append((s, r, list(c))))

    service.request("AAPL", Range.WEEK)
    pool.waitForDone(2_000)
    # Allow the signal to be delivered on the main thread.
    qt_app.processEvents()

    assert provider.calls == [("AAPL", Range.WEEK)]
    assert received
    assert received[0][0] == "AAPL"

    # Second request hits the cache — no new provider call, but emit still fires.
    received.clear()
    service.request("AAPL", Range.WEEK)
    qt_app.processEvents()
    assert provider.calls == [("AAPL", Range.WEEK)], "cache miss on repeat request"
    assert received, "signal should still fire from cache"


@pytest.mark.gui
def test_invalidate_drops_symbol(qt_app):
    provider = _FakeProvider()
    pool = QThreadPool()
    service = HistoryService(provider, thread_pool=pool)

    service.request("AAPL", Range.MONTH)
    pool.waitForDone(2_000)
    qt_app.processEvents()
    assert len(provider.calls) == 1

    service.invalidate("AAPL")
    service.request("AAPL", Range.MONTH)
    pool.waitForDone(2_000)
    qt_app.processEvents()
    assert len(provider.calls) == 2
