# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for optional Python support-module embedding in standalone builds."""
import importlib.util
import os
import sys
import tempfile
import unittest

import bundle_fdip


class TestBundleSupportModules(unittest.TestCase):
    def build_fixture(self, root):
        with open(os.path.join(root, "fdip_host.py"), "w", encoding="utf-8") as f:
            f.write('#!/usr/bin/env python3\n# licence\n"""fixture host"""\nfrom __future__ import annotations\nHTML_APP = """fetchAndLoadPlugins();"""\nimport fdip_dummy_support\nRESULT = fdip_dummy_support.VALUE\n')
        os.mkdir(os.path.join(root, "plugins"))
        with open(os.path.join(root, "fdip_dummy_support.py"), "w", encoding="utf-8") as f:
            f.write("VALUE = 'embedded support module'\n")

    def test_empty_tuple_emits_no_registry_and_keeps_build_path(self):
        with tempfile.TemporaryDirectory() as root:
            self.build_fixture(root)
            old = bundle_fdip.SUPPORT_MODULES
            try:
                bundle_fdip.SUPPORT_MODULES = ()
                bundle_fdip.bundle_target(root, "fdip_host.py", "plugins", "standalone.py", "fetchAndLoadPlugins();", "FDIP")
                with open(os.path.join(root, "standalone.py"), encoding="utf-8") as generated:
                    output = generated.read()
                self.assertNotIn("_fdip_support_sources", output)
                self.assertNotIn("ModuleType", output)
            finally:
                bundle_fdip.SUPPORT_MODULES = old

    def test_configured_module_imports_from_standalone_without_source_file(self):
        with tempfile.TemporaryDirectory() as root:
            self.build_fixture(root)
            old = bundle_fdip.SUPPORT_MODULES
            try:
                sys.path.insert(0, root)
                try:
                    repository_module = __import__("fdip_dummy_support")
                    self.assertEqual(repository_module.VALUE, "embedded support module")
                finally:
                    sys.path.remove(root)
                    sys.modules.pop("fdip_dummy_support", None)
                bundle_fdip.SUPPORT_MODULES = ("fdip_dummy_support",)
                bundle_fdip.bundle_target(root, "fdip_host.py", "plugins", "standalone.py", "fetchAndLoadPlugins();", "FDIP")
                os.remove(os.path.join(root, "fdip_dummy_support.py"))
                spec = importlib.util.spec_from_file_location("standalone_fixture", os.path.join(root, "standalone.py"))
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                self.assertEqual(module.RESULT, "embedded support module")
                self.assertEqual(module.__doc__, "fixture host")
                with open(spec.origin, encoding="utf-8") as generated:
                    output = generated.read()
                self.assertTrue(output.startswith("#!/usr/bin/env python3\n# licence\n"))
                self.assertNotIn(root, output)
                self.assertIn("fdip_dummy_support", __import__("sys").modules)
            finally:
                sys.modules.pop("fdip_dummy_support", None)
                bundle_fdip.SUPPORT_MODULES = old


if __name__ == "__main__":
    unittest.main()
