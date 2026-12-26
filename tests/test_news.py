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

    def test_once_after_an_update_and_again_when_asked(self):
        page = self.page
        page.goto(self.root + "/home")
        self.assertEqual(self.shown(), 0, "the first visit is no update")
        self.assertEqual(page.evaluate("JSON.parse(localStorage.playced_news_v1).app"), fdip_host.VERSION)
        page.reload()
        self.assertEqual(self.shown(), 0)
        page.evaluate("localStorage.setItem('playced_news_v1', JSON.stringify({ app: '0.7.31.0', plugins: null }))")
        page.reload()
        self.assertEqual(self.shown(), 1)
        entries = json.loads(text("data", "news.json"))["entries"]
        want = [e["title"] for e in entries if tuple(map(int, e["version"].split("."))) > (0, 7, 31, 0)]
        self.assertEqual(page.locator("#playcedNews > section h3").all_inner_texts(), want[:6], "what came after the version that was here before")
        self.assertGreater(page.evaluate("document.querySelector('#playcedNews img').naturalWidth"), 100, "with its picture")
        page.keyboard.press("Escape")
        page.wait_for_selector("#playcedNews", state="detached")
        page.reload()
        self.assertEqual(self.shown(), 0, "once is enough")
        page.click("#newsGo")
        self.assertEqual(self.shown(), 1)
        page.click("#playcedNews summary")
        self.assertEqual(page.locator("#playcedNews h3:visible").count(), len(entries))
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
