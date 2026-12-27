// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Bodies in three dimensions, without a screen: parts that are added, cut away or melted together, walls, the surface as triangles, what a
// body measures, balls inside it, and files for a 3D printer. Contract 50.
// A body is a rule that gives a distance: below 0 inside, above 0 outside, and never more than the true distance to the surface. So a ball
// whose middle is deeper than its radius lies inside for certain, however the parts were put together.
// Used by: core/fdip_scene.js, faces/bodies.html.

// ==== SOLID BEGIN ====
const PLAYCED_SOLID = (() => {
  "use strict";
  const isNum = v => typeof v === "number" && Number.isFinite(v), RAD = Math.PI / 180, MOST = 60, COPIES = 400, LARGE = 1e6, CORNERS = 200, BALLS = 5000;
  const COLORS = ["unit", "best", "filler", "mark", "rows", "formula", "grid", "keep"], OPS = ["add", "cut", "only"];

  // --- The kinds of parts. sizes: what a person sets. rule(p): the distance from a place, seen from the middle of the part. half(p): how far it reaches.
  const size = (key, label, start, more) => Object.assign({ key, label, start, above: 0 }, more);
  // The distance to an outline in the plane, below 0 inside.
  function outline(v) {
    const n = v.length, x = Float64Array.from(v, p => p[0]), y = Float64Array.from(v, p => p[1]);
    return (px, py) => {
      let best = Infinity, inside = false;
      for (let i = 0, j = n - 1; i < n; j = i++) {
        const ex = x[j] - x[i], ey = y[j] - y[i], wx = px - x[i], wy = py - y[i], l = ex * ex + ey * ey, t = l > 0 ? Math.max(0, Math.min(1, (wx * ex + wy * ey) / l)) : 0, bx = wx - ex * t, by = wy - ey * t, d = bx * bx + by * by;
        if (d < best) best = d; if (y[i] > py !== y[j] > py && px < ex * (py - y[i]) / ey + x[i]) inside = !inside;
      }
      return inside ? -Math.sqrt(best) : Math.sqrt(best);
    };
  }
  const both = (a, b) => a > 0 && b > 0 ? Math.hypot(a, b) : Math.max(a, b);      // inside only where both say so
  const scaled = p => { const w = p.corners.reduce((m, c) => Math.max(m, Math.abs(c[0])), 0) * 2, k = p.w / w; return p.corners.map(c => [c[0] * k, c[1] * k]); }, reach = (v, k) => v.reduce((m, c) => Math.max(m, Math.abs(c[k])), 0);
  const KINDS = {
    box: { name: "Box", sizes: [size("w", "Width", 60), size("d", "Depth", 40), size("h", "Height", 40), size("round", "Rounded edges", 0, { least: 0 })], half: p => [p.w / 2, p.d / 2, p.h / 2],
      rule: p => { const r = Math.min(p.round, p.w / 2, p.d / 2, p.h / 2), X = p.w / 2 - r, Y = p.d / 2 - r, Z = p.h / 2 - r; return (x, y, z) => { const a = Math.abs(x) - X, b = Math.abs(y) - Y, c = Math.abs(z) - Z; return (a > 0 || b > 0 || c > 0 ? Math.hypot(a > 0 ? a : 0, b > 0 ? b : 0, c > 0 ? c : 0) : Math.max(a, b, c)) - r; }; } },
    cylinder: { name: "Cylinder or cone", sizes: [size("r", "Radius below", 20), size("top", "Radius above", 20, { least: 0 }), size("h", "Height", 50)], half: p => { const r = Math.max(p.r, p.top); return [r, r, p.h / 2]; },
      rule: p => { const H = p.h / 2; if (p.r === p.top) return (x, y, z) => both(Math.hypot(x, y) - p.r, Math.abs(z) - H); const f = outline(p.top > 0 ? [[-p.r, -H], [p.r, -H], [p.top, H], [-p.top, H]] : [[-p.r, -H], [p.r, -H], [0, H]]); return (x, y, z) => f(Math.hypot(x, y), z); } },
    ball: { name: "Ball", sizes: [size("r", "Radius", 25)], half: p => [p.r, p.r, p.r], rule: p => (x, y, z) => Math.hypot(x, y, z) - p.r },
    ring: { name: "Ring", sizes: [size("r", "Radius of the ring", 25), size("thick", "Thickness", 10)], half: p => { const r = p.r + p.thick / 2; return [r, r, p.thick / 2]; }, rule: p => (x, y, z) => Math.hypot(Math.hypot(x, y) - p.r, z) - p.thick / 2 },
    ramp: { name: "Ramp", sizes: [size("w", "Width", 60), size("d", "Depth", 40), size("h", "Height", 30)], half: p => [p.w / 2, p.d / 2, p.h / 2], rule: p => { const f = outline([[-p.w / 2, -p.h / 2], [p.w / 2, -p.h / 2], [p.w / 2, p.h / 2]]); return (x, y, z) => both(f(x, z), Math.abs(y) - p.d / 2); } },
    drawn: { name: "Outline with a height", corners: true, sizes: [size("w", "Width", 60), size("h", "Height", 20)], half: p => { const v = scaled(p); return [p.w / 2, reach(v, 1), p.h / 2]; }, rule: p => { const f = outline(scaled(p)), H = p.h / 2; return (x, y, z) => both(f(x, y), Math.abs(z) - H); } },
    turned: { name: "Outline turned round", corners: true, sizes: [size("w", "Width", 60)], half: p => { const v = scaled(p); return [p.w / 2, p.w / 2, reach(v, 1)]; }, rule: p => { const f = outline(scaled(p)); return (x, y, z) => f(Math.hypot(x, y), z); } },
  };

  // --- A body as plain data. Whatever arrives goes through clean(): only known fields, every number usable, or null.
  const number = (v, start, lo, hi) => isNum(v) && v >= lo && v <= hi ? v : start, three = v => [0, 1, 2].map(i => number(v && v[i], 0, -LARGE, LARGE)), text = (v, n) => typeof v === "string" ? v.replace(/\s+/g, " ").trim().slice(0, n) : "";
  // corners of an outline with their box in the middle, counter-clockwise; null when they enclose nothing.
  function middled(v) {
    if (!Array.isArray(v) || v.length < 3 || v.length > CORNERS || !v.every(p => Array.isArray(p) && isNum(p[0]) && isNum(p[1]) && Math.abs(p[0]) <= LARGE && Math.abs(p[1]) <= LARGE)) return null;
    const lo = [0, 1].map(k => Math.min(...v.map(p => p[k]))), hi = [0, 1].map(k => Math.max(...v.map(p => p[k]))), out = v.map(p => [p[0] - (lo[0] + hi[0]) / 2, p[1] - (lo[1] + hi[1]) / 2]), area = out.reduce((s, p, i) => { const q = out[(i + 1) % out.length]; return s + p[0] * q[1] - q[0] * p[1]; }, 0) / 2;
    if (!(Math.abs(area) > 1e-9 * (hi[0] - lo[0] + hi[1] - lo[1]) ** 2)) return null; return area < 0 ? out.reverse() : out;
  }
  function cleanPart(raw, sound) {
    if (!raw || typeof raw !== "object" || !Object.prototype.hasOwnProperty.call(KINDS, raw.kind)) return null; const kind = KINDS[raw.kind], p = { kind: raw.kind, name: text(raw.name, 40), op: OPS.includes(raw.op) ? raw.op : "add", color: COLORS.includes(raw.color) ? raw.color : "unit", at: three(raw.at), turn: three(raw.turn).map(a => ((a % 360) + 360) % 360), melt: number(raw.melt, 0, 0, LARGE) };
    if (kind.corners) { p.corners = middled(raw.corners); if (!p.corners || sound && !sound(p.corners)) return null; }
    for (const s of kind.sizes) { const least = s.least === undefined ? 1e-3 : s.least; p[s.key] = number(raw[s.key], s.start, least, LARGE); } if (p.kind === "ring") p.thick = Math.min(p.thick, 2 * p.r);
    p.many = Number.isInteger(raw.many) && raw.many > 1 && raw.many <= COPIES ? raw.many : 1; p.how = raw.how === "row" ? "row" : "round"; p.step = three(raw.step); return p;
  }
  function clean(raw, sound) {
    if (!raw || typeof raw !== "object" || !Array.isArray(raw.parts)) return null; const parts = raw.parts.slice(0, MOST).map(p => cleanPart(p, sound)); if (parts.some(p => !p) || parts.reduce((n, p) => n + p.many, 0) > COPIES) return null;
    return { kind: "playced.body", schemaVersion: 1, name: text(raw.name, 60), parts, wall: number(raw.wall, 0, 0, LARGE), open: raw.open === true };
  }

  // --- From parts to one rule. Turning goes round x first, then y, then z. A part with copies stands several times, in a circle or in a row.
  function turned([a, b, c]) {      // the matrix that brings a direction of the room into the part
    const [ca, cb, cc] = [a, b, c].map(v => Math.cos(v * RAD)), [sa, sb, sc] = [a, b, c].map(v => Math.sin(v * RAD));
    return [cc * cb, sc * cb, -sb, cc * sb * sa - sc * ca, sc * sb * sa + cc * ca, cb * sa, cc * sb * ca + sc * sa, sc * sb * ca - cc * sa, cb * ca];
  }
  function flatten(parts) {
    const out = [];
    parts.forEach((p, i) => {
      const f = KINDS[p.kind].rule(p), half = KINDS[p.kind].half(p), own = turned(p.turn), far = Math.hypot(...half);
      for (let k = 0; k < p.many; k++) {
        let at = p.at, m = own; if (k && p.how === "row") at = p.at.map((v, j) => v + k * p.step[j]);
        if (k && p.how === "round") { const a = k * 2 * Math.PI / p.many, c = Math.cos(a), s = Math.sin(a); at = [c * at[0] - s * at[1], s * at[0] + c * at[1], at[2]]; m = [0, 3, 6].flatMap(r => [own[r] * c - own[r + 1] * s, own[r] * s + own[r + 1] * c, own[r + 2]]); }
        const one = { part: i, op: p.op, melt: p.melt, f, half, at, m, far }; if (k && p.op === "only") (out[out.length - 1].rest = out[out.length - 1].rest || []).push(one); else out.push(one);      // what stays has to be in one of the copies, not in all
      }
    });
    return out;
  }
  // The bare rule of all parts, in their order: a cut takes from what stands before it. who(): which part makes the surface there.
  const own = (q, a, b, c) => { const m = q.m; return q.f(m[0] * a + m[1] * b + m[2] * c, m[3] * a + m[4] * b + m[5] * c, m[6] * a + m[7] * b + m[8] * c); };
  function join(list) {
    const n = list.length;
    const run = (x, y, z, tell) => {
      let d = Infinity, who = -1;
      for (let i = 0; i < n; i++) {
        const q = list[i], a = x - q.at[0], b = y - q.at[1], c = z - q.at[2], near = Math.sqrt(a * a + b * b + c * c) - q.far, k = q.melt;      // a part that is too far away to matter is not asked
        if (q.op === "add" ? near >= d + k : q.op === "cut" && near >= k - d) continue; let v = own(q, a, b, c); if (q.rest) for (const o of q.rest) v = Math.min(v, own(o, x - o.at[0], y - o.at[1], z - o.at[2]));
        if (q.op === "add") { if (v < d) who = q.part; const h = k > 0 && isFinite(d) ? Math.max(0, k - Math.abs(d - v)) / k : 0; d = Math.min(d, v) - h * h * k / 4; } else { const w = q.op === "cut" ? -v : v; if (w > d) who = q.part; const h = k > 0 && isFinite(d) ? Math.max(0, k - Math.abs(d - w)) / k : 0; d = Math.max(d, w) + h * h * k / 4; }
      }
      return tell ? who : d === Infinity ? LARGE : d;
    };
    return { f: (x, y, z) => run(x, y, z, false), who: (x, y, z) => run(x, y, z, true) };
  }
  // The box around everything that is added.
  function around(list) {
    const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity], most = list.reduce((m, q) => Math.max(m, q.melt), 0) / 4;
    list.forEach(q => { if (q.op !== "add") return; for (let k = 0; k < 3; k++) { const r = Math.abs(q.m[k]) * q.half[0] + Math.abs(q.m[k + 3]) * q.half[1] + Math.abs(q.m[k + 6]) * q.half[2] + most; lo[k] = Math.min(lo[k], q.at[k] - r); hi[k] = Math.max(hi[k], q.at[k] + r); } });
    return lo[0] < hi[0] ? { min: lo, max: hi, size: lo.map((v, k) => hi[k] - v) } : null;
  }
  // Everything one needs to know about a body: f the finished thing, room what is hollow in it (or the body itself when it has no walls).
  function build(body) {
    const list = flatten(body.parts), base = join(list), box = around(list), w = body.wall; if (!box) return { empty: true, box: null, f: () => LARGE, room: () => LARGE, who: () => -1, count: list.length };
    if (!(w > 0)) return { box, f: base.f, room: base.f, who: base.who, count: list.length };
    const g = base.f, lid = box.max[2] - 1.5 * w, room = (x, y, z) => g(x, y, z) + w, gone = body.open ? (x, y, z) => { const r = room(x, y, z); return z < lid - w ? r : Math.min(r, Math.max(lid - z, Math.min(room(x, y, z - w), room(x, y, z - 2 * w)))); } : room;
    return { box, f: (x, y, z) => { const d = g(x, y, z); return d > w ? d : Math.max(d, -gone(x, y, z)); }, room, who: base.who, count: list.length };
  }

  // --- The surface as triangles. Each small cell of a grid that the surface goes through gets one corner, laid where the surface planes in it
  // meet, so edges stay sharp (dual contouring, SOURCES.md). A block of cells that is farther from the surface than it is wide is skipped.
  function* sample(f, box, cells, pad) {
    const h = Math.max(...box.size) / cells, n = box.size.map(s => Math.ceil(s / h) + 2 * pad + 1), o = box.min.map((v, k) => v - (pad + [0.137, 0.291, 0.373][k]) * h), v = new Float32Array(n[0] * n[1] * n[2]), B = 8, far = 3.5 * Math.sqrt(3) * h * 1.0001; let work = 0;
    for (let c = 0; c < n[2]; c += B) for (let b = 0; b < n[1]; b += B) { for (let a = 0; a < n[0]; a += B) {
      const d = f(o[0] + (a + 3.5) * h, o[1] + (b + 3.5) * h, o[2] + (c + 3.5) * h), skip = Math.abs(d) > far, A = Math.min(a + B, n[0]), Q = Math.min(b + B, n[1]), C = Math.min(c + B, n[2]); work++;
      for (let k = c; k < C; k++) for (let j = b; j < Q; j++) { const row = n[0] * (j + n[1] * k); if (skip) v.fill(d, row + a, row + A); else for (let i = a; i < A; i++) v[row + i] = f(o[0] + i * h, o[1] + j * h, o[2] + k * h); } if (!skip) work += (A - a) * (Q - b) * (C - c);
    } if (work > 4000) { yield work; work = 0; } } yield work; return { h, n, o, v };
  }
  const slope = (f, x, y, z, e) => { const a = f(x + e, y - e, z - e), b = f(x - e, y - e, z + e), c = f(x - e, y + e, z - e), d = f(x + e, y + e, z + e), gx = a - b - c + d, gy = -a - b + c + d, gz = -a + b - c + d, l = Math.sqrt(gx * gx + gy * gy + gz * gz) || 1; return [gx / l, gy / l, gz / l]; };
  function* surface(body, cells) {
    const S = build(body); if (S.empty) return { points: new Float32Array(0), normals: new Float32Array(0), who: new Uint8Array(0), faces: new Uint32Array(0), h: 0 };
    const f = S.f, g = yield* sample(f, S.box, cells, 2), { h, n, o, v } = g, [nx, ny] = n, step = [1, nx, nx * ny], eps = h * 1e-3, cellAt = new Int32Array(v.length).fill(-1), sums = [], edges = []; let work = 0;
    for (let k = 1; k < n[2] - 1; k++) { for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) {
      const q = i + nx * (j + ny * k), a = v[q]; work++;
      for (let axis = 0; axis < 3; axis++) {
        const b = v[q + step[axis]]; if (a < 0 === b < 0) continue; const p = [o[0] + i * h, o[1] + j * h, o[2] + k * h], s = p[axis]; let lo = 0, hi = 1, fl = a, fh = b, t = fl / (fl - fh);
        for (let r = 0; r < 6; r++) { t = r % 3 === 2 ? (lo + hi) / 2 : lo + (hi - lo) * fl / (fl - fh); p[axis] = s + t * h; const m = f(p[0], p[1], p[2]); if (Math.abs(m) < 1e-6 * h) break; if (m < 0 === fl < 0) { lo = t; fl = m; } else { hi = t; fh = m; } }
        p[axis] = s + t * h; const g3 = slope(f, p[0], p[1], p[2], eps), dot = g3[0] * p[0] + g3[1] * p[1] + g3[2] * p[2], u = (axis + 1) % 3, w = (axis + 2) % 3, four = [q, q - step[u], q - step[u] - step[w], q - step[w]]; edges.push(four, a < 0); work += 24;
        for (const c of four) { let m = cellAt[c]; if (m < 0) { m = cellAt[c] = sums.length; sums.push({ c, s: new Float64Array(13) }); } const x = sums[m].s; x[0] += g3[0] * g3[0]; x[1] += g3[0] * g3[1]; x[2] += g3[0] * g3[2]; x[3] += g3[1] * g3[1]; x[4] += g3[1] * g3[2]; x[5] += g3[2] * g3[2]; x[6] += g3[0] * dot; x[7] += g3[1] * dot; x[8] += g3[2] * dot; x[9] += p[0]; x[10] += p[1]; x[11] += p[2]; x[12]++; }
      }
    } if (work > 20000) { yield work >> 2; work = 0; } }
    // The corner of each cell: where its planes meet, held near their middle when they say little.
    const place = new Float64Array(3 * sums.length); sums.forEach(({ c, s }, m) => {
      const e = 0.02, mx = s[9] / s[12], my = s[10] / s[12], mz = s[11] / s[12], A = s[0] + e, B = s[1], C = s[2], D = s[3] + e, E = s[4], F = s[5] + e, rx = s[6] - s[0] * mx - B * my - C * mz, ry = s[7] - B * mx - s[3] * my - E * mz, rz = s[8] - C * mx - E * my - s[5] * mz, a = D * F - E * E, b = C * E - B * F, d = B * E - C * D, det = A * a + B * b + C * d || 1;
      const x = [mx + (a * rx + b * ry + d * rz) / det, my + (b * rx + (A * F - C * C) * ry + (B * C - A * E) * rz) / det, mz + (d * rx + (B * C - A * E) * ry + (A * D - B * B) * rz) / det], at = [c % nx, Math.floor(c / nx) % ny, Math.floor(c / nx / ny)]; for (let k = 0; k < 3; k++) { const low = o[k] + at[k] * h; place[3 * m + k] = Math.max(low, Math.min(low + h, x[k])); }
    }); yield sums.length;
    // Four corners around every crossed edge make a face. Each corner of a face has a direction of its own, asked a little inside the face, so edges look sharp and round things round.
    const F = edges.length / 2, points = new Float32Array(12 * F), normals = new Float32Array(12 * F), who = new Uint8Array(F), faces = new Uint32Array(4 * F); work = 0;
    for (let q = 0; q < F; q++) {
      const four = edges[2 * q].map(c => cellAt[c]); if (!edges[2 * q + 1]) four.reverse(); const mid = [0, 1, 2].map(k => four.reduce((s, m) => s + place[3 * m + k], 0) / 4); who[q] = Math.max(0, S.who(mid[0], mid[1], mid[2]));
      four.forEach((m, i) => { const p = [place[3 * m], place[3 * m + 1], place[3 * m + 2]], d = slope(f, p[0] + (mid[0] - p[0]) * 0.3, p[1] + (mid[1] - p[1]) * 0.3, p[2] + (mid[2] - p[2]) * 0.3, eps); faces[4 * q + i] = m; for (let k = 0; k < 3; k++) { points[12 * q + 3 * i + k] = p[k]; normals[12 * q + 3 * i + k] = d[k]; } }); work += 18; if (work > 4000) { yield work; work = 0; }
    }
    return { points, normals, who, faces, h };
  }
  const each = (m, fn) => { for (let q = 0; q < m.who.length; q++) for (const [a, b, c] of [[0, 1, 2], [0, 2, 3]]) fn(12 * q + 3 * a, 12 * q + 3 * b, 12 * q + 3 * c, q); };

  // --- What it measures, and what somebody would want to know before printing or building it.
  const hull = pts => { const p = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]), half = list => { const out = []; for (const q of list) { while (out.length > 1 && (out[out.length - 1][0] - out[out.length - 2][0]) * (q[1] - out[out.length - 2][1]) - (out[out.length - 1][1] - out[out.length - 2][1]) * (q[0] - out[out.length - 2][0]) <= 0) out.pop(); out.push(q); } out.pop(); return out; }; return p.length < 3 ? p : half(p).concat(half(p.reverse())); };
  function facts(m) {
    const p = m.points; let volume = 0, area = 0; const mid = [0, 0, 0], lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity]; for (let i = 0; i < p.length; i++) { const k = i % 3; if (p[i] < lo[k]) lo[k] = p[i]; if (p[i] > hi[k]) hi[k] = p[i]; } if (!p.length) return null;
    const o = lo.map((v, k) => (v + hi[k]) / 2); each(m, (a, b, c) => { const A = [p[a] - o[0], p[a + 1] - o[1], p[a + 2] - o[2]], B = [p[b] - o[0], p[b + 1] - o[1], p[b + 2] - o[2]], C = [p[c] - o[0], p[c + 1] - o[1], p[c + 2] - o[2]], v = (A[0] * (B[1] * C[2] - B[2] * C[1]) + A[1] * (B[2] * C[0] - B[0] * C[2]) + A[2] * (B[0] * C[1] - B[1] * C[0])) / 6; volume += v; for (let k = 0; k < 3; k++) mid[k] += v * (A[k] + B[k] + C[k]) / 4; const u = B.map((x, k) => x - A[k]), w = C.map((x, k) => x - A[k]); area += Math.hypot(u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]) / 2; });
    // Pieces: corners that are joined by faces. A closed hollow inside is a surface of its own too, and its volume counts below 0.
    const all = m.faces.reduce((a, b) => Math.max(a, b), 0) + 1, up = Int32Array.from({ length: all }, (_, i) => i), root = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }; for (let q = 0; q < m.who.length; q++) for (let i = 1; i < 4; i++) up[root(m.faces[4 * q + i])] = root(m.faces[4 * q]);
    const own = new Map(); each(m, (a, b, c, q) => { const r = root(m.faces[4 * q]), v = p[a] * (p[b + 1] * p[c + 2] - p[b + 2] * p[c + 1]) + p[a + 1] * (p[b + 2] * p[c] - p[b] * p[c + 2]) + p[a + 2] * (p[b] * p[c + 1] - p[b + 1] * p[c]); own.set(r, (own.get(r) || 0) + v / 6); }); const sizes = [...own.values()], pieces = sizes.filter(v => v > 0).length, hollows = sizes.length - pieces;
    // Standing: the middle of its weight over what touches the floor.
    const center = mid.map((v, k) => o[k] + v / volume), feet = []; for (let i = 2; i < p.length; i += 3) if (p[i] < lo[2] + 0.3 * m.h) feet.push([p[i - 2], p[i - 1]]); const base = hull(feet); let lean = Infinity; if (base.length < 3) lean = -1; else base.forEach((a, i) => { const b = base[(i + 1) % base.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]); if (l > 0) lean = Math.min(lean, ((b[0] - a[0]) * (center[1] - a[1]) - (b[1] - a[1]) * (center[0] - a[0])) / l); });
    return { volume, area, center, min: lo, max: hi, size: lo.map((v, k) => hi[k] - v), pieces, hollows, lean, corners: all, triangles: 2 * m.who.length, fine: m.h };
  }
  // The share of a box that lies inside f, by counting cells and parts of cells: for the engine, and for what is hollow.
  function volumeOf(f, box, cells) {
    const h = Math.max(...box.size) / cells, n = box.size.map(s => Math.max(1, Math.round(s / h))), s = box.size.map((v, k) => v / n[k]), B = 4; let sum = 0; const far = Math.hypot(...s) * B / 2;
    for (let c = 0; c < n[2]; c += B) for (let b = 0; b < n[1]; b += B) for (let a = 0; a < n[0]; a += B) { const d = f(box.min[0] + (a + B / 2) * s[0], box.min[1] + (b + B / 2) * s[1], box.min[2] + (c + B / 2) * s[2]); const A = Math.min(a + B, n[0]), Q = Math.min(b + B, n[1]), C = Math.min(c + B, n[2]); if (d > far) continue; if (d < -far) { sum += (A - a) * (Q - b) * (C - c); continue; }
      for (let k = c; k < C; k++) for (let j = b; j < Q; j++) for (let i = a; i < A; i++) sum += Math.max(0, Math.min(1, 0.5 - f(box.min[0] + (i + 0.5) * s[0], box.min[1] + (j + 0.5) * s[1], box.min[2] + (k + 0.5) * s[2]) / h)); }
    return sum * s[0] * s[1] * s[2];
  }
  // Where a line of sight meets the body: { at, part, normal }, or null.
  function hit(S, from, way, most) { if (S.empty) return null; let t = 0; const near = 1e-4 * Math.max(...S.box.size); for (let i = 0; i < 400 && t < most; i++) { const p = from.map((v, k) => v + way[k] * t), d = S.f(p[0], p[1], p[2]); if (d < near) return { at: p, part: S.who(p[0], p[1], p[2]), normal: slope(S.f, p[0], p[1], p[2], near) }; t += d; } return null; }

  // --- Balls inside. Neat layers in several directions and places are tried, the best is kept, and then one more goes wherever there is still room.
  // room: the rule of what is hollow. Every ball lies at least r deep in it; the engine checks that again.
  const ROOT = Math.sqrt, STACKS = [
    { name: "honeycomb layers", a: [1, 0, 0], b: [0.5, ROOT(3) / 2, 0], c: k => [(k % 3) * 0.5, (k % 3) * ROOT(3) / 6, k * ROOT(2 / 3)] }, { name: "honeycomb layers, every second alike", a: [1, 0, 0], b: [0.5, ROOT(3) / 2, 0], c: k => [(k & 1) * 0.5, (k & 1) * ROOT(3) / 6, k * ROOT(2 / 3)] },
    { name: "square layers, each in the hollows of the one below", a: [1, 0, 0], b: [0, 1, 0], c: k => [(k & 1) * 0.5, (k & 1) * 0.5, k * ROOT(0.5)] }, { name: "square layers, straight on top of each other", a: [1, 0, 0], b: [0, 1, 0], c: k => [0, 0, k] }
  ], frac = v => v - Math.floor(v);
  function* fill(room, box, { r, gap, many, tries }) {
    const d = (2 * r + gap) * (1 + 1e-12), want = Math.min(many || BALLS, BALLS), lo = box.min.map(v => v + r), s = box.size.map(v => v - 2 * r), deep = -r * (1 - 1e-9); if (s.some(v => v < -1e-9 * r)) return { places: [], words: "", more: false }; let best = [], words = "", work = 0, more = false;
    for (let t = 0; t < tries; t++) {
      const K = STACKS[t % STACKS.length], up = Math.floor(t / STACKS.length) % 3, turn = [[0, 1, 2], [1, 2, 0], [2, 0, 1]][up], n = Math.floor(t / 12), go = n ? [0.8191725134, 0.6710436067, 0.5497004779].map(g => frac(n * g) * d) : [0, 0, 0], L = turn.map(k => s[k]), out = []; more = false;
      for (let k = -1; k * K.c(1)[2] * d <= L[2] + d; k++) { const c = K.c(k + 6); for (let j = -Math.ceil(2); j * K.b[1] * d <= L[1] + 2 * d; j++) for (let i = -Math.ceil(L[1] / d) - 2; i * d <= L[0] + 2 * d; i++) {
        const q = [i + j * K.b[0] + c[0], j * K.b[1] + c[1], c[2] - K.c(6)[2]].map((v, m) => v * d - (go[m] || 0)); if (q[0] < -1e-9 * d || q[1] < -1e-9 * d || q[2] < -1e-9 * d || q[0] > L[0] + 1e-9 * d || q[1] > L[1] + 1e-9 * d || q[2] > L[2] + 1e-9 * d) continue;
        const p = [0, 0, 0]; turn.forEach((axis, m) => { p[axis] = lo[axis] + q[m]; }); work++; if (room(p[0], p[1], p[2]) <= deep) { if (out.length < BALLS) out.push(p); else more = true; }
      } if (work > 3000) { yield work; work = 0; } } if (out.length > best.length) { best = out; words = K.name; } if (best.length >= BALLS) { more = true; break; }
    }
    const cells = new Map(), key = (x, y, z) => x + "," + y + "," + z, at = v => Math.floor(v / d), put = p => { const k = key(at(p[0]), at(p[1]), at(p[2])); if (cells.has(k)) cells.get(k).push(p); else cells.set(k, [p]); }, clear = p => { const c = p.map(at); for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (let k = -1; k < 2; k++) for (const b of cells.get(key(c[0] + i, c[1] + j, c[2] + k)) || []) if ((p[0] - b[0]) ** 2 + (p[1] - b[1]) ** 2 + (p[2] - b[2]) ** 2 < d * d) return false; return true; };
    best.sort((a, b) => a[2] - b[2] || a[1] - b[1] || a[0] - b[0]); best.forEach(put); const neat = best.length, e = Math.max(d / 5, Math.cbrt(Math.max(s[0], d) * Math.max(s[1], d) * Math.max(s[2], d) / 250000));
    for (let z = 0; z <= s[2] + 1e-9 && best.length < want; z += e) { for (let y = 0; y <= s[1] + 1e-9; y += e) for (let x = 0; x <= s[0] + 1e-9; x += e) { const p = [lo[0] + x, lo[1] + y, lo[2] + z]; work++; if (best.length < want && room(p[0], p[1], p[2]) <= deep && clear(p)) { best.push(p); put(p); } } if (work > 3000) { yield work; work = 0; } } yield work;
    best.sort((a, b) => a[2] - b[2] || a[1] - b[1] || a[0] - b[0]); return { places: best.slice(0, want), words: neat ? words + (best.length > neat && want > neat ? ", and " + (Math.min(best.length, want) - neat) + " more where there was still room" : "") : "one by one, wherever there is room", more: more || best.length > want };
  }

  // --- The engine checks the balls (contract 3): its own geometry for balls, with one more kind of container, "body".
  const GEOMETRY = "balls_in_body", STAGE = "body_places"; let handed = [];
  function register(K) {
    if (K.listGeometries && K.listGeometries().some(g => (g.id || g) === GEOMETRY)) return; const base = K.getGeometry("default_nd_sphere_geometry"), made = new Map(), of = c => { const k = JSON.stringify(c.params.body); if (!made.has(k)) { if (made.size > 8) made.clear(); const body = clean(c.params.body); if (!body) throw new Error("This container is no body."); const S = build(body); made.set(k, { S, volume: S.empty ? 0 : volumeOf(S.room, S.box, 72) }); } return made.get(k); };
    const kind = { paramsSchema: { body: "object" }, bounds: c => { const b = of(c).S.box; return { min: b.min.slice(), max: b.max.slice() }; }, freeMeasure: c => of(c).volume, scale: c => c };
    const clearance = (u, c) => !c || c.kind !== "body" ? base.containerClearance(u, c) : -of(c).S.room(u.coords[0], u.coords[1], u.coords[2]) - u.params.r - (c.inset || 0);
    K.registerGeometry(Object.assign({}, base, { id: GEOMETRY, containers: Object.assign({}, base.containers, { body: kind }), containerClearance: clearance, isContained: (u, c) => !c || !(clearance(u, c) < -base.epsilon.container) }));
    K.registerStage("propose", view => { const p = handed[view.step - 1]; return p ? { unit: { id: null, coords: p.slice(), orientation: null, shape: "sphere", params: { r: view.config.legacy.body.r } } } : { done: true, message: "No more places" }; }, { id: STAGE, optIn: true });
  }
  // A request for K.runPipeline with these places. The record keeps the body and the question, so the run can be opened again.
  function request(body, ask, places) {
    handed = places; return { geometry: GEOMETRY, solverMode: "fill", container: { kind: "body", dim: 3, params: { body: JSON.parse(JSON.stringify(body)) }, holes: [], inset: 0 }, stack: { seed: [], propose: [STAGE], adjust: [], validate: [], finalize: [] }, recordEvents: false,
      config: { targetN: null, maxSteps: places.length + 2, patience: 50, tolerance: ask.gap, totalAttempts: 1, seedForm: "custom", length: "mm", legacy: { r0: ask.r, body: { r: ask.r, gap: ask.gap, many: ask.many || 0 } } } };
  }

  // --- For a 3D printer: STL, triangles in millimetres.
  function stl(m) {
    let n = 0; const p = m.points, out = new ArrayBuffer(84 + 100 * m.who.length), v = new DataView(out); "PlayCED body, sizes in mm".split("").forEach((c, i) => v.setUint8(i, c.charCodeAt(0))); v.setUint32(80, 2 * m.who.length, true);
    each(m, (a, b, c) => { const u = [0, 1, 2].map(k => p[b + k] - p[a + k]), w = [0, 1, 2].map(k => p[c + k] - p[a + k]), g = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]], l = Math.hypot(...g) || 1, at = 84 + 50 * n++; [...g.map(x => x / l), p[a], p[a + 1], p[a + 2], p[b], p[b + 1], p[b + 2], p[c], p[c + 1], p[c + 2]].forEach((x, i) => v.setFloat32(at + 4 * i, x, true)); }); return out;
  }
  // Seen from above: the outline that holds all of it, for the packing box.
  function footprint(m, most) { const pts = []; for (let i = 0; i < m.points.length; i += 3) pts.push([m.points[i], m.points[i + 1]]); let v = hull(pts); const n = most || 64; while (v.length > n) { let at = 0, least = Infinity; v.forEach((q, i) => { const a = v[(i + v.length - 1) % v.length], b = v[(i + 1) % v.length], c = v[(i + 2) % v.length], x = cross(a, q, b, c); if (x && x.lost < least) { least = x.lost; at = i; } }); const a = v[(at + v.length - 1) % v.length], q = v[at], b = v[(at + 1) % v.length], c = v[(at + 2) % v.length], x = cross(a, q, b, c); if (!x) break; const j = (at + 1) % v.length; v[at] = x.at; v.splice(j, 1); } return v; }
  // The side from q to b goes, its neighbours grow until they meet: the outline only gets larger, so nothing sticks out of it.
  function cross(a, q, b, c) { const u = [q[0] - a[0], q[1] - a[1]], w = [b[0] - c[0], b[1] - c[1]], det = u[0] * w[1] - u[1] * w[0]; if (Math.abs(det) < 1e-12) return null; const t = ((b[0] - q[0]) * w[1] - (b[1] - q[1]) * w[0]) / det; if (!(t > 0)) return null; const at = [q[0] + u[0] * t, q[1] + u[1] * t]; return { at, lost: Math.abs((q[0] - at[0]) * (b[1] - at[1]) - (q[1] - at[1]) * (b[0] - at[0])) / 2 }; }

  return { KINDS, OPS, COLORS, STACKS, BALLS, COPIES, MOST, GEOMETRY, middled, clean, cleanPart, flatten, build, around, surface, facts, volumeOf, slope, hit, fill, register, request, stl, footprint, hull, turned };
})();
// ==== SOLID END ====
