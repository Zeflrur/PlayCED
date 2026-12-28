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
from tests._kernel_test_util import enter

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
                browser = p.chromium.launch(args=["--site-per-process"])       # as Chrome does on a computer: each address in a process of its own
                page, errors = browser.new_page(), []
                page.on("pageerror", lambda e: errors.append(str(e)))
                control = "http://127.0.0.1:%d/" % server.server_address[1]
                panes = lambda: page.eval_on_selector_all(".pane", "all => all.map(p => p.dataset.pane)")
                page.goto(control)
                for _ in range(2):                                             # the second time the host is running already
                    page.click("#launchCalcBtn")
                    page.frame_locator('[data-pane="calculator"] iframe').locator("#line").wait_for(timeout=30000)
                    page.click('[aria-label="Close Calculator"]')
                    page.goto(control)
                page.click("#launchHostBtn")
                page.locator('[data-room="placer"]').wait_for(timeout=30000)
                enter(page, "placer")
                page.frame_locator('[data-pane="placer"] iframe').locator("#toggleRunBtn").wait_for(timeout=30000)
                page.click("#dock")
                enter(page, "sandbox")             # it closes and opens like every other tool
                sandbox = page.frame_locator('[data-pane="sandbox"] iframe')
                sandbox.locator("#riskSeen").click(timeout=30000)              # it says what it is, once
                self.assertTrue(sandbox.locator("#wayBack").is_hidden(), "the way back is Close, as everywhere")
                self.assertEqual(panes(), ["placer", "sandbox"])
                frame = next(f for f in page.frames if f.url.startswith("http://localhost:") and f.parent_frame == page.main_frame)
                self.assertTrue(frame.evaluate("() => { try { return !parent.document; } catch (e) { return e.name === 'SecurityError'; } }"), "the sandbox cannot look into the house")
                page.evaluate("PLAYCED_LOOK.set({ look: 'light' })")
                page.wait_for_function("f => document.documentElement.dataset.look === 'light'")
                page.wait_for_timeout(300)
                self.assertEqual(frame.evaluate("document.documentElement.dataset.look"), "light", "it has another address, so it is told")
                sandbox.locator("#codeArea").fill("while (true) {}")
                sandbox.locator("#testBtn").click()
                sandbox.locator("#reportBox:has-text('did not come to an end')").wait_for(timeout=30000)
                page.wait_for_timeout(2500)
                self.assertEqual(page.locator(".stuck").count(), 0, "a plugin that never ends stops alone; the sandbox goes on")
                frame.evaluate("() => { setTimeout(() => { const end = Date.now() + 14000; while (Date.now() < end); }, 0); }")
                page.wait_for_selector(".stuck", timeout=30000)
                self.assertTrue(page.evaluate("() => document.querySelector('[data-pane=\"placer\"] iframe').contentWindow.FDIP.getSettings() !== null"), "the work beside it goes on")
                page.click(".stuckgo")
                sandbox.locator("#templateBtn").wait_for(timeout=30000)
                self.assertTrue(sandbox.locator("#risk").is_hidden(), "said once is enough")
                self.assertEqual(page.locator(".stuck").count(), 0)
                page.click('[aria-label="Close Sandbox"]')
                self.assertEqual(panes(), ["placer"])
                page.click("#dock")
                enter(page, "control")
                center = page.frame_locator('[data-pane="control"] iframe')
                center.locator("#launchSafeBtn").click(timeout=30000)          # a new start, because plugins were on
                page.wait_for_function("() => { const f = document.querySelector('[data-pane=\"placer\"] iframe'); return f && f.contentWindow.FDIP_SAFE_MODE === true; }", timeout=30000)
                page.click("#dock")
                enter(page, "control")
                center.locator("button:has-text('Leave Safe Mode')").click(timeout=30000)
                page.wait_for_function("() => { const f = document.querySelector('[data-pane=\"placer\"] iframe'); return f && f.contentWindow.FDIP && f.contentWindow.FDIP_SAFE_MODE !== true; }", timeout=30000)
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
            for headers in ({"Sec-Fetch-Site": "cross-site"}, {}, {"Referer": "https://example.com/"}):
                status, where = self.ask(go, **headers)
                self.assertEqual((status, where.split("=")[0]), (302, "/?problem"), headers)
            self.assertEqual(self.ask(go, **{"Host": "example.com", "Sec-Fetch-Site": "none"})[0], 403)
            self.assertIsNone(fdip_launcher.MANAGED_PROCS["sandbox"]["proc"])
            self.assertEqual(self.ask(go.replace("sandbox", "etc"), **{"Sec-Fetch-Site": "none"})[0], 404)
            status, where = self.ask(go, **{"Sec-Fetch-Site": "same-site"})
            self.assertEqual(status, 302)
            self.assertRegex(where, r"^http://localhost:\d+/$", "under another name than the app, so the browser keeps the two apart")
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
