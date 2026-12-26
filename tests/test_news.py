# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""What's new (contract 36): true, short, shown once after an update, and never to somebody who is here for the first time."""
import json
import os
import re
import threading
import unittest

import fdip_host
from tests._kernel_test_util import ROOT


def text(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


class NewsDataTest(unittest.TestCase):
    def test_every_entry_is_true_short_and_in_order(self):
        news, log, features = json.loads(text("data", "news.json")), text("CHANGELOG.md"), text("FEATURES.md")
        released = re.findall(r"^## (\d+\.\d+\.\d+\.\d+) - (\d{4}-\d\d-\d\d)", log, re.M)
        anchors = {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^##+ (.+)$", features, re.M)}
        versions = [tuple(map(int, e["version"].split("."))) for e in news["entries"]]
        self.assertEqual(versions, sorted(set(versions), reverse=True))
        for e in news["entries"]:
            with self.subTest(e["version"]):
                if e["version"] != fdip_host.VERSION:                      # the one that is being made has no number in the changelog yet
                    self.assertIn((e["version"], e["date"]), released)
                self.assertLessEqual(len(e["title"]), 60)
                self.assertTrue(1 <= len(e["text"]) <= 3 and all(len(t) <= 170 for t in e["text"]), e["text"])
                self.assertIn(e["more"], anchors)
                self.assertTrue(os.path.isfile(os.path.join(ROOT, "docs", "images", e["picture"] + ".webp")))


class NewsPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
            cls.pw = sync_playwright().start()
            cls.browser = cls.pw.chromium.launch()
        except Exception as e:
            raise unittest.SkipTest("playwright/chromium unavailable: %s" % e)
        cls.server = fdip_host.LocalServer(("127.0.0.1", 0), fdip_host.ModularHandler)
        cls.root = "http://127.0.0.1:%d" % cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.context = self.browser.new_context(viewport={"width": 1280, "height": 800})
        self.page, self.errors = self.context.new_page(), []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))

    def tearDown(self):
        self.context.close()

    def shown(self):
        self.page.wait_for_timeout(500)
        return self.page.locator("#playcedNews").count()

    def test_a_card_on_the_home_screen_that_becomes_a_small_circle(self):
        """The newest news lies open beside the doors until this person goes on. Then it is the small circle between two of them."""
        page, entries = self.page, json.loads(text("data", "news.json"))["entries"]
        card = page.locator("#newsCard")
        page.goto(self.root + "/home")
        card.wait_for(timeout=5000)
        self.assertEqual(self.shown(), 0, "no window stands in the way")
        self.assertEqual(card.locator("h2").inner_text(), entries[0]["title"])
        self.assertGreater(page.evaluate("document.querySelector('#newsCard img').naturalWidth"), 100, "with its picture")
        round_ones = page.evaluate("""() => { const at = e => { const b = e.getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2, b.width / 2]; }, n = at(document.getElementById('newsGo'));
            return Math.min(...[...document.querySelectorAll('.petal:not(#newsGo)')].map(e => { const p = at(e); return Math.hypot(p[0] - n[0], p[1] - n[1]) - p[2] - n[2]; })); }""")
        self.assertGreater(round_ones, 0, "the small circle lies in the gap and covers no door")
        other = self.context.new_page()
        other.goto(self.root + "/")
        other.wait_for_function("() => fetchAndLoadPlugins.done")
        other.wait_for_timeout(400)
        self.assertEqual(other.locator("#playcedNews").count(), 0, "the first visit is no update on the main screen either")
        other.close()
        card.locator("button:text-is('Make it small')").click()
        card.wait_for(state="hidden")
        page.reload()
        page.wait_for_timeout(400)
        self.assertFalse(card.is_visible(), "small stays small")
        page.click("#newsGo")
        self.assertEqual(self.shown(), 1)
        page.click("#playcedNews summary")
        self.assertEqual(page.locator("#playcedNews h3:visible").count(), len(entries))
        self.assertEqual(self.errors, [])

    def test_going_on_to_a_tool_makes_it_small_too_and_an_update_unfolds_it(self):
        page = self.page
        page.goto(self.root + "/home")
        page.locator("#newsCard").wait_for(timeout=5000)
        page.click("[data-room=calculator]")
        page.wait_for_timeout(500)
        page.click("#dock")
        self.assertFalse(page.locator("#newsCard").is_visible())
        page.evaluate("localStorage.setItem('playced_news_v1', JSON.stringify({ app: '0.7.31.0', plugins: null, seen: '0.7.31.0' }))")
        page.reload()
        page.wait_for_timeout(400)
        page.click("#dock")
        page.locator("#newsCard button:text-is('See all that is new')").click()
        want = [e["title"] for e in json.loads(text("data", "news.json"))["entries"] if tuple(map(int, e["version"].split("."))) > (0, 7, 31, 0)]
        self.assertEqual(page.locator("#playcedNews > section h3").all_inner_texts(), want[:6], "what came after the version that was here before")
        self.assertEqual(self.errors, [])

    def test_a_main_screen_alone_says_it_once_after_an_update(self):
        page = self.page
        page.goto(self.root + "/")
        page.wait_for_function("() => fetchAndLoadPlugins.done")
        self.assertEqual(self.shown(), 0, "the first visit is no update")
        page.evaluate("localStorage.setItem('playced_news_v1', JSON.stringify({ app: '0.7.31.0', plugins: null }))")
        page.reload()
        page.wait_for_function("() => fetchAndLoadPlugins.done")
        self.assertEqual(self.shown(), 1)
        page.keyboard.press("Escape")
        page.reload()
        page.wait_for_function("() => fetchAndLoadPlugins.done")
        self.assertEqual(self.shown(), 0, "once is enough")
        self.assertEqual(self.errors, [])

    def test_a_plugin_says_what_is_new_as_text_and_not_during_a_sweep(self):
        page = self.page
        page.goto(self.root + "/")
        page.wait_for_function("() => fetchAndLoadPlugins.done")
        self.assertEqual(self.shown(), 0)
        code = """FDIP.registerSkeleton({ meta: { name: 'kites', version: '%s', title: 'Kites', summary: 'Kites.', requires: [], news: { text: '<b>Two</b> new kites', help: 'https://example.com/help', picture: 'javascript:alert(1)' } }, validate: () => ({ ok: true, missing: [] }), mount() {} });"""
        page.evaluate("code => { startPlugin('kites', code); running = true; sayNews(); }", code % "1.0.0")
        self.assertEqual(self.shown(), 0, "a sweep is not disturbed")
        page.evaluate("() => { running = false; sayNews(); }")
        self.assertEqual(self.shown(), 1)
        self.assertIn("<b>Two</b> new kites", page.inner_text("#playcedNews"), "its words are text")
        self.assertEqual((page.locator("#playcedNews > section img").count(), page.get_attribute("#playcedNews > section a", "href")), (0, "https://example.com/help"))
        page.keyboard.press("Escape")
        page.wait_for_selector("#playcedNews", state="detached")
        page.evaluate("sayNews()")
        self.assertEqual(self.shown(), 0)
        page.evaluate("code => { unloadPlugin('kites'); startPlugin('kites', code); sayNews(); }", code % "1.1.0")
        self.assertEqual(self.shown(), 1, "a new version may speak again")
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
