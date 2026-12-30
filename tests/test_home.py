# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The home screen, and the things that are carried from one screen to another."""
import calendar
import importlib.util
import json
import os
import shutil
import tempfile
import threading
import unittest

import bundle_fdip
import fdip_host
from tests import test_run_history
from tests._kernel_test_util import ROOT, enter, has_node, raise_bar, run_node_script, side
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
            for f in ("fdip_host.py",) + tuple(m + ".py" for m in bundle_fdip.SUPPORT_MODULES):
                shutil.copy(os.path.join(ROOT, f), tmp)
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
                enter(page, "placer")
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
        enter(self.page, "placer")
        self.placer.locator("#fdipSidebarToggleHandle").wait_for(state="attached", timeout=30000)
        self.page.wait_for_timeout(500)

    def drag(self, a, b):
        a.scroll_into_view_if_needed()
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
        names = lambda: page.evaluate("() => [...document.querySelectorAll('.petal:not(.small)')].map(e => e.firstChild.textContent)")
        self.assertEqual(names(), ["PlayCED", "Playcer", "Calculator", "Studio", "Report", "Playground", "Textbook", "Classroom"])
        self.assertEqual(page.locator(".petal.planned").evaluate_all("all => all.map(e => [e.tagName, e.dataset.room])"), [["DIV", "classroom"]], "what is only planned cannot be pressed")
        page.click("#moreGo")
        self.assertIn("start PlayCED with fdip_launcher.py", page.inner_text("#workshop"), "this server was started alone")
        self.assertEqual([page.is_disabled("[data-tool=%s] .go" % w) for w in ("sandbox", "control")], [True, True])
        for tool in ("classroom", "studio", "reports", "textbook", "plugins"):
            page.click("[data-tool=%s] .put" % tool)
        page.click("#toolsShut")
        self.assertEqual(names(), ["PlayCED", "Playcer", "Calculator", "Playground", "Add a plugin"])
        page.click('.petal[data-room="plugins"]', button="right")
        page.click("#playcedMenu button[aria-label^='Take its circle away']")
        self.assertEqual(names(), ["PlayCED", "Playcer", "Calculator", "Playground"])
        page.reload()
        page.wait_for_selector("#flower.open")
        self.assertEqual(names(), ["PlayCED", "Playcer", "Calculator", "Playground"], "they stay")
        enter(page, "calculator")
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
        self.assertEqual((self.panes(), len(page.context.pages), page.evaluate("location.hash"), page.inner_text("#dock"), page.inner_text("#homeMin")), (["placer"], 1, "", "Programs", "Home"))
        page.click("#dock")
        self.assertEqual((page.inner_text("#flower h1"), page.inner_text("#seed").split()), ("PlayCED Home", ["Back", "to", "Playcer"]), "the home screen cannot be taken for a tool that closes")
        enter(page, "calculator")
        page.click("#dock")
        self.assertEqual(page.inner_text("#seed").split(), ["Back", "to", "Playcer", "and", "Calculator"])
        page.evaluate("() => { document.querySelector('[data-pane=\"placer\"] iframe').contentWindow.same = true; }")
        enter(page, "playground")
        page.frame_locator('[data-pane="playground"] iframe').locator("h1").wait_for()
        for name in self.panes():
            inside = page.frame_locator('[data-pane="%s"] iframe' % name).locator("a:visible")
            self.assertEqual([t for t in inside.all_inner_texts() if t in ("Home", "Calculator", "Playground", "Main screen", "Sandbox")], [], name + ": the ways to other tools are at the side, not in the tool")
        page.click("#dock")
        self.assertEqual(self.panes(), ["placer", "playground"])
        self.assertTrue(page.evaluate("() => document.querySelector('[data-pane=\"placer\"] iframe').contentWindow.same"), "the main screen went on all the while")
        page.click('.petal[data-room="playground"]', button="right")
        page.click("#playcedMenu button[aria-label='Open PlayCED with this']")
        self.assertEqual(page.locator("#startWith").input_value(), "playground")
        page.goto(self.root + "/home")
        page.wait_for_selector('[data-pane="playground"]')
        self.assertEqual(self.panes(), ["playground"])
        page.click("#dock")
        raise_bar(page)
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
        page.wait_for_function("() => /In Playcer/.test(document.getElementById('say').textContent)")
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
            enter(page, room)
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
        for x in page.locator(".pane:not(.behind) header button:text-is('Close')").all():
            x.click()
        page.click(".pane header button:text-is('Close')", timeout=5000)
        page.wait_for_selector('#flower.open')
        self.assertEqual(self.panes(), [])
        self.assertEqual(self.errors, [])

    def test_one_room_with_three_sides(self):
        """Flat, packing box and space are one tool: each side keeps its work, and a unit and a container can come along."""
        page = self.page
        self.open_placer()
        self.assertEqual((page.locator(".modes button").all_inner_texts(), page.inner_text(".project")), (["Projects"], "Flat"))
        page.evaluate("() => { const w = document.querySelector('[data-pane=\"placer\"] iframe').contentWindow; w.same = true; w.FDIP.setSettings({ length: 'mm', shape: 'rectangle', width: 250, height: 180, r0: 15 }); }")
        page.evaluate("PLAYCED_HOME.open('box')")                     # as from the menu of a right-click
        awake = page.frame_locator("[data-pane=placer] iframe:not(.asleep)")
        awake.locator("#ask #go").wait_for(timeout=30000)
        page.click(".along")
        page.wait_for_function("() => /In Packing box: circle of radius 15 mm; .*250 mm/.test(document.getElementById('say').textContent)")
        self.assertEqual((awake.locator("#s-width").input_value(), awake.locator(".thing").count(), awake.locator("#s-3-w").input_value()), ("250", 4, "30"))
        self.assertEqual(page.locator(".along").count(), 0)
        awake.locator("#say button").click()
        self.assertEqual((awake.locator("#s-width").input_value(), awake.locator(".thing").count()), ("400", 3), "one step back for both")
        side(page, "space")
        awake.locator("#picture").wait_for(timeout=30000)
        page.locator(".along").wait_for()                                  # the first thing there is a rectangle, which is no ball; the box is of use
        self.assertEqual(page.inner_text(".along"), "Bring along the container")
        page.click(".along")
        self.assertEqual((awake.locator("#s-width").input_value(), awake.locator("#s-depth").input_value()), ("400", "300"))
        side(page, "flat")
        self.assertTrue(page.evaluate("() => document.querySelector('[data-pane=\"placer\"] iframe:not(.asleep)').contentWindow.same"), "the flat side went on all the while")
        self.assertEqual(self.panes(), ["placer"])
        page.locator(".along").wait_for()
        page.click(".along")
        page.wait_for_function("() => document.querySelector('[data-pane=\"placer\"] iframe:not(.asleep)').contentWindow.FDIP.getSettings().width === 400")
        # The basket gives to the side you see. What that side cannot use goes to the flat one.
        side(page, "space")
        page.click("#bag")
        page.locator(".thing", has_text="US quarter").locator("button").click()
        page.wait_for_function("() => /In Playcer: US quarter/.test(document.getElementById('say').textContent)")
        self.assertAlmostEqual(float(awake.locator("#s-r0").input_value()), 12.13, 6)
        page.locator(".thing", has_text="Hexagon").locator("button").click()
        page.wait_for_function("() => document.querySelector('[data-pane]').dataset.mode === 'flat'")
        page.wait_for_function("() => document.querySelector('[data-pane] iframe:not(.asleep)').contentWindow.FDIP.getSettings().unit === 'hexagon'")
        # Where you were is where you are again, and an address can ask for one side. Before 0.8.3.0 each was a room of its own.
        side(page, "box")
        page.reload()
        awake.locator("#ask #go").wait_for(timeout=30000)
        self.assertEqual(page.evaluate("() => document.querySelector('[data-pane]').dataset.mode"), "box")
        page.evaluate("() => localStorage.setItem('playced_home_v1', JSON.stringify({ open: ['space', 'calculator', 'placer'], start: 'last' }))")
        page.goto(self.root + "/citations")
        page.goto(self.root + "/home")
        page.wait_for_selector('[data-pane="calculator"]')
        self.assertEqual((self.panes(), page.evaluate("() => document.querySelector('[data-pane]').dataset.mode")), (["placer", "calculator"], "space"))
        self.assertEqual(self.errors, [])

    def test_one_side_goes_to_its_own_window_and_the_others_stay(self):
        page, context = self.page, self.page.context
        self.open_placer()
        page.evaluate("() => { document.querySelector('[data-pane] iframe').contentWindow.same = true; }")
        side(page, "box")
        page.frame_locator("[data-pane=placer] iframe:not(.asleep)").locator("#ask #go").wait_for(timeout=30000)
        with context.expect_page() as got:
            page.click('[data-pane="placer"] .away')
        got.value.wait_for_url("**/box")
        self.assertEqual(page.evaluate("() => [document.querySelector('[data-pane]').dataset.mode, document.querySelectorAll('[data-pane] iframe').length, document.querySelector('[data-pane] iframe').contentWindow.same]"), ["flat", 1, True])
        got.value.close()
        self.assertEqual(self.errors, [])

    def test_the_bar_at_the_bottom(self):
        """A thin line that rises when the pointer comes near. Its parts are parts: off, on, one of your own, and all of them known to the report."""
        page = self.page
        is_open = lambda: page.get_attribute("#barGrip", "aria-expanded") == "true"
        page.wait_for_selector("#flower.open")
        self.assertTrue(is_open(), "the first time it shows itself")
        page.mouse.move(600, page.viewport_size["height"] - 5)
        page.mouse.move(600, 300, steps=3)
        page.wait_for_function("() => document.getElementById('barGrip').getAttribute('aria-expanded') === 'false'")
        page.wait_for_timeout(300)
        self.assertFalse(page.is_visible("#lookGo"))
        page.mouse.move(640, page.viewport_size["height"] - 25, steps=3)
        page.wait_for_function("() => document.getElementById('barGrip').getAttribute('aria-expanded') === 'true'")
        page.wait_for_timeout(300)
        self.assertLess(page.locator("#barRow").bounding_box()["height"], 52, "one line at the width of a Steam Deck")
        page.click("#barLook-light")
        self.assertEqual(page.evaluate("document.documentElement.dataset.look"), "light")
        page.click("#barMore")
        self.assertEqual(page.evaluate("PLAYCED_LOOK.choice.text"), 1.15)
        page.click("#barLess")
        self.assertTrue(page.is_disabled("#barLess"))
        page.click("#barClock")
        today = page.evaluate("[new Date().getFullYear(), new Date().getMonth() + 1, new Date().getDate()]")
        self.assertEqual(page.inner_text("#barMonth .today"), str(today[2]))
        page.click("#barMonthBack")
        self.assertEqual(page.locator("#barMonth .today").count(), 0)
        before = calendar.monthrange(today[0] - (today[1] == 1), (today[1] - 2) % 12 + 1)[1]
        self.assertEqual(max(int(t) for t in page.locator("#barMonth .month span").all_inner_texts() if t), before)
        for first in (0, 1, 6):
            for year, month in ((2024, 2), (2026, 12), (2027, 2), (2000, 1)):
                want = [[d or None for d in w] for w in calendar.Calendar((first - 1) % 7).monthdayscalendar(year, month)]
                self.assertEqual(page.evaluate("([y, m, f]) => PLAYCED_BAR.weeks(y, m, f)", [year, month - 1, first]), want)
        page.keyboard.press("Escape")
        self.assertEqual((page.locator("#barMonth").count(), is_open()), (0, True), "one step at a time")
        page.click("#barWhat")
        page.uncheck("#bar-on-clock")
        self.assertEqual(page.locator("#barClock").count(), 0)
        page.click("#barKeep")
        page.mouse.move(600, 200, steps=3)
        page.wait_for_timeout(700)
        self.assertTrue(is_open(), "it stays when you say so")
        room = page.evaluate("() => [document.getElementById('flower').getBoundingClientRect().bottom, document.getElementById('barRow').getBoundingClientRect().top]")
        self.assertLessEqual(room[0], room[1] + 1, "then it covers nothing")
        page.reload()
        page.wait_for_selector("#flower.open")
        self.assertEqual((is_open(), page.locator("#barClock").count()), (True, 0), "and it is remembered")
        page.click("#barRow", button="right", position={"x": 3, "y": 3})
        page.click("#playcedMenu button[aria-label^='Clock and month']")
        self.assertEqual(page.locator("#barClock").count(), 1)
        for button, name in (("barClock", "clockPart"), ("startWith", "")):
            found = page.evaluate("id => PLAYCED_REPORT.paths(id)", button)
            self.assertTrue(any(f["name"] == name or not name for f in found["used"]), (button, found["used"]))
        self.assertIn({"name": "clockPart", "file": "core/fdip_bar.js"}, page.evaluate("PLAYCED_REPORT.paths('barClock')")["used"])
        page.focus("#barLook-dark")
        page.keyboard.press("Escape")
        self.assertEqual(page.evaluate("document.activeElement.id"), "barGrip")
        self.assertEqual(self.errors, [])

    def test_whatever_you_bring_goes_to_the_tool_that_reads_it(self):
        page = self.page
        bring = lambda name, text: page.set_input_files("#bring", files=[{"name": name, "mimeType": "application/json", "buffer": text.encode()}])
        said = lambda words: page.wait_for_function("w => document.getElementById('say').textContent.includes(w)", arg=words, timeout=30000)
        bring("a.json", "no json")
        said("cannot be read")
        bring("b.json", "{}")
        said("nothing in this file")
        bring("quarter.json", json.dumps({"kind": "fdip.thing", "schemaVersion": 1, "what": "unit", "name": "Coin", "settings": {"r0": 9}}))
        said("Kept in the basket")
        bring("sand.json", json.dumps({"kind": "playced.look", "schemaVersion": 1, "name": "Sand", "from": "light", "colors": {"bg": "#f3ead7"}}))
        said("Wearing")
        self.assertEqual(page.evaluate("PLAYCED_LOOK.color('bg')"), "#f3ead7")
        bring("paint.json", json.dumps({"kind": "playced.sheet", "schemaVersion": 1, "title": "Two walls", "formula": "area = 2 * width", "rule": "", "example": {"width": 4}, "kept": []}))
        sheet = page.frame_locator('[data-pane="calculator"] iframe:not(.asleep)')
        sheet.locator("#say:has-text('Opened paint.json')").wait_for(timeout=30000)
        self.assertEqual(sheet.locator("#title").input_value(), "Two walls")
        bring("mine.js", "FDIP.registerSkeleton({})")
        self.placer.locator("#updaterModal.open").wait_for(timeout=30000)
        self.assertEqual((self.placer.locator("#pluginNameInput").input_value(), self.placer.locator("#pluginCodeInput").input_value()), ("mine", "FDIP.registerSkeleton({})"), "laid out to read, not installed")
        self.placer.locator("#closeUpdaterBtn").click()
        # A run goes to the side that made it.
        for name, wait in (("box", "#result:not([hidden])"), ("space", "#result:not([hidden])")):
            page.evaluate("n => PLAYCED_HOME.open(n)", name)
            awake = page.frame_locator("[data-pane=placer] iframe:not(.asleep)")
            awake.locator(wait).wait_for(timeout=60000)
            page.wait_for_function("() => { const d = document.querySelector('[data-pane=\"placer\"] iframe:not(.asleep)').contentDocument; return !d.getElementById('go').classList.contains('busy'); }", timeout=60000)
            with page.expect_download() as got:
                awake.locator("#saveRun").click()
            text = got.value.path().read_text(encoding="utf-8")
            side(page, "flat")
            bring("run.json", text)
            page.wait_for_function("s => document.querySelector('[data-pane=\"placer\"]').dataset.mode === s", arg=name)
            awake.locator("#say:has-text('Opened')").wait_for(timeout=30000)
        bring("page.html", "<p>")
        page.locator("#ownList p:has-text('/faces/own')").wait_for()
        page.click("#toolsShut")
        page.click("#dock")
        page.click("#moreGo")
        page.click("[data-tool=report] .go")
        page.locator("#fdipReport").wait_for()
        self.assertEqual(self.errors, [])

    def test_a_shortcut_and_a_page_of_your_own(self):
        """The page is the one that faces/own/README.md gives to start from."""
        page = self.page
        with open(os.path.join(ROOT, "faces", "own", "README.md"), encoding="utf-8") as f:
            readme = f.read()
        text, dice = readme.split("```html\n")[1].split("```")[0], readme.split("```js\n")[1].split("```")[0]
        host, tmp = fdip_host, tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        was = host.OWN_DIR
        self.addCleanup(setattr, host, "OWN_DIR", was)
        host.OWN_DIR = tmp.name
        for name, words in (("rows.html", text), ("Bad Name.html", text), ("notes.txt", "x"), ("dice.js", dice), ("beat.js", "PLAYCED_BAR.add({ id: 'beat', name: 'Beat', says: 'My own part', make: box => { const b = PLAYCED_BAR.button(box, 'beatGo', 'Beat', '', beatOnce); } }); function beatOnce() { document.getElementById('beatGo').textContent = 'Beaten'; }"), ("broken.js", "PLAYCED_BAR.add({ id: 'bad', name: 'Bad', make: () => { throw new Error('no'); } });"), ("odd.html", "<title>&lt;b&gt;</script><script>window.bad = 1</script></title>")):
            with open(os.path.join(tmp.name, name), "w", encoding="utf-8") as f:
                f.write(words)
        page.reload()
        page.wait_for_selector("#flower.open")
        page.click("#moreGo")
        self.assertEqual(page.locator("#ownList .tool b").all_inner_texts()[-1], "Rows")
        self.assertEqual(page.locator("#ownList .tool").count(), 2)
        self.assertIsNone(page.evaluate("() => window.bad || null"))
        page.click("#toolsShut")
        raise_bar(page)
        page.click("#diceGo")
        self.assertRegex(page.inner_text("#diceGo"), r"^Dice: [1-6]$")
        page.click("#beatGo")
        self.assertEqual((page.inner_text("#beatGo"), page.inner_text("#bar-bad")), ("Beaten", "Bad did not start"))
        self.assertIn({"name": "beatOnce", "file": "faces/own/beat.js"}, page.evaluate("PLAYCED_REPORT.paths('beatGo')")["used"], "a part of your own cannot hide either")
        page.click("#moreGo")
        page.click("[data-tool=own-rows] .put")
        page.click("#toolsShut")
        enter(page, "own-rows")
        own = page.frame_locator('[data-pane="own-rows"] iframe')
        own.locator("#w").fill("240")
        self.assertEqual(own.locator("#says").inner_text(), "10 in a row")
        page.reload()
        own.locator("#says").wait_for()
        self.assertEqual(self.panes(), ["own-rows"])
        for path in ("/own/Bad%20Name", "/own/..%2fhome", "/own/nothing", "/own/"):
            self.assertEqual(page.request.get(self.root + path).status, 404, path)
        host.SAFE_MODE = True
        self.addCleanup(setattr, host, "SAFE_MODE", False)
        self.assertEqual(page.request.get(self.root + "/own/rows").status, 404)
        self.assertNotIn("beatOnce", page.request.get(self.root + "/home").text())
        host.SAFE_MODE = False
        page.click("#dock")
        enter(page, "plugins")
        self.placer.locator("#updaterModal.open").wait_for(timeout=30000)
        self.assertEqual(self.errors, [])

    def test_from_the_calculator_to_a_placer_wherever_it_is(self):
        page, context = self.page, self.page.context
        page.goto(self.root + "/fits")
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

    def test_a_message_never_catches_a_click_meant_for_what_is_under_it(self):
        under = "() => { const r = document.getElementById('say').getBoundingClientRect(); return document.elementFromPoint(r.x + 5, r.y + r.height / 2).id; }"
        self.assertTrue(self.page.evaluate("PLAYCED_HOME.note({ text: 'Ask for the 3 mm sheet' })"))
        self.assertIn("Noted", self.page.inner_text("#say"))
        self.assertNotEqual(self.page.evaluate(under), "say")
        self.page.click("#sayGo")                                 # its own button still works
        self.assertEqual(self.page.inner_text("#say"), "")

    def test_the_circles_never_lie_on_each_other(self):
        """From no circle to six, on a desk and on a phone: nothing overlaps, and nothing leaves the window."""
        page = self.page
        page.wait_for_timeout(500)
        for size in ({"width": 1280, "height": 800}, {"width": 1000, "height": 560}, {"width": 390, "height": 760}):
            page.set_viewport_size(size)
            for n in range(7):
                page.evaluate("n => { const k = JSON.parse(localStorage.getItem('playced_home_v1')) || {}; k.doors = ['placer', 'calculator', 'playground', 'plugins', 'sandbox', 'control'].slice(0, n); k.bar = { met: true }; localStorage.setItem('playced_home_v1', JSON.stringify(k)); }", n)
                page.reload()
                page.wait_for_selector("#flower.open")
                page.add_style_tag(content=".petal { transition: none !important; }")
                at = page.evaluate("() => [...document.querySelectorAll('.petal:not([hidden])')].map(e => { const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2, r.width / 2]; })")
                self.assertEqual(len(at), n + 4)      # the middle, the news, the "+" and Saved
                for i, a in enumerate(at):
                    self.assertTrue(a[0] - a[2] > -1 and a[0] + a[2] < size["width"] + 1 and a[1] - a[2] > -1, (size, n, a))
                    for b in at[:i]:
                        self.assertGreater(((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5, a[2] + b[2] - 0.5, (size, n))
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
        enter(page, "calculator")
        page.click("#bag")
        page.locator(".thing", has_text="Round tray").locator("button").click()
        away.wait_for_function("() => FDIP.getSettings().R === 100", timeout=10000)
        self.assertEqual(self.panes(), ["calculator"], "it went to the other window")
        away.close()
        self.assertEqual(self.errors, [])

    def test_ui_layers_help_pin_and_mobile_bar(self):
        page = self.page
        page.wait_for_selector("#flower.open")
        layer_ids = page.evaluate("() => PLAYCED_BAR.LAYERS.map(l => l.id)")
        self.assertEqual(layer_ids, ["identity", "help", "nav", "tool", "adjust", "system"])
        # Top corner Help link opens #homeHelpSheet, and point() supports layer:<id>.
        page.click("#topHelpGo")
        page.wait_for_selector("#homeHelpSheet[open]")
        page.click("#homeHelpSheet button:text-is('Close')")
        self.assertEqual(page.evaluate("() => PLAYCED_HOME.point({ side: 'home', at: 'layer:identity' })"), "")
        # Open Playground via optional Radial context menu and via Picker & recent.
        page.click('.petal[data-room="playground"]', button="right")
        page.click("#playcedMenu button[aria-label^='Open radial view']")
        page.wait_for_selector("#branchMeta:not([hidden])")
        self.assertEqual(page.inner_text("#flower h1"), "PlayCED Playground")
        page.click("#branchToPicker")
        page.wait_for_selector("#roomPick:not([hidden])")
        self.assertTrue(page.is_visible("#roomRecent"))
        page.click("#roomPickBack")
        # Open Card Inspector and verify Lineage, Adjusted, and Audit status fields.
        page.keyboard.press("Control+k")
        page.wait_for_selector("#tools[open]")
        page.fill("#cardFind", "playcer")
        page.wait_for_selector(".cardHit")
        page.locator(".cardHit button:text-is('Inspect')").first.click()
        page.wait_for_selector("#cardInspect[open]")
        insp = page.inner_text("#cardInspect")
        self.assertIn("Audit: ok", insp)
        self.assertIn("Lineage", insp)
        self.assertIn("Adjusted", insp)
        page.click("#cardInspect button:text-is('Close')")
        page.click("#toolsShut")
        # #helpPin defaults top-left of #edge; click -> inspect, 2nd click -> sheet; drag doesn't move it.
        enter(page, "calculator")
        page.wait_for_selector("#edge:not([hidden])")
        self.assertTrue(page.evaluate("() => document.getElementById('helpPin').classList.contains('edge-top')"))
        page.click("#helpPin")
        self.assertTrue(page.evaluate("() => document.body.classList.contains('inspecting')"))
        page.click("#helpPin")
        page.wait_for_selector("#homeHelpSheet[open]")
        page.click("#homeHelpSheet button:text-is('Close')")
        hb = page.locator("#helpPin").bounding_box()
        page.mouse.move(hb["x"] + hb["width"] / 2, hb["y"] + hb["height"] / 2)
        page.mouse.down()
        page.mouse.move(320, 220, steps=6)
        page.mouse.up()
        page.wait_for_selector("#homeHelpSheet[open], #playcedHelp[open]")
        self.assertTrue(page.evaluate("() => (JSON.parse(localStorage.getItem('playced_home_v1'))?.house?.helpAt || 'edge-top') === 'edge-top'"))
        for sel in ("#homeHelpSheet button:text-is('Close')", "#playcedHelp button:text-is('Close')"):
            if page.locator(sel).count():
                page.click(sel)
        # Reposition ? via Edit mode.
        page.click("#dock")
        page.click("#houseGo")
        page.select_option("#houseHelpAt", "corner")
        self.assertTrue(page.evaluate("() => document.getElementById('helpPin').classList.contains('corner')"))
        page.select_option("#houseHelpAt", "bar")
        self.assertTrue(page.is_hidden("#helpPin"))
        page.select_option("#houseHelpAt", "edge-top")
        page.click("#houseShut")
        # Mobile 390x844: #barCue and #bar-quick visible with >= 44px touch targets and no horizontal overflow.
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(150)
        self.assertTrue(page.is_visible("#barCue"))
        raise_bar(page)
        page.wait_for_selector("#bar-quick")
        self.assertTrue(page.is_visible("#bar-quick"))
        heights = page.evaluate("() => [...document.querySelectorAll('#bar-quick button')].map(b => b.getBoundingClientRect().height)")
        self.assertEqual(len(heights), 5)
        self.assertTrue(all(h >= 44 for h in heights), heights)
        self.assertLessEqual(page.evaluate("() => document.documentElement.scrollWidth"), 390)
        self.assertEqual(self.errors, [])

    def test_audit_hardening_home_regressions(self):
        page = self.page
        page.set_viewport_size({"width": 1280, "height": 800})
        page.goto(self.root + "/home")
        page.wait_for_selector("#flower.open")
        # point() rejects invalid layer ids without throwing
        bad_point = page.evaluate("""() => PLAYCED_HOME.point({ side: 'home', at: 'layer:bad"sel' })""")
        self.assertEqual(bad_point, "Unknown layer.")
        # Ctrl+K finds Art / atmosphere (builtin/tool.art)
        page.keyboard.press("Control+k")
        page.wait_for_selector("#tools[open]")
        page.fill("#cardFind", "atmosphere")
        page.wait_for_selector("#cardFindResults:not([hidden])")
        self.assertIn("Art", page.inner_text("#cardFindResults"))
        page.click("#toolsShut")
        # Open calculator pane, enter inspect mode, Escape exits inspect mode
        enter(page, "calculator")
        page.wait_for_selector("#edge:not([hidden])")
        page.click("#helpPin")
        self.assertTrue(page.evaluate("() => document.body.classList.contains('inspecting')"))
        page.keyboard.press("Escape")
        self.assertFalse(page.evaluate("() => document.body.classList.contains('inspecting')"))
        # Drag ? onto active pane iframe drills into iframe help
        pane_box = page.locator('[data-pane="calculator"] .glass iframe:not(.asleep)').bounding_box()
        hb = page.locator("#helpPin").bounding_box()
        page.mouse.move(hb["x"] + hb["width"] / 2, hb["y"] + hb["height"] / 2)
        page.mouse.down()
        page.mouse.move(pane_box["x"] + pane_box["width"] * 0.5, pane_box["y"] + pane_box["height"] * 0.3, steps=6)
        page.mouse.up()
        page.wait_for_function("() => !!document.querySelector('#homeHelpSheet[open], #playcedHelp[open]') || !!document.querySelector('[data-pane=\"calculator\"] iframe:not(.asleep)').contentDocument.querySelector('#playcedHelp[open]')")
        # Close any open help dialog inside home or iframe
        for sel in ("#homeHelpSheet button:text-is('Close')", "#playcedHelp button:text-is('Close')"):
            if page.locator(sel).count():
                page.click(sel)
        page.evaluate("""() => {
            const f = document.querySelector('[data-pane="calculator"] iframe:not(.asleep)');
            const d = f && f.contentDocument && f.contentDocument.querySelector('#playcedHelp[open]');
            if (d) d.close();
        }""")
        # helpAt='bar' on desktop hides #helpPin, shows #barHelpPin inside #barRow (< 52px), click enters inspect mode
        page.click("#dock")
        page.click("#houseGo")
        page.select_option("#houseHelpAt", "bar")
        page.click("#houseShut")
        self.assertTrue(page.is_hidden("#helpPin"))
        raise_bar(page)
        page.wait_for_selector("#barHelpPin:not([hidden])")
        self.assertTrue(page.is_visible("#barHelpPin"))
        self.assertLess(page.locator("#barRow").bounding_box()["height"], 52)
        page.click("#barHelpPin")
        self.assertTrue(page.evaluate("() => document.body.classList.contains('inspecting')"))
        self.assertTrue(page.evaluate("() => document.getElementById('barHelpPin').classList.contains('inspecting')"))
        page.keyboard.press("Escape")
        self.assertFalse(page.evaluate("() => document.body.classList.contains('inspecting')"))
        self.assertEqual(self.errors, [])

    def test_home_minimize_programs_and_module_circles(self):
        page = self.page
        page.set_viewport_size({"width": 1280, "height": 800})
        page.goto(self.root + "/home")
        page.wait_for_selector("#flower.open")
        # Module circles are NOT present at startup.
        self.assertEqual(page.evaluate("() => [...document.querySelectorAll('.petal[data-room]')].filter(e => e.dataset.room.startsWith('mod-')).length"), 0)
        # Open Calculator, check #homeMin (Home) above #dock (Programs).
        enter(page, "calculator")
        page.wait_for_selector("#edge:not([hidden])")
        self.assertEqual(page.inner_text("#homeMin"), "Home")
        self.assertEqual(page.inner_text("#dock"), "Programs")
        hb, db = page.locator("#homeMin").bounding_box(), page.locator("#dock").bounding_box()
        self.assertLess(hb["y"], db["y"], "Home sits above Programs")
        # Set state inside Calculator iframe and click Home -> minimizes cleanly without destroying pane.
        page.evaluate("() => { document.querySelector('[data-pane=\"calculator\"] iframe:not(.asleep)').contentWindow.keptAlive = true; }")
        page.click("#homeMin")
        page.wait_for_selector("#flower.open:not(.over)")
        self.assertTrue(page.is_hidden("#stage"))
        self.assertTrue(page.is_hidden("#edge"))
        self.assertTrue(page.is_visible("#minBar"))
        self.assertIn("Minimized: Calculator", page.inner_text("#minBarText"))
        self.assertEqual(page.inner_text("#seed").split()[0], "Resume")
        # Resume restores exact live iframe.
        page.click("#seed")
        page.wait_for_selector("#stage:not([hidden])")
        self.assertTrue(page.is_hidden("#flower"))
        self.assertTrue(page.evaluate("() => document.querySelector('[data-pane=\"calculator\"] iframe:not(.asleep)').contentWindow.keptAlive"))
        # Clicking Programs opens #flower.over while keeping #stage visible.
        page.click("#dock")
        page.wait_for_selector("#flower.open.over")
        self.assertTrue(page.is_visible("#stage"))
        page.click("#seed")
        # Create a Module Circle from + -> #newModuleBtn with Studio, Art, and Look adjuster.
        page.click("#dock")
        page.click("#moreGo")
        page.click("#newModuleBtn")
        page.wait_for_selector("#moduleEditSheet[open]")
        page.fill("#modNameInput", "My Studio Kit")
        page.fill("#modSaysInput", "Custom kit")
        for kind, val in (("tool", "studio"), ("tool", "art"), ("adjuster", "builtin/bar.look")):
            page.select_option("#modAddKind", kind)
            page.wait_for_function("v => [...document.querySelectorAll('#modAddTarget option')].some(o => o.value === v)", arg=val)
            page.select_option("#modAddTarget", val)
            page.click("#modAddBtn")
        self.assertEqual(page.locator("#modItemsList li").count(), 3)
        page.click("#modSaveHomeBtn")
        page.wait_for_selector("#flower.open")
        mod_btn = page.locator('.petal[data-room^="mod-"]').first
        mod_btn.wait_for()
        # Branching the Module Circle displays 3 non-overlapping satellite circles.
        mod_btn.click()
        page.wait_for_selector("#branchMeta:not([hidden])")
        page.wait_for_timeout(450)
        sats = page.evaluate("() => [...document.querySelectorAll('.petal[data-room^=\"mi-\"]')].filter(e => e.offsetParent).map(e => { const r = e.getBoundingClientRect(); return { name: e.firstChild.textContent, x: r.x + r.width / 2, y: r.y + r.height / 2, rad: r.width / 2 }; })")
        self.assertEqual([s["name"] for s in sats], ["Studio", "Art", "Look"])
        for i, a in enumerate(sats):
            for b in sats[:i]:
                self.assertGreater(((a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2) ** 0.5, a["rad"] + b["rad"] - 0.5)
        # Clicking the Art satellite opens Art Studio.
        page.locator('.petal[data-room="mi-1"]').click()
        page.wait_for_selector('[data-pane="studio"][data-mode="art"]')
        # Ctrl+K finds the Module Circle card.
        page.click("#dock")
        page.keyboard.press("Control+k")
        page.wait_for_selector("#tools[open]")
        page.fill("#cardFind", "My Studio Kit")
        page.wait_for_selector("#cardFindResults:not([hidden])")
        self.assertIn("My Studio Kit", page.inner_text("#cardFindResults"))
        page.click("#toolsShut")
        # Importing valid & invalid playced.module JSON files.
        bring = lambda name, text: page.set_input_files("#bring", files=[{"name": name, "mimeType": "application/json", "buffer": text.encode()}])
        bring("bad_mod.json", json.dumps({"kind": "playced.module", "schemaVersion": 1, "name": "   "}))
        page.wait_for_function("() => document.getElementById('say').textContent.includes('not a valid module')")
        bring("good_mod.json", json.dumps({"kind": "playced.module", "schemaVersion": 1, "id": "mod-imported", "name": "Imported Pack", "says": "From JSON", "items": [{"kind": "room", "target": "reports", "label": "Report"}]}))
        page.wait_for_selector('.petal[data-room="mod-imported"]')
        self.assertEqual(self.errors, [])

    def test_edge_docking_and_balanced_window_tabs(self):
        page = self.page
        page.goto(self.root + "/home#open=placer")
        page.wait_for_selector("#edge:not([hidden])")
        self.assertEqual(page.locator("#edgeTabsTop .edgeTab").count(), 1)
        self.assertEqual(page.locator("#edgeTabsBottom .edgeTab").count(), 0)
        # Second open window balances 1 top / 1 bottom around #edgeCore
        page.click("#dock")
        page.locator('.petal[data-room="calculator"]').click()
        page.wait_for_timeout(150)
        self.assertEqual(page.locator("#edgeTabsTop .edgeTab").count(), 1)
        self.assertEqual(page.locator("#edgeTabsBottom .edgeTab").count(), 1)
        # Third window keeps max 2 live .pane elements in #stage, while 3 tab tags balance 2 top / 1 bottom
        page.click("#dock")
        page.locator('.petal[data-room="reports"]').click()
        page.wait_for_timeout(150)
        self.assertEqual(page.locator("#stage .pane").count(), 2)
        self.assertEqual(page.locator("#edgeTabsTop .edgeTab").count(), 2)
        self.assertEqual(page.locator("#edgeTabsBottom .edgeTab").count(), 1)
        # Right-click menu on a tab tag offers Mute & Move taskbar & Close tab
        page.locator(".edgeTab").first.click(button="right")
        items = page.evaluate("() => Array.from(document.querySelectorAll('#playcedMenu [role^=menuitem]')).map(b => b.getAttribute('aria-label'))")
        self.assertIn("Switch to tab", items)
        self.assertIn("Mute tab", items)
        self.assertIn("Close tab", items)
        page.keyboard.press("Escape")
        # Cycle #flip through all 4 edges
        edges = []
        for _ in range(4):
            edges.append(page.evaluate("() => document.body.className.match(/edge-(left|right|top|bottom)/)?.[1]"))
            page.click("#flip")
        self.assertEqual(edges, ["left", "right", "top", "bottom"])
        # Close button on a tab tag removes it
        page.locator(".edgeTab .edgeTabClose").first.click()
        self.assertEqual(page.locator(".edgeTab").count(), 2)
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in HomeTest.__dict__]:
    setattr(HomeTest, _name, None)


if __name__ == "__main__":
    unittest.main()
