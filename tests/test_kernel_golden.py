# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Golden baseline: the 0.3.1 sweep must keep producing the recorded results exactly.

The fixture tests/fixtures/golden_0_3_1.json was recorded from the legacy engine by tools/record_golden.py.
These tests replay every run in headless Chromium and compare, bit for bit: each attempt's eta, outcome, step
counter, primary units, a hash of all units, the leader and the order of sessions, and the whole stream of
overlapsExisting / containsCircle calls. They protect the legacy path while the new kernel is added beside it.
This is a change detector, NOT a correctness oracle: it was recorded with plugins off and locks in whatever
0.3.1 did, good or bad. Correctness is judged by independent geometry (tests/test_kernel_audit.py). If a
deliberate improvement changes these results, re-record the fixture and say why in CHANGELOG.md.
Skipped when playwright + Chromium are not installed (it is a developer tool, not a runtime dependency).
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "golden_0_3_1.json")

try:
    from golden_harness import HostSession
    from playwright.sync_api import sync_playwright
    with sync_playwright() as _p:
        _p.chromium.launch().close()
    HAVE_BROWSER = True
except Exception:  # missing playwright, missing browser, sandbox restrictions
    HAVE_BROWSER = False


@unittest.skipUnless(HAVE_BROWSER, "playwright + Chromium not available")
class TestGoldenBaseline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(FIXTURE, encoding="utf-8") as f:
            cls.golden = json.load(f)
        cls.host = HostSession(safe_mode=True).__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.host.__exit__(None, None, None)

    def replay(self, name):
        spec = self.golden["runs"][name]
        return spec, self.host.run({"controls": spec["controls"], "customPolygon": spec.get("customPolygon"), "kernel": False})

    def check_run(self, name):
        spec, res = self.replay(name)
        self.assertIsNone(res["error"])
        # The words of the banner changed in 0.7.22.0: the winner stands in the line below it. Who won, and how well, is compared here.
        self.assertEqual(res["banner"], "Sweep complete." if spec["banner"].startswith("Sweep Complete!") else spec["banner"])
        self.assertEqual(res["leaderId"], spec["leaderId"])
        self.assertEqual(res["order"], spec["order"])
        self.assertEqual(len(res["attempts"]), len(spec["attempts"]))
        for got, want in zip(res["attempts"], spec["attempts"]):
            for key in ("id", "offset", "eta", "rEff", "outcome", "status", "stepK", "done", "unitCount", "fillerCount", "unitsHash", "primary"):
                self.assertEqual(got[key], want[key], "%s attempt %s field %s" % (name, want["id"], key))
        for key in ("overlap", "overlapTrue", "contains", "containsTrue", "total", "first", "streamHash64"):
            self.assertEqual(res["calls"][key], spec["calls"][key], "%s call stream %s" % (name, key))

    def test_documented_default_run(self):
        spec = self.golden["runs"]["default_n40"]
        self.assertEqual(spec["leaderId"], 2)
        self.assertEqual("%.2f" % (spec["attempts"][0]["eta"] * 100), "69.53")
        self.check_run("default_n40")

    def test_hexagon_gap(self): self.check_run("hexagon_gap")
    def test_square_raw(self): self.check_run("square_raw")
    def test_unbounded(self): self.check_run("unbounded")
    def test_parallel_ties(self): self.check_run("parallel_ties")
    def test_custom_polygon(self): self.check_run("custom_polygon")
    def test_step_cap_mobile(self): self.check_run("step_cap_mobile")

    def test_fixture_is_small_enough_to_keep(self):
        self.assertLess(os.path.getsize(FIXTURE), 2 * 1024 * 1024)


if __name__ == "__main__":
    unittest.main()
