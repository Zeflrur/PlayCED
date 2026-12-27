# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The home screen, and the things that are carried from one screen to another."""
import importlib.util
import json
import os
import shutil
import tempfile
import threading
import unittest

import bundle_fdip
from tests import test_run_history
from tests._kernel_test_util import ROOT, has_node, run_node_script
from tests.test_shapes import KIT, module


@unittest.skipUnless(has_node(), "Node.js not installed")
class ThingsTest(unittest.TestCase):
    def test_only_checked_things_get_through(self):
        with open(os.path.join(ROOT, "faces", "home.json"), encoding="utf-8") as f:
            home = json.load(f)
        self.assertEqual([r["id"] for r in home["rooms"] if r.get("takes")], ["placer"])
        run_node_script(module("fdip_shapes.js", "SHAPES") + KIT + module("fdip_things.js", "THINGS") + "const HOME = " + json.dumps(home) + ";" + r'''
          const T = PLAYCED_THINGS, all = K.cleanSettings({ unit: "custom", unitCorners: ELL, turn: "same", turnBy: 30, shape: "custom", polygon: [[-90, -80], [100, -70], [0, 100]], zones: [{ at: [0, 0], r: 9 }], margin: 2, length: "mm", solveMode: "fill", rowsToo: true, attempts: 4, params: { x: { a: 1 } }, forces: ["x"] });
          for (const what of ["unit", "container", "question"]) {
            const t = T.pack(K, what, all, "Mine"), back = T.read(K, JSON.stringify(t)); assert.deepStrictEqual(back, t, "there and back"); assert(!("params" in t.settings) && !("forces" in t.settings), "nothing of a plugin");
            const other = K.cleanSettings({ r0: 9, R: 77, solveMode: "fit", targetN: 5 }), now = T.into(K, other, back); assert.strictEqual(now.unit === "custom", what !== "container"); assert.strictEqual(now.shape === "custom", what !== "unit"); assert.strictEqual(now.solveMode, what === "question" ? "fill" : "fit", "a unit leaves the rest alone"); assert.strictEqual(now.length, "mm");
            assert(T.words(K, t, "mm").length > 5); const p = T.picture(K, t); assert.strictEqual(p.units.length, what === "container" ? 0 : 1);
          }
          assert.strictEqual(T.into(K, all, T.pack(K, "unit", {}, "")).length, "mm", "a thing in plain numbers does not take real sizes away");
          const good = { kind: "fdip.thing", schemaVersion: 1, what: "question", name: "x", settings: { r0: 9 } }, but = o => T.read(K, Object.assign({}, good, o)); assert(but({}));
          for (const o of [{ kind: "other" }, { schemaVersion: 2 }, { what: "toString" }, { what: "forces" }, { settings: null }, { settings: {} }, { settings: { r0: -1 } }, { settings: { r0: "9" } }, { settings: { rExpr: "fetch('/x')" } }, { settings: { tExpr: "n; alert(1)" } }, { settings: { polygon: [[1, 2], "x"] } }, { what: "unit", settings: { R: 5 } }]) assert.strictEqual(but(o), null, JSON.stringify(o));
          for (const s of ["", "{", "[]", "null", JSON.stringify(good) + "x", "x".repeat(500000)]) assert.strictEqual(T.read(K, s), null);
          const odd = but({ name: "a\n<b>" + "c".repeat(300), settings: { r0: 9, somethingNew: 1, params: { p: 1 } } }); assert.deepStrictEqual(Object.keys(odd.settings), ["r0"], "what is not known is left out"); assert.strictEqual(odd.name.length, 120);
          HOME.things.forEach(t => { assert.deepStrictEqual(T.read(K, t), t, t.name); }); const hex = HOME.things.find(t => /20 mm wide/.test(t.name)); assert(Math.abs(hex.settings.r0 * Math.sqrt(3) - 20) < 1e-5); assert(Math.abs(279.4 / 25.4 - 11) < 1e-9 && Math.abs(215.9 / 25.4 - 8.5) < 1e-9);
        ''')


