# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Saved (contract 64): one folder that nothing leads out of, logs that grow for ever, one way to save for every tool, and a page to find it all."""
import glob
import gzip
import io
import json
import os
import re
import tempfile
import unittest
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from unittest import mock

import fdip_host
from fdip_saved import SavedError, SavedFolder
from tests import test_news
from tests._kernel_test_util import ROOT


class FolderTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = os.path.join(tmp.name, "saved")
        self.f = SavedFolder(self.base)

    def test_nothing_leads_out_of_it(self):
        with open(os.path.join(os.path.dirname(self.base), "secret.txt"), "w") as f:
            f.write("no")
        for bad in ("../secret.txt", "a/../../secret.txt", "/etc/passwd", "..", ".", "", "a/", "/a", "a//b", "a/b/c/d.txt", ".hidden", "a/.bin/x", "con", "NUL.txt", "a\\b", "C:x", "a\0b", "x.", "x ", " x", "a\nb", "q" * 121, None, 7, ["a"]):
            for act in (lambda n: self.f.write(n, b""), self.f.read, self.f.drop, lambda n: self.f.move("ok.txt", n), lambda n: self.f.log(n, "{}")):
                with self.assertRaises(SavedError, msg=repr(bad)):
                    act(bad)
        for token in ("../secret.txt", "2026-12-27 101010/../../secret.txt", "x/y", None):
            with self.assertRaises(SavedError):
                self.f.back(token)
        self.f.write("ok.txt", b"1")
        os.symlink(os.path.dirname(self.base), os.path.join(self.base, "out"))
        os.symlink(os.path.join(os.path.dirname(self.base), "secret.txt"), os.path.join(self.base, "link.txt"))
        for bad in ("out/secret.txt", "link.txt"):
            with self.assertRaises(SavedError):
                self.f.read(bad)
        self.assertEqual([x["name"] for x in self.f.list()["files"]], ["ok.txt"], "links are not listed either")

    def test_nothing_is_overwritten_or_lost(self):
        self.assertEqual([self.f.write("Runs/a.json", b"%d" % i) for i in range(3)], ["Runs/a.json", "Runs/a 2.json", "Runs/a 3.json"])
        self.f.write("Runs/a.json", b"new", again=True)
        self.assertEqual((self.f.read("Runs/a.json"), len(self.f.list()["bin"])), (b"new", 1))
        self.assertEqual(self.f.back(self.f.list()["bin"][0]["name"]), "Runs/a 4.json")
        self.assertEqual(self.f.read("Runs/a 4.json"), b"0")
        with self.assertRaises(SavedError):
            self.f.move("Runs/a.json", "Runs/a 2.json")
        self.f.move("Runs/a.json", "Mine/best.json")
        token = self.f.drop("Mine/best.json")
        self.assertFalse(os.path.exists(os.path.join(self.base, "Mine")), "an empty folder goes")
        self.f.back(token)
        self.assertEqual(self.f.read("Mine/best.json"), b"new")
        self.f.drop("Mine/best.json")
        self.f.empty_bin()
        self.assertEqual(self.f.list()["bin"], [])

    def test_large_texts_are_packed_and_nobody_notices(self):
        text = json.dumps({"kind": "x", "list": list(range(40000))}).encode()
        self.f.write("Runs/big.json", text)
        self.assertTrue(os.path.isfile(os.path.join(self.base, "Runs", "big.json.gz")))
        entry = self.f.list()["files"][0]
        self.assertEqual((entry["name"], entry["packed"], self.f.read("Runs/big.json")), ("Runs/big.json", True, text))
        self.assertEqual(self.f.write("Runs/big.json", b"1"), "Runs/big 2.json", "the packed one has the name")
        with zipfile.ZipFile(io.BytesIO(self.f.zip("Runs"))) as z:
            self.assertEqual((z.namelist(), z.read("Runs/big.json")), (["Runs/big 2.json", "Runs/big.json"], text))
        with mock.patch.object(SavedFolder, "LARGE", 1000):
            for act in (lambda: self.f.write("x.bin", b"0" * 1001), lambda: self.f.read("Runs/big.json")):
                with self.assertRaises(SavedError):
                    act()

    def test_a_log_grows_for_ever_in_packed_parts(self):
        with mock.patch.object(SavedFolder, "PART", 1000):
            for i in range(60):
                self.f.log("Audits/2026-12.ndjson", json.dumps({"n": i, "t": "x" * 60}))
            names = [x["name"] for x in self.f.list()["files"]]
            self.assertIn("Audits/2026-12-001.ndjson", names)
            seen = [json.loads(line)["n"] for n in sorted(names, key=lambda n: (n == "Audits/2026-12.ndjson", n)) for line in self.f.read(n).splitlines()]
            self.assertEqual(seen, list(range(60)), "every line, in order")
            with gzip.open(os.path.join(self.base, "Audits", "2026-12-001.ndjson.gz")) as f:
                self.assertEqual(json.loads(f.readline())["n"], 0)
            for bad in ("a\nb", "x" * 2000):
                with self.assertRaises(SavedError):
                    self.f.log("Audits/2026-12.ndjson", bad)

    def test_a_full_disk_is_told(self):
        usage = mock.Mock(free=1000)
        with mock.patch("shutil.disk_usage", return_value=usage):
            for act in (lambda: self.f.write("a.txt", b"1"), lambda: self.f.log("a.ndjson", "{}")):
                with self.assertRaisesRegex(SavedError, "disk is almost full"):
                    act()


