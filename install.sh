#!/bin/sh
set -eu

name=terminal-theme-switch
data="${XDG_DATA_HOME:-$HOME/.local/share}/$name"
bin="${XDG_BIN_HOME:-$HOME/.local/bin}"
src=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

rm -rf "$data"
mkdir -p "$data" "$bin"
cp -R "$src/terminal_theme_switch" "$data/"
cp "$src/diagnose.py" "$src/config.example.toml" "$data/"
cp -R "$src/integrations" "$src/bin" "$data/"
for launcher in terminal-theme-switch opencode-theme yazi-theme eilmeldung-theme; do
    chmod +x "$data/bin/$launcher"
    ln -sfn "$data/bin/$launcher" "$bin/$launcher"
done

# Zellij's Run action uses the Windows-style name on both platforms.
cat >"$data/$name.cmd" <<EOF
#!/bin/sh
PYTHONPATH="$data\${PYTHONPATH:+:\$PYTHONPATH}" exec python3 -m terminal_theme_switch.core "\$@"
EOF
chmod +x "$data/$name.cmd"
ln -sfn "$data/$name.cmd" "$bin/$name.cmd"

PYTHONPATH="$data" python3 -c "import terminal_theme_switch"
