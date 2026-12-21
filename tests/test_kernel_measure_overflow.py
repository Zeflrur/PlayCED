# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import unittest

from tests._kernel_test_util import has_node, run_node_script


@unittest.skipUnless(has_node(), "Node.js not installed")
class TestKernelMeasureOverflow(unittest.TestCase):
    def test_non_finite_unit_measure_sets_null_density_and_note(self):
        js = r"""
const g = K.getGeometry("default_circle_geometry");
g.measure = () => Infinity;

K.registerStage("seed", () => ({
  schemaVersion: 1,
  ops: Array.of({
    op: "add",
    unit: { id: null, coords: Array.of(0, 0), orientation: null, shape: "disk", params: { r: 1 } },
    role: "fixed", gen: 0, n: 0
  })
}), { id: "measure_overflow_seed" });

const runner = K.createAttemptRunner({
  geometry: g, container: null, config: { tolerance: 0 },
  stack: { seed: Array.of("measure_overflow_seed"), propose: Array.of(), adjust: Array.of(), validate: Array.of(), finalize: Array.of() }
});
runner.seed();
const result = runner.finalize();
assert.strictEqual(result.eta, null);
assert(result.notes.some(note => note.code === "MEASURE_OVERFLOW"));
"""
        run_node_script(js)

    def test_non_finite_container_measure_sets_null_density_and_note(self):
        js = r"""
const g = K.getGeometry("default_circle_geometry");
g.containers.disk.freeMeasure = () => Infinity;

K.registerStage("seed", () => ({
  schemaVersion: 1,
  ops: Array.of({
    op: "add",
    unit: { id: null, coords: Array.of(0, 0), orientation: null, shape: "disk", params: { r: 1 } },
    role: "fixed", gen: 0, n: 0
  })
}), { id: "container_measure_overflow_seed" });

const runner = K.createAttemptRunner({
  geometry: g, container: K.containerFor("circle", 20, null), config: { tolerance: 0 },
  stack: { seed: Array.of("container_measure_overflow_seed"), propose: Array.of(), adjust: Array.of(), validate: Array.of(), finalize: Array.of() }
});
runner.seed();
const result = runner.finalize();
assert.strictEqual(result.eta, null);
assert(result.notes.some(note => note.code === "MEASURE_OVERFLOW"));
"""
        run_node_script(js)


if __name__ == "__main__":
    unittest.main()
