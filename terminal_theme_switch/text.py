"""Reading and rewriting files the user owns, with the standard library.

Reads go through tomllib. Writes stay line-based: these files carry the user's
comments and ordering, which a serialiser would destroy.
"""

import re
import tomllib


def read_raw(path):
    """Read without newline translation, so CRLF round-trips."""
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return file.read()


def read_toml(path):
    return tomllib.loads(read_raw(path))


def newline_of(text):
    return "\r\n" if "\r\n" in text else "\n"


def read_theme_pair(path):
    """dark/light from a tool-owned sidecar; None when absent or unreadable."""
    try:
        data = read_toml(path)
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
        return None, None
    dark, light = data.get("dark"), data.get("light")
    return (
        dark if isinstance(dark, str) else None,
        light if isinstance(light, str) else None,
    )


def flavor_names(theme_text):
    """(light, dark) from yazi's [flavor] table."""
    try:
        data = tomllib.loads(theme_text)
    except (tomllib.TOMLDecodeError, UnicodeDecodeError):
        return None, None
    flavor = data.get("flavor")
    if not isinstance(flavor, dict):
        return None, None
    dark, light = flavor.get("dark"), flavor.get("light")
    return (
        light if isinstance(light, str) else None,
        dark if isinstance(dark, str) else None,
    )


def _is_header(line):
    stripped = line.strip()
    return stripped.startswith("[") and stripped.endswith("]")


def _find_region(lines, section):
    """Body range of [section]; section=None means the top-level region.

    Returns (start, end, missing). Missing sections return the insertion point
    instead, which for the top level is just before the first header.
    """
    first_header = next(
        (index for index, line in enumerate(lines) if _is_header(line)), len(lines)
    )
    if section is None:
        return 0, first_header, False
    wanted = f"[{section.lower()}]"
    for index, line in enumerate(lines):
        if not _is_header(line):
            continue
        if line.strip().lower() == wanted:
            end = next(
                (
                    other
                    for other in range(index + 1, len(lines))
                    if _is_header(lines[other])
                ),
                len(lines),
            )
            return index + 1, end, False
    return first_header, first_header, True


def set_keys(text, section, values, quote='"', duplicates="raise"):
    """Rewrite keys of [section] in place, keeping every other line.

    ``section=None`` targets top-level keys. ``quote=""`` writes bare values.
    ``duplicates="raise"`` refuses to touch a file that already repeats a key
    we are about to write, instead of leaving one of the two values effective.
    """
    newline = newline_of(text)
    lines = text.splitlines()
    start, end, missing = _find_region(lines, section)

    if missing:
        lines.append("")
        lines.append(f"[{section}]")
        lines.extend(f"{key} = {quote}{value}{quote}" for key, value in values.items())
        return newline.join(lines).rstrip() + newline

    pending = dict(values)
    replaced = set()
    out = []
    insert_after = 0 if section is not None else None
    for index in range(start, end):
        line = lines[index]
        match = re.match(r"(\s*)([A-Za-z0-9_.-]+)\s*=", line)
        if not match or match.group(2) not in values:
            out.append(line)
            continue
        key = match.group(2)
        if key in replaced:
            if duplicates == "raise":
                raise ValueError(f"duplicate [{section}] {key}")
            continue
        replaced.add(key)
        out.append(f"{match.group(1)}{key} = {quote}{pending.pop(key)}{quote}")
        insert_after = len(out)

    if insert_after is None:
        insert_after = len(out)
    missing_lines = [f"{key} = {quote}{value}{quote}" for key, value in pending.items()]
    body = out[:insert_after] + missing_lines + out[insert_after:]
    kept = lines[:start] + body + lines[end:]
    return newline.join(kept).rstrip() + newline


def ensure_toml(text, where):
    try:
        tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise SystemExit(f"{where}: refusing to write invalid TOML ({exc})")
    return text


def theme_toml(text, name, where="eilmeldung"):
    return ensure_toml(set_keys(text, "theme", {"base16_theme": name}), where)


def flavor_theme(theme_text, flavor, where="yazi"):
    return ensure_toml(
        set_keys(theme_text, "flavor", {"dark": flavor, "light": flavor}), where
    )
