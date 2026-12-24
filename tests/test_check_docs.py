# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import tempfile
import unittest
from pathlib import Path

from tools.check_docs import check_docs, github_slug


class CheckDocsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "docs").mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_valid_relative_file_and_anchor_links(self):
        self.write("README.md", "# Home\n\n[Guide](docs/guide.md#quick-start)\n[Self](#home)\n")
        self.write("docs/guide.md", "# Quick Start\n")
        self.write("docs/picture.png", "fixture")
        self.write("docs/images.md", "![picture](picture.png)\n")
        self.assertEqual(check_docs(self.root), [])

    def test_missing_relative_file_is_reported(self):
        self.write("README.md", "[missing](docs/nope.md)\n")
        result = check_docs(self.root)
        self.assertEqual(len(result), 1)
        self.assertIn("missing file: docs/nope.md", result[0])

    def test_missing_anchor_is_reported(self):
        self.write("README.md", "# Start\n\n[bad](#not-here)\n")
        result = check_docs(self.root)
        self.assertEqual(len(result), 1)
        self.assertIn("missing anchor #not-here", result[0])

    def test_reference_style_links_and_images_are_checked(self):
        self.write("README.md", "[guide][g]\n![photo][p]\n\n[g]: docs/guide.md\n[p]: missing.png\n")
        self.write("docs/guide.md", "# Guide\n")
        result = check_docs(self.root)
        self.assertEqual(len(result), 1)
        self.assertIn("missing image: missing.png", result[0])

    def test_missing_image_is_reported(self):
        self.write("docs/page.md", "![missing](assets/missing.png)\n")
        result = check_docs(self.root)
        self.assertEqual(len(result), 1)
        self.assertIn("missing image: assets/missing.png", result[0])

    def test_github_slug_punctuation_code_and_duplicate_headings(self):
        self.assertEqual(github_slug("A `code` & punctuation!"), "a-code--punctuation")
        self.assertEqual(github_slug("under_score"), "under_score")
        self.write("README.md", "# Same!\n\n# Same!\n\n[second](#same-1)\n\n# `Code` Heading\n[code](#code-heading)\n")
        self.assertEqual(check_docs(self.root), [])

    def test_code_blocks_do_not_create_false_links_or_headings(self):
        self.write("README.md", "```md\n[broken](nope.md)\n# Fake\n```\n\n[real](#fake)\n")
        result = check_docs(self.root)
        self.assertEqual(len(result), 1)
        self.assertIn("missing anchor #fake", result[0])

    def test_slugs_match_github(self):
        cases = {"run_tests": "run_tests", "_emphasis_ here": "emphasis-here", "Use `<name>` here": "use-name-here",
                 "`__init__` method": "__init__-method", "\U0001F389 Party": "-party", "Heading -": "heading--"}
        for heading, slug in cases.items():
            self.assertEqual(github_slug(heading), slug, heading)

    def test_valid_html_id_root_relative_and_closing_hash_links(self):
        self.write("README.md", '<a id="top"></a>\n# C#\n# Done ##\n[t](#top) [c](#c) [d](#done) [a](/docs/a.md)\n')
        self.write("docs/a.md", "a\n")
        self.assertEqual(check_docs(self.root), [])

    def test_broken_badge_and_wrapped_links_are_reported(self):
        self.write("README.md", "[![badge](i.png)](gone.md)\n\n[long\ntext](lost.md)\n")
        self.write("i.png", "fixture")
        result = check_docs(self.root)
        self.assertEqual(len(result), 2, result)
        self.assertIn("README.md:1: missing file: gone.md", result[0])
        self.assertIn("README.md:4: missing file: lost.md", result[1])


if __name__ == "__main__":
    unittest.main()
