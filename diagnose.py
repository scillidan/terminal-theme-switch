#!/usr/bin/env python3
"""Local inspection of terminal-theme-switch paths, config, state and adapters.

Not an IPC endpoint: nothing parses this output.
"""

import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from terminal_theme_switch import adapters as adapters_module  # noqa: E402
from terminal_theme_switch import config as config_module  # noqa: E402
from terminal_theme_switch.adapters import Context  # noqa: E402
from terminal_theme_switch.paths import (  # noqa: E402
    INTEGRATIONS_DIR,
    LEGACY_STATE_FILE,
    STATE_DIR,
    STATE_FILE,
)


def present(path):
    return "present" if path.exists() else "missing"


def main():
    cfg = config_module.load()
    ctx = Context(STATE_DIR, cfg)
    lines = core_state()

    print(f"repo: {HERE}")
    print(f"python: {sys.version.split()[0]} ({os.name})")
    print(f"config_file: {cfg.path} ({present(cfg.path)})")
    print(f"config_mode: {cfg.data.get('core', {}).get('mode')}")
    print(f"theme: dark={cfg.theme_pair('')[0]!r} light={cfg.theme_pair('')[1]!r}")
    print(f"state_dir: {STATE_DIR} ({present(STATE_DIR)})")
    print(f"state_file: {STATE_FILE} ({present(STATE_FILE)})")
    print(f"legacy_state_file: {LEGACY_STATE_FILE} ({present(LEGACY_STATE_FILE)})")
    print(f"integrations_dir: {INTEGRATIONS_DIR} ({present(INTEGRATIONS_DIR)})")
    print(f"mode: {cfg.mode}")
    print(f"last_apply: {lines}")
    print("adapters:")
    for adapter in adapters_module.load():
        enabled = cfg.integration_enabled(adapter.name)
        try:
            detected = adapter.detect(ctx)
        except Exception as exc:  # diagnostics must not fail
            detected = f"error: {exc}"
        print(f"  {adapter.name}: enabled={enabled} detected={detected}")
    print("state consumers (no adapter needed): wezterm, nvim, opencode, clink, bash")
    print(f"zellij binary: {shutil.which('zellij') or 'missing'}")


def core_state():
    """Last applied state, without importing the compatibility script."""
    if STATE_FILE.is_file():
        return STATE_FILE.read_text(encoding="utf-8").splitlines()
    return "missing"


if __name__ == "__main__":
    main()
