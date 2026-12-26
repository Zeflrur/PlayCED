# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""What the second outside review (Claude Sonnet 5.6 on 0.7.0.0) found: each finding, and each break its tests let through."""
import csv
import io
import json
import socket
import threading
import unittest
import urllib.request
import zipfile

import fdip_host
import fdip_launcher
import fdip_sandbox

from tests import test_saved_runs, test_sweep_sets
from tests._kernel_test_util import has_node

node = test_saved_runs.node


@unittest.skipUnless(has_node(), "Node.js not installed")
class EngineTest(unittest.TestCase):
    def test_an_attempt_that_leaves_the_boundary_is_finished_like_any_other(self):
        node(r'''
          const box = K.containerFor("square", 80, [[-80, -80], [80, -80], [80, 80], [-80, 80]]);
          const raw = legacy({ mode: "raw", r0: 12, rStep: 24 }), bp = await run({ targetN: 200, legacy: raw }, box), s = K.summarizeRun(bp);
          assert.ok(s.steps.placed + s.steps.skipped < 200, "it ended at the boundary"); assert.ok(s.units.fillers > 20, JSON.stringify(s));
          assert.strictEqual(K.verifyBlueprint(bp, { mode: "recompute" }).ok, true);
          // the page steps a runner itself and hands it in: the same layouts
          const cfg = Object.assign({ targetN: 200, maxSteps: 300, totalAttempts: 1, legacy: raw });
          const r = K.createAttemptRunner({ stack: "legacy", container: box, config: cfg }); r.seed(); while (r.step().outcome !== "terminal"); r.finish();
          assert.strictEqual(r.finalize().unitsHash, bp.attempts[0].unitsHash);''')

    def test_no_unit_is_placed_where_none_fits(self):
        node(r'''
          for (const box of [K.containerFor("circle", 10, null), K.containerFor("custom", 80, [[30, 30], [34, 30], [34, 34], [30, 34]])]) {
            const bp = await run({ legacy: legacy({ r0: 20, rStep: 40, R: 10, stepDown: false }) }, box);
            assert.strictEqual(bp.finalUnits.length, 0); assert.strictEqual(K.checkLayout(bp).ok, true); assert.strictEqual(K.verifyBlueprint(bp).ok, true);
          }
          // a shape that leaves the middle out still gets its first unit
          const off = await run({ targetN: 1 }, K.containerFor("custom", 80, [[30, 30], [70, 30], [70, 70], [30, 70]]));
          assert.ok(off.finalUnits.length >= 1); assert.strictEqual(K.checkLayout(off).ok, true);
          const one = await K.runPipeline({ solverMode: "fit", stack: "legacy", container: K.containerFor("circle", 5, null), config: { targetN: 1, maxSteps: 50, legacy: legacy({ r0: 20, rStep: 40, R: 5, stepDown: false }) } }).result;
          const v = K.checkLayout(one.blueprint), R = one.blueprint.winner.container.params.R;
          assert.strictEqual(one.blueprint.finalUnits.length, 1); assert.strictEqual(v.ok, true, JSON.stringify(v)); assert.ok(R >= 20 && R < 20.5, String(R));''')

    def test_only_a_number_from_a_formula_is_a_position(self):
        node(r'''
          for (const bad of ["null", "true", "''", "[]", "'5'", "0/0"]) for (const key of ["rExpr", "tExpr"]) {
            let bp; try { bp = await run({ totalAttempts: 1, targetN: 5, maxSteps: 20, legacy: legacy({ [key]: bad, stepDown: false }) }); } catch (e) { continue; }       // refused outright: just as good
            const halted = bp.attempts[0].status === "halted", s = K.summarizeRun(bp);
            assert.ok(halted || (s.steps.placed === 0 && s.steps.unusable === 20), key + " " + bad + " " + JSON.stringify(s && s.steps));
          }
          const fine = K.summarizeRun(await run()); assert.strictEqual(fine.steps.unusable, 0); assert.ok(fine.steps.placed >= 20);''')

    def test_a_stage_says_how_much_overlap_it_may_leave(self):
        node(r'''
          const press = (view) => { const [a, b] = [0, 1].map(id => view.unit(id)), d = Math.hypot(a.coords[0] - b.coords[0], a.coords[1] - b.coords[1]);
            return { schemaVersion: 1, ops: [{ op: "update", id: b.id, set: { coords: b.coords.map((v, i) => a.coords[i] + (v - a.coords[i]) * (14 / d)) } }] }; };
          const go = async allows => { K.registerStage("adjust", press, { id: "press", scope: "settle", order: 50, params: () => ({ by: 2 }), allows }); const bp = await run({ targetN: 4, validateSettle: false, legacy: legacy({ settlePlugins: true, stepDown: false }) }); return bp; };
          const none = await go(undefined), open_ = await go((p, l) => { assert.strictEqual(p.by, 2); assert.strictEqual(l.r0, 8); return { pair: 2.1 }; });
          const e = open_.constraintStack.find(x => x.id === "press");
          assert.deepStrictEqual(e.allows, { pair: 2.1, filler: 0 });
          assert.deepStrictEqual([K.checkLayout(open_).ok, K.summarizeRun(open_).overlapAllowed, K.verifyBlueprint(open_).ok, K.verifyBlueprint(open_, { mode: "recompute" }).ok], [true, true, true, true]);
          assert.strictEqual(none.constraintStack.find(x => x.id === "press").allows, undefined);
          for (const odd of [() => { throw new Error("no"); }, () => null, () => ({ pair: -5 }), () => ({ pair: Infinity }), () => "all"]) assert.strictEqual((await go(odd)).constraintStack.find(x => x.id === "press").allows, undefined);
          assert.strictEqual(K.checkLayout(none).ok, false); assert.strictEqual(K.verifyBlueprint(none).firstMismatch.reason, "OVERLAP");
          assert.throws(() => K.registerStage("adjust", press, { id: "press", scope: "settle", allows: 3 }), /allows must be/);
          open_.constraintStack.find(x => x.id === "press").allows.pair = 9; assert.strictEqual(K.verifyBlueprint(open_).firstMismatch.path, "hashes.recipe", "the allowance is part of the recipe");''')

    def test_a_file_cannot_state_other_numbers_than_its_layout_gives(self):
        node(r'''
          const bp = await run(), copy = () => open(K.exportBlueprint(bp)), check = (path, change, events) => {
            const c = copy(); change(c); if (events === false) { c.eventLog = { embedded: false, count: 0, level: "minimal", complete: false }; }
            rehash(c); if (events === false) c.hashes.eventLog = null;
            const v = K.verifyBlueprint(c); assert.strictEqual(v.ok, false, path + " " + JSON.stringify(v)); assert.ok(String(v.firstMismatch.reason || v.firstMismatch.path).indexOf(path) >= 0, path + " " + JSON.stringify(v.firstMismatch)); };
          for (const events of [true, false]) {
            check("OUTSIDE_CONTAINER", c => { c.finalUnits[0].coords = [79, 0]; }, events);
            check("OVERLAP", c => { c.finalUnits[1].coords = c.finalUnits[0].coords.slice(); }, events);
            check("metrics.core.density", c => { c.metrics.core.density += 0.01; }, events);
            check("metrics.core.placed", c => { c.metrics.core.placed += 5; }, events);
            check("metrics.core.requested", c => { c.metrics.core.requested = 1; }, events);
            check("metrics.core.freeMeasure", c => { c.metrics.core.freeMeasure *= 2; }, events);
            check("metrics.core.rEff", c => { c.metrics.core.rEff = 3; }, events);
          }
          check("attempts.unitsHash", c => { const a = c.attempts.find(x => x.index !== c.winner.attemptIndex); a.unitsHash = "0".repeat(16); });
          check("attempts.metrics.eta", c => { const a = c.attempts.find(x => x.index !== c.winner.attemptIndex); a.metrics.eta = 0.99; });''')

    def test_the_winner_is_picked_again_when_a_file_is_opened(self):
        node(r'''
          const bp = await run({ totalAttempts: 4, jitter: 0.18, targetN: 80, legacy: legacy({ r0: 12, rStep: 24 }) }), won = bp.winner.attemptIndex, etas = bp.attempts.map(a => a.metrics.eta);
          assert.ok(new Set(etas).size > 1, etas.join());
          const other = bp.attempts.find(a => a.metrics.eta < Math.max(...etas) - 1e-6), folded = K.foldEventLog(bp.eventLog).attempts.get(other.index);
          const swap = c => {                       // a complete forgery: every record of the file names the other attempt
            const res = folded.units; c.finalUnits = JSON.parse(JSON.stringify(res)); c.unitMeta = JSON.parse(JSON.stringify(folded.metas)); c.skipped = [];
            c.winner = Object.assign({}, c.winner, { attemptIndex: other.index, key: [other.metrics.eta], container: other.spec.container });
            Object.assign(c.metrics.core, { density: other.metrics.eta, placed: res.length, rEff: other.metrics.rEff });
            c.eventLog.events.forEach(e => { if (e.type === "select.winner") e.data = { attemptIndex: other.index, key: [other.metrics.eta] }; });
            return rehash(c); };
          let v = K.verifyBlueprint(swap(open(K.exportBlueprint(bp))));
          assert.strictEqual(v.ok, false); assert.strictEqual(v.firstMismatch.path, "winner"); assert.strictEqual(v.firstMismatch.actual, won);
          const only = open(K.exportBlueprint(bp)); swap(only); only.eventLog.attempts = [other.index]; only.eventLog.events = only.eventLog.events.filter(e => e.attempt === null || e.attempt === other.index); rehash(only);
          v = K.verifyBlueprint(only); assert.strictEqual(v.ok, false); assert.strictEqual(v.firstMismatch.path, "winner", JSON.stringify(v));
          for (const mode of ["fill", "fit"]) { const b = (await K.runPipeline({ solverMode: mode, stack: "legacy", container: K.containerFor("circle", 80, null), config: { targetN: 12, maxSteps: 300, totalAttempts: 3, legacy: legacy() } }).result).blueprint;
            assert.strictEqual(K.verifyBlueprint(b).ok, true, mode + JSON.stringify(K.verifyBlueprint(b))); assert.strictEqual(K.verifyBlueprint(b, { mode: "recompute" }).ok, true, mode); assert.strictEqual(K.verifyBlueprint(open(K.exportBlueprint(b, { attempts: "winner" }))).ok, true, mode); }
          const same = await run({ totalAttempts: 3, jitter: 0 }); assert.strictEqual(same.winner.attemptIndex, 1, "ties go to the first"); assert.strictEqual(K.verifyBlueprint(same).ok, true);''')

    def test_compare_looks_at_the_runs_and_not_at_what_they_say_of_themselves(self):
        node(r'''
          const a = await run({ totalAttempts: 1 }), c = change => { const b = open(K.exportBlueprint(a)); change(b); return K.diffBlueprints(a, b); };
          assert.deepStrictEqual(c(() => {}).same, { recipe: true, result: true });
          let d = c(b => { b.finalUnits[3].coords[0] += 1; }); assert.deepStrictEqual(d.same, { recipe: true, result: false }); assert.strictEqual(d.units.moved.length, 1);
          d = c(b => { b.config.legacy.r0 = 9; }); assert.deepStrictEqual(d.same, { recipe: false, result: true });
          const step = b => b.eventLog.events.filter(e => e.type === "step.commit")[4].data;
          d = c(b => { step(b).unit.coords[0] += 1; }); assert.strictEqual(d.firstStep.n, step(a).n);
          d = c(b => { step(b).unit.params.r = 3; }); assert.strictEqual(d.firstStep.n, step(a).n);
          d = c(b => { step(b).unit.shape = "square"; }); assert.strictEqual(d.firstStep.n, step(a).n);''')


