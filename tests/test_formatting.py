"""Unit tests for UI formatting helpers."""

from __future__ import annotations

from decimal import Decimal

from stock_pulse.ui.formatting import format_change, format_change_pct, format_price


def test_format_price_adds_currency_and_separators():
    assert format_price(Decimal("12345.678"), "USD") == "USD 12,345.68"


def test_format_price_without_currency():
    assert format_price(Decimal("7.5")) == "7.50"


def test_format_change_signs():
    assert format_change(Decimal("1.234")) == "+1.23"
    assert format_change(Decimal("-0.5")) == "-0.50"
    assert format_change(Decimal("0")) == "+0.00"


def test_format_change_pct_signs():
    assert format_change_pct(Decimal("3.4567")) == "+3.46%"
    assert format_change_pct(Decimal("-1")) == "-1.00%"
