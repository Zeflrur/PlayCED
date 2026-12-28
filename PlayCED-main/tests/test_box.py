# SPDX-License-Identifier: AGPL-3.0-or-later
"""Different things in one packing box (contract 41): every layout against a check written apart from the engine, exact fits, the
squares of foam against counting points, and the page from the list of things to the files and back."""
import json
import re
import unittest

from tests import test_news
from tests._kernel_test_util import has_node, run_node_script
from tests.test_shapes import module

KIT = r"""
const H = PLAYCED_SHAPES(K); H.register(); const B = PLAYCED_BOX(K, H), prep = raw => { const it = B.prepare(raw); let r = it.next(); while (!r.done) r = it.next(); return r.value; };
const solve = async raw => { const p = prep(raw); if (!p.request) return { p }; const run = await K.runPipeline(Object.assign(p.request, { background: true })).result; return { p, bp: run.blueprint, s: B.fits(run.blueprint) }; };
let seed = 5; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647, blob = n => Array.from({ length: n }, (_, i) => { const a = (i + rnd() * 0.7) / n * 2 * Math.PI, s = 50 * (0.35 + 0.65 * rnd()); return [s * Math.cos(a), s * Math.sin(a)]; });
// Written apart from the engine and from fdip_box.js. A thing is its corners and a rounding; distances are from line to line.
const bare = t => t.shape === "circle" ? { v: [[0, 0]], r: t.w / 2 } : t.shape === "many" ? { v: Array.from({ length: t.sides }, (_, i) => { const a = -Math.PI / 2 + Math.PI / t.sides + i * 2 * Math.PI / t.sides; return [t.w / 2 * Math.cos(a), t.w / 2 * Math.sin(a)]; }), r: 0 } : t.shape === "drawn" ? { v: t.corners, r: 0 } : { v: [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(p => [p[0] * (t.w / 2 - t.round), p[1] * (t.d / 2 - t.round)]), r: t.round };
const lies = ({ u, k }, q) => { const b = bare(q.items[k]), a = u.orientation ? u.orientation[0] : 0; return { v: b.v.map(p => [u.coords[0] + p[0] * Math.cos(a) - p[1] * Math.sin(a), u.coords[1] + p[0] * Math.sin(a) + p[1] * Math.cos(a)]), r: b.r, room: q.items[k].room, at: u.coords }; };
const toLine = (p, a, b) => { const x = b[0] - a[0], y = b[1] - a[1], l = x * x + y * y, t = l ? Math.max(0, Math.min(1, ((p[0] - a[0]) * x + (p[1] - a[1]) * y) / l)) : 0; return Math.hypot(p[0] - a[0] - t * x, p[1] - a[1] - t * y); }, ring = v => v.map((a, i) => [a, v[(i + 1) % v.length]]);
const inside = (p, v) => { let on = false; ring(v).forEach(([a, b]) => { if ((a[1] > p[1]) !== (b[1] > p[1]) && p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]) on = !on; }); return on; }, toRing = (p, v) => Math.min(...ring(v).map(([a, b]) => toLine(p, a, b)));
// They overlap when a point of one lies deeper than rounding in the other: its corners, points along its lines, and its middle.
const dots = A => ring(A.v).flatMap(([a, b]) => Array.from({ length: 60 }, (_, i) => [a[0] + (b[0] - a[0]) * i / 60, a[1] + (b[1] - a[1]) * i / 60])).concat(inside(A.at, A.v) ? [A.at] : []), deep = (A, C) => dots(A).some(p => inside(p, C.v) && toRing(p, C.v) > 1e-5);
const apart = (A, C) => deep(A, C) || deep(C, A) ? -1 : Math.min(...A.v.map(p => toRing(p, C.v)), ...C.v.map(p => toRing(p, A.v))) - A.r - C.r;
// How far the layout is from being wrong; not below 0 when all is well.
const worst = s => { const all = s.units.map(u => lies(u, s.q)); let m = Infinity; all.forEach((A, i) => { A.v.forEach(p => { m = Math.min(m, s.size[0] / 2 - Math.abs(p[0]) - A.r - A.room - s.q.edge, s.size[1] / 2 - Math.abs(p[1]) - A.r - A.room - s.q.edge); }); for (let j = 0; j < i; j++) m = Math.min(m, apart(A, all[j]) - A.room - all[j].room - s.q.gap); }); return m; };
const some = k => { const items = Array.from({ length: 1 + Math.floor(rnd() * 4) }, () => { const shape = ["box", "circle", "many", "drawn"][Math.floor(rnd() * 4)]; return { shape, w: 20 + rnd() * 100, d: 20 + rnd() * 80, round: rnd() < 0.5 ? 0 : 5, sides: 3 + Math.floor(rnd() * 6), corners: shape === "drawn" ? blob(4 + Math.floor(rnd() * 8)) : undefined, amount: 1 + Math.floor(rnd() * 5), fill: rnd() < 0.15, room: rnd() < 0.5 ? 0 : rnd() * 6, turn: ["quarter", "any", "no"][Math.floor(rnd() * 3)] }; });
  return B.clean({ goal: rnd() < 0.5 ? "fit" : "smallest", grow: rnd() < 0.5 ? "both" : "depth", width: 250 + rnd() * 300, depth: 200 + rnd() * 300, around: ["none", "squares", "cut"][k % 3], square: 8 + rnd() * 8, gap: rnd() < 0.3 ? 0 : rnd() * 15, edge: rnd() < 0.3 ? 0 : rnd() * 20, share: rnd() < 0.5 ? "even" : "whole", attempts: 20, items, seed: k }); };
"""


