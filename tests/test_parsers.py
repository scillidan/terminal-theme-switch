"""Golden snapshots of the four hand-rolled parsers.

Expected strings are the *actual* output of the current implementation,
captured before any rewrite. They record today's bugs on purpose.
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

    def test_unquoted(self):
        self.assertEqual(
            self.read("dark = dark.toml\nlight = light.toml\n"),
            ("dark.toml", "light.toml"),
        )

    def test_single_quotes_are_kept(self):
        self.assertEqual(
            self.read("dark = 'single.toml'\nlight = 'light.toml'\n"),
            ("'single.toml'", "'light.toml'"),
        )

    def test_trailing_comment_drops_the_line(self):
        self.assertEqual(
            self.read('dark = "dark.toml" # note\nlight = "light.toml"\n'),
            (None, "light.toml"),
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

    def test_section_headers_are_just_lines(self):
        self.assertEqual(self.read('[flavor]\ndark = "d"\n'), ("d", None))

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

    def test_only_first_duplicate_is_replaced(self):
        self.assertEqual(
            self.core._theme_toml(
                '[theme]\nbase16_theme = "a"\nbase16_theme = "b"\n', "vanta"
            ),
            '[theme]\nbase16_theme = "vanta"\nbase16_theme = "b"\n',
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

    def test_single_quotes_are_kept(self):
        self.assertEqual(
            self.core._keypirinha_theme_pair("[terminal-theme-switch]\ndark = 'D'\n"),
            ("'D'", None),
        )

    def test_trailing_comment_drops_the_line(self):
        self.assertEqual(
            self.core._keypirinha_theme_pair(
                '[terminal-theme-switch]\ndark = "D" # n\n'
            ),
            (None, None),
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

    def test_only_first_duplicate_is_replaced(self):
        self.assertEqual(
            self.core._keypirinha_set_theme("[gui]\ntheme = a\ntheme = b\n", "Vanta"),
            "[gui]\ntheme = Vanta\ntheme = b\n",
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

    def test_unquoted_values_are_ignored(self):
        self.assertEqual(
            self.core._flavor_names("[flavor]\ndark = d\nlight = l\n"), (None, None)
        )

    def test_single_quotes_are_ignored(self):
        self.assertEqual(
            self.core._flavor_names("[flavor]\ndark = 'd'\n"), (None, None)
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
            self.core._flavor_names('[mgr]\nx = 1\n[flavor]\ndark = "d"\n'), (None, "d")
        )


class TestFlavorTheme(ParserTestCase):
    def test_replaces_existing_block(self):
        self.assertEqual(
            self.core._flavor_theme('[flavor]\ndark = "old"\nlight = "old"\n', "vanta"),
            '[flavor]\ndark = "vanta"\nlight = "vanta"\n',
        )

    def test_keeps_the_rest_of_the_file(self):
        self.assertEqual(
            self.core._flavor_theme(
                '[flavor]\ndark = "old"\nother = "x"\n\n[mgr]\nk = 1\n', "vanta"
            ),
            '[flavor]\ndark = "vanta"\nlight = "vanta"\n\n[mgr]\nk = 1\n',
        )

    def test_appends_when_missing(self):
        self.assertEqual(
            self.core._flavor_theme("[mgr]\nk = 1\n", "vanta"),
            '[mgr]\nk = 1\n\n[flavor]\ndark = "vanta"\nlight = "vanta"\n',
        )

    def test_crlf_becomes_lf(self):
        self.assertEqual(
            self.core._flavor_theme(
                '[flavor]\r\ndark = "old"\r\n\r\n[mgr]\r\nk = 1\r\n', "vanta"
            ),
            '[flavor]\ndark = "vanta"\nlight = "vanta"\n\n[mgr]\nk = 1\n',
        )

    def test_comments_inside_the_block_are_dropped(self):
        self.assertEqual(
            self.core._flavor_theme(
                '[flavor]\n# note\ndark = "old"\n\n[mgr]\nk = 1\n', "vanta"
            ),
            '[flavor]\ndark = "vanta"\nlight = "vanta"\n\n[mgr]\nk = 1\n',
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


class TestDocumentedDefects(ParserTestCase):
    """The bugs the plan names, asserted against current behaviour."""

    def test_inline_comment_loses_the_whole_key(self):
        path = support.write(
            self.root / "sidecar.toml",
            'dark = "dark.toml" # note\nlight = "light.toml"\n',
        )
        self.assertEqual(self.core._read_theme_pair(path)[0], None)

    def test_single_quotes_become_part_of_the_name(self):
        path = support.write(self.root / "sidecar.toml", "dark = 'single.toml'\n")
        self.assertEqual(self.core._read_theme_pair(path)[0], "'single.toml'")

    def test_subtable_case_is_valid_toml_but_leaves_a_stale_key(self):
        out = self.core._theme_toml(
            '[theme]\nx = 1\n[theme.colors]\nbase16_theme = "old"\n', "vanta"
        )
        data = tomllib.loads(out)
        self.assertEqual(data["theme"]["base16_theme"], "vanta")
        self.assertEqual(data["theme"]["colors"]["base16_theme"], "old")

    def test_duplicate_key_input_is_still_invalid_toml(self):
        out = self.core._theme_toml(
            '[theme]\nbase16_theme = "a"\nbase16_theme = "b"\n', "vanta"
        )
        with self.assertRaises(tomllib.TOMLDecodeError):
            tomllib.loads(out)

    def test_flavor_rewrite_drops_extra_keys_and_crlf(self):
        out = self.core._flavor_theme(
            '[flavor]\r\ndark = "d"\r\nother = "x"\r\n\r\n[mgr]\r\nk = 1\r\n', "vanta"
        )
        self.assertNotIn("other", out)
        self.assertNotIn("\r", out)
        self.assertEqual(
            tomllib.loads(out)["flavor"], {"dark": "vanta", "light": "vanta"}
        )


if __name__ == "__main__":
    unittest.main()
