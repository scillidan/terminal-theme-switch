"""Print the Alacritty theme file for the current appearance.

Bridge for dotfiles_win/alacritty-boot.cmd while the standalone Alacritty port
is pending. Theme names come from themes.toml.
"""

from legacy.alacritty.alacritty import sync_alacritty
from terminal_theme_switch.appearance import current
from terminal_theme_switch.config import load
from terminal_theme_switch.state import saved_mode

print(sync_alacritty(current(saved_mode()), load().theme_pair("alacritty")))
