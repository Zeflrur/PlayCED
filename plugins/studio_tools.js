// @visualTitle: Studio Tools
// Plugin: studio_tools.js — The built-in tools and panels of the mini studio, each a part of its own
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
//
// A pack: it registers its parts the way any other plugin does (contract 35), so each one can be left out, moved or replaced. A
// part gets `s`, the studio: the drawing, what may be done with it, and small helpers for its screen. It never looks at another part.
(function(FDIP) {
  const MODULE = {
    meta: {
      name: "studio_tools", version: "1.2.0",
      title: "Studio tools", summary: "The tools of the mini studio: select, lasso, pen, freehand, ready-made shapes, brush, round areas and tracing a picture.",
      features: ["Select: move, turn, mirror, stretch, copy and paste a whole shape", "Lasso: choose some corners, or all the others", "Pen: corners that snap to a grid and to straight lines", "Brush: paint areas to keep free, or add to a shape and cut from it", "Reverse: what was kept free becomes the room", "Ready-made shapes with small pictures", "Finds the edge of a shape in a picture", "Real sizes: type a length, a place or a total width", "Every tool and panel can be moved, left out or replaced"],
      requires: ["registerStudioPart", "color"]
    },
    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== "function");
      return { ok: missing.length === 0, missing };
    },
    dryRun() { return { ok: true, preview: "The tools at the left of the mini studio, and the panels at its right." }; },

    mount(api) {
      const C = api.color, part = (place, id, name, more, make) => api.registerStudioPart(Object.assign({ id, apiVersion: 1, name, place, make }, more)), minus = (a, b) => [a[0] - b[0], a[1] - b[1]], far = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]), six = v => +v.toFixed(6);
      const picture = (corners, size) => { const g = document.createElementNS("http://www.w3.org/2000/svg", "svg"), p = document.createElementNS("http://www.w3.org/2000/svg", "path"), lo = [0, 1].map(k => Math.min(...corners.map(c => c[k]))), hi = [0, 1].map(k => Math.max(...corners.map(c => c[k]))), k = (size - 6) / Math.max(hi[0] - lo[0], hi[1] - lo[1], 1e-9), at = c => [3 + (size - 6 - (hi[0] - lo[0]) * k) / 2 + (c[0] - lo[0]) * k, 3 + (size - 6 - (hi[1] - lo[1]) * k) / 2 + (hi[1] - c[1]) * k].map(v => v.toFixed(1)).join(" "); g.setAttribute("width", size); g.setAttribute("height", size); g.setAttribute("aria-hidden", "true"); p.setAttribute("d", "M" + corners.map(at).join("L") + "Z"); p.setAttribute("fill", "var(--best)"); p.setAttribute("fill-opacity", "0.15"); p.setAttribute("stroke", "currentColor"); p.setAttribute("stroke-width", "1.6"); g.append(p); return g; };

      // ==== The tools ====

      // Select: the whole shape. Drag it, or one of its handles.
      part("tools", "whole", "Select", { order: 10, letter: "v", title: "Move, turn and stretch a whole shape", icon: "M6 3l12 10-6 .8 3.200 6.400-2.600 1.200L9.400 15 6 19z" }, s => {
        const { board: B, ui } = s; let turned = null, turnMiddle = null, byDegrees, flat, spin, along, pasteGo, copyGo, words;
        function frame() {                                     // eight handles to stretch it and one to turn it, a little outside
          const z = s.shape(); if (!z) return null; const b = B.boxOf(s.ends(z)), pad = 12 / s.scale, lo = b.min.map(v => v - pad), hi = b.max.map(v => v + pad), handles = [];
          for (const i of [-1, 0, 1]) for (const j of [-1, 0, 1]) if (i || j) handles.push({ what: "size", dir: [i, j], at: [i < 0 ? lo[0] : i ? hi[0] : b.middle[0], j < 0 ? lo[1] : j ? hi[1] : b.middle[1]] });
          if (z.corners) handles.push({ what: "turn", at: [b.middle[0], hi[1] + 28 / s.scale] }); return { lo, hi, box: b, handles };
        }
        const handleAt = (p, reach) => { const f = frame(); return f && f.handles.map(q => [far(q.at, p), q]).filter(q => q[0] <= reach).sort((a, b) => a[0] - b[0]).map(q => q[1])[0] || null; };
        const under = p => { const i = s.zoneAt(p), f = frame(); if (i >= 0) return i; if (f && p.every((v, k) => v >= f.lo[k] && v <= f.hi[k])) return s.layer; return s.kind !== "zones" && s.now.closed && B.inZone(p, { corners: s.now.points }) ? -1 : null; };      // null: nothing there
        return {
          begins: ["shape"], room: [130, 150], pointer: "default", menuOrder: 20,
          enter() { if (s.fresh) s.pickLayer(-1, true); if (s.picked >= 0) s.pick(-1); const f = frame(), w = s.canvas.clientWidth, h = s.canvas.clientHeight; if (f && f.handles.some(q => s.X(q.at[0]) < 8 || s.X(q.at[0]) > w - 8 || s.Y(q.at[1]) < 8 || s.Y(q.at[1]) > h - 8)) s.fit(); },
          hint: () => { const z = s.shape(); return z ? (z.corners ? "Drag it to move it, the round handle to turn it, a square one to stretch it." : "Drag it to move it, or a handle to change its size.") : s.kind === "zones" ? (s.now.zones.length ? "Click an area. The container stays as it is." : "Add an area first: round, drawn or painted.") : "Finish the " + s.noun + " first, then it can be moved, turned and stretched."; },
          cursor(p, reach) { const h = handleAt(p, reach), d = h && h.dir; return !h ? (under(p) === null ? "default" : "move") : h.what === "turn" ? "grab" : !d[0] ? "ns-resize" : !d[1] ? "ew-resize" : d[0] === d[1] ? "nesw-resize" : "nwse-resize"; },
          click(p) { const hit = under(p); if (hit === null && s.layer >= 0) s.pickLayer(-1, true); },
          down(p, e, reach) {
            const h = handleAt(p, reach), hit = h ? s.layer : under(p); if (!h && hit === null) return null; if (hit !== s.layer) s.pickLayer(hit); const z = s.shape(); if (!z) return null;
            const base = JSON.parse(JSON.stringify(s.now)), box = B.boxOf(s.ends(z)), middle = B.balance(z), flat = !!z.corners, dir = h && h.dir;
            const drag = h && h.what === "turn" ? q => {       // eases into every 15 degrees; otherwise whole ones
              const a = v => Math.atan2(v[1] - middle[1], v[0] - middle[0]) * 180 / Math.PI, free = a(q) - a(p), near = Math.round(free / 15) * 15, d = s.prefs.straight && Math.abs(free - near) < 3 ? near : s.snapStep() ? Math.round(free) : +free.toFixed(1); turned = ((d + 540) % 360) - 180; turnMiddle = middle; s.preview(s.reshape(base, v => B.turnZone(v, d, middle)));
            } : h ? q => {                                     // a side stretches one way, a corner keeps the proportions, and a round area stays round
              const g = s.snapStep(), least = Math.max(g, 4 / s.scale), from = [0, 1].map(k => !flat || !dir[k] ? box.middle[k] : dir[k] > 0 ? box.min[k] : box.max[k]);
              const want = [0, 1].map(k => { if (!dir[k]) return null; const edge = dir[k] > 0 ? box.max[k] : box.min[k], to = edge + q[k] - p[k], at = g ? Math.round(to / g) * g : to, old = Math.abs(edge - from[k]); return old > 0 ? Math.max((at - from[k]) * dir[k], flat ? least : least / 2) / old : null; }), most = want.filter(v => v !== null).sort((x, y) => Math.abs(y - 1) - Math.abs(x - 1))[0];
              if (most !== undefined) { const by = flat && !(dir[0] && dir[1]) ? want.map(v => v === null ? 1 : v) : [most, most]; s.preview(s.reshape(base, v => B.stretchZone(v, by, from), true)); }
            } : q => { const lo = box.min, to = B.snap([lo[0] + q[0] - p[0], lo[1] + q[1] - p[1]], { step: s.snapStep() }).at; s.preview(s.reshape(base, v => B.moveZone(v, to[0] - lo[0], to[1] - lo[1]))); };
            return { drag, drop() { turned = null; s.commit(); }, cancel() { turned = null; } };
          },
          key(key, move) { if (move && s.shape()) { s.preview(s.reshape(s.now, z => B.moveZone(z, move[0], move[1]))); s.commit(); return true; } },
          paint(ctx, pen) {
            const f = frame(); if (!f) return; const x0 = pen.X(f.lo[0]), y0 = pen.Y(f.hi[1]), top = f.handles.find(q => q.what === "turn"); ctx.strokeStyle = C("mark"); ctx.lineWidth = 1; ctx.setLineDash([5, 4]); ctx.strokeRect(x0, y0, pen.X(f.hi[0]) - x0, pen.Y(f.lo[1]) - y0); ctx.setLineDash([]); if (top) { ctx.beginPath(); ctx.moveTo(pen.X(top.at[0]), y0); ctx.lineTo(pen.X(top.at[0]), pen.Y(top.at[1])); ctx.stroke(); }
            f.handles.forEach(q => { if (q.what === "turn") return pen.dot(q.at, 7, C("mark")); ctx.fillStyle = C("mark"); ctx.strokeStyle = C("paper"); ctx.lineWidth = 1.5; ctx.beginPath(); ctx.rect(pen.X(q.at[0]) - 4.5, pen.Y(q.at[1]) - 4.5, 9, 9); ctx.fill(); ctx.stroke(); });
            ctx.font = "600 13px system-ui, sans-serif"; if (turned !== null) pen.text(turned + "\u00b0", pen.X(turnMiddle[0]), pen.Y(turnMiddle[1]) + 5, C("ink")); if (s.shape().corners) pen.text(s.say(f.box.size[0]) + " by " + s.say(f.box.size[1]), pen.X(f.box.middle[0]), pen.Y(f.lo[1]) + 20, C("ink"));
          },
          mount(box) {
            words = ui.make("div", "Finish a shape or choose an area first."); words.className = "studio-soft"; spin = ui.make("div"); box.append(words, spin); const one = ui.line(spin), two = ui.line(spin), three = ui.line(box), four = ui.line(box), name = (b, t) => b.setAttribute("aria-label", t);
            name(ui.button(one, "boardTurnLeft", "\u21ba 90\u00b0", () => s.turn(90), "A quarter turn to the left"), "Turn a quarter to the left"); name(ui.button(one, "boardTurnRight", "\u21bb 90\u00b0", () => s.turn(-90), "A quarter turn to the right"), "Turn a quarter to the right"); name(ui.button(one, "boardFlipAcross", "Mirror \u2194", () => s.mirror(0), "Left becomes right"), "Mirror left to right"); name(ui.button(one, "boardFlipUp", "Mirror \u2195", () => s.mirror(1), "Top becomes bottom"), "Mirror top to bottom");
            byDegrees = ui.number(two, "boardTurnBy", "Turn by (degrees)", null, "To the left. With a minus, to the right"); byDegrees.style.width = "64px"; byDegrees.value = "15"; const go = () => { const d = parseFloat(byDegrees.value); if (Number.isFinite(d) && d % 360) s.turn(d); }; ui.button(two, "boardTurnGo", "Turn", go); byDegrees.addEventListener("keydown", e => { if (e.key === "Enter") go(); });
            flat = ui.button(two, "boardLevel", "Lay it flat", () => { const z = s.shape(); if (z && z.corners) s.turn(B.levelBy(z.corners)); }, "Turns it until its longest side is level. Good for a shape from a photo");
            copyGo = ui.button(three, "boardCopy", "Copy", s.copy, "Ctrl + C. A border can be pasted as an area or as a unit, and the other way round"); pasteGo = ui.button(three, "boardPaste", "Paste", s.paste, "Ctrl + V"); ui.tick(four, "boardAlong", "Areas to keep free move and turn with it", s.prefs.along, on => { s.prefs.along = on; }); along = four;
          },
          look() { const z = s.shape(); ui.show(words, !z); ui.show(spin, !!z && !!z.corners); ui.show(along, !!z && s.layer < 0 && s.now.zones.length > 0); copyGo.disabled = !z; pasteGo.disabled = !s.clip; },
          menu({ shape: z }) {
            return [...(z && z.corners ? [{ label: "Turn a quarter to the left", run: () => s.turn(90) }, { label: "Turn a quarter to the right", run: () => s.turn(-90) }, { label: "Mirror left to right", run: () => s.mirror(0) }, { label: "Mirror top to bottom", run: () => s.mirror(1) }, s.tool !== "whole" && { label: "Move, turn and stretch by hand", run: () => s.choose("whole") }] : []), "-", z && { label: "Copy", keys: "Ctrl + C", run: s.copy }, s.clip && { label: "Paste", keys: "Ctrl + V", run: s.paste }].filter((x, i, all) => x && (x !== "-" || i > 0 && all.slice(i + 1).some(Boolean)));
          }
        };
      });

      // Lasso: some corners and areas, not all of them. A name like "b:3" is corner 3 of the border or unit, "2:3" corner 3 of area 2,
      // "2:" a round area.
      part("tools", "lasso", "Lasso", { order: 20, letter: "l", title: "Draw a loop round corners and areas to choose them", icon: "M7.700 14.300C5 13.300 3.500 11.600 3.500 9.500 3.500 6.400 7 4 12 4s8.500 2.400 8.500 5.500S17 15 12 15c-1.600 0-3-.200-4.300-.700M7.700 14.300a1.900 1.900 0 1 0-1.500 2.900c1.200.300 1.600 1.400.800 3.300" }, s => {
        const { board: B, ui } = s; let chosen = new Set(), loop = null, mark = "", says, row;
        const all = () => { const out = []; if (s.kind !== "zones") s.now.points.forEach((p, i) => out.push(["b:" + i, p])); s.now.zones.forEach((z, k) => z.corners ? z.corners.forEach((p, i) => out.push([k + ":" + i, p])) : out.push([k + ":", z.at])); return out; }, same = () => mark === JSON.stringify(s.now);
        const choose_ = names => { chosen = new Set(names); mark = JSON.stringify(s.now); s.look(); }, picked = () => all().filter(x => chosen.has(x[0])), near = (p, reach) => all().map(x => [far(x[1], p), x[0]]).filter(x => x[0] <= reach).sort((a, b) => a[0] - b[0]).map(x => x[1])[0];
        const moved = (base, d) => { const go = (name, p) => chosen.has(name) ? [six(p[0] + d[0]), six(p[1] + d[1])] : p; return Object.assign({}, base, { points: base.points.map((p, i) => go("b:" + i, p)), zones: base.zones.map((z, k) => z.corners ? Object.assign({}, z, { corners: z.corners.map((p, i) => go(k + ":" + i, p)) }) : { at: go(k + ":", z.at), r: z.r }) }); };
        const keepIt = () => { mark = JSON.stringify(s.now); s.commit(); };
        function remove() {
          if (!chosen.size) return; const points = s.now.points.filter((p, i) => !chosen.has("b:" + i)); if (s.now.closed && points.length < 3) return s.tell("A " + s.noun + " needs three corners or more, so not all of these can go."); const gone = chosen; chosen = new Set();
          s.change({ points, zones: s.now.zones.map((z, k) => z.corners ? Object.assign({}, z, { corners: z.corners.filter((p, i) => !gone.has(k + ":" + i)) }) : gone.has(k + ":") ? null : z).filter(z => z && (!z.corners || z.corners.length > 2)) });
        }
        return {
          leave() { chosen = new Set(); loop = null; },
          hint: () => chosen.size ? "Drag one of the chosen corners to move them all. Arrow keys work too, and Delete removes them." : "Hold and draw a loop round the corners you want. A click on a corner adds it or takes it out.",
          cursor: (p, reach) => { const n = near(p, reach); return n && chosen.has(n) ? "move" : "crosshair"; },
          down(p, e, reach) {
            const hit = near(p, reach);
            if (hit && chosen.has(hit)) { const base = s.now, from = all().find(x => x[0] === hit)[1]; return { drag(q) { const to = B.snap(q, { step: s.snapStep() }).at; const next = moved(base, minus(to, from)); mark = JSON.stringify(next); s.preview(next); }, drop: keepIt, cancel() { mark = JSON.stringify(base); } }; }
            loop = [p]; return { drag(q) { if (far(loop[loop.length - 1], q) * s.scale > 3) { loop.push(q); s.paint(); } }, drop(q, ev) { const inside = loop.length > 2 ? all().filter(x => B.inZone(x[1], { corners: loop })).map(x => x[0]) : []; loop = null; choose_(ev.shiftKey ? [...chosen, ...inside] : inside); }, cancel() { loop = null; } };
          },
          click(p, reach, e) { loop = null; const hit = near(p, reach); if (!hit) return choose_([]); const next = new Set(chosen); if (!next.delete(hit)) next.add(hit); choose_(next); },
          key(key, move) { if (!chosen.size) return; if (move) { s.preview(moved(s.now, move)); keepIt(); return true; } if (key === "delete" || key === "backspace") { remove(); return true; } },
          paint(ctx, pen) { if (loop) { pen.path(loop, true); ctx.fillStyle = C("mark", 0.10); ctx.fill(); ctx.strokeStyle = C("mark"); ctx.lineWidth = 1.5; ctx.setLineDash([5, 4]); ctx.stroke(); ctx.setLineDash([]); } all().forEach(([name, p]) => pen.dot(p, chosen.has(name) ? 7 : 4, chosen.has(name) ? C("mark") : C("ink"))); },
          mount(box) { says = ui.make("div"); says.id = "boardLassoSays"; box.append(says); row = ui.line(box); ui.button(row, "boardLassoAll", "Choose the others", () => choose_(all().map(x => x[0]).filter(n => !chosen.has(n))), "What was not chosen is chosen, and the other way round"); ui.button(row, "boardLassoNone", "Choose nothing", () => choose_([])); ui.button(row, "boardLassoDrop", "Remove them", remove, "Delete"); },
          look() { if (!same() && !s.busy) chosen = new Set(); const areas = [...chosen].filter(n => n.endsWith(":")).length, corners = chosen.size - areas; says.textContent = chosen.size ? [corners && s.many(corners, "corner"), areas && s.many(areas, "round area")].filter(Boolean).join(" and ") + " chosen." : "Nothing is chosen."; row.lastChild.disabled = row.children[1].disabled = !chosen.size; }
        };
      });

      // Pen: corner after corner, and every corner can be moved.
      part("tools", "corners", "Pen", { order: 30, letter: "p", title: "Click corner after corner. Drag one to move it", icon: "M12 3l5 9-3.500 6h-3L7 12zM12 3v8M9 21h6M12 11.500a.800.800 0 1 0 .010 0" }, s => {
        const { board: B, ui } = s; let which, places, next, cx, cy, long, turn, add;
        const open_ = () => !s.done() && !s.round() && !s.idle(), name = () => s.kind === "zones" ? "area" : s.noun, same = (a, b) => far(a, b) < 1e-6;
        function along() { const v = s.points(), i = s.picked; if (!s.done() && (i < 0 || i === v.length - 1)) return; const l = parseFloat(long.value) * s.per, d = parseFloat(turn.value); if (i >= 0 && l > 0 && Number.isFinite(d)) s.moveTo((i + 1) % v.length, B.toward(v[i], l, d)); else s.look(); }
        return {
          begins: ["border", "unit"], dots: true, lengths: true, menuOrder: 10,
          enter() { if (s.kind === "zones" && s.layer < 0) s.newArea(); },
          hint: () => { const v = s.points(); return s.idle() ? (s.now.zones.length ? "Click an area to change it, or drag it. Press \"Pen\" once more to draw another." : "Press \"Pen\" once more to draw an area.") : s.round() ? "Drag it to move it, or its edge to change its size." : open_() ? (v.length > 2 ? "Click the first corner to close the " + name() + "." : v.length ? "Click the next corner." : "Click where the first corner goes, or take one of the ready-made shapes.") : "Drag a corner to move it. Click a side to add a corner. Drag the background to look around."; },
          down(p, e, reach) {
            const v = s.points(), i = B.nearest(v, p, reach), z = s.round(), base = s.now;
            if (i >= 0) return { drag(q) { const w = s.points(), prev = w[i - 1] || (s.done() ? w[w.length - 1] : null), after = w[i + 1] || (s.done() ? w[0] : null); let t = s.snap(q, prev); if (!t.line && after) { const u = s.snap(q, after); if (u.line) t = u; } const list = v.map((c, j) => j === i ? t.at : c); s.pick(i); s.preview(s.layer >= 0 ? Object.assign({}, base, { zones: base.zones.map((o, k) => k === s.layer ? Object.assign({}, o, { corners: list }) : o) }) : Object.assign({}, base, { points: list })); }, drop() { s.set(s.points(), s.done(), i); } };
            const put = o => s.preview(Object.assign({}, base, { zones: base.zones.map((y, k) => k === s.layer ? o : y) })), half = r => { const g = s.snapStep() / 2; return six(Math.max(g || 1e-6, g ? Math.round(r / g) * g : r)); };
            if (z && Math.abs(far(p, z.at) - z.r) < Math.min(reach, z.r / 2)) return { drag(q) { put({ at: z.at, r: half(far(q, z.at)) }); }, drop: s.commit };
            const hit = s.fresh || open_() ? -1 : s.zoneAt(p); if (hit < 0) return null; const was = base.zones[hit], first = was.corners ? was.corners[0] : was.at;
            return { drag(q) { if (s.layer !== hit) s.pickLayer(hit); const to = B.snap([first[0] + q[0] - p[0], first[1] + q[1] - p[1]], { step: s.snapStep() }).at; put(B.moveZone(was, to[0] - first[0], to[1] - first[1])); }, drop: s.commit };
          },
          click(p, reach) {
            const v = s.points(), i = B.nearest(v, p, reach); if (i >= 0) { if (open_() && i === 0 && v.length > 2) s.set(v, true, -1); else s.pick(i); return; }
            if (s.idle()) { const hit = s.zoneAt(p); if (hit >= 0) s.pickLayer(hit); return; }
            if (open_()) { const t = s.snap(p, v[v.length - 1] || null); if (v.length > 2 && same(t.at, v[0])) s.set(v, true, -1); else if (!v.some(q => same(q, t.at))) s.set(v.concat([t.at]), false, v.length); return; }
            const near = s.round() ? null : B.nearestSide(v, p, reach);
            if (!near) {                                       // another part of the drawing, or nothing
              const hit = s.zoneAt(p); if (hit >= 0) return s.pickLayer(hit); const b = s.now, c = s.layer >= 0 && b.closed ? B.nearest(b.points, p, reach) : -1;
              if (c >= 0 || s.layer >= 0 && b.closed && B.nearestSide(b.points, p, reach)) { s.pickLayer(-1); s.pick(c); } else if (s.layer >= 0) s.pickLayer(-1, true); else s.pick(-1); return;
            }
            const a = v[near.side], b = v[(near.side + 1) % v.length], g = B.snap(near.at, { step: s.snapStep() }).at, on = B.nearestSide([a, b], g, 1e-6, true) && [a, b].every(q => far(q, g) > 1e-9);      // on a level or upright side a new corner still sits on the grid
            s.set(v.slice(0, near.side + 1).concat([(on ? g : near.at).map(six)], v.slice(near.side + 1)), true, near.side + 1);
          },
          paint(ctx, pen) {                                    // the side that a click would make
            const v = s.points(); if (!open_() || !s.at || !v.length || s.busy) return; const a = v[v.length - 1], close = v.length > 2 && B.nearest(v.slice(0, 1), s.at, 13 / s.scale) === 0, t = close ? { at: v[0], line: null } : s.snap(s.at, a);
            ctx.setLineDash([5, 4]); pen.path([a, t.at]); ctx.strokeStyle = t.line ? C("leaf") : C("grid"); ctx.lineWidth = 1.5; ctx.stroke(); ctx.setLineDash([]); pen.dot(t.at, 3.5, C("ink")); pen.measure(a, t.at, C("ink"));
          },
          mount(box) {
            which = ui.make("div"); which.className = "studio-soft"; box.append(which); places = ui.line(box); next = ui.line(box); const to = k => v => { const i = s.picked; if (i >= 0) { const p = s.points()[i].slice(); p[k] = v; s.moveTo(i, p); } };
            cx = ui.number(places, "boardX", "Across", to(0), "From the left"); cy = ui.number(places, "boardY", "Up", to(1), "From the bottom"); ui.button(places, "boardDrop", "Remove", s.removeCorner, "Delete");
            long = ui.number(next, "boardLong", "To the next: length", along); turn = ui.number(next, "boardTurn", "direction", null, "In degrees: 0 is to the right, 90 is up, 180 to the left, 270 down"); turn.addEventListener("change", along);
            add = ui.button(next, "boardAdd", "Add corner", () => { const l = parseFloat(long.value) * s.per, d = parseFloat(turn.value); if (!(l > 0)) { long.focus(); return; } const v = s.points(), base = v.length ? v[v.length - 1] : [0, 0], q = B.toward(base, l, Number.isFinite(d) ? d : 0); if (v.length > 2 && same(q, v[0])) s.set(v, true, -1); else s.set((v.length ? v : [[0, 0]]).concat([q]), false, -1); s.fit(); long.focus(); });
          },
          look(quick) {
            const v = s.points(), i = s.picked, open = open_(), off = s.idle() || !!s.round(); which.textContent = off ? (s.round() ? "A round area has no corners." : "No area is chosen.") : i >= 0 ? "Corner " + (i + 1) + " of " + v.length : open ? (v.length ? "Type the next one, or click it" : "Type how far the first side goes, or click") : "Click a corner to change it, or a side to add one"; ui.show(places, i >= 0);
            if (i >= 0) { ui.fill(cx, s.typed(v[i][0]), quick); ui.fill(cy, s.typed(v[i][1]), quick); } const last = open && (i < 0 || i === v.length - 1), to = i >= 0 && !last ? B.bearing(v[i], v[(i + 1) % v.length]) : null; ui.show(next, !off && (i >= 0 || open)); ui.show(add, last); if (to) { ui.fill(long, s.typed(to.length), quick); ui.fill(turn, String(+to.degrees.toFixed(3)), quick); } else if (!quick && document.activeElement !== turn) long.value = "";
          },
          menu({ p, side, shape: z, reach }) {
            const level = side && z.corners.length > 2 ? B.bearing(z.corners[side.side], z.corners[(side.side + 1) % z.corners.length]).degrees % 180 : 0;
            return [s.picked >= 0 && { label: "Remove this corner", keys: "Delete", run: s.removeCorner }, side && { label: "Add a corner here", run: () => { const v = z.corners; s.choose("corners"); s.set(v.slice(0, side.side + 1).concat([side.at.map(six)], v.slice(side.side + 1)), true, side.side + 1); } }, side && { label: "Lay this side level", off: Math.min(level, 180 - level) < 1e-6, run: () => s.turn(level > 90 ? 180 - level : -level) }].filter(Boolean);
          }
        };
      });

      // Freehand: the whole shape in one go.
      part("tools", "hand", "Freehand", { order: 40, letter: "f", title: "Hold and draw the whole shape in one go", icon: "M4 18c1.500-7 4.500-10 6-8.500S7.500 16 10 16.500s3.500-6 5.500-5.500-.500 5 1.500 5.500 2.500-1 3-2" }, s => {
        const { board: B } = s; let stroke = null;
        return {
          hint: () => "Hold and draw the " + (s.kind === "zones" ? "area" : s.noun) + " in one go." + (s.points().length ? " It takes the place of the one you have." : ""),
          down(p) {
            stroke = [p]; return { at_once: true, drag(q) { if (far(stroke[stroke.length - 1], q) * s.scale > 2.5) { stroke.push(q); s.paint(); } }, cancel() { stroke = null; }, drop() {
              const q = B.simplify(B.tidy(stroke), 2.5 / s.scale); stroke = null; if (q.length < 3 || Math.abs(B.areaOf(q)) * s.scale * s.scale <= 60) return s.tell("Hold the button down and go all the way round.");
              const corners = q.map(v => v.map(six)); if (s.round()) s.pickLayer(-1, true); s.set(corners, true, -1); s.choose("corners");
            } };
          },
          paint(ctx, pen) { if (stroke) { pen.path(stroke); ctx.strokeStyle = C("mark"); ctx.lineWidth = 2; ctx.stroke(); } }
        };
      });

      // Ready-made shapes, with what you drew last and the container you have.
      part("tools", "shapes", "Shapes", { order: 50, letter: "s", title: "Take a ready-made shape", icon: "M4 4h9v9H4zM16.500 9a5.500 5.500 0 1 1-6 6.500" }, s => {
        const { board: B, ui } = s; let box_, count = "";
        const tile = (id, name, corners, act, title) => { const b = ui.make("button", undefined, "width:92px;padding:6px 4px;display:flex;flex-direction:column;align-items:center;gap:3px;font-weight:400;"); b.id = id; if (title) b.title = title; b.append(picture(corners, 40), ui.make("span", name)); b.addEventListener("click", act); return b; };
        function take(make) {
          const area = s.kind === "zones", b = s.done() && s.points().length > 2 && B.boxOf(s.points()), all = s.whole(), size = b && b.size.every(v => v > 0) ? b.size : area ? all.size.map(v => v / 4) : s.usual, made = make(size[0], size[1]), own = B.boxOf(made), at = b ? b.min : area ? [0, 1].map(k => all.middle[k] - own.size[k] / 2) : [0, 0];
          if (s.round()) s.pickLayer(-1, true); s.set(made.map(p => [six(p[0] - own.min[0] + at[0]), six(p[1] - own.min[1] + at[1])]), true, -1); s.choose("whole"); if (!area) s.fit();
        }
        return {
          hint: () => (s.kind === "zones" ? "Take a shape for an area to keep free." : "Take a shape to start from.") + (s.done() && s.points().length ? " It takes the size and the place of the one you have." : ""),
          mount(box) { box_ = ui.line(box); },
          look() {
            const own = s.place && !s.forUnit && s.kind === "border" ? s.place.corners || B.STARTS.find(q => q.id === "oval").make(2 * s.place.circle, 2 * s.place.circle) : null, key = s.kind + !!own; if (key === count) return; count = key;
            box_.replaceChildren(...(s.old && s.kind !== "zones" ? [tile("boardLast", "Last drawing", s.old.points, () => { s.change({ points: s.old.points, closed: true, fixed: false, zones: s.old.zones }); s.choose("whole"); s.fit(); }, "What you drew last time")] : []),
              ...(own ? [tile("boardStart-own", "Container now", own, () => { s.change({ points: own.map(p => p.slice()), closed: true, fixed: false }); s.choose("whole"); s.fit(); }, "The container you have, as corners you can move")] : []), ...B.STARTS.map(q => tile("boardStart-" + q.id, q.name, q.make(80, 60), () => take(q.make))));
          }
        };
      });

      // Formula: the outline from a rule, in the formula language of the engine. It never runs as code.
      const rule = { text: "" };                               // stays as it was while the page is open
      part("tools", "formula", "Formula", { order: 55, letter: "m", title: "An outline from a formula: a flower, a gear, an egg", icon: "M3 17c2 3 4 1 5-4s3-8 5-5M12 14l6 6M18 14l-6 6" }, s => {
        const { board: B, ui } = s; let text, says, tiles, wide; const shape = (t, across, most) => { const p = s.kernel.parseExpr(t); if (!p.ok) return { ok: false, message: p.message }; const strange = (p.names || []).filter(n => !["a", "pi", "tau", "phi", "e"].includes(n)); if (strange.length) return { ok: false, message: "It knows a, the direction, and not " + strange.join(", ") + "." };
          const f = s.kernel.compileExpr(p.tree), o = B.outlineBy(a => f({ a, pi: Math.PI, tau: 2 * Math.PI, phi: (1 + Math.sqrt(5)) / 2, e: Math.E }), across, most); return o.ok ? o : { ok: false, message: "At " + Math.round(o.at * 180 / Math.PI) + " degrees it gives no length above 0." }; };
        function take() {
          const all = s.whole(), area = s.kind === "zones", b = s.done() && s.points().length > 2 && B.boxOf(s.points()), size = parseFloat(wide.value) * s.per, o = shape(rule.text, size > 0 ? size : 100, s.forUnit ? 64 : 400); if (!o.ok) { says.textContent = o.message; return; } const own = B.boxOf(o.corners), at = b ? b.min : area ? [0, 1].map(k => all.middle[k] - own.size[k] / 2) : [0, 0];
          says.textContent = s.many(o.corners.length, "corner") + "."; if (s.round()) s.pickLayer(-1, true); s.set(o.corners.map(p => [six(p[0] + at[0]), six(p[1] + at[1])]), true, -1); if (!area) s.fit();
        }
        return {
          hint: () => "Say how far the edge is from the middle, for every direction a. Only the shape counts; the size stands below.",
          mount(box) {
            tiles = ui.line(box); B.OUTLINES.forEach(q => { const o = shape(q.text, 80, 200), b = ui.make("button", undefined, "width:92px;padding:6px 4px;display:flex;flex-direction:column;align-items:center;gap:3px;font-weight:400;"); b.id = "boardRule-" + q.id; b.append(picture(o.corners, 40), ui.make("span", q.name)); b.addEventListener("click", () => { rule.text = text.value = q.text; take(); }); tiles.append(b); });
            const l = ui.make("label", "Distance for the direction a"); l.htmlFor = "boardRule"; text = ui.make("input", undefined, "width:100%;box-sizing:border-box;font-family:ui-monospace,monospace;"); text.id = "boardRule"; text.spellcheck = false; text.value = rule.text; text.placeholder = "1 + 0.15 * cos(6 * a)"; text.addEventListener("input", () => { rule.text = text.value; }); text.addEventListener("change", take); box.append(l, text);
            const row = ui.line(box); wide = ui.number(row, "boardRuleWide", "Across" + s.label, null, "How wide the shape becomes"); wide.style.width = "90px"; ui.button(row, "boardRuleGo", "Draw it", take); says = ui.make("div"); says.className = "studio-soft"; says.id = "boardRuleSays"; says.setAttribute("role", "status"); box.append(says);
          },
          look() { const b = s.done() && s.points().length > 2 ? B.boxOf(s.points()).size[0] : s.kind === "zones" ? s.whole().size[0] / 4 : s.usual[0]; ui.fill(wide, s.typed(b), true); }
        };
      });

      // Brush: paints areas to keep free. For a border or a unit it adds to the shape or cuts from it.
      const brush = { size: 0, tip: "round", off: false };     // stays as it was while the page is open
      part("tools", "brush", "Brush", { order: 60, letter: "b", title: "Paint areas to keep free, or add to a shape and cut from it", icon: "M14 4.500l5.500 5.500-7.500 6-4-4zM8.500 12.500c-2.800 0-4 1.700-4 3.800S3.300 19.500 2.500 19.500c4.500 1.200 9 .300 9-4" }, s => {
        const { board: B, ui } = s; let stroke = null, other = false, on, off, size, slide, tips, start = null; const most = () => Math.max(...s.whole().size), wide = () => brush.size > 0 && brush.size < 2 * most() ? brush.size : six(most() / 10), away = () => brush.off !== other;
        const setSize = v => { brush.size = six(Math.max(most() / 500, Math.min(2 * most(), v))); s.look(); };
        function done() {
          const pieces = B.sweep(stroke, wide(), brush.tip), rub = away(), now = s.now; stroke = null; other = false;
          try {
            if (s.kind === "zones") { const list = B.paintZones(now.zones, pieces, rub); if (list === now.zones) s.tell("There is nothing to rub out here."); else s.setZones(list, -1); return; }
            if (rub && !now.closed) return s.tell("There is no closed " + s.noun + " to cut from yet."); const got = B.paintShape(now.closed ? now.points : [], pieces, rub); if (!got) return s.tell("That would take all of it away.");
            s.change({ points: got.corners, closed: true, fixed: false, zones: s.forUnit ? now.zones : now.zones.concat(got.holes.map(corners => ({ corners }))) });
            const hole = got.holes.length > 0, says = [hole && (s.forUnit ? "A unit cannot have an opening, so it is filled." : "The opening inside is kept free as an area."), got.lost > 0 && "What is not joined to the largest piece is left out."].filter(Boolean); if (says.length) s.tell(says.join(" "));
          } catch (e) { if (e.code !== "JOIN") throw e; s.tell("This stroke could not be joined to the rest. Paint it once more, a little beside it."); }
        }
        return {
          stays: true, pointer: "none", leave() { stroke = null; other = false; },
          hint: () => (s.kind === "zones" ? (brush.off ? "Hold and rub out what is kept free." : "Hold and paint what is to stay free.") : brush.off ? "Hold and cut from the " + s.noun + "." : "Hold and add to the " + s.noun + ".") + " Shift paints straight, Alt does the opposite, [ and ] change the size.",
          down(p, e) {
            stroke = [p]; start = B.snap(p, { step: s.snapStep() }).at; other = e.altKey;
            return { at_once: true, drag(q, ev) { if (ev.shiftKey) { const t = s.snap(q, start); stroke = [start, t.at]; } else if (far(stroke[stroke.length - 1], q) * s.scale > 2) stroke.push(q); s.paint(); }, drop: done, cancel() { stroke = null; other = false; } };
          },
          key(key) { if (key === "[" || key === "]") { setSize(wide() * (key === "[" ? 1 / 1.2 : 1.2)); return true; } if (key === "x") { brush.off = !brush.off; s.look(); return true; } },
          paint(ctx, pen) {
            const color = away() ? "mark" : s.kind === "zones" ? "keep" : "best"; if (stroke) { ctx.fillStyle = C(color, 0.35); ctx.beginPath(); B.sweep(stroke, wide(), brush.tip).forEach(v => { v.forEach((p, i) => i ? ctx.lineTo(pen.X(p[0]), pen.Y(p[1])) : ctx.moveTo(pen.X(p[0]), pen.Y(p[1]))); ctx.closePath(); }); ctx.fill("nonzero"); }
            if (s.at) { pen.path(B.sweep([s.at], wide(), brush.tip)[0], true); ctx.strokeStyle = C(color); ctx.lineWidth = 1.5; ctx.stroke(); }
          },
          mount(box) {
            const one = ui.line(box), two = ui.line(box), three = ui.line(box); one.setAttribute("role", "group"); one.setAttribute("aria-label", "What the brush does"); on = ui.button(one, "boardBrushOn", "Keep free", () => { brush.off = false; s.look(); }); off = ui.button(one, "boardBrushOff", "Rub out", () => { brush.off = true; s.look(); }, "X changes between the two");
            size = ui.number(two, "boardBrushSize", "Size", v => v > 0 ? setSize(v) : s.look(), "How wide the brush paints"); ui.titled(size.previousSibling, "Size"); slide = ui.make("input", undefined, "flex:1 1 90px;width:90px;"); slide.type = "range"; slide.min = "0"; slide.max = "1"; slide.step = "0.01"; slide.id = "boardBrushSlide"; slide.setAttribute("aria-label", "Size of the brush"); slide.addEventListener("input", () => setSize(most() / 100 * Math.pow(100, parseFloat(slide.value)))); two.append(slide);
            tips = [["round", "Round tip"], ["square", "Square tip"]].map(([id, name]) => [id, ui.button(three, "boardBrush-" + id, name, () => { brush.tip = id; s.look(); })]);
          },
          look(quick) { const z = s.kind === "zones"; on.textContent = z ? "Keep free" : "Add"; off.textContent = z ? "Rub out" : "Cut away"; [[on, !brush.off], [off, brush.off], ...tips.map(([id, b]) => [b, brush.tip === id])].forEach(([b, yes]) => b.setAttribute("aria-pressed", String(yes))); ui.fill(size, s.typed(wide()), quick); if (document.activeElement !== slide) slide.value = String(Math.log(wide() / most() * 100) / Math.log(100)); }
        };
      });

      // A round area: a bolt hole, a knot, a stain.
      part("tools", "round", "Round area", { order: 70, letter: "o", kinds: ["border", "zones"], title: "Units stay out of it: a bolt hole, a knot, a stain", icon: "M12 4a8 8 0 1 0 .010 0M6.500 17.500l11-11M4.800 13.500l8.700-8.700M10.500 19.200l8.700-8.700" }, s => {
        const { board: B } = s; let ring = null; const small = () => six(Math.max(s.snapStep() || 1e-6, Math.min(...s.whole().size) / 20)), add = (at, r) => { ring = null; s.setZones(s.now.zones.concat([{ at, r }]), s.now.zones.length); s.choose("whole"); };
        return {
          begins: ["zones"], menuOrder: 40, hint: () => "Hold at the middle and drag outward. A click makes a small one; its size can be typed.",
          down(p) { const at = B.snap(p, { step: s.snapStep() }).at; ring = { at, r: 0 }; return { drag(q) { const g = s.snapStep() / 2, r = far(q, at); ring.r = six(Math.max(g || 1e-6, g ? Math.round(r / g) * g : r)); s.paint(); }, drop() { add(at, ring.r || small()); }, cancel() { ring = null; } }; },
          click(p) { add(B.snap(p, { step: s.snapStep() }).at, small()); },
          paint(ctx, pen) { if (ring && ring.r > 0) { pen.drawZone(ring, true); ctx.font = "600 12px system-ui, sans-serif"; pen.text(s.say(2 * ring.r) + " across", pen.X(ring.at[0]), pen.Y(ring.at[1]) - 9, C("ink")); } },
          menu: ({ p }) => p && s.layer < 0 && (s.now.fixed || s.now.closed) ? [{ label: "Keep a round area free here", run: () => { s.setZones(s.now.zones.concat([{ at: B.snap(p, { step: s.snapStep() }).at, r: small() }]), s.now.zones.length); s.choose("whole"); } }] : []
        };
      });

      // A picture under the drawing, and the edge of a shape in it.
      part("tools", "picture", "Picture", { order: 80, letter: "i", title: "Trace a shape in a photo or a scan", icon: "M3 5h18v14H3zM3 16l5-5 4 4 3-3 6 6M15.500 8.500a1.200 1.200 0 1 0 .010 0" }, s => {
        const { board: B, ui } = s; let shot = null, mode = "find", spots = [], openings = [], lastFind = null, modes = {}, fileRow, picRow, toneRow, fadeRow, tone, fade, distRow, distance, holesRow, holesGo, file;
        const box = () => { const w = shot.width, h = w * shot.image.height / shot.image.width; return { x: shot.x - w / 2, y: shot.y - h / 2, w, h }; };
        function take(img) {
          const k = Math.min(1, 1600 / Math.max(img.width, img.height)), c = document.createElement("canvas"); c.width = Math.max(1, Math.round(img.width * k)); c.height = Math.max(1, Math.round(img.height * k)); c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
          const b = s.whole(), width = Math.max(b.size[0], b.size[1] * c.width / c.height); shot = { image: c, x: b.middle[0], y: b.middle[1], width }; mode = "find"; s.fit(); s.look();
        }
        function find(p) {
          const b = box(), k = shot.image.width / b.w, got = B.shapeAt(shot.image.getContext("2d").getImageData(0, 0, shot.image.width, shot.image.height), (p[0] - b.x) * k, (b.y + b.h - p[1]) * k, parseFloat(tone.value)); if (!got) return s.tell("Click inside the picture.");
          lastFind = p; let slack = 1.3, q = B.simplify(got.points, slack); while (q.length > 400) { slack *= 1.5; q = B.simplify(got.points, slack); } if (q.length < 3 || got.dots < 12) return s.tell("There is no shape there, only a dot. Click on another part, or let more colours count.");
          const onBoard = list => list.map(v => [six(b.x + v[0] / k), six(b.y + b.h - v[1] / k)]); if (s.round()) s.pickLayer(-1, true); openings = s.kind === "border" ? got.holes.map(h => ({ corners: onBoard(B.simplify(h.points, slack)) })).filter(z => !B.zoneProblems(z).length) : [];
          s.set(onBoard(q), true, -1); s.tell(got.atEdge ? "This shape runs to the edge of the picture. If that is the background, click on the shape itself." : "Found. If it took in too much or too little, move the slider for colours.");
        }
        return {
          stays: true, extent: () => { if (!shot) return []; const b = box(); return [[b.x, b.y], [b.x + b.w, b.y + b.h]]; },
          leave() { spots = []; },
          hint: () => !shot ? "Choose a picture at the side. It stays on this device." : { find: "Click on the shape in the picture.", scale: spots.length === 2 ? "Type the distance between the two points." : spots.length ? "Click the second point." : "Click two points whose distance you know.", shift: "Drag the picture into place." }[mode],
          down(p) { if (!shot || mode !== "shift") return null; const was = [shot.x, shot.y], back = () => { shot.x = was[0]; shot.y = was[1]; }; return { drag(q) { back(); s.paint(); shot.x = was[0] + q[0] - p[0]; shot.y = was[1] + q[1] - p[1]; lastFind = null; s.paint(); }, drop() { s.look(); }, cancel: back }; },
          click(p) { if (!shot) return; if (mode === "find") find(p); else if (mode === "scale") { spots = spots.length === 2 ? [p] : spots.concat([p]); s.look(); if (spots.length === 2) { distance.value = ""; distance.focus(); } } },
          under(ctx, pen) { if (!shot) return; const b = box(); ctx.globalAlpha = parseFloat(fade.value); ctx.drawImage(shot.image, pen.X(b.x), pen.Y(b.y + b.h), b.w * s.scale, b.h * s.scale); ctx.globalAlpha = 1; },
          paint(ctx, pen) { if (mode !== "scale" || !spots.length) return; ctx.strokeStyle = C("mark"); ctx.lineWidth = 2; if (spots.length === 2) { pen.path(spots); ctx.stroke(); } spots.forEach(p => { ctx.beginPath(); ctx.moveTo(pen.X(p[0]) - 7, pen.Y(p[1])); ctx.lineTo(pen.X(p[0]) + 7, pen.Y(p[1])); ctx.moveTo(pen.X(p[0]), pen.Y(p[1]) - 7); ctx.lineTo(pen.X(p[0]), pen.Y(p[1]) + 7); ctx.stroke(); }); },
          mount(inside) {
            fileRow = ui.line(inside); file = ui.make("input", undefined, "max-width:100%;"); file.type = "file"; file.accept = "image/png, image/jpeg, image/webp"; file.id = "boardFile"; file.setAttribute("aria-label", "Picture to trace"); fileRow.append(file); picRow = ui.line(inside); holesRow = ui.line(inside); holesGo = ui.button(holesRow, "boardHoles", "", () => { const more = openings; openings = []; s.change({ zones: s.now.zones.concat(more) }); });
            [["find", "Find the shape", "Click on the shape and its edge is found"], ["scale", "Set its size", "Click two points whose distance you know"], ["shift", "Move the picture", "Drag it under your drawing"]].forEach(([id, name, title]) => { modes[id] = ui.button(picRow, "boardTool-" + id, name, () => { mode = id; spots = []; s.tell(""); }, title); });
            distRow = ui.line(inside); distance = ui.number(distRow, "boardDistance", "Distance between the two points", v => { if (spots.length !== 2 || !(v > 0)) return; const [a, b] = spots, k = v / far(a, b); shot.x = a[0] + (shot.x - a[0]) * k; shot.y = a[1] + (shot.y - a[1]) * k; shot.width *= k; lastFind = null; spots = []; mode = "find"; s.fit(); s.tell("The picture has its real size now."); }); ui.titled(distance.previousSibling, "Distance between the two points");
            const slider = (row, id, text, from, to, step, at, title) => { const l = ui.make("label", text), e = ui.make("input", undefined, "width:120px;"); e.type = "range"; e.min = from; e.max = to; e.step = step; e.value = at; e.id = id; l.htmlFor = id; if (title) l.title = title; row.append(l, e); return e; }; toneRow = ui.line(inside); fadeRow = ui.line(inside);
            tone = slider(toneRow, "boardTone", "Colours that count as the same", "4", "160", "1", "48", "To the right takes in more, to the left less"); tone.addEventListener("change", () => { if (lastFind) find(lastFind); }); fade = slider(fadeRow, "boardFade", "Visible", "0", "1", "0.05", "0.55"); fade.addEventListener("input", s.paint); ui.button(fadeRow, "boardNoPicture", "Remove picture", () => { shot = null; lastFind = null; openings = []; file.value = ""; s.look(); });
            file.addEventListener("change", () => { const f = file.files[0]; if (!f) return; const reader = new FileReader(); reader.onload = () => { const img = new Image(); img.onload = () => { if (inside.isConnected) take(img); }; img.onerror = () => s.tell("This picture cannot be read."); img.src = reader.result; }; reader.readAsDataURL(f); });
          },
          look() { Object.keys(modes).forEach(id => modes[id].setAttribute("aria-pressed", String(mode === id))); [picRow, toneRow, fadeRow].forEach(r => ui.show(r, !!shot)); ui.show(distRow, mode === "scale" && spots.length === 2); ui.show(holesRow, openings.length > 0); holesGo.textContent = "Keep the " + s.many(openings.length, "opening") + " in it free"; }
        };
      });

      // ==== Settings that belong to several tools ====

      // One area: where it is, and more of the same.
      part("options", "area", "This area", { order: 10, of: ["whole", "corners", "lasso", "round", "brush"], kinds: ["zones"] }, s => {
        const { board: B, ui } = s; let where, zx, zy, zr, times; const others = () => s.now.zones.filter((_, i) => i !== s.layer), more = list => s.setZones(others().concat(list), s.now.zones.length - 1), whole = () => { const z = s.zone(); return z && !z.open ? z : null; }, again = () => { const z = whole(); if (z) s.setZones(s.now.zones.concat([B.moveZone(z, B.boxOf(s.ends(z)).size[0] * 1.25, 0)]), s.now.zones.length); };
        return {
          shown: () => !!whole(), menuOrder: 30,
          mount(box) {
            box.append(ui.make("h4", "This area")); where = ui.line(box); const row = ui.line(box), round = (i, v) => { const z = s.round(); if (z) s.changeZone({ at: i ? [z.at[0], v] : [v, z.at[1]], r: z.r }); };
            zx = ui.number(where, "boardZoneX", "Middle across", v => round(0, v), "From the left of the border"); zy = ui.number(where, "boardZoneY", "up", v => round(1, v), "From the bottom of the border"); zr = ui.number(where, "boardZoneWide", "Size across", v => { const z = s.round(); if (z && v > 0) s.changeZone({ at: z.at, r: six(v / 2) }); else s.look(); }, "Its diameter");
            ui.button(row, "boardZoneCopy", "One more", again); ui.button(row, "boardZoneDrop", "Remove", s.removeArea, "Delete"); ui.button(row, "boardZoneCorners", "One in each corner", () => more(B.repeatCorners(s.zone(), s.whole().middle)), "Mirrored left to right and top to bottom, like the holes of a plate");
            const row2 = ui.line(box); times = ui.number(row2, "boardZoneTimes", "Repeat round the middle", null, "Evenly round the middle of the border, like the bolts of a flange"); times.style.width = "56px"; times.min = "2"; times.step = "1"; times.value = "4"; ui.button(row2, "boardZoneRound", "times", () => { const k = Math.floor(parseFloat(times.value)); if (k > 1 && k <= 200) more(B.repeatRound(s.zone(), k, s.whole().middle)); });
          },
          look(quick) { const z = s.round(); ui.show(where, !!z); if (z) { ui.fill(zx, s.typed(z.at[0]), quick); ui.fill(zy, s.typed(z.at[1]), quick); ui.fill(zr, s.typed(2 * z.r), quick); } },
          menu: () => s.layer >= 0 ? [whole() && { label: "One more like it", run: again }, { label: "Remove this area", keys: "Delete", run: s.removeArea }].filter(Boolean) : []
        };
      });

      // Reverse: like a selection turned inside out.
      part("options", "reverse", "Reverse", { order: 20, of: ["whole", "lasso", "brush", "round"], kinds: ["zones"] }, s => {
        const { board: B, ui } = s, able = () => s.now.zones.length > 0 && s.now.zones.every(z => !z.open), go = () => { const b = s.whole(), pad = b.size.map(v => v * 0.05), list = B.reverseZones(s.now.zones, minus(b.min, pad), [0, 1].map(k => b.min[k] + b.size[k] + pad[k])); if (!list.length) return s.tell("Then nothing would be kept free."); s.setZones(list, -1); s.tell("Reversed: what was kept free is the room now, and the rest is kept free."); };
        return { shown: able, menuOrder: 45, mount(box) { const row = ui.line(box); ui.button(row, "boardReverse", "Reverse", go, "What is kept free becomes the room, and everything else is kept free"); row.append(ui.make("span", "Keep everything else free instead.", "color:var(--soft);")); }, menu: () => s.kind === "zones" && able() ? [{ label: "Reverse: keep everything else free", run: go }] : [] };
      });

      // ==== The panels at the side. Folded, each one says what it holds. ====

      part("side", "size", "Size and units", { order: 10, open: true }, s => {
        const { board: B, kernel: K, ui } = s; let unit, wide, high, round, go, row;
        const stretch = (k, v) => { const b = B.boxOf(s.points()); if (!(v > 0) || !b || !(b.size[k] > 0)) return s.look(); s.set(s.points().map(p => { const q = p.slice(); q[k] = six(b.min[k] + (p[k] - b.min[k]) * v / b.size[k]); return q; }), s.done()); if (s.layer < 0) s.fit(); };
        return {
          mount(box) {
            if (s.canSetUnit) { const r = ui.line(box), l = ui.make("label", "Sizes in"); unit = ui.make("select"); l.htmlFor = unit.id = "boardUnit"; unit.title = "Changes how sizes are shown, never the drawing"; unit.append(...[["none", "Plain numbers"]].concat(Object.keys(K.LENGTH_UNITS).map(k => [k, K.LENGTH_UNITS[k].name + " (" + K.LENGTH_UNITS[k].label + ")"])).map(([v, t]) => { const o = ui.make("option", t); o.value = v; return o; })); unit.addEventListener("change", () => s.setUnit(unit.value === "none" ? null : unit.value)); r.append(l, unit); }
            row = ui.line(box); wide = ui.number(row, "boardWide", "Width", v => stretch(0, v), "The whole shape from left to right. Type another size to stretch it"); high = ui.number(row, "boardHigh", "Height", v => stretch(1, v), "The whole shape from bottom to top. Type another size to stretch it");
            const r = ui.line(box); round = ui.number(r, "boardRound", "Round every corner by", null, "The radius of the round"); ui.titled(round.previousSibling, "Round every corner by"); go = ui.button(r, "boardRoundGo", "Round", () => { const v = parseFloat(round.value) * s.per; if (v > 0) s.set(B.roundCorners(s.points(), v), true, -1); });
          },
          look(quick) { const v = s.points(), b = v.length > 1 ? B.boxOf(v) : null; if (unit) unit.value = s.unit || "none"; ui.fill(wide, b ? s.typed(b.size[0]) : "", quick); ui.fill(high, b ? s.typed(b.size[1]) : "", quick); [wide, high, round, go].forEach(e => { e.disabled = !s.done() || !v.length; }); },
          says() { const v = s.points(), b = v.length > 1 ? B.boxOf(v) : null; return b ? s.say(b.size[0]) + " by " + s.say(b.size[1]) : s.unit || "plain numbers"; }
        };
      });

      // The border and every area, as buttons to choose what the tools work on.
      part("side", "drawn", "What is drawn", { order: 20, open: true, kinds: ["border", "zones"] }, s => {
        const { board: B, kernel: K, ui } = s; let list, other;
        return {
          mount(box) { list = ui.make("div", undefined, "max-height:170px;overflow:auto;"); list.id = "boardList"; box.append(list); const row = ui.line(box); ui.button(row, "boardAddDrawn", "+ Drawn area", () => { s.pickLayer(-1, true); s.newArea(); s.choose("corners"); }, "Units stay out of it. Drawn with the pen"); other = ui.button(row, "boardOther", "Draw another border", () => { s.change({ fixed: false }); s.pickLayer(-1); }, "In place of the container of the main screen"); },
          look() {
            const row = (i, name, says, id) => { const on = !s.fresh && s.layer === i && (i >= 0 || s.kind === "border" || s.now.fixed), b = ui.make("button", undefined, "display:block;width:100%;text-align:left;padding:5px 8px;margin:2px 0;"); b.id = id; b.setAttribute("aria-pressed", String(on)); b.append(ui.make("b", name), " " + says); b.addEventListener("click", () => s.pickLayer(i)); return b; }, sizeOf = v => { const b = B.boxOf(v); return s.say(b.size[0]) + " by " + s.say(b.size[1]); }, active = document.activeElement && document.activeElement.id, n = s.now;
            list.replaceChildren(row(-1, "The border", n.fixed ? K.describeContainer(s.settings, s.settings.R, s.unit) : n.points.length > 1 ? sizeOf(n.points) + (n.closed ? "" : ", not closed yet") : "nothing yet", "boardLayer-border"), ...n.zones.map((z, i) => row(i, "Area " + (i + 1), z.corners ? (z.open ? "not closed yet" : sizeOf(z.corners)) : "round, " + s.say(2 * z.r) + " across", "boardLayer-" + i)));
            if (/^boardLayer-/.test(active || "")) { const e = document.getElementById(active); if (e) e.focus({ preventScroll: true }); } ui.show(other, n.fixed);
          },
          says: () => (s.now.fixed ? "the container" : s.now.points.length ? "a border" : "nothing yet") + (s.now.zones.length ? " and " + s.many(s.now.zones.length, "area") : "")
        };
      });

      // What fills it. The full controls are on the main screen; here is enough to see what another unit would do.
      part("side", "filled", "Filled with", { order: 30, kinds: ["border", "zones"] }, s => {
        const { kernel: K, ui } = s; let pick, fields;
        return {
          mount(box) {
            const one = ui.line(box), two = ui.line(box); pick = ui.make("select"); pick.id = "boardFillUnit"; pick.setAttribute("aria-label", "Unit shape"); pick.append(...K.SETTINGS.find(d => d.key === "unit").choices.map(c => { const o = ui.make("option", c.label); o.value = c.value; return o; })); one.append(pick);
            pick.addEventListener("change", () => { if (pick.value === "custom" && s.settings.unitCorners.length < 3 && s.kinds.includes("unit")) { pick.value = s.settings.unit; s.goTo("unit"); } else s.fillWith({ unit: pick.value }); });
            fields = [["boardFillSize", "Unit radius", "r0"], ["boardFillWide", "Width", "unitWidth"], ["boardFillHigh", "Height", "unitHeight"]].map(([id, name, key]) => [ui.number(two, id, name, v => v > 0 ? s.fillWith({ [key]: v }) : s.look()), key, name]);
          },
          look(quick) { const c = s.settings, sized = c.unit === "rectangle" || c.unit === "capsule"; pick.value = c.unit; fields.forEach(([e, key, name]) => { const on = key === "r0" ? !sized && c.unit !== "custom" : sized; ui.show(e, on); ui.show(e.previousSibling, on); ui.fill(e, s.typed(c[key]), quick); e.previousSibling.textContent = (key === "r0" ? K.settingLabel({ key: "r0", label: "Unit radius" }, c) : name) + s.label; }); },
          says: () => { const u = K.unitOf(K.cleanSettings(s.settings)); return u ? K.unitWords(u, s.settings.length, s.unit) : "circles, " + s.say(2 * s.settings.r0) + " across"; }
        };
      });

      part("side", "help", "Help lines", { order: 40 }, s => {
        const { ui, prefs } = s; let every;
        return {
          mount(box) {
            ui.tick(ui.line(box), "boardSnap", "Snap to the grid", prefs.snap, on => { prefs.snap = on; s.look(); }); every = ui.number(ui.line(box), "boardGrid", "Grid every", null, "Empty: it follows the zoom"); ui.titled(every.previousSibling, "Grid every"); every.placeholder = "auto"; every.addEventListener("input", () => { const v = parseFloat(every.value); prefs.every = v > 0 ? v * s.per : 0; s.paint(); });
            ui.tick(ui.line(box), "boardStraight", "Snap to level, upright and slanted lines", prefs.straight, on => { prefs.straight = on; s.look(); }); ui.tick(ui.line(box), "boardUnits", s.forUnit ? "Show how they fit together" : "Show how units would fill it in rows", prefs.units, on => { prefs.units = on; s.look(); });
          },
          look() { if (document.activeElement !== every) every.value = prefs.every ? s.typed(prefs.every) : ""; },
          says: () => (prefs.snap ? prefs.every ? "a grid of " + s.say(prefs.every) : "grid" : "no grid") + (prefs.straight ? ", straight lines" : "")
        };
      });

      // ==== The groups at the top ====

      part("top", "kinds", "What you design", { order: 10 }, s => {
        const names = { border: ["Container", "The border that is filled"], zones: ["Areas to keep free", "Units stay out of them: bolt holes, knots, damage"], unit: ["Unit", "The shape that is placed"] }, tabs = {};
        return { shown: () => s.kinds.length > 1, mount(box) { s.kinds.forEach(k => { tabs[k] = s.ui.button(box, "boardKind-" + k, names[k][0], () => s.goTo(k), names[k][1]); }); }, look() { Object.keys(tabs).forEach(k => { tabs[k].setAttribute("aria-pressed", String(k === s.kind)); tabs[k].textContent = names[k][0] + (k !== s.kind && s.waits(k) ? " \u2022" : ""); }); } };
      });

      part("top", "steps", "Steps", { order: 20 }, s => {
        let undo, redo; return {
          mount(box) { undo = s.ui.button(box, "boardUndo", "Undo", () => s.step(true), "Ctrl + Z"); redo = s.ui.button(box, "boardRedo", "Redo", () => s.step(false), "Ctrl + Y"); s.ui.button(box, "boardEmpty", "Start over", s.clear, "An empty drawing. Undo brings this one back"); }, look() { undo.disabled = !s.past.canUndo(); redo.disabled = !s.past.canRedo(); },
          menuOrder: 60, menu: () => [{ label: "Undo", keys: "Ctrl + Z", off: !s.past.canUndo(), run: () => s.step(true) }, { label: "Redo", keys: "Ctrl + Y", off: !s.past.canRedo(), run: () => s.step(false) }]
        };
      });

      part("top", "view", "How you look at it", { order: 30 }, s => {
        let big; return {
          mount(box) { const b = (id, text, act, title, name) => { const e = s.ui.button(box, id, text, act, title); if (name) e.setAttribute("aria-label", name); return e; }; b("boardOut", "\u2212", () => s.zoom(1 / 1.3), "Smaller", "Zoom out"); b("boardIn", "+", () => s.zoom(1.3), "Larger", "Zoom in"); b("boardFit", "Show all", s.fit, "The whole drawing in the window"); big = b("boardLarge", "Expand", () => { s.large(!s.isLarge()); setTimeout(s.fit, 60); }, "Use the whole window for the studio"); },
          look() { big.setAttribute("aria-pressed", String(s.isLarge())); }, menuOrder: 61, menu: () => [{ label: "Show all", run: s.fit }]
        };
      });
    }
  };

  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);
