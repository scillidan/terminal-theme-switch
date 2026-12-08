"""Yazi: a generated config directory, one per appearance (YAZI_CONFIG_HOME)."""

import os
import shutil
from pathlib import Path

from ..state import replace_dir
from ..text import flavor_names, flavor_theme
from . import Adapter

COPIED = ("yazi.toml", "keymap.toml", "init.lua", "package.toml")


def config_dir():
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        return base / "yazi" / "config"
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "yazi"


def config_home(state_dir, appearance=None):
    config = config_dir()
    theme_file = config / "theme.toml"
    try:
        theme_text = theme_file.read_text(encoding="utf-8")
    except OSError as exc:
        raise SystemExit(f"yazi: cannot read {theme_file}: {exc}")

    if appearance not in ("dark", "light"):
        from ..appearance import current
        from ..state import saved_mode

        appearance = current(saved_mode())
    light, dark = flavor_names(theme_text)
    flavor = light if appearance == "light" else dark
    if not flavor:
        flavor = dark or light
    if not flavor:
        raise SystemExit("yazi: no [flavor] light/dark in theme.toml")

    overlay = state_dir / "yazi" / appearance
    overlay.mkdir(parents=True, exist_ok=True)
    for name in ("plugins", "flavors"):
        source = config / name
        if source.is_dir():
            replace_dir(overlay / name, source)
    for name in COPIED:
        source = config / name
        if source.is_file():
            shutil.copy2(source, overlay / name)
    (overlay / "theme.toml").write_text(
        flavor_theme(theme_text, flavor), encoding="utf-8"
    )
    return overlay


class Yazi(Adapter):
    name = "yazi"

    def detect(self, ctx):
        return (config_dir() / "theme.toml").is_file()

    def apply(self, ctx, appearance):
        return config_home(ctx.state_dir, appearance)


ADAPTER = Yazi()
