# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
""""What is this?" (contract 61): the words stand once, in the Textbook. Every page finds its own labels among them, and each leads to its chapter."""
import glob
import json
import os
import re
import unittest

from tests import test_news
from tests._kernel_test_util import ROOT


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


BOOK = json.loads(read("data", "textbook.json"))


class WordsTest(unittest.TestCase):
    def test_a_name_means_one_thing(self):
        names = [re.sub(r"\([^)]*\)", "", n).strip().lower() for w in BOOK["words"] for n in [w["word"]] + w.get("also", [])]
        self.assertEqual(sorted(names), sorted(set(names)))
        for w in BOOK["words"]:
            self.assertLessEqual(set(w), {"word", "says", "also", "see"})
            self.assertLessEqual(len(w["says"]), 150, w["word"] + " is meant to be short; the rest belongs into its chapter")

    def test_no_page_repeats_what_the_book_says(self):
        pages = {p: read(os.path.relpath(p, ROOT)) for f in ("faces/*.html", "core/*.js", "plugins/*.js") for p in glob.glob(os.path.join(ROOT, f))}
        for w in BOOK["words"]:
            for path, text in pages.items():
                self.assertNotIn(w["says"], text, path + " says again what the Textbook says: " + w["word"])


class HelpPageTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))
    setUp, tearDown = test_news.NewsPageTest.setUp, test_news.NewsPageTest.tearDown

    def test_every_tool_finds_its_words(self):
        page = self.page
        for path, word in {"/": "Unit radius", "/fits": "Edge margin", "/space": "Gap", "/box": "Foam", "/calculator": "Tape", "/sheet": "Formula", "/blocks": "Unit", "/bodies": "Wall", "/engine": "Counter wheel", "/projects": "Project", "/reports": "Web", "/art": "Makeup", "/showcase": "Claim audit", "/ideas": "Trend"}.items():
            with self.subTest(path):
                page.goto(self.root + path)
                page.wait_for_selector("#fdipHelpLink")
                page.wait_for_function("() => typeof PLAYCED_HELP === 'object' && document.readyState === 'complete'")
                page.wait_for_timeout(500)
                page.evaluate("document.querySelectorAll('details').forEach(d => { d.open = true; })")
                self.assertIn(word, page.evaluate("PLAYCED_HELP.here().map(w => w.word)"))
        self.assertEqual(self.errors, [])

    def test_from_a_label_to_the_chapter_beside_the_tool(self):
        page = self.page
        page.goto(self.root + "/home#open=fits")
        page.wait_for_function("() => [...document.querySelectorAll('iframe')].some(f => f.contentDocument && f.contentDocument.getElementById('fdipHelpLink') && f.contentDocument.readyState === 'complete')")
        page.wait_for_timeout(600)
        tool = next(f for f in page.frames if f.url.split("#")[0].endswith("/fits"))
        tool.click("label:has-text('Unit radius')", button="right")
        tool.click("[role=menuitem]:has-text('What is \"Unit radius\"?')")
        self.assertIn("Half as wide", tool.inner_text("#playcedHelp"))
        tool.click("#playcedHelp [data-word=Container]")
        self.assertEqual(tool.inner_text("#playcedHelpTitle"), "Container")
        self.assertEqual(tool.locator("#playcedHelp").count(), 1)
        tool.click("#playcedHelp [data-word=Fill]")
        self.assertIn("How many fit on a sheet?", tool.inner_text("#helpMore"))
        tool.click("#helpMore")
        page.wait_for_function("() => [...document.querySelectorAll('[data-pane=textbook] iframe')].some(f => f.contentDocument.querySelector('article h2') && f.contentDocument.querySelector('article h2').textContent.startsWith('How many fit'))")
        self.assertTrue(page.is_visible("[data-pane=calculator]"), "the tool stays beside it")
        self.assertEqual(self.errors, [])

    def test_by_keyboard_and_alone(self):
        page = self.page
        page.goto(self.root + "/engine")
        page.wait_for_function("() => window.FDIP && FDIP.ready")
        page.wait_for_timeout(300)
        page.focus("#fdipHelpLink")
        page.keyboard.press("Enter")
        page.focus("#playcedHelp [data-word=Card]")
        page.keyboard.press("Enter")
        self.assertEqual(page.evaluate("document.activeElement.id"), "helpMore", "the way on is ready to be pressed")
        page.keyboard.press("Enter")
        page.wait_for_url("**/textbook#chapter=engine")
        self.assertEqual(page.inner_text("article h2"), "Let the engine count")
        self.assertFalse(page.locator("#fdipHelpLink").count(), "the Textbook has the words itself")
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
