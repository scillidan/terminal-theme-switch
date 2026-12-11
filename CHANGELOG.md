# Changelog

## 2.0.0

Rewritten around one entry point, file-based state and deletable adapters.

### Added

- `themes.toml`: flat `version`/`mode`/`disabled`, one `[themes]` dark/light
  table and optional per-app overrides.
- `state.json` plus `appearance`, `state.env` and `state.cmd`, written
  atomically, so Lua, sh and cmd.exe read files instead of parsing stdout.
- `terminal_theme_switch/` package with a discovered adapter registry
  (`detect` / `apply`) and `sources/` (`os`, `wezterm`, `manual`).
- `diagnose.py`: read-only report of paths, config, last apply and detected
  adapters.
- 125 unit tests across Windows and Linux CI; everything runs in a sandbox.

### Changed

- `themes/config.toml` is a flat file under `~/.config` (or `$XDG_CONFIG_HOME`,
  or `$TERMINAL_THEME_SWITCH_CONFIG`) instead of a tool-named directory in
  application data. Top-level `mode`, `disabled = [...]`, one `[themes]` table.
- Lua integrations load the package from `opts.home` /
  `TERMINAL_THEME_SWITCH_HOME` and call the wrapper by absolute path; no
  `PATH` dependency, no `path` subcommand.
- Alacritty bridge reads `[themes.alacritty]`, so the old
  `terminal-theme-switch.toml` sidecar is no longer needed.
- Parsers use `tomllib`; rewrites use one line-based writer that keeps
  comments, ordering and CRLF.
- `system` mode follows the OS probe with no WezTerm running. WezTerm is an
  optional higher-fidelity trigger, never a requirement.
- `.gitattributes` pins `*.cmd` and `*.reg` to CRLF instead of the repo-wide
  `eol=lf` rule.
- Launchers read `state.env` / `state.cmd`; `awk`, `for /f` and `tokens=2`
  parsing is gone.

### Removed

- The eleven-command CLI and its undocumented stdout contract, including
  `terminal-theme-switch.py`, `bin/terminal-theme-switch*.cmd` command surface,
  and every stdout-parsing launcher.
- Keypirinha integration (adapter, launcher, startup helpers). Recover from git
  history if needed; `legacy/keypirinha/` explains the contract.

### Fixed

- An inline comment no longer drops a theme key.
- Single-quoted theme names are no longer part of the filename.
- A `[theme]` rewrite can no longer emit duplicate `base16_theme` keys; it
  refuses instead.
- Yazi's `[flavor]` block keeps extra keys, comments and CRLF.
- eilmeldung's overlay is created by `apply` again (the CLI used to be the only
  creator), so its launcher always has a `-c` target.
- `saved_mode()` no longer lets an invalid current state file hide a valid
  legacy one.

### Parked

- Alacritty: code and launchers moved to `legacy/alacritty/`, untested and
  unregistered, pending a standalone port with a fixed `general.import` path
  and `live_config_reload`. `legacy/alacritty/bin/alacritty-theme` still works
  as a bridge (it reads the generated state and prints nothing), so an existing
  `alacritty-boot.cmd` keeps launching with a theme.
