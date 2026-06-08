"""Per-ticker card: live price header + W/M/Y chart."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal

import pyqtgraph as pg
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPen
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
)

from stock_pulse.domain.models import Candle, Quote, Range, Ticker
from stock_pulse.ui.formatting import format_change, format_change_pct, format_price
from stock_pulse.ui.theme import COLOR_DOWN, COLOR_UP

__all__ = ["StockCard"]

_log = logging.getLogger(__name__)

_CARD_WIDTH = 380
_CARD_HEIGHT = 320


class StockCard(QFrame):
    """A card showing live price and a W/M/Y chart for one ticker.

    Signals:
        range_changed (str, Range): Emitted when the user switches the chart
            range; the :class:`~stock_pulse.services.HistoryService` listens.
        remove_requested (str): Emitted when the user clicks the remove (x) button.
    """

    range_changed = Signal(str, object)
    remove_requested = Signal(str)

    def __init__(self, ticker: Ticker, parent: QFrame | None = None) -> None:
        """Create an empty card for ``ticker``; data arrives via slots."""
        super().__init__(parent)
        self.setProperty("card", True)
        self.setObjectName(f"card_{ticker.symbol}")
        self.setFixedSize(_CARD_WIDTH, _CARD_HEIGHT)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        self._ticker = ticker
        self._current_range: Range = Range.MONTH
        self._last_price: Decimal | None = None
        self._currency: str = ""

        self._build_ui()

    @property
    def symbol(self) -> str:
        """The ticker symbol this card represents."""
        return self._ticker.symbol

    # ---- UI construction -----------------------------------------------------

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(8)
        root.addLayout(self._build_header())
        root.addLayout(self._build_price_row())
        self._stale_label = QLabel("")
        self._stale_label.setProperty("role", "stale")
        root.addWidget(self._stale_label)
        root.addWidget(self._build_plot(), stretch=1)
        root.addLayout(self._build_range_row())
        root.addWidget(self._build_range_stats())

    def _build_header(self) -> QHBoxLayout:
        header = QHBoxLayout()
        header.setSpacing(8)

        left = QVBoxLayout()
        left.setSpacing(0)
        self._symbol_label = QLabel(self._ticker.symbol)
        self._symbol_label.setProperty("role", "symbol")
        self._name_label = QLabel(self._ticker.display_name)
        self._name_label.setProperty("role", "name")
        left.addWidget(self._symbol_label)
        left.addWidget(self._name_label)

        header.addLayout(left)
        header.addStretch(1)

        self._remove_btn = QPushButton("✕")
        self._remove_btn.setFixedSize(26, 26)
        self._remove_btn.setToolTip("Remove from dashboard")
        self._remove_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._remove_btn.clicked.connect(self._emit_remove)
        header.addWidget(self._remove_btn)
        return header

    def _build_price_row(self) -> QHBoxLayout:
        price_row = QHBoxLayout()
        self._price_label = QLabel("—")
        self._price_label.setProperty("role", "price")
        self._change_label = QLabel("")
        self._change_label.setProperty("role", "change-up")
        price_row.addWidget(self._price_label)
        price_row.addStretch(1)
        price_row.addWidget(self._change_label)
        return price_row

    def _build_plot(self) -> pg.PlotWidget:
        plot = pg.PlotWidget()
        plot.setBackground(None)
        plot.hideAxis("top")
        plot.hideAxis("right")
        plot.getPlotItem().showGrid(x=False, y=True, alpha=0.15)
        plot.getPlotItem().getAxis("left").setTextPen("#9ca3af")
        plot.getPlotItem().getAxis("bottom").setTextPen("#9ca3af")
        plot.setMouseEnabled(x=False, y=False)
        plot.setMenuEnabled(False)
        plot.hideButtons()
        self._plot = plot
        self._curve: pg.PlotDataItem | None = None
        return plot

    def _build_range_row(self) -> QHBoxLayout:
        range_row = QHBoxLayout()
        range_row.setSpacing(4)
        self._range_group = QButtonGroup(self)
        self._range_group.setExclusive(True)
        for r in (Range.DAY, Range.WEEK, Range.MONTH, Range.YEAR, Range.FIVE_YEARS):
            btn = QPushButton(r.label)
            btn.setCheckable(True)
            btn.setFixedWidth(40)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setProperty("range", r.value)
            if r is self._current_range:
                btn.setChecked(True)
            self._range_group.addButton(btn)
            range_row.addWidget(btn)
            btn.clicked.connect(lambda _checked=False, rr=r: self._on_range_clicked(rr))
        range_row.addStretch(1)
        return range_row

    def _build_range_stats(self) -> QLabel:
        """Range High/Low readout, rendered on its own line below the buttons."""
        self._range_stats_label = QLabel("")
        self._range_stats_label.setProperty("role", "name")
        align = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        self._range_stats_label.setAlignment(align)
        return self._range_stats_label

    def _emit_remove(self) -> None:
        self.remove_requested.emit(self._ticker.symbol)

    # ---- public slots --------------------------------------------------------

    def on_quote(self, quote: Quote) -> None:
        """Update the live-price header from a new :class:`Quote`."""
        self._last_price = quote.price
        self._currency = quote.currency
        self._price_label.setText(format_price(quote.price, quote.currency))

        change = quote.change
        pct = quote.change_pct
        up = change >= 0
        arrow = "▲" if up else "▼"
        self._change_label.setText(f"{arrow} {format_change(change)}  ({format_change_pct(pct)})")
        self._change_label.setProperty("role", "change-up" if up else "change-down")
        # Force QSS re-evaluation after dynamic property change.
        self._change_label.style().unpolish(self._change_label)
        self._change_label.style().polish(self._change_label)
        self._stale_label.setText("")

    def on_stale(self, message: str) -> None:
        """Display a non-blocking stale marker on network/provider errors."""
        self._stale_label.setText(f"⚠ stale — {message}")

    def on_history(self, candles: Sequence[Candle]) -> None:
        """Draw the price curve for the currently selected range."""
        if not candles:
            self._range_stats_label.setText("")
            return
        xs: list[float] = [c.timestamp.timestamp() for c in candles]
        ys: list[float] = [float(c.close) for c in candles]
        highs: list[float] = [float(c.high) for c in candles]
        lows: list[float] = [float(c.low) for c in candles]

        first, last = ys[0], ys[-1]
        up = last >= first
        color = COLOR_UP if up else COLOR_DOWN

        if self._curve is not None:
            self._plot.removeItem(self._curve)

        pen = QPen(QColor(color))
        pen.setWidthF(2.0)

        grad = QLinearGradient(0, 0, 0, 1)
        grad.setCoordinateMode(QLinearGradient.CoordinateMode.ObjectBoundingMode)
        base = QColor(color)
        base.setAlpha(90)
        tail = QColor(color)
        tail.setAlpha(0)
        grad.setColorAt(0.0, base)
        grad.setColorAt(1.0, tail)
        # pyqtgraph.mkBrush does not accept a bare QGradient — wrap it.
        brush = QBrush(grad)

        self._curve = self._plot.plot(xs, ys, pen=pen, fillLevel=min(ys), brush=brush)
        self._plot.getPlotItem().getAxis("bottom").setTicks(self._nice_x_ticks(xs))

        self._update_range_stats(highs=max(highs), lows=min(lows))

    def _update_range_stats(self, *, highs: float, lows: float) -> None:
        """Render the High/Low readout for the current range."""

        def _fmt(v: float) -> str:
            price = format_price(Decimal(str(v)), self._currency)
            return price if self._currency else f"{v:,.2f}"

        self._range_stats_label.setText(
            f"{self._current_range.label}  High {_fmt(highs)}  ·  Low {_fmt(lows)}"
        )

    @staticmethod
    def _nice_x_ticks(xs: list[float]) -> list[list[tuple[float, str]]]:
        """Return 4-ish evenly-spaced tick labels for the x-axis."""
        if not xs:
            return [[]]
        n = 4
        step = max(1, len(xs) // n)
        ticks = [
            (xs[i], datetime.fromtimestamp(xs[i]).strftime("%b %d"))
            for i in range(0, len(xs), step)
        ]
        return [ticks]

    # ---- internal ------------------------------------------------------------

    def _on_range_clicked(self, range_: Range) -> None:
        if range_ is self._current_range:
            return
        self._current_range = range_
        self._range_stats_label.setText(f"{range_.label}  loading…")
        self.range_changed.emit(self._ticker.symbol, range_)

    @property
    def current_range(self) -> Range:
        """Return the currently-selected chart range."""
        return self._current_range
