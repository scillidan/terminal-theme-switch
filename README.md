# terminal-theme-switch

One dark / light / system preference for your terminal applications.

Windows: WezTerm, Neovim, Yazi, eilmeldung, OpenCode, Zellij.
Linux: WezTerm, Neovim, Yazi, eilmeldung, OpenCode, Zellij.

Formerly a single 500-line script that exposed eleven subcommands and had ~12
launchers plus two Lua integrations parsing its stdout. It is now a small
package with one entry point, file-based state, and adapters you can delete.

## How it works

`apply` resolves the appearance exactly once, writes the state files, then runs
every adapter that is enabled and detects its app:

```
config.toml ──> core.apply() ──> state.json / appearance / state.env / state.cmd
                     │
                     └──> adapters: yazi, zellij, eilmeldung (+ any you add)
```

Nothing is printed. Success is observed through `state.json`, which is why no
launcher parses a subprocess any more.

| File | Consumer | Contents |
| --- | --- | --- |
| `state.json` | tools, humans, `diagnose` | `version, mode, appearance, seq, source, updated_at` |
| `appearance` | Neovim, WezTerm | one line: `dark` or `light` |
| `state.env` | bash, sh launchers | `MODE=…`, `APPEARANCE=…`, `SEQ=…` |
| `state.cmd` | `cmd.exe`, `.cmd` launchers | `set "MODE=…"`, `set "APPEARANCE=…"`, `set "SEQ=…"` |

Paths:

- state: `%LOCALAPPDATA%\terminal-theme-switch` / `$XDG_STATE_HOME/terminal-theme-switch`
- config: `~/.config/terminal-theme-switch/config.toml` (`$XDG_CONFIG_HOME`
  when set, `$TERMINAL_THEME_SWITCH_CONFIG` to override the file). It is a
  dotfile: repository-tracked, not stored in application data.

## Requirements

Python 3.11 or newer. Standard library only (`tomllib` needs 3.11).

## Install

Linux/macOS shell:

```sh
./install.sh          # copies into ~/.local/share/terminal-theme-switch
./uninstall.sh        # removes that one directory
```

Windows: put the repository (or the release zip) somewhere stable and add
`bin\` to `PATH`. `bin\terminal-theme-switch.cmd` finds the package next to it.

Nothing writes to an application's own config except the adapters listed below,
and each of those writes only a file it generated or a single key it owns.

## Configure

Copy `config.example.toml` to `~/.config/terminal-theme-switch/config.toml`
(or point `TERMINAL_THEME_SWITCH_CONFIG` at it, or keep it in your dotfiles and
junction that directory, as with any other XDG config).

```toml
version = 1

[core]
mode = "system"            # system | dark | light

[theme]
dark  = "vanta"
light = "lauds"

[integrations]
# [integrations.yazi]
# enabled = false

