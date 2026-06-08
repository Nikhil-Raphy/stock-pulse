"""Pytest fixtures shared across the test suite."""

from __future__ import annotations

import os

# Make Qt usable on headless CI. Safe for desktop runs too — ignored if a
# display is available and the caller didn't explicitly set QT_QPA_PLATFORM.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication


@pytest.fixture
def tmp_config_path(tmp_path):  # type: ignore[no-untyped-def]
    """Return a temp TOML config path used by TomlConfigStore tests."""
    return tmp_path / "config.toml"


@pytest.fixture
def qt_app() -> QApplication:
    """Provide a shared QApplication for service-level tests."""
    return QApplication.instance() or QApplication([])