@unittest.skipUnless(has_node(), "Node.js not installed")
class BoxTest(unittest.TestCase):
    def node(self, body, payload=None):
        return run_node_script(module("fdip_shapes.js", "SHAPES") + module("fdip_cut.js", "CUT") + module("fdip_box.js", "BOX") + KIT + "(async () => {" + body + "})().catch(e => { console.error(e); process.exit(1); });", payload)

    def test_every_layout_holds_whatever_is_asked(self):
        self.node(r"""
          let asked = 0; for (let k = 0; k < 150; k++) {
            const q = some(k); if (B.lacking(q).length) continue; const { p, bp, s } = await solve(q), at = k + " " + q.around + " " + q.goal; if (!bp) { assert(q.goal === "fit", at); continue; } asked++;
            assert(s, at + ": a run says what it holds"); assert.strictEqual(bp.skipped.length, 0, at + ": the engine took every place"); assert(K.checkLayout(bp).ok, at); assert(worst(s) > -2e-5, at + " is wrong by " + worst(s)); if (s.grid) assert(s.grid.ok, at + ": squares");
            assert.deepStrictEqual(s.missing, p.missing); if (q.goal === "smallest") assert(s.missing.every(n => n === 0), at); if (s.never) assert(s.missing.some(Boolean), at + ": what is proven impossible did not happen");
            assert.deepStrictEqual(B.fits(JSON.parse(K.exportBlueprint(bp))).counts, s.counts, at + ": the same from a file");
          } assert(asked > 130);""")

    def test_what_fits_exactly_is_found(self):
        self.node(r"""
          const bare_ = { around: "none", gap: 0, edge: 0 }; for (const [n, w, d, W, D] of [[10, 20, 10, 50, 40], [24, 30, 20, 120, 120], [12, 40, 30, 120, 120], [1, 30, 20, 20, 30]]) { const { p, s } = await solve(Object.assign({ goal: "fit", share: "whole", width: W, depth: D, items: [{ shape: "box", w, d, amount: n, room: 0 }] }, bare_)); assert.deepStrictEqual(p.missing, [0], n + " of " + w + " by " + d); assert(Math.abs(s.share - n * w * d / W / D) < 1e-9); }
          // Two rows of circles, the upper one in the hollows: 2 + the square root of 3 times the radius twice.
          const { s } = await solve(Object.assign({ goal: "smallest", grow: "depth", width: 10, items: [{ shape: "circle", w: 2, amount: 9, room: 0 }] }, bare_)); assert(s.size[1] < 2 + Math.sqrt(3) + 1e-6, String(s.size[1]));
          // One more than there is room for: the rest is packed, and the page can say that no layout holds them all.
          const more = await solve(Object.assign({ goal: "fit", width: 50, depth: 40, items: [{ shape: "box", w: 20, d: 10, amount: 11, room: 0 }] }, bare_)); assert.deepStrictEqual(more.s.missing, [1]); assert.strictEqual(more.s.never, true);
          // What has no number fills the rest, the larger kind first, and takes no place from the others.
          const fill = await solve(Object.assign({ goal: "fit", width: 300, depth: 200, items: [{ shape: "box", w: 80, d: 60, amount: 3, room: 0 }, { shape: "circle", w: 6, fill: true, room: 0 }, { shape: "circle", w: 15, fill: true, room: 0 }] }, bare_)); assert.strictEqual(fill.s.counts[0], 3); assert(fill.s.counts[2] > 150, String(fill.s.counts)); assert(worst(fill.s) > -2e-5);""")

    def test_foam_and_room(self):
        self.node(r"""
          // Room that is left over is shared out: more than asked, on every side.
          const even = await solve({ around: "cut" }), whole = await solve({ around: "cut", share: "whole" }); assert(even.s.least > 28 && even.s.wall > 30, even.s.least + " " + even.s.wall); assert(whole.s.least < 21);
          // The squares: exactly those that a thing with its room covers a part of, against counting points.
          for (const k of [1, 4, 7, 10, 13]) { const q = Object.assign(some(k), { goal: "smallest" }), { s } = await solve(q), n = s.grid; if (!s) continue; s.units.forEach((u, i) => { const A = lies(u, s.q), own = new Set(n.holes[i].map(String)); for (let j = 0; j < 4000; j++) { const x = Math.floor(rnd() * n.nx), y = Math.floor(rnd() * n.ny), p = [n.ox + (x + rnd()) * n.s, n.oy + (y + rnd()) * n.s], d = (inside(p, A.v) ? 0 : toRing(p, A.v)) - A.r - A.room; if (d < -1e-3) assert(own.has(x + "," + y), "a square that a thing needs stays in"); } }); }
          // A thing that is moved by hand in the file is noticed, and so is another question.
          const text = K.exportBlueprint(even.bp), odd = f => { const o = JSON.parse(text); f(o); return B.fits(o); }; assert(odd(() => {})); assert.strictEqual(odd(o => { o.finalUnits[0].coords[0] += 1; }), null); assert.strictEqual(odd(o => { o.config.legacy.box.question.items[0].w = 5; }), null); assert.strictEqual(odd(o => { o.config.tolerance = 0; }), null); assert.strictEqual(odd(o => { delete o.config.legacy.box; }), null); assert.strictEqual(B.fits(null), null);
          // The same question gives the same layout.
          const twice = await solve({ around: "cut" }); assert.deepStrictEqual(twice.p.request.config.legacy.box.places, even.p.request.config.legacy.box.places);""")

    def test_shapes_that_grow_all_around(self):
        """Since 0.8.2.0 a polygon may have room added all around; its area and distances against counting points and lines."""
        self.node(r"""
          for (let k = 0; k < 24; k++) { const t = B.cleanItem({ shape: k % 3 ? "drawn" : "many", sides: 3 + k % 5, w: 60, d: 50, corners: k % 3 === 1 ? [[0, 0], [60, 0], [60, 20], [20, 20], [20, 50], [0, 50]] : blob(5) }), room = 0.5 + rnd() * 2, f = B.spec(t, room), u = H.geometry.canonicalize({ id: 0, coords: [0, 0], orientation: null, shape: f.shape, params: f.params }); assert.strictEqual(H.geometry.validateUnit(u).length, 0);
            const b = bare(t).v, N = 300, box = H.geometry.bounds(u, 0), w = box.max[0] - box.min[0], h = box.max[1] - box.min[1]; let c = 0; for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) { const p = [box.min[0] + (i + 0.5) / N * w, box.min[1] + (j + 0.5) / N * h]; if (inside(p, b) || toRing(p, b) < room) c++; } assert(Math.abs(c / N / N * w * h / H.geometry.measure(u) - 1) < 0.01, "area " + k + " " + c / N / N * w * h + " " + H.geometry.measure(u)); }""")

    def test_questions_that_cannot_be_asked(self):
        self.node(r"""
          const keys = raw => B.lacking(Object.assign(B.clean({}), raw)).map(x => (x.item === undefined ? "" : x.item + " ") + x.key); assert.deepStrictEqual(keys({}), []); assert.deepStrictEqual(keys({ items: [] }), ["items"]); assert.deepStrictEqual(keys({ width: null }), ["width"]); assert.deepStrictEqual(keys({ width: 50 }), ["width"]); assert.deepStrictEqual(keys({ square: 0.5 }), ["square"]);
          assert.deepStrictEqual(keys({ goal: "smallest", items: [B.cleanItem({ fill: true })] }), ["items"]); assert.deepStrictEqual(keys({ items: [Object.assign(B.cleanItem({}), { round: 40, w: null })] }), ["0 w"]); assert.deepStrictEqual(keys({ goal: "smallest", grow: "depth", width: 60, around: "none" }), ["width"]);
          for (const v of [null, [[0, 0], [1, 1]], [[0, 0], [10, 10], [10, 0], [0, 10]], [[0, 0], [5, 0], [10, 0]], [[0, 0], [10, 0], [5, 0], [5, 9]], Array(70).fill([0, 1]), [[0, 0], [1, NaN], [2, 2]]]) assert.strictEqual(B.goodCorners(v), null, JSON.stringify(v)); assert(B.goodCorners([[0, 0], [10, 0], [10, 10], [0, 10]]));
          const odd = B.clean({ goal: "x", around: "toString", width: Infinity, items: [{ shape: "drawn", corners: "no", name: 5, amount: 1e9 }], extra: 1 }); assert(!("extra" in odd)); assert.strictEqual(odd.items[0].shape, "box"); assert.strictEqual(odd.items[0].amount, 1); assert.deepStrictEqual(B.clean(odd), odd, "clean twice is clean once");""")


class BoxPageTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))
    setUp, tearDown = test_news.NewsPageTest.setUp, test_news.NewsPageTest.tearDown

    def pack(self, starts):
        self.page.click("#go")
        self.page.wait_for_function("t => !document.getElementById('go').classList.contains('busy') && document.getElementById('headline').textContent.startsWith(t)", arg=starts, timeout=60000)

    def saved(self, button):
        with self.page.expect_download() as got:
            self.page.click(button)
        return got.value.path().read_text(encoding="utf-8")

    def test_from_the_list_to_the_files_and_back(self):
        page = self.page
        page.goto(self.root + "/box")
        page.wait_for_function("document.getElementById('headline').textContent === 'All 6 fit'", timeout=60000)
        self.assertIn("No overlaps, all inside", page.inner_text("#verdict"))
        self.assertRegex(page.inner_text("#asked"), r"Pull out \d+ squares of 1,200\.")
        sheet = self.saved("#saveSheet")
        self.assertIn('width="400mm" height="300mm"', sheet)
        self.assertEqual(sheet.count("<rect ") - 2, int(re.search(r"Pull out (\d+)", page.inner_text("#asked")).group(1)))
        # An own shape, drawn: start from a triangle, move nothing, use it. Then two of it.
        page.click("[data-add=drawn]")
        page.select_option("#padStart", "triangle")
        page.click("#padClear")
        self.assertTrue(page.is_disabled("#padDone"))
        pad = page.locator("#pad").bounding_box()
        dot = lambda x, y: page.mouse.click(pad["x"] + pad["width"] * x / 20, pad["y"] + pad["height"] * (20 - y) / 20)
        for x, y in ((2, 2), (14, 2), (14, 8), (2, 2)):
            dot(x, y)
        page.click("#padDone")
        self.assertEqual((page.input_value("#s-3-w"), page.input_value("#s-3-d")), ("60", "30"))
        page.fill("#s-3-amount", "2")
        page.fill("#s-3-name", "Wedge")
        page.fill("#s-3-high", "40")
        page.select_option("#s-around", "cut")
        self.pack("All 8 fit")
        self.assertIn("has to be 90 mm high inside", page.inner_text("#facts"))
        self.assertIn("2 × Wedge", page.inner_text("#list"))
        rows = self.saved("#savePlaces").strip().split("\n")
        self.assertEqual((len(rows), rows[0].strip()), (9, "Mark,Thing,From the left (mm),From the front (mm),Turned (degrees)"))
        for button, sign in (("#saveSvg", 'id="FILLERS"'), ("#saveDxf", "AC1009")):
            text = self.saved(button)
            self.assertTrue(sign in text or 'id="UNITS"' in text)
        page.fill("#kerf", "")
        page.click("#saveSvg")
        self.assertIn("how wide the cut is", page.inner_text("#say"))
        run = self.saved("#saveRun")
        page.click("input[value=smallest]")
        self.pack("A box of ")
        page.set_input_files("#runFile", files=[{"name": "run.json", "mimeType": "application/json", "buffer": run.encode()}])
        page.wait_for_function("document.getElementById('say').textContent.startsWith('Opened')")
        self.assertEqual(page.inner_text("#headline"), "All 8 fit")
        moved = json.loads(run)
        moved["finalUnits"][0]["coords"] = [0, 0]
        page.set_input_files("#runFile", files=[{"name": "run.json", "mimeType": "application/json", "buffer": json.dumps(moved).encode()}])
        page.wait_for_function("document.getElementById('say').textContent.includes('changed since')")
        page.goto(self.root + "/")
        page.wait_for_function("() => fetchAndLoadPlugins.done")
        page.evaluate("text => openRunFile(new File([text], 'box.json'))", run)
        page.wait_for_function("document.body.innerText.includes('Open it in Packing box')")
        self.assertEqual(self.errors, [])

    def test_wrong_values_are_named_and_other_rooms_can_give(self):
        page = self.page
        page.goto(self.root + "/box")
        page.wait_for_function("document.getElementById('headline').textContent === 'All 6 fit'", timeout=60000)
        page.select_option("#unit", "in")
        page.click("[data-item='1'] summary")
        page.fill("#s-1-w", "")
        page.click("[data-item='0'] summary")
        page.click("#go")
        self.assertEqual(page.inner_text("#s-1-w-lack"), "A number is needed here.")
        page.fill("#s-1-w", "2")
        page.fill("#s-1-amount", "500")
        self.pack("")
        self.assertRegex(page.inner_text("#headline"), r"^\d+ of 503 fit$")
        self.assertIn("That is proven", page.inner_text("#facts"))
        thing = {"kind": "fdip.thing", "schemaVersion": 1, "what": "unit", "name": "US quarter", "settings": {"length": "mm", "unit": "circle", "r0": 12.13}}
        drop = "t => { const d = new DataTransfer(); d.setData(PLAYCED_THINGS.TYPE, JSON.stringify(t)); document.querySelector('form').dispatchEvent(new DragEvent('drop', { dataTransfer: d, bubbles: true, cancelable: true })); }"
        page.evaluate(drop, thing)
        self.assertIn("US quarter", page.inner_text("#things"))
        page.evaluate(drop, {"kind": "fdip.thing", "schemaVersion": 1, "what": "container", "name": "A4 sheet", "settings": {"length": "mm", "shape": "rectangle", "width": 297, "height": 210}})
        self.assertAlmostEqual(float(page.input_value("#s-width")), 297 / 25.4, 3)
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
