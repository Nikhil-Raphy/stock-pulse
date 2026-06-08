"""Scrollable, reflowing grid of stock cards with a pinned combo card."""

from __future__ import annotations

from collections.abc import Mapping

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QScrollArea, QVBoxLayout, QWidget

from stock_pulse.domain.models import Candle, Quote, Range, Ticker
from stock_pulse.ui.combo_card import ComboCard
from stock_pulse.ui.flow_layout import FlowLayout
from stock_pulse.ui.stock_card import StockCard

__all__ = ["CardGrid"]


class CardGrid(QScrollArea):
    """Container widget hosting the ComboCard and the flow of StockCards.

    Signals:
        range_changed (str, Range): Bubbled from child :class:`StockCard` widgets.
        remove_requested (str): Bubbled from child :class:`StockCard` widgets.
    """

    range_changed = Signal(str, object)
    remove_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        """Create an empty grid; call :meth:`set_tickers` to populate it."""
        super().__init__(parent)
        self.setWidgetResizable(True)

        self._viewport = QWidget()
        self._viewport_layout = QVBoxLayout(self._viewport)
        self._viewport_layout.setContentsMargins(0, 0, 0, 0)
        self._viewport_layout.setSpacing(12)

        self._combo = ComboCard()
        self._viewport_layout.addWidget(self._combo)

        self._flow_host = QWidget()
        self._flow = FlowLayout(self._flow_host, margin=0, h_spacing=12, v_spacing=12)
        self._viewport_layout.addWidget(self._flow_host, stretch=1)

        self.setWidget(self._viewport)

        self._cards: dict[str, StockCard] = {}

    # ---- combo visibility ---------------------------------------------------

    def set_combo_visible(self, visible: bool) -> None:
        """Show or hide the pinned summary card."""
        self._combo.setVisible(visible)

    # ---- population ---------------------------------------------------------

    def set_tickers(self, tickers: tuple[Ticker, ...]) -> None:
        """Synchronise the displayed cards with ``tickers``.

        Cards for removed tickers are destroyed; new tickers get new cards; the
        rest keep their existing state (selected range, last quote).
        """
        wanted = {t.symbol: t for t in tickers}

        for sym in list(self._cards):
            if sym not in wanted:
                card = self._cards.pop(sym)
                self._flow.removeWidget(card)
                card.deleteLater()

        for sym, ticker in wanted.items():
            if sym not in self._cards:
                card = StockCard(ticker)
                card.range_changed.connect(self.range_changed)
                card.remove_requested.connect(self.remove_requested)
                self._flow.addWidget(card)
                self._cards[sym] = card

        self._combo.set_tickers(tickers)

    # ---- data fan-out -------------------------------------------------------

    def on_quotes(self, quotes: Mapping[str, Quote]) -> None:
        """Distribute a batch of quotes to matching cards + the combo card."""
        self._combo.on_quotes(quotes)
        for sym, quote in quotes.items():
            card = self._cards.get(sym)
            if card is not None:
                card.on_quote(quote)

    def on_history(self, symbol: str, range_: Range, candles: list[Candle]) -> None:
        """Forward historical data to the matching card if it still exists."""
        card = self._cards.get(symbol)
        if card is None:
            return
        if card.current_range is not range_:
            return
        card.on_history(candles)

    def on_stale(self, message: str) -> None:
        """Mark all cards stale on a refresh failure."""
        for card in self._cards.values():
            card.on_stale(message)

    # ---- introspection ------------------------------------------------------

    @property
    def symbols(self) -> tuple[str, ...]:
        """Symbols currently rendered as cards (in insertion order)."""
        return tuple(self._cards)

    def current_ranges(self) -> dict[str, Range]:
        """Return ``{symbol: current chart range}`` for every active card."""
        return {sym: card.current_range for sym, card in self._cards.items()}
