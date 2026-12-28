# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The engine lives in core/fdip_kernel.js; the page and standalone builds must still carry it unchanged."""
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from tests._kernel_test_util import ROOT, has_node

CORE = os.path.join(ROOT, "core", "fdip_kernel.js")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestCoreFile(unittest.TestCase):
    def test_engine_is_not_duplicated_in_the_host(self):
        with open(os.path.join(ROOT, "fdip_host.py"), encoding="utf-8") as f:
            host = f.read()
        with open(CORE, encoding="utf-8") as f:
            core = f.read()
        for marker in ("KERNEL v0.4 BEGIN", "KERNEL v0.4 END"):
            self.assertEqual(core.count(marker), 1)
            self.assertEqual(host.count("// ==== " + marker), 1)          # only the constant that finds it
        self.assertFalse("window.FDIP.kernel = (function" in host)       # the engine itself is not here
        self.assertTrue(core.startswith("// Copyright"))

    def test_page_carries_the_engine_once_and_leaves_no_placeholder(self):
        host = load("fdip_host_core", os.path.join(ROOT, "fdip_host.py"))
        self.assertEqual(host.HTML_APP.count(host.KERNEL_JS), 1)
        self.assertNotIn("__FDIP_KERNEL__", host.HTML_APP)
        self.assertTrue(host.KERNEL_JS.startswith(host.KERNEL_BEGIN) and host.KERNEL_JS.endswith(host.KERNEL_END))

    @unittest.skipUnless(has_node(), "Node.js not installed")
    def test_engine_runs_with_no_page(self):
        script = (
            "const fs = require('fs'); const win = { FDIP: {} };\n"
            "new Function('window', fs.readFileSync(process.argv[1], 'utf8'))(win);\n"
            "const K = win.FDIP.kernel;\n"
            "const g = K.getGeometry('default_nd_sphere_geometry');\n"
            "console.log(JSON.stringify({ kernel: typeof K.runPipeline, geometry: g.id, dim: g.dim, page: typeof document }));"
        )
        out = json.loads(subprocess.check_output(("node", "-e", script, CORE), text=True))
        self.assertEqual(out, {"kernel": "function", "geometry": "default_nd_sphere_geometry", "dim": 3, "page": "undefined"})

    def test_standalone_build_carries_the_same_engine(self):
        import bundle_fdip
        host = load("fdip_host_core2", os.path.join(ROOT, "fdip_host.py"))
        with tempfile.TemporaryDirectory() as tmp:
            for f in ("fdip_host.py", "fdip_sandbox.py", "fdip_saved.py", "fdip_computer.py"):
                shutil.copy(os.path.join(ROOT, f), tmp)
            for d in ("plugins", "sandbox_plugins", "core", "faces", "data"):
                shutil.copytree(os.path.join(ROOT, d), os.path.join(tmp, d))
            bundle_fdip.bundle_target(tmp, "fdip_host.py", "plugins", "fdip_standalone.py", "fetchAndLoadPlugins();", "FDIP", None)
            os.remove(os.path.join(tmp, "core", "fdip_kernel.js"))     # a standalone file must not need it
            standalone = load("fdip_standalone_core", os.path.join(tmp, "fdip_standalone.py"))
            self.assertEqual(standalone.KERNEL_JS, host.KERNEL_JS)
            self.assertEqual(standalone.HTML_APP.count(host.KERNEL_JS), 1)
            with open(os.path.join(tmp, "fdip_standalone.py"), encoding="utf-8") as f:
                self.assertNotIn("read_kernel_js(KERNEL_PATH)  #", f.read())


if __name__ == "__main__":
    unittest.main()
