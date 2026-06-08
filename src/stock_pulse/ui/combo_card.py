"""Pinned multi-ticker summary card.

Shows one row per enabled ticker — symbol, price, change, percent change —
all driven by the same :pysig:`QuoteService.quotes_updated` stream as the
individual :class:`StockCard`s.
"""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QSizePolicy,
    QTableView,
    QVBoxLayout,
)

from stock_pulse.domain.models import Quote, Ticker
from stock_pulse.ui.formatting import format_change, format_change_pct, format_price
from stock_pulse.ui.theme import COLOR_DOWN, COLOR_UP

__all__ = ["ComboCard"]

_COL_SYMBOL = 0
_COL_NAME = 1
_COL_PRICE = 2
_COL_CHANGE = 3
_COL_CHANGE_PCT = 4
_COLS = ("Symbol", "Name", "Price", "Change", "% Change")
_NUMERIC_COLS = (_COL_PRICE, _COL_CHANGE, _COL_CHANGE_PCT)


class _ComboModel(QAbstractTableModel):
    """Read-only table model backing :class:`ComboCard`."""

    def __init__(self) -> None:
        super().__init__()
        self._tickers: list[Ticker] = []
        self._quotes: dict[str, Quote] = {}

    # ---- mutation -----------------------------------------------------------

    def set_tickers(self, tickers: tuple[Ticker, ...]) -> None:
        """Replace the row set; preserves any matching previously-known quotes."""
        self.beginResetModel()
        self._tickers = list(tickers)
        self._quotes = {
            sym: q for sym, q in self._quotes.items() if sym in {t.symbol for t in tickers}
        }
        self.endResetModel()

    def update_quotes(self, quotes: Mapping[str, Quote]) -> None:
        """Merge a batch of quotes and emit per-row dataChanged signals."""
        if not quotes:
            return
        self._quotes.update(quotes)
        top = self.index(0, 0)
        bottom = self.index(self.rowCount() - 1, self.columnCount() - 1)
        self.dataChanged.emit(
            top,
            bottom,
            [Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ForegroundRole],
        )

    # ---- QAbstractTableModel interface --------------------------------------

    def rowCount(self, parent: QModelIndex | None = None) -> int:
        del parent
        return len(self._tickers)

    def columnCount(self, parent: QModelIndex | None = None) -> int:
        del parent
        return len(_COLS)

    def headerData(
        self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole
    ) -> object:
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if orientation == Qt.Orientation.Horizontal and 0 <= section < len(_COLS):
            return _COLS[section]
        return None

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> object:  # noqa: PLR0911
        if not index.isValid():
            return None
        ticker = self._tickers[index.row()]
        quote = self._quotes.get(ticker.symbol)
        col = index.column()

        if role == Qt.ItemDataRole.DisplayRole:
            if col == _COL_SYMBOL:
                return ticker.symbol
            if col == _COL_NAME:
                return ticker.display_name
            if quote is None:
                return "—"
            if col == _COL_PRICE:
                return format_price(quote.price, quote.currency)
            if col == _COL_CHANGE:
                return format_change(quote.change)
            if col == _COL_CHANGE_PCT:
                return format_change_pct(quote.change_pct)
            return None

        change_cols = (_COL_CHANGE, _COL_CHANGE_PCT)
        if role == Qt.ItemDataRole.ForegroundRole and quote is not None and col in change_cols:
            color = COLOR_UP if quote.change >= Decimal(0) else COLOR_DOWN
            return QBrush(QColor(color))

        if role == Qt.ItemDataRole.TextAlignmentRole and col in _NUMERIC_COLS:
            return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        return None


class ComboCard(QFrame):
    """Pinned summary card listing all enabled tickers at a glance."""

    def __init__(self, parent: QFrame | None = None) -> None:
        """Create the card with an empty model."""
        super().__init__(parent)
        self.setProperty("card", True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._model = _ComboModel()
        self._build_ui()

    # ---- UI -----------------------------------------------------------------

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(8)

        header = QHBoxLayout()
        title = QLabel("Watchlist")
        title.setProperty("role", "symbol")
        header.addWidget(title)
        header.addStretch(1)
        self._subtitle = QLabel("Live summary")
        self._subtitle.setProperty("role", "name")
        header.addWidget(self._subtitle)
        root.addLayout(header)

        self._view = QTableView()
        self._view.setModel(self._model)
        self._view.verticalHeader().setVisible(False)
        self._view.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self._view.setEditTriggers(QTableView.EditTrigger.NoEditTriggers)
        self._view.setShowGrid(False)
        self._view.setAlternatingRowColors(False)
        self._view.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        horiz = self._view.horizontalHeader()
        horiz.setStretchLastSection(False)
        horiz.setSectionResizeMode(_COL_SYMBOL, QHeaderView.ResizeMode.ResizeToContents)
        horiz.setSectionResizeMode(_COL_NAME, QHeaderView.ResizeMode.Stretch)
        for col in _NUMERIC_COLS:
            horiz.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self._view.setMinimumHeight(180)
        root.addWidget(self._view)

    # ---- public slots -------------------------------------------------------

    def set_tickers(self, tickers: tuple[Ticker, ...]) -> None:
        """Replace the tracked tickers."""
        self._model.set_tickers(tickers)
        self._subtitle.setText(f"Live summary — {len(tickers)} symbol(s)")

    def on_quotes(self, quotes: Mapping[str, Quote]) -> None:
        """Merge incoming quotes into the view."""
        self._model.update_quotes(quotes)
