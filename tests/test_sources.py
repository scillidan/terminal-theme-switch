"""Source precedence: manual beats everything, then WezTerm, then the OS."""

import unittest

import support


class SourceTestCase(unittest.TestCase):
    def setUp(self):
        self._sandbox = support.sandbox()
        self.root = self._sandbox.__enter__()
        self.addCleanup(self._sandbox.__exit__, None, None, None)
        self.core = support.load_core()
        self.appearance = support.module("terminal_theme_switch.appearance")
        self.os_source = support.module("terminal_theme_switch.sources.os")
        self.wezterm = support.module("terminal_theme_switch.sources.wezterm")
        self.manual = support.module("terminal_theme_switch.sources.manual")
        self.state = support.module("terminal_theme_switch.state")


class TestManual(SourceTestCase):
    def test_dark(self):
        self.assertEqual(self.manual.resolve("dark"), ("dark", "manual"))

    def test_light(self):
        self.assertEqual(self.manual.resolve("light"), ("light", "manual"))

    def test_manual_mode_ignores_a_trigger(self):
        support.frozen_appearance("light")
        self.assertEqual(
            self.appearance.resolve("dark", observed="light"), ("dark", "manual")
        )


class TestOsSource(SourceTestCase):
    def test_probe_answer(self):
        support.frozen_appearance("light")
        self.assertEqual(self.os_source.resolve(), ("light", "os"))

    def test_cache_after_a_failed_probe(self):
        self.state.write_state("system", "light")
        support.frozen_appearance(None)
        self.assertEqual(self.os_source.resolve(), ("light", "cache"))

    def test_default_without_cache(self):
        support.frozen_appearance(None)
        self.assertEqual(self.os_source.resolve(), ("dark", "default"))

    def test_probe_reports_none_or_a_known_value(self):
        self.assertIn(self.os_source.probe(), ("dark", "light", None))


class TestWeztermSource(SourceTestCase):
    def test_normalises_case(self):
        self.assertEqual(self.wezterm.resolve("Dark"), ("dark", "wezterm"))
        self.assertEqual(self.wezterm.resolve("light"), ("light", "wezterm"))

    def test_unknown_value_is_refused(self):
        self.assertIsNone(self.wezterm.resolve("purple"))
        self.assertIsNone(self.wezterm.resolve(None))

    def test_system_mode_prefers_the_observation(self):
        support.frozen_appearance("dark")
        self.assertEqual(
            self.appearance.resolve("system", observed="Light"),
            ("light", "wezterm"),
        )

    def test_system_mode_falls_back_when_the_observation_is_junk(self):
        support.frozen_appearance("light")
        self.assertEqual(
            self.appearance.resolve("system", observed="purple"), ("light", "os")
        )


if __name__ == "__main__":
    unittest.main()
