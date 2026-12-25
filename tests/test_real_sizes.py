# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Real sizes: the engine counts in millimetres, a unit is only a way to show them, and small numbers behave like large ones."""
import json
import unittest

from tests import test_run_history
from tests._kernel_test_util import has_node, run_node_script

SET = test_run_history.SET


def node(body):
    run_node_script("const run = async s => (await K.runPipeline(K.requestFrom(s)).result).blueprint;\n(async () => {" + body + "})().catch(e => { console.error(e); process.exit(1); });")


@unittest.skipUnless(has_node(), "Node.js not installed")
class RealSizesEngineTest(unittest.TestCase):
    def test_a_unit_changes_words_and_nothing_else(self):
        node(r'''
          const plain = await run({ targetN: 20, attempts: 2 }), real = await run({ targetN: 20, attempts: 2, length: "mm" });
          assert.strictEqual(plain.config.length, undefined); assert.strictEqual(real.config.length, "mm");
          assert.deepStrictEqual(real.finalUnits, plain.finalUnits); assert.strictEqual(real.hashes.result, plain.hashes.result);
          assert.notStrictEqual(real.hashes.recipe, plain.hashes.recipe, "the record says that these are millimetres, and the checksum covers it");
          assert.strictEqual(K.verifyBlueprint(real, { mode: "recompute", allowSeedCode: true }).ok, true);
          assert.strictEqual(K.summarizeRun(real).length, "mm"); assert.strictEqual(K.summarizeRun(plain).length, null);
          const back = K.importBlueprint(K.exportBlueprint(real)); assert.strictEqual(back.ok, true); assert.strictEqual(back.blueprint.config.length, "mm");
        ''')

    def test_lengths_and_areas_in_words(self):
        node(r'''
          const t = K.lengthText, a = K.areaText;
          assert.deepStrictEqual([t(160), t(160, "none"), t(1234.5, null, null, 0), t(NaN, "mm")], ["160", "160", "1,235", "unknown"]);
          assert.deepStrictEqual([t(160, "mm"), t(160, "mm", "cm"), t(25.4, "mm", "in"), t(0.254, "mm"), t(1234.567, "mm"), t(5, "mm", "furlong"), t(5, "mm", "toString")], ["160 mm", "16 cm", "1 in", "0.254 mm", "1,234.57 mm", "5 mm", "5 mm"]);
          assert.deepStrictEqual([a(500), a(500, "mm"), a(80424.77, "mm"), a(2.5e6, "mm"), a(645.16, "mm", "in"), a(null, "mm")], ["500", "500 mm\u00b2", "804.2 cm\u00b2", "2.5 m\u00b2", "1 in\u00b2", "unknown"]);
          const s = K.cleanSettings({ length: "mm", r0: 12.7, R: 152.4, margin: 2.54, overlap: { mode: "units", value: -0.254 }, shape: "square" });
          assert.strictEqual(K.describeSettings(s, [], "in"), "55 units, unit radius 0.5 in, square with sides of 12 in, edge margin 0.1 in, gap 0.01 in, Swirl");
          assert.deepStrictEqual(K.changedSettings(Object.assign({}, s, { r0: 25.4 }), s, "in").map(c => [c.label, c.from, c.to]), [["Unit radius", "1 in", "0.5 in"]]);
        ''')

    def test_an_edge_margin_holds_for_every_goal_and_shape(self):
        node(r'''
          for (const shape of ["circle", "square", "hexagon"]) for (const solveMode of ["manual", "fill", "fit"]) {
            const bp = await run({ shape, solveMode, targetN: 12, r0: 20, attempts: 1, margin: 7, maxSteps: 400 }), box = bp.winner.container, g = K.getGeometry(bp.geometry.id), bare = Object.assign({}, box, { inset: 0 });
            assert.strictEqual(box.inset, 7); assert.strictEqual(K.checkLayout(bp).ok, true);
            assert(bp.finalUnits.length > 5 && bp.finalUnits.every(u => g.isContained(Object.assign({}, u, { params: { r: u.params.r + 6.999 } }), bare)), shape + " " + solveMode);
            assert.strictEqual(K.summarizeRun(bp).margin, 7);
          }
          const top = await run({ targetN: 1, attempts: 1, margin: 3.3, stepDown: false }); assert(Math.abs(top.finalUnits[0].coords[1] - (160 - 16 - 3.3)) < 1e-9, "the first unit starts right at the margin");
        ''')

    def test_small_numbers_give_the_same_design_as_large_ones(self):
        node(r'''
          const big = await run({ r0: 3, R: 30, targetN: 40, attempts: 1 });
          for (const f of [0.5, 0.1, 0.01]) {
            const small = await run({ r0: 3 * f, R: 30 * f, targetN: 40, attempts: 1 });
            assert.strictEqual(small.finalUnits.length, big.finalUnits.length, String(f));
            small.finalUnits.forEach((u, i) => u.coords.forEach((v, k) => assert(Math.abs(v / f - big.finalUnits[i].coords[k]) < 1e-6, f + " unit " + i)));
            assert.strictEqual(K.checkLayout(small).ok, true);
          }
          assert.strictEqual(K.fineness(3), 1); assert.strictEqual(K.fineness(300), 1); assert.strictEqual(K.fineness(0.3), 0.3 / 3);
        ''')

    def test_a_rectangle_is_a_container_like_any_other(self):
        node(r'''
          const sheet = { shape: "rectangle", width: 300, height: 200, r0: 12.5, attempts: 2, length: "mm" };
          for (const flip of [false, true]) for (const solveMode of ["manual", "fill", "fit"]) {
            const s = Object.assign({}, sheet, { solveMode, targetN: 9 }, flip ? { width: 200, height: 300 } : {}), bp = await run(s), box = bp.winner.container, sides = K.rectangleOf(box), k = sides.width / s.width;
            assert(Math.abs(sides.height / s.height - k) < 1e-12 && (solveMode === "fit" ? k < 0.6 : k === 1), solveMode + " " + JSON.stringify(sides));
            assert.strictEqual(K.checkLayout(bp).ok, true);
            assert(bp.finalUnits.every(u => Math.abs(u.coords[0]) + u.params.r <= sides.width / 2 + 1e-5 && Math.abs(u.coords[1]) + u.params.r <= sides.height / 2 + 1e-5));
            assert.strictEqual(bp.finalUnits[0].coords[1], sides.height / 2 - 12.5, "the first unit touches the top");
            assert.strictEqual(K.summarizeRun(bp).container.final.area, sides.width * sides.height);
            assert.strictEqual(K.verifyBlueprint(bp, { mode: "recompute", allowSeedCode: true }).ok, true);
          }
          const c = K.cleanSettings(sheet); assert.strictEqual(c.R, 150); assert.strictEqual(K.cleanSettings({ R: 7 }).R, 7);
          assert.strictEqual(K.describeSettings(c, [], "cm"), "55 units, unit radius 1.25 cm, rectangle of 30 cm by 20 cm, Swirl");
          assert.strictEqual(K.describeContainer(c, 75), "rectangle of 150 mm by 100 mm");
          assert.deepStrictEqual(K.changedSettings(c, Object.assign({}, c, { height: 210 })).map(x => x.label + " " + x.to), ["Height 210 mm"], "the radius that follows from it is not a second difference");
          assert.deepStrictEqual(K.checkSettings({ shape: "rectangle", solveMode: "fit", targetN: 3, r0: 3, R: null, width: 0, height: 4 }).map(x => x.key), ["width"]);
          // A file can call any four corners a rectangle. Only a real one is treated as one.
          for (const v of [[[-1, -1], [1, -1], [1, 1], [-1, 1.1]], [[1, 1], [-1, 1], [-1, -1], [1, -1]], [[-1, -1], [1, -1], [1, 1]], [[-1, -1], [1, -1], ["1", 1], [-1, 1]]]) assert.strictEqual(K.rectangleOf({ kind: "polygon", params: { R: 1, preset: "rectangle", vertices: v } }), null);
          let last; for (const x of K.unitSizeSteps({ shape: "rectangle", width: 0.3, height: 0.2, targetN: 5, attempts: 1 })) last = x; assert(last.best > 0.03 && last.best < 0.07, String(last.best));
        ''')

    def test_a_table_and_a_text_say_their_unit(self):
        node(r'''
          const bp = await run({ targetN: 5, attempts: 1, stepDown: false, length: "mm" }), rows = K.positionsTable(bp, "in").split("\r\n"), first = rows[1].split(",");
          assert.strictEqual(rows[0], "unit,kind,n,x_in,y_in,radius_in,distance_from_middle_in,angle_degrees");
          assert(Math.abs(+first[5] * 25.4 - 16) < 1e-12 && Math.abs(+first[4] * 25.4 - bp.finalUnits[0].coords[1]) < 1e-9);
          assert(K.positionsTable(bp).startsWith("unit,kind,n,x_mm,y_mm,radius_mm,"));
          assert(K.formulaText(bp).includes("r_step: 32 mm, the distance")); assert(K.formulaText(bp).includes("circle of radius 160 mm"));
        ''')


