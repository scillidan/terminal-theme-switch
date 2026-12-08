"""Parser behaviour after moving to tomllib / configparser.

Every expected value here is the current (post-rewrite) output; the cases that
used to be broken are named explicitly in TestParserRegressions.
"""

import tomllib
import unittest

import support


class ParserTestCase(unittest.TestCase):
    def setUp(self):
        self._sandbox = support.sandbox()
        self.root = self._sandbox.__enter__()
        self.addCleanup(self._sandbox.__exit__, None, None, None)
        self.core = support.load_core()


class TestReadThemePair(ParserTestCase):
    def read(self, text):
        path = support.write(self.root / "sidecar.toml", text)
        return self.core._read_theme_pair(path)

    def test_plain(self):
        self.assertEqual(
            self.read('dark = "dark.toml"\nlight = "light.toml"\n'),
            ("dark.toml", "light.toml"),
        )

    def test_single_quotes_are_stripped(self):
        self.assertEqual(
            self.read("dark = 'single.toml'\nlight = 'light.toml'\n"),
            ("single.toml", "light.toml"),
        )

    def test_inline_comment_is_ignored(self):
        self.assertEqual(
            self.read('dark = "dark.toml" # note\nlight = "light.toml"\n'),
            ("dark.toml", "light.toml"),
        )

    def test_other_keys_are_ignored(self):
        self.assertEqual(
            self.read('theme = "x"\ndark = "d"\nlight = "l"\n'), ("d", "l")
        )

    def test_indented_and_padded(self):
        self.assertEqual(self.read('   dark   =   "d"   \n'), ("d", None))

    def test_value_with_space(self):
        self.assertEqual(self.read('dark = "my theme"\n'), ("my theme", None))

    def test_empty_file(self):
        self.assertEqual(self.read(""), (None, None))

    def test_only_top_level_keys_count(self):
        self.assertEqual(self.read('[flavor]\ndark = "d"\n'), (None, None))

    def test_unquoted_is_not_valid_toml(self):
        self.assertEqual(self.read("dark = dark.toml\n"), (None, None))

    def test_missing_file(self):
        self.assertEqual(
            self.core._read_theme_pair(self.root / "absent.toml"), (None, None)
        )


class TestThemeToml(ParserTestCase):
    def test_appends_section_when_missing(self):
        self.assertEqual(
            self.core._theme_toml("a = 1\n", "vanta"),
            'a = 1\n\n[theme]\nbase16_theme = "vanta"\n',
        )

    def test_replaces_in_place(self):
        self.assertEqual(
            self.core._theme_toml(
                '[theme]\nbase16_theme = "old"\n[other]\nk = 1\n', "vanta"
            ),
            '[theme]\nbase16_theme = "vanta"\n[other]\nk = 1\n',
        )

    def test_preserves_indentation(self):
        self.assertEqual(
            self.core._theme_toml('[theme]\n  base16_theme = "old"\n', "vanta"),
            '[theme]\n  base16_theme = "vanta"\n',
        )

    def test_subtable_does_not_stop_the_block(self):
        self.assertEqual(
            self.core._theme_toml(
                '[theme]\nx = 1\n[theme.colors]\nbase16_theme = "old"\n', "vanta"
            ),
            '[theme]\nbase16_theme = "vanta"\nx = 1\n'
            '[theme.colors]\nbase16_theme = "old"\n',
        )

    def test_preserves_crlf(self):
        self.assertEqual(
            self.core._theme_toml(
                '[theme]\r\nbase16_theme = "old"\r\na = 1\r\n', "vanta"
            ),
            '[theme]\r\nbase16_theme = "vanta"\r\na = 1\r\n',
        )

    def test_inserts_into_empty_section(self):
        self.assertEqual(
            self.core._theme_toml("[theme]\n[other]\nk = 1\n", "vanta"),
            '[theme]\nbase16_theme = "vanta"\n[other]\nk = 1\n',
        )

    def test_duplicate_key_is_refused(self):
        with self.assertRaises(ValueError):
            self.core._theme_toml(
                '[theme]\nbase16_theme = "a"\nbase16_theme = "b"\n', "vanta"
            )

    def test_adds_trailing_newline(self):
        self.assertEqual(
            self.core._theme_toml('[theme]\nbase16_theme = "old"', "vanta"),
            '[theme]\nbase16_theme = "vanta"\n',
        )

    def test_commented_key_is_not_a_match(self):
        self.assertEqual(
            self.core._theme_toml('[theme]\n# base16_theme = "commented"\n', "vanta"),
            '[theme]\nbase16_theme = "vanta"\n# base16_theme = "commented"\n',
        )

    def test_section_need_not_be_first(self):
        self.assertEqual(
            self.core._theme_toml("[other]\nk = 1\n[theme]\n", "vanta"),
            '[other]\nk = 1\n[theme]\nbase16_theme = "vanta"\n',
        )


