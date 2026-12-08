"""apply(): resolve the appearance, record it, then run detected adapters."""

import json
import os
import unittest

import support


class ApplyTestCase(unittest.TestCase):
    def setUp(self):
        self._sandbox = support.sandbox()
        self.root = self._sandbox.__enter__()
        self.addCleanup(self._sandbox.__exit__, None, None, None)
        self.core = support.load_core()
        self.state = support.module("terminal_theme_switch.state")
        self.config = support.module("terminal_theme_switch.config")
        self.yazi = support.module("terminal_theme_switch.adapters.yazi")
        self.eilmeldung = support.module("terminal_theme_switch.adapters.eilmeldung")
        self.keypirinha = support.module("terminal_theme_switch.adapters.keypirinha")
        self.run = support.install(self)

    def text_of(self, path):
        return path.read_text(encoding="utf-8").replace("\r\n", "\n")

    @property
    def state_dir(self):
        return self.state.STATE_DIR


class TestApply(ApplyTestCase):
    def test_returns_the_recorded_state(self):
        data = self.core.apply("dark")
        self.assertEqual(data["appearance"], "dark")
        self.assertEqual(data["mode"], "dark")
        self.assertEqual(data["source"], "manual")

    def test_system_mode_records_the_os_source(self):
        support.frozen_appearance("light")
        data = self.core.apply()
        self.assertEqual(data["appearance"], "light")
        self.assertEqual(data["source"], "os")

    def test_failed_probe_records_cache(self):
        self.state.write_state("system", "light")
        support.frozen_appearance(None)
        data = self.core.apply()
        self.assertEqual(data["appearance"], "light")
        self.assertEqual(data["source"], "cache")

    def test_failed_probe_without_cache_records_default(self):
        support.frozen_appearance(None)
        data = self.core.apply()
        self.assertEqual(data["appearance"], "dark")
        self.assertEqual(data["source"], "default")

    def test_override_records_its_source(self):
        data = self.core.apply(appearance_override="light", source="wezterm")
        self.assertEqual(data["appearance"], "light")
        self.assertEqual(data["source"], "wezterm")

    def test_zellij_is_asked_for_sessions_only(self):
        self.core.apply("dark")
        self.assertEqual(
            [call[0] for call in self.run.calls],
            [["zellij", "list-sessions", "--short"]],
        )

    def test_zellij_rethemes_every_live_session(self):
        run = support.install(self, stdout="demo\nother\n")
        self.core.apply("dark")
        self.assertEqual(
            [call[0] for call in run.calls],
            [
                ["zellij", "list-sessions", "--short"],
                ["zellij", "--session", "demo", "action", "set-dark-theme"],
                ["zellij", "--session", "other", "action", "set-dark-theme"],
            ],
        )

    def test_zellij_is_skipped_when_not_installed(self):
        run = support.install(self, which=lambda name: None)
        self.core.apply("dark")
        self.assertEqual(run.calls, [])

    def test_alacritty_is_not_applied(self):
        self.core.apply("dark")
        self.assertFalse((self.state_dir / "alacritty.toml").exists())

    def test_disabled_adapter_is_not_applied(self):
        ini = self.keypirinha.config_file()
        support.write(
            ini, "[gui]\ntheme = Old\n[terminal-theme-switch]\ndark = D\nlight = L\n"
        )
        support.write(
            self.config.config_path(), "[integrations.keypirinha]\nenabled = false\n"
        )
        self.core.apply("light")
        self.assertEqual(ini.read_bytes().splitlines()[1], b"theme = Old")

    def test_theme_names_come_from_config(self):
        support.write(
            self.yazi.config_dir() / "theme.toml",
            '[flavor]\ndark = "d"\nlight = "l"\n',
        )
        support.write(
            self.config.config_path(),
            '[theme]\ndark = "Vanta"\nlight = "Lauds"\n',
        )
        self.core.apply("light")
        theme = self.state_dir / "yazi" / "light" / "theme.toml"
        self.assertIn(b'light = "Lauds"', theme.read_bytes())

    def test_per_app_override_wins(self):
        support.write(
            self.yazi.config_dir() / "theme.toml",
            '[flavor]\ndark = "d"\nlight = "l"\n',
        )
        support.write(
            self.config.config_path(),
            '[theme]\ndark = "Vanta"\nlight = "Lauds"\n'
            '[theme.yazi]\ndark = "Catppuccin"\nlight = "Catppuccin-Latte"\n',
        )
        self.core.apply("light")
        theme = self.state_dir / "yazi" / "light" / "theme.toml"
        self.assertIn(b'light = "Catppuccin-Latte"', theme.read_bytes())


