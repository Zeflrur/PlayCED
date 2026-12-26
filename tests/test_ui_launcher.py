# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import math
import os
import re
import socketserver
import subprocess
import sys
import threading
import unittest
import urllib.error
import urllib.request

import fdip_host
import fdip_launcher

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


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

    def test_everything_opens_in_the_same_window_and_leads_back(self):
        server = fdip_launcher.LocalServer(("127.0.0.1", 0), fdip_launcher.LauncherHandler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page, errors = browser.new_page(), []
                page.on("pageerror", lambda e: errors.append(str(e)))
                control = "http://127.0.0.1:%d/" % server.server_address[1]
                page.goto(control)
                for _ in range(2):                                             # the second time the host is running already
                    page.click("#launchCalcBtn")
                    page.wait_for_selector("#go", timeout=30000)
                    self.assertTrue(page.url.endswith("/calculator"))
                    page.goto(control)
                page.click("#launchHostBtn")
                page.click('[data-room="placer"]')
                page.frame_locator('[data-pane="placer"] iframe').locator("#toggleRunBtn").wait_for(timeout=30000)
                page.click("#dock")
                page.click("#workshop button:has-text('Sandbox')")
                page.wait_for_selector("#wayBack", timeout=30000)
                page.click("#wayBack")
                page.wait_for_selector('[data-pane="placer"]', timeout=30000)
                self.assertTrue(page.is_hidden("#flower"), "back where you were")
                page.click("#dock")
                page.click("#workshop button:has-text('Control Center')")
                page.click("#launchSafeBtn")                                   # a new start, because plugins were on
                page.wait_for_function("window.FDIP_SAFE_MODE === true", timeout=30000)
                page.goto(control + "go/home")
                page.wait_for_selector("#flower", state="attached")
                self.assertEqual(len(page.context.pages), 1)
                self.assertEqual(errors, [])
                browser.close()
        finally:
            for key in ("host", "sandbox"):
                fdip_launcher.stop_managed_app(key)
            server.shutdown()
            server.server_close()


class OneWindowTest(unittest.TestCase):
    """How PlayCED starts: straight into the app, once, and at the address where the browser remembers things."""

    def ask(self, url, **headers):
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        try:
            with opener.open(urllib.request.Request(url, headers=headers), timeout=30) as r:
                return r.status, r.headers.get("Location")
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.headers.get("Location")

    def test_other_websites_cannot_start_anything(self):
        server = fdip_launcher.LocalServer(("127.0.0.1", 0), fdip_launcher.LauncherHandler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        go = "http://127.0.0.1:%d/go/sandbox" % server.server_address[1]
        try:
            for headers in ({"Sec-Fetch-Site": "cross-site"}, {}, {"Referer": "https://example.com/"}, {"Host": "example.com", "Sec-Fetch-Site": "none"}):
                self.assertEqual(self.ask(go, **headers)[0], 403, headers)
            self.assertIsNone(fdip_launcher.MANAGED_PROCS["sandbox"]["proc"])
            self.assertEqual(self.ask(go.replace("sandbox", "etc"), **{"Sec-Fetch-Site": "none"})[0], 404)
            status, where = self.ask(go, **{"Sec-Fetch-Site": "same-site"})
            self.assertEqual(status, 302)
            self.assertRegex(where, r"^http://127\.0\.0\.1:\d+/$")
            self.assertEqual(self.ask(go, **{"Sec-Fetch-Site": "cross-site"}), (302, where), "it runs already, so a link to it starts nothing")
        finally:
            fdip_launcher.stop_managed_app("sandbox")
            server.shutdown()
            server.server_close()

    def test_a_restart_keeps_the_address(self):
        """KI-61: for a minute the old address was taken by connections that were closing, and the app moved to another one."""
        for module in (fdip_host, fdip_launcher):
            port = 0
            for _ in range(3):
                server = module.LocalServer(("127.0.0.1", port), module.ModularHandler if module is fdip_host else module.LauncherHandler)
                port = server.server_address[1]
                threading.Thread(target=server.serve_forever, daemon=True).start()
                self.ask("http://127.0.0.1:%d/nothing" % port)
                server.shutdown()
                server.server_close()

    def test_it_starts_once_opens_the_home_and_stops(self):
        env = dict(os.environ, FDIP_NO_BROWSER="1")
        script = os.path.join(fdip_launcher.BASE_DIR, "fdip_launcher.py")
        first = subprocess.Popen([sys.executable, "-u", script], env=env, stdout=subprocess.PIPE, text=True)
        try:
            control = first.stdout.readline().split()[-1]
            opens = first.stdout.readline().split()[-1]
            self.assertTrue(opens.endswith("/home"), opens)
            house = fdip_launcher.ask_local(opens[:-5] + "/api/house")
            self.assertEqual((house["app"], house["version"], house["control"]), ("PlayCED", fdip_launcher.VERSION, control))
            self.assertEqual(fdip_launcher.running_control(opens[:-5]), (control, fdip_launcher.VERSION))
            if opens.startswith("http://127.0.0.1:8765/"):                     # the usual address was free
                again = subprocess.run([sys.executable, "-u", script], env=env, capture_output=True, text=True, timeout=30)
                self.assertIn("is running already at " + control, again.stdout)
            self.assertEqual(fdip_launcher.ask_local(control + "/api/quit", {}), {"ok": True})
            self.assertEqual(first.wait(timeout=20), 0)
            self.assertIsNone(fdip_launcher.ask_local(opens[:-5] + "/api/house"), "what it had started has stopped too")
        finally:
            if first.poll() is None:
                first.kill()
            first.stdout.close()
