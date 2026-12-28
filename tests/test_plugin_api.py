# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""What a plugin can count on (contract 62): one number, one check for the app and the sandbox, a list that cannot shrink unnoticed, and a guide whose
skeleton really runs."""
import glob
import importlib.util
import json
import os
import re
import unittest

import fdip_sandbox
from tests import test_news, test_ui_plugins
from tests._kernel_test_util import ROOT, has_node, run_node_script


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


def generator():
    spec = importlib.util.spec_from_file_location("generate_api_surface", os.path.join(ROOT, "tools", "generate_api_surface.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class PromiseTest(unittest.TestCase):
    @unittest.skipUnless(has_node(), "Node.js not installed")
    def test_why_a_plugin_cannot_start(self):
        run_node_script(read("core", "fdip_api.js") + r'''
          const A = PLAYCED_API, api = { getLeader() {}, limits: {}, kernel: { lengthText() {}, apiVersion: 1 }, layoutPrefs: { showRTheo: false } }, no = (meta, words) => assert.match(A.problem(meta, api), words), yes = meta => assert.strictEqual(A.problem(meta, api), "");
          yes(undefined); yes({}); yes({ api: 1 }); yes({ api: A.VERSION, requires: ["getLeader", "limits", "kernel.lengthText", "layoutPrefs.showRTheo"] });
          no({ api: A.VERSION + 1 }, /written for plugin API 2, and this PlayCED has 1\. A newer PlayCED/); for (const odd of ["1", 1.5, 0, -1, null, NaN]) no({ api: odd }, /has to be the number/);
          no({ requires: ["warpDrive", "getLeader", "kernel.warp", "limits.a.b"] }, /^It needs something this version does not have: warpDrive, kernel\.warp, limits\.a\.b$/); no({ requires: "getLeader" }, /list of names/); no({ requires: [1] }, /list of names/);
          assert(A.OLDEST <= A.VERSION && Object.isFrozen(A)); for (const l of Object.values(A.LEAVING)) assert(l.what && /^\d+\.\d+\.\d+\.\d+$/.test(l.since) && l.use);''')

    @unittest.skipUnless(has_node(), "Node.js not installed")
    def test_the_license_is_asked_for_and_never_in_the_way(self):
        run_node_script(read("core", "fdip_api.js") + r'''
          const A = PLAYCED_API, says = A.licenseSays; for (const fine of [A.LICENSE, " " + A.LICENSE + " ", "AGPL-3.0-only", "GPL-3.0-or-later"]) assert.strictEqual(says({ license: fine }), "");
          for (const none of [undefined, {}, { license: "" }, { license: 3 }]) assert.match(says(none), /Say which license it has: license: "AGPL-3\.0-or-later"/); assert.match(says({ license: "MIT" }), /^Its license is MIT\. .*has to be approved/);
          assert.strictEqual(A.problem({ api: 1, license: "MIT" }, {}), "", "on your own computer it runs all the same");''')
        self.assertIn('license: "AGPL-3.0-or-later"', read("docs", "plugin_skeleton_template.txt"))

    @unittest.skipUnless(has_node(), "Node.js not installed")
    def test_the_list_cannot_shrink_unnoticed(self):
        g, doc = generator(), read("API_SURFACE.md")
        self.assertEqual(g.broken(doc, doc), [])
        less = doc.replace("| FDIP.getLeader | Yes | Yes |\n", "").replace("| FDIP.kernel.lengthText | Yes | Yes |\n", "")
        self.assertEqual(g.broken(doc, less), ["FDIP.getLeader", "FDIP.kernel.lengthText"])
        self.assertEqual(g.broken(less, doc), [], "more is always fine")
        self.assertEqual(g.broken(doc, less.replace("Plugin API Version: 1", "Plugin API Version: 2")), ["FDIP.kernel.lengthText"], "the other number still promises")
        for name in ("getSettings", "openResults", "registerToolbarGroup", "getDisabledPlugins", "apiVersion"):      # the guide tells people to use these
            self.assertIn("| FDIP.%s |" % name, doc)

    def test_no_plugin_checks_by_itself(self):
        for path in glob.glob(os.path.join(ROOT, "plugins", "*.js")):
            code = read(os.path.relpath(path, ROOT))
            self.assertRegex(code, r"\bapi: 1\b", path)
            self.assertNotRegex(code, r"requires\.filter|validate\s*\(", path + ": the app does this, contract 62")

    def test_one_skeleton_and_one_text(self):
        skeleton, text = read("docs", "plugin_skeleton_template.txt"), fdip_sandbox.ASK_AI
        self.assertIn(skeleton, read("docs", "PLUGINS.md"))
        for part in (skeleton.strip(), "{WISH}", "FDIP.registerStudioPart", "FDIP.kernel.lengthText", "## Screen parts", "12. The second line"):
            self.assertIn(part, text)
        self.assertEqual(text.count("FDIP.registerSkeleton({"), 1, "the skeleton comes once")
        self.assertNotRegex(text, r"\{(SKELETON|NAMES|GUIDE)\}")
        self.assertLess(len(text), 40000, "an assistant should be able to take it in one go")
        used = set(re.findall(r"\b(?:api|FDIP)\.([a-z]\w+)\(", read("docs", "PLUGINS.md") + read("docs", "PLUGIN_AUTHORING.md") + skeleton)) - {"wait"}
        listed = {n.split(".")[1] for n in fdip_sandbox.NAMES if n.count(".") == 1}
        self.assertEqual(sorted(used - listed), [], "the guide uses only what is promised")
        lines = read("docs", "PLUGINS.md").split("## Every function in one line", 1)[1].split("\n## ", 1)[0]
        self.assertEqual(sorted(n for n in listed if not re.search(r"`[^`]*\b%s\b[^`]*`" % n, lines)), [], "a function without a word about it")


class AskAnAiTest(unittest.TestCase):
    def test_the_text_and_what_comes_back(self):
        """The answer in this test was written from the copied text alone, for the wish that stands in the field as an example."""
        answer = read("tests", "plugin_from_the_guide.js")
        server, url = test_ui_plugins.serve(fdip_sandbox.SandboxHandler)
        try:
            with test_ui_plugins.sync_playwright() as p:
                browser = p.chromium.launch()
                page, errors = browser.new_context(viewport={"width": 390, "height": 800}).new_page(), []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(url)
                page.click("#askAiBtn")
                page.fill("#aiWish", "Kites, $& and all")
                self.assertIn("What the plugin should do:\nKites, $& and all\n", page.text_content("#aiText"))
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 390)
                page.evaluate("Object.defineProperty(navigator, 'clipboard', { value: { writeText: () => Promise.reject(new Error('no')) } }); document.execCommand = () => false;")
                page.click("#aiCopy")
                self.assertIn("Take the text from below", page.inner_text("#aiSaid"))
                self.assertTrue(page.is_visible("#aiText"))
                page.keyboard.press("Escape")
                page.fill("#codeArea", answer)
                page.click("#testBtn")
                page.wait_for_selector(".badge.good, .badge.bad")
                self.assertIn("PASS: cut_length", page.inner_text("#reportBox"))
                page.fill("#codeArea", answer.replace("api: 1,", ""))
                page.click("#testBtn")
                page.wait_for_selector("#reportBox:has-text('Add api: 1 to meta')")
                self.assertEqual(errors, [])
                browser.close()
        finally:
            server.shutdown()
            server.server_close()


class RefusedTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))
    setUp, tearDown = test_news.NewsPageTest.setUp, test_news.NewsPageTest.tearDown

    def test_the_app_refuses_and_says_why(self):
        page = self.page
        page.goto(self.root + "/")
        page.wait_for_function("() => window.FDIP && FDIP.getPlugins && document.querySelector('.border-maker')")
        self.assertEqual(page.evaluate("FDIP.apiVersion"), 1)
        run = "([name, code]) => { try { startPlugin(name, code); return ''; } catch (e) { return e.message; } }"
        future = "FDIP.registerSkeleton({ meta: { name: 'later', version: '1', api: 2, title: 'Later', summary: 'S.' }, mount(api) { api.addToolbarButton('Too early', () => {}); } });"
        self.assertIn("A newer PlayCED can run it", page.evaluate(run, ["later", future]))
        self.assertIn("does not have: kernel.warp", page.evaluate(run, ["warp", future.replace("api: 2", "requires: ['kernel.warp']")]))
        self.assertEqual(page.locator("text=Too early").count(), 0, "nothing of it started")
        old = "FDIP.registerSkeleton({ meta: { name: 'old', version: '1', title: 'Old', summary: 'S.' }, validate: () => ({ ok: true }), mount(api) { api.addToolbarButton('Old way', () => {}, 'wide'); } });"
        self.assertEqual(page.evaluate(run, ["old", old]), "")
        self.assertEqual(page.locator("button.wide:has-text('Old way')").count(), 1, "what is leaving still works")
        self.assertIn("Plugin old: A class name as the last word", page.evaluate("techNotes.map(n => n.text).join(' ')"))
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
