# SPDX-License-Identifier: AGPL-3.0-or-later
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import card_table  # noqa: E402

HAS_GIT = subprocess.run(["git", "--version"], capture_output=True).returncode == 0


def run(folder, *args):
    subprocess.run(["git", "-C", folder, "-c", "user.email=t@t", "-c", "user.name=t"] + list(args),
                   capture_output=True, check=True)


class CardTableTest(unittest.TestCase):
    def test_status_lists_cards_and_meter(self):
        text = card_table.status()
        self.assertIn("Stacks", text)
        self.assertIn("Audit meter", text)
        self.assertNotIn("T-0001 T-0001", text)

    def test_bundle_has_prompt_files_and_map(self):
        with tempfile.TemporaryDirectory() as out:
            result = card_table.bundle("T-0001", out_root=out)
            prompt = os.path.join(result["folder"], "PROMPT.md")
            with open(prompt, encoding="utf-8") as f:
                text = f.read()
            self.assertIn("Change only these files: README.md, FEATURES.md", text)
            self.assertIn("tests.test_repo", text)
            for rel in ("README.md", "FEATURES.md", "docs/REPO_MAP.md"):
                self.assertTrue(os.path.isfile(os.path.join(result["folder"], "files", rel)), rel)
            self.assertGreater(result["tokens"], 100)
            self.assertEqual(result["missing"], [])

    def test_unknown_card_is_an_error(self):
        with self.assertRaises(SystemExit):
            card_table.bundle("T-9999")

    def test_handoff_has_version_cards_and_rules(self):
        text = card_table.handoff()
        self.assertIn("Version " + card_table.version(), text)
        self.assertIn("T-0001", text)
        self.assertIn("Working rules", text)
        self.assertNotIn("{{STATE}}", text)

    def test_weights_follow_what_was_touched(self):
        self.assertEqual(card_table.file_weight("core/fdip_kernel.js"), 5)
        self.assertEqual(card_table.file_weight("README.md"), 1)
        self.assertEqual(card_table.file_weight("tools/card_table.py"), 8)
        self.assertEqual(card_table.file_weight("fdip_host.py"), 4)

    @unittest.skipUnless(HAS_GIT, "needs git")
    def test_meter_counts_since_the_audit_tag(self):
        with tempfile.TemporaryDirectory() as repo:
            run(repo, "init", "-q")
            os.makedirs(os.path.join(repo, "core"))
            for rel, text in (("docs.md", "a"), ("core/x.js", "b")):
                with open(os.path.join(repo, rel), "w", encoding="utf-8") as f:
                    f.write(text)
                run(repo, "add", "-A")
                run(repo, "commit", "-q", "-m", rel)
            self.assertEqual(card_table.meter(repo)["points"], 6)       # docs 1 + core 5
            run(repo, "tag", "audited-2026-01-01")
            self.assertEqual(card_table.meter(repo)["points"], 0)
            with open(os.path.join(repo, "docs.md"), "w", encoding="utf-8") as f:
                f.write("changed")
            run(repo, "commit", "-qam", "more docs")
            self.assertEqual(card_table.meter(repo)["points"], 1)


if __name__ == "__main__":
    unittest.main()
