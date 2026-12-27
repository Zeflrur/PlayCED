// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Different things in one packing box: the question, the search for places, the squares of foam to pull out, and what to take
// along. No screen in here. The search only names places; the engine then takes them one by one and checks each. Contract 41.
// Methods and where they come from: SOURCES.md.
// Uses: the engine (K) and its shapes (H, core/fdip_shapes.js). Used by: faces/box.html.

// ==== BOX BEGIN ====
const PLAYCED_BOX = function (K, H) {
  "use strict";
  const GEOMETRY = "flat_shapes", STAGE = "box_places", MOST = 600, KINDS = 40, TAU = 2 * Math.PI, g = H.geometry;
  const isNum = v => typeof v === "number" && Number.isFinite(v), own = (o, k) => !!o && Object.prototype.hasOwnProperty.call(o, k);

  // --- The question: two tables like the engine's own (contract 20), one for the box and one for each kind of thing in it.
  const pick = (value, label) => ({ value, label }), is = (key, ...v) => q => v.includes(q[key]), filling = q => q.items.some(t => t.fill);
  const SETTINGS = [
    { key: "goal", label: "Goal", kind: "choice", start: "fit", choices: [pick("fit", "Fit them into this box"), pick("smallest", "Find the smallest box")] },
    { key: "grow", label: "What may change", kind: "choice", start: "both", when: is("goal", "smallest"), choices: [pick("both", "Width and depth"), pick("depth", "Only the depth")] },
    { key: "width", label: "Box width inside", kind: "number", start: 400, above: 0, length: true, when: q => q.goal === "fit" || q.grow === "depth" },
    { key: "depth", label: "Box depth inside", kind: "number", start: 300, above: 0, length: true, when: is("goal", "fit") },
    { key: "around", label: "Around the things", kind: "choice", start: "squares", choices: [pick("none", "Nothing"), pick("squares", "Foam with squares to pull out"), pick("cut", "Foam to cut")] },
    { key: "square", label: "Size of one square", kind: "number", start: 10, above: 0, length: true, when: is("around", "squares") },
    { key: "gap", label: "Between two things", foam: "Foam between two holes", kind: "number", start: 20, least: 0, length: true },
    { key: "edge", label: "Along the walls", foam: "Foam along the walls", kind: "number", start: 25, least: 0, length: true },
    { key: "share", label: "Room that is left over", kind: "choice", start: "even", when: q => q.goal === "fit" && !filling(q), choices: [pick("even", "Share it out"), pick("whole", "Keep it in one piece")] },
    { key: "under", label: "Foam below and above", kind: "number", start: 25, least: 0, length: true, more: true, when: is("around", "squares", "cut") },
    { key: "attempts", label: "Attempts", kind: "whole", start: 300, above: 0, most: 5000, more: true, help: "More attempts take longer and may find a tighter layout." },
    { key: "seed", label: "Start number for chance", kind: "whole", start: 1, least: 0, most: 1e9, more: true, help: "The same number gives the same layout again." },
  ];
  const shapeIs = (...v) => t => v.includes(t.shape);
  const ITEM = [
    { key: "shape", label: "Shape", kind: "choice", start: "box", choices: [pick("box", "Rectangle"), pick("circle", "Circle"), pick("many", "Equal sides"), pick("drawn", "Your own")] },
    { key: "amount", label: "How many", kind: "whole", start: 1, above: 0, most: MOST, when: t => !t.fill },
    { key: "fill", label: "As many as fit in what is left", kind: "tick", start: false },
    { key: "w", label: "Width", circle: "Across", many: "Across, corner to corner", kind: "number", start: 80, above: 0, length: true },
    { key: "d", label: "Depth", kind: "number", start: 50, above: 0, length: true, when: shapeIs("box", "drawn") },
    { key: "sides", label: "Number of sides", kind: "whole", start: 6, least: 3, most: 24, when: shapeIs("many") },
    { key: "round", label: "Corners rounded by", kind: "number", start: 0, least: 0, length: true, when: shapeIs("box") },
    { key: "room", label: "Free on every side", foam: "Hole larger on every side by", kind: "number", start: 1, least: 0, length: true },
    { key: "turn", label: "May it be turned?", kind: "choice", start: "quarter", when: t => t.shape !== "circle", choices: [pick("quarter", "By quarter turns"), pick("any", "Any way, in steps of 15\u00b0"), pick("no", "No")] },
    { key: "high", label: "Height, if it matters", kind: "number", start: 0, least: 0, length: true },
  ];
  const matters = (d, q) => !d.when || d.when(q), labelOf = (d, q, item) => item && own(d, item.shape) ? d[item.shape] : d.foam && q.around !== "none" ? d.foam : d.label;
  function check(d, v) {
    if (d.kind === "tick") return typeof v === "boolean" ? { ok: true, value: v } : { ok: false, message: "Yes or no is needed here." };
    if (d.kind === "choice") return d.choices.some(c => c.value === v) ? { ok: true, value: v } : { ok: false, message: "Choose one of the list." };
    if (!isNum(v)) return { ok: false, message: "A number is needed here." }; if (d.kind === "whole" && !Number.isInteger(v)) return { ok: false, message: "A whole number is needed here." };
    if (d.above !== undefined && !(v > d.above)) return { ok: false, message: "This must be more than " + d.above + "." }; if (d.least !== undefined && v < d.least) return { ok: false, message: "This must be " + d.least + " or more." };
    if (d.most !== undefined && v > d.most) return { ok: false, message: "At most " + d.most.toLocaleString("en-US") + "." }; return { ok: true, value: v };
  }
  // The corners of a shape of your own: at most 64, no line crossing another, the middle of its width and depth at 0, 0.
  const sizeOf = v => [0, 1].map(k => Math.max(...v.map(p => p[k])) - Math.min(...v.map(p => p[k])));
  function goodCorners(v) {
    if (!Array.isArray(v) || v.length < 3 || v.length > 64 || !v.every(p => Array.isArray(p) && p.length === 2 && p.every(isNum))) return null; const at = [0, 1].map(k => (Math.max(...v.map(p => p[k])) + Math.min(...v.map(p => p[k]))) / 2), size = sizeOf(v); if (!(size[0] > 0 && size[1] > 0)) return null;
    const turn = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]), n = v.length, on = (a, b, c) => turn(a, b, c) === 0 && Math.min(a[0], b[0]) <= c[0] && c[0] <= Math.max(a[0], b[0]) && Math.min(a[1], b[1]) <= c[1] && c[1] <= Math.max(a[1], b[1]);
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) { const a = v[i], b = v[(i + 1) % n], c = v[j], e = v[(j + 1) % n], next = j === i + 1 || i === 0 && j === n - 1; if (next) { if (j === i + 1 ? on(a, b, e) || on(c, e, a) : on(a, b, c) || on(c, e, b)) return null; continue; } if (on(a, b, c) || on(a, b, e) || on(c, e, a) || on(c, e, b) || turn(a, b, c) * turn(a, b, e) < 0 && turn(c, e, a) * turn(c, e, b) < 0) return null; }
    const w = v.map(p => [p[0] - at[0], p[1] - at[1]]); return Math.abs(H.areaOf(w)) > 1e-9 * (size[0] + size[1]) ** 2 ? w : null;
  }
  const table = (list, raw, o) => { list.forEach(d => { const c = own(raw, d.key) ? check(d, raw[d.key]) : { ok: false }; o[d.key] = c.ok ? c.value : d.start; }); return o; };
  function cleanItem(raw) {
    const t = { name: typeof (raw && raw.name) === "string" ? raw.name.replace(/\s+/g, " ").trim().slice(0, 40) : "" }; table(ITEM, raw, t); const v = goodCorners(raw && raw.corners); if (v) { t.corners = v; if (t.shape === "drawn") { const s = sizeOf(v), fx = t.w / s[0], fy = t.d / s[1]; if (Math.abs(fx - 1) > 1e-9 || Math.abs(fy - 1) > 1e-9) t.corners = v.map(p => [p[0] * fx, p[1] * fy]); } } else if (t.shape === "drawn") t.shape = "box"; return t;
  }
  const FIRST = [{ name: "Box", shape: "box", w: 120, d: 80, amount: 2, round: 3 }, { name: "Round tin", shape: "circle", w: 60, amount: 3 }, { name: "Bracket", shape: "drawn", w: 110, d: 90, amount: 1, corners: [[-55, -45], [55, -45], [55, -15], [-25, -15], [-25, 45], [-55, 45]] }];
  function clean(raw) { const q = { length: raw && raw.length === "none" ? "none" : "mm", items: (raw && Array.isArray(raw.items) ? raw.items : FIRST).slice(0, KINDS).map(cleanItem) }; return table(SETTINGS, raw, q); }
  // What keeps this question from being asked: [{ key, item?, message }].
  function lacking(raw) {
    const out = [], items = Array.isArray(raw.items) ? raw.items : []; SETTINGS.forEach(d => { if (matters(d, raw)) { const c = check(d, raw[d.key]); if (!c.ok) out.push({ key: d.key, message: c.message }); } }); if (!items.length) out.push({ key: "items", message: "Add something to pack first." });
    items.forEach((t, item) => { ITEM.forEach(d => { if (matters(d, t)) { const c = check(d, t[d.key]); if (!c.ok) out.push({ item, key: d.key, message: c.message }); } }); if (t.shape === "drawn" && !goodCorners(t.corners)) out.push({ item, key: "shape", message: "This outline cannot be used: it crosses itself or is flat." }); if (t.shape === "box" && isNum(t.round) && isNum(t.w) && isNum(t.d) && t.round > Math.min(t.w, t.d) / 2) out.push({ item, key: "round", message: "At most half of the shorter side." }); }); if (out.length) return out;
    if (items.reduce((s, t) => s + (t.fill ? 0 : t.amount), 0) > MOST) out.push({ key: "items", message: "At most " + MOST + " things in one box." });
    if (raw.goal === "smallest" && items.every(t => t.fill)) out.push({ key: "items", message: "Say of at least one thing how many there are. Otherwise the smallest box is an empty one." });
    if (raw.goal === "fit") ["width", "depth"].forEach(k => { if (raw[k] <= 2 * raw.edge) out.push({ key: k, message: "Nothing is left between the walls." }); }); else if (raw.grow === "depth") { const need = leastWidth(clean(raw)); if (raw.width < need * (1 - 1e-9)) out.push({ key: "width", message: "One of them needs " + K.lengthText(need, raw.length === "mm" ? "mm" : "none", null, 1) + " here." }); }
    if (raw.around === "squares") { const most = Math.max(...items.map(t => t.w + (t.d || 0)), raw.goal === "fit" ? Math.max(raw.width, raw.depth) : 0); if (most / raw.square > 400) out.push({ key: "square", message: "Too small: more than 400 squares side by side." }); } return out;
  }

  // --- A thing as the engine knows it. room: how much larger all around; that is the hole in the foam, or the air that belongs to it.
  function spec(t, room) {
    const c = room || 0, more = c > 0 ? { round: c } : {}; if (t.shape === "circle") return { shape: "disk", params: { r: t.w / 2 + c } }; if (t.shape === "many") return { shape: "ngon", params: Object.assign({ n: t.sides, r: t.w / 2 }, more) }; if (t.shape === "drawn") return { shape: "drawn", params: Object.assign({ corners: t.corners.map(p => p.slice()) }, more) };
    const r = Math.min(t.round, Math.min(t.w, t.d) / 2) + c; return { shape: "box", params: Object.assign({ w: t.w + 2 * c, h: t.d + 2 * c }, r > 0 ? { round: r } : {}) };
  }
  // After which angle it looks the same again, and in which ways it may stand.
  const samePast = t => t.shape === "circle" ? 0 : t.shape === "many" ? 360 / t.sides : t.shape === "drawn" ? 360 : t.w === t.d ? 90 : 180;
  function anglesOf(t, extra) { const past = samePast(t), step = t.turn === "any" ? 15 : 90, out = []; if (!past) return [0]; for (let a = 0; a < (t.turn === "no" ? 1 : 360); a += step) { let b = (a + (extra || 0)) % past; if (past - b < 1e-9) b = 0; if (!out.some(x => Math.abs(x - b) < 1e-9)) out.push(b); } return out; }

  // --- The things of one question, standing in each way they may: pieces, rounding and the room they take. Kept for the whole search.
  function poses(q) {
    const known = new Map(), pairs = new Map(), forms = q.items.map(t => { const s = spec(t, t.room); return H.formOf(s.shape, s.params); });
    const pose = (k, a) => { const key = k + "/" + a; let p = known.get(key); if (p) return p; const v = H.placed(forms[k], 0, 0, a * TAU / 360).map(x => x.v), r = forms[k].round, all = v.flat(), low = i => all.reduce((m, z) => Math.min(m, z[i]), Infinity) - r, high = i => all.reduce((m, z) => Math.max(m, z[i]), -Infinity) + r; p = { key, k, a, v, r, x0: low(0), y0: low(1), x1: high(0), y1: high(1) }; known.set(key, p); return p; };
    // Where the middle of Q may not be, seen from the middle of P: one convex shape for each two pieces. More: gap and both roundings around it.
    const pair = (P, Q) => { const key = P.key + "|" + Q.key; let l = pairs.get(key); if (l) return l; const all = H.noGo(P.v, Q.v); l = all.map(m => { const one = [m], xs = m.v.map(z => z[0]); one.fine = all.fine; return { one, x0: Math.min(...xs), x1: Math.max(...xs) }; }); pairs.set(key, l); return l; };
    return { pose, pair, forms };
  }
  const leastWidth = q => { const set = poses(q), s = q.around === "squares" ? q.square : 0, w = Math.max(...q.items.map((t, k) => Math.min(...anglesOf(t).map(a => { const p = set.pose(k, a); return p.x1 - p.x0; })))); return s ? (Math.ceil(w / s - 1e-9) + 2 * Math.ceil(q.edge / s - 1e-9)) * s : w + 2 * q.edge; };

  // --- Placing one after the other, each as low as it can go: into a gap between others when it fits there, not only on top. For each
  // way it may stand, and for many columns side by side, the lowest free place is kept; a new neighbor only ever lifts it. Columns
  // are added where a new neighbor begins and ends, because things that fit exactly fit only there.
  function flatLayer(set, W, D, gap, edge) {
    const placed = [], states = new Map(), tiny = 1e-10 * (W + (isFinite(D) ? D : W)), MOST_COLUMNS = 240;
    const lift = c => { for (let again = true; again;) { again = false; for (let i = 0; i < c.no.length; i += 2) if (c.no[i] + tiny < c.y && c.y < c.no[i + 1] - tiny) { c.y = c.no[i + 1]; again = true; } } };
    const block = (c, P, Q) => { const R0 = P.pose.r + Q.r + gap; for (const m of set.pair(P.pose, Q)) { const dx = c.x - P.x; if (dx <= m.x0 - R0 + tiny || dx >= m.x1 + R0 - tiny) continue; const up = H.reachOut(m.one, R0, dx, 0, 0, 1), down = H.reachOut(m.one, R0, dx, 0, 0, -1); if (up !== null && down !== null) c.no.push(P.y - down, P.y + up); } };
    function stateOf(Q) {
      let s = states.get(Q.key); if (s === undefined) { const lo = edge - Q.x0, hi = W - edge - Q.x1, y0 = edge - Q.y0, y1 = D - edge - Q.y1; s = hi < lo - tiny || y1 < y0 - tiny ? null : { lo, hi: Math.max(lo, hi), y0, y1: Math.max(y0, y1), upTo: 0, columns: [] }; if (s) for (let i = 0; i <= 40; i++) if (!i || s.hi > s.lo) s.columns.push({ x: s.lo + (s.hi - s.lo) * i / 40, y: y0, no: [] }); states.set(Q.key, s); }
      if (s) for (; s.upTo < placed.length; s.upTo++) {
        const P = placed[s.upTo], R0 = P.pose.r + Q.r + gap; s.columns.forEach(c => { const had = c.no.length; block(c, P, Q); if (c.no.length > had) lift(c); });
        for (const m of set.pair(P.pose, Q)) for (const x of [P.x + m.x0 - R0, P.x + m.x1 + R0]) if (x > s.lo && x < s.hi && s.columns.length < MOST_COLUMNS && !s.columns.some(c => Math.abs(c.x - x) < 1e3 * tiny)) { const c = { x, y: s.y0, no: [] }; for (let i = 0; i <= s.upTo; i++) block(c, placed[i], Q); lift(c); s.columns.push(c); }
      }
      return s;
    }
    // How far it can go on in a straight line, to the left or down, before it touches something.
    const slide = (Q, x, y, low, level) => { let to = low; for (const P of placed) { const R0 = P.pose.r + Q.r + gap; for (const m of set.pair(P.pose, Q)) { const sx = level ? 0 : x - P.x, sy = level ? y - P.y : 0, t = H.reachOut(m.one, R0, sx, sy, level ? 1 : 0, level ? 0 : 1); if (t === null) continue; const end = t + (level ? P.x : P.y), at = level ? x : y; if (end <= at + 1e-9 * (Math.abs(at) + R0) && end > to) { const back = H.reachOut(m.one, R0, sx, sy, level ? -1 : 0, level ? 0 : -1); if (back !== null && t + back > tiny) to = end; } } } return Math.min(to, level ? x : y); };
    return {
      put(k, angles, how) {
        let best = null; for (const a of angles) { const Q = set.pose(k, a), s = stateOf(Q); if (s) for (const c of s.columns) if (c.y <= s.y1 + tiny) { const v = how(c.y + Q.y1, c.y, c.x + Q.x1); if (!best || v < best.v - tiny || v < best.v + tiny && c.x < best.x) best = { v, x: c.x, y: Math.min(c.y, s.y1), Q, s }; } }
        if (!best) return false; let { x, y } = best; const { Q, s } = best; for (let i = 0; i < 6; i++) { const was = x + y; x = slide(Q, x, y, s.lo, true); y = slide(Q, x, y, s.y0, false); if (was - x - y < 1e-6 * W) break; } placed.push({ k, a: Q.a, x, y, pose: Q }); return true;
      },
      take(list) { list.forEach(p => placed.push({ k: p.k, a: p.a, x: p.x, y: p.y, pose: set.pose(p.k, p.a) })); }, places: () => placed.map(({ k, a, x, y }) => ({ k, a, x, y })),
      size: () => [Math.max(0, ...placed.map(p => p.x + p.pose.x1)) + edge, Math.max(0, ...placed.map(p => p.y + p.pose.y1)) + edge],
      middle(list) { const all = list.map(p => [p, set.pose(p.k, p.a)]), mid = (at, a, b, L) => (L - Math.min(...all.map(([p, s]) => p[at] + s[a])) - Math.max(...all.map(([p, s]) => p[at] + s[b]))) / 2, dx = mid("x", "x0", "x1", W), dy = mid("y", "y0", "y1", D); return list.map(p => Object.assign({}, p, { x: p.x + dx, y: p.y + dy })); },
    };
  }

  // --- The same on squares of foam. A thing needs every square it touches; how it lies in them is chosen so that these are few.
  const squaresIn = (W, s) => { const n = Math.floor(W / s + 1e-9); return { n, off: (W - n * s) / 2 }; };
  function touched(pieces, r, s, ox, oy) {               // the squares a thing touches; square 0, 0 has its lower left corner at ox, oy
    const all = pieces.flat(), at = (k, o) => [Math.floor((Math.min(...all.map(p => p[k])) - r - o) / s + 1e-6), Math.ceil((Math.max(...all.map(p => p[k])) + r - o) / s - 1e-6) - 1], [i0, i1] = at(0, ox), [j0, j1] = at(1, oy), own = pieces.map(v => H.piece(v)), cells = [], h = s / 2;
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const x = ox + i * s, y = oy + j * s, c = H.piece([[x, y], [x + s, y], [x + s, y + s], [x, y + s]]); if (own.some(p => Math.hypot(p.x - x - h, p.y - y - h) - p.R - s < r && H.gap(c, p, r + s) < r - 1e-6 * s)) cells.push([i, j]); } return cells;
  }
  function footprint(set, pose, s) {
    if (!set.feet) set.feet = new Map(); const key = pose.key + "/" + s; let best = set.feet.get(key); if (best) return best; best = null; const shifts = (lo, hi) => [0, 1, 2, 3, 4, 5].map(i => i * s / 6 - lo).concat(Math.ceil((hi - lo) / s - 1e-9) * s - hi - 0, (Math.ceil((hi - lo) / s - 1e-9) * s - hi - lo) / 2);
    for (const sx of shifts(pose.x0, pose.x1)) for (const sy of shifts(pose.y0, pose.y1)) { const cells = touched(pose.v.map(v => v.map(p => [p[0] + sx, p[1] + sy])), pose.r, s, 0, 0), w = Math.max(...cells.map(c => c[0])) + 1, h = Math.max(...cells.map(c => c[1])) + 1, off = Math.abs(sx + (pose.x0 + pose.x1) / 2 - w * s / 2) + Math.abs(sy + (pose.y0 + pose.y1) / 2 - h * s / 2); if (!cells.some(c => c[0] < 0 || c[1] < 0)) if (!best || cells.length < best.cells.length || cells.length === best.cells.length && (w * h < best.w * best.h || w * h === best.w * best.h && off < best.off - 1e-9)) best = { cells, w, h, sx, sy, off }; }
    set.feet.set(key, best); return best;
  }
  function squareLayer(set, W, D, gap, edge, s) {
    const X = squaresIn(W, s), Y = isFinite(D) ? squaresIn(D, s) : { n: 0, off: 0 }, m = Math.ceil(gap / s - 1e-9), ex = Math.max(0, Math.ceil((edge - X.off) / s - 1e-9)), ey = Math.max(0, Math.ceil((edge - Y.off) / s - 1e-9)), open = !isFinite(D), nx = X.n, placed = [], from = new Map(); let ny = open ? 64 : Y.n, shut = new Uint8Array(nx * ny);
    const mark = p => { p.foot.cells.forEach(([i, j]) => { for (let y = Math.max(0, p.j + j - m); y <= Math.min(ny - 1, p.j + j + m); y++) for (let x = Math.max(0, p.i + i - m); x <= Math.min(nx - 1, p.i + i + m); x++) shut[y * nx + x] = 1; }); placed.push(p); }, top = () => Math.max(0, ...placed.map(p => p.j + p.foot.h));
    // Which squares a thing takes where it lies now. A layout that was turned back has its things elsewhere in their squares than footprint() would put them.
    const lying = p => { const pose = set.pose(p.k, p.a), all = touched(pose.v.map(v => v.map(z => [z[0] + p.x, z[1] + p.y])), pose.r, s, X.off, Y.off), i = Math.min(...all.map(c => c[0])), j = Math.min(...all.map(c => c[1])), cells = all.map(c => [c[0] - i, c[1] - j]); return { k: p.k, a: p.a, i, j, foot: { cells, w: Math.max(...cells.map(c => c[0])) + 1, h: Math.max(...cells.map(c => c[1])) + 1, sx: p.x - X.off - i * s, sy: p.y - Y.off - j * s } }; };
    const free = (f, i, j) => { for (const c of f.cells) if (shut[(j + c[1]) * nx + i + c[0]]) return false; return true; };
    return {
      put(k, angles, how) {
        let best = null; for (const a of angles) {
          const pose = set.pose(k, a), f = footprint(set, pose, s); if (open) while (ny < top() + f.h + m + 2 * ey + 1) { const wide = new Uint8Array(nx * ny * 2); wide.set(shut); shut = wide; ny *= 2; }
          const last = nx - ex - f.w, end = ny - ey - f.h; let at = from.get(pose.key); if (at === null || last < ex) continue; let [i, j] = at || [ex, ey];
          for (; j <= end; j++, i = ex) { while (i <= last && !free(f, i, j)) i++; if (i <= last) break; } if (j > end) { from.set(pose.key, null); continue; } from.set(pose.key, [i, j]);
          const v = how((j + f.h) * s, j * s, (i + f.w) * s); if (!best || v < best.v - 1e-9 * s) best = { v, k, a, i, j, foot: f };
        } if (!best) return false; mark(best); return true;
      },
      take(list) { list.forEach(p => mark(lying(p))); }, places: () => placed.map(p => ({ k: p.k, a: p.a, x: X.off + p.i * s + p.foot.sx, y: Y.off + p.j * s + p.foot.sy })),
      size: () => [(Math.max(0, ...placed.map(p => p.i + p.foot.w)) + ex) * s, (top() + ey) * s],
      middle(list) { const all = list.map(lying), mid = (c, len, n) => Math.floor((n - Math.min(...all.map(p => p[c])) - Math.max(...all.map(p => p[c] + p.foot[len]))) / 2), dx = mid("i", "w", X.n) * s, dy = mid("j", "h", Y.n) * s; return list.map(p => Object.assign({}, p, { x: p.x + dx, y: p.y + dy })); },
    };
  }

  // --- One attempt: a list of kinds in this order. flip: the box is filled from its side instead; the layout is turned back afterwards.
  const HOWS = [(top, y) => top, (top, y) => top + y, (top, y, right) => top + 0.15 * right, (top, y) => y];
  function attempt(q, set, W, D, order, o) {
    const flip = !!o.flip && isFinite(D), gap = q.gap + (o.more || 0), edge = q.edge + (o.more || 0), w = flip ? D : W, d = flip ? W : D, layer = q.around === "squares" ? squareLayer(set, w, d, gap, edge, q.square) : flatLayer(set, w, d, gap, edge), turn = p => flip ? { k: p.k, a: (p.a + 270) % 360, x: p.y, y: D - p.x } : p, lost = new Set(), missing = [], how = HOWS[(o.how || 0) % HOWS.length];
    if (o.take) layer.take(o.take); const ways = q.items.map(t => anglesOf(t, flip ? 90 : 0)); for (const k of order) if (lost.has(k) || !layer.put(k, ways[k], how)) { lost.add(k); missing.push(k); if (o.strict) return null; }
    if (o.fill) for (const k of o.fill) while (layer.places().length < MOST && layer.put(k, ways[k], how));
    const size = layer.size(), places = layer.places(); return { places: places.map(turn), missing, size: flip ? [size[1], size[0]] : size, used: flip ? size[1] / d : size[1] / (isFinite(d) ? d : 1), flip, layer };
  }

  // Moves each thing a little wherever its nearest neighbor or wall gets farther away. So the least room in the layout never gets less.
  function spread(q, set, W, D, list) {
    if (list.length > 60) return list; const s = q.around === "squares" ? q.square : 0, X = s ? squaresIn(W, s) : null, Y = s ? squaresIn(D, s) : null, all = list.map(p => { const pose = set.pose(p.k, p.a), o = { p: Object.assign({}, p), pose, pieces: pose.v.map(v => H.piece(v)) }; if (s) o.cells = touched(pose.v.map(v => v.map(z => [z[0] + p.x, z[1] + p.y])), pose.r, s, X.off, Y.off); return o; });
    const moved = (o, dx, dy) => H.placed({ pieces: o.pieces }, o.p.x + dx, o.p.y + dy, 0), apart = (o, at, t) => { let m = Infinity; for (const a of at) for (const b of H.placed({ pieces: t.pieces }, t.p.x, t.p.y, 0)) m = Math.min(m, H.gap(a, b, Infinity)); return m - o.pose.r - t.pose.r; };
    const whole = (o, i, j) => { let m = Infinity; for (const c of o.cells) { const x = c[0] + i, y = c[1] + j; m = Math.min(m, (Math.min(x, X.n - 1 - x) * s + X.off - q.edge) / s, (Math.min(y, Y.n - 1 - y) * s + Y.off - q.edge) / s); if (m < -1e-9) return -1; } const need = Math.ceil(q.gap / s - 1e-9); for (const t of all) if (t !== o) for (const a of o.cells) for (const b of t.cells) if (Math.max(Math.abs(a[0] + i - b[0]), Math.abs(a[1] + j - b[1])) - 1 < need) return -1; return 0; };
    // The room around a thing here, with walls and neighbors counted by what is over the least that was asked.
    const roomAt = (o, dx, dy) => { const x = o.p.x + dx, y = o.p.y + dy; let m = Math.min(x + o.pose.x0, y + o.pose.y0, W - x - o.pose.x1, D - y - o.pose.y1) - q.edge; const at = moved(o, dx, dy); for (const t of all) if (t !== o) { m = Math.min(m, apart(o, at, t) - q.gap); if (m < 0) return m; } return m; };
    let step = s ? Math.max(s, Math.round(Math.min(W, D) / 10 / s) * s) : Math.min(W, D) / 10; const end = s || Math.min(W, D) / 800;
    for (let round = 0; round < 60; round++) { let any = false; for (const o of all) { let now = roomAt(o, 0, 0), to = null; for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) { const r = roomAt(o, i * step, j * step); if (r > now + 1e-3 * end && (!s || whole(o, Math.round(i * step / s), Math.round(j * step / s)) === 0)) { now = r; to = [i, j]; } } if (to) { any = true; o.p.x += to[0] * step; o.p.y += to[1] * step; if (s) o.cells = o.cells.map(c => [c[0] + Math.round(to[0] * step / s), c[1] + Math.round(to[1] * step / s)]); } } if (!any) { if (step <= end * (1 + 1e-9)) break; step = s ? Math.max(s, Math.floor(step / 2 / s) * s) : step / 2; } }
    return all.map(o => o.p);
  }

  // --- The search: orders by size first, then the best one with a few things swapped. The same question gives the same answer.
  function* search(q) {
    const set = poses(q), area = set.forms.map(f => f.area), long = q.items.map((t, k) => { const p = set.pose(k, 0); return Math.max(p.x1 - p.x0, p.y1 - p.y0); }), thin = q.items.map((t, k) => { const p = set.pose(k, 0); return Math.min(p.x1 - p.x0, p.y1 - p.y0); }), fixed = q.items.flatMap((t, k) => t.fill ? [] : Array(t.amount).fill(k)), fill = q.items.map((t, k) => t.fill ? k : -1).filter(k => k >= 0).sort((a, b) => area[b] - area[a]), rng = K.makeRng(q.seed, 1, 0, "box");
    const by = f => fixed.slice().sort((a, b) => f[b] - f[a] || a - b), starts = [by(area), by(long), by(thin), by(area.map((a, k) => a + long[k] * long[k]))], swapped = order => { const out = order.slice(), n = 1 + Math.floor(rng() * 3); for (let i = 0; i < n && out.length > 1; i++) { const a = Math.floor(rng() * out.length), b = Math.floor(rng() * out.length); [out[a], out[b]] = [out[b], out[a]]; } return out; };
    const left = r => r.missing.reduce((s, k) => s + area[k], 0), squares = q.around === "squares", both = q.goal === "smallest" && q.grow === "both"; let best = null, tops = [];
    const keep = r => { tops = tops.concat(r).sort((a, b) => a.score - b.score).filter((x, i, l) => !i || x.score !== l[i - 1].score).slice(0, 3); best = tops[0]; };
    if (q.goal === "fit") {
      const W = q.width, D = q.depth, whole = area.reduce((s, a, k) => s + a * (q.items[k].fill ? 0 : q.items[k].amount), 0) || 1; let rest = null;
      if (fixed.length) for (let i = 0; i < q.attempts; i++) {
        const order = i < 8 ? starts[i >> 1] : swapped(best.order), r = attempt(q, set, W, D, order, { flip: i % 2 === 1, how: i < 8 ? 0 : Math.floor(rng() * HOWS.length) }); r.order = order; r.score = r.missing.length ? 1 + left(r) / whole : r.used * 0.5; keep(r); yield { done: (i + 1) / q.attempts, placed: best.places.length, of: fixed.length }; if (!best.missing.length && !fill.length && q.share === "even") break;
      } else rest = Array.from({ length: Math.min(16, q.attempts) }, (_, i) => ({ places: [], missing: [], order: [], flip: i % 2 === 1, how: i >> 1 }));
      if (fill.length) return { size: [W, D], places: (yield* filled(rest || tops, W, D)), missing: best ? best.missing : [] };
      let places = best.places; if (q.share === "even" && places.length) {      // the most room that all of them can have around them
        const chosen = best.missing.length ? best.places.map(p => p.k) : best.order, tries = more => { for (let i = 0; i < 10; i++) { const r = attempt(q, set, W, D, i < 2 ? chosen : i < 6 ? chosen.slice().sort((a, b) => [area, long, thin, area][i - 2][b] - [area, long, thin, area][i - 2][a]) : swapped(chosen), { flip: i % 2 === 0 ? best.flip : !best.flip, more, strict: true, how: i % 2 }); if (r) return r; } return null; };
        if (squares) { for (let n = 1; n < 200; n++) { const r = tries(n * q.square); if (!r) break; places = r.places; yield { more: n * q.square, placed: places.length, of: fixed.length }; } } else { let lo = 0, hi = Math.min(W, D) / 2; for (let n = 0; n < 12; n++) { const mid = (lo + hi) / 2, r = tries(mid); if (r) { lo = mid; places = r.places; } else hi = mid; yield { more: lo, placed: places.length, of: fixed.length }; } }
        places = spread(q, set, W, D, attempt(q, set, W, D, [], {}).layer.middle(places));
      }
      return { size: [W, D], places, missing: best.missing };
    }
    // The smallest box: the width is given or tried out, and the depth is what the things then need.
    const s = squares ? q.square : 0, least = leastWidth(q), guess = Math.sqrt(area.reduce((m, a, k) => m + (q.items[k].fill ? 0 : a * q.items[k].amount), 0) / 0.72) + 2 * q.edge, even = w => Math.max(least, s ? Math.round(w / s) * s : w);
    for (let i = 0; i < q.attempts; i++) {
      const W = !both ? q.width : even(i < 12 ? guess * (0.7 + i * 0.075) : best && i % 3 ? best.W * (1 + (rng() - 0.5) * 0.16) : guess * (0.65 + rng() * 0.95)), order = both && i < 12 ? starts[i % 2] : i < 4 ? starts[i] : swapped(best ? best.order : starts[0]), r = attempt(q, set, W, Infinity, order, { how: i < 12 ? 0 : Math.floor(rng() * HOWS.length) }); if (r.missing.length) continue;
      r.order = order; const w = both ? Math.min(W, Math.max(least, r.size[0])) : W, d = r.size[1], long_ = Math.max(w / d, d / w); r.W = w; r.D = d; r.score = both ? w * d * (1 + Math.max(0, long_ - 2)) : d; keep(r); yield { done: (i + 1) / q.attempts, size: [best.W, best.D] };
    }
    if (!best) return null; return { size: [best.W, best.D], places: fill.length ? yield* filled([best], best.W, best.D) : best.places, missing: [] };

    // What is left over is filled with the things that have no number, the larger ones first.
    function* filled(list, W, D) { let most = null; for (const r of list) for (let i = 0; i < 4; i++) { const t = attempt(q, set, W, D, [], { take: r.places, fill, how: r.how === undefined ? i : r.how, flip: false }), v = t.places.reduce((m, p) => m + (q.items[p.k].fill ? area[p.k] : 0), 0); if (!most || v > most.v) most = { v, places: t.places }; yield { filled: most.places.length }; if (r.how !== undefined) break; } return most.places; }
  }

  // --- Asking the engine. The stage hands it the places; what the engine records is the question and everything in the box.
  const boxOf = (q, size) => { const c = K.containerOf({ bounded: true, shape: "rectangle", width: size[0], height: size[1], length: q.length }); if (q.edge > 0) c.inset = q.edge; return c; };
  function propose(view) {
    const ask = view.config.legacy.box, p = ask.places[view.step - 1]; if (!p) return { done: true, message: "No more places" };
    const t = ask.question.items[p.k], s = spec(t, t.room); return { unit: { id: null, coords: [p.x - ask.size[0] / 2, p.y - ask.size[1] / 2], orientation: p.a ? [p.a * TAU / 360] : null, shape: s.shape, params: s.params } };
  }
  if (!K.listStages().propose.some(s => (s.id || s) === STAGE)) K.registerStage("propose", propose, { id: STAGE, optIn: true });
  const tidy = v => +v.toFixed(9);
  function* prepare(raw) {
    const q = clean(raw), found = yield* search(q); if (!found) return { q, request: null, missing: null }; const missing = q.items.map((t, k) => t.fill ? 0 : t.amount - found.places.filter(p => p.k === k).length), places = found.places.map(p => ({ k: p.k, a: tidy(p.a % 360), x: tidy(p.x), y: tidy(p.y) })), size = found.size.map(tidy); if (!places.length) return { q, size, request: null, missing };
    return { q, size, missing, request: { geometry: GEOMETRY, solverMode: "manual", container: boxOf(q, size), stack: { seed: [], propose: [STAGE], adjust: [], validate: [], finalize: [] }, recordEvents: false, config: { targetN: places.length, maxSteps: places.length + 1, patience: 200, tolerance: q.gap, totalAttempts: 1, seedForm: "custom", length: q.length, legacy: { r0: 1, box: { question: q, size, places } } } } };
  }

  // --- What a run holds. null when its question, its box and its units do not belong together.
  function fits(bp) {
    try {
      const ask = bp && bp.config && bp.config.legacy && bp.config.legacy.box; if (!ask || bp.geometry.id !== GEOMETRY || !Array.isArray(ask.places) || !Array.isArray(ask.size)) return null; const q = clean(ask.question); if (!sameValues(q, ask.question)) return null;
      const box = boxOf(q, ask.size), c = bp.winner && bp.winner.container !== undefined ? bp.winner.container : bp.container; if (!sameValues(box, c) || q.goal === "fit" && !sameValues(ask.size, [q.width, q.depth]) || bp.finalUnits.length !== ask.places.length || bp.config.tolerance !== q.gap) return null;
      const units = bp.finalUnits.map((u, i) => { const p = ask.places[i], t = q.items[p.k], s = spec(t, t.room), want = g.canonicalize({ id: u.id, coords: [p.x - ask.size[0] / 2, p.y - ask.size[1] / 2], orientation: p.a ? [p.a * TAU / 360] : null, shape: s.shape, params: s.params }); return sameValues(want, u) ? { u, k: p.k } : null; }); if (units.some(u => !u)) return null; return summary(q, ask.size, units);
    } catch (e) { return null; }
  }
  const sameValues = (a, b) => { if (isNum(a) && isNum(b)) return Math.abs(a - b) <= 1e-8 * (1 + Math.abs(a)); if (a === null || typeof a !== "object") return a === b || a === undefined && b === null || a === null && b === undefined; if (b === null || typeof b !== "object" || Array.isArray(a) !== Array.isArray(b)) return false; const x = Object.keys(a).filter(k => a[k] !== undefined), y = Object.keys(b).filter(k => b[k] !== undefined); return x.length === y.length && x.every(k => own(b, k) && sameValues(a[k], b[k])); };
  function summary(q, size, units) {
    const counts = q.items.map((t, k) => units.filter(u => u.k === k).length), missing = q.items.map((t, k) => t.fill ? 0 : t.amount - counts[k]), area = q.items.map(t => { const s = spec(t, 0); return H.formOf(s.shape, s.params).area; }), used = counts.reduce((s, n, k) => s + n * area[k], 0); let least = Infinity, wall = Infinity; const box = Object.assign(boxOf(q, size), { inset: 0 });
    units.forEach(({ u }, i) => { wall = Math.min(wall, g.containerClearance(u, box)); for (let j = 0; j < i; j++) least = Math.min(least, g.clearance(u, units[j].u)); }); const grid = q.around === "squares" ? squares(q, size, units) : null, high = Math.max(0, ...units.map(u => q.items[u.k].high));
    return { q, size, units, counts, missing, share: used / (size[0] * size[1]), least: units.length > 1 ? least : null, wall, grid, never: q.goal === "fit" ? never(q) : false, high: high ? { most: high, box: high + (q.around === "none" ? 0 : 2 * q.under) } : null };
  }
  // Too much for any layout: every thing with half the gap around it is a piece of its own, and all of them lie in the box less its edge.
  function never(q) { const h = q.gap / 2, room = Math.max(0, q.width - 2 * q.edge + q.gap) * Math.max(0, q.depth - 2 * q.edge + q.gap); return q.items.reduce((s, t) => { if (t.fill) return s; const f = spec(t, t.room + h); return s + t.amount * H.formOf(f.shape, f.params).area; }, 0) > room * (1 + 1e-9); }

  // --- The foam. Which squares come out, found again from where each thing lies, and whether enough foam stays between the holes.
  function squares(q, size, units) {
    const s = q.square, X = squaresIn(size[0], s), Y = squaresIn(size[1], s), ox = X.off - size[0] / 2, oy = Y.off - size[1] / 2, taken = new Map(), holes = units.map(({ u }, i) => { const b = H.body(u), cells = touched(b.pieces.map(p => p.v), b.round, s, ox, oy); cells.forEach(([x, y]) => { const key = x + "," + y; taken.set(key, (taken.get(key) || []).concat(i)); }); return cells; });
    const m = Math.ceil(q.gap / s - 1e-9), inside = cells => cells.every(([x, y]) => x >= 0 && y >= 0 && x < X.n && y < Y.n && X.off + x * s >= q.edge - 1e-6 * s && Y.off + y * s >= q.edge - 1e-6 * s && X.off + (X.n - 1 - x) * s >= q.edge - 1e-6 * s && Y.off + (Y.n - 1 - y) * s >= q.edge - 1e-6 * s); let ok = holes.every(inside); if (ok) for (const [key, who] of taken) { if (who.length > 1) ok = false; const [x, y] = key.split(",").map(Number); for (let i = -m; i <= m && ok; i++) for (let j = -m; j <= m; j++) { const o = taken.get((x + i) + "," + (y + j)); if (o && o[0] !== who[0]) ok = false; } }
    return { nx: X.n, ny: Y.n, ox, oy, s, holes, out: taken.size, all: X.n * Y.n, ok };
  }

  // --- Taking it along. For a spreadsheet: sideways from the left wall and upward from the front one.
  const LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ", letter = k => k < 26 ? LETTERS[k] : LETTERS[Math.floor(k / 26) - 1] + LETTERS[k % 26], nameOf = (t, k) => t.name || { circle: "Circle", box: "Rectangle", many: "Shape with " + t.sides + " sides", drawn: "Own shape" }[t.shape] + " " + letter(k);
  function rows(s, per, unit) { const f = v => String(+(v / (per || 1)).toFixed(4)), end = unit ? " (" + unit + ")" : "", cell = v => /[",\n]/.test(v) || /^[=+@-]/.test(v) && isNaN(v) ? '"' + (/^[=+@-]/.test(v) ? "'" : "") + v.replace(/"/g, '""') + '"' : v; return [["Mark", "Thing", "From the left" + end, "From the front" + end, "Turned (degrees)"].join(",")].concat(s.units.map(({ u, k }) => [letter(k), cell(nameOf(s.q.items[k], k)), f(u.coords[0] + s.size[0] / 2), f(u.coords[1] + s.size[1] / 2), String(+((u.orientation ? u.orientation[0] : 0) * 360 / TAU).toFixed(4))].join(","))).join("\r\n") + "\r\n"; }
  // The outline of a thing where it lies: { x, y, r } or { corners, bulge }. cut: PLAYCED_CUT. room: with what is kept free around it.
  function outline(u, t, cut, room) { const f = spec(t, room ? t.room : 0), o = g.outline(Object.assign({}, u, f)), c = o.corners; if (c.length === 1) return { x: c[0][0], y: c[0][1], r: o.round }; return cut.movedOutline({ corners: c, round: o.round }, 0); }

  return { SETTINGS, ITEM, matters, labelOf, check, clean, cleanItem, lacking, spec, anglesOf, prepare, fits, summary, squares, never, rows, outline, nameOf, letter, goodCorners, sizeOf, MOST, KINDS, GEOMETRY, STAGE };
};
// ==== BOX END ====