@unittest.skipUnless(test_run_history.sync_playwright, "Playwright not installed")
class OneFileTest(unittest.TestCase):
    def test_the_one_file_build_has_it_all(self):
        """The bundler puts the plugins into one file. They must start there without a click, and the home screen must work."""
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("core", "faces", "plugins", "data"):
                shutil.copytree(os.path.join(ROOT, name), os.path.join(tmp, name))
            shutil.copy(os.path.join(ROOT, "fdip_host.py"), tmp)
            bundle_fdip.bundle_target(tmp, "fdip_host.py", "plugins", "fdip_standalone.py", "fetchAndLoadPlugins();", "FDIP", None)
            for name in ("core", "faces", "plugins", "data", "fdip_host.py"):
                path = os.path.join(tmp, name)
                shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
            spec = importlib.util.spec_from_file_location("fdip_standalone_home", os.path.join(tmp, "fdip_standalone.py"))
            alone = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(alone)
            with alone.LocalServer(("127.0.0.1", 0), alone.ModularHandler) as httpd, test_run_history.sync_playwright() as p:
                threading.Thread(target=httpd.serve_forever, daemon=True).start()
                browser, errors = p.chromium.launch(), []
                page = browser.new_page()
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto("http://127.0.0.1:%d/home" % httpd.server_address[1])
                page.click('[data-room="placer"]')
                placer = page.frame_locator('[data-pane="placer"] iframe')
                placer.locator("#fdipSidebarToggleHandle").wait_for(state="attached", timeout=20000)
                page.wait_for_timeout(500)
                inside = "e => { const w = document.querySelector('[data-pane=\"placer\"] iframe').contentWindow; return eval('(' + e + ')')(w); }"
                self.assertEqual(page.evaluate(inside, "w => [...w.eval('loadedPlugins').values()].filter(p => p.builtIn).length"), len([n for n in os.listdir(os.path.join(ROOT, "plugins")) if n.endswith(".js")]))
                page.click("#bag")
                page.locator(".thing", has_text="A4 sheet").locator("button").click()
                placer.locator("#tookBar").wait_for(timeout=10000)
                self.assertEqual(page.evaluate(inside, "w => w.FDIP.getSettings().width"), 297)
                self.assertEqual(errors, [])
                browser.close()
                httpd.shutdown()


