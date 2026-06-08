"""Live-quote refresh service.

Runs a :class:`~PySide6.QtCore.QTimer` on the Qt main thread and dispatches
network fetches to a :class:`~PySide6.QtCore.QThreadPool` so the UI never
blocks. The service does *not* own the watchlist — callers push in the
currently-enabled symbols via :meth:`set_symbols`, and the service emits
:pysig:`quotes_updated` on each successful tick.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence

from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, QTimer, Signal, Slot

from stock_pulse.domain.models import Quote
from stock_pulse.domain.ports import MarketDataProvider, ProviderError

__all__ = ["QuoteService"]

_log = logging.getLogger(__name__)

_MIN_REFRESH_SECONDS = 10
_MAX_REFRESH_SECONDS = 300


class _QuoteWorkerSignals(QObject):
    """Carrier object for worker-thread signals.

    :class:`QRunnable` cannot inherit :class:`QObject` directly, so an owned
    :class:`QObject` holds the signals it emits across threads.
    """

    done = Signal(dict)
    failed = Signal(str)


class _QuoteWorker(QRunnable):
    """One-shot background fetch of quotes for a symbol list."""

    def __init__(self, provider: MarketDataProvider, symbols: Sequence[str]) -> None:
        """Create the worker (does not run it; call via ``QThreadPool.start``)."""
        super().__init__()
        self._provider = provider
        self._symbols = tuple(symbols)
        self.signals = _QuoteWorkerSignals()
        self.setAutoDelete(True)

    @Slot()
    def run(self) -> None:
        """Fetch quotes and emit the result."""
        try:
            result = self._provider.quotes(self._symbols)
        except ProviderError as exc:
            _log.warning("Quote refresh failed: %s", exc)
            self.signals.failed.emit(str(exc))
            return
        except Exception as exc:
            _log.exception("Unexpected quote refresh error")
            self.signals.failed.emit(str(exc))
            return
        self.signals.done.emit(dict(result))


class QuoteService(QObject):
    """Schedules recurring quote refreshes and broadcasts the results.

    Signals:
        quotes_updated (dict[str, Quote]): Emitted on every successful tick.
        refresh_failed (str): Emitted with an error message when a tick fails.
    """

    quotes_updated = Signal(dict)
    refresh_failed = Signal(str)

    def __init__(
        self,
        provider: MarketDataProvider,
        *,
        thread_pool: QThreadPool | None = None,
        parent: QObject | None = None,
    ) -> None:
        """Create the service.

        Args:
            provider: Source of live quote data.
            thread_pool: Pool to dispatch workers on; defaults to the global pool.
            parent: Optional Qt parent for lifetime management.
        """
        super().__init__(parent)
        self._provider = provider
        self._pool = thread_pool or QThreadPool.globalInstance()
        self._symbols: tuple[str, ...] = ()
        self._in_flight: bool = False

        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.timeout.connect(self.refresh_now)

    # ---- configuration --------------------------------------------------------

    def set_symbols(self, symbols: Sequence[str]) -> None:
        """Replace the set of symbols fetched on the next tick."""
        self._symbols = tuple(dict.fromkeys(symbols))  # dedup, preserve order

    def set_interval(self, seconds: int) -> None:
        """Change the refresh interval (clamped to [10, 300] seconds)."""
        seconds = max(_MIN_REFRESH_SECONDS, min(_MAX_REFRESH_SECONDS, int(seconds)))
        self._timer.setInterval(seconds * 1000)

    # ---- lifecycle ------------------------------------------------------------

    def start(self) -> None:
        """Kick off the refresh loop and fire one immediate refresh."""
        if not self._timer.isActive():
            self._timer.start()
        self.refresh_now()

    def stop(self) -> None:
        """Stop the refresh loop; in-flight workers complete in the background."""
        self._timer.stop()

    # ---- core tick ------------------------------------------------------------

    @Slot()
    def refresh_now(self) -> None:
        """Force an immediate refresh, coalescing with any in-flight request."""
        if not self._symbols:
            return
        if self._in_flight:
            _log.debug("Refresh coalesced — previous fetch still in flight.")
            return

        worker = _QuoteWorker(self._provider, self._symbols)
        worker.signals.done.connect(self._on_done)
        worker.signals.failed.connect(self._on_failed)
        self._in_flight = True
        self._pool.start(worker)

    # ---- worker callbacks (main thread) --------------------------------------

    @Slot(dict)
    def _on_done(self, result: Mapping[str, Quote]) -> None:
        self._in_flight = False
        self.quotes_updated.emit(dict(result))

    @Slot(str)
    def _on_failed(self, message: str) -> None:
        self._in_flight = False
        self.refresh_failed.emit(message)
