// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Figures that move: each shows one idea about fitting, with one or two numbers to change and a sentence that says what happened.
// Pages carry the text between the two markers. It needs nothing else; the colors come from the page.
// Used by: faces/textbook.html, and any page of your own. Contract 48.
//
// A figure is { id, name, inputs: [{ key, label, min, max, step, start, unit }], work(v), says(v, r), draw(p, v, r) }. work gives plain
// numbers, so a test can hold them against the engine. p is the pen: { g, w, h, C, dot, box, curve }.

// ==== FIGURES BEGIN ====
const PLAYCED_FIGURES = (() => {
  const TAU = 2 * Math.PI, H = Math.sqrt(3) / 2, E = 1e-9, round = (v, d) => String(+v.toFixed(d)), list = [], add = f => { list.push(f); return f; };
  // How many circles, d across, lie in plain rows on a sheet: in a square grid, or every second row shifted, both ways round. { count, at, how }
  function rows(w, h, d) {
    const grid = Math.floor(w / d + E) * Math.floor(h / d + E), comb = (a, b) => { if (a < d - E || b < d - E) return { n: 0, rows: 0 }; const k = 1 + Math.floor((b - d) / (d * H) + E), full = Math.floor(a / d + E), less = Math.floor((a - d / 2) / d + E); return { n: Math.ceil(k / 2) * full + Math.floor(k / 2) * less, rows: k, full, less }; }, along = comb(w, h), up = comb(h, w), most = Math.max(grid, along.n, up.n), at = [];
    if (most === grid) for (let i = 0; i < Math.floor(w / d + E); i++) for (let j = 0; j < Math.floor(h / d + E); j++) at.push([(i + 0.5) * d, (j + 0.5) * d]); else { const c = most === along.n ? along : up; for (let j = 0; j < c.rows; j++) for (let i = 0; i < (j % 2 ? c.less : c.full); i++) { const a = (i + 0.5 + (j % 2) / 2) * d, b = d / 2 + j * d * H; at.push(c === along ? [a, b] : [b, a]); } }
    return { count: most, at, how: most === grid ? "a square grid" : "shifted rows" };
  }
  const sheet = (p, w, h, at, d, high) => { const s = Math.min((p.w - 20) / w, high / h), x = (p.w - w * s) / 2, y = 8; p.box(x, y, w * s, h * s, "best"); at.forEach(([a, b]) => p.dot(x + a * s, y + h * s - b * s, d / 2 * s, "unit")); };

  add({ id: "rows", name: "From a grid to a honeycomb", inputs: [{ key: "lean", label: "Every row shifted by", min: 0, max: 50, step: 1, start: 0, unit: "% of a circle" }],
    work(v) { const s = v.lean / 100, high = Math.sqrt(1 - s * s); return { covered: Math.PI / 4 / high * 100 }; },
    says: (v, r) => round(r.covered, 1) + "% is covered." + (v.lean === 0 ? " This is the square grid." : v.lean === 50 ? " This is the honeycomb. On an endless floor no layout of equal circles covers more." : " The rows sink into each other."),
    draw(p, v) { const s = v.lean / 100, up = Math.sqrt(1 - s * s), r = Math.max(16, p.w / 22), nx = Math.ceil(p.w / r / 2) + 2, ny = Math.ceil(p.h / (2 * r * up)) + 1; for (let j = 0; j < ny; j++) for (let i = -1; i < nx; i++) p.dot((i + 0.5 + ((j * s) % 1)) * 2 * r, r + j * 2 * r * up, r, "unit"); } });

  add({ id: "jump", name: "One hair too large", inputs: [{ key: "d", label: "Discs across", min: 20, max: 60, step: 0.1, start: 25, unit: "mm" }],
    work(v) { const now = rows(300, 200, v.d); return { count: now.count, next: rows(300, 200, +(v.d + 0.3).toFixed(4)).count, covered: now.count * Math.PI * v.d * v.d / 4 / 600 }; },
    says: (v, r) => r.count + " discs of " + round(v.d, 1) + " mm on a sheet of 300 by 200 mm. With 0.3 mm more it is " + r.next + (r.next < r.count ? ", which is " + (r.count - r.next) + " fewer." : ", the same."),
    draw(p, v) { const now = rows(300, 200, v.d); sheet(p, 300, 200, now.at, v.d, p.h * 0.6); p.curve(Array.from({ length: 401 }, (_, i) => { const d = 20 + i / 10; return [d, rows(300, 200, d).count]; }), v.d, { low: 0, y: p.h * 0.6 + 26, h: p.h * 0.4 - 30, steps: true, xs: "mm across" }); } });

  add({ id: "edge", name: "What the edge costs", inputs: [{ key: "s", label: "The sheet is", min: 1, max: 30, step: 0.1, start: 4, unit: "circles wide" }],
    work(v) { const n = rows(v.s, v.s, 1).count; return { count: n, covered: n * Math.PI / 4 / (v.s * v.s) * 100 }; },
    says: (v, r) => r.count + (r.count === 1 ? " circle covers " : " circles cover ") + round(r.covered, 1) + "% of this square. The honeycomb without an edge covers 90.7%.",
    draw(p, v) { const now = rows(v.s, v.s, 1); sheet(p, v.s, v.s, now.at, 1, p.h * 0.6); p.curve(Array.from({ length: 291 }, (_, i) => { const s = 1 + i / 10; return [s, rows(s, s, 1).count * 78.5398 / (s * s)]; }), v.s, { low: 40, high: 95, y: p.h * 0.6 + 26, h: p.h * 0.4 - 30, line: 90.69, xs: "circles wide" }); } });

  add({ id: "gap", name: "The cut takes its share", inputs: [{ key: "gap", label: "Width of the cut", min: 0, max: 5, step: 0.1, start: 0, unit: "mm" }, { key: "part", label: "Part", min: 20, max: 60, step: 0.1, start: 30, unit: "mm wide" }],
    work(v) { const n = Math.floor((300 + v.gap) / (v.part + v.gap) + E); return { count: n, left: 300 - n * v.part - (n - 1) * v.gap, plain: Math.floor(300 / v.part + E), part: Math.floor(((300 + v.gap) / Math.floor(300 / v.part + E) - v.gap) * 100 + 1e-6) / 100 }; },
    says: (v, r) => r.count + " parts on a strip of 300 mm, and " + round(r.left, 1) + " mm are left." + (r.count < r.plain ? " Without the cut it would be " + r.plain + ". Parts of " + round(r.part, 2) + " mm would bring " + r.plain + " again." : ""),
    draw(p, v, r) { const s = (p.w - 24) / 300, y = p.h / 2 - Math.min(p.h * 0.3, v.part * s / 2), high = Math.min(p.h * 0.6, v.part * s); p.box(12, y - 8, 300 * s, high + 16, "best"); for (let i = 0; i < r.count; i++) p.box(12 + i * (v.part + v.gap) * s, y, v.part * s, high, "unit-edge", "unit"); } });

  add({ id: "ring", name: "Coins in a ring", inputs: [{ key: "n", label: "Coins", min: 3, max: 12, step: 1, start: 5, unit: "" }],
    work(v) { const all = k => k < 2 ? 1 : 1 + 1 / Math.sin(Math.PI / k), one = Math.max(3, all(v.n - 1)); return { around: all(v.n), middle: one, best: Math.min(all(v.n), one) }; },
    says: (v, r) => "All " + v.n + " around: the ring is " + round(r.around, 3) + " times as wide as a coin. With one in the middle: " + round(r.middle, 3) + " times." + (r.middle < r.around - E ? " From seven on, the middle is worth using." : ""),
    draw(p, v, r) { const half = p.w / 4, big = Math.min(half, p.h / 2) - 10, put = (x, n, ring, mid) => { const s = big / Math.max(r.around, r.middle); p.ring(x, p.h / 2, ring * s, Math.abs(ring - r.best) < E ? "best" : "grid"); for (let i = 0; i < n; i++) { const a = TAU * i / n - TAU / 4; p.dot(x + (ring - 1) * s * Math.cos(a), p.h / 2 + (ring - 1) * s * Math.sin(a), s, "unit"); } if (mid) p.dot(x, p.h / 2, s, "mark"); }; put(half, v.n, r.around); put(3 * half, v.n - 1, r.middle, true); } });

  add({ id: "turn", name: "Turn, and go a little farther out", inputs: [{ key: "a", label: "Turn for each unit", min: 60, max: 180, step: 0.1, start: 120, unit: "degrees" }, { key: "n", label: "Units", min: 10, max: 400, step: 10, start: 200, unit: "" }],
    work(v) { let rays = 0; for (let q = 1; q <= 12 && !rays; q++) if (Math.abs(v.a * q / 360 - Math.round(v.a * q / 360)) < 1e-6) rays = q; return { rays, golden: 360 / (((1 + Math.sqrt(5)) / 2) ** 2) }; },
    says: (v, r) => r.rays ? round(v.a, 1) + " degrees are a simple part of a full turn, so the units stand in " + r.rays + " rays and leave gaps." : Math.abs(v.a - r.golden) < 0.06 ? "This is the golden angle, 137.5 degrees. No other angle is so hard to write as a simple part of a full turn, so nobody stands behind anybody." : "The units wind into spiral arms. Look for an angle without any.",
    draw(p, v) { const big = Math.min(p.w, p.h) / 2 - 8, s = big / Math.sqrt(v.n), r = Math.max(2, s * 0.8); for (let i = 0; i < v.n; i++) { const a = v.a * i * TAU / 360, d = Math.sqrt(i + 0.5) * s; p.dot(p.w / 2 + d * Math.cos(a) * (1 - r / big / 2), p.h / 2 - d * Math.sin(a) * (1 - r / big / 2), r, "unit"); } } });

  add({ id: "layers", name: "Layers of balls", inputs: [{ key: "h", label: "The box is", min: 1, max: 12, step: 0.05, start: 5, unit: "balls high" }],
    work(v) { return { straight: Math.floor(v.h + E), nested: 1 + Math.floor((v.h - 1) / Math.sqrt(2 / 3) + E) }; },
    says: (v, r) => "One above the other: " + r.straight + (r.straight === 1 ? " layer" : " layers") + ". In the hollows of the layer below: " + r.nested + (r.nested > r.straight ? ", because each layer sinks in by almost a fifth." : "."),
    draw(p, v, r) { const wide = 5, s = Math.min((p.w / 2 - 24) / wide, (p.h - 20) / v.h), put = (x, n, step, shift) => { p.box(x, p.h - 8 - v.h * s, wide * s, v.h * s, "best"); for (let j = 0; j < n; j++) for (let i = 0; i < (j % 2 && shift ? wide - 1 : wide); i++) p.dot(x + (i + 0.5 + (j % 2 && shift ? 0.5 : 0)) * s, p.h - 8 - (0.5 + j * step) * s, s / 2, "unit"); }; put(p.w / 4 - wide * s / 2, r.straight, 1, false); put(3 * p.w / 4 - wide * s / 2, r.nested, Math.sqrt(2 / 3), true); } });

  add({ id: "guess", name: "Guess first", inputs: [{ key: "w", label: "Label", min: 15, max: 150, step: 1, start: 60, unit: "mm wide" }, { key: "h", label: "and", min: 15, max: 150, step: 1, start: 30, unit: "mm high" }],
    work(v) { const lay = (a, b) => Math.floor(297 / a) * Math.floor(210 / b); return { never: Math.floor(297 * 210 / (v.w * v.h) + E), lying: lay(v.w, v.h), standing: lay(v.h, v.w) }; },
    says: (v, r) => "An A4 sheet has 62,370 square millimetres and a label has " + (v.w * v.h).toLocaleString("en-US") + ". So never more than " + r.never + ". Plain rows bring " + Math.max(r.lying, r.standing) + ".",
    draw(p, v, r) { const s = Math.min((p.w - 20) / 297, (p.h - 16) / 210), x = (p.w - 297 * s) / 2, turned = r.standing > r.lying, a = turned ? v.h : v.w, b = turned ? v.w : v.h; p.box(x, 8, 297 * s, 210 * s, "best"); for (let i = 0; i < Math.floor(297 / a); i++) for (let j = 0; j < Math.floor(210 / b); j++) p.box(x + i * a * s, 8 + 210 * s - (j + 1) * b * s, a * s, b * s, "unit-edge", "unit"); } });

  // Puts a figure into a box of a page: sliders, picture and sentence. api: { color(name), onChange(fn), scale }. Gives { set(values), values, result }.
  function mount(box, id, api, start) {
    const f = list.find(x => x.id === id), make = (tag, cls) => { const e = document.createElement(tag); if (cls) e.className = cls; return e; }; if (!f) return null; const v = {}, cvs = make("canvas"), says = make("p", "says"), C = api.color; let r = {}; cvs.setAttribute("role", "img"); box.append(cvs); box.classList.add("figure"); says.setAttribute("aria-live", "polite");
    const rows_ = f.inputs.map((d, i) => { const row = make("div", "slide"), l = make("label"), s = make("input"), b = make("b"); s.type = "range"; s.min = d.min; s.max = d.max; s.step = d.step; s.id = "figure-" + id + "-" + d.key; l.htmlFor = s.id; l.textContent = d.label; v[d.key] = start && Number.isFinite(start[d.key]) ? start[d.key] : d.start; s.addEventListener("input", () => { v[d.key] = +s.value; show(); }); row.append(l, s, b); box.append(row); return { d, s, b }; }); box.append(says);
    function show() { r = f.work(v); rows_.forEach(({ d, s, b }) => { s.value = String(v[d.key]); b.textContent = round(v[d.key], 2) + (d.unit ? (d.unit[0] === "%" ? "" : " ") + d.unit : ""); }); says.textContent = f.says(v, r); cvs.setAttribute("aria-label", f.name + ". " + says.textContent); draw(); }
    function draw() {
      const w = cvs.clientWidth, h = cvs.clientHeight; if (!w || !h) return; const k = Math.min(3, (window.devicePixelRatio || 1) * (api.scale || 1)), g = cvs.getContext("2d"); cvs.width = w * k; cvs.height = h * k; g.setTransform(k, 0, 0, k, 0, 0); g.clearRect(0, 0, w, h); g.font = "12px system-ui, sans-serif";
      const p = { g, w, h, C, dot(x, y, r, color) { g.beginPath(); g.arc(x, y, Math.max(0.5, r - 0.5), 0, TAU); g.fillStyle = C(color); g.fill(); if (r > 5) { g.lineWidth = 1; g.strokeStyle = C("unit-edge"); g.stroke(); } }, ring(x, y, r, color) { g.beginPath(); g.arc(x, y, r, 0, TAU); g.lineWidth = 2.5; g.strokeStyle = C(color); g.stroke(); }, box(x, y, a, b, color, fill) { if (fill) { g.fillStyle = C(fill); g.fillRect(x, y, a, b); } g.lineWidth = fill ? 1 : 2; g.strokeStyle = C(color); g.strokeRect(x, y, a, b); },
        // A curve with a mark where you are. o: { y, h, low, high, line, steps, xs }
        curve(pts, now, o) { const L = 40, R = 12, top = o.y, high = o.h - 18, a = pts[0][0], b = pts[pts.length - 1][0], ys = pts.map(q => q[1]), lo = o.low === undefined ? Math.min(...ys) : o.low, hi = o.high === undefined ? Math.max(...ys) * 1.05 : o.high, X = x => L + (x - a) / (b - a) * (w - L - R), Y = y => top + (hi - Math.min(hi, Math.max(lo, y))) / (hi - lo) * high; g.lineWidth = 1; g.strokeStyle = C("grid"); g.globalAlpha = 0.35; g.strokeRect(L, top, w - L - R, high); g.globalAlpha = 1; g.fillStyle = C("soft"); g.textBaseline = "middle"; g.textAlign = "right"; g.fillText(round(hi, 0), L - 6, top + 5); g.fillText(round(lo, 0), L - 6, top + high - 4); g.textBaseline = "alphabetic"; g.textAlign = "left"; g.fillText(round(a, 1), L, top + high + 14); g.textAlign = "right"; g.fillText(round(b, 1) + " " + (o.xs || ""), w - R, top + high + 14);
          if (o.line) { g.setLineDash([5, 5]); g.beginPath(); g.moveTo(L, Y(o.line)); g.lineTo(w - R, Y(o.line)); g.strokeStyle = C("good-edge"); g.stroke(); g.setLineDash([]); } g.beginPath(); pts.forEach(([x, y], i) => { if (!i) g.moveTo(X(x), Y(y)); else { if (o.steps) g.lineTo(X(x), Y(pts[i - 1][1])); g.lineTo(X(x), Y(y)); } }); g.strokeStyle = C("best"); g.lineWidth = 1.7; g.stroke(); const near = pts.reduce((m, q) => Math.abs(q[0] - now) < Math.abs(m[0] - now) ? q : m); g.beginPath(); g.moveTo(X(now), top); g.lineTo(X(now), top + high); g.strokeStyle = C("mark"); g.lineWidth = 1.5; g.stroke(); g.beginPath(); g.arc(X(now), Y(near[1]), 4.5, 0, TAU); g.fillStyle = C("mark"); g.fill(); } };
      f.draw(p, v, r);
    }
    new ResizeObserver(draw).observe(cvs); if (api.onChange) api.onChange(draw); show(); return { set(x) { f.inputs.forEach(d => { if (Number.isFinite(x[d.key])) v[d.key] = Math.min(d.max, Math.max(d.min, x[d.key])); }); show(); }, get values() { return Object.assign({}, v); }, get result() { return r; } };
  }
  return { list, get: id => list.find(f => f.id === id), rows, mount };
})();
// ==== FIGURES END ====
