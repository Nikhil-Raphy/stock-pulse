"""Preferences dialog: refresh rate, combo-card toggle, watchlist editor."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from stock_pulse.domain.models import Settings, Ticker
from stock_pulse.domain.ports import MarketDataProvider
from stock_pulse.ui.add_ticker_dialog import AddTickerDialog

__all__ = ["SettingsDialog"]


class SettingsDialog(QDialog):
    """Lets the user edit :class:`Settings` and returns the updated copy on accept."""

    def __init__(
        self,
        settings: Settings,
        provider: MarketDataProvider | None = None,
        parent: QWidget | None = None,
    ) -> None:
        """Create the dialog pre-populated from ``settings``."""
        super().__init__(parent)
        self.setWindowTitle("Preferences")
        self.setModal(True)
        self.setMinimumSize(460, 460)
        self._provider = provider
        self._result: Settings | None = None

        root = QVBoxLayout(self)
        root.addWidget(self._build_general(settings))
        root.addWidget(self._build_watchlist(settings), stretch=1)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    # ---- section builders ---------------------------------------------------

    def _build_general(self, settings: Settings) -> QGroupBox:
        box = QGroupBox("General")
        form = QFormLayout(box)

        self._refresh_spin = QSpinBox()
        self._refresh_spin.setRange(10, 300)
        self._refresh_spin.setSuffix(" s")
        self._refresh_spin.setValue(settings.refresh_seconds)
        form.addRow("Refresh every:", self._refresh_spin)

        self._combo_check = QCheckBox("Show combined watchlist card")
        self._combo_check.setChecked(settings.show_combo_card)
        form.addRow("", self._combo_check)

        return box

    def _build_watchlist(self, settings: Settings) -> QGroupBox:
        box = QGroupBox("Watchlist")
        lay = QVBoxLayout(box)

        self._list = QListWidget()
        self._list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        self._list.setAlternatingRowColors(True)
        for ticker in settings.tickers:
            self._add_item(ticker)
        lay.addWidget(self._list, stretch=1)

        buttons = QHBoxLayout()
        add_btn = QPushButton("Add…")
        add_btn.clicked.connect(self._on_add)
        remove_btn = QPushButton("Remove")
        remove_btn.clicked.connect(self._on_remove)
        up_btn = QPushButton("Move Up")
        up_btn.clicked.connect(lambda: self._move(-1))
        down_btn = QPushButton("Move Down")
        down_btn.clicked.connect(lambda: self._move(+1))

        for b in (add_btn, remove_btn, up_btn, down_btn):
            buttons.addWidget(b)
        buttons.addStretch(1)
        lay.addLayout(buttons)

        hint = QLabel("Drag-free reordering: select a row, then Move Up/Down.")
        hint.setStyleSheet("color: #9ca3af; font-size: 11px;")
        lay.addWidget(hint)
        return box

    # ---- list helpers -------------------------------------------------------

    def _add_item(self, ticker: Ticker) -> None:
        item = QListWidgetItem(f"{ticker.symbol}  —  {ticker.display_name}")
        item.setData(Qt.ItemDataRole.UserRole, ticker)
        self._list.addItem(item)

    def _on_add(self) -> None:
        dlg = AddTickerDialog(provider=self._provider, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            ticker = dlg.ticker()
            if ticker is None:
                return
            if any(
                self._list.item(i).data(Qt.ItemDataRole.UserRole).symbol == ticker.symbol
                for i in range(self._list.count())
            ):
                return
            self._add_item(ticker)

    def _on_remove(self) -> None:
        row = self._list.currentRow()
        if row >= 0:
            self._list.takeItem(row)

    def _move(self, delta: int) -> None:
        row = self._list.currentRow()
        new_row = row + delta
        if row < 0 or not (0 <= new_row < self._list.count()):
            return
        item = self._list.takeItem(row)
        self._list.insertItem(new_row, item)
        self._list.setCurrentRow(new_row)

    # ---- accept -------------------------------------------------------------

    def _on_accept(self) -> None:
        tickers = tuple(
            self._list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self._list.count())
        )
        self._result = Settings(
            refresh_seconds=int(self._refresh_spin.value()),
            theme="dark",
            show_combo_card=self._combo_check.isChecked(),
            tickers=tickers,
        )
        self.accept()

    def result_settings(self) -> Settings | None:
        """Return the edited :class:`Settings`, or ``None`` if cancelled."""
        return self._result
