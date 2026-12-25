// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Cut files: the circles and the border of a finished run as SVG or DXF, for laser cutters and CNC machines. Material is
// lost when such a file is wrong, so this code trusts nobody: it reads only the run's record, measures every gap itself with
// plain geometry, refuses a layout that cannot be cut, and reads its own file back before it hands it over. It needs no page
// and no engine. Pages carry the text between the two markers. Contract 22.

// ==== CUT BEGIN ====
const PLAYCED_CUT = (function () {
  const TAU = 2 * Math.PI, SLACK = 0.001;            // millimetres: far below what any machine can cut, far above rounding
  const isNum = (v) => typeof v === "number" && Number.isFinite(v), isPoint = (p) => Array.isArray(p) && isNum(p[0]) && isNum(p[1]);
  const UNITS = { mm: { label: "mm", per: 1, digits: 4 }, in: { label: "in", per: 25.4, digits: 5 } };

  // --- Reading the record, in millimetres
  function circlesOf(bp, scale) {
    const role = new Map((Array.isArray(bp.unitMeta) ? bp.unitMeta : []).map(m => [m.id, m.role])), out = [];
    for (const u of bp.finalUnits) {
      if (!u || !Array.isArray(u.coords) || u.coords.length !== 2 || !isPoint(u.coords) || !u.params || !isNum(u.params.r) || !(u.params.r > 0)) return null;
      out.push({ id: u.id, x: u.coords[0] * scale, y: u.coords[1] * scale, r: u.params.r * scale, small: role.get(u.id) === "filler" });
    }
    return out;
  }
  function borderOf(bp, scale) {                      // { circle: R }, { corners }, null for none, undefined for one it cannot read
    const c = bp.winner && bp.winner.container !== undefined ? bp.winner.container : bp.container, p = c && c.params;
    if (!c) return null;
    if (!p || !isNum(p.R) || !(p.R > 0)) return undefined;
    if (c.kind === "disk") return { circle: p.R * scale };
    const R = p.R, v = Array.isArray(p.vertices) && p.vertices.length >= 3 ? p.vertices : p.preset === "square" ? [[-R, -R], [R, -R], [R, R], [-R, R]] : null;
    if (c.kind !== "polygon" || !v || !v.every(isPoint)) return undefined;
    const corners = v.map(q => [q[0] * scale, q[1] * scale]).filter((q, i, a) => Math.hypot(q[0] - a[(i + a.length - 1) % a.length][0], q[1] - a[(i + a.length - 1) % a.length][1]) > 1e-9);
    if (corners.length < 3 || !(Math.abs(areaOf(corners)) > 0) || crossesItself(corners)) return undefined;
    return { corners: areaOf(corners) > 0 ? corners : corners.reverse() };          // always counter-clockwise
  }

  function zonesOf(bp, scale) {                       // areas kept free: [{ x, y, r }] or [{ corners }], undefined for one it cannot read
    const c = bp.winner && bp.winner.container !== undefined ? bp.winner.container : bp.container, list = c && Array.isArray(c.holes) ? c.holes : [], out = [];
    for (const h of list) {
      const p = h && h.params; if (!p) return undefined;
      if (h.kind === "disk" && isPoint(p.center) && isNum(p.R) && p.R > 0) out.push({ x: p.center[0] * scale, y: p.center[1] * scale, r: p.R * scale });
      else if (h.kind === "polygon" && Array.isArray(p.vertices) && p.vertices.length > 2 && p.vertices.every(isPoint)) out.push({ corners: p.vertices.map(q => [q[0] * scale, q[1] * scale]) });
      else return undefined;
    }
    return out;
  }

  // --- Plain geometry
  function areaOf(v) { let s = 0; v.forEach((a, i) => { const b = v[(i + 1) % v.length]; s += a[0] * b[1] - b[0] * a[1]; }); return s / 2; }
  const side = (a, b, p) => (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]);
  function crossesItself(v) {
    const n = v.length;
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
      if (j === i + 1 || (i === 0 && j === n - 1)) continue;
      const a = v[i], b = v[i + 1], c = v[j], d = v[(j + 1) % n];
      const apart = (k) => Math.max(a[k], b[k]) < Math.min(c[k], d[k]) || Math.max(c[k], d[k]) < Math.min(a[k], b[k]);      // two edges on one line may lie side by side
      if (!apart(0) && !apart(1) && side(a, b, c) * side(a, b, d) <= 0 && side(c, d, a) * side(c, d, b) <= 0) return true;
    }
    return false;
  }
  function toSegment(x, y, a, b) {
    const vx = b[0] - a[0], vy = b[1] - a[1], t = Math.max(0, Math.min(1, ((x - a[0]) * vx + (y - a[1]) * vy) / (vx * vx + vy * vy)));
    return Math.hypot(x - a[0] - t * vx, y - a[1] - t * vy);
  }
  // Room between a circle and the border: negative when it crosses or lies outside.
  function roomInside(c, border) {
    if (border.circle) return border.circle - Math.hypot(c.x, c.y) - c.r;
    const v = border.corners; let near = Infinity, turns = 0;
    for (let i = 0; i < v.length; i++) {
      const a = v[i], b = v[(i + 1) % v.length]; near = Math.min(near, toSegment(c.x, c.y, a, b));
      if (a[1] <= c.y) { if (b[1] > c.y && side(a, b, [c.x, c.y]) > 0) turns++; } else if (b[1] <= c.y && side(a, b, [c.x, c.y]) < 0) turns--;
    }
    return turns ? near - c.r : -near - c.r;
  }
  const roomBeside = (c, zone) => zone.corners ? -roomInside({ x: c.x, y: c.y, r: 0 }, zone) - c.r : Math.hypot(c.x - zone.x, c.y - zone.y) - zone.r - c.r;      // room between a circle and an area kept free
  // The part of the sheet that is really free, measured line by line across it, apart from how the engine does it.
  function openArea(border, zones) {
    const across = (s, y) => {                         // where a level line runs through a shape: [[from, to], ...]
      if (!s.corners) { const d = s.r * s.r - (y - s.y) * (y - s.y); return d > 0 ? [[s.x - Math.sqrt(d), s.x + Math.sqrt(d)]] : []; }
      const x = []; s.corners.forEach((a, i) => { const b = s.corners[(i + 1) % s.corners.length]; if ((a[1] > y) !== (b[1] > y)) x.push(a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0])); }); x.sort((p, q) => p - q);
      const out = []; for (let i = 0; i + 1 < x.length; i += 2) out.push([x[i], x[i + 1]]); return out;
    };
    const sheet = border.circle ? { x: 0, y: 0, r: border.circle } : border, ys = border.circle ? [-border.circle, border.circle] : [Math.min(...border.corners.map(p => p[1])), Math.max(...border.corners.map(p => p[1]))], n = 8000, h = (ys[1] - ys[0]) / n; let sum = 0;
    for (let i = 0; i < n; i++) {
      const y = ys[0] + (i + 0.5) * h, shut = zones.flatMap(z => across(z, y)).sort((p, q) => p[0] - q[0]);
      for (const [a, b] of across(sheet, y)) { let x = a; for (const [c, d] of shut) { if (d <= x) continue; if (c >= b) break; if (c > x) sum += c - x; x = Math.max(x, d); if (x >= b) break; } if (x < b) sum += b - x; }
    }
    return sum * h;
  }
  // The narrowest gap between two circles, and every pair closer than `need`. Sorted by x, so only near ones are compared.
  function gapsBetween(circles, need) {
    const s = circles.slice().sort((a, b) => a.x - b.x), widest = s.reduce((m, c) => Math.max(m, c.r), 0), tight = []; let least = Infinity;
    for (let i = 0; i < s.length; i++) for (let j = i + 1; j < s.length; j++) {
      const dx = s[j].x - s[i].x; if (dx - s[i].r - widest > Math.max(need, Math.min(least, 1e9))) break;
      const gap = Math.hypot(dx, s[j].y - s[i].y) - s[i].r - s[j].r;
      least = Math.min(least, gap); if (gap < need - SLACK) tight.push({ a: s[i], b: s[j], gap });
    }
    return { least: s.length > 1 ? least : null, tight };
  }
  // A border moved outward by d (inward when negative), or null when an edge would vanish or turn round.
  function movedBorder(border, d) {
    if (border.circle) return border.circle + d > 0 ? { circle: border.circle + d } : null;
    const v = border.corners.filter((p, i, a) => { const q = a[(i + a.length - 1) % a.length], r = a[(i + 1) % a.length]; return Math.abs(side(q, p, r)) > 1e-9 * Math.hypot(r[0] - q[0], r[1] - q[1]); }), n = v.length;
    if (!d) return { corners: v };
    const lines = v.map((a, i) => { const b = v[(i + 1) % n], long = Math.hypot(b[0] - a[0], b[1] - a[1]), ux = (b[0] - a[0]) / long, uy = (b[1] - a[1]) / long; return { x: a[0] + uy * d, y: a[1] - ux * d, ux, uy }; });
    const out = lines.map((q, i) => { const p = lines[(i + n - 1) % n], cross = p.ux * q.uy - p.uy * q.ux, t = ((q.x - p.x) * q.uy - (q.y - p.y) * q.ux) / cross; return [p.x + t * p.ux, p.y + t * p.uy]; });
    const sound = out.every(isPoint) && out.every((a, i) => { const b = out[(i + 1) % n]; return (b[0] - a[0]) * lines[i].ux + (b[1] - a[1]) * lines[i].uy > 1e-6; });
    // A very sharp corner would get a spike far outside the border.
    return sound && !crossesItself(out) && out.every((p, i) => Math.hypot(p[0] - v[i][0], p[1] - v[i][1]) <= 10 * Math.abs(d) + 1e-9) ? { corners: out } : null;
  }

  // --- The plan. Everything in it is in millimetres.
  // o: { keep: "units" (they are the parts) | "sheet" (they are holes) | "lines" (nothing is moved), kerf, between (material to
  //      leave between two cuts), moved (true when the cutting program makes room for the kerf itself), fillers, border, scale }
  // Returns { ok, problems, notes, cuts, border, figures }. A plan that is not ok cannot be written.
  function plan(bp, o) {
    const problems = [], notes = [], stop = (code, more) => { problems.push(Object.assign({ code }, more)); }, done = (more) => Object.assign({ ok: !problems.length, problems, notes, cuts: [], border: null, figures: null, tight: [] }, more);
    const scale = bp && bp.config && bp.config.length === "mm" ? 1 : o.scale;
    if (!bp || !Array.isArray(bp.finalUnits) || !bp.geometry || bp.geometry.id !== "default_circle_geometry") { stop("NOT_CIRCLES"); return done(); }
    if (!isNum(scale) || !(scale > 0)) { stop("NO_SCALE"); return done(); }
    if (!["units", "sheet", "lines"].includes(o.keep)) { stop("NO_CHOICE"); return done(); }
    if (o.keep !== "lines" && !(isNum(o.kerf) && o.kerf >= 0)) { stop("NO_KERF"); return done(); }
    const kerf = o.keep === "lines" ? 0 : o.kerf, between = o.keep !== "lines" && isNum(o.between) && o.between > 0 ? o.between : 0;
    const all = circlesOf(bp, scale), border = borderOf(bp, scale), zones = zonesOf(bp, scale);
    if (!all) { stop("NOT_CIRCLES"); return done(); }
    if (border === undefined || zones === undefined) { stop("BAD_BORDER"); return done(); }
    const circles = o.fillers ? all : all.filter(c => !c.small);
    if (!circles.length) { stop("EMPTY"); return done(); }
    // What has to lie between two circles: room for the cut when they are parts, some material when they are holes.
    const need = o.keep === "units" ? kerf + between : o.keep === "sheet" ? Math.max(between, 2 * SLACK) : 0;
    const gaps = gapsBetween(circles, need), edges = border ? circles.map(c => roomInside(c, border)) : [], beside = circles.map(c => zones.reduce((m, z) => Math.min(m, roomBeside(c, z)), Infinity)), rooms = edges.map((v, i) => Math.min(v, beside[i])), room = rooms.length ? Math.min(...rooms) : null;
    if (gaps.tight.some(t => t.gap < -SLACK)) stop("OVERLAP", { count: gaps.tight.filter(t => t.gap < -SLACK).length, least: gaps.least });
    else if (gaps.tight.length) stop(o.keep === "sheet" ? "HOLES_TOO_CLOSE" : "NO_ROOM_FOR_CUT", { count: gaps.tight.length, least: gaps.least, need });
    const out = edges.filter(v => v < -SLACK).length, shut = beside.filter(v => v < -SLACK).length, atEdge = o.keep === "sheet" ? rooms.filter(v => v < need - SLACK).length : rooms.filter(v => v < kerf - SLACK).length;
    if (shut) stop("IN_KEPT_FREE", { count: shut });
    if (out) stop("OUTSIDE", { count: out }); else if (shut) { /* said already */ }
    else if (o.keep === "sheet" && atEdge) stop("HOLES_AT_EDGE", { count: atEdge, least: room, need });
    else if (o.keep === "units" && atEdge) notes.push({ code: "CUT_OVER_EDGE", count: atEdge });
    const shift = o.moved ? 0 : kerf / 2;
    if (o.keep === "sheet" && circles.some(c => c.r <= kerf / 2 + SLACK)) stop("HOLE_SMALLER_THAN_CUT", { count: circles.filter(c => c.r <= kerf / 2 + SLACK).length });
    const cuts = circles.map(c => ({ x: c.x, y: c.y, r: o.keep === "units" ? c.r + shift : o.keep === "sheet" ? c.r - shift : c.r, small: c.small, own: c.r }));
    let line = null;
    if (border && (o.border || o.keep === "sheet")) { line = movedBorder(border, o.keep === "sheet" ? shift : 0); if (!line) stop("BORDER_TOO_FINE"); }
    const sheet = border ? border.circle ? Math.PI * border.circle * border.circle : areaOf(border.corners) : null, disc = circles.reduce((s, c) => s + Math.PI * c.r * c.r, 0), open = sheet === null ? null : zones.length ? openArea(border, zones) : sheet;
    const span = border ? border.circle ? [2 * border.circle, 2 * border.circle] : [0, 1].map(k => Math.max(...border.corners.map(p => p[k])) - Math.min(...border.corners.map(p => p[k]))) : null;
    const around = line ? line.circle ? TAU * line.circle : line.corners.reduce((s, p, i) => s + Math.hypot(p[0] - line.corners[(i + 1) % line.corners.length][0], p[1] - line.corners[(i + 1) % line.corners.length][1]), 0) : 0;
    return done({ cuts, border: line, zones: o.zones ? zones : [], reference: o.keep === "units", keep: o.keep, kerf, tight: gaps.tight.map(t => [t.a, t.b].map(c => ({ x: c.x, y: c.y, r: c.r }))),
      figures: { units: circles.filter(c => !c.small).length, fillers: circles.filter(c => c.small).length, across: 2 * circles.reduce((m, c) => c.small ? m : Math.max(m, c.r), 0), leastGap: gaps.least, leastRoom: room, need,
        sheet, span, closed: sheet === null ? null : sheet - open, kept: o.keep === "units" ? disc : sheet === null ? null : open - disc, left: sheet === null ? null : o.keep === "units" ? open - disc : disc,
        cutLength: cuts.reduce((s, c) => s + TAU * c.r, 0) + (o.keep === "units" ? 0 : around) } });
  }

  // --- The files. unit: "mm" or "in". The corner at the bottom left of the drawing is 0, 0.
  const LAYERS = [["KEEP_FREE", "#00aa00", 3], ["FILLERS", "#0000ff", 5], ["UNITS", "#ff0000", 1], ["BORDER", "#000000", 7]];       // small things first and the border last, so nothing comes loose early
  // What goes on a layer: circles { x, y, r } and closed lines { corners }, in the order they are written.
  const onLayer = (p, layer) => layer === "KEEP_FREE" ? p.zones || [] : layer !== "BORDER" ? p.cuts.filter(c => c.small === (layer === "FILLERS")) : !p.border ? [] : [p.border.circle ? { x: 0, y: 0, r: p.border.circle } : p.border];
  function drawing(p, unit) {
    const u = UNITS[unit]; if (!u) throw new Error("A cut file is in mm or in inches."); if (!p || !p.ok) throw new Error("This layout did not pass its check, so it is not written as a cut file.");
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity; const grow = (x, y, r) => { x0 = Math.min(x0, x - r); y0 = Math.min(y0, y - r); x1 = Math.max(x1, x + r); y1 = Math.max(y1, y + r); };
    LAYERS.forEach(([l]) => onLayer(p, l).forEach(s => s.corners ? s.corners.forEach(q => grow(q[0], q[1], 0)) : grow(s.x, s.y, s.r)));
    const n = (v) => { const t = (v / u.per).toFixed(u.digits).replace(/\.?0+$/, ""); return t === "-0" ? "0" : t; }, X = (x) => n(x - x0), Y = (y) => n(y - y0);
    return { u, n, X, Y, flip: (y) => n(y1 - y), wide: n(x1 - x0), high: n(y1 - y0), at: [x0, y0, x1, y1] };
  }
  const named = (p, name) => name === "KEEP_FREE" ? "KEEP_FREE_ONLY_FOR_REFERENCE" : name === "BORDER" && p.reference ? "SHEET_ONLY_FOR_REFERENCE" : name;
  const about = (p, d, words) => [words || "A cut file from PlayCED", "Sizes in " + (d.u.label === "in" ? "inches" : "millimetres") + ", " + d.wide + " wide and " + d.high + " high.", p.keep === "lines" ? "Lines at true size." : p.keep === "units" ? "Cut out the circles." : "Cut out the holes, then the border."];
  function toSvg(p, unit, words) {
    const d = drawing(p, unit), safe = (t) => String(t).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]).replace(/[^\x20-\x7e]/g, "?"), hair = d.n(0.1), out = [];
    for (const [layer, color] of LAYERS) {
      const list = onLayer(p, layer).map(s => s.corners ? '<path d="M' + s.corners.map(q => d.X(q[0]) + " " + d.flip(q[1])).join(" L") + ' Z"/>' : '<circle cx="' + d.X(s.x) + '" cy="' + d.flip(s.y) + '" r="' + d.n(s.r) + '"/>');
      if (list.length) out.push('<g id="' + named(p, layer) + '" fill="none" stroke="' + color + '" stroke-width="' + hair + '">', ...list, "</g>");
    }
    return ['<?xml version="1.0" encoding="UTF-8"?>', '<svg xmlns="http://www.w3.org/2000/svg" width="' + d.wide + d.u.label + '" height="' + d.high + d.u.label + '" viewBox="0 0 ' + d.wide + " " + d.high + '">',
      "<title>PlayCED cut file</title>", "<desc>" + safe(about(p, d, words).join(" ")) + "</desc>", ...out, "</svg>", ""].join("\n");
  }
  function toDxf(p, unit, words) {                    // AutoCAD release 12, the oldest and most widely read kind. It has no field for the unit, so the text says it.
    const d = drawing(p, unit), plain = (t) => String(t).replace(/[^\x20-\x7e]/g, "?"), out = [], add = (...pairs) => { for (let i = 0; i < pairs.length; i += 2) out.push(String(pairs[i]), String(pairs[i + 1])); };
    const used = LAYERS.filter(([l]) => onLayer(p, l).length);
    about(p, d, words).forEach(t => add(999, plain(t)));
    add(0, "SECTION", 2, "HEADER", 9, "$ACADVER", 1, "AC1009", 9, "$EXTMIN", 10, "0", 20, "0", 30, "0", 9, "$EXTMAX", 10, d.wide, 20, d.high, 30, "0", 0, "ENDSEC");
    add(0, "SECTION", 2, "TABLES", 0, "TABLE", 2, "LTYPE", 70, 1, 0, "LTYPE", 2, "CONTINUOUS", 70, 0, 3, "Solid line", 72, 65, 73, 0, 40, "0", 0, "ENDTAB", 0, "TABLE", 2, "LAYER", 70, used.length);
    used.forEach(([l, , color]) => add(0, "LAYER", 2, named(p, l), 70, 0, 62, color, 6, "CONTINUOUS"));
    add(0, "ENDTAB", 0, "ENDSEC", 0, "SECTION", 2, "ENTITIES");
    for (const [l] of used) for (const s of onLayer(p, l)) {
      if (!s.corners) { add(0, "CIRCLE", 8, named(p, l), 10, d.X(s.x), 20, d.Y(s.y), 30, "0", 40, d.n(s.r)); continue; }
      add(0, "POLYLINE", 8, named(p, l), 66, 1, 70, 1, 10, "0", 20, "0", 30, "0"); s.corners.forEach(q => add(0, "VERTEX", 8, named(p, l), 10, d.X(q[0]), 20, d.Y(q[1]), 30, "0")); add(0, "SEQEND", 8, named(p, l));
    }
    add(0, "ENDSEC", 0, "EOF");
    return out.join("\r\n") + "\r\n";
  }

  // --- Reading a file back: { unit, wide, high, circles: [{ layer, x, y, r }], lines: [{ layer, points }] }, y up, in the file's own unit.
  function readSvg(text) {
    const size = /<svg [^>]*width="([\d.]+)(mm|in)" height="([\d.]+)(mm|in)" viewBox="0 0 ([\d.]+) ([\d.]+)"/.exec(text); if (!size || size[2] !== size[4] || size[1] !== size[5] || size[3] !== size[6]) return null;
    const high = +size[3], out = { unit: size[2], wide: +size[1], high, circles: [], lines: [] };
    for (const g of text.matchAll(/<g id="(\w+)"[^>]*>([\s\S]*?)<\/g>/g)) {
      for (const c of g[2].matchAll(/<circle cx="([-\d.]+)" cy="([-\d.]+)" r="([\d.]+)"\/>/g)) out.circles.push({ layer: g[1], x: +c[1], y: high - +c[2], r: +c[3] });
      for (const l of g[2].matchAll(/<path d="M([-\d. L]+) Z"\/>/g)) out.lines.push({ layer: g[1], points: l[1].split(" L").map(q => q.split(" ").map(Number)).map(q => [q[0], high - q[1]]) });
    }
    return out;
  }
  function readDxf(text, unit) {
    const l = text.split("\r\n"), out = { unit, wide: 0, high: 0, circles: [], lines: [] }; let kind = "", at = {}, open = null, name = "";
    const close = () => { if (kind === "CIRCLE") out.circles.push({ layer: at[8], x: +at[10], y: +at[20], r: +at[40] }); else if (kind === "POLYLINE") { open = { layer: at[8], points: [] }; out.lines.push(open); } else if (kind === "VERTEX") open.points.push([+at[10], +at[20]]); };
    for (let i = 0; i + 1 < l.length; i += 2) {
      const code = +l[i], v = l[i + 1];
      if (code === 0) { close(); kind = v; at = {}; } else { at[code] = v; if (code === 9) name = v; else if (name === "$EXTMAX" && kind === "SECTION") { if (code === 10) out.wide = +v; if (code === 20) out.high = +v; } }
    }
    return l[l.length - 2] === "EOF" ? out : null;
  }
  // Does the file hold exactly the plan, at the right size? Measured again from the text. Returns null, or what is wrong.
  function proof(text, p, unit) {
    const got = /^\s*<\?xml/.test(text) ? readSvg(text) : readDxf(text, unit), u = UNITS[unit], d = drawing(p, unit), near = (a, b) => isNum(a) && Math.abs(a * u.per - b) <= SLACK;
    if (!got || got.unit !== unit) return "The file could not be read back.";
    const [x0, y0, x1, y1] = d.at, all = LAYERS.flatMap(([l]) => onLayer(p, l).map(s => Object.assign({}, s, { layer: named(p, l) }))), want = all.filter(s => !s.corners), lines = all.filter(s => s.corners);
    if (!near(got.wide, x1 - x0) || !near(got.high, y1 - y0)) return "The file has another size than the drawing.";
    if (got.circles.length !== want.length || !want.every((c, i) => { const g = got.circles[i]; return g.layer === c.layer && near(g.x, c.x - x0) && near(g.y, c.y - y0) && near(g.r, c.r); })) return "The file does not hold the same circles.";
    if (got.lines.length !== lines.length || !lines.every(({ corners: v, layer }, i) => got.lines[i].layer === layer && got.lines[i].points.length === v.length && v.every((q, k) => near(got.lines[i].points[k][0], q[0] - x0) && near(got.lines[i].points[k][1], q[1] - y0)))) return "The file does not hold the same border.";
    return null;
  }
  // The text of a finished file, checked. kind: "svg" or "dxf". words: a first line of your own.
  function write(p, kind, unit, words) {
    const text = kind === "dxf" ? toDxf(p, unit, words) : toSvg(p, unit, words), wrong = proof(text, p, unit);
    if (wrong) throw new Error(wrong + " Nothing was saved.");
    return text;
  }
  return { UNITS, plan, write, proof, readSvg, readDxf, movedBorder, roomInside, roomBeside, openArea, gapsBetween };
})();
// ==== CUT END ====
