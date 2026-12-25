# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Areas to keep free: no unit is ever in one, whatever the goal or placement, and every number, file and screen knows about them."""
import os
import unittest

from tests import test_run_history
from tests._kernel_test_util import ROOT, has_node, run_node_script

SET = test_run_history.SET


def module(name, marker):
    with open(os.path.join(ROOT, "core", name), encoding="utf-8") as f:
        return f.read().split("// ==== %s BEGIN ====" % marker, 1)[1]


@unittest.skipUnless(has_node(), "Node.js not installed")
class ZonesTest(unittest.TestCase):
    def node(self, body):
        run_node_script(module("fdip_cut.js", "CUT") + module("fdip_limits.js", "LIMITS") + r'''
          const CUT = PLAYCED_CUT, LIMITS = PLAYCED_LIMITS(K, null), g = K.getGeometry("default_circle_geometry"); let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
          const blob = (cx, cy, R, n) => Array.from({ length: n }, (_, i) => { const a = (i + rnd() * 0.7) / n * 2 * Math.PI, s = R * (0.4 + 0.6 * rnd()); return [cx + s * Math.cos(a), cy + s * Math.sin(a)]; });
          const run = async s => (await K.runPipeline(K.requestFrom(Object.assign({ attempts: 1, maxSteps: 400 }, s))).result).blueprint, free = c => g.containers[c.kind].freeMeasure(c);
        (async () => {''' + body + '''})().catch(e => { console.error(e); process.exit(1); });''')

    def test_the_free_area_is_exact(self):
        self.node(r'''
          const disk = (R, ...holes) => ({ kind: "disk", dim: 2, params: { R }, inset: 0, holes }), round = (x, y, r) => ({ kind: "disk", params: { center: [x, y], R: r } }), drawn = (...v) => ({ kind: "polygon", params: { vertices: v } }), sq = { kind: "polygon", dim: 2, params: { R: 10, preset: "square" }, inset: 0 }, near = (a, b) => assert(Math.abs(a - b) < 1e-6 * Math.max(1, Math.abs(b)), a + " " + b), box = (x, y, w, h) => drawn([x, y], [x + w, y], [x + w, y + h], [x, y + h]);
          assert.strictEqual(free(disk(10, round(3, 0, 2), round(-3, 0, 1))), 0.5 * TAU * 100 - Math.PI * 5, "round ones that lie apart are added up as before");
          near(free(disk(10, round(0, 0, 4), round(0, 0, 4))), Math.PI * 84); near(free(disk(10, round(10, 0, 0.5), round(30, 0, 5))), Math.PI * 100 - (() => { const d = 10, r = 0.5, R = 10, a = r * r * Math.acos((d * d + r * r - R * R) / (2 * d * r)), b = R * R * Math.acos((d * d + R * R - r * r) / (2 * d * R)); return a + b - 0.5 * Math.sqrt((-d + r + R) * (d + r - R) * (d - r + R) * (d + r + R)); })());
          const with_ = (...holes) => free(Object.assign({}, sq, { holes })); near(with_(box(-10, -10, 5, 5)), 375); near(with_(box(-12, -12, 7, 7)), 375); near(with_(box(0, 0, 5, 5), box(5, 0, 5, 5)), 350); near(with_(box(0, 0, 5, 5), box(3, 0, 5, 5)), 360); near(with_(box(0, 0, 5, 5), box(0, 0, 5, 5)), 375); near(with_(box(-20, -20, 40, 40)), 0); near(with_(box(-10, -10, 20, 20)), 0); near(with_(round(0, 0, 10)), 400 - Math.PI * 100); near(with_(round(10, 10, 4)), 400 - Math.PI * 4); near(with_(round(0, 0, 2), box(-2, -2, 4, 4)), 384); near(with_(drawn([0, 0], [4, 4], [0, 4])), 392); near(with_(box(-20, 2, 40, 3)), 340);
          // Against a line-by-line measurement by the cut module, for shapes nobody chose.
          for (let k = 0; k < 90; k++) {
            const c = k % 2 ? disk(100) : { kind: "polygon", dim: 2, params: { R: 100, preset: "custom", vertices: blob(0, 0, 130, 3 + Math.floor(rnd() * 8)) }, inset: 0 }, zones = Array.from({ length: 1 + Math.floor(rnd() * 5) }, () => { const x = rnd() * 240 - 120, y = rnd() * 240 - 120, r = 2 + rnd() * 50; return rnd() < 0.5 ? round(x, y, r) : drawn(...blob(x, y, r, 3 + Math.floor(rnd() * 6))); });
            const a = free(Object.assign({}, c, { holes: zones })), b = CUT.openArea(k % 2 ? { circle: 100 } : { corners: c.params.vertices }, zones.map(h => h.kind === "disk" ? { x: h.params.center[0], y: h.params.center[1], r: h.params.R } : { corners: h.params.vertices })); assert(Math.abs(a - b) < 0.6, k + ": " + a + " " + b);
          }
          for (const bad of [{ kind: "ring", params: {} }, { kind: "polygon", params: { vertices: [[0, 0], [1, 1]] } }, { kind: "polygon", params: { vertices: [[0, 0], [1, NaN], [2, 2]] } }]) assert.throws(() => g.isContained({ coords: [0, 0], params: { r: 1 } }, disk(10, bad)));
        ''')

    def test_no_unit_is_in_one(self):
        self.node(r'''
          for (let k = 0; k < 36; k++) {
            const zones = Array.from({ length: 1 + k % 4 }, () => { const x = rnd() * 200 - 100, y = rnd() * 160 - 80, r = 8 + rnd() * 30; return rnd() < 0.5 ? { at: [x, y], r } : { corners: blob(x, y, r, 3 + Math.floor(rnd() * 5)) }; });
            const s = { shape: ["circle", "rectangle", "hexagon", "custom", "square"][k % 5], polygon: blob(0, 0, 190, 9), width: 300, height: 220, R: 140, r0: 7 + rnd() * 8, margin: k % 3 ? 0 : 3, mode: k % 2 ? "rows" : "tangent", solveMode: ["fill", "manual", "fit"][k % 3], targetN: 12, zones, topSeedCheck: k % 7 !== 0, params: {} };
            const bp = await run(s), y = LIMITS.yardsticks(bp), sum = K.summarizeRun(bp), plan = CUT.plan(bp, { keep: "lines", scale: 1, fillers: true, zones: true });
            assert.strictEqual(K.checkLayout(bp).ok, true, "layout " + k); assert.strictEqual(K.verifyBlueprint(bp, { mode: "fold" }).ok, true, "replay " + k);
            assert(plan.ok, k + JSON.stringify(plan.problems)); assert.strictEqual(plan.zones.length, zones.length); assert(!s.margin || plan.figures.leastRoom >= s.margin - 0.001, "the margin counts around an area too");
            assert.strictEqual(sum.container.zones, zones.length); assert.deepStrictEqual(K.zonesOf(bp.container), K.cleanSettings(s).zones); assert(sum.material.share < 1); assert(y.known === null);
            if (y.asks === "count") assert(sum.units.placed <= y.limit && y.rows <= y.limit); else assert(y.limit <= y.mine + 1e-6);
            for (const kind of ["svg", "dxf"]) assert(CUT.write(plan, kind, "mm").includes("KEEP_FREE_ONLY_FOR_REFERENCE"));
          }
          // The middle kept free, and the first unit asked to start there: it starts beside it.
          const ring = await run({ topSeedCheck: false, targetN: 8, r0: 10, R: 100, zones: [{ at: [0, 0], r: 60 }] }); assert(ring.finalUnits.filter(u => u.params.r === 10).length >= 5); assert.strictEqual(K.checkLayout(ring).ok, true);
          // Nothing left at all.
          const none = await run({ R: 50, r0: 10, zones: [{ at: [0, 0], r: 45 }], solveMode: "fill" }); assert.strictEqual(none.finalUnits.filter(u => u.params.r === 10).length, 0);
          const size = zones => { const it = K.unitSizeSteps(K.cleanSettings({ targetN: 20, attempts: 1, zones })); let r; do r = it.next(); while (!r.done); return r.value.best; }; assert.strictEqual(size([{ at: [0, 0], r: 200 }]), 0, "no room for any size"); const [less, all] = [size([{ at: [0, 0], r: 100 }]), size([])]; assert(less > 5 && less < all);
          // The layout check sees a unit that was moved into one.
          const bad = JSON.parse(JSON.stringify(await run({ targetN: 4, zones: [{ at: [0, 0], r: 30 }] }))); bad.finalUnits[0].coords = [0, 0]; const seen = K.checkLayout(bad); assert.strictEqual(seen.ok, false); assert.strictEqual(seen.outside, 1); assert(CUT.plan(bad, { keep: "lines", scale: 1 }).problems.some(p => p.code === "IN_KEPT_FREE"));
        ''')

    def test_settings_words_and_what_did_not_change(self):
        self.node(r'''
          const a = K.cleanSettings({}), b = K.cleanSettings({ zones: [{ at: [5, 5], r: 3 }] }), diff = (x, y) => K.changedSettings(x, y).map(c => [c.label, c.from, c.to].join("|"));
          assert.deepStrictEqual(a.zones, []); assert.strictEqual(K.describeSettings(b), "55 units, unit radius 16, circle of radius 160, 1 area kept free, Swirl"); assert.deepStrictEqual(diff(a, b), ["Areas to keep free|none|1 area kept free"]); assert.deepStrictEqual(diff(b, K.cleanSettings({ zones: [{ at: [6, 5], r: 3 }] })), ["Areas to keep free|1 area kept free|1 area kept free, but others"]);
          for (const bad of ["x", [{}], [{ at: [1, 2] }], [{ at: [1, 2], r: 0 }], [{ corners: [[0, 0], [1, 1]] }], [{ corners: [[0, 0], [1, 1], [2, "3"]] }]]) assert.deepStrictEqual(K.cleanSettings({ zones: bad }).zones, []);
          assert.deepStrictEqual(K.requestFrom(a).container.holes, [], "a run without areas is the run it always was"); assert.strictEqual(K.requestFrom(Object.assign({}, b, { bounded: false })).container, null);
          assert.deepStrictEqual(K.requestFrom(Object.assign({}, b, { margin: 2 })).container.holes, [{ kind: "disk", params: { center: [5, 5], R: 3 }, margin: 2 }]); assert.strictEqual(K.zonesOf({ holes: [{ kind: "ball", params: {} }] }), null);
          // Room beside an area counts for a sheet with holes, and for the cut.
          const bp = JSON.parse(JSON.stringify(await run({ length: "mm", r0: 10, targetN: 1, stepDown: false, R: 60, zones: [{ at: [0, 0], r: 5 }], topSeedCheck: false }))); bp.finalUnits[0].coords = [15.5, 0];
          assert.strictEqual(CUT.plan(bp, { keep: "sheet", kerf: 0.2, between: 1 }).problems[0].code, "HOLES_AT_EDGE"); const cut = CUT.plan(bp, { keep: "units", kerf: 0.8 }); assert(cut.ok); assert.strictEqual(cut.notes[0].code, "CUT_OVER_EDGE"); assert(Math.abs(cut.figures.closed - Math.PI * 25) < 0.05); assert.strictEqual(cut.zones.length, 0);
        ''')


