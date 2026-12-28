# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Cut files: the right size, the right way round, room for the cut, and nothing at all from a layout that cannot be cut."""
import json
import os
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET

from tests import test_run_history
from tests._kernel_test_util import ROOT, has_node, run_node_script

try:
    import ezdxf                                    # an outside reader of DXF files; optional
except ImportError:
    ezdxf = None

SET = test_run_history.SET
with open(os.path.join(ROOT, "core", "fdip_cut.js"), encoding="utf-8") as _f:
    CUT_JS = _f.read().split("// ==== CUT BEGIN ====", 1)[1]
SETUP = CUT_JS + r'''
const C = PLAYCED_CUT, run = async s => (await K.runPipeline(K.requestFrom(Object.assign({ length: "mm", attempts: 1 }, s))).result).blueprint;
const sheet = { shape: "rectangle", width: 300, height: 200, r0: 20, solveMode: "fill", maxSteps: 600 }, roomy = Object.assign({ margin: 0.5, overlap: { mode: "units", value: -0.5 }, fullGap: true }, sheet);
const codes = p => p.problems.map(x => x.code).join(), copy = o => JSON.parse(JSON.stringify(o));
// A record of circles by hand: [x, y, r]
const bare = (list, box) => ({ config: { length: "mm" }, geometry: { id: "default_circle_geometry" }, container: box || null, winner: { attemptIndex: 1, container: box || null }, finalUnits: list.map(([x, y, r], id) => ({ id, coords: [x, y], params: { r } })), unitMeta: [] });
const poly = v => ({ kind: "polygon", params: { R: 100, preset: "custom", vertices: v }, holes: [], inset: 0 });
'''


def node(body):
    run_node_script(SETUP + "(async () => {" + body + "})().catch(e => { console.error(e); process.exit(1); });")


