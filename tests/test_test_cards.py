# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""tools/test_cards.py in a small project of its own: a card runs when something it reads has changed, and never stays away when it should run."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from tests._kernel_test_util import ROOT

TESTS = {
    "test_one.py": "import os, unittest\nHERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\ndef read(name):\n    with open(os.path.join(HERE, name), encoding='utf-8') as f:\n        return f.read()\n"
                   "class One(unittest.TestCase):\n    def test_a(self):\n        self.assertIn('a', read('core/a.js'))\n    def test_b(self):\n        self.assertIn('b', read('core/b.js'))\n"
                   "    @unittest.skipIf(os.path.exists(os.path.join(HERE, 'never')), 'x')\n    def test_none(self):\n        pass\n",
    "test_two.py": "import os, subprocess, sys, unittest\nimport helper\nHERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\nclass Two(unittest.TestCase):\n    def test_child(self):\n        out = subprocess.check_output([sys.executable, os.path.join(HERE, 'child.py')], text=True)\n"
                   "        self.assertIn('b', out)\n    def test_helper(self):\n        self.assertEqual(helper.two(), 2)\n    def test_list(self):\n        self.assertGreater(len(os.listdir(os.path.join(HERE, 'core'))), 1)\n",
}
FILES = {"core/a.js": "// a\n", "core/b.js": "// b\n", "helper.py": "def two():\n    return 2\n", "child.py": "import os\nprint(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'core', 'b.js')).read())\n", "tests/__init__.py": ""}


class CardsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = os.path.join(os.path.realpath(tmp.name), "project")
        for name, text in dict(FILES, **{"tests/" + k: v for k, v in TESTS.items()}).items():
            self.write(name, text)
        os.makedirs(os.path.join(self.root, "tools"))
        shutil.copy(os.path.join(ROOT, "tools", "test_cards.py"), os.path.join(self.root, "tools"))
        for name in ("fdip_host.py", "fdip_sandbox.py", "fdip_launcher.py"):
            self.write(name, 'VERSION = "1.0.0.0"\n')

    def write(self, name, text):
        path = os.path.join(self.root, *name.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def cards(self, *how):
        env = {k: v for k, v in os.environ.items() if not k.startswith("FDIP_CARDS")}
        env.pop("PYTHONPATH", None)
        run = subprocess.run([sys.executable, os.path.join(self.root, "tools", "test_cards.py"), "--jobs", "1", "--extra", "0"] + list(how), cwd=self.root, capture_output=True, text=True, env=env)
        self.assertNotIn("Traceback", run.stderr, run.stderr)
        return run

    def wants(self):
        """How many cards it would run now."""
        return int(self.cards("--plan").stdout.split(" cards. ", 1)[1].split(" ", 1)[0])

    def test_only_what_a_change_touches(self):
        self.assertEqual(self.wants(), 6)
        first = self.cards()
        self.assertIn("6 cards ran", first.stdout)
        self.assertEqual((first.returncode, self.wants()), (0, 0))
        self.write("core/a.js", "// a and more\n")
        self.assertEqual(self.wants(), 1)
        self.assertIn("core/a.js changed", self.cards("--plan").stdout)
        self.assertIn("CHANGED", self.cards("--why", "test_a").stdout)
        self.write("core/a.js", FILES["core/a.js"])
        self.assertEqual(self.wants(), 0, "the same text again is no change")
        self.write("core/b.js", "// b, read by a test and by a program that another test starts\n")
        self.assertEqual(self.wants(), 2)
        self.write("core/b.js", FILES["core/b.js"])
        self.write("core/c.js", "// new\n")
        self.assertEqual(self.wants(), 1, "whoever looks into the folder")
        os.remove(os.path.join(self.root, "core", "c.js"))
        self.write("helper.py", "def two():\n    return 1 + 1\n")
        self.assertEqual(self.wants(), 3, "every test of the file that imports it")
        self.write("tests/test_one.py", TESTS["test_one.py"].replace("self.assertIn('b'", "self.assertTrue('b'"))
        self.write("helper.py", FILES["helper.py"])
        self.assertEqual(self.wants(), 1, "only the test that was rewritten")

    def test_a_failure_runs_again_until_it_passes(self):
        self.write("core/b.js", "// nothing\n")
        run = self.cards()
        self.assertEqual(run.returncode, 1)
        self.assertIn("FAILED", run.stdout)
        self.assertIn("test_child", run.stdout)
        self.assertEqual(self.wants(), 2, "both that failed, although nothing has changed since")
        self.write("core/b.js", FILES["core/b.js"])
        self.assertEqual((self.cards().returncode, self.wants()), (0, 0))

    def test_a_doubt_runs_a_test(self):
        self.cards()
        with open(os.path.join(self.root, ".fdip_tests.json"), encoding="utf-8") as f:
            kept = json.load(f)
        self.assertEqual(len(kept["cards"]), 6)
        for broken in ("{", json.dumps({"format": -1, "cards": kept["cards"]})):
            self.write(".fdip_tests.json", broken)
            self.assertEqual(self.wants(), 6, "a record it cannot read counts for nothing")
        self.cards()
        self.assertEqual(self.wants(), 0)
        self.assertIn("6 cards ran", self.cards("--all").stdout)


if __name__ == "__main__":
    unittest.main()
