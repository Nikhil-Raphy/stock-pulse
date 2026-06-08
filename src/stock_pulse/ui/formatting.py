"""Number-to-string helpers for price and percent displays."""

from __future__ import annotations

from decimal import Decimal

__all__ = ["format_change", "format_change_pct", "format_price"]


def format_price(value: Decimal, currency: str = "") -> str:
    """Format a monetary value with thousands separators and 2 decimals.

    Example:
        ``format_price(Decimal("12345.678"), "USD")`` -> ``"USD 12,345.68"``
    """
    q = value.quantize(Decimal("0.01"))
    body = f"{q:,.2f}"
    return f"{currency} {body}".strip()


def format_change(value: Decimal) -> str:
    """Format an absolute change with an explicit sign."""
    q = value.quantize(Decimal("0.01"))
    sign = "+" if q >= 0 else ""
    return f"{sign}{q:,.2f}"


def format_change_pct(value: Decimal) -> str:
    """Format a percentage change with an explicit sign and a trailing ``%``."""
    q = value.quantize(Decimal("0.01"))
    sign = "+" if q >= 0 else ""
    return f"{sign}{q:.2f}%"
