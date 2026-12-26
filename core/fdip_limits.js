// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// How good is a finished layout? Three yardsticks stand beside it, and each says what kind it is: a limit that is proven, the
// best layout anyone has published, and plain rows worked out here. It counts full-size units only; small fillers have no
// yardstick. Pages carry the text between the two markers. Contract 23.
//
// Sources
// - The proven limit in any container: N. Oler, "An inequality in the geometry of numbers", Acta Mathematica 105 (1961), and
//   J. H. Folkman and R. L. Graham, "A packing inequality for compact convex subsets of the plane", Canad. Math. Bull. 12
//   (1969): points at least 1 apart in a convex shape number at most 2/sqrt(3) * area + perimeter / 2 + 1.
// - Proven best packings of N circles in a circle: Graham 1968, Pirl 1969, Melissen 1994, Fodor 1999, 2000 and 2003,
//   Ekanayake and LaFountain 2024.
// - Best known packings in a circle: data/circles_in_circle.json, which names its source.
// - On an endless plane: equal circles reach pi / sqrt(12) (Thue; Fejes Toth). With small circles of 2/sqrt(3) - 1 of the
//   radius they reach 95.03% (Heppes; N. Bedaride and T. Fernique, arXiv:2002.07168, where 108 x^2 + 288 x - 97 = 0 gives
//   the density divided by pi).

