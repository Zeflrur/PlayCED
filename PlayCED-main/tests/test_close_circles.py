# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""A few circles in a round container, as close together as they get (contract 63). Judged by the best published values and by plain geometry."""
import json
import os
import unittest

from tests import test_news
from tests._kernel_test_util import ROOT, has_node, run_node_script

with open(os.path.join(ROOT, "data", "circles_in_circle.json"), encoding="utf-8") as f:
    RATIO = json.load(f)["ratio"]
HEAD = "const T = " + json.dumps(RATIO) + r''';
const fit = async (n, more, change) => { const req = K.requestFrom(K.cleanSettings(Object.assign({ solveMode: "fit", targetN: n, r0: 10, R: 100, shape: "circle", rowsToo: true, stepDown: false }, more))); if (change) change(req); return (await K.runPipeline(req).result).blueprint; };
const go = work => work().then(() => process.exit(0), e => { console.error(e); process.exit(1); });
'''


@unittest.skipUnless(has_node(), "Node.js not installed")
class CloseTest(unittest.TestCase):
    def test_a_few_circles_need_hardly_more_room_than_the_best_known(self):
        run_node_script(HEAD + r'''go(async () => { for (const n of [2, 3, 5, 8, 10, 13, 15, 19, 24, 30, 45, 61]) {
          const bp = await fit(n), R = bp.winner.container.params.R, over = R / 10 / T[n - 1] - 1, u = bp.finalUnits; assert.strictEqual(u.length, n); assert(over > -1e-6 && over < (n <= 30 ? 0.004 : 0.03), n + ": " + over);
          for (let i = 0; i < n; i++) { assert(Math.hypot(...u[i].coords) + 10 <= R + 1e-6); for (let j = 0; j < i; j++) assert(Math.hypot(u[i].coords[0] - u[j].coords[0], u[i].coords[1] - u[j].coords[1]) >= 20 - 2e-5, n + ": " + i + " and " + j); } } });''')

    def test_with_a_gap_a_margin_and_an_overlap(self):
        run_node_script(HEAD + r'''go(async () => { for (const [gap, margin] of [[3, 0], [0, 4], [2, 5], [-1, 0]]) {
          const bp = await fit(12, { margin, overlap: { mode: "units", value: -gap } }), R = bp.winner.container.params.R, best = (T[11] - 1) * (20 + gap) / 2 + 10 + margin, s = K.summarizeRun(bp); assert(R / best - 1 < 0.004 && R / best - 1 > -1e-6, [gap, margin, R, best].join(" ")); assert(K.checkLayout(bp).ok); assert.strictEqual(s.close, true); assert.strictEqual(s.rows, "Close together, found by trying"); } });''')

    def test_fill_holds_more_and_never_less(self):
        run_node_script(HEAD + r'''go(async () => { let more = 0; for (const R of [21, 27.1, 38, 43, 50, 60, 66, 70, 74, 82, 90, 140]) {
          const fill = async close => (await fit(1, { solveMode: "fill", attempts: 4, R }, req => { assert.strictEqual(req.config.legacy.rowsToo.rowsClose, true); if (!close) delete req.config.legacy.rowsToo.rowsClose; })).finalUnits.length, a = await fill(false), b = await fill(true); assert(b >= a, R + ": " + a + " " + b); more += b - a; }
          assert(more >= 6, "more: " + more); });''')

    def test_the_same_places_each_time_and_older_runs_as_they_were(self):
        run_node_script(HEAD + r'''go(async () => { const one = await fit(17), two = await fit(17); assert.strictEqual(one.hashes.result, two.hashes.result); assert.strictEqual(K.verifyBlueprint(one, { mode: "recompute", allowSeedCode: true }).ok, true);
          const table = K.attemptTable(one); assert(table.find(a => a.winner).close && table.some(a => !a.close));
          const old = await fit(5, {}, req => { delete req.config.legacy.rowsToo.rowsClose; }); assert(old.winner.container.params.R / 10 / T[4] > 1.1, "a run saved before 0.8.12.0 does not know this way"); assert.strictEqual(K.verifyBlueprint(old, { mode: "recompute", allowSeedCode: true }).ok, true); assert(!K.summarizeRun(old).close);
          for (const more of [{ shape: "square" }, { rowsToo: false }]) { const s = K.requestFrom(K.cleanSettings(Object.assign({ solveMode: "fit", targetN: 5, r0: 10, R: 100, shape: "circle", rowsToo: true }, more))); assert(!(s.config.legacy.rowsToo || {}).rowsClose, JSON.stringify(more)); } });''')


class ClosePageTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))
    setUp, tearDown = test_news.NewsPageTest.setUp, test_news.NewsPageTest.tearDown

    def test_the_screens_say_how_it_was_found(self):
        page = self.page
        page.goto(self.root + "/")
        page.wait_for_function("() => window.FDIP && FDIP.setSettings && document.querySelector('[data-opens=results]')")
        page.evaluate("FDIP.setSettings({ solveMode: 'fit', shape: 'circle', unit: 'circle', r0: 16, targetN: 5, rowsToo: true })")
        self.assertEqual(page.evaluate("['circle', 'square'].map(unit => !!FDIP.kernel.requestFrom(FDIP.kernel.cleanSettings({ unit, solveMode: 'fit', targetN: 5, r0: 10, R: 100, shape: 'circle', rowsToo: true })).config.legacy.rowsToo.rowsClose)"), [True, False], "for circles only")
        page.click("#toggleRunBtn")
        page.wait_for_function("() => !running && FDIP.getLeader() && FDIP.getLeader().units.length")
        self.assertIn("Pushed close together they did better", page.inner_text("#promptSummaryText"))
        self.assertLess(page.evaluate("FDIP.getLeader().rEff"), 43.4)
        page.evaluate("FDIP.openResults()")
        page.wait_for_selector("text=Close together, found by trying.")
        self.assertIn("The best try did better than rows and the formula", page.inner_text("#pluginModalBody"))
        self.assertIn("close together, found by trying", page.inner_text("#pluginModalBody"))
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