class TestEilmeldung(ApplyTestCase):
    def setUp(self):
        super().setUp()
        self.config_dir = self.eilmeldung.config_dir()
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
        return self.state_dir / "eilmeldung" / "config.toml"

    def test_apply_creates_the_overlay_when_opted_in(self):
        self.core.apply("dark")
        self.assertEqual(
            self.overlay.read_bytes(), b'[theme]\nbase16_theme = "D"\n# keep\n'
        )

    def test_apply_ignores_eilmeldung_without_a_sidecar(self):
        (self.config_dir / "terminal-theme-switch.toml").unlink()
        self.core.apply("dark")
        self.assertFalse(self.overlay.is_file())

    def test_detect_needs_the_sidecar(self):
        adapters = support.module("terminal_theme_switch.adapters")
        adapter = support.module("terminal_theme_switch.adapters.eilmeldung").ADAPTER
        ctx = adapters.Context(self.state_dir, self.config.load())
        self.assertTrue(adapter.detect(ctx))
        (self.config_dir / "terminal-theme-switch.toml").unlink()
        self.assertFalse(adapter.detect(ctx))

    def test_first_run_generates_the_overlay(self):
        self.assertEqual(
            str(self.eilmeldung.config_home(self.state_dir, "light")),
            str(self.state_dir / "eilmeldung"),
        )
        self.assertEqual(
            self.overlay.read_bytes(), b'[theme]\nbase16_theme = "L"\n# keep\n'
        )

    def test_apply_refreshes_an_existing_overlay(self):
        self.eilmeldung.config_home(self.state_dir, "light")
        self.core.apply("dark")
        self.assertEqual(
            self.overlay.read_bytes(), b'[theme]\nbase16_theme = "D"\n# keep\n'
        )

    def test_crlf_survives_a_round_trip(self):
        support.write(
            self.config_dir / "config.toml",
            '[theme]\r\nbase16_theme = "old"\r\nmode = "x"\r\n',
        )
        overlay = self.eilmeldung.config_home(self.state_dir, "dark")
        self.assertEqual(
            (overlay / "config.toml").read_bytes(),
            b'[theme]\r\nbase16_theme = "D"\r\nmode = "x"\r\n',
        )

    def test_themes_directory_is_linked_from_the_real_config(self):
        support.write(self.config_dir / "themes" / "t.toml", "x = 1\n")
        self.run.calls.clear()
        self.eilmeldung.config_home(self.state_dir, "dark")
        link = self.state_dir / "eilmeldung" / "themes"
        if os.name == "nt":
            self.assertEqual(len(self.run.calls), 1)
            args = self.run.calls[0][0]
            self.assertEqual(args[-2:], [str(link), str(self.config_dir / "themes")])
            self.assertEqual(args[:4], ["cmd", "/c", "mklink", "/J"])
        else:
            self.assertTrue(link.is_symlink())
            self.assertEqual(link.resolve(), (self.config_dir / "themes").resolve())


class TestKeypirinha(ApplyTestCase):
    def test_absent_ini_is_left_alone(self):
        self.assertIsNone(self.keypirinha.sync("dark"))

    def test_only_the_gui_theme_line_changes(self):
        ini = self.keypirinha.config_file()
        support.write(
            ini,
            "[gui]\ntheme = Old\nother = keep\n"
            "[terminal-theme-switch]\ndark = D\nlight = L\n",
        )
        self.assertEqual(str(self.keypirinha.sync("light")), str(ini))
        self.assertEqual(
            ini.read_bytes(),
            b"[gui]\ntheme = L\nother = keep\n"
            b"[terminal-theme-switch]\ndark = D\nlight = L\n",
        )

    def test_no_theme_names_means_no_write(self):
        ini = self.keypirinha.config_file()
        support.write(ini, "[gui]\ntheme = Old\n")
        self.assertIsNone(self.keypirinha.sync("dark"))
        self.assertEqual(ini.read_bytes(), b"[gui]\ntheme = Old\n")


class TestYazi(ApplyTestCase):
    def setUp(self):
        super().setUp()
        self.config_dir = self.yazi.config_dir()
        support.write(
            self.config_dir / "theme.toml",
            '[flavor]\ndark = "d"\nlight = "l"\n\n[mgr]\nk = 1\n',
        )
        support.write(self.config_dir / "yazi.toml", "a = 1\n")

    def test_overlay_is_per_appearance(self):
        self.assertEqual(
            str(self.yazi.config_home(self.state_dir, "light")),
            str(self.state_dir / "yazi" / "light"),
        )

    def test_theme_names_are_rewritten(self):
        overlay = self.yazi.config_home(self.state_dir, "light")
        self.assertEqual(
            self.text_of(overlay / "theme.toml"),
            '[flavor]\ndark = "l"\nlight = "l"\n\n[mgr]\nk = 1\n',
        )

    def test_theme_is_written_lf(self):
        overlay = self.yazi.config_home(self.state_dir, "dark")
        self.assertEqual(
            (overlay / "theme.toml").read_bytes(),
            b'[flavor]\ndark = "d"\nlight = "d"\n\n[mgr]\nk = 1\n',
        )

    def test_plain_config_files_are_copied(self):
        overlay = self.yazi.config_home(self.state_dir, "dark")
        self.assertEqual(
            sorted(p.name for p in overlay.iterdir()), ["theme.toml", "yazi.toml"]
        )
        self.assertEqual((overlay / "yazi.toml").read_bytes(), b"a = 1\n")


if __name__ == "__main__":
    unittest.main()
