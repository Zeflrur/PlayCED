# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Regression tests for the 2026-12-13 pre-showcase audit."""
import os
import shutil
import subprocess
import unittest

from tests._kernel_test_util import ROOT, has_node, run_node_script

PRELUDE = r'''
const L = (o) => Object.assign({ R: 160, r0: 16, mode: "tangent", bounded: true, topSeedCheck: true, stepDown: false,
  rExpr: "r_step * sqrt(n + offset)", tExpr: "n * tau / (phi ** 2) + offset * tau", rStep: 32, offset: 0, breach: 1.45 }, o || {});
const run = (mode, config, container) => K.runPipeline({ solverMode: mode, stack: "legacy", config, container }).result;
const circle = (R) => K.containerFor("circle", R, null);
const winner = (r) => r.attempts.find(a => a.index === r.winner.winnerId);
const primaries = (a) => a.unitMeta.filter(m => m.role !== "filler").length;
const unit3 = (x, r) => ({ id: 0, coords: [x, 0, 0], orientation: null, shape: "sphere", params: { r } });
'''


def js(body):
    run_node_script(PRELUDE + "(async () => {\n" + body + "\n})();")


@unittest.skipUnless(has_node(), "Node.js not installed")
class TestAuditSolverModes(unittest.TestCase):
    def test_fit_counts_primary_units_not_fillers(self):
        js(r'''const r = await run("fit", { targetN: 55, maxSteps: 600, legacy: L({ stepDown: true }) }, circle(160));
        assert(primaries(winner(r)) >= 55, "primaries " + primaries(winner(r)));''')

    def test_fit_without_a_feasible_size_reports_infeasible(self):
        js(r'''const r = await run("fit", { targetN: 30, maxSteps: 10, legacy: L() }, circle(160));
        assert.strictEqual(r.status, "infeasible");
        assert.strictEqual(r.blueprint.status, "infeasible");''')

    def test_fit_n_zero_is_empty_in_2d_and_nd(self):
        js(r'''const r = await run("fit", { targetN: 0, maxSteps: 10, legacy: L() }, circle(160));
        assert.strictEqual(winner(r).count, 0);
        assert.strictEqual(r.blueprint.metrics.core.density, null);
        const nd = await K.runPipeline({ solverMode: "fit", geometry: "default_nd_sphere_geometry",
          stack: { seed: [], propose: [], adjust: [], validate: [], finalize: [] },
          config: { geometry: "default_nd_sphere_geometry", targetN: 0, maxSteps: 1 },
          container: { kind: "hyperball", dim: 3, params: { R: 5 }, holes: [], inset: 0 } }).result;
        assert.strictEqual(nd.status, "complete");''')

    def test_fit_that_grows_seeds_the_larger_container_and_verifies(self):
        js(r'''const r = await run("fit", { targetN: 20, maxSteps: 400, legacy: L({ R: 40 }) }, circle(40));
        const w = winner(r), R = w.spec.container.params.R;
        assert(R > 40);
        assert(Math.abs(w.units[0].coords[1] - (R - 16)) <= 1.0, "seed " + w.units[0].coords[1] + " R " + R);
        const v = K.verifyBlueprint(r.blueprint, { mode: "fold" });
        assert.strictEqual(v.ok, true, JSON.stringify(v.firstMismatch));''')


@unittest.skipUnless(has_node(), "Node.js not installed")
class TestAuditBlueprint(unittest.TestCase):
    def test_honest_runs_verify_with_non_default_settings(self):
        js(r'''for (const cfg of [
          { targetN: 20, maxSteps: 200, legacy: L({ topSeedCheck: false }) },
          { targetN: 20, maxSteps: 11, legacy: L() },
          { targetN: 20, maxSteps: 400, tolerance: 4, legacy: L({ R: 200, r0: 30, rStep: 68, stepDown: true }) }]) {
          const bp = (await run("manual", cfg, circle(cfg.legacy.R))).blueprint;
          for (const mode of ["fold", "recompute"]) {
            const v = K.verifyBlueprint(bp, { mode });
            assert.strictEqual(v.ok, true, mode + " " + JSON.stringify(v.firstMismatch));
          }
        }''')

    def test_recipe_hash_sees_run_settings(self):
        js(r'''const a = await run("manual", { targetN: 10, maxSteps: 200, legacy: L() }, circle(160));
        const b = await run("manual", { targetN: 10, maxSteps: 11, legacy: L({ topSeedCheck: false }) }, circle(160));
        assert.notStrictEqual(a.blueprint.hashes.recipe, b.blueprint.hashes.recipe);''')

    def test_imported_formula_is_not_executed_without_consent(self):
        js(r'''const bp = JSON.parse(JSON.stringify((await run("manual", { targetN: 5, maxSteps: 50, legacy: L() }, circle(160))).blueprint));
        bp.seedExpression.terms[0].source = "(globalThis.PWNED = 1, 50)";
        const parts = { space: bp.space, geometry: bp.geometry, container: bp.container, config: bp.config,
          seedExpression: bp.seedExpression, constraintStack: bp.constraintStack };
        bp.hashes.recipe = K.hashCanonical(parts);
        const v = K.verifyBlueprint(bp, { mode: "recompute" });
        assert.strictEqual(v.ok, null);
        assert(v.warnings.includes("SEED_CODE_NOT_CONFIRMED"));
        assert.strictEqual(globalThis.PWNED, undefined);''')

    def test_jcs_rejects_lone_surrogates_only(self):
        js(r'''const hi = String.fromCharCode(0xd800), pair = String.fromCodePoint(0x1f680);
        assert.throws(() => K.canonicalJson(hi), e => e.code === "BAD_STRING");
        assert.throws(() => K.canonicalJson({ [hi]: 1 }), e => e.code === "BAD_STRING");
        assert.strictEqual(K.canonicalJson(pair), JSON.stringify(pair));''')


