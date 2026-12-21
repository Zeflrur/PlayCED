# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import unittest

from tests._kernel_test_util import has_node, run_node_script


@unittest.skipUnless(has_node(), "Node.js not installed")
class TestKernelStepRollback(unittest.TestCase):
    def test_throwing_adjust_handler_rolls_back_the_whole_step(self):
        js = r"""
const container = K.containerFor("circle", 20, null);

K.registerStage("propose", () => ({
  unit: { id: null, coords: Array.of(5, 0), orientation: null, shape: "disk", params: { r: 1 } }
}), { id: "rollback_propose" });

// This adjustment succeeds and changes the candidate inside the step's Overlay.
K.registerStage("adjust", (view) => ({
  schemaVersion: 1,
  ops: Array.of({ op: "update", id: view.candidate.id, set: { coords: Array.of(7, 0) } })
}), { id: "rollback_move", scope: "step", order: 10 });

// The next handler fails. Neither the candidate nor the earlier adjustment may commit.
K.registerStage("adjust", () => { throw new Error("intentional adjust failure"); },
  { id: "rollback_throw", scope: "step", order: 20 });

const result = K.runAttemptSync({
  geometry: "default_circle_geometry",
  solverMode: "manual",
  stack: {
    seed: Array.of(),
    propose: Array.of("rollback_propose"),
    adjust: Array.of("rollback_move", "rollback_throw"),
    validate: Array.of(),
    finalize: Array.of()
  },
  config: { targetN: 1, maxSteps: 1, tolerance: 0 }
}, { label: "rollback", container, countLimit: 1, overrides: {} }, 1);

assert.strictEqual(result.count, 0, "a failed Adjust(step) must not commit its candidate");
assert(result.notes.some(note => note.code === "HANDLER_ERROR" && note.stage === "rollback_throw"),
  "the failing handler should still be recorded");
"""
        run_node_script(js)


if __name__ == "__main__":
    unittest.main()
