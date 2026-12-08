#!/usr/bin/env python3
"""Shared dark/light/system preference for terminal applications.

Compatibility entry point. The implementation lives in terminal_theme_switch/;
the Alacritty code is parked in legacy/alacritty/.
"""

import os
import sys
from pathlib import Path

from legacy.alacritty.alacritty import (
    ALACRITTY_SWITCH_FILE,
    ALACRITTY_THEMES_DIR,
    USERHOME,
    alacritty_theme_source,
    sync_alacritty,
)
from terminal_theme_switch import appearance as _appearance
from terminal_theme_switch import config as _config
from terminal_theme_switch import state as _state
from terminal_theme_switch import text as _text
from terminal_theme_switch.adapters import Context as _Context
from terminal_theme_switch.adapters import eilmeldung as _eilmeldung
from terminal_theme_switch.adapters import keypirinha as _keypirinha
from terminal_theme_switch.adapters import yazi as _yazi
from terminal_theme_switch.adapters import zellij as _zellij
from terminal_theme_switch.adapters.eilmeldung import ADAPTER as _eilmeldung_adapter
from terminal_theme_switch.core import refresh
from terminal_theme_switch.paths import (
    INTEGRATIONS_DIR,
    LEGACY_STATE_FILE,
    STATE_DIR,
    STATE_FILE,
)

MODES = _state.MODES
CYCLE = {"system": "dark", "dark": "light", "light": "system"}
KEYPIRINHA_SECTION = "[terminal-theme-switch]"
EILMELDUNG_SWITCH_FILE = _eilmeldung.SWITCH_FILE

_read_theme_pair = _text.read_theme_pair
_theme_toml = _text.theme_toml
_keypirinha_theme_pair = _text.keypirinha_theme_pair
_keypirinha_set_theme = _text.keypirinha_set_theme
_flavor_names = _text.flavor_names
_flavor_theme = _text.flavor_theme

_read_mode = _state.read_mode
saved_mode = _state.saved_mode
_replace_with_retry = _state.replace_with_retry
_write_text = _state.write_text
_replace_dir = _state.replace_dir

eilmeldung_config_dir = _eilmeldung.config_dir
keypirinha_config_file = _keypirinha.config_file
yazi_config_dir = _yazi.config_dir
sync_keypirinha = _keypirinha.sync
sync_zellij = _zellij.apply


def system_appearance():
    return _appearance.probe()


def current_appearance():
    return _appearance.current(saved_mode())


def eilmeldung_config_home(appearance=None):
    return _eilmeldung.config_home(
        STATE_DIR, appearance, _config.load().theme_pair("eilmeldung")
    )


def sync_eilmeldung(appearance):
    ctx = _Context(STATE_DIR, _config.load())
    if not _eilmeldung_adapter.detect(ctx):
        return None
    return _eilmeldung_adapter.apply(ctx, appearance)


def yazi_config_home(appearance=None):
    return _yazi.config_home(STATE_DIR, appearance, _config.load().theme_pair("yazi"))


def sync_keypirinha(appearance):
    return _keypirinha.sync(appearance, _config.load().theme_pair("keypirinha"))


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else "get"
    if command not in (
        *MODES,
        "get",
        "refresh",
        "cycle",
        "path",
        "yazi",
        "alacritty",
        "eilmeldung",
        "keypirinha",
    ):
        raise SystemExit(
            f"usage: {Path(sys.argv[0]).name} "
            "[get|refresh|cycle|system|dark|light|path|yazi|alacritty|"
            "eilmeldung|keypirinha]"
        )

    if command == "path":
        # Do not resolve symlinks: on Windows this keeps Scoop's "current"
        # junction stable across updates.
        print(Path(os.path.abspath(__file__)).parent)
        return

    if command == "yazi":
        print(yazi_config_home())
        return

    if command == "alacritty":
        print(sync_alacritty(current_appearance()))
        return

    if command == "eilmeldung":
        print(eilmeldung_config_home())
        return

    if command == "keypirinha":
        path = sync_keypirinha(current_appearance())
        if path:
            print(path)
        return

    mode = saved_mode()
    if command == "cycle":
        mode = CYCLE[mode]
    elif command in MODES:
        mode = command

    if command in ("get",):
        appearance = system_appearance() if mode == "system" else mode
    else:
        appearance = refresh(mode)
    print(mode, appearance)


if __name__ == "__main__":
    main()
