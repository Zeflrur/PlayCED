# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Comparing two runs: what differs in the settings, the results and the units, from code and on screen."""
import json
import unittest

from tests import test_saved_runs
from tests._kernel_test_util import has_node, run_node_script

SETUP = r'''
const legacy = o => Object.assign({ R: 80, r0: 8, mode: "tangent", bounded: true, topSeedCheck: true, stepDown: true,
  rExpr: "r_step * sqrt(n + offset)", tExpr: "n * tau / (phi ** 2) + offset * tau", rStep: 16, offset: 0 }, o || {});
const run = (cfg, leg) => K.runPipeline({ solverMode: "manual", stack: "legacy", container: K.containerFor("circle", (leg || {}).R || 80, null),
  config: Object.assign({ targetN: 30, maxSteps: 300, totalAttempts: 1, legacy: legacy(leg) }, cfg || {}) }).result.then(r => r.blueprint);
const metric = (d, k) => d.metrics.find(m => m.key === k);
'''


def node(body):
    run_node_script(SETUP + "(async () => {" + body + "})().catch(e => { console.error(e); process.exit(1); });")


@unittest.skipUnless(has_node(), "Node.js not installed")
class DiffTest(unittest.TestCase):
    def test_a_run_does_not_differ_from_itself(self):
        node(r'''
          const a = await run(), b = JSON.parse(K.exportBlueprint(a)), d = K.diffBlueprints(a, b);
          assert.deepStrictEqual([d.same, d.recipe, d.firstStep, d.stepsCompared], [{ recipe: true, result: true }, [], null, true]);
          assert.deepStrictEqual([d.units.moved, d.units.changed, d.units.onlyA, d.units.onlyB, d.units.same], [[], [], [], [], 30]);
          assert.strictEqual(d.units.fillers.same, d.units.fillers.a); assert.ok(d.metrics.every(m => m.delta === 0)); assert.ok(d.effectiveFit.every(m => m.delta === 0));
        ''')

    def test_more_units_and_a_changed_setting(self):
        node(r'''
          const a = await run({ targetN: 20 }), b = await run({ targetN: 26 }), d = K.diffBlueprints(a, b), back = K.diffBlueprints(b, a);
          assert.deepStrictEqual(d.recipe, [{ path: "config.count", a: 20, b: 26 }]);
          assert.strictEqual(d.units.same, 20); assert.deepStrictEqual(d.units.onlyB.map(u => u.n), [20, 21, 22, 23, 24, 25]); assert.deepStrictEqual(d.units.onlyA, []);
          assert.deepStrictEqual([metric(d, "fullSizeUnits").delta, metric(back, "fullSizeUnits").delta], [6, -6]);
          assert.strictEqual(d.firstStep.n, 20); assert.strictEqual(d.firstStep.a.outcome, "not reached"); assert.strictEqual(d.firstStep.b.outcome, "placed");
        ''')

    def test_units_are_matched_by_step_not_by_position(self):
        node(r'''
          const a = await run({}, { stepDown: false }), b = JSON.parse(K.exportBlueprint(a));
          b.finalUnits.splice(5, 1); b.unitMeta.splice(5, 1); b.finalUnits.reverse(); b.finalUnits[0].coords[0] += 2; b.finalUnits[1].params.r = 9;
          const d = K.diffBlueprints(a, b);
          assert.deepStrictEqual([d.units.onlyA.map(u => u.n), d.units.onlyB, d.units.same], [[5], [], 27]);
          assert.deepStrictEqual(d.units.moved.map(u => [u.n, +u.dist.toFixed(9)]), [[29, 2]]);
          assert.deepStrictEqual(d.units.changed.map(u => [u.n, u.a.r, u.b.r]), [[28, 8, 9]]);
        ''')

    def test_an_added_stage_is_one_difference(self):
        node(r'''
          const a = await run(); K.registerStage("adjust", () => ({ schemaVersion: 1, ops: [] }), { id: "extra", scope: "settle", order: 5, params: () => ({ k: 1 }) });
          const b = await run({}, { settlePlugins: true }), paths = K.diffBlueprints(a, b).recipe.map(x => x.path);
          assert.deepStrictEqual(paths, ["config.legacy.settlePlugins", "constraintStack.adjust:extra", "constraintStack.adjust:legacy_interstitial#2"]);
        ''')

    def test_missing_steps_different_dimensions_and_bad_files(self):
        node(r'''
          const a = await run(), none = JSON.parse(K.exportBlueprint(a, { includeEvents: false })), d = K.diffBlueprints(a, none);
          assert.deepStrictEqual([d.stepsCompared, d.firstStep, d.same.result], [false, null, true]);
          const nd = JSON.parse(K.exportBlueprint(a)); nd.finalUnits.forEach(u => u.coords.push(0));
          assert.ok(K.diffBlueprints(a, nd).units.moved.every(u => u.dist === null));
          assert.throws(() => K.diffBlueprints(a, {}), /cannot compare/);
          const F = window.FDIP.blueprint; assert.strictEqual(F.fold(a).attempts.get(1).unitsHash, a.attempts[0].unitsHash);
          const mid = a.eventLog.events.filter(e => e.type === "step.commit")[9]; assert.strictEqual(F.fold(a, mid.seq).units.length, 11);
          assert.strictEqual(F.effectiveFit(a).samples.length, a.effectiveFit.samples.length);
        ''')


