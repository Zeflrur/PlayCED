# SPDX-License-Identifier: AGPL-3.0-or-later
"""The files of a GitHub Release, and the text of a problem report."""
import hashlib
import json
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


def committed_copy(folder, complete=True):
    """What lies in this folder now, as one commit of its own, so the test also works on unfinished work."""
    copy = os.path.join(folder, "repo")
    shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", "__pycache__", "dist", "bundles", "runs", "*_standalone.py"))
    page = Path(copy, "data", "citations.json")
    data = json.loads(page.read_text(encoding="utf-8"))
    data["record"] = {"complete": complete, "confirmed": None, "missing": []}
    page.write_text(json.dumps(data), encoding="utf-8")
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

    def test_nothing_is_made_before_the_record_of_models_is_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = committed_copy(tmp, complete=False)
            done = subprocess.run([sys.executable, os.path.join("tools", "make_release.py"), "--out", os.path.join(tmp, "out")], cwd=copy, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
            self.assertNotEqual(done.returncode, 0)
            self.assertIn("record of AI models is not complete", done.stderr)
            self.assertFalse(os.path.exists(os.path.join(tmp, "out")))

    def test_after_one_point_zero_it_is_no_pre_release(self):
        self.assertNotIn("pre-release", make_release.notes("1.0.0.0", "x", [], [("a", "b", "c")], "https://example.com"))


class ReportTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))
    setUp, tearDown = test_news.NewsPageTest.setUp, test_news.NewsPageTest.tearDown

    def start(self):
        self.page.goto(self.root + "/")
        self.page.wait_for_function("() => fetchAndLoadPlugins.done")

    def test_a_report_is_read_first_and_holds_what_helps(self):
        self.start()
        page = self.page
        page.evaluate("setTimeout(() => { throw new Error('a test mistake'); }, 0)")
        page.wait_for_timeout(200)
        self.errors.clear()
        page.click("#fdipAboutLink")
        page.click("#fdipAboutModal a[href='#report']")
        page.locator("#fdipAboutModal").wait_for(state="detached", timeout=3000)
        text = page.evaluate("PLAYCED_REPORT.compose()")
        for part in ("What happened:", "PlayCED", "Browser: ", "Plugins (", "Look: dark", "Settings: ", "r(n) = ", "a test mistake"):
            self.assertIn(part, text)
        self.assertNotIn("undefined", text)
        self.assertEqual(page.locator("#fdipReportText").text_content(), text, "what goes out is what can be read")
        page.fill("#fdipReport-happened", "only this & that")
        page.locator("#fdipReport details:has(#fdipReportFacts) summary").click()
        page.fill("#fdipReportFacts", "nothing more")
        page.evaluate("document.getElementById('fdipReportGo').addEventListener('click', e => e.preventDefault())")
        page.click("#fdipReportGo")
        link = urllib.parse.urlparse(page.get_attribute("#fdipReportGo", "href"))
        self.assertEqual((link.netloc, link.path), ("github.com", "/Zeflrur/PlayCED/issues/new"))
        asked = urllib.parse.parse_qs(link.query)
        self.assertEqual((asked["template"], asked["details"][0].split()), (["problem.yml"], "What happened: only this & that What I expected: --- nothing more".split()))
        page.fill("#fdipReportFacts", "\u00e4" * 9000)
        page.click("#fdipReportGo")
        self.assertLess(len(page.get_attribute("#fdipReportGo", "href")), 7500, "GitHub refuses a longer address")
        self.assertEqual(self.errors, [])

    def test_steps_a_part_and_a_picture(self):
        self.start()
        page = self.page
        page.evaluate("fdipReport()")
        page.click("#fdipRecord")
        page.locator("#fdipReport").wait_for(state="detached")
        page.select_option("#unitShapeSelect", "hexagon")
        page.wait_for_timeout(450)
        page.evaluate("document.getElementById('zonesBtn').addEventListener('click', () => { setTimeout(() => { throw new Error('it broke'); }, 0); }, { once: true })")
        page.click("#zonesBtn")
        page.locator("#boardCanvas").wait_for()
        page.wait_for_timeout(450)
        self.assertTrue(page.locator("#fdipReportStrip").is_visible(), "the strip stays, also over a window")
        page.click("#fdipPoint")
        page.click("#boardCanvas")
        before = page.evaluate("JSON.stringify(FDIP.getSettings())")
        page.click("#fdipShoot")
        page.wait_for_timeout(1000)
        page.click("#fdipRecordStop")
        self.errors.clear()
        steps = page.locator("#fdipSteps input:nth-of-type(1)").evaluate_all("e => e.map(x => x.value)")
        self.assertEqual([s.split(" ")[0] for s in steps], ["Set", "Pressed", "This"])
        self.assertIn("to Hexagon", steps[0])
        page.locator("#fdipSteps li").nth(1).locator("input").nth(1).fill("the window came up empty")
        text = page.evaluate("PLAYCED_REPORT.compose()")
        for part in ('Changed: unit = "hexagon"', "Mistake: Uncaught Error: it broke", "Then: the window came up empty", "#unitShapeSelect: ", "Pictures: 1"):
            self.assertIn(part, text)
        self.assertEqual(page.evaluate("JSON.stringify(FDIP.getSettings())"), before, "looking changes nothing")
        # The picture shows the page, a mark covers what is under it, and undo brings it back.
        shot = page.locator(".fdipShot")
        shot.scroll_into_view_if_needed()
        look = "c => { const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, s = new Set(); for (let i = 0; i < d.length; i += 404) s.add(d[i] + ',' + d[i + 1] + ',' + d[i + 2]); return s.size; }"
        self.assertGreater(shot.evaluate(look), 20, "it is not an empty picture")
        middle = "c => [...c.getContext('2d').getImageData(c.width * .1, c.height * .5, 1, 1).data].join()"
        was, box = shot.evaluate(middle), shot.bounding_box()
        page.click("[data-tool=cover]")
        page.mouse.move(box["x"] + box["width"] * 0.05, box["y"] + box["height"] * 0.4)
        page.mouse.down()
        page.mouse.move(box["x"] + box["width"] * 0.2, box["y"] + box["height"] * 0.6, steps=4)
        page.mouse.up()
        self.assertEqual(shot.evaluate(middle), "0,0,0,255")
        with page.expect_download() as saved:
            page.click("#fdipReport button:text-is('Save as one file')")
        report = json.loads(Path(saved.value.path()).read_text(encoding="utf-8"))
        self.assertEqual((report["kind"], len(report["steps"]), len(report["pictures"]), report["settings"]["unit"]), ("fdip.report", 3, 1, "hexagon"))
        page.click("#fdipPictures button:text-is('Undo')")
        self.assertEqual(shot.evaluate(middle), was)
        self.assertEqual(self.errors, [])

    def test_the_code_behind_a_part_is_what_the_code_says(self):
        self.start()
        page = self.page
        found = page.evaluate("PLAYCED_REPORT.paths('zonesBtn')")
        self.assertIn({"name": "sizeHint", "file": "fdip_host.py"}, found["used"])
        self.assertIn({"name": "zonesText", "file": "core/fdip_kernel.js"}, found["leads"])
        self.assertIn("rawSettings", [f["name"] for f in page.evaluate("PLAYCED_REPORT.paths('rExprInput')")["used"]], "through the table of controls")
        with_text = Path(ROOT, "fdip_host.py").read_text(encoding="utf-8")
        for f in found["used"]:
            self.assertRegex(with_text, r"function %s\(|\b%s = " % (f["name"], f["name"]) if f["name"] else "zonesBtn")
        code = "FDIP.registerSkeleton({ meta: { name: 'secret', version: '1.0.0', title: 'S', summary: 'S.', requires: [] }, validate: () => ({ ok: true, missing: [] }), init: api => { function quietly() { document.getElementById('targetNNum').value = 5; api.getSettings(); } window.quietly = quietly; } });"
        page.evaluate("code => startPlugin('secret', code)", code)
        page.evaluate("fdipReport()")      # the window reads the code anew
        mine = page.evaluate("PLAYCED_REPORT.paths('targetNNum')")
        self.assertIn({"name": "quietly", "file": "plugins/secret.js"}, mine["used"], "a plugin cannot hide")
        self.assertIn({"name": "getSettings", "file": "fdip_host.py"}, mine["leads"])
        self.assertEqual(self.errors, [])

    def test_the_form_has_the_field_the_program_fills(self):
        with open(os.path.join(ROOT, ".github", "ISSUE_TEMPLATE", "problem.yml"), encoding="utf-8") as f:
            self.assertIn("id: details", f.read())


if __name__ == "__main__":
    unittest.main()
