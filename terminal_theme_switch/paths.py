"""Filesystem locations derived from the environment at import time."""

import os
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
INTEGRATIONS_DIR = REPO / "integrations"

if os.name == "nt":
    _STATE_ROOT = Path(
        os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")
    )
else:
    _STATE_ROOT = Path(
        os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state")
    )

STATE_DIR = _STATE_ROOT / "terminal-theme-switch"
STATE_FILE = STATE_DIR / "state"
LEGACY_STATE_FILE = _STATE_ROOT / "terminal-theme" / "state"

_userhome = os.environ.get("USERHOME")
# A drive-only value such as "E:" is drive-relative in pathlib; keep it absolute.
USERHOME = Path(_userhome + os.sep) if _userhome else Path.home()
