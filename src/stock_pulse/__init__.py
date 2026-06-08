"""Stock Pulse — a Linux desktop stock dashboard.

Public API is intentionally small: callers should typically use the console
script ``stock-pulse`` or run ``python -m stock_pulse``. The module exports
:data:`__version__` for tooling.
"""

from __future__ import annotations

__all__ = ["__version__"]

__version__: str = "0.1.0"
