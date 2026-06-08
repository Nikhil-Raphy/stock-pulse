# Stock Pulse

A Linux-native desktop stock dashboard inspired by the Windows "Swish"
widget, built with **PySide6 (Qt 6)** and **pyqtgraph** on **Python 3.14**.

> ## ⚠️ Important — please read first
>
> **Stock Pulse is not financial advice.** It is a free, open-source
> dashboard intended for **personal, informational, and educational use
> only**. Market data is sourced from third parties (currently Yahoo
> Finance via `yfinance`) and may be delayed, incomplete, or incorrect.
> Do not rely on it for trading decisions.
>
> The author is not registered as an adviser, dealer, or other regulated
> person under the *Securities Act* (Ontario), the U.S. *Investment
> Advisers Act of 1940*, or any equivalent legislation in any other
> jurisdiction.
>
> By installing or running Stock Pulse you agree to the **MIT Licence**
> (see [`LICENSE`](LICENSE)) **and** to the warranty disclaimer,
> limitation of liability, and other terms set out in
> [`DISCLAIMER.md`](DISCLAIMER.md). Use of upstream data services is
> subject to their own terms — you are responsible for compliance.

---

## Features

- Normal desktop window (resizable, menu, toolbar, keyboard shortcuts).
- Pick any stocks, ETFs, indices, crypto, or FX pairs from the Settings dialog.
- Each selected symbol renders as a **card** showing:
  - Live price, change, and percentage change at the top.
  - Its own price chart with toggles for **1D / 1W / 1M / 1Y / 5Y**.
  - High / Low readout for the currently-selected range.
- A pinned **combined card** listing every selected symbol with live values.
- **Auto-refresh** every 30 seconds (configurable 10–300 s).
- Dark theme, responsive reflowing card grid.
- XDG-compliant configuration at `~/.config/stock-pulse/config.toml`.
- Fully typed (`mypy --strict`) with docstrings.

## Install

Requires **Python 3.14+** and a Linux desktop (X11 or Wayland).

```bash
git clone https://github.com/<owner>/stock-pulse   # replace <owner> with the repo owner
cd stock-pulse
python3.14 -m venv .venv
source .venv/bin/activate
pip install -e .
```

If Qt fails to load the `xcb` plugin on first launch, install the system
dependency:

```bash
sudo apt install libxcb-cursor0     # Debian / Ubuntu
sudo dnf install xcb-util-cursor    # Fedora / RHEL
sudo pacman -S xcb-util-cursor      # Arch
```

## Run

```bash
stock-pulse
# or
python -m stock_pulse
```

## Configuration

On first launch, `~/.config/stock-pulse/config.toml` is created with a few
sample tickers. Example:

```toml
refresh_seconds = 30
theme = "dark"
show_combo_card = true

[[tickers]]
symbol = "AAPL"
display_name = "Apple Inc."

[[tickers]]
symbol = "MSFT"
display_name = "Microsoft Corp."
```

## Privacy

Stock Pulse runs entirely on your machine.

- No telemetry, analytics, or "phone-home" requests.
- No user account or sign-in.
- Configuration is stored locally under your XDG config directory.
- The only network traffic is outbound HTTPS to Yahoo Finance for the
  symbols you have explicitly added to your watchlist (see *Data source*).

## Data source

Quotes and historical candles are fetched from **Yahoo Finance** via the
third-party [`yfinance`](https://github.com/ranaroussi/yfinance) package.

- No API key is required.
- Data may be delayed (typically up to 15 minutes for U.S. equities).
- Yahoo Finance is unofficial; please be kind to their servers by keeping
  refresh intervals reasonable (default 30 s).
- Use of Yahoo Finance data is subject to the
  [Yahoo Terms of Service](https://policies.yahoo.com/us/en/yahoo/terms/index.htm)
  and is intended for personal, non-commercial use only.

## Third-party software

This project links dynamically to several open-source packages installed
via pip — most notably **PySide6** (LGPL v3). See [NOTICE](NOTICE) for the
full list and upstream license links.

## Contributions

This is a personal repository. Issues and pull requests are **not**
accepted; see [CONTRIBUTING.md](CONTRIBUTING.md). You are welcome to
**fork** the project on GitHub and develop your own version under the
terms of the MIT License.

## Security

If you discover a security vulnerability, please report it privately via
GitHub's private vulnerability reporting — see [SECURITY.md](SECURITY.md).
Do not open a public issue for security problems.

## License

MIT — see [LICENSE](LICENSE) and [NOTICE](NOTICE).
