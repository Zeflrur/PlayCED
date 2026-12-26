# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import math
import re
import socketserver
import threading
import unittest

import fdip_launcher

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None


@unittest.skipIf(sync_playwright is None, "playwright not installed")
class LauncherSweepTest(unittest.TestCase):
    def test_sweep_runs_on_engine_without_overlap(self):
        server = socketserver.TCPServer(("127.0.0.1", 0), fdip_launcher.LauncherHandler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page()
                posts = []
                page.on("request", lambda r: posts.append(r.url) if "headless_sweep" in r.url else None)
                page.goto("http://127.0.0.1:%d/" % server.server_address[1])
                for bounded in (True, False):
                    with self.subTest(bounded=bounded):
                        page.set_checked("#hlBounded", bounded)
                        page.fill("#hlSteps", "3")
                        page.click("#hlRunBtn")
                        page.wait_for_function("() => /TOP 5|failed/.test(document.getElementById('hlResultsBox').textContent)", timeout=60000)
                        with page.expect_download() as d:
                            page.click("#hlExportJsonBtn")
                        with open(d.value.path(), encoding="utf-8") as f:
                            units = json.load(f)["units"]
                        self.assertGreater(len(units), 1)
                        for i, a in enumerate(units):
                            for b in units[:i]:
                                self.assertGreaterEqual(math.hypot(a["x"] - b["x"], a["y"] - b["y"]), a["r"] + b["r"] - 0.01)
                            if bounded:
                                self.assertLessEqual(math.hypot(a["x"], a["y"]) + a["r"], float(page.input_value("#hlR")) + 0.01)
                # Each offset must really be applied.
                page.fill("#hlRExpr", "r0 * 2 * sqrt(n) + offset * 60")
                page.evaluate("() => { document.getElementById('hlResultsBox').textContent = ''; }")
                page.click("#hlRunBtn")
                page.wait_for_function("() => /TOP 5|failed/.test(document.getElementById('hlResultsBox').textContent)", timeout=60000)
                self.assertGreater(len(set(re.findall(r"R_eff: ([0-9.]+)", page.inner_text("#hlResultsBox")))), 1)
                self.assertEqual(posts, [])
                browser.close()
        finally:
            server.shutdown()
            server.server_close()

    def test_the_calculator_button_opens_the_calculator_only(self):
        server = fdip_launcher.LocalServer(("127.0.0.1", 0), fdip_launcher.LauncherHandler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page()
                page.goto("http://127.0.0.1:%d/" % server.server_address[1])
                for _ in range(2):                                             # the second time the host is running already
                    with page.expect_popup(timeout=30000) as got:
                        page.click("#launchCalcBtn")
                    got.value.wait_for_selector("#go")
                    self.assertTrue(got.value.url.endswith("/calculator"))
                    got.value.close()
                with page.expect_popup(timeout=30000) as got:
                    page.click("#launchHomeBtn")
                got.value.wait_for_selector("#seed")
                self.assertTrue(got.value.url.endswith("/home"))
                browser.close()
        finally:
            fdip_launcher.stop_managed_app("host")
            server.shutdown()
            server.server_close()
