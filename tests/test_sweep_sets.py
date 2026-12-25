# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Sweep sets: many sweeps with one or two things changed. Each run equals the sweep you would start by hand."""
import csv
import io
import json
import unittest
import zipfile

from tests import test_saved_runs
from tests._kernel_test_util import has_node, run_node_script

SET = test_saved_runs.SET


@unittest.skipUnless(has_node(), "Node.js not installed")
class SetKernelTest(unittest.TestCase):
    def test_background_runs_first_offset_and_chosen_forces(self):
        run_node_script(r'''(async () => {
          const legacy = o => Object.assign({ R: 80, r0: 12, mode: "tangent", bounded: true, topSeedCheck: true, stepDown: true, settlePlugins: true, rExpr: "r_step * sqrt(n + offset)", tExpr: "n + offset", rStep: 24, offset: 0 }, o || {});
          const run = (cfg, more, leg) => K.runPipeline(Object.assign({ solverMode: "manual", stack: "legacy", container: K.containerFor("circle", 80, null), config: Object.assign({ targetN: 10, maxSteps: 200, totalAttempts: 2, jitter: 0.1, legacy: legacy(leg) }, cfg) }, more || {})).result.then(r => r.blueprint);
          const front = await run({}), back = await run({ offsetStart: 0.5 }, { background: true });
          assert.strictEqual(K.getLastBlueprint(), front); assert.deepStrictEqual(back.attempts.map(a => a.spec.overrides.offset), [0.5, 0.6]); assert.strictEqual(back.config.offsetStart, 0.5);
          const h = K.runPipeline({ solverMode: "manual", stack: "legacy", background: true, container: null, config: { targetN: 5, maxSteps: 50, legacy: legacy({ bounded: false }) } }); h.cancel(); await h.result; assert.strictEqual(K.getLastBlueprint(), front);
          for (const id of ["one", "two"]) K.registerStage("adjust", () => ({ schemaVersion: 1, ops: [] }), { id, scope: "settle", order: 50 });
          const forces = l => K.legacyStack(legacy(l)).adjust.filter(x => x === "one" || x === "two");
          assert.deepStrictEqual([forces(), forces({ settlePlugins: ["two"] }), forces({ settlePlugins: [] })], [["one", "two"], ["two"], []]);
          const some = await run({}, {}, { settlePlugins: ["two"] }); assert.strictEqual(K.verifyBlueprint(some, { mode: "recompute" }).ok, true);
        })().catch(e => { console.error(e); process.exit(1); });''')


