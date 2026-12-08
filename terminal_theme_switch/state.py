"""State file access and atomic replacement."""

import os
import subprocess
import time

from .paths import LEGACY_STATE_FILE, STATE_DIR, STATE_FILE

MODES = ("system", "dark", "light")


def read_mode(path):
    try:
        mode = path.read_text(encoding="utf-8").splitlines()[0].strip()
        return mode if mode in MODES else "system"
    except (OSError, IndexError):
        return None


def saved_mode():
    for path in (STATE_FILE, LEGACY_STATE_FILE):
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


def write_state(mode, appearance):
    """Phase 1 format: two lines, mode then appearance."""
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    temporary = STATE_FILE.with_name(f".{STATE_FILE.name}.{os.getpid()}.tmp")
    temporary.write_text(f"{mode}\n{appearance}\n", encoding="utf-8")
    replace_with_retry(temporary, STATE_FILE)
