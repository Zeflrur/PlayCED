// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Balls in three dimensions: the question, the ways to place them, slices, and what is known about the best. No screen in here.
// A way only names places. The engine (default_nd_sphere_geometry) then takes them one by one and checks each, as it does on the
// plane, so no way can make a layout that is wrong. Contract 40. Where the numbers come from: SOURCES.md.
// Uses: the engine (K) it is given. Used by: faces/space.html.

// ==== SPACE BEGIN ====
const PLAYCED_SPACE = function (K) {
  "use strict";
  const GEOMETRY = "default_nd_sphere_geometry", STAGE = "space_places", MOST = K.limits.maxUnits, DENSEST = Math.PI / Math.sqrt(18), FLAT = Math.PI / Math.sqrt(12);
  const isNum = v => typeof v === "number" && isFinite(v), ballVolume = r => 4 / 3 * Math.PI * r * r * r, frac = v => v - Math.floor(v);

  // --- The question, as a table like the engine's own (contract 20). when: matters only then. above, most: what is accepted.
  const pick = (value, label) => ({ value, label }), is = (key, ...v) => q => v.includes(q[key]);
  const SETTINGS = [
    { key: "goal", label: "Goal", kind: "choice", start: "manual", choices: [pick("manual", "Place this many balls"), pick("fill", "Fill the container"), pick("fit", "Find the smallest container")] },
    { key: "targetN", label: "Number of balls", kind: "whole", start: 60, above: 0, most: MOST, when: is("goal", "manual", "fit"), main: true },
    { key: "r0", label: "Ball radius", kind: "number", start: 16, above: 0, length: true, main: true },
    { key: "gap", label: "Gap between balls", kind: "number", start: 0, least: 0, length: true, main: true },
    { key: "shape", label: "Container", kind: "choice", start: "box", main: true, choices: [pick("box", "Box"), pick("tube", "Tube"), pick("ball", "Ball")] },
    { key: "width", label: "Width inside", kind: "number", start: 160, above: 0, length: true, when: is("shape", "box"), main: true },
    { key: "depth", label: "Depth inside", kind: "number", start: 120, above: 0, length: true, when: is("shape", "box"), main: true },
    { key: "R", label: "Container radius", kind: "number", start: 80, above: 0, length: true, when: is("shape", "tube", "ball"), main: true },
    { key: "height", label: "Height inside", kind: "number", start: 140, above: 0, length: true, when: q => q.shape !== "ball" && !(q.goal === "fit" && q.grow === "height"), main: true },
    { key: "grow", label: "What may change", kind: "choice", start: "height", when: q => q.goal === "fit" && q.shape !== "ball", main: true, choices: [pick("height", "Only its height"), pick("all", "Its size, not its shape")] },
    { key: "way", label: "How they go in", kind: "way", start: "layers", main: true },
    { key: "attempts", label: "Attempts", kind: "whole", start: 3, above: 0, most: 50, when: is("way", "poured", "formula") },
    { key: "seed", label: "Start number for chance", kind: "whole", start: 1, least: 0, most: 1e9, when: is("way", "poured"), help: "The same number gives the same layout again." },
    { key: "turn", label: "Turn of ball n, in radians", kind: "formula", start: "n * tau * 0.7548776662", when: is("way", "formula") },
    { key: "rise", label: "Up or down, from -1 to 1", kind: "formula", start: "1 - 2 * ((n * 0.5698402910 + offset) % 1)", when: is("way", "formula"), help: "Both say from which side ball n comes. It rolls to the middle until it lies still. You can use n, offset, r0, R, tau, pi and phi." },
  ];
  const NAMES = ["n", "offset", "r0", "R"], CONSTANTS = ["tau", "pi", "phi"];
  const matters = (d, q) => !d.when || d.when(q);
  // One value of a question: { ok, value } or { ok: false, message }.
  function check(d, v) {
    if (d.kind === "way") return ways.has(v) ? { ok: true, value: v } : { ok: false, message: "This way is not here." };
    if (d.kind === "choice") return d.choices.some(c => c.value === v) ? { ok: true, value: v } : { ok: false, message: "Choose one of the list." };
    if (d.kind === "formula") { const f = compile(v); return f.ok ? { ok: true, value: v } : { ok: false, message: f.message }; }
    if (!isNum(v)) return { ok: false, message: "A number is needed here." };
    if (d.kind === "whole" && !Number.isInteger(v)) return { ok: false, message: "A whole number is needed here." };
    if (d.above !== undefined && !(v > d.above)) return { ok: false, message: "This must be more than " + d.above + "." }; if (d.least !== undefined && v < d.least) return { ok: false, message: "This must be " + d.least + " or more." };
    if (d.most !== undefined && v > d.most) return { ok: false, message: "At most " + d.most.toLocaleString("en-US") + "." }; return { ok: true, value: v };
  }
  // Only known keys, each usable; what is missing or wrong gets its start value.
  function clean(raw) {
    const q = { length: raw && raw.length === "mm" ? "mm" : "none" };
    SETTINGS.forEach(d => { const own = raw && Object.prototype.hasOwnProperty.call(raw, d.key) ? check(d, raw[d.key]) : { ok: false }; q[d.key] = own.ok ? own.value : d.start; }); return q;
  }
  // What keeps this question from being asked: [{ key, message }].
  function lacking(raw) {
    const out = []; SETTINGS.forEach(d => { if (!matters(d, raw)) return; const c = check(d, raw[d.key]); if (!c.ok) out.push({ key: d.key, message: c.message }); }); if (out.length) return out;
    const need = 2 * raw.r0, rel = 1 - 1e-12, open = raw.goal === "fit" && (raw.grow !== "height" || raw.shape === "ball"), small = (key, v) => { if (v < need * rel) out.push({ key, message: "Not even one ball fits in here." }); };
    if (!open) { if (raw.shape === "box") { small("width", raw.width); small("depth", raw.depth); } else small("R", 2 * raw.R); if (raw.shape !== "ball" && raw.goal !== "fit") small("height", raw.height); } return out;
  }
  function compile(text) {
    const p = K.parseExpr(text); if (!p.ok) return p; const odd = [...p.names].find(n => !NAMES.includes(n)); if (odd) return { ok: false, message: "\"" + odd + "\" is not known here. You can use " + NAMES.concat(CONSTANTS).join(", ") + "." };
    if (p.type !== "num") return { ok: false, message: "This gives yes or no. A number is needed." }; const f = K.compileExpr(p.tree); return { ok: true, run: (n, q, offset) => f({ n, offset, r0: q.r0, R: q.R }) };
  }

  // --- The container. size: how much larger than the question says, for the search; in a tube or box that only grows upward it is the height.
  function boxOf(q, size) {
    const s = size === undefined ? 1 : size, up = q.goal === "fit" && q.grow === "height" && q.shape !== "ball", wide = up ? 1 : s, high = up ? s : q.height * s, base = { dim: 3, holes: [], inset: 0 };
    if (q.shape === "ball") return Object.assign({ kind: "hyperball", params: { R: q.R * s } }, base); if (q.shape === "tube") return Object.assign({ kind: "prism", params: { base: { kind: "hyperball", params: { R: q.R * wide } }, height: high, axis: 2 } }, base);
    return Object.assign({ kind: "hyperbox", params: { halfExtents: [q.width * wide / 2, q.depth * wide / 2, high / 2] } }, base);
  }
  // The same container in plain words of geometry: half sizes, or a radius. Its middle is at 0, its floor at -top.
  function measure(c) { return c.kind === "hyperball" ? { shape: "ball", R: c.params.R, top: c.params.R } : c.kind === "prism" ? { shape: "tube", R: c.params.base.params.R, top: c.params.height / 2 } : { shape: "box", X: c.params.halfExtents[0], Y: c.params.halfExtents[1], top: c.params.halfExtents[2] }; }
  const volumeOf = m => m.shape === "ball" ? ballVolume(m.R) : m.shape === "tube" ? Math.PI * m.R * m.R * 2 * m.top : 8 * m.X * m.Y * m.top;
  // Where the middle of a ball may be: m made smaller by its radius. null when there is no room.
  function roomFor(m, r) {
    const by = v => { const x = v - r; return x < 0 && x > -1e-9 * r ? 0 : x; }, o = { shape: m.shape, top: by(m.shape === "ball" ? m.R : m.top) }; if (m.shape === "box") { o.X = by(m.X); o.Y = by(m.Y); } else o.R = by(m.R);
    return o.top < 0 || o.X < 0 || o.Y < 0 || o.R < 0 ? null : o;
  }
  // From where to where a line along axis `along` runs inside, when the other two coordinates are p and q (in the order x, y, z). Exact.
  function inside(o, along, p, q) {
    const slack = 1e-9 * (o.top + (o.R || o.X + o.Y) + 1e-300), root = v => v < 0 ? v > -slack * (2 * (o.R || 0) + slack) ? 0 : -1 : Math.sqrt(v);
    if (o.shape === "ball") return root(o.R * o.R - p * p - q * q);
    if (o.shape === "tube") return along === 2 ? p * p + q * q <= (o.R + slack) * (o.R + slack) ? o.top : -1 : Math.abs(q) > o.top + slack ? -1 : root(o.R * o.R - p * p);
    const half = [o.X, o.Y, o.top], rest = [0, 1, 2].filter(a => a !== along); return Math.abs(p) > half[rest[0]] + slack || Math.abs(q) > half[rest[1]] + slack ? -1 : half[along];
  }
  const holds = (o, x, y, z) => { const half = inside(o, 2, x, y); return half >= 0 && Math.abs(z) <= half + 1e-9 * (half + 1e-300); };

  // --- Way 1: neat layers. Balls in rows, rows in a layer, layers on each other, each layer in the hollows of the one below or
  // straight on top. a: from ball to ball, b: from row to row, s: how far every second row is shifted, S: how far each next layer is.
  // In a box the rows may also be pulled apart until they reach both walls; the layers then sink deeper into each other.
  const nearest = (v, a) => { const m = ((v % a) + a) % a; return Math.min(m, a - m); };
  const rowGap = (a, s, d) => { let b = 0; for (let k = 1; k <= 12; k++) { const x = nearest(k * s, a); if (x < d) b = Math.max(b, Math.sqrt(d * d - x * x) / k); } return b; };
  // The square of the distance from the place (x, y) over a layer to its nearest ball.
  function overLayer(a, b, s, x, y) { const j0 = Math.round(y / b); let m = Infinity; for (let j = j0 - 3; j <= j0 + 3; j++) { const dx = nearest(x - (j & 1 ? s : 0), a), dy = y - j * b; m = Math.min(m, dx * dx + dy * dy); } return m; }
  function layerGap(a, b, s, step, d) { let h = 0; for (let k = 1; k <= 12; k++) { const [x, y] = step(k), m = overLayer(a, b, s, x, y); if (m < d * d) h = Math.max(h, Math.sqrt(d * d - m) / k); } return h; }
  const KINDS = [
    { name: "layers of rows, each in the hollows of the one below", s: 0, steps: (a, b) => [k => [(k & 1) * a / 2, (k & 1) * b / 2]] },
    { name: "layers like honeycomb, every second one alike", s: 0.5, steps: (a, b) => { const y = Math.max(0, (b * b - a * a / 4) / (2 * b)); return [k => [(k & 1) * a / 2, (k & 1) * y], k => [0, (k & 1) * (b - y)]]; } },
    { name: "layers like honeycomb, every third one alike", s: 0.5, steps: (a, b) => { const y = Math.max(0, (b * b - a * a / 4) / (2 * b)); return [k => [k * a / 2, k * y], k => [k * a / 2, -k * y]]; } },
    { name: "layers of rows, straight on top of each other", s: 0, steps: () => [() => [0, 0]] },
    { name: "layers like honeycomb, straight on top of each other", s: 0.5, steps: () => [() => [0, 0]] },
  ];
  // Every way to lay them that is worth a try in this room. order: which of x, y, z is along a row, across the rows, across the layers.
  function patterns(o, d, shifts) {
    const list = [], half = [o.X === undefined ? o.R : o.X, o.Y === undefined ? o.R : o.Y, o.top], flat = [o.shape === "box", o.shape === "box", o.shape !== "ball"], orders = o.shape === "ball" ? [[0, 1, 2]] : o.shape === "tube" ? [[0, 1, 2], [2, 0, 1], [0, 2, 1]] : [[0, 1, 2], [1, 0, 2], [0, 2, 1], [2, 0, 1], [1, 2, 0], [2, 1, 0]];
    const stretched = (room, least, parts) => { const out = [least]; for (const f of parts) { const n = Math.floor(room / least - f + 1e-9), v = room / (n + f); if (n + f > 0 && isFinite(v) && v > least * (1 + 1e-9) && !out.some(x => Math.abs(x - v) < 1e-9 * v)) out.push(v); } return out; };
    for (const order of orders) KINDS.forEach((kind, i) => {
      const [u, v, w] = order, all = o.shape === "box";
      for (const a of all ? stretched(2 * half[u], d, [0, 0.5]) : [d]) { const s = kind.s * a, least = rowGap(a, s, d); if (!(least > 0)) continue;
        for (const b of all ? stretched(2 * half[v], least, [0, 0.5, 1 / 3]) : [least]) for (const step of kind.steps(a, b)) {
          const h = layerGap(a, b, s, step, d); if (!(h > 0.05 * d)) continue;
          // Along a flat wall the first row or layer touches it. Where the wall is round, the shift is tried out.
          const starts = []; for (let l = 0; l < 3; l++) for (let j = 0; j < 2; j++) starts.push([flat[u] ? 0 : null, flat[v] ? 0 : null, flat[w] ? 0 : null, l, j]);
          (flat[u] && flat[v] && flat[w] ? starts : starts.filter(x => x[3] === 0 && x[4] === 0)).forEach(x => { const n = x[0] === null || x[1] === null || x[2] === null ? shifts : 1; for (let k = 0; k < n; k++) list.push({ i, order, a, b, s, h, step, at: k, start: x }); });
        }
      }
    });
    return list;
  }
  // How many balls pattern p has in room o, or with `out` their places. A row is worked out at once, so counting many is quick.
  function lay(o, p, out) {
    const [u, v, w] = p.order, half = [o.X === undefined ? o.R : o.X, o.Y === undefined ? o.R : o.Y, o.top], tiny = 1e-9 * p.a, k = p.at, mid = [[0, 0, 0], [0.5, 0, 0], [0.5, 0.5, 0], [0, 0, 0.5], [0.5, 0, 0.5], [0.5, 0.5, 0.5]][k];
    const move = (c, by, i) => p.start[i] === 0 ? -half[c] : by * (mid ? mid[i] : frac((k - 5) * [0.8191725134, 0.6710436067, 0.5497004779][i])), u0 = move(u, p.a, 0), v0 = move(v, p.b, 1), w0 = move(w, p.h, 2), place = [0, 0, 0]; let count = 0;
    const l0 = Math.ceil((-half[w] - w0 - tiny) / p.h), l1 = Math.floor((half[w] - w0 + tiny) / p.h);
    for (let l = l0; l <= l1; l++) {
      const [sx, sy] = p.step(l + p.start[3]), z = w0 + l * p.h, y0 = v0 + sy, j0 = Math.ceil((-half[v] - y0 - tiny) / p.b), j1 = Math.floor((half[v] - y0 + tiny) / p.b);
      for (let j = j0; j <= j1; j++) {
        const y = y0 + j * p.b, x0 = u0 + sx + ((j + p.start[4]) & 1 ? p.s : 0), end = v < w ? inside(o, u, y, z) : inside(o, u, z, y); if (end < 0) continue;
        const i0 = Math.ceil((-end - x0 - tiny) / p.a), i1 = Math.floor((end - x0 + tiny) / p.a); if (i1 < i0) continue; count += i1 - i0 + 1;
        if (out) for (let i = i0; i <= i1; i++) { place[u] = x0 + i * p.a; place[v] = y; place[w] = z; out.push(place.slice()); }
      }
    }
    return count;
  }
  const FROM_BELOW = (a, b) => Math.abs(a[2] - b[2]) > 1e-9 ? a[2] - b[2] : a[1] - b[1] || a[0] - b[0];
  function* layers(job) {
    const { o, d, want } = job; let best = null, most = -1, k = 0; const list = patterns(o, d, job.quick ? 12 : 90);
    for (const p of list) { if (++k % 400 === 0) yield { done: k / list.length }; const n = lay(o, p); if (n > most) { most = n; best = p; if (job.quick && n >= want) break; } }
    if (!best || most < 1) return { places: [], words: "" }; if (job.quick) return { count: most };
    const places = []; lay(o, best, places); places.sort(FROM_BELOW); return { places, words: KINDS[best.i].name };
  }

  // --- Balls that lie on each other. pull says which way they fall and how far they still are: down, or to the middle. A ball moves a
  // little that way, is pushed out of whatever it entered, and takes a smaller step when that no longer brings it nearer.
  const DOWN = { far: p => p[2], go: (p, by) => { p[2] -= by; } }, MIDDLE = { far: p => Math.hypot(p[0], p[1], p[2]), go: (p, by) => { const l = Math.hypot(p[0], p[1], p[2]), f = l > by ? 1 - by / l : 0; p[0] *= f; p[1] *= f; p[2] *= f; } };
  function pile(o, d) {
    const places = [], X = o.shape === "box" ? o.X : o.R, Y = o.shape === "box" ? o.Y : o.R, nx = Math.max(1, Math.ceil(2 * X / d)), ny = Math.max(1, Math.ceil(2 * Y / d)), columns = Array.from({ length: nx * ny }, () => new Map()), floor = -o.top;
    const cell = (v, half, n) => Math.max(0, Math.min(n - 1, Math.floor((v + half) / d))), level = z => Math.floor((z - floor) / d);
    const about = (x, y, fn) => { const cx = cell(x, X, nx), cy = cell(y, Y, ny); for (let i = Math.max(0, cx - 1); i <= Math.min(nx - 1, cx + 1); i++) for (let j = Math.max(0, cy - 1); j <= Math.min(ny - 1, cy + 1); j++) fn(columns[i * ny + j]); };
    const walls = p => {
      if (o.shape === "box") { p[0] = Math.max(-X, Math.min(X, p[0])); p[1] = Math.max(-Y, Math.min(Y, p[1])); } else { const l = o.shape === "tube" ? Math.hypot(p[0], p[1]) : Math.hypot(p[0], p[1], p[2]); if (l > o.R) { const f = o.R / l; p[0] *= f; p[1] *= f; if (o.shape === "ball") p[2] *= f; } }
      if (p[2] < floor) p[2] = floor;
    };
    // Out of everything it entered: true when it overlaps nothing by more than `near`.
    const free = (p, tries, near) => {
      for (let t = 0; t < tries; t++) {
        let hit = 0; const l = level(p[2]);
        about(p[0], p[1], c => { for (let k = l - 1; k <= l + 1; k++) { const at = c.get(k); if (at) for (const b of at) { const x = p[0] - b[0], y = p[1] - b[1], z = p[2] - b[2], w = x * x + y * y + z * z; if (w < d * d * (1 - 2e-12)) { const m = Math.sqrt(w), f = d / m; if (d - m > hit) hit = d - m; if (m > 0) { p[0] = b[0] + x * f; p[1] = b[1] + y * f; p[2] = b[2] + z * f; } else p[2] += d; } } } });
        walls(p); if (hit < near) return true;
      } return false;
    };
    // Rolls p to where it lies still. false when it finds no free spot.
    const roll = (p, pull) => { let step = d / 5; for (let t = 0; t < 1200 && step > 1e-8 * d; t++) { const x = p[0], y = p[1], z = p[2], was = pull.far(p); pull.go(p, step); if (!free(p, 20, Math.max(1e-10 * d, 1e-5 * step)) || pull.far(p) > was - 1e-6 * step) { p[0] = x; p[1] = y; p[2] = z; step /= 2; } } return free(p, 400, 1e-10 * d); };
    const add = p => { const c = columns[cell(p[0], X, nx) * ny + cell(p[1], Y, ny)], l = level(p[2]), me = p.slice(); if (c.has(l)) c.get(l).push(me); else c.set(l, [me]); places.push(me); };
    return { places, roll, add, about, floor, X, Y };
  }

  // --- Way 2: poured in. Each ball falls at a random spot and rolls down over the others.
  function* poured(job) {
    const { o, d, want, q, open } = job, rng = K.makeRng(q.seed, job.attempt, 0, "poured"), all = pile(o, d), { places, floor } = all, p = [0, 0, 0], round = o.shape === "ball"; let lost = 0;
    while (places.length < Math.min(want, MOST) && lost < 60) {
      if (places.length % 40 === 0) yield { done: want < MOST ? places.length / want : null, balls: places.length };
      do { p[0] = (2 * rng() - 1) * all.X; p[1] = (2 * rng() - 1) * all.Y; } while (o.shape !== "box" && p[0] * p[0] + p[1] * p[1] > o.R * o.R);
      const deep = round ? Math.sqrt(Math.max(0, o.R * o.R - p[0] * p[0] - p[1] * p[1])) : 0, roof = round ? deep : Infinity; let z = round ? -deep : floor;      // a box and a tube are open while they are filled: a ball may land above the edge and roll in
      all.about(p[0], p[1], c => { for (const at of c.values()) for (const b of at) { const h = (p[0] - b[0]) ** 2 + (p[1] - b[1]) ** 2; if (h < d * d) z = Math.max(z, b[2] + Math.sqrt(d * d - h)); } });
      p[2] = Math.min(z, roof); if (z <= roof + 1e-9 * d && all.roll(p, DOWN) && (open || holds(o, p[0], p[1], p[2]))) { all.add(p); lost = 0; } else lost++;
    }
    return { places, words: "poured in at random spots" };
  }

  // --- Way 3: a formula, as on the plane. It gives a direction for ball n. The ball comes from there and rolls to the middle.
  function* formula(job) {
    const { o, d, want, q } = job, turn = compile(q.turn), rise = compile(q.rise), all = pile(o, d), { places } = all, offset = (job.attempt - 1) * 0.18; if (!turn.ok || !rise.ok) return { places, words: "" };
    let lost = 0;
    for (let n = 1; places.length < Math.min(want, MOST) && lost < 400; n++) {
      if (n % 40 === 0) yield { done: want < MOST ? places.length / want : null, balls: places.length };
      const t = turn.run(n, q, offset), up = Math.max(-1, Math.min(1, rise.run(n, q, offset))); if (!isNum(t) || !isNum(up)) { lost++; continue; }
      const flat = Math.sqrt(1 - up * up), x = flat * Math.cos(t), y = flat * Math.sin(t); let l = 0;      // how far out the last ball on this line ends
      for (const b of places) { const m = x * b[0] + y * b[1] + up * b[2], k = m * m - b[0] * b[0] - b[1] * b[1] - b[2] * b[2] + d * d; if (k > 0) l = Math.max(l, m + Math.sqrt(k)); }
      const p = [x * l, y * l, up * l]; if (holds(o, ...p) && all.roll(p, MIDDLE) && holds(o, ...p)) { all.add(p); lost = 0; } else lost++;
    }
    return { places, words: "from the middle out, by a formula" };
  }

  // Ways by name, in the order a screen lists them. A plugin or fork adds its own: *places(job) yields { done: 0 to 1 or null, balls? }
  // now and then and returns { places: [[x, y, z]], words }. job: { q, o: where middles may be, d: least distance of two middles, want,
  // attempt, open: no lid, quick: only say whether `want` fit }.
  const ways = new Map();
  function addWay(way) {
    if (!way || typeof way.id !== "string" || !/^[\w-]{1,40}$/.test(way.id) || typeof way.label !== "string" || typeof way.places !== "function") throw new Error("A way needs id, label and places()."); if (ways.has(way.id)) throw new Error("There is already a way called " + way.id + ".");
    ways.set(way.id, way); return () => { if (ways.get(way.id) === way) ways.delete(way.id); };
  }
  addWay({ id: "layers", label: "In neat layers", says: "Tries rows and layers in every direction and keeps the best. Usually the most balls.", chance: false, places: layers });
  addWay({ id: "poured", label: "Poured in", says: "Each ball falls and rolls until it lies still, like a real one.", chance: true, places: poured });
  addWay({ id: "formula", label: "By a formula, from the middle", says: "Your formula says from where each ball comes. It rolls to the middle until it lies still.", chance: true, places: formula });

  // --- Asking the engine. The stage hands it the places of this question; what the engine records is the question and every ball.
  const jobOf = (q, size, attempt, more) => Object.assign({ q, o: roomFor(measure(boxOf(q, size)), q.r0), d: (2 * q.r0 + q.gap) * (1 + 1e-12), want: q.goal === "fill" ? MOST : q.targetN, attempt }, more);
  const plans = new Map(), nameOf = (q, size, attempt) => JSON.stringify([q, size, attempt]);
  function* planSteps(q, size, attempt) {
    const name = nameOf(q, size, attempt); if (plans.has(name)) return plans.get(name); const job = jobOf(q, size, attempt), made = job.o ? yield* ways.get(q.way).places(job) : { places: [], words: "" };
    if (plans.size > 60) plans.delete(plans.keys().next().value); plans.set(name, made); return made;
  }
  const drain = it => { let r = it.next(); while (!r.done) r = it.next(); return r.value; };
  function propose(view) {
    const ask = view.config.legacy.space, q = clean(ask.question), made = drain(planSteps(q, ask.size, view.attemptIndex)), at = made.places[view.step - 1];
    return at ? { unit: { id: null, coords: at.slice(), orientation: null, shape: "sphere", params: { r: q.r0 } } } : { done: true, message: "No more places" };
  }
  if (!K.listStages().propose.some(s => (s.id || s) === STAGE)) K.registerStage("propose", propose, { id: STAGE, optIn: true });
  const requestFor = (q, size) => ({ geometry: GEOMETRY, solverMode: q.goal === "fill" ? "fill" : "manual", container: boxOf(q, size), stack: { seed: [], propose: [STAGE], adjust: [], validate: [], finalize: [] }, recordEvents: false,
    config: { targetN: q.goal === "fill" ? null : q.targetN, maxSteps: MOST + 1, patience: 200, tolerance: q.gap, totalAttempts: ways.get(q.way).chance ? q.attempts : 1, seedForm: "custom", length: q.length, legacy: { r0: q.r0, space: { question: q, size } } } });

  // The smallest container. topOf: the highest point of any ball. Fewer balls can fit into a slightly larger one, so after halving the range it looks below once more, step by step.
  function* smallest(q) {
    const topOf = places => places.reduce((m, p) => Math.max(m, p[2]), -Infinity) + q.r0;
    const up = q.grow === "height" && q.shape !== "ball", way = ways.get(q.way), tries = way.chance ? q.attempts : 1, v = ballVolume(q.r0 + q.gap / 2), one = measure(boxOf(q, 1));
    let heap = 0;                            // how high the last heap that fitted really is. With the edge just there the same balls lie the same way: whoever came to rest above it was left out before, too
    const fits = function* (s) { for (let k = 1; k <= tries; k++) { const job = jobOf(q, s, k, { quick: true }); if (!job.o) return false; const made = yield* way.places(job); if ((made.count === undefined ? made.places.length : made.count) >= q.targetN) { if (up && way.id === "poured") heap = topOf(made.places) + s / 2; return true; } } return false; };
    const area = one.shape === "box" ? 4 * one.X * one.Y : Math.PI * (one.R || 0) ** 2, fine = way.chance ? 2e-3 : 1e-7; let hi = up ? Math.max(2 * q.r0, q.targetN * v / 0.6 / area) : Math.cbrt(q.targetN * v / 0.6 / volumeOf(one)), lo = 0, round = 0; const least = up ? 2 * q.r0 : 0;
    if (up && way.id === "poured") {      // poured without a lid, the heap itself says about how high it gets
      let best = Infinity; for (let k = 1; k <= tries; k++) { const made = yield* way.places(jobOf(q, 2 * q.r0, k, { open: true })); best = Math.min(best, topOf(made.places) + q.r0); } hi = best * (1 + 1e-9); lo = hi * 0.92;
    }
    while (!(yield* fits(hi))) { lo = hi; hi *= 1.12; if (++round > 80) return null; yield { size: hi }; }
    const halve = function* () { while ((hi - lo) / hi > fine) { const m = (lo + hi) / 2; if (yield* fits(m)) hi = heap || m; else lo = m; yield { size: hi }; } };
    if (up && (yield* fits(least))) return least; if (lo && (yield* fits(lo))) lo = 0; yield* halve();
    const down = way.chance ? 0.012 : 0.003; for (let k = 1; k <= (way.chance ? 6 : 60); k++) { const s = hi * (1 - down * k); if (s < least) break; yield { size: hi }; if (yield* fits(s)) { hi = heap || s; k = 0; } }
    lo = Math.max(least, hi * (1 - down)); yield* halve();
    return hi;
  }
  // Everything one question needs, in small steps: yields { done, balls, size } and returns { request, size } for K.runPipeline.
  function* prepare(raw) {
    const q = clean(raw); let size = 1; if (q.goal === "fit") { size = yield* smallest(q); if (!size) return { q, request: null, size: null }; }
    const n = ways.get(q.way).chance ? q.attempts : 1; for (let k = 1; k <= n; k++) yield* planSteps(q, size, k); return { q, size, request: requestFor(q, size), words: k => (plans.get(nameOf(q, size, k)) || {}).words || "" };
  }

  // --- Looking inside. The slice at height z: circles, and what share of the container is ball there. Exact: a ball cut by a plane is a circle.
  const areaAt = (m, z) => m.shape === "ball" ? Math.PI * Math.max(0, m.R * m.R - z * z) : Math.abs(z) > m.top ? 0 : m.shape === "tube" ? Math.PI * m.R * m.R : 4 * m.X * m.Y;
  const cutOf = (u, z) => { const h = u.coords[2] - z, r = u.params.r; return r * r - h * h; };
  function slice(units, container, z) { const m = measure(container), circles = []; let used = 0; units.forEach(u => { const c = cutOf(u, z); if (c > 0) { used += c; circles.push({ kind: "circle", at: [u.coords[0], u.coords[1]], r: Math.sqrt(c), role: "unit", unitId: u.id }); } }); const all = areaAt(m, z); return { circles, share: all > 0 ? Math.PI * used / all : null }; }
  // The container in `steps` flat layers from the floor to the top: [{ z: middle of the layer, share }]. Exact as well: each layer holds a
  // piece of each ball, and all layers together hold them all.
  function profile(units, container, steps) {
    const m = measure(container), n = steps || 120, d = 2 * m.top / n, used = new Float64Array(n), upTo = (r, h) => { const x = Math.max(-r, Math.min(r, h)); return Math.PI * (r * r * x - x * x * x / 3); }, edge = i => -m.top + i * d, out = [];
    units.forEach(u => { const r = u.params.r, z = u.coords[2], i0 = Math.max(0, Math.floor((z - r + m.top) / d)), i1 = Math.min(n - 1, Math.floor((z + r + m.top) / d)); for (let i = i0; i <= i1; i++) used[i] += upTo(r, edge(i + 1) - z) - upTo(r, edge(i) - z); });
    for (let i = 0; i < n; i++) { const all = m.shape === "ball" ? upTo(m.R, edge(i + 1)) - upTo(m.R, edge(i)) : areaAt(m, 0) * d; out.push({ z: edge(i) + d / 2, share: all > 0 ? used[i] / all : 0 }); } return out;
  }

  // How many others each ball touches, by id. near: how much air still counts as touching.
  function touching(units, d, near) {
    const reach = d * (1 + (near === undefined ? 1e-6 : near)), cells = new Map(), key = (x, y, z) => x + "," + y + "," + z, at = v => Math.floor(v / reach), out = new Map(units.map(u => [u.id, 0]));
    units.forEach(u => { const k = key(...u.coords.map(at)); if (cells.has(k)) cells.get(k).push(u); else cells.set(k, [u]); });
    units.forEach(u => { const [x, y, z] = u.coords.map(at); for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (let l = -1; l <= 1; l++) (cells.get(key(x + i, y + j, z + l)) || []).forEach(b => { if (b.id !== u.id && Math.hypot(u.coords[0] - b.coords[0], u.coords[1] - b.coords[1], u.coords[2] - b.coords[2]) <= reach) out.set(u.id, out.get(u.id) + 1); }); });
    return out;
  }
  // The most balls anyone could ever get in, proven, or null. Copies of a box fill space without a hole, so a box can be no fuller than
  // the densest packing of space. Tubes side by side fill 90.69% of it at best, so a tube can be fuller by that much, and no more.
  function never(q, container) { const m = measure(container), g = q.gap / 2, one = ballVolume(q.r0 + g); if (m.shape === "ball") return null; const share = m.shape === "box" ? DENSEST : DENSEST / FLAT, all = m.shape === "box" ? 8 * (m.X + g) * (m.Y + g) * (m.top + g) : Math.PI * (m.R + g) ** 2 * 2 * (m.top + g); return Math.floor(share * all / one + 1e-9); }

  // What a run gives, in numbers. bp: a Blueprint of this question.
  function summary(bp) {
    const ask = bp && bp.config && bp.config.legacy && bp.config.legacy.space; if (!ask || !bp.winner) return null; const q = clean(ask.question), box = bp.winner.container, m = measure(box), units = bp.finalUnits, used = units.reduce((s, u) => s + ballVolume(u.params.r), 0), volume = volumeOf(m), near = touching(units, 2 * q.r0 + q.gap), each = [...near.values()];
    return { q, size: ask.size, box, inside: m, count: units.length, missing: q.goal === "fill" ? 0 : Math.max(0, q.targetN - units.length), share: volume > 0 ? used / volume : 0, volume, used, never: never(q, box), reach: units.length ? units.reduce((s, u) => Math.max(s, u.coords[2] + u.params.r), -Infinity) + m.top : 0, touch: each.length ? each.reduce((a, b) => a + b, 0) / each.length : 0, most: each.reduce((a, b) => Math.max(a, b), 0) };
  }
  // A run from a file: null when it was not made here, or when its question, its container and its balls do not belong together.
  function fits(bp) {
    const ask = bp && bp.kind === "fdip.blueprint" && bp.geometry.id === GEOMETRY && bp.config.legacy && bp.config.legacy.space; if (!ask || !bp.winner || !isNum(ask.size) || !(ask.size > 0)) return null; const q = clean(ask.question);
    return JSON.stringify(boxOf(q, ask.size)) === JSON.stringify(bp.winner.container) && bp.finalUnits.every(u => u.params.r === q.r0) ? summary(bp) : null;
  }
  // For a spreadsheet: heights count from the floor, sideways from the middle. per: how many plain units one shown unit is.
  function table(bp, per, unit) { const m = measure(bp.winner.container), k = per || 1, f = v => String(+(v / k).toFixed(6)), end = unit ? " (" + unit + ")" : ""; return [["Ball", "x" + end, "y" + end, "Height of its middle" + end, "Radius" + end].join(",")].concat(bp.finalUnits.map((u, i) => [i + 1, f(u.coords[0]), f(u.coords[1]), f(u.coords[2] + m.top), f(u.params.r)].join(","))).join("\r\n") + "\r\n"; }
  return { SETTINGS, matters, clean, check, lacking, ways, addWay, prepare, requestFor, boxOf, measure, volumeOf, slice, profile, touching, never, summary, fits, table, MOST, KNOWN: { densest: DENSEST, shaken: 0.6366, loose: 0.608, most: 12 }, GEOMETRY, STAGE };
};
// ==== SPACE END ====