class HomeTest(test_run_history.HistoryPageTest):
    def setUp(self):
        super().setUp()
        self.root = self.page.url.rstrip("/")
        self.page.goto(self.root + "/home")
        self.placer = self.page.frame_locator('[data-pane="placer"] iframe')

    def panes(self):
        return self.page.evaluate("() => [...document.querySelectorAll('.pane')].map(p => p.dataset.pane)")

    def placer_has(self, *keys):
        return self.page.evaluate("keys => { const s = document.querySelector('[data-pane=\"placer\"] iframe').contentWindow.FDIP.getSettings(); return keys.map(k => s[k]); }", list(keys))

    def open_placer(self):
        self.page.click('[data-room="placer"]')
        self.placer.locator("#fdipSidebarToggleHandle").wait_for(state="attached", timeout=30000)
        self.page.wait_for_timeout(500)

    def drag(self, a, b):
        (ax, ay), (bx, by) = [(r["x"] + r["width"] / 2, r["y"] + r["height"] / 2) for r in (a.bounding_box(), b.bounding_box())]
        mouse = self.page.mouse
        mouse.move(ax, ay)
        mouse.down()
        mouse.move(ax + 15, ay + 10, steps=4)
        mouse.move(bx, by, steps=10)
        mouse.up()
        self.page.wait_for_timeout(300)

    def test_the_doors_are_open(self):
        page = self.page
        page.wait_for_timeout(600)
        self.assertTrue(page.is_visible('[data-room="placer"]'), "nothing has to be pressed first")
        self.assertTrue(page.is_disabled("#seed"), "there is nothing to close yet")
        self.assertIn("start PlayCED with fdip_launcher.py", page.inner_text("#workshop"), "this server was started alone")
        self.assertEqual(page.evaluate("() => [...document.querySelectorAll('.petal:not(#newsGo)')].map(e => e.firstChild.textContent)"), ["PlayCED", "Placer", "Calculator", "Playground", "Space", "Packing box", "Block coder", "Studio and classroom"])
        self.assertEqual(page.locator("button.planned").count(), 0, "what is only planned cannot be pressed")
        circles = page.evaluate("() => [...document.querySelectorAll('.petal:not(#newsGo)')].map(e => { const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2, r.width]; })")
        for i, a in enumerate(circles):
            for b in circles[:i]:
                self.assertGreater(((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5, a[2] * 0.99, "the doors do not overlap")
        page.click('[data-room="calculator"]')
        self.assertEqual(self.panes(), ["calculator"])
        self.assertTrue(page.is_hidden("#flower"))
        page.click("#dock")
        page.keyboard.press("Escape")
        self.assertTrue(page.is_hidden("#flower"))
        page.click("#dock")
        page.click("#seed")
        self.assertTrue(page.is_hidden("#flower"))
        self.assertEqual(self.errors, [])

    def test_the_links_of_a_tool_and_the_screen_it_opens_with(self):
        page = self.page
        page.goto(self.root + "/")                                        # the main screen on its own
        page.click("#wayHome")                                            # standing alone it has one way: into the house
        self.placer.locator("#toggleRunBtn").wait_for()
        self.assertEqual((self.panes(), len(page.context.pages), page.evaluate("location.hash"), page.inner_text("#dock")), (["placer"], 1, "", "Home"))
        page.click("#dock")
        self.assertEqual((page.inner_text("#flower h1"), page.inner_text("#seed").split()), ("PlayCED Home", ["Back", "to", "Placer"]), "the home screen cannot be taken for a tool that closes")
        page.click('[data-room="calculator"]')
        page.click("#dock")
        self.assertEqual(page.inner_text("#seed").split(), ["Back", "to", "Placer", "and", "Calculator"])
        page.evaluate("() => { document.querySelector('[data-pane=\"placer\"] iframe').contentWindow.same = true; }")
        page.click('[data-room="playground"]')
        page.frame_locator('[data-pane="playground"] iframe').locator("h1").wait_for()
        for name in self.panes():
            inside = page.frame_locator('[data-pane="%s"] iframe' % name).locator("a:visible")
            self.assertEqual([t for t in inside.all_inner_texts() if t in ("Home", "Calculator", "Playground", "Main screen", "Sandbox")], [], name + ": the ways to other tools are at the side, not in the tool")
        page.click("#dock")
        self.assertEqual(self.panes(), ["placer", "playground"])
        self.assertTrue(page.evaluate("() => document.querySelector('[data-pane=\"placer\"] iframe').contentWindow.same"), "the main screen went on all the while")
        page.click('[data-room="playground"]', button="right")
        page.click("#playcedMenu button[aria-label='Open PlayCED with this']")
        self.assertEqual(page.input_value("#startWith"), "playground")
        page.goto(self.root + "/home")
        page.wait_for_selector('[data-pane="playground"]')
        self.assertEqual(self.panes(), ["playground"])
        page.click("#dock")
        page.select_option("#startWith", "tools")
        page.goto(self.root + "/home")
        page.wait_for_selector("#flower.open")
        self.assertEqual(self.panes(), [])
        page.goto(self.root + "/home#open=nonsense,calculator")
        page.wait_for_selector('[data-pane="calculator"]')
        self.assertEqual(self.panes(), ["calculator"])
        self.assertEqual(self.errors, [])

    def test_leaving_while_a_sweep_runs_asks_first(self):
        page = self.page
        page.goto(self.root + "/")
        page.wait_for_selector(".border-maker")
        asked = []
        page.on("dialog", lambda d: (asked.append(d.type), d.accept()))
        page.evaluate(test_run_history.SET, ["targetNNum", 300])
        page.click("#toggleRunBtn")
        page.wait_for_function("running")
        page.goto(self.root + "/home")
        page.goto(self.root + "/")
        page.goto(self.root + "/home")
        self.assertEqual(asked, ["beforeunload"], "only while something runs")

    def test_drag_a_unit_and_a_container_into_the_placer(self):
        page = self.page
        self.open_placer()
        page.click("#bag")
        main = self.placer.locator("#main")
        self.drag(page.locator(".thing", has_text="A4 sheet").locator("small"), main)
        self.assertEqual(self.placer_has("shape", "width", "height", "length", "unit"), ["rectangle", 297, 210, "mm", "circle"])
        self.drag(page.locator(".thing", has_text="Label").locator("small"), main)
        self.assertEqual(self.placer_has("width", "unit", "unitWidth", "unitRound"), [297, "rectangle", 60, 3])
        self.assertIn("Label, 60 by 30 mm: rectangles of 60 mm by 30 mm", self.placer.locator("#tookBar").inner_text())
        self.drag(self.placer.locator("#askedFor"), page.locator("#bag"))
        self.assertIn("Whole question", page.inner_text("#basket"))
        self.placer.locator("#tookUndo").click()
        self.assertEqual(self.placer_has("width", "unit"), [297, "circle"], "one step back")
        page.locator(".thing", has_text="Whole question").locator("button").first.click()
        page.wait_for_function("() => /In the placer/.test(document.getElementById('say').textContent)")
        self.assertEqual(self.placer_has("width", "unit"), [297, "rectangle"])
        self.placer.locator("#toggleRunBtn").click()
        page.wait_for_function("() => { const w = document.querySelector('[data-pane=\"placer\"] iframe').contentWindow; return w.FDIP.kernel.getLastBlueprint(); }", timeout=60000)
        self.assertTrue(self.placer.locator("#tookBar").is_hidden())
        self.assertEqual(self.errors, [])

    def test_two_tools_and_back_where_you_were(self):
        page = self.page
        self.open_placer()
        for room in ("calculator", "playground"):
            page.click("#dock")
            page.click('[data-room="%s"]' % room)
            page.wait_for_timeout(300)
        self.assertEqual(self.panes(), ["placer", "playground"], "the third took the place of the second, not of the placer")
        width = lambda: page.evaluate("() => document.querySelector('.pane').getBoundingClientRect().width")
        before = width()
        page.focus("#split")
        for _ in range(3):
            page.keyboard.press("ArrowRight")
        self.assertGreater(width(), before + 50)
        after = width()
        page.reload()
        page.wait_for_selector('[data-pane="playground"]')
        self.assertEqual(self.panes(), ["placer", "playground"])
        self.assertAlmostEqual(width(), after, delta=2)
        self.assertTrue(page.is_hidden("#flower"))
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(200)
        self.assertEqual(page.evaluate("() => [[...document.querySelectorAll('.pane')].filter(p => p.offsetWidth).map(p => p.offsetWidth), document.documentElement.scrollWidth]"), [[390], 390], "a phone shows one at a time")
        for x in page.locator(".pane:not(.behind) header button:not(.away)").all():
            x.click()
        page.click(".pane header button:not(.away)", timeout=5000)
        page.wait_for_selector('#flower.open')
        self.assertEqual(self.panes(), [])
        self.assertEqual(self.errors, [])

    def test_from_the_calculator_to_a_placer_wherever_it_is(self):
        page, context = self.page, self.page.context
        page.goto(self.root + "/calculator")
        page.fill("#s-r0", "20")
        page.click("#go")
        page.wait_for_selector("#carried button", timeout=60000)
        with context.expect_page() as got:                        # no placer is open, so one opens
            page.click('[data-thing="unit"]')
        placer = got.value
        placer.on("pageerror", lambda e: self.errors.append(str(e)))
        placer.wait_for_selector("#tookBar:not([hidden])", timeout=30000)
        self.assertEqual(placer.evaluate("() => [FDIP.getSettings().r0, location.hash, history_.length, running]"), [20, "", 0, False], "in place, and nothing has started")
        page.fill("#s-r0", "11")
        page.click("#go")
        page.wait_for_function("() => /radius 11/.test(document.getElementById('asked').textContent)", timeout=60000)
        page.click('[data-thing="question"]')                      # now it goes to the open one
        placer.wait_for_function("() => FDIP.getSettings().r0 === 11 && FDIP.getSettings().mode === 'rows'", timeout=10000)
        self.assertEqual(len([p for p in context.pages if "/home" not in p.url]), 2)
        bad = json.dumps({"kind": "fdip.thing", "schemaVersion": 1, "what": "question", "settings": {"rExpr": "alert(1)"}})
        self.assertFalse(placer.evaluate("t => FDIP.takeThing(t)", bad))
        self.assertIn("its formula is code", placer.inner_text("#askText"))
        self.assertEqual(placer.evaluate("() => FDIP.getSettings().r0"), 11)
        placer.close()
        self.assertEqual(self.errors, [])

    def test_a_placer_in_its_own_window(self):
        page, context = self.page, self.page.context
        self.open_placer()
        page.evaluate("() => document.querySelector('[data-pane=\"placer\"] iframe').contentWindow.FDIP.setSettings({ R: 123 })")
        with context.expect_page() as got:
            page.click('[data-pane="placer"] .away')
        away = got.value
        away.wait_for_function("() => window.FDIP && FDIP.getSettings && FDIP.getSettings().R === 123", timeout=30000)
        self.assertEqual(self.panes(), [])
        page.click('[data-room="calculator"]')
        page.click("#bag")
        page.locator(".thing", has_text="Round tray").locator("button").click()
        away.wait_for_function("() => FDIP.getSettings().R === 100", timeout=10000)
        self.assertEqual(self.panes(), ["calculator"], "it went to the other window")
        away.close()
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in HomeTest.__dict__]:
    setattr(HomeTest, _name, None)


if __name__ == "__main__":
    unittest.main()
