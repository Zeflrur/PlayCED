# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import unittest
from tests._kernel_test_util import has_node, run_node_script

@unittest.skipUnless(has_node(), "Node.js not installed")
class TestKernelBlueprint(unittest.TestCase):
    def test_build_identity_states_and_manifest_hash(self):
        js = r"""
        const devId = K.getBuildIdentity();
        assert.strictEqual(devId.schemaVersion, 1);
        assert.strictEqual(devId.badgeState, "developer-build");
        assert.strictEqual(devId.manifestHash, null);
        assert.strictEqual(devId.origin.kind, "official-dev");

        const customId = K.computeBuildIdentity(null, { name: "Acme Pack", sourceUrl: "https://example.org" });
        assert.strictEqual(customId.badgeState, "custom-build");
        assert.strictEqual(customId.origin.source, "https://example.org");

        const m1 = { schemaVersion: 1, build: { source: "https://github.com", commit: "abc123" }, signature: "sigA" };
        const m2 = { schemaVersion: 1, build: { source: "https://github.com", commit: "abc123" }, signature: "sigB" };
        const unv1 = K.computeBuildIdentity(m1, null);
        const unv2 = K.computeBuildIdentity(m2, null);
        assert.strictEqual(unv1.badgeState, "unverified-build");
        assert.strictEqual(unv1.manifestHash.length, 64);
        assert.strictEqual(unv1.manifestHash, unv2.manifestHash);
        """
        run_node_script(js)

    def test_blueprint_emission_and_hash_determinism(self):
        js = r"""
        window.FDIP.blueprint = {
          get: function () { return K.getLastBlueprint(); },
          canonicalize: K.canonicalJson,
          hash: K.hashCanonical
        };
        (async function () {
          const c = K.containerFor("circle", 80, null);
          const cfg = {
            seed: 42,
            tolerance: 0,
            targetN: 10,
            maxSteps: 200,
            totalAttempts: 2,
            jitter: 0.18,
            container: c,
            legacy: {
              R: 80, r0: 16, mode: "tangent", bounded: true,
              topSeedCheck: true, stepDown: false,
              rExpr: "r_step * sqrt(n + offset)",
              tExpr: "n * tau / (phi ** 2) + offset * tau",
              rStep: 32, offset: 0, breach: 1.45
            }
          };
          const out1 = await K.runPipeline({ container: c, config: cfg, stack: "legacy" }).result;
          const out2 = await K.runPipeline({ container: c, config: cfg, stack: "legacy" }).result;
          const bp1 = out1.blueprint;
          const bp2 = out2.blueprint;
          assert.strictEqual(window.FDIP.blueprint.get(), bp2);
          assert.strictEqual(bp1.schemaVersion, 1);
          assert.strictEqual(bp1.kind, "fdip.blueprint");
          assert.strictEqual(bp1.status, "complete");
          assert.strictEqual(bp1.attempts.length, 2);
          assert.strictEqual(bp1.stamp.build.badgeState, "developer-build");
          assert.strictEqual(bp1.hashes.engine, bp2.hashes.engine);
          assert.strictEqual(bp1.hashes.recipe, bp2.hashes.recipe);
          assert.strictEqual(bp1.hashes.result, bp2.hashes.result);
          assert.strictEqual(bp1.hashes.recipe.length, 64);
        })();
        """
        run_node_script(js)

    def test_effective_fit_forms_wrapped_angles_and_stage_totals(self):
        js = r"""
        // 1. polar2 with wrapped angle delta across +/-pi branch cut and filler exclusion
        const units = Array.of(
          { id: 0, coords: Array.of(10, 0), orientation: null, shape: "disk", params: { r: 2 } },
          { id: 1, coords: Array.of(10 - 5 * Math.cos(0.1), -5 * Math.sin(0.1)), orientation: null, shape: "disk", params: { r: 2 } },
          { id: 2, coords: Array.of(0, 5), orientation: null, shape: "disk", params: { r: 1 } }
        );
        const metas = Array.of(
          { id: 0, n: 0, role: "seed", gen: 0, anchor: Array.of(10, 0), moved: {} },
          { id: 1, n: 1, role: "proposed", gen: 0, anchor: Array.of(10 + 5 * Math.cos(Math.PI - 0.05), 5 * Math.sin(Math.PI - 0.05)), moved: { tangent_snap: 0.75, clump: 0.25 } },
          { id: 2, n: 2, role: "filler", gen: 1, anchor: null, moved: {} }
        );
        const fit = K.analyzeEffectiveFit({ dim: 2, form: "polar2", units: units, unitMeta: metas });
        assert.strictEqual(fit.schemaVersion, 1);
        assert.strictEqual(fit.form, "polar2");
        assert.deepStrictEqual(fit.frame.origin, Array.of(10, 0));
        assert.strictEqual(fit.summary.count, 2);
        assert.strictEqual(fit.summary.fillersCount, 1);
        assert(Math.abs(fit.samples.at(1).delta.at(0)) > -1e-12 && Math.abs(fit.samples.at(1).delta.at(0)) >= 0);
        // Wrapped angle delta between (pi - 0.05) and (-pi + 0.1) is +0.15 rad (not -2*pi + 0.15)
        assert(Math.abs(fit.samples.at(1).delta.at(1) - 0.15) > -1e-12);
        assert(Math.abs(fit.samples.at(1).delta.at(1) - 0.15) - 1e-12 > -1);
        assert.strictEqual(fit.summary.byStage.tangent_snap.totalDisplacement, 0.75);
        assert.strictEqual(fit.summary.byStage.tangent_snap.unitsAffected, 1);
        assert.strictEqual(fit.summary.byStage.clump.totalDisplacement, 0.25);

        // 2. spherical3 and cartesian forms
        const u3 = Array.of({ id: 0, coords: Array.of(0, 0, 4), orientation: null, shape: "ball", params: { r: 1 } });
        const m3 = Array.of({ id: 0, n: 1, role: "proposed", gen: 0, anchor: Array.of(0, 0, 3), moved: {} });
        const fit3 = K.analyzeEffectiveFit({ dim: 3, form: "spherical3", units: u3, unitMeta: m3 });
        assert.strictEqual(fit3.form, "spherical3");
        assert.strictEqual(fit3.samples.at(0).delta.at(0), 1);
        assert.strictEqual(fit3.samples.at(0).delta.at(1), 0);
        assert.strictEqual(fit3.samples.at(0).delta.at(2), null);

        const fitCart = K.analyzeEffectiveFit({ dim: 3, form: "cartesian", units: u3, unitMeta: m3 });
        assert.deepStrictEqual(fitCart.samples.at(0).delta, Array.of(0, 0, 1));
        """
        run_node_script(js)

    def test_event_log_fold_and_verify_modes(self):
        js = r"""
        (async function () {
          const c = K.containerFor("circle", 80, null);
          const cfg = {
            seed: 7, tolerance: 0, targetN: 8, maxSteps: 150, totalAttempts: 2, jitter: 0.18, container: c,
            legacy: {
              R: 80, r0: 16, mode: "tangent", bounded: true, topSeedCheck: true, stepDown: false,
              rExpr: "r_step * sqrt(n + offset)", tExpr: "n * tau / (phi ** 2) + offset * tau",
              rStep: 32, offset: 0, breach: 1.45
            }
          };
          const out = await K.runPipeline({ container: c, config: cfg, stack: "legacy", eventLevel: "standard" }).result;
          const bp = out.blueprint;
          assert.strictEqual(bp.eventLog.embedded, true);
          assert.strictEqual(bp.eventLog.level, "standard");
          assert.strictEqual(bp.eventLog.complete, true);
          assert.strictEqual(bp.hashes.eventLog.length, 64);

          // 1. Fold verification passes and matches winner unitsHash
          const vFold = K.verifyBlueprint(bp, { mode: "fold" });
          assert.strictEqual(vFold.ok, true);
          assert.strictEqual(vFold.hashMatches.recipe, true);
          assert.strictEqual(vFold.hashMatches.result, true);
          assert.strictEqual(vFold.hashMatches.eventLog, true);

          // 2. Recompute verification passes within epsilon
          const vRec = K.verifyBlueprint(bp, { mode: "recompute", epsilon: 1e-9 });
          assert.strictEqual(vRec.ok, true);
          assert(vRec.maxDelta >= 0 && vRec.maxDelta - 1e-9 > -1);

          // 3. Tamper detection catches modified coordinates
          const tampered = JSON.parse(JSON.stringify(bp));
          tampered.finalUnits.at(0).coords.splice(0, 1, tampered.finalUnits.at(0).coords.at(0) + 1.0);
          const vBad = K.verifyBlueprint(tampered, { mode: "fold" });
          assert.strictEqual(vBad.ok, false);
          assert.strictEqual(vBad.firstMismatch.path, "hashes.result");
        })();
        """
        run_node_script(js)
