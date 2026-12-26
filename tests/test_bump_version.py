# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import os
import re
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import bump_version  # noqa: E402


def make_tree(root, unreleased="### Fixed\n- a thing\n"):
    for app in bump_version.APPS:
        with open(os.path.join(root, app), "w", encoding="utf-8") as f:
            f.write('VERSION = "0.6.0.3"\n')
    with open(os.path.join(root, "README.md"), "w", encoding="utf-8") as f:
        f.write("**Status: early (v0.6.0.3)**\n**License:** AGPL\n")
    with open(os.path.join(root, "HANDOFF_PASSOFF.md"), "w", encoding="utf-8") as f:
        f.write("- Version 0.6.0.3. Rules.\n")
    with open(os.path.join(root, "CITATION.cff"), "w", encoding="utf-8") as f:
        f.write("cff-version: 1.2.0\nversion: 0.6.0.3\ndate-released: 2026-12-19\n")
    with open(os.path.join(root, "CHANGELOG.md"), "w", encoding="utf-8") as f:
        f.write("# Changelog\n\n## Unreleased\n\n" + unreleased + "\n## 0.6.0.3 - 2026-12-19\n\n- old\n")


class BumpTest(unittest.TestCase):
    def test_each_kind_resets_the_places_to_its_right(self):
        self.assertEqual(bump_version.next_version("0.6.2.3", "fix"), "0.6.2.4")
        self.assertEqual(bump_version.next_version("0.6.2.3", "feature"), "0.6.3.0")
        self.assertEqual(bump_version.next_version("0.6.2.3", "tier"), "0.7.0.0")
        self.assertEqual(bump_version.next_version("0.9.4.2", "suite"), "1.0.0.0")
        self.assertEqual(bump_version.next_version("0.6.0", "fix"), "0.6.0.1")      # older three-part number
        self.assertEqual(bump_version.next_version("0.99.0.0", "tier"), "0.100.0.0")

    def test_unknown_kind_is_refused(self):
        with self.assertRaises(SystemExit):
            bump_version.next_version("0.6.0.3", "patch")

    def test_bump_updates_every_place_and_dates_the_changelog(self):
        with tempfile.TemporaryDirectory() as root:
            make_tree(root)
            old, new = bump_version.bump(root, "fix", "Tools", today="2026-12-20")
            self.assertEqual((old, new), ("0.6.0.3", "0.6.0.4"))
            for app in bump_version.APPS:
                self.assertEqual(bump_version.read(root, app), 'VERSION = "0.6.0.4"\n')
            self.assertIn("(v0.6.0.4)", bump_version.read(root, "README.md"))
            self.assertIn("Version 0.6.0.4.", bump_version.read(root, "HANDOFF_PASSOFF.md"))
            self.assertEqual(bump_version.read(root, "CITATION.cff"), "cff-version: 1.2.0\nversion: 0.6.0.4\ndate-released: 2026-12-20\n")
            log = bump_version.read(root, "CHANGELOG.md")
            self.assertIn("## Unreleased\n\n## 0.6.0.4 - 2026-12-20 - Tools\n", log)
            self.assertLess(log.index("- a thing"), log.index("## 0.6.0.3"))

    def test_the_citation_names_this_version_and_its_date(self):
        cite, version = bump_version.read(ROOT, "CITATION.cff"), bump_version.current_version()
        self.assertIn("\nversion: %s\n" % version, cite)
        date = re.search(r"^## %s - (\S+)" % re.escape(version), bump_version.read(ROOT, "CHANGELOG.md"), re.M).group(1)
        self.assertIn("\ndate-released: %s\n" % date, cite)

    def test_dry_run_changes_nothing(self):
        with tempfile.TemporaryDirectory() as root:
            make_tree(root)
            bump_version.bump(root, "feature", dry_run=True)
            self.assertEqual(bump_version.current_version(root), "0.6.0.3")

    def test_empty_unreleased_is_refused(self):
        with tempfile.TemporaryDirectory() as root:
            make_tree(root, unreleased="")
            with self.assertRaises(SystemExit):
                bump_version.bump(root, "fix")

    def test_the_citation_page_learns_who_worked_on_it(self):
        page = {"version": "0.6.0.3", "released": "2026-12-19", "releases": 7, "by": "Zeflrur", "works": [],
                "helpers": [{"name": "Claude", "maker": "Anthropic", "worked": []}, {"name": "ChatGPT", "called": ["ChatGPT", "GPT"], "maker": "OpenAI", "worked": []}]}
        with tempfile.TemporaryDirectory() as root:
            make_tree(root)
            os.mkdir(os.path.join(root, "data"))
            bump_version.write(root, bump_version.CITATIONS, json.dumps(page))
            now = lambda: json.loads(bump_version.read(root, bump_version.CITATIONS))
            for by, releases in (("Claude Opus 5.6", 8), ("Claude Opus 5.6", 9), ("GPT-6", 10), ("Zeflrur", 11)):
                bump_version.bump(root, "fix", today="2026-12-27", by=by)
                bump_version.write(root, "CHANGELOG.md", bump_version.read(root, "CHANGELOG.md").replace("## Unreleased\n", "## Unreleased\n\n- more\n", 1))
                self.assertEqual((now()["releases"], now()["by"], now()["version"]), (releases, by, bump_version.current_version(root)))
            self.assertEqual(now()["helpers"][0]["worked"], [{"model": "Claude Opus 5.6", "from": "0.6.0.4", "to": "0.6.0.5", "releases": 2}])
            self.assertEqual(now()["helpers"][1]["worked"], [{"model": "GPT-6", "from": "0.6.0.6", "to": "0.6.0.6", "releases": 1}])
            self.assertEqual(bump_version.maker_of(root, "GPT-6"), "OpenAI")
            with self.assertRaises(SystemExit):
                bump_version.bump(root, "fix", by="Nobody 1")

    def test_a_doi_is_written_once_and_can_be_changed(self):
        with tempfile.TemporaryDirectory() as root:
            make_tree(root)
            for doi in ("10.5281/zenodo.123", "10.5281/zenodo.456"):
                bump_version.set_doi(root, doi)
            for name in ("CITATION.cff", "README.md"):
                with open(os.path.join(root, name), encoding="utf-8") as f:
                    text = f.read()
                self.assertNotIn("zenodo.123", text)
                self.assertIn("10.5281/zenodo.456", text)
            self.assertEqual(text.count("Cite it"), 1)
            self.assertEqual(bump_version.current_version(root), "0.6.0.3")
            for wrong in ("https://doi.org/10.5281/zenodo.1", "zenodo.1", "10.5281/a b", ""):
                with self.assertRaises(SystemExit):
                    bump_version.set_doi(root, wrong)


if __name__ == "__main__":
    unittest.main()