class ZonesPageTest(test_run_history.HistoryPageTest):
    def open(self, button="#zonesBtn"):
        self.page.click(button)
        self.page.wait_for_selector("#boardCanvas")
        self.page.wait_for_timeout(120)
        box = self.page.locator("#boardCanvas").bounding_box()
        self.at = lambda x, y: (box["x"] + box["width"] * x, box["y"] + box["height"] * y)

    def say(self, box="#boardAnswer"):
        self.page.wait_for_timeout(130)
        return self.page.inner_text(box).replace("\n", " ")

    def set(self, **fields):
        for key, value in fields.items():
            self.page.evaluate(SET, [key, value])

    def type(self, box, value):
        self.page.fill(box, str(value))
        self.page.press(box, "Tab")

    def zones(self):
        return self.page.evaluate("FDIP.getSettings().zones")

    def test_drawn_run_saved_and_brought_back(self):
        page = self.page
        self.set(unitSelect="mm", shapeSelect="rectangle", widthNum=300, heightNum=200, innerRNum=12.5)
        self.open()
        self.assertIn("Nothing is kept free yet", self.say())
        page.mouse.move(*self.at(0.4, 0.4))
        page.mouse.down()
        page.mouse.move(*self.at(0.45, 0.4), steps=4)
        page.mouse.up()
        self.assertIn("1 area kept free", self.say())
        for box, value in (("#boardZoneX", 30), ("#boardZoneY", 40), ("#boardZoneWide", 20)):
            self.type(box, value)
        page.click("#boardZoneCorners")                                    # a hole in each corner, like a plate
        self.assertIn("4 areas kept free, 12.6 cm\u00b2 of it", self.say())
        page.click("#boardZoneCopy")
        self.assertIn("5 areas", self.say())
        page.click("#boardUndo")
        page.click("#boardAddDrawn")
        self.assertIn("Close it", (page.mouse.click(*self.at(0.5, 0.5)), page.mouse.click(*self.at(0.6, 0.5)), page.mouse.click(*self.at(0.6, 0.6)), self.say())[-1])
        self.assertTrue(page.locator("#boardUse").is_disabled(), "an area that is not closed")
        page.mouse.click(*self.at(0.5, 0.5))
        self.assertIn("5 areas kept free", self.say())
        page.mouse.click(*self.at(0.2, 0.05))                              # beside everything: the border again
        self.assertEqual(page.get_attribute("#boardLayer-border", "aria-pressed"), "true")
        page.mouse.move(*self.at(0.585, 0.53))                             # an area is moved by dragging it
        page.mouse.down()
        page.mouse.move(*self.at(0.485, 0.53), steps=5)
        page.mouse.up()
        page.keyboard.press("Control+z")
        page.click("#boardUse")
        zones = self.zones()
        self.assertEqual(len(zones), 5)
        self.assertEqual(zones[0], {"at": [-120, -60], "r": 10}, "measured from the middle of the sheet")
        self.assertIn("5 areas kept free", page.inner_text("#zonesRow"))
        self.go(solveModeSelect="fill", placementMode="rows", maxAttemptsNum=2)
        want = page.evaluate("FDIP.blueprint.get().hashes.result")
        self.assertIn("5 areas kept free", page.inner_text('[data-place="main.summary"]'))
        with page.expect_download() as got:
            page.click("#saveRunBtn")
            page.click("#saveRunGo")
        path = got.value.path()
        self.set(shapeSelect="circle", outerRNum=100)
        self.open()
        for _ in range(5):
            page.click("#boardList button >> nth=1")
            page.click("#boardZoneDrop")
        page.click("#boardUse")
        self.assertEqual(self.zones(), [])
        page.set_input_files("#openRunFile", {"name": "run.json", "mimeType": "application/json", "buffer": open(path, "rb").read()})
        page.wait_for_function("() => !fileCheck && runRecord && runRecord.opened")
        self.assertIn("replayed and checked", page.inner_text("#staleNote"))
        page.click("#useSettingsBtn")
        self.assertEqual(self.zones(), zones)
        self.go()
        self.assertEqual(page.evaluate("FDIP.blueprint.get().hashes.result"), want)
        rows = self.rows()
        self.assertIn("Same settings as the run before, same result", rows[0])
        self.assertIn("5 areas kept free", rows[1])
        page.evaluate("() => document.querySelectorAll('.modal-backdrop.open, .open').forEach(x => x.classList.remove('open'))")
        self.set(outerRNum=100)
        page.evaluate("() => FDIP.setSettings({ zones: [] })")
        self.go()
        page.click("#compareRunBtn")
        page.wait_for_selector("#compareBody table")
        self.assertIn("Areas kept free", page.inner_text("#compareBody"))
        self.assertEqual(self.errors, [])

    def test_with_a_border_of_your_own_and_openings_from_a_picture(self):
        from tests.test_board import png
        page = self.page
        self.open(".border-maker")
        page.click("#boardWindow summary")
        inside = lambda x, y: ((x - 150) / 100) ** 2 + ((y - 100) / 70) ** 2 < 1 and (x - 120) ** 2 + (y - 100) ** 2 > 15 ** 2 and (abs(x - 200) > 12 or abs(y - 90) > 12)
        page.set_input_files("#boardFile", {"name": "scrap.png", "mimeType": "image/png", "buffer": png(300, 200, lambda x, y: (150, 90, 40) if inside(x, y) else (240, 238, 230))})
        page.wait_for_selector("#boardTool-find")
        page.wait_for_timeout(200)
        box = page.locator("#boardCanvas").bounding_box()                  # the panels have scrolled
        page.mouse.click(box["x"] + box["width"] * 0.52, box["y"] + box["height"] * 0.5)
        self.assertEqual(page.inner_text("#boardHoles"), "Keep the 2 openings in it free")
        self.assertNotIn("kept free", self.say())
        page.click("#boardHoles")
        self.assertIn("2 areas kept free", self.say())
        page.click("#boardUse")
        zones, shape = self.zones(), page.evaluate("FDIP.getSettings().shape")
        self.assertEqual((len(zones), shape), (2, "custom"))
        areas = [abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(z["corners"], z["corners"][1:] + z["corners"][:1]))) / 2 for z in zones]
        self.assertAlmostEqual(areas[0] / areas[1], 3.14159 * 225 / 576, 1)
        self.go(solveModeSelect="fill", innerRNum=9, maxAttemptsNum=1)
        self.assertTrue(page.evaluate("FDIP.kernel.checkLayout(FDIP.blueprint.get()).ok"))
        self.open()                                                        # opened again: everything lies where it was
        page.click("#boardUse")
        again = self.zones()
        for a, b in zip(zones, again):
            for p, q in zip(a["corners"], b["corners"]):
                self.assertAlmostEqual(p[0], q[0], 4)
                self.assertAlmostEqual(p[1], q[1], 4)
        self.assertEqual(self.errors, [])

    def test_no_room_left_is_asked_about_first(self):
        page = self.page
        page.evaluate("() => FDIP.setSettings({ R: 50, r0: 10, solveMode: 'fit', zones: [{ at: [0, 0], r: 80 }] })")
        page.click("#toggleRunBtn")
        self.assertIn("cover the whole container", page.inner_text("#askText"))
        page.click("#askActions button:has-text('Change the areas')")
        page.wait_for_selector("#boardCanvas")
        self.assertIn("Not even one unit fits", self.say())
        page.evaluate("FDIP.closePluginModal()")
        page.evaluate("() => FDIP.setSettings({ solveMode: 'fill', zones: [{ at: [0, 0], r: 45 }] })")
        page.click("#toggleRunBtn")
        page.wait_for_function("document.getElementById('askText').textContent.includes('Not even one unit fits')", timeout=60000)
        self.assertIn("circle of radius 50, with 1 area kept free", page.inner_text("#askText"))
        page.click("#askActions button:has-text('Keep nothing free')")
        page.wait_for_function("history_.length === 2 && !running && history_[0].packed", timeout=60000)
        self.assertEqual((self.zones(), page.evaluate("FDIP.kernel.summarizeRun(FDIP.blueprint.get()).units.placed") > 10), ([], True))
        self.assertEqual(self.errors, [])

    def test_the_backup_engine_keeps_out_too(self):
        page = self.page
        page.goto(page.url + "?engine=v1")
        page.wait_for_selector(".border-maker")
        page.evaluate("() => FDIP.setSettings({ zones: [{ at: [0, 0], r: 60 }], r0: 14, targetN: 30, attempts: 1 })")
        page.click("#toggleRunBtn")
        page.wait_for_function("() => !running && sessions[0].units.length > 5", timeout=90000)
        self.assertGreaterEqual(page.evaluate("Math.min(...sessions[0].units.map(u => Math.hypot(u.x, u.y) - u.r))"), 60 - 1e-6)
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in ZonesPageTest.__dict__]:
    setattr(ZonesPageTest, _name, None)

if __name__ == "__main__":
    unittest.main()
