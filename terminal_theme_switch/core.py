"""Resolve the appearance once, then let every enabled, detected adapter apply it."""

from . import adapters, appearance as appearance_source, config as config_module
from .paths import STATE_DIR
from .state import write_state


def refresh(mode):
    cfg = config_module.load()
    resolved = appearance_source.current(mode)
    write_state(mode, resolved)
    ctx = adapters.Context(STATE_DIR, cfg)
    for adapter in adapters.load():
        if cfg.integration_enabled(adapter.name) and adapter.detect(ctx):
            adapter.apply(ctx, resolved)
    return resolved
