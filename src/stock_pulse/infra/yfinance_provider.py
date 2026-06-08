"""Yahoo Finance adapter implementing :class:`MarketDataProvider`.

``yfinance`` is imported lazily so unit tests that don't touch the network
don't pay the (substantial) import cost, and so an optional future plugin
system can replace it without requiring the package to be installed.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, ClassVar

from stock_pulse.domain.models import Candle, Quote, Range
from stock_pulse.domain.ports import ProviderError

__all__ = ["YFinanceProvider"]

_log = logging.getLogger(__name__)


def _to_decimal(value: Any) -> Decimal:
    """Convert anything number-ish to :class:`Decimal` safely.

    yfinance returns floats and numpy scalars. Going via :func:`str` avoids
    carrying float-precision artefacts into display formatting.
    """
    if value is None:
        return Decimal(0)
    try:
        return Decimal(str(float(value)))
    except ValueError, TypeError, ArithmeticError:
        return Decimal(0)


class YFinanceProvider:
    """Concrete :class:`MarketDataProvider` backed by the ``yfinance`` package."""

    # Map our Range enum to (yf period, yf interval) pairs chosen to keep each
    # chart readable without hammering the API.
    _HISTORY_PARAMS: ClassVar[dict[Range, tuple[str, str]]] = {
        Range.DAY: ("1d", "5m"),
        Range.WEEK: ("5d", "30m"),
        Range.MONTH: ("1mo", "1d"),
        Range.YEAR: ("1y", "1d"),
        Range.FIVE_YEARS: ("5y", "1wk"),
    }

    def __init__(self) -> None:
        """Initialize the provider (no network I/O)."""
        # Late import: keeps startup fast and lets tests monkey-patch.
        import yfinance as yf  # noqa: PLC0415 — deliberate lazy import

        self._yf = yf

    # ---- MarketDataProvider ---------------------------------------------------

    def quotes(self, symbols: Sequence[str]) -> Mapping[str, Quote]:
        """Fetch the latest quotes for ``symbols`` in a single batch.

        Unknown or delisted symbols are silently omitted so one bad entry
        doesn't prevent the rest of the watchlist from updating.
        """
        if not symbols:
            return {}

        try:
            tickers = self._yf.Tickers(" ".join(symbols))
        except Exception as exc:  # yfinance raises plain Exception for network errors
            _log.warning("yfinance Tickers() failed: %s", exc)
            raise ProviderError(str(exc)) from exc

        out: dict[str, Quote] = {}
        for sym in symbols:
            try:
                yt = tickers.tickers[sym]
                info = yt.fast_info
                price = _to_decimal(getattr(info, "last_price", None))
                prev = _to_decimal(getattr(info, "previous_close", None))
                currency = str(getattr(info, "currency", "") or "")
                if price == 0 and prev == 0:
                    _log.debug("No data for symbol %s; skipping.", sym)
                    continue
                out[sym] = Quote(
                    symbol=sym,
                    price=price,
                    previous_close=prev,
                    currency=currency,
                    timestamp=datetime.now(tz=UTC),
                )
            except Exception as exc:
                _log.debug("Quote fetch failed for %s: %s", sym, exc)
                continue

        return out

    def history(self, symbol: str, range_: Range) -> Sequence[Candle]:
        """Fetch OHLCV candles for ``symbol`` covering ``range_``."""
        period, interval = self._HISTORY_PARAMS[range_]
        try:
            yt = self._yf.Ticker(symbol)
            df = yt.history(period=period, interval=interval, auto_adjust=False)
        except Exception as exc:
            raise ProviderError(f"history fetch failed for {symbol}: {exc}") from exc

        if df is None or df.empty:
            raise ProviderError(f"No history data returned for {symbol}")

        candles: list[Candle] = []
        for ts, row in df.iterrows():
            # pandas Timestamp -> stdlib datetime in UTC
            py_ts: datetime
            if hasattr(ts, "to_pydatetime"):
                py_ts = ts.to_pydatetime()
            elif isinstance(ts, datetime):
                py_ts = ts
            else:
                continue
            if py_ts.tzinfo is None:
                py_ts = py_ts.replace(tzinfo=UTC)

            candles.append(
                Candle(
                    timestamp=py_ts,
                    open=_to_decimal(row.get("Open")),
                    high=_to_decimal(row.get("High")),
                    low=_to_decimal(row.get("Low")),
                    close=_to_decimal(row.get("Close")),
                    volume=int(row.get("Volume") or 0),
                )
            )
        return candles
