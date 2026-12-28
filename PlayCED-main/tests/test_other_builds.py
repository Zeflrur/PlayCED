# SPDX-License-Identifier: AGPL-3.0-or-later
"""Another build than the current one, safe mode and the old engine: from each there is a way back that everyone can see."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request

from tests._kernel_test_util import ROOT

OLD = """import http.server, socketserver
VERSION = "0.5.0"
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(b"<h1>an old page</h1>")
    def log_message(self, *a): pass
with socketserver.TCPServer(("127.0.0.1", 0), H) as s:
    print("http://127.0.0.1:%d" % s.server_address[1], flush=True); s.serve_forever()
"""


class OtherBuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
            cls.pw = sync_playwright().start()
            cls.browser = cls.pw.chromium.launch()
        except Exception as e:
            raise unittest.SkipTest("playwright/chromium unavailable: %s" % e)
        cls.tmp = tempfile.TemporaryDirectory()
        base = os.path.join(cls.tmp.name, "PlayCED")
        shutil.copytree(ROOT, base, ignore=shutil.ignore_patterns(".git", "__pycache__", "tests", "docs", "experiments", "runs", "bundles", "dist"))
        shutil.copy(os.path.join(base, "fdip_host.py"), os.path.join(base, "fdip_host_V1.07.py"))
        with open(os.path.join(base, "fdip_host_V1.01.py"), "w", encoding="utf-8") as f:
            f.write(OLD)
        cls.launcher = subprocess.Popen([sys.executable, "-u", "fdip_launcher.py", "--control"], cwd=base, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=dict(os.environ, FDIP_NO_BROWSER="1"))
        cls.control = re.search(r"http://\S+", cls.launcher.stdout.readline()).group()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.launcher.terminate()
        cls.launcher.wait(timeout=15)
        cls.launcher.stdout.close()
        cls.tmp.cleanup()

    def status(self):
        with urllib.request.urlopen(self.control + "/api/status", timeout=5) as r:
            return json.load(r)

    def choose(self, page, build):
        page.goto(self.control + "/")
        page.locator("#hostBuildSelect option").nth(2).wait_for(state="attached")
        page.select_option("#hostBuildSelect", build)
        page.click("#launchHostBtn")

    def test_from_a_build_that_knows_nothing_of_a_way_back(self):
        page = self.browser.new_page()
        self.choose(page, "fdip_host_V1.01.py")
        page.wait_for_url("**/older", timeout=20000)
        self.assertIn("version 0.5.0", page.inner_text("main"))
        with page.expect_popup() as other:
            page.click("#showOlder")
        self.assertIn("an old page", other.value.inner_text("body"))
        other.value.close()
        page.goto(self.control + "/go/back")
        self.assertTrue(page.url.endswith("/older"), "starting PlayCED again does not lead into the old one: " + page.url)
        page.click("#toCurrent")
        page.wait_for_url("**/home**", timeout=20000)
        page.locator("[data-room=placer]").wait_for()
        self.assertEqual(self.status()["procs"]["host"]["script"], "fdip_host.py")
        page.close()

    def test_from_another_build_and_from_safe_mode(self):
        page = self.browser.new_page()
        self.choose(page, "fdip_host_V1.07.py")
        page.wait_for_url("**/home**", timeout=20000)
        self.assertIn("fdip_host_V1.07.py", page.inner_text("#strip"))
        page.click("#strip a")
        page.wait_for_url("**/home**", timeout=20000)
        for _ in range(50):
            if self.status()["procs"]["host"]["script"] == "fdip_host.py":
                break
            time.sleep(0.2)
        page.locator("[data-room=placer]").wait_for()
        self.assertEqual((self.status()["procs"]["host"]["script"], page.locator("#strip").count()), ("fdip_host.py", 0))
        page.goto(self.control + "/")
        page.click("#launchSafeBtn")
        page.wait_for_url("**/home**", timeout=20000)
        self.assertIn("Safe mode", page.inner_text("#strip"))
        page.click("#strip a")
        page.locator("#strip").wait_for(state="detached", timeout=20000)
        self.assertFalse(self.status()["procs"]["host"]["safe"])
        page.close()

    def test_the_list_says_which_version_each_build_is(self):
        page = self.browser.new_page()
        page.goto(self.control + "/")
        page.locator("#hostBuildSelect option").nth(2).wait_for(state="attached")
        words = page.locator("#hostBuildSelect option").all_inner_texts()
        self.assertTrue(words[0].startswith("This version, "), words)
        self.assertIn("fdip_host_V1.01.py, 0.5.0", words)
        page.close()

    def test_from_the_old_engine(self):
        page = self.browser.new_page()
        page.goto(self.control + "/go/current")
        page.goto(re.match(r"http://[^/]+", page.url).group() + "/?engine=v1")
        page.locator("#mainEngineLink").click()
        page.wait_for_function("window.FDIP && FDIP.kernel && FDIP.kernel.getEngine() === 'v2'")
        self.assertEqual(page.locator("#mainEngineLink").count(), 0)
        page.close()


if __name__ == "__main__":
    unittest.main()
