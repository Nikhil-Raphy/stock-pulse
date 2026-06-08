"""On-demand historical-candle fetcher with TTL cache.

Charts only change when the user picks a new range, so there's no reason to
poll. We do, however, remember the last result per ``(symbol, range)`` pair
with a range-dependent TTL so flipping through W/M/Y doesn't hammer the API.
"""

from __future__ import annotations

import logging
import time
from collections import OrderedDict
from collections.abc import Sequence
from dataclasses import dataclass

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, Slot

from stock_pulse.domain.models import Candle, Range
from stock_pulse.domain.ports import MarketDataProvider, ProviderError

__all__ = ["HistoryService"]

_log = logging.getLogger(__name__)

# TTLs deliberately scale with range — intraday data changes often;
# multi-year weekly data effectively never does within a session.
_TTL_SECONDS: dict[Range, float] = {
    Range.DAY: 60,
    Range.WEEK: 5 * 60,
    Range.MONTH: 30 * 60,
    Range.YEAR: 2 * 60 * 60,
    Range.FIVE_YEARS: 6 * 60 * 60,
}
_CACHE_CAPACITY = 64


@dataclass(slots=True)
class _CacheEntry:
    candles: tuple[Candle, ...]
    fetched_at: float


class _HistoryWorkerSignals(QObject):
    done = Signal(str, object, list)  # (symbol, Range, list[Candle])
    failed = Signal(str, object, str)  # (symbol, Range, message)


class _HistoryWorker(QRunnable):
    """One-shot history fetch for a single ``(symbol, range)``."""

    def __init__(self, provider: MarketDataProvider, symbol: str, range_: Range) -> None:
        super().__init__()
        self._provider = provider
        self._symbol = symbol
        self._range = range_
        self.signals = _HistoryWorkerSignals()
        self.setAutoDelete(True)

    @Slot()
    def run(self) -> None:
        """Fetch and emit the history."""
        try:
            candles = list(self._provider.history(self._symbol, self._range))
        except ProviderError as exc:
            self.signals.failed.emit(self._symbol, self._range, str(exc))
            return
        except Exception as exc:
            _log.exception("Unexpected history error for %s", self._symbol)
            self.signals.failed.emit(self._symbol, self._range, str(exc))
            return
        self.signals.done.emit(self._symbol, self._range, candles)


class HistoryService(QObject):
    """Fetches and caches OHLCV candles for individual cards.

    Signals:
        history_ready (str, Range, list[Candle]): Emitted when a requested
            series is ready (from cache or network).
        history_failed (str, Range, str): Emitted when a fetch fails.
    """

    history_ready = Signal(str, object, list)
    history_failed = Signal(str, object, str)

    def __init__(
        self,
        provider: MarketDataProvider,
        *,
        thread_pool: QThreadPool | None = None,
        parent: QObject | None = None,
    ) -> None:
        """Create the service with an optional custom thread pool."""
        super().__init__(parent)
        self._provider = provider
        self._pool = thread_pool or QThreadPool.globalInstance()
        self._cache: OrderedDict[tuple[str, Range], _CacheEntry] = OrderedDict()

    # ---- public API -----------------------------------------------------------

    def request(self, symbol: str, range_: Range) -> None:
        """Ask for candles; emit from cache if fresh, else dispatch a worker."""
        cached = self._cache_get(symbol, range_)
        if cached is not None:
            self.history_ready.emit(symbol, range_, list(cached))
            return

        worker = _HistoryWorker(self._provider, symbol, range_)
        worker.signals.done.connect(self._on_done)
        worker.signals.failed.connect(self._on_failed)
        self._pool.start(worker)

    def invalidate(self, symbol: str | None = None) -> None:
        """Drop cached series (all of them, or only for ``symbol``)."""
        if symbol is None:
            self._cache.clear()
            return
        for key in [k for k in self._cache if k[0] == symbol]:
            self._cache.pop(key, None)

    # ---- cache plumbing -------------------------------------------------------

    def _cache_get(self, symbol: str, range_: Range) -> Sequence[Candle] | None:
        key = (symbol, range_)
        entry = self._cache.get(key)
        if entry is None:
            return None
        if time.monotonic() - entry.fetched_at > _TTL_SECONDS[range_]:
            self._cache.pop(key, None)
            return None
        self._cache.move_to_end(key)
        return entry.candles

    def _cache_put(self, symbol: str, range_: Range, candles: Sequence[Candle]) -> None:
        key = (symbol, range_)
        self._cache[key] = _CacheEntry(candles=tuple(candles), fetched_at=time.monotonic())
        self._cache.move_to_end(key)
        while len(self._cache) > _CACHE_CAPACITY:
            self._cache.popitem(last=False)

    # ---- worker callbacks -----------------------------------------------------

    @Slot(str, object, list)
    def _on_done(self, symbol: str, range_: Range, candles: list[Candle]) -> None:
        self._cache_put(symbol, range_, candles)
        self.history_ready.emit(symbol, range_, candles)

    @Slot(str, object, str)
    def _on_failed(self, symbol: str, range_: Range, message: str) -> None:
        self.history_failed.emit(symbol, range_, message)
