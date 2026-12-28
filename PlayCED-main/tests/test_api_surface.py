# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import os, shutil, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")

class TestApiSurface(unittest.TestCase):
    @unittest.skipUnless(NODE, "node not installed")
    def test_api_surface_doc_and_sandbox_mirror_match_host(self):
        res = subprocess.run((sys.executable, os.path.join(ROOT, "tools", "generate_api_surface.py"), "--check"), capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)
        with open(os.path.join(ROOT, "API_SURFACE.md"), encoding="utf-8") as f:
            doc = f.read()
        self.assertNotIn("| No |", doc)
