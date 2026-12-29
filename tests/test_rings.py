# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The home screen shows what happens: circles that keep their size, an outer ring, a number for each ring, dragging, shapes, and the page "Edit"."""
import json
import unittest

from tests import test_run_history
from tests._kernel_test_util import has_node, run_node_script
from tests.test_shapes import module

PAIRS = r'''
  const R = PLAYCED_RINGS, small = [{ angle: -Math.PI / 2 }, { angle: -Math.PI / 6 }, { angle: Math.PI / 6 }], ids = n => Array.from({ length: n }, (_, i) => "c" + i);
  const all = p => [{ x: 0, y: 0, d: 1 }].concat(p.doors, p.small), nearest = list => { let m = 9; list.forEach((a, i) => list.slice(0, i).forEach(b => { m = Math.min(m, Math.hypot(a.x - b.x, a.y - b.y) - (a.d + b.d) / 2); })); return m; };
  const at = (n, per, room, out) => { const s = R.share(ids(n), out || [], per); return R.places({ inner: s.inner.length, outer: s.outer.length, per, room, small }); };
'''


@unittest.skipUnless(has_node(), "Node.js not installed")
class RingsTest(unittest.TestCase):
    def node(self, body):
        return run_node_script(module("fdip_rings.js", "RINGS") + module("fdip_picture.js", "PICTURE") + module("fdip_house.js", "HOUSE") + PAIRS + body)

    def test_nothing_ever_overlaps(self):
        self.node(r'''
          for (const room of [{ w: 7.4, h: 4 }, { w: 2.3, h: 4.2 }, { w: 4, h: 4 }, { w: 12, h: 5 }]) for (const per of [0, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]) for (let n = 0; n <= R.MOST; n++) {
            const p = at(n, per, room); assert.strictEqual(p.doors.length, n); assert.strictEqual(p.small.length, 3); assert(nearest(all(p)) > 0.03, JSON.stringify({ room, per, n, gap: nearest(all(p)) }));
            for (const c of all(p)) assert(c.x - c.d / 2 >= p.box.x[0] - 1e-9 && c.x + c.d / 2 <= p.box.x[1] + 1e-9 && c.y - c.d / 2 >= p.box.y[0] - 1e-9 && c.y + c.d / 2 <= p.box.y[1] + 1e-9, "the box holds them all");
          }''')

    def test_they_keep_their_size_and_a_new_one_goes_outside(self):
        self.node(r'''
          const wide = { w: 7.4, h: 4 };      // a window of 1280 by 800
          for (let n = 1; n <= R.MOST; n++) { const p = at(n, 0, wide); assert(p.doors.every(c => c.d === 1), "the size stays"); assert.strictEqual(p.doors.filter(c => c.ring === 1).length, Math.min(6, n)); if (n <= 16) assert(p.box.x[1] - p.box.x[0] <= 7.4 && p.box.y[1] - p.box.y[0] <= 4, n + " circles have room without getting smaller"); }
          for (let n = 6; n < R.MOST; n++) { const a = at(n, 0, wide), b = at(n + 1, 0, wide); assert.deepStrictEqual(b.doors.slice(0, n), a.doors, "nobody moves when one is added outside"); }
          const four = at(10, 0, wide).doors.slice(6); assert(Math.abs(four.reduce((s, c) => s + c.x, 0)) < 1e-9 && four.every(c => Math.abs(c.y) < 1), "left and right by turns, where a wide window has room");
          const tall = at(8, 0, { w: 2.3, h: 4.2 }).doors.slice(6); assert(tall.every(c => Math.abs(c.y) > 1.4), "a phone has room above and below: " + JSON.stringify(tall));''')

    def test_so_many_on_a_ring_and_the_size_follows(self):
        self.node(r'''
          const room = { w: 7.4, h: 4 }, seen = p => p.doors[0].d * Math.min(1, room.w / (p.box.x[1] - p.box.x[0]), room.h / (p.box.y[1] - p.box.y[0]));
          for (let per = R.LEAST_PER; per <= R.MOST_PER; per++) { const n = Math.min(R.MOST, 2 * per), p = at(n, per, room), rings = p.doors.map(c => c.ring), one = p.doors[0].d; assert.strictEqual(rings.filter(r => r === 1).length, Math.min(per, n)); assert.strictEqual(rings.filter(r => r === 2).length, n - per); assert(p.doors.every(c => c.d === one), "one size for all"); assert(one <= 1); const far = p.doors.map(c => Math.hypot(c.x, c.y)); assert(Math.max(...far.slice(0, per)) < Math.min(...far.slice(per)), "the second ring lies outside the first"); }
          assert(seen(at(12, 12, room)) > 0.6, "twelve on a ring can still be read"); assert(seen(at(12, 12, room)) < seen(at(8, 8, room)));
          for (const bad of [0, 2, 13, 6.5, "8", null, NaN]) assert.strictEqual(R.readPer(bad), 0);''')

    def test_a_circle_is_put_down_where_the_hand_is(self):
        self.node(r'''
          const o = { per: 0, room: { w: 7.4, h: 4 } }, six = ids(6), p = at(6, 0, o.room).doors, put = (id, to, list = six, out = []) => R.moved(list, out, id, to, o);
          six.forEach((id, i) => p.forEach((spot, k) => { const now = put(id, spot); assert.strictEqual(now.ids[k], id); assert.deepStrictEqual(now.ids.filter(x => x !== id), six.filter(x => x !== id), "the others keep their order"); assert.deepStrictEqual(now.outside, []); }));
          assert.deepStrictEqual(put("c0", { x: 3, y: 0 }), { ids: ["c1", "c2", "c3", "c4", "c5", "c0"], outside: ["c0"] }, "far out it stays outside, although the ring has room");
          assert.deepStrictEqual(put("c5", { x: -0.5, y: -0.9 }, six, ["c5"]), { ids: ["c5", "c0", "c1", "c2", "c3", "c4"], outside: [] }, "and it comes back");
          const seven = put("c6", p[2], ids(7)); assert.deepStrictEqual([seven.ids, seven.outside], [["c0", "c1", "c6", "c2", "c3", "c4", "c5"], []]); assert.deepStrictEqual(R.share(seven.ids, seven.outside, 0).outer, ["c5"], "when the ring is full the last one moves out");
          const eight = Object.assign({}, o, { per: 8 }), spots = R.places({ inner: 8, outer: 0, per: 8, room: o.room }).doors; assert.strictEqual(R.moved(ids(8), [], "c0", spots[5], eight).ids[5], "c0");''')

    def test_only_what_is_known_is_kept_and_a_drawing_becomes_a_shape(self):
        self.node(r'''
          const H = PLAYCED_HOUSE, plain = { per: 0, form: "circle", outline: null, called: "", calm: false, back: null, roomView: "picker", helpAt: "edge-top" }; for (const bad of [null, 3, "x", [], { per: 99, form: "toString", outline: [[1, 2]], calm: 1, roomView: "nope", helpAt: "nowhere" }, { form: "own" }, { form: "own", outline: [[0, 0], [9, 0], [0, 1]] }]) assert.deepStrictEqual(H.read(bad), plain, JSON.stringify(bad));
          const out = H.outlineOf([[10, 10], [30, 10], [30, 50]]); assert(out.every(c => Math.hypot(...c) <= 1.0001)); assert(out[2][1] < 0, "up in a drawing is up on the screen"); assert.deepStrictEqual(H.read({ per: 8, form: "own", outline: out, called: "Wedge", calm: true, roomView: "bubbles", helpAt: "bar" }), { per: 8, form: "own", outline: out, called: "Wedge", calm: true, back: null, roomView: "bubbles", helpAt: "bar" });
          assert.strictEqual(H.read({ helpAt: "corner" }).helpAt, "corner"); assert.strictEqual(H.read({ helpAt: "edge-bottom" }).helpAt, "edge-bottom"); assert.strictEqual(H.read({ roomView: "picker" }).roomView, "picker");
          for (const bad of [null, [], [[0, 0], [1, 1]], [[0, 0], [0, 0], [0, 0]], [[0, 0], [1, "2"], [3, 3]], [[0, 0], [1, NaN], [3, 3]]]) assert.strictEqual(H.outlineOf(bad), null); const many = Array.from({ length: 1000 }, (_, i) => [Math.cos(i / 1000 * 6.28), Math.sin(i / 1000 * 6.28)]); assert(H.outlineOf(many).length < 300 && H.read({ form: "own", outline: H.outlineOf(many) }).form === "own");
          assert(H.roomIn(H.FORMS.hexagon.corners) > 0.8 && H.roomIn(H.FORMS.triangle.corners) < 0.55); Object.values(H.FORMS).forEach(f => (f.corners || []).forEach(c => assert(Math.abs(Math.hypot(...c) - 1) < 1e-9)));''')

    def test_module_circle_validation(self):
        self.node(r'''
          const H = PLAYCED_HOUSE;
          assert.deepStrictEqual(H.MODULE_KINDS, ["room", "mode", "saved", "project", "adjuster"]);
          assert.strictEqual(H.readModule(null), null);
          assert.strictEqual(H.readModule({ name: "   " }), null);
          const clean = H.readModule({
            id: "mod-kit",
            name: "My Kit",
            says: "Tools & files",
            items: [
              { kind: "room", target: "studio", label: "Studio" },
              { kind: "mode", target: "art", label: "Art" },
              { kind: "saved", target: "../secret.json", label: "Evil" },
              { kind: "saved", target: "/etc/passwd", label: "EvilAbs" },
              { kind: "badkind", target: "x", label: "Nope" },
              { kind: "adjuster", target: "builtin/bar.look", label: "Look" },
              ...Array.from({ length: 15 }, (_, i) => ({ kind: "mode", target: "art", label: "Extra " + i })),
            ],
          });
          assert.strictEqual(clean.id, "mod-kit");
          assert.strictEqual(clean.items.length, 12, "capped at 12 items");
          assert(clean.items.every(i => !i.target.includes("..") && !i.target.startsWith("/") && i.kind !== "badkind"));
          const deduped = H.readModules([clean, Object.assign({}, clean, { name: "Dup" }), { name: "" }]);
          assert.strictEqual(deduped.length, 1);
          const exp = H.exportModule(clean);
          assert.strictEqual(exp.kind, "playced.module");
          assert.strictEqual(exp.schemaVersion, 1);
          assert.strictEqual(exp.items.length, 12);''')