class OneWayTest(unittest.TestCase):
    def test_no_page_saves_by_itself(self):
        """Every file a person saves goes through PLAYCED_SAVED.give, so it is in Saved and says so."""
        for path in [p for w in ("core/*.js", "faces/*.html", "plugins/*.js", "fdip_host.py") for p in glob.glob(os.path.join(ROOT, w))]:
            with open(path, encoding="utf-8") as f:
                hits = re.findall(r"\.download = (?!\"\")", f.read())
            self.assertEqual(len(hits), 1 if path.endswith("fdip_look.js") else 0, path)


class SavedPageTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = SavedFolder(os.path.join(tmp.name, "saved"))
        patch = mock.patch.object(fdip_host, "SAVED", self.folder)
        patch.start()
        self.addCleanup(patch.stop)
        test_news.NewsPageTest.setUp(self)

    tearDown = test_news.NewsPageTest.tearDown

    def ask(self, path, data=None, **head):
        req = urllib.request.Request(self.root + path, data=data, headers=head)
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, r.read(), r.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read(), e.headers

    def test_the_address_is_for_our_pages_only(self):
        raw = "application/octet-stream"
        self.assertEqual(self.ask("/api/saved/put?name=a.html", b"<script>1</script>", **{"Content-Type": raw})[0], 200)
        status, body, head = self.ask("/api/saved/file?name=a.html")
        self.assertEqual((status, body, head["Content-Type"], head["X-Content-Type-Options"]), (200, b"<script>1</script>", raw, "nosniff"))
        self.assertTrue(head["Content-Disposition"].startswith("attachment"), "never shown as a page of ours")
        for path, data, how in (("/api/saved/put?name=b.txt", b"1", {"Content-Type": "text/plain"}), ("/api/saved/put?name=b.txt", b"1", {"Content-Type": raw, "Origin": "http://evil.example"}),
                                ("/api/saved/do", b'{"act":"drop","name":"a.html"}', {"Content-Type": "text/plain"}), ("/api/saved/do", b'{"act":"drop","name":"a.html"}', {"Content-Type": "application/json", "Origin": "http://evil.example"}),
                                ("/api/saved/put?name=" + urllib.parse.quote("../b.txt"), b"1", {"Content-Type": raw}), ("/api/saved/do", b'{"act":"burn"}', {"Content-Type": "application/json"})):
            self.assertIn(self.ask(path, data, **how)[0], (400, 403), path + str(how))
        self.assertEqual(self.ask("/api/saved", **{"Host": "evil.example"})[0], 403)
        self.assertEqual([f["name"] for f in self.folder.list()["files"]], ["a.html"])

    def test_every_save_leaves_a_copy(self):
        page = self.page
        page.goto(self.root + "/")
        page.wait_for_function("() => window.FDIP && FDIP.saveFile && document.querySelector('.border-maker')")
        with page.expect_download() as got:
            page.evaluate("FDIP.saveFile('layout.svg', '<svg/>')")
        self.assertEqual(got.value.suggested_filename, "layout.svg")
        page.wait_for_selector("#savedSays:has-text('a copy is in Saved: Cut files/layout.svg')")
        page.evaluate("PLAYCED_SAVED.setWay('here')")
        page.evaluate("PLAYCED_SAVED.give('p.json', JSON.stringify({ kind: 'playced.project' }))")
        page.wait_for_selector("#savedSays:has-text('Kept in Saved: Projects/p.json')")
        with mock.patch.object(self.folder, "write", side_effect=SavedError("The disk is almost full, so nothing was saved.")):
            with page.expect_download():
                page.evaluate("PLAYCED_SAVED.give('q.txt', 'x')")
            page.wait_for_selector("#savedSays:has-text('Saved took no copy: The disk is almost full')")
        page.evaluate("PLAYCED_SAVED.setWay('download')")
        with page.expect_download():
            page.evaluate("PLAYCED_SAVED.give('r.txt', 'x')")
        self.assertEqual(sorted(f["name"] for f in self.folder.list()["files"]), ["Cut files/layout.svg", "Projects/p.json"])
        self.assertEqual(self.errors, [])

    def test_the_page_finds_opens_renames_and_brings_back(self):
        page = self.page
        for name, text in (("Runs/coins.json", '{"kind":"fdip.blueprint"}'), ("Texts/list.txt", "eggs"), ("Pictures/dot.svg", '<svg xmlns="http://www.w3.org/2000/svg" width="9" height="9"/>')):
            self.folder.write(name, text.encode())
        page.goto(self.root + "/home")
        page.wait_for_selector("#flower.open")
        page.click("#savedGo")
        page.wait_for_selector("[data-pane=saved]")
        inside = page.frame_locator("[data-pane=saved] iframe")
        inside.locator("#files li").nth(2).wait_for()
        inside.locator("#find").fill("coin")
        self.assertEqual(inside.locator("#files li").count(), 1)
        inside.locator("#find").fill("")
        inside.locator("[data-name='Texts/list.txt'] [data-act=open]").click()
        self.assertIn("eggs", inside.locator("#savedLook pre").inner_text())
        page.keyboard.press("Escape")
        inside.locator("[data-name='Texts/list.txt'] [data-act=rename]").click()
        inside.locator("#newName").fill("Shop/today")
        inside.locator("#newName").press("Enter")
        inside.locator("[data-name='Shop/today.txt'] [data-act=drop]").click()
        inside.locator("#sayGo").click()
        inside.locator("[data-name='Shop/today.txt']").wait_for()
        page.click("#bag")
        page.wait_for_selector("#savedAll:has-text('3 files')")
        self.assertEqual(self.errors, [])

    def test_a_backup_and_the_way_back(self):
        page = self.page
        page.goto(self.root + "/saved")
        page.evaluate("localStorage.setItem('playced_test_v1', 'before'); localStorage.setItem('other', 'mine')")
        page.click("#backups summary")
        page.click("#backup")
        page.wait_for_selector("#files [data-act=open]")
        page.evaluate("localStorage.setItem('playced_test_v1', 'after')")
        page.click("#files [data-act=open]")
        page.click("#backGo")
        page.wait_for_selector("#say:has-text('It is back')")
        self.assertEqual(page.evaluate("[localStorage.getItem('playced_test_v1'), localStorage.getItem('other')]"), ["before", "mine"])
        self.assertEqual(len(self.folder.list()["files"]), 2, "what was there became a backup first")
        kept = json.loads(self.folder.read(self.folder.list()["files"][0]["name"]))
        self.assertNotIn("other", kept["keep"], "only what is PlayCED's")
        page.set_viewport_size({"width": 390, "height": 800})
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 390)
        self.assertEqual(self.errors, [])

    def test_leave_no_trace_pauses_logs_and_saved_copies(self):
        page = self.page
        page.goto(self.root + "/saved")
        page.click("#ways summary")
        page.check("#noTrace")
        self.assertFalse(page.is_hidden("#noTraceNote"))
        self.assertTrue(page.evaluate("PLAYCED_SAVED.noTrace()"))
        self.assertFalse(page.evaluate("PLAYCED_SAVED.log('Audits', '{}')"))
        self.assertEqual(self.folder.list()["files"], [])
        with page.expect_download() as got:
            page.evaluate("PLAYCED_SAVED.give('quiet.txt', 'hi')")
        self.assertEqual(got.value.suggested_filename, "quiet.txt")
        page.wait_for_selector("#savedSays:has-text('Leave no trace')")
        self.assertEqual(self.folder.list()["files"], [])
        page.uncheck("#noTrace")
        self.assertTrue(page.is_hidden("#noTraceNote"))
        self.assertFalse(page.evaluate("PLAYCED_SAVED.noTrace()"))
        with page.expect_download():
            page.evaluate("PLAYCED_SAVED.give('kept.txt', 'ok')")
        page.wait_for_selector("#savedSays:has-text('Texts/kept.txt')")
        self.assertEqual([f["name"] for f in self.folder.list()["files"]], ["Texts/kept.txt"])
        self.assertEqual(self.errors, [])

    def test_save_as_sheet(self):
        page = self.page
        page.goto(self.root + "/saved")
        page.evaluate("() => { window.__sa = PLAYCED_SAVED.saveAs({ name: 'demo.txt', shelf: 'Texts', formats: [{ label: 'Text (.txt)', ext: '.txt', type: 'text/plain', make: async () => 'hello' }] }); }")
        page.wait_for_selector("#saveAsSheet[open]")
        self.assertEqual(page.input_value("#saveAsName"), "demo.txt")
        page.select_option("#saveAsDest", "saved")
        page.click("#saveAsConfirm")
        res = page.evaluate("() => window.__sa")
        self.assertTrue(res and res.get("ok"))
        self.assertIn("Texts/demo.txt", [f["name"] for f in self.folder.list()["files"]])
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
