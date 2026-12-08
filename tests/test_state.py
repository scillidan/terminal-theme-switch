"""Golden snapshots of mode/appearance resolution."""

import unittest

import support


class StateTestCase(unittest.TestCase):
    def setUp(self):
        self._sandbox = support.sandbox()
        self.root = self._sandbox.__enter__()
        self.addCleanup(self._sandbox.__exit__, None, None, None)
        self.core = support.load_core()


class TestReadMode(StateTestCase):
    def test_missing_file(self):
        self.assertIsNone(self.core._read_mode(self.root / "absent"))

    def test_valid_mode(self):
        path = support.write(self.root / "mode", "dark\n")
        self.assertEqual(self.core._read_mode(path), "dark")

    def test_unknown_mode_becomes_system(self):
        path = support.write(self.root / "mode", "bogus\n")
        self.assertEqual(self.core._read_mode(path), "system")

    def test_empty_file(self):
        path = support.write(self.root / "mode", "")
        self.assertIsNone(self.core._read_mode(path))

    def test_crlf(self):
        path = support.write(self.root / "mode", "light\r\ndark\r\n")
        self.assertEqual(self.core._read_mode(path), "light")

    def test_surrounding_space(self):
        path = support.write(self.root / "mode", "  light  \n")
        self.assertEqual(self.core._read_mode(path), "light")


class TestSavedMode(StateTestCase):
    def test_default_when_nothing_is_saved(self):
        self.assertEqual(self.core.saved_mode(), "system")

    def test_current_file_wins(self):
        support.write(self.core.STATE_FILE, "dark\n")
        support.write(self.core.LEGACY_STATE_FILE, "light\n")
        self.assertEqual(self.core.saved_mode(), "dark")

    def test_legacy_file_is_used_when_current_is_missing(self):
        support.write(self.core.LEGACY_STATE_FILE, "light\n")
        self.assertEqual(self.core.saved_mode(), "light")

    def test_invalid_current_file_shadows_valid_legacy(self):
        support.write(self.core.STATE_FILE, "bogus\n")
        support.write(self.core.LEGACY_STATE_FILE, "dark\n")
        self.assertEqual(self.core.saved_mode(), "system")


class TestCurrentAppearance(StateTestCase):
    def test_explicit_mode_skips_the_os_probe(self):
        support.write(self.core.STATE_FILE, "light\n")
        support.frozen_appearance(self.core, "dark")
        self.assertEqual(self.core.current_appearance(), "light")

    def test_system_mode_uses_the_os_probe(self):
        support.write(self.core.STATE_FILE, "system\n")
        support.frozen_appearance(self.core, "light")
        self.assertEqual(self.core.current_appearance(), "light")


class TestOsProbe(StateTestCase):
    def test_returns_a_known_appearance_without_raising(self):
        self.assertIn(self.core.system_appearance(), ("dark", "light"))


if __name__ == "__main__":
    unittest.main()