class TestKeypirinhaPair(ParserTestCase):
    def test_plain(self):
        self.assertEqual(
            self.core._keypirinha_theme_pair(
                "[terminal-theme-switch]\ndark = D\ndlight = x\nlight = L\n"
            ),
            ("D", "L"),
        )

    def test_quoted(self):
        self.assertEqual(
            self.core._keypirinha_theme_pair(
                '[terminal-theme-switch]\ndark = "D"\nlight = "L"\n'
            ),
            ("D", "L"),
        )

    def test_single_quotes_are_stripped(self):
        self.assertEqual(
            self.core._keypirinha_theme_pair("[terminal-theme-switch]\ndark = 'D'\n"),
            ("D", None),
        )

    def test_inline_comment_is_ignored(self):
        self.assertEqual(
            self.core._keypirinha_theme_pair(
                '[terminal-theme-switch]\ndark = "D" # n\n'
            ),
            ("D", None),
        )

    def test_section_absent(self):
        self.assertEqual(
            self.core._keypirinha_theme_pair("[gui]\ntheme = D\n"), (None, None)
        )


class TestKeypirinhaSetTheme(ParserTestCase):
    def test_appends_section(self):
        self.assertEqual(
            self.core._keypirinha_set_theme("[core]\nx = 1\n", "Vanta"),
            "[core]\nx = 1\n\n[gui]\ntheme = Vanta\n",
        )

    def test_replaces_and_keeps_neighbours(self):
        self.assertEqual(
            self.core._keypirinha_set_theme(
                "[gui]\ntheme = Old\nother = keep\n", "Vanta"
            ),
            "[gui]\ntheme = Vanta\nother = keep\n",
        )

    def test_preserves_crlf(self):
        self.assertEqual(
            self.core._keypirinha_set_theme(
                "[gui]\r\ntheme = Old\r\nother = keep\r\n", "Vanta"
            ),
            "[gui]\r\ntheme = Vanta\r\nother = keep\r\n",
        )

    def test_section_name_is_case_insensitive(self):
        self.assertEqual(
            self.core._keypirinha_set_theme("[GUI]\ntheme = Old\n", "Vanta"),
            "[GUI]\ntheme = Vanta\n",
        )

    def test_inserts_when_key_missing(self):
        self.assertEqual(
            self.core._keypirinha_set_theme(
                "[gui]\nother = keep\n[after]\nk = 1\n", "Vanta"
            ),
            "[gui]\ntheme = Vanta\nother = keep\n[after]\nk = 1\n",
        )

    def test_commented_key_is_not_a_match(self):
        self.assertEqual(
            self.core._keypirinha_set_theme("[gui]\n# theme = Old\n", "Vanta"),
            "[gui]\ntheme = Vanta\n# theme = Old\n",
        )

    def test_duplicate_key_is_collapsed(self):
        self.assertEqual(
            self.core._keypirinha_set_theme("[gui]\ntheme = a\ntheme = b\n", "Vanta"),
            "[gui]\ntheme = Vanta\n",
        )

    def test_adds_trailing_newline(self):
        self.assertEqual(
            self.core._keypirinha_set_theme("[gui]\ntheme = Old", "Vanta"),
            "[gui]\ntheme = Vanta\n",
        )


class TestFlavorNames(ParserTestCase):
    def test_plain(self):
        self.assertEqual(
            self.core._flavor_names('[flavor]\ndark = "d"\nlight = "l"\n'), ("l", "d")
        )

    def test_single_quotes_are_read(self):
        self.assertEqual(self.core._flavor_names("[flavor]\ndark = 'd'\n"), (None, "d"))

    def test_unquoted_values_are_ignored(self):
        self.assertEqual(
            self.core._flavor_names("[flavor]\ndark = d\nlight = l\n"), (None, None)
        )

    def test_extra_keys_do_not_matter(self):
        self.assertEqual(
            self.core._flavor_names('[flavor]\ndark = "d"\nlight = "l"\nother = "x"\n'),
            ("l", "d"),
        )

    def test_crlf(self):
        self.assertEqual(
            self.core._flavor_names('[flavor]\r\ndark = "d"\r\nlight = "l"\r\n'),
            ("l", "d"),
        )

    def test_section_absent(self):
        self.assertEqual(self.core._flavor_names('[other]\ndark = "d"\n'), (None, None))

    def test_subtable_is_not_the_section(self):
        self.assertEqual(
            self.core._flavor_names('[flavor.x]\ndark = "d"\n'), (None, None)
        )

    def test_partial_values(self):
        self.assertEqual(
            self.core._flavor_names('[mgr]\nx = 1\n[flavor]\ndark = "d"\n'),
            (None, "d"),
        )


