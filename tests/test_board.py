# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The drawing board: a border is sound or it is refused, nothing takes in more room than was drawn, and the page uses what was drawn."""
import os
import struct
import tempfile
import unittest
import zlib

from tests import test_run_history
from tests._kernel_test_util import ROOT, has_node, run_node_script

SET = test_run_history.SET


def board():
    with open(os.path.join(ROOT, "core", "fdip_board.js"), encoding="utf-8") as f:
        return f.read().split("// ==== BOARD BEGIN ====", 1)[1]


def png(width, height, dot):
    rows = b"".join(b"\0" + b"".join(bytes(dot(x + 0.5, y + 0.5)) for x in range(width)) for y in range(height))
    part = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(rows)) + part(b"IEND", b"")


@unittest.skipUnless(has_node(), "Node.js not installed")
class BoardTest(unittest.TestCase):
    def node(self, body):
        run_node_script(board() + r'''
          const B = PLAYCED_BOARD, code = v => B.problems(v).map(p => p.code).join(); let seed = 11; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
          const away = (p, v) => { let d = Infinity; v.forEach((a, i) => { const b = v[(i + 1) % v.length], x = b[0] - a[0], y = b[1] - a[1], t = Math.max(0, Math.min(1, ((p[0] - a[0]) * x + (p[1] - a[1]) * y) / (x * x + y * y))); d = Math.min(d, Math.hypot(p[0] - a[0] - t * x, p[1] - a[1] - t * y)); }); return d; };
          const inside = (p, v) => { let on = false; v.forEach((a, i) => { const b = v[(i + 1) % v.length]; if ((a[1] > p[1]) !== (b[1] > p[1]) && p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]) on = !on; }); return on; };
        ''' + body)

    def test_a_border_is_sound_or_the_reason_is_named(self):
        self.node(r'''
          assert.deepStrictEqual([[[0, 0], [9, 0]], [[0, 0], [9, 0], [9, 0], [0, 0]], [[0, 0], [9, 9], [9, 0], [0, 9]], [[0, 0], [9, 0], [4, 0]], [[0, 0], [5, 0], [9, 0]], "no", [[0, 0], [1, NaN], [2, 2]], [[0, 0], [9, 0], [9, 9]]].map(code),
            ["TOO_FEW", "TOO_FEW", "CROSSING", "CROSSING", "CROSSING", "NOT_POINTS", "NOT_POINTS", ""]);
          assert.strictEqual(code([[0, 0], [4, 0], [4, 4], [2, 0], [0, 4]]), "CROSSING", "a corner that touches a side");
          assert.strictEqual(code([[0, 0], [9, 0], [9, 9], [9, 4], [0, 9]]), "CROSSING", "a side that folds back");
          // The same answer as a slow, plain test of every pair of sides.
          const turn = (a, b, c) => Math.sign((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])); let crossed = 0;
          for (let k = 0; k < 400; k++) {
            const n = 3 + Math.floor(rnd() * 6), v = Array.from({ length: n }, () => [rnd() * 100, rnd() * 100]); let hit = false;
            for (let i = 0; i < n; i++) for (let j = i + 2; j < n; j++) if (!(i === 0 && j === n - 1)) { const [a, b, c, d] = [v[i], v[i + 1], v[j], v[(j + 1) % n]]; if (turn(a, b, c) !== turn(a, b, d) && turn(c, d, a) !== turn(c, d, b)) hit = true; }
            assert.strictEqual(code(v) === "CROSSING", hit); if (hit) crossed++;
          }
          assert(crossed > 50 && crossed < 390);
          const s = B.settle([[10, 10], [10, 30], [50, 30], [50, 20], [50, 10], [50, 10]]); assert.deepStrictEqual(s.points, [[20, -10], [20, 10], [-20, 10], [-20, -10]], "middle at 0, 0, counter-clockwise, no idle corners"); assert(s.R >= Math.hypot(20, 10) && s.R < Math.hypot(20, 10) + 1e-5);
          assert.throws(() => B.settle([[0, 0], [9, 9], [9, 0], [0, 9]]), e => e.code === "CROSSING"); assert.deepStrictEqual(B.fromCorner(s.points), [[40, 0], [40, 20], [0, 20], [0, 0]]);
          for (const t of B.STARTS) for (const [w, h] of [[300, 200], [10, 90]]) { const v = t.make(w, h); assert.strictEqual(code(v), "", t.id); assert.strictEqual(B.boxOf(v).size[0], w); }
        ''')

    def test_clicks_snap_and_steps_can_be_taken_back(self):
        self.node(r'''
          const o = { step: 5, from: [10, 30], straight: true, reach: 3 };
          assert.deepStrictEqual([[52, 31.9], [11.5, 71], [52.2, 71], [52, 49], [12, 31]].map(p => { const s = B.snap(p, o); return [...s.at, s.line]; }), [[50, 30, "level"], [10, 70, "upright"], [50, 70, "slanted"], [50, 50, null], [10, 30, null]]);
          assert.deepStrictEqual(B.snap([1.23, 4.56], { step: 0 }).at, [1.23, 4.56]); assert.deepStrictEqual(B.toward([1, 2], 10, 90), [1, 12]); const g = B.bearing([0, 0], [-3, -4]); assert(Math.abs(g.length - 5) < 1e-12 && Math.abs(g.degrees - 233.130102) < 1e-6);
          assert.strictEqual(B.nearest([[0, 0], [10, 0]], [9, 1], 2), 1); assert.strictEqual(B.nearest([[0, 0]], [9, 1], 2), -1); assert.deepStrictEqual(B.nearestSide([[0, 0], [10, 0], [10, 10]], [4, 1], 2), { side: 0, at: [4, 0] }); assert.strictEqual(B.nearestSide([[0, 0], [10, 0], [0, 10]], [-1, 5], 2, true), null, "an open drawing has no last side");
          const h = B.history({ v: 0 }, 5); for (let i = 1; i < 9; i++) h.push({ v: i }); h.push({ v: 8 }); assert.strictEqual(h.undo().v, 7); assert.strictEqual(h.undo().v, 6); assert.strictEqual(h.redo().v, 7); h.push({ v: 50 }); assert(!h.canRedo()); for (let i = 0; i < 9; i++) h.undo(); assert(!h.canUndo()); assert.strictEqual(h.now().v, 4, "the oldest steps go first");
        ''')

    def test_fewer_corners_stay_near_and_rounds_never_take_more_room(self):
        self.node(r'''
          for (let k = 0; k < 40; k++) {
            const v = Array.from({ length: 200 }, (_, i) => { const a = i / 200 * 2 * Math.PI, r = 80 + 20 * Math.sin(3 * a + k) + rnd(); return [r * Math.cos(a), r * Math.sin(a)]; }), slack = 0.5 + rnd() * 4, q = B.simplify(v, slack);
            assert(q.length < 100 && q.length > 3); v.forEach(p => assert(away(p, q) <= slack + 1e-9)); const l = B.simplify(v, slack, true); assert.deepStrictEqual([l[0], l[l.length - 1]], [v[0], v[199]]);
          }
          for (const t of B.STARTS) for (const r of [4, 20, 500]) {
            const v = t.make(200, 150), q = B.roundCorners(v, r); assert.strictEqual(code(q), "", t.id + r); assert(B.areaOf(v) >= 0 && B.areaOf(q) > 0);
            if (!["l", "u", "t", "plus", "star"].includes(t.id)) q.forEach(p => assert(inside(p, v) || away(p, v) < 1e-5, "a round lies inside the corner it rounds"));
          }
          // A square with a round of 10: every point of it lies in the true rounded square. The inner corner of an L stays outside the true round.
          B.roundCorners([[0, 0], [100, 0], [100, 100], [0, 100]], 10).forEach(p => { const x = Math.max(10 - p[0], p[0] - 90, 0), y = Math.max(10 - p[1], p[1] - 90, 0); assert(Math.hypot(x, y) <= 10 + 1e-5); });
          const q = B.roundCorners([[0, 0], [100, 0], [100, 50], [50, 50], [50, 100], [0, 100]], 10); for (let i = 0; i < q.length; i++) for (let t = 0; t < 1; t += 0.1) { const a = q[i], b = q[(i + 1) % q.length], x = a[0] + (b[0] - a[0]) * t, y = a[1] + (b[1] - a[1]) * t; if (x > 50 && x < 60 && y > 50 && y < 60) assert(Math.hypot(x - 60, y - 60) >= 10 - 1e-5, "no more room than there is"); }
          const back = [[0, 0], [0, 50], [50, 50], [50, 0]]; assert(B.areaOf(B.roundCorners(back, 5)) < 0, "the direction stays"); assert.deepStrictEqual(B.roundCorners(back, 0), back);
        ''')

    def test_a_whole_shape_turns_mirrors_and_stretches(self):
        self.node(r'''
          const near = (a, b, e) => a.every((p, i) => Math.hypot(p[0] - b[i][0], p[1] - b[i][1]) < e), same = (a, b) => assert.deepStrictEqual(a, b);
          for (const t of B.STARTS) {
            const v = t.make(300, 200), z = { corners: v }, area = B.areaOf(v); let q = z; for (let i = 0; i < 24; i++) q = B.turnZone(q, 15); assert(near(q.corners, v, 1e-5), t.id + " comes back after a full turn in steps");
            q = z; for (let i = 0; i < 4; i++) q = B.turnZone(q, 90, [10, 20]); same(q.corners, v); same(B.turnZone(B.turnZone(z, -90, [1, 2]), 90, [1, 2]).corners, v);
            for (const k of [0, 1]) { const m = B.mirrorZone(z, k); assert(Math.abs(B.areaOf(m.corners) - area) < 1e-2 && B.problems(m.corners).length === 0); same(B.boxOf(m.corners).size.map(Math.round), B.boxOf(v).size.map(Math.round)); assert(near(B.mirrorZone(m, k).corners, v, 1e-5)); }
            const s = B.stretchZone(z, [2, 0.5], [0, 0]).corners; assert(Math.abs(B.areaOf(s) - area) < 1e-2); assert(Math.abs(B.boxOf(s).size[0] - 600) < 1e-5);
          }
          const bar = { corners: B.STARTS[0].make(300, 40) }; for (const d of [17, -17, 80, 170]) { const t = B.turnZone(bar, d).corners, back = B.turnZone({ corners: t }, B.levelBy(t)).corners; assert(Math.abs(B.boxOf(back).size[0] - 300) < 1e-4 && Math.abs(B.levelBy(t)) <= 90, "lies flat again: " + d); }
          assert.strictEqual(B.levelBy([]), 0); assert.strictEqual(B.levelBy(B.STARTS.find(s => s.id === "hexagon").make(80)), 0, "a level side is left alone");
          const disc = { at: [10, 0], r: 4 }; same(B.turnZone(disc, 90, [0, 0]), { at: [0, 10], r: 4 }); same(B.mirrorZone(disc, 0, [0, 0]), { at: [-10, 0], r: 4 }); same(B.stretchZone(disc, [2, 2], [10, 0]), { at: [10, 0], r: 8 });
        ''')

    def test_a_shape_in_a_picture_has_the_area_of_its_dots(self):
        self.node(r'''
          const picture = (w, h, f) => { const data = new Uint8ClampedArray(w * h * 4); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) data.set(f(x + 0.5, y + 0.5) ? [150, 90, 40, 255] : [240, 238, 230, 255], (y * w + x) * 4); return { width: w, height: h, data }; };
          const blob = k => (x, y) => { const a = Math.atan2(y - 50, x - 50); return Math.hypot(x - 50, y - 50) < 30 + 10 * Math.sin(k * a); };
          for (let k = 0; k < 7; k++) { const s = B.shapeAt(picture(100, 100, blob(k)), 50, 50, 40), v = s.points; assert(!s.atEdge); assert.strictEqual(Math.abs(B.areaOf(v)), s.dots); const q = B.simplify(v, 1.3); assert.strictEqual(code(q), ""); assert(Math.abs(Math.abs(B.areaOf(q)) / s.dots - 1) < 0.02); }
          const ring = B.shapeAt(picture(60, 60, (x, y) => { const d = Math.hypot(x - 30, y - 30); return d < 25 && d > 9; }), 30, 10, 40); assert(Math.abs(B.areaOf(ring.points)) > ring.dots + 200, "a hole in it does not count");
          const two = B.shapeAt(picture(20, 20, (x, y) => (x < 10 && y < 10) || (x > 10 && y > 10)), 5, 5, 40); assert.strictEqual(two.dots, 100, "two shapes that meet in a point stay two"); assert(two.atEdge);
          assert.strictEqual(B.shapeAt(picture(9, 9, () => true), 9, 3, 40), null); assert.strictEqual(B.shapeAt(picture(9, 9, () => true), 0, 0, 0).points.length, 4);
        ''')


