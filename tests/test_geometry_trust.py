# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""A geometry from outside: the record knows its code (KI-17), and wrong distances or bounds do not let an overlap through (KI-18)."""
import unittest

from tests._kernel_test_util import has_node, run_node_script

DISC = r'''
const disc = (id, more) => Object.assign({
  id, apiVersion: 1, dim: 2, axes: ["x", "y"].map(name => ({ name, kind: "spatial", weight: 1, unit: null })), orientation: { kind: "none", length: 0 }, shapes: { coin: { paramsSchema: { r: "number>0" }, pairsWith: ["coin"] } },
  epsilon: { pair: 1e-8, container: 1e-8 }, packSchema: { paramNames: ["r"] }, validateUnit: u => u.params.r > 0 ? [] : ["BAD"], canonicalize: u => Object.assign({}, u, { shape: "coin" }),
  bounds: (u, m) => ({ min: u.coords.map(v => v - u.params.r - (m || 0)), max: u.coords.map(v => v + u.params.r + (m || 0)) }), clearance: (a, b) => Math.hypot(a.coords[0] - b.coords[0], a.coords[1] - b.coords[1]) - a.params.r - b.params.r,
  containerClearance: (u, c) => c.params.half - u.params.r - Math.max(...u.coords.map(Math.abs)), measure: u => Math.PI * u.params.r ** 2,
  containers: { square: { bounds: c => ({ min: [-c.params.half, -c.params.half], max: [c.params.half, c.params.half] }), freeMeasure: c => 4 * c.params.half ** 2, scale: (c, s) => ({ kind: "square", dim: 2, params: { half: c.params.half * s }, holes: [], inset: 0 }) } } }, more);
const box = { kind: "square", dim: 2, params: { half: 40 }, holes: [], inset: 0 }, places = [[0, 0], [3, 0], [25, 0], [25.5, 1], [0, 25], [-25, 0]];
K.registerStage("propose", v => ({ unit: { id: null, coords: places[v.step - 1] || [30, 30], orientation: null, shape: "coin", params: { r: 5 } } }), { id: "coins" });
const run = async id => { const out = await K.runPipeline({ geometry: id, solverMode: "manual", stack: { seed: [], propose: ["coins"], adjust: [], validate: [], finalize: [] }, container: box, config: { targetN: 4, maxSteps: 6, tolerance: 0, totalAttempts: 1 } }).result; return out; };
'''


@unittest.skipUnless(has_node(), "Node.js not installed")
class GeometryTrustTest(unittest.TestCase):
    def test_wrong_geometries_are_stopped_and_say_why(self):
        run_node_script(DISC + r'''(async () => {
          K.registerGeometry(disc("good")); const good = await run("good"); assert.strictEqual(good.attempts[0].placed, 4, "a sound one runs as before");
          for (const [id, more, why] of [["point", { bounds: u => ({ min: u.coords.slice(), max: u.coords.slice() }) }, /bounds are too small/], ["oneway", { clearance: (a, b) => (a.coords[0] <= b.coords[0] ? 99 : Math.hypot(a.coords[0] - b.coords[0], a.coords[1] - b.coords[1]) - 10) }, /changes when the two units change places/]]) {
            K.registerGeometry(disc(id, more)); await assert.rejects(run(id), e => e.code === "GEOMETRY_UNSOUND" && why.test(e.message) && e.message.includes(id));
          }
          process.exit(0); })().catch(e => { console.error(e); process.exit(1); });''')

    def test_the_layout_check_does_not_believe_the_bounds(self):
        run_node_script(DISC + r'''(async () => {
          K.registerGeometry(disc("moved")); const bp = (await run("moved")).blueprint; assert.strictEqual(K.checkLayout(bp).ok, true);
          const worse = JSON.parse(JSON.stringify(bp)); worse.finalUnits[1].coords = worse.finalUnits[0].coords.map(v => v + 1); K.registerGeometry(disc("moved", { bounds: u => ({ min: u.coords.slice(), max: u.coords.slice() }) }));
          assert.strictEqual(K.checkLayout(worse).overlaps, 1, "found without the bounds");
          process.exit(0); })().catch(e => { console.error(e); process.exit(1); });''')

    def test_the_record_knows_the_code(self):
        run_node_script(DISC + r'''(async () => {
          K.registerGeometry(disc("told")); const bp = (await run("told")).blueprint, seen = b => K.verifyBlueprint(b, { mode: "recompute", allowSeedCode: true }).warnings.includes("PLUGIN_HASH_MISMATCH");
          assert(!seen(bp)); K.registerGeometry(disc("told", { measure: u => 3 * u.params.r ** 2 })); assert(seen(bp), "another measure"); K.registerGeometry(disc("told")); assert(!seen(bp), "the same code again");
          const c = disc("told"); c.containers.square.freeMeasure = () => 1; K.registerGeometry(c); assert(seen(bp), "code of its containers counts too"); K.registerGeometry(disc("told"));
          const own = K.getGeometry("default_circle_geometry"), head = K.hashCanonical({ id: own.id, apiVersion: own.apiVersion, dim: own.dim, shapes: own.shapes });
          const circles = K.runPipeline({ solverMode: "manual", config: { targetN: 3, maxSteps: 9, tolerance: 0, totalAttempts: 1, legacy: { R: 60, r0: 10, rExpr: "20 * sqrt(n)", tExpr: "n * 2.4", rStep: 20, mode: "raw", bounded: true } }, container: K.containerFor("circle", 60) });
          assert.strictEqual((await circles.result).blueprint.geometry.codeHash, head, "nothing changes for circles, so old and new runs still compare");
          process.exit(0); })().catch(e => { console.error(e); process.exit(1); });''')


if __name__ == "__main__":
    unittest.main()
