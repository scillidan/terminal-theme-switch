"""Sandboxed environment and a fresh import of the package.

The package derives its paths from the environment at import time, so every
test sets the environment first and then imports the package again.
"""

import contextlib
import importlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

_ENV_KEYS = (
    "HOME",
    "USERPROFILE",
    "LOCALAPPDATA",
    "APPDATA",
    "XDG_STATE_HOME",
    "XDG_CONFIG_HOME",
    "SCOOP",
    "USERHOME",
    "TERMINAL_THEME_SWITCH_CONFIG",
    "TERMINAL_THEME_SWITCH_HOME",
)


@contextlib.contextmanager
def sandbox():
    """Point every path the package derives at a throwaway directory."""
    saved = {key: os.environ.get(key) for key in _ENV_KEYS}
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        for name in ("home", "state", "config", "appdata", "localappdata", "scoop"):
            (root / name).mkdir(parents=True, exist_ok=True)
        os.environ.update(
            HOME=str(root / "home"),
            USERPROFILE=str(root / "home"),
            USERHOME=str(root / "home"),
            LOCALAPPDATA=str(root / "localappdata"),
            APPDATA=str(root / "appdata"),
            XDG_STATE_HOME=str(root / "state"),
            XDG_CONFIG_HOME=str(root / "config"),
            SCOOP=str(root / "scoop"),
            TERMINAL_THEME_SWITCH_CONFIG="",
            TERMINAL_THEME_SWITCH_HOME="",
        )
        try:
            yield root
        finally:
            for key, value in saved.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value


def purge():
    """Drop cached package modules so the next import sees the new env."""
    for name in tuple(sys.modules):
        if name.startswith(("terminal_theme_switch", "legacy")):
            del sys.modules[name]


def load_core():
    purge()
    return importlib.import_module("terminal_theme_switch.core")


def module(name):
    return importlib.import_module(name)


def write(path, text, newline=""):
    """Write exact bytes-in-text; newline="" disables platform translation."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline=newline) as file:
        file.write(text)
    return path


class FakeRun:
    """Stand-in for subprocess.run that records calls and never spawns anything."""

    def __init__(self, stdout=""):
        self.calls = []
        self.stdout = stdout

    def __call__(self, args, **kwargs):
        self.calls.append((list(args), kwargs))
        return subprocess.CompletedProcess(args, 0, self.stdout, "")


def anything_installed(name):
    return f"/fake/bin/{name}"


def install(case, appearance="dark", which=anything_installed, stdout=""):
    """Patch subprocess, the OS probe and app detection; undo on cleanup."""
    os_source = module("terminal_theme_switch.sources.os")
    zellij = module("terminal_theme_switch.adapters.zellij")
    run = FakeRun(stdout)
    saved = (subprocess.run, os_source.probe, zellij.shutil.which)
    subprocess.run = run
    os_source.probe = lambda: appearance
    zellij.shutil.which = which

    def restore():
        subprocess.run = saved[0]
        os_source.probe = saved[1]
        zellij.shutil.which = saved[2]

    case.addCleanup(restore)
    return run


def frozen_appearance(appearance="dark"):
    """Replace the OS probe so tests are deterministic and read no registry."""
    module("terminal_theme_switch.sources.os").probe = lambda: appearance