class BoardPageTest(test_run_history.HistoryPageTest):
    def open(self):
        self.page.click(".border-maker")
        self.page.wait_for_selector("#boardCanvas")
        self.page.wait_for_timeout(80)

    def at(self, x, y):
        """Where a place of the drawing is on the screen, read from the numbers of the grid."""
        box = self.page.locator("#boardCanvas").bounding_box()
        return box["x"] + box["width"] / 2 + (x - 160) * self.scale, box["y"] + box["height"] / 2 - (y - 160) * self.scale

    def say(self):
        self.page.wait_for_timeout(130)
        return self.page.inner_text("#boardAnswer").replace("\n", " ")

    def test_drawn_by_clicks_and_used(self):
        page = self.page
        page.evaluate(SET, ["shapeSelect", "custom"])
        self.assertIn("Nothing drawn yet", page.inner_text("#borderRow"))
        page.click("#toggleRunBtn")
        self.assertIn("nothing is drawn yet", page.inner_text("#askText"))
        page.click("#askActions button")                                   # Draw your own
        page.wait_for_selector("#boardCanvas")
        box = page.locator("#boardCanvas").bounding_box()
        self.scale = min((box["width"] - 90) / 320, (box["height"] - 70) / 320)      # what the empty board shows: the size of the circle before it
        for x, y in ((40, 40), (240, 41), (240, 120), (140, 120), (140, 220), (40, 220)):
            page.mouse.click(*self.at(x, y))
        self.assertTrue(page.locator("#boardAdd").is_visible(), "still open")
        page.mouse.click(*self.at(41, 39))
        self.assertFalse(page.locator("#boardAdd").is_visible(), "a click on the first corner closes it")
        self.assertIn("Is this your border? 200 by 180, 6 corners, 26,000 in area.", self.say())
        page.mouse.click(*self.at(140, 220))                               # one corner, then dragged across the others and back
        self.assertEqual((page.input_value("#boardX"), page.input_value("#boardY")), ("140", "220"))
        page.mouse.move(*self.at(140, 220))
        page.mouse.down()
        page.mouse.move(*self.at(20, 60), steps=5)
        page.mouse.up()
        self.assertIn("cross", self.say())
        self.assertTrue(page.locator("#boardUse").is_disabled())
        page.click("#boardUndo")
        self.assertIn("26,000", self.say())
        page.click("#boardRedo")
        self.assertIn("cross", self.say())
        page.locator("#boardCanvas").focus()
        page.keyboard.press("Control+z")
        page.mouse.click(*self.at(40, 130))                                # a click on a side adds a corner there
        self.assertIn("of 7", page.inner_text("#boardWindow"))
        self.assertIn("6 corners", self.say(), "a corner on a straight side changes nothing yet")
        page.keyboard.press("ArrowLeft")
        self.assertIn("7 corners", self.say())
        page.keyboard.press("Delete")
        self.assertIn("6 corners", self.say())
        page.click("#boardUse")
        got = page.evaluate("() => { const s = FDIP.getSettings(); return [s.shape, s.bounded, s.polygon, s.R]; }")
        self.assertEqual(got[:3], ["custom", True, [[-100, -90], [100, -90], [100, -10], [0, -10], [0, 90], [-100, 90]]])
        self.assertAlmostEqual(got[3], (100 ** 2 + 90 ** 2) ** 0.5, 5)
        self.assertIn("200 by 180, 6 corners", page.inner_text("#borderRow"))
        self.assertFalse(page.locator("#outerRNum").is_visible())
        self.go(solveModeSelect="fill", maxAttemptsNum=1)
        self.assertTrue(page.evaluate("FDIP.kernel.verifyBlueprint(FDIP.blueprint.get(), { mode: 'fold' }).ok && FDIP.kernel.checkLayout(FDIP.blueprint.get()).ok"))
        self.assertIn("Drawn border of 200 by 180", page.inner_text('[data-place="main.summary"]'))
        self.assertEqual(self.errors, [])

    def test_sizes_are_typed_in_inches_and_the_last_drawing_is_kept(self):
        page = self.page
        page.evaluate(SET, ["unitSelect", "in"])
        page.evaluate(SET, ["innerRNum", 0.5])
        self.open()
        page.click("#boardEmpty")
        for length, turn in ((12, 0), (6, 90), (12, 180)):
            page.fill("#boardLong", str(length))
            page.fill("#boardTurn", str(turn))
            page.click("#boardAdd")
        self.assertIn("In rows it would hold 72 units of 1 in across", self.say())
        page.fill("#boardLong", "6")
        page.fill("#boardTurn", "270")
        page.click("#boardAdd")                                            # back at the first corner
        self.assertIn("12 in by 6 in, 4 corners, 72 in\u00b2", self.say())
        page.fill("#boardWide", "18")
        page.press("#boardWide", "Tab")
        self.assertIn("18 in by 6 in", self.say())
        page.fill("#boardRound", "1")
        page.click("#boardRoundGo")
        self.assertIn("52 corners", self.say())
        page.click("#boardWindow button:has-text('Close')")
        self.assertEqual(page.evaluate("FDIP.getSettings().shape"), "circle", "closing changes nothing")
        self.again()
        self.open()
        page.click("#boardTool-shapes")
        page.click("#boardLast")
        self.assertIn("52 corners", self.say())
        page.click("#boardUse")
        self.assertAlmostEqual(page.evaluate("Math.max(...FDIP.getSettings().polygon.map(p => p[0]))"), 228.6, 3)      # nine inches in millimetres
        self.assertEqual(self.errors, [])

    def test_from_a_picture(self):
        page = self.page
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "leaf.png")
            with open(path, "wb") as f:
                f.write(png(300, 200, lambda x, y: (150, 90, 40) if ((x - 150) / 100) ** 2 + ((y - 100) / 60) ** 2 < 1 else (240, 238, 230)))
            self.open()
            page.click("#boardTool-picture")
            page.set_input_files("#boardFile", path)
            page.wait_for_selector("#boardTool-find")
            page.wait_for_timeout(150)
            box = page.locator("#boardCanvas").bounding_box()
            middle = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            page.mouse.click(*middle)
            page.wait_for_timeout(150)
            self.assertIn("Found", page.inner_text("#boardHint"))
            wide, high = float(page.input_value("#boardWide")), float(page.input_value("#boardHigh"))
            self.assertAlmostEqual(wide / high, 100 / 60, 1)
            page.click("#boardTool-scale")
            page.mouse.click(middle[0] - 100, middle[1])
            page.mouse.click(middle[0] + 100, middle[1])
            self.assertTrue(page.locator("#boardDistance").is_visible())
            page.fill("#boardDistance", "50")
            page.press("#boardDistance", "Enter")
            self.assertIn("real size", page.inner_text("#boardHint"))
            page.click("#boardTool-hand")
            page.mouse.move(middle[0] + 100, middle[1])
            page.mouse.down()
            for dx, dy in ((100, 80), (-100, 80), (-100, -80), (100, -80), (100, -5)):
                page.mouse.move(middle[0] + dx, middle[1] + dy, steps=10)
            page.mouse.up()
            self.assertIn("corners", self.say())
            self.assertLess(int(page.evaluate("document.getElementById('boardAnswer').textContent.match(/(\\d+) corners/)[1]")), 9)
        self.assertEqual(self.errors, [])

    def drag(self, start, end):
        self.page.mouse.move(*start)
        self.page.mouse.down()
        self.page.mouse.move((start[0] + end[0]) / 2, (start[1] + end[1]) / 2, steps=4)
        self.page.mouse.move(*end, steps=4)
        self.page.mouse.up()
        self.page.wait_for_timeout(130)

    def test_the_whole_shape_by_mouse_and_by_key(self):
        page = self.page
        self.open()
        page.click("#boardTool-shapes")
        page.click("#boardStart-rectangle")
        self.assertEqual(page.get_attribute("#boardTool-whole", "aria-pressed"), "true", "a new shape can be moved and turned at once")
        self.assertFalse(page.locator("#boardStart-rectangle").is_visible(), "the choice of shapes folds away")
        for box, value in (("#boardWide", 300), ("#boardHigh", 200)):
            page.fill(box, str(value))
            page.press(box, "Tab")
        box = page.locator("#boardCanvas").bounding_box()
        scale = min((box["width"] - 130) / 300, (box["height"] - 150) / 200)
        spot = lambda x, y, dx=0, dy=0: (box["x"] + box["width"] / 2 + (x - 150) * scale + dx, box["y"] + box["height"] / 2 - (y - 100) * scale + dy)
        self.drag(spot(300, 100, 12), spot(200, 100, 12))                  # the handle on the right side
        self.assertIn("200 by 200", self.say())
        page.click("#boardUndo")
        self.drag(spot(300, 200, 12, -12), spot(150, 100, 12, -12))        # a corner keeps the proportions
        self.assertIn("150 by 100", self.say())
        page.click("#boardUndo")
        self.drag(spot(150, 200, 0, -40), spot(-10, 104))                  # the round handle, a quarter turn to the left, not quite exact
        self.assertIn("200 by 300", self.say(), "it eases into a quarter turn")
        page.click("#boardUndo")
        self.assertEqual((page.input_value("#boardWide"), page.input_value("#boardHigh")), ("300", "200"))
        page.locator("#boardCanvas").focus()
        for _ in range(3):
            page.keyboard.press("[")
        self.assertIn("353.553 by 353.553", self.say())                  # 45 degrees: (300 + 200) / the root of 2
        page.click("#boardLevel")
        self.assertIn("300 by 200", self.say())
        page.click("#boardTool-shapes")
        page.click("#boardStart-l")
        before = page.evaluate("JSON.parse(localStorage.playced_drawing_v1).points")
        page.click("#boardFlipAcross")
        after = page.evaluate("JSON.parse(localStorage.playced_drawing_v1).points")
        self.assertEqual(sorted([300 - x, y] for x, y in before), sorted(after))
        self.assertEqual(self.errors, [])

    def test_container_areas_and_unit_in_one_visit(self):
        page = self.page
        page.evaluate(SET, ["shapeSelect", "rectangle"])
        self.open()
        page.click("#boardTool-shapes")
        page.click("#boardStart-own")                                      # the sheet as corners, turned
        self.assertIn("320 by 200, 4 corners", self.say())
        page.click("#boardKind-zones")                                     # it is still the sheet of the main screen, so only areas are drawn
        self.assertIn("Nothing is kept free yet", self.say())
        page.click("#boardKind-border")
        page.click("#boardTurnLeft")
        self.assertIn("200 by 320", self.say())
        page.click("#boardKind-zones")
        box = page.locator("#boardCanvas").bounding_box()
        page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2 + 60)
        self.assertIn("1 area kept free", self.say())
        page.click("#boardKind-border")
        page.click("#boardFlipUp")                                         # the area goes along
        self.assertIn("circles, 32 across", page.inner_text("[data-part=filled] summary"), "folded, it says what it holds")
        page.click("[data-part=filled] summary")
        page.select_option("#boardFillUnit", "hexagon")
        self.assertIn("hexagons", self.say())
        page.select_option("#boardUnit", "cm")
        self.assertIn("20 cm by 32 cm", self.say())
        self.assertEqual(page.evaluate("[FDIP.getSettings().unit, FDIP.getSettings().shape, FDIP.getUnit()]"), ["circle", "rectangle", "cm"], "only how sizes are shown has changed")
        page.click("#boardCopy")
        page.click("#boardKind-unit")
        page.click("#boardTool-shapes")
        page.click("#boardStart-t")
        self.assertIn("The border you drew is used with it", self.say())
        page.click("#boardTurnRight")
        page.click("#boardKind-border")
        self.assertIn("drawn units", self.say())
        self.assertEqual(page.inner_text("#boardUse"), "Use this border and the unit")
        page.click("#boardUse")
        s = page.evaluate("FDIP.getSettings()")
        self.assertEqual([s["shape"], s["unit"], len(s["polygon"]), len(s["unitCorners"]), len(s["zones"])], ["custom", "custom", 4, 8, 1])
        self.assertGreater(s["zones"][0]["at"][1], 20, "it was below the middle before the border was mirrored")
        self.open()                                                        # a circle can be made a border, and closing changes nothing
        page.click("#boardLayer-0")
        page.click("#boardCopy")
        page.click("#boardLayer-border")
        page.click("#boardPaste")
        self.assertIn("48 corners", self.say())
        page.click("#boardWindow button:has-text('Close')")
        self.assertEqual(page.evaluate("FDIP.getSettings()"), s)
        self.go(solveModeSelect="fill", maxAttemptsNum=1)
        self.assertTrue(page.evaluate("FDIP.kernel.checkLayout(FDIP.blueprint.get()).ok"))
        self.assertEqual(self.errors, [])

    def test_a_maker_can_go_and_another_can_stand_beside_it(self):
        page = self.page
        page.evaluate("""() => FDIP.registerBorderMaker({ id: 'mine', apiVersion: 1, name: 'Triangle', open: desk => { window.bad = null; try { desk.use([[0, 0], [9, 9], [9, 0], [0, 9]]); } catch (e) { window.bad = e.code; } desk.use([[0, 0], [90, 0], [0, 90]]); } })""")
        self.assertEqual(page.locator(".border-maker").all_inner_texts(), ["Draw your own", "Triangle"])
        page.click(".border-maker[data-maker=mine]")
        self.assertEqual(page.evaluate("[bad, FDIP.getSettings().polygon.length]"), ["CROSSING", 3])
        page.evaluate("() => unloadPlugin('drawing_board')")
        self.assertEqual(page.locator(".border-maker").all_inner_texts(), ["Triangle"])
        self.assertRaises(Exception, page.evaluate, "() => FDIP.registerBorderMaker({ id: 'mine', apiVersion: 1, name: 'x', open() {} })")
        self.go(maxAttemptsNum=1, innerRNum=8, targetNNum=5)
        self.assertEqual(page.evaluate("FDIP.kernel.summarizeRun(FDIP.blueprint.get()).units.placed"), 5)
        self.assertEqual(self.errors, [])

    def test_the_picture_beside_start(self):
        page = self.page
        says = lambda: (page.wait_for_timeout(60), page.inner_text("#askedWords"))[1]
        self.assertEqual(says(), "55 units, unit radius 16, circle of radius 160, Swirl.")
        page.evaluate(SET, ["innerRNum", 200])
        self.assertIn("Not even one unit fits", says())
        page.evaluate(SET, ["innerRNum", 20])
        page.evaluate(SET, ["shapeSelect", "custom"])
        self.assertEqual(says(), "Draw your border first.")
        page.click("#toggleRunBtn")
        page.click("#askActions button:has-text('Use a circle')")
        page.wait_for_function("history_.length === 1 && !running", timeout=90000)
        self.assertIn("circle of radius 160", says())
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in BoardPageTest.__dict__]:
    setattr(BoardPageTest, _name, None)

if __name__ == "__main__":
    unittest.main()
