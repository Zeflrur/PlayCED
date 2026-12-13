# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import json, unittest
from tests._kernel_test_util import has_node, run_node_script

@unittest.skipUnless(has_node(), "Node.js not installed")
class TestKernelNdContainers(unittest.TestCase):
    def test_dims_1_to_32_and_volumes(self):
        js = f"""
        const g1 = K.makeDefaultNdSphereGeometry(1);
        const g3 = K.getGeometry("default_nd_sphere_geometry");
        const g32 = K.makeDefaultNdSphereGeometry(32);
        const u1 = g1.canonicalize({{ id: 0, coords: [0], orientation: null, shape: "sphere", params: {{ r: 2 }} }});
        const u3 = g3.canonicalize({{ id: 0, coords: [0, 0, 0], orientation: null, shape: "sphere", params: {{ r: 1 }} }});
        const u32 = g32.canonicalize({{ id: 0, coords: new Array(32).fill(0), orientation: null, shape: "sphere", params: {{ r: 1 }} }});
        assert(Math.abs(g1.measure(u1) - 4.0) < 1e-9);
        assert(Math.abs(g3.measure(u3) - 4.1887902047863905) < 1e-9);
        assert.strictEqual(Number.isFinite(g32.measure(u32)), true);
        assert(g32.logMeasure(u32) < 0);
        """
        run_node_script(js)

    def test_containers_prism_simplex_sdf_and_csg_holes(self):
        js = f"""
        const g3 = K.getGeometry("default_nd_sphere_geometry");
        const uCenter = g3.canonicalize({{ id: 0, coords: [0, 0, 0], orientation: null, shape: "sphere", params: {{ r: 1 }} }});
        const uOffset = g3.canonicalize({{ id: 1, coords: [4, 0, 0], orientation: null, shape: "sphere", params: {{ r: 1 }} }});
        const ballHole = {{ kind: "hyperball", dim: 3, params: {{ R: 10 }}, inset: 0, holes: [{{ kind: "hyperball", params: {{ R: 2.5 }}, margin: 0.2 }}] }};
        const prism = {{ kind: "prism", dim: 3, inset: 0, holes: [], params: {{ base: {{ kind: "hyperball", params: {{ R: 5 }} }}, height: 10, axis: 2 }} }};
        const simplex = {{ kind: "simplex", dim: 3, inset: 0, holes: [], params: {{ vertices: [[-5,-5,-5], [15,-5,-5], [-5,15,-5], [-5,-5,15]] }} }};
        const sdfGrid = [];
        for (let z = -2; z <= 2; z += 2)
          for (let y = -2; y <= 2; y += 2)
            for (let x = -2; x <= 2; x += 2)
              sdfGrid.push(Math.hypot(x, y, z) - 2.0);
        const sdfCont = {{ kind: "sdf", dim: 3, inset: 0, holes: [], params: {{ sdf: sdfGrid, origin: [-2, -2, -2], spacing: 2, dims: [3, 3, 3] }} }};
        assert.strictEqual(!g3.isContained(uCenter, ballHole), true);
        assert.strictEqual(g3.isContained(uOffset, ballHole), true);
        assert(Math.abs(g3.containers.prism.freeMeasure(prism) - 785.3981633974483) < 1e-6);
        assert.strictEqual(g3.isContained(uOffset, prism), true);
        assert(Math.abs(g3.containers.simplex.freeMeasure(simplex) - 8000.0 / 6.0) < 1e-6);
        assert.strictEqual(g3.isContained(uCenter, simplex), true);
        assert.strictEqual(g3.isContained(uCenter, sdfCont), true);
        """
        run_node_script(js)

if __name__ == "__main__":
    unittest.main()
