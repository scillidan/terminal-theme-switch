"""Reading and rewriting files the user owns, with the standard library.

Reads go through tomllib / configparser. Writes stay line-based: these files
carry the user's comments and ordering, which a serialiser would destroy.
"""

import configparser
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


def _unquote(value):
    if value is None:
        return None
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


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


def read_ini_section(text, section):
    parser = configparser.ConfigParser(
        interpolation=None,
        strict=False,
        allow_no_value=True,
        inline_comment_prefixes=("#",),
    )
    try:
        parser.read_string(text)
    except configparser.Error:
        return {}
    if not parser.has_section(section):
        return {}
    return {key: _unquote(value) for key, value in parser.items(section)}


def keypirinha_theme_pair(text):
    values = read_ini_section(text, "terminal-theme-switch")
    return values.get("dark"), values.get("light")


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


def set_keys(text, section, values, quote='"', duplicates="raise"):
    """Rewrite keys of [section] in place, keeping every other line.

    Creates the section when absent. ``quote=""`` writes bare INI values.
    ``duplicates="raise"`` refuses to touch a file that already repeats a key
    we are about to write, instead of leaving one of the two values effective.
    """
    newline = newline_of(text)
    lines = text.splitlines()
    header = None
    end = len(lines)
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            if header is not None:
                end = index
                break
            if stripped.lower() == f"[{section.lower()}]":
                header = index

    if header is None:
        lines.append("")
        lines.append(f"[{section}]")
        lines.extend(f"{key} = {quote}{value}{quote}" for key, value in values.items())
        return newline.join(lines).rstrip() + newline

    pending = dict(values)
    replaced = set()
    dropped = set()
    last_touched = header
    for index in range(header + 1, end):
        match = re.match(r"(\s*)([A-Za-z0-9_.-]+)\s*=", lines[index])
        if not match or match.group(2) not in values:
            continue
        key = match.group(2)
        if key in replaced:
            if duplicates == "raise":
                raise ValueError(f"duplicate [{section}] {key}")
            dropped.add(index)
            continue
        replaced.add(key)
        last_touched = index
        lines[index] = f"{match.group(1)}{key} = {quote}{pending.pop(key)}{quote}"

    kept = [line for index, line in enumerate(lines) if index not in dropped]
    missing = [f"{key} = {quote}{value}{quote}" for key, value in pending.items()]
    kept[last_touched + 1 : last_touched + 1] = missing
    return newline.join(kept).rstrip() + newline


def ensure_toml(text, where):
    try:
        tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise SystemExit(f"{where}: refusing to write invalid TOML ({exc})")
    return text


def theme_toml(text, name, where="eilmeldung"):
    return ensure_toml(set_keys(text, "theme", {"base16_theme": name}), where)


def keypirinha_set_theme(text, value):
    return set_keys(text, "gui", {"theme": value}, quote="", duplicates="drop")


def flavor_theme(theme_text, flavor, where="yazi"):
    return ensure_toml(
        set_keys(theme_text, "flavor", {"dark": flavor, "light": flavor}), where
    )
