# SPDX-License-Identifier: AGPL-3.0-or-later
"""The files of a GitHub Release, and the text of a problem report."""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.parse
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import make_release  # noqa: E402
from tests import test_news  # noqa: E402


def committed_copy(folder):
    """What lies in this folder now, as one commit of its own, so the test also works on unfinished work."""
    copy = os.path.join(folder, "repo")
    shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", "__pycache__", "dist", "bundles", "runs", "*_standalone.py"))
    for cmd in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "t"]):
        subprocess.run(["git", *cmd], cwd=copy, check=True, capture_output=True)
    return copy


class ReleaseFilesTest(unittest.TestCase):
    def test_everything_a_release_needs(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = committed_copy(tmp)
            run = lambda *more: subprocess.run([sys.executable, os.path.join("tools", "make_release.py"), "--out", os.path.join(tmp, "out"), *more], cwd=copy, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
            done = run()
            self.assertEqual(done.returncode, 0, done.stderr)
            version = os.listdir(os.path.join(tmp, "out"))[0]
            folder = os.path.join(tmp, "out", version)
            names = sorted(os.listdir(folder))
            self.assertEqual(names, ["RELEASE_NOTES.md", "SHA256SUMS.txt", "playced-%s.py" % version, "playced-sandbox-%s.py" % version])
            read = lambda name: Path(folder, name).read_text(encoding="utf-8")
            for line in read("SHA256SUMS.txt").splitlines():
                sha, name = line.split("  ")
                self.assertEqual(hashlib.sha256(Path(folder, name).read_bytes()).hexdigest(), sha)
                self.assertIn(sha, read("RELEASE_NOTES.md"))
            self.assertIn("releases/new?tag=v" + version, done.stdout)
            self.assertIn("no tag", done.stdout)
            self.assertIn("pre-release", done.stdout)
            self.assertIn("**This is a pre-release.**", read("RELEASE_NOTES.md"))
            for anchor in re.findall(r"FEATURES\.md#([\w-]+)", read("RELEASE_NOTES.md")):
                titles = [re.sub(r"[^\w -]", "", t.lower()).strip().replace(" ", "-") for t in re.findall(r"^#+ (.+)$", Path(ROOT, "FEATURES.md").read_text(encoding="utf-8"), re.M)]
                self.assertIn(anchor, titles)
            self.assertEqual(run("--since", version).returncode, 0)
            self.assertNotIn("- **", read("RELEASE_NOTES.md").split("## Start it")[0], "--since tells only what came after it")
            with open(os.path.join(copy, "README.md"), "a", encoding="utf-8") as f:
                f.write("unfinished\n")
            refused = run()
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn("not committed", refused.stderr)

    def test_after_one_point_zero_it_is_no_pre_release(self):
        self.assertNotIn("pre-release", make_release.notes("1.0.0.0", "x", [], [("a", "b", "c")], "https://example.com"))


class ReportTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))
    setUp, tearDown = test_news.NewsPageTest.setUp, test_news.NewsPageTest.tearDown

    def test_a_report_is_read_first_and_holds_what_helps(self):
        page = self.page
        page.goto(self.root + "/")
        page.wait_for_function("typeof loadedPluginNames !== 'undefined' && loadedPluginNames.size > 5")
        page.evaluate("setTimeout(() => { throw new Error('a test mistake'); }, 0)")
        page.wait_for_timeout(200)
        self.errors.clear()
        page.click("#fdipAboutLink")
        page.click("#fdipAboutModal a[href='#report']")
        page.locator("#fdipAboutModal").wait_for(state="detached", timeout=3000)
        text = page.input_value("#fdipReportText")
        for part in ("What happened:", "PlayCED", "Browser: ", "Plugins (", "Look: dark", "Settings: ", "r(n) = ", "a test mistake"):
            self.assertIn(part, text)
        self.assertNotIn("undefined", text)
        page.fill("#fdipReportText", "only this & that")
        page.evaluate("document.getElementById('fdipReportGo').addEventListener('click', e => e.preventDefault())")
        page.click("#fdipReportGo")
        link = urllib.parse.urlparse(page.get_attribute("#fdipReportGo", "href"))
        self.assertEqual((link.netloc, link.path), ("github.com", "/Zeflrur/PlayCED/issues/new"))
        self.assertEqual(urllib.parse.parse_qs(link.query), {"template": ["problem.yml"], "details": ["only this & that"]})

    def test_the_form_has_the_field_the_program_fills(self):
        with open(os.path.join(ROOT, ".github", "ISSUE_TEMPLATE", "problem.yml"), encoding="utf-8") as f:
            self.assertIn("id: details", f.read())


if __name__ == "__main__":
    unittest.main()