@unittest.skipUnless(has_node(), "Node.js not installed")
class CutPlanTest(unittest.TestCase):
    def test_touching_circles_are_refused_and_a_gap_as_wide_as_the_cut_is_enough(self):
        node(r'''
          const tight = await run(sheet), loose = await run(roomy);
          let p = C.plan(tight, { keep: "units", kerf: 0.2 }); assert.strictEqual(p.ok, false); assert.strictEqual(codes(p), "NO_ROOM_FOR_CUT"); assert(p.tight.length === p.problems[0].count && p.problems[0].count > 5);
          assert.throws(() => C.write(p, "svg", "mm"), /did not pass its check/); assert.throws(() => C.write(p, "dxf", "mm"), /did not pass its check/);
          p = C.plan(tight, { keep: "sheet", kerf: 0.2 }); assert(codes(p).startsWith("HOLES_TOO_CLOSE")); assert(codes(p).includes("HOLES_AT_EDGE"));
          assert.strictEqual(C.plan(tight, { keep: "lines" }).ok, true, "a pen may draw touching circles");
          assert.strictEqual(C.plan(loose, { keep: "units", kerf: 0.5 }).ok, true); assert.strictEqual(codes(C.plan(loose, { keep: "units", kerf: 0.51 })), "NO_ROOM_FOR_CUT");
          assert.strictEqual(codes(C.plan(loose, { keep: "units", kerf: 0.3, between: 0.3 })), "NO_ROOM_FOR_CUT"); assert.strictEqual(C.plan(loose, { keep: "units", kerf: 0.3, between: 0.2 }).ok, true);
          const q = C.plan(loose, { keep: "units", kerf: 0.5, fillers: true }); assert.strictEqual(q.ok, true, "small fillers keep the whole gap too"); assert(q.figures.fillers > 20);
          assert(Math.abs(q.figures.leastGap - 0.5) < 0.001 && q.figures.leastRoom > 0.499);
          const part = await run(Object.assign({}, roomy, { fullGap: false })); assert.strictEqual(codes(C.plan(part, { keep: "units", kerf: 0.5, fillers: true })), "NO_ROOM_FOR_CUT", "without it a gap counts for 15% beside a small filler");
          assert.strictEqual((await run(sheet)).hashes.result, tight.hashes.result); assert.strictEqual("fullGap" in part.config.legacy, false);
        ''')

    def test_lines_move_by_half_a_cut_to_the_side_that_is_waste(self):
        node(r'''
          const bp = await run(roomy), own = bp.finalUnits.filter(u => u.params.r === 20).length, r = (o) => { const p = C.plan(bp, Object.assign({ kerf: 0.4 }, o)); assert.strictEqual(p.ok, true, codes(p)); assert.strictEqual(p.cuts.length, own); return p; };
          assert(r({ keep: "units" }).cuts.every(c => Math.abs(c.r - 20.2) < 1e-12)); assert(r({ keep: "sheet" }).cuts.every(c => Math.abs(c.r - 19.8) < 1e-12));
          assert(r({ keep: "lines" }).cuts.every(c => c.r === 20)); assert(r({ keep: "units", moved: true }).cuts.every(c => c.r === 20)); assert.strictEqual(codes(C.plan(bp, { keep: "units", kerf: 0.6, moved: true })), "NO_ROOM_FOR_CUT", "room is checked whoever moves the lines");
          const b = r({ keep: "sheet" }).border.corners; assert(b.every(q => Math.abs(Math.abs(q[0]) - 150.2) < 1e-9 && Math.abs(Math.abs(q[1]) - 100.2) < 1e-9));
          assert.strictEqual(r({ keep: "units" }).border, null); assert.deepStrictEqual(r({ keep: "units", border: true }).border.corners.map(q => Math.abs(q[0])), [150, 150, 150, 150]);
          const f = r({ keep: "units" }).figures; assert.strictEqual(f.sheet, 60000); assert(Math.abs(f.left - (60000 - own * Math.PI * 400)) < 1e-6 && Math.abs(f.cutLength - own * 2 * Math.PI * 20.2) < 1e-6);
        ''')

    def test_a_broken_layout_is_never_written(self):
        node(r'''
          const good = await run(roomy), o = { keep: "units", kerf: 0.2 };
          let b = copy(good); b.finalUnits[3].coords = b.finalUnits[2].coords.map(v => v + 1); assert(codes(C.plan(b, o)).startsWith("OVERLAP"));
          b = copy(good); b.finalUnits[3].coords = [200, 0]; assert.strictEqual(codes(C.plan(b, o)), "OUTSIDE");
          b = copy(good); b.finalUnits[0].params.r = 24; assert(codes(C.plan(b, o)).length > 0);
          for (const wreck of [x => { x.finalUnits[1].coords = [NaN, 1]; }, x => { x.finalUnits[1].coords = [1, 2, 3]; }, x => { x.finalUnits[1].coords = ["1", 2]; }, x => { x.finalUnits[1].params.r = -1; }, x => { x.finalUnits[1].params = null; }, x => { x.finalUnits = null; }, x => { x.geometry.id = "other"; }, x => { x.finalUnits = []; },
            x => { x.winner.container.params.vertices = [[0, 0], [1, 1]]; x.winner.container.params.preset = "custom"; }, x => { x.winner.container.holes = [{}]; }, x => { x.winner.container.params.R = "9"; }, x => { x.winner.container.params.vertices = [[-9, -9], [9, 9], [9, -9], [-9, 9]]; }]) {
            b = copy(good); wreck(b); const p = C.plan(b, o); assert.strictEqual(p.ok, false, String(wreck)); assert.throws(() => C.write(p, "dxf", "mm"));
          }
          for (const [bad, code] of [[{}, "NO_CHOICE"], [{ keep: "units" }, "NO_KERF"], [{ keep: "sheet", kerf: -1 }, "NO_KERF"], [{ keep: "units", kerf: NaN }, "NO_KERF"]]) assert.strictEqual(codes(C.plan(good, bad)), code);
          assert.strictEqual(codes(C.plan(null, o)), "NOT_CIRCLES");
          assert.strictEqual(codes(C.plan(bare([[0, 0, 0.1], [5, 0, 3]]), { keep: "sheet", kerf: 0.3 })), "HOLE_SMALLER_THAN_CUT");
          const edge = C.plan(bare([[80, 0, 19.9]], { kind: "disk", params: { R: 100 } }), { keep: "units", kerf: 0.5 }); assert.strictEqual(edge.ok, true); assert.deepStrictEqual(edge.notes.map(n => n.code), ["CUT_OVER_EDGE"]);
        ''')

    def test_a_run_in_plain_numbers_needs_a_scale(self):
        node(r'''
          const bp = await run(Object.assign({}, roomy, { length: "none" })), o = { keep: "units", kerf: 0.5 };
          assert.strictEqual(codes(C.plan(bp, o)), "NO_SCALE"); assert.strictEqual(codes(C.plan(bp, Object.assign({ scale: 0 }, o))), "NO_SCALE");
          const p = C.plan(bp, Object.assign({ scale: 2 }, o)); assert.strictEqual(p.ok, true); assert.deepStrictEqual(p.figures.span, [600, 400]); assert.strictEqual(p.figures.across, 80);
          assert.strictEqual(C.plan(await run(roomy), Object.assign({ scale: 2 }, o)).figures.across, 40, "a run in real sizes has its size already");
        ''')

    def test_plain_geometry_against_brute_force(self):
        node(r'''
          let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
          for (let k = 0; k < 200; k++) {
            const n = 2 + Math.floor(rnd() * 25), list = Array.from({ length: n }, () => ({ x: rnd() * 100, y: rnd() * 100, r: 0.5 + rnd() * (k % 3 ? 3 : 12) })), need = rnd() * 4;
            let least = Infinity, count = 0; for (let i = 0; i < n; i++) for (let j = 0; j < i; j++) { const g = Math.hypot(list[i].x - list[j].x, list[i].y - list[j].y) - list[i].r - list[j].r; least = Math.min(least, g); if (g < need - 0.001) count++; }
            const got = C.gapsBetween(list, need); assert(Math.abs(got.least - least) < 1e-9, k + " " + got.least + " " + least); assert.strictEqual(got.tight.length, count);
          }
          // A shape with a bay: the distance to the border, checked with many points along it.
          const v = [[-50, -40], [50, -40], [50, 40], [10, 40], [0, -10], [-10, 40], [-50, 40]], steps = 4000;
          const dots = v.flatMap((a, i) => { const b = v[(i + 1) % v.length]; return Array.from({ length: steps }, (_, k) => [a[0] + (b[0] - a[0]) * k / steps, a[1] + (b[1] - a[1]) * k / steps]); });
          const inside = (x, y) => { let c = false; v.forEach((a, i) => { const b = v[(i + 1) % v.length]; if ((a[1] > y) !== (b[1] > y) && x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]) c = !c; }); return c; };
          for (let k = 0; k < 150; k++) { const c = { x: rnd() * 140 - 70, y: rnd() * 120 - 60, r: rnd() * 5 }, d = Math.min(...dots.map(p => Math.hypot(p[0] - c.x, p[1] - c.y))), want = (inside(c.x, c.y) ? d : -d) - c.r; assert(Math.abs(C.roomInside(c, { corners: v }) - want) < 0.03, JSON.stringify(c)); }
          // Every point of a moved border is that far from the old one.
          for (const d of [0.4, -0.4, 3]) { const m = C.movedBorder({ corners: v }, d).corners; assert.strictEqual(m.length, 7); m.forEach((a, i) => { const b = m[(i + 1) % 7], mid = { x: (a[0] + b[0]) / 2, y: (a[1] + b[1]) / 2, r: 0 }; assert(Math.abs(C.roomInside(mid, { corners: v }) + d) < 1e-9, d + " edge " + i); }); }
          assert.strictEqual(C.movedBorder({ corners: [[0, 0], [100, 0], [100, 0.5], [50, 0.1]] }, 2), null, "a needle would grow a spike"); assert.strictEqual(C.movedBorder({ corners: v }, -30), null); assert.strictEqual(C.movedBorder({ circle: 5 }, -5), null);
          assert.strictEqual(C.movedBorder({ corners: [[0, 0], [5, 0], [10, 0], [10, 10], [0, 10]] }, 1).corners.length, 4, "a corner in the middle of a straight edge is no corner");
          assert.strictEqual(codes(C.plan(bare([[0, 0, 1]], poly([[-9, -9], [9, 9], [9, -9], [-9, 9]])), { keep: "lines" })), "BAD_BORDER", "lines that cross");
          assert.strictEqual(C.plan(bare([[30, 0, 1]], poly(v)), { keep: "sheet", kerf: 1 }).ok, true, "two edges on one line do not cross"); assert.strictEqual(codes(C.plan(bare([[1, 1, 0.1]], poly([[0, 0], [9, 0], [9, 9], [4, 9], [4, 0], [0, 9]])), { keep: "lines" })), "BAD_BORDER", "a corner on another edge");
          assert.strictEqual(C.plan(bare([[0, 0, 1]], poly([[-9, 9], [9, 9], [9, -9], [-9, -9]])), { keep: "sheet", kerf: 1 }).border.corners.every(q => Math.abs(q[0]) === 9.5), true, "drawn the other way round it still moves outward");
        ''')


