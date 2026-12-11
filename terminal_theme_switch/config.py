"""config.toml: the one place mode, theme names and switches live.

Location: $TERMINAL_THEME_SWITCH_CONFIG, else
$XDG_CONFIG_HOME/terminal-theme-switch/config.toml, else
~/.config/terminal-theme-switch/config.toml. No platform-specific branch: the
file belongs with your dotfiles, not in an application data directory.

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


def config_path():
    """Config lives under ~ by default; TERMINAL_THEME_SWITCH_CONFIG wins."""
    override = os.environ.get("TERMINAL_THEME_SWITCH_CONFIG")
    if override:
        return Path(override)
    base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "terminal-theme-switch" / "config.toml"


class Config:
    def __init__(self, data, path):
        self.data = data
        self.path = path

    @property
    def mode(self):
        mode = self.data.get("core", {}).get("mode")
        return mode if mode in MODES else saved_mode()

    def integration_enabled(self, name):
        entry = self.data.get("integrations", {}).get(name)
        return not (isinstance(entry, dict) and entry.get("enabled") is False)

    def theme_pair(self, app):
        """(dark, light) for one app: its own table first, then [theme]."""
        theme = self.data.get("theme", {})
        for table in (theme.get(app), theme):
            if isinstance(table, dict):
                dark, light = table.get("dark"), table.get("light")
                if isinstance(dark, str) or isinstance(light, str):
                    return (
                        dark if isinstance(dark, str) else None,
                        light if isinstance(light, str) else None,
                    )
        return EMPTY

    def set_mode(self, mode):
        """Write [core] mode, keeping every other line of the file."""
        if mode not in MODES:
            raise ValueError(f"unknown mode: {mode}")
        try:
            text = read_raw(self.path)
        except OSError:
            text = 'version = 1\n\n[core]\nmode = "system"\n'
        updated = ensure_toml(set_keys(text, "core", {"mode": mode}), str(self.path))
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
