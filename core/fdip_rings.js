// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Where the circles of the home screen stand: a small packing around the middle. They keep their size and a new one goes to the outer ring, or a
// person says how many stand on a ring and the sizes follow. Only numbers in and out, no page. Contract 66.
// Used by: faces/home.html, core/fdip_house.js.

// ==== RINGS BEGIN ====
const PLAYCED_RINGS = (() => {
  "use strict";
  // All lengths are in widths of the middle circle. GAP lies between two circles; SMALL is the width of the little ones ("+", News, Saved).
  const TAU_ = 2 * Math.PI, GAP = 0.08, SMALL = 0.4, FIRST = 6, MOST = 18, LEAST_PER = 3, MOST_PER = 12, tiny = 1e-9;
  const far = (a, b) => Math.hypot(a.x - b.x, a.y - b.y), on = (r, angle, d, ring) => ({ x: r * Math.cos(angle), y: r * Math.sin(angle), d, ring });

  const round = v => Math.round(v * 1e4) / 1e4;
  const readPer = per => Number.isInteger(per) && per >= LEAST_PER && per <= MOST_PER ? per : 0;      // 0: they keep their size

  // Which circles stand on the first ring and which outside. `outside` holds the ids a person has put there; what the first ring has no room for follows.
  function share(ids, outside, per) {
    const room = readPer(per) || FIRST, away = new Set(outside || []), near = ids.filter(id => !away.has(id));
    return { inner: near.slice(0, room), outer: near.slice(room).concat(ids.filter(id => away.has(id))) };
  }

  // Does a circle of width d at p keep its distance from all of these?
  const free = (p, d, all) => all.every(c => far(p, c) >= (c.d + d) / 2 + GAP * 0.5 - tiny);
  // Every place where a circle of width d touches two others from outside, and the places straight behind each one.
  function touching(d, all) {
    const out = [];
    for (let i = 0; i < all.length; i++) {
      const a = all[i], ra = (a.d + d) / 2 + GAP;
      for (let j = i + 1; j < all.length; j++) {
        const b = all[j], rb = (b.d + d) / 2 + GAP, l = far(a, b); if (l < tiny || l > ra + rb || l < Math.abs(ra - rb)) continue;
        const along = (l * l + ra * ra - rb * rb) / (2 * l), up = Math.sqrt(Math.max(0, ra * ra - along * along)), ux = (b.x - a.x) / l, uy = (b.y - a.y) / l;
        for (const s of [1, -1]) out.push({ x: a.x + along * ux - s * up * uy, y: a.y + along * uy + s * up * ux, two: true });
      }
      const l = Math.hypot(a.x, a.y); if (l > tiny) out.push({ x: a.x * (1 + ra / l), y: a.y * (1 + ra / l), two: false });
    }
    return out.filter(p => free(p, d, all));
  }
  // The place that asks the least of the window comes first; between equals the one that keeps the picture in balance, so it grows left and right by turns.
  function best(list, d, aspect, placed) {
    const sum = placed.reduce((s, c) => [s[0] + c.x, s[1] + c.y], [0, 0]);
    const cost = p => [round(Math.max((Math.abs(p.x) + d / 2) / aspect, Math.abs(p.y) + d / 2)), p.two ? 0 : 1, round(Math.hypot(sum[0] + p.x, sum[1] + p.y)), round(Math.hypot(p.x, p.y)), round(p.y), -round(p.x)];
    return list.map(p => [cost(p), p]).sort(([a], [b]) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] - b[i]; return 0; })[0][1];
  }

  // How far out each of m rings lies when `per` circles of width d stand on every one: clear of the middle, of its neighbours, and of the rings before it.
  function radii(per, d, m) {
    const half = Math.PI / per, out = [Math.max(0.5 + GAP + d / 2, (d + GAP) / (2 * Math.sin(half)))];
    while (out.length < m) {
      const k = out.length, r = out[k - 1], side = Math.sin(half) * r, between = Math.cos(half) * r + Math.sqrt(Math.max(0, (d + GAP) ** 2 - side * side));      // in the gaps of the ring before
      out.push(Math.max(between, r + (d + GAP) / 2, k > 1 ? out[k - 2] + d + GAP : 0));
    }
    return out;
  }
  // The width that shows the circles as large as this window can, when so many stand on a ring. Never wider than the middle.
  function widthFor(per, m, room) {
    let top = [0, 1]; for (let d = 1; d > 0.2; d -= 0.02) { const r = radii(per, d, m), all = 2 * r[m - 1] + d + SMALL, seen = d * Math.min(1, room.w / all, room.h / all); if (seen > top[0] + 1e-6) top = [seen, d]; } return round(top[1]);
  }
  // The first ring, evenly around. turned: one stands on top instead of two beside the top.
  const firstRing = (n, r, d, turned) => Array.from({ length: n }, (_, i) => on(r, (n === 1 ? 0 : -TAU_ / 4 - (turned ? 0 : Math.PI / n)) + i * TAU_ / n, d, 1));
  // With a number for each ring the further ones have as many places as that, half a step on, and the ones the window has room for are taken first.
  function furtherRings(n, per, d, all, first, aspect) {
    const step = TAU_ / per, out = [], start = first.length === per ? Math.atan2(first[0].y, first[0].x) : -TAU_ / 4 - step / 2;
    for (let k = 1; out.length < n; k++) {
      const here = []; let list = Array.from({ length: per }, (_, i) => Object.assign(on(all[k], start + k * step / 2 + i * step, d, k + 1), { two: true }));
      while (list.length && out.length + here.length < n) { const p = best(list, d, aspect, here); here.push(p); list = list.filter(q => q !== p); }
      out.push(...here.map(p => ({ x: p.x, y: p.y, d, ring: k + 1 })));
    }
    return out;
  }
  // The little ones lie where a small filler would: touching two others, as near as possible to where they are looked for.
  function fillers(small, placed) {
    const all = placed.slice();
    return small.map(s => {
      const d = s.d || SMALL, want = s.angle, off = p => Math.abs(Math.atan2(Math.sin(Math.atan2(p.y, p.x) - want), Math.cos(Math.atan2(p.y, p.x) - want))), list = touching(d, all);
      const p = list.length ? list.map(q => [round(Math.hypot(q.x, q.y) + 0.7 * off(q) + (q.two ? 0 : 0.3)), q]).sort((a, b) => a[0] - b[0] || a[1].y - b[1].y || b[1].x - a[1].x)[0][1] : on(0.5 + GAP + d / 2, want, d, 0);
      const at = { x: p.x, y: p.y, d, ring: 0 }; all.push(at); return at;
    });
  }
  function boxOf(all) { const span = k => [Math.min(...all.map(p => p[k] - p.d / 2)), Math.max(...all.map(p => p[k] + p.d / 2))]; return { x: span("x"), y: span("y") }; }

  // o: { inner, outer, per, room: { w, h }, small: [{ angle, d }] }: how many stand on the first ring and outside, the number for each ring or 0, how
  // many full-size circles the window is wide and high, and the little ones. Gives { doors: [{ x, y, d, ring }], small: [...], box: { x: [from, to], y: [from, to] } }.
  function places(o) {
    const per = readPer(o.per), inner = Math.max(0, o.inner | 0), outer = Math.max(0, o.outer | 0), room = o.room && o.room.w > 0 && o.room.h > 0 ? o.room : { w: 7, h: 4 }, aspect = room.w / room.h, middle = { x: 0, y: 0, d: 1, ring: 0 };
    const m = per ? 1 + Math.ceil(outer / per) : 1, d = per ? widthFor(per, m, room) : 1, all = per ? radii(per, d, m) : [1 + GAP];
    const turned = room.w < room.h;      // on a phone one stands on top, which is less wide. It hangs on the window alone, so nobody moves when one more is added outside
    const doors = firstRing(inner, all[0], d, turned);
    if (per) doors.push(...furtherRings(outer, per, d, all, doors, aspect));
    else for (let i = 0; i < outer; i++) { const now = [middle].concat(doors), out = doors.slice(inner), list = touching(1, now).filter(p => Math.hypot(p.x, p.y) > 1.4), p = list.length ? best(list, 1, aspect, out) : on(2 * (1 + GAP), 0, 1, 2); doors.push({ x: p.x, y: p.y, d: 1, ring: 2 }); }
    const small = fillers(o.small || [], [middle].concat(doors)); return { doors, small, box: boxOf([middle].concat(doors, small)) };
  }

  // Somebody holds the circle `id` over the point p (in the same lengths). Gives the new order: { ids, outside }, with the others moved aside.
  function moved(ids, outside, id, p, o) {
    const per = readPer(o.per), room = per || FIRST, rest = ids.filter(x => x !== id), away = (outside || []).filter(x => x !== id && rest.includes(x)), now = share(rest, away, per);
    const inside = places(Object.assign({}, o, { inner: Math.min(room, now.inner.length + 1), outer: now.outer.length + (now.inner.length >= room ? 1 : 0) })).doors.filter(q => q.ring === 1), end = Math.hypot(inside[0].x, inside[0].y) + inside[0].d * 0.55;
    const out = Math.hypot(p.x, p.y) > end, at = out ? places(Object.assign({}, o, { inner: now.inner.length, outer: now.outer.length + 1 })).doors.filter(q => q.ring > 1) : inside, list = (out ? now.outer : now.inner).slice();
    list.splice(at.reduce((b, q, k) => far(q, p) < far(at[b], p) ? k : b, 0), 0, id);
    const inner = out ? now.inner : list.slice(0, room), outer = out ? list : list.slice(room).concat(now.outer);
    return { ids: inner.concat(outer), outside: outer.filter(x => x === id && out || away.includes(x)) };
  }
  // Projects 2D or higher-dimensional items onto an optimal 2D screen face for readability (U.41 / Q8).
  // viewMode: "2d" (default) selects the axis pair with fewest overlaps and largest span/area;
  // "spatial" keeps full coordinates intact as a pass-through seam for future VR/AR views.
  function projectFace(items, opts) {
    const o = opts && typeof opts === "object" ? opts : {};
    const viewMode = o.viewMode === "spatial" ? "spatial" : "2d";
    const list = Array.isArray(items) ? items : [];
    if (viewMode === "spatial") {
      return {
        viewMode: "spatial",
        plane: "xyz",
        axes: ["x", "y", "z"],
        overlaps: 0,
        area: 0,
        projected: false,
        items: list.map(it => Object.assign({}, it, {
          x: Number.isFinite(it && it.x) ? it.x : 0,
          y: Number.isFinite(it && it.y) ? it.y : 0,
          z: Number.isFinite(it && it.z) ? it.z : 0,
          px: Number.isFinite(it && it.x) ? it.x : 0,
          py: Number.isFinite(it && it.y) ? it.y : 0,
          depth: Number.isFinite(it && it.z) ? it.z : 0,
        })),
      };
    }
    const candidates = [["x", "y", "z"], ["x", "z", "y"], ["z", "y", "x"]];
    const hasZ = list.some(it => it && Number.isFinite(it.z) && Math.abs(it.z) > tiny);
    const tryPlanes = hasZ ? candidates : [candidates[0]];
    let bestPlane = null;
    for (const [ax, ay, az] of tryPlanes) {
      const pts = list.map(it => {
        const px = Number.isFinite(it && it[ax]) ? it[ax] : 0;
        const py = Number.isFinite(it && it[ay]) ? it[ay] : 0;
        const depth = Number.isFinite(it && it[az]) ? it[az] : 0;
        const d = Number.isFinite(it && it.d) && it.d > 0 ? it.d : 0.5;
        return { raw: it, px, py, depth, d };
      });
      let overlaps = 0;
      for (let i = 0; i < pts.length; i++) {
        for (let j = i + 1; j < pts.length; j++) {
          if (Math.hypot(pts[i].px - pts[j].px, pts[i].py - pts[j].py) + tiny < (pts[i].d + pts[j].d) / 2) {
            overlaps += 1;
          }
        }
      }
      let area = 0;
      let span = 0;
      if (pts.length) {
        const xs = pts.map(p => p.px), ys = pts.map(p => p.py);
        const dx = Math.max(...xs) - Math.min(...xs);
        const dy = Math.max(...ys) - Math.min(...ys);
        area = round(dx * dy);
        span = round(dx + dy);
      }
      const rank = { plane: ax + ay, axes: [ax, ay], depthAxis: az, overlaps, area, span, pts };
      if (!bestPlane
        || rank.overlaps < bestPlane.overlaps
        || (rank.overlaps === bestPlane.overlaps && rank.area > bestPlane.area + 1e-6)
        || (rank.overlaps === bestPlane.overlaps && Math.abs(rank.area - bestPlane.area) <= 1e-6 && rank.span > bestPlane.span + 1e-6)) {
        bestPlane = rank;
      }
    }
    return {
      viewMode: "2d",
      plane: bestPlane.plane,
      axes: bestPlane.axes,
      depthAxis: bestPlane.depthAxis,
      overlaps: bestPlane.overlaps,
      area: bestPlane.area,
      projected: true,
      items: bestPlane.pts.map(p => Object.assign({}, p.raw, { px: p.px, py: p.py, depth: p.depth })),
    };
  }

  return { places, share, moved, widthFor, readPer, projectFace, GAP, SMALL, FIRST, MOST, LEAST_PER, MOST_PER };
})();
// ==== RINGS END ====
