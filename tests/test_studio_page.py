# SPDX-License-Identifier: AGPL-3.0-or-later
"""The Studio (contract 49): it opens into its own circles, Shapes has the same tools as the mini studio, outlines come from formulas, and what is made goes on to the tools."""
import json
import unittest

from tests import test_news
from tests._kernel_test_util import enter, has_node, run_node_script
from tests.test_shapes import module

PLACER = "[...document.querySelectorAll('[data-pane=placer] iframe')].find(f => !f.classList.contains('asleep'))"


@unittest.skipUnless(has_node(), "Node.js not installed")
class OutlineTest(unittest.TestCase):
    def test_an_outline_from_a_formula(self):
        run_node_script(module("fdip_shapes.js", "SHAPES") + module("fdip_board.js", "BOARD") + r"""
          PLAYCED_SHAPES(K).register(); const B = PLAYCED_BOARD, tau = 2 * Math.PI, rule = t => { const p = K.parseExpr(t); assert(p.ok, t + ": " + p.message); const f = K.compileExpr(p.tree); return a => f({ a, tau, pi: Math.PI }); };
          for (const o of B.OUTLINES) for (const most of [64, 400]) { const f = rule(o.text), r = B.outlineBy(f, 100, most); assert(r.ok, o.id); assert(r.corners.length <= most && r.corners.length > 5, o.id + " " + r.corners.length); assert.deepStrictEqual(B.problems(r.corners), []); const b = B.boxOf(r.corners); assert(Math.abs(b.size[0] - 100) < 1e-5 && Math.abs(b.min[0]) < 1e-9 && Math.abs(b.min[1]) < 1e-9, o.id + " is as wide as asked");
            const u = B.asUnit(r.corners); assert.deepStrictEqual(K.getGeometry("flat_shapes").validateUnit({ id: 0, coords: [0, 0], orientation: null, shape: "drawn", params: { corners: u.points } }), []); }
          const c = B.outlineBy(() => 3, 50, 400), area = Math.abs(B.areaOf(c.corners)); assert(Math.abs(area / (625 * Math.PI) - 1) < 0.002, "a circle is a circle");
          const bad = B.outlineBy(a => Math.cos(a), 50); assert.strictEqual(bad.ok, false); assert(Math.abs(bad.at - Math.PI / 2) < 0.01, "it says where"); assert.strictEqual(B.outlineBy(() => NaN, 50).ok, false); assert.strictEqual(B.outlineBy(() => 1, 0).ok, false);
          // A border and its areas as settings of a container.
          const k = B.asContainer([[0, 0], [100, 0], [100, 60], [0, 60]], [{ at: [10, 10], r: 4 }]); assert.deepStrictEqual([k.shape, k.zones, k.polygon[0]], ["custom", [{ at: [-40, -20], r: 4 }], [-50, -30]]); assert.deepStrictEqual(B.asContainer(null, undefined, [{ at: [1, 1], r: 2 }]), { zones: [{ at: [1, 1], r: 2 }], bounded: true }); assert.throws(() => B.asContainer([[0, 0], [1, 1]]));""")


class StudioPageTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))
    setUp, tearDown = test_news.NewsPageTest.setUp, test_news.NewsPageTest.tearDown

    def open_shapes(self):
        self.page.goto(self.root + "/home")
        enter(self.page, "shapes")
        self.shapes = self.page.frame_locator('[data-pane="studio"] iframe:not(.asleep)')
        self.shapes.locator("#boardTool-formula").wait_for(timeout=30000)

    def unit(self, rule="gear"):
        self.shapes.locator("#boardKind-unit").click()
        self.shapes.locator("#boardTool-formula").click()
        self.shapes.locator("#boardRule-" + rule).click()
        self.page.wait_for_timeout(200)
        self.shapes.locator("#boardUse").click()
        self.shapes.locator("#made-unit").wait_for()

    def test_the_studio_opens_into_its_own_circles(self):
        page = self.page
        page.goto(self.root + "/home")
        names = lambda: page.evaluate("() => [...document.querySelectorAll('.petal')].filter(e => e.offsetParent).map(e => e.firstChild.textContent)")
        all_ = names()
        # Default Q6 Studio view is Picker & recent works with Art right after Shapes.
        page.click('.petal[data-room="studio"]')
        page.wait_for_selector("#roomPick:not([hidden])")
        pick_names = page.evaluate("() => [...document.querySelectorAll('#roomPick .pickCard')].map(e => e.querySelector('b').textContent)")
        self.assertEqual(pick_names, ["Shapes", "Art", "Blocks", "Bodies", "Engine", "Game builder", "Tools and faces"])
        icon_count = page.evaluate("() => document.querySelectorAll('#roomPick .pickCard svg.pickIcon path').length")
        self.assertEqual(icon_count, 7, "every Studio mode and planned card has a geometric SVG symbol")
        self.assertEqual(page.inner_text("#roomView-bubbles"), "Radial")
        self.assertEqual(page.inner_text("#flower h1"), "PlayCED Studio")
        self.assertTrue(page.is_visible("#roomRecent"))
        page.keyboard.press("Escape")
        self.assertEqual(names(), all_)
        # Switch to optional Circles view and verify non-overlapping radial layout.
        page.click('.petal[data-room="studio"]')
        page.click("#roomView-bubbles")
        page.wait_for_selector("#branchMeta:not([hidden])")
        self.assertEqual(names(), ["Shapes", "All tools", "Art", "Blocks", "Bodies", "Engine", "Game builder", "Tools and faces"])
        self.assertEqual(page.inner_text("#flower h1"), "PlayCED Studio")
        page.wait_for_timeout(700)
        at = page.evaluate("() => [...document.querySelectorAll('.petal')].filter(e => e.offsetParent).map(e => { const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2, r.width / 2]; })")
        for i, a in enumerate(at):
            for b in at[:i]:
                self.assertGreater(((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5, a[2] + b[2] - 0.5)
        self.assertLess(at[2][0], at[0][0], "Art on one side")
        self.assertGreater(at[5][0], at[0][0], "the other tools spread around")
        page.click("#allGo")
        self.assertEqual(names(), all_)
        # Returning to Picker via #branchToPicker persists roomView = picker.
        page.click('.petal[data-room="studio"]')
        page.wait_for_selector("#branchToPicker")
        page.click("#branchToPicker")
        page.wait_for_selector("#roomPick:not([hidden])")
        page.click('#roomPick [data-room="blocks"]')
        page.frame_locator('[data-pane="studio"] iframe:not(.asleep)').locator("#tree-r .blk").first.wait_for(timeout=30000)
        page.click("#dock")
        self.assertEqual(names(), ["Back"] + all_[1:], "the first look is all tools again")
        page.click("#moreGo")
        page.click('[data-tool="draw"] .go')
        page.frame_locator('[data-pane="studio"] iframe:not(.asleep)').locator("#boardTool-formula").wait_for(timeout=30000)
        self.assertEqual(self.errors, [])

    def test_a_container_goes_to_the_placer(self):
        page = self.page
        self.open_shapes()
        shapes = self.shapes
        self.assertIn("Draw a shape", shapes.locator("#made").inner_text())
        shapes.locator("#boardTool-formula").click()
        shapes.locator("#boardRule").fill("1 + 0.2 * cos(")
        shapes.locator("#boardRuleGo").click()
        self.assertIn("missing", shapes.locator("#boardRuleSays").inner_text())
        shapes.locator("#boardRule").fill("1 + 0.2 * cos(5 * b)")
        shapes.locator("#boardRuleGo").click()
        self.assertIn("not b", shapes.locator("#boardRuleSays").inner_text())
        shapes.locator("#boardRule").fill("cos(a)")
        shapes.locator("#boardRuleGo").click()
        self.assertIn("At 90 degrees", shapes.locator("#boardRuleSays").inner_text())
        shapes.locator("#boardRule").fill("1 + 0.2 * cos(5 * a)")
        shapes.locator("#boardRuleWide").fill("250")
        shapes.locator("#boardRuleGo").click()
        page.wait_for_timeout(200)
        shapes.locator("#boardUse").click()
        self.assertIn("250 mm by", shapes.locator("#made-container").inner_text())
        shapes.locator("#name-container").fill("Star plate")
        shapes.locator("#made-container button", has_text="Keep it").click()
        self.assertIn("Star plate", page.inner_text("#basket"))
        shapes.locator("#made-container button", has_text="Place it").click()
        page.wait_for_function("() => { const f = " + PLACER + "; return f && f.contentWindow.FDIP && f.contentWindow.FDIP.getSettings && f.contentWindow.FDIP.getSettings().shape === 'custom'; }", timeout=30000)
        size = page.evaluate("() => { const p = " + PLACER + ".contentWindow.FDIP.getSettings().polygon.map(v => v[0]); return Math.max(...p) - Math.min(...p); }")
        self.assertAlmostEqual(size, 250, places=3)
        page.reload()
        shapes.locator("#made-container").wait_for(timeout=30000)
        self.assertEqual(shapes.locator("#name-container").input_value(), "Star plate", "it waits in this browser")
        self.assertEqual(self.errors, [])

    def test_a_solid_unit_and_a_filler_go_into_the_packing_box(self):
        page = self.page
        self.open_shapes()
        shapes = self.shapes
        self.unit()
        ink = "e => { const d = e.getContext('2d').getImageData(0, 0, e.width, e.height).data; let n = 0; for (let i = 3; i < d.length; i += 4) n += d[i] > 0; return n; }"
        shapes.locator("#made-unit canvas").evaluate("e => new Promise(r => setTimeout(r, 200))")
        flat = shapes.locator("#made-unit canvas").evaluate("e => e.toDataURL()")
        shapes.locator("#high").fill("12")
        self.assertNotEqual(shapes.locator("#made-unit canvas").evaluate("e => e.toDataURL()"), flat, "with a height it is a solid")
        self.assertGreater(shapes.locator("#made-unit canvas").evaluate(ink), 500)
        shapes.locator("#name-unit").fill("Cog")
        shapes.locator("#amount").fill("4")
        shapes.locator("#amount").press("Tab")
        shapes.locator("#made-unit button", has_text="Into the packing box").click()
        page.wait_for_function("() => { const f = " + PLACER + "; return f && f.contentWindow.FDIP && f.contentWindow.FDIP.getProject && f.contentWindow.FDIP.getProject().items.some(t => t.name === 'Cog'); }", timeout=30000)
        item = page.evaluate("() => " + PLACER + ".contentWindow.FDIP.getProject().items.find(t => t.name === 'Cog')")
        self.assertEqual((item["shape"], item["high"], item["amount"], item["fill"]), ("drawn", 12, 4, False))
        shapes.locator("#filler").check()
        shapes.locator("#name-unit").fill("Loose cog")
        shapes.locator("#made-unit button", has_text="Into the packing box").click()
        page.wait_for_function("() => " + PLACER + ".contentWindow.FDIP.getProject().items.some(t => t.name === 'Loose cog' && t.fill)", timeout=30000)
        self.assertFalse(page.evaluate("() => " + PLACER + ".contentWindow.FDIP.addItem({ shape: 'drawn', corners: [[0, 0], [1, 1]] })"), "an outline that is none is not taken")
        self.assertEqual(self.errors, [])

    def test_the_same_arrangement_as_in_the_mini_studio_and_the_blocks_stay(self):
        """0.8.4.0 to 0.8.7.0 kept the formula of the Studio and the arrangement of the mini studio under one name (KI-64)."""
        page = self.page
        page.goto(self.root + "/blocks")
        page.locator("#tree-r .blk").first.wait_for()
        page.fill("#text-r", "r_step * sqrt(n + 3)")
        page.press("#text-r", "Enter")
        page.goto(self.root + "/shapes")
        page.locator("#boardTool-lasso").wait_for(timeout=30000)
        page.click("#boardArrange")
        page.locator("#arrange-lasso").uncheck()
        page.goto(self.root + "/")
        page.locator("#unitDrawBtn").click()
        page.locator("#boardTool-whole").wait_for()
        self.assertEqual(page.locator("#boardTool-lasso").count(), 0, "arranged once for both")
        page.goto(self.root + "/blocks")
        page.locator("#tree-r .blk").first.wait_for()
        self.assertEqual(page.input_value("#text-r"), "r_step * sqrt(n + 3)")
        self.assertEqual(json.loads(page.evaluate("localStorage.getItem('playced_studio_v1')"))["off"], ["lasso"])
        page.evaluate("() => { localStorage.setItem('playced_studio_v1', localStorage.getItem('playced_blocks_v1')); localStorage.removeItem('playced_blocks_v1'); }")
        page.reload()
        page.locator("#tree-r .blk").first.wait_for()
        self.assertEqual(page.input_value("#text-r"), "r_step * sqrt(n + 3)", "a formula kept under the old name is found")
        self.assertEqual(self.errors, [])

    def test_what_is_kept_can_be_spoiled_and_a_phone_can_draw(self):
        page = self.page
        sound = {"settings": {"shape": "custom", "polygon": [[0, 0], [50, 0], [0, 40]], "R": 30}, "made": {"container": True, "unit": True}}
        for kept in ("{", "null", json.dumps({"settings": {"shape": "custom", "polygon": [[0, 0], [1, 1]]}, "made": {"container": True}}), json.dumps({"settings": {"unit": "custom", "unitCorners": "x"}, "made": {"unit": True}, "high": "x", "amount": -4}), json.dumps(sound)):
            page.goto(self.root + "/shapes")
            page.evaluate("k => localStorage.setItem('playced_shapes_v1', k)", kept)
            page.reload()
            page.locator("#boardTool-formula").wait_for(timeout=30000)
            self.assertEqual(page.locator(".made:not(.empty)").count(), 1 if kept == json.dumps(sound) else 0)
        page.set_viewport_size({"width": 390, "height": 800})
        page.wait_for_timeout(300)
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 390)
        self.assertGreater(page.evaluate("() => document.getElementById('boardCanvas').clientHeight"), 250)
        self.assertEqual(self.errors, [])
