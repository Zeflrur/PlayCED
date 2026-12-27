# SPDX-License-Identifier: AGPL-3.0-or-later
import os
import re
import shutil
import tempfile
import unittest
import warnings
from pathlib import Path

from tools import check_docs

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

    def test_every_source_is_named_in_one_place(self):
        """A link or data file in the code that points to someone else's work is also in SOURCES.md."""
        sources, ours = read("SOURCES.md"), ("https://github.com/Zeflrur/PlayCED", "http://www.w3.org/2000/svg", "https://www.w3.org/2000/svg", "https://www.gnu.org/licenses/")
        for folder in ("core", "data", "experiments"):
            for path in sorted(Path(ROOT, folder).rglob("*")):
                if path.suffix not in (".js", ".py", ".json") or path.name == "citations.json":      # tools/check_docs.py compares that one with SOURCES.md, both ways
                    continue
                text = path.read_text(encoding="utf-8")
                for link in re.findall(r"https?://[^\s\"'`)<>\\]+", text) + ["https://arxiv.org/abs/" + n for n in re.findall(r"arXiv:(\d{4}\.\d{4,5})", text)]:
                    if not link.startswith(ours):
                        self.assertIn(link.rstrip(".,"), sources, "%s names a source that SOURCES.md does not" % path.name)
                if folder == "data" and path.name not in ("shipped_plugins.json", "news.json", "projects.json", "games.json", "textbook.json"):      # those are our own
                    self.assertIn(path.name, sources)
        for name in re.findall(r"`((?:core|data|experiments|tools)/[\w./]+|fdip_host\.py)`", sources):
            self.assertTrue(Path(ROOT, name).exists(), name + " is named in SOURCES.md but is not there")

    def test_formatting_status_and_kept_ideas(self):
        self.assertEqual(check_docs.check_content(ROOT), [])

    def broken(self, name, change):
        """The problems found after changing one file in a copy of the docs."""
        with tempfile.TemporaryDirectory() as tmp:
            for path in list(Path(ROOT).glob("*.md")) + [Path(ROOT, check_docs.KEPT)]:
                target = Path(tmp, path.relative_to(ROOT))
                target.parent.mkdir(exist_ok=True)
                shutil.copy(path, target)
            path = Path(tmp, name)
            before = path.read_text(encoding="utf-8")
            after = change(before)
            self.assertNotEqual(before, after)
            path.write_text(after, encoding="utf-8")
            found = check_docs.check_content(tmp)
            check_docs.write_docs(tmp)
            return found, check_docs.check_content(tmp)

    def test_an_idea_cannot_vanish_or_shrink_quietly(self):
        def drop(text):
            return re.sub(r"(?ms)^### 16\.3 .*?(?=^### 16\.4)", "", text)
        def cut(text):
            return re.sub(r"(?m)^- \*\*Parameter Surgery.*\n", "", text)
        for change, word in ((drop, "is gone"), (cut, "shrank")):
            found, after_write = self.broken("IDEAS.md", change)
            self.assertTrue(any("16.3" in p and word in p for p in found), found)
            self.assertTrue(any("16.3" in p and word in p for p in after_write), "--write must not accept a loss")
        self.assertTrue(any("16.3" in p for p in self.broken("ROADMAP.md", cut)[0]))

    def test_pasted_text_and_a_stale_status_are_found(self):
        cases = (("ROADMAP.md", "\u2022 A pasted point", "pasted bullet"), ("IDEAS.md", "Here is an expansion you can use", "chat phrase"),
                 ("README.md", "beat \\eta by 2", "maths code"), ("FEATURES.md", "two spaces  ", "spaces at the end"),
                 ("KNOWN_ISSUES.md", "| a | b |\n|---|---|\n| a |", "different number of cells"), ("FEATURES.md", "## New thing\nIt works.", "no picture"))
        for name, extra, words in cases:
            with self.subTest(words):
                found, _ = self.broken(name, lambda text: text + "\n" + extra + "\n")
                self.assertTrue(any(words in p for p in found), found)
        found, fixed = self.broken("ROADMAP.md", lambda text: text.replace("**What's next**\n", "**What's next**\n\n- One more thing.\n", 1))
        self.assertTrue(any("status block differs" in p for p in found))
        self.assertEqual(fixed, [])

    def test_pictures_exist(self):
        for name in ("README.md", "FEATURES.md", "KNOWN_ISSUES.md"):
            for path in re.findall(r"(docs/images/[\w.-]+)", read(name)):
                with self.subTest(doc=name, picture=path):
                    self.assertTrue(os.path.isfile(os.path.join(ROOT, path)))