class LivingHomeTest(test_run_history.HistoryPageTest):
    def setUp(self):
        super().setUp()
        self.root = self.page.url.rstrip("/")
        self.page.goto(self.root + "/home")
        self.page.wait_for_selector("#flower.open")
        self.page.wait_for_timeout(500)

    def circles(self):
        return self.page.evaluate("() => [...document.querySelectorAll('#bloom .petal[data-room]:not(#seed)')].map(e => e.dataset.room)")

    def kept(self, key):
        return self.page.evaluate("k => JSON.parse(localStorage.getItem('playced_home_v1'))[k]", key)

    def middle(self, where):
        r = self.page.locator(where).bounding_box()
        return r["x"] + r["width"] / 2, r["y"] + r["height"] / 2

    def carry(self, room, to, drop=True):
        mouse, (x, y) = self.page.mouse, self.middle('.petal[data-room="%s"]' % room)
        mouse.move(x, y)
        mouse.down()
        mouse.move(x + 12, y + 9, steps=3)
        mouse.move(*to, steps=10)
        if drop:
            mouse.up()
            self.page.wait_for_timeout(450)

    def test_a_circle_can_be_taken_anywhere(self):
        page = self.page
        start, (mx, my) = self.circles(), self.middle("#seed")
        self.carry("studio", self.middle('.petal[data-room="playground"]'))
        self.assertEqual(self.circles(), ["placer", "calculator", "reports", "playground", "studio", "textbook", "classroom"])
        self.assertEqual(page.locator(".pane").count(), 0, "the end of a drag is no press")
        self.carry("placer", (mx + 330, my + 40))
        self.assertEqual((self.circles()[-1], self.kept("outside")), ("placer", ["placer"]), "far out it stays on the outer ring")
        self.carry("calculator", (mx - 300, my), drop=False)
        page.keyboard.press("Escape")
        page.mouse.up()
        page.wait_for_timeout(400)
        self.assertEqual((self.kept("outside"), page.locator(".held").count()), (["placer"], 0), "Esc puts it back")
        self.carry("classroom", self.middle("#moreGo"))
        self.assertNotIn("classroom", self.circles())
        page.click("#sayGo")
        self.assertIn("classroom", self.circles())
        page.reload()
        page.wait_for_selector("#flower.open")
        self.assertEqual((sorted(self.circles()), self.circles()[-1]), (sorted(start), "placer"), "it is remembered")
        page.wait_for_timeout(400)
        page.click('.petal[data-room="calculator"]')
        page.wait_for_selector('[data-pane="calculator"]')
        self.assertEqual(self.errors, [])

    def test_you_see_what_you_add(self):
        page = self.page
        size = lambda: page.evaluate("() => Math.round(document.getElementById('seed').offsetWidth)")
        before = size()
        page.click("#moreGo")
        page.wait_for_timeout(400)
        page.click("[data-tool=draw] .put")
        self.assertIn("arrived", page.get_attribute('.petal[data-room="draw"]', "class"), "it is lit for a moment")
        page.wait_for_timeout(450)
        circle, tools = page.locator('.petal[data-room="draw"]').bounding_box(), page.locator("#tools").bounding_box()
        self.assertLess(circle["x"] + circle["width"], tools["x"], "beside the list, not behind it")
        for tool in ("plugins", "body", "card"):
            page.click("[data-tool=%s] .put" % tool)
        page.click("#toolsShut")
        page.wait_for_timeout(500)
        self.assertEqual((len(self.circles()), size()), (11, before), "eleven circles, and none got smaller")
        page.wait_for_function("() => !document.querySelector('.petal.arrived')", timeout=5000)
        for _ in range(3):
            for w, h in ((1280, 800), (390, 844), (820, 1180)):
                page.set_viewport_size({"width": w, "height": h})
                page.wait_for_timeout(500)
                hit = page.evaluate("""() => { const b = [...document.querySelectorAll('#bloom .petal')].filter(e => e.offsetWidth).map(e => { const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2, r.width / 2]; }), out = [];
                  b.forEach((p, i) => { if (p[0] - p[2] < -1 || p[0] + p[2] > innerWidth + 1 || p[1] - p[2] < -1 || p[1] + p[2] > innerHeight + 1) out.push(['outside', i]); b.slice(0, i).forEach((q, k) => { if (Math.hypot(p[0] - q[0], p[1] - q[1]) < p[2] + q[2] - 1) out.push([i, k]); }); }); return out; }""")
                self.assertEqual(hit, [], (w, h, "everything is in the window and nothing overlaps"))
        self.assertEqual(self.errors, [])

    def test_the_page_edit_does_the_same_with_buttons(self):
        page = self.page
        page.click("#houseGo")
        page.wait_for_selector("#houseList")
        self.assertEqual(page.evaluate("document.activeElement.id"), "houseShut")
        page.click("#house-down-placer")
        self.assertEqual((self.circles()[:2], page.evaluate("document.activeElement.id")), (["calculator", "placer"], "house-down-placer"), "the keyboard stays where it was")
        page.click("#house-out-textbook")
        self.assertEqual((self.circles()[-1], self.kept("outside"), page.get_attribute("#house-out-textbook", "aria-pressed")), ("textbook", ["textbook"], "true"))
        page.click("#house-up-textbook")
        self.assertEqual((self.circles()[-1], self.kept("outside")), ("classroom", ["classroom"]), "two that change places also change rings")
        page.check("#houseSet")
        page.fill("#housePer", "10")
        page.press("#housePer", "Tab")
        self.assertEqual(self.kept("house")["per"], 10)
        page.fill("#housePer", "99")
        page.press("#housePer", "Tab")
        self.assertEqual((page.input_value("#housePer"), self.kept("house")["per"]), ("12", 12), "it says what it can do")
        page.check("#houseKeep")
        page.click("#houseForm-hexagon")
        self.assertEqual(page.locator("#bloom .petal.form polygon").count(), 7)
        page.click("#houseForm-triangle")
        self.assertFalse(page.is_visible('.petal[data-room="studio"] small'), "a triangle has room for a name")
        self.assertIn("Choose", page.inner_text("#houseOwn"), "the ready-made label has corners")
        page.check("#houseCalm")
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.petal')).transitionDuration"), "0s")
        page.click("#house-off-studio")
        self.assertNotIn("studio", self.circles())
        page.click("#houseReset")
        self.assertEqual((self.circles(), self.kept("house")["form"], self.kept("outside")), (["placer", "calculator", "studio", "reports", "playground", "textbook", "classroom"], "circle", []))
        page.click("#sayGo")
        self.assertEqual((self.kept("house")["form"], "studio" in self.circles()), ("triangle", False), "and that can be taken back too")
        page.keyboard.press("Escape")
        self.assertTrue(page.is_hidden("#house"))
        self.assertEqual(page.evaluate("document.activeElement.id"), "houseGo")
        self.assertEqual(self.errors, [])

    def test_a_shape_somebody_drew(self):
        page = self.page
        thing = {"kind": "fdip.thing", "schemaVersion": 1, "what": "container", "name": "My boat", "settings": {"shape": "custom", "polygon": [[-90, -20], [90, -20], [60, 40], [-60, 40]]}}
        page.set_input_files("#bring", files=[{"name": "boat.json", "mimeType": "application/json", "buffer": json.dumps(thing).encode()}])
        page.wait_for_function("() => /Kept in the basket/.test(document.getElementById('say').textContent)")
        page.click("#moreGo")
        page.click("[data-tool=house] .go")
        page.select_option("#houseOwn", label="My boat")
        self.assertEqual((self.kept("house")["form"], self.kept("house")["called"]), ("own", "My boat"))
        self.assertEqual(len(page.get_attribute('.petal[data-room="placer"] polygon', "points").split()), 4)
        page.reload()
        page.wait_for_selector("#flower.open")
        self.assertEqual(page.locator("#bloom .petal.form").count(), 7, "it stays")
        self.assertEqual(self.errors, [])

    def test_less_movement_is_obeyed(self):
        page = self.page
        page.emulate_media(reduced_motion="reduce")
        page.reload()
        page.wait_for_selector("#flower.open")
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.petal')).transitionDuration"), "0s")
        self.assertLessEqual(max(float(t.strip()[:-1]) for t in page.evaluate("() => { document.documentElement.classList.remove('calm'); const s = [...document.styleSheets[0].cssRules].find(r => r.selectorText === '.petal'); return s.style.transitionDuration; }").split(",")), 0.34, "no movement takes longer than a third of a second")


for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in LivingHomeTest.__dict__]:
    setattr(LivingHomeTest, _name, None)


if __name__ == "__main__":
    unittest.main()
