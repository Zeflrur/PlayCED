# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""What the screen says is so, and nothing a person made is lost: gap and overlap, Stop, Back, reload, drawings, and who may change the app."""
import hashlib
import json
import os
import re
import threading
import unittest
import urllib.error
import urllib.request

import fdip_host
import fdip_sandbox
from tests import test_run_history
from tests._kernel_test_util import ROOT, has_node, run_node_script
from tests.test_shapes import KIT, module


@unittest.skipUnless(has_node(), "Node.js not installed")
class ReadBackTest(unittest.TestCase):
    def test_every_gap_that_is_asked_for_is_there(self):
        """In every way of placing, for every shape, with and without small fillers and clumping: measured on the layout, not taken from the settings."""
        run_node_script(module("fdip_shapes.js", "SHAPES") + KIT + r'''(async () => {
          for (const mode of ["tangent", "raw", "rows"]) for (const unit of ["circle", "square", "pentagon", "capsule"]) for (const [m, v] of [["ratio", -0.05], ["ratio", -0.3], ["ratio", -0.5], ["units", -4]]) for (const solveMode of ["manual", "fill"]) {
            const s = { mode, unit, r0: 12, unitWidth: 30, unitHeight: 14, R: 100, targetN: 12, solveMode, attempts: 1, maxSteps: 150, stepDown: m === "units", overlap: { mode: m, value: v } }, bp = await run(s), sum = K.summarizeRun(bp), near = K.closestPair(bp), want = -K.overlapLength(K.cleanSettings(s));
            const why = JSON.stringify([mode, unit, m, v, solveMode]); assert(Math.abs(sum.asked.gap - want) < 1e-9, why); assert(sum.units.placed > 1, why); assert(near.gap >= want - 1e-4, why + ": " + near.gap); assert.strictEqual(sum.asked.overlap, 0);
            const role = new Map(bp.unitMeta.map(x => [x.id, x.role])), u = bp.finalUnits.filter(x => role.get(x.id) !== "filler"), G = K.getGeometry(bp.geometry.id); let slow = Infinity; u.forEach((a, i) => u.slice(i + 1).forEach(b => { slow = Math.min(slow, G.clearance(a, b)); })); assert.strictEqual(near.gap, slow, "the quick search finds the closest pair");
          }
          const over = await run({ overlap: { mode: "units", value: 5 }, solveMode: "fill", attempts: 1 }); assert.strictEqual(K.summarizeRun(over).asked.overlap, 5); assert(K.closestPair(over).gap < -4.9); assert.strictEqual(K.closestPair(await run({ targetN: 1 })), null);
        })().catch(e => { console.error(e); process.exit(1); });''')