class ServerTest(unittest.TestCase):
    def test_a_silent_connection_holds_nobody_up_and_no_page_may_frame_ours(self):
        for module, handler in ((fdip_host, "ModularHandler"), (fdip_launcher, "LauncherHandler"), (fdip_sandbox, "SandboxHandler")):
            with self.subTest(module.__name__), module.LocalServer(("127.0.0.1", 0), getattr(module, handler)) as httpd:
                threading.Thread(target=httpd.serve_forever, daemon=True).start()
                port = httpd.server_address[1]
                silent = [socket.create_connection(("127.0.0.1", port)) for _ in range(3)]
                with urllib.request.urlopen("http://127.0.0.1:%d/" % port, timeout=5) as r:
                    self.assertEqual((r.status, r.headers["X-Frame-Options"], r.headers["X-Content-Type-Options"]), (200, "SAMEORIGIN" if module is fdip_host else "DENY", "nosniff"))
                for s in silent:
                    s.close()
                httpd.shutdown()


@unittest.skipUnless(has_node(), "Node.js not installed")
class SettingsTest(unittest.TestCase):
    def test_settings_are_plain_data_with_one_table_of_what_they_may_be(self):
        node(r'''
          const s = K.cleanSettings({}), plain = x => JSON.parse(JSON.stringify(x));
          assert.deepStrictEqual(plain(s), s); assert.deepStrictEqual(K.checkSettings(s), []); assert.deepStrictEqual(K.cleanSettings(s), s);
          for (const d of K.SETTINGS) {
            assert.ok(d.label && ["number", "whole", "choice", "switch", "formula", "points", "zones", "names", "map"].includes(d.kind), d.key);
            const g = K.settingValue(d, d.start); assert.ok(g.ok || d.kind === "points", d.key); assert.deepStrictEqual(K.getSetting(s, d.key), g.value);
            for (const odd of [undefined, NaN, Infinity, "\u0000", Symbol.iterator]) if (d.kind !== "formula") assert.strictEqual(K.settingValue(d, odd).ok, false, d.key);
          }
          // odd values never reach the engine, and nothing is shared with the caller
          const mine = { r0: -3, targetN: 7.9, shape: "blob", overlap: { mode: "ratio", value: 0.1 }, polygon: [[0, 0], [1, 0], [0, 1]], extra: 1 }, c = K.cleanSettings(mine);
          assert.deepStrictEqual([c.r0, c.targetN, c.shape, c.overlap.value, c.extra], [16, 7, "circle", 0.1, undefined]); c.polygon[0][0] = 9; assert.strictEqual(mine.polygon[0][0], 0);
          assert.throws(() => K.putSetting({}, "nope", 1), /no setting called/);
          assert.deepStrictEqual(K.checkSettings(Object.assign({}, s, { r0: null, R: 0, targetN: 0, rExpr: " " })).map(x => x.key), ["targetN", "r0", "R", "rExpr"]);
          assert.deepStrictEqual(K.checkSettings(Object.assign({}, s, { R: 0, solveMode: "fit" })), []); assert.deepStrictEqual(K.checkSettings(Object.assign({}, s, { targetN: 0, solveMode: "fill" })), []);
          // the same settings are the same run, from any screen
          const small = Object.assign({}, s, { R: 80, targetN: 20, attempts: 2, forces: [] }), a = (await K.runPipeline(K.requestFrom(small)).result).blueprint, b = (await K.runPipeline(K.requestFrom(plain(small))).result).blueprint;
          assert.strictEqual(a.hashes.result, b.hashes.result); assert.strictEqual(a.config.count, 20); assert.strictEqual(K.verifyBlueprint(a, { mode: "recompute" }).ok, true);''')

    def test_an_undefined_distance_is_named_also_when_units_snap(self):
        node(r'''
          for (const mode of ["tangent", "raw"]) {
            const g = Object.assign({}, K.makeDefaultCircleGeometry(), { id: "undef_" + mode, clearance: () => NaN, isSeparated: () => true });
            const r = K.runAttemptSync({ solverMode: "manual", stack: "legacy", geometry: g, config: { targetN: 6, maxSteps: 12, legacy: legacy({ mode, topSeedCheck: false, stepDown: false }) } },
              { label: "a", container: K.containerFor("circle", 80, null), countLimit: 6, overrides: { index: 1, offset: 0 } }, 1);
            assert.ok(r.skippedSteps.length && r.skippedSteps.every(s => s.code === "DISTANCE_UNDEFINED"), mode + JSON.stringify(r.skippedSteps));
          }''')


