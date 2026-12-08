# Optional: follow the OS appearance with no WezTerm running

Nothing here is installed by default. `core.apply` is a one-shot command; it
picks up the OS appearance whenever something calls it. WezTerm calls it on
`update-status`, but with WezTerm closed and only Alacritty (or a bare tmux)
available nothing triggers it.

Add a slow periodic caller if you want system mode to follow the OS without
WezTerm. Two minutes is plenty: the OS theme handoff is itself seconds slow.

## Linux: systemd user timer

`~/.config/systemd/user/terminal-theme-switch.service`

```ini
[Unit]
Description=Apply the terminal theme

[Service]
Type=oneshot
Environment=PYTHONPATH=%h/.local/share/terminal-theme-switch
ExecStart=/usr/bin/python3 -m terminal_theme_switch.core apply
```

`~/.config/systemd/user/terminal-theme-switch.timer`

```ini
[Unit]
Description=Apply the terminal theme periodically

[Timer]
OnBootSec=30s
OnUnitActiveSec=2min

[Install]
WantedBy=timers.target
```

```sh
systemctl --user daemon-reload
systemctl --user enable --now terminal-theme-switch.timer
```

`PYTHONPATH` must point at the directory that contains `terminal_theme_switch/`
(the `install.sh` data directory). Adjust the interpreter path if yours is not
`/usr/bin/python3`.

## Windows: scheduled task

```cmd
schtasks /create /tn terminal-theme-switch /tr "python -m terminal_theme_switch.core apply" /sc minute /mo 2 /f
schtasks /delete /tn terminal-theme-switch /f
```

`python` must be on the task's PATH, and `PYTHONPATH` must contain the folder
that holds `terminal_theme_switch\` (set it in the task environment or use the
full path to the installed package directory).

## Why not a file watcher

The appearance lives in the OS and in `state.json`, not in a file any of these
apps watch. Polling `apply` is cheap (one registry read, a few atomic writes)
and needs no long-lived process, which is the point: closing WezTerm must not
stop the theme from following the system.
