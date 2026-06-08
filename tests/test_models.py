"""Unit tests for domain models."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from stock_pulse.domain.models import Quote, Range, Settings, Ticker


def _quote(price: str, prev: str) -> Quote:
    return Quote(
        symbol="AAPL",
        price=Decimal(price),
        previous_close=Decimal(prev),
        currency="USD",
        timestamp=datetime(2026, 5, 12, tzinfo=UTC),
    )


def test_quote_change_positive():
    q = _quote("150.00", "140.00")
    assert q.change == Decimal("10.00")
    assert q.change_pct == pytest.approx(Decimal("7.142857"), abs=Decimal("0.0001"))


def test_quote_change_negative():
    q = _quote("95.00", "100.00")
    assert q.change == Decimal("-5.00")
    assert q.change_pct == Decimal("-5")


def test_quote_change_pct_handles_zero_previous_close():
    q = _quote("10.00", "0.00")
    assert q.change_pct == Decimal(0)


def test_range_labels_are_unique_and_short():
    labels = {r.label for r in Range}
    assert labels == {"1D", "1W", "1M", "1Y", "5Y"}
    assert all(2 <= len(label) <= 3 for label in labels)


def test_settings_with_tickers_returns_new_instance():
    s = Settings()
    updated = s.with_tickers((Ticker("AAPL", "Apple"),))
    assert s.tickers == ()
    assert updated.tickers == (Ticker("AAPL", "Apple"),)
    assert updated.refresh_seconds == s.refresh_seconds


def test_ticker_is_hashable_and_frozen():
    t = Ticker("AAPL", "Apple")
    assert hash(t) == hash(Ticker("AAPL", "Apple"))
    with pytest.raises(AttributeError):
        t.symbol = "MSFT"  # type: ignore[misc]
