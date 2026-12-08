"""Golden snapshots of refresh(): what it writes and which adapters it runs.

File bytes that today depend on the platform (Path.write_text translates
newlines) are compared after newline normalisation, and the platform quirks
are pinned separately in TestPlatformQuirks.
"""

import os
import unittest

import support


class RefreshTestCase(unittest.TestCase):
    def setUp(self):
        self._sandbox = support.sandbox()
        self.root = self._sandbox.__enter__()
        self.addCleanup(self._sandbox.__exit__, None, None, None)
        self.core = support.load_core()
        self.run = support.install(self, self.core, "dark")

    def text_of(self, path):
        return path.read_text(encoding="utf-8").replace("\r\n", "\n")


class TestRefresh(RefreshTestCase):
    def test_returns_the_appearance(self):
        self.assertEqual(self.core.refresh("dark"), "dark")

    def test_writes_mode_and_appearance(self):
        self.core.refresh("light")
        self.assertEqual(self.text_of(self.core.STATE_FILE), "light\nlight\n")

    def test_system_mode_asks_the_probe(self):
        support.frozen_appearance(self.core, "light")
        self.assertEqual(self.core.refresh("system"), "light")
        self.assertEqual(self.text_of(self.core.STATE_FILE), "system\nlight\n")

    def test_alacritty_is_no_longer_applied(self):
        self.core.refresh("dark")
        self.assertFalse((self.core.STATE_DIR / "alacritty.toml").exists())

    def test_zellij_is_asked_for_sessions_only(self):
        self.core.refresh("dark")
        self.assertEqual(
            [call[0] for call in self.run.calls],
            [["zellij", "list-sessions", "--short"]],
        )

    def test_zellij_is_skipped_when_not_installed(self):
        run = support.install(self, self.core, "dark", which=lambda name: None)
        self.core.refresh("dark")
        self.assertEqual(run.calls, [])


class TestEilmeldung(RefreshTestCase):
    def setUp(self):
        super().setUp()
        self.config_dir = self.core.eilmeldung_config_dir()
        support.write(
            self.config_dir / "config.toml",
            '[theme]\nbase16_theme = "old"\n# keep\n',
        )
        support.write(
            self.config_dir / "terminal-theme-switch.toml",
            'dark = "D"\nlight = "L"\n',
        )

    @property
    def overlay(self):
        return self.core.STATE_DIR / "eilmeldung" / "config.toml"

    def test_refresh_does_not_create_the_overlay(self):
        self.core.refresh("dark")
        self.assertFalse(self.overlay.is_file())

    def test_sync_is_a_no_op_until_the_overlay_exists(self):
        self.assertIsNone(self.core.sync_eilmeldung("light"))

    def test_first_run_generates_the_overlay(self):
        self.assertEqual(
            str(self.core.eilmeldung_config_home("light")),
            str(self.core.STATE_DIR / "eilmeldung"),
        )
        self.assertEqual(
            self.overlay.read_bytes(), b'[theme]\nbase16_theme = "L"\n# keep\n'
        )

    def test_sync_regenerates_existing_overlay(self):
        self.core.eilmeldung_config_home("light")
        self.assertEqual(
            str(self.core.sync_eilmeldung("dark")),
            str(self.core.STATE_DIR / "eilmeldung"),
        )
        self.assertEqual(
            self.overlay.read_bytes(), b'[theme]\nbase16_theme = "D"\n# keep\n'
        )

    def test_themes_directory_is_linked_from_the_real_config(self):
        support.write(self.config_dir / "themes" / "t.toml", "x = 1\n")
        self.run.calls.clear()
        self.core.eilmeldung_config_home("dark")
        link = self.core.STATE_DIR / "eilmeldung" / "themes"
        if os.name == "nt":
            self.assertEqual(len(self.run.calls), 1)
            args = self.run.calls[0][0]
            self.assertEqual(args[-2:], [str(link), str(self.config_dir / "themes")])
            self.assertEqual(args[:4], ["cmd", "/c", "mklink", "/J"])
        else:
            self.assertTrue(link.is_symlink())
            self.assertEqual(link.resolve(), (self.config_dir / "themes").resolve())


class TestKeypirinha(RefreshTestCase):
    def test_absent_ini_is_left_alone(self):
        self.assertIsNone(self.core.sync_keypirinha("dark"))

    def test_only_the_gui_theme_line_changes(self):
        ini = self.core.keypirinha_config_file()
        support.write(
            ini,
            "[gui]\ntheme = Old\nother = keep\n"
            "[terminal-theme-switch]\ndark = D\nlight = L\n",
        )
        self.assertEqual(str(self.core.sync_keypirinha("light")), str(ini))
        self.assertEqual(
            ini.read_bytes(),
            b"[gui]\ntheme = L\nother = keep\n"
            b"[terminal-theme-switch]\ndark = D\nlight = L\n",
        )

    def test_no_theme_names_means_no_write(self):
        ini = self.core.keypirinha_config_file()
        support.write(ini, "[gui]\ntheme = Old\n")
        self.assertIsNone(self.core.sync_keypirinha("dark"))
        self.assertEqual(ini.read_bytes(), b"[gui]\ntheme = Old\n")


class TestYazi(RefreshTestCase):
    def setUp(self):
        super().setUp()
        self.config = self.core.yazi_config_dir()
        support.write(
            self.config / "theme.toml",
            '[flavor]\ndark = "d"\nlight = "l"\n\n[mgr]\nk = 1\n',
        )
        support.write(self.config / "yazi.toml", "a = 1\n")

    def test_overlay_is_per_appearance(self):
        self.assertEqual(
            str(self.core.yazi_config_home("light")),
            str(self.core.STATE_DIR / "yazi" / "light"),
        )

    def test_theme_names_are_rewritten(self):
        overlay = self.core.yazi_config_home("light")
        self.assertEqual(
            self.text_of(overlay / "theme.toml"),
            '[flavor]\ndark = "l"\nlight = "l"\n\n[mgr]\nk = 1\n',
        )

    def test_plain_config_files_are_copied(self):
        overlay = self.core.yazi_config_home("dark")
        self.assertEqual(
            sorted(p.name for p in overlay.iterdir()), ["theme.toml", "yazi.toml"]
        )
        self.assertEqual((overlay / "yazi.toml").read_bytes(), b"a = 1\n")


class TestPlatformQuirks(RefreshTestCase):
    """Pinned today's platform-dependent bytes; a later phase makes them explicit."""

    def test_state_file_uses_platform_newlines(self):
        self.core.refresh("dark")
        raw = self.core.STATE_FILE.read_bytes()
        newline = b"\r\n" if os.name == "nt" else b"\n"
        self.assertEqual(raw, newline.join([b"dark", b"dark"]) + newline)

    def test_yazi_theme_uses_platform_newlines(self):
        support.write(
            self.core.yazi_config_dir() / "theme.toml",
            '[flavor]\ndark = "d"\nlight = "l"\n',
        )
        overlay = self.core.yazi_config_home("dark")
        raw = (overlay / "theme.toml").read_bytes()
        newline = b"\r\n" if os.name == "nt" else b"\n"
        self.assertEqual(
            raw,
            newline.join([b"[flavor]", b'dark = "d"', b'light = "d"']) + newline,
        )


if __name__ == "__main__":
    unittest.main()
