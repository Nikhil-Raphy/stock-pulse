"""Domain ports (abstract boundaries).

These :class:`typing.Protocol` classes let the domain describe what it needs
from the outside world without importing infrastructure. The UI and services
depend only on these ports; concrete implementations live in
:mod:`stock_pulse.infra`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Protocol, runtime_checkable

from stock_pulse.domain.models import Candle, Quote, Range, Settings

__all__ = ["ConfigStore", "MarketDataProvider", "ProviderError"]


class ProviderError(RuntimeError):
    """Raised by :class:`MarketDataProvider` implementations on upstream failures.

    The UI treats this as recoverable — the affected card is marked stale and
    refreshed on the next tick. Callers must not let lower-level exceptions
    (``httpx``, ``yfinance``, etc.) leak out of provider methods; wrap them.
    """


@runtime_checkable
class MarketDataProvider(Protocol):
    """Fetches quotes and historical candles for user-selected symbols."""

    def quotes(self, symbols: Sequence[str]) -> Mapping[str, Quote]:
        """Return the latest :class:`Quote` for each requested symbol.

        Implementations should batch the upstream request when possible and
        omit symbols that could not be resolved (rather than raising) so one
        bad ticker does not poison the whole refresh.
        """

    def history(self, symbol: str, range_: Range) -> Sequence[Candle]:
        """Return OHLCV candles covering ``range_`` for a single symbol.

        Raises:
            ProviderError: on upstream failure or unknown symbol.
        """


@runtime_checkable
class ConfigStore(Protocol):
    """Persists and retrieves :class:`Settings`."""

    def load(self) -> Settings:
        """Load settings, returning defaults if the store is empty or corrupt."""

    def save(self, settings: Settings) -> None:
        """Persist ``settings`` atomically.

        Implementations should write to a temp file and ``os.replace`` into
        place so a crash mid-write cannot leave the config file truncated.
        """
