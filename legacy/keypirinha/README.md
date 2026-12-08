# Keypirinha startup helpers, retired

These two `.reg` files registered a `Run` key that launched
`keypirinha-theme.cmd` at login. Both the launcher and the adapter
(`adapters/keypirinha.py`) were removed when the integration was retired, and
the paths in the `.reg` files pointed at a Scoop install that no longer exists.

Kept as reference only. Git history has the adapter and launcher if Keypirinha
ever comes back:

    git log --all -- terminal_theme_switch/adapters/keypirinha.py

To bring it back, re-add an adapter implementing detect/apply and point
`[theme.keypirinha]` (or `[theme]`) at the theme names. The core does not need
to change.
