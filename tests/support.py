"""Sandboxed environment and a fresh import of the core module.

The core module reads its paths from the environment at import time, so every
test must set the environment *before* loading it.
"""

import contextlib
import importlib.util
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CORE_PATH = REPO / "terminal-theme-switch.py"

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
)


@contextlib.contextmanager
def sandbox():
    """Point every path the core module derives at a throwaway directory."""
    saved = {key: os.environ.get(key) for key in _ENV_KEYS}
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        names = ("home", "state", "config", "appdata", "localappdata", "scoop")
        for name in names:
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
        )
        try:
            yield root
        finally:
            for key, value in saved.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value


def load_core():
    """Import terminal-theme-switch.py as a fresh module under current env.

    The package derives its paths at import time, so cached modules from an
    earlier sandbox must be dropped first.
    """
    for name in tuple(sys.modules):
        if name.startswith(("terminal_theme_switch", "legacy")):
            del sys.modules[name]
    spec = importlib.util.spec_from_file_location("core_under_test", CORE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@contextlib.contextmanager
def sandbox_core():
    """Sandbox plus a core module loaded under that sandbox."""
    with sandbox() as root:
        yield root, load_core()


def module(name):
    """A package module loaded by the most recent load_core()."""
    return sys.modules[name]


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


def frozen_appearance(core, appearance="dark"):
    """Replace the OS probe so tests are deterministic and read no registry."""
    core.system_appearance = lambda: appearance
    sys.modules["terminal_theme_switch.appearance"].probe = lambda: appearance


def anything_installed(name):
    return f"/fake/bin/{name}"


def install(case, core, appearance="dark", which=anything_installed):
    """Patch subprocess, the OS probe and app detection; undo on cleanup."""
    appearance_module = sys.modules["terminal_theme_switch.appearance"]
    zellij = sys.modules["terminal_theme_switch.adapters.zellij"]
    run = FakeRun()
    saved = (subprocess.run, appearance_module.probe, zellij.shutil.which)
    subprocess.run = run
    appearance_module.probe = lambda: appearance
    zellij.shutil.which = which

    def restore():
        subprocess.run = saved[0]
        appearance_module.probe = saved[1]
        zellij.shutil.which = saved[2]

    case.addCleanup(restore)
    return run
