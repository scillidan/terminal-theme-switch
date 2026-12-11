"""config.toml loading, defaults and the integration switch."""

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
        self.write_config('[core]\nmode = "dark"\n')
        self.assertEqual(self.config_module.load().mode, "dark")

    def test_unknown_mode_falls_back(self):
        self.write_config('[core]\nmode = "purple"\n')
        self.assertEqual(self.config_module.load().mode, "system")

    def test_invalid_toml_exits_with_the_path(self):
        path = self.write_config("[core\n")
        with self.assertRaises(SystemExit) as raised:
            self.config_module.load()
        self.assertIn(str(path), str(raised.exception))


class TestConfigPath(ConfigTestCase):
    def test_lives_under_xdg_config_home(self):
        self.assertEqual(
            self.config_module.config_path(),
            self.root / "config" / "terminal-theme-switch" / "config.toml",
        )

    def test_env_override_wins(self):
        target = self.root / "custom" / "tts.toml"
        os.environ["TERMINAL_THEME_SWITCH_CONFIG"] = str(target)
        self.addCleanup(os.environ.pop, "TERMINAL_THEME_SWITCH_CONFIG", None)
        self.assertEqual(self.config_module.config_path(), target)

    def test_falls_back_to_dot_config(self):
        saved = os.environ.pop("XDG_CONFIG_HOME")
        self.addCleanup(os.environ.__setitem__, "XDG_CONFIG_HOME", saved)
        self.assertEqual(
            self.config_module.config_path(),
            Path.home() / ".config" / "terminal-theme-switch" / "config.toml",
        )

    def test_appdata_is_never_used(self):
        saved = os.environ.pop("XDG_CONFIG_HOME")
        self.addCleanup(os.environ.__setitem__, "XDG_CONFIG_HOME", saved)
        self.assertNotIn("Roaming", str(self.config_module.config_path()))


class TestIntegrations(ConfigTestCase):
    def test_absent_section_means_enabled(self):
        self.assertTrue(self.config_module.load().integration_enabled("yazi"))

    def test_explicit_false_disables(self):
        self.write_config("[integrations.yazi]\nenabled = false\n")
        self.assertFalse(self.config_module.load().integration_enabled("yazi"))

    def test_explicit_true_enables(self):
        self.write_config("[integrations.yazi]\nenabled = true\n")
        self.assertTrue(self.config_module.load().integration_enabled("yazi"))


class TestThemeNames(ConfigTestCase):
    def test_global_pair(self):
        self.write_config('[theme]\ndark = "vanta"\nlight = "lauds"\n')
        self.assertEqual(
            self.config_module.load().theme_pair("yazi"), ("vanta", "lauds")
        )

    def test_per_app_override(self):
        self.write_config(
            '[theme]\ndark = "vanta"\nlight = "lauds"\n'
            '[theme.yazi]\ndark = "catppuccin"\n'
        )
        cfg = self.config_module.load()
        self.assertEqual(cfg.theme_pair("yazi"), ("catppuccin", None))
        self.assertEqual(cfg.theme_pair("eilmeldung"), ("vanta", "lauds"))

    def test_missingvalues_are_none(self):
        self.write_config('[theme]\ndark = "vanta"\n')
        self.assertEqual(self.config_module.load().theme_pair("yazi"), ("vanta", None))


class TestSetMode(ConfigTestCase):
    def test_creates_the_file_when_missing(self):
        cfg = self.config_module.load()
        cfg.set_mode("dark")
        self.assertIn(
            'version = 1\n\n[core]\nmode = "dark"\n',
            cfg.path.read_text(encoding="utf-8"),
        )
        self.assertEqual(
            tomllib.loads(cfg.path.read_text(encoding="utf-8"))["core"]["mode"], "dark"
        )

    def test_keeps_every_other_line(self):
        path = self.write_config(
            '# keep\nversion = 1\n\n[core]\nmode = "system"\nother = 1\n'
            '\n[theme]\ndark = "vanta"\n'
        )
        before = path.read_text(encoding="utf-8")
        self.config_module.load().set_mode("light")
        after = path.read_text(encoding="utf-8")
        self.assertEqual(
            after,
            before.replace('mode = "system"', 'mode = "light"'),
        )

    def test_preserves_crlf(self):
        path = self.write_config('[core]\r\nmode = "system"\r\n')
        self.config_module.load().set_mode("dark")
        self.assertEqual(path.read_bytes(), b'[core]\r\nmode = "dark"\r\n')

    def test_rejects_unknown_mode(self):
        with self.assertRaises(ValueError):
            self.config_module.load().set_mode("purple")


if __name__ == "__main__":
    unittest.main()
