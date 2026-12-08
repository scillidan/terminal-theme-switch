"""Resolve the appearance and record where it came from."""

from .sources import manual, os as os_source, wezterm as wezterm_source


def resolve(mode, observed=None):
    """(appearance, source) for a mode, with an optional trigger observation."""
    if mode != "system":
        return manual.resolve(mode)
    if observed is not None:
        chosen = wezterm_source.resolve(observed)
        if chosen is not None:
            return chosen
    return os_source.resolve()


def current(mode):
    return resolve(mode)[0]
