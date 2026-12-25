# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The calculator: a second face built on the engine alone (F.5). It must give the main screen's answers without its code."""
import json
import os
import shutil
import tempfile
import threading
import unittest

import bundle_fdip
import fdip_host
from tests._kernel_test_util import ROOT, has_node, run_node_script
from tests.test_core_file import load

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None


class CalculatorFileTest(unittest.TestCase):
    def test_it_carries_the_engine_and_nothing_of_the_main_screen(self):
        page = fdip_host.CALCULATOR_HTML
        self.assertEqual((page.count(fdip_host.KERNEL_JS), page.count(fdip_host.DRAW_JS)), (1, 1))
        self.assertEqual((fdip_host.HTML_APP.count(fdip_host.KERNEL_JS), fdip_host.HTML_APP.count(fdip_host.DRAW_JS)), (1, 1))
        self.assertNotIn("__FDIP_", page)
        with open(os.path.join(ROOT, "faces", "calculator.html"), encoding="utf-8") as f:
            own = f.read()
        for name in ("getSessions", "viewportGrid", "toggleRunBtn", "sidebar", "/api/"):
            self.assertNotIn(name, own)
        self.assertNotIn("/api/", page.replace(fdip_host.KERNEL_JS, ""))

    def test_a_standalone_build_carries_it_too(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(os.path.join(ROOT, "fdip_host.py"), tmp)
            for d in ("plugins", "core", "faces"):
                shutil.copytree(os.path.join(ROOT, d), os.path.join(tmp, d))
            bundle_fdip.bundle_target(tmp, "fdip_host.py", "plugins", "fdip_standalone.py", "fetchAndLoadPlugins();", "FDIP", None)
            for d in ("plugins", "core", "faces"):
                shutil.rmtree(os.path.join(tmp, d))
            alone = load("fdip_standalone_calculator", os.path.join(tmp, "fdip_standalone.py"))
            self.assertEqual(alone.CALCULATOR_HTML, fdip_host.CALCULATOR_HTML)
            self.assertEqual(alone.DRAW_JS, fdip_host.DRAW_JS)


@unittest.skipUnless(has_node(), "Node.js not installed")
class UnitSizeTest(unittest.TestCase):
    def test_the_size_search_belongs_to_the_engine(self):
        run_node_script(r'''(async () => {
          const s = Object.assign(K.cleanSettings({}), { R: 100, targetN: 12, attempts: 3, forces: [] }), seen = []; let r;
          for (const it = K.unitSizeSteps(s); !(r = it.next()).done;) seen.push(r.value);
          const best = r.value.best; assert.ok(best > 15 && best < 30, String(best)); assert.ok(seen.length > 5 && seen.every(x => x.trying > 0));
          const out = (await K.runPipeline(K.requestFrom(Object.assign({}, s, { r0: best }))).result).blueprint, sum = K.summarizeRun(out);
          assert.strictEqual(sum.units.placed, 12); assert.strictEqual(K.checkLayout(out).ok, true);
          const none = K.unitSizeSteps(Object.assign({}, s, { rExpr: "0/0", topSeedCheck: false })); while (!(r = none.next()).done); assert.strictEqual(r.value.best, 0);
          const m = key => K.SETTINGS.find(d => d.key === key);
          assert.deepStrictEqual([K.settingMatters(m("R"), { solveMode: "fit" }), K.settingMatters(m("R"), { solveMode: "fill" }), K.settingMatters(m("overlap.value"), { overlap: { mode: "none" } }), K.settingMatters(m("overlap.value"), { overlap: { mode: "units" } })], [false, true, false, true]);
        })().catch(e => { console.error(e); process.exit(1); });''')


@unittest.skipUnless(sync_playwright, "Playwright not installed")
class CalculatorPageTest(unittest.TestCase):
    def setUp(self):
        self.httpd = fdip_host.LocalServer(("127.0.0.1", 0), fdip_host.ModularHandler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.addCleanup(self.httpd.server_close)
        self.addCleanup(self.httpd.shutdown)
        play = sync_playwright().start()
        self.addCleanup(play.stop)
        browser = play.chromium.launch()
        self.addCleanup(browser.close)
        self.context = browser.new_context()
        self.base = "http://127.0.0.1:%d/" % self.httpd.server_address[1]
        self.page, self.errors = self.context.new_page(), []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.goto(self.base + "calculator")

    def ask(self, goal, **fields):
        page, before = self.page, self.page.locator("#rows li").count()
        page.check('input[name="goal"][value="%s"]' % goal)
        for key, value in fields.items():
            where = "#s-" + key.replace("_", "-")
            if not page.locator(where).is_visible():
                page.click("#more summary")
            page.select_option(where, value) if page.evaluate("s => document.querySelector(s).tagName", where) == "SELECT" else page.fill(where, str(value))
        page.click("#go")
        page.wait_for_function("n => document.querySelectorAll('#rows li').length > n && document.getElementById('go').textContent === 'Calculate'", arg=before, timeout=60000)
        return page.inner_text("#headline")

    def test_every_question_gets_a_checked_answer(self):
        page = self.page
        self.assertEqual(self.ask("manual", targetN=12, r0=20), "All 12 units fit")
        self.assertIn("No overlaps, all inside", page.inner_text("#result"))
        self.assertRegex(self.ask("fill", r0=30), r"^\d+ units fit$")
        self.assertRegex(self.ask("fit", targetN=7, r0=10, shape="square"), r"^A square with sides of [\d.]+ holds 7 units$")
        self.assertNotIn("saved", page.inner_text("#result"))                     # no first size was given to compare with
        self.assertRegex(self.ask("size", targetN=9, R=100, shape="circle"), r"^A unit radius of [\d.]+ fits 9 units$")
        self.assertIn("a larger one may exist", page.inner_text("#asked"))
        self.assertEqual(self.ask("manual", targetN=3, r0=50, R=20), "Not even one unit fits")
        self.assertEqual(page.locator("#rows li").count(), 5)
        self.assertGreater(page.evaluate("() => { const c = document.getElementById('picture'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; const s = new Set(); for (let i = 0; i < d.length; i += 4000) s.add(d[i] + ',' + d[i + 1] + ',' + d[i + 2]); return s.size; }"), 1)
        page.set_viewport_size({"width": 400, "height": 800})
        page.wait_for_timeout(200)
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 400)
        self.assertEqual(self.errors, [])

    def test_a_missing_value_is_asked_for_and_can_be_worked_out(self):
        page = self.page
        page.fill("#s-R", "")
        page.click("#go")
        self.assertIn("Container radius must be more than 0", page.inner_text("#fields"))
        self.assertEqual(page.locator("#rows li").count(), 0)
        page.fill("#s-targetN", "7")
        page.click("#go")
        page.click("#ways button:has-text('Find the smallest container')")
        page.wait_for_function("document.querySelectorAll('#rows li').length === 1", timeout=60000)
        self.assertIn("holds 7 units", page.inner_text("#headline"))
        page.click("#rows button:has-text('Change')")
        self.assertEqual((page.evaluate("document.querySelector('input[name=goal]:checked').value"), page.input_value("#s-targetN")), ("fit", "7"))
        page.click("#more summary")
        page.fill("#s-rExpr", "nonsense(n)")
        self.assertEqual(page.input_value("#formula"), "")
        page.check('input[name="goal"][value="manual"]')
        page.fill("#s-R", "80")
        page.click("#go")
        page.wait_for_function("document.getElementById('say').textContent.includes('formula failed')")
        self.assertEqual(page.locator("#rows li").count(), 1)
        page.reload()                                                             # the question is kept in this browser
        self.assertEqual((page.input_value("#s-rExpr"), page.input_value("#s-targetN")), ("nonsense(n)", "7"))
        self.assertEqual(self.errors, [])

    def test_the_main_screen_gives_the_same_answer_and_opens_the_file(self):
        page = self.page
        self.ask("manual", targetN=18, r0=21, R=120, shape="hexagon", attempts=3)
        with page.expect_download() as got:
            page.click("#rows button:has-text('Save run')")
        with open(got.value.path(), "rb") as f:
            data = f.read()
        want = json.loads(data)
        main = self.context.new_page()
        main.on("pageerror", lambda e: self.errors.append(str(e)))
        main.goto(self.base)
        main.wait_for_selector('#pluginToolbar [data-fdip-label="Tolerance & Clumping"]', state="attached")
        main.set_input_files("#openRunFile", {"name": "calc.json", "mimeType": "application/json", "buffer": data})
        main.wait_for_function("document.getElementById('statusBanner').textContent.includes('replayed and checked')", timeout=60000)
        main.evaluate("() => { clearResults(); FDIP.kernel.clearLastBlueprint(); FDIP.setSettings({ targetN: 18, r0: 21, R: 120, shape: 'hexagon', attempts: 3, forces: [] }); document.getElementById('toggleRunBtn').click(); }")
        main.wait_for_function("FDIP.blueprint.get() !== null && !running", timeout=60000)
        self.assertEqual(main.evaluate("FDIP.blueprint.get().attempts.map(a => a.unitsHash)"), [a["unitsHash"] for a in want["attempts"]])
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
