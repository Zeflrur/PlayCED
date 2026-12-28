// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// The drawing board without a screen: what a drawn border is, whether it is sound, how a click snaps, rounding corners, and
// finding the edge of a shape in a picture. Points are [x, y] with y up, in the numbers of the engine. A border is a list of
// corners in order; the last one joins the first. Areas to keep free are drawn the same way. Contract 24.

// ==== BOARD BEGIN ====
const PLAYCED_BOARD = (function () {
  const TAU = 2 * Math.PI, isNum = (v) => typeof v === "number" && Number.isFinite(v), isPoint = (p) => Array.isArray(p) && isNum(p[0]) && isNum(p[1]);
  const dist = (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1]), side = (a, b, p) => (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]), round = (v) => { const x = +v.toFixed(6); return x === 0 ? 0 : x; };

  // --- Measuring
  function areaOf(v) { let s = 0; v.forEach((a, i) => { const b = v[(i + 1) % v.length]; s += a[0] * b[1] - b[0] * a[1]; }); return s / 2; }      // positive when the corners run counter-clockwise
  function boxOf(v) {
    if (!v.length) return null;
    const lo = [0, 1].map(k => v.reduce((m, p) => Math.min(m, p[k]), Infinity)), hi = [0, 1].map(k => v.reduce((m, p) => Math.max(m, p[k]), -Infinity));
    return { min: lo, max: hi, size: [hi[0] - lo[0], hi[1] - lo[1]], middle: [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2] };
  }
  function onSegment(p, a, b) {                        // the nearest point of a side
    const vx = b[0] - a[0], vy = b[1] - a[1], long = vx * vx + vy * vy, t = long ? Math.max(0, Math.min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / long)) : 0, q = [a[0] + t * vx, a[1] + t * vy];
    return { at: q, away: dist(p, q) };
  }
  // Sides that cross, touch or lie on each other: [[i, j]]. Side i runs from corner i to the next one. open: the last side is missing.
  function crossings(v, open) {
    const n = v.length, last = open ? n - 1 : n, out = [];
    for (let i = 0; i < last; i++) for (let j = i + 1; j < last; j++) {
      const a = v[i], b = v[(i + 1) % n], c = v[j], d = v[(j + 1) % n], apart = (k) => Math.max(a[k], b[k]) < Math.min(c[k], d[k]) || Math.max(c[k], d[k]) < Math.min(a[k], b[k]);
      const joined = j === i + 1 ? [a, b, d] : !open && i === 0 && j === n - 1 ? [c, d, b] : null;
      if (joined) { const [p, q, r] = joined; if (Math.abs(side(p, q, r)) <= 1e-9 * dist(p, q) * dist(q, r) && (p[0] - q[0]) * (r[0] - q[0]) + (p[1] - q[1]) * (r[1] - q[1]) > 0) out.push([i, j]); }      // neighbours only meet in their corner, unless one folds back
      else if (!apart(0) && !apart(1) && side(a, b, c) * side(a, b, d) <= 0 && side(c, d, a) * side(c, d, b) <= 0) out.push([i, j]);
    }
    return out;
  }
  // Two corners in one place, and corners that lie on a straight line, say nothing. They are left out.
  function tidy(v, slack) {
    const box = boxOf(v), s = slack === undefined ? 1e-7 * (box ? Math.hypot(...box.size) : 0) : slack; let out = v.map(p => [p[0], p[1]]), before;
    do { before = out.length; out = out.filter((p, i) => out.length < 2 || dist(p, out[(i + out.length - 1) % out.length]) > s); } while (out.length < before);
    do {
      before = out.length;
      for (let i = 0; i < out.length && out.length > 3; i++) {
        const a = out[(i + out.length - 1) % out.length], p = out[i], b = out[(i + 1) % out.length];
        if (onSegment(p, a, b).away <= s) { out.splice(i, 1); i--; }
      }
    } while (out.length < before);
    return out;
  }
  // What is wrong with a border: [{ code, sides? }]. An empty list means it can be used.
  function problems(v) {
    if (!Array.isArray(v) || !v.every(isPoint)) return [{ code: "NOT_POINTS" }];
    const w = tidy(v); if (w.length < 3) return [{ code: "TOO_FEW", count: v.length }];
    const cross = crossings(w); if (cross.length) return [{ code: "CROSSING", sides: cross }];
    const box = boxOf(w); return Math.abs(areaOf(w)) > 1e-9 * (box.size[0] + box.size[1]) ** 2 ? [] : [{ code: "FLAT" }];
  }
  // A border ready for a run: tidy, counter-clockwise, its middle at 0, 0. R is the distance to the farthest corner. middle is
  // where that middle was, so that whatever belongs to the border can move along.
  function settle(v) {
    const bad = problems(v); if (bad.length) { const e = new Error("This border cannot be used: " + bad[0].code); e.code = bad[0].code; throw e; }
    let w = tidy(v); if (areaOf(w) < 0) w.reverse();
    const mid = boxOf(w).middle; w = w.map(p => [round(p[0] - mid[0]), round(p[1] - mid[1])]);
    return { points: w, R: round(w.reduce((m, p) => Math.max(m, Math.hypot(p[0], p[1])), 0) + 5e-7), middle: mid };
  }
  // A drawn border with its areas as settings of a container, measured from its middle. zones left out: the ones there are stay (kept).
  function asContainer(points, zones, kept) {
    const b = points ? settle(points) : null, list = zones === undefined ? kept || [] : zones, m = b && zones !== undefined ? b.middle : [0, 0]; if (!Array.isArray(list)) throw new Error("The areas to keep free are not a list.");
    const own = list.map(z => { const bad = zoneProblems(z); if (bad.length) { const e = new Error("An area to keep free cannot be used: " + bad[0].code); e.code = bad[0].code; throw e; } return moveZone(z.corners ? { corners: tidy(z.corners) } : z, -m[0], -m[1]); });
    return Object.assign(b ? { polygon: b.points, R: b.R, shape: "custom" } : {}, { zones: own, bounded: true });
  }
  const fromCorner = (v) => { const b = boxOf(v); return b ? v.map(p => [round(p[0] - b.min[0]), round(p[1] - b.min[1])]) : []; };      // measured from its own lower left

  // --- Drawing
  // Where a click lands. step: the grid, or 0. from: the corner before it. straight: lines level, upright or at 45 degrees when
  // the click is within reach of one.
  function snap(p, o) {
    const g = (v) => o.step > 0 ? round(Math.round(v / o.step) * o.step) : v, from = o.from, reach = o.reach || 0;
    if (from && o.straight) {
      const dx = p[0] - from[0], dy = p[1] - from[1];
      if (Math.abs(dy) <= reach && Math.abs(dx) > reach) return { at: [g(p[0]), from[1]], line: "level" };
      if (Math.abs(dx) <= reach && Math.abs(dy) > reach) return { at: [from[0], g(p[1])], line: "upright" };
      if (Math.abs(Math.abs(dx) - Math.abs(dy)) <= reach && Math.abs(dx) > 2 * reach) { const x = g(p[0]); return { at: [x, round(from[1] + Math.sign(dy) * Math.abs(x - from[0]))], line: "slanted" }; }
    }
    return { at: [g(p[0]), g(p[1])], line: null };
  }
  function nearest(v, p, reach) { let best = -1, d = reach; v.forEach((q, i) => { const e = dist(p, q); if (e <= d) { d = e; best = i; } }); return best; }
  function nearestSide(v, p, reach, open) {            // { side, at } or null
    let best = null, d = reach; for (let i = 0; i < v.length - (open ? 1 : 0); i++) { const q = onSegment(p, v[i], v[(i + 1) % v.length]); if (q.away <= d) { d = q.away; best = { side: i, at: q.at }; } }
    return best;
  }
  const toward = (from, length, degrees) => [round(from[0] + length * Math.cos(degrees * TAU / 360)), round(from[1] + length * Math.sin(degrees * TAU / 360))];      // 0 degrees is to the right, 90 up
  const bearing = (a, b) => ({ length: dist(a, b), degrees: ((Math.atan2(b[1] - a[1], b[0] - a[0]) * 360 / TAU) + 360) % 360 });

  // Fewer corners, none of them farther than `slack` from the line that was drawn (Ramer, Douglas and Peucker).
  // The corners of a shape that is to be placed itself: no more than `most` of them, around the middle of its width and height.
  // Returns { points, R, middle, moved }; moved is how far a line may have moved when there were too many. Throws like settle.
  function asUnit(corners, most) {
    const first = settle(corners), size = 2 * first.R, limit = most || 64; if (first.points.length <= limit) return Object.assign(first, { moved: 0 });
    for (let slack = size * 1e-5; slack < size; slack *= 1.25) { const q = simplify(first.points, slack); if (q.length > 2 && q.length <= limit && !problems(q).length) { const s = settle(q); return Object.assign(s, { middle: [first.middle[0] + s.middle[0], first.middle[1] + s.middle[1]], moved: slack }); } }
    const e = new Error("FLAT"); e.code = "FLAT"; throw e;
  }
  function simplify(v, slack, open) {
    if (v.length < 4) return v.map(p => p.slice());
    const thin = (list) => {
      const keep = new Uint8Array(list.length), todo = [[0, list.length - 1]]; keep[0] = keep[list.length - 1] = 1;
      while (todo.length) {
        const [a, b] = todo.pop(); let far = -1, d = slack;
        for (let i = a + 1; i < b; i++) { const e = onSegment(list[i], list[a], list[b]).away; if (e > d) { d = e; far = i; } }
        if (far > 0) { keep[far] = 1; todo.push([a, far], [far, b]); }
      }
      return list.filter((_, i) => keep[i]);
    };
    if (open) return thin(v).map(p => p.slice());
    // A closed line has no ends: start at two corners that surely stay, the one farthest from the middle and the one farthest from that.
    const mid = boxOf(v).middle, farthest = (q) => v.reduce((m, p, i) => dist(p, q) > dist(v[m], q) ? i : m, 0), i = farthest(mid), j = farthest(v[i]), a = Math.min(i, j), b = Math.max(i, j);
    if (a === b) return v.map(p => p.slice());
    return thin(v.slice(a, b + 1)).slice(0, -1).concat(thin(v.slice(b).concat(v.slice(0, a + 1))).slice(0, -1)).map(p => p.slice());
  }

  // Rounds every corner. A round is drawn as short straight sides that never take in more room than the true round would, so a
  // unit that fits the drawing fits the real thing. A round takes at most half of a side.
  function roundCorners(v, r) {
    let w = tidy(v); if (w.length < 3 || !(r > 0)) return w; const turned = areaOf(w) < 0; if (turned) w = w.slice().reverse();
    const n = w.length, out = [];
    w.forEach((p, i) => {
      const a = w[(i + n - 1) % n], b = w[(i + 1) % n], la = dist(a, p), lb = dist(p, b), u = [(p[0] - a[0]) / la, (p[1] - a[1]) / la], q = [(b[0] - p[0]) / lb, (b[1] - p[1]) / lb];
      const turn = Math.atan2(u[0] * q[1] - u[1] * q[0], u[0] * q[0] + u[1] * q[1]), t = Math.min(r * Math.tan(Math.abs(turn) / 2), la / 2, lb / 2), own = t / Math.tan(Math.abs(turn) / 2);
      if (Math.abs(turn) < 0.12 || !(t > 0)) { out.push(p.slice()); return; }
      const s = Math.sign(turn), start = [p[0] - u[0] * t, p[1] - u[1] * t], c = [start[0] - u[1] * s * own, start[1] + u[0] * s * own], k = Math.max(2, Math.ceil(Math.abs(turn) / (TAU / 48))), a0 = Math.atan2(start[1] - c[1], start[0] - c[0]);
      if (s > 0) for (let j = 0; j <= k; j++) out.push([c[0] + own * Math.cos(a0 + turn * j / k), c[1] + own * Math.sin(a0 + turn * j / k)]);
      else {                                           // an inner corner: the sides stay on our side of the round
        out.push(start); const R = own / Math.cos(turn / k / 2);
        for (let j = 0; j < k; j++) out.push([c[0] + R * Math.cos(a0 + turn * (j + 0.5) / k), c[1] + R * Math.sin(a0 + turn * (j + 0.5) / k)]);
        out.push([p[0] + q[0] * t, p[1] + q[1] * t]);
      }
    });
    const done = tidy(out.map(p => p.map(round))); return turned ? done.reverse() : done;
  }

  // Shapes to start from, w wide and h high, with their lower left at 0, 0. Some keep their proportions and only take the width.
  const around = (n, far, first) => { const v = Array.from({ length: n }, (_, i) => [far(i) * Math.cos(first + i * TAU / n), far(i) * Math.sin(first + i * TAU / n)]), b = boxOf(v); return v.map(p => [p[0] - b.min[0], p[1] - b.min[1]]); };
  const STARTS = [
    { id: "rectangle", name: "Rectangle", make: (w, h) => [[0, 0], [w, 0], [w, h], [0, h]] },
    { id: "oval", name: "Circle or oval", make: (w, h) => Array.from({ length: 48 }, (_, i) => [w / 2 + w / 2 * Math.cos(i * Math.PI / 24), h / 2 + h / 2 * Math.sin(i * Math.PI / 24)]) },
    { id: "hexagon", name: "Hexagon", make: (w) => around(6, () => w / 2, 0) },
    { id: "l", name: "L shape", make: (w, h) => [[0, 0], [w, 0], [w, h / 2], [w / 2, h / 2], [w / 2, h], [0, h]] },
    { id: "u", name: "U shape", make: (w, h) => [[0, 0], [w, 0], [w, h], [w * 2 / 3, h], [w * 2 / 3, h / 2], [w / 3, h / 2], [w / 3, h], [0, h]] },
    { id: "t", name: "T shape", make: (w, h) => [[w / 3, 0], [w * 2 / 3, 0], [w * 2 / 3, h * 2 / 3], [w, h * 2 / 3], [w, h], [0, h], [0, h * 2 / 3], [w / 3, h * 2 / 3]] },
    { id: "plus", name: "Plus", make: (w, h) => { const a = w / 3, b = h / 3; return [[a, 0], [2 * a, 0], [2 * a, b], [w, b], [w, 2 * b], [2 * a, 2 * b], [2 * a, h], [a, h], [a, 2 * b], [0, 2 * b], [0, b], [a, b]]; } },
    { id: "star", name: "Star", make: (w) => { const r = w / 2 / Math.cos(TAU / 20); return around(10, (i) => i % 2 ? r * 0.381966 : r, TAU / 4); } },      // the inner corners lie where the long sides of the star cross
    { id: "triangle", name: "Triangle", make: (w, h) => [[0, 0], [w, 0], [w / 2, h]] },
    { id: "cut", name: "Cut corners", make: (w, h) => { const c = Math.min(w, h) / 4; return [[c, 0], [w - c, 0], [w, c], [w, h - c], [w - c, h], [c, h], [0, h - c], [0, c]]; } },
    { id: "half", name: "Half circle", make: (w) => { const r = w / 2; return Array.from({ length: 37 }, (_, i) => [r + r * Math.cos(i * Math.PI / 36), r * Math.sin(i * Math.PI / 36)]); } },
  ].map(s => ({ id: s.id, name: s.name, make: (w, h) => s.make(w, h).map(p => p.map(round)) }));

  // --- An outline by a rule: how far the edge is from the middle, for every direction a, from 0 to a full turn. It never crosses itself.
  const OUTLINES = [
    ["flower", "Flower", "1 + 0.15 * cos(6 * a)"], ["gear", "Gear", "1 + 0.08 * max(-1, min(1, 3 * sin(12 * a)))"], ["squircle", "Between circle and square", "(abs(cos(a)) ^ 4 + abs(sin(a)) ^ 4) ^ (-1 / 4)"], ["sides", "Any number of sides", "cos(pi / 7) / cos(a % (tau / 7) - pi / 7)"],
    ["clover", "Clover", "0.65 + 0.35 * abs(cos(2 * a))"], ["egg", "Egg", "1 / sqrt(cos(a) ^ 2 / (1.3 + 0.2 * cos(a)) ^ 2 + sin(a) ^ 2)"], ["heart", "Heart", "1.35 - 0.85 * sin(a) + 0.5 * sin(a) * sqrt(abs(cos(a))) / (sin(a) + 1.4)"], ["saw", "Saw blade", "1 + 0.12 * (a * 24 / tau % 1)"],
  ].map(([id, name, text]) => ({ id, name, text }));
  // f: a function of the angle. Gives { ok, corners, lost } across as wide as asked, or { ok: false, at } with the direction where it gives no length.
  function outlineBy(f, across, most) {
    const n = 2880, r = Array.from({ length: n }, (_, i) => f(i * TAU / n)), bad = r.findIndex(v => !isNum(v) || v <= 0); if (bad >= 0) return { ok: false, at: bad * TAU / n, value: r[bad] };
    const all = r.map((v, i) => [v * Math.cos(i * TAU / n), v * Math.sin(i * TAU / n)]), b = boxOf(all), k = across / b.size[0]; if (!isNum(k) || !(k > 0)) return { ok: false, at: 0, value: NaN }; const v = all.map(p => [(p[0] - b.min[0]) * k, (p[1] - b.min[1]) * k]);
    for (let slack = across / 4000; ; slack *= 1.6) { const thin = simplify(v, slack); if (thin.length <= (most || 400)) { const own = boxOf(thin), fit = across / own.size[0], out = thin.map(p => p.map((c, i) => round((c - own.min[i]) * fit))); return problems(out).length ? { ok: false, at: 0, value: NaN } : { ok: true, corners: out, lost: slack }; } }
  }

  // --- Steps back and forward. A state is plain data.
  function history(first, most) {
    const copy = (s) => JSON.parse(JSON.stringify(s)); let list = [copy(first)], at = 0;
    return { now: () => copy(list[at]), canUndo: () => at > 0, canRedo: () => at < list.length - 1,
      push(s) { if (JSON.stringify(s) === JSON.stringify(list[at])) return; list = list.slice(0, at + 1).concat([copy(s)]).slice(-(most || 200)); at = list.length - 1; },
      undo() { if (at > 0) at--; return copy(list[at]); }, redo() { if (at < list.length - 1) at++; return copy(list[at]); } };
  }

  // --- A shape in a picture. picture: { width, height, data } with four bytes for each dot, as a canvas gives it. The shape is
  // everything joined to the dot at x, y whose colour is about the same. tolerance: 0 to 255. Holes inside it are ignored.
  // Returns { points, dots, atEdge, holes: [{ points, dots }] }, points in dots from the left and from the TOP, or null for a
  // click outside the picture. holes are the larger openings in the shape.
  function shapeAt(picture, x, y, tolerance) {
    const { width: w, height: h, data } = picture, x0 = Math.floor(x), y0 = Math.floor(y); if (!(x0 >= 0 && y0 >= 0 && x0 < w && y0 < h)) return null;
    const shade = (i, k) => { const a = data[i * 4 + 3] / 255; return data[i * 4 + k] * a + 255 * (1 - a); }, first = y0 * w + x0, want = [0, 1, 2].map(k => shade(first, k)), alike = (i) => { for (let k = 0; k < 3; k++) if (Math.abs(shade(i, k) - want[k]) > tolerance) return false; return true; };
    // 0: not looked at. 1: the shape. 2: the ground around it. 3 and up: one opening each.
    const mark = new Int32Array(w * h), flood = (from, name, fits, corners) => {
      const todo = from.slice(); from.forEach(i => { mark[i] = name; }); let dots = 0, top = w * h, atEdge = false;
      while (todo.length) {
        const i = todo.pop(), px = i % w, py = (i - px) / w; dots++; if (i < top) top = i; if (px === 0 || py === 0 || px === w - 1 || py === h - 1) atEdge = true;
        const visit = (dx, dy) => { const a = px + dx, b = py + dy, j = b * w + a; if (a >= 0 && b >= 0 && a < w && b < h && !mark[j] && fits(j)) { mark[j] = name; todo.push(j); } };
        visit(-1, 0); visit(1, 0); visit(0, -1); visit(0, 1); if (corners) { visit(-1, -1); visit(1, -1); visit(-1, 1); visit(1, 1); }
      }
      return { dots, top, atEdge };
    };
    const edgeOf = (name, top) => {                      // walk round it along the edges of the dots, with it always on the right hand
      const inside = (a, b) => a >= 0 && b >= 0 && a < w && b < h && mark[b * w + a] === name, DX = [1, 0, -1, 0], DY = [0, 1, 0, -1], sx = top % w, sy = (top - sx) / w, points = []; let cx = sx, cy = sy, d = 0;
      const ahead = (dir, hand) => { const [a, b] = [[[0, -1], [0, 0]], [[0, 0], [-1, 0]], [[-1, 0], [-1, -1]], [[-1, -1], [0, -1]]][dir][hand]; return inside(cx + a, cy + b); };      // hand 0 left, 1 right
      do {
        points.push([cx, cy]); do { cx += DX[d]; cy += DY[d]; if (cx === sx && cy === sy) break; } while (!ahead(d, 0) && ahead(d, 1));      // straight on
        if (ahead(d, 1)) d = (d + 3) % 4; else d = (d + 1) % 4;
      } while (!(cx === sx && cy === sy) && points.length < 4 * w * h);
      return points;
    };
    const shape = flood([first], 1, alike, false), rim = [], holes = [], small = Math.max(30, shape.dots * 0.0005);
    for (let i = 0; i < w; i++) for (const j of [i, (h - 1) * w + i]) if (!mark[j]) { mark[j] = 2; rim.push(j); }
    for (let i = 0; i < h; i++) for (const j of [i * w, i * w + w - 1]) if (!mark[j]) { mark[j] = 2; rim.push(j); }
    flood(rim, 2, () => true, true);
    for (let i = 0, name = 3; i < mark.length; i++) if (!mark[i]) { const f = flood([i], name, () => true, false); if (f.dots >= small) holes.push({ points: edgeOf(name, f.top), dots: f.dots }); name++; }
    return { points: edgeOf(1, shape.top), dots: shape.dots, atEdge: shape.atEdge, holes: holes.sort((p, q) => q.dots - p.dots).slice(0, 200) };
  }

  // --- Areas to keep free: { at: [x, y], r } or { corners }. In a list they may touch, overlap and stick out of the border.
  const zoneProblems = (z) => z && z.corners !== undefined ? problems(z.corners) : z && isPoint(z.at) && isNum(z.r) && z.r > 0 ? [] : [{ code: "NOT_POINTS" }];
  const moveZone = (z, dx, dy) => z.corners ? { corners: z.corners.map(p => [round(p[0] + dx), round(p[1] + dy)]) } : { at: [round(z.at[0] + dx), round(z.at[1] + dy)], r: z.r };
  const inside = (p, v) => { let on = false; v.forEach((a, i) => { const b = v[(i + 1) % v.length]; if ((a[1] > p[1]) !== (b[1] > p[1]) && p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]) on = !on; }); return on; };
  const inZone = (p, z) => z.corners ? inside(p, z.corners) : dist(p, z.at) <= z.r;
  // The same area, turned around a point: n areas in all, evenly spread over a full turn.
  function repeatRound(z, n, middle) {
    return Array.from({ length: n }, (_, k) => { const c = Math.cos(k * TAU / n), s = Math.sin(k * TAU / n), turn = (p) => [round(middle[0] + (p[0] - middle[0]) * c - (p[1] - middle[1]) * s), round(middle[1] + (p[0] - middle[0]) * s + (p[1] - middle[1]) * c)]; return z.corners ? { corners: z.corners.map(turn) } : { at: turn(z.at), r: z.r }; });
  }

  // --- Turning, mirroring and stretching: a border as { corners }, or an area in either form.
  // The middle of the material. Unlike the middle of the box it stays where it is while a shape turns, so a full turn in steps
  // brings every corner back.
  function balance(z) {
    if (!z.corners) return z.at.slice(); const v = z.corners, a = areaOf(v); if (!v.length) return [0, 0]; if (!(Math.abs(a) > 1e-9 * Math.hypot(...boxOf(v).size) ** 2)) return boxOf(v).middle;
    const o = v[0]; let x = 0, y = 0; v.forEach((p, i) => { const q = v[(i + 1) % v.length], c = (p[0] - o[0]) * (q[1] - o[1]) - (q[0] - o[0]) * (p[1] - o[1]); x += (p[0] + q[0] - 2 * o[0]) * c; y += (p[1] + q[1] - 2 * o[1]) * c; }); return [o[0] + x / (6 * a), o[1] + y / (6 * a)];
  }
  const each = (z, f) => { const g = (p) => f(p).map(round); return z.corners ? Object.assign({}, z, { corners: z.corners.map(g) }) : { at: g(z.at), r: z.r }; };
  function turnZone(z, degrees, middle) {              // counter-clockwise; quarter turns are exact
    const q = ((degrees % 360) + 360) % 360, m = middle || balance(z), [c, s] = q % 90 ? [Math.cos(q * TAU / 360), Math.sin(q * TAU / 360)] : [[1, 0], [0, 1], [-1, 0], [0, -1]][q / 90];
    return each(z, (p) => [m[0] + (p[0] - m[0]) * c - (p[1] - m[1]) * s, m[1] + (p[0] - m[0]) * s + (p[1] - m[1]) * c]);
  }
  function mirrorZone(z, k, at) {                      // k 0: left to right, 1: top to bottom; around the line through at, else through its own middle
    const m = at || (z.corners ? boxOf(z.corners).middle : z.at), f = each(z, (p) => { const a = p.slice(); a[k] = 2 * m[k] - p[k]; return a; }); if (f.corners) f.corners.reverse(); return f;
  }
  function stretchZone(z, by, from) {                  // by: [across, up], both above 0; from: the point that stays. A round area stays round
    const f = each(z, (p) => [0, 1].map(k => from[k] + (p[k] - from[k]) * by[k])); if (!f.corners) f.r = round(z.r * Math.sqrt(by[0] * by[1])); return f;
  }
  // By how many degrees a shape has to turn until its longest side is level: never more than a quarter turn. For shapes from a photo.
  function levelBy(corners) {                          // of sides that are equally long, the one that is nearest to level
    const v = tidy(corners); if (v.length < 3) return 0; const sides = v.map((a, i) => bearing(a, v[(i + 1) % v.length])), long = Math.max(0, ...sides.map(q => q.length));
    return round(sides.filter(q => q.length > long * 0.999).map(q => { const d = q.degrees % 180; return d > 90 ? 180 - d : -d; }).reduce((m, d) => Math.abs(d) < Math.abs(m) - 1e-6 ? d : m, 90)) || 0;
  }

  // The same area mirrored left to right, top to bottom and both, around a point. One that lies on the line itself stays one.
  function repeatCorners(z, middle) {
    const flip = (q, k) => { const f = (p) => { const a = p.slice(); a[k] = round(2 * middle[k] - p[k]); return a; }; return q.corners ? { corners: q.corners.map(f).reverse() } : { at: f(q.at), r: q.r }; }, key = (q) => { const b = q.corners ? boxOf(q.corners) : null; return JSON.stringify(q.corners ? [b.min.map(round), b.max.map(round), q.corners.map(String).sort()] : [q.at, q.r]); }, seen = new Set();
    return [z, flip(z, 0), flip(z, 1), flip(flip(z, 0), 1)].filter(q => !seen.has(key(q)) && seen.add(key(q)));
  }

  // --- Painting: what a brush covers, and shapes joined to each other or cut out of each other.
  function hull(points) {                              // the convex shape around some points, counter-clockwise
    const v = points.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]), half = (list) => { const h = []; list.forEach(p => { while (h.length > 1 && side(h[h.length - 2], h[h.length - 1], p) <= 0) h.pop(); h.push(p); }); return h.slice(0, -1); };
    return half(v).concat(half(v.slice().reverse()));
  }
  // The pieces a brush covers on its way along a line, each of them convex. tip: "round" or "square".
  function sweep(line, width, tip) {
    const r = width / 2, dab = tip === "square" ? [[-r, -r], [r, -r], [r, r], [-r, r]] : Array.from({ length: 32 }, (_, i) => [r * Math.cos((i + 0.5) * TAU / 32) / Math.cos(TAU / 64), r * Math.sin((i + 0.5) * TAU / 32) / Math.cos(TAU / 64)]);      // a round one is drawn around the true round, so nothing that was painted is missed
    const at = (p) => dab.map(d => [round(p[0] + d[0]), round(p[1] + d[1])]), way = line.length > 2 ? simplify(line, width * 0.02, true) : line;
    return way.length < 2 || way.every(p => dist(p, way[0]) < width * 1e-3) ? [at(way[0])] : way.slice(1).map((p, i) => hull(at(way[i]).concat(at(p))));
  }
  // Closed lines in, closed lines out. sets: each a list of closed lines; where they lie inside each other they take turns, so a second
  // one is a hole. rule(has) says for one place whether it belongs to the answer; has(k) whether it lies in set k. Returns the
  // pieces, largest first: { corners, holes: [corners] }. Corners that nothing touches come back exactly as they were.
  // How: cut every side where another one meets it, keep the bits that have the answer on one hand only, and join them up.
  function combine(sets, rule) {
    const all = sets.flat(2); if (!all.length) return []; const size = Math.hypot(...boxOf(all).size), tol = Math.max(2e-6, size * 1e-7), spots = [], cells = new Map(), W = 67108864;
    const name = (p) => {                                // one number for every place; what is closer than tol is the same place
      const i = Math.floor(p[0] / tol), j = Math.floor(p[1] / tol); let list = null;
      for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) { list = cells.get((i + a) * W + j + b + W / 2); if (list) for (const k of list) if (dist(spots[k], p) <= tol) return k; }
      const key = i * W + j + W / 2; if (cells.has(key)) cells.get(key).push(spots.length); else cells.set(key, [spots.length]); spots.push([p[0], p[1]]); return spots.length - 1;
    };
    const rings = sets.map(set => set.map(v => v.map(name))), sides = [];
    rings.forEach(set => set.forEach(v => v.forEach((a, i) => { const b = v[(i + 1) % v.length], p = spots[a], q = spots[b]; sides.push({ a, b, p, q, lo: [Math.min(p[0], q[0]) - tol, Math.min(p[1], q[1]) - tol], hi: [Math.max(p[0], q[0]) + tol, Math.max(p[1], q[1]) + tol], cuts: [] }); })));
    const order = sides.filter(s => s.a !== s.b).sort((s, t) => s.lo[0] - t.lo[0]), cut = (s, k) => { if (k !== s.a && k !== s.b && !s.cuts.includes(k)) s.cuts.push(k); };
    order.forEach((s, i) => {
      for (let j = i + 1; j < order.length && order[j].lo[0] <= s.hi[0]; j++) {
        const t = order[j]; if (t.lo[1] > s.hi[1] || t.hi[1] < s.lo[1]) continue; let met = false;
        [[s, t], [t, s]].forEach(([x, y]) => [x.a, x.b].forEach(k => { if (k === y.a || k === y.b) met = true; else if (onSegment(spots[k], y.p, y.q).away <= tol) { cut(y, k); met = true; } }));
        if (met) continue; const d1 = side(t.p, t.q, s.p), d2 = side(t.p, t.q, s.q), d3 = side(s.p, s.q, t.p), d4 = side(s.p, s.q, t.q); if (d1 * d2 >= 0 || d3 * d4 >= 0) continue;
        const f = d1 / (d1 - d2), k = name([s.p[0] + f * (s.q[0] - s.p[0]), s.p[1] + f * (s.q[1] - s.p[1])]); cut(s, k); cut(t, k);
      }
    });
    // Every side with its cuts in order. From here on only these places count, for the lines and for the question what lies inside.
    let at = 0; const bits = new Map(), lines = rings.map(set => set.map(v => v.flatMap(() => { const s = sides[at++], way = (k) => dist(spots[k], s.p); if (s.a === s.b) return []; const row = [s.a].concat(s.cuts.sort((x, y) => way(x) - way(y))); row.forEach((k, i) => { const b = i + 1 < row.length ? row[i + 1] : s.b; if (k !== b) bits.set(Math.min(k, b) * W + Math.max(k, b), [k, b]); }); return row; }).map(k => spots[k])));
    const boxes = lines.map(set => boxOf(set.flat())), from = new Map(), has = (p) => (k) => { const b = boxes[k]; if (!b || p[0] < b.min[0] || p[0] > b.max[0] || p[1] < b.min[1] || p[1] > b.max[1]) return false; let on = false; lines[k].forEach(v => { if (inside(p, v)) on = !on; }); return on; };
    bits.forEach(([a, b]) => {
      const p = spots[a], q = spots[b], m = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2], h = Math.min(1e-4, tol / 10 / dist(p, q)), n = [(p[1] - q[1]) * h, (q[0] - p[0]) * h], left = !!rule(has([m[0] + n[0], m[1] + n[1]])), right = !!rule(has([m[0] - n[0], m[1] - n[1]]));
      if (left === right) return; const e = left ? [a, b] : [b, a], w = { to: e[1], dir: Math.atan2(spots[e[1]][1] - spots[e[0]][1], spots[e[1]][0] - spots[e[0]][0]), used: false }; if (from.has(e[0])) from.get(e[0]).push(w); else from.set(e[0], [w]);
    });
    // Join them up with the answer always on the left. Where several leave from one place, the first one clockwise goes on.
    const loops = [], fail = () => { const e = new Error("These shapes cannot be joined."); e.code = "JOIN"; throw e; };
    from.forEach((list, start) => list.forEach(first => {
      if (first.used) return; const row = [start]; let e = first;
      for (;;) {
        e.used = true; const seen = row.indexOf(e.to); if (seen >= 0) { loops.push(row.splice(seen).map(k => spots[k])); if (!row.length) return; }      // back at a place: that part is closed
        row.push(e.to); const back = e.dir + Math.PI, next = (from.get(e.to) || []).filter(w => !w.used).map(w => [((back - w.dir) % TAU + TAU) % TAU || TAU, w]).sort((x, y) => x[0] - y[0])[0]; if (!next) fail(); e = next[1];
      }
    }));
    const least = 1e-9 * size * size, sound = loops.map(v => tidy(v.map(p => p.map(round)))).filter(v => v.length > 2 && Math.abs(areaOf(v)) > least), pieces = sound.filter(v => areaOf(v) > 0).sort((a, b) => areaOf(b) - areaOf(a)).map(corners => ({ corners, holes: [] }));
    sound.filter(v => areaOf(v) < 0).forEach(v => { const l = v.map((p, i) => dist(p, v[(i + 1) % v.length])), i = l.indexOf(Math.max(...l)), p = v[i], q = v[(i + 1) % v.length], m = [(p[0] + q[0]) / 2 + (p[1] - q[1]) * 1e-4, (p[1] + q[1]) / 2 + (q[0] - p[0]) * 1e-4], home = pieces.filter(b => inside(m, b.corners)).pop(); if (home) home.holes.push(v.slice().reverse()); });
    return pieces;
  }
  // Pieces with holes, cut through each hole until none is left: closed lines that touch and cover the same.
  function withoutHoles(pieces) {
    return pieces.flatMap(({ corners, holes }) => {
      if (!holes.length) return [corners]; const b = boxOf(corners), x = boxOf(holes[0]).middle[0], half = [[b.min[0] - 1, b.min[1] - 1], [x, b.min[1] - 1], [x, b.max[1] + 1], [b.min[0] - 1, b.max[1] + 1]], own = [corners].concat(holes);
      return withoutHoles(combine([own, [half]], has => has(0) && has(1)).concat(combine([own, [half]], has => has(0) && !has(1))));
    });
  }
  const linesOf = (z) => [z.corners || Array.from({ length: 48 }, (_, i) => [round(z.at[0] + z.r / Math.cos(TAU / 96) * Math.cos((i + 0.5) * TAU / 48)), round(z.at[1] + z.r / Math.cos(TAU / 96) * Math.sin((i + 0.5) * TAU / 48))])];      // a round area as corners, never smaller than it was
  const areasOf = (pieces) => withoutHoles(pieces).map(corners => ({ corners })).filter(z => !zoneProblems(z).length);
  const meets = (z, sets) => combine([linesOf(z)].concat(sets), has => has(0) && sets.some((_, k) => has(k + 1))).length > 0;
  // Areas to keep free after a stroke of the brush. A new stroke joins the areas it touches, if they have corners; rubbing out takes away from any.
  function paintZones(zones, pieces, off) {
    const sets = pieces.map(p => [p]), hit = zones.map(z => (off || z.corners) && !z.open && meets(z, sets)); if (off && !hit.includes(true)) return zones;
    if (off) return zones.flatMap((z, i) => hit[i] ? areasOf(combine([linesOf(z)].concat(sets), has => has(0) && !sets.some((_, k) => has(k + 1)))) : [z]);
    return zones.filter((z, i) => !hit[i]).concat(areasOf(combine(sets.concat(zones.filter((z, i) => hit[i]).map(linesOf)), has => sets.some((_, k) => has(k)) || zones.filter((z, i) => hit[i]).some((_, k) => has(sets.length + k)))));
  }
  // One border or unit after a stroke: { corners, holes, lost }. lost: how many pieces fell off or lie apart. null when nothing is left.
  function paintShape(corners, pieces, off) {
    const sets = pieces.map(p => [p]), any = (has) => sets.some((_, k) => has(k + 1)), out = combine([corners.length ? [corners] : []].concat(sets), has => off ? has(0) && !any(has) : has(0) || any(has)); if (!out.length) return null; return { corners: out[0].corners, holes: out[0].holes, lost: out.length - 1 };
  }
  // The other way round: everything within lo and hi that was not kept free is kept free, and the areas become the room.
  const reverseZones = (zones, lo, hi) => areasOf(combine([[[[lo[0], lo[1]], [hi[0], lo[1]], [hi[0], hi[1]], [lo[0], hi[1]]]]].concat(zones.map(linesOf)), has => has(0) && !zones.some((_, k) => has(k + 1))));

  return { hull, sweep, combine, withoutHoles, paintZones, paintShape, reverseZones, asUnit, areaOf, boxOf, crossings, tidy, problems, settle, asContainer, fromCorner, snap, nearest, nearestSide, toward, bearing, simplify, roundCorners, STARTS, OUTLINES, outlineBy, history, shapeAt, zoneProblems, moveZone, inZone, repeatRound, repeatCorners, balance, turnZone, mirrorZone, stretchZone, levelBy };
})();
// ==== BOARD END ====
