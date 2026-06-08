"""Main application window: menu, toolbar, card grid, status bar."""

from __future__ import annotations

import logging
from collections.abc import Mapping

from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QAction, QCloseEvent, QKeySequence
from PySide6.QtWidgets import QDialog, QMainWindow, QMessageBox, QStatusBar, QToolBar

from stock_pulse import __version__
from stock_pulse.domain.models import Candle, Quote, Range, Settings, Ticker
from stock_pulse.domain.ports import ConfigStore, MarketDataProvider
from stock_pulse.services.history_service import HistoryService
from stock_pulse.services.quote_service import QuoteService
from stock_pulse.ui.add_ticker_dialog import AddTickerDialog
from stock_pulse.ui.card_grid import CardGrid
from stock_pulse.ui.settings_dialog import SettingsDialog

__all__ = ["MainWindow"]

_log = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Top-level window that wires the services to the card grid.

    The window owns mutable application state (current :class:`Settings`) and
    persists changes through the injected :class:`ConfigStore`.
    """

    def __init__(
        self,
        *,
        settings: Settings,
        config_store: ConfigStore,
        provider: MarketDataProvider,
        quote_service: QuoteService,
        history_service: HistoryService,
    ) -> None:
        """Create and wire the main window.

        Args:
            settings: Initial settings loaded from disk.
            config_store: Persister for settings changes.
            provider: Market-data adapter (used for ad-hoc probes on add).
            quote_service: Running live-price refresher.
            history_service: Cached candle fetcher.
        """
        super().__init__()
        self.setWindowTitle("Stock Pulse")
        self.resize(1180, 760)
        self.setMinimumSize(720, 480)

        self._settings = settings
        self._config_store = config_store
        self._provider = provider
        self._quote_service = quote_service
        self._history_service = history_service

        self._grid = CardGrid()
        self.setCentralWidget(self._grid)

        self.setStatusBar(QStatusBar())
        self._build_menu()
        self._build_toolbar()

        # Signals
        self._grid.range_changed.connect(self._on_range_changed)
        self._grid.remove_requested.connect(self._on_remove_requested)
        self._quote_service.quotes_updated.connect(self._on_quotes)
        self._quote_service.refresh_failed.connect(self._on_refresh_failed)
        self._history_service.history_ready.connect(self._on_history)
        self._history_service.history_failed.connect(self._on_history_failed)

        self._apply_settings(settings, persist=False, initial=True)

    # ---- chrome -------------------------------------------------------------

    def _build_menu(self) -> None:
        mb = self.menuBar()
        file_menu = mb.addMenu("&File")
        file_menu.addAction(self._action("Refresh Now", self._quote_service.refresh_now, "Ctrl+R"))
        file_menu.addSeparator()
        file_menu.addAction(self._action("&Quit", self.close, "Ctrl+Q"))

        view_menu = mb.addMenu("&View")
        self._combo_action = self._action(
            "Show combined card", self._toggle_combo_card, checkable=True
        )
        self._combo_action.setChecked(self._settings.show_combo_card)
        view_menu.addAction(self._combo_action)

        settings_menu = mb.addMenu("&Settings")
        settings_menu.addAction(self._action("&Preferences…", self._open_settings, "Ctrl+,"))

        help_menu = mb.addMenu("&Help")
        help_menu.addAction(self._action("&About…", self._open_about))

    def _build_toolbar(self) -> None:
        toolbar = QToolBar("Main")
        toolbar.setMovable(False)
        toolbar.setIconSize(toolbar.iconSize())
        self.addToolBar(toolbar)

        toolbar.addAction(self._action("+ Add Ticker", self._open_add, "Ctrl+N"))
        toolbar.addAction(self._action("⟳ Refresh", self._quote_service.refresh_now, "Ctrl+R"))
        toolbar.addSeparator()
        toolbar.addAction(self._action("⚙ Settings", self._open_settings, "Ctrl+,"))

    def _action(
        self,
        text: str,
        slot: object,
        shortcut: str | None = None,
        *,
        checkable: bool = False,
    ) -> QAction:
        act = QAction(text, self)
        if checkable:
            act.setCheckable(True)
            act.toggled.connect(slot)  # type: ignore[arg-type]
        else:
            act.triggered.connect(slot)  # type: ignore[arg-type]
        if shortcut is not None:
            act.setShortcut(QKeySequence(shortcut))
        return act

    # ---- settings lifecycle -------------------------------------------------

    def _apply_settings(self, settings: Settings, *, persist: bool, initial: bool) -> None:
        self._settings = settings
        self._grid.set_tickers(settings.tickers)
        self._grid.set_combo_visible(settings.show_combo_card)
        self._combo_action.setChecked(settings.show_combo_card)

        self._quote_service.set_symbols([t.symbol for t in settings.tickers])
        self._quote_service.set_interval(settings.refresh_seconds)

        # (Re)request history for every visible card on the active range.
        for sym, range_ in self._grid.current_ranges().items():
            self._history_service.request(sym, range_)

        if initial:
            self._quote_service.start()
        else:
            self._quote_service.refresh_now()

        if persist:
            try:
                self._config_store.save(settings)
            except OSError:
                _log.exception("Failed to persist settings")

        msg = (
            f"Tracking {len(settings.tickers)} symbol(s) "
            f"— refresh every {settings.refresh_seconds}s"
        )
        self.statusBar().showMessage(msg, 4000)

    # ---- slots --------------------------------------------------------------

    @Slot(bool)
    def _toggle_combo_card(self, checked: bool) -> None:
        updated = Settings(
            refresh_seconds=self._settings.refresh_seconds,
            theme=self._settings.theme,
            show_combo_card=checked,
            tickers=self._settings.tickers,
        )
        self._apply_settings(updated, persist=True, initial=False)

    @Slot(dict)
    def _on_quotes(self, quotes: Mapping[str, Quote]) -> None:
        self._grid.on_quotes(quotes)
        self.statusBar().showMessage(f"Updated {len(quotes)} symbol(s)", 2000)

    @Slot(str)
    def _on_refresh_failed(self, message: str) -> None:
        self._grid.on_stale(message)
        self.statusBar().showMessage(f"Refresh failed: {message}", 5000)

    @Slot(str, object, list)
    def _on_history(self, symbol: str, range_: Range, candles: list[Candle]) -> None:
        self._grid.on_history(symbol, range_, candles)

    @Slot(str, object, str)
    def _on_history_failed(self, symbol: str, range_: Range, message: str) -> None:
        self.statusBar().showMessage(f"History for {symbol} failed: {message}", 4000)

    @Slot(str, object)
    def _on_range_changed(self, symbol: str, range_: Range) -> None:
        self._history_service.request(symbol, range_)

    @Slot(str)
    def _on_remove_requested(self, symbol: str) -> None:
        new_tickers = tuple(t for t in self._settings.tickers if t.symbol != symbol)
        if len(new_tickers) == len(self._settings.tickers):
            return
        self._apply_settings(self._settings.with_tickers(new_tickers), persist=True, initial=False)

    # ---- dialogs ------------------------------------------------------------

    def _open_add(self) -> None:
        dlg = AddTickerDialog(provider=self._provider, parent=self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        ticker = dlg.ticker()
        if ticker is None:
            return
        if any(t.symbol == ticker.symbol for t in self._settings.tickers):
            self.statusBar().showMessage(f"{ticker.symbol} is already on the watchlist.", 3000)
            return
        new_tickers: tuple[Ticker, ...] = (*self._settings.tickers, ticker)
        self._apply_settings(self._settings.with_tickers(new_tickers), persist=True, initial=False)

    def _open_settings(self) -> None:
        dlg = SettingsDialog(self._settings, provider=self._provider, parent=self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        new_settings = dlg.result_settings()
        if new_settings is not None:
            self._apply_settings(new_settings, persist=True, initial=False)

    def _open_about(self) -> None:
        QMessageBox.about(
            self,
            "About Stock Pulse",
            (
                f"<h3>Stock Pulse {__version__}</h3>"
                "<p>A Linux-native desktop stock dashboard "
                "with live prices and W/M/Y charts.</p>"
                "<p>Built with PySide6, pyqtgraph, and yfinance.</p>"
            ),
        )

    # ---- shutdown -----------------------------------------------------------

    def closeEvent(self, event: QCloseEvent) -> None:
        """Stop the refresh timer before the window is destroyed."""
        self._quote_service.stop()
        event.accept()
        super().closeEvent(event)

    # Expose some internals for tests without re-exporting the whole widget tree.
    @property
    def grid(self) -> CardGrid:
        """Return the central :class:`CardGrid` (used by tests)."""
        return self._grid

    def set_window_flags_on_top(self, on: bool) -> None:
        """Toggle always-on-top (kept here for future UX tweaks)."""
        flag = Qt.WindowType.WindowStaysOnTopHint
        flags = self.windowFlags()
        self.setWindowFlags(flags | flag if on else flags & ~flag)
        self.show()