@unittest.skipUnless(has_node(), "Node.js not installed")
class TestAuditMathAndContainers(unittest.TestCase):
    def test_energy_settle_pushes_overlapping_units_apart(self):
        js(r'''const disk = (x) => ({ id: null, coords: [x, 0], orientation: null, shape: "disk", params: { r: 5 } });
        K.registerConstraintTerm({ id: "none", apiVersion: 1, kind: "soft", unitEnergy: () => 0, unitGradient: () => [0, 0] });
        for (const [role, xs] of [["proposed", [-4, 4]], ["fixed", [0, 2]], ["proposed", [0, 0]]]) {
          const id = "seed_" + role + xs.join("_");
          K.registerStage("seed", () => ({ schemaVersion: 1, ops: xs.map((x, i) => ({ op: "add", unit: disk(x), role: i ? "proposed" : role })) }), { id });
          const res = K.runAttemptSync({ stack: { seed: [id], propose: [], adjust: ["energy_settle"], validate: [], finalize: [] },
            config: { targetN: 0, maxSteps: 0, settle: { mode: "energy", termIds: ["none"], maxIter: 80 } } },
            { label: "e", container: null, countLimit: 0, overrides: {} }, 1);
          const d = Math.abs(res.units[0].coords[0] - res.units[1].coords[0]);
          assert(d > 9.9, role + " " + xs + " distance " + d);
        }''')

    def test_nd_holes_honour_center_and_malformed_regions_reject(self):
        js(r'''const g = K.getGeometry("default_nd_sphere_geometry");
        const holed = { kind: "hyperball", params: { R: 10 }, holes: [{ kind: "hyperball", params: { center: [6, 0, 0], R: 2 } }] };
        assert.strictEqual(g.isContained(unit3(6, 1), holed), false);
        assert.strictEqual(g.isContained(unit3(0, 1), holed), true);
        for (const c of [{ kind: "hyperball", params: {} },
          { kind: "sdf", params: { sdf: [1], origin: [0, 0, 0], spacing: 1, dims: [2, 2, 2] } },
          { kind: "sdf", params: { sdf: [-5, 7], origin: [0, 0, 0], spacing: 1, dims: [1, 1, 2] } }])
          assert.strictEqual(g.isContained(unit3(0, 0.1), c), false, c.kind);''')

    def test_circle_free_measure_is_net_of_holes(self):
        js(r'''const g = K.getGeometry("default_circle_geometry");
        const hole = (x) => ({ kind: "disk", params: { center: [x, 0], R: 9 } });
        const c = (holes) => ({ kind: "disk", params: { R: 10 }, holes, inset: 0 });
        assert(Math.abs(g.containers.disk.freeMeasure(c([hole(0)])) - Math.PI * 19) < 1e-9);
        assert(Math.abs(g.containers.disk.freeMeasure(c([hole(50)])) - Math.PI * 100) < 1e-9);''')


# Judged by plain geometry, never by the engine's own predicates or the 0.3.1 golden record.
CLUMP = r'''
const half = 60, r = 8, allow = -2.4;                       // square box, 2.4 px gap required
const inside = (x, y, q) => Math.abs(x) <= half - q + 1e-6 && Math.abs(y) <= half - q + 1e-6;
function clump(bounded, allowance, units) {
  let hook = null;
  const api = { registerSkeleton: m => m.mount(api), getSessions: () => [], getConfig: () => ({ r0: r, bounded }), addToolbarButton() {},
    onSweepComplete(f) { hook = f; }, containsCircle: bounded ? inside : () => true,
    getAllowedOverlapUnits: () => allowance };
  const mod = new Function("FDIP", PAYLOAD)(api);
  if (mod && typeof mod.init === "function") mod.init(api);
  const session = { units: units.map(u => Object.assign({}, u)), eta: 0.5, rEff: 99 };
  hook(session, [session]);
  return session;
}
const at = (x, y) => ({ x, y, r, gen: 0 });
const minGap = (us) => Math.min(...us.flatMap((a, i) => us.slice(i + 1).map(b => Math.hypot(a.x - b.x, a.y - b.y) - a.r - b.r)));
'''


