# Changelog

All notable changes to this project are documented here. The format is based
on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] — 2026-06-08

### Added
- Initial public release.
- PySide6 desktop window with responsive card grid.
- Per-ticker card with live price, change, and `1D / 1W / 1M / 1Y / 5Y`
  chart toggles.
- Pinned combined watchlist card listing all tracked tickers with live
  prices, change, and percentage change.
- Auto-refresh of live quotes (default 30 s, configurable 10–300 s).
- Range High / Low readout for the currently-selected chart range.
- Settings dialog: refresh interval, combined-card toggle, watchlist
  add/remove/reorder.
- Add-ticker dialog with provider validation probe.
- XDG-compliant TOML configuration at
  `~/.config/stock-pulse/config.toml`.
- Rotating log file at `~/.local/state/stock-pulse/stock-pulse.log`.
- Yahoo Finance market-data adapter via `yfinance` (no API key required).
- Dark theme using Qt Fusion style + custom QSS.
- Full type hints (`mypy --strict`-friendly), Google-style docstrings, and
  unit tests for domain models, config persistence, and services.
