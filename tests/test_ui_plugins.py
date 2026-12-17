# SPDX-License-Identifier: AGPL-3.0-or-later
import socketserver
import threading
import unittest

import fdip_host
import fdip_sandbox

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None


def serve(handler):
    server = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, "http://127.0.0.1:%d/" % server.server_address[1]


@unittest.skipIf(sync_playwright is None, "playwright not installed")
class PluginControlsTest(unittest.TestCase):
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
                page.evaluate("() => localStorage.setItem('fdip_disabled_modules_v1',"
                              " JSON.stringify(['step3_series', 'version_history']))")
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
