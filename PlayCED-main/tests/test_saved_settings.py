# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""A saved run keeps the settings that shaped it, and technical notes stay quiet unless expert mode is on."""
import socketserver
import threading
import unittest

import fdip_host
from tests._kernel_test_util import begin_with_a_number, has_node, run_node_script

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

SETUP = r'''
const legacy = o => Object.assign({ R: 80, r0: 6, mode: "raw", bounded: true, topSeedCheck: false, stepDown: false,
  rExpr: "r_step * sqrt(n + offset)", tExpr: "n * tau / (phi ** 2) + offset * tau", rStep: 20, offset: 0 }, o || {});
const stack = id => ({ seed: ["legacy_seed"], propose: ["legacy_propose"], adjust: [id], validate: ["legacy_breach"], finalize: [] });
const run = (id, cfg) => K.runPipeline({ solverMode: "manual", stack: stack(id), container: K.containerFor("circle", 80, null),
  config: Object.assign({ targetN: 10, maxSteps: 100, legacy: legacy() }, cfg || {}) }).result.then(r => r.blueprint);
const check = bp => K.verifyBlueprint(bp, { mode: "recompute", allowSeedCode: true });
const scale = (id, get, opts) => K.registerStage("adjust", (view, ctx) => {
  const k = get(ctx), u = view.unit(3);
  return { schemaVersion: 1, ops: [{ op: "update", id: 3, set: { coords: u.coords.map(v => v * k) } }] };
}, Object.assign({ id, scope: "settle", order: 50 }, opts));
const pull = weight => K.registerConstraintTerm({ id: "pull", apiVersion: 1, kind: "soft", weight,
  unitEnergy: u => 0.5 * (u.coords[0] ** 2 + u.coords[1] ** 2), unitGradient: u => [u.coords[0], u.coords[1]] });
'''


def node(body):
    run_node_script(SETUP + "(async () => {" + body + "})().catch(e => { console.error(e); process.exit(1); });")


