"""Yazi: a generated config directory, one per appearance (YAZI_CONFIG_HOME)."""

import os
import shutil
from pathlib import Path

from ..state import replace_dir, replace_with_retry, write_text
from ..text import flavor_names, flavor_theme, read_raw
from . import Adapter

COPIED = ("yazi.toml", "keymap.toml", "init.lua", "package.toml")


def config_dir():
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        return base / "yazi" / "config"
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "yazi"


def config_home(state_dir, appearance=None, names=(None, None)):
    config = config_dir()
    theme_file = config / "theme.toml"
    try:
        theme_text = read_raw(theme_file)
    except OSError as exc:
        raise SystemExit(f"yazi: cannot read {theme_file}: {exc}")

    if appearance not in ("dark", "light"):
        from ..appearance import current
        from ..state import saved_mode

        appearance = current(saved_mode())
    light, dark = flavor_names(theme_text)
    if names[0] is not None or names[1] is not None:
        dark, light = names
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
    target = overlay / "theme.toml"
    temporary = target.with_name(f".{target.name}.{os.getpid()}.tmp")
    write_text(temporary, flavor_theme(theme_text, flavor))
    replace_with_retry(temporary, target)
    return overlay


class Yazi(Adapter):
    name = "yazi"

    def detect(self, ctx):
        return (config_dir() / "theme.toml").is_file()

    def apply(self, ctx, appearance):
        return config_home(ctx.state_dir, appearance, ctx.config.theme_pair(self.name))


ADAPTER = Yazi()
