// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Units that are not circles: regular polygons, boxes with square or round corners, and any shape that is drawn. It stands
// beside the circle geometry and uses only what the kernel offers to everyone (contract 26), so it can be left out or replaced.
//
// A shape is a few convex pieces with a common rounding: a circle is one point rounded by its radius, a capsule a line rounded
// by half its thickness, a hexagon one piece without rounding, an L two pieces. Every distance comes from one function, `gap`.
//
// Sources: SOURCES.md, "Methods we use".

// ==== SHAPES BEGIN ====
const PLAYCED_SHAPES = function (K) {
  const TAU = 2 * Math.PI, EPS = { pair: 1e-5, container: 1e-6 }, isNum = (v) => typeof v === "number" && Number.isFinite(v), isPoint = (p) => Array.isArray(p) && p.length === 2 && isNum(p[0]) && isNum(p[1]);
  const isPlain = (o) => o !== null && typeof o === "object" && !Array.isArray(o), zero = (v) => v === 0 ? 0 : v, MOST_CORNERS = 64;

  // ------------------------------------------------------------------------------------------
  // Plain geometry
  // ------------------------------------------------------------------------------------------
  const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const areaOf = (v) => { let s = 0; for (let i = 0; i < v.length; i++) { const a = v[i], b = v[(i + 1) % v.length]; s += a[0] * b[1] - b[0] * a[1]; } return s / 2; };
  const aroundOf = (v) => { let s = 0; for (let i = 0; i < v.length; i++) { const a = v[i], b = v[(i + 1) % v.length]; s += Math.hypot(b[0] - a[0], b[1] - a[1]); } return v.length > 1 ? s : 0; };      // a line counts twice, there and back
  // A piece: corners counter-clockwise, and the directions in which something could be apart from it.
  function piece(v) {
    const axes = [];
    if (v.length > 2) for (let i = 0; i < v.length; i++) { const a = v[i], b = v[(i + 1) % v.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]); if (l > 0) axes.push([(b[1] - a[1]) / l, (a[0] - b[0]) / l]); }
    else if (v.length === 2) { const l = Math.hypot(v[1][0] - v[0][0], v[1][1] - v[0][1]), x = (v[1][0] - v[0][0]) / l, y = (v[1][1] - v[0][1]) / l; axes.push([y, -x], [-y, x], [x, y], [-x, -y]); }
    const x = v.reduce((m, p) => m + p[0], 0) / v.length, y = v.reduce((m, p) => m + p[1], 0) / v.length;
    return { v, axes, x, y, R: v.reduce((m, p) => Math.max(m, Math.hypot(p[0] - x, p[1] - y)), 0) };      // x, y, R: a circle around it, for a quick look
  }

  // The signed distance between two convex pieces: how far they are apart, or minus how far one has to move to get free of the
  // other. (ux, uy) is the direction from the first to the second in which that is so. enough: a value that is large enough to
  // know; the answer is then at least that, not exact.
  let ux = 0, uy = 0;
  function gap(A, B, enough) {
    const a = A.v, b = B.v; let best = -Infinity;
    const along = (P, Q, turn) => {
      for (let i = 0; i < P.axes.length; i++) {
        const nx = P.axes[i][0], ny = P.axes[i][1]; let top = -Infinity, low = Infinity;
        if (P.v.length > 2) { const p = P.v[i]; top = p[0] * nx + p[1] * ny; } else for (const p of P.v) { const d = p[0] * nx + p[1] * ny; if (d > top) top = d; }
        for (let k = 0; k < Q.v.length; k++) { const d = Q.v[k][0] * nx + Q.v[k][1] * ny; if (d < low) low = d; }
        if (low - top > best) { best = low - top; ux = turn * nx; uy = turn * ny; if (best >= enough) return true; }
      }
      return false;
    };
    if (along(A, B, 1) || along(B, A, -1)) return best;
    if (a.length === 1 && b.length === 1) { const dx = b[0][0] - a[0][0], dy = b[0][1] - a[0][1], d = Math.hypot(dx, dy); ux = d ? dx / d : 1; uy = d ? dy / d : 0; return d; }
    if (best <= 0 || best >= enough) return best;
    // Apart: the nearest points are a corner of one and a side (or corner) of the other.
    let near = Infinity, vx = 0, vy = 0;
    const from = (P, Q, turn) => {
      for (let i = 0, n = Q.length; i < (n === 2 ? 1 : n); i++) {
        const q = Q[i], r = Q[(i + 1) % n], ex = r[0] - q[0], ey = r[1] - q[1], l = ex * ex + ey * ey;
        for (let k = 0; k < P.length; k++) {
          const wx = P[k][0] - q[0], wy = P[k][1] - q[1], t = l ? Math.max(0, Math.min(1, (wx * ex + wy * ey) / l)) : 0, dx = t * ex - wx, dy = t * ey - wy, d = dx * dx + dy * dy;
          if (d < near) { near = d; vx = turn * dx; vy = turn * dy; }
        }
      }
    };
    from(a, b, 1); from(b, a, -1);
    const d = Math.sqrt(near); if (d - best > 1e-12 + 1e-9 * d) { ux = vx / d; uy = vy / d; return d; }
    return best;
  }

  // Cuts a simple polygon (counter-clockwise) into convex pieces: ears first, then every cut that is not needed is taken out again.
  function convexPieces(corners) {
    const n = corners.length; let bent = false; for (let i = 0; i < n; i++) if (cross(corners[i], corners[(i + 1) % n], corners[(i + 2) % n]) < 0) { bent = true; break; }
    if (!bent) return [corners.map(p => p.slice())];
    const ids = corners.map((_, i) => i), parts = [], P = (i) => corners[i];
    while (ids.length > 3) {
      let cut = -1, widest = -Infinity;
      for (let k = 0; k < ids.length; k++) {
        const a = ids[(k + ids.length - 1) % ids.length], b = ids[k], c = ids[(k + 1) % ids.length], turn = cross(P(a), P(b), P(c));
        if (turn <= 0) continue;
        if (ids.some(j => j !== a && j !== b && j !== c && cross(P(a), P(b), P(j)) >= 0 && cross(P(b), P(c), P(j)) >= 0 && cross(P(c), P(a), P(j)) >= 0)) continue;
        const la = Math.hypot(P(b)[0] - P(a)[0], P(b)[1] - P(a)[1]), lb = Math.hypot(P(c)[0] - P(b)[0], P(c)[1] - P(b)[1]), lc = Math.hypot(P(a)[0] - P(c)[0], P(a)[1] - P(c)[1]), good = turn / (la * la + lb * lb + lc * lc);      // round ears before thin ones
        if (good > widest) { widest = good; cut = k; }
      }
      if (cut < 0) { let k = ids.findIndex((b, i) => Math.abs(cross(P(ids[(i + ids.length - 1) % ids.length]), P(b), P(ids[(i + 1) % ids.length]))) <= 1e-12); if (k < 0) k = 0; ids.splice(k, 1); continue; }      // a corner on a straight side
      parts.push([ids[(cut + ids.length - 1) % ids.length], ids[cut], ids[(cut + 1) % ids.length]]); ids.splice(cut, 1);
    }
    if (cross(P(ids[0]), P(ids[1]), P(ids[2])) > 0) parts.push(ids.slice());
    for (let again = true; again;) {
      again = false;
      search: for (let i = 0; i < parts.length; i++) for (let j = i + 1; j < parts.length; j++) for (let k = 0; k < parts[i].length; k++) {
        const a = parts[i][k], b = parts[i][(k + 1) % parts[i].length], m = parts[j].indexOf(b); if (m < 0 || parts[j][(m + 1) % parts[j].length] !== a) continue;
        const joined = [], A = parts[i], B = parts[j]; for (let q = 0; q < A.length; q++) joined.push(A[(k + 1 + q) % A.length]); for (let q = 2; q < B.length; q++) joined.push(B[(m + q) % B.length]);
        if (joined.every((_, q) => cross(P(joined[q]), P(joined[(q + 1) % joined.length]), P(joined[(q + 2) % joined.length])) >= -1e-12)) { parts[i] = joined; parts.splice(j, 1); again = true; break search; }
      }
    }
    return parts.map(ids => ids.map(i => P(i).slice()));
  }
  function hullOf(points) {
    const p = points.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]), half = (list) => { const h = []; for (const q of list) { while (h.length > 1 && cross(h[h.length - 2], h[h.length - 1], q) <= 0) h.pop(); h.push(q); } h.pop(); return h; };
    return half(p).concat(half(p.reverse()));
  }

  // ------------------------------------------------------------------------------------------
  // The shapes, in their own coordinates: middle at 0, 0, not turned.
  // ------------------------------------------------------------------------------------------
  const ngon = (n, r) => Array.from({ length: n }, (_, i) => { const a = -TAU / 4 + TAU / (2 * n) + i * TAU / n; return [r * Math.cos(a), r * Math.sin(a)]; });      // it stands on a flat side
  const forms = new Map(), formBy = new WeakMap(), sizesOf = (shape, p) => shape === "disk" ? [p.r] : shape === "ngon" ? [p.n, p.r, p.round || 0] : shape === "box" ? [p.w, p.h, p.round || 0] : p.corners.flat().concat(p.round || 0);
  const unchanged = (q, shape, p) => { if (q.shape !== shape) return false; const s = q.sizes; if (shape === "disk") return s[0] === p.r; if (shape === "ngon") return s[0] === p.n && s[1] === p.r && s[2] === (p.round || 0); if (shape === "box") return s[0] === p.w && s[1] === p.h && s[2] === (p.round || 0); const c = p.corners; if (2 * c.length + 1 !== s.length || s[s.length - 1] !== (p.round || 0)) return false; for (let i = 0; i < c.length; i++) if (c[i][0] !== s[2 * i] || c[i][1] !== s[2 * i + 1]) return false; return true; };
  function formOf(shape, params) {                     // { pieces, round, outline, reach, area, bent }, kept because thousands of units share one
    const quick = formBy.get(params); if (quick && unchanged(quick, shape, params)) return quick.form; const keep = (form) => { formBy.set(params, { shape, sizes: sizesOf(shape, params), form }); return form; };
    const key = shape + JSON.stringify(params); let f = forms.get(key); if (f) return keep(f);
    let core, round = 0;
    if (shape === "disk") { core = [[0, 0]]; round = params.r; }
    else if (shape === "ngon") { core = ngon(params.n, params.r); round = params.round || 0; }
    else if (shape === "box") {
      round = params.round || 0; const w = params.w / 2 - round, h = params.h / 2 - round, thin = 1e-12 * Math.max(params.w, params.h);
      core = w <= thin && h <= thin ? [[0, 0]] : h <= thin ? [[-w, 0], [w, 0]] : w <= thin ? [[0, -h], [0, h]] : [[-w, -h], [w, -h], [w, h], [-w, h]];
    } else { round = params.round || 0; core = params.corners.map(p => [p[0], p[1]]); if (areaOf(core) < 0) core.reverse(); }
    const list = core.length > 3 && shape === "drawn" ? convexPieces(core) : [core], n = core.length;
    // inner: a circle around the middle that lies wholly inside the shape.
    const inner = n < 3 ? round : list.some(q => q.every((p, i) => cross(p, q[(i + 1) % q.length], [0, 0]) >= 0)) ? core.reduce((m, p, i) => { const q = core[(i + 1) % n], ex = q[0] - p[0], ey = q[1] - p[1], t = Math.max(0, Math.min(1, -(p[0] * ex + p[1] * ey) / (ex * ex + ey * ey))); return Math.min(m, Math.hypot(p[0] + t * ex, p[1] + t * ey)); }, Infinity) + round : 0;
    f = { pieces: list.map(piece), round, inner, outline: core, reach: core.reduce((m, p) => Math.max(m, Math.hypot(p[0], p[1])), 0) + round, bent: list.length > 1,
      area: Math.abs(areaOf(core)) + aroundOf(core) * round + Math.PI * round * round - (round && n > 3 ? core.reduce((m, p, i) => { const a = core[(i + n - 1) % n], b = core[(i + 1) % n], w = Math.atan2(cross(a, p, b), (p[0] - a[0]) * (b[0] - p[0]) + (p[1] - a[1]) * (b[1] - p[1])); return w < 0 ? m + (Math.tan(-w / 2) + w / 2) * round * round : m; }, 0) : 0) };      // in a bay the two borders meet sooner; exact while no side of a bay vanishes
    if (forms.size > 500) forms.clear(); forms.set(key, f); return keep(f);
  }
  // A form turned and moved to its place: [{ v, axes }]. The kernel hands the same unit object over again and again.
  function placed(form, x, y, angle) {
    if (!angle) return form.pieces.map(q => ({ v: q.v.map(p => [p[0] + x, p[1] + y]), axes: q.axes, x: q.x + x, y: q.y + y, R: q.R }));
    const c = Math.cos(angle), s = Math.sin(angle);
    return form.pieces.map(q => ({ v: q.v.map(p => [p[0] * c - p[1] * s + x, p[0] * s + p[1] * c + y]), axes: q.axes.map(p => [p[0] * c - p[1] * s, p[0] * s + p[1] * c]), x: q.x * c - q.y * s + x, y: q.x * s + q.y * c + y, R: q.R }));
  }
  const seen = new WeakMap(), angleOf = (u) => u.orientation ? u.orientation[0] : 0;
  function body(u) {
    const x = u.coords[0], y = u.coords[1], a = angleOf(u), had = seen.get(u), form = formOf(u.shape, u.params); if (had && had.x === x && had.y === y && had.a === a && had.form === form) return had;
    const b = { x, y, a, form, pieces: placed(form, x, y, a), round: form.round, reach: form.reach }; seen.set(u, b); return b;
  }
  function between(A, B, enough) {                     // signed distance between two placed bodies; the direction is left in (ux, uy)
    const add = A.round + B.round; let least = Infinity, x = 1, y = 0;
    for (const p of A.pieces) for (const q of B.pieces) { const most = Math.min(enough + add, least); if (least < Infinity && Math.hypot(p.x - q.x, p.y - q.y) - p.R - q.R >= most) continue; const d = gap(p, q, most); if (d < least) { least = d; x = ux; y = uy; } }
    ux = x; uy = y; return least - add;
  }

  // ------------------------------------------------------------------------------------------
  // Containers: the kinds of the circle geometry, seen as walls that a shape has to stay behind.
  // ------------------------------------------------------------------------------------------
  const base = K.getGeometry("default_circle_geometry"), walls = new WeakMap();
  function wallsOf(c) {                                // { R } for a circle, else { sides: [[nx, ny, d]], pockets: [piece] }; shut: areas kept free
    let w = walls.get(c); if (w) return w;
    const p = c.params || {}, R = p.R, v = c.kind === "polygon" ? p.preset === "square" ? [[-R, -R], [R, -R], [R, R], [-R, R]] : Array.isArray(p.vertices) && p.vertices.length > 2 ? p.vertices.map(q => [q[0], q[1]]) : null : null;
    if (c.kind !== "disk" && c.kind !== "polygon") throw new K.KernelError("UNSUPPORTED_CONTAINER", "unknown container kind " + c.kind);
    w = { shut: (c.holes || []).map(h => {
      if (h.kind === "disk") return { pieces: [piece([[h.params.center[0], h.params.center[1]]])], round: h.params.R + (h.margin || 0) };
      if (h.kind !== "polygon" || !Array.isArray(h.params.vertices) || h.params.vertices.length < 3) throw new K.KernelError("UNSUPPORTED_CONTAINER", "only disk and polygon holes are known here");
      const q = h.params.vertices.map(z => [z[0], z[1]]); return { pieces: convexPieces(areaOf(q) < 0 ? q.reverse() : q).map(piece), round: h.margin || 0 };
    }) };
    if (!v) w.R = R;
    else {
      // Inside a shape with bays means: inside its hull, and out of every bay. A bay is the ground between the hull and the border.
      if (areaOf(v) < 0) v.reverse(); const hull = hullOf(v), on = (q) => hull.some(z => z[0] === q[0] && z[1] === q[1]), n = v.length, first = v.findIndex(on);
      w.sides = hull.map((a, i) => { const b = hull[(i + 1) % hull.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]), nx = (a[1] - b[1]) / l, ny = (b[0] - a[0]) / l; return [nx, ny, a[0] * nx + a[1] * ny]; });
      w.pockets = []; let bay = [v[first]];
      for (let k = 1; k <= n; k++) { const q = v[(first + k) % n]; bay.push(q); if (on(q)) { if (bay.length > 2 && Math.abs(areaOf(bay)) > 1e-12) w.pockets.push(...convexPieces(bay.slice().reverse()).map(piece)); bay = [q]; } }
    }
    walls.set(c, w); return w;
  }
  function room(B, c) {                                // signed distance from a placed body to the nearest wall or area kept free
    const w = wallsOf(c), inset = c.inset || 0; let least = Infinity;
    if (w.R !== undefined) { let far = 0; for (const p of B.pieces) for (const q of p.v) far = Math.max(far, Math.hypot(q[0], q[1])); least = w.R - inset - far - B.round; }
    else {
      for (const [nx, ny, d] of w.sides) for (const p of B.pieces) for (const q of p.v) { const r = q[0] * nx + q[1] * ny - d; if (r < least) least = r; }
      for (const z of w.pockets) for (const p of B.pieces) least = Math.min(least, gap(z, p, Math.max(0, least)));
      least -= B.round + inset;
    }
    for (const h of w.shut) for (const z of h.pieces) for (const p of B.pieces) least = Math.min(least, gap(z, p, Math.max(0, least + h.round + B.round)) - h.round - B.round);
    return least;
  }

  // ------------------------------------------------------------------------------------------
  // The geometry (contract 3)
  // ------------------------------------------------------------------------------------------
  const badRound = (p) => !(p.round === undefined || isNum(p.round) && p.round >= 0);      // of a shape with corners: that much is added all around, since 0.8.2.0
  const badParams = (shape, p) => {
    if (!isPlain(p)) return true;
    if (shape === "disk") return !(isNum(p.r) && p.r > 0);
    if (shape === "ngon") return !(Number.isInteger(p.n) && p.n >= 3 && p.n <= MOST_CORNERS && isNum(p.r) && p.r > 0 && badRound(p) === false);
    if (shape === "box") return !(isNum(p.w) && p.w > 0 && isNum(p.h) && p.h > 0 && (p.round === undefined || isNum(p.round) && p.round >= 0 && p.round <= Math.min(p.w, p.h) / 2 + 1e-9));
    return !(Array.isArray(p.corners) && p.corners.length >= 3 && p.corners.length <= MOST_CORNERS && p.corners.every(isPoint) && Math.abs(areaOf(p.corners)) > 0 && badRound(p) === false);
  };
  const cornersAt = (u) => { const b = body(u); return b.pieces.length === 1 ? b.pieces[0].v : placed({ pieces: [{ v: b.form.outline, axes: [] }] }, b.x, b.y, b.a)[0].v; };
  const geometry = {
    id: "flat_shapes", apiVersion: K.apiVersion, dim: 2, axes: base.axes.map(a => Object.assign({}, a)), orientation: { kind: "angle", length: 1 },
    shapes: { disk: { paramsSchema: { r: "number>0" }, pairsWith: "*" }, ngon: { paramsSchema: { n: "whole>=3", r: "number>0, middle to corner", round: "number>=0, added all around" }, pairsWith: "*" }, box: { paramsSchema: { w: "number>0", h: "number>0", round: "number>=0" }, pairsWith: "*" }, drawn: { paramsSchema: { corners: "points", round: "number>=0, added all around" }, pairsWith: "*" } },
    epsilon: EPS, alwaysNumber: true, packSchema: { paramNames: ["r"] }, exact: true, clearanceError: 0,
    validateUnit(u) {
      const e = [];
      if (!u || !Array.isArray(u.coords) || u.coords.length !== 2) e.push("BAD_COORDS"); else if (!isNum(u.coords[0]) || !isNum(u.coords[1])) e.push("NON_FINITE");
      if (!u || !Object.prototype.hasOwnProperty.call(geometry.shapes, u.shape)) e.push("BAD_SHAPE"); else if (badParams(u.shape, u.params)) e.push("BAD_PARAMS");
      if (u && u.orientation !== null && u.orientation !== undefined && !(Array.isArray(u.orientation) && u.orientation.length === 1 && isNum(u.orientation[0]))) e.push("BAD_ORIENTATION");
      return e;
    },
    canonicalize(u) {
      const p = u.params, a = u.shape === "disk" || !u.orientation ? 0 : zero(+(((u.orientation[0] % TAU) + TAU) % TAU).toFixed(12));
      const params = u.shape === "disk" ? { r: p.r } : u.shape === "ngon" ? Object.assign({ n: p.n, r: p.r }, p.round ? { round: p.round } : {}) : u.shape === "box" ? Object.assign({ w: p.w, h: p.h }, p.round ? { round: Math.min(p.round, Math.min(p.w, p.h) / 2) } : {}) : Object.assign({ corners: p.corners.map(q => [zero(q[0]), zero(q[1])]) }, p.round ? { round: p.round } : {});
      return { id: u.id, coords: [zero(u.coords[0]), zero(u.coords[1])], orientation: a ? [a] : null, shape: u.shape, params };
    },
    bounds(u, margin) {
      const b = body(u), m = (margin || 0) + b.round; let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      for (const p of b.pieces) for (const q of p.v) { if (q[0] < x0) x0 = q[0]; if (q[0] > x1) x1 = q[0]; if (q[1] < y0) y0 = q[1]; if (q[1] > y1) y1 = q[1]; }
      return { min: [x0 - m, y0 - m], max: [x1 + m, y1 + m] };
    },
    clearance(a, b) { return between(body(a), body(b), Infinity); },
    isSeparated(a, b, tol) {
      const A = body(a), B = body(b), t = tol - EPS.pair, far = Math.hypot(A.x - B.x, A.y - B.y) - A.reach - B.reach; if (far >= t && far >= 0) return true;
      return !(between(A, B, Math.max(0, tol)) < t);
    },
    containerClearance(u, c) { return c ? room(body(u), c) : Infinity; },
    isContained(u, c) { return !c || !(room(body(u), c) < -EPS.container); },
    measure(u) { return formOf(u.shape, u.params).area; },
    farthest(u) { const b = body(u); let far = 0; for (const p of b.pieces) for (const q of p.v) far = Math.max(far, Math.hypot(q[0], q[1])); return far + b.round; },      // from 0, 0 to its outermost point
    outline(u) { const b = body(u); return { corners: cornersAt(u).map(p => [p[0], p[1]]), round: b.round }; },
    legacyEnclosingRadius(units) {
      if (!units.length) return 0; let cx = 0, cy = 0, far = 0; for (const u of units) { cx += u.coords[0]; cy += u.coords[1]; } cx /= units.length; cy /= units.length;
      for (const u of units) { if (Math.hypot(u.coords[0] - cx, u.coords[1] - cy) + formOf(u.shape, u.params).reach <= far) continue; const b = body(u); for (const p of b.pieces) for (const q of p.v) far = Math.max(far, Math.hypot(q[0] - cx, q[1] - cy) + b.round); } return far;
    },
    enclosingMeasure(units) { const r = geometry.legacyEnclosingRadius(units); return { radius: r, area: Math.PI * r * r }; },
    section(u) { const o = geometry.outline(u); return [o.corners.length === 1 ? { kind: "circle", at: o.corners[0], r: o.round, role: "unit", unitId: u.id } : { kind: "polygon", points: o.corners, round: o.round, role: "unit", unitId: u.id }]; },
    containers: base.containers,
    pattern: (shape, params, need, sameWay, plain) => pattern(shape, params, need, sameWay, plain), arrange: (o) => arrange(o), pullIn: (o) => pullIn(o),
  };

  // ------------------------------------------------------------------------------------------
  // Touching: how far a shape has to stay away in a given direction
  // ------------------------------------------------------------------------------------------
  // Where the middle of B may not be, seen from the middle of A: for each two pieces the corners of A's minus those of B's, which
  // is one convex shape. B is turned already. Closer than a common rounding is not allowed either; `reachOut` adds that.
  // ------------------------------------------------------------------------------------------
  function noGo(As, Bs) {
    const out = []; let scale = 0;
    const from = (v, sign) => { const n = v.length, p = v.map(q => [sign * q[0], sign * q[1]]); const e = []; if (n > 1) for (let i = 0; i < n; i++) { const x = p[(i + 1) % n][0] - p[i][0], y = p[(i + 1) % n][1] - p[i][1], a = (Math.atan2(y, x) + TAU) % TAU; if (x || y) e.push([x, y, a > TAU - 1e-9 ? 0 : a, p[i]]); } let k = 0; e.forEach((q, i) => { if (q[2] < e[k][2] || q[2] === e[k][2] && e[(i + e.length - 1) % e.length][2] !== q[2]) k = i; }); return { at: e.length ? e[k][3] : p[0], e }; };      // it starts at its lowest corner
    const L = As.map(v => from(v, 1)), M = Bs.map(v => from(v, -1));
    for (const f of L) for (const g of M) {
      const e = f.e.concat(g.e).sort((x, y) => x[2] - y[2]), v = [[f.at[0] + g.at[0], f.at[1] + g.at[1]]]; let last = null;
      for (const q of e) { const p = v[v.length - 1]; if (last !== null && q[2] - last < 1e-12) { p[0] += q[0]; p[1] += q[1]; } else { v.push([p[0] + q[0], p[1] + q[1]]); last = q[2]; } }
      if (v.length > 1) v.pop(); const n = v.length, x = v.reduce((m, p) => m + p[0], 0) / n, y = v.reduce((m, p) => m + p[1], 0) / n, sides = [];
      if (n > 1) for (let i = 0; i < n; i++) { const p = v[i], q = v[(i + 1) % n], l = Math.hypot(q[0] - p[0], q[1] - p[1]); if (l > 0) { const nx = (q[1] - p[1]) / l, ny = (p[0] - q[0]) / l; sides.push([nx, ny, p[0] * nx + p[1] * ny, p[0], p[1], l]); } }
      const R = v.reduce((m, p) => Math.max(m, Math.hypot(p[0] - x, p[1] - y)), 0); scale = Math.max(scale, Math.hypot(x, y) + R); out.push({ v, sides, x, y, R });
    }
    out.fine = 1e-9 * scale; return out;
  }
  // The farthest point of the line (sx, sy) + t (dx, dy) that is not allowed, rounding included: t, or null when it passes by.
  function reachOut(list, round, sx, sy, dx, dy) {
    let best = -Infinity; const fine = list.fine;
    for (const m of list) {
      const wx = m.x - sx, wy = m.y - sy, off = Math.abs(wx * dy - wy * dx), R = m.R + round; if (off >= R) continue; const mid = wx * dx + wy * dy, half = Math.sqrt(R * R - off * off); if (mid + half <= best) continue;
      if (!(round > 0)) {
        let t0 = mid - half, t1 = mid + half; if (m.sides.length < 3) continue;
        for (const q of m.sides) { const k = q[0] * dx + q[1] * dy, d = q[2] - q[0] * sx - q[1] * sy; if (k > 1e-12) { if (d < t1 * k) t1 = d / k; } else if (k < -1e-12) { if (d < t0 * k) t0 = d / k; } else if (d <= fine) { t1 = -Infinity; break; } }
        if (t1 > t0 + fine && t1 > best) best = t1; continue;
      }
      for (const q of m.sides) { const k = q[0] * dx + q[1] * dy; if (k <= 1e-12) continue; const t = (q[2] + round - q[0] * sx - q[1] * sy) / k; if (t <= best) continue; const u = (sx + t * dx - q[3]) * -q[1] + (sy + t * dy - q[4]) * q[0]; if (u >= 0 && u <= q[5]) best = t; }
      for (const p of m.v) { const x = p[0] - sx, y = p[1] - sy, d = Math.abs(x * dy - y * dx); if (d < round - fine) { const t = x * dx + y * dy + Math.sqrt(round * round - d * d); if (t > best) best = t; } }
    }
    return best === -Infinity ? null : best;
  }
  const deepIn = (list, round, x, y, by) => list.some(m => Math.hypot(m.x - x, m.y - y) < m.R + round && (m.sides.length > 2 && m.sides.every(q => q[0] * x + q[1] * y < q[2] - by) || round > by && m.v.some(p => Math.hypot(p[0] - x, p[1] - y) < round - by)));      // surely not allowed; a little less than all of it
  // Is a point less than `round` away from what is not allowed? With a round below 0: is it that deep inside.
  function tooNear(list, round, x, y) {
    for (const m of list) {
      const wx = m.x - x, wy = m.y - y, R = m.R + Math.max(0, round); if (wx * wx + wy * wy >= R * R) continue;
      if (m.sides.length < 3) { if (m.v.length === 1 ? Math.hypot(wx, wy) < round : m.sides.some(q => { const u = Math.max(0, Math.min(q[5], (x - q[3]) * -q[1] + (y - q[4]) * q[0])); return Math.hypot(q[3] - q[1] * u - x, q[4] + q[0] * u - y) < round; })) return true; continue; }
      let top = -Infinity; for (const q of m.sides) { const d = q[0] * x + q[1] * y - q[2]; if (d > top) { top = d; if (top >= round) break; } } if (top >= round) continue; if (top <= 0) return true;
      if (m.sides.some(q => { const u = Math.max(0, Math.min(q[5], (x - q[3]) * -q[1] + (y - q[4]) * q[0])); return Math.hypot(q[3] - q[1] * u - x, q[4] + q[0] * u - y) < round; })) return true;
    }
    return false;
  }
  // What two units of one form may not do, for the ways they stand. Only a few ways turn up in one layout, so each is worked out once.
  const pairs = new WeakMap();
  function pairOf(form, a, b) {
    let m = pairs.get(form); if (!m) pairs.set(form, m = new Map()); const key = a + "|" + b, had = m.get(key); if (had) return had; if (m.size > 800) m.clear();
    const A = { x: 0, y: 0, pieces: placed(form, 0, 0, a) }, made = { list: noGo(A.pieces.map(q => q.v), placed(form, 0, 0, b).map(q => q.v)), ways: form.outline.length > 1 ? waysRound(A, form, b).map(w => (w + TAU) % TAU) : [] }; m.set(key, made); return made;
  }
  // B comes from far away towards A, along the line through A's middle + (sx, sy) with direction (dx, dy). Returns how far along
  // that line it stops, `need` apart from A, or null when it passes by.
  function stopper(A, form, angle, need) { const list = noGo(A.pieces.map(q => q.v.map(p => [p[0] - A.x, p[1] - A.y])), placed(form, 0, 0, angle).map(q => q.v)), round = A.round + form.round + need; return (sx, sy, dx, dy) => reachOut(list, round, sx, sy, dx, dy); }
  const stopAt = (A, form, angle, sx, sy, dx, dy, need) => stopper(A, form, angle, need)(sx, sy, dx, dy);

  // ------------------------------------------------------------------------------------------
  // Patterns that repeat for ever: two steps a and b, and one unit, or two that stand upside down to each other. It lets a row
  // come down on the row below, tries how the units may stand and how far a row may be shifted, and keeps the tightest one.
  // For a shape that looks the same upside down, no layout of any kind beats the best one with one unit (Fejes Toth, Rogers).
  // For other shapes this is the double lattice of Kuperberg and Kuperberg, very good but not always the best there is.
  // ------------------------------------------------------------------------------------------
  const evenForm = (f) => { const v = f.outline; return v.length < 3 || v.length % 2 === 0 && v.every((p, i) => { const q = v[(i + v.length / 2) % v.length]; return Math.hypot(p[0] + q[0], p[1] + q[1]) < 1e-9 * f.reach; }); };
  const scaled = (shape, p, k) => shape === "disk" ? { r: p.r * k } : shape === "ngon" ? Object.assign({ n: p.n, r: p.r * k }, p.round ? { round: p.round * k } : {}) : shape === "box" ? Object.assign({ w: p.w * k, h: p.h * k }, p.round ? { round: p.round * k } : {}) : Object.assign({ corners: p.corners.map(q => [q[0] * k, q[1] * k]) }, p.round ? { round: p.round * k } : {});
  const patterns = new Map(), tidy = (v) => typeof v === "number" ? +v.toFixed(11) : Array.isArray(v) ? v.map(tidy) : isPlain(v) ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, tidy(x)])) : v;      // the same shape in another size asks the same question
  // sameWay: every unit stands the same way up, so none is turned upside down.
  // plain: without the search from corner to corner, as before 0.7.21.1, for runs that were saved then.
  function pattern(shape, params, need, sameWay, plain) {     // { a, b, units: [{ at, turn }], cover }, for units `need` apart
    const size = formOf(shape, params).reach, one = tidy(scaled(shape, params, 1 / size)), gapOf = Math.max(0, +(need / size).toFixed(9)), key = shape + JSON.stringify(one) + gapOf + (sameWay ? "s" : "") + (plain ? "p" : ""); let had = patterns.get(key);
    if (!had) { had = searchPattern(formOf(shape, one), gapOf, !!sameWay, !!plain); if (patterns.size > 200) patterns.clear(); patterns.set(key, had); }
    const k = size, m = (p) => [zero(+(p[0] * k).toPrecision(14)), zero(+(p[1] * k).toPrecision(14))]; return { a: m(had.a), b: m(had.b), units: had.units.map(u => ({ at: m(u.at), turn: u.turn })), cover: had.cover };
  }
  function searchPattern(form, need, sameWay, plain) {
    const HALF = TAU / 2, W = 2 * form.reach + need, even = sameWay || evenForm(form), GRID = 96, add = 2 * form.round + need, bare = form.pieces.map(q => q.v), alike = noGo(bare, bare), turned = noGo(bare, bare.map(v => v.map(p => [-p[0], -p[1]])));
    // For units that stand at phi (kind 0) and upside down to that (kind 1): how high one stops above the other, and how far beside it.
    // Both turn together, so what one may not do beside the other is worked out once, for units that are not turned.
    const make = (phi) => {
      const c = Math.cos(phi), z = Math.sin(phi), ask = (i, j, sx, sy, dx, dy) => { const w = i > j ? -1 : 1, t = reachOut(i === j ? alike : turned, add, w * (sx * c + sy * z), w * (sy * c - sx * z), w * (dx * c + dy * z), w * (dy * c - dx * z)); return t === null ? -Infinity : t; };
      return { above: (i, j, dx) => ask(i, j, dx, 0, 0, 1), beside: (i, j, dy) => ask(i, j, 0, dy, 1, 0), touch: (psi) => { const t = ask(0, 1, 0, 0, Math.cos(psi), Math.sin(psi)); return t === -Infinity ? null : t; } };
    };
    const table = (f) => { const v = new Float64Array(GRID + 1); for (let i = 0; i <= GRID; i++) v[i] = f(-W + 2 * W * i / GRID); return (x) => { const q = (x + W) / (2 * W) * GRID, i = Math.floor(q); if (q < 0 || i >= GRID) return i === GRID && q === GRID ? v[GRID] : -Infinity; const a = v[i], b = v[i + 1]; return a === -Infinity || b === -Infinity ? Math.max(a, b) : a + (b - a) * (q - i); }; };
    const quick = (exact) => { const memo = new Map(), get = (kind, i, j) => { const k = kind + (i === j ? "s" : i + "" + j), had = memo.get(k); if (had) return had; const t = table(at => exact[kind](i, j, at)); memo.set(k, t); return t; }; return { above: (i, j, dx) => get("above", i, j)(dx), beside: (i, j, dy) => get("beside", i, j)(dy) }; };
    // The room one unit takes when the rows hold these units and every next row is shifted by share * pitch.
    function measure(f, at, share) {
      const kinds = at.length; let p = 0; for (let i = 0; i < kinds; i++) for (let j = 0; j < kinds; j++) p = Math.max(p, f.beside(i, j, at[j][1] - at[i][1]) - (at[j][0] - at[i][0]));
      if (!(p > 1e-6 * W)) return null; const s = share * p; let h = 0;
      for (let m = 1; m <= 4; m++) {
        let more = 0; for (let i = 0; i < kinds; i++) for (let j = 0; j < kinds; j++) { const off = at[j][0] - at[i][0] + m * s; for (let k = Math.ceil((-W - off) / p); k * p + off <= W; k++) more = Math.max(more, (f.above(i, j, off + k * p) - (at[j][1] - at[i][1])) / m); }
        if (more > h) h = more; if (h > 0 && (m + 1) * h >= W + Math.abs(kinds > 1 ? at[1][1] : 0)) break;
      }
      return h > 0 ? { room: p * h / kinds, p, h, s } : null;
    }
    // Checked before it is used, every unit against all its neighbours, and written with as few digits as it can bear.
    const holds = (q) => { const n = q.units.length, cell = q.units.map(u => ({ x: 0, y: 0, pieces: placed(form, u.at[0], u.at[1], u.turn), round: form.round })), far = Math.ceil((2 * W) / Math.min(q.b[1], q.a[0])) + 1; for (let i = -far; i <= far; i++) for (let j = 0; j <= far; j++) { if (j === 0 && i < 0) continue; const x = i * q.a[0] + j * q.b[0], y = i * q.a[1] + j * q.b[1]; if (Math.hypot(x, y) > 3 * W) continue; for (let u = 0; u < n; u++) for (let v = 0; v < n; v++) { if (i === 0 && j === 0 && v <= u) continue; const o = q.units[v]; if (between(cell[u], { pieces: placed(form, o.at[0] + x, o.at[1] + y, o.turn), round: form.round }, need) < need - 2e-10) return false; } } return true; };
    const cut = (q, d, grow) => ({ a: q.a.map(v => zero(+(v * grow).toFixed(d))), b: q.b.map(v => zero(+(v * grow).toFixed(d))), units: q.units.map(u => ({ at: u.at.map(v => zero(+(v * grow).toFixed(d))), turn: zero(+(((u.turn % TAU) + TAU) % TAU).toFixed(d)) })) });
    // Loosened by a hair when the last digit is against it.
    const written = (full) => { for (const grow of [1, 1 + 1e-10, 1 + 1e-9, 1 + 1e-8, 1 + 1e-7, 1 + 1e-6, 1 + 1e-5, 1 + 1e-4, 1.001, 1.01]) { const q = cut(full, 11, grow); if (holds(q)) return q; } return null; };
    const roomOf = (q) => Math.abs(q.a[0] * q.b[1] - q.a[1] * q.b[0]) / q.units.length;
    // Shapes that stand side against side: a neighbour is the shape itself turned half round the middle of a side. That fills the
    // plane for every triangle, every four-sided shape and many others, and is worked out directly.
    let sided = null; const v = form.outline, middles = v.length < 3 ? [] : v.map((p, i) => { const q = v[(i + 1) % v.length], l = Math.hypot(q[0] - p[0], q[1] - p[1]), out = form.round + need / 2; return [(p[0] + q[0]) / 2 + out * (q[1] - p[1]) / l, (p[1] + q[1]) / 2 - out * (q[0] - p[0]) / l]; }).slice(0, 16), n = middles.length;
    const might = (a, b, units) => { for (let i = -2; i <= 2; i++) for (let j = 0; j <= 2; j++) for (let u = 0; u < units.length; u++) for (let v = 0; v < units.length; v++) { if (j === 0 && (i < 0 || i === 0 && v <= u)) continue; const w = units[u].turn > units[v].turn ? -1 : 1, x = w * (i * a[0] + j * b[0] + units[v].at[0] - units[u].at[0]), y = w * (i * a[1] + j * b[1] + units[v].at[1] - units[u].at[1]); if (deepIn(units[u].turn === units[v].turn ? alike : turned, add, x, y, 1e-6 * form.reach)) return false; } return true; };      // a quick look that throws out what surely overlaps
    const tryOut = (a, b, units) => { let x = a[0] * b[1] - a[1] * b[0]; if (x < 0) { b = b.map(v => -v); x = -x; } if (!(x > 1e-6) || sided && x / units.length >= roomOf(sided) * (1 - 1e-9) || x / units.length < form.area * (1 - 1e-6) || !might(a, b, units)) return; const turn = -Math.atan2(a[1], a[0]), c = Math.cos(turn), s = Math.sin(turn), spin = (p) => [p[0] * c - p[1] * s, p[0] * s + p[1] * c], q = { a: [Math.hypot(...a), 0], b: spin(b), units: units.map(u => ({ at: spin(u.at), turn: u.turn + turn })) }; q.b[0] -= Math.floor(q.b[0] / q.a[0]) * q.a[0]; const w = written(q); if (w) sided = w; };
    // Shapes with dents lock into each other corner to corner, and a search in small steps can miss that. The places where the middle of
    // a neighbour can lie in such a corner are few: where two sides of what is not allowed meet. Every pattern whose steps
    // lead from one such place to another is looked at, the tightest first.
    function corners(list) {
      const lines = []; for (const m of list) for (const q of m.sides) { const x = q[3] + add * q[0], y = q[4] + add * q[1]; lines.push([x, y, x - q[1] * q[5], y + q[0] * q[5]]); } if (lines.length > 900) return null;
      const seen = new Set(), out = [], cell = 1e-6 * form.reach, put = (x, y) => { const k = Math.round(x / cell) + "," + Math.round(y / cell); if (seen.has(k)) return; seen.add(k); if (!deepIn(list, add, x, y, 1e-7 * form.reach)) out.push([x, y]); };
      for (let i = 0; i < lines.length; i++) { const p = lines[i], ex = p[2] - p[0], ey = p[3] - p[1]; put(p[0], p[1]); put(p[2], p[3]); for (let j = i + 1; j < lines.length; j++) { const q = lines[j], fx = q[2] - q[0], fy = q[3] - q[1], k = ex * fy - ey * fx; if (Math.abs(k) < 1e-9 * form.reach * form.reach) continue; const t = ((q[0] - p[0]) * fy - (q[1] - p[1]) * fx) / k, u = ((q[0] - p[0]) * ey - (q[1] - p[1]) * ex) / k; if (t > -1e-9 && t < 1 + 1e-9 && u > -1e-9 && u < 1 + 1e-9) put(p[0] + t * ex, p[1] + t * ey); } }
      return out;
    }
    function cornered() {
      const S = corners(alike), free = (list, x, y) => !deepIn(list, add, x, y, 1e-6 * form.reach); if (!S) return; let tests = 0;
      const least = form.area * (1 - 1e-6), run = (list, make) => { list.sort((p, q) => p[0] - q[0]); for (const x of list) { if (sided && x[0] >= roomOf(sided) * (1 - 1e-9) || ++tests > 3000) return; const was = sided; make(x); if (sided !== was) return; } };
      const half = S.filter(p => p[1] > 1e-9 || Math.abs(p[1]) <= 1e-9 && p[0] > 0), top = () => sided ? roomOf(sided) : W * W, one = [];
      if (half.length <= 500) for (let i = 0; i < half.length; i++) for (let j = i + 1; j < half.length; j++) { const a = half[i], b = half[j], room = Math.abs(a[0] * b[1] - a[1] * b[0]); if (room >= least && room < top() && free(alike, a[0] - b[0], a[1] - b[1]) && free(alike, a[0] + b[0], a[1] + b[1])) one.push([room, a, b]); }
      run(one, x => tryOut(x[1], x[2], [{ at: [0, 0], turn: 0 }]));
      // Or a neighbour lies in the corner between two others, which are one step apart.
      const sides = []; alike.forEach(m => m.sides.forEach(q => { const x = q[3] + add * q[0], y = q[4] + add * q[1]; sides.push([x, y, -q[1] * q[5], q[0] * q[5]]); }));
      if (sides.length <= 260 && half.length <= 160 && !(sided && form.area / roomOf(sided) > 1 - 1e-6)) {
        const more = [], seen = new Set(); tests = 0;
        for (const a of half) for (const p of sides) for (const q of sides) { const k = p[2] * q[3] - p[3] * q[2]; if (Math.abs(k) < 1e-9 * form.reach * form.reach) continue; const dx = q[0] + a[0] - p[0], dy = q[1] + a[1] - p[1], t = (dx * q[3] - dy * q[2]) / k; if (!(t > 1e-9 && t < 1 - 1e-9)) continue; const u = (dx * p[3] - dy * p[2]) / k; if (!(u > 1e-9 && u < 1 - 1e-9)) continue;
          const b = [p[0] + t * p[2], p[1] + t * p[3]], room = Math.abs(a[0] * b[1] - a[1] * b[0]); if (!(room >= least && room < top())) continue; const key = Math.round(room * 1e7) + "," + Math.round(b[0] * 1e6) + "," + Math.round(b[1] * 1e6); if (seen.has(key)) continue; seen.add(key); if (free(alike, b[0], b[1]) && free(alike, a[0] - b[0], a[1] - b[1])) more.push([room, a, b]); if (more.length > 40000) break; }
        run(more, x => tryOut(x[1], x[2], [{ at: [0, 0], turn: 0 }]));
      }
      if (even || sided && form.area / roomOf(sided) > 1 - 1e-6) return;
      const T = corners(turned); if (!T || T.length > 260) return; const N = T.length, ok = new Uint8Array(N * N), two = [], put = (room, a, b, t) => { two.push([room, a, b, t]); if (two.length > 60000) { two.sort((p, q) => p[0] - q[0]); two.length = 30000; } }; tests = 0;
      for (let i = 0; i < N; i++) for (let j = i + 1; j < N; j++) ok[i * N + j] = ok[j * N + i] = free(alike, T[j][0] - T[i][0], T[j][1] - T[i][1]) ? 1 : 0;
      for (let i = 0; i < N; i++) for (let j = i + 1; j < N; j++) { if (!ok[i * N + j]) continue; const t = T[i], a = [T[j][0] - t[0], T[j][1] - t[1]];
        for (let k = j + 1; k < N; k++) { if (!ok[i * N + k] || !ok[j * N + k]) continue; const b = [T[k][0] - t[0], T[k][1] - t[1]], room = Math.abs(a[0] * b[1] - a[1] * b[0]) / 2; if (room >= least && room < top()) put(room, a, b, t); }
        for (const b of half) { const room = Math.abs(a[0] * b[1] - a[1] * b[0]) / 2; if (room >= least && room < top()) put(room, a, b, t); } }
      run(two, x => tryOut(x[1], x[2], [{ at: [0, 0], turn: 0 }, { at: x[3], turn: HALF }]));
    }
    if (evenForm(form)) for (let i = 0; i < n / 2; i++) for (let j = i + 1; j < n / 2; j++) tryOut(middles[i].map(v => 2 * v), middles[j].map(v => 2 * v), [{ at: [0, 0], turn: 0 }]);
    else if (!even) for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) for (let k = j + 1; k < n; k++) { const way = (p, q) => [2 * (q[0] - p[0]), 2 * (q[1] - p[1])]; tryOut(way(middles[i], middles[j]), way(middles[i], middles[k]), [{ at: [0, 0], turn: 0 }, { at: middles[i].map(v => 2 * v), turn: HALF }]); }
    const finish = (out) => { out.cover = Math.min(1, form.area / roomOf(out)); return out; };
    if (form.bent && !plain && !(sided && form.area / roomOf(sided) > 1 - 1e-6)) cornered();
    if (sided && form.area / roomOf(sided) > 1 - 1e-6) return finish(sided);
    const parts = form.pieces.length, most = Math.round(6000 / Math.sqrt(parts));
    const stands = new Set(); form.outline.forEach((a, i) => { const b = form.outline[(i + 1) % form.outline.length]; if (form.outline.length > 1) for (const q of [0, 0.25]) stands.add(+((((-Math.atan2(b[1] - a[1], b[0] - a[0]) + q * TAU) % HALF) + HALF) % HALF).toFixed(9)); });
    const steps = form.outline.length === 1 ? 1 : parts > 1 ? 16 : 24, phis = Array.from(new Set([...stands, ...Array.from({ length: steps }, (_, i) => +(i * HALF / steps).toFixed(9))])).slice(0, 72), found = [];
    const keep = (x) => { found.push(x); if (found.length > 400) { found.sort((p, q) => p.room - q.room); found.length = 60; } };
    for (const phi of phis) {
      const exact = make(phi), f = quick(exact);
      for (let i = 0; i < 48; i++) { const r = measure(f, [[0, 0]], i / 48); if (r) keep({ phi, psi: null, share: i / 48, room: r.room }); }
      if (!even) for (let k = 0; k < 48; k++) { const psi = k * TAU / 48, t = exact.touch(psi); if (t === null) continue; const q = [t * Math.cos(psi), t * Math.sin(psi)]; for (let i = 0; i < 24; i++) { const r = measure(f, [[0, 0], q], i / 24); if (r) keep({ phi, psi, share: i / 24, room: r.room }); } }
    }
    // From the best rough ones to the exact one, in steps that get finer and finer.
    const at = (x) => { const f = make(x.phi); if (x.psi === null) { const r = measure(f, [[0, 0]], x.share); return r && Object.assign(r, { units: [[0, 0]] }); } const t = f.touch(x.psi); if (t === null) return null; const q = [t * Math.cos(x.psi), t * Math.sin(x.psi)], r = measure(f, [[0, 0], q], x.share); return r && Object.assign(r, { units: [[0, 0], q] }); };
    found.sort((p, q) => p.room - q.room); const starts = []; for (const x of found) { if (starts.length >= (parts > 1 ? 5 : 8)) break; if (!starts.some(y => (y.psi === null) === (x.psi === null) && Math.abs(y.phi - x.phi) < 0.15 && Math.abs(y.share - x.share) < 0.06 && (x.psi === null || Math.abs(y.psi - x.psi) < 0.2))) starts.push(x); }
    const askew = { flat: [], solid: [] }; for (let i = 0; i < 24; i++) askew.flat.push([Math.cos(i * TAU / 24), Math.sin(i * TAU / 24), 0]); askew.flat.sort((p, q) => Math.min(Math.abs(p[0]), Math.abs(p[1])) - Math.min(Math.abs(q[0]), Math.abs(q[1])));
    for (let i = 0; i < 60; i++) { const z = 1 - (2 * i + 1) / 60, q = Math.sqrt(1 - z * z), t = i * 2.399963229728653; askew.solid.push([q * Math.cos(t), q * Math.sin(t), z]); } askew.solid.unshift([1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]);
    let best = null;
    for (const x0 of starts) {
      // The least room lies in a crease, where three contacts hold each other, so directions that follow a crease are tried too:
      // the way that helped last, and many that lie askew.
      let x = Object.assign({}, x0), r = at(x), step = 1 / 24, way = null, tries = 0; if (!r) continue;
      const go = (d, k) => { const y = { phi: x.phi + d[0] * k * 2, share: x.share + d[1] * k, psi: x.psi === null ? null : x.psi + d[2] * k * 3 }, q = at(y); tries++; if (!(q && q.room < r.room * (1 - 1e-12))) return false; x = y; r = q; return true; };
      while (step > 1e-9 && tries < most) {
        let better = false; const from = [x.phi / 2, x.share, x.psi === null ? 0 : x.psi / 3];
        if (way) for (const k of [step, -step]) while (go(way, k) && tries < most) better = true;
        for (const d of x.psi === null ? askew.flat : askew.solid) if (go(d, step)) { better = true; break; }
        if (better) { const d = [x.phi / 2 - from[0], x.share - from[1], x.psi === null ? 0 : x.psi / 3 - from[2]], l = Math.hypot(...d); if (l > 0) way = d.map(v => v / l); } else step /= 2;
        if (best && (step < 1e-2 && r.room > best.room * 1.01 || step < 1e-4 && r.room > best.room * 1.0005)) break; if (r.room < form.area * (1 + 1e-7)) break;
      }
      if (!best || r.room < best.room * (1 - 1e-9)) best = Object.assign({ phi: x.phi }, r);
      if (best.room < form.area * (1 + 1e-7)) break;
    }
    const out = best && written({ a: [best.p, 0], b: [best.s, best.h], units: best.units.map((p, i) => ({ at: p, turn: best.phi + i * HALF })) }), far = 2 * form.reach + need;
    if (sided && (!out || roomOf(sided) <= roomOf(out) * (1 + 1e-7))) return finish(sided);
    return finish(out || { a: [far, 0], b: [0, far], units: [{ at: [0, 0], turn: 0 }] });
  }

  // ------------------------------------------------------------------------------------------
  // A pattern laid in a container: turned to its sides, pushed into its corners and shifted about; the most units win.
  // o: { container, shape, params, need, how: "free" | "same", by (radians), want, offset, maxUnits, quick }
  // Returns { places: [{ x, y, turn }], tags, cover }, row by row from the top.
  // ------------------------------------------------------------------------------------------
  const SHIFTS = 24, BUDGET = 120000;
  // A pattern stops at the first place where a whole unit does not fit: at a border that runs askew, beside an area kept free. This
  // looks for room that is left there, one unit at a time, each where it touches two others or one and the border. It counts its
  // tries, not the time, so the same question gives the same answer. places: what lies there; turns: the ways a unit may stand.
  // Ways to stand that really differ: one that is the same shape again is left out. And ways to lie with a side along the border.
  const only2 = (list) => { const out = []; for (const t of list) { const v = ((t % TAU) + TAU) % TAU; if (!out.some(q => Math.abs(Math.sin((q - v) / 2)) < 1e-9)) out.push(v); } return out.slice(0, 8); };
  const sidesAlong = (w, form) => w.R !== undefined || form.outline.length < 2 ? [] : w.sides.slice(0, 4).map(q => { const p = form.outline, long = p.map((a, i) => { const b = p[(i + 1) % p.length]; return [Math.hypot(b[0] - a[0], b[1] - a[1]), Math.atan2(b[1] - a[1], b[0] - a[0])]; }).sort((x, y) => y[0] - x[0])[0][1]; return Math.atan2(q[1], q[0]) + TAU / 4 - long; });
  function fillUp(places, form, c, need, turns, most) {
    const cell = 2 * form.reach + need, grid = new Map(), key = (x, y) => Math.floor(x / cell) + "," + Math.floor(y / cell), out = [], all = [], found = []; let tries = 0;
    const lay = (p) => { const b = { x: p.x, y: p.y, turn: p.turn, pieces: placed(form, p.x, p.y, p.turn), round: form.round }, k = key(p.x, p.y); if (grid.has(k)) grid.get(k).push(b); else grid.set(k, [b]); all.push(b); return b; };
    const around = (x, y) => { const i = Math.floor(x / cell), j = Math.floor(y / cell), list = []; for (let a = i - 1; a <= i + 1; a++) for (let b = j - 1; b <= j + 1; b++) for (const q of grid.get(a + "," + b) || []) if (Math.hypot(q.x - x, q.y - y) < cell) list.push(q); return list; };
    const close = 2 * form.round + need - EPS.pair * 0.5, clash = (a, b) => { const d = Math.hypot(a.x - b.x, a.y - b.y); return d < cell && (d < 2 * form.inner || tooNear(pairOf(form, a.turn, b.turn).list, close, b.x - a.x, b.y - a.y)); };
    const look = (A) => {
      const wide = []; for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (const q of around(A.x + i * cell, A.y + j * cell)) if (q !== A && !wide.includes(q) && Math.hypot(q.x - A.x, q.y - A.y) < 2 * cell) wide.push(q);
      for (const turn of turns) {
        const pair = pairOf(form, A.turn, turn), ways = Array.from({ length: 36 }, (_, i) => i * TAU / 36).concat(pair.ways).sort((p, q) => p - q);
        const spot = (w) => {
          const dx = Math.cos(w), dy = Math.sin(w), t0 = 2 * form.inner + need, t1 = cell; if (wide.some(q => Math.hypot(A.x + t0 * dx - q.x, A.y + t0 * dy - q.y) < 2 * form.inner && Math.hypot(A.x + t1 * dx - q.x, A.y + t1 * dy - q.y) < 2 * form.inner)) return null;
          const t = reachOut(pair.list, 2 * form.round + need, 0, 0, dx, dy); if (t === null) return null; const s = { x: A.x + t * dx, y: A.y + t * dy, turn, round: form.round }; tries++; if (wide.some(q => clash(q, s))) return null;
          s.pieces = placed(form, s.x, s.y, turn); return room(s, c) < -EPS.container * 0.5 ? null : s;
        };
        const got = ways.map(spot); got.forEach((s, i) => {
          if (s) found.push(s); const k = (i + 1) % ways.length, z = got[k]; if (!s === !z) return; let free = s ? ways[i] : ways[k], shut = s ? ways[k] : ways[i], best = null; if (k === 0) { if (s) shut += TAU; else shut -= TAU; }
          for (let n = 0; n < 16 && Math.abs(free - shut) > 1e-6; n++) { const m = (free + shut) / 2, q = spot(m); if (q) { free = m; best = q; } else shut = m; } if (best) found.push(best);
        });
        if (tries > 60000) return;
      }
    };
    places.map(lay).forEach(A => { if (tries <= 60000) look(A); });
    // Of all spots the one with the least room round it goes first, so that little is lost beside it.
    const loose = (s) => { const near = around(s.x, s.y).map(q => Math.max(0, between(q, s, Infinity) - need)).sort((p, q) => p - q), wall = Math.max(0, room(s, c)); const g = near.concat(wall).sort((p, q) => p - q); return (g[0] || 0) + (g[1] === undefined ? form.reach : g[1]) + 0.5 * (g[2] === undefined ? form.reach : Math.min(form.reach, g[2])); };
    found.forEach(s => { s.loose = loose(s); });
    while (found.length && all.length < most) {
      let k = 0; for (let i = 1; i < found.length; i++) if (found[i].loose < found[k].loose - 1e-9 || Math.abs(found[i].loose - found[k].loose) <= 1e-9 && (found[i].y > found[k].y + 1e-9 || Math.abs(found[i].y - found[k].y) <= 1e-9 && found[i].x < found[k].x)) k = i;
      const s = found[k], b = lay(s); out.push({ x: s.x, y: s.y, turn: s.turn }); let n = 0; for (const q of found) if (q !== s && !clash(b, q)) { if (Math.hypot(q.x - b.x, q.y - b.y) < 2 * cell) q.loose = loose(q); found[n++] = q; } found.length = n;
      if (tries <= 60000) { const from = found.length; look(b); for (let i = from; i < found.length; i++) found[i].loose = loose(found[i]); }
    }
    return out;
  }
  function arrange(o) {
    const form = formOf(o.shape, o.params), same = o.how === "same", need = Math.max(0, o.need || 0), pat = o.pattern || pattern(o.shape, o.params, need, same), c = o.container || null, want = Number.isInteger(o.want) ? o.want : null, most = Number.isInteger(o.maxUnits) ? o.maxUnits : 20000;
    const spin = (p, t) => { const k = Math.cos(t), z = Math.sin(t); return [p[0] * k - p[1] * z, p[0] * z + p[1] * k]; }, tags = ["rows", pat.units.length > 1 ? "paired" : "lattice"], none = { places: [], tags, cover: pat.cover }, roomEach = Math.abs(pat.a[0] * pat.b[1] - pat.a[1] * pat.b[0]) / pat.units.length;
    const order = (list) => list.sort((p, q) => Math.abs(p.y - q.y) > 1e-6 * form.reach ? q.y - p.y : p.x - q.x);
    if (!c) {                                          // no container: the ones nearest to the middle
      const n = want === null ? 1 : want, t = same ? o.by - pat.units[0].turn : 0, A = spin(pat.a, t), B = spin(pat.b, t), far = Math.sqrt(n * roomEach) * 1.2 + 3 * form.reach, list = [], ni = Math.ceil(far / Math.min(Math.hypot(...pat.a), pat.b[1])) + 2;
      for (let j = -ni; j <= ni; j++) for (let i = -2 * ni; i <= 2 * ni; i++) pat.units.forEach(u => { const p = spin(u.at, t), x = p[0] + i * A[0] + j * B[0], y = p[1] + i * A[1] + j * B[1]; if (Math.hypot(x, y) < far) list.push({ x, y, turn: u.turn + t }); });
      const mid = list.reduce((m, p) => Math.hypot(p.x, p.y) < Math.hypot(m.x, m.y) ? p : m, list[0]) || { x: 0, y: 0 }; list.forEach(p => { p.x -= mid.x; p.y -= mid.y; }); list.sort((p, q) => Math.hypot(p.x, p.y) - Math.hypot(q.x, q.y) || p.x - q.x || p.y - q.y); return { places: list.slice(0, n), tags, cover: pat.cover };
    }
    const ck = base.containers[c.kind], b = ck.bounds(c), inset = c.inset || 0, lo = b.min.map(v => v + inset), hi = b.max.map(v => v - inset), mid = [0, 1].map(k => (lo[k] + hi[k]) / 2), w = wallsOf(c), cells = (hi[0] - lo[0]) * (hi[1] - lo[1]) / roomEach;
    if (!(hi[0] > lo[0]) || !(hi[1] > lo[1]) || cells > 4e6) return none;
    const cap = Math.min(most, Math.floor(ck.freeMeasure(c) / form.area + 1e-9)), half = (t) => +((((t % (TAU / 2)) + TAU / 2) % (TAU / 2)).toFixed(6)) % +(TAU / 2).toFixed(6), only = (list) => { const m = new Map(); list.forEach(t => { if (!m.has(half(t))) m.set(half(t), t); }); return Array.from(m.values()); };      // directions that differ, each at full precision
    let turns;
    if (same) turns = [o.by - pat.units[0].turn];
    else {
      const v = form.outline, sides = w.R !== undefined ? [] : only(w.sides.map(q => Math.atan2(q[1], q[0]) + TAU / 4)).slice(0, 6), lines = only((v.length > 1 ? v.map((p, i) => { const q = v[(i + 1) % v.length]; return pat.units[0].turn + Math.atan2(q[1] - p[1], q[0] - p[0]); }) : []).concat(0, Math.atan2(pat.b[1], pat.b[0])));
      turns = w.R !== undefined ? [0] : only(sides.flatMap(x => lines.map(y => x - y))).slice(0, 16);
    }
    const shifts = o.quick || cells * turns.length * (SHIFTS + 6) > BUDGET ? Math.max(0, Math.min(SHIFTS, Math.floor(BUDGET / (cells * turns.length)) - 6)) : SHIFTS; if (o.quick) turns = turns.slice(0, 4);
    let best = null; const runners = [], good = () => best && (want !== null && best.length >= want || best.length >= cap);
    const lay = (t, A, B, units, T) => {
      const det = A[0] * B[1] - A[1] * B[0], list = []; let i0 = Infinity, i1 = -Infinity, j0 = Infinity, j1 = -Infinity;
      for (const x of [lo[0], hi[0]]) for (const y of [lo[1], hi[1]]) { const dx = x - T[0], dy = y - T[1], i = (dx * B[1] - dy * B[0]) / det, j = (A[0] * dy - A[1] * dx) / det; i0 = Math.min(i0, i); i1 = Math.max(i1, i); j0 = Math.min(j0, j); j1 = Math.max(j1, j); }
      for (const u of units) for (let j = Math.floor(j0) - 1; j <= Math.ceil(j1) + 1; j++) for (let i = Math.floor(i0) - 1; i <= Math.ceil(i1) + 1; i++) {
        const x = T[0] + u.p[0] + i * A[0] + j * B[0], y = T[1] + u.p[1] + i * A[1] + j * B[1]; if (x < lo[0] || x > hi[0] || y < lo[1] || y > hi[1]) continue;
        const B_ = { pieces: u.pieces.map(q => ({ v: q.v.map(z => [z[0] + x, z[1] + y]), axes: q.axes, x: q.x + x, y: q.y + y, R: q.R })), round: form.round }; if (!(room(B_, c) < -EPS.container * 0.5)) { list.push({ x, y, turn: u.turn }); if (list.length > most) return list; }
      }
      return list;
    };
    // A plain grid of the boxes around the units, along the upright and level edges. Units with rounded corners fit tighter askew on an
    // endless floor, but in a sheet the grid often holds more. It is looked at first, so of two equal layouts the straight one wins.
    const grid = () => {
      for (const t of same ? turns : only(turns.concat(pat.units[0].turn ? [-pat.units[0].turn] : [], form.outline.length > 1 ? form.outline.map((p, i) => { const q = form.outline[(i + 1) % form.outline.length]; return -Math.atan2(q[1] - p[1], q[0] - p[0]) - pat.units[0].turn; }) : []).flatMap(x => [x, x + TAU / 4])).slice(0, 24)) {
        const turn = pat.units[0].turn + t, pieces = placed(form, 0, 0, turn); let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity; for (const q of pieces) for (const z of q.v) { x0 = Math.min(x0, z[0]); x1 = Math.max(x1, z[0]); y0 = Math.min(y0, z[1]); y1 = Math.max(y1, z[1]); }
        const wide = x1 - x0 + 2 * form.round + need, high = y1 - y0 + 2 * form.round + need, u = [{ p: [0, 0], turn, pieces }], left = lo[0] - x0 + form.round, low = lo[1] - y0 + form.round, spare = [(hi[0] - lo[0] + need) % wide / 2, (hi[1] - lo[1] + need) % high / 2];
        for (const T of [[left, low], [left + spare[0], low + spare[1]]]) { const list = lay(t, [wide, 0], [0, high], u, T); list.grid = true; if (consider(list, t)) return true; }
      }
      return false;
    };
    const consider = (list, t) => { if (!best || list.length > best.length) best = list; if (o.more) { runners.push({ list, t }); if (runners.length > 60) { runners.sort((p, q) => q.list.length - p.list.length); runners.length = 12; } } return good(); };
    if (!(o.grid && grid())) search: for (const t of turns) {
      const A = spin(pat.a, t), B = spin(pat.b, t), units = pat.units.map(u => { const pieces = placed(form, 0, 0, u.turn + t); let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity; for (const q of pieces) for (const z of q.v) { x0 = Math.min(x0, z[0]); x1 = Math.max(x1, z[0]); y0 = Math.min(y0, z[1]); y1 = Math.max(y1, z[1]); } return { p: spin(u.at, t), turn: u.turn + t, pieces, box: [x0 - form.round, y0 - form.round, x1 + form.round, y1 + form.round] }; });
      const from = []; for (const u of units) for (const [i, j] of [[0, 1], [0, 0], [1, 1], [1, 0]]) from.push([(i ? hi[0] - u.box[2] : lo[0] - u.box[0]) - u.p[0], (j ? hi[1] - u.box[3] : lo[1] - u.box[1]) - u.p[1]]);
      from.push([mid[0] - units[0].p[0], mid[1] - units[0].p[1]], [mid[0] - units[0].p[0] - (A[0] + B[0]) / 2, mid[1] - units[0].p[1] - (A[1] + B[1]) / 2]);
      for (let k = 0; k < shifts; k++) { const z = (o.offset || 0) + k + 1, x = ((z * 0.7548776662466927) % 1 + 1) % 1, y = ((z * 0.5698402909980532) % 1 + 1) % 1; from.push([mid[0] + x * A[0] + y * B[0], mid[1] + x * A[1] + y * B[1]]); }
      for (const T of from) if (consider(lay(t, A, B, units, T), t)) break search;
    }
    if (!best) return none; const full = want !== null && (best.length >= want || o.fit && best.length < 0.8 * want) || best.length >= cap; const how = (list) => list.grid ? ["rows", "grid"] : tags; if (!o.more || full) return { places: order(best), tags: how(best), cover: pat.cover };
    // The best few are filled up, and the one that then holds the most wins.
    let won = { list: best, extra: [] }; runners.sort((p, q) => q.list.length - p.list.length);
    for (const { list, t } of runners.slice(0, o.quick || o.fit ? 1 : 3)) {
      if (list.length < best.length - 3) break; const own = pat.units.map(u => u.turn + t), ways = same ? own : only2(own.concat(own.map(v => v + TAU / 4), own.map(v => v + TAU / 2), own.map(v => v + 3 * TAU / 4), sidesAlong(w, form)));
      const extra = fillUp(list, form, c, need, ways, Math.min(cap, want === null ? most : want)); if (list.length + extra.length > won.list.length + won.extra.length) won = { list, extra };
      if (want !== null && won.list.length + won.extra.length >= want) break;
    }
    return { places: order(won.list).concat(won.extra), tags: won.extra.length ? how(won.list).concat("more") : how(won.list), cover: pat.cover };
  }

  // ------------------------------------------------------------------------------------------
  // The stages (contract 5): first unit, the formula's place, the nearest place that touches, and small copies in the gaps.
  // config.legacy.unit says what is placed: { shape, params, how: "free" | "same" | "outward", by }
  // ------------------------------------------------------------------------------------------
  const unitAt = (U, x, y, turn) => ({ id: null, coords: [x, y], orientation: U.shape === "disk" || !turn ? null : [turn], shape: U.shape, params: U.params });
  const turnAt = (U, x, y) => U.how === "outward" && (x || y) ? Math.atan2(y, x) - TAU / 4 + (U.by || 0) : U.by || 0;      // up points away from the middle
  const patch = (ops) => ({ schemaVersion: 1, ops }), plans = new WeakMap();
  function plan(view) {
    const had = plans.get(view.config); if (had) return had; const L = view.config.legacy, U = L.unit;
    const p = arrange({ container: L.bounded ? view.container : null, shape: U.shape, params: U.params, need: view.config.tolerance || 0, how: U.how === "same" ? "same" : "free", by: U.by || 0, pattern: L.pattern, want: Number.isInteger(L.rowsWant) ? L.rowsWant : null, offset: L.offset, more: L.rowsMore === true, grid: L.rowsGrid === true, fit: view.config.solveMode === "fit", maxUnits: view.limits && view.limits.maxUnits });
    plans.set(view.config, p); return p;
  }
  function seed(view) {
    const L = view.config.legacy, U = L.unit, c = view.container; if (view.config.overrides && view.config.overrides.empty) return patch([]);
    if (L.mode === "rows") { const p = plan(view), f = p.places[0]; return patch(f ? [{ op: "add", unit: unitAt(U, f.x, f.y, f.turn), role: "seed", gen: 0, n: 0, tags: p.tags }] : []); }
    const form = formOf(U.shape, U.params), fits = (x, y) => view.contains(unitAt(U, x, y, turnAt(U, x, y))), one = (x, y) => patch([{ op: "add", unit: unitAt(U, x, y, turnAt(U, x, y)), role: "seed", gen: 0, n: 0 }]);
    if (!L.bounded || !c) return one(0, 0);
    const b = base.containers[c.kind].bounds(c), high = b.max[1], low = b.min[1], step = Math.max(form.reach / 12, (high - low) / 600);
    if (L.topSeedCheck) {
      for (let y = high; y >= low; y -= step) for (let dx = 0; dx <= Math.max(-b.min[0], b.max[0]); dx += step) for (const x of dx ? [-dx, dx] : [0]) if (fits(x, y)) {
        let good = y, bad = Math.min(high, y + step); for (let k = 0; k < 40 && bad - good > 1e-9 * form.reach; k++) { const m = (good + bad) / 2; if (fits(x, m)) good = m; else bad = m; } return one(x, good);      // right up against the edge
      }
      return patch([]);
    }
    if (fits(0, 0)) return one(0, 0);
    for (let d = step; d <= Math.max(high - low, b.max[0] - b.min[0]); d += step) for (let k = 0, m = Math.max(12, Math.ceil(TAU * d / step)); k < m; k++) { const x = d * Math.cos(k * TAU / m), y = d * Math.sin(k * TAU / m); if (fits(x, y)) return one(x, y); }
    return patch([]);
  }
  function propose(view) {
    const L = view.config.legacy, U = L.unit;
    if (L.mode === "rows") { const f = plan(view).places[view.step]; return f ? { unit: unitAt(U, f.x, f.y, f.turn), anchor: [f.x, f.y] } : { done: true, message: "Every row is full" }; }
    const first = view.unit(0), at = first ? first.coords : [0, 0]; let rad, ang;
    try { rad = K.evalFormula(L.rExpr, view.step, L.rStep, L.r0, L.R, L.offset); ang = K.evalFormula(L.tExpr, view.step, L.rStep, L.r0, L.R, L.offset); }
    catch (err) { throw new K.KernelHalt("FORMULA_ERROR", err && err.message ? err.message : String(err)); }
    if (typeof rad !== "number") rad = NaN; if (typeof ang !== "number") ang = NaN; const x = at[0] + rad * Math.cos(ang), y = at[1] + rad * Math.sin(ang);
    return { unit: unitAt(U, x, y, isNum(x) && isNum(y) ? turnAt(U, x, y) : 0), anchor: [x, y], formula: { rad, ang } };
  }
  // Ways round a unit that are worth trying: evenly spread, straight out of its sides, and corner against corner.
  function waysRound(A, form, turn) {
    const out = []; for (const p of A.pieces) { for (const n of p.axes) out.push(Math.atan2(n[1], n[0])); }
    const B = placed(form, 0, 0, turn), sums = []; for (const p of A.pieces) for (const q of B) for (const a of p.v) for (const z of q.v) sums.push([a[0] - A.x - z[0], a[1] - A.y - z[1]]);
    if (sums.length > 3) hullOf(sums).forEach(p => { if (p[0] || p[1]) out.push(Math.atan2(p[1], p[0])); }); return out;
  }
  // The spots around a unit where the next one can touch it. Units only ever get added while an attempt runs, so a spot that is
  // taken stays taken: the spots are worked out once for each unit, and afterwards only looked at against what is new.
  const WAYS = 48, spotsOf = new WeakMap();
  function snap(view) {
    const L = view.config.legacy, U = L.unit, need = view.config.tolerance || 0, cand = view.candidate, form = formOf(U.shape, U.params), tx = cand.unit.coords[0], ty = cand.unit.coords[1], own = angleOf(cand.unit), none = patch([{ op: "remove", id: cand.id }]);
    const recent = view.recent(14), all = view.count; if (!recent.length) return none; let memo = spotsOf.get(view.config); if (!memo) spotsOf.set(view.config, memo = { spots: new Map(), bodies: new Map() });
    const bodyOf = (id) => { let b = memo.bodies.get(id); if (!b) { b = body(view.unit(id)); memo.bodies.set(id, b); } return b; }, free = U.how === "free" && form.outline.length > 1, wide = 2 * form.reach + need + EPS.pair;
    const close = 2 * form.round + need - EPS.pair * 0.5, clash = (o, s) => { const d = Math.hypot(o.x - s.x, o.y - s.y); return d < o.reach + form.reach + need && (d < o.form.inner + form.inner || (o.form === form ? tooNear(pairOf(form, o.a, s.turn).list, close, s.x - o.x, s.y - o.y) : between(o, s, need) < need - EPS.pair * 0.5)); };
    const spots = (id, turn) => {
      const key = id + "|" + turn, had = memo.spots.get(key); if (had && had.count === all) return had.list;
      const A = bodyOf(id), touch = A.reach + 2 * form.reach * 2 + 2 * need;                  // nobody farther off can change these spots
      if (had && !view.recent(all - had.count).map(bodyOf).some(o => Math.hypot(o.x - A.x, o.y - A.y) < touch)) { had.count = all; return had.list; }
      if (had && !had.list.length) { had.count = all; return had.list; }                      // full stays full
      const near = view.neighbors(view.unit(id), wide).filter(k => k !== id).map(bodyOf), pair = A.form === form ? pairOf(form, A.a, turn) : null, stop = pair ? (sx, sy, dx, dy) => reachOut(pair.list, 2 * form.round + need, sx, sy, dx, dy) : stopper(A, form, turn, need), flat = form.inner + A.form.inner, list = [];
      const ways = Array.from({ length: WAYS }, (_, i) => i * TAU / WAYS); ways.push(...(pair ? pair.ways : waysRound(A, form, turn).map(w => (w + TAU) % TAU))); ways.sort((p, q) => p - q);
      const spot = (w) => {
        const dx = Math.cos(w), dy = Math.sin(w), t0 = Math.max(0, flat + need), t1 = A.reach + form.reach + need;      // it stops somewhere between these two; a neighbour that covers the whole stretch rules it out
        if (near.some(o => { const r = o.form.inner + form.inner; return Math.hypot(A.x + t0 * dx - o.x, A.y + t0 * dy - o.y) < r && Math.hypot(A.x + t1 * dx - o.x, A.y + t1 * dy - o.y) < r; })) return null;
        const t = stop(0, 0, dx, dy); if (t === null) return null; const x = A.x + t * dx, y = A.y + t * dy, s = { x, y, turn, round: form.round }; if (near.some(o => clash(o, s))) return null; s.pieces = placed(form, x, y, turn);
        return view.container && room(s, view.container) < -EPS.container * 0.5 ? null : s;
      };
      const found = ways.map(spot);
      found.forEach((s, i) => {
        if (s) list.push(s); const k = (i + 1) % ways.length, z = found[k]; if (!s === !z) return;
        let free = s ? ways[i] : ways[k], shut = s ? ways[k] : ways[i], best = null; if (k === 0) { if (s) shut += TAU; else shut -= TAU; }      // between a free way and a blocked one lies the spot that touches both
        for (let n = 0; n < 26 && Math.abs(free - shut) > 1e-8; n++) { const m = (free + shut) / 2, q = spot(m); if (q) { free = m; best = q; } else shut = m; }
        if (best) list.push(best);
      });
      memo.spots.set(key, { count: all, list }); return list;
    };
    for (const id of recent) {
      const turns = [own]; if (free) { const a = bodyOf(id).a; for (const t of [a, a + TAU / 2 >= TAU ? a - TAU / 2 : a + TAU / 2]) if (!turns.some(q => Math.abs(Math.sin((q - t) / 2)) < 1e-9)) turns.push(t); }
      let best = null; for (const turn of turns) for (const s of spots(id, turn)) { const score = Math.hypot(s.x - tx, s.y - ty) - s.y * 0.2; if (!best || score < best.score) best = { score, x: s.x, y: s.y, turn }; }
      if (best) return patch([{ op: "update", id: cand.id, set: { coords: [best.x, best.y], orientation: best.turn ? [best.turn] : null } }]);
    }
    return none;
  }
  // Small copies, 15% as large, wherever their own best pattern finds room. The formula's own units are never moved for them.
  const SMALL = 0.1547;
  function fill(view) {
    const L = view.config.legacy, U = L.unit, params = scaled(U.shape, U.params, SMALL), form = formOf(U.shape, params), least = K.fineness ? 1.5 * K.fineness(form.reach / SMALL) : 1.5; if (form.reach < Math.min(1.5, least)) return patch([]);
    const ids = view.recent(view.count), units = ids.map(id => view.unit(id)), there = new Map(ids.map((id, i) => [id, body(units[i])])); if (!units.length) return patch([]);
    const c = view.container, b = c && L.bounded ? base.containers[c.kind].bounds(c) : (() => { const r = geometry.legacyEnclosingRadius(units); return { min: [-r, -r], max: [r, r] }; })(), need = Math.max(0, L.fullGap ? view.config.tolerance || 0 : (view.config.tolerance || 0) * 0.15);
    const same = U.how === "same", pat = pattern(U.shape, params, need, same, L.patternBy !== 2), t = same ? (U.by || 0) - pat.units[0].turn : 0, spin = (p) => [p[0] * Math.cos(t) - p[1] * Math.sin(t), p[0] * Math.sin(t) + p[1] * Math.cos(t)], A = spin(pat.a), B = spin(pat.b), det = A[0] * B[1] - A[1] * B[0];
    const cell = 2 * form.reach + need, pend = new Map(), key = (i, j) => i + "," + j, ops = [], cap = Math.max(0, (view.limits && view.limits.maxUnits || 20000) - units.length), mid = [0, 1].map(k => (b.min[k] + b.max[k]) / 2), one = { shape: U.shape, params };
    if ((b.max[0] - b.min[0]) * (b.max[1] - b.min[1]) / Math.abs(det) > 250000) return patch([]);
    // The pattern three times, each shifted against the others, so that narrow gaps are found too.
    for (const [sx, sy] of [[0, 0], [0.5, 0.5], [0.5, 0]]) {
      const T = [mid[0] + sx * A[0] + sy * B[0], mid[1] + sx * A[1] + sy * B[1]]; let i0 = Infinity, i1 = -Infinity, j0 = Infinity, j1 = -Infinity;
      for (const x of [b.min[0], b.max[0]]) for (const y of [b.min[1], b.max[1]]) { const dx = x - T[0], dy = y - T[1], i = (dx * B[1] - dy * B[0]) / det, j = (A[0] * dy - A[1] * dx) / det; i0 = Math.min(i0, i); i1 = Math.max(i1, i); j0 = Math.min(j0, j); j1 = Math.max(j1, j); }
      for (let j = Math.floor(j0) - 1; j <= Math.ceil(j1) + 1; j++) for (let i = Math.floor(i0) - 1; i <= Math.ceil(i1) + 1; i++) for (const w of pat.units) {
        const at = spin(w.at), x = T[0] + at[0] + i * A[0] + j * B[0], y = T[1] + at[1] + i * A[1] + j * B[1]; if (x < b.min[0] || x > b.max[0] || y < b.min[1] || y > b.max[1]) continue; if (ops.length >= cap) return patch(ops);
        const u = unitAt(one, x, y, w.turn + t); if (!view.contains(u)) continue; const me = body(u);
        if (view.neighbors(u, need + EPS.pair).some(id => { const o = there.get(id); return Math.hypot(o.x - x, o.y - y) < o.reach + me.reach + need && between(o, me, need) < need - EPS.pair * 0.5; })) continue;
        const ci = Math.floor(x / cell), cj = Math.floor(y / cell); let hit = false; for (let p = ci - 1; p <= ci + 1 && !hit; p++) for (let q = cj - 1; q <= cj + 1 && !hit; q++) for (const o of pend.get(key(p, q)) || []) if (Math.hypot(o.x - x, o.y - y) < cell && between(o, me, need) < need - EPS.pair * 0.5) { hit = true; break; }
        if (hit) continue; const k = key(ci, cj); if (pend.has(k)) pend.get(k).push(me); else pend.set(k, [me]); ops.push({ op: "add", unit: u, role: "filler", gen: 1, n: view.step });
      }
    }
    return patch(ops);
  }

  // Pulls units straight towards a point, each as far as it can go without coming closer to another than it may. Nothing is
  // turned and nothing is pushed, so a sound layout stays sound. o: { units, small: [bool], to, passes, step, pinned, need,
  // needSmall, container }. Returns the new places, [x, y] for each unit.
  function pullIn(o) {
    const n = o.units.length, B = o.units.map(u => { const b = body(u); return { x: b.x, y: b.y, form: b.form, a: b.a, round: b.round, reach: b.reach, pieces: b.pieces }; }), big = B.reduce((m, b) => Math.max(m, b.reach), 0), need = Math.max(0, o.need || 0), needSmall = Math.max(0, o.needSmall || 0), cell = 2 * big + need + 1e-9, grid = new Map(), key = (x, y) => Math.floor(x / cell) + "," + Math.floor(y / cell);
    const put = (i) => { const k = key(B[i].x, B[i].y); if (grid.has(k)) grid.get(k).push(i); else grid.set(k, [i]); return k; }, at = B.map((_, i) => put(i)), order = B.map((_, i) => i).filter(i => !(o.pinned && i === 0)), off = (i) => Math.hypot(B[i].x - o.to[0], B[i].y - o.to[1]);
    const fine = 1e-9 * big, shifted = (b, dx, dy) => b.pieces.map(q => ({ v: q.v.map(p => [p[0] + dx, p[1] + dy]), axes: q.axes, x: q.x + dx, y: q.y + dy, R: q.R }));
    for (let pass = 0; pass < o.passes; pass++) {
      let moved = 0; order.sort((i, j) => off(i) - off(j) || i - j);
      for (const i of order) {
        const b = B[i], far = off(i); if (far < fine) continue; const dx = (o.to[0] - b.x) / far, dy = (o.to[1] - b.y) / far, limit = Math.min(o.step, far), near = [], r = Math.ceil(limit / cell) + 1, cx = Math.floor(b.x / cell), cy = Math.floor(b.y / cell);
        for (let gx = cx - r; gx <= cx + r; gx++) for (let gy = cy - r; gy <= cy + r; gy++) for (const j of grid.get(gx + "," + gy) || []) if (j !== i) { const c = B[j], wx = c.x - b.x, wy = c.y - b.y, along = wx * dx + wy * dy, side_ = Math.abs(wx * dy - wy * dx), sum = b.reach + c.reach + need; if (side_ < sum && along > -sum && along < limit + sum) near.push(j); }
        let t = 0, now = { pieces: b.pieces, round: b.round };
        for (let k = 0; k < 40 && t < limit; k++) {
          let go = limit - t; for (const j of near) { const c = B[j], want = (o.small[i] || o.small[j] ? needSmall : need) + b.round + c.round; for (const p of now.pieces) for (const q of c.pieces) { if (Math.hypot(p.x - q.x, p.y - q.y) - p.R - q.R - want >= go) continue; const d = gap(p, q, Infinity) - want, speed = ux * dx + uy * dy; if (speed > 1e-9) go = Math.min(go, Math.max(0, d) / speed); } if (go <= fine) break; }
          if (go <= fine) break; t += go; now = { pieces: shifted(b, t * dx, t * dy), round: b.round };
        }
        if (t <= fine) continue; const c = o.container; if (c && room(b, c) >= -EPS.container && room(now, c) < -EPS.container) continue;
        b.x += t * dx; b.y += t * dy; b.pieces = now.pieces; moved += t; const k = key(b.x, b.y); if (k !== at[i]) { const was = grid.get(at[i]); was.splice(was.indexOf(i), 1); at[i] = put(i); }
      }
      if (moved < 1e-3 * big) break;
    }
    return B.map(b => [b.x, b.y]);
  }

  return { geometry, noGo, reachOut, gap, piece, convexPieces, hullOf, formOf, placed, body, between, room, stopAt, areaOf, ngon, pattern, scaled, arrange, stages: { seed, propose, snap, fill },
    register() {
      K.registerGeometry(geometry); const opts = (id, scope) => ({ id, scope, optIn: true, params: () => ({}), meta: { version: "1.0.0" } });
      K.registerStage("seed", seed, opts("shape_seed")); K.registerStage("propose", propose, opts("shape_propose")); K.registerStage("adjust", snap, opts("shape_snap", "step")); K.registerStage("adjust", fill, opts("shape_fill", "settle"));
      return geometry.id;
    } };
};
// ==== SHAPES END ====
