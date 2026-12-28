# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The small faces: the calculator (F.5) and the playground. They must work without any code of the main screen."""
import json
import os
import shutil
import tempfile
import threading
import unittest

import bundle_fdip
import fdip_host
from tests._kernel_test_util import ROOT, begin_with_a_number, has_node, run_node_script
from tests.test_core_file import load

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None


class CalculatorFileTest(unittest.TestCase):
    def test_it_carries_the_engine_and_nothing_of_the_main_screen(self):
        page = fdip_host.FACES["/fits"][0]
        self.assertEqual((page.count(fdip_host.KERNEL_JS), page.count(fdip_host.DRAW_JS)), (1, 1))
        self.assertEqual((fdip_host.HTML_APP.count(fdip_host.KERNEL_JS), fdip_host.HTML_APP.count(fdip_host.DRAW_JS)), (1, 1))
        self.assertNotIn("__FDIP_", page)
        with open(os.path.join(ROOT, "faces", "fits.html"), encoding="utf-8") as f:
            own = f.read()
        for name in ("getSessions", "viewportGrid", "toggleRunBtn", "sidebar", "/api/"):
            self.assertNotIn(name, own)
        for path, (face, _) in fdip_host.FACES.items():
            with self.subTest(path):
                self.assertNotIn("__FDIP_", face, "every part a page asks for is there")
                self.assertLessEqual(face.count(fdip_host.KERNEL_JS), 1)
                if path not in ("/home", "/shapes", "/saved"):
                    self.assertNotIn("/api/", face.replace(fdip_host.KERNEL_JS, ""), "only the home screen and Saved ask the server for something, and Shapes for its tools, which are plugins")

    def test_a_standalone_build_carries_it_too(self):
        with tempfile.TemporaryDirectory() as tmp:
            for f in ("fdip_host.py",) + tuple(m + ".py" for m in bundle_fdip.SUPPORT_MODULES):
                shutil.copy(os.path.join(ROOT, f), tmp)
            for d in ("plugins", "core", "faces", "data"):
                shutil.copytree(os.path.join(ROOT, d), os.path.join(tmp, d))
            bundle_fdip.bundle_target(tmp, "fdip_host.py", "plugins", "fdip_standalone.py", "fetchAndLoadPlugins();", "FDIP", None)
            for d in ("plugins", "core", "faces", "data"):
                shutil.rmtree(os.path.join(tmp, d))
            alone = load("fdip_standalone_calculator", os.path.join(tmp, "fdip_standalone.py"))
            self.assertEqual({k: v for k, v in alone.FACES.items() if k != "/shapes"}, {k: v for k, v in fdip_host.FACES.items() if k != "/shapes"}, "every page is the same in the one file")
            self.assertEqual((sorted(alone.DRAWING), fdip_host.DRAWING), (["drawing_board", "studio_tools"], {}), "without a folder for plugins it carries the drawing tools")
            self.assertIn(json.dumps(alone.DRAWING["studio_tools"])[:4000].replace("</", "<\\/"), alone.FACES["/shapes"][0])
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
class FacePageTest(unittest.TestCase):
    PAGE = ""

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
        self.page.goto(self.base + self.PAGE)


class CalculatorPageTest(FacePageTest):
    PAGE = "fits"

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
        self.assertFalse(page.locator("#formula").is_visible(), "rows need no formula")
        page.select_option("#s-mode", "tangent")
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
        begin_with_a_number(self)
        page = self.page
        page.click("#more summary")
        page.select_option("#s-mode", "tangent")                                  # a formula, as on the main screen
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


