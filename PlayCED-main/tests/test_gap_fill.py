# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The gap fill runs again after the last force, and Fill mode has one rule for its winner."""
import unittest

from tests._kernel_test_util import has_node, run_node_script
from tests.test_saved_runs import SavedRunPageTest, SET

SETUP = r'''
const legacy = o => Object.assign({ R: 80, r0: 12, mode: "tangent", bounded: true, topSeedCheck: true, stepDown: true, settlePlugins: true,
  rExpr: "r_step * sqrt(n + offset)", tExpr: "n * tau / (phi ** 2) + offset * tau", rStep: 24, offset: 0 }, o || {});
const run = (l, stack) => K.runPipeline({ solverMode: "manual", stack: stack || "legacy", container: K.containerFor("circle", 80, null),
  config: { targetN: 14, maxSteps: 300, totalAttempts: 1, legacy: legacy(l) } }).result.then(r => r.blueprint);
const force = (id, order, k) => K.registerStage("adjust", (view, ctx) => ({ schemaVersion: 1, ops: view.recent(view.count).filter(i => view.meta(i).gen)
  .map(i => ({ op: "update", id: i, set: { coords: view.unit(i).coords.map(v => v * k) } })) }), { id, scope: "settle", order, params: () => ({}) });
const settles = bp => bp.eventLog.events.filter(e => e.type === "settle.patch").map(e => e.data.id);
const F = "legacy_interstitial";
'''


def node(body):
    run_node_script(SETUP + "(async () => {" + body + "})().catch(e => { console.error(e); process.exit(1); });")


@unittest.skipUnless(has_node(), "Node.js not installed")
class GapFillOrderTest(unittest.TestCase):
    def test_the_fill_runs_once_more_after_the_last_force(self):
        node(r'''
          const order = l => K.legacyStack(legacy(l)).adjust.slice(1);
          assert.deepStrictEqual(order(), [F]);
          force("late", 80, 1); force("early", 20, 1);
          assert.deepStrictEqual(order(), [F, "early", "late", F]);
          assert.deepStrictEqual(order({ fillAfter: "each" }), [F, "early", F, "late", F]);
          assert.deepStrictEqual(order({ stepDown: false }), ["early", "late"]);
          assert.deepStrictEqual(order({ settlePlugins: false }), [F]);
        ''')

    def test_an_older_run_keeps_its_own_order(self):
        node(r'''
          force("shrink", 70, 0.4);              // pulls the small fillers inward, on top of others: only the record matters here
          const old = { seed: ["legacy_seed"], propose: ["legacy_propose"], adjust: ["legacy_circle_snap", F, "shrink"], validate: ["legacy_breach"], finalize: [] };
          const a = await run({}, old), b = await run({});
          assert.deepStrictEqual(settles(a), [F, "shrink"]); assert.deepStrictEqual(settles(b), [F, "shrink", F]);
          assert.ok(b.finalUnits.length > a.finalUnits.length);
          const rerun = bp => { const v = K.verifyBlueprint(bp, { mode: "recompute", allowSeedCode: true }); return [v.ok, v.firstMismatch && v.firstMismatch.reason]; };
          assert.deepStrictEqual(rerun(a), rerun(b));
          K.registerStage("adjust", () => ({ schemaVersion: 1, ops: [] }), { id: "shrink", scope: "settle", order: 70, params: () => ({}) });
          const c = await run({}, old), d = await run({});
          for (const bp of [c, d]) assert.deepStrictEqual(rerun(JSON.parse(K.exportBlueprint(bp))), [true, null]);
        ''')

    def test_fill_mode_counts_full_size_units_first(self):
        node(r'''
          const metas = (full, small) => Array.from({ length: full + small }, (_, i) => ({ id: i, role: i < full ? "proposed" : "filler" }));
          const w = K.getSolverMode("fill").selectWinner([{ index: 1, count: 454, eta: 0.76, unitMeta: metas(38, 416) },
            { index: 2, count: 364, eta: 0.77, unitMeta: metas(41, 323) }, { index: 3, count: 300, eta: 0.78, unitMeta: metas(41, 259) }]);
          assert.strictEqual(w.winnerId, 3); assert.deepStrictEqual(w.ranking.map(r => r.attemptId), [3, 2, 1]);
        ''')


class GapFillPageTest(SavedRunPageTest):
    """Uses the page helpers of the saved-run tests, not their tests."""
    def test_screen_and_saved_run_agree_and_gaps_are_filled(self):
        page = self.page
        for mode in ("fill", "manual"):
            self.sweep(solveModeSelect=mode, innerRNum=20, targetNNum=25, maxAttemptsNum=4)
            self.assertEqual(page.evaluate("sessions[0].id"), page.evaluate("FDIP.blueprint.get().winner.attemptIndex"), mode)
            log = "FDIP.blueprint.get().eventLog.events.filter(e => e.type === 'settle.patch' && e.attempt === 1).map(e => e.data.id)"
            self.assertEqual(page.evaluate(log), ["legacy_interstitial", "tc_clump_settle", "legacy_interstitial"])
            self.assertIs(page.evaluate("FDIP.blueprint.verify().ok"), True)
            page.evaluate("() => clearResults()")
        page.evaluate(SET, ["fillEachCheck", True])
        self.sweep(maxAttemptsNum=1)
        self.assertEqual(page.evaluate("FDIP.blueprint.get().config.legacy.fillAfter"), "each")
        self.assertIs(page.evaluate("FDIP.blueprint.verify(undefined, { mode: 'recompute' }).ok"), True)
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(SavedRunPageTest) if n.startswith("test_")]:
    setattr(GapFillPageTest, _name, None)
del SavedRunPageTest


if __name__ == "__main__":
    unittest.main()