[integrations.alacritty]
enabled = false            # reserved; ported separately
```

- `[theme]` is the single source of truth for names. Per-app overrides are
  optional: `[theme.yazi] dark = "…"`, `[theme.eilmeldung] light = "…"`.
  Any key you leave out falls back to `[theme]`.
- An adapter runs only when its section is absent or `enabled = true`, **and**
  its `detect()` finds the app. Absence of `[integrations.<name>]` means auto.
- Deleting the config file is safe: the mode falls back to the old state file
  and theme names to each app's own sidecar. See *Legacy fallbacks* below.

## What each integration reads

| App | Mechanism | Written by |
| --- | --- | --- |
| Yazi | `YAZI_CONFIG_HOME` → `state/yazi/<appearance>/` | `adapters/yazi.py` |
| Zellij | `zellij --session … action set-<appearance>-theme` | `adapters/zellij.py` |
| eilmeldung | `-c state/eilmeldung` (generated config) | `adapters/eilmeldung.py` |
| Neovim | timer re-reads `appearance` every second | nothing (state only) |
| WezTerm | reads `appearance` + `state.env` | nothing (state only) |
| OpenCode | `bin/opencode-theme*` builds `OPENCODE_CLI_CONFIG_CONTENT` from `APPEARANCE` | nothing (state only) |
| Clink / bash | `source state.env` | nothing (state only) |

Launchers are three lines: read the generated file, export one variable, exec
the app. No theme logic, no OS probing, no polling in the shell.

## Triggering apply

The single entry point is:

```
python -m terminal_theme_switch.core apply
python -m terminal_theme_switch.core apply --appearance dark --source wezterm
python -m terminal_theme_switch.core cycle
python -m terminal_theme_switch.core system|dark|light
```

`bin/terminal-theme-switch` (and `.cmd`) is a three-line wrapper for it.

Both Lua integrations accept `opts.home` in `setup()` and call that wrapper by
absolute path, so the package does not need to be on `PATH` for the terminal or
the editor. A dotfiles config sets it to the checkout:

```lua
theme.setup(config, { dark = "vanta", light = "lauds" }, { home = "…/terminal-theme-switch" })
```

`TERMINAL_THEME_SWITCH_HOME` is the environment fallback for the same value.

- **WezTerm** (`integrations/wezterm.lua`): `update-status` and
  `window-config-reloaded` compare the applied appearance with the window's own
  and call `apply --appearance … --source wezterm` once when they differ.
  `LEADER|SHIFT+C` cycles.
- **Neovim** (`integrations/nvim.lua`): a one-second timer re-reads the
  `appearance` file. `M.cycle()` is available for a keymap.
- **Zellij** (`integrations/zellij.kdl`): `T` runs the entry point with `cycle`.
- **No WezTerm at all** (e.g. Alacritty only): `apply` works on its own, but
  nothing calls it when the OS theme changes. Add the optional periodic caller
  in [`terminal_theme_switch/triggers/watcher.md`](terminal_theme_switch/triggers/watcher.md)
  (systemd user timer or Windows scheduled task). Not installed by default.

`system` mode uses the OS probe (`winreg` / `gdbus` portal) as the
authoritative source, falls back to the last applied appearance, then to dark.
WezTerm is only a higher-fidelity observation and never required.

## Diagnose

```sh
python diagnose.py
```

```
repo: /home/you/src/terminal-theme-switch
python: 3.12.10 (posix)
config_file: /home/you/.config/terminal-theme-switch/config.toml (present)
config_mode: system
theme: dark='vanta' light='lauds'
state_dir: /home/you/.local/state/terminal-theme-switch (present)
state_file: …/state.json (present)
legacy_state_file: …/terminal-theme/state (missing)
integrations_dir: …/integrations (present)
mode: system
last_apply: {'version': 1, 'mode': 'system', 'appearance': 'dark',
             'seq': 12, 'source': 'os', 'updated_at': '…'}
adapters:
  eilmeldung: enabled=True detected=True
  yazi: enabled=True detected=True
  zellij: enabled=True detected=True
state consumers (no adapter needed): wezterm, nvim, opencode, clink, bash
zellij binary: /usr/bin/zellij
```

`diagnose` prints and touches nothing. It is not an IPC endpoint.

## Retire an integration

Two steps, no core edit:

1. Delete its `[integrations.<name>]` section (or set `enabled = false`).
2. Delete `terminal_theme_switch/adapters/<name>.py`.

Adapters are discovered by scanning the package, so a missing file is simply a
missing adapter. Keypirinha was retired exactly that way; the commit shows zero
changes outside its own file, launcher, tests and docs.

The inverse is a guarantee, not a convention: an adapter that finds no sidecar
or config section reports `detect() == False` and its `apply()` never runs. With
no `[terminal-theme-switch]` section in `keypirinha.ini`, the file was never
opened for writing.

## Add an integration

```python
from . import Adapter


class Thing(Adapter):
    name = "thing"

    def detect(self, ctx):
        return (ctx.config.path.parent / "thing.conf").is_file()

    def apply(self, ctx, appearance):
        dark, light = ctx.config.theme_pair(self.name)
        # write an overlay under ctx.state_dir, or notify a running app


ADAPTER = Thing()
```

`ctx` carries `state_dir` and the loaded `config`. Drop the module in
`terminal_theme_switch/adapters/` and it joins the registry. If the app can
watch a file, prefer a generated overlay over a launcher.

## Tests

```sh
scripts/check.cmd        # Windows
sh scripts/check.sh      # Linux
```

or `python -m unittest discover -s tests -v`. Everything runs in a temporary
HOME/XDG sandbox; no real config, registry or zellij session is touched.

## Alacritty is parked

Alacritty support (code, launchers, the private `$USERHOME/Share/dotfiles`
layout) lives in [`legacy/alacritty/`](legacy/alacritty/README.md). It is not
registered and not tested. The README there lists what a standalone port needs:
a fixed `general.import` path plus `live_config_reload`, and theme files
generated from `[theme]` instead of the private dotfiles path.

`[integrations.alacritty] enabled = false` stays in the example config as a
placeholder.

## Legacy fallbacks (one release)

Without `config.toml`:

- the mode comes from the old two-line state file (`state`, then
  `terminal-theme/state`);
- theme names come from each app's own sidecar
  (`terminal-theme-switch.toml`) or Yazi's `[flavor]` table.

Both paths are tested and will be removed in the next release.
