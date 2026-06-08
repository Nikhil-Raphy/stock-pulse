"""TOML-backed implementation of :class:`~stock_pulse.domain.ports.ConfigStore`.

Reads use the stdlib :mod:`tomllib` (Python 3.11+); writes use ``tomli-w``.
All writes are atomic — the file is written to ``<name>.tmp`` in the same
directory and ``os.replace``d, so a crash mid-write never leaves a truncated
config.
"""

from __future__ import annotations

import contextlib
import logging
import os
import time
import tomllib
from pathlib import Path
from typing import Any

import tomli_w

from stock_pulse.domain.models import Settings, Ticker
from stock_pulse.infra.xdg import config_file

__all__ = ["DEFAULT_SETTINGS", "TomlConfigStore"]

_log = logging.getLogger(__name__)

DEFAULT_SETTINGS: Settings = Settings(
    refresh_seconds=30,
    theme="dark",
    show_combo_card=True,
    tickers=(
        Ticker(symbol="AAPL", display_name="Apple Inc."),
        Ticker(symbol="MSFT", display_name="Microsoft Corp."),
        Ticker(symbol="GOOGL", display_name="Alphabet Inc."),
    ),
)


class TomlConfigStore:
    """Persist :class:`Settings` as TOML under the XDG config directory."""

    def __init__(self, path: Path | None = None) -> None:
        """Create the store.

        Args:
            path: Override the config file location (useful for tests). When
                ``None``, the XDG default is used.
        """
        self._path: Path = path if path is not None else config_file()

    @property
    def path(self) -> Path:
        """The resolved on-disk path of the config file."""
        return self._path

    # ---- public API (ConfigStore protocol) -----------------------------------

    def load(self) -> Settings:
        """Load settings, returning :data:`DEFAULT_SETTINGS` if the file is absent.

        On a parse error, the corrupt file is backed up and defaults are returned
        so the app can always start.
        """
        if not self._path.exists():
            _log.info("No config at %s; using defaults.", self._path)
            return DEFAULT_SETTINGS

        try:
            with self._path.open("rb") as fh:
                raw = tomllib.load(fh)
        except (tomllib.TOMLDecodeError, OSError) as exc:
            backup = self._path.with_suffix(f".toml.bak.{int(time.time())}")
            try:
                self._path.replace(backup)
                _log.error("Corrupt config (%s); backed up to %s", exc, backup)
            except OSError:
                _log.exception("Corrupt config (%s); backup also failed", exc)
            return DEFAULT_SETTINGS

        return self._from_raw(raw)

    def save(self, settings: Settings) -> None:
        """Persist ``settings`` atomically."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = self._to_raw(settings)

        tmp = self._path.with_suffix(self._path.suffix + ".tmp")
        try:
            with tmp.open("wb") as fh:
                tomli_w.dump(payload, fh)
            os.replace(tmp, self._path)
        finally:
            if tmp.exists():
                with contextlib.suppress(OSError):
                    tmp.unlink()

    # ---- (de)serialisation ----------------------------------------------------

    @staticmethod
    def _from_raw(raw: dict[str, Any]) -> Settings:
        tickers_raw = raw.get("tickers", [])
        tickers: list[Ticker] = []
        if isinstance(tickers_raw, list):
            for entry in tickers_raw:
                if not isinstance(entry, dict):
                    continue
                symbol = entry.get("symbol")
                if not isinstance(symbol, str) or not symbol.strip():
                    continue
                display_name = entry.get("display_name")
                if not isinstance(display_name, str) or not display_name.strip():
                    display_name = symbol
                tickers.append(Ticker(symbol=symbol.strip(), display_name=display_name.strip()))

        refresh = raw.get("refresh_seconds", DEFAULT_SETTINGS.refresh_seconds)
        theme = raw.get("theme", DEFAULT_SETTINGS.theme)
        show_combo = raw.get("show_combo_card", DEFAULT_SETTINGS.show_combo_card)

        refresh_val = int(refresh) if isinstance(refresh, int) else DEFAULT_SETTINGS.refresh_seconds
        theme_val = str(theme) if isinstance(theme, str) else DEFAULT_SETTINGS.theme
        combo_val = (
            bool(show_combo) if isinstance(show_combo, bool) else DEFAULT_SETTINGS.show_combo_card
        )

        return Settings(
            refresh_seconds=refresh_val,
            theme=theme_val,
            show_combo_card=combo_val,
            tickers=tuple(tickers),
        )

    @staticmethod
    def _to_raw(settings: Settings) -> dict[str, Any]:
        return {
            "refresh_seconds": settings.refresh_seconds,
            "theme": settings.theme,
            "show_combo_card": settings.show_combo_card,
            "tickers": [
                {"symbol": t.symbol, "display_name": t.display_name} for t in settings.tickers
            ],
        }
