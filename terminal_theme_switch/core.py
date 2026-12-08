"""Resolve the appearance once, then let every detected adapter apply it."""

from . import adapters, appearance as appearance_source
from .paths import STATE_DIR
from .state import write_state


def refresh(mode):
    resolved = appearance_source.current(mode)
    write_state(mode, resolved)
    ctx = adapters.Context(STATE_DIR)
    for adapter in adapters.load():
        if adapter.detect(ctx):
            adapter.apply(ctx, resolved)
    return resolved