class RealSizesPageTest(test_run_history.HistoryPageTest):
    def sizes(self):
        return json.loads(self.page.evaluate("() => { const s = readSettings(); return JSON.stringify([s.length, s.R, s.r0, s.margin, s.overlap.value]); }"))

    def test_looking_in_another_unit_never_rounds(self):
        page = self.page
        page.evaluate("() => { setSetting('overlap.mode', 'units'); setSetting('overlap.value', -0.3); setSetting('margin', 1.7); setSetting('r0', 7.77); }")
        want = [160, 7.77, 1.7, -0.3]
        self.assertEqual(self.sizes(), ["none"] + want)
        for unit in ("mm", "in", "cm", "in", "mm", "in"):
            page.select_option("#unitSelect", unit)
            self.assertEqual(self.sizes(), ["mm"] + want, unit)
        self.assertEqual(page.input_value("#outerRNum"), "6.2992")
        self.assertIn("12.5984 in across", page.inner_text("#sizeHint"))
        page.fill("#outerRNum", "6")                                     # typed in inches, kept in millimetres
        page.fill("#innerRNum", ".5")
        self.assertEqual(self.sizes()[1:3], [152.4, 12.7])
        page.evaluate("() => { const s = document.getElementById('innerRSlider'); s.value = s.max; s.dispatchEvent(new Event('input', { bubbles: true })); }")
        self.assertAlmostEqual(self.sizes()[2], 25.4 * float(page.input_value("#innerRNum")), 6)
        page.select_option("#unitSelect", "none")
        self.assertEqual(self.sizes()[:2], ["none", 152.4])
        self.assertEqual(self.errors, [])

    def test_every_screen_says_the_same_sizes_and_the_unit_is_remembered(self):
        page = self.page
        page.select_option("#unitSelect", "in")
        for box, value in (("#outerRNum", "6"), ("#innerRNum", "1"), ("#marginNum", "0.25")):
            page.fill(box, value)
        self.go(targetNNum=8, maxAttemptsNum=1, stepDownCheck=False)
        self.assertIn("Circle of radius 6 in", page.inner_text("#runBar"))
        self.assertIn("unit radius 1 in, circle of radius 6 in, edge margin 0.25 in", self.rows()[0])
        page.click("#closeLogBtn")
        page.evaluate("openResults()")
        full = page.inner_text("[data-place=\"results.summary\"]")
        self.assertIn("edge margin 0.25 in", full)
        self.assertIn("Farthest unit edge from the center: 5.75 in", full)
        self.assertIn("in\u00b2", full)
        with page.expect_download() as got:
            page.click("button:has-text('Save positions as a table')")
        with open(got.value.path(), encoding="utf-8") as f:
            self.assertIn("x_in,y_in", f.readline())
        page.evaluate("FDIP.closePluginModal()")
        page.evaluate("FDIP.openSweepSet('r0')")
        self.assertIn("Now 1 in", page.inner_text("#setAxis1"))
        self.assertEqual(page.input_value("#setAxis1 [data-part=from]"), "0.75")
        self.assertEqual(page.evaluate("readAxis(1).values.map(v => [v.label, v.value])[0]"), ["0.75 in", 19.05])
        self.again()
        self.assertEqual(page.input_value("#unitSelect"), "in")
        page.evaluate("openHistory()")
        page.wait_for_selector("#historyList [data-run]")
        page.locator("#historyList [data-run]").first.get_by_text("Use settings", exact=True).click()
        self.assertEqual([page.input_value(x) for x in ("#outerRNum", "#innerRNum", "#marginNum")], ["6", "1", "0.25"])
        self.assertEqual(self.errors, [])

    def test_a_saved_run_keeps_its_real_size_for_someone_with_another_unit(self):
        page = self.page
        page.select_option("#unitSelect", "cm")
        self.go(targetNNum=8, innerRNum="2.5", maxAttemptsNum=1, stepDownCheck=False)
        name, data = self.save()
        page.select_option("#unitSelect", "none")
        page.click("#clearResultsBtn")
        self.give(name, data)
        self.wait("Opened playced-run")
        self.assertIn("Circle of radius 160 mm", page.inner_text("#runBar"))
        page.click("#useSettingsBtn")
        self.assertEqual(self.sizes()[:3], ["mm", 160, 25])
        self.assertEqual(self.errors, [])

    def test_the_calculator_uses_the_same_unit(self):
        page = self.page
        page.select_option("#unitSelect", "in")
        page.goto(page.url.rstrip("/") + "/calculator")
        page.wait_for_selector("#unit")
        self.assertEqual(page.input_value("#unit"), "in")
        self.assertIn("Unit radius (in)", page.inner_text("#fields"))
        page.fill("#s-R", "6")
        page.fill("#s-r0", "1.5")
        page.fill("#s-targetN", "5")
        page.click("#go")
        page.wait_for_function("document.getElementById('asked').textContent.includes('1.5 in')")
        self.assertIn("circle of radius 6 in", page.inner_text("#asked"))
        self.assertIn("in\u00b2", page.inner_text("[data-place=\"results.summary\"]"))
        page.select_option("#unit", "mm")
        self.assertEqual(page.input_value("#s-R"), "152.4")
        self.assertEqual(self.errors, [])

    def test_a_sheet_goes_through_every_screen(self):
        page = self.page
        page.select_option("#unitSelect", "in")
        self.assertFalse(page.locator("#widthNum").is_visible())
        page.select_option("#shapeSelect", "rectangle")
        self.assertFalse(page.locator("#outerRNum").is_visible())
        for box, value in (("#widthNum", "12"), ("#heightNum", "8"), ("#innerRNum", "1")):
            page.fill(box, value)
        self.go(solveModeSelect="fill", maxAttemptsNum=1, stepDownCheck=False)
        self.assertIn("Rectangle of 12 in by 8 in", page.inner_text("#runBar"))
        self.assertIn("rectangle of 12 in by 8 in", self.rows()[0])
        page.click("#closeLogBtn")
        name, data = self.save()
        self.go(solveModeSelect="fit", targetNNum=4)
        self.assertRegex(page.inner_text("#runBar"), r"Rectangle of [\d.]+ in by [\d.]+ in, was 12 in by 8 in")
        page.click("#clearResultsBtn")
        page.select_option("#shapeSelect", "circle")
        self.give(name, data)
        self.wait("Opened playced-run")
        page.click("#useSettingsBtn")
        self.assertEqual([page.input_value(x) for x in ("#shapeSelect", "#widthNum", "#heightNum")], ["rectangle", "12", "8"])
        page.fill("#heightNum", "")
        page.click("#toggleRunBtn")
        self.assertIn("The sheet has no usable height", page.inner_text("#askText"))
        self.assertIn("Use 7.874 in", page.inner_text("#askActions"))
        self.assertEqual(self.errors, [])

    def test_a_plain_formula_is_rerun_without_asking_and_code_is_not(self):
        page = self.page
        for formula, asks in (("r_step * sqrt(n + offset)", False), ("[20 * Math.sqrt(n)][0]", True)):
            self.small(rExprInput=formula)
            name, data = self.save()
            page.click("#clearResultsBtn")
            self.give(name, data)
            self.wait("Opened playced-run")
            page.click("#rerunCheckBtn")
            if asks:
                page.wait_for_selector("#askBar", state="visible")
                self.assertIn("A formula is code", page.inner_text("#askText"))
            else:
                self.wait("Rerun matches")
                self.assertFalse(page.locator("#askBar").is_visible())
            page.click("#clearResultsBtn")
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in RealSizesPageTest.__dict__]:
    setattr(RealSizesPageTest, _name, None)

if __name__ == "__main__":
    unittest.main()