class PageTest(test_sweep_sets.SweepSetPageTest):
    """The findings on the page and in sweep sets. The inherited tests run in their own file."""

    def clumping(self, **fields):
        page = self.page
        page.evaluate("() => { document.querySelector('#pluginToolbar [data-fdip-label=\"Tolerance & Clumping\"]').click(); }")
        page.wait_for_selector("#tcClumpRange")
        page.wait_for_timeout(60)
        self.fields(**fields)
        page.evaluate("() => FDIP.closePluginModal()")

    def old_run(self, extra):
        """The settings of a run from before 0.7.25.0, when this window made a gap of its own after placing."""
        self.page.evaluate("v => { const c = forceControls.get('tc_clump_settle'); c.setParams(Object.assign(c.params(), { tolerance: v })); }", extra)

    def test_overlap_from_the_clumping_plugin_is_judged_by_what_it_was_set_to(self):
        self.old_run(0.2)
        for shape in ("circle", "square"):
            self.sweep(innerRNum=20, targetNNum=30, maxAttemptsNum=1, shapeSelect=shape)
            got = self.page.evaluate("""() => { const K = FDIP.kernel, b = FDIP.blueprint.get(), e = b.constraintStack.find(e => e.id === 'tc_clump_settle'), at = b.finalUnits.filter(u => u.params.r === 20).map(u => u.coords);
              let near = 99; at.forEach((p, i) => at.slice(i + 1).forEach(q => { near = Math.min(near, Math.hypot(p[0] - q[0], p[1] - q[1])); }));
              return [K.checkLayout(b).ok, K.verifyBlueprint(b).ok, K.summarizeRun(b).overlapAllowed, near < 39, e.allows.pair < 4.1]; }""")
            self.assertEqual(got, [True] * 5, shape)
        self.assertFalse(self.page.locator("#askBar").is_visible())
        self.assertEqual(self.errors, [])

    def test_a_gap_that_could_not_be_made_is_said_and_can_be_had_another_way(self):
        page = self.page
        self.old_run(-0.5)
        self.sweep(innerRNum=20, targetNNum=30, maxAttemptsNum=1)
        page.wait_for_selector("#askBar", state="visible")
        self.assertIn("could not be made", page.inner_text("#askText"))
        page.click("#askActions button:has-text('Place with this gap')")
        page.wait_for_function("FDIP.blueprint.get() && FDIP.blueprint.get().config.tolerance === 10 && !running", timeout=60000)
        near = page.evaluate("""() => { const U = FDIP.blueprint.get().finalUnits.filter(u => u.params.r === 20).map(u => u.coords); let m = 1e9;
          U.forEach((p, i) => U.slice(i + 1).forEach(q => { m = Math.min(m, Math.hypot(p[0] - q[0], p[1] - q[1]) - 40); })); return m; }""")
        self.assertGreater(near, 9.9)
        self.assertEqual(self.errors, [])

    def test_changing_a_control_while_it_runs_changes_nothing_in_the_run(self):
        page = self.page
        for control, value in (("placementMode", "raw"), ("stepDownCheck", False), ("thetaExprInput", "n * 0.3"), ("strictOverlap", False)):
            with self.subTest(control):
                page.evaluate("() => { clearResults(); FDIP.kernel.clearLastBlueprint(); }")
                self.fields(placementMode="tangent", stepDownCheck=True, thetaExprInput="n * tau / (phi ** 2) + offset * tau", strictOverlap=True, innerRNum=16, targetNNum=40, maxAttemptsNum=4, hardwarePreset="mobile")
                asked = page.evaluate("JSON.stringify(FDIP.getSettings())")
                page.click("#toggleRunBtn")
                page.wait_for_function("running && sessions.length >= 2")
                self.fields(**{control: value})
                page.wait_for_function("FDIP.blueprint.get() !== null && !running", timeout=90000)
                self.assertTrue(page.evaluate("FDIP.kernel.verifyBlueprint(FDIP.blueprint.get(), { mode: 'recompute' }).ok"))
                self.assertEqual(page.evaluate("async s => (await FDIP.kernel.runPipeline(Object.assign(FDIP.kernel.requestFrom(JSON.parse(s)), { background: true })).result).blueprint.attempts.map(a => a.unitsHash).join()", asked),
                                 page.evaluate("FDIP.blueprint.get().attempts.map(a => a.unitsHash).join()"))
                self.assertIn("Settings changed", page.inner_text("#staleNote"))
        self.assertEqual(self.errors, [])

    def test_settings_can_be_read_and_set_as_data(self):
        page = self.page
        want = {"targetN": 21, "r0": 11.5, "R": 90, "shape": "hexagon", "bounded": True, "overlap.mode": "units", "overlap.value": -1.5, "mode": "raw", "rExpr": "r_step * n", "tExpr": "n", "topSeedCheck": False,
                "stepDown": False, "attempts": 3, "jitter": 0.2, "maxSteps": 1200, "offset": 0.4}
        got = page.evaluate("w => { FDIP.setSettings(w); const s = FDIP.getSettings(); return Object.fromEntries(Object.keys(w).map(k => [k, FDIP.kernel.getSetting(s, k)])); }", want)
        self.assertEqual(got, want)
        page.click("#toggleRunBtn")
        page.wait_for_function("FDIP.blueprint.get() !== null && !running", timeout=60000)
        self.assertEqual(page.evaluate("FDIP.blueprint.get().attempts.map(a => +a.spec.overrides.offset.toFixed(6))"), [0.4, 0.6, 0.8])
        for bad in ({"r0": 5, "targetN": 0}, {"r0": 5, "nope": 1}, {"r0": 5, "maxSteps": 77}):
            self.assertTrue(page.evaluate("b => { try { FDIP.setSettings(b); return false; } catch (e) { return FDIP.getSettings().r0 === 11.5; } }", bad), bad)
        self.assertEqual(self.errors, [])

    def test_when_nothing_fits_the_page_says_so(self):
        page = self.page
        self.sweep(outerRNum=10, innerRNum=16, targetNNum=5, maxAttemptsNum=1, stepDownCheck=False)
        self.assertEqual(page.evaluate("FDIP.blueprint.get().finalUnits.length"), 0)
        page.wait_for_selector("#askBar", state="visible")
        self.assertIn("Not even one unit fits", page.inner_text("#askText"))
        page.click("#askActions button:has-text('Find the smallest container for 5 units')")
        page.wait_for_function("FDIP.blueprint.get() && FDIP.blueprint.get().config.solveMode.id === 'fit' && !running", timeout=60000)
        self.assertEqual(page.evaluate("FDIP.kernel.checkLayout(FDIP.blueprint.get()).ok && FDIP.blueprint.get().finalUnits.length"), 5)
        self.assertEqual(self.errors, [])

    def test_a_set_never_fills_in_a_size_by_itself(self):
        page = self.page
        for field, value, says in (("innerRNum", "", "unit radius"), ("outerRNum", "-5", "container radius"), ("targetNNum", "0", "units must be"), ("rExprInput", "", "r(n)")):
            before = page.evaluate("id => document.getElementById(id).value", field)
            self.fields(**{field: value})
            self.plan("fill")
            self.assertIn(says, page.inner_text("#setCount").lower())
            self.assertTrue(page.is_disabled("#setStart"))
            page.click("#setClose")
            self.fields(**{field: before})
        self.fields(innerRNum="")
        self.plan("r0", s1_from=18, s1_to=20, s1_count=2)            # it is what the set changes, so nothing is missing
        self.assertFalse(page.is_disabled("#setStart"))
        self.assertEqual(self.errors, [])

    def test_rows_without_a_real_result_say_so_and_the_sheet_stays_a_sheet(self):
        page = self.page
        self.fields(hardwarePreset="mobile", rExprInput="0/0", innerRNum=20)
        self.plan("targetN", s1_from=10, s1_to=12, s1_count=2)
        self.start()
        self.finish()
        self.assertIn("The formula gave no usable position", page.inner_text("#setTable"))
        self.assertNotIn("Most efficient", page.inner_text("#setSummary"))
        self.fields(rExprInput="n > 3 && n < 6 ? 0/0 : r_step * sqrt(n)")
        page.click("#setClose")
        self.plan("targetN", s1_from=10, s1_to=12, s1_count=2)
        self.start()
        self.finish()
        self.assertEqual(page.locator("#setTable [role=img]").count(), 2)
        self.assertIn("no usable position for 2 of", page.locator("#setTable [role=img]").first.get_attribute("title"))
        self.assertIn("2 runs are marked !", page.inner_text("#setSummary"))
        page.evaluate("() => { sweepSet.axes[0].label = '=1+1'; sweepSet.rows[0].error = '@SUM(A1)'; }")
        with page.expect_download() as got:
            page.click("#setSave")
        with zipfile.ZipFile(got.value.path()) as z:
            text = z.read("results.csv").decode("utf-8-sig")
        rows = list(csv.reader(io.StringIO(text)))
        self.assertEqual([rows[0][1], rows[1][-2]], ["'=1+1", "'@SUM(A1)"])
        self.assertIn("no usable position", rows[2][-1])
        self.assertEqual(self.errors, [])

    def test_a_set_and_a_hand_run_place_the_same_units_also_without_tangent(self):
        page = self.page
        self.fields(shapeSelect="square", innerRNum=20, offsetStepNum=0.31)
        self.plan("mode", attempts=3)
        self.start()
        self.finish()
        runs = page.evaluate("async () => { const out = {}; for (let i = 0; i < 2; i++) { const b = await setRun(i); out[b.config.legacy.mode] = b.attempts.map(a => [a.unitsHash, a.spec.overrides.offset]); } return out; }")
        page.click("#setClose")
        self.assertEqual([round(o, 6) for _, o in runs["raw"]], [0, 0.31, 0.62])
        for mode in ("raw", "tangent"):
            page.evaluate("() => FDIP.kernel.clearLastBlueprint()")
            self.sweep(placementMode=mode, maxAttemptsNum=3)
            self.assertEqual(page.evaluate("FDIP.blueprint.get().attempts.map(a => a.unitsHash)"), [h for h, _ in runs[mode]], mode)
            self.assertTrue(page.evaluate("FDIP.kernel.verifyBlueprint(FDIP.blueprint.get(), { mode: 'recompute' }).ok"), mode)
        self.assertEqual(self.errors, [])

    def test_two_windows_never_touch_each_others_set(self):
        ctx = self.page.context.browser.new_context()
        self.addCleanup(ctx.close)
        one, two = ctx.new_page(), ctx.new_page()
        for page in (one, two):
            page.on("pageerror", lambda e: self.errors.append(str(e)))
            page.goto(self.page.url)
            page.wait_for_selector('#pluginToolbar [data-fdip-label="Tolerance & Clumping"]', state="attached")
        self.page = one
        self.fields(innerRNum=20)
        self.plan("targetN", s1_from=10, s1_to=40, s1_count=31)
        self.start()
        one.wait_for_function("setDone() >= 2")
        self.page = two
        self.plan("targetN", s1_from=50, s1_to=52, s1_count=3)
        two.click("#setStart")
        two.wait_for_selector("#setStatus button:has-text('Replace it')")
        self.assertIn("made in another window", two.inner_text("#setStatus"))
        two.click("#setStatus button:has-text('Replace it')")
        two.wait_for_function("document.getElementById('setStatus').textContent.includes('running in another window')")
        self.assertIsNone(two.evaluate("sweepSet"))
        one.click("#setPlay")
        one.wait_for_function("!setWork")
        done = one.evaluate("setDone()")
        self.assertEqual(one.evaluate("async () => { let n = 0; for (let i = 0; i < setTotal(); i++) if (sweepSet.rows[i] && await setStore.get(runKey(sweepSet, i))) n++; return n; }"), done)
        two.click("#setStart")
        two.click("#setStatus button:has-text('Replace it')")
        two.wait_for_function("sweepSet && !setWork && setDone() === 3", timeout=60000)
        self.assertEqual(two.evaluate("async () => { const o = []; for (let i = 0; i < 3; i++) o.push((await setRun(i)).config.count); return o; }"), [50, 51, 52])
        with one.expect_download() as got:                                 # its runs are gone: the file says so instead of pretending
            one.click("#setSave")
        one.wait_for_function("document.getElementById('setStatus').textContent.includes('not in it')")
        with zipfile.ZipFile(got.value.path()) as z:
            plan = json.loads(z.read("sweep-set.json"))
        self.assertTrue(all(r["file"] is None and "no longer stored" in r["error"] for r in plan["runs"]))
        self.assertEqual(two.evaluate("async () => (await setStore.get('set')).axes[0].values.map(v => v.value)"), [50, 51, 52])
        one.click("#setPlay")
        one.wait_for_function("!setWork && setTotal() === 3")
        self.assertIn("newer set", one.inner_text("#setStatus"))
        self.assertEqual(one.evaluate("setDone()"), 3)
        self.assertEqual(self.errors, [])

    def test_a_new_formula_makes_the_run_on_screen_old_and_later_attempts_keep_the_first_ones_settings(self):
        page = self.page
        self.sweep(innerRNum=20, targetNNum=12, maxAttemptsNum=1)
        self.assertNotIn("Settings changed", page.inner_text("#staleNote"))
        self.fields(rExprInput="r_step * n")
        page.wait_for_function("document.getElementById('staleNote').textContent.includes('Settings changed')")
        page.evaluate("() => FDIP.kernel.clearLastBlueprint()")
        self.fields(rExprInput="r_step * sqrt(n + offset)", targetNNum=55, innerRNum=14, maxAttemptsNum=4, hardwarePreset="mobile")
        page.click("#toggleRunBtn")
        page.wait_for_function("running && sessions.some(s => s.id === 2)")
        self.clumping(tcClumpRange=0)
        page.wait_for_function("FDIP.blueprint.get() !== null && !running", timeout=90000)
        self.assertGreater(page.evaluate("FDIP.blueprint.get().constraintStack.find(e => e.id === 'tc_clump_settle').params.clumpStrength"), 0)
        self.assertTrue(page.evaluate("FDIP.kernel.verifyBlueprint(FDIP.blueprint.get(), { mode: 'recompute' }).ok"))
        self.assertEqual(self.errors, [])


for _name in dir(test_sweep_sets.SweepSetPageTest):        # inherited page tests stay in their own file
    if _name.startswith("test_") and _name not in PageTest.__dict__:
        setattr(PageTest, _name, None)

if __name__ == "__main__":
    unittest.main()
