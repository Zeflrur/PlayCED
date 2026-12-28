# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Placement in rows: as many as the arithmetic says, sound in every container, and the same run every time."""
import unittest

from tests import test_run_history
from tests._kernel_test_util import has_node, run_node_script

SET = test_run_history.SET


def node(body):
    run_node_script("const run = async s => (await K.runPipeline(K.requestFrom(Object.assign({ mode: 'rows', attempts: 1, stepDown: false }, s))).result).blueprint, full = bp => K.summarizeRun(bp).units.placed;\n"
                    "(async () => {" + body + "})().catch(e => { console.error(e); process.exit(1); });")


@unittest.skipUnless(has_node(), "Node.js not installed")
class RowsEngineTest(unittest.TestCase):
    def test_a_sheet_holds_what_the_arithmetic_says(self):
        node(r'''
          const lines = (w, h, d) => { const a = Math.floor((w - d) / d + 1e-9) + 1, b = w - d >= d / 2 ? Math.floor((w - 1.5 * d) / d + 1e-9) + 1 : 0, rows = Math.floor((h - d) / (d * Math.sqrt(3) / 2) + 1e-9) + 1; return Math.max(Math.ceil(rows / 2) * a + Math.floor(rows / 2) * b, a * (Math.floor((h - d) / d + 1e-9) + 1)); };
          for (const [w, h, r] of [[300, 200, 12.5], [300, 200, 20], [200, 300, 17], [100, 100, 10], [90, 90, 15], [61, 400, 15], [30, 30, 15], [500, 31, 15]]) {
            const bp = await run({ shape: "rectangle", width: w, height: h, r0: r, solveMode: "fill" }), least = Math.max(lines(w, h, 2 * r), lines(h, w, 2 * r));
            assert(full(bp) >= least, [w, h, r, full(bp), least].join(" ")); assert.strictEqual(K.checkLayout(bp).ok, true);
          }
          assert.strictEqual(full(await run({ shape: "rectangle", width: 300, height: 200, r0: 12.5, solveMode: "fill" })), 104);
          assert.strictEqual(K.summarizeRun(await run({ shape: "square", R: 30, r0: 10, solveMode: "fill" })).rows, "Straight rows, side to side", "nine in a square of three by three");
          assert.strictEqual(full(await run({ shape: "circle", R: 30.001, r0: 10, solveMode: "fill" })), 7);
        ''')

    def test_sound_in_any_container_with_any_gap_and_margin(self):
        node(r'''
          let seed = 11; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
          for (let k = 0; k < 24; k++) {
            const n = 3 + Math.floor(rnd() * 5), angles = Array.from({ length: n }, () => rnd() * 2 * Math.PI).sort((a, b) => a - b), polygon = angles.map(a => { const s = 60 + rnd() * 100; return [s * Math.cos(a) + 20, s * Math.sin(a) - 15]; });
            const gap = k % 3 ? rnd() * 4 : 0, margin = k % 2 ? rnd() * 6 : 0, r0 = 4 + rnd() * 10, s = { shape: k % 4 ? "custom" : ["circle", "hexagon", "square"][k % 3], polygon, r0, margin, solveMode: "fill", overlap: gap ? { mode: "units", value: -gap } : { mode: "none", value: 0 }, stepDown: k % 2 === 0, fullGap: true };
            const bp = await run(s), c = K.checkLayout(bp); assert(c.ok === true || !bp.finalUnits.length, k + JSON.stringify(c));
            const u = bp.finalUnits; for (let i = 0; i < u.length; i++) for (let j = 0; j < i; j++) assert(Math.hypot(u[i].coords[0] - u[j].coords[0], u[i].coords[1] - u[j].coords[1]) >= u[i].params.r + u[j].params.r + gap - 2e-5, "pair in " + k);
            assert.strictEqual(K.verifyBlueprint(bp).ok, true); assert.strictEqual(K.verifyBlueprint(bp, { mode: "recompute", allowSeedCode: true }).ok, true);
          }
        ''')

    def test_goals_attempts_and_the_end_of_the_rows(self):
        node(r'''
          let bp = await run({ targetN: 300, attempts: 3 });
          assert.strictEqual(bp.attempts.length, 3); assert.strictEqual(bp.skipped.length, 0, "running out of rows is no failed step"); assert.strictEqual(K.summarizeRun(bp).steps.unusable, 0);
          assert.strictEqual(bp.eventLog.events.filter(e => e.type === "step.skip").length, 0);
          bp = await run({ targetN: 30 }); assert.strictEqual(full(bp), 30);
          const one = await run({ solveMode: "fill", R: 239.8 }), many = await run({ solveMode: "fill", R: 239.8, attempts: 4 }); assert(full(many) >= full(one)); assert(many.attempts.some((a, i) => a.unitsHash !== many.attempts[0].unitsHash), "other attempts try other places");
          for (const n of [2, 7, 12, 19, 37]) { const rows = await run({ solveMode: "fit", targetN: n }), formula = await run({ solveMode: "fit", targetN: n, mode: "tangent", maxSteps: 400 }); assert.strictEqual(full(rows), n); assert(rows.winner.container.params.R <= formula.winner.container.params.R + 1e-9, n + ": " + rows.winner.container.params.R + " " + formula.winner.container.params.R); }
          bp = await run({ solveMode: "fit", targetN: 7 }); assert(bp.winner.container.params.R >= 48 - 1e-6 && bp.winner.container.params.R < 48.3, "seven fit in three radii, and no smaller: " + bp.winner.container.params.R);
          bp = await run({ targetN: 7, bounded: false }); const reach = Math.max(...bp.finalUnits.map(u => Math.hypot(...u.coords))); assert(Math.abs(reach - 32) < 1e-9, "without a container they huddle");
          bp = await run({ r0: 200, R: 100 }); assert.strictEqual(bp.finalUnits.length, 0);
        ''')

    def test_a_careless_size_does_not_freeze_the_page(self):
        node(r'''
          const t = Date.now();
          assert.strictEqual(full(await run({ r0: 0.01, R: 5000, targetN: 20, maxSteps: 50 })), 0, "too many places to count: none are offered");
          assert.strictEqual(full(await run({ r0: 1, R: 1500, targetN: 20 })), 20);
          assert(Date.now() - t < 8000, String(Date.now() - t));
        ''')

    def test_words(self):
        node(r'''
          const s = K.cleanSettings({ mode: "rows", rExpr: "nonsense(" }), bp = await run({ targetN: 20, length: "mm", shape: "rectangle", width: 100, height: 400 });
          assert.strictEqual(K.describeSettings(s), "55 units, unit radius 16, circle of radius 160, in rows");
          assert.deepStrictEqual(K.changedSettings(s, Object.assign({}, s, { rExpr: "n" })), [], "a formula that is not used is no difference");
          assert.deepStrictEqual(K.checkSettings({ mode: "rows", targetN: 5, r0: 5, R: 50, rExpr: "" }), []);
          assert(/^(Staggered|Straight) rows, (side to side|standing upright)$/.test(K.rowsText(bp))); assert(K.formulaText(bp).includes("Two units in a row are 32 mm apart")); assert.strictEqual(K.rowsText(await run({ mode: "tangent", targetN: 3 })), null);
        ''')


