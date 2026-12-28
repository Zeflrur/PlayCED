#!/usr/bin/env python3
# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Records tests/fixtures/golden_0_3_1.json from the CURRENT legacy engine (the kernel flag is forced off).

Usage:  python3 tools/record_golden.py [--check]
  (no flag)  write the fixture
  --check    re-record in memory and exit 1 if it differs from the file on disk (proves repeatability)

The fixture stores, per run: the form settings used, every attempt's exact eta (a double: JSON round-trips it
exactly), outcome, step counter, the primary units in full and a hash of all units (fillers included), which attempt leads, and a compact record of every call to
overlapsExisting / containsCircle (counts, a 64-bit hash of the whole call stream, and the first 500 calls).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from golden_harness import HostSession, ROOT  # noqa: E402

FIXTURE = os.path.join(ROOT, "tests", "fixtures", "golden_0_3_1.json")

# The settings of each golden run. Anything not listed keeps the page default.
RUNS = {
    "default_n40": {
        "note": "The documented default: circle R=160, r0=16, N=40. Expected leader Attempt #2 at 69.53%.",
        "controls": {"targetNNum": 40},
    },
    "hexagon_gap": {
        "note": "Hexagon container, a small required gap between units (overlap ratio -0.05), N=30.",
        "controls": {"shapeSelect": "hexagon", "targetNNum": 30, "strictOverlap": False, "overlapMode": "ratio", "overlapNum": -0.05},
    },
    "square_raw": {
        "note": "Square container, raw formula coordinates (no snapping), N=35, branch formula preset values.",
        "controls": {"shapeSelect": "square", "placementMode": "raw", "targetNNum": 35,
                     "rExprInput": "r_step * 0.55 * sqrt(n + offset)", "thetaExprInput": "n * tau / (phi ** 2) + offset * tau"},
    },
    "unbounded": {
        "note": "No boundary: efficiency is measured against the enclosing radius. N=25.",
        "controls": {"enforceBoundaryCheck": False, "targetNNum": 25},
    },
    "parallel_ties": {
        "note": "Concurrent mode, 3 viewports, 6 attempts, N=30: exercises live leader promotion and exact ties.",
        "controls": {"execModeSelect": "parallel", "viewportCountNum": 3, "targetNNum": 30},
    },
    "custom_polygon": {
        "note": "Custom traced polygon (a kite), N=20, overlap allowed 10% of r0.",
        "controls": {"shapeSelect": "custom", "targetNNum": 20, "strictOverlap": False, "overlapMode": "ratio", "overlapNum": 0.1},
        "customPolygon": [[-120, -90], [100, -110], [150, 40], [10, 140], [-130, 60]],
    },
    "step_cap_mobile": {
        "note": "Mobile preset (step cap 1200), two attempts, no interstitial fill, N=300: attempts stop at the step cap.",
        "controls": {"hardwarePreset": "mobile", "targetNNum": 300, "maxAttemptsNum": 2, "stepDownCheck": False,
                     "rExprInput": "r_step * sqrt(n) * 2.2", "thetaExprInput": "n * tau / (phi ** 2)"},
    },
}


def record():
    out = {"schema": "fdip.golden@1", "engine": "0.3.1 legacy path", "runs": {}}
    with HostSession(safe_mode=True) as host:
        out["runtime"] = {"browser": "chromium " + host.chromium_version, "safeMode": True}
        for name, spec in RUNS.items():
            cfg = {"controls": spec["controls"], "customPolygon": spec.get("customPolygon"), "kernel": False}
            res = host.run(cfg)
            if res["error"]:
                raise SystemExit("run %s failed: %s" % (name, res["error"]))
            out["runs"][name] = {"note": spec["note"], "controls": spec["controls"], "customPolygon": spec.get("customPolygon"),
                                 "banner": res["banner"], "leaderId": res["leaderId"], "order": res["order"],
                                 "attempts": res["attempts"], "calls": res["calls"]}
        out["page_errors"] = host.page_errors
    return out


def main():
    data = record()
    text = json.dumps(data, indent=1, sort_keys=True) + "\n"
    if "--check" in sys.argv:
        with open(FIXTURE, encoding="utf-8") as f:
            old = json.load(f)
        new = json.loads(text)
        old.pop("runtime", None), new.pop("runtime", None)   # browser version is not engine behaviour
        same = old == new
        print("fixture identical on re-record" if same else "FIXTURE DIFFERS")
        sys.exit(0 if same else 1)
    os.makedirs(os.path.dirname(FIXTURE), exist_ok=True)
    with open(FIXTURE, "w", encoding="utf-8") as f:
        f.write(text)
    print("wrote", FIXTURE, len(text), "bytes")
    for name, r in data["runs"].items():
        print("  %-16s %s | calls %d | leader order %s" % (name, r["banner"], r["calls"]["total"], r["order"]))


if __name__ == "__main__":
    main()