@unittest.skipUnless(has_node(), "Node.js not installed")
class SavedSettingsTest(unittest.TestCase):
    def test_declared_settings_are_saved_and_reused(self):
        node(r'''
          let k = 0.99; scale("declared", ctx => ctx.params.k, { params: () => ({ k }) });
          const bp = await run("declared"), entry = bp.constraintStack.find(s => s.id === "declared");
          assert.deepStrictEqual(entry.params, { k: 0.99 }); assert.strictEqual(entry.paramsDeclared, true);
          k = 0.98;
          assert.strictEqual(check(bp).ok, true);
          assert.strictEqual(K.verifyBlueprint(bp, { mode: "fold" }).ok, true);
          assert.notStrictEqual((await run("declared")).hashes.recipe, bp.hashes.recipe);
        ''')

    def test_undeclared_settings_answer_cannot_tell_only_when_the_rerun_differs(self):
        node(r'''
          let k = 0.99; scale("undeclared", () => k);
          const bp = await run("undeclared");
          let r = check(bp); assert.strictEqual(r.ok, true); assert.deepStrictEqual(r.warnings, []);
          k = 0.98;
          r = check(bp); assert.strictEqual(r.ok, null); assert(r.warnings.includes("SETTINGS_NOT_RECORDED"));
        ''')

    def test_a_real_difference_is_still_a_failure(self):
        node(r'''
          scale("declared", ctx => ctx.params.k, { params: () => ({ k: 0.99 }) });
          const bp = await run("declared");
          K.registerStage("adjust", () => ({ schemaVersion: 1, ops: [] }), { id: "declared", scope: "settle", order: 50, params: () => ({ k: 0.99 }) });
          const r = check(bp);
          assert.strictEqual(r.ok, false); assert.deepStrictEqual(r.warnings, ["PLUGIN_HASH_MISMATCH"]);
        ''')

    def test_energy_settle_options_and_term_weights_are_saved(self):
        node(r'''
          pull(0.01);
          const still = await run("energy_settle", { settle: { mode: "sequential" } });
          for (const settle of [{ mode: "energy" }, { mode: "energy", stepSize: 0.01, maxIter: 5, stiffness: 4 }]) {
            pull(0.01);
            const bp = await run("energy_settle", { settle });
            assert.notStrictEqual(bp.attempts[0].unitsHash, still.attempts[0].unitsHash, "settle must move something");
            assert.deepStrictEqual(bp.constraintStack.filter(s => s.role === "term").map(s => [s.id, s.params.weight]), [["pull", 0.01]]);
            pull(0.02);
            assert.strictEqual(check(bp).ok, true);
          }
        ''')

    def test_old_energy_records_answer_cannot_tell(self):
        node(r'''
          pull(0.01);
          const bp = JSON.parse(JSON.stringify(await run("energy_settle", { settle: { mode: "energy", maxIter: 5 } })));
          bp.config.settle = { mode: "energy" }; bp.constraintStack = bp.constraintStack.filter(s => s.role !== "term");
          bp.hashes.recipe = K.hashCanonical({ space: bp.space, geometry: bp.geometry, container: bp.container, config: bp.config,
            seedExpression: bp.seedExpression, constraintStack: bp.constraintStack });
          const r = check(bp); assert.strictEqual(r.ok, null); assert(r.warnings.includes("SETTINGS_NOT_RECORDED"));
        ''')

    def test_first_step_number_is_saved(self):
        node(r'''scale("same", () => 1); assert.strictEqual(check(await run("same", { firstN: 4 })).ok, true);''')

    def test_undefined_distance_is_refused_whatever_the_predicate_says(self):
        node(r'''
          const base = K.getGeometry("default_circle_geometry");
          const place = (extra, container) => {
            const g = Object.assign({}, base, { id: "odd" }, extra); K.registerGeometry(g);
            return K.runPipeline({ geometry: "odd", solverMode: "manual", container: container || null, config: { targetN: 2, maxSteps: 1 },
              stack: { seed: ["one"], propose: ["two"], adjust: [], validate: [], finalize: [] } }).result;
          };
          const disk = x => ({ coords: [x, 0], shape: "disk", params: { r: 5 } });
          K.registerStage("seed", () => ({ schemaVersion: 1, ops: [{ op: "add", unit: disk(0) }] }), { id: "one" });
          K.registerStage("propose", () => ({ unit: disk(3) }), { id: "two" });
          for (const isSeparated of [undefined, (a, b, tol) => !(NaN < tol), () => true]) {
            const out = await place({ clearance: () => NaN, isSeparated });
            assert.strictEqual(out.attempts[0].count, 1);
            assert.deepStrictEqual(out.blueprint.skipped, [{ n: 1, code: "DISTANCE_UNDEFINED" }]);
            assert.strictEqual(K.verifyBlueprint(out.blueprint, { mode: "fold" }).ok, true);
          }
          const never = await place({ clearance: () => Infinity, isSeparated: undefined });
          assert.strictEqual(never.attempts[0].count, 2);                       // a stated "never touch" is a rule
          const lost = await place({ containerClearance: () => NaN, isContained: () => true, clearance: () => Infinity, isSeparated: undefined }, K.containerFor("circle", 50, null));
          assert.strictEqual(lost.blueprint.skipped[0].code, "DISTANCE_UNDEFINED");
          assert.strictEqual((await place({})).blueprint.skipped[0].code, "REJECTED");   // an ordinary overlap
        ''')

    def test_bad_settings_are_refused(self):
        node(r'''
          assert.throws(() => scale("bad", () => 1, { params: { k: 1 } }), /params must be a function/);
          for (const params of [() => ({ k: NaN }), () => { throw new Error("broken"); }]) {   // must not stop the run
            scale("bad", ctx => ctx.params.k || 1, { params });
            const out = await K.runPipeline({ solverMode: "manual", stack: stack("bad"), container: null, config: { targetN: 5, maxSteps: 50, legacy: legacy({ bounded: false }) } }).result;
            assert.strictEqual(out.attempts[0].count, 5);
            assert(out.attempts[0].notes.some(n => n.code === "BAD_STAGE_PARAMS"));
            assert(!("paramsDeclared" in out.blueprint.constraintStack.find(s => s.id === "bad")));
          }
        ''')

    def test_units_on_one_spot_follow_the_stated_rule(self):
        node(r'''
          K.registerConstraintTerm({ id: "none", apiVersion: 1, kind: "soft", unitEnergy: () => 0, unitGradient: u => u.coords.map(() => 0) });
          const unit = (x, y) => ({ coords: [x, y], shape: "disk", params: { r: 5 } });
          const angle = (sameSpot, seed, extra) => {
            K.registerStage("seed", () => ({ schemaVersion: 1, ops: [unit(0, 0), unit(0, 0)].concat(extra || []).map(u => ({ op: "add", unit: u })) }), { id: "pair" });
            const r = K.createAttemptRunner({ stack: { seed: ["pair"], propose: [], adjust: ["energy_settle"], validate: [], finalize: [] },
              config: { seed: seed || 0, settle: Object.assign({ mode: "energy", termIds: ["none"] }, sameSpot === undefined ? {} : { sameSpot }) } });
            r.seed(); r.finish(); const f = r.finalize(), [a, b] = f.units;
            if (f.notes.some(n => n.code === "HANDLER_ERROR")) return f.notes.map(n => n.message).join();
            return Math.atan2(b.coords[1] - a.coords[1], b.coords[0] - a.coords[0]) * 180 / Math.PI;
          };
          for (const seed of [1, 2, 99]) assert.strictEqual(angle(undefined, seed), 0);              // the old behaviour
          assert(Math.abs(angle({ direction: [0, 7] }) - 90) < 0.5);
          const many = spread => Array.from({ length: 60 }, (_, seed) => angle({ direction: [0, 1], spread }, seed));
          const narrow = many(20), wide = many(180);
          assert(narrow.every(a => Math.abs(a - 90) < 21)); assert(new Set(narrow.map(a => a.toFixed(2))).size > 40);
          assert(narrow.some(a => a > 90) && narrow.some(a => a < 90)); assert(wide.some(a => a < -45) && wide.some(a => a > 45));
          assert.strictEqual(angle({ spread: 180 }, 5), angle({ spread: 180 }, 5));
          assert.strictEqual(angle({ spread: 180 }, 5), angle({ spread: 180 }, 5, [unit(200, 0)]));  // other units change nothing
          for (const bad of [{ direction: [0, 0] }, { direction: [1] }, { spread: 181 }, { spread: -1 }, null]) assert(/sameSpot/.test(angle(bad)), JSON.stringify(bad));
        ''')


