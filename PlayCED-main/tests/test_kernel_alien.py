# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import unittest
from tests._kernel_test_util import has_node, run_node_script

@unittest.skipUnless(has_node(), "Node.js not installed")
class TestKernelAlien(unittest.TestCase):
    def test_1d_3d_2d_box_and_custom_stages(self):
        js = r"""
// 1. 1D interval geometry + patch-returning Adjust stage
K.registerGeometry({
  id: "alien_1d", apiVersion: 1, dim: 1,
  axes: Array.of({ name: "x", kind: "spatial", weight: 1, unit: "m" }),
  orientation: { kind: "none", length: 0 },
  shapes: { seg: { paramsSchema: { h: "number>0" }, pairsWith: Array.of("seg") } },
  epsilon: { pair: 1e-9, container: 1e-9 }, packSchema: { paramNames: Array.of("h") },
  validateUnit: (u) => (u && Array.isArray(u.coords) && u.coords.length === 1 && u.params && u.params.h > 0) ? Array.of() : Array.of("BAD"),
  canonicalize: (u) => ({ id: u.id, coords: Array.of(u.coords.at(0)), orientation: null, shape: "seg", params: { h: u.params.h } }),
  bounds: (u, m) => { const d = u.params.h + (m || 0); return { min: Array.of(u.coords.at(0) - d), max: Array.of(u.coords.at(0) + d) }; },
  clearance: (a, b) => Math.abs(a.coords.at(0) - b.coords.at(0)) - (a.params.h + b.params.h),
  containerClearance: (u, c) => { const d = u.params.h + (c.inset || 0); return Math.min(u.coords.at(0) - d, c.params.L - (u.coords.at(0) + d)); },
  measure: (u) => 2 * u.params.h,
  containers: { line: { bounds: (c) => ({ min: Array.of(0), max: Array.of(c.params.L) }), freeMeasure: (c) => c.params.L, scale: (c, s) => ({ kind: "line", dim: 1, params: { L: c.params.L * s }, holes: Array.of(), inset: 0 }) } }
});
K.registerStage("propose", (v) => ({ unit: { id: null, coords: Array.of(1 + v.step * 2.2), orientation: null, shape: "seg", params: { h: 1 } } }), { id: "a1d_prop" });
K.registerStage("adjust", (v) => (v.step % 2 === 1) ? { schemaVersion: 1, ops: Array.of({ op: "update", id: v.candidate.id, set: { coords: Array.of(v.candidate.unit.coords.at(0) + 0.05) } }) } : null, { id: "a1d_adj", scope: "step", order: 20 });

const r1 = K.runAttemptSync({
  geometry: "alien_1d", solverMode: "manual",
  stack: { seed: Array.of(), propose: Array.of("a1d_prop"), adjust: Array.of("a1d_adj"), validate: Array.of(), finalize: Array.of() },
  config: { targetN: 4, maxSteps: 10, tolerance: 0 }
}, { label: "1D", container: { kind: "line", dim: 1, params: { L: 12 }, holes: Array.of(), inset: 0 }, countLimit: 4, overrides: {} }, 1);
assert.strictEqual(r1.count, 4);
assert(Math.abs(r1.eta - (8 / 12)) < 1e-12);
assert(Math.abs(r1.units.at(0).coords.at(0) - 3.25) < 1e-12);

// 2. 3D ball-in-cube geometry + custom terminal stop rule
K.registerGeometry({
  id: "alien_3d", apiVersion: 1, dim: 3,
  axes: Array.of({ name: "x", kind: "spatial", weight: 1, unit: null }, { name: "y", kind: "spatial", weight: 1, unit: null }, { name: "z", kind: "spatial", weight: 1, unit: null }),
  orientation: { kind: "none", length: 0 },
  shapes: { ball: { paramsSchema: { r: "number>0" }, pairsWith: Array.of("ball") } },
  epsilon: { pair: 1e-7, container: 1e-7 }, packSchema: { paramNames: Array.of("r") },
  validateUnit: (u) => (u && Array.isArray(u.coords) && u.coords.length === 3 && u.params && u.params.r > 0) ? Array.of() : Array.of("BAD"),
  canonicalize: (u) => ({ id: u.id, coords: u.coords.slice(), orientation: null, shape: "ball", params: { r: u.params.r } }),
  bounds: (u, m) => { const d = u.params.r + (m || 0); return { min: u.coords.map(v => v - d), max: u.coords.map(v => v + d) }; },
  clearance: (a, b) => Math.hypot(a.coords.at(0) - b.coords.at(0), a.coords.at(1) - b.coords.at(1), a.coords.at(2) - b.coords.at(2)) - (a.params.r + b.params.r),
  containerClearance: (u, c) => Math.min(...u.coords.map(v => c.params.half - (u.params.r + (c.inset || 0)) - Math.abs(v))),
  measure: (u) => (4 / 3) * Math.PI * Math.pow(u.params.r, 3),
  containers: { cube: { bounds: (c) => ({ min: Array.of(-c.params.half, -c.params.half, -c.params.half), max: Array.of(c.params.half, c.params.half, c.params.half) }), freeMeasure: (c) => Math.pow(2 * c.params.half, 3), scale: (c, s) => ({ kind: "cube", dim: 3, params: { half: c.params.half * s }, holes: Array.of(), inset: 0 }) } }
});
const pts3 = Array.of(Array.of(-2, -2, -2), Array.of(2, -2, -2), Array.of(-2, 2, -2), Array.of(2, 2, -2));
K.registerStage("propose", (v) => pts3.at(v.step - 1) ? { unit: { id: null, coords: pts3.at(v.step - 1), orientation: null, shape: "ball", params: { r: 2 } } } : null, { id: "a3d_prop" });
K.registerStage("validate", (v) => v.count >= 3 ? { ok: false, violations: Array.of({ code: "QUOTA", unitIds: Array.of(v.candidate.id), shortfall: 0, severity: "hard", terminal: true, message: "Target quota met" }) } : { ok: true, violations: Array.of() }, { id: "a3d_stop" });

const r3 = K.runAttemptSync({
  geometry: "alien_3d", solverMode: "manual",
  stack: { seed: Array.of(), propose: Array.of("a3d_prop"), adjust: Array.of(), validate: Array.of("a3d_stop"), finalize: Array.of() },
  config: { targetN: 10, maxSteps: 10, tolerance: 0 }
}, { label: "3D", container: { kind: "cube", dim: 3, params: { half: 5 }, holes: Array.of(), inset: 0 }, countLimit: 10, overrides: {} }, 1);
assert.strictEqual(r3.count, 3);
assert.strictEqual(r3.outcome, "Target quota met");

// 3. Non-circular 2D AABB rectangle geometry
K.registerGeometry({
  id: "alien_2d_box", apiVersion: 1, dim: 2,
  axes: Array.of({ name: "x", kind: "spatial", weight: 1, unit: null }, { name: "y", kind: "spatial", weight: 1, unit: null }),
  orientation: { kind: "none", length: 0 },
  shapes: { box: { paramsSchema: { hw: "number>0", hh: "number>0" }, pairsWith: Array.of("box") } },
  epsilon: { pair: 1e-8, container: 1e-8 }, packSchema: { paramNames: Array.of("hw", "hh") },
  validateUnit: (u) => (u && Array.isArray(u.coords) && u.coords.length === 2 && u.params.hw > 0 && u.params.hh > 0) ? Array.of() : Array.of("BAD"),
  canonicalize: (u) => ({ id: u.id, coords: u.coords.slice(), orientation: null, shape: "box", params: { hw: u.params.hw, hh: u.params.hh } }),
  bounds: (u, m) => { const d = m || 0; return { min: Array.of(u.coords.at(0) - u.params.hw - d, u.coords.at(1) - u.params.hh - d), max: Array.of(u.coords.at(0) + u.params.hw + d, u.coords.at(1) + u.params.hh + d) }; },
  clearance: (a, b) => Math.max(Math.abs(a.coords.at(0) - b.coords.at(0)) - (a.params.hw + b.params.hw), Math.abs(a.coords.at(1) - b.coords.at(1)) - (a.params.hh + b.params.hh)),
  containerClearance: (u, c) => Math.min(c.params.W - u.params.hw - Math.abs(u.coords.at(0)), c.params.H - u.params.hh - Math.abs(u.coords.at(1))),
  measure: (u) => 4 * u.params.hw * u.params.hh,
  containers: { rect: { bounds: (c) => ({ min: Array.of(-c.params.W, -c.params.H), max: Array.of(c.params.W, c.params.H) }), freeMeasure: (c) => 4 * c.params.W * c.params.H, scale: (c, s) => ({ kind: "rect", dim: 2, params: { W: c.params.W * s, H: c.params.H * s }, holes: Array.of(), inset: 0 }) } }
});
K.registerStage("propose", (v) => ({ unit: { id: null, coords: Array.of(v.step === 1 ? -2 : 2, 0), orientation: null, shape: "box", params: { hw: 2, hh: 3 } } }), { id: "a2d_prop" });

const r2 = K.runAttemptSync({
  geometry: "alien_2d_box", solverMode: "manual",
  stack: { seed: Array.of(), propose: Array.of("a2d_prop"), adjust: Array.of(), validate: Array.of(), finalize: Array.of() },
  config: { targetN: 2, maxSteps: 5, tolerance: 0 }
}, { label: "2D", container: { kind: "rect", dim: 2, params: { W: 4, H: 3 }, holes: Array.of(), inset: 0 }, countLimit: 2, overrides: {} }, 1);
assert.strictEqual(r2.count, 2);
assert.strictEqual(r2.eta, 1.0);

// 4. A solver mode with its own stop rule, on the 3D geometry: stop once a tenth of the cube is full.
K.registerSolverMode({
  id: "alien_tenth", apiVersion: 1, name: "Until a tenth is full", controls: Array.of(), free: "units", parallelism: "independent", capabilities: Array.of(),
  begin: (config) => ({ label: "tenth", container: { kind: "cube", dim: 3, params: { half: 5 }, holes: Array.of(), inset: 0 }, countLimit: 50, overrides: {} }),
  shouldContinue: (p) => p.placed * (4 / 3) * Math.PI >= 100 ? { continue: false, reason: "a tenth is full" } : { continue: true },
  adjustTarget: () => null,
  selectWinner: (attempts) => ({ winnerId: attempts.at(0).index, ranking: Array.of({ attemptId: attempts.at(0).index, key: Array.of(1) }) }),
  describeResult: () => ({ headline: "tenth", free: null })
});
K.registerStage("propose", (v) => ({ unit: { id: null, coords: Array.of(-4 + 2 * (v.count % 5), -4 + 2 * (Math.floor(v.count / 5) % 5), -4 + 2 * Math.floor(v.count / 25)), orientation: null, shape: "ball", params: { r: 1 } } }), { id: "a3d_grid" });
(async () => {
  const out = await K.runPipeline({ geometry: "alien_3d", solverMode: "alien_tenth",
    stack: { seed: Array.of(), propose: Array.of("a3d_grid"), adjust: Array.of(), validate: Array.of(), finalize: Array.of() },
    config: { targetN: 50, maxSteps: 200, tolerance: 0 } }).result;
  const a = out.attempts.at(0);
  assert.strictEqual(a.placed, 24);                    // 23 balls fill 9.6%, 24 fill 10.05%
  assert.strictEqual(a.outcome, "a tenth is full");
  assert.strictEqual(out.winner.winnerId, a.index);
})();
"""
        run_node_script(js)
