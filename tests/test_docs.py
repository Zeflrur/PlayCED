# SPDX-License-Identifier: AGPL-3.0-or-later
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read()


class IssueListTest(unittest.TestCase):
    def test_issue_numbers_are_unique_and_fixed_ones_are_gone(self):
        listed = re.findall(r"^- \*\*(KI-\d+)\*\*", read("KNOWN_ISSUES.md"), re.M)
        self.assertEqual(len(listed), len(set(listed)), listed)
        fixed = re.findall(r"Fixes (KI-\d+)", read("CHANGELOG.md"))
        self.assertEqual(sorted(set(listed) & set(fixed)), [])
