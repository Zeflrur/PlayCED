# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import pathlib, unittest
from tests._kernel_test_util import has_node, run_node_script

ROOT = pathlib.Path(__file__).resolve().parents[1]

@unittest.skipUnless(has_node(), "Node.js not installed")
class TestK3PluginsAndUi(unittest.TestCase):
    def test_v2_is_default_engine_and_solve_mode_ui_present(self):
        host_src = (ROOT / "fdip_host.py").read_text(encoding="utf-8")
        self.assertIn("id=\"solveModeSelect\"", host_src)
        self.assertIn("option value=\"fill\"", host_src)
        self.assertIn("option value=\"fit\"", host_src)
        run_node_script("assert.strictEqual(K.getEngine(), \"v2\");")

    def test_tolerance_and_clumping_registers_kernel_stage_and_term(self):
        plugin_src = (ROOT / "plugins" / "tolerance_and_clumping.js").read_text(encoding="utf-8")
        js = f"""
        let registeredStage = null;
        let registeredTerm = null;
        const mockApi = Object.assign({{}}, window.FDIP, {{
          addToolbarButton() {{}},
          onSweepComplete() {{}}, getLeader() {{ return null; }}, getSessions() {{ return []; }}, openPluginModal() {{}}, closePluginModal() {{}}, registerSkeleton(m) {{ if (m.validate(mockApi).ok) m.mount(mockApi); }},
          getConfig() {{ return {{ R: 160, r0: 16, mode: "tangent", bounded: true, count: 10, maxSteps: 100, attempts: 1, jitter: 0.18, rExpr: "", thetaExpr: "" }}; }},
          registerConstraintTerm(t) {{ registeredTerm = t.id; return K.registerConstraintTerm(t); }},
          registerStage(stage, fn, opts) {{ registeredStage = opts.id; return K.registerStage(stage, fn, opts); }}
        }});
        (new Function("FDIP", {repr(plugin_src)}))(mockApi);
        assert.strictEqual(registeredTerm, "tc_inward_gravity");
        assert.strictEqual(registeredStage, "tc_clump_settle");
        """
        run_node_script(js)

if __name__ == "__main__":
    unittest.main()
