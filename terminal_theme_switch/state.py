"""Canonical state plus the zero-parse files consumers read.

state.json is for humans and tools. appearance / state.env / state.cmd are what
Lua, sh and cmd.exe read, so no consumer ever parses a subprocess.
"""

import json
import os
import subprocess
import time
from datetime import datetime

from .paths import LEGACY_STATE_FILE, STATE_DIR, STATE_FILE
from .text import read_raw

MODES = ("system", "dark", "light")

APPEARANCE_FILE = STATE_DIR / "appearance"
ENV_FILE = STATE_DIR / "state.env"
CMD_FILE = STATE_DIR / "state.cmd"
OLD_STATE_FILE = STATE_DIR / "state"


def read_mode(path):
    try:
        mode = read_raw(path).splitlines()[0].strip()
        return mode if mode in MODES else "system"
    except (OSError, IndexError):
        return None


def read_state():
    try:
        data = json.loads(read_raw(STATE_FILE))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def saved_mode():
    data = read_state()
    if data and data.get("mode") in MODES:
        return data["mode"]
    for path in (OLD_STATE_FILE, LEGACY_STATE_FILE):
        mode = read_mode(path)
        if mode is not None:
            return mode
    return "system"


def replace_with_retry(temporary, target):
    # Windows readers can briefly hold the destination without delete sharing.
    for attempt in range(100):
        try:
            os.replace(temporary, target)
            return
        except PermissionError:
            if os.name != "nt" or attempt == 99:
                temporary.unlink(missing_ok=True)
                raise
            time.sleep(0.01)


def write_text(path, text):
    with path.open("w", encoding="utf-8", newline="") as file:
        file.write(text)


def atomic_write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    write_text(temporary, text)
    replace_with_retry(temporary, path)


def replace_dir(link, target):
    if os.path.lexists(link):
        try:
            if link.resolve() == target.resolve():
                return
        except OSError:
            pass
        if link.is_dir() and not link.is_symlink():
            os.rmdir(link)
        else:
            link.unlink()
    if os.name == "nt":
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)],
            capture_output=True,
            check=True,
        )
    else:
        link.symlink_to(target, target_is_directory=True)


def write_state(mode, appearance, source="os"):
    previous = read_state() or {}
    try:
        seq = int(previous.get("seq", 0)) + 1
    except (TypeError, ValueError):
        seq = 1
    data = {
        "version": 1,
        "mode": mode,
        "appearance": appearance,
        "seq": seq,
        "source": source,
        "updated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    atomic_write(STATE_FILE, json.dumps(data, indent=2) + "\n")
    atomic_write(APPEARANCE_FILE, f"{appearance}\n")
    atomic_write(ENV_FILE, f"MODE={mode}\nAPPEARANCE={appearance}\nSEQ={seq}\n")
    atomic_write(
        CMD_FILE,
        f'set "MODE={mode}"\r\nset "APPEARANCE={appearance}"\r\nset "SEQ={seq}"\r\n',
    )
    return data
