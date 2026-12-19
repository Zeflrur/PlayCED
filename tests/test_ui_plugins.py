# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import os
import socketserver
import threading
import unittest

import fdip_host
import fdip_sandbox

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None


def write_list(names):
    with open(os.environ["FDIP_DISABLED_FILE"], "w", encoding="utf-8") as f:
        json.dump({"disabled": names}, f)


def serve(handler):
    server = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, "http://127.0.0.1:%d/" % server.server_address[1]


@unittest.skipIf(sync_playwright is None, "playwright not installed")
class PluginControlsTest(unittest.TestCase):
    def setUp(self):
        write_list([])

    def test_off_list_is_shared_by_a_host_on_another_port(self):
        # KI-12: the list used to live in the browser, per address.
        first, first_url = serve(fdip_host.ModularHandler)
        second, second_url = serve(fdip_host.ModularHandler)
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page()
                page.goto(first_url)
                page.wait_for_timeout(1000)
                page.evaluate("() => FDIP.setDisabledPlugins(['step3_series', 'version_history'])")
                page.wait_for_timeout(500)
                page.goto(second_url)
                page.wait_for_timeout(3000)
                button = "button[data-fdip-label='Series & Blueprints']"
                self.assertEqual(page.locator(button).count(), 0, "the other host ignored the saved list")
                answer = page.evaluate("async () => (await (await fetch('/api/disabled')).json()).disabled")
                browser.close()
            self.assertEqual(answer, ["step3_series"])        # version_history can never be switched off
        finally:
            for server in (first, second):
                server.shutdown()
                server.server_close()

    def test_bad_names_are_ignored(self):
        self.assertEqual(fdip_host.clean_disabled(["ok_name", "../evil", "a b", 5, "version_history"]), ["ok_name"])
        self.assertEqual(fdip_host.clean_disabled("nope"), [])
    def test_disabled_plugin_does_not_load(self):
        server, url = serve(fdip_host.ModularHandler)
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page()
                button = "button[data-fdip-label='Series & Blueprints']"
                history = "button[data-fdip-label='History & Health']"
                page.goto(url)
                page.wait_for_timeout(1500)
                self.assertEqual(page.locator(button).count(), 1)
                write_list(["step3_series", "version_history"])
                page.reload()
                page.wait_for_timeout(3500)    # long enough for a hot-reload pass
                self.assertEqual(page.locator(button).count(), 0, "disabled plugin still loaded")
                self.assertEqual(page.locator(history).count(), 1, "the Enable window must stay")
                browser.close()
        finally:
            server.shutdown()
            server.server_close()

    def test_reload_notice_and_button(self):
        server, url = serve(fdip_host.ModularHandler)
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page()
                page.goto(url)
                page.wait_for_timeout(1500)
                page.eval_on_selector("button[data-fdip-label='History & Health']", "b => b.click()")
                page.wait_for_timeout(800)
                self.assertEqual(page.locator("#fdipReloadNow").count(), 0)
                page.evaluate("() => window._fdipToggleMod('step3_series')")
                with page.expect_navigation():
                    page.click("#fdipReloadNow")
                page.wait_for_timeout(1500)
                self.assertEqual(page.locator("button[data-fdip-label='Series & Blueprints']").count(), 0)
                browser.close()
        finally:
            server.shutdown()
            server.server_close()

    def test_plugin_energy_term_is_not_a_default(self):
        server, url = serve(fdip_host.ModularHandler)
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page()
                page.goto(url)
                page.wait_for_timeout(1500)
                by_default, by_name = page.evaluate("""() => {
                  const u = [{ id: 0, coords: [10, 0], params: { r: 1 } }], K = FDIP.kernel;
                  return [Object.keys(K.evaluateEnergy(u, null).byTerm),
                          K.evaluateEnergy(u, null, ["tc_inward_gravity"]).byTerm.tc_inward_gravity || 0];
                }""")
                browser.close()
            self.assertNotIn("tc_inward_gravity", by_default)
            self.assertGreater(by_name, 0)
        finally:
            server.shutdown()
            server.server_close()

    def test_sandbox_mock_never_reports_a_pass(self):
        server, url = serve(fdip_sandbox.SandboxHandler)
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page()
                said = []
                page.on("console", lambda m: said.append(m.text) if m.text.startswith("VERIFY") else None)
                page.goto(url)
                page.fill("#codeArea", "console.log('VERIFY', FDIP.kernel.verifyBlueprint({}).ok,"
                                       " FDIP.blueprint.verify({}).ok, FDIP.kernel.verifyAttemptResult({}, {}).ok);")
                page.click("#testBtn")
                page.wait_for_timeout(1500)
                self.assertEqual(said[:1], ["VERIFY false false false"])
                browser.close()
        finally:
            server.shutdown()
            server.server_close()
