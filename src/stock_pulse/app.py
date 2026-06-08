"""Composition root: build services, wire them, run the Qt event loop."""

from __future__ import annotations

import logging
import sys

from PySide6.QtCore import QThreadPool
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

from stock_pulse.infra.config_store import TomlConfigStore
from stock_pulse.infra.yfinance_provider import YFinanceProvider
from stock_pulse.logging_setup import configure_logging
from stock_pulse.services.history_service import HistoryService
from stock_pulse.services.quote_service import QuoteService
from stock_pulse.ui.main_window import MainWindow
from stock_pulse.ui.theme import apply_dark_theme

__all__ = ["run"]

_log = logging.getLogger(__name__)


def run(argv: list[str] | None = None) -> int:
    """Run the GUI application and return its Qt exit code."""
    configure_logging()
    _log.info("Starting Stock Pulse")

    QGuiApplication.setApplicationName("Stock Pulse")
    QGuiApplication.setApplicationDisplayName("Stock Pulse")
    QGuiApplication.setOrganizationName("stock-pulse")

    app = QApplication(argv if argv is not None else sys.argv)
    apply_dark_theme(app)

    config_store = TomlConfigStore()
    settings = config_store.load()

    # Persist defaults on first run so the user has a file to edit.
    if not config_store.path.exists():
        try:
            config_store.save(settings)
        except OSError:
            _log.exception("Could not write default config to %s", config_store.path)

    provider = YFinanceProvider()

    pool = QThreadPool.globalInstance()
    pool.setMaxThreadCount(max(2, pool.maxThreadCount()))

    quote_service = QuoteService(provider, thread_pool=pool)
    history_service = HistoryService(provider, thread_pool=pool)

    window = MainWindow(
        settings=settings,
        config_store=config_store,
        provider=provider,
        quote_service=quote_service,
        history_service=history_service,
    )
    window.show()

    exit_code = app.exec()
    pool.waitForDone(5_000)
    _log.info("Stock Pulse exited with code %d", exit_code)
    return int(exit_code)