@unittest.skipUnless(has_node(), "Node.js not installed")
class TestAuditClumping(unittest.TestCase):
    def run_clump(self, body):
        with open(os.path.join(ROOT, "plugins", "tolerance_and_clumping.js"), encoding="utf-8") as f:
            run_node_script(CLUMP + body, payload=f.read())

    def test_clumping_keeps_the_host_gap_and_container_efficiency(self):
        self.run_clump(r'''const s = clump(true, allow, [at(0, 50), at(-40, -40), at(40, -40), at(40, 10)]);
        assert(minGap(s.units) >= -allow - 0.01, "gap " + minGap(s.units));
        assert(s.units.every(u => inside(u.x, u.y, u.r)));
        assert.strictEqual(s.eta, 0.5);
        const reach = Math.max(...s.units.map(u => Math.hypot(u.x, u.y) + u.r));
        assert(Math.abs(s.rEff - reach) < 1e-9, "rEff " + s.rEff + " vs " + reach);''')

    def test_clumping_never_moves_a_unit_out_of_a_concave_container(self):
        self.run_clump(r'''const inL = (x, y, q) => inside(x, y, q) && (x <= -q || y >= q);   // top-right of an L is cut away
        let hook = null;
        const api = { registerSkeleton: m => m.mount(api), getSessions: () => [], getConfig: () => ({ r0: r, bounded: true }), addToolbarButton() {},
          onSweepComplete(f) { hook = f; }, containsCircle: inL, getAllowedOverlapUnits: () => 0 };
        const mod = new Function("FDIP", PAYLOAD)(api);
        if (mod && typeof mod.init === "function") mod.init(api);
        const s = { units: [at(40, 40), at(-40, -40), at(-40, 0)] };
        assert(s.units.every(u => inL(u.x, u.y, u.r)));
        hook(s, [s]);
        assert(s.units.every(u => inL(u.x, u.y, u.r)), JSON.stringify(s.units));''')


class TestAuditRepo(unittest.TestCase):
    @unittest.skipUnless(shutil.which("git") and os.path.isdir(os.path.join(ROOT, ".git")), "not a git checkout")
    def test_every_test_file_is_tracked_by_git(self):
        tracked = set(subprocess.check_output(("git", "-C", ROOT, "ls-files", "tests"), text=True).split("\n"))
        missing = [n for n in os.listdir(os.path.join(ROOT, "tests"))
                   if n.endswith(".py") and "tests/" + n not in tracked]
        self.assertEqual(missing, [], "Nothing is broken: git does not know these new test files yet. Run git add -A, then this passes")


class TestAuditBrowser(unittest.TestCase):
    """Fit must really resize in the page. Skipped without playwright and Chromium."""

    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
            cls.pw = sync_playwright().start()
            cls.browser = cls.pw.chromium.launch()
        except Exception as exc:
            raise unittest.SkipTest("playwright/chromium unavailable: %s" % exc)
        import socketserver
        import threading
        import fdip_host
        cls.httpd = socketserver.TCPServer(("127.0.0.1", 0), fdip_host.ModularHandler)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d/" % cls.httpd.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.browser.close()
        cls.pw.stop()

    def test_run_in_fit_mode_shrinks_the_container_and_v1_disables_modes(self):
        page = self.browser.new_page()
        page.goto(self.url)
        page.wait_for_timeout(800)
        page.select_option("#solveModeSelect", "fit")
        page.fill("#targetNNum", "8")
        page.click("#toggleRunBtn")
        page.wait_for_selector("#completionPrompt.show", timeout=90000)
        self.assertLess(page.evaluate("getContainerOutline().R"), 120)
        self.assertTrue(page.evaluate("window.FDIP.blueprint.get() !== null"))
        page.evaluate("window.FDIP.kernel.setEngine('v2')")
        self.assertEqual(page.title().count("[KERNEL v2]"), 1)
        page.goto(self.url + "?engine=v1")
        page.wait_for_timeout(500)
        self.assertTrue(page.is_disabled("#solveModeSelect"))
        page.close()


if __name__ == "__main__":
    unittest.main()
