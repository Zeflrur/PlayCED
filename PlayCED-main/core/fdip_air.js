// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Ideal air around a body, lines that follow it, and small things that fall through it and bounce off. No screen in here. Contract 52.
// Ideal means: the air cannot be pressed together, does not rub and does not swirl. That is right where the air meets a body and flows around
// it, and wrong behind it, where real air breaks away. So this gives no drag and no lift, and it says so wherever it is shown.
// Used by: core/fdip_scene.js, faces/bodies.html.

// ==== AIR BEGIN ====
const PLAYCED_AIR = (() => {
  "use strict";
  const GRAVITY = 9806.65, GOLDEN = Math.PI * (3 - Math.sqrt(5));      // mm per second, each second
  // What each of the two calculations is, for whoever asks (roadmap, "Act card"). ball: a case with a known answer, which the tests hold them to.
  const ACTS = {
    wind: { name: "Ideal air", rule: "div(v) = 0 and rot(v) = 0, with v along every surface and the wind you set far away", good: "Where the air meets the body, where it speeds up, and which way it goes around", not: "Behind the body: real air breaks away there and swirls. No drag, no lift, no gusts", ball: "The air beside a ball runs 1.5 times as fast as the wind", label: "Analysis model, not engineering certification" },
    falling: { name: "Falling through air", rule: "dv/dt = (air - v) * g / fall - g, where fall is the speed of an even fall in still air", good: "Where things from the sky meet the body, and where they end up", not: "Things do not touch each other and do not disturb the air", ball: "In still air they come to the speed you set, and land where they were aimed", label: "Analysis model, not engineering certification" }
  };
  // The share of a square where a value above 0 stands, from the values in its four corners in order.
  function open4(a, b, c, d) {
    const v = [a, b, c, d]; if (a > 0 && b > 0 && c > 0 && d > 0) return 1; if (a <= 0 && b <= 0 && c <= 0 && d <= 0) return 0; const X = [0, 1, 1, 0], Y = [0, 0, 1, 1], pts = [];
    for (let i = 0; i < 4; i++) { const j = (i + 1) % 4, p = v[i], q = v[j]; if (p > 0) pts.push([X[i], Y[i]]); if (p > 0 !== q > 0) { const t = p / (p - q); pts.push([X[i] + (X[j] - X[i]) * t, Y[i] + (Y[j] - Y[i]) * t]); } }
    let s = 0; pts.forEach((p, i) => { const q = pts[(i + 1) % pts.length]; s += p[0] * q[1] - q[0] * p[1]; }); return Math.max(0, Math.min(1, Math.abs(s) / 2));
  }

  // --- The air. f: the rule of the body (above 0 is air), box: what it takes up, cells: along the longest side, floor: the height of the ground or null.
  // The wind from the west and the wind from the south are worked out once; every other direction and speed is made of those two.
  // nodes: the rule in the places of the layers from..to of a grid. Blocks that are farther from the body than they are wide need one question only.
  // At the sides of the room there is only air, whatever stands there: as much has to leave as comes in, or there is no answer.
  function nodes(f, { lo, h, n, from, to }) {
    const [nx, ny] = n, mx = nx + 1, my = ny + 1, v = new Float32Array(mx * my * (to - from)), far = 3.5 * Math.sqrt(3) * h * 1.0001, B = 8; let work = 0;
    for (let c = from; c < to; c += B) for (let b = 0; b < my; b += B) for (let a = 0; a < mx; a += B) { const d = f(lo[0] + (a + 3.5) * h, lo[1] + (b + 3.5) * h, lo[2] + (c + 3.5) * h), skip = Math.abs(d) > far; work += skip ? 1 : 512;
      for (let k = c; k < Math.min(c + B, to); k++) for (let j = b; j < Math.min(b + B, my); j++) for (let i = a; i < Math.min(a + B, mx); i++) v[i + mx * (j + my * (k - from))] = i < 2 || j < 2 || i > nx - 2 || j > ny - 2 ? h : skip ? d : f(lo[0] + i * h, lo[1] + j * h, lo[2] + k * h); }
    return { v, work };
  }
  // solve: a small push p in every cell so that each loses as much air as it gets, by conjugate gradients (SOURCES.md). q: { n, X, L, E, F, G, D, b, p, tol }.
  // E, F, G: how open the way is from a cell to the next one along x, y and z, D their sum; the next cells along y and z are X and L places away. A layer of
  // nothing lies around them all, so the inner loop needs no questions. b: what is out of balance, p: where to begin; n is a multiple of four.
  // The numbers have 32 bits and only the sums 64: that is exact enough for tol, and memory, not arithmetic, is what a computer waits for here. For the same
  // reason a turn goes through the cells in stretches of one layer. Every fourth place has a sum of its own, because the machine code (core/fdip_lanes.js)
  // does four at a time and has to come to the same bits.
  const f32 = Math.fround;
  function begin(q) { const { n, L, D, b, p } = q, M = n + 2 * L, I = new Float32Array(M), r = new Float32Array(M), s = new Float32Array(M), w = new Float32Array(M), sum = [0, 0, 0, 0]; let first = 0, left = 0; for (let c = L; c < L + n; c++) I[c] = D[c] > 1e-6 ? 1 / D[c] : 0; times(q, p, w, L, L + n, [0, 0, 0, 0]); for (let c = L; c < L + n; c++) { r[c] = I[c] ? b[c] - w[c] : 0; s[c] = r[c] * I[c]; sum[(c - L) % 4] += r[c] * s[c]; first = Math.max(first, Math.abs(b[c])); left = Math.max(left, Math.abs(r[c]), Math.abs(s[c])); } return { I, r, s, w, rz: sum[0] + sum[1] + (sum[2] + sum[3]), first, left }; }
  function times({ X, L, E, F, G, D }, s, to, from, end, sum) { let [x, y, z, u] = sum; for (let c = from; c < end; c++) { const v = f32(f32(f32(f32(f32(f32(f32(D[c] * s[c]) - f32(E[c - 1] * s[c - 1])) - f32(E[c] * s[c + 1])) - f32(F[c - X] * s[c - X])) - f32(F[c] * s[c + X])) - f32(G[c - L] * s[c - L])) - f32(G[c] * s[c + L])); to[c] = v; const t = x + s[c] * v; x = y; y = z; z = u; u = t; } sum[0] = x; sum[1] = y; sum[2] = z; sum[3] = u; }
  // Goes on until nothing is out of balance by more than tol, as a share of the largest at the start. A cell with a narrow opening counts by how fast its
  // air would have to run, so that the smallest gaps are right too.
  function* solve(q) {
    const { n, L, p, tol } = q, { I, r, s, w, rz: at, first, left: now } = begin(q), end = L + n, H = L + 3 & ~3; let rz = at, turns = 0, by = null, left = now; yield n;
    for (; turns < 2000 && left >= tol * first && rz > 0; turns++) {
      const sum = [0, 0, 0, 0], turn = (from, to) => { for (let c = from; c < to; c++) s[c] = f32(r[c] * I[c]) + f32(by * s[c]); }; if (by !== null) turn(L, Math.min(end, L + H));
      for (let c = L; c < end; c += H) { if (by !== null) turn(Math.min(end, c + H), Math.min(end, c + 2 * H)); times(q, s, w, c, Math.min(end, c + H), sum); } const sq = sum[0] + sum[1] + (sum[2] + sum[3]); if (!(sq > 0)) break;
      const go = f32(rz / sq); let x = 0, y = 0, z = 0, u = 0; left = 0; for (let c = L; c < end; c++) { p[c] = p[c] + f32(go * s[c]); const v = f32(r[c] - f32(go * w[c])), k = f32(v * I[c]); r[c] = v; left = Math.max(left, Math.abs(v), Math.abs(k)); const t = x + v * k; x = y; y = z; z = u; u = t; }
      const next = x + y + (z + u); yield n; by = f32(next / rz); rz = next;
    } return { p, turns };
  }
  // by: who does the pieces. nodes(list) and solve(list) are generators that give the results in order; without them it is all done here.
  function* flow(f, box, cells, floor, exact, by) {
    by = by || { nodes: function* (l) { const out = []; for (const a of l) { const r = nodes(f, a); out.push(r); yield r.work; } return out; }, solve: function* (l) { const out = []; for (const q of l) out.push(yield* solve(q)); return out; } };
    const before = cells >= 40 ? yield* flow(f, box, cells / 2, floor, exact, by) : null;
    const S = Math.max(...box.size), side = 1.1 * S, lo = [box.min[0] - side, box.min[1] - side, floor === null ? box.min[2] - side : floor], hi = [box.max[0] + side, box.max[1] + side, Math.max(box.max[2], lo[2] + 0.2 * S) + side], h = Math.max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) / cells, n = [0, 1, 2].map(k => Math.max(4, Math.ceil((hi[k] - lo[k]) / h))), [nx, ny, nz] = n, N = nx * ny * nz, mx = nx + 1, my = ny + 1;
    const node = new Float32Array(mx * my * (nz + 1)), at = (i, j, k) => i + mx * (j + my * k), slabs = []; for (let k = 0; k <= nz; k += 8) slabs.push({ lo, h, n, from: k, to: Math.min(nz + 1, k + 8) }); (yield* by.nodes(slabs)).forEach((r, i) => node.set(r.v, slabs[i].from * mx * my));
    // How far each face between two cells is open: ax between i-1 and i, and so on. The faces at the edge of the room are open, and the wind goes through them as it was.
    const AX = new Float32Array(mx * ny * nz), AY = new Float32Array(nx * my * nz), AZ = new Float32Array(nx * ny * (nz + 1)), X = (i, j, k) => i + mx * (j + ny * k), Y = (i, j, k) => i + nx * (j + my * k), Z = (i, j, k) => i + nx * (j + ny * k);
    for (let k = 0; k <= nz; k++) { for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) { const a = node[at(i, j, k)];
      if (j < ny && k < nz) AX[X(i, j, k)] = open4(a, node[at(i, j + 1, k)], node[at(i, j + 1, k + 1)], node[at(i, j, k + 1)]); if (i < nx && k < nz) AY[Y(i, j, k)] = open4(a, node[at(i + 1, j, k)], node[at(i + 1, j, k + 1)], node[at(i, j, k + 1)]); if (i < nx && j < ny) AZ[Z(i, j, k)] = open4(a, node[at(i + 1, j, k)], node[at(i + 1, j + 1, k)], node[at(i, j + 1, k)]);
    } yield mx * my; }
    // Each cell must lose as much air as it gets. What the wind itself does not balance at the body, a small push does.
    const L = nx * ny, n4 = N + 3 & ~3, M = n4 + 2 * L, E = new Float32Array(M), F = new Float32Array(M), G = new Float32Array(M), D = new Float32Array(M), west = new Float32Array(M), south = new Float32Array(M);
    for (let k = 0, c = L; k < nz; k++) for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++, c++) { const a = AX[X(i, j, k)], b = AX[X(i + 1, j, k)], d = AY[Y(i, j, k)], e = AY[Y(i, j + 1, k)]; if (i < nx - 1) E[c] = b; if (j < ny - 1) F[c] = e; if (k < nz - 1) G[c] = AZ[Z(i, j, k + 1)]; D[c] = E[c] + E[c - 1] + F[c] + F[c - nx] + G[c] + G[c - L]; west[c] = b - a; south[c] = e - d; }
    yield N; const out = { lo, h, n, floor, cells, way: [], push: [] };
    // They begin with the answer of a coarser grid, which already knows what happens far from the body.
    const start = w => { const p = new Float32Array(M); if (before) { const b = before.push[w], [bx, by2, bz] = before.n, g = before.h / h; for (let k = 0, c = L; k < nz; k++) for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++, c++) if (D[c] > 1e-6) p[c] = g * mix(b, bx, by2, bz, ((lo[0] - before.lo[0]) / h + i + 0.5) / g - 0.5, ((lo[1] - before.lo[1]) / h + j + 0.5) / g - 0.5, ((lo[2] - before.lo[2]) / h + k + 0.5) / g - 0.5); } return p; };
    const done = yield* by.solve([west, south].map((b, w) => ({ n: n4, X: nx, L, E, F, G, D, b, p: start(w), tol: exact || 5e-4 })));
    for (const rhs of [west, south]) {
      const P = done[out.way.length].p.subarray(L, L + N); out.push.push(Float32Array.from(P));
      const U = new Float32Array(AX.length), V = new Float32Array(AY.length), W = new Float32Array(AZ.length), wx = rhs === west ? 1 : 0, wy = 1 - wx, shut = 0.02;
      for (let k = 0; k < nz; k++) for (let j = 0; j < ny; j++) for (let i = 0; i <= nx; i++) U[X(i, j, k)] = AX[X(i, j, k)] < shut ? NaN : wx + (i > 0 && i < nx ? P[Z(i, j, k)] - P[Z(i - 1, j, k)] : 0);
      for (let k = 0; k < nz; k++) for (let j = 0; j <= ny; j++) for (let i = 0; i < nx; i++) V[Y(i, j, k)] = AY[Y(i, j, k)] < shut ? NaN : wy + (j > 0 && j < ny ? P[Z(i, j, k)] - P[Z(i, j - 1, k)] : 0);
      for (let k = 0; k <= nz; k++) for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) W[Z(i, j, k)] = AZ[Z(i, j, k)] < shut ? NaN : k > 0 && k < nz ? P[Z(i, j, k)] - P[Z(i, j, k - 1)] : 0;
      spread(U, mx, ny, nz); spread(V, nx, my, nz); spread(W, nx, ny, nz + 1); yield 3 * N; out.way.push([U, V, W]);
    }
    return out;
  }
  // Inside the body there is no air. The first faces in there take the mean of their neighbours, so that a value right at the surface is not half nothing.
  function spread(a, nx, ny, nz) {
    for (let t = 0; t < 3; t++) { const add = []; for (let k = 0; k < nz; k++) for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const c = i + nx * (j + ny * k); if (a[c] === a[c]) continue; let s = 0, m = 0; const see = (ok, q) => { if (ok && a[q] === a[q]) { s += a[q]; m++; } }; see(i > 0, c - 1); see(i < nx - 1, c + 1); see(j > 0, c - nx); see(j < ny - 1, c + nx); see(k > 0, c - nx * ny); see(k < nz - 1, c + nx * ny); if (m) add.push(c, s / m); } for (let i = 0; i < add.length; i += 2) a[add[i]] = add[i + 1]; }
    for (let c = 0; c < a.length; c++) if (a[c] !== a[c]) a[c] = 0;
  }
  const mix = (a, nx, ny, nz, x, y, z) => { x = Math.max(0, Math.min(nx - 1.000001, x)); y = Math.max(0, Math.min(ny - 1.000001, y)); z = Math.max(0, Math.min(nz - 1.000001, z)); const i = x | 0, j = y | 0, k = z | 0, u = x - i, v = y - j, w = z - k, c = i + nx * (j + ny * k), J = nx, L = nx * ny; return (1 - w) * ((1 - v) * ((1 - u) * a[c] + u * a[c + 1]) + v * ((1 - u) * a[c + J] + u * a[c + J + 1])) + w * ((1 - v) * ((1 - u) * a[c + L] + u * a[c + L + 1]) + v * ((1 - u) * a[c + L + J] + u * a[c + L + J + 1])); };
  // The air at a place, in shares of the wind. from: where the wind goes to, in degrees, counted from the x axis.
  function reader(w, degrees) {
    const a = degrees * Math.PI / 180, c = Math.cos(a), s = Math.sin(a); if (!w) return (x, y, z, out) => { out[0] = c; out[1] = s; out[2] = 0; return out; }; const [nx, ny, nz] = w.n, [A, B] = w.way, { lo, h } = w;
    return (x, y, z, out) => { const X = (x - lo[0]) / h, Y = (y - lo[1]) / h, Z = (z - lo[2]) / h, one = k => (k === 0 ? (g => mix(g, nx + 1, ny, nz, X, Y - 0.5, Z - 0.5)) : k === 1 ? (g => mix(g, nx, ny + 1, nz, X - 0.5, Y, Z - 0.5)) : g => mix(g, nx, ny, nz + 1, X - 0.5, Y - 0.5, Z)); for (let k = 0; k < 3; k++) { const g = one(k); out[k] = c * g(A[k]) + s * g(B[k]); } return out; };
  }
  // How hard the air presses at the surface: 1 where it is stopped, 0 as far away, below 0 where it runs past faster than the wind.
  function press(w, degrees, points, normals) {
    const read = reader(w, degrees), v = [0, 0, 0], out = new Float32Array(points.length / 3), e = 0.6 * w.h; for (let i = 0; i < out.length; i++) { const x = normals[3 * i], y = normals[3 * i + 1], z = normals[3 * i + 2]; read(points[3 * i] + x * e, points[3 * i + 1] + y * e, points[3 * i + 2] + z * e, v); const d = v[0] * x + v[1] * y + v[2] * z; out[i] = 1 - ((v[0] - d * x) ** 2 + (v[1] - d * y) ** 2 + (v[2] - d * z) ** 2); } return out;
  }

  // --- Lines that follow the air. They begin in front of the body, spread like the seeds of a sunflower. at: x, y, z and the time; from: where each line begins.
  function* streaks(w, f, box, degrees, many) {
    const read = reader(w, degrees), a = degrees * Math.PI / 180, go = [Math.cos(a), Math.sin(a)], mid = box.min.map((v, k) => (v + box.max[k]) / 2), wide = 0.75 * (Math.abs(go[1]) * box.size[0] + Math.abs(go[0]) * box.size[1]) + 0.15 * Math.max(...box.size), high = 0.75 * box.size[2] + 0.15 * Math.max(...box.size), back = 0.98 * Math.min(...[0, 1].map(k => { const g = go[k]; return Math.abs(g) < 1e-9 ? Infinity : ((g > 0 ? mid[k] - w.lo[k] : w.lo[k] + w.n[k] * w.h - mid[k])) / Math.abs(g); }));
    const at = [], from = [0], v = [0, 0, 0], u = [0, 0, 0], step = 0.6 * w.h, top = w.lo.map((l, k) => l + w.n[k] * w.h); let work = 0, fastest = 0;
    for (let i = 0, n = 0; n < many && i < 3 * many; i++) {
      const r = Math.sqrt((n + 0.5) / many), t = i * GOLDEN, across = r * Math.cos(t) * wide, z0 = mid[2] + r * Math.sin(t) * high; if (w.floor !== null && z0 < w.floor + 0.3 * w.h) continue; n++; let p = [mid[0] - go[0] * back - go[1] * across, mid[1] - go[1] * back + go[0] * across, z0], s = 0;
      for (let k = 0; k < 700; k++) {
        if (p.some((x, j) => x < w.lo[j] || x > top[j]) || f(p[0], p[1], p[2]) < 0) break; at.push(p[0], p[1], p[2], s); read(p[0], p[1], p[2], v); const l = Math.hypot(v[0], v[1], v[2]); if (l < 0.02) break; if (l > fastest) fastest = l; const d = step / l; read(p[0] + v[0] * d / 2, p[1] + v[1] * d / 2, p[2] + v[2] * d / 2, u); p = p.map((x, j) => x + u[j] * d); s += d; work += 6;
      } from.push(at.length / 4); if (work > 3000) { yield work; work = 0; }
    }
    return { at: Float32Array.from(at), from: Uint32Array.from(from), fastest, long: Math.max(...top.map((v, k) => v - w.lo[k])) };
  }

  // --- Things that fall. Each is aimed at a spot on the ground around the body; the wind and the body decide where it ends. wind and fall in metres per second.
  // Every path has FRAMES places, evenly in time. hits: where one met the body for the first time, with how fast.
  const FRAMES = 200;
  function* falling(w, f, box, ask, rng) {
    const { many, wind, degrees, fall, bounce } = ask, read = reader(w, degrees), S = Math.max(...box.size), ground = 0, top = Math.max(box.max[2], 0) + 1.1 * S, r = S * ask.size, vt = fall * 1000, U = wind * 1000, k = GRAVITY / vt, a = degrees * Math.PI / 180, slope = [Math.cos(a) * U / vt, Math.sin(a) * U / vt], around = 0.55 * S, wide = [0, 1].map(i => box.size[i] / 2 + around), mid = [0, 1].map(i => (box.min[i] + box.max[i]) / 2);
    const fallen = (top - ground) / vt, time = 1.1 * fallen + Math.min(fallen, 2.4 * bounce * vt / GRAVITY), dt = time / (FRAMES - 1), at = new Float32Array(3 * FRAMES * many), hits = [], u = [0, 0, 0], e = 1e-3 * S; let landed = 0, met = 0, on = 0, work = 0;
    for (let i = 0; i < many; i++) {
      const goal = [mid[0] + (2 * rng() - 1) * wide[0], mid[1] + (2 * rng() - 1) * wide[1]], p = [goal[0] - slope[0] * (top - ground), goal[1] - slope[1] * (top - ground), top], v = [slope[0] * vt, slope[1] * vt, -vt]; let first = true, still = 0;
      for (let t = 0; t < FRAMES; t++) {
        for (let c = 0; c < 3; c++) at[3 * (i * FRAMES + t) + c] = p[c]; if (still > 6) continue; let left = dt;
        for (let sub = 0; sub < 24 && left > 1e-12; sub++) {
          const speed = Math.hypot(v[0], v[1], v[2]), gapB = f(p[0], p[1], p[2]) - r, gap = Math.max(0, Math.min(gapB, p[2] - r - ground)), s = sub === 23 ? left : Math.min(left, Math.max(gap, 0.4 * r) / Math.max(speed, 1e-6)); read(p[0], p[1], p[2], u); const m = 1 / (1 + s * k); for (let c = 0; c < 3; c++) v[c] = (v[c] + s * (k * u[c] * U - (c === 2 ? GRAVITY : 0))) * m; for (let c = 0; c < 3; c++) p[c] += v[c] * s; left -= s; work++;
          for (const body of [true, false]) {      // out of whatever it went into, and back with a part of its speed
            const d = body ? f(p[0], p[1], p[2]) : p[2] - ground; if (d >= r) continue; const q = body ? [f(p[0] + e, p[1], p[2]) - f(p[0] - e, p[1], p[2]), f(p[0], p[1] + e, p[2]) - f(p[0], p[1] - e, p[2]), f(p[0], p[1], p[2] + e) - f(p[0], p[1], p[2] - e)] : [0, 0, 1], l = Math.hypot(q[0], q[1], q[2]) || 1, g = q.map(x => x / l), into = v[0] * g[0] + v[1] * g[1] + v[2] * g[2]; for (let c = 0; c < 3; c++) p[c] += g[c] * (r - d);
            if (into < 0) { if (body && first) { first = false; met++; hits.push(p[0] - g[0] * r, p[1] - g[1] * r, p[2] - g[2] * r, -into / 1000); } const back = -into > 0.02 * vt ? (1 + bounce) * into : into; for (let c = 0; c < 3; c++) { const along = v[c] - into * g[c]; v[c] = along * (body ? 0.9 : 0.5) + (into - back) * g[c]; } }
          }
        }
        still = Math.hypot(v[0], v[1], v[2]) < 0.02 * vt && Math.min(f(p[0], p[1], p[2]), p[2] - ground) < 1.5 * r ? still + 1 : 0;
      }
      if (p[2] - ground < 2 * r) landed++; else if (f(p[0], p[1], p[2]) < 2 * r) on++; if (work > 3000) { yield work; work = 0; }
    }
    return { at, frames: FRAMES, many, r, time, hits: Float32Array.from(hits), met, on, landed };
  }
  return { ACTS, FRAMES, GRAVITY, open4, nodes, begin, solve, flow, reader, press, streaks, falling };
})();
// ==== AIR END ====
