"""Resolve the appearance once, then let every enabled, detected adapter apply it.

The only entry point triggers use:

    python -m terminal_theme_switch.core apply
    python -m terminal_theme_switch.core apply --appearance dark --source wezterm
    python -m terminal_theme_switch.core cycle
    python -m terminal_theme_switch.core dark

Nothing is printed; success is observed through state.json.
"""

import sys

from . import adapters, appearance, config as config_module, state
from .paths import STATE_DIR

CYCLE = {"system": "dark", "dark": "light", "light": "system"}


def apply(mode=None, appearance_override=None, source=None):
    cfg = config_module.load()
    mode = mode or cfg.mode
    resolved, where = appearance.resolve(mode, appearance_override)
    if source and appearance_override in ("dark", "light"):
        where = source

    saved = state.write_state(mode, resolved, where)
    ctx = adapters.Context(STATE_DIR, cfg)
    for adapter in adapters.load():
        if cfg.integration_enabled(adapter.name) and adapter.detect(ctx):
            adapter.apply(ctx, resolved)
    return saved


def cycle(mode=None):
    cfg = config_module.load()
    next_mode = CYCLE[mode or cfg.mode]
    cfg.set_mode(next_mode)
    return apply(next_mode)


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    override = source = None
    positional = []
    index = 0
    while index < len(args):
        arg = args[index]
        if arg in ("--appearance", "--source") and index + 1 < len(args):
            value = args[index + 1]
            if arg == "--appearance":
                override = value
            else:
                source = value
            index += 2
            continue
        positional.append(arg)
        index += 1

    command = positional[0] if positional else "apply"
    if command == "apply":
        apply(appearance_override=override, source=source)
    elif command == "cycle":
        cycle()
    elif command in state.MODES:
        config_module.load().set_mode(command)
        apply(command)
    else:
        raise SystemExit(
            "usage: apply [--appearance dark|light] [--source name] | cycle | "
            "system | dark | light"
        )


if __name__ == "__main__":
    main()
