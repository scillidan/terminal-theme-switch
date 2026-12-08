"""Golden snapshots of the undocumented stdout contract.

Every bin/* launcher and both Lua integrations parse exactly these strings, so
Phase 1 must keep them byte-identical.
"""

import contextlib
import io
import sys
import unittest
from unittest import mock

import support


class CliTestCase(unittest.TestCase):
    def setUp(self):
        self._sandbox = support.sandbox()
        self.root = self._sandbox.__enter__()
        self.addCleanup(self._sandbox.__exit__, None, None, None)
        self.core = support.load_core()
        self.run = support.FakeRun()
        self.core.subprocess.run = self.run
        support.frozen_appearance(self.core, "dark")
        self.sidecar = (
            self.root
            / "home"
            / "Share"
            / "dotfiles"
            / ".config"
            / "alacritty"
            / "themes"
            / "terminal-theme-switch.toml"
        )

    def add_alacritty_sidecar(self):
        support.write(self.sidecar, 'dark = "d.toml"\nlight = "l.toml"\n')
        support.write(self.sidecar.parent / "d.toml", "[colors]\n")
        support.write(self.sidecar.parent / "l.toml", "[colors]\n")

    def add_eilmeldung(self):
        config_dir = self.core.eilmeldung_config_dir()
        support.write(config_dir / "config.toml", '[theme]\nbase16_theme = "old"\n')
        support.write(
            config_dir / "terminal-theme-switch.toml", 'dark = "D"\nlight = "L"\n'
        )

    def add_keypirinha(self):
        support.write(
            self.core.keypirinha_config_file(),
            "[gui]\ntheme = Old\n[terminal-theme-switch]\ndark = D\nlight = L\n",
        )

    def add_yazi(self):
        support.write(
            self.core.yazi_config_dir() / "theme.toml",
            '[flavor]\ndark = "d"\nlight = "l"\n',
        )

    def cli(self, *args):
        argv = ["terminal-theme-switch", *args]
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            with mock.patch.object(sys, "argv", argv):
                try:
                    self.core.main()
                except SystemExit as exc:
                    return f"SystemExit({exc})"
        return buffer.getvalue()

    def state_text(self):
        return self.core.STATE_FILE.read_text(encoding="utf-8").replace("\r\n", "\n")


class TestGet(CliTestCase):
    def test_defaults_to_system_and_the_os_probe(self):
        self.assertEqual(self.cli("get"), "system dark\n")

    def test_no_argument_means_get(self):
        self.assertEqual(self.cli(), "system dark\n")

    def test_reports_the_saved_mode(self):
        support.write(self.core.STATE_FILE, "light\n")
        self.assertEqual(self.cli("get"), "light light\n")


class TestModeCommands(CliTestCase):
    def setUp(self):
        super().setUp()
        self.add_alacritty_sidecar()

    def test_dark(self):
        self.assertEqual(self.cli("dark"), "dark dark\n")
        self.assertEqual(self.state_text(), "dark\ndark\n")

    def test_light(self):
        support.frozen_appearance(self.core, "dark")
        self.assertEqual(self.cli("light"), "light light\n")
        self.assertEqual(self.state_text(), "light\nlight\n")

    def test_system(self):
        support.frozen_appearance(self.core, "light")
        self.assertEqual(self.cli("system"), "system light\n")
        self.assertEqual(self.state_text(), "system\nlight\n")

    def test_refresh_keeps_the_saved_mode(self):
        support.write(self.core.STATE_FILE, "light\n")
        self.assertEqual(self.cli("refresh"), "light light\n")

    def test_cycle_walks_system_dark_light(self):
        self.assertEqual(self.cli("cycle"), "dark dark\n")
        self.assertEqual(self.cli("cycle"), "light light\n")
        self.assertEqual(self.cli("cycle"), "system dark\n")
        self.assertEqual(self.cli("cycle"), "dark dark\n")

    def test_unknown_command_prints_the_usage_line(self):
        self.assertEqual(
            self.cli("bogus"),
            "SystemExit(usage: terminal-theme-switch "
            "[get|refresh|cycle|system|dark|light|path|yazi|alacritty|"
            "eilmeldung|keypirinha])",
        )


class TestAdapterCommands(CliTestCase):
    def test_path_prints_the_repository(self):
        self.assertEqual(self.cli("path"), str(support.REPO) + "\n")

    def test_alacritty_prints_the_overlay(self):
        self.add_alacritty_sidecar()
        self.assertEqual(
            self.cli("alacritty"),
            str(self.core.STATE_DIR / "alacritty.toml") + "\n",
        )

    def test_eilmeldung_prints_the_overlay(self):
        self.add_eilmeldung()
        self.assertEqual(
            self.cli("eilmeldung"), str(self.core.STATE_DIR / "eilmeldung") + "\n"
        )

    def test_keypirinha_prints_the_ini_path(self):
        self.add_keypirinha()
        self.assertEqual(
            self.cli("keypirinha"), str(self.core.keypirinha_config_file()) + "\n"
        )

    def test_keypirinha_prints_nothing_when_absent(self):
        self.assertEqual(self.cli("keypirinha"), "")

    def test_yazi_prints_the_overlay(self):
        self.add_yazi()
        self.assertEqual(
            self.cli("yazi"), str(self.core.STATE_DIR / "yazi" / "dark") + "\n"
        )


if __name__ == "__main__":
    unittest.main()
