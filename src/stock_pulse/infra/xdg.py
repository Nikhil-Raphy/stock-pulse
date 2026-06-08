"""XDG Base Directory helpers.

Thin wrapper over :mod:`platformdirs` so the rest of the code doesn't repeat
the app name. On Linux this resolves to:

* config  -> ``$XDG_CONFIG_HOME/stock-pulse`` (default ``~/.config/stock-pulse``)
* data    -> ``$XDG_DATA_HOME/stock-pulse``   (default ``~/.local/share/stock-pulse``)
* state   -> ``$XDG_STATE_HOME/stock-pulse``  (default ``~/.local/state/stock-pulse``)
"""

from __future__ import annotations

from pathlib import Path

from platformdirs import PlatformDirs

__all__ = ["config_dir", "config_file", "data_dir", "log_file", "state_dir"]

_APP_NAME = "stock-pulse"
_DIRS = PlatformDirs(appname=_APP_NAME, appauthor=False, roaming=False)


def _ensure(path: Path) -> Path:
    """Create ``path`` if missing and return it."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def config_dir() -> Path:
    """Return the per-user config directory, creating it if necessary."""
    return _ensure(Path(_DIRS.user_config_dir))


def data_dir() -> Path:
    """Return the per-user data directory, creating it if necessary."""
    return _ensure(Path(_DIRS.user_data_dir))


def state_dir() -> Path:
    """Return the per-user state/log directory, creating it if necessary."""
    return _ensure(Path(_DIRS.user_state_dir))


def config_file() -> Path:
    """Return the canonical path of ``config.toml``."""
    return config_dir() / "config.toml"


def log_file() -> Path:
    """Return the canonical path of ``stock-pulse.log``."""
    return state_dir() / "stock-pulse.log"
