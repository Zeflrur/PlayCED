# SPDX-License-Identifier: AGPL-3.0-or-later
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)

import check_tasks  # noqa: E402


def card(owner, files):
    return "# T-0009 x\nOwner: %s\nStatus: open\nFiles: %s\nTests: tests.x\nDone when: it works\n" % (owner, files)


class HelperToolsTest(unittest.TestCase):
    def test_repo_map_is_current(self):
        run = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "make_repo_map.py"), "--check"],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout)

    def test_open_cards_are_valid(self):
        self.assertEqual(check_tasks.check(os.path.join(ROOT, "tasks", "open")), [])

    def test_two_cards_may_not_own_one_file(self):
        with tempfile.TemporaryDirectory() as folder:
            for name, owner in (("T-0001-a.md", "claude"), ("T-0002-b.md", "gemini")):
                with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                    f.write(card(owner, "a.py, b.py"))
            problems = check_tasks.check(folder)
            self.assertEqual(len(problems), 2, problems)   # a.py and b.py

    def test_card_needs_a_known_owner_and_fields(self):
        with tempfile.TemporaryDirectory() as folder:
            with open(os.path.join(folder, "T-0001-a.md"), "w", encoding="utf-8") as f:
                f.write("# T-0001 x\nOwner: nobody\nFiles: a.py\n")
            self.assertEqual(len(check_tasks.check(folder)), 3)   # bad owner, no Tests, no Done when

    @unittest.skipUnless(os.path.isdir(os.path.join(ROOT, ".git")), "needs a git checkout")
    def test_audit_pack_builds(self):
        run = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "make_audit_pack.py"), "--since", "HEAD~1"],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        with open(os.path.join(ROOT, "audit_pack.txt"), encoding="utf-8") as f:
            self.assertIn("Auditor checklist", f.read())


class ShortcutTest(unittest.TestCase):
    def test_shortcut_prefers_the_system_python(self):
        import install_launcher
        chosen = install_launcher.linux_python()
        if os.path.exists("/usr/bin/python3"):
            self.assertEqual(chosen, "/usr/bin/python3")
        else:
            self.assertEqual(chosen, sys.executable)
        entry = install_launcher.desktop_entry(chosen)
        self.assertIn('Exec="%s" "%s"' % (chosen, install_launcher.LAUNCHER_SCRIPT), entry)
