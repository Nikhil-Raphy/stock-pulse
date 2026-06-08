"""Unit tests for QuoteService."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from PySide6.QtCore import QThreadPool

from stock_pulse.domain.models import Candle, Quote, Range
from stock_pulse.domain.ports import ProviderError
from stock_pulse.services.quote_service import QuoteService


class _StubProvider:
    """Provider that returns canned quotes (and can be told to fail)."""

    def __init__(self) -> None:
        self.fail: bool = False
        self.calls: int = 0

    def quotes(self, symbols: Sequence[str]) -> Mapping[str, Quote]:
        self.calls += 1
        if self.fail:
            raise ProviderError("boom")
        now = datetime.now(tz=UTC)
        return {
            s: Quote(
                symbol=s,
                price=Decimal("100"),
                previous_close=Decimal("95"),
                currency="USD",
                timestamp=now,
            )
            for s in symbols
        }

    def history(self, symbol: str, range_: Range) -> Sequence[Candle]:
        return []


@pytest.mark.gui
def test_refresh_now_emits_quotes(qt_app):
    provider = _StubProvider()
    pool = QThreadPool()
    service = QuoteService(provider, thread_pool=pool)
    service.set_symbols(["AAPL", "MSFT"])

    captured: list[dict[str, Quote]] = []
    service.quotes_updated.connect(captured.append)

    service.refresh_now()
    pool.waitForDone(2_000)
    qt_app.processEvents()

    assert provider.calls == 1
    assert captured
    assert set(captured[0]) == {"AAPL", "MSFT"}


@pytest.mark.gui
def test_failed_refresh_emits_error(qt_app):
    provider = _StubProvider()
    provider.fail = True
    pool = QThreadPool()
    service = QuoteService(provider, thread_pool=pool)
    service.set_symbols(["AAPL"])

    errors: list[str] = []
    service.refresh_failed.connect(errors.append)

    service.refresh_now()
    pool.waitForDone(2_000)
    qt_app.processEvents()

    assert errors == ["boom"]


def test_interval_is_clamped():
    service = QuoteService(_StubProvider(), thread_pool=QThreadPool())
    service.set_interval(1)  # below min
    assert service._timer.interval() == 10_000
    service.set_interval(99_999)  # above max
    assert service._timer.interval() == 300_000
