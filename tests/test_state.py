"""State resolution and the four files consumers read."""

import json
import os
import unittest

import support


class StateTestCase(unittest.TestCase):
    def setUp(self):
        self._sandbox = support.sandbox()
        self.root = self._sandbox.__enter__()
        self.addCleanup(self._sandbox.__exit__, None, None, None)
        self.core = support.load_core()
        self.state = support.module("terminal_theme_switch.state")
        self.appearance = support.module("terminal_theme_switch.appearance")


class TestReadMode(StateTestCase):
    def test_missing_file(self):
        self.assertIsNone(self.state.read_mode(self.root / "absent"))

    def test_valid_mode(self):
        path = support.write(self.root / "mode", "dark\n")
        self.assertEqual(self.state.read_mode(path), "dark")

    def test_unknown_mode_becomes_system(self):
        path = support.write(self.root / "mode", "bogus\n")
        self.assertEqual(self.state.read_mode(path), "system")

    def test_empty_file(self):
        path = support.write(self.root / "mode", "")
        self.assertIsNone(self.state.read_mode(path))

    def test_crlf(self):
        path = support.write(self.root / "mode", "light\r\ndark\r\n")
        self.assertEqual(self.state.read_mode(path), "light")

    def test_surrounding_space(self):
        path = support.write(self.root / "mode", "  light  \n")
        self.assertEqual(self.state.read_mode(path), "light")


class TestSavedMode(StateTestCase):
    def test_default_when_nothing_is_saved(self):
        self.assertEqual(self.state.saved_mode(), "system")

    def test_json_wins(self):
        self.state.write_state("dark", "dark")
        support.write(self.state.OLD_STATE_FILE, "light\n")
        support.write(self.state.LEGACY_STATE_FILE, "light\n")
        self.assertEqual(self.state.saved_mode(), "dark")

    def test_old_state_file_is_used_without_json(self):
        support.write(self.state.OLD_STATE_FILE, "light\n")
        self.assertEqual(self.state.saved_mode(), "light")

    def test_legacy_file_is_used_without_either(self):
        support.write(self.state.LEGACY_STATE_FILE, "light\n")
        self.assertEqual(self.state.saved_mode(), "light")

    def test_invalid_json_falls_through(self):
        support.write(self.state.STATE_FILE, "{not json")
        support.write(self.state.OLD_STATE_FILE, "light\n")
        self.assertEqual(self.state.saved_mode(), "light")


class TestWriteState(StateTestCase):
    def test_json_fields(self):
        data = self.state.write_state("dark", "dark", "manual")
        self.assertEqual(data["version"], 1)
        self.assertEqual(data["mode"], "dark")
        self.assertEqual(data["appearance"], "dark")
        self.assertEqual(data["seq"], 1)
        self.assertEqual(data["source"], "manual")
        self.assertIn("T", data["updated_at"])
        stored = json.loads(self.state.STATE_FILE.read_text(encoding="utf-8"))
        self.assertEqual(stored, data)

    def test_seq_increments(self):
        self.state.write_state("dark", "dark")
        self.assertEqual(self.state.write_state("light", "light")["seq"], 2)

    def test_appearance_file_is_one_line(self):
        self.state.write_state("system", "light")
        self.assertEqual(self.state.APPEARANCE_FILE.read_bytes(), b"light\n")

    def test_env_file_is_sourceable(self):
        self.state.write_state("system", "light")
        self.assertEqual(
            self.state.ENV_FILE.read_bytes(),
            b"MODE=system\nAPPEARANCE=light\nSEQ=1\n",
        )

    def test_cmd_file_uses_crlf(self):
        self.state.write_state("dark", "dark")
        self.assertEqual(
            self.state.CMD_FILE.read_bytes(),
            b'set "MODE=dark"\r\nset "APPEARANCE=dark"\r\nset "SEQ=1"\r\n',
        )

    def test_all_writes_are_atomic(self):
        self.state.write_state("dark", "dark")
        leftovers = [
            name for name in os.listdir(self.state.STATE_DIR) if name.endswith(".tmp")
        ]
        self.assertEqual(leftovers, [])


class TestAppearance(StateTestCase):
    def test_explicit_mode_skips_the_probe(self):
        self.assertEqual(self.appearance.current("light"), "light")

    def test_system_mode_uses_the_probe(self):
        support.frozen_appearance("light")
        self.assertEqual(self.appearance.current("system"), "light")

    def test_failed_probe_falls_back_to_cached_state(self):
        self.state.write_state("system", "light")
        support.frozen_appearance(None)
        self.assertEqual(self.appearance.current("system"), "light")

    def test_failed_probe_without_cache_falls_back_to_dark(self):
        support.frozen_appearance(None)
        self.assertEqual(self.appearance.current("system"), "dark")


if __name__ == "__main__":
    unittest.main()
