"""Text rewriting for files the user owns.

Phase 1 keeps the existing line-based implementations verbatim; Phase 2
replaces the reads with tomllib/configparser.
"""

import re


def read_theme_pair(path):
    """Read the dark/light theme names from a tool-owned sidecar file."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None, None
    pair = {}
    for line in text.splitlines():
        match = re.match(r'\s*(dark|light)\s*=\s*"?([^"]*)"?\s*$', line)
        if match:
            pair[match.group(1)] = match.group(2).strip()
    return pair.get("dark"), pair.get("light")


def theme_toml(text, name):
    """Set [theme] base16_theme while preserving every other line."""
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    header = None
    end = len(lines)
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            if header is not None:
                end = i
                break
            if stripped == "[theme]":
                header = i
    if header is None:
        lines.extend(["", "[theme]", f'base16_theme = "{name}"'])
    else:
        for i in range(header + 1, end):
            if re.match(r"\s*base16_theme\s*=", lines[i]):
                indent = lines[i][: len(lines[i]) - len(lines[i].lstrip())]
                lines[i] = f'{indent}base16_theme = "{name}"'
                break
        else:
            lines.insert(header + 1, f'base16_theme = "{name}"')
    return newline.join(lines).rstrip() + newline


def keypirinha_theme_pair(text):
    dark = light = None
    section = None
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            section = stripped
            continue
        if section != "[terminal-theme-switch]":
            continue
        match = re.match(r'(dark|light)\s*=\s*"?([^"]*)"?\s*$', stripped)
        if match:
            if match.group(1) == "dark":
                dark = match.group(2).strip()
            else:
                light = match.group(2).strip()
    return dark, light


def keypirinha_set_theme(text, value):
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    gui = None
    end = len(lines)
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            if gui is not None:
                end = i
                break
            if stripped.lower() == "[gui]":
                gui = i
    if gui is None:
        lines.extend(["", "[gui]", f"theme = {value}"])
    else:
        for i in range(gui + 1, end):
            if re.match(r"\s*theme\s*=", lines[i]):
                lines[i] = f"theme = {value}"
                break
        else:
            lines.insert(gui + 1, f"theme = {value}")
    return newline.join(lines).rstrip() + newline


def flavor_names(theme_text):
    light = dark = None
    in_flavor = False
    for line in theme_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            in_flavor = stripped == "[flavor]"
            continue
        if not in_flavor:
            continue
        match = re.match(r'(light|dark)\s*=\s*"([^"]+)"', stripped)
        if match:
            if match.group(1) == "light":
                light = match.group(2)
            else:
                dark = match.group(2)
    return light, dark


def flavor_theme(theme_text, flavor):
    lines = []
    in_flavor = False
    replaced = False
    for line in theme_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            in_flavor = False
            if stripped == "[flavor]":
                lines.extend(
                    ["[flavor]", f'dark = "{flavor}"', f'light = "{flavor}"', ""]
                )
                replaced = True
                in_flavor = True
                continue
        if in_flavor:
            continue
        lines.append(line)
    if not replaced:
        lines.extend(["", "[flavor]", f'dark = "{flavor}"', f'light = "{flavor}"'])
    return "\n".join(lines).strip() + "\n"
