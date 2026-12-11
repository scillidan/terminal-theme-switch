# Alacritty support, parked

`alacritty.py` is a verbatim copy of the adapter that shipped in the core,
plus `apply.py`, a four-line bridge. Neither is registered nor exercised by the
test suite.

## Why a bridge exists

`dotfiles_win/scripts/alacritty-boot.cmd` runs `alacritty-theme`, which the
retired CLI used to provide. `bin/alacritty-theme[.cmd]` here keeps that
working: it resolves the current appearance, copies the theme out of
`$USERHOME/Share/dotfiles/.config/alacritty/themes`, and launches Alacritty
with the resulting path. Add this directory to PATH to use it.

## What a standalone port needs

- A stable import file. Today the theme is copied to
  `<state>/alacritty.toml`; keep that name fixed so Alacritty can reload it in
  place instead of being relaunched.
- `live_config_reload = true` in the user's `alacritty.toml`, with
  `general.import` pointing at that fixed path. Then the launcher, this
  directory and the stdout hand-off can all be deleted.
- Theme files generated from the central `[theme]` table instead of the
  private `$USERHOME/Share/dotfiles` layout and its sidecar.
- A `detect()` that checks for that import line, and an `apply()` that writes
  the theme file. Like every other adapter, no core change.
