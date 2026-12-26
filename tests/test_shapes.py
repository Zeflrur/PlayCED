# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Units that are not circles: every distance and area against a slower method written apart from the engine, the patterns against
published numbers, and whole runs from the settings to the saved file."""
import os
import pathlib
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
        return run_node_script(module("fdip_shapes.js", "SHAPES") + module("fdip_limits.js", "LIMITS") + module("fdip_cut.js", "CUT") + module("fdip_board.js", "BOARD") + KIT + "(async () => {" + body + "})().catch(e => { console.error(e); process.exit(1); });")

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
          // Shapes that lock corner to corner, which a search in small steps used to miss: they leave nothing over. The third needs a neighbour in the corner between two others.
          for (const [corners, same] of [[[[-25, 5], [-15, 5], [-15, -5], [-5, -5], [-5, -15], [5, -15], [5, -5], [15, -5], [15, 5], [25, 5], [25, 15], [5, 15], [5, 5], [-5, 5], [-5, 15], [-25, 15]], true], [[[0, 0], [1, 0], [1, 1], [2, 1], [2, 0], [3, 0], [3, 2], [2, 2], [2, 3], [1, 3], [1, 2], [0, 2]].map(p => [p[0] * 10, p[1] * 10]), false], [[[0, 0], [1, 0], [1, 1], [2, 1], [2, 0], [3, 0], [3, 3], [2, 3], [2, 2], [1, 2], [1, 4], [0, 4]].map(p => [p[0] * 10, p[1] * 10]), true]]) near(cover("drawn", { corners }, 0, same), 1, 1e-6, JSON.stringify(corners));
          assert(H.pattern("drawn", { corners: ELL }, 0, true, true).cover <= H.pattern("drawn", { corners: ELL }, 0, true).cover + 1e-9, "the older search is still there for older runs");
          // Rounded labels fit tighter askew on an endless floor, and that is what was tried alone: 17 squares of 50 where a plain grid holds 24. Rows never hold less than the grid.
          for (const [W, H_] of [[297, 210], [300, 200], [600, 400]]) for (const [w, h] of [[60, 30], [50, 50], [85.6, 54]]) for (const gap of [0, 2]) {
            const s = { solveMode: "fill", mode: "rows", shape: "rectangle", width: W, height: H_, unit: "rectangle", unitWidth: w, unitHeight: h, unitRound: 3, stepDown: false, overlap: { mode: gap ? "units" : "none", value: -gap } }, bp = await run(s), got = K.summarizeRun(bp), grid = Math.max(...[[w, h], [h, w]].map(([a, b]) => Math.floor((W + gap + 1e-9) / (a + gap)) * Math.floor((H_ + gap + 1e-9) / (b + gap))));
            assert(got.units.placed >= grid, [W, H_, w, h, gap] + ": " + got.units.placed + " against " + grid); assert.strictEqual(K.checkLayout(bp).ok, true); assert.strictEqual(K.verifyBlueprint(bp, { mode: "recompute" }).ok, true);
            if (W === 300 && w === 50 && !gap) { assert.strictEqual(got.units.placed, 24); assert.strictEqual(got.rows, "A plain grid"); const old = K.requestFrom(Object.assign({ attempts: 1, maxSteps: 400 }, s)); delete old.config.legacy.rowsGrid; assert.strictEqual(K.summarizeRun((await K.runPipeline(old).result).blueprint).units.placed, 17, "a run from before is worked out as it was"); }
          }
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

    def test_rows_fill_up_what_is_left(self):
        self.node(r'''
          let more = 0; for (const [k, unit] of ["custom", "hexagon", "triangle", "capsule", "custom", "octagon"].entries()) {
            const s = { unit, unitCorners: ELL, mode: "rows", solveMode: "fill", stepDown: false, turn: k === 4 ? "same" : "free", shape: ["rectangle", "circle", "hexagon"][k % 3], R: 130, width: 280, height: 190, margin: k % 2 ? 3 : 0, overlap: { mode: "units", value: k % 2 ? -1 : 0 }, zones: [{ at: [35, 15], r: 28 }, { corners: [[-90, -60], [-60, -80], [-50, -40]] }] }, req = K.requestFrom(Object.assign({ attempts: 2, maxSteps: 400 }, s)); assert.strictEqual(req.config.legacy.rowsMore, true);
            const old = JSON.parse(JSON.stringify(req)); delete old.config.legacy.rowsMore; const a = (await K.runPipeline(old).result).blueprint, b = (await K.runPipeline(req).result).blueprint, n = K.summarizeRun(a).units.placed, m = K.summarizeRun(b).units.placed; assert(m >= n, unit); more += m - n;
            for (const bp of [a, b]) { assert.strictEqual(K.checkLayout(bp).ok, true, unit); assert.strictEqual(K.verifyBlueprint(bp, { mode: "recompute" }).ok, true, unit); } if (m > n) assert(/more units where it left room/.test(K.summarizeRun(b).rows), K.summarizeRun(b).rows); assert(!/more units/.test(K.summarizeRun(a).rows));
            if (k === 4) assert.strictEqual(new Set(b.finalUnits.map(u => JSON.stringify(u.orientation))).size, 1, "all the same way, the added ones too");
          }
          assert(more >= 2, "it finds room now and then: " + more);
        ''')

    def test_cut_files(self):
        self.node(r'''
          const NOTCH = [[-20, -20.777352], [20, -20.777352], [20, 19.222648], [11.889796, 20.777352], [2.90052, 11.430801], [14.619931, -1.936634], [16.017999, -15.192947], [-11.410537, -15.934304], [-13.795588, -4.06452], [-2.349765, 9.22381], [-11.982806, 18.589454], [-20, 19.222648]];
          assert.strictEqual(PLAYCED_CUT.movedOutline({ corners: NOTCH, round: 0 }, 3), null, "a notch whose mouth is narrower than the cut: the line would cross itself and cut into the part (KI-48)"); assert(PLAYCED_CUT.movedOutline({ corners: NOTCH, round: 0 }, 2.5));
          for (let k = 0; k < 4000; k++) {                   // no part of a moved line comes nearer to the shape than asked, looked at closely all along
            const v = NOTCH.map(p => [p[0] + (rnd() - 0.5) * 8, p[1] + (rnd() - 0.5) * 8]); if (PLAYCED_BOARD.problems(v).length) continue; const d = (rnd() < 0.7 ? 1 : -1) * (1 + rnd() * 3), m = PLAYCED_CUT.movedOutline({ corners: v, round: 0 }, d); if (!m) continue;
            m.corners.forEach((p, i) => { const q = m.corners[(i + 1) % m.corners.length], b = m.bulge[i], dx = q[0] - p[0], dy = q[1] - p[1], c = Math.hypot(dx, dy), N = b ? 6 : Math.min(40, Math.ceil(c * 2)); for (let t = 0; t < N; t++) { let x = p[0] + dx * t / N, y = p[1] + dy * t / N; if (b) { const h = c * (1 - b * b) / (4 * b), X = (p[0] + q[0]) / 2 - h * dy / c, Y = (p[1] + q[1]) / 2 + h * dx / c, R = c * (1 + b * b) / (4 * Math.abs(b)), w = Math.atan2(p[1] - Y, p[0] - X) + 4 * Math.atan(b) * t / N; x = X + R * Math.cos(w); y = Y + R * Math.sin(w); } near(signed([x, y], v), d, 0.0015, "moved by " + d + " " + JSON.stringify(v)); } });
          }
          const C = PLAYCED_CUT, record = units => ({ geometry: { id: "flat_shapes" }, config: { length: "mm" }, container: null, finalUnits: units.map((u, i) => Object.assign(u, { id: i })), unitMeta: units.map((u, i) => ({ id: i, role: "free" })) }), box = (x, y, w = 10, h = 10) => ({ coords: [x, y], orientation: null, shape: "box", params: { w, h } });
          let apart = 0, over = 0;                           // the cut module measures by itself; here both have to agree
          for (let k = 0; k < 6000; k++) { const a = unit(0, 0), b = unit(rnd() * 50 - 25, rnd() * 50 - 25), want = g.clearance(a, b), p = C.plan(record([a, b]), { keep: "lines" }), hit = p.problems.some(q => q.code === "OVERLAP"); if (want > 0.0005) { apart++; assert(!hit); near(p.figures.leastGap, want, 1e-7); } else if (want < -0.0015) { over++; assert(hit, JSON.stringify([a, b])); } }
          assert(apart > 4000 && over > 500);
          for (const [list, ok] of [[[box(0, 0), box(0, 0)], false], [[box(0, 0), box(5, 0)], false], [[box(0, 0), box(10, 0)], true], [[box(0, 0), box(0, 0, 4, 4)], false], [[box(0, 0, 20, 4), box(0, 0, 4, 20)], false], [[box(0, 0), box(9.9995, 0)], true], [[box(0, 0), box(9.997, 0)], false]]) assert.strictEqual(C.plan(record(list), { keep: "lines" }).ok, ok, JSON.stringify(list.map(u => [u.coords, u.params])));
          // A moved line is everywhere just as far from the shape as asked, inside or outside, with arcs where they belong, and both files hold it.
          let moved = 0, refused = 0;
          for (let k = 0; k < 3000; k++) {
            const u = unit(0, 0), o = g.outline(u), d = [0.1, 0.5, 2, -0.1, -0.5, -2][k % 6]; if (o.corners.length < 2) continue; const m = C.movedOutline(o, d); if (!m) { refused++; continue; } moved++; const dots = [];
            m.corners.forEach((p, i) => { const q = m.corners[(i + 1) % m.corners.length], b = m.bulge[i], dx = q[0] - p[0], dy = q[1] - p[1], c = Math.hypot(dx, dy); for (let t = 0; t < 1; t += 0.1) { if (!b) { dots.push([p[0] + dx * t, p[1] + dy * t]); continue; } const h = c * (1 - b * b) / (4 * b), x = (p[0] + q[0]) / 2 - h * dy / c, y = (p[1] + q[1]) / 2 + h * dx / c, R = c * (1 + b * b) / (4 * Math.abs(b)), w = Math.atan2(p[1] - y, p[0] - x) + 4 * Math.atan(b) * t; dots.push([x + R * Math.cos(w), y + R * Math.sin(w)]); } });
            for (const p of dots) near(signed(p, o.corners) - o.round, d, 1e-6, JSON.stringify(u));
            const p = C.plan(record([u]), { keep: d > 0 ? "units" : "sheet", kerf: 2 * Math.abs(d) }); if (p.ok) for (const kind of ["svg", "dxf"]) assert(C.write(p, kind, k % 2 ? "mm" : "in").length > 100);
          }
          assert(moved > 2000 && refused < 200); assert.strictEqual(C.movedOutline({ corners: [[0, 0], [30, 0], [30, 20], [16, 20], [16, 5], [14, 5], [14, 20], [0, 20]], round: 0 }, 1.5), null, "a slot of 2 has no room for two lines 1.5 from its sides");
          const caps = C.plan(record([{ coords: [20, 12], orientation: null, shape: "box", params: { w: 40, h: 24, round: 12 } }]), { keep: "units", kerf: 0.3 }); near(caps.figures.cutLength, 32 + Math.PI * 24.3, 1e-9); near(caps.figures.kept, 16 * 24 + Math.PI * 144, 1e-9);
          const svg = C.write(caps, "svg", "mm"), dxf = C.write(caps, "dxf", "mm"); assert((svg.match(/A12\.15 12\.15 0 0 0/g) || []).length === 4 && svg.includes("Cut out the shapes.")); assert.strictEqual(C.readDxf(dxf, "mm").lines[0].bulge.filter(b => Math.abs(b - Math.SQRT2 + 1) < 1e-8).length, 4, "four quarter turns");
          assert(C.proof(svg.replace("A12.15 12.15", "A12.16 12.16"), caps, "mm")); assert(C.proof(dxf.replace("0.414213562", "0.42"), caps, "mm"), "a changed arc is noticed");
          assert.strictEqual(C.plan(record([box(0, 0, 10, 0.2)]), { keep: "sheet", kerf: 0.3 }).problems.some(p => p.code === "HOLE_SMALLER_THAN_CUT"), true); assert.strictEqual(C.plan(record([{ coords: [0, 0], orientation: null, shape: "star", params: {} }]), { keep: "lines" }).problems[0].code, "NOT_CIRCLES");
          // A whole run with room for the cut can be cut, and one without cannot.
          const s = { unit: "custom", unitCorners: ELL, mode: "rows", solveMode: "fill", length: "mm", shape: "rectangle", width: 300, height: 220, zones: [{ at: [40, 10], r: 20 }] }, tightRun = await run(s), roomy = await run(Object.assign({}, s, { overlap: { mode: "units", value: -0.4 }, margin: 0.4, fullGap: true }));
          assert(C.plan(tightRun, { keep: "units", kerf: 0.3 }).problems.some(p => p.code === "NO_ROOM_FOR_CUT")); assert(C.plan(tightRun, { keep: "lines", fillers: true }).ok, JSON.stringify(C.plan(tightRun, { keep: "lines", fillers: true }).problems));
          for (const keep of ["units", "sheet"]) { const p = C.plan(roomy, { keep, kerf: 0.3, fillers: true, zones: true, border: true }); assert(p.ok, keep + JSON.stringify(p.problems)); assert(p.figures.leastGap > 0.399 && p.figures.leastRoom > 0.399); for (const kind of ["svg", "dxf"]) C.write(p, kind, "mm"); }
        ''')

    def test_a_drawing_becomes_a_unit(self):
        self.node(r'''
          const B = PLAYCED_BOARD, wavy = Array.from({ length: 200 }, (_, i) => { const t = i / 200 * TAU, R = 20 + 4 * Math.cos(3 * t); return [50 + R * Math.cos(t), 30 + R * Math.sin(t)]; }), u = B.asUnit(wavy);
          assert(u.points.length <= 64 && u.moved > 0 && u.moved < 0.2); assert.strictEqual(g.validateUnit({ id: 0, coords: [0, 0], orientation: null, shape: "drawn", params: { corners: u.points } }).length, 0);
          for (const p of wavy) assert(toEdge([p[0] - u.middle[0], p[1] - u.middle[1]], u.points) <= u.moved + 1e-6); const few = B.asUnit([[0, 0], [10, 0], [10, 4], [0, 4]]); assert.deepStrictEqual([few.moved, few.points.length, few.middle], [0, 4, [5, 2]]); assert.throws(() => B.asUnit([[0, 0], [10, 10], [10, 0], [0, 10]]));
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
          // A limit has to let through what really fits: a hundred squares in a square ten times as wide, one circle in its own size, and in Fit a size that a plain grid shows to be enough.
          const L_ = PLAYCED_LIMITS(K, null), full = await run({ unit: "square", r0: 16, shape: "square", R: 160, mode: "rows", solveMode: "fill", stepDown: false }), alone = await run({ r0: 40, R: 40, mode: "rows", solveMode: "fill", stepDown: false }); assert.strictEqual(K.summarizeRun(full).units.placed, 100); assert.strictEqual(L_.yardsticks(full).limit, 100); assert.strictEqual(L_.yardsticks(alone).limit, 1); assert.strictEqual(L_.previews(K.containerOf({ shape: "square", R: 160 }), 16, 0, { shape: "box", params: { w: 32, h: 32 } }).limit, 100);
          for (const n of [1, 4, 9, 16]) { const y = L_.yardsticks(await run({ unit: "square", r0: 16, shape: "square", targetN: n, mode: "rows", solveMode: "fit", stepDown: false })); assert(y.limit <= 16 * Math.sqrt(n) && y.limit > 15.999 * Math.sqrt(n), n + " squares: " + y.limit); }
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
        page.set_input_files("#openRunFile", {"name": "run.json", "mimeType": "application/json", "buffer": pathlib.Path(path).read_bytes()})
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

    def test_every_setting_comes_back_from_a_file(self):
        """Each setting that shaped a run is in its file, and running what comes back gives the same run (KI-50)."""
        ell, border = [[-14, -14], [26, -14], [26, 2], [2, 2], [2, 26], [-14, 26]], [[-90, -80], [100, -70], [90, 60], [0, 100], [-95, 70]]
        runs = [
            dict(offset=0.5, jitter=0.31, margin=7, solveMode="fill", attempts=3, maxSteps=400, length="mm", r0=13, R=140, mode="tangent", rExpr="r_step * sqrt(n + 0.2)", tExpr="n * 2.4", topSeedCheck=False, fillEach=True, fullGap=True, overlap=dict(mode="units", value=-2), zones=[dict(at=[20, 10], r=9)]),
            dict(solveMode="manual", targetN=21, unit="custom", unitCorners=ell, turn="same", turnBy=30, shape="rectangle", width=300, height=210, margin=3, mode="rows", attempts=2, stepDown=False),
            dict(solveMode="fit", targetN=12, offset=0.25, unit="capsule", unitWidth=31, unitHeight=14, turn="outward", turnBy=10, shape="custom", polygon=border, margin=2, mode="tangent", attempts=2),
            dict(solveMode="manual", targetN=30, bounded=False, mode="raw", unit="square", unitRound=3, r0=9, attempts=1),
            dict(solveMode="fill", unit="rectangle", unitWidth=40, unitHeight=22, unitRound=4, shape="hexagon", R=150, mode="rows", attempts=1, overlap=dict(mode="units", value=-4)),
            dict(solveMode="fit", targetN=9, shape="square", R=100, mode="rows", attempts=1),
            dict(solveMode="fill", r0=24, rowsToo=True, attempts=4),
            dict(solveMode="fit", targetN=8, unit="hexagon", rowsToo=True),
        ]
        seen = self.page.evaluate("""async runs => { const K = FDIP.kernel, used = new Set(), out = [];
          for (const s of runs) { const want = K.cleanSettings(s), bp = (await K.runPipeline(K.requestFrom(want)).result).blueprint; runRecord = null; await openRunFile(new File([K.exportBlueprint(bp)], 'x.json', { type: 'application/json' })); for (let i = 0; i < 600 && (fileCheck || !runRecord || !runRecord.usable); i++) await new Promise(r => setTimeout(r, 50));
            const got = runRecord.usable, shown = runRecord.settings; if (want.solveMode !== 'fit' && K.canonicalJson(Object.assign({}, shown, { params: {} })) !== K.canonicalJson(Object.assign({}, got, { params: {} }))) out.push('the screen has other settings than it gives back'); K.SETTINGS.forEach(d => { if (d.key === 'params' || d.key === 'forces' || !K.settingMatters(d, want)) return; const a = K.canonicalJson(K.getSetting(want, d.key)); if (a !== K.canonicalJson(d.start)) used.add(d.key); if (a !== K.canonicalJson(K.getSetting(got, d.key))) out.push(d.key + ': ' + a + ' came back as ' + K.canonicalJson(K.getSetting(got, d.key))); });
            const again = (await K.runPipeline(K.requestFrom(Object.assign({}, got, { params: {}, forces: want.forces }))).result).blueprint; if (again.hashes.result !== bp.hashes.result) out.push('another result for ' + JSON.stringify(s)); }
          return [out, K.SETTINGS.map(d => d.key).filter(k => !used.has(k))]; }""", runs)
        self.assertEqual(seen[0], [])
        self.assertEqual(seen[1], ["forces", "params"], "a new setting needs a run here that uses it")
        self.assertEqual(self.errors, [])

    def test_each_shape_has_its_own_way_into_the_drawing_window(self):
        page = self.page
        page.wait_for_selector(".border-maker")
        self.assertEqual(page.locator("#shapesCard h4").all_inner_texts(), ["Container", "Unit", "Areas to keep free"])
        for button, kind in ((".border-maker", "border"), ("#unitDrawBtn", "unit"), ("#zonesBtn", "zones")):
            page.click("#shapesCard " + button)
            page.wait_for_selector("#boardCanvas")
            self.assertEqual(page.get_attribute("#boardKind-" + kind, "aria-pressed"), "true")
            page.keyboard.press("Escape")
            page.wait_for_selector("#boardCanvas", state="detached")
        lit = "i => { const c = document.getElementById(i), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let k = 3; k < d.length; k += 4) if (d[k]) n++; return n; }"
        before = page.evaluate(lit, "zonesMini")
        self.assertTrue(all(page.evaluate(lit, i) > 20 for i in ("containerMini", "unitMini", "zonesMini")), "each has a small picture")
        page.evaluate("FDIP.setSettings({ zones: [{ at: [0, 0], r: 60 }] })")
        page.wait_for_timeout(200)
        self.assertGreater(page.evaluate(lit, "zonesMini"), before, "it shows what there is now")
        self.assertEqual(self.errors, [])

    def test_draw_a_unit_place_it_and_cut_it(self):
        page = self.page
        self.set(unitSelect="mm", unitShapeSelect="custom", shapeSelect="rectangle")
        self.assertIn("not drawn yet", page.inner_text("#sizeHint"))
        page.click("#toggleRunBtn")
        self.assertIn("not drawn yet", page.inner_text("#askText"))
        page.click("#askActions button:has-text('Draw your own')")
        page.wait_for_selector("#boardCanvas")
        self.assertEqual(page.locator("#boardList").count(), 0, "one unit has no areas to keep free")
        page.click("#boardTool-shapes")
        page.click("#boardStart-l")
        for box, value in (("#boardWide", 50), ("#boardHigh", 36)):
            page.fill(box, str(value))
            page.press(box, "Tab")
        page.wait_for_function("() => /cover 100/.test(document.getElementById('boardAnswer').innerText)")
        text = page.inner_text("#boardAnswer")
        self.assertIn("50 mm by 36 mm, 6 corners, 1,350 mm\u00b2", text)
        self.assertIn("every second one upside down", text)
        page.click("#boardUse")
        self.assertIn("50 mm by 36 mm, 6 corners", page.inner_text("#unitDrawRow"))
        page.evaluate("() => FDIP.setSettings({ 'overlap.mode': 'units', 'overlap.value': -0.4, margin: 1, stepDown: false })")
        self.go(solveModeSelect="fill", placementMode="rows", maxAttemptsNum=1)
        self.assertGreater(page.evaluate("FDIP.kernel.summarizeRun(FDIP.blueprint.get()).units.placed"), 30)
        page.evaluate("() => openResults()")
        page.click("#openCutFile")
        page.fill("#cutKerf", "0.3")
        page.wait_for_function("() => /This can be cut/.test(document.getElementById('cutAnswer').innerText)")
        self.assertIn("shapes", page.inner_text("#cutFacts"))
        self.assertIn("Drawn units of 50 mm by 36 mm", page.inner_text("#cutWindow"))
        for kind in ("svg", "dxf"):
            with page.expect_download() as got:
                page.click("#cutSave" + kind)
            self.assertGreater(os.path.getsize(got.value.path()), 2000)
        page.evaluate("() => FDIP.closePluginModal()")
        page.click("#unitDrawBtn")
        page.wait_for_selector("#boardCanvas")
        self.assertIn("Is this your unit?", page.inner_text("#boardAnswer"), "it opens with the shape there is")
        page.evaluate("() => FDIP.closePluginModal()")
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
        self.assertIn("Best pattern found: 100.00%", page.inner_text('[data-place="results.graph"]'), "the line for circles would be wrong here")
        self.assertLessEqual(page.evaluate("Math.max(...sessions.map(s => s.rEff))"), 160 + 1e-5, "no corner is counted farther out than it is")
        page.click("#tryRows")
        page.wait_for_function("() => !running && FDIP.blueprint.get() && FDIP.blueprint.get().config.legacy.mode === 'rows'")
        self.assertGreater(page.evaluate("FDIP.kernel.summarizeRun(FDIP.blueprint.get()).material.share"), 0.88)
        self.set(solveModeSelect="manual", targetNNum=20)
        self.set(innerRNum="")
        page.click("#toggleRunBtn")
        self.assertIn("Middle to corner", page.inner_text("#askText"))
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in ShapesPageTest.__dict__]:
    setattr(ShapesPageTest, _name, None)

if __name__ == "__main__":
    unittest.main()
