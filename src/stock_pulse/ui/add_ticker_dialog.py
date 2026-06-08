"""Dialog for adding a single ticker to the watchlist."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from stock_pulse.domain.models import Ticker
from stock_pulse.domain.ports import MarketDataProvider

__all__ = ["AddTickerDialog"]


class AddTickerDialog(QDialog):
    """Prompt for a ticker symbol and optional display name.

    When the user accepts the dialog, :meth:`ticker` returns a :class:`Ticker`.
    If a :class:`MarketDataProvider` is supplied, the dialog will call it once
    on *Accept* to reject clearly-unknown symbols; this is a best-effort probe
    so a network hiccup does not block adding a symbol.
    """

    def __init__(
        self,
        provider: MarketDataProvider | None = None,
        parent: QWidget | None = None,
    ) -> None:
        """Create the dialog, optionally wired to a provider for validation."""
        super().__init__(parent)
        self.setWindowTitle("Add Ticker")
        self.setModal(True)
        self.setMinimumWidth(360)

        self._provider = provider
        self._result: Ticker | None = None

        root = QVBoxLayout(self)

        form = QFormLayout()
        self._symbol_edit = QLineEdit()
        self._symbol_edit.setPlaceholderText("AAPL, ^GSPC, BTC-USD…")
        self._symbol_edit.textChanged.connect(self._on_text_changed)
        form.addRow("Symbol:", self._symbol_edit)

        self._name_edit = QLineEdit()
        self._name_edit.setPlaceholderText("(optional)")
        form.addRow("Display name:", self._name_edit)
        root.addLayout(form)

        self._error_label = QLabel("")
        self._error_label.setStyleSheet("color: #ef4444;")
        self._error_label.setWordWrap(True)
        root.addWidget(self._error_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self._ok_btn = buttons.button(QDialogButtonBox.StandardButton.Ok)
        self._ok_btn.setEnabled(False)
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

        self._symbol_edit.setFocus(Qt.FocusReason.OtherFocusReason)

    def _on_text_changed(self, text: str) -> None:
        self._ok_btn.setEnabled(bool(text.strip()))
        self._error_label.setText("")

    def _on_accept(self) -> None:
        symbol = self._symbol_edit.text().strip().upper()
        display = self._name_edit.text().strip() or symbol
        if not symbol:
            return

        if self._provider is not None:
            try:
                quotes = self._provider.quotes([symbol])
            except Exception as exc:
                self._error_label.setText(f"Could not verify (continuing): {exc}")
                quotes = {}
            if self._provider is not None and not quotes and not self._error_label.text():
                self._error_label.setText(
                    "No data returned for that symbol. "
                    "Check the spelling and try again, or click Cancel."
                )
                return

        self._result = Ticker(symbol=symbol, display_name=display)
        self.accept()

    def ticker(self) -> Ticker | None:
        """Return the resolved :class:`Ticker`, or ``None`` if cancelled."""
        return self._result
