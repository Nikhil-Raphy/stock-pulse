"""Unit tests for TomlConfigStore."""

from __future__ import annotations

from stock_pulse.domain.models import Settings, Ticker
from stock_pulse.infra.config_store import DEFAULT_SETTINGS, TomlConfigStore


def test_load_returns_defaults_when_file_absent(tmp_config_path):
    store = TomlConfigStore(path=tmp_config_path)
    assert store.load() == DEFAULT_SETTINGS


def test_roundtrip_preserves_settings(tmp_config_path):
    store = TomlConfigStore(path=tmp_config_path)
    original = Settings(
        refresh_seconds=45,
        theme="dark",
        show_combo_card=False,
        tickers=(
            Ticker("AAPL", "Apple Inc."),
            Ticker("MSFT", "Microsoft Corp."),
        ),
    )
    store.save(original)
    loaded = store.load()
    assert loaded == original


def test_corrupt_config_falls_back_to_defaults_and_backs_up(tmp_config_path):
    tmp_config_path.write_text("this is not valid toml =", encoding="utf-8")
    store = TomlConfigStore(path=tmp_config_path)
    loaded = store.load()
    assert loaded == DEFAULT_SETTINGS
    # A .bak.* file should exist next to the original path.
    backups = list(tmp_config_path.parent.glob("config.toml.bak.*"))
    assert backups, "expected at least one corrupt-config backup"


def test_load_skips_invalid_ticker_entries(tmp_config_path):
    tmp_config_path.write_text(
        """
refresh_seconds = 20
theme = "dark"
show_combo_card = true

[[tickers]]
symbol = "AAPL"
display_name = "Apple Inc."

[[tickers]]
symbol = ""
display_name = "Empty symbol"

[[tickers]]
display_name = "Missing symbol"
""",
        encoding="utf-8",
    )
    store = TomlConfigStore(path=tmp_config_path)
    loaded = store.load()
    assert loaded.tickers == (Ticker("AAPL", "Apple Inc."),)