@unittest.skipUnless(has_node(), "Node.js not installed")
class CutFileTest(unittest.TestCase):
    def files(self, body):
        """Runs `body`, which fills `out` with texts, and gives them back."""
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "out.json")
            node("const out = {};" + body + "require('fs').writeFileSync(" + json.dumps(path) + ", JSON.stringify(out));")
            with open(path, encoding="utf-8") as f:
                return json.load(f)

    def test_both_kinds_have_the_stated_size_and_are_not_mirrored(self):
        out = self.files(r'''
          const box = poly([[-60, -30], [60, -30], [60, 10], [0, 30], [-60, 10]]), bp = bare([[-40, -15, 10], [30, -5, 12.5], [0, 15, 4]], box), p = C.plan(bp, { keep: "sheet", kerf: 0.4 });
          for (const kind of ["svg", "dxf"]) for (const unit of ["mm", "in"]) out[kind + unit] = C.write(p, kind, unit, "A <b>\u00e9 & test");
        ''')
        for unit, per in (("mm", 1.0), ("in", 25.4)):
            svg = ET.fromstring(out["svg" + unit])
            wide, high = (float(svg.get(k)[:-2]) * per for k in ("width", "height"))
            self.assertTrue(svg.get("width").endswith(unit))
            self.assertEqual(svg.get("viewBox"), "0 0 %s %s" % (svg.get("width")[:-2], svg.get("height")[:-2]), "one step in the drawing is one unit")
            self.assertAlmostEqual(wide, 120.4, 2)
            space = "{http://www.w3.org/2000/svg}"
            circles = [[float(c.get(k)) * per for k in ("cx", "cy", "r")] for c in svg.iter(space + "circle")]
            self.assertEqual(len(circles), 3)
            self.assertAlmostEqual(circles[0][0], 20.2, 2)                 # 20 from the left edge, plus half a cut
            self.assertAlmostEqual(circles[0][1], high - 15.2, 2)          # down on the page is low in the drawing
            self.assertAlmostEqual(circles[1][2], 12.3, 2)
            self.assertEqual([g.get("id") for g in svg.iter(space + "g")], ["UNITS", "BORDER"], "the border is cut last")
            self.assertNotIn("\u00e9", out["svg" + unit])

            text = out["dxf" + unit]
            self.assertTrue(text.isascii())
            pairs = text.split("\r\n")
            self.assertEqual(pairs[-3:], ["0", "EOF", ""])
            self.assertIn("inches" if unit == "in" else "millimetres", text)
            entities = text[text.index("ENTITIES"):]
            first = re.search(r"CIRCLE\r\n8\r\nUNITS\r\n10\r\n([\d.]+)\r\n20\r\n([\d.]+)\r\n30\r\n0\r\n40\r\n([\d.]+)", entities)
            self.assertAlmostEqual(float(first.group(1)) * per, 20.2, 2)
            self.assertAlmostEqual(float(first.group(2)) * per, 15.2, 2)
            self.assertAlmostEqual(float(first.group(3)) * per, 9.8, 2)
            self.assertEqual(entities.count("VERTEX"), 5)

    @unittest.skipUnless(ezdxf, "ezdxf not installed")
    def test_an_outside_program_reads_the_dxf_without_complaint(self):
        out = self.files(r'''
          const bp = await run(roomy); for (const keep of ["units", "sheet", "lines"]) for (const unit of ["mm", "in"]) out[keep + unit] = C.write(C.plan(bp, { keep, kerf: 0.4, border: true, fillers: true }), "dxf", unit);
          out.disk = C.write(C.plan(await run({ solveMode: "manual", targetN: 7, margin: 1, overlap: { mode: "units", value: -1 } }), { keep: "sheet", kerf: 0.2 }), "dxf", "mm");
          out.n = String(C.plan(bp, { keep: "lines", fillers: true }).cuts.length);
        ''')
        from ezdxf import bbox
        n = int(out.pop("n"))
        for name, text in out.items():
            with tempfile.TemporaryDirectory() as tmp:
                path = os.path.join(tmp, name + ".dxf")
                with open(path, "w", encoding="ascii", newline="") as f:
                    f.write(text)
                doc = ezdxf.readfile(path)
            audit = doc.audit()
            self.assertEqual((audit.errors, audit.fixes, doc.dxfversion), ([], [], "AC1009"), name)
            wide = bbox.extents(doc.modelspace()).size.x * (25.4 if name.endswith("in") else 1)
            self.assertAlmostEqual(wide, {"units": 300, "sheet": 300.4, "lines": 300}.get(name[:-2], 320.2), 2)
            if name != "disk":
                self.assertEqual(len(doc.modelspace().query("CIRCLE")), n)

    def test_a_file_that_differs_from_the_plan_is_noticed(self):
        node(r'''
          const p = C.plan(await run(roomy), { keep: "sheet", kerf: 0.4 });
          for (const kind of ["svg", "dxf"]) for (const unit of ["mm", "in"]) {
            const t = C.write(p, kind, unit); assert.strictEqual(C.proof(t, p, unit), null);
            assert.notStrictEqual(C.proof(t, p, unit === "mm" ? "in" : "mm"), null, "the wrong unit");
            const numbers = Array.from((kind === "svg" ? t : t.slice(0, t.indexOf("TABLES")) + t.slice(t.indexOf("TABLES")).replace(/^[\s\S]*?ENTITIES/, m => " ".repeat(m.length))).matchAll(/\d+\.\d+/g)).filter(m => !(kind === "svg" && /stroke-width="$/.test(t.slice(0, m.index)) || /[\d.]+ (wide|high)/.test(t.slice(m.index, m.index + 20)) || m[0] === "1.0")); let seen = 0;
            for (let i = 0; i < numbers.length; i += Math.ceil(numbers.length / 40)) { const m = numbers[i], bad = t.slice(0, m.index) + (+m[0] + 0.01).toFixed(4) + t.slice(m.index + m[0].length); assert.notStrictEqual(C.proof(bad, p, unit), null, kind + unit + " " + m[0] + " at " + m.index); seen++; }
            assert(seen > 20);
            const cut = kind === "svg" ? t.replace(/<circle[^>]*>\n/, "") : t.replace(/0\r\nCIRCLE[\s\S]*?(?=0\r\nCIRCLE)/, ""); assert.notStrictEqual(cut, t); assert.notStrictEqual(C.proof(cut, p, unit), null, "one circle less");
            assert.notStrictEqual(C.proof(t.slice(0, t.length / 2), p, unit), null, "half a file");
          }
        ''')


