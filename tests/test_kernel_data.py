# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import unittest
from tests._kernel_test_util import has_node, run_node_script


@unittest.skipUnless(has_node(), "Node.js not installed")
class TestKernelData(unittest.TestCase):
    def test_validators_overlay_atomicity_and_rollback(self):
        js = r"""
const g = K.getGeometry("default_circle_geometry");
const state = new K.RunState(g, K.limits);
const ov = new K.Overlay(state);

const pSeed = {
  schemaVersion: 1,
  ops: Array.of(
    { op: "add", unit: { id: null, coords: Array.of(0, 0), orientation: null, shape: "disk", params: { r: 10 } }, role: "fixed", gen: 0 },
    { op: "add", unit: { id: null, coords: Array.of(25, 0), orientation: null, shape: "disk", params: { r: 10 } }, role: "proposed", gen: 0 }
  )
};
assert.strictEqual(ov.apply(pSeed, "seed").ok, true);
assert.deepStrictEqual(ov.commit().added, Array.of(0, 1));
const snapBefore = state.snapshot();

const badPatches = Array.of(
  { name: "BAD_SCHEMA", patch: { schemaVersion: 2, ops: Array.of() } },
  { name: "UNKNOWN_ID", patch: { schemaVersion: 1, ops: Array.of(
    { op: "update", id: 1, set: { coords: Array.of(30, 0) } },
    { op: "update", id: 999, set: { coords: Array.of(40, 0) } }
  )}},
  { name: "FIXED_UNIT", patch: { schemaVersion: 1, ops: Array.of(
    { op: "update", id: 1, set: { coords: Array.of(30, 0) } },
    { op: "remove", id: 0 }
  )}},
  { name: "SHAPE_IMMUTABLE", patch: { schemaVersion: 1, ops: Array.of(
    { op: "update", id: 1, set: { shape: "square" } }
  )}},
  { name: "NON_FINITE", patch: { schemaVersion: 1, ops: Array.of(
    { op: "add", unit: { id: null, coords: Array.of(NaN, 5), orientation: null, shape: "disk", params: { r: 5 } } }
  )}},
  { name: "DUPLICATE_ADD", patch: { schemaVersion: 1, ops: Array.of(
    { op: "add", unit: { id: 42, coords: Array.of(50, 0), orientation: null, shape: "disk", params: { r: 5 } } }
  )}}
);

for (const tc of badPatches) {
  const res = ov.apply(tc.patch, "test");
  assert.strictEqual(res.ok, false, tc.name);
  assert.strictEqual(ov.unit(1).coords.at(0), 25);
  assert.strictEqual(ov.count(), 2);
}

assert.strictEqual(ov.apply({
  schemaVersion: 1,
  ops: Array.of(
    { op: "update", id: 1, set: { coords: Array.of(99, 0) } },
    { op: "add", unit: { id: null, coords: Array.of(-50, 0), orientation: null, shape: "disk", params: { r: 5 } } }
  )
}, "mover").ok, true);
assert.strictEqual(ov.count(), 3);
ov.rollback();
assert.strictEqual(ov.count(), 2);
assert.strictEqual(ov.unit(1).coords.at(0), 25);
assert.strictEqual(state.snapshot(), snapBefore);

assert.strictEqual(K.validateVerdict({ ok: true, violations: Array.of() }).ok, true);
assert.strictEqual(K.validateVerdict({
  ok: true,
  violations: Array.of({ code: "OVERLAP", unitIds: Array.of(0, 1), shortfall: 1.5, severity: "hard" })
}).ok, false);
assert.strictEqual(K.validateProgress({ step: 5, placed: 4, skipped: 1, rejectedStreak: 0, lastOutcome: "placed", attemptIndex: 1 }).ok, true);
assert.strictEqual(K.validateProgress({ step: -1 }).ok, false);
assert.strictEqual(K.validateAttemptSpec({ label: "A1", container: null, countLimit: 40, overrides: { offset: 0 } }, 2).ok, true);
assert.strictEqual(K.validateAttemptSpec({ label: "Bad", container: { kind: "disk", dim: 3, params: { R: 100 } }, countLimit: 40, overrides: {} }, 2).ok, false);
"""
        run_node_script(js)