class ServerTest(unittest.TestCase):
    def ask(self, handler, path, body=None):
        module_ = fdip_host if handler is fdip_host.ModularHandler else fdip_sandbox
        with module_.LocalServer(("127.0.0.1", 0), handler) as httpd:
            threading.Thread(target=httpd.serve_forever, daemon=True).start()
            url = "http://127.0.0.1:%d%s" % (httpd.server_address[1], path)
            try:
                with urllib.request.urlopen(urllib.request.Request(url, None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=10) as r:
                    return r.status, r.read().decode(), r.headers
            except urllib.error.HTTPError as e:
                return e.code, e.read().decode(), e.headers
            finally:
                httpd.shutdown()

    def test_a_page_cannot_replace_a_built_in_part(self):
        with open(os.path.join(ROOT, "data", "shipped_plugins.json"), encoding="utf-8") as f:
            shipped = json.load(f)
        names = [n[:-3] for n in os.listdir(os.path.join(ROOT, "plugins")) if n.endswith(".js")]
        self.assertEqual(sorted(shipped), sorted(names))
        path = os.path.join(ROOT, "plugins", "step2a_results.js")
        with open(path, encoding="utf-8") as f:
            before = f.read()
        self.assertEqual(shipped["step2a_results"], hashlib.sha256(before.encode()).hexdigest())
        for handler, where in ((fdip_host.ModularHandler, "/api/install_plugin"), (fdip_sandbox.SandboxHandler, "/api/promote")):
            for name in ("step2a_results", "Step2a_Results", "../plugins/step2a_results"):
                status, text, _ = self.ask(handler, where, {"name": name, "code": "// changed"})
                if status == 200:                          # "../plugins/..." becomes a name of its own
                    os.remove(os.path.join(ROOT, json.loads(text)["saved"] if "/" in json.loads(text)["saved"] else "plugins/" + json.loads(text)["saved"]))
                    self.assertTrue(name.startswith(".."), name)
                else:
                    self.assertEqual(status, 403)
                    self.assertIn("built-in part", text)
            self.assertEqual(self.ask(handler, where, {"name": "step2a_results", "code": before})[0], 200, "as it was shipped, it may be written")
        with open(path, encoding="utf-8") as f:
            self.assertEqual(f.read(), before)
        listed = json.loads(self.ask(fdip_host.ModularHandler, "/api/plugins")[1])
        self.assertEqual({p["name"] for p in listed if p["shipped"]}, set(shipped))
        self.assertEqual([p["name"] for p in listed if p["changed"]], [])

    def test_the_browser_is_told_whom_a_page_may_talk_to(self):
        for handler in (fdip_host.ModularHandler, fdip_sandbox.SandboxHandler):
            rules = self.ask(handler, "/")[2]["Content-Security-Policy"]
            self.assertIn("connect-src 'self' data: blob:;", rules)
            self.assertNotRegex(rules.replace("http://stage.localhost:*", ""), r"https?:|\*")      # that name always means this computer: the sandbox tests code there


class NothingLostTest(test_run_history.HistoryPageTest):
    def summary(self):
        return self.page.inner_text('[data-place="main.summary"]')

    def test_one_gap_and_it_is_read_back(self):
        page = self.page
        page.click("#sidebarPluginCards button")
        page.wait_for_selector("#tcTolRange")
        page.wait_for_timeout(80)
        page.evaluate("() => { const e = document.getElementById('tcTolRange'); e.value = -0.3; e.dispatchEvent(new Event('input', { bubbles: true })); }")
        page.keyboard.press("Escape")
        self.assertEqual(page.input_value("#overlapNum"), "-0.3")
        self.sweep(targetNNum="12", maxAttemptsNum="1")
        self.assertFalse(page.is_visible("#askBar"))
        page.evaluate("() => FDIP.openResults()")
        self.assertIn("Closest units: 4.8 apart, as you asked", page.inner_text('[data-place="results.summary"]'))
        page.keyboard.press("Escape")
        page.evaluate("() => FDIP.setSettings({ 'overlap.mode': 'ratio', 'overlap.value': 0.5 })")
        self.sweep()
        text = self.summary()
        self.assertIn("Units overlap by up to 8, as you allowed", text)
        self.assertNotIn("No overlaps", text)
        self.assertNotIn("covered", text)
        page.evaluate("() => { const c = forceControls.get('tc_clump_settle'); c.setParams(Object.assign(c.params(), { tolerance: -0.4 })); FDIP.setSettings({ 'overlap.mode': 'none', 'overlap.value': 0 }); }")
        self.assertIn("extra gap 0.40 of the unit radius after placing", page.evaluate("() => { arrangeToolbar(); return document.getElementById('sidebarPluginCards').innerText; }"))
        page.click("#sidebarPluginCards button")
        page.click("#tcOldOff")
        self.assertEqual(page.evaluate("() => forceControls.get('tc_clump_settle').params().tolerance"), 0)
        self.assertEqual(self.errors, [])

    def test_stop_keeps_what_is_done(self):
        page = self.page
        page.evaluate("() => FDIP.setSettings({ attempts: 80, targetN: 60 })")
        page.click("#toggleRunBtn")
        page.wait_for_function("() => sessions.filter(s => s.done).length >= 3", timeout=60000)
        page.click("#toggleRunBtn")
        page.wait_for_function("() => history_[0] && history_[0].packed", timeout=30000)
        bp = page.evaluate("() => { const K = FDIP.kernel, b = K.getLastBlueprint(); return [b.attempts.length, b.config.totalAttempts, K.verifyBlueprint(b, { mode: 'recompute' }).ok, history_[0].end, running]; }")
        self.assertTrue(3 <= bp[0] < 80, bp)
        self.assertEqual(bp[1:], [80, True, "stopped", False])
        self.assertIn("Stopped after %d of 80 attempts" % bp[0], page.inner_text("#statusBanner"))
        page.evaluate("() => FDIP.openResults()")
        self.assertIn("stopped before the other %d" % (80 - bp[0]), page.inner_text('[data-place="results.summary"]'))
        self.assertEqual(page.evaluate("() => FDIP.getAttempts().length"), bp[0], "no point for one that was half built")
        self.assertTrue(page.is_visible("#openCutFile"))
        page.keyboard.press("Escape")
        text = page.evaluate("() => FDIP.kernel.exportBlueprint(FDIP.kernel.getLastBlueprint())")
        page.set_input_files("#openRunFile", {"name": "part.json", "mimeType": "application/json", "buffer": text.encode()})
        page.wait_for_function("() => /Opened part/.test(document.getElementById('statusBanner').textContent)", timeout=60000)
        self.assertEqual(page.evaluate("() => runRecord.usable.attempts"), 80, "its settings are what was asked for")
        # Run to the end, it may find something better. That is no fault of the engine or of a plugin, and nobody may be told so.
        page.evaluate("() => { const e = history_[0]; e.settings.attempts = 80; runAgain(e); }")
        page.wait_for_function("() => history_.length === 2 && !running && history_[0].packed", timeout=120000)
        self.assertEqual(page.evaluate("() => history_[0].end"), "done")
        self.assertNotIn("gave other positions", page.inner_text("#statusBanner"))
        said = page.evaluate("() => { showComparison(seenRuns[1], seenRuns[0]); return document.getElementById('compareBody').innerText; }")
        self.assertIn("was stopped after %d of 80 attempts" % bp[0], said)
        self.assertNotIn("random numbers", said)
        page.keyboard.press("Escape")
        self.assertEqual(self.errors, [])

    def test_settings_are_there_again(self):
        page = self.page
        page.evaluate("() => { FDIP.setSettings({ r0: 13, shape: 'custom', polygon: [[-90, -80], [100, -70], [0, 100]], solveMode: 'fill', rowsToo: false }); const c = forceControls.get('tc_clump_settle'); c.setParams(Object.assign(c.params(), { clumpStrength: 0.2 })); }")
        want = page.evaluate("() => FDIP.kernel.canonicalJson([FDIP.getSettings(), forceParams()])")
        self.again()
        page.wait_for_function("() => /from last time/.test(document.getElementById('statusBanner').textContent)")
        self.assertEqual(page.evaluate("() => FDIP.kernel.canonicalJson([FDIP.getSettings(), forceParams()])"), want)
        page.click("#usualBtn")
        self.assertEqual(page.evaluate("() => { const s = FDIP.getSettings(); return [s.r0, s.shape, s.solveMode, s.rowsToo, forceParams().tc_clump_settle.clumpStrength]; }"), [16, "circle", "manual", True, 0.65])
        page.click("#tookUndo")
        self.assertEqual(page.evaluate("() => FDIP.kernel.canonicalJson([FDIP.getSettings(), forceParams()])"), want)
        self.assertEqual(self.errors, [])

    def test_every_window_has_the_same_manners(self):
        page = self.page
        self.sweep(targetNNum="5", maxAttemptsNum="1")
        ways = {"run history": "() => byId('openLogBtn').click()", "sweep set": "() => byId('sweepSetBtn').click()", "updater": "() => byId('openUpdaterBtn').click()", "save": "() => byId('saveRunBtn').click()",
                "compare": "() => byId('compareRunBtn').click()", "clumping": "() => document.querySelector('#sidebarPluginCards button').click()", "results": "() => FDIP.openResults()", "examples": "() => byId('examplesBtn').click()", "drawing": "() => document.querySelector('.border-maker').click()"}
        page.evaluate("() => { window.here = 1; }")
        for name, how in ways.items():
            for leave in ("Escape", "Back"):
                with self.subTest(name, leave=leave):
                    page.focus("#targetNNum")
                    page.evaluate(how)
                    page.wait_for_timeout(120)
                    self.assertEqual(page.evaluate("() => { const m = topWindow().box.querySelector('.modal'); return [openWindows.length, m.getAttribute('role'), m.getAttribute('aria-modal'), m.getAttribute('aria-label').length > 3, m.contains(document.activeElement)]; }"), [1, "dialog", "true", True, True])
                    for _ in range(3):
                        page.keyboard.press("Shift+Tab")
                        self.assertTrue(page.evaluate("() => topWindow().box.contains(document.activeElement)"), "the keyboard stays inside")
                    page.keyboard.press("Escape") if leave == "Escape" else page.go_back()
                    page.wait_for_timeout(150)
                    self.assertEqual(page.evaluate("() => [window.here, openWindows.length, document.querySelectorAll('.modal-backdrop.open').length, document.activeElement.id]"), [1, 0, 0, "targetNNum"])
        page.evaluate("() => { FDIP.openResults(); FDIP.closePluginModal(); FDIP.openResults(); }")      # closed and opened in one go: it stays open
        page.wait_for_timeout(250)
        self.assertEqual(page.evaluate("() => openWindows.length"), 1)
        page.go_back()
        page.wait_for_timeout(150)
        self.assertEqual(page.evaluate("() => [window.here, openWindows.length]"), [1, 0])
        self.assertEqual(self.errors, [])

    def test_a_drawing_that_was_closed_is_not_gone(self):
        page = self.page
        page.evaluate("() => document.querySelector('.border-maker').click()")
        box = page.locator("#boardCanvas").bounding_box()
        for dx, dy in ((0.3, 0.3), (0.6, 0.3), (0.6, 0.6)):
            page.mouse.click(box["x"] + box["width"] * dx, box["y"] + box["height"] * dy)
        before = page.evaluate("() => JSON.parse(localStorage.getItem('playced_drawing_v1_draft')).now")
        self.assertEqual([len(before["points"]), before["closed"]], [3, False], "not even finished")
        page.keyboard.press("Escape")
        page.wait_for_timeout(150)
        self.again()
        page.evaluate("() => document.querySelector('.border-maker').click()")
        page.click("#boardGoOn")
        self.assertEqual(page.evaluate("() => JSON.parse(localStorage.getItem('playced_drawing_v1_draft')).now"), before)
        page.click("#boardTool-shapes")
        page.click("#boardStart-l")
        page.click("#boardUse")
        page.wait_for_timeout(150)
        page.evaluate("() => document.querySelector('.border-maker').click()")
        self.assertEqual(page.locator("#boardWaits").count(), 0, "it was used")
        self.assertEqual(self.errors, [])

    def test_nothing_leaves_this_computer_quietly(self):
        page = self.page
        page.evaluate("async () => { try { await fetch('https://example.com/a'); } catch (e) {} new Image().src = 'https://example.com/b'; try { navigator.sendBeacon('https://example.com/c', 'x'); } catch (e) {} await new Promise(r => setTimeout(r, 200)); }")
        self.assertEqual(sorted(re.sub(r".*/", "", u) for u in page.evaluate("() => fdipBlocked")), ["a", "b", "c"])
        self.assertIn("The browser stopped it", page.evaluate("() => JSON.stringify(techNotes)"))
        page.evaluate("() => fdipShowAbout()")
        self.assertIn("The browser stopped 3 tries to reach somewhere else", page.inner_text("body"))


for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in NothingLostTest.__dict__]:
    setattr(NothingLostTest, _name, None)


if __name__ == "__main__":
    unittest.main()
