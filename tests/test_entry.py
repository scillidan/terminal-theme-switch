"""The one internal entry point. No stdout contract, no subcommands beyond this."""

import contextlib
import io
import json
import unittest

import support


class EntryTestCase(unittest.TestCase):
    def setUp(self):
        self._sandbox = support.sandbox()
        self.root = self._sandbox.__enter__()
        self.addCleanup(self._sandbox.__exit__, None, None, None)
        self.core = support.load_core()
        self.state = support.module("terminal_theme_switch.state")
        self.config = support.module("terminal_theme_switch.config")
        self.run = support.install(self)

    def call(self, *args):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer), contextlib.redirect_stderr(buffer):
            self.core.main(list(args))
        return buffer.getvalue()

    def stored(self):
        return json.loads(self.state.STATE_FILE.read_text(encoding="utf-8"))

    def config_data(self):
        return (
            json.loads("{}")
            if not self.config.config_path().is_file()
            else __import__("tomllib").loads(
                self.config.config_path().read_text(encoding="utf-8")
            )
        )


class TestEntry(EntryTestCase):
    def test_no_argument_applies(self):
        self.assertEqual(self.call(), "")
        self.assertEqual(self.stored()["mode"], "system")

    def test_apply_is_silent(self):
        self.assertEqual(self.call("apply"), "")
        self.assertEqual(self.stored()["appearance"], "dark")

    def test_explicit_appearance_override(self):
        self.call("apply", "--appearance", "light", "--source", "wezterm")
        data = self.stored()
        self.assertEqual(data["appearance"], "light")
        self.assertEqual(data["source"], "wezterm")

    def test_unknown_argument_exits_with_usage(self):
        with self.assertRaises(SystemExit) as raised:
            self.call("bogus")
        self.assertIn("usage:", str(raised.exception))

    def test_mode_argument_writes_config_and_applies(self):
        self.assertEqual(self.call("light"), "")
        self.assertEqual(self.config_data()["core"]["mode"], "light")
        self.assertEqual(self.stored()["mode"], "light")
        self.assertEqual(self.stored()["appearance"], "light")

    def test_cycle_walks_system_dark_light_and_writes_config(self):
        self.call("cycle")
        self.assertEqual(self.stored()["mode"], "dark")
        self.call("cycle")
        self.assertEqual(self.stored()["mode"], "light")
        self.call("cycle")
        self.assertEqual(self.stored()["mode"], "system")
        self.assertEqual(self.config_data()["core"]["mode"], "system")

    def test_cycle_keeps_other_config_lines(self):
        path = self.config.config_path()
        support.write(
            path,
            '# keep\n[core]\nmode = "dark"\n\n[theme]\ndark = "vanta"\n',
        )
        self.call("cycle")
        after = path.read_text(encoding="utf-8")
        self.assertIn("# keep", after)
        self.assertIn('dark = "vanta"', after)
        self.assertIn('mode = "light"', after)


if __name__ == "__main__":
    unittest.main()