class PlaygroundPageTest(FacePageTest):
    PAGE = "sheet"

    def write(self, formula, rule="", **example):
        self.page.fill("#formula", formula)
        self.page.fill("#rule", rule)
        self.page.wait_for_timeout(120)
        for name, value in example.items():
            self.page.fill("#x-" + name, str(value))
        self.page.wait_for_timeout(120)

    def test_formula_rule_and_example_in_report_out(self):
        page = self.page
        self.assertIn("cost = 33.12", page.inner_text("#headline"))                  # it opens with something to look at
        self.write("side = 2 * r\narea = side ^ 2   # square", "area <= limit", r=3, limit=50)
        self.assertEqual(page.inner_text("#headline"), "area = 36")
        self.assertIn("Holds: area <= limit\n36 <= 50, 14 to spare", page.inner_text("#rules"))
        rows = page.locator("#impact .row")
        self.assertEqual(rows.count(), 2)
        self.assertIn("r -19% / +21%", rows.nth(0).inner_text().replace("\n", " "))
        self.assertIn("The rules hold up to about 3.536", rows.nth(0).inner_text())
        self.assertIn("changes nothing", rows.nth(1).inner_text())
        self.assertGreater(page.locator("#curve rect").count(), 0)
        rows.nth(1).click()
        self.assertEqual(page.inner_text("#curveTitle"), "area when limit changes")
        page.click("text=Step by step")
        self.assertEqual(page.locator("#steps li").all_inner_texts(), ["side = 2 * 3 = 6", "area = 6 ^ 2 = 36 square"])
        page.fill("#x-r", "4")
        page.wait_for_function("document.getElementById('rules').textContent.includes('Broken')")
        self.assertIn("off by 14", page.inner_text("#rules"))
        self.assertIn("The rules would hold from about 3.536 down", page.inner_text("#impact"))
        page.set_viewport_size({"width": 400, "height": 800})
        page.wait_for_timeout(200)
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 400)
        self.assertEqual(self.errors, [])

    def test_mistakes_are_named_and_typing_never_loses_a_number(self):
        page = self.page
        self.write("y = a * b", "", a=2, b=5)
        self.assertEqual(page.inner_text("#headline"), "y = 10")
        page.fill("#formula", "y = a * b + (")
        page.wait_for_timeout(120)
        self.assertIn("Formula, line 1: Something is missing at the end.", page.inner_text("#wrong"))
        self.assertFalse(page.locator("#rest").is_visible())
        page.fill("#formula", "y = a * b + c")
        page.wait_for_timeout(120)
        self.assertIn("c needs a number", page.inner_text("#wrong"))
        self.assertEqual((page.input_value("#x-a"), page.input_value("#x-b"), page.inner_text("#headline")), ("2", "5", "Fill in the example"))
        page.fill("#x-c", "1")
        page.wait_for_function("document.getElementById('headline').textContent === 'y = 11'")
        page.fill("#formula", "y = a / (b - 5)")
        page.wait_for_function("document.getElementById('wrong').textContent.includes('divides by zero')")
        self.assertEqual(self.errors, [])

    def test_kept_examples_follow_the_formula_and_go_through_a_file(self):
        page = self.page
        self.write("y = a * 2", "y < 10", a=3)
        page.click("#keep")
        page.fill("#x-a", "6")
        page.wait_for_timeout(120)
        page.click("#keep")
        page.click("#keep")
        self.assertIn("kept already", page.inner_text("#say"))
        cells = "[...document.querySelectorAll('#kept tr')].slice(1).map(r => [...r.cells].slice(0, 3).map(c => c.textContent))"
        self.assertEqual(page.evaluate(cells), [["3", "6", "hold"], ["6", "12", "broken"]])
        page.fill("#formula", "y = a * 3")
        page.wait_for_timeout(120)
        self.assertEqual(page.evaluate(cells), [["3", "9", "hold"], ["6", "18", "broken"]])
        page.fill("#title", "My <b>sheet</b>")
        with page.expect_download() as got:
            page.click("#save")
        self.assertEqual(got.value.suggested_filename, "my-bsheetb.playced-sheet.json")
        with open(got.value.path(), "rb") as f:
            data = f.read()
        page.select_option("#starter", label="Empty page")
        self.assertEqual((page.inner_text("#headline"), page.locator("#basket").is_visible()), ("Fill in a formula", False))
        page.set_input_files("#file", {"name": "x.json", "mimeType": "application/json", "buffer": data})
        page.wait_for_function("document.getElementById('headline').textContent === 'y = 18'")
        self.assertEqual(page.inner_text("#name"), "My <b>sheet</b>")
        self.assertEqual(page.evaluate(cells), [["3", "9", "hold"], ["6", "18", "broken"]])
        page.set_input_files("#file", {"name": "x.json", "mimeType": "application/json", "buffer": b"{}"})
        page.wait_for_function("document.getElementById('say').textContent.includes('not a PlayCED sheet')")
        self.assertEqual(page.inner_text("#headline"), "y = 18")
        page.reload()
        self.assertEqual(page.inner_text("#headline"), "y = 18")                       # kept in this browser
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