class RowsPageTest(test_run_history.HistoryPageTest):
    def test_rows_on_every_screen(self):
        page = self.page
        self.assertFalse(page.evaluate("document.getElementById('formulaRows').hidden"))
        page.evaluate(SET, ["placementMode", "rows"])
        self.assertTrue(page.evaluate("document.getElementById('formulaRows').hidden"))
        page.evaluate(SET, ["rExprInput", "this is not used"])
        self.go(shapeSelect="rectangle", widthNum=300, heightNum=200, innerRNum=20, solveModeSelect="fill", maxAttemptsNum=2)
        self.assertIn("36 units", page.inner_text("#runBar"))
        self.assertIn("in rows", self.rows()[0])
        page.evaluate("openResults()")
        self.assertIn("Staggered rows", page.inner_text("[data-panel=formula]"))
        self.assertIn("Staggered rows", page.inner_text("#replayReadout"))
        self.assertIn("Placed in: staggered rows", page.inner_text("[data-place=\"results.summary\"]"))
        self.assertEqual(page.locator("button:has-text('Save formula as text')").count(), 0)
        page.evaluate("FDIP.closePluginModal()")
        want = page.evaluate("FDIP.blueprint.get().hashes.result")
        name, data = self.save()
        page.click("#clearResultsBtn")
        page.evaluate(SET, ["placementMode", "tangent"])
        self.give(name, data)
        self.wait("replayed and checked")
        page.click("#rerunCheckBtn")
        self.wait("Rerun matches")
        page.click("#useSettingsBtn")
        self.assertEqual(page.input_value("#placementMode"), "rows")
        self.assertEqual(page.evaluate("FDIP.blueprint.get().hashes.result"), want)
        self.assertEqual(self.errors, [])

    def test_rows_stand_beside_the_formulas_in_a_sweep_set(self):
        page = self.page
        page.evaluate(SET, ["innerRNum", 30])
        page.evaluate("FDIP.openSweepSet('formula')")
        page.evaluate("() => document.querySelectorAll('#setAxis1 input').forEach((c, i, all) => { c.checked = i === 0 || i === all.length - 1; c.dispatchEvent(new Event('input', { bubbles: true })); })")
        page.fill("#setAttempts", "1")
        page.click("#setStart")
        page.wait_for_function("() => sweepSet && !setWork && setDone() === 2", timeout=60000)
        self.assertIn("In rows", page.inner_text("#setModal"))
        modes = page.evaluate("async () => { const out = []; for (const i of [0, 1]) { const r = FDIP.kernel.importBlueprint(await setStore.get(runKey(sweepSet, i))); out.push(r.blueprint.config.legacy.mode); } return out; }")
        self.assertEqual(modes, ["tangent", "rows"])
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in RowsPageTest.__dict__]:
    setattr(RowsPageTest, _name, None)

if __name__ == "__main__":
    unittest.main()
