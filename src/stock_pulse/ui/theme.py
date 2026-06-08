"""Application theme: Fusion style + dark palette + global QSS.

Calling :func:`apply_dark_theme` once on the :class:`QApplication` gives every
widget consistent styling on any Linux desktop (GNOME, KDE, Xfce, Sway...).
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

__all__ = ["COLOR_DOWN", "COLOR_UP", "apply_dark_theme"]

COLOR_UP = "#22c55e"
COLOR_DOWN = "#ef4444"
_BG = "#0f172a"
_BG_ALT = "#111827"
_BG_CARD = "#1f2937"
_BG_HOVER = "#374151"
_FG = "#e5e7eb"
_FG_MUTED = "#9ca3af"
_BORDER = "#374151"
_ACCENT = "#3b82f6"

_QSS = f"""
QMainWindow, QWidget {{
    background-color: {_BG};
    color: {_FG};
    font-size: 13px;
}}

QToolBar {{
    background-color: {_BG_ALT};
    border: none;
    spacing: 8px;
    padding: 6px;
}}
QToolBar QToolButton {{
    background-color: transparent;
    color: {_FG};
    padding: 6px 12px;
    border-radius: 6px;
}}
QToolBar QToolButton:hover {{
    background-color: {_BG_HOVER};
}}

QMenuBar {{
    background-color: {_BG_ALT};
    color: {_FG};
}}
QMenuBar::item:selected {{
    background-color: {_BG_HOVER};
}}
QMenu {{
    background-color: {_BG_ALT};
    color: {_FG};
    border: 1px solid {_BORDER};
}}
QMenu::item:selected {{
    background-color: {_BG_HOVER};
}}

QStatusBar {{
    background-color: {_BG_ALT};
    color: {_FG_MUTED};
}}

QLabel[role="symbol"]      {{ font-size: 18px; font-weight: 700; color: {_FG};    }}
QLabel[role="name"]        {{ font-size: 11px; color: {_FG_MUTED};                 }}
QLabel[role="price"]       {{ font-size: 26px; font-weight: 700; color: {_FG};    }}
QLabel[role="change-up"]   {{ font-size: 13px; font-weight: 600; color: {COLOR_UP};   }}
QLabel[role="change-down"] {{ font-size: 13px; font-weight: 600; color: {COLOR_DOWN}; }}
QLabel[role="stale"]       {{ font-size: 10px; color: {_FG_MUTED}; font-style: italic; }}

QFrame[card="true"] {{
    background-color: {_BG_CARD};
    border: 1px solid {_BORDER};
    border-radius: 12px;
}}

QPushButton {{
    background-color: {_BG_CARD};
    color: {_FG};
    border: 1px solid {_BORDER};
    border-radius: 6px;
    padding: 6px 10px;
}}
QPushButton:hover   {{ background-color: {_BG_HOVER}; }}
QPushButton:checked {{
    background-color: {_ACCENT};
    border-color: {_ACCENT};
    color: white;
}}

QLineEdit, QSpinBox, QComboBox {{
    background-color: {_BG_ALT};
    color: {_FG};
    border: 1px solid {_BORDER};
    border-radius: 6px;
    padding: 6px 8px;
}}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{
    border-color: {_ACCENT};
}}

QTableView {{
    background-color: {_BG_CARD};
    color: {_FG};
    gridline-color: {_BORDER};
    border: none;
    selection-background-color: {_BG_HOVER};
}}
QHeaderView::section {{
    background-color: {_BG_ALT};
    color: {_FG_MUTED};
    padding: 6px;
    border: none;
    font-weight: 600;
}}

QScrollArea {{ border: none; }}
QScrollBar:vertical {{
    background: {_BG_ALT};
    width: 10px;
    border-radius: 5px;
}}
QScrollBar::handle:vertical {{
    background: {_BORDER};
    border-radius: 5px;
    min-height: 30px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
"""


def apply_dark_theme(app: QApplication) -> None:
    """Install the Fusion style, dark palette, and stylesheet on ``app``."""
    app.setStyle("Fusion")

    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(_BG))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(_FG))
    palette.setColor(QPalette.ColorRole.Base, QColor(_BG_ALT))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(_BG_CARD))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(_BG_ALT))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(_FG))
    palette.setColor(QPalette.ColorRole.Text, QColor(_FG))
    palette.setColor(QPalette.ColorRole.Button, QColor(_BG_CARD))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(_FG))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(_ACCENT))
    palette.setColor(QPalette.ColorRole.HighlightedText, Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.Link, QColor(_ACCENT))
    app.setPalette(palette)

    app.setStyleSheet(_QSS)
