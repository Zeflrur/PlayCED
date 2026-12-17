# SPDX-License-Identifier: AGPL-3.0-or-later
import os
import re
import unittest
import warnings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read()


def issues():
    parts = re.split(r"^### (KI-\d+)", read("KNOWN_ISSUES.md"), flags=re.M)
    return list(zip(parts[1::2], parts[2::2]))


class DocsTest(unittest.TestCase):
    def test_issue_numbers_are_unique_and_fixed_ones_are_gone(self):
        listed = [n for n, _ in issues()]
        self.assertTrue(listed)
        self.assertEqual(len(listed), len(set(listed)), listed)
        fixed = re.findall(r"Fixes (KI-\d+)", read("CHANGELOG.md"))
        self.assertEqual(sorted(set(listed) & set(fixed)), [])

    def test_every_issue_has_steps_and_a_picture_or_a_reason(self):
        for number, body in issues():
            with self.subTest(issue=number):
                self.assertIn("**Steps:**", body)
                self.assertTrue("![" in body or "**No picture:**" in body)

    def test_remind_when_a_release_is_overdue(self):
        # A reminder, never a failure.
        log = read("CHANGELOG.md")
        waiting = len(re.findall(r"^- ", log.split("## Unreleased", 1)[1].split("\n## ", 1)[0], re.M))
        newest = re.search(r"^## (\d+(?:\.\d+)+)", log, re.M).group(1)
        if waiting >= 10 or max(int(n) for n in newest.split(".")) >= 100:
            warnings.warn("Time to release: %d unreleased entries, newest is %s" % (waiting, newest))

    def test_pictures_exist(self):
        for name in ("README.md", "FEATURES.md", "KNOWN_ISSUES.md"):
            for path in re.findall(r"(docs/images/[\w.-]+)", read(name)):
                with self.subTest(doc=name, picture=path):
                    self.assertTrue(os.path.isfile(os.path.join(ROOT, path)))
