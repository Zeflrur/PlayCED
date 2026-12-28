# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""What the user sees, plugins on, judged by plain geometry. Browser tests skip without playwright."""
import glob
import math
import os
import re
import socketserver
import threading
import unittest

from tests._kernel_test_util import ROOT, begin_with_a_number

ELL = [[-140, -140], [0, -140], [0, 0], [140, 0], [140, 140], [-140, 140]]
STAR = [[0, -150], [35, -45], [150, -45], [55, 20], [95, 140], [0, 65], [-95, 140], [-55, 20], [-150, -45], [-35, -45]]
RUN = """([shape, poly, gap]) => {
  const set = (id, v) => { const e = document.getElementById(id); if (e.type === 'checkbox') e.checked = v; else e.value = v;
    e.dispatchEvent(new Event('input')); e.dispatchEvent(new Event('change')); };
  set('maxAttemptsNum', 1); set('shapeSelect', shape); set('targetNNum', 16);
  if (gap) { set('strictOverlap', false); set('overlapNum', -0.15); }
  if (poly) customPolygon = poly;
  document.getElementById('toggleRunBtn').click(); }"""


def outside_by(u, shape, R, poly):
    x, y, r = u["x"], u["y"], u["r"]
    if shape == "circle":
        return math.hypot(x, y) + r - R
    if shape == "square":
        poly = [[-R, -R], [R, -R], [R, R], [-R, R]]
    if shape == "hexagon":
        poly = [[R * math.cos(k * math.pi / 3), R * math.sin(k * math.pi / 3)] for k in range(6)]
    inside, edge = False, float("inf")
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]:
            inside = not inside
        vx, vy = b[0] - a[0], b[1] - a[1]
        t = max(0.0, min(1.0, ((x - a[0]) * vx + (y - a[1]) * vy) / (vx * vx + vy * vy)))
        edge = min(edge, math.hypot(x - a[0] - t * vx, y - a[1] - t * vy))
    return r - edge if inside else r + edge


class TestLabels(unittest.TestCase):
    def test_no_old_step_labels_or_invented_median(self):
        for path in [os.path.join(ROOT, "fdip_host.py")] + glob.glob(os.path.join(ROOT, "plugins", "*.js")):
            with open(path, encoding="utf-8") as f:
                found = re.findall(r"Steps? [23][ABC]?\b(?= &mdash;| \+)|tau = 2pi|&tau; = 2&pi;|sawtoothMedian", f.read())
            self.assertEqual(found, [], path)


class TestScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
            cls.pw = sync_playwright().start()
            cls.browser = cls.pw.chromium.launch()
        except Exception as exc:
            raise unittest.SkipTest("playwright/chromium unavailable: %s" % exc)
        import fdip_host
        begin_with_a_number(cls)
        cls.httpd = socketserver.TCPServer(("127.0.0.1", 0), fdip_host.ModularHandler)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d/" % cls.httpd.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.browser.close()
        cls.pw.stop()

    def sweep(self, shape, poly=None, gap=False):
        page = self.browser.new_page(viewport={"width": 1280, "height": 800})
        page.goto(self.url)
        page.wait_for_timeout(1200)
        page.evaluate(RUN, [shape, poly, gap])
        page.wait_for_selector("#completionPrompt.show", timeout=120000)
        return page

    def test_backup_engine_stays_usable(self):
        for shape, poly, gap in (("circle", None, True), ("square", None, False), ("custom", ELL, False)):
            with self.subTest(shape=shape, gap=gap):
                counts = []
                for query in ("", "?engine=v1"):
                    page = self.browser.new_page()
                    page.goto(self.url.rstrip("/") + "/" + query)
                    page.wait_for_timeout(1200)
                    page.evaluate(RUN, [shape, poly, gap])
                    page.wait_for_selector("#completionPrompt.show", timeout=120000)
                    u, r, allow = page.evaluate("() => [FDIP.getLeader().units, +document.getElementById('outerRNum').value,"
                                                " getAllowedOverlapUnits(+document.getElementById('innerRNum').value)]")
                    page.close()
                    counts.append((sum(1 for a in u if not a.get("gen")), len(u)))
                    self.assertLessEqual(max(outside_by(a, shape, r, poly) for a in u), 0.01, "outside " + query)
                    worst = max(a["r"] + b["r"] - allow * (0.15 if a.get("gen") or b.get("gen") else 1)
                                - math.hypot(a["x"] - b["x"], a["y"] - b["y"]) for i, a in enumerate(u) for b in u[:i])
                    self.assertLessEqual(worst, 0.01, "overlap " + query)
                # The backup does not fill the gaps again after clumping (KI-4), so it holds fewer small fillers.
                self.assertGreaterEqual(counts[1][0], 0.95 * counts[0][0], "full-size units")
                self.assertGreaterEqual(counts[1][1], 0.8 * counts[0][1], "all units")

    def test_a_stopped_sweep_never_leaves_an_older_record(self):
        """KI-1: the record of the run before stood beside a stopped one. A record after a stop is of this sweep, and is what the screen shows."""
        for mode in ("manual", "fill", "fit"):
            with self.subTest(mode=mode):
                page = self.browser.new_page()
                page.goto(self.url)
                page.wait_for_timeout(1200)
                page.evaluate(RUN, ["circle", None, False])
                page.wait_for_selector("#completionPrompt.show", timeout=120000)
                left = page.evaluate("""async (mode) => {
                  const e = document.getElementById('solveModeSelect'); e.value = mode; e.dispatchEvent(new Event('change'));
                  const b = document.getElementById('toggleRunBtn'); b.click(); b.click();
                  await new Promise(r => setTimeout(r, 1500));
                  const w = FDIP.getLeader();
                  const bp = FDIP.kernel.getLastBlueprint();
                  if (!bp) return [!w || !w.units.length || !!w.stopped, "none"];
                  const same = bp.finalUnits.length === w.units.length && bp.finalUnits.every((u, i) => Math.abs(u.coords[0] - w.units[i].x) < 1e-9 && Math.abs(u.coords[1] - w.units[i].y) < 1e-9);
                  const early = bp.attempts.length < bp.config.totalAttempts, says = document.getElementById("statusBanner").textContent;
                  return [same && bp.config.solveMode.id === mode && /^Stopped after/.test(says) === early, says];
                }""", mode)
                page.close()
                self.assertTrue(left[0], left)

    def test_screen_matches_blueprint(self):
        for mode in ("manual", "fill", "fit"):
            with self.subTest(mode=mode):
                self.check_record(mode)

    def check_record(self, mode):
        page = self.browser.new_page()
        page.goto(self.url)
        page.wait_for_timeout(1200)
        page.evaluate("() => { const e = document.getElementById('solveModeSelect'); e.value = '%s';"
                      " e.dispatchEvent(new Event('change')); }" % mode)
        page.evaluate(RUN, ["circle", None, False])
        page.wait_for_selector("#completionPrompt.show", timeout=120000)
        a, b = page.evaluate("() => [FDIP.getLeader().units.map(u => [u.x, u.y]),"
                             " FDIP.kernel.getLastBlueprint().finalUnits.map(u => u.coords)]")
        worst = page.evaluate("() => { const u = FDIP.getLeader().units, al = getAllowedOverlapUnits("
                              "+document.getElementById('innerRNum').value); let w = 0;"
                              " for (let i = 0; i < u.length; i++) for (let j = 0; j < i; j++) { const p = u[i], q = u[j];"
                              " w = Math.max(w, p.r + q.r - al * ((p.gen || q.gen) ? 0.15 : 1) - Math.hypot(p.x - q.x, p.y - q.y)); }"
                              " return w; }")
        self.assertLessEqual(worst, 0.01, "circles overlap")
        page.close()
        self.assertEqual(a, b)

    def test_layouts_stay_inside_and_keep_spacing(self):
        for shape, poly, gap in (("circle", None, False), ("circle", None, True), ("square", None, False),
                                 ("hexagon", None, True), ("custom", ELL, False), ("custom", STAR, False)):
            page = self.sweep(shape, poly, gap)
            d = page.evaluate("() => ({u: window.FDIP.getLeader().units, R: +document.getElementById('outerRNum').value,"
                              " allow: getAllowedOverlapUnits(+document.getElementById('innerRNum').value)})")
            page.close()
            with self.subTest(shape=shape, gap=gap):
                self.assertGreater(len(d["u"]), 1)
                self.assertLessEqual(max(outside_by(u, shape, d["R"], poly) for u in d["u"]), 0.01)
                short = 0.0
                for i, a in enumerate(d["u"]):
                    for b in d["u"][i + 1:]:
                        need = a["r"] + b["r"] - d["allow"] * (0.15 if a.get("gen") or b.get("gen") else 1)
                        short = max(short, need - math.hypot(a["x"] - b["x"], a["y"] - b["y"]))
                self.assertLessEqual(short, 0.01)

    def test_the_results_window(self):
        """Roadmap U.4: finished layout left, details under it, replay apart, wide views, exports, and a way back."""
        page = self.browser.new_page(viewport={"width": 1280, "height": 800})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(self.url)
        page.wait_for_timeout(1200)
        page.get_by_role("button", name="Results", exact=True).click()
        self.assertIn("no finished sweep yet", page.inner_text("#resultsWindow"))
        page.evaluate("() => { for (const [id, v] of [['targetNNum', 12], ['innerRNum', 20], ['maxAttemptsNum', 2]]) { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); } }")
        page.click("#resultsWindow button:has-text('Start a sweep')")
        page.wait_for_function("FDIP.blueprint.get() !== null && !running", timeout=60000)
        page.get_by_role("button", name="Results", exact=True).click()
        page.wait_for_selector("#resultPicture")
        self.assertNotRegex(page.inner_text("body"), r"(?i)step 2[abc]|step 3 —|tau = 2pi")
        place = lambda sel: page.locator(sel).bounding_box()
        picture, details, formula, graph, replay, exports = [place(s) for s in ("[data-panel=picture]", "[data-panel=summary]", "[data-panel=formula]", "[data-panel=graph]", "[data-panel=replay]", "[data-panel=exports]")]
        self.assertGreater(details["y"], picture["y"] + picture["height"] - 1)
        self.assertAlmostEqual(details["x"], picture["x"], delta=1)
        self.assertTrue(formula["y"] < graph["y"] < replay["y"] < exports["y"])
        self.assertTrue(formula["x"] > picture["x"] + picture["width"] and picture["width"] > formula["width"])
        self.assertLess(place(".modal.wide")["width"], 1280 * 0.95)                      # the main screen stays visible around it
        page.click("#resultsWindow button:has-text('Exports')")
        page.wait_for_function("() => { const r = document.querySelector('[data-panel=exports]').getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; }")
        self.assertTrue(page.is_visible("#resultsWindow button:has-text('Main screen')"))
        # the replay: at step one, fillers in one step unless asked otherwise
        self.assertEqual(page.input_value("#replayScrub"), "1")
        self.assertIn("Step 1 / 13: unit n = 0", page.inner_text("#replayReadout"))
        page.click("#replayStep")
        self.assertIn("Step 2 / 13", page.inner_text("#replayReadout"))
        page.select_option("#replaySpeed", "35")
        page.click("#replayPlay")
        page.wait_for_function("document.getElementById('replayReadout').textContent.includes('Step 13 / 13')", timeout=10000)
        self.assertRegex(page.inner_text("#replayReadout"), r"\d+ small fillers")
        self.assertEqual(page.inner_text("#replayPlay"), "Play")
        page.select_option("#replayFillers", "same")
        self.assertEqual(int(page.get_attribute("#replayScrub", "max")), page.evaluate("FDIP.getLeader().units.length"))
        # wide views show one picture with its own data
        page.click("[data-wide=finished]")
        self.assertGreater(place("[data-panel=picture]")["width"], picture["width"] * 1.1)
        self.assertEqual([page.is_visible("[data-panel=%s]" % p) for p in ("summary", "formula", "graph", "exports", "replay")], [True] * 4 + [False])
        page.click("#resultsWindow button:has-text('All results')")
        page.click("[data-wide=replay]")
        self.assertEqual([page.is_visible("[data-panel=%s]" % p) for p in ("replay", "picture", "graph")], [True, False, False])
        with page.expect_download() as got:
            page.evaluate("() => { document.querySelector('[data-view]').dataset.view = ''; [...document.querySelectorAll('#resultsWindow button')].find(b => b.textContent === 'Save picture').click(); }")
        self.assertEqual(got.value.suggested_filename, "playced-layout.png")
        # three ways out, none of which leaves the page
        page.keyboard.press("Escape")
        self.assertFalse(page.is_visible("#pluginModalBackdrop"))
        page.evaluate("FDIP.openResults('graph')")
        page.go_back()
        page.wait_for_function("!document.getElementById('pluginModalBackdrop').classList.contains('open')")
        self.assertEqual(page.evaluate("typeof FDIP"), "object")
        page.evaluate("FDIP.openResults()")
        page.click("#resultsWindow button:has-text('Compare with other formulas')")
        self.assertEqual(page.input_value("#setPick1"), "formula")
        self.assertIn("11 runs", page.inner_text("#setCount"))          # ten formulas, and rows
        page.set_viewport_size({"width": 400, "height": 800})
        page.evaluate("() => { document.getElementById('setClose').click(); FDIP.openResults(); }")
        page.wait_for_timeout(200)
        self.assertLessEqual(page.evaluate("() => { const m = document.querySelector('.modal.wide'); return m.scrollWidth - m.clientWidth; }"), 1)
        self.assertEqual(errors, [])
        page.close()

    def test_a_finished_run_keeps_its_container_until_cleared(self):
        page = self.sweep("circle")
        page.wait_for_timeout(500)
        shot = "document.querySelector('#viewportGrid canvas').toDataURL()"
        outline = "[getContainerOutline().shape, getContainerOutline().R, window.FDIP.getConfig().r0]"
        before = page.evaluate(shot), page.evaluate(outline)
        self.assertLessEqual(page.evaluate("FDIP.kernel.summarizeRun(FDIP.blueprint.get()).reach"), 160.05)
        page.select_option("#shapeSelect", "square")
        page.fill("#outerRNum", "90")
        page.fill("#innerRNum", "9")
        page.fill("#viewportCountNum", "2")
        page.fill("#viewportCountNum", "1")
        page.wait_for_timeout(500)
        self.assertEqual(page.evaluate(outline), before[1])
        self.assertEqual(page.evaluate(shot), before[0])
        self.assertIn("Settings changed", page.inner_text("#runBar"))
        page.click("#clearResultsBtn")
        self.assertEqual(page.evaluate(outline), ["square", 90, 9])
        self.assertEqual(page.evaluate("window.FDIP.getLeader().units.length"), 0)
        for gone in ("#clearResultsBtn", "#saveRunBtn", "#compareRunBtn"):
            self.assertFalse(page.is_visible(gone), gone)
        self.assertTrue(page.is_visible("#showLastBtn"), "a cleared run is one press away")
        page.close()


if __name__ == "__main__":
    unittest.main()
