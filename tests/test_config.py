"""themes.toml: flat schema, defaults and the disabled list."""

import os
import tomllib
import unittest
from pathlib import Path

import support


class ConfigTestCase(unittest.TestCase):
    def setUp(self):
        self._sandbox = support.sandbox()
        self.root = self._sandbox.__enter__()
        self.addCleanup(self._sandbox.__exit__, None, None, None)
        self.core = support.load_core()
        self.config_module = support.module("terminal_theme_switch.config")
        self.state_module = support.module("terminal_theme_switch.state")

    def write_config(self, text):
        path = self.config_module.config_path()
        support.write(path, text)
        return path


class TestConfigPath(ConfigTestCase):
    def test_lives_under_xdg_config_home(self):
        self.assertEqual(
            self.config_module.config_path(),
            self.root / "config" / "themes" / "config.toml",
        )

    def test_env_override_wins(self):
        target = self.root / "custom" / "config.toml"
        os.environ["TERMINAL_THEME_SWITCH_CONFIG"] = str(target)
        self.addCleanup(os.environ.pop, "TERMINAL_THEME_SWITCH_CONFIG", None)
        self.assertEqual(self.config_module.config_path(), target)

    def test_falls_back_to_dot_config(self):
        saved = os.environ.pop("XDG_CONFIG_HOME")
        self.addCleanup(os.environ.__setitem__, "XDG_CONFIG_HOME", saved)
        self.assertEqual(
            self.config_module.config_path(),
            Path.home() / ".config" / "themes" / "config.toml",
        )

    def test_appdata_is_never_used(self):
        saved = os.environ.pop("XDG_CONFIG_HOME")
        self.addCleanup(os.environ.__setitem__, "XDG_CONFIG_HOME", saved)
        self.assertNotIn("Roaming", str(self.config_module.config_path()))


class TestDefaults(ConfigTestCase):
    def test_missing_file_gives_empty_config(self):
        cfg = self.config_module.load()
        self.assertEqual(cfg.data, {})
        self.assertEqual(cfg.theme_pair("yazi"), (None, None))

    def test_mode_falls_back_to_the_old_state_file(self):
        support.write(self.state_module.OLD_STATE_FILE, "light\n")
        self.assertEqual(self.config_module.load().mode, "light")

    def test_mode_defaults_to_system(self):
        self.assertEqual(self.config_module.load().mode, "system")

    def test_config_mode_wins_over_the_state_file(self):
        support.write(self.state_module.OLD_STATE_FILE, "light\n")
        self.write_config('mode = "dark"\n')
        self.assertEqual(self.config_module.load().mode, "dark")

    def test_unknown_mode_falls_back(self):
        self.write_config('mode = "purple"\n')
        self.assertEqual(self.config_module.load().mode, "system")

    def test_invalid_toml_exits_with_the_path(self):
        path = self.write_config("[themes\n")
        with self.assertRaises(SystemExit) as raised:
            self.config_module.load()
        self.assertIn(str(path), str(raised.exception))


class TestDisabled(ConfigTestCase):
    def test_absent_list_means_enabled(self):
        self.assertTrue(self.config_module.load().integration_enabled("yazi"))

    def test_listed_integration_is_disabled(self):
        self.write_config('disabled = ["yazi", "alacritty"]\n')
        cfg = self.config_module.load()
        self.assertFalse(cfg.integration_enabled("yazi"))
        self.assertFalse(cfg.integration_enabled("alacritty"))

    def test_unlisted_integration_stays_enabled(self):
        self.write_config('disabled = ["yazi"]\n')
        self.assertTrue(self.config_module.load().integration_enabled("eilmeldung"))


class TestThemeNames(ConfigTestCase):
    def test_global_pair(self):
        self.write_config('[themes]\ndark = "vanta"\nlight = "lauds"\n')
        self.assertEqual(
            self.config_module.load().theme_pair("yazi"), ("vanta", "lauds")
        )

    def test_per_app_override(self):
        self.write_config(
            '[themes]\ndark = "vanta"\nlight = "lauds"\n'
            '[themes.yazi]\ndark = "catppuccin"\n'
        )
        cfg = self.config_module.load()
        self.assertEqual(cfg.theme_pair("yazi"), ("catppuccin", None))
        self.assertEqual(cfg.theme_pair("eilmeldung"), ("vanta", "lauds"))

    def test_missing_values_are_none(self):
        self.write_config('[themes]\ndark = "vanta"\n')
        self.assertEqual(self.config_module.load().theme_pair("yazi"), ("vanta", None))


class TestSetMode(ConfigTestCase):
    def test_creates_the_file_when_missing(self):
        cfg = self.config_module.load()
        cfg.set_mode("dark")
        self.assertEqual(
            cfg.path.read_text(encoding="utf-8"), 'version = 1\n\nmode = "dark"\n'
        )
        self.assertEqual(
            tomllib.loads(cfg.path.read_text(encoding="utf-8"))["mode"], "dark"
        )

    def test_keeps_every_other_line(self):
        path = self.write_config(
            '# keep\nversion = 1\nmode = "system"\n\n[themes]\ndark = "vanta"\n'
        )
        before = path.read_text(encoding="utf-8")
        self.config_module.load().set_mode("light")
        after = path.read_text(encoding="utf-8")
        self.assertEqual(after, before.replace('mode = "system"', 'mode = "light"'))
        self.assertEqual(tomllib.loads(after)["themes"]["dark"], "vanta")

    def test_adds_the_key_before_the_first_table(self):
        path = self.write_config('# note\n\n[themes]\ndark = "vanta"\n')
        self.config_module.load().set_mode("dark")
        self.assertEqual(
            path.read_text(encoding="utf-8"),
            '# note\n\nmode = "dark"\n[themes]\ndark = "vanta"\n',
        )

    def test_preserves_crlf(self):
        path = self.write_config('mode = "system"\r\n\r\n[themes]\r\ndark = "v"\r\n')
        self.config_module.load().set_mode("dark")
        self.assertEqual(
            path.read_bytes(), b'mode = "dark"\r\n\r\n[themes]\r\ndark = "v"\r\n'
        )

    def test_rejects_unknown_mode(self):
        with self.assertRaises(ValueError):
            self.config_module.load().set_mode("purple")


if __name__ == "__main__":
    unittest.main()
