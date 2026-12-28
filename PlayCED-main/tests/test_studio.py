# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The mini studio (contract 35): painting and cutting shapes, the lasso, and tools and panels as parts that a plugin can add to, replace or take out."""
import os
import re
import unittest

from tests import test_board, test_run_history
from tests._kernel_test_util import run_node_script

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class PaintTest(unittest.TestCase):
    def node(self, body):
        with open(os.path.join(ROOT, "core", "fdip_board.js"), encoding="utf-8") as f:
            return run_node_script(f.read() + """
              const B = PLAYCED_BOARD; let seed = 11; const rnd = () => (seed = (seed * 48271) % 2147483647) / 2147483647, inside = (p, v) => B.inZone(p, { corners: v });
              const away = (p, a, b) => { const x = b[0] - a[0], y = b[1] - a[1], l = x * x + y * y, t = l ? Math.max(0, Math.min(1, ((p[0] - a[0]) * x + (p[1] - a[1]) * y) / l)) : 0; return Math.hypot(p[0] - a[0] - t * x, p[1] - a[1] - t * y); }, near = (p, v) => v.some((a, i) => away(p, a, v[(i + 1) % v.length]) < 2e-3);
            """ + body)

    def test_adding_and_cutting_is_right_everywhere(self):
        """Hundreds of shapes and strokes, on the grid and off it: every place belongs to the answer exactly when it should."""
        self.node(r"""
          for (let k = 0; k < 400; k++) {
            const g = rnd() < 0.5 ? 10 : 0, snap = v => g ? Math.round(v / g) * g : v, start = B.STARTS[Math.floor(rnd() * B.STARTS.length)]; let shape = start.make(snap(60 + rnd() * 200), snap(60 + rnd() * 200)); if (rnd() < 0.3) shape = B.turnZone({ corners: shape }, Math.floor(rnd() * 24) * 15).corners;
            const line = []; let p = [snap(rnd() * 200), snap(rnd() * 200)]; for (let i = 0, n = 1 + Math.floor(rnd() * 30); i < n; i++) { line.push(p); p = [snap(p[0] + (rnd() - 0.5) * 80), snap(p[1] + (rnd() - 0.5) * 80)]; }
            const pieces = B.sweep(line, g ? 20 : 5 + rnd() * 40, rnd() < 0.5 ? "square" : "round"), sets = [[shape]].concat(pieces.map(q => [q])), painted = has => pieces.some((_, i) => has(i + 1));
            for (const off of [false, true]) {
              const out = B.combine(sets, has => off ? has(0) && !painted(has) : has(0) || painted(has)), flat = B.withoutHoles(out), at = p => out.filter(q => inside(p, q.corners) && !q.holes.some(h => inside(p, h))).length;
              flat.concat(...out.map(q => q.holes)).forEach(v => assert.deepStrictEqual(B.problems(v), [])); const size = out.reduce((s, q) => s + B.areaOf(q.corners) - q.holes.reduce((t, h) => t + Math.abs(B.areaOf(h)), 0), 0); assert(Math.abs(flat.reduce((s, v) => s + B.areaOf(v), 0) - size) < 0.05, "cut into pieces it covers the same");
              for (let i = 0; i < 40; i++) { const q = [rnd() * 320 - 60, rnd() * 320 - 60]; if (near(q, shape) || pieces.some(c => near(q, c))) continue; const a = inside(q, shape), b = pieces.some(c => inside(q, c)); assert.strictEqual(at(q), (off ? a && !b : a || b) ? 1 : 0, k + " " + off + " " + q); }
            }
          }
        """)

    def test_what_is_not_touched_stays_exact(self):
        self.node(r"""
          const l = B.STARTS.find(s => s.id === "l").make(300, 200), has = (v, p) => v.some(q => q[0] === p[0] && q[1] === p[1]);
          const more = B.paintShape(l, B.sweep([[280, 90], [320, 90]], 30, "square"), false); assert.deepStrictEqual([more.holes, more.lost], [[], 0]); l.filter(p => !(p[0] === 300 && p[1] === 100)).forEach(p => assert(has(more.corners, p))); assert(Math.abs(B.areaOf(more.corners) - B.areaOf(l) - 35 * 30 - 0) < 200);
          const hole = B.paintShape(l, B.sweep([[60, 60]], 20, "round"), true); assert.strictEqual(hole.holes.length, 1); assert.deepStrictEqual(hole.corners.slice().sort(), l.slice().sort()); assert(Math.abs(Math.abs(B.areaOf(hole.holes[0])) - Math.PI * 100) < 2);
          assert.strictEqual(B.paintShape(l, B.sweep([[-10, 50], [160, 50]], 20, "square"), true).lost, 0, "a deep cut leaves one piece"); assert.strictEqual(B.paintShape(l, B.sweep([[200, -10], [200, 120]], 20, "square"), true).lost, 1, "cut through: the larger one stays"); assert.strictEqual(B.paintShape(l, B.sweep([[150, 100]], 900, "square"), true), null);
          // A brush never misses what it was drawn over, and is never much wider.
          for (const v of B.sweep([[0, 0], [50, 20]], 10, "round")) { assert(inside([25, 10], v)); assert(v.every(p => away(p, [0, 0], [50, 20]) >= 4.99 && away(p, [0, 0], [50, 20]) < 5.1)); }
        """)

    def test_areas_join_are_rubbed_out_and_reversed(self):
        self.node(r"""
          const size = z => z.reduce((s, q) => s + (q.corners ? Math.abs(B.areaOf(q.corners)) : Math.PI * q.r * q.r), 0), dab = (x, y, w) => B.sweep([[x, y]], w, "square"), bolt = { at: [200, 200], r: 10 };
          let z = B.paintZones([bolt], dab(50, 50, 40), false); assert.strictEqual(z.length, 2); z = B.paintZones(z, dab(80, 50, 40), false); assert.strictEqual(z.length, 2, "it joins the one it touches"); assert.strictEqual(size(z.slice(1)), 70 * 40);
          z = B.paintZones(z, dab(200, 200, 60), false); assert(z.includes(bolt), "a round area stays round"); const same = B.paintZones([bolt], dab(0, 0, 10), true); assert.deepStrictEqual(same, [bolt]);
          z = B.paintZones([{ corners: [[0, 0], [100, 0], [100, 100], [0, 100]] }], B.sweep([[50, -10], [50, 110]], 20, "square"), true); assert.deepStrictEqual([z.length, size(z)], [2, 8000]); assert.strictEqual(B.paintZones([bolt], dab(200, 200, 80), true).length, 0);
          const ring = B.reverseZones([{ corners: [[40, 40], [60, 40], [60, 60], [40, 60]] }], [0, 0], [100, 100]); assert.strictEqual(size(ring), 10000 - 400); ring.forEach(q => assert.deepStrictEqual(B.zoneProblems(q), [])); const back = B.reverseZones(ring, [0, 0], [100, 100]); assert(Math.abs(size(back) - 400) < 1e-6, "twice is as before");
          assert.deepStrictEqual(B.reverseZones([], [0, 0], [10, 10]).map(q => q.corners.length), [4]); assert.deepStrictEqual(B.reverseZones([{ corners: [[-1, -1], [11, -1], [11, 11], [-1, 11]] }], [0, 0], [10, 10]), []);
        """)


