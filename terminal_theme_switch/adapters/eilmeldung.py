"""Eilmeldung: a generated config directory passed with -c."""

import os
from pathlib import Path

from ..state import replace_dir, replace_with_retry, write_text
from ..text import read_raw, read_theme_pair, theme_toml
from . import Adapter

SWITCH_FILE = "terminal-theme-switch.toml"


def config_dir():
    xdg = os.environ.get("XDG_CONFIG_HOME")
    if xdg:
        return Path(xdg) / "eilmeldung"
    home = Path.home() / ".config" / "eilmeldung"
    if (home / "config.toml").is_file():
        return home
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        return base / "christo-auer" / "eilmeldung" / "config"
    return home


def config_home(state_dir, appearance=None, names=(None, None)):
    source = config_dir() / "config.toml"
    if not source.is_file():
        raise SystemExit(f"eilmeldung: cannot find {source}")

    if appearance not in ("dark", "light"):
        from ..appearance import current
        from ..state import saved_mode

        appearance = current(saved_mode())
    # Follow the dotfiles symlink so the sidecar stays next to the real file.
    real_dir = Path(os.path.realpath(source)).parent
    dark, light = names
    if dark is None and light is None:
        dark, light = read_theme_pair(real_dir / SWITCH_FILE)
    name = light if appearance == "light" else dark
    if not name:
        raise SystemExit(f"eilmeldung: set dark/light in {real_dir / SWITCH_FILE}")

    overlay = state_dir / "eilmeldung"
    overlay.mkdir(parents=True, exist_ok=True)
    target = overlay / "config.toml"
    temporary = target.with_name(f".{target.name}.{os.getpid()}.tmp")
    write_text(temporary, theme_toml(read_raw(source), name))
    replace_with_retry(temporary, target)
    themes = real_dir / "themes"
    if themes.is_dir():
        replace_dir(overlay / "themes", themes)
    return overlay


class Eilmeldung(Adapter):
    name = "eilmeldung"

    def detect(self, ctx):
        """Opt-in is the sidecar (or a configured theme), not the overlay."""
        source = config_dir() / "config.toml"
        if not source.is_file():
            return False
        dark, light = ctx.config.theme_pair(self.name)
        if dark or light:
            return True
        real_dir = Path(os.path.realpath(source)).parent
        dark, light = read_theme_pair(real_dir / SWITCH_FILE)
        return bool(dark or light)

    def apply(self, ctx, appearance):
        try:
            return config_home(
                ctx.state_dir, appearance, ctx.config.theme_pair(self.name)
            )
        except (OSError, SystemExit):
            return None


ADAPTER = Eilmeldung()
