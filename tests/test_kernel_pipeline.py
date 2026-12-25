# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import os
import unittest
from tests._kernel_test_util import GOLDEN_PATH, has_node, run_node_script

@unittest.skipUnless(has_node(), "Node.js not installed")
class TestKernelPipeline(unittest.TestCase):
    @unittest.skipUnless(os.path.exists(GOLDEN_PATH), "Golden fixture not found")
    def test_golden_replay_in_node(self):
        with open(GOLDEN_PATH, "r", encoding="utf-8") as f:
            fixture = json.load(f)

        js = r"""
const PRESETS = {
  swirl: Array.of("r_step * sqrt(n + offset)", "n * tau / (phi ** 2) + offset * tau"),
  branch: Array.of("r_step * (1 + floor((n + offset) / 6))", "(n % 6) * (tau / 6) + 0.25 * floor(n / 6) + offset * tau"),
  wave: Array.of("0.92 * r_step * sqrt(n) + 0.25 * r_step * sin(n * 0.7 + offset * tau)", "n * tau / (phi ** 2) + offset"),
  linear: Array.of("r_step * (1 + floor(n / 8))", "(n % 8) * (tau / 8) + offset * tau"),
  log: Array.of("r_step * exp(0.035 * (n + offset))", "n * 0.65 + offset * tau"),
  lava_lamp: Array.of("0.95 * r_step * sqrt(n) * (1 + 0.15 * sin(n * 1.9 + offset * tau))", "n * 2.39996 + 0.4 * cos(n + offset)")
};
const HARDWARE = {
  mobile: { batchSize: 6, delayMs: 22, maxSteps: 1200 },
  laptop: { batchSize: 18, delayMs: 10, maxSteps: 3500 },
  workstation: { batchSize: 60, delayMs: 2, maxSteps: 12000 }
};

function computeOverlapUnits(ctrl, r0) {
  if (ctrl.strictOverlap !== false) return 0;
  const mode = ctrl.overlapMode || "ratio";
  const val = parseFloat(ctrl.overlapNum || 0) || 0;
  return mode === "ratio" ? Math.max(-2.0, Math.min(1.0, val)) * r0 : Math.max(-2.0 * r0, Math.min(r0, val));
}

function getVerts(shape, R, customPoly) {
  if (shape === "custom" && customPoly && customPoly.length >= 3) return customPoly;
  if (shape === "square") return Array.of(Array.of(-R, -R), Array.of(R, -R), Array.of(R, R), Array.of(-R, R));
  if (shape === "hexagon") return Array.from({ length: 6 }, (_, k) => Array.of(R * Math.cos(k * TAU / 6), R * Math.sin(k * TAU / 6)));
  return null;
}

(async () => {
  const entries = Object.entries(PAYLOAD.runs || {});
  assert(entries.length > 0, "No runs in golden fixture");

  for (const entry of entries) {
    const runName = entry.at(0), tc = entry.at(1);
    const ctrl = Object.assign({
      outerRNum: 160, innerRNum: 16, targetNNum: 55, maxAttemptsNum: 6, offsetStepNum: 0.18,
      enforceBoundaryCheck: true, shapeSelect: "circle", placementMode: "tangent",
      formulaPreset: "swirl", hardwarePreset: "laptop", topSeedCheck: true, stepDownCheck: true, strictOverlap: true
    }, tc.controls || {});

    const R = parseFloat(ctrl.outerRNum), r0 = parseFloat(ctrl.innerRNum);
    const targetN = parseInt(ctrl.targetNNum, 10), totalAttempts = parseInt(ctrl.maxAttemptsNum, 10);
    const jitter = parseFloat(ctrl.offsetStepNum), bounded = !!ctrl.enforceBoundaryCheck;
    const shape = ctrl.shapeSelect, mode = ctrl.placementMode;
    const chosen = Object.prototype.hasOwnProperty.call(PRESETS, ctrl.formulaPreset) ? Reflect.get(PRESETS, ctrl.formulaPreset) : PRESETS.swirl;
    const rExpr = ctrl.rExprInput || chosen.at(0);
    const tExpr = ctrl.thetaExprInput || chosen.at(1);
    const hw = Object.prototype.hasOwnProperty.call(HARDWARE, ctrl.hardwarePreset) ? Reflect.get(HARDWARE, ctrl.hardwarePreset) : HARDWARE.laptop;
    const overlapUnits = computeOverlapUnits(ctrl, r0);
    const rStep = Math.max(0.5, (2 * r0) - overlapUnits);
    const verts = getVerts(shape, R, tc.customPolygon || null);
    const container = bounded ? K.containerFor(shape, R, verts) : null;

    const handle = K.runPipeline({
      geometry: "default_circle_geometry",
      solverMode: "manual",
      stack: "legacy",
      config: {
        container, targetN, totalAttempts, jitter, maxSteps: hw.maxSteps,
        tolerance: -overlapUnits, fillerTolerance: -overlapUnits * 0.15, validateSettle: false,
        legacy: { R, r0, mode, bounded, topSeedCheck: !!ctrl.topSeedCheck, stepDown: !!ctrl.stepDownCheck, rExpr, tExpr, rStep, offset: 0, breach: 1.45 }
      }
    });
    const out = await handle.result;
    assert.strictEqual(out.status, "complete", runName);
    // 0.3.1 left the gaps empty after an attempt that left the boundary. The page has filled them since 0.5, and since
    // 0.7.5.0 every other caller does too, so there only the units placed by the formula are compared.
    const breached = tc.attempts.some(a => a.outcome === "Outer Boundary Breach");
    if (!breached) assert.strictEqual(out.winner.winnerId, tc.leaderId, "leaderId mismatch on " + runName);
    const expectedOrder = tc.attempts.slice().sort((a, b) => (b.eta - a.eta) || (a.id - b.id)).map(a => a.id);
    if (!breached) assert.deepStrictEqual(out.winner.ranking.map(r => r.attemptId), expectedOrder, "ranking sort mismatch on " + runName);

    const byId = new Map(out.attempts.map(a => Array.of(a.index, a)));
    for (const expAtt of tc.attempts) {
      const gotAtt = byId.get(expAtt.id);
      assert(gotAtt, "missing attempt " + expAtt.id + " on " + runName);
      const compared = breached ? gotAtt.units.filter((u, i) => gotAtt.unitMeta.at(i).role !== "filler") : gotAtt.units;
      if (breached) assert(gotAtt.units.length > compared.length, "the gaps were not filled on " + runName);
      const eta = breached ? K.computeEta(K.getGeometry("default_circle_geometry"), compared, container) : gotAtt.eta;
      assert(Math.abs(eta - expAtt.eta) < 1e-12, "eta mismatch on " + runName + " #" + expAtt.id);
      assert.strictEqual(compared.length, expAtt.unitCount, "unitCount mismatch on " + runName + " #" + expAtt.id);
      const gotPrim = gotAtt.units.map((u, idx) => {
        const m = gotAtt.unitMeta.at(idx);
        return Array.of(u.coords.at(0), u.coords.at(1), u.params.r, m.gen, m.n);
      }).filter(row => row.at(3) === 0);
      if (expAtt.primary) {
        assert.strictEqual(gotPrim.length, expAtt.primary.length, "primary count mismatch on " + runName + " #" + expAtt.id);
        for (let k = 0; k < gotPrim.length; k++) {
          const a = gotPrim.at(k), b = expAtt.primary.at(k);
          assert(Math.abs(a.at(0) - b.at(0)) < 1e-6 && Math.abs(a.at(1) - b.at(1)) < 1e-6, "primary drift on " + runName + " #" + expAtt.id);
        }
      }
    }
  }
})();
"""
        run_node_script(js, fixture)

    def test_tie_breaking_inline_executor_and_pack_buffer(self):
        js = r"""
(async () => {
  const mode = K.getSolverMode("manual");
  const w = mode.selectWinner(Array.of({ index: 3, eta: 0.65 }, { index: 1, eta: 0.50 }, { index: 2, eta: 0.65 }));
  assert.strictEqual(w.winnerId, 2);
  assert.deepStrictEqual(w.ranking.map(r => r.attemptId), Array.of(2, 3, 1));

  const c = K.containerFor("circle", 80, null);
  const cfg = {
    container: c, targetN: 10, totalAttempts: 2, jitter: 0.18, maxSteps: 500, tolerance: 0, validateSettle: false,
    legacy: { R: 80, r0: 12, mode: "tangent", bounded: true, topSeedCheck: true, stepDown: false,
      rExpr: "r_step * sqrt(n + offset)", tExpr: "n * tau / (phi ** 2) + offset * tau", rStep: 24, offset: 0, breach: 1.45 }
  };
  const job = {
    schemaVersion: 1, jobId: "batch-1", baseSeed: 42,
    recipe: { geometry: "default_circle_geometry", stack: "legacy", config: cfg },
    attempts: Array.of(
      { label: "A1", container: c, countLimit: 10, overrides: { index: 1, offset: 0 } },
      { label: "A2", container: c, countLimit: 10, overrides: { index: 2, offset: 0.18 } }
    )
  };
  const exec = K.InlineExecutor.run(job, { verify: true });
  const got = Array.of();
  for await (const res of exec.results) { assert.strictEqual(res.verifyErrors, undefined); got.push(res); }
  assert.strictEqual((await exec.done).status, "complete");
  assert.strictEqual(got.length, 2);

  const g = K.getGeometry("default_circle_geometry");
  const uList = got.at(0).units, mList = got.at(0).unitMeta;
  const buf = K.pack(uList, mList, g);
  assert.strictEqual(K.unpack(buf, uList, mList, g).patch.ops.length, 0);

  const cap = buf.header.capacity;
  const cp = buf.header.planes.find(p => p.name === "coords");
  buf.data.set(Array.of(buf.data.at(cp.offset * cap) + 1.25), cp.offset * cap);
  assert.strictEqual(K.unpack(buf, uList, mList, g).patch.ops.at(0).op, "update");

  buf.data.set(Array.of(99), cp.offset * cap + (cap - 1));
  const badPad = K.unpack(buf, uList, mList, g);
  assert.strictEqual(badPad.ok, false);
  assert.strictEqual(badPad.errors.at(0).code, "PADDING_CHANGED");
})();
"""
        run_node_script(js)
