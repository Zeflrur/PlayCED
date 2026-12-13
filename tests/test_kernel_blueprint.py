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
