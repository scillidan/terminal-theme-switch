"""Zellij: retheme live sessions. Also covers terminals without CSI 2031."""

import shutil
import subprocess

from . import Adapter


def apply(appearance):
    try:
        sessions = subprocess.run(
            ["zellij", "list-sessions", "--short"],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        if sessions.returncode:
            return
        for session in sessions.stdout.splitlines():
            subprocess.run(
                ["zellij", "--session", session, "action", f"set-{appearance}-theme"],
                capture_output=True,
                timeout=2,
                check=False,
            )
    except (OSError, subprocess.TimeoutExpired):
        pass


class Zellij(Adapter):
    name = "zellij"

    def detect(self, ctx):
        return shutil.which("zellij") is not None

    def apply(self, ctx, appearance):
        return apply(appearance)


ADAPTER = Zellij()
