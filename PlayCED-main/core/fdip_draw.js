// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Draws a finished layout on a canvas. It knows nothing about any screen: every face of PlayCED uses this one, so a layout
// looks the same everywhere. Each page carries the text between the two markers.

// ==== DRAW BEGIN ====
const PLAYCED_DRAW = (function () {
  const TAU = 2 * Math.PI, C = (name, fade) => typeof PLAYCED_LOOK === "undefined" ? "#94a3b8" : PLAYCED_LOOK.color(name, fade);      // the colors have names, see faces/face.css

  // Size a canvas's pixel buffer to its on-screen (CSS) size, with sharp output on high-DPI screens.
  // The canvas must have a CSS size (width/height or aspect-ratio); the buffer is made to match it.
  // One that is not on the page (a small picture, a video) keeps the size it was given.
  function fitCanvas(cvs) {
    if (!cvs.isConnected) return { w: cvs.width, h: cvs.height, dpr: 1 };
    const dpr = Math.max(1, Math.min(3, (window.devicePixelRatio || 1) * (typeof PLAYCED_LOOK === "undefined" ? 1 : PLAYCED_LOOK.scale)));      // a pane that is shown larger gets a finer picture
    if (!cvs.style.width && !cvs.style.height && !cvs.style.aspectRatio && !cvs.className) {
      cvs.style.width = (cvs.clientWidth || cvs.width) + "px";      // unstyled canvas: freeze its size
      cvs.style.height = (cvs.clientHeight || cvs.height) + "px";   // so the buffer can never feed back
    }
    const w = Math.max(1, cvs.clientWidth || cvs.width);
    const h = Math.max(1, cvs.clientHeight || cvs.height);
    const pw = Math.round(w * dpr), ph = Math.round(h * dpr);
    if (cvs.width !== pw) cvs.width = pw;
    if (cvs.height !== ph) cvs.height = ph;
    return { w, h, dpr };
  }

  // Redraw a canvas whenever its on-screen size changes. The latest `fn` registered for a canvas
  // wins (cvs._fdipRedraw), so a plugin can take over drawing of a canvas another plugin created.
  function watchCanvas(cvs, fn) {
    cvs._fdipRedraw = fn;
    if (cvs._fdipRO || !window.ResizeObserver) { if (!window.ResizeObserver) fn(); return; }
    let last = "";
    cvs._fdipRO = new ResizeObserver(() => {
      if (!cvs.isConnected) { cvs._fdipRO.disconnect(); return; }
      const key = cvs.clientWidth + "x" + cvs.clientHeight + "@" + (window.devicePixelRatio || 1);
      if (key === last) return;
      last = key;
      try { if (cvs._fdipRedraw) cvs._fdipRedraw(); } catch (e) { console.error("Canvas redraw failed:", e); }
    });
    cvs._fdipRO.observe(cvs);
  }

  // Draw a layout: container outline, optional reference rings, units. Returns the scale used.
  // layout: { units: [{ x, y, r, gen, form }], outline: { R, vertices, bounded, extent, zones: [{ at, r } or { corners }] } }   opts: see the keys read below (all optional).
  function layout(cvs, layout, opts) {
    opts = opts || {};
    const fit = fitCanvas(cvs);
    const w = fit.w, h = fit.h;
    const ctx = cvs.getContext("2d");
    ctx.setTransform(fit.dpr, 0, 0, fit.dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    if (opts.background) { ctx.fillStyle = opts.background; ctx.fillRect(0, 0, w, h); }

    const outline = layout.outline;
    const units = layout.units || [];
    const extent = Math.max(1e-6, opts.extent || outline.extent || 1);
    // ONE scale for x and y: circles stay round. A container with corners fills the picture by its width and height, not by the
    // circle around it, unless the caller asks for more room than the container needs.
    const ringReach = Math.max((opts.rings || {}).rEff || 0, (opts.rings || {}).rTheo ? opts.rings.rTheo + Math.hypot((opts.rings.rTheoAt || {}).x || 0, (opts.rings.rTheoAt || {}).y || 0) : 0);
    const half = outline.vertices && !(extent > (outline.extent || 0) * 1.0001) ? [0, 1].map(k => outline.vertices.reduce((m, p) => Math.max(m, Math.abs(p[k])), Math.max(1e-6, ringReach))) : [extent, extent];
    const scale = Math.min(w / half[0], h / half[1]) * (opts.fill || 0.43);
    const pal = Object.assign({
      gen0Fill: C("unit", 0.58), gen0Stroke: C("unit-edge"),
      gen1Fill: C("filler", 0.34), gen1Stroke: C("filler-edge", 0.55),      // quieter than the units somebody asked for
      activeFill: C("mark", 0.55), activeStroke: C("mark"),
      ghostStroke: C("grid", 0.22)
    }, opts.palette || {});

    ctx.save();
    ctx.translate(w / 2, h / 2);
    ctx.scale(scale, scale);
    if (opts.underlay) opts.underlay(ctx, scale);

    if (opts.showOutline !== false) {
      ctx.save();
      ctx.strokeStyle = outline.bounded ? C("best") : C("best", 0.4);
      if (!outline.bounded) ctx.setLineDash([5 / scale, 5 / scale]);
      ctx.lineWidth = 2 / scale;
      ctx.beginPath();
      if (outline.vertices) {
        const v = outline.vertices;
        ctx.moveTo(v[0][0], -v[0][1]);
        for (let i = 1; i < v.length; i++) ctx.lineTo(v[i][0], -v[i][1]);
        ctx.closePath();
      } else {
        ctx.arc(0, 0, outline.R, 0, TAU);
      }
      ctx.stroke();
      ctx.restore();
    }
    if (outline.zones && outline.zones.length && opts.showOutline !== false) drawZones(ctx, scale, outline.zones);
    if (opts.afterOutline) opts.afterOutline(ctx, scale);

    const rings = opts.rings || {};
    if (rings.rEff > 0) {
      ctx.strokeStyle = rings.rEffColor || C("unit"); ctx.lineWidth = (rings.rEffWidth || 2) / scale;
      ctx.beginPath(); ctx.arc(0, 0, rings.rEff, 0, TAU); ctx.stroke();
    }

    const count = opts.visibleCount == null ? units.length : opts.visibleCount;
    const minR = (opts.minRadiusPx || 0) / scale;
    const strokePx = (opts.unitStrokePx || 0.8) / scale;
    for (let i = 0; i < units.length; i++) {
      const u = units[i];
      const placed = i < count, active = i === opts.activeIndex;
      if (!placed && opts.showGhosts === false) continue;
      unitPath(ctx, u, minR);
      if (active) {
        ctx.fillStyle = pal.activeFill; ctx.fill();
        ctx.strokeStyle = pal.activeStroke; ctx.lineWidth = 2.4 / scale; ctx.stroke();
        if (opts.guideLine) {
          ctx.save(); ctx.setLineDash([3 / scale, 3 / scale]);
          ctx.strokeStyle = pal.activeStroke; ctx.lineWidth = 1 / scale;
          ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(u.x, -u.y); ctx.stroke(); ctx.restore();
        }
      } else if (placed) {
        const g0 = (u.gen || 0) === 0;
        ctx.fillStyle = g0 ? pal.gen0Fill : pal.gen1Fill; ctx.fill();
        ctx.strokeStyle = g0 ? pal.gen0Stroke : pal.gen1Stroke; ctx.lineWidth = strokePx; ctx.stroke();
      } else {
        ctx.strokeStyle = pal.ghostStroke; ctx.lineWidth = 0.8 / scale; ctx.stroke();
      }
    }
    if (rings.rTheo > 0) {              // on top, so gap fillers do not hide it
      const at = rings.rTheoAt || { x: 0, y: 0 };
      ctx.save(); ctx.setLineDash([6 / scale, 4 / scale]);
      ctx.strokeStyle = rings.rTheoColor || C("mark"); ctx.lineWidth = 2.5 / scale;
      ctx.beginPath(); ctx.arc(at.x, -at.y, rings.rTheo, 0, TAU); ctx.stroke(); ctx.restore();
    }
    if (opts.overlay) opts.overlay(ctx, scale);
    ctx.restore();
    if (opts.ruler) drawRuler(ctx, scale, opts.ruler, w, h);
    return { scale: scale, w: w, h: h, cx: w / 2, cy: h / 2 };
  }

  // How far a unit reaches from 0, 0.
  const reachOf = (u) => u.form ? u.form.corners.reduce((m, p) => Math.max(m, Math.hypot(u.x + p[0], u.y + p[1])), 0) + u.form.round : Math.hypot(u.x, u.y) + u.r;

  // The outline of one unit: a circle, or a shape with corners { corners, round } around its middle, y up.
  function unitPath(ctx, u, least) {
    ctx.beginPath(); const f = u.form; if (!f || f.corners.length < 2 || least && u.r < least) { ctx.arc(u.x, -u.y, Math.max(u.r, least || 0), 0, TAU); return; }
    const v = f.corners, n = v.length, at = (p) => [u.x + p[0], -(u.y + p[1])];
    if (f.bulge) {                                     // a line of its own with arcs in it, as cut files have it
      v.forEach((p, i) => { const q = v[(i + 1) % n], b = f.bulge[i], A = at(p), Z = at(q); if (!i) ctx.moveTo(A[0], A[1]); if (!b) { ctx.lineTo(Z[0], Z[1]); return; }
        const dx = Z[0] - A[0], dy = Z[1] - A[1], c = Math.hypot(dx, dy); if (!c) return; const h = c * (1 - b * b) / (4 * b), x = (A[0] + Z[0]) / 2 + h * dy / c, y = (A[1] + Z[1]) / 2 - h * dx / c; ctx.arc(x, y, c * (1 + b * b) / (4 * Math.abs(b)), Math.atan2(A[1] - y, A[0] - x), Math.atan2(Z[1] - y, Z[0] - x), b > 0); }); ctx.closePath(); return;
    }
    if (!(f.round > 0)) { v.forEach((p, i) => { const q = at(p); if (i) ctx.lineTo(q[0], q[1]); else ctx.moveTo(q[0], q[1]); }); ctx.closePath(); return; }
    // Round corners: an arc round each corner, from the direction of one side to that of the next. A line has two ends.
    v.forEach((p, i) => { const a = v[(i + n - 1) % n], b = v[(i + 1) % n], q = at(p), out = (s, e) => Math.atan2(e[0] - s[0], e[1] - s[1]); ctx.arc(q[0], q[1], f.round, out(a, p), out(p, b), true); }); ctx.closePath();
  }

  // Areas that units stay out of: a red edge and slanted lines, so they read as closed without their colour too.
  function drawZones(ctx, scale, zones) {
    for (const z of zones) {
      let lo, hi; ctx.save(); ctx.beginPath();
      if (z.corners) { z.corners.forEach((p, i) => i ? ctx.lineTo(p[0], -p[1]) : ctx.moveTo(p[0], -p[1])); ctx.closePath(); lo = [0, 1].map(k => Math.min(...z.corners.map(p => p[k]))); hi = [0, 1].map(k => Math.max(...z.corners.map(p => p[k]))); }
      else { ctx.arc(z.at[0], -z.at[1], z.r, 0, TAU); lo = z.at.map(v => v - z.r); hi = z.at.map(v => v + z.r); }
      ctx.fillStyle = C("keep", 0.16); ctx.fill(); ctx.strokeStyle = C("keep"); ctx.lineWidth = 1.6 / scale; ctx.stroke(); ctx.clip();
      const step = 8 / scale, high = hi[1] - lo[1], count = Math.min(400, Math.ceil((hi[0] - lo[0] + high) / step)); ctx.strokeStyle = C("keep", 0.5); ctx.lineWidth = 1 / scale; ctx.beginPath();
      for (let i = 0; i <= count; i++) { const x = lo[0] - high + i * step; ctx.moveTo(x, -lo[1]); ctx.lineTo(x + high, -hi[1]); }
      ctx.stroke(); ctx.restore();
    }
  }

  // The areas a container keeps free, in the form drawZones takes.
  const zonesIn = (c) => (c && Array.isArray(c.holes) ? c.holes : []).map(h => h.kind === "disk" ? { at: h.params.center, r: h.params.R } : { corners: h.params.vertices });

  // A line with a round length in the corner, for layouts in real sizes. ruler: { label, per }, per = millimetres in one of them.
  function drawRuler(ctx, scale, ruler, w, h) {
    const px = scale * ruler.per, want = Math.min(w, h) * 0.2 / px, ten = Math.pow(10, Math.floor(Math.log10(want))), step = [5, 2, 1].find(k => k * ten <= want) * ten || ten, long = step * px, x = w - 10 - long, y = h - 10;
    if (!(long > 8) || Math.min(w, h) < 120) return;
    const line = () => { ctx.beginPath(); ctx.moveTo(x, y - 5); ctx.lineTo(x, y); ctx.lineTo(x + long, y); ctx.lineTo(x + long, y - 5); ctx.stroke(); }, size = Math.max(11, Math.round(Math.min(w, h) / 45));
    ctx.save(); ctx.lineJoin = "round"; ctx.strokeStyle = C("paper", 0.8); ctx.lineWidth = 4; line(); ctx.strokeStyle = C("ink"); ctx.lineWidth = 1.5; line();
    ctx.font = "600 " + size + "px system-ui, sans-serif"; ctx.textAlign = "right"; ctx.lineWidth = 3; ctx.strokeStyle = C("paper", 0.8); ctx.fillStyle = C("ink");
    const say = String(+step.toPrecision(3)) + " " + ruler.label; ctx.strokeText(say, x + long, y - 8); ctx.fillText(say, x + long, y - 8); ctx.restore();
  }

  // The winner of a saved or finished run as a layout to draw, or null when it is not flat circles.
  function fromRun(bp) {
    const c = bp.winner && bp.winner.container !== undefined ? bp.winner.container : bp.container, role = new Map(bp.unitMeta.map(m => [m.id, m.role]));
    const units = bp.finalUnits.map(u => { const p = window.FDIP.kernel.flatUnit(u, bp.geometry.id); return p && Object.assign(p, { gen: role.get(u.id) === "filler" ? 1 : 0 }); }); if (!units.every(Boolean)) return null;
    const reach = units.reduce((m, u) => Math.max(m, reachOf(u)), 1e-6);
    if (!c) return { units, outline: { shape: "circle", R: reach, vertices: null, bounded: false, extent: reach } };
    const v = c.kind === "polygon" ? c.params.vertices : null;
    return { units, outline: { shape: v ? c.params.preset || "custom" : "circle", R: c.params.R, vertices: v, zones: zonesIn(c), bounded: true, extent: v ? v.reduce((m, p) => Math.max(m, Math.hypot(p[0], p[1])), 0) : c.params.R } };
  }

  return { fitCanvas, watchCanvas, layout, unitPath, reachOf, drawZones, zonesIn, fromRun };
})();
// ==== DRAW END ====