class CutPageTest(test_run_history.HistoryPageTest):
    def sheet(self, **more):
        page = self.page
        page.select_option("#unitSelect", more.pop("unit", "mm"))
        page.select_option("#shapeSelect", "rectangle")
        page.fill("#widthNum", "300")
        page.fill("#heightNum", "200")
        self.go(**dict(dict(innerRNum=20, solveModeSelect="fill", maxAttemptsNum=1), **more))

    def open_cut(self):
        self.page.evaluate("openResults()")
        self.page.click("#openCutFile")
        self.page.wait_for_selector("#cutAnswer")

    def fetch(self, kind):
        with self.page.expect_download() as got:
            self.page.click("#cutSave" + kind)
        with open(got.value.path(), encoding="utf-8") as f:
            return got.value.suggested_filename, f.read()

    def test_from_a_tight_layout_to_a_file(self):
        page = self.page
        self.sheet()
        self.open_cut()
        self.assertIn("Type the width of your cut", page.inner_text("#cutAnswer"))
        self.assertTrue(page.is_disabled("#cutSavesvg"))
        page.fill("#cutKerf", "0.3")
        self.assertIn("The narrowest is 0 mm; the cut needs 0.3 mm", page.inner_text("#cutAnswer"))
        self.assertTrue(page.is_disabled("#cutSavedxf"))
        page.fill("#cutBetween", "0.7")
        page.click("#cutAgain")
        page.wait_for_function("history_.length === 2 && !running && history_[0].packed", timeout=60000)
        page.wait_for_function("document.getElementById('cutAnswer') && document.getElementById('cutAnswer').textContent.includes('Every step was replayed')", timeout=20000)
        self.assertIn("This can be cut", page.inner_text("#cutAnswer"))
        self.assertIn("narrowest gap is 1 mm", page.inner_text("#cutAnswer"))
        page.check("#cutFillers")
        self.assertIn("This can be cut", page.inner_text("#cutAnswer"))
        page.fill("#cutPrice", "10")
        self.assertIn("Each circle 0.", page.inner_text("#cutFacts"))
        name, text = self.fetch("svg")
        self.assertRegex(name, r"^playced-[0-9a-f]{8}-cut-mm\.svg$")
        self.assertIn('width="', text)
        self.assertEqual(text.count("<circle"), page.evaluate("FDIP.blueprint.get().finalUnits.length"))
        self.assertIn("read back and measured", page.inner_text("#cutTold"))
        page.select_option("#cutUnit", "in")
        page.check("input[name=cutKeep][value=sheet]")
        name, text = self.fetch("dxf")
        self.assertTrue(name.endswith("-cut-inches.dxf"), name)
        self.assertIn("Sizes in inches, 11.82283 wide", text)
        self.again()                                                # the kerf is remembered, in whatever unit
        page.wait_for_selector("#showLastBtn", state="visible")
        page.click("#showLastBtn")
        self.wait("Opened the run of today")
        self.open_cut()
        self.assertEqual(page.input_value("#cutKerf"), "0.01181")
        self.assertEqual(self.errors, [])

    def test_change_it_and_run_again_from_the_results(self):
        """The room beside the summary: change one thing, run, compare, go back; and whether it can be cut, said by the same check."""
        page, seen = self.page, "() => { const s = FDIP.kernel.summarizeRun(FDIP.kernel.getLastBlueprint()), c = FDIP.kernel.getLastBlueprint().config; return [s.units.placed, s.margin || 0, -c.tolerance || 0, c.legacy.stepDown, !!c.legacy.fullGap]; }"
        self.sheet(stepDownCheck=False)
        first, saved = page.evaluate(seen), page.evaluate("() => FDIP.kernel.getLastBlueprint().hashes.result")
        done = lambda n: (page.wait_for_function("n => history_.length === n && !running && history_[0].packed", arg=n, timeout=60000), page.wait_for_selector("#changeRun"))
        page.evaluate("openResults()")
        self.assertIn("Type the width of your cut", page.inner_text("#cutQuick"))
        self.assertTrue(page.is_disabled("#changeRun"), "nothing is changed yet")
        self.assertEqual(page.locator("#change-units").count(), 0, "Fill asks for no number")
        page.fill("#change-gap", "2")
        page.fill("#change-margin", "-1")
        self.assertTrue(page.is_disabled("#changeRun"))
        page.fill("#change-margin", "4")
        page.click("#changeRun")
        done(2)
        now = page.evaluate(seen)
        self.assertEqual(now[1:4], [4, -2, False])
        self.assertLess(now[0], first[0])
        self.assertIn("Units\t%d\t%d (\u2212%d)" % (first[0], now[0], first[0] - now[0]), page.inner_text("#changeResult"))
        page.fill("#cutQuickKerf", "0.3")
        self.assertIn("This can be cut", page.inner_text("#cutQuick"))
        page.click("#changeBack")
        done(3)
        self.assertEqual(page.evaluate("() => FDIP.kernel.getLastBlueprint().hashes.result"), saved, "the very same run")
        self.assertIn("The narrowest is 0 mm; the cut needs 0.3 mm", page.inner_text("#cutQuick"))
        page.click("#cutQuickAgain")
        done(4)
        page.wait_for_function("() => /This can be cut/.test(document.getElementById('cutQuick').textContent)")
        self.assertEqual(page.evaluate(seen)[1:3], [0.3, -0.3])
        self.assertEqual(page.locator("#changeResult").count(), 0, "that change was not made here")
        page.click("#openCutFile")
        self.assertIn("This can be cut", page.inner_text("#cutAnswer"))
        self.assertEqual(page.input_value("#cutKerf"), "0.3", "one answer, two places")
        share = [float(__import__("re").search(r"\(([\d.]+)%", t).group(1)) for t in (page.inner_text("#cutFacts"), page.evaluate("() => { FDIP.openResults(); return [...document.querySelectorAll('[data-place=\"results.summary\"] div')].map(d => d.textContent).find(t => t.startsWith('Area left over')); }"))]
        self.assertAlmostEqual(share[0], share[1], delta=0.06, msg="the same area left over in both")
        self.assertEqual(self.errors, [])

    def test_a_run_that_fails_its_check_gives_no_file(self):
        page = self.page
        self.sheet(stepDownCheck=False)
        page.evaluate("""() => { const bp = JSON.parse(FDIP.kernel.exportBlueprint(FDIP.blueprint.get())); bp.finalUnits[1].coords[0] += 0.5; FDIP.kernel.setLastBlueprint(bp); recordChanged(); }""")
        self.open_cut()
        page.check("input[name=cutKeep][value=lines]")
        page.wait_for_function("document.getElementById('cutAnswer').textContent.includes('does not pass its own check')", timeout=20000)
        self.assertTrue(page.is_disabled("#cutSavesvg"))

    def test_a_plain_run_asks_for_its_scale_and_the_part_can_be_switched_off(self):
        page = self.page
        self.sheet(unit="none", stepDownCheck=False)
        self.open_cut()
        page.check("input[name=cutKeep][value=lines]")
        self.assertIn("40 mm across, sheet 300 mm by 200 mm", page.inner_text("#cutWindow"))
        page.fill("#cutScale", "0.5")
        self.assertIn("20 mm across, sheet 150 mm by 100 mm", page.inner_text("#cutWindow"))
        name, text = self.fetch("svg")
        self.assertEqual(text.count('r="10"'), page.evaluate("FDIP.blueprint.get().finalUnits.length"))
        page.fill("#cutScale", "")
        self.assertIn("Say how large", page.inner_text("#cutAnswer"))
        page.evaluate("() => unloadPlugin('cut_files')")
        page.evaluate("openResults()")
        self.assertEqual(page.locator("#openCutFile").count(), 0)
        self.assertTrue(page.locator("button:has-text('Save run to a file')").is_visible())
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in CutPageTest.__dict__]:
    setattr(CutPageTest, _name, None)

if __name__ == "__main__":
    unittest.main()