class ComparePageTest(test_saved_runs.SavedRunPageTest):
    def text(self):
        return self.page.inner_text("#compareBody")

    def test_two_sweeps_and_a_file_can_be_compared(self):
        page = self.page
        self.assertFalse(page.locator("#compareRunBtn").is_visible())
        self.sweep(innerRNum=20, targetNNum=20, maxAttemptsNum=2)
        page.click("#compareRunBtn")
        self.assertIn("no earlier run", page.inner_text("#compareStatus"))
        self.assertTrue(page.is_disabled("#comparePrev"))
        page.click("#compareClose")
        name, data = self.save()
        first = page.evaluate("FDIP.blueprint.get().hashes.result")
        page.evaluate("() => FDIP.kernel.clearLastBlueprint()")
        self.sweep(targetNNum=24)
        page.click("#compareRunBtn")
        said = self.text()
        for words in ("Target units\t20\t24", "Full-size units\t20\t24\t+4", "The winners part ways at step"):
            self.assertIn(words, said)
        self.assertEqual(page.locator("#compareBody canvas").count(), 1)
        page.set_input_files("#compareFileInput", {"name": name, "mimeType": "application/json", "buffer": data})
        page.wait_for_function("n => document.getElementById('compareBody').textContent.includes(n)", arg=name)
        self.assertIn("Target units\t20\t24", self.text())
        self.assertNotEqual(page.evaluate("FDIP.blueprint.get().hashes.result"), first, "the run on screen stays")
        page.set_input_files("#compareFileInput", {"name": "bad.json", "mimeType": "application/json", "buffer": b"hello"})
        page.wait_for_function("document.getElementById('compareStatus').textContent.includes('not readable JSON')")
        evil = json.loads(data)
        evil["config"]["legacy"]["rExpr"] = "<img src=x onerror='window.ran = 1'>"
        page.set_input_files("#compareFileInput", {"name": "evil.json", "mimeType": "application/json", "buffer": json.dumps(evil).encode()})
        page.wait_for_function("document.getElementById('compareStatus').textContent.includes('fails its own check')")
        self.assertIn("<img src=x", self.text())
        self.assertEqual(page.evaluate("[document.querySelectorAll('#compareBody img').length, window.ran || 0]"), [0, 0])
        self.assertEqual(self.errors, [])

    def test_the_same_sweep_twice_is_identical_and_the_hook_gets_a_frozen_record(self):
        page = self.page
        page.evaluate("""() => { window.got = []; FDIP.onRunComplete(bp => got.push(bp), "t"); FDIP.onRunComplete(bp => { got.push(bp); bp.config.count = 1; bp.finalUnits[0].coords[0] = 5; }, "t"); }""")
        for _ in range(2):
            page.evaluate("() => FDIP.kernel.clearLastBlueprint()")
            self.sweep(innerRNum=20, targetNNum=15, maxAttemptsNum=1)
        self.assertEqual(page.evaluate("[got.length, Object.isFrozen(got[1].finalUnits[0].coords), got[1].config.count, got[1].hashes.result === FDIP.blueprint.get().hashes.result]"), [2, True, 15, True])
        page.click("#compareRunBtn")
        self.assertIn("The two runs are identical", self.text())
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(test_saved_runs.SavedRunPageTest) if n.startswith("test_")]:
    setattr(ComparePageTest, _name, None)


if __name__ == "__main__":
    unittest.main()
