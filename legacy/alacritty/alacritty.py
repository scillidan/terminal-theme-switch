"""Parked Alacritty support.

Not registered, not tested, not shipped. A future standalone port needs a
stable ``general.import`` path plus ``live_config_reload``; see README.md here.
"""

import os
import shutil
from pathlib import Path

from terminal_theme_switch.paths import STATE_DIR
from terminal_theme_switch.state import replace_with_retry
from terminal_theme_switch.text import read_theme_pair

_userhome = os.environ.get("USERHOME")
# Only this parked adapter knows about the private dotfiles layout.
USERHOME = Path(_userhome + os.sep) if _userhome else Path.home()
ALACRITTY_THEMES_DIR = (
    USERHOME / "Share" / "dotfiles" / ".config" / "alacritty" / "themes"
)
ALACRITTY_SWITCH_FILE = ALACRITTY_THEMES_DIR / "terminal-theme-switch.toml"


def alacritty_theme_source(appearance, names=None):
    """Theme file for an appearance.

    ``names`` is (dark, light) from themes.toml; without it the old sidecar
    next to the themes is used, which is what the parked setup relied on.
    """
    if appearance not in ("dark", "light"):
        raise ValueError(f"unknown appearance: {appearance}")
    dark, light = names or (None, None)
    if dark is None and light is None:
        dark, light = read_theme_pair(ALACRITTY_SWITCH_FILE)
    name = light if appearance == "light" else dark
    if not name:
        raise SystemExit(f"alacritty: set [themes.alacritty] dark/light in themes.toml")
    return ALACRITTY_THEMES_DIR / name


def sync_alacritty(appearance, names=None):
    source = alacritty_theme_source(appearance, names)
    if not source.is_file():
        raise SystemExit(f"alacritty: cannot find theme source {source}")
    target = STATE_DIR / "alacritty.toml"
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f".{target.name}.{os.getpid()}.tmp")
    shutil.copyfile(source, temporary)
    replace_with_retry(temporary, target)
    return target
