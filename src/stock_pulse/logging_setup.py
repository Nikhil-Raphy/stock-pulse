"""Application-wide logging configuration.

One rotating file in the XDG state directory plus a concise console stream.
Idempotent: calling :func:`configure_logging` more than once replaces handlers
rather than duplicating them.
"""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler

from stock_pulse.infra.xdg import log_file

__all__ = ["configure_logging"]

_FILE_FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"
_CONSOLE_FORMAT = "%(levelname)-7s %(name)s: %(message)s"


def configure_logging(level: int = logging.INFO) -> None:
    """Install a rotating file + console handler on the root logger."""
    root = logging.getLogger()
    root.setLevel(level)
    for h in list(root.handlers):
        root.removeHandler(h)

    try:
        file_handler: logging.Handler = RotatingFileHandler(
            log_file(), maxBytes=512 * 1024, backupCount=3, encoding="utf-8"
        )
    except OSError:
        # Fall back to console-only if the state dir cannot be written.
        file_handler = logging.NullHandler()
    file_handler.setFormatter(logging.Formatter(_FILE_FORMAT))
    file_handler.setLevel(level)
    root.addHandler(file_handler)

    console = logging.StreamHandler()
    console.setFormatter(logging.Formatter(_CONSOLE_FORMAT))
    console.setLevel(level)
    root.addHandler(console)
