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
        versions = re.findall(r"^## (\d+(?:\.\d+)+)", read("CHANGELOG.md"), re.M)
        since = 0
        for number in versions:
            parts = [int(p) for p in number.split(".")] + [0, 0, 0, 0]
            if parts[2] == 0 and parts[3] == 0:     # a TIER or SUITE number: a Release milestone
                break
            since += 1
        if since >= 12 or max(int(p) for p in versions[0].split(".")) >= 100:
            warnings.warn("Time to publish a GitHub Release: %d numbered changes since the last tier release" % since)

    def test_pictures_exist(self):
        for name in ("README.md", "FEATURES.md", "KNOWN_ISSUES.md"):
            for path in re.findall(r"(docs/images/[\w.-]+)", read(name)):
                with self.subTest(doc=name, picture=path):
                    self.assertTrue(os.path.isfile(os.path.join(ROOT, path)))
