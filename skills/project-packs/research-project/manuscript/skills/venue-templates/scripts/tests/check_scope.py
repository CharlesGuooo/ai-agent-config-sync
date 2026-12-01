"""venue-templates helpers carry only AI-research venues: no grant presets, no PLOS scaffold.

Offline: reads the scripts' own tables; no PDF tools or network needed.
Run with:  python -B -m unittest discover -s scripts/tests -p "check_*.py"
"""

import contextlib
import io
import os
import sys
import unittest
from unittest import mock

SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SCRIPTS)

import customize_template  # noqa: E402
import query_template  # noqa: E402
import validate_format  # noqa: E402


class Presets(unittest.TestCase):
    def test_no_grant_presets(self):
        self.assertFalse({"nsf-standard", "nih-r01"} & set(validate_format.PRESETS))

    def test_conference_presets_remain(self):
        for name in ("neurips-2026", "icml-2026", "iclr-2026", "cvpr-2026"):
            self.assertIn(name, validate_format.PRESETS)

    def test_docstring_names_no_grant_agency(self):
        self.assertNotRegex(validate_format.__doc__, r"(?i)nsf|nih|pappg")


class BundledTemplates(unittest.TestCase):
    def test_every_listed_template_exists(self):
        for category, templates in query_template.TEMPLATES.items():
            for template in templates.values():
                path = query_template.template_path(category, template["file"])
                self.assertTrue(path.is_file(), path)

    def test_no_plos_scaffold(self):
        self.assertNotIn("plos-one", query_template.TEMPLATES["journals"])
        self.assertIsNone(customize_template.find_template("plos_one.tex"))

    def test_customize_finds_a_bundled_journal_template(self):
        self.assertIsNotNone(customize_template.find_template("neurips_article.tex"))

    def test_customize_names_no_grant_or_poster_folders_when_a_template_is_missing(self):
        buf = io.StringIO()
        argv = ["customize_template.py", "--template", "missing.tex", "--output", os.devnull]
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(buf):
            self.assertEqual(customize_template.main(), 2)
        self.assertIn("journals", buf.getvalue())
        self.assertNotRegex(buf.getvalue(), r"grants|posters")


if __name__ == "__main__":
    unittest.main()