class SweepSetPageTest(test_saved_runs.SavedRunPageTest):
    def fields(self, **fields):
        for key, value in fields.items():
            self.page.evaluate(SET, [key, value])

    def plan(self, first, second=None, attempts=1, **parts):
        page = self.page
        if not page.locator("#setModal").is_visible():
            page.click("#sweepSetBtn")
        if page.locator("#setNew").is_visible():
            page.click("#setNew")
        page.select_option("#setPick1", first)
        page.select_option("#setPick2", second or "")
        page.fill("#setAttempts", str(attempts))
        for name, value in parts.items():
            slot, part = name[1], name[3:]
            page.fill('#setAxis%s [data-part="%s"]' % (slot, part), str(value))

    def start(self):
        page, was = self.page, self.page.evaluate("sweepSet && sweepSet.id")
        page.click("#setStart")
        page.wait_for_function("was => sweepSet && sweepSet.id !== was || /Replace it/.test(document.getElementById('setStatus').textContent)", arg=was)
        replace = page.locator("#setStatus button:has-text('Replace it')")
        if replace.count():
            replace.click()
            page.wait_for_function("was => sweepSet && sweepSet.id !== was", arg=was)

    def finish(self):
        self.page.wait_for_function("sweepSet && !setWork && setDone() === setTotal()", timeout=120000)

    def ready(self):
        self.page.wait_for_function("sweepSet !== null")

    def test_each_run_equals_the_sweep_started_by_hand(self):
        page = self.page
        self.fields(innerRNum=20, targetNNum=18)
        for key, control, values in (("r0", "innerRNum", [18, 22]), ("formula", None, None), ("overlap", "overlapNum", [-0.2, 0.2]), ("param:tc_clump_settle.clumpStrength", None, [0, 1]), ("shape", "shapeSelect", None)):
            with self.subTest(key):
                self.plan(key, attempts=2, **({"s1_from": values[0], "s1_to": values[1], "s1_count": 2} if values else {}))
                self.start()
                self.finish()
                hashes = page.evaluate("async () => { const out = []; for (let i = 0; i < setTotal(); i++) out.push((await setRun(i)).attempts.map(a => a.unitsHash).join()); return out; }")
                self.assertEqual(len(set(hashes)), len(hashes))
                last = page.evaluate("sweepSet.axes[0].values.at(-1)")
                page.click("#setClose")
                if key == "formula":
                    self.assertEqual(last["value"], "rows")                    # rows stand beside the formulas
                    self.fields(placementMode="rows")
                elif key == "overlap":
                    self.fields(strictOverlap=False, overlapNum=0.2)
                elif key.startswith("param"):
                    page.evaluate("() => { document.querySelector('#pluginToolbar [data-fdip-label=\"Tolerance & Clumping\"]').click(); }")
                    page.wait_for_selector("#tcClumpRange")
                    page.wait_for_timeout(60)
                    self.fields(tcClumpRange=1)
                    page.evaluate("() => FDIP.closePluginModal()")
                else:
                    self.fields(**{control: last["value"]})
                page.evaluate("() => FDIP.kernel.clearLastBlueprint()")
                self.sweep(maxAttemptsNum=2)
                self.assertEqual(page.evaluate("FDIP.blueprint.get().attempts.map(a => a.unitsHash).join()"), hashes[-1])
                if key == "formula":
                    self.fields(placementMode="tangent")
        self.assertEqual(self.errors, [])

    def test_pause_reload_resume_and_nothing_on_screen_changes(self):
        page = self.page
        self.sweep(innerRNum=20, targetNNum=12, maxAttemptsNum=1)
        shown = page.evaluate("FDIP.blueprint.get().hashes.result")
        self.plan("targetN", "mode", s1_from=10, s1_to=20, s1_count=4)
        self.assertEqual(page.inner_text("#setCount"), "12 runs of 1 attempt.")
        page.click("#setStart")
        page.wait_for_function("sweepSet && setDone() >= 3")
        page.click("#setPlay")
        page.wait_for_function("!setWork")
        done = page.evaluate("setDone()")
        self.assertLess(done, 12)
        self.assertEqual(page.evaluate("FDIP.blueprint.get().hashes.result"), shown)
        self.assertEqual(page.inner_text("#sweepSetBtn"), "Sweep set (%d/12, paused)" % done)
        kept = page.evaluate("JSON.stringify(sweepSet.rows.map(r => r.hash))")
        page.reload()
        page.wait_for_selector('#pluginToolbar [data-fdip-label="Tolerance & Clumping"]', state="attached")
        self.ready()
        self.fields(innerRNum=9)                                   # the set keeps the settings it was started with
        page.click("#sweepSetBtn")
        self.assertEqual(page.inner_text("#setPlay"), "Resume")
        page.click("#setPlay")
        self.finish()
        self.assertEqual(page.evaluate("n => JSON.stringify(sweepSet.rows.slice(0, n).map(r => r.hash))", done), kept)
        self.assertEqual(page.evaluate("async () => { const r = new Set(); for (let i = 0; i < 12; i++) r.add((await setRun(i)).config.legacy.r0); return [...r]; }"), [20])
        self.assertEqual(page.locator("#setTable tr").count(), 13)
        self.assertEqual(page.locator("#setChart polyline").count(), 3)                 # one line for each placement
        self.assertFalse(page.locator("#setPlay").is_visible())
        self.assertFalse(page.evaluate("sweepSet.mixed"))
        self.assertEqual(self.errors, [])

    def test_compare_show_save_and_open_again(self):
        page = self.page
        self.fields(innerRNum=20)
        self.plan("targetN", s1_from=10, s1_to=14, s1_count=3)
        self.start()
        self.finish()
        page.click("#setTable button:has-text('Efficiency')")
        boxes = page.locator("#setTable input[type=checkbox]")
        boxes.nth(0).check()
        self.assertTrue(page.is_disabled("#setCompare"))
        boxes.nth(2).check()
        page.click("#setCompare")
        page.wait_for_selector("#compareBody table")
        self.assertIn("Target units\t10\t14", page.inner_text("#compareBody"))
        self.assertFalse(page.locator("#compareWith").is_visible())
        page.click("#compareClose")
        with page.expect_download() as got:
            page.click("#setSave")
        with open(got.value.path(), "rb") as f:
            data = f.read()
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertEqual(z.namelist(), ["sweep-set.json", "results.csv", "README.txt", "runs/1.json", "runs/2.json", "runs/3.json"])
            table = list(csv.DictReader(io.StringIO(z.read("results.csv").decode("utf-8-sig"))))
            plan, runs = json.loads(z.read("sweep-set.json")), {n: z.read(n) for n in z.namelist() if n.startswith("runs/")}
        self.assertEqual([(r["Target units"], r["full_size_units"]) for r in table], [("10", "10"), ("12", "12"), ("14", "14")])
        page.locator("#setTable button:has-text('Show')").first.click()
        self.wait("replayed and checked")
        self.assertTrue(page.locator("#compareRunBtn").is_visible())
        before = page.evaluate("JSON.stringify(sweepSet.rows.map(r => [r.eff, r.full, r.hash]))")

        def pack(change=None, prefix="", **swap):
            p = json.loads(json.dumps(plan))
            if change:
                change(p)
            out = io.BytesIO()
            with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
                for name, body in runs.items():
                    z.writestr(prefix + name, swap.get("run", body) if name == "runs/2.json" else body)
                z.writestr(prefix + "sweep-set.json", json.dumps(p))
            return out.getvalue()

        def evil(p):
            p["axes"][0]["label"] = p["axes"][0]["values"][0]["label"] = "<img src=x onerror='window.ran = 1'>"
        self.give("again.zip", pack(evil, "folder/", run=b"{broken"))
        self.wait("Opened again.zip")
        self.assertTrue(page.locator("#setResults").is_visible())
        self.assertIn("<img src=x", page.inner_text("#setTable"))
        self.assertIn("damaged", page.inner_text("#setTable"))
        self.assertEqual(page.evaluate("[document.querySelectorAll('#setModal img').length, window.ran || 0, sweepSet.viewOnly]"), [0, 0, True])
        self.assertFalse(page.locator("#setPlay").is_visible())
        page.evaluate("playSet()")
        self.assertFalse(page.evaluate("!!setWork"), "a set from a file never runs")
        page.click("#setClose")
        self.give("whole.zip", data)
        self.wait("Opened whole.zip")
        self.assertEqual(page.evaluate("JSON.stringify(sweepSet.rows.map(r => [r.eff, r.full, r.hash]))"), before)
        page.click("#setClose")
        for change in (lambda p: p.update(axes=[]), lambda p: p["runs"][0].update(index=99), lambda p: p.update(kind="x")):
            self.assertIn("damaged", self.refused("bad.zip", pack(change)))
        self.assertEqual(self.errors, [])

    def test_a_changed_run_in_a_set_from_a_file_is_never_shown_as_a_result(self):
        """Found by an outside review of 0.7.0.0 (KI-26)."""
        page = self.page
        self.fields(innerRNum=20)
        self.plan("targetN", s1_from=10, s1_to=14, s1_count=3)
        self.start()
        self.finish()
        with page.expect_download() as got:
            page.click("#setSave")
        with zipfile.ZipFile(got.value.path()) as z:
            files = {n: z.read(n) for n in z.namelist()}
        page.click("#setClose")

        def pack(body=None, plan=None):
            out = io.BytesIO()
            with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
                for n, b in files.items():
                    z.writestr(n, body if body and n == "runs/2.json" else json.dumps(plan) if plan and n == "sweep-set.json" else b)
            return out.getvalue()

        def density(b):
            b["metrics"]["core"]["density"] = 0.99

        def unit(b):
            b["finalUnits"][0]["coords"][0] += 1

        def event(b):
            next(e for e in b["eventLog"]["events"] if e["type"] == "run.end")["data"]["status"] = "partial"
        for n, change in enumerate((density, unit, event)):
            with self.subTest(change.__name__):
                b = json.loads(files["runs/2.json"])
                change(b)
                self.give("changed%d.zip" % n, pack(json.dumps(b)))
                self.wait("Opened changed%d.zip" % n)
                row = page.evaluate("sweepSet.rows[1]")
                self.assertIn("does not match its own record", row["error"])
                self.assertEqual((row["eff"], row["hash"]), (None, None))
                self.assertNotIn("99.00%", page.inner_text("#setModal"))
                self.assertEqual(page.locator("#setTable button:has-text('Show')").count(), 2)
                self.assertIn("1 run", page.inner_text("#setSummary"))
                page.click("#setClose")
        b = json.loads(files["runs/2.json"])                       # without its steps nothing is wrong, but nothing can be replayed either
        b["eventLog"] = {"schemaVersion": 1, "embedded": False, "level": "none", "count": 0}
        b = page.evaluate("""([t, was]) => { const r = FDIP.kernel.importBlueprint(was).blueprint; return FDIP.kernel.exportBlueprint(r, { includeEvents: false }); }""", [json.dumps(b), files["runs/2.json"].decode()])
        self.give("unsure.zip", pack(b))
        self.wait("Opened unsure.zip")
        self.assertIsNone(page.evaluate("sweepSet.rows[1].error"))
        self.assertIn("could not be fully checked", page.inner_text("#setSummary"))
        page.click("#setClose")
        plan = json.loads(files["sweep-set.json"])
        plan["runs"][1]["index"] = 0                               # two runs that claim the same place
        self.assertIn("damaged", self.refused("twice.zip", pack(plan=plan)))
        self.assertEqual(self.errors, [])

    def test_a_huge_plan_is_refused_at_once(self):
        """Found by an outside review of 0.7.0.0 (KI-27)."""
        page = self.page
        page.set_default_timeout(8000)
        self.plan("r0", "targetN")
        for parts, said in (({"s1_count": 10 ** 12}, "at most"), ({"s1_count": 1000, "s2_count": 1000, "s2_to": 5000}, "runs"), ({"s1_count": 3, "s2_count": 3}, None)):
            for name, value in parts.items():
                page.fill('#setAxis%s [data-part="%s"]' % (name[1], name[3:]), str(value))
            self.assertEqual(page.is_disabled("#setStart"), said is not None)
            if said:
                self.assertIn(said, page.inner_text("#setCount"))
        page.fill("#setAttempts", "1e300")
        self.assertTrue(page.is_disabled("#setStart"))
        self.assertEqual(self.errors, [])

    def test_bad_plans_failing_runs_and_replacing_a_set(self):
        page = self.page
        self.plan("r0", s1_from=-5)
        self.assertIn("must be 0.001 or more", page.inner_text("#setCount"))
        self.assertTrue(page.is_disabled("#setStart"))
        self.plan("shape", "shape")
        for box in page.locator("#setAxis1 input").all():
            box.uncheck()
        self.assertIn("Tick at least one", page.inner_text("#setCount"))
        page.locator("#setAxis1 input").first.check()
        page.click("#setStart")
        self.assertIn("Both factors are the same", page.inner_text("#setStatus"))
        page.click("#setClose")
        self.fields(rExprInput="nonsense(n)", innerRNum=20, targetNNum=10)
        self.plan("formula")
        for i, box in enumerate(page.locator("#setAxis1 input").all()):
            if i > 1:
                box.uncheck()
        self.start()
        self.finish()
        self.assertEqual(page.evaluate("sweepSet.rows.map(r => r.error)"), ["The formula failed", None])
        self.plan("mode")
        page.click("#setStart")
        page.wait_for_selector("#setStatus button:has-text('Keep it')")
        self.assertIn("This replaces the last set (2 finished runs)", page.inner_text("#setStatus"))
        page.click("#setStatus button:has-text('Keep it')")
        self.assertEqual(page.evaluate("sweepSet.axes[0].key"), "formula")
        self.plan("mode")
        page.click("#setStart")
        page.click("#setStatus button:has-text('Replace it')")
        page.wait_for_function("sweepSet.axes[0].key === 'mode'")
        self.finish()
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(test_saved_runs.SavedRunPageTest) if n.startswith("test_")]:
    setattr(SweepSetPageTest, _name, None)


if __name__ == "__main__":
    unittest.main()