class TestFlavorTheme(ParserTestCase):
    def test_replaces_existing_block(self):
        self.assertEqual(
            self.core._flavor_theme('[flavor]\ndark = "old"\nlight = "old"\n', "vanta"),
            '[flavor]\ndark = "vanta"\nlight = "vanta"\n',
        )

    def test_keeps_extra_keys(self):
        self.assertEqual(
            self.core._flavor_theme(
                '[flavor]\ndark = "old"\nother = "x"\n\n[mgr]\nk = 1\n', "vanta"
            ),
            '[flavor]\ndark = "vanta"\nlight = "vanta"\nother = "x"\n\n[mgr]\nk = 1\n',
        )

    def test_appends_when_missing(self):
        self.assertEqual(
            self.core._flavor_theme("[mgr]\nk = 1\n", "vanta"),
            '[mgr]\nk = 1\n\n[flavor]\ndark = "vanta"\nlight = "vanta"\n',
        )

    def test_preserves_crlf(self):
        self.assertEqual(
            self.core._flavor_theme(
                '[flavor]\r\ndark = "old"\r\n\r\n[mgr]\r\nk = 1\r\n', "vanta"
            ),
            '[flavor]\r\ndark = "vanta"\r\nlight = "vanta"\r\n\r\n[mgr]\r\nk = 1\r\n',
        )

    def test_keeps_comments(self):
        self.assertEqual(
            self.core._flavor_theme(
                '[flavor]\n# note\ndark = "old"\n\n[mgr]\nk = 1\n', "vanta"
            ),
            '[flavor]\n# note\ndark = "vanta"\nlight = "vanta"\n\n[mgr]\nk = 1\n',
        )

    def test_adds_trailing_newline(self):
        self.assertEqual(
            self.core._flavor_theme('[flavor]\ndark = "old"', "vanta"),
            '[flavor]\ndark = "vanta"\nlight = "vanta"\n',
        )

    def test_block_at_end_of_file(self):
        self.assertEqual(
            self.core._flavor_theme(
                '[mgr]\nk = 1\n\n[flavor]\ndark = "old"\n', "vanta"
            ),
            '[mgr]\nk = 1\n\n[flavor]\ndark = "vanta"\nlight = "vanta"\n',
        )

    def test_refuses_to_write_invalid_toml(self):
        with self.assertRaises(SystemExit):
            self.core._flavor_theme("[flavor\n", "vanta")


class TestParserRegressions(ParserTestCase):
    """The four defects named in the brief, now fixed."""

    def test_inline_comment_no_longer_loses_the_key(self):
        path = support.write(
            self.root / "sidecar.toml",
            'dark = "dark.toml" # note\nlight = "light.toml"\n',
        )
        self.assertEqual(self.core._read_theme_pair(path)[0], "dark.toml")

    def test_single_quotes_are_no_longer_part_of_the_name(self):
        path = support.write(self.root / "sidecar.toml", "dark = 'single.toml'\n")
        self.assertEqual(self.core._read_theme_pair(path)[0], "single.toml")

    def test_subtable_case_is_valid_toml_and_the_subtable_key_is_untouched(self):
        out = self.core._theme_toml(
            '[theme]\nx = 1\n[theme.colors]\nbase16_theme = "old"\n', "vanta"
        )
        data = tomllib.loads(out)
        self.assertEqual(data["theme"]["base16_theme"], "vanta")
        self.assertEqual(data["theme"]["colors"]["base16_theme"], "old")

    def test_no_duplicate_key_can_be_written(self):
        source = '[theme]\nbase16_theme = "a"\n[other]\n'
        out = self.core._theme_toml(source, "vanta")
        self.assertEqual(out.count("base16_theme"), 1)
        tomllib.loads(out)

    def test_flavor_extra_keys_and_crlf_survive(self):
        out = self.core._flavor_theme(
            '[flavor]\r\ndark = "d"\r\nother = "x"\r\n\r\n[mgr]\r\nk = 1\r\n', "vanta"
        )
        self.assertIn("other", out)
        self.assertIn("\r\n", out)
        self.assertEqual(
            tomllib.loads(out)["flavor"],
            {"dark": "vanta", "light": "vanta", "other": "x"},
        )


if __name__ == "__main__":
    unittest.main()
