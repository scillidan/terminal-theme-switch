"""Operating-system appearance. The authoritative default source.

When the probe cannot answer, the last applied appearance is reused, and only
then a hard-coded dark. That keeps system mode working with no WezTerm, no
session bus and no window manager.
"""

import os
import re
import subprocess

from .. import state


def probe():
    """Return "dark", "light" or None when the OS cannot answer."""
    if os.name == "nt":
        try:
            import winreg

            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
            )
            with key:
                return (
                    "light"
                    if winreg.QueryValueEx(key, "AppsUseLightTheme")[0]
                    else "dark"
                )
        except OSError:
            return None

    try:
        result = subprocess.run(
            [
                "gdbus",
                "call",
                "--session",
                "--dest",
                "org.freedesktop.portal.Desktop",
                "--object-path",
                "/org/freedesktop/portal/desktop",
                "--method",
                "org.freedesktop.portal.Settings.ReadOne",
                "org.freedesktop.appearance",
                "color-scheme",
            ],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        match = re.search(r"uint32\s+([12])", result.stdout)
        if match:
            return "dark" if match.group(1) == "1" else "light"
    except (OSError, subprocess.TimeoutExpired):
        pass
    return None


def resolve():
    value = probe()
    if value is not None:
        return value, "os"
    cached = (state.read_state() or {}).get("appearance")
    if cached in ("dark", "light"):
        return cached, "cache"
    return "dark", "default"
