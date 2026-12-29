# SPDX-License-Identifier: AGPL-3.0-or-later
"""The citation page (contract 37): whose work PlayCED uses, who helped to build it, and the gate that keeps it true."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import fdip_host
from tests import test_news
from tests._kernel_test_util import ROOT, raise_bar

sys.path.insert(0, os.path.join(ROOT, "tools"))

import check_docs  # noqa: E402


class GateTest(unittest.TestCase):
    def copy(self, tmp, change=None, sources=None):
        (Path(tmp) / "data").mkdir(exist_ok=True)
        for name in ("SOURCES.md", "IDEAS.md", "CHANGELOG.md", "CITATION.cff", "data/citations.json"):
            shutil.copy(os.path.join(ROOT, name), os.path.join(tmp, name))
        page = Path(tmp, "data", "citations.json")
        data = json.loads(page.read_text(encoding="utf-8"))
        if change:
            change(data)
            page.write_text(json.dumps(data), encoding="utf-8")
        if sources:
            with open(os.path.join(tmp, "SOURCES.md"), "a", encoding="utf-8") as f:
                f.write(sources)
        return check_docs.check_citations(tmp)

    def test_the_page_agrees_with_the_sources_and_the_changelog(self):
        self.assertEqual(check_docs.check_citations(ROOT), [])

    def test_the_gate_closes(self):
        """A work that only one of the two names, a release without a name, a wrong number: each stops a release."""
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.copy(tmp), [])
            for change, sources, says in (
                    (None, "\n[New](https://doi.org/10.1000/xyz123)\n", "SOURCES.md also names https://doi.org/10.1000/xyz123"),
                    (lambda d: d["works"][0]["list"].append("Zzz. [here](https://example.com/z)"), None, "also names https://example.com/z"),
                    (lambda d: d.update(by=""), None, "nobody is named"), (lambda d: d.update(by="Claude Opus 9"), None, "does not say so"),
                    (lambda d: d.update(releases=3), None, "number 3"), (lambda d: d["works"][0]["list"].reverse(), None, "alphabet")):
                with self.subTest(says):
                    self.assertIn(says, " ".join(self.copy(tmp, change, sources)))


class CitationPageTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))
    setUp, tearDown = test_news.NewsPageTest.setUp, test_news.NewsPageTest.tearDown

    def test_it_shows_everything_and_asks_nobody_outside(self):
        with open(os.path.join(ROOT, "data", "citations.json"), encoding="utf-8") as f:
            data = json.load(f)
        page, asked = self.page, []
        page.on("request", lambda r: asked.append(r.url))
        page.goto(self.root + "/citations")
        self.assertEqual([page.locator("#lists li").count(), page.locator("#swirl circle").count(), page.locator("#who > div").count()], [sum(len(w["list"]) for w in data["works"]), data["releases"], len(data["helpers"])])
        text = page.inner_text("main")
        self.assertNotIn("](", text, "every link was understood")
        self.assertNotIn("*", text)
        for t in data["record"]["missing"] if not data["record"]["complete"] else []:
            self.assertIn(t, text, "what is missing is said")
        for w in (w for h in data["helpers"] for w in h["worked"]):
            self.assertIn(w["model"], text)
        self.assertIn("Claude Sonnet 5.5", text)
        self.assertIn("Gemini", text)
        self.assertIn("(Version %s) [Computer software]" % fdip_host.VERSION, page.inner_text("[data-way=APA]"))
        self.assertIn("version = {%s}" % fdip_host.VERSION, page.inner_text("[data-way=BibTeX]"))
        gap = page.evaluate("""() => { const c = [...document.querySelectorAll('#swirl circle')].map(e => ['cx', 'cy', 'r'].map(k => +e.getAttribute(k))); let m = 99;
            c.forEach((a, i) => c.slice(i + 1).forEach(b => { m = Math.min(m, Math.hypot(a[0] - b[0], a[1] - b[1]) - a[2] - b[2]); })); return m; }""")
        self.assertGreater(gap, 0, "no two discs touch")
        self.assertTrue(all(u.startswith((self.root, "data:")) for u in asked), asked)
        self.assertEqual(self.errors, [])

    def test_it_opens_from_home_and_from_about(self):
        page = self.page
        page.goto(self.root + "/home")
        raise_bar(page)
        page.click("#citeGo")
        page.frame_locator("[data-pane=citations] iframe").locator("#lists li").first.wait_for()
        page.click("[data-pane=citations] header button:text-is('Close')")
        page.click("[data-room=placer]")
        placer = page.frame_locator("[data-pane=placer] iframe")
        placer.locator("#fdipAboutLink").click()
        placer.locator("#fdipAboutModal a:text-is('Citations')").click()
        page.locator("[data-pane=citations]").wait_for(timeout=5000)
        page.reload()
        page.locator("[data-pane=citations]").wait_for(timeout=5000)
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