// ==== LIMITS BEGIN ====
const PLAYCED_LIMITS = function (K, DATA) {
  const TAU = 2 * Math.PI, EPS = 1e-9, isNum = (v) => typeof v === "number" && Number.isFinite(v);
  const PLANE = { equal: Math.PI / Math.sqrt(12), withFillers: Math.PI * (Math.sqrt(288 * 288 + 4 * 108 * 97) - 288) / 216 };
  // [N, least distance from the middle to the farthest centre, in units of the spacing], where the best packing is proven.
  // Values without a short formula are cut off, never rounded up.
  const PROOFS = [[2, 0.5], [3, 1 / Math.sqrt(3)], [4, Math.SQRT1_2], [5, 0.5 / Math.sin(TAU / 10)], [6, 1], [8, 0.5 / Math.sin(TAU / 14)],
    [9, 0.5 / Math.sin(TAU / 16)], [10, 1.4065], [11, 0.5 / Math.sin(TAU / 18)], [12, 1.5145], [13, (1 + Math.sqrt(5)) / 2], [14, 1.664], [19, (Math.SQRT2 + Math.sqrt(6)) / 2]];
  const best = DATA && Array.isArray(DATA.ratio) && DATA.ratio.every(isNum) ? DATA.ratio : [];

  // --- Plain geometry of convex shapes
  function hullOf(points) {
    const p = points.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]), turn = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
    const half = (list) => { const h = []; for (const q of list) { while (h.length > 1 && turn(h[h.length - 2], h[h.length - 1], q) <= 0) h.pop(); h.push(q); } h.pop(); return h; };
    return half(p).concat(half(p.reverse()));                       // counter-clockwise
  }
  function shrunk(v, d) {                              // a convex shape with every edge moved inward by d; [] when nothing is left
    let shape = v;
    v.forEach((a, i) => {
      const b = v[(i + 1) % v.length], long = Math.hypot(b[0] - a[0], b[1] - a[1]), nx = -(b[1] - a[1]) / long, ny = (b[0] - a[0]) / long, room = (p) => (p[0] - a[0]) * nx + (p[1] - a[1]) * ny - d, next = [];
      shape.forEach((p, k) => { const q = shape[(k + 1) % shape.length], rp = room(p), rq = room(q); if (rp >= -EPS) next.push(p); if ((rp > EPS && rq < -EPS) || (rp < -EPS && rq > EPS)) { const t = rp / (rp - rq); next.push([p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])]); } });
      shape = next;
    });
    return shape;
  }
  const areaOf = (v) => Math.abs(v.reduce((s, a, i) => { const b = v[(i + 1) % v.length]; return s + a[0] * b[1] - b[0] * a[1]; }, 0)) / 2;
  const aroundOf = (v) => v.reduce((s, a, i) => { const b = v[(i + 1) % v.length]; return s + Math.hypot(b[0] - a[0], b[1] - a[1]); }, 0);

  // At most this many centres, `space` apart, in the part of the container where a centre may be. Holds for every layout.
  const oler = (area, around, space) => Math.floor(2 / Math.sqrt(3) * area / (space * space) + around / (2 * space) + 1 + 1e-7);
  function mostIn(box, r, space) {                     // box: { circle: R } or { corners }, margin already taken off
    if (box.circle !== undefined) {
      const reach = box.circle - r; if (reach < -EPS) return 0;
      let n = oler(Math.PI * reach * reach, TAU * Math.max(0, reach), space);
      for (const [k, least] of PROOFS) if (reach / space < least - EPS) { n = Math.min(n, k - 1); break; }      // k do not fit, so no more than k do either
      return n;
    }
    const room = shrunk(hullOf(box.corners), r);       // the hull is convex and holds the container, so its limit is a limit too
    return room.length ? oler(areaOf(room), aroundOf(room), space) : 0;
  }
  function boxOf(c, scale) {                           // null for a container this cannot judge
    const p = c && c.params, m = c && isNum(c.inset) ? c.inset : 0, R = p && p.R, v = p && (Array.isArray(p.vertices) && p.vertices.length >= 3 ? p.vertices : p.preset === "square" ? [[-R, -R], [R, -R], [R, R], [-R, R]] : null);
    if (!p) return null;
    if (c.kind === "disk") return { box: { circle: R * scale }, margin: m };
    return c.kind === "polygon" && v ? { box: { corners: v.map(q => [q[0] * scale, q[1] * scale]) }, margin: m } : null;
  }
  // Circles that do not overlap cannot cover more than the free area. Weak in a plain circle, but it knows about areas that are
  // kept free and about shapes with a bay, where the limit above only sees the whole. Infinity when circles may overlap.
  function byArea(c, r, space) {
    if (space < 2 * r - 1e-4 * r) return Infinity;
    try { const a = K.getGeometry("default_circle_geometry").containers[c.kind].freeMeasure(c), s = Math.min(r, space / 2) - 1e-5 * r; return a >= 0 ? Math.floor(a / (Math.PI * s * s) + 1e-9) : Infinity; } catch (e) { return Infinity; }
  }
  const zoned = (c) => !!(c.holes && c.holes.length);
  // The table is for touching circles in a circle. Other spacings are the same question with larger or smaller circles.
  const knownCount = (R, r, space) => { const ratio = (R - r + space / 2) / (space / 2); if (!best.length || !(R - r >= -EPS) || ratio > best[best.length - 1]) return null; let n = 0; while (n < best.length && best[n] <= ratio + 1e-9) n++; return n; };
  const knownSize = (n, r, space, margin) => n >= 1 && n <= best.length ? best[n - 1] * space / 2 - space / 2 + r + margin : null;

  // For units that are no circles only the area is a limit: all of them together cannot cover more than the free area. The engine
  // forgives an overlap of a hundred-thousandth, so each unit counts a hair smaller. No table of best layouts covers them.
  const shapesOf = (id) => { try { const g = K.getGeometry(id); return g && typeof g.arrange === "function" && typeof g.outline === "function" ? g : null; } catch (e) { return null; } };
  function byShape(g, unit, c) {
    const o = g.outline(Object.assign({ id: 0, coords: [0, 0], orientation: null }, unit)), each = g.measure(Object.assign({ id: 0, coords: [0, 0], orientation: null }, unit)), least = each - 2e-5 * (aroundOf(o.corners) + TAU * o.round);
    try { const a = K.getGeometry("default_circle_geometry").containers[c.kind].freeMeasure(c); return a >= 0 && least > 0 ? Math.floor(a / least + 1e-9) : a < 0 ? 0 : Infinity; } catch (e) { return Infinity; }
  }
  const inPattern = (g, u, c, need, more) => g.arrange(Object.assign({ container: c, shape: u.shape, params: u.params, need, how: u.how === "same" ? "same" : "free", by: u.by || 0, grid: true }, more)).places;

  // What a container could hold before anything is in it: { rows: [[x, y]], limit }. rows is what plain rows give, a look ahead
  // and no promise about a formula; null when there would be too many to try. limit is proven. Null for a container it cannot judge.
  // unit: { shape, params, how, by } when they are no circles; rows then hold [x, y, turn].
  function previews(c, r, tolerance, unit) {
    if (unit) {
      const g = shapesOf("flat_shapes"); if (!g || !c) return null; const limit = byShape(g, unit, c); if (!isNum(limit)) return null;
      return { limit, rows: limit > 2e4 ? null : inPattern(g, unit, c, Math.max(0, tolerance || 0), { quick: true, maxUnits: 20000 }).map(p => [p.x, p.y, p.turn]) };
    }
    const at = boxOf(c, 1), tol = tolerance || 0, space = 2 * r + tol; if (!at || !(r > 0) || !(space > 0)) return null;
    const round = at.box.circle !== undefined, limit = Math.min(mostIn(round ? { circle: at.box.circle - at.margin } : at.box, round ? r - 1e-6 : r + at.margin - 1e-6, space - 2e-5), byArea(c, r, space)), work = limit * ((round ? 1 : at.box.corners.length) + (c.holes || []).reduce((n, h) => n + (h.params.vertices ? h.params.vertices.length : 1), 0));
    return { limit, rows: work > 1e6 ? null : K.rowArrangement({ container: c, r0: r, tolerance: tol, quick: work > 2e4 }).places };
  }

  // How a run stands: { asks: "count" | "size", mine, rows, known, limit, source, size } or null when there is nothing to compare.
  // Counts are of full-size units; more is better. Sizes are the run's own container size (R); smaller is better.
  function yardsticks(bp) {
    const s = K.summarizeRun(bp), c = bp.winner && bp.winner.container !== undefined ? bp.winner.container : bp.container; if (s && c && s.unit) return shapeSticks(bp, s, c); if (!s || !c || bp.geometry.id !== "default_circle_geometry") return null;
    const role = new Map(bp.unitMeta.map(m => [m.id, m.role])), radii = bp.finalUnits.filter(u => role.get(u.id) !== "filler").map(u => u.params.r), r = radii.length ? Math.max(...radii) : bp.config.unitDefaults.params.r;
    if (!isNum(r) || radii.some(x => Math.abs(x - r) > 1e-9 * r)) return null;
    const allowed = K.layoutTolerance(bp).pair, space = 2 * r + allowed; if (!(space > 0)) return null;
    const fair = space - 2e-5, at = boxOf(c, 1); if (!at) return null;                     // the engine forgives this much, so the limit does too
    const round = at.box.circle !== undefined, tol = bp.config.tolerance || 0, table = { source: DATA && DATA.source, url: DATA && DATA.url };
    if (bp.config.solveMode.id !== "fit") {
      const inner = round ? { circle: at.box.circle - at.margin } : at.box;
      return { asks: "count", mine: s.units.placed, asked: bp.config.solveMode.id === "fill" ? null : s.units.asked, rows: K.rowArrangement({ container: c, r0: r, tolerance: tol }).places.length,
        known: round && !zoned(c) ? knownCount(inner.circle, r, 2 * r + tol) : null, limit: Math.min(mostIn(inner, round ? r - 1e-6 : r + at.margin - 1e-6, fair), byArea(c, r, fair)), table };
    }
    const n = s.units.asked, R = c.params.R, fits = (test, under) => { let lo = 0, hi = 1; if (!Number.isInteger(n) || n < 1) return null; for (let i = 0; !test(hi); i++) { lo = hi; hi *= 1.3; if (i > 40) return null; } for (let i = 0; i < 60 && hi - lo > 1e-7 * hi; i++) { const m = (lo + hi) / 2; if (test(m)) hi = m; else lo = m; } return under ? lo : hi; };      // under: the last size that surely fails, which is what a limit has to be
    const scale = (f) => { const x = K.getGeometry("default_circle_geometry").containers[c.kind].scale(c, f); return x; };
    const rows = fits(f => K.rowArrangement({ container: scale(f), r0: r, tolerance: tol, want: n }).places.length >= n);
    const limit = fits(f => { const b = boxOf(c, f); return byArea(scale(f), r, fair) >= n && mostIn(round ? { circle: b.box.circle - at.margin } : b.box, round ? r - 1e-6 : r + at.margin - 1e-6, fair) >= n; }, true);
    return { asks: "size", mine: R, asked: n, rows: rows === null ? null : rows * R, known: round && !zoned(c) ? knownSize(n, r, 2 * r + tol, at.margin) : null, limit: limit === null ? null : Math.min(R, limit * R), table };
  }
  function shapeSticks(bp, s, c) {
    const g = shapesOf(bp.geometry.id), u = s.unit, role = new Map(bp.unitMeta.map(m => [m.id, m.role])); if (!g || typeof u.shape !== "string" || !u.params) return null;
    try {
      const unit = { shape: u.shape, params: u.params }, each = g.measure(Object.assign({ id: 0, coords: [0, 0], orientation: null }, unit)), full = bp.finalUnits.filter(x => role.get(x.id) !== "filler"); if (full.some(x => Math.abs(g.measure(x) - each) > 1e-6 * each)) return null;
      const need = Math.max(0, bp.config.tolerance || 0), kept = bp.config.legacy.pattern, more = Object.assign({ maxUnits: 20000 }, kept ? { pattern: kept } : {}), free = u.how !== "outward", table = {};      // turned away from the middle is a wish that no pattern can meet
      if (bp.config.solveMode.id !== "fit") return { asks: "count", mine: s.units.placed, asked: bp.config.solveMode.id === "fill" ? null : s.units.asked, rows: free ? inPattern(g, u, c, need, more).length : null, known: null, limit: byShape(g, unit, c), table };
      const n = s.units.asked, R = c.params.R, scale = (f) => K.getGeometry("default_circle_geometry").containers[c.kind].scale(c, f), fits = (test, fine, under) => { let lo = 0, hi = 1; if (!Number.isInteger(n) || n < 1) return null; for (let i = 0; !test(hi); i++) { lo = hi; hi *= 1.2; if (i > 40) return null; } for (let i = 0; i < 60 && hi - lo > fine * hi; i++) { const m = (lo + hi) / 2; if (test(m)) hi = m; else lo = m; } return under ? lo : hi; };
      const rows = free ? fits(f => inPattern(g, u, scale(f), need, Object.assign({ want: n, quick: true }, more)).length >= n, 1e-4) : null, limit = fits(f => byShape(g, unit, scale(f)) >= n, 1e-9, true);
      return { asks: "size", mine: R, asked: n, rows: rows === null ? null : rows * R, known: null, limit: limit === null ? null : Math.min(R, limit * R), table };
    } catch (e) { return null; }
  }
  // The least radius of a circle around N circles of radius r whose centres are `space` apart. Proven for every N.
  function leastCircle(n, r, space) {
    if (!(n >= 1) || !(r > 0)) return 0;
    const a = TAU / Math.sqrt(3); let x = (Math.sqrt(Math.PI * Math.PI + 4 * a * (n - 1)) - Math.PI) / (2 * a);
    for (const [k, least] of PROOFS) if (n >= k) x = Math.max(x, least);
    return r + Math.max(0, space) * x;
  }
  return { PLANE, yardsticks, previews, mostIn, leastCircle, knownCount, knownSize, hullOf, shrunk };
};
// ==== LIMITS END ====
