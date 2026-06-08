"""Domain models for Stock Pulse.

All models are immutable value objects (``frozen=True, slots=True``) to guarantee
safe sharing across the Qt main thread and the worker thread pool. Monetary
quantities use :class:`decimal.Decimal` to avoid binary-float rounding surprises
in display formatting.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

__all__ = ["Candle", "Quote", "Range", "Settings", "Ticker"]


class Range(StrEnum):
    """Chart time range selectable per :class:`StockCard`.

    The string values mirror yfinance ``period`` arguments, which keeps the
    infrastructure adapter trivial.
    """

    DAY = "1d"
    WEEK = "5d"
    MONTH = "1mo"
    YEAR = "1y"
    FIVE_YEARS = "5y"

    @property
    def label(self) -> str:
        """Short human-readable label used on range-toggle buttons."""
        return {
            Range.DAY: "1D",
            Range.WEEK: "1W",
            Range.MONTH: "1M",
            Range.YEAR: "1Y",
            Range.FIVE_YEARS: "5Y",
        }[self]


@dataclass(frozen=True, slots=True)
class Ticker:
    """A watchlist entry the user has chosen to display.

    Attributes:
        symbol: Market symbol as Yahoo Finance understands it (e.g. ``"AAPL"``,
            ``"^GSPC"``, ``"BTC-USD"``). Case is preserved; providers may
            upper-case internally.
        display_name: Human-friendly label shown on the card. Falls back to
            :attr:`symbol` when the provider does not return a long name.
    """

    symbol: str
    display_name: str


@dataclass(frozen=True, slots=True)
class Quote:
    """A point-in-time price snapshot for a single symbol."""

    symbol: str
    price: Decimal
    previous_close: Decimal
    currency: str
    timestamp: datetime

    @property
    def change(self) -> Decimal:
        """Absolute change vs. the previous close."""
        return self.price - self.previous_close

    @property
    def change_pct(self) -> Decimal:
        """Percentage change vs. the previous close.

        Returns ``Decimal(0)`` if the previous close is zero to avoid a
        ``DivisionByZero`` blowing up the UI on bad data.
        """
        if self.previous_close == 0:
            return Decimal(0)
        return (self.change / self.previous_close) * Decimal(100)


@dataclass(frozen=True, slots=True)
class Candle:
    """A single OHLCV bar used to draw price history charts."""

    timestamp: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int


@dataclass(frozen=True, slots=True)
class Settings:
    """User preferences persisted to the on-disk config file.

    :attr:`refresh_seconds` is clamped to a sane range by
    :class:`~stock_pulse.services.quote_service.QuoteService` on consumption,
    but the value is kept as-is here so the raw user intent round-trips.
    """

    refresh_seconds: int = 30
    theme: str = "dark"
    show_combo_card: bool = True
    tickers: tuple[Ticker, ...] = field(default_factory=tuple)

    def with_tickers(self, tickers: tuple[Ticker, ...]) -> Settings:
        """Return a copy with a replaced watchlist."""
        return Settings(
            refresh_seconds=self.refresh_seconds,
            theme=self.theme,
            show_combo_card=self.show_combo_card,
            tickers=tickers,
        )
