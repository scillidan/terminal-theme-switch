"""themes/config.toml: one flat file that says which themes are on.

Location: $TERMINAL_THEME_SWITCH_CONFIG, else
$XDG_CONFIG_HOME/themes/config.toml, else ~/.config/themes/config.toml. It
belongs with your dotfiles, next to starship.toml, not in application data.

    version = 1
    mode = "system"                # system | dark | light
    disabled = ["alacritty"]       # integrations that must not run

    [themes]
    dark = "flexoki-dark"
    light = "flexoki-light"

    [themes.yazi]                  # optional per-app override
    dark = "catppuccin-mocha"

Absent config means "legacy": the mode comes from the old state file and theme
names come from each app's own sidecar. Both fallbacks are documented in the
README for one release.
"""

import os
import tomllib
from pathlib import Path

from .state import MODES, replace_with_retry, saved_mode, write_text
from .text import ensure_toml, read_raw, read_toml, set_keys

EMPTY = (None, None)

DEFAULT = 'version = 1\n\nmode = "system"\n'


def config_path():
    override = os.environ.get("TERMINAL_THEME_SWITCH_CONFIG")
    if override:
        return Path(override)
    base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "themes" / "config.toml"


class Config:
    def __init__(self, data, path):
        self.data = data
        self.path = path

    @property
    def mode(self):
        mode = self.data.get("mode")
        return mode if mode in MODES else saved_mode()

    def integration_enabled(self, name):
        disabled = self.data.get("disabled") or []
        return not (isinstance(disabled, list) and name in disabled)

    def theme_pair(self, app):
        """(dark, light) for one app: [themes.<app>] first, then [themes]."""
        themes = self.data.get("themes", {})
        for table in (themes.get(app), themes):
            if isinstance(table, dict):
                dark, light = table.get("dark"), table.get("light")
                if isinstance(dark, str) or isinstance(light, str):
                    return (
                        dark if isinstance(dark, str) else None,
                        light if isinstance(light, str) else None,
                    )
        return EMPTY

    def set_mode(self, mode):
        """Write the top-level mode key, keeping every other line."""
        if mode not in MODES:
            raise ValueError(f"unknown mode: {mode}")
        try:
            text = read_raw(self.path)
        except OSError:
            text = DEFAULT
        updated = ensure_toml(set_keys(text, None, {"mode": mode}), str(self.path))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(f".{self.path.name}.{os.getpid()}.tmp")
        write_text(temporary, updated)
        replace_with_retry(temporary, self.path)
        self.data = tomllib.loads(updated)


def load(path=None):
    path = path or config_path()
    try:
        data = read_toml(path)
    except OSError:
        data = {}
    except tomllib.TOMLDecodeError as exc:
        raise SystemExit(f"config: {path} is not valid TOML: {exc}")
    return Config(data, path)
