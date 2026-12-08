"""Keypirinha: rewrites ``[gui] theme`` in the user's real keypirinha.ini."""

import os
from pathlib import Path

from ..state import replace_with_retry, write_text
from ..text import keypirinha_set_theme, keypirinha_theme_pair, read_raw
from . import Adapter


def config_file():
    if os.name != "nt":
        return None
    base = os.environ.get("SCOOP") or (Path.home() / "scoop")
    return (
        Path(base)
        / "apps"
        / "keypirinha"
        / "current"
        / "portable"
        / "Profile"
        / "User"
        / "keypirinha.ini"
    )


def sync(appearance, names=(None, None)):
    path = config_file()
    if path is None or not path.is_file():
        return None
    text = read_raw(path)
    dark, light = names
    if dark is None and light is None:
        dark, light = keypirinha_theme_pair(text)
    value = light if appearance == "light" else dark
    if not value:
        return None
    updated = keypirinha_set_theme(text, value)
    if updated == text:
        return path
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    write_text(temporary, updated)
    replace_with_retry(temporary, path)
    return path


class Keypirinha(Adapter):
    name = "keypirinha"

    def detect(self, ctx):
        path = config_file()
        return path is not None and path.is_file()

    def apply(self, ctx, appearance):
        return sync(appearance, ctx.config.theme_pair(self.name))


ADAPTER = Keypirinha()
