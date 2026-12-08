#!/usr/bin/env python3
"""Local inspection of terminal-theme-switch paths, state and adapters.

Not an IPC endpoint: nothing parses this output.
"""

import importlib.util
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_core():
    spec = importlib.util.spec_from_file_location(
        "tts_core", HERE / "terminal-theme-switch.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def present(path):
    return "present" if path.exists() else "missing"


def main():
    if not (HERE / "terminal-theme-switch.py").is_file():
        raise SystemExit(f"diagnose: cannot find terminal-theme-switch.py in {HERE}")
    core = load_core()

    mode = core.saved_mode()
    try:
        appearance = core.current_appearance()
    except Exception as exc:  # diagnostic output must never fail
        appearance = f"error: {exc}"

    print(f"repo: {HERE}")
    print(f"python: {sys.version.split()[0]} ({os.name})")
    print(f"state_dir: {core.STATE_DIR} ({present(core.STATE_DIR)})")
    print(f"state_file: {core.STATE_FILE} ({present(core.STATE_FILE)})")
    print(
        f"legacy_state_file: {core.LEGACY_STATE_FILE} ({present(core.LEGACY_STATE_FILE)})"
    )
    print(
        f"integrations_dir: {core.INTEGRATIONS_DIR} ({present(core.INTEGRATIONS_DIR)})"
    )
    print(f"mode: {mode}")
    print(f"appearance: {appearance}")
    if core.STATE_FILE.is_file():
        lines = core.STATE_FILE.read_text(encoding="utf-8").splitlines()
        print(f"state_lines: {lines!r}")

    alacritty = core.ALACRITTY_SWITCH_FILE.is_file()
    eilmeldung_config = core.eilmeldung_config_dir() / "config.toml"
    keypirinha = core.keypirinha_config_file()
    print("adapters:")
    print(
        f"  alacritty: {'present' if alacritty else 'missing'} ({core.ALACRITTY_SWITCH_FILE})"
    )
    print(
        f"  eilmeldung: {'present' if eilmeldung_config.is_file() else 'missing'} ({eilmeldung_config})"
    )
    print(
        "  keypirinha: "
        + ("present" if keypirinha and keypirinha.is_file() else "missing")
        + f" ({keypirinha})"
    )
    yazi = core.yazi_config_dir() / "theme.toml"
    print(f"  yazi: {'present' if yazi.is_file() else 'missing'} ({yazi})")
    print(f"  zellij: {shutil.which('zellij') or 'missing'}")


if __name__ == "__main__":
    main()
