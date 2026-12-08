"""Alacritty support, parked.

`alacritty.py` is a verbatim copy of the adapter that used to ship in the core.
It is not registered and not exercised by the test suite.

What a future standalone port needs before this can come back:

- A stable import file. Today `sync_alacritty` copies a theme file from
  `$USERHOME/Share/dotfiles/.config/alacritty/themes` into the state directory
  and the launcher hands that path to `alacritty --option=general.import=[...]`.
  Copying into state works, but a single fixed path (`<state>/alacritty.toml`)
  that never changes name is what lets Alacritty reload in place.
- `live_config_reload = true` in the user's `alacritty.toml`, pointing
  `general.import` at that fixed path. Without it the theme only applies on
  start, so the launcher is still required.
- A per-appearance pair of theme files, generated from the central
  `[theme] dark/light` table, instead of the private `$USERHOME/Share/dotfiles`
  layout hard-coded here.
- `bin/alacritty-theme` (see `bin/`) can then be deleted; Alacritty watches the
  fixed file and needs no launcher and no stdout contract.
"""
