# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Units that are not circles: every distance and area against a slower method written apart from the engine, the patterns against
published numbers, and whole runs from the settings to the saved file."""
import os
import unittest

from tests import test_run_history
from tests._kernel_test_util import ROOT, has_node, run_node_script


def module(name, marker):
    with open(os.path.join(ROOT, "core", name), encoding="utf-8") as f:
        return f.read().split("// ==== %s BEGIN ====" % marker, 1)[1]


KIT = r'''
  const H = PLAYCED_SHAPES(K); H.register(); const g = H.geometry; let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647, near = (a, b, e, why) => assert(Math.abs(a - b) <= (e || 1e-9), (why || "") + " " + a + " is not " + b);
  const blob = (R, n, x = 0, y = 0) => Array.from({ length: n }, (_, i) => { const a = (i + rnd() * 0.7) / n * TAU, s = R * (0.35 + 0.65 * rnd()); return [x + s * Math.cos(a), y + s * Math.sin(a)]; });
  const any = (bent = true) => { const k = Math.floor(rnd() * (bent ? 5 : 4)), w = 6 + rnd() * 20, h = 3 + rnd() * 8; return k === 0 ? { shape: "disk", params: { r: 2 + rnd() * 8 } } : k === 1 ? { shape: "ngon", params: { n: 3 + Math.floor(rnd() * 6), r: 3 + rnd() * 9 } } : k === 2 ? { shape: "box", params: { w, h } } : k === 3 ? { shape: "box", params: { w, h, round: Math.min(w, h) / 2 * (rnd() < 0.5 ? 1 : rnd()) } } : { shape: "drawn", params: { corners: blob(12, 4 + Math.floor(rnd() * 7)) } }; };
  const unit = (x, y, bent) => g.canonicalize(Object.assign({ id: 0, coords: [x, y], orientation: [rnd() * TAU] }, any(bent)));
  // The slower method: outlines as closed lines, every side against every side.
  const line = (p, a, b) => { const x = b[0] - a[0], y = b[1] - a[1], l = x * x + y * y, t = l ? Math.max(0, Math.min(1, ((p[0] - a[0]) * x + (p[1] - a[1]) * y) / l)) : 0; return Math.hypot(p[0] - a[0] - t * x, p[1] - a[1] - t * y); };
  const inside = (p, v) => { let on = false; v.forEach((a, i) => { const b = v[(i + 1) % v.length]; if ((a[1] > p[1]) !== (b[1] > p[1]) && p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]) on = !on; }); return on; };
  const toEdge = (p, v) => v.reduce((m, a, i) => Math.min(m, line(p, a, v[(i + 1) % v.length])), Infinity), signed = (p, v) => v.length > 2 && inside(p, v) ? -toEdge(p, v) : toEdge(p, v);
  const cross = (a, b, c, d) => { const s = (p, q, r) => Math.sign((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])); return s(a, b, c) !== s(a, b, d) && s(c, d, a) !== s(c, d, b); };
  const slow = (a, b) => { const A = g.outline(a), B = g.outline(b), v = A.corners, w = B.corners; if (v.length > 1 && w.length > 1 && v.some((p, i) => w.some((q, j) => cross(p, v[(i + 1) % v.length], q, w[(j + 1) % w.length])))) return null; if (v.length > 2 && inside(w[0], v) || w.length > 2 && inside(v[0], w)) return null; return Math.min(...v.map(p => toEdge(p, w)), ...w.map(p => toEdge(p, v))) - A.round - B.round; };
  const run = async s => (await K.runPipeline(K.requestFrom(Object.assign({ attempts: 1, maxSteps: 400 }, s))).result).blueprint, ELL = [[-14, -14], [26, -14], [26, 2], [2, 2], [2, 26], [-14, 26]];
'''


@unittest.skipUnless(has_node(), "Node.js not installed")
class ShapesTest(unittest.TestCase):
    def node(self, body):
        return run_node_script(module("fdip_shapes.js", "SHAPES") + module("fdip_limits.js", "LIMITS") + KIT + "(async () => {" + body + "})().catch(e => { console.error(e); process.exit(1); });")

    def test_distances_and_areas(self):
        self.node(r'''
          let apart = 0, over = 0;
          for (let k = 0; k < 12000; k++) {
            const a = unit(0, 0), b = unit(rnd() * 50 - 25, rnd() * 50 - 25), d = g.clearance(a, b), s = slow(a, b), bare = d + g.outline(a).round + g.outline(b).round;
            near(g.clearance(b, a), d, 1e-9, "the same from both sides");
            if (s === null) { over++; assert(bare <= 1e-9, "they cross"); continue; } apart++;
            if (bare > 1e-9) near(d, s, 1e-7); for (const t of [0, 0.5, 2]) if (Math.abs(s - t) > 1e-4) assert.strictEqual(g.isSeparated(a, b, t), s >= t);
          }
          assert(apart > 8000 && over > 1000);
          for (let k = 0; k < 4000; k++) {                 // how deep two overlap is the shortest way out
            const a = unit(0, 0, false), b = unit(rnd() * 16 - 8, rnd() * 16 - 8, false), d = g.clearance(a, b); if (d >= -0.05) continue;
            for (let i = 0; i < 90; i++) { const w = i / 90 * TAU, t = -d - 0.02; assert(g.clearance(a, Object.assign({}, b, { coords: [b.coords[0] + t * Math.cos(w), b.coords[1] + t * Math.sin(w)] })) < 0.001, "nothing gets free sooner"); }
          }
          for (let k = 0; k < 30; k++) {                   // areas by counting points
            const u = unit(0, 0), o = g.outline(u), b = g.bounds(u, 0), N = 220, w = b.max[0] - b.min[0], h = b.max[1] - b.min[1]; let c = 0;
            for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) if (signed([b.min[0] + (i + 0.5) / N * w, b.min[1] + (j + 0.5) / N * h], o.corners) < o.round) c++;
            near(c / N / N * w * h / g.measure(u), 1, 0.012);
          }
          for (let k = 0; k < 1500; k++) {                 // convex pieces cover a drawn shape exactly, once
            const v = blob(20, 4 + Math.floor(rnd() * 20)), p = H.convexPieces(H.areaOf(v) < 0 ? v.slice().reverse() : v); near(p.reduce((m, q) => m + H.areaOf(q), 0), Math.abs(H.areaOf(v)), 1e-9);
            assert(p.every(q => q.every((a, i) => { const b = q[(i + 1) % q.length], c = q[(i + 2) % q.length]; return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) >= -1e-9; })));
          }
          const u = { id: 1, coords: [0, 0], orientation: null, shape: "ngon", params: { n: 6, r: 10 } }, was = g.measure(u); u.params.r = 20; near(g.measure(u) / was, 4, 1e-12, "a size that was changed in place is noticed"); near(g.farthest(u), 20, 1e-12);
          for (const bad of [{ shape: "ngon", params: { n: 2, r: 1 } }, { shape: "ngon", params: { n: 5.5, r: 1 } }, { shape: "box", params: { w: 0, h: 1 } }, { shape: "box", params: { w: 4, h: 2, round: 3 } }, { shape: "star", params: {} }, { shape: "drawn", params: { corners: [[0, 0], [1, 0]] } }, { shape: "drawn", params: { corners: [[0, 0], [2, 2], [2, 0], [0, 2]] } }, { shape: "drawn", params: { corners: [[0, 0], [1, NaN], [2, 2]] } }])
            assert(g.validateUnit(Object.assign({ id: 1, coords: [0, 0], orientation: null }, bad)).length, JSON.stringify(bad));
        ''')

    def test_room_in_containers_with_bays_and_areas_kept_free(self):
        self.node(r'''
          const dots = v => v.flatMap((a, i) => { const b = v[(i + 1) % v.length]; return Array.from({ length: v.length === 1 ? 1 : 40 }, (_, k) => [a[0] + (b[0] - a[0]) * k / 40, a[1] + (b[1] - a[1]) * k / 40]); }); let fits = 0;
          for (let k = 0; k < 3000; k++) {
            const v = blob(60, 4 + Math.floor(rnd() * 9)), inset = rnd() < 0.5 ? 0 : 2, holes = Array.from({ length: Math.floor(rnd() * 3) }, () => { const x = rnd() * 80 - 40, y = rnd() * 80 - 40, margin = rnd() < 0.5 ? 0 : 1; return rnd() < 0.5 ? { kind: "disk", params: { center: [x, y], R: 2 + rnd() * 10 }, margin } : { kind: "polygon", params: { vertices: blob(12, 3 + Math.floor(rnd() * 5), x, y) }, margin }; });
            const c = { kind: "polygon", dim: 2, params: { R: 60, preset: "custom", vertices: v }, holes, inset }, u = unit(rnd() * 90 - 45, rnd() * 90 - 45), o = g.outline(u), at = dots(o.corners); let s = Infinity;
            for (const p of at) s = Math.min(s, -signed(p, v) - o.round - inset); for (const p of v) s = Math.min(s, signed(p, o.corners) - o.round - inset);
            for (const h of holes) { if (h.kind === "disk") s = Math.min(s, signed(h.params.center, o.corners) - o.round - h.params.R - h.margin); else { const z = h.params.vertices; for (const p of at) s = Math.min(s, signed(p, z) - o.round - h.margin); for (const p of dots(z)) s = Math.min(s, signed(p, o.corners) - o.round - h.margin); } }
            const m = g.containerClearance(u, c); if (s > 0) { fits++; near(m, s, 0.02); } else assert(m < 0.02); if (Math.abs(s) > 0.02) assert.strictEqual(g.isContained(u, c), s > 0);
          }
          assert(fits > 100);
          // Pulling units together: nothing overlaps afterwards, nothing leaves, and nobody ends up farther out.
          for (let k = 0; k < 40; k++) {
            const R = 90, c = { kind: "disk", dim: 2, params: { R }, holes: k % 2 ? [{ kind: "disk", params: { center: [30, 10], R: 12 }, margin: 0 }] : [], inset: 0 }, need = k % 3 ? 0 : 1.5, units = [];
            for (let i = 0; i < 400; i++) { const u = Object.assign(unit(rnd() * 160 - 80, rnd() * 160 - 80), { id: i }); if (g.isContained(u, c) && units.every(x => g.isSeparated(x, u, need))) units.push(u); }
            const at = g.pullIn({ units, small: units.map(() => false), to: [0, 0], passes: 25, step: 9, pinned: k % 4 === 0, need, needSmall: need, container: c }), after = units.map((u, i) => Object.assign({}, u, { coords: at[i] }));
            assert(after.every(u => g.isContained(u, c))); after.forEach((a, i) => after.forEach((b, j) => { if (j > i) assert(g.isSeparated(a, b, need), "pulled into another"); }));
            units.forEach((u, i) => assert(Math.hypot(...at[i]) <= Math.hypot(...u.coords) + 1e-9)); if (k % 4 === 0) assert.deepStrictEqual(at[0], units[0].coords); assert(units.some((u, i) => Math.hypot(...at[i]) < Math.hypot(...u.coords) - 5));
          }
        ''')

    def test_patterns_reach_the_published_numbers(self):
        self.node(r'''
          const cover = (shape, params, need = 0, same = false) => { const p = H.pattern(shape, params, need, same), size = Math.hypot(...p.a) + Math.hypot(...p.b), all = [];      // no two of them overlap, seen a few cells around
            for (let i = -3; i <= 3; i++) for (let j = -3; j <= 3; j++) p.units.forEach(u => all.push(g.canonicalize({ id: 0, coords: [u.at[0] + i * p.a[0] + j * p.b[0], u.at[1] + i * p.a[1] + j * p.b[1]], orientation: [u.turn], shape, params })));
            const mid = all.filter(u => Math.hypot(...u.coords) < size); for (const a of mid) for (const b of all) if (a !== b) assert(g.isSeparated(a, b, need), shape + " overlaps in its pattern");
            near(p.cover, p.units.length * g.measure(all[0]) / Math.abs(p.a[0] * p.b[1] - p.a[1] * p.b[0]), 1e-9); return p.cover; }, r3 = Math.sqrt(3), r2 = Math.SQRT2, r5 = Math.sqrt(5);
          near(cover("disk", { r: 3 }), Math.PI / Math.sqrt(12), 1e-9, "circles"); for (const n of [3, 4, 6]) near(cover("ngon", { n, r: 16 }), 1, 1e-9, n + " sides"); near(cover("box", { w: 30, h: 20 }), 1, 1e-9);
          near(cover("ngon", { n: 5, r: 2 }), (5 - r5) / 3, 1e-6, "pentagons, two by two"); near(cover("ngon", { n: 8, r: 1 }), (4 + 4 * r2) / (5 + 4 * r2), 1e-6, "octagons"); near(cover("ngon", { n: 7, r: 1 }), 0.89269, 1e-5, "heptagons");
          near(cover("box", { w: 30, h: 10, round: 5 }), (200 + Math.PI * 25) / (10 * (20 + 5 * r3)), 1e-6, "capsules");
          near(cover("ngon", { n: 6, r: 16 }, 2), 1.5 * r3 * 256 / (r3 / 2 * (16 * r3 + 2) ** 2), 1e-6, "hexagons with a gap");
          for (const corners of [ELL, [[0, 0], [5, 0], [1, 3]], [[0, 0], [5, 0], [6, 4], [1, 3]], [[0, 0], [2, 1], [0, 2], [0.7, 1]], [[0, 0], [1, 0], [1, 1], [2, 1], [2, 2], [-1, 2], [-1, 1], [0, 1]], [[0, 0], [3, 0], [3, 3], [2, 3], [2, 1], [1, 1], [1, 3], [0, 3]]]) near(cover("drawn", { corners }), 1, 1e-9, JSON.stringify(corners));
          assert.strictEqual(H.pattern("ngon", { n: 3, r: 1 }, 0, true).units.length, 1); near(cover("ngon", { n: 3, r: 1 }, 0, true), 2 / 3, 1e-6, "triangles that all point the same way");
          assert.deepStrictEqual(H.pattern("ngon", { n: 5, r: 2 }, 0, false), H.pattern("ngon", { n: 5, r: 2 }, 0, false), "the same question, the same answer");
        ''')

    def test_whole_runs(self):
        self.node(r'''
          const LIMITS = PLAYCED_LIMITS(K, null), same = (a, b) => assert.strictEqual(K.canonicalJson(a), K.canonicalJson(b)); let n = 0;
          for (const unit of ["square", "rectangle", "hexagon", "triangle", "octagon", "capsule", "custom"]) for (const mode of ["rows", "tangent"]) {
            const k = n++, s = { unit, mode, turn: ["free", "same", "outward"][k % 3], turnBy: k % 2 ? 15 : 0, unitCorners: ELL, unitRound: k % 3 === 1 ? 3 : 0, solveMode: ["fill", "manual", "fit"][k % 3], targetN: k % 3 === 2 ? 10 : 12, stepDown: k % 3 !== 2, shape: ["rectangle", "circle", "hexagon", "square"][k % 4], width: 230, height: 180, R: 120, margin: k % 2 ? 4 : 0, overlap: k % 4 === 3 ? { mode: "units", value: -2 } : { mode: "none", value: 0 }, zones: k % 5 === 2 ? [{ at: [30, 20], r: 20 }] : [], length: k % 2 ? "mm" : "none" };
            const bp = await run(s), sum = K.summarizeRun(bp), why = JSON.stringify([unit, mode, k]), y = LIMITS.yardsticks(bp);
            assert.strictEqual(K.checkLayout(bp).ok, true, why); assert.strictEqual(K.verifyBlueprint(bp, { mode: "fold" }).ok, true, "replay " + why); if (mode === "rows") assert.strictEqual(K.verifyBlueprint(bp, { mode: "recompute" }).ok, true, "worked out again " + why);
            assert(sum.units.placed > 8, why); assert(sum.material.share > 0.5 && sum.material.share <= 1 + 1e-9, why); assert(y && y.known === null, why); if (y.asks === "count") assert(sum.units.placed <= y.limit && (y.rows === null || y.rows <= y.limit), why); else assert(y.limit <= y.mine * (1 + 1e-6), why);
            const role = new Map(bp.unitMeta.map(m => [m.id, m.role])), full = bp.finalUnits.filter(u => role.get(u.id) !== "filler"), need = bp.config.tolerance; full.forEach((a, i) => { full.slice(i + 1).forEach(b => { if (Math.hypot(a.coords[0] - b.coords[0], a.coords[1] - b.coords[1]) < 60) { const d = slow(a, b); assert(d === null ? g.clearance(a, b) > -1e-5 : d > need - 2e-5, why + " " + d); } }); });
            if (s.turn === "same" && mode === "rows") { const t = new Set(full.map(u => JSON.stringify(u.orientation))); assert.strictEqual(t.size, 1, "all the same way"); }
            // The file says what the units were, so the settings come back from it.
            const back = K.cleanSettings(Object.assign({}, s, K.unitSettings(bp.config.legacy.unit, bp.config.legacy.r0))), was = K.cleanSettings(s); same(K.unitOf(back), K.unitOf(was)); assert.strictEqual(back.turn, was.turn); near(back.turnBy, was.turnBy, 1e-9);
            const table = K.positionsTable(bp).trim().split("\r\n"); assert.strictEqual(table.length, bp.finalUnits.length + 1); assert(/,shape,turned_degrees$/.test(table[0])); assert(table.every(l => l.split(",").length === table[0].split(",").length && !/NaN|undefined/.test(l)), why);
            assert(K.formulaText(bp).includes(K.unitWords(bp.config.legacy.unit, bp.config.length)) && !/NaN|undefined/.test(K.formulaText(bp)), K.formulaText(bp));
            const lit = JSON.parse(JSON.stringify(bp)); lit.finalUnits[1].coords = lit.finalUnits[0].coords.slice(); assert.strictEqual(K.checkLayout(lit).ok, false, "a unit that was moved onto another is seen");
          }
        ''')

    def test_the_same_question_gives_the_same_answer(self):
        self.node(r'''
          const [a, b] = [await run({ unit: "hexagon", mode: "rows", solveMode: "fill" }), await run({ unit: "hexagon", mode: "rows", solveMode: "fill" })]; assert.strictEqual(a.hashes.result, b.hashes.result, "the same settings, the same result");
          const size = s => { const it = K.unitSizeSteps(K.cleanSettings(Object.assign({ targetN: 20, attempts: 1 }, s))); let r; do r = it.next(); while (!r.done); return r.value.best; }, w = size({ unit: "rectangle", mode: "rows" }), big = K.withUnitSize(K.cleanSettings({ unit: "rectangle", targetN: 20, mode: "rows", solveMode: "manual" }), w); near(big.unitWidth, 2 * w, 1e-6); near(big.unitWidth / big.unitHeight, 40 / 24, 1e-6);
          assert.strictEqual(K.summarizeRun(await run(big)).units.placed, 20);
        ''')

    def test_settings_words_and_what_did_not_change(self):
        self.node(r'''
          const words = s => K.describeSettings(K.cleanSettings(s)), ask = s => K.checkSettings(Object.assign(K.cleanSettings({}), s)).map(x => x.key).join(), diff = (x, y) => K.changedSettings(x, y).map(c => [c.label, c.from, c.to].join("|"));
          assert.strictEqual(words({}), "55 units, unit radius 16, circle of radius 160, Swirl"); assert.strictEqual(K.requestFrom({}).geometry, undefined, "a run with circles is the run it always was"); assert.strictEqual(JSON.stringify(K.requestFrom({})).includes("shape_"), false);
          assert.strictEqual(words({ unit: "hexagon" }), "55 units, hexagons with sides of 16, circle of radius 160, Swirl"); assert.strictEqual(words({ unit: "square", r0: 10, unitRound: 2 }).split(", ").slice(1, 3).join(", "), "squares with sides of 20, corners rounded by 2");
          assert.strictEqual(words({ unit: "capsule", length: "mm", turn: "outward", turnBy: 30, mode: "rows" }), "55 units, capsules of 40 mm by 24 mm, facing outward, turned by 30\u00b0, circle of radius 160 mm, in rows"); assert(words({ unit: "custom", unitCorners: ELL }).includes("drawn units of 40 by 40")); assert(words({ unit: "custom" }).includes("not drawn yet"));
          assert.strictEqual(ask({ unit: "custom" }), "unitCorners"); assert.strictEqual(ask({ unit: "square", overlap: { mode: "ratio", value: 0.1 } }), "overlap.value"); assert.strictEqual(ask({ unit: "square", overlap: { mode: "ratio", value: -0.1 } }), ""); assert.strictEqual(ask({ unit: "capsule", unitWidth: 0 }), "unitWidth"); assert.strictEqual(ask({ unit: "capsule", r0: null }), "", "its size comes from its width and height"); assert.strictEqual(ask({ overlap: { mode: "ratio", value: 0.1 } }), "");
          assert.deepStrictEqual(diff({}, { unit: "square" }), ["Unit shape|Circle|Square"]); assert.deepStrictEqual(diff({ unit: "square" }, { unit: "square", r0: 12 }), ["Half its side|16|12"]); assert.deepStrictEqual(diff({}, { unitWidth: 90, turnBy: 5 }), [], "what circles do not use is no difference");
          const it = { unit: "capsule" }; assert.strictEqual(K.settingMatters(K.SETTINGS.find(d => d.key === "r0"), it), false); assert.strictEqual(K.settingMatters(K.SETTINGS.find(d => d.key === "r0"), {}), true, "old settings know no other shapes");
          assert.strictEqual(K.flatUnit({ id: 1, coords: [1, 2], params: { r: 3 }, shape: "disk" }).r, 3); assert.strictEqual(K.flatUnit({ id: 1, coords: [1, 2], params: { n: 5, r: 3 }, shape: "ngon" }, "nobody"), null); assert.strictEqual(K.flatUnit({ id: 1, coords: [1, 2, 3], params: { r: 3 }, shape: "disk" }), null);
          const f = K.flatUnit({ id: 1, coords: [5, 5], orientation: [Math.PI / 2], shape: "box", params: { w: 10, h: 4, round: 2 } }, "flat_shapes"); near(f.r, 5, 1e-12); assert.strictEqual(f.form.corners.length, 2); near(Math.abs(f.form.corners[0][1]), 3, 1e-12, "turned by a quarter");
          assert(K.containerOf({ shape: "square", margin: 3 }).inset === 3 && K.containerOf({ bounded: false }) === null); assert.strictEqual(K.unitSettings({ shape: "ngon", params: { n: 7, r: 3 } }, 3), null, "nothing on the list has seven sides");
          const see = PLAYCED_LIMITS(K, null).previews(K.containerOf({}), 16, 0, K.requestFrom({ unit: "triangle" }).config.legacy.unit); assert(see.rows.length > 180 && see.rows.length <= see.limit && see.rows[0].length === 3);
        ''')


class ShapesPageTest(test_run_history.HistoryPageTest):
    def set(self, **fields):
        for key, value in fields.items():
            self.page.evaluate(test_run_history.SET, [key, value])

    def test_chosen_run_saved_and_brought_back(self):
        page = self.page
        self.assertTrue(page.locator("#turnRows").is_hidden() and page.locator("#unitSizeRows").is_hidden(), "nothing extra for circles")
        self.set(unitShapeSelect="capsule", unitSelect="mm", unitWidthNum=50, unitHeightNum=20)
        self.assertTrue(page.locator("#innerRRow").is_hidden() and page.locator("#unitSizeRows").is_visible())
        self.assertIn("Capsules of 50 mm by 20 mm", page.inner_text("#sizeHint"))
        self.go(solveModeSelect="fill", placementMode="rows", maxAttemptsNum=2)
        self.assertTrue(page.evaluate("FDIP.kernel.checkLayout(FDIP.blueprint.get()).ok"))
        want = page.evaluate("FDIP.blueprint.get().hashes.result")
        drawn = page.evaluate("() => { const c = document.querySelector('#viewportGrid canvas') || document.querySelector('canvas'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i + 1] > 90 && d[i] < 90) n++; return n / (d.length / 4); }")
        self.assertGreater(drawn, 0.1, "the shapes are drawn")
        with page.expect_download() as got:
            page.click("#saveRunBtn")
            page.click("#saveRunGo")
        path = got.value.path()
        self.set(unitShapeSelect="hexagon", unitSelect="none")
        self.go()
        page.set_input_files("#openRunFile", {"name": "run.json", "mimeType": "application/json", "buffer": open(path, "rb").read()})
        page.wait_for_function("() => !fileCheck && runRecord && runRecord.opened")
        self.assertIn("replayed and checked", page.inner_text("#staleNote"))
        page.click("#useSettingsBtn")
        self.assertTrue(page.locator("#askBar").is_hidden() if page.locator("#askBar").count() else True, "nothing to ask: everything came back")
        s = page.evaluate("FDIP.getSettings()")
        self.assertEqual((s["unit"], s["unitWidth"], s["unitHeight"], s["length"]), ("capsule", 50, 20, "mm"))
        self.go()
        self.assertEqual(page.evaluate("FDIP.blueprint.get().hashes.result"), want)
        page.evaluate("() => document.querySelectorAll('.modal-backdrop.open, .open').forEach(x => x.classList.remove('open'))")
        self.set(unitShapeSelect="square")
        self.go()
        page.click("#compareRunBtn")
        page.wait_for_selector("#compareBody table")
        text = page.inner_text("#compareBody")
        self.assertIn("Unit shape", text)
        self.assertIn("capsules of 50 mm by 20 mm", text)
        self.assertNotIn("shape_", text)
        self.assertEqual(self.errors, [])

    def test_overlap_is_asked_about_and_yardsticks_offer_rows(self):
        page = self.page
        self.set(unitShapeSelect="hexagon")
        page.evaluate("() => FDIP.setSettings({ 'overlap.mode': 'ratio', 'overlap.value': 0.1 })")
        page.click("#toggleRunBtn")
        self.assertIn("Only circles can overlap", page.inner_text("#askText"))
        page.get_by_role("button", name="Let them touch").click()
        page.wait_for_function("() => !running && FDIP.blueprint.get()")
        self.go(solveModeSelect="fill", placementMode="tangent", maxAttemptsNum=1)
        page.evaluate("() => openResults()")
        page.wait_for_selector("#tryRows")
        self.assertIn("Proven limit", page.inner_text('[data-place="results.yardstick"]'))
        self.assertIn("Best repeating pattern of this shape", page.inner_text('[data-place="results.graph"]'), "the line for circles would be wrong here")
        self.assertLessEqual(page.evaluate("Math.max(...sessions.map(s => s.rEff))"), 160 + 1e-5, "no corner is counted farther out than it is")
        page.click("#tryRows")
        page.wait_for_function("() => !running && FDIP.blueprint.get() && FDIP.blueprint.get().config.legacy.mode === 'rows'")
        self.assertGreater(page.evaluate("FDIP.kernel.summarizeRun(FDIP.blueprint.get()).material.share"), 0.88)
        self.set(solveModeSelect="manual", targetNNum=20)
        self.set(innerRNum="")
        page.click("#toggleRunBtn")
        self.assertIn("Middle to Corner", page.inner_text("#askText"))
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in ShapesPageTest.__dict__]:
    setattr(ShapesPageTest, _name, None)

if __name__ == "__main__":
    unittest.main()
