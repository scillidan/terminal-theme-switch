"""Guard the line endings Windows tooling depends on.

.gitattributes pins *.cmd and *.reg to eol=crlf, so the worktree must contain
CRLF on every platform.
"""

import unittest

import support

PATTERNS = ("bin/*.cmd", "scripts/*.cmd", "integrations/*.reg")


class TestRepositoryLineEndings(unittest.TestCase):
    def test_windows_scripts_are_crlf(self):
        checked = 0
        for pattern in PATTERNS:
            for path in sorted(support.REPO.glob(pattern)):
                checked += 1
                with self.subTest(path=path.name):
                    data = path.read_bytes()
                    self.assertIn(b"\r\n", data)
                    self.assertEqual(data.count(b"\n"), data.count(b"\r\n"))
        self.assertGreater(checked, 0)


if __name__ == "__main__":
    unittest.main()
