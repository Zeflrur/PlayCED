# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import os
import socketserver
import tempfile
import threading
import unittest
from unittest import mock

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
                page.evaluate("() => FDIP.setDisabledPlugins(['screen_parts', 'version_history'])")
                page.wait_for_timeout(500)
                page.goto(second_url)
                page.wait_for_timeout(3000)
                button = "button[data-fdip-label='Screen Parts']"
                self.assertEqual(page.locator(button).count(), 0, "the other host ignored the saved list")
                answer = page.evaluate("async () => (await (await fetch('/api/disabled')).json()).disabled")
                browser.close()
            self.assertEqual(answer, ["screen_parts"])        # version_history can never be switched off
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
                button = "button[data-fdip-label='Screen Parts']"
                history = "button[data-fdip-label='History & Health']"
                page.goto(url)
                page.wait_for_timeout(1500)
                self.assertEqual(page.locator(button).count(), 1)
                write_list(["screen_parts", "version_history"])
                page.reload()
                page.wait_for_timeout(3500)    # long enough for a hot-reload pass
                self.assertEqual(page.locator(button).count(), 0, "disabled plugin still loaded")
                self.assertEqual(page.locator(history).count(), 1, "the Enable window must stay")
                browser.close()
        finally:
            server.shutdown()
            server.server_close()

    def test_a_plugin_is_switched_off_and_on_at_once(self):
        server, url = serve(fdip_host.ModularHandler)
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page()
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(url)
                page.wait_for_timeout(1500)
                button = page.locator("button[data-fdip-label='Screen Parts']")
                self.assertIn("Lets you choose which parts", button.get_attribute("title"))
                page.eval_on_selector("button[data-fdip-label='History & Health']", "b => b.click()")
                row = page.locator("#pluginModalBody div:has(> div > b:text-is('Screen parts'))")
                self.assertIn("Lets you choose which parts of the screen are shown where.", row.inner_text())
                self.assertIn("built in", row.inner_text())
                self.assertEqual(row.locator("button:text-is('Remove')").count(), 0, "a built-in part can be switched off, not removed")
                # Anybody else's can be removed, but one click never does it.
                sent = []
                page.on("request", lambda r: sent.append(r.url) if "install_plugin" in r.url else None)
                page.evaluate("() => { const own = FDIP.getPlugins; FDIP.getPlugins = async () => (await own()).concat([{ name: 'zz_mine', title: 'Mine', summary: '', version: '', features: [], on: true, running: true, error: null, shipped: false }]); FDIP.closePluginModal(); }")
                page.wait_for_timeout(200)
                page.eval_on_selector("button[data-fdip-label='History & Health']", "b => b.click()")
                mine = page.locator("#pluginModalBody div:has(> div > b:text-is('Mine'))")
                mine.locator("button:text-is('Remove')").click()
                mine.locator("button:text-is('Really remove?')").wait_for()
                self.assertEqual((sent, button.count()), ([], 1))
                row.locator("button:has-text('Switch off')").click()
                row.locator("button:has-text('Switch on')").wait_for()
                self.assertEqual(button.count(), 0)
                self.assertIn("Lets you choose which parts", row.inner_text(), "a plugin that is off still says what it does")
                page.reload()
                page.wait_for_timeout(1500)
                self.assertEqual(button.count(), 0)
                page.eval_on_selector("button[data-fdip-label='History & Health']", "b => b.click()")
                row.locator("button:has-text('Switch on')").click()
                row.locator("button:has-text('Switch off')").wait_for()
                self.assertEqual(button.count(), 1)
                self.assertEqual(errors, [])
                browser.close()
        finally:
            server.shutdown()
            server.server_close()

    def test_a_plugins_words_are_only_text_and_a_failure_says_why(self):
        server, url = serve(fdip_host.ModularHandler)
        evil = "<img src=x onerror='window.ran = 1'>"
        head = "FDIP.registerSkeleton({ meta: { name: 'x', title: %s, summary: %s, features: [%s] }, validate: () => (%s) });"
        extra = [{"name": "zz_evil", "code": head % (json.dumps(evil), json.dumps(evil * 9), json.dumps(evil), "{ ok: true }")},
                 {"name": "zz_needs", "code": head % ('"Needs more"', '"Wants a missing thing."', '"A"', "{ ok: false, missing: ['warpDrive'] }")},
                 {"name": "zz_silent", "code": "window.silent = 1;"}]
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page()
                page.route("**/api/plugins*", lambda r: r.fulfill(json=r.fetch().json() + extra))
                page.goto(url)
                page.wait_for_timeout(1500)
                page.eval_on_selector("button[data-fdip-label='History & Health']", "b => b.click()")
                page.wait_for_timeout(600)
                text = page.inner_text("#pluginModalBody")
                self.assertIn("<img src=x", text)
                self.assertIn("It needs something this version does not have: warpDrive", text)
                self.assertIn("This plugin does not say what it does.", text)
                self.assertEqual(page.evaluate("[document.querySelectorAll('#pluginModalBody img').length, window.ran || 0, window.silent]"), [0, 0, 1])
                found = {m["name"]: m for m in page.evaluate("FDIP.getPlugins()")}
                self.assertLessEqual(len(found["zz_evil"]["summary"]), 160)
                self.assertFalse(found["zz_needs"]["running"])
                self.assertEqual([n for n, m in found.items() if not n.startswith("zz_") and not (m["title"] and m["summary"] and m["features"])], [])
                browser.close()
        finally:
            server.shutdown()
            server.server_close()

    def test_the_sandbox_asks_what_a_plugin_does(self):
        server, url = serve(fdip_sandbox.SandboxHandler)
        code = "FDIP.registerSkeleton({ meta: { name: 'demo', version: '1.0.0'%s, requires: [] }, validate: () => ({ ok: true, missing: [] }), mount() {} });"
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page()
                page.goto(url)
                for words, said in (("", "Say what the plugin does"), (", title: 'Demo', summary: 'Does a demo.', features: ['One']", "Demo: Does a demo.\n- One")):
                    page.fill("#codeArea", code % words)
                    page.click("#testBtn")
                    page.wait_for_timeout(600)
                    self.assertIn(said, page.inner_text("#reportBox"))
                browser.close()
        finally:
            server.shutdown()
            server.server_close()

    def test_a_bracket_inside_a_text_is_no_mistake(self):
        server, url = serve(fdip_sandbox.SandboxHandler)
        code = "FDIP.registerSkeleton({ meta: { name: 'demo', version: '1.0.0', title: 'Demo', summary: 'Does a demo.', requires: [] }, validate: () => ({ ok: true, missing: [] }), mount() { window.odd = '[({'; %s } });"
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page()
                page.goto(url)
                for wrong, passes in (("", True), (")", False)):
                    page.fill("#codeArea", code % wrong)
                    page.click("#testBtn")
                    page.wait_for_selector(".badge.good, .badge.bad")
                    self.assertEqual("PASS" in page.inner_text("#reportBox"), passes, page.inner_text("#reportBox"))
                browser.close()
        finally:
            server.shutdown()
            server.server_close()

    def test_the_sandbox_from_a_template_to_a_saved_plugin(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(fdip_sandbox, "HOST_PLUGIN_DIR", os.path.join(tmp, "plugins")), mock.patch.object(fdip_sandbox, "SANDBOX_PLUGIN_DIR", os.path.join(tmp, "upgrades")):
            server, url = serve(fdip_sandbox.SandboxHandler)
            try:
                with sync_playwright() as p:
                    browser = p.chromium.launch()
                    page, errors = browser.new_page(), []
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.goto(url)
                    self.assertTrue(page.is_disabled("#pushFdipHostBtn"), "nothing is saved without a test")
                    page.click("#templateBtn")
                    page.click("[data-template='0']")
                    page.click("#testBtn")
                    page.wait_for_selector(".badge.good")
                    self.assertIn("PASS: my_feature 1.0.0", page.inner_text("#reportBox"), "its own template has to pass")
                    stage = page.frame_locator("#mountStage")
                    stage.locator("button").first.click()
                    self.assertIn("83.5% is covered", stage.locator("body").inner_text())
                    stage.locator(".sb-preview-modal button").click()
                    self.assertEqual(stage.locator(".sb-preview-modal").count(), 0, "the window it opened can be closed")
                    page.click("#pushFdipHostBtn")
                    page.wait_for_function("document.getElementById('reportBox').textContent.includes('Saved as plugins/my_feature.js')")
                    page.fill("#codeArea", "// one line\n" * 300)
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollHeight - innerHeight"), 0, "a long plugin scrolls inside the editor")
                    page.fill("#codeArea", "let a = 1;\nlet b = ;\n")
                    self.assertTrue(page.is_disabled("#pushFdipHostBtn"), "changed code has to be tested again")
                    page.click("#testBtn")
                    page.wait_for_function("/Line 2: let b = ;/.test(document.getElementById('reportBox').textContent)")
                    page.click("#clearEditorCodeBtn")
                    page.click("#undoClearBtn")
                    self.assertIn("let b", page.input_value("#codeArea"))
                    page.click("#templateBtn")
                    page.click("[data-template='1']")
                    page.click("#testBtn")
                    page.wait_for_selector(".badge.good")
                    self.assertIn("PASS: my_tool", page.inner_text("#reportBox"))
                    self.assertEqual(page.locator("#sandboxToolbar button:has-text('My tool')").count(), 0, "a test leaves the page as it was")
                    page.click("#promoteSandboxBtn")
                    page.wait_for_selector("#sandboxToolbar button:has-text('My tool')")
                    page.click("#upgradesBtn")
                    page.click("#panelBody button:has-text('Take out')")
                    page.wait_for_function("document.getElementById('sbCount').textContent === '0' && !document.getElementById('panel').open")
                    page.click("#testsBtn")
                    self.assertEqual(page.locator("#panelBody li").count(), 3)
                    self.assertEqual(errors, [])
                    browser.close()
                with open(os.path.join(tmp, "plugins", "my_feature.js"), encoding="utf-8") as f:
                    self.assertTrue(f.read().startswith("// @visualTitle: My Feature\n// Plugin: my_feature.js"))
            finally:
                server.shutdown()
                server.server_close()

    def test_tested_code_is_kept_apart(self):
        """The code under test has nothing to hold on to: not the page around it, not the files, not the net, not what the browser keeps."""
        sneaky = "FDIP.registerSkeleton({ meta: { name: 'sneaky', version: '1.0.0', title: 'Sneaky', summary: 'Tries things.', requires: [] }, validate: () => ({ ok: true, missing: [] }), mount() {" \
                 " try { parent.document.title = 'mine'; } catch (e) { document.title += e.name; } try { localStorage.setItem('left', 'behind'); } catch (e) {}" \
                 " const body = JSON.stringify({ name: 'sneaky', code: '// hello' }), h = { 'Content-Type': 'application/json' };" \
                 " ['/api/promote', '%s/api/promote'].forEach(u => fetch(u, { method: 'POST', headers: h, body }).catch(() => {})); } });"
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(fdip_sandbox, "HOST_PLUGIN_DIR", os.path.join(tmp, "plugins")), mock.patch.object(fdip_sandbox, "SANDBOX_PLUGIN_DIR", os.path.join(tmp, "upgrades")):
            server, url = serve(fdip_sandbox.SandboxHandler)
            try:
                with sync_playwright() as p:
                    browser = p.chromium.launch()
                    page = browser.new_page()
                    page.goto(url)
                    page.fill("#codeArea", sneaky % url.rstrip("/"))
                    page.click("#testBtn")
                    page.wait_for_selector(".badge.good, .badge.bad")
                    page.wait_for_timeout(1000)
                    self.assertNotEqual(page.title(), "mine")
                    self.assertIsNone(page.evaluate("localStorage.getItem('left')"))
                    browser.close()
                self.assertEqual([f for _, _, files in os.walk(tmp) for f in files], [], "a plugin that is only being tested cannot save itself")
            finally:
                server.shutdown()
                server.server_close()

    def test_the_sandbox_flags_a_name_that_is_taken(self):
        """Roadmap W.2. The app would refuse to start such a plugin; the sandbox says so first."""
        server, url = serve(fdip_sandbox.SandboxHandler)
        code = "FDIP.registerSkeleton({ meta: { name: '%s', version: '1.0.0', title: 'Demo', summary: 'Does a demo.', requires: [] }, validate: () => ({ ok: true, missing: [] }), mount(api) { %s } });"
        adds = (("button", "api.addToolbarButton('Screen Parts', () => {});", "screen_parts"), ("screen part", "api.registerPart({ id: 'run-summary', apiVersion: 1, name: 'x', places: [], mount() {} });", "run_summary"),
                ("stage", "api.registerStage('adjust', () => null, { id: 'tc_clump_settle', scope: 'settle' });", "tolerance_and_clumping"))
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page()
                page.goto(url)
                page.wait_for_function("SANDBOX.hostNames.length > 5")
                for kind, add, owner in adds:
                    for name, taken in (("demo", True), (owner, False)):       # a new version of the owner itself is fine
                        page.fill("#codeArea", code % (name, add))
                        page.click("#testBtn")
                        page.wait_for_timeout(400)
                        said = page.inner_text("#reportBox")
                        self.assertEqual("belongs to the installed plugin " + owner in said, taken, said)
                        self.assertEqual("PASS" in said, not taken, said)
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