SET = """([id, v]) => { const e = document.getElementById(id); if (e.type === 'checkbox') e.checked = v; else e.value = String(v);
  ['input', 'change'].forEach(t => e.dispatchEvent(new Event(t, { bubbles: true }))); }"""


@unittest.skipIf(sync_playwright is None, "playwright not installed")
class HostTest(unittest.TestCase):
    def setUp(self):
        begin_with_a_number(self)
        self.server = socketserver.TCPServer(("127.0.0.1", 0), fdip_host.ModularHandler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        play = sync_playwright().start()
        self.addCleanup(play.stop)
        browser = play.chromium.launch()
        self.addCleanup(browser.close)
        self.page = browser.new_page()
        self.open()

    def open(self):
        self.page.goto("http://127.0.0.1:%d/" % self.server.server_address[1])
        self.page.wait_for_selector('#pluginToolbar [data-fdip-label="Tolerance & Clumping"]', state="attached")

    def sweep(self):
        self.page.click("#toggleRunBtn")
        self.page.wait_for_function("FDIP.blueprint.get() !== null && !running", timeout=90000)

    def verify(self):
        return self.page.evaluate("() => FDIP.blueprint.verify(window.kept, { mode: 'recompute', allowSeedCode: true }).ok")

    def test_clumping_and_overlap_changes_do_not_break_a_kept_run(self):
        page = self.page
        self.sweep()
        page.evaluate("() => { window.kept = FDIP.blueprint.get(); }")
        page.evaluate("() => document.querySelector('#pluginToolbar [data-fdip-label=\"Tolerance & Clumping\"]').click()")
        page.wait_for_selector("#tcClumpRange")
        page.evaluate(SET, ["tcClumpRange", 0.1])
        page.evaluate(SET, ["tcPinSeed", False])
        self.assertIs(self.verify(), True)
        page.evaluate("() => FDIP.closePluginModal()")
        page.evaluate(SET, ["strictOverlap", False])
        page.evaluate(SET, ["overlapNum", -0.2])
        self.sweep()
        self.assertEqual(page.evaluate("getAllowedOverlapUnits(10)"), -2)
        self.assertIs(self.verify(), True)
        self.assertNotEqual(page.evaluate("FDIP.blueprint.get().hashes.recipe"), page.evaluate("window.kept.hashes.recipe"))

    def test_a_missing_unit_size_asks_and_can_be_solved(self):
        page = self.page
        for value in ("", "0", "-5"):
            page.evaluate(SET, ["innerRNum", value])
            page.click("#toggleRunBtn")
            self.assertTrue(page.locator("#askBar").is_visible())
            self.assertFalse(page.evaluate("running"))
        page.evaluate(SET, ["targetNNum", 20])
        page.click("#toggleRunBtn")
        page.click("#askActions button:has-text('Find a size that fits 20 units')")
        page.wait_for_function("FDIP.blueprint.get() !== null && !running", timeout=90000)
        size = float(page.input_value("#innerRNum"))
        self.assertGreater(size, 16)                       # 16 leaves room to spare for 20 units
        self.assertLess(20 * size ** 2, 160 ** 2)
        primaries = "FDIP.blueprint.get().attempts.map(a => a.placed)"
        self.assertEqual(set(page.evaluate(primaries)), {19})     # every attempt; the first unit is the seed
        self.assertFalse(page.locator("#askBar").is_visible())
        page.evaluate(SET, ["solveModeSelect", "fit"])
        page.evaluate(SET, ["innerRNum", ""])
        page.click("#toggleRunBtn")
        self.assertEqual(page.locator("#askActions button").all_inner_texts(), ["Use size 16", "Dismiss"])

    def search(self, count):
        self.page.click("#toggleRunBtn")
        self.page.click("#askActions button:has-text('Find a size that fits %d units')" % count)

    def test_size_search_survives_large_counts_and_an_earlier_run(self):
        page = self.page
        page.evaluate(SET, ["maxAttemptsNum", 1])
        page.evaluate(SET, ["innerRNum", 30])
        self.sweep()                                        # the search must not read this run's settings
        page.evaluate(SET, ["targetNNum", 2000])
        page.evaluate(SET, ["innerRNum", ""])
        self.search(2000)
        page.wait_for_function("!sizeSearch && !running && FDIP.blueprint.get() !== null", timeout=120000)
        self.assertGreater(float(page.input_value("#innerRNum")), 2.8)      # smaller does not always fit better: 2.0 fails, 2.9 fits
        self.assertEqual(page.evaluate("FDIP.blueprint.get().attempts.map(a => a.placed)"), [1999])

    def test_size_search_locks_the_settings_and_can_be_stopped(self):
        page = self.page
        page.evaluate("() => { document.getElementById('viewportCountNum').disabled = true; }")
        page.evaluate(SET, ["targetNNum", 1000])
        page.evaluate(SET, ["innerRNum", ""])
        self.search(1000)
        self.assertEqual(page.inner_text("#toggleRunBtn"), "Stop Search")
        self.assertTrue(page.is_disabled("#targetNNum"))
        self.assertTrue(page.is_disabled("#outerRNum"))
        page.click("#toggleRunBtn")
        page.wait_for_function("!sizeSearch", timeout=30000)
        self.assertEqual(page.inner_text("#toggleRunBtn"), "Start Sweep")
        self.assertTrue(page.is_enabled("#targetNNum"))
        self.assertTrue(page.is_disabled("#viewportCountNum"), "a field that was off before stays off")
        self.assertFalse(page.evaluate("running"))
        self.assertEqual(page.input_value("#innerRNum"), "")

    def test_a_missing_container_size_or_count_is_asked_for(self):
        page = self.page
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        for field, first in (("outerRNum", "Find the smallest container for 55 units"), ("targetNNum", "Place as many as fit")):
            good = page.input_value("#" + field)
            for value in ("", "0", "-5"):
                page.evaluate(SET, [field, value])
                page.click("#toggleRunBtn")
                self.assertEqual(page.locator("#askActions button").first.inner_text(), first)
                self.assertFalse(page.evaluate("running"))
            page.evaluate(SET, [field, good])
        self.assertEqual(errors, [])
        page.evaluate(SET, ["targetNNum", ""])
        page.click("#toggleRunBtn")
        page.click("#askActions button:has-text('Place as many as fit')")
        page.wait_for_function("FDIP.blueprint.get() !== null && !running", timeout=90000)
        self.assertEqual(page.input_value("#solveModeSelect"), "fill")
        page.evaluate(SET, ["targetNNum", 12])
        page.evaluate(SET, ["solveModeSelect", "manual"])
        page.evaluate(SET, ["outerRNum", ""])
        page.click("#toggleRunBtn")
        page.click("#askActions button:has-text('Find the smallest container')")
        page.wait_for_function("document.getElementById('statusBanner').textContent.startsWith('Fit Complete')", timeout=90000)

    def test_unknown_saved_settings_do_not_spread(self):
        self.sweep()
        params = self.page.evaluate("""() => {
          const K = FDIP.kernel, bp = JSON.parse(K.canonicalJson(FDIP.blueprint.get()));
          bp.constraintStack.find(s => s.id === 'tc_clump_settle').params.extra = 1;
          bp.hashes.recipe = K.hashCanonical({ space: bp.space, geometry: bp.geometry, container: bp.container, config: bp.config,
            seedExpression: bp.seedExpression, constraintStack: bp.constraintStack });
          FDIP.blueprint.verify(bp, { mode: 'recompute', allowSeedCode: true });
        }""")
        self.assertIsNone(params)
        self.sweep_again()
        saved = self.page.evaluate("FDIP.blueprint.get().constraintStack.find(s => s.id === 'tc_clump_settle').params")
        self.assertNotIn("extra", saved)
        self.assertIn("clumpStrength", saved)

    def sweep_again(self):
        self.page.evaluate("() => { window.before = FDIP.blueprint.get(); }")
        self.page.click("#toggleRunBtn")
        self.page.wait_for_function("FDIP.blueprint.get() !== null && FDIP.blueprint.get() !== window.before && !running", timeout=90000)

    def test_a_formula_without_positions_is_said_out_loud(self):
        page = self.page
        page.evaluate(SET, ["rExprInput", "sqrt(-n)"])
        self.sweep()
        page.wait_for_selector("#askBar", state="visible")
        self.assertIn("no usable position", page.inner_text("#askText"))
        self.assertIn("BAD_UNIT", page.evaluate("FDIP.blueprint.get().skipped.map(s => s.code)"))

    def test_notes_are_quiet_until_expert_mode_and_the_choice_is_kept(self):
        page = self.page
        bar = page.locator("#techNoteBar")
        page.evaluate("() => { FDIP.addNote('SETTINGS_NOT_RECORDED'); FDIP.addNote('X', '<b>twice</b>'); FDIP.addNote('X', '<b>twice</b>'); }")
        self.assertFalse(bar.is_visible())
        page.click("#openLogBtn")
        self.assertEqual(page.inner_text("#techNoteCount"), "2")
        listed = page.inner_text("#techNoteList")
        self.assertIn("cannot tell", listed)
        self.assertIn("<b>twice</b> (x2)", listed)
        page.check("#expertNotesToggle")
        page.click("#closeLogBtn")
        self.assertTrue(bar.is_visible())
        self.open()
        self.assertFalse(bar.is_visible(), "nothing to show yet")
        page.evaluate("() => FDIP.addNote('Y', 'again')")
        self.assertTrue(bar.is_visible())
        bar.click()
        page.uncheck("#expertNotesToggle")
        self.assertFalse(bar.is_visible())


if __name__ == "__main__":
    unittest.main()
