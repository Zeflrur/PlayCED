# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import unittest
from tests._kernel_test_util import has_node, run_node_script

@unittest.skipUnless(has_node(), "Node.js not installed")
class TestKernelQubo(unittest.TestCase):
    def test_constraint_term_gradient_and_energy_settle(self):
        js = r"""
        let badCaught = false;
        try {
          K.registerConstraintTerm({
            id: "bad_grad", apiVersion: 1, kind: "soft", weight: 1,
            unitEnergy: function (u) { return u.coords.at(0) * u.coords.at(0); },
            unitGradient: function () { return Array.of(99, 0); }
          });
        } catch (e) { badCaught = e.code === "BAD_GRADIENT"; }
        assert.strictEqual(badCaught, true);

        K.registerConstraintTerm({
          id: "origin_pull", apiVersion: 1, kind: "soft", weight: 1.0,
          unitEnergy: function (u) { return 0.5 * (u.coords.at(0) * u.coords.at(0) + u.coords.at(1) * u.coords.at(1)); },
          unitGradient: function (u) { return Array.of(u.coords.at(0), u.coords.at(1)); }
        });

        const g = K.getGeometry("default_circle_geometry");
        const st = new K.RunState(g, K.limits);
        st.addCommitted({ id: 0, coords: Array.of(10, 0), orientation: null, shape: "disk", params: { r: 2 } }, { id: 0, role: "proposed" });
        st.addCommitted({ id: 1, coords: Array.of(-10, 0), orientation: null, shape: "disk", params: { r: 2 } }, { id: 1, role: "proposed" });
        const eBefore = K.evaluateEnergy(st.units(), null, Array.of("origin_pull"), {}).total;

        const r = K.runAttemptSync({
          geometry: "default_circle_geometry",
          stack: { seed: Array.of(), propose: Array.of(), adjust: Array.of("energy_settle"), validate: Array.of(), finalize: Array.of() },
          config: { targetN: 0, maxSteps: 0, tolerance: 0, settle: { mode: "energy", termIds: Array.of("origin_pull"), maxIter: 40 } }
        }, { label: "E", container: null, countLimit: 0, overrides: {} }, 1);
        assert.strictEqual(r.status, "complete");
        """
        run_node_script(js)

    def test_compile_decode_and_score_qubo_samples(self):
        js = r"""
        const c = K.containerFor("circle", 30, null);
        const cands = Array.of(
          { coords: Array.of(0, 0), shape: "disk", params: { r: 10 } },
          { coords: Array.of(5, 0), shape: "disk", params: { r: 10 } },
          { coords: Array.of(0, 20), shape: "disk", params: { r: 10 } }
        );
        const compiled = K.compileQUBO({ container: c, config: { tolerance: 0 } }, cands);
        assert.strictEqual(compiled.schemaVersion, 1);
        assert.strictEqual(compiled.numVars, 3);
        assert.strictEqual(compiled.hardConstraintPairs, 1);

        const ranked = K.scoreQuboSamples(Array.of(Array.of(1, 1, 0), Array.of(1, 0, 1)), compiled);
        assert.strictEqual(ranked.best.count, 2);
        assert.strictEqual(ranked.best.feasible, true);
        const badSample = ranked.samples.find(function (s) { return s.sampleIndex === 0; });
        assert.strictEqual(badSample.feasible, false);
        assert.strictEqual(badSample.count, 1);
        """
        run_node_script(js)
