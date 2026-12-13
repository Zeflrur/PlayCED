# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import json, os, unittest
from tests._kernel_test_util import has_node, run_node_script

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class TestConformanceAndSchemas(unittest.TestCase):
    def test_json_schemas_are_valid(self):
        sdir = os.path.join(ROOT, "docs", "schemas")
        files = sorted(f for f in os.listdir(sdir) if f.endswith(".schema.json"))
        self.assertEqual(len(files), 6)
        for fn in files:
            data = json.load(open(os.path.join(sdir, fn), encoding="utf-8"))
            self.assertIn("$schema", data)

    @unittest.skipUnless(has_node(), "node not installed")
    def test_conformance_vectors_pass(self):
        vdir = os.path.join(ROOT, "tests", "conformance")
        payload = {
            "patch": json.load(open(os.path.join(vdir, "patch_vectors.json"), encoding="utf-8")),
            "verdict": json.load(open(os.path.join(vdir, "verdict_vectors.json"), encoding="utf-8")),
            "geom": json.load(open(os.path.join(vdir, "geometry_vectors.json"), encoding="utf-8")),
        }
        js = r"""
const g = K.getGeometry("default_circle_geometry");
const st = new K.RunState(g, K.limits);
st.addCommitted({ id: 0, coords: Array.of(0, 0), orientation: null, shape: "disk", params: { r: 16 } }, { id: 0, role: "seed" });
const ov = new K.Overlay(st);
for (const v of PAYLOAD.patch) assert.strictEqual(K.validatePatch(v.patch, ov.env()).ok, v.expectOk, v.name);
for (const v of PAYLOAD.verdict) assert.strictEqual(K.validateVerdict(v.verdict).ok, v.expectOk, v.name);
for (const v of PAYLOAD.geom) assert.strictEqual(g.isSeparated(v.a, v.b, v.tol), v.expectSeparated, v.name);
"""
        run_node_script(js, payload)
