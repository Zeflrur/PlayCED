# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for tools/count_paths.py: the U.39 counter whose numbers may only fall."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import count_paths  # noqa: E402


class CountPathsTest(unittest.TestCase):
    def test_current_repo_does_not_exceed_baseline(self):
        current = count_paths.count_paths(ROOT)
        baseline = json.loads((ROOT / "tools" / "path_counts_baseline.json").read_text(encoding="utf-8"))
        self.assertEqual(count_paths.check_against_baseline(current, baseline), [])
        self.assertEqual(baseline["extensionCount"], 18)
        self.assertEqual(baseline["runnerCount"], 4)

    def test_ratchet_catches_new_extension_door_and_allows_removal(self):
        baseline = {
            "schemaVersion": 1,
            "extensionCount": 1,
            "runnerCount": 1,
            "extensions": ["registerAlpha"],
            "runners": ["kernel_run_pipeline"],
        }
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "core").mkdir()
            kernel = Path(tmp, "core", "fdip_kernel.js")
            kernel.write_text("function registerAlpha() {}\nfunction runPipeline() {}\n", encoding="utf-8")
            self.assertEqual(count_paths.check_against_baseline(count_paths.count_paths(tmp), baseline), [])

            kernel.write_text(
                "function registerAlpha() {}\nfunction registerBeta() {}\nfunction runPipeline() {}\n",
                encoding="utf-8",
            )
            problems = count_paths.check_against_baseline(count_paths.count_paths(tmp), baseline)
            self.assertTrue(any("registerBeta" in p for p in problems), problems)

            kernel.write_text("function runPipeline() {}\n", encoding="utf-8")
            self.assertEqual(count_paths.check_against_baseline(count_paths.count_paths(tmp), baseline), [])

    def test_ratchet_catches_new_runner(self):
        baseline = {
            "schemaVersion": 1,
            "extensionCount": 0,
            "runnerCount": 1,
            "extensions": [],
            "runners": ["kernel_run_pipeline"],
        }
        current = {
            "schemaVersion": 1,
            "extensionCount": 0,
            "runnerCount": 2,
            "extensions": [],
            "runners": ["kernel_run_pipeline", "legacy_engine_v1"],
        }
        problems = count_paths.check_against_baseline(current, baseline)
        self.assertTrue(any("legacy_engine_v1" in p for p in problems), problems)


if __name__ == "__main__":
    unittest.main()
