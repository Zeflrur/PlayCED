# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Examples: every one runs, holds what its text says, and gives the person's own settings back."""
import unittest

from tests import test_run_history

SET = test_run_history.SET


class ExamplesPageTest(test_run_history.HistoryPageTest):
    def ready(self):
        self.page.wait_for_function("() => !running && FDIP.blueprint.get()", timeout=120000)
        self.quiet()

    def run_it(self, name):
        self.page.evaluate("() => FDIP.kernel.clearLastBlueprint()")
        self.assertTrue(self.page.evaluate("id => FDIP.tryExample(id)", name))
        self.ready()
        return self.page.evaluate("""() => { const K = FDIP.kernel, bp = FDIP.blueprint.get(), s = K.summarizeRun(bp), y = FDIP.limits.yardsticks(bp);
          return { units: s.units, share: s.material.share, size: s.container && s.container.final.size, ok: K.checkLayout(bp).ok, replay: K.verifyBlueprint(bp, { mode: 'fold' }).ok, yard: y && { mine: y.mine, known: y.known, limit: y.limit }, asked: document.getElementById('askBar').style.display }; }""")

    def test_every_example_runs_and_says_the_truth(self):
        page = self.page
        names = page.evaluate("() => FDIP.getExamples().map(e => e.id)")
        self.assertEqual(names, ["brackets", "coins", "sunflower", "wind", "pentagons", "cables"])
        got = {}
        for name in names:
            got[name] = r = self.run_it(name)
            self.assertTrue(r["ok"] and r["replay"], name)
            self.assertEqual(r["asked"], "none", name + ": nothing to ask, every setting could be put in place")
            self.assertIn("Example: ", page.inner_text("#exampleSays"))
        self.assertGreaterEqual(got["brackets"]["units"]["placed"], 28)
        plan = page.evaluate("""async () => { FDIP.tryExample('brackets'); return new Promise(done => { const t = setInterval(() => { if (running || !FDIP.blueprint.get() || FDIP.blueprint.get().config.legacy.unit === undefined) return; clearInterval(t); const p = FDIP.cut.plan(FDIP.blueprint.get(), { keep: 'units', kerf: 0.2, between: 0.1, zones: true }); done([p.ok, p.notes.length, p.problems.map(x => x.code)]); }, 100); }); }""")
        self.assertEqual(plan, [True, 0, []], "the brackets can be cut as they lie")
        self.quiet()
        self.assertEqual(got["coins"]["units"]["placed"], got["coins"]["yard"]["known"], "as many as in the best published layout")
        self.assertEqual(got["sunflower"]["units"]["placed"], 400)
        self.assertGreater(got["pentagons"]["share"], 0.8)
        self.assertLess(got["cables"]["yard"]["known"], got["cables"]["size"], "a published layout needs a narrower pipe")
        self.assertAlmostEqual(got["cables"]["size"], 21, 1)
        self.run_it("cables")
        page.evaluate("() => { FDIP.setSettings({ targetN: 38 }); FDIP.kernel.clearLastBlueprint(); document.getElementById('toggleRunBtn').click(); }")
        self.ready()
        self.assertGreater(page.evaluate("FDIP.kernel.summarizeRun(FDIP.blueprint.get()).container.final.size"), 21.5)
        self.run_it("coins")
        page.evaluate("() => { FDIP.setSettings({ mode: 'tangent' }); FDIP.kernel.clearLastBlueprint(); document.getElementById('toggleRunBtn').click(); }")
        self.ready()
        self.assertLess(page.evaluate("FDIP.kernel.summarizeRun(FDIP.blueprint.get()).units.placed"), 55)
        self.assertEqual(self.errors, [])

    def test_your_own_settings_come_back(self):
        page = self.page
        self.assertIn("New here?", page.inner_text("#staleNote"))
        for key, value in dict(targetNNum=33, innerRNum=14, unitShapeSelect="square", turnSelect="same").items():
            page.evaluate(SET, [key, value])
        mine = page.evaluate("() => JSON.stringify([FDIP.getSettings(), forceParams()])")
        page.click("#firstExampleBtn")
        page.wait_for_selector("#examplesWindow [data-example=coins]")
        self.assertEqual(page.locator("#examplesWindow section").count(), 6)
        page.wait_for_function("() => { const c = document.querySelector('#example-coins canvas'), d = c.width && c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i + 1] > 90 && d[i] < 90) n++; return n > 500; }", timeout=30000)      # its picture is drawn
        self.assertIn("United States Mint", page.inner_text("#example-coins"))
        page.click("#examplesWindow [data-example=coins]")
        self.ready()
        self.assertFalse(page.locator("#examplesWindow").is_visible())
        self.assertEqual(page.evaluate("FDIP.getSettings().r0"), 12.13)
        page.click("#exampleAbout")
        page.wait_for_selector("#example-coins")
        page.click("#examplesWindow [data-example=pentagons]")              # from one example to the next: still the same settings to go back to
        self.ready()
        page.click("#exampleBack")
        self.assertEqual(page.evaluate("() => JSON.stringify([FDIP.getSettings(), forceParams()])"), mine)
        self.assertFalse(page.locator("#exampleBar").is_visible())
        self.assertFalse(page.locator("#firstExampleBtn").is_visible())
        page.evaluate("id => FDIP.tryExample(id)", "coins")
        self.ready()
        page.click("#exampleKeep")
        self.assertEqual(page.evaluate("FDIP.getSettings().r0"), 12.13)
        self.assertEqual(self.errors, [])

    def test_a_drawing_that_waits_is_not_lost(self):
        page = self.page
        border, unit = [[-90, -80], [100, -70], [90, 60], [0, 100], [-95, 70]], [[-10, -10], [12, -9], [14, 5], [0, 12], [-11, 8]]
        page.evaluate("([a, b]) => { FDIP.setSettings({ shape: 'custom', polygon: a, unit: 'custom', unitCorners: b }); FDIP.setSettings({ shape: 'circle', unit: 'circle' }); }", [border, unit])
        for name in ("wind", "brackets"):          # both bring drawings of their own (KI-49)
            self.run_it(name)
        page.click("#exampleBack")
        self.assertEqual(page.evaluate("() => { const s = FDIP.getSettings(); return [s.shape, s.unit, s.polygon, s.unitCorners]; }"), ["circle", "circle", border, unit])
        self.assertEqual(self.errors, [])

    def test_plugins_bring_their_own(self):
        page = self.page
        bad = page.evaluate("""() => { const good = { id: 'mine', apiVersion: 1, name: 'Mine', about: 'A test', settings: { targetN: 7, r0: 20, attempts: 1 } }, out = [];
          for (const e of [null, {}, { ...good, id: 'a b' }, { ...good, apiVersion: 2 }, { ...good, settings: { size: 3 } }, { ...good, look: 'x' }, { ...good, sources: [['a']] }, { ...good, sources: [['a', 'javascript:alert(1)']] }, { ...good, id: 'coins' }]) try { FDIP.registerExample(e); out.push('taken'); } catch (x) { out.push('refused'); }
          FDIP.registerExample({ ...good, look: ['<img src=x onerror=window.bad=1>'] }); return out; }""")
        self.assertEqual(set(bad), {"refused"})
        page.click("#examplesBtn")
        page.wait_for_selector("#example-mine")
        self.assertIn("<img", page.inner_text("#example-mine"), "text stays text")
        self.assertIsNone(page.evaluate("window.bad || null"))
        page.click("#example-mine button")
        self.ready()
        self.assertEqual(page.evaluate("FDIP.kernel.summarizeRun(FDIP.blueprint.get()).units.placed"), 7)
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in ExamplesPageTest.__dict__]:
    setattr(ExamplesPageTest, _name, None)

if __name__ == "__main__":
    unittest.main()