class StudioPageTest(test_run_history.HistoryPageTest):
    def open(self, button="#zonesBtn"):
        page = self.page
        page.click(button)
        page.wait_for_selector("#boardCanvas")
        page.wait_for_timeout(150)
        box = page.locator("#boardCanvas").bounding_box()
        scale = min((box["width"] - 90) / 300, (box["height"] - 70) / 200)
        self.at = lambda x, y: (box["x"] + box["width"] / 2 + (x - 150) * scale, box["y"] + box["height"] / 2 - (y - 100) * scale)

    def stroke(self, *places, key=None):
        page = self.page
        page.mouse.move(*self.at(*places[0]))
        if key:
            page.keyboard.down(key)
        page.mouse.down()
        for p in places[1:] or places:
            page.mouse.move(*self.at(*p), steps=6)
        page.mouse.up()
        if key:
            page.keyboard.up(key)
        page.wait_for_timeout(120)

    say = test_board.BoardPageTest.say

    def brush(self, size, tip="square"):
        self.page.click("#boardTool-brush")
        self.page.fill("#boardBrushSize", str(size))
        self.page.press("#boardBrushSize", "Tab")
        self.page.click("#boardBrush-" + tip)

    def sheet(self):
        self.page.evaluate("FDIP.setSettings({ length: 'mm', shape: 'rectangle', width: 300, height: 200, r0: 12.5 })")

    def test_paint_rub_out_and_reverse(self):
        page = self.page
        self.sheet()
        self.open()
        self.brush(40)
        self.stroke((50, 50), (150, 50), key="Shift")                       # straight, and on the grid
        self.assertIn("1 area kept free, 56 cm\u00b2 of it", self.say())      # 140 by 40
        self.stroke((150, 50), (150, 120), key="Shift")
        self.assertIn("1 area kept free, 84 cm\u00b2 of it", self.say(), "the second stroke joins the first")
        self.stroke((50, 50), (90, 50), key="Alt")                          # Alt: the other way round
        self.assertLess(float(re.search(r"([\d.]+) cm\u00b2 of it", self.say()).group(1)), 60)
        page.click("#boardUndo")
        page.click("#boardBrushOff")
        self.stroke((150, 180))
        self.assertIn("nothing to rub out", page.inner_text("#boardHint"))
        page.click("#boardReverse")
        self.assertIn("516 cm\u00b2 of it", self.say(), "600 without the 84")
        page.click("#boardUse")
        self.go(solveModeSelect="fill", maxAttemptsNum=1)
        got = page.evaluate("[FDIP.kernel.checkLayout(FDIP.blueprint.get()).ok, FDIP.kernel.summarizeRun(FDIP.blueprint.get()).units.placed]")
        self.assertTrue(got[0] and 0 < got[1] < 14, got)
        self.assertEqual(self.errors, [])

    def test_the_brush_on_a_border_and_on_a_unit(self):
        page = self.page
        self.sheet()
        self.open(".border-maker")
        self.brush(40)
        self.stroke((20, 20))
        self.assertIn("40 mm by 40 mm, 4 corners", self.say(), "it can begin on an empty board")
        page.click("#boardTool-shapes")
        page.click("#boardStart-own")
        page.click("#boardTool-brush")
        page.click("#boardFit")
        self.stroke((290, 100), (330, 100), key="Shift")
        self.assertIn("350 mm by 200 mm, 8 corners, 620 cm\u00b2", self.say())
        page.click("#boardFit")
        page.click("#boardUndo")
        page.click("#boardFit")
        page.click("#boardBrushOff")
        self.stroke((150, 100))
        self.assertIn("kept free as an area", page.inner_text("#boardHint"))
        self.assertIn("4 corners, 600 cm\u00b2. 1 area kept free, 16 cm\u00b2 of it", self.say())
        page.click("#boardKind-unit")
        page.click("#boardTool-shapes")
        page.click("#boardStart-rectangle")
        self.brush(5)
        page.mouse.move(*self.at(150, 100))
        page.mouse.down()
        page.mouse.up()
        self.assertIn("A unit cannot have an opening", page.inner_text("#boardHint"))
        self.assertEqual(self.errors, [])

    def test_the_lasso_takes_some_corners_or_the_others(self):
        page = self.page
        page.evaluate("FDIP.setSettings({ length: 'mm', shape: 'rectangle', width: 300, height: 200, r0: 12.5, zones: [{ at: [100, 50], r: 10 }] })")
        self.open(".border-maker")
        page.click("#boardTool-shapes")
        page.click("#boardStart-own")
        page.click("#boardTool-lasso")
        page.click("#boardFit")
        self.stroke((220, 220), (320, 220), (320, -10), (220, -10), (220, 220))
        self.assertEqual(page.inner_text("#boardLassoSays"), "2 corners and 1 round area chosen.")
        self.stroke((300, 200), (240, 200))
        self.assertIn("240 mm by 200 mm", self.say(), "all of them move")
        page.click("#boardLassoAll")
        self.assertEqual(page.inner_text("#boardLassoSays"), "2 corners chosen.")
        page.focus("#boardCanvas")
        page.keyboard.press("Delete")
        self.assertIn("needs three corners", page.inner_text("#boardHint"))
        page.click("#boardUndo")
        self.assertIn("300 mm by 200 mm", self.say())
        self.assertEqual(page.inner_text("#boardLassoSays"), "Nothing is chosen.", "after a step back nothing is mixed up")
        page.click("#boardUse")
        self.assertEqual(page.evaluate("FDIP.getSettings().zones"), [{"at": [100, 50], "r": 10}])
        self.assertEqual(self.errors, [])

    def tools(self):
        return self.page.locator("#boardTools button:visible").all_inner_texts()

    def test_parts_can_be_left_out_moved_and_put_back(self):
        page = self.page
        self.sheet()
        self.open(".border-maker")
        self.assertEqual(self.tools(), ["Select", "Lasso", "Pen", "Freehand", "Shapes", "Formula", "Brush", "Round area", "Picture", "Arrange"])
        page.click("#boardTool-shapes")
        page.click("#boardStart-l")
        before = self.say()
        page.click("#boardArrange")
        page.click("#arrange-hand")
        page.click("#arrange-up-brush")
        page.click("#arrange-help")
        self.assertEqual(page.evaluate("document.activeElement.id"), "arrange-help", "the keyboard stays where it was")
        page.click("#boardArranged")
        want = ["Select", "Lasso", "Pen", "Shapes", "Brush", "Formula", "Round area", "Picture", "Arrange"]
        self.assertEqual((self.tools(), page.locator("#boardPanels [data-part=help]").count(), self.say()), (want, 0, before), "the drawing is as it was")
        page.click("#boardTool-lasso", button="right")
        page.click("#playcedMenu button[aria-label='Take it out']")
        self.assertNotIn("Lasso", self.tools())
        page.click("#boardWindow button:has-text('Close')")
        self.again()
        self.open(".border-maker")
        self.assertEqual(self.tools(), [t for t in want if t != "Lasso"], "remembered")
        page.click("#boardArrange")
        page.click("#boardUsual")
        page.click("#boardArranged")
        self.assertEqual(len(self.tools()), 10)
        wide = "() => Math.round(document.getElementById('pluginModalBody').getBoundingClientRect().width) === innerWidth"
        page.click("#boardLarge")
        self.assertTrue(page.evaluate(wide))
        page.click("#boardWindow button:has-text('Close')")
        page.evaluate("FDIP.openPluginModal('<p>Another</p>', { wide: true })")
        self.assertFalse(page.evaluate(wide), "the next window has its own size")
        self.assertEqual(self.errors, [])

    def test_a_pack_adds_replaces_and_goes(self):
        """The example of docs/PLUGINS.md, word for word, and a tool that takes the place of a built-in one."""
        page = self.page
        with open(os.path.join(ROOT, "docs", "PLUGINS.md"), encoding="utf-8") as f:
            example = next(c for c in re.findall(r"```javascript\n(.*?)```", f.read(), re.S) if "registerStudioPart" in c)
        page.evaluate("code => startPlugin('pack', code)", example + """
          FDIP.registerStudioPart({ id: 'my-pen', apiVersion: 1, name: 'My pen', place: 'tools', order: 30, replaces: 'corners', make: s => ({ begins: ['border'], click(p) { s.tell('clicked'); }, hint: () => 'mine' }) });
          FDIP.registerStudioPart({ id: 'broken', apiVersion: 1, name: 'Broken', place: 'tools', order: 999, make: s => ({ click() { throw new Error('no'); } }) });""")
        self.sheet()
        self.open(".border-maker")
        self.assertIn("My pen", self.tools())
        self.assertNotIn("Pen", self.tools(), "one stands in for the other")
        page.mouse.click(*self.at(10, 10))
        self.assertEqual(page.inner_text("#boardHint"), "clicked")
        page.click("#boardTool-shapes")
        page.click("#boardStart-own")
        page.click("#boardTool-measure")
        page.click("#boardFit")
        self.stroke((0, 0), (300, 0))
        self.assertIn("300 mm", page.inner_text("#boardHint"))
        page.click("#boardTool-whole")
        page.click("#to-zero-go")
        self.assertIn("300 mm by 200 mm", self.say())
        self.assertEqual(self.errors, [])
        page.click("#boardTool-broken")
        page.mouse.click(*self.at(10, 10))
        page.wait_for_timeout(100)
        self.assertNotIn("Broken", self.tools(), "one that fails is left out")
        self.assertIn("300 mm by 200 mm", self.say(), "and takes nothing along")
        page.click("#boardWindow button:has-text('Close')")
        page.evaluate("unloadPlugin('pack')")
        self.open(".border-maker")
        self.assertEqual(self.tools(), ["Select", "Lasso", "Pen", "Freehand", "Shapes", "Formula", "Brush", "Round area", "Picture", "Arrange"])
        page.click("#boardWindow button:has-text('Close')")
        for bad in ("{ id: 'x y', apiVersion: 1, name: 'x', place: 'tools', make() {} }", "{ id: 'x', apiVersion: 1, name: 'x', place: 'attic', make() {} }", "{ id: 'x', apiVersion: 1, name: 'x', place: 'tools' }", "{ id: 'brush', apiVersion: 1, name: 'x', place: 'tools', make() {} }"):
            self.assertRaises(Exception, page.evaluate, "() => { FDIP.registerStudioPart(%s); }" % bad)

    def test_without_the_built_in_tools_the_drawing_is_safe(self):
        page = self.page
        self.sheet()
        page.evaluate("unloadPlugin('studio_tools')")
        page.evaluate("FDIP.setSettings({ zones: [{ at: [0, 0], r: 20 }] })")
        self.open()
        self.assertEqual(self.tools(), ["Arrange"])
        self.assertIn("There are no tools here", page.inner_text("#boardHint"))
        self.assertIn("1 area kept free", self.say())
        page.click("#boardUse")
        self.assertEqual(page.evaluate("FDIP.getSettings().zones"), [{"at": [0, 0], "r": 20}])
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in StudioPageTest.__dict__]:
    setattr(StudioPageTest, _name, None)

if __name__ == "__main__":
    unittest.main()
