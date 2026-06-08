"""Console-script entry point for Stock Pulse."""

from __future__ import annotations

import argparse
import logging
import sys

from stock_pulse import __version__

__all__ = ["main"]


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="stock-pulse",
        description="Linux desktop stock dashboard with live prices and W/M/Y charts.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "-v",
        "--verbose",
        action="count",
        default=0,
        help="Increase log verbosity (use -v or -vv).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Parse CLI args and launch the Qt application.

    Unknown arguments are forwarded to Qt so users can pass things like
    ``-style fusion`` or ``-platform offscreen`` to the underlying
    :class:`QApplication`.
    """
    parser = _build_parser()
    args, qt_argv = parser.parse_known_args(argv)

    verbosity_levels = {0: logging.WARNING, 1: logging.INFO}
    level = verbosity_levels.get(args.verbose, logging.DEBUG)

    # Import here to keep ``--version`` / ``--help`` fast and usable without
    # a display (Qt would otherwise attempt to connect to one on import).
    from stock_pulse.app import run  # noqa: PLC0415

    logging.getLogger().setLevel(level)
    return run([sys.argv[0], *qt_argv])
