# SPDX-License-Identifier: AGPL-3.0-or-later
import unittest

from tests._kernel_test_util import has_node, run_node_script


@unittest.skipUnless(has_node(), "node not installed")
class RunRecordTest(unittest.TestCase):
    def test_record_matches_blueprint(self):
        run_node_script("""
        (async () => {
          const c = K.containerFor("circle", 80, null);
          const cfg = { seed: 42, tolerance: 0, targetN: 10, maxSteps: 200, totalAttempts: 2,
            jitter: 0.18, container: c, legacy: { R: 80, r0: 16, mode: "tangent", bounded: true,
            topSeedCheck: true, stepDown: false, rExpr: "r_step * sqrt(n + offset)",
            tExpr: "n * tau / (phi ** 2) + offset * tau", rStep: 32, offset: 0, breach: 1.45 } };
          const rec = await K.run({ container: c, config: cfg, stack: "legacy" });
          assert.strictEqual(rec.status, "complete");
          assert.ok(rec.blueprint && rec.count > 0);
          assert.strictEqual(rec.units.length, rec.count);
          const w = rec.attempts.find(a => a.index === rec.winnerId);
          assert.strictEqual(rec.unitsHash, w.unitsHash);
        })().catch(e => { console.error(e); process.exit(1); });
        """)
