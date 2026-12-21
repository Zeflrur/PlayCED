# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import unittest
from tests._kernel_test_util import has_node, run_node_script

@unittest.skipUnless(has_node(), "Node.js not installed")
class TestKernelSolverModes(unittest.TestCase):
    def test_fill_packs_until_saturated_and_ranks_by_count(self):
        js = r'''
        (async () => {
          const cfg = {
            targetN: 999, maxSteps: 600, totalAttempts: 2, jitter: 0.25, patience: 35,
            legacy: { R: 48, r0: 10, mode: "tangent", bounded: true, topSeedCheck: true, stepDown: false,
              rExpr: "r_step * sqrt(n + offset)", tExpr: "n * tau / (phi ** 2) + offset * tau", rStep: 20, offset: 0 }
          };
          const res = await K.runPipeline({ solverMode: "fill", stack: "legacy", config: cfg,
            container: K.containerFor("circle", 48, null) }).result;
          const win = res.attempts.find(a => a.index === res.winner.winnerId);
          assert.strictEqual(res.status, "complete");
          assert.strictEqual(res.attempts.length, 2);
          assert(win.count >= 10 && win.count <= 23);
        })();
        '''
        run_node_script(js)

    def test_fit_halves_and_bisects_to_smallest_container(self):
        js = r'''
        (async () => {
          const cfg = {
            targetN: 7, maxSteps: 400, fitTolerance: 0.05,
            legacy: { R: 160, r0: 10, mode: "tangent", bounded: true, topSeedCheck: true, stepDown: false,
              rExpr: "r_step * sqrt(n + offset)", tExpr: "n * tau / (phi ** 2) + offset * tau", rStep: 20, offset: 0 }
          };
          const res = await K.runPipeline({ solverMode: "fit", stack: "legacy", config: cfg,
            container: K.containerFor("circle", 160, null) }).result;
          const win = res.attempts.find(a => a.index === res.winner.winnerId);
          assert.strictEqual(res.status, "complete");
          assert(win.count >= 7);
          assert(win.spec.overrides.scale < 0.35);
          assert(win.spec.container.params.R >= 29.5);
        })();
        '''
        run_node_script(js)

    def test_fit_falls_back_to_coarse_scan_when_monotonicity_breaks(self):
        js = r'''
        (() => {
          const fit = K.getSolverMode("fit"), g = K.getGeometry("default_circle_geometry");
          const base = K.containerFor("circle", 100, null), ck = g.containers[base.kind];
          const config = { container: base, targetN: 2, maxFitIters: 6, fitTolerance: 0.05 };
          const ctx = {
            config,
            limits: Object.assign({}, K.limits, { maxScaleFactor: 16 }),
            _fit: { lo: 0.25, hi: 0.5, bestScale: 0.5, phase: "bisect", dir: 0,
              rechecked: true, monotone: "ok", scanScales: [], scanIndex: 0, g, cfg: config }
          };
          const makeAttempt = (spec, index) => ({ index, status: "complete",
            unitMeta: [{ role: "primary" }, { role: "primary" }], spec });
          const recheck = makeAttempt({ overrides: { scale: 0.48 }, container: ck.scale(base, 0.48) }, 1);
          const attempts = [recheck];
          let spec = fit.adjustTarget(recheck, attempts, ctx);
          assert(spec, "a monotonicity violation must start a coarse scan");
          assert.strictEqual(ctx._fit.monotone, "violated");
          assert.strictEqual(ctx._fit.phase, "coarse_scan");

          const scales = [];
          while (spec) {
            scales.push(spec.overrides.scale);
            const attempt = makeAttempt(spec, attempts.length + 1);
            attempts.push(attempt);
            spec = fit.adjustTarget(attempt, attempts, ctx);
          }
          assert.strictEqual(scales.length, 5, "scan must respect the remaining maxFitIters budget");
          assert(scales.every((s, i) => i === 0 || s < scales[i - 1]), "scan scales must descend");
          assert(Math.abs(scales.at(-1) - 1 / 16) < 1e-12, "scan must include the minimum permitted scale");
          assert.strictEqual(fit.selectWinner(attempts, ctx).winnerId, attempts.at(-1).index,
            "winner selection must consider the smallest feasible coarse-scan result");
        })();
        '''
        run_node_script(js)

    def test_fit_empty_free_space_on_hole_consumed_container(self):
        js = r'''
        (async () => {
          const c = { kind: "disk", dim: 2, params: { R: 20 }, holes: [{ kind: "disk", params: { center: [0, 0], R: 25 }, margin: 0 }], inset: 0 };
          let errCode = null;
          try {
            await K.runPipeline({ solverMode: "fit", stack: "legacy",
              config: { targetN: 3, maxSteps: 100, legacy: { R: 20, topSeedCheck: true, stepDown: false, breach: 1.45, r0: 5, mode: "tangent", bounded: true, rExpr: "r_step * sqrt(n)", tExpr: "n * 2.4", rStep: 10, offset: 0 } },
              container: c }).result;
          } catch (e) { errCode = e.code || e.message; }
          assert.strictEqual(errCode, "EMPTY_FREE_SPACE");
        })();
        '''
        run_node_script(js)

if __name__ == "__main__":
    unittest.main()
