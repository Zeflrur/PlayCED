// @visualTitle: Drawing Board
// Plugin: drawing_board.js — Draw your own border, and areas to keep free: by corners, by hand, by size, or from a picture
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
(function(FDIP) {
  const MODULE = {
    meta: {
      name: "drawing_board", version: "1.4.0",
      title: "Drawing board", summary: "A place to draw your own border, areas to keep free and units of your own shape: click corners, draw by hand, type sizes, or take the shape from a picture.",
      features: ["Corners that snap to a grid and to straight lines", "Real sizes: type a length, a place or a total width", "Areas that units stay out of: bolt holes, knots, damage", "Finds the edge of a shape in a picture", "Shows how many units would fit while you draw", "Draws a unit of your own shape and shows how it fits together with others", "Undo, redo, and your last drawing is kept"],
      requires: ["registerBorderMaker", "openPluginModal", "watchCanvas", "fitCanvas", "board", "limits"]
    },
    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== (fn === "board" || fn === "limits" ? "object" : "function"));
      return { ok: missing.length === 0, missing };
    },
    dryRun() { return { ok: true, preview: "A window with a grid to draw a border on." }; },

    mount(api) {
      const K = api.kernel, B = api.board, KEEP = "playced_drawing_v1", KEEP_UNIT = "playced_unit_drawing_v1";
      const make = (tag, text, css) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (css) e.style.cssText = css; if (tag === "button") e.type = "button"; return e; };
      const keep = (d, slot) => { try { localStorage.setItem(slot, JSON.stringify(d)); } catch (e) {} };
      const kept = (slot) => {                                 // { points, zones }, or null when there is nothing usable
        try {
          const d = JSON.parse(localStorage.getItem(slot)), p = Array.isArray(d) ? d : d && d.points, z = d && Array.isArray(d.zones) ? d.zones : []; if (!Array.isArray(p) || p.length > 1e5 || B.problems(p).length || z.some(q => B.zoneProblems(q).length)) return null;
          return { points: p.map(q => [q[0], q[1]]), zones: z.map(q => B.moveZone(q, 0, 0)) };
        } catch (e) { return null; }
      };
      const WRONG = { TOO_FEW: () => "A border needs three corners or more.", CROSSING: n => n === 1 ? "Two sides cross or touch. They are red in the drawing." : "Some sides cross or touch. They are red in the drawing.", FLAT: () => "This border has no room inside.", NOT_POINTS: () => "This border cannot be read." };

      function open(desk) {
        const forUnit = desk.start === "unit", noun = forUnit ? "shape" : "border", slot = forUnit ? KEEP_UNIT : KEEP;      // one window for both: a border to fill, or one unit to fill it with
        const wrong_ = (code, n) => WRONG[code](n).replace(/border/g, noun);
        const settings = desk.settings, u = desk.unit ? K.LENGTH_UNITS[desk.unit] : null, per = u ? u.per : 1, label = u ? ", " + u.label : "";
        const say = v => K.lengthText(v, settings.length, desk.unit), typed = v => String(+(v / per).toFixed(u ? u.digits : 3)), n = v => v.toLocaleString("en-US"), many = (v, one) => n(v) + " " + one + (v === 1 ? "" : "s");
        // The size to begin with is that of the container chosen now.
        const corners = forUnit ? null : K.shapeVertices(settings.shape, settings.R, settings.polygon, settings), begin = forUnit ? (desk.border ? B.boxOf(desk.border).size : [2 * settings.r0, 2 * settings.r0]) : corners ? B.boxOf(corners).size : [2 * settings.R, 2 * settings.R], usual = begin.map(v => v > 0 ? v : 200);
        const old = kept(slot);                                // before this drawing takes its place
        // The drawing: a border and areas to keep free, all measured from the lower left of the border. fixed: the container of the
        // main screen is kept as it is, and only the areas are drawn. layer: what the tools work on, -1 for the border.
        const home = corners ? B.boxOf(corners).min : [-settings.R, -settings.R], place = corners && settings.shape !== "custom" ? { corners: corners.map(p => [p[0] - home[0], p[1] - home[1]]) } : corners ? null : settings.shape === "custom" ? null : { circle: settings.R };
        const wantsZones = desk.start === "zones" && !forUnit, zones0 = (desk.zones || []).map(z => B.moveZone(z, -home[0], -home[1]));
        let now = desk.border ? { points: B.fromCorner(desk.border), closed: true, fixed: false, zones: zones0 } : { points: [], closed: false, fixed: !!place && wantsZones, zones: zones0 }, layer = -1, fresh = false, picked = -1, tool = "corners", at = null, picture = null, ghosts = null, spots = [], view = { x: usual[0] / 2, y: usual[1] / 2, scale: 1 }, stroke = null, told = "";
        const past = B.history(now), first = JSON.stringify(now), DRAFT = slot + (wantsZones ? "_areas" : "") + "_draft", stands = JSON.stringify(place);
        // A drawing that was closed without being used is not gone: it waits here until one is used, or a new one takes its place.
        const waiting = (() => {
          try {
            const d = JSON.parse(localStorage.getItem(DRAFT)), at = p => Array.isArray(p) && p.length === 2 && p.every(Number.isFinite), n = d && d.now; if (!n || !Array.isArray(n.points) || !n.points.every(at) || !Array.isArray(n.zones) || n.points.length + n.zones.length > 5000) return null;
            if (!n.zones.every(z => z && (Array.isArray(z.corners) ? z.corners.every(at) : at(z.at) && z.r > 0)) || n.fixed && d.place !== stands) return null; return { points: n.points, closed: n.closed === true && n.points.length > 2, fixed: n.fixed === true, zones: n.zones };
          } catch (e) { return null; }
        })();
        const draft = () => { const same = JSON.stringify(now) === first; try { if (same || !now.points.length && !now.zones.length) localStorage.removeItem(DRAFT); else localStorage.setItem(DRAFT, JSON.stringify({ now, place: stands })); } catch (e) {} };

        api.openPluginModal('<style>@media (min-width: 900px) { #boardWindow .board-stays { position: sticky; top: 8px; } }</style><div id="boardWindow"></div>', { wide: true });
        const root = document.getElementById("boardWindow"); root.style.cssText = "padding:14px 16px;font-size:13px;line-height:1.5;";
        const head = make("div", undefined, "display:flex;align-items:center;gap:10px;margin-bottom:10px;"), shut = make("button", "Close"); shut.addEventListener("click", () => api.closePluginModal());
        head.append(make("h2", forUnit ? "Draw your unit" : wantsZones ? "Keep areas free" : "Draw your border", "margin:0 auto 0 0;font-size:16px;"), shut);
        const cols = make("div", undefined, "display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start;"), left = make("div", undefined, "flex:2 1 380px;min-width:0;"),
               right = make("div", undefined, "flex:1 1 280px;min-width:0;");
        const bar = make("div", undefined, "display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px;"), cvs = make("canvas", undefined, "display:block;width:100%;height:clamp(300px,min(64vh,115vw),720px);border-radius:8px;border:1px solid #334155;background:#0b1220;touch-action:none;cursor:crosshair;"), hint = make("div", "", "color:#a3b3c9;min-height:1.6em;margin-top:6px;");
        cvs.id = "boardCanvas"; cvs.tabIndex = 0; cvs.setAttribute("role", "application"); cvs.setAttribute("aria-label", "The drawing. Arrow keys move the chosen corner or round area, Tab goes to the next corner, Delete removes it. Every size can be typed beside it."); hint.id = "boardHint"; hint.setAttribute("role", "status");
        left.className = "board-stays"; left.append(bar, cvs, hint); cols.append(left, right); root.append(head, cols);

        // --- From the drawing to the screen and back
        const box = () => ({ w: cvs.clientWidth || 600, h: cvs.clientHeight || 400 }), X = x => (x - view.x) * view.scale + box().w / 2, Y = y => box().h / 2 - (y - view.y) * view.scale, from = e => { const r = cvs.getBoundingClientRect(); return [(e.clientX - r.left - box().w / 2) / view.scale + view.x, (box().h / 2 - (e.clientY - r.top)) / view.scale + view.y]; };
        const nice = least => { const v = least / per, ten = Math.pow(10, Math.floor(Math.log10(v))); return ([1, 2, 5, 10].find(k => k * ten >= v * 0.999) || 10) * ten * per; }, grid = () => nice(14 / view.scale);
        const picBox = () => { const w = picture.width, h = w * picture.image.height / picture.image.width; return { x: picture.x - w / 2, y: picture.y - h / 2, w, h }; };
        function fitView() {
          const all = now.points.concat(outline(), ...now.zones.map(ends)); if (picture) { const p = picBox(); all.push([p.x, p.y], [p.x + p.w, p.y + p.h]); } if (all.length < 2) all.push([0, 0], usual);
          const b = B.boxOf(all), s = box(); view = { x: b.middle[0], y: b.middle[1], scale: (forUnit ? 0.55 : 1) * Math.min((s.w - 90) / Math.max(b.size[0], 1e-6), (s.h - 70) / Math.max(b.size[1], 1e-6)) }; paint();      // round a unit there is room for its neighbours
        }
        function zoom(f, p) { const q = p || [view.x, view.y], next = Math.max(1e-4, Math.min(1e5, view.scale * f)), k = view.scale / next; view = { x: q[0] + (view.x - q[0]) * k, y: q[1] + (view.y - q[1]) * k, scale: next }; paint(); }

        // --- Changing the drawing. Every change is one step back.
        const ends = z => z.corners || [[z.at[0] - z.r, z.at[1] - z.r], [z.at[0] + z.r, z.at[1] + z.r]], outline = () => now.fixed ? place.corners || [[0, 0], [2 * place.circle, 2 * place.circle]] : [];      // both ends of a round thing stand for it
        const zone = () => layer >= 0 ? now.zones[layer] : null, round = () => { const z = zone(); return z && !z.corners ? z : null; };
        const pts = () => fresh ? [] : zone() ? zone().corners || [] : now.points, done = () => fresh ? false : zone() ? !zone().open : now.closed;      // the corners the tools work on
        const whole = () => now.points.length > 1 ? B.boxOf(now.points) : now.fixed ? B.boxOf(outline()) : { min: [0, 0], size: usual, middle: usual.map(v => v / 2) };
        function commit() { past.push(now); if (now.closed && !B.problems(now.points).length && now.zones.every(z => !z.open)) keep({ points: now.points, zones: now.zones }, slot); draft(); look(); }
        function set(points, closed, pick) {               // new corners for what is being drawn
          const shut = closed && points.length > 2; if (fresh && points.length) { layer = now.zones.length; fresh = false; now = Object.assign({}, now, { zones: now.zones.concat([{ corners: [], open: true }]) }); }
          if (layer >= 0) { const z = { corners: points }; if (!shut) z.open = true; now = Object.assign({}, now, { zones: points.length ? now.zones.map((q, i) => i === layer ? z : q) : now.zones.filter((q, i) => i !== layer) }); if (!points.length) { layer = -1; fresh = true; } }
          else now = Object.assign({}, now, { points, closed: shut, fixed: now.fixed && !points.length });
          picked = pick === undefined ? Math.min(picked, points.length - 1) : pick; commit();
        }
        function setZones(list, at) { now = Object.assign({}, now, { zones: list }); layer = at === undefined ? Math.min(layer, list.length - 1) : at; fresh = false; picked = -1; commit(); }
        const changeZone = (z) => setZones(now.zones.map((q, i) => i === layer ? z : q), layer);
        function step(back) { now = back ? past.undo() : past.redo(); layer = Math.min(layer, now.zones.length - 1); fresh = false; picked = Math.min(picked, pts().length - 1); look(); }
        function pickLayer(i) { layer = i; fresh = false; picked = -1; told = ""; if (tool === "round") tool = "corners"; look(); }
        const snapStep = () => snapOn.checked ? (parseFloat(gridEvery.value) > 0 ? parseFloat(gridEvery.value) * per : grid()) : 0;
        const snapped = (p, prev, reach) => B.snap(p, { step: snapStep(), from: prev, straight: straight.checked, reach });

        // --- The tools above the drawing
        const button = (box, id, text, act, title) => { const b = make("button", text, "padding:5px 10px;"); b.id = id; if (title) b.title = title; b.addEventListener("click", act); box.appendChild(b); return b; };
        const TOOLS = [["corners", "Corners", "Click corner after corner. Drag one to move it"], ["hand", "Draw by hand", "Hold and draw the whole shape in one go"]], tools = {};
        TOOLS.forEach(([id, name, title]) => { tools[id] = button(bar, "boardTool-" + id, name, () => choose(id), title); });
        const undo = button(bar, "boardUndo", "Undo", () => step(true), "Ctrl + Z"), redo = button(bar, "boardRedo", "Redo", () => step(false), "Ctrl + Y");
        button(bar, "boardEmpty", "Start over", () => { told = ""; layer = -1; fresh = false; picked = -1; now = { points: [], closed: false, fixed: now.fixed, zones: [] }; choose("corners"); commit(); });
        const space = make("span", undefined, "flex:1 1 0;"); bar.appendChild(space); button(bar, "boardOut", "\u2212", () => zoom(1 / 1.3), "Smaller").setAttribute("aria-label", "Zoom out"); button(bar, "boardIn", "+", () => zoom(1.3), "Larger").setAttribute("aria-label", "Zoom in"); button(bar, "boardFit", "Show all", fitView);
        function choose(id) { tool = id; spots = []; stroke = null; told = ""; look(); }

        // --- Beside the drawing
        const group = (title, shut) => { const f = make(shut ? "details" : "fieldset", undefined, "border:1px solid #334155;border-radius:8px;padding:8px 10px;margin:0 0 10px;min-width:0;"), t = make(shut ? "summary" : "legend", title, "font-weight:700;padding:0 4px;" + (shut ? "cursor:pointer;" : "")); f.appendChild(t); right.appendChild(f); return f; };
        const line = (box) => { const r = make("div", undefined, "display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;margin:4px 0;"); box.appendChild(r); return r; };
        const number = (row, id, text, act, title) => { const l = make("label", text), e = make("input", undefined, "width:84px;"); e.type = "number"; e.step = "any"; e.id = id; l.htmlFor = id; if (title) l.title = e.title = title; if (act) e.addEventListener("change", () => { const v = parseFloat(e.value); if (Number.isFinite(v)) act(v * per); else look(); }); row.append(l, e); return e; };
        const tick = (row, id, text, on, act) => { const l = make("label"), e = make("input"); e.type = "checkbox"; e.id = id; e.checked = on; e.addEventListener("change", act); l.append(e, " " + text); row.appendChild(l); return e; };

        const answer = make("div", undefined, "border-radius:8px;padding:10px;margin-bottom:10px;"), use = make("button", "Use this " + noun, "background:#22c55e;color:#052e16;border:none;padding:8px 14px;font-weight:700;"), answerText = make("div", undefined, "margin-bottom:8px;"); answer.id = "boardAnswer"; answerText.setAttribute("role", "status"); use.id = "boardUse";
        use.addEventListener("click", () => { try { localStorage.removeItem(DRAFT); } catch (e) {} if (forUnit) desk.use(now.points); else if (now.fixed) desk.use(null, now.zones.map(z => B.moveZone(z, home[0], home[1]))); else desk.use(now.points, now.zones.map(z => B.moveZone(z, 0, 0))); api.closePluginModal(); }); answer.append(answerText, use); right.appendChild(answer);

        // What the tools work on: the border, or one of the areas.
        const what = group("What you draw"), list = make("div", undefined, "max-height:170px;overflow:auto;"), addRow = line(what); list.id = "boardList"; what.insertBefore(list, addRow);
        tools.round = button(addRow, "boardTool-round", "+ Round area", () => { choose("round"); }, "Units stay out of it: a bolt hole, a knot, a stain"); const addDrawn = button(addRow, "boardAddDrawn", "+ Drawn area", () => { choose("corners"); layer = -1; fresh = true; picked = -1; look(); }, "The same, in any shape"), other = button(addRow, "boardOther", "Draw another border", () => { layer = -1; fresh = false; picked = -1; now = Object.assign({}, now, { fixed: false }); tool = "corners"; told = ""; commit(); }, "In place of the container of the main screen");

        if (forUnit) what.remove();
        const starts = group("Start from"), startRow = line(starts);
        if (old && !desk.border && !wantsZones) button(startRow, "boardLast", "Your last drawing", () => { layer = -1; fresh = false; picked = -1; now = { points: old.points, closed: true, fixed: false, zones: old.zones }; commit(); fitView(); });
        B.STARTS.forEach(s => button(startRow, "boardStart-" + s.id, s.name, () => {
          const area = fresh || layer >= 0, b = done() && pts().length > 2 && B.boxOf(pts()), all = whole(), size = b && b.size.every(v => v > 0) ? b.size : area ? all.size.map(v => v / 4) : usual, made = s.make(size[0], size[1]), own = B.boxOf(made), at = b ? b.min : area ? [0, 1].map(k => all.middle[k] - own.size[k] / 2) : [0, 0];
          if (round()) { fresh = true; layer = -1; } told = ""; tool = "corners"; set(made.map(p => [+(p[0] + at[0]).toFixed(6), +(p[1] + at[1]).toFixed(6)]), true, -1); if (!area) fitView();
        }));

        const sizes = group("Size" + label), sizeRow = line(sizes);
        const stretch = (k, v) => { const b = B.boxOf(pts()); if (!(v > 0) || !b || !(b.size[k] > 0)) return look(); set(pts().map(p => { const q = p.slice(); q[k] = +(b.min[k] + (p[k] - b.min[k]) * v / b.size[k]).toFixed(6); return q; }), done()); if (layer < 0) fitView(); };
        const wide = number(sizeRow, "boardWide", "Width", v => stretch(0, v), "The whole shape from left to right. Type another size to stretch it"), high = number(sizeRow, "boardHigh", "Height", v => stretch(1, v), "The whole shape from bottom to top. Type another size to stretch it");
        const roundRow = line(sizes), roundBy = number(roundRow, "boardRound", "Round every corner by", null, "The radius of the round"); button(roundRow, "boardRoundGo", "Round", () => { const r = parseFloat(roundBy.value) * per; if (r > 0) set(B.roundCorners(pts(), r), true, -1); });

        const corner = group("Corner"), which = make("div", "", "color:#a3b3c9;"), placeRow = line(corner), nextRow = line(corner); corner.insertBefore(which, placeRow);
        const moveTo = (i, p) => set(pts().map((q, k) => k === i ? p : q), done(), picked);
        const cx = number(placeRow, "boardX", "Across", v => { if (picked >= 0) moveTo(picked, [v, pts()[picked][1]]); }, "From the left"), cy = number(placeRow, "boardY", "Up", v => { if (picked >= 0) moveTo(picked, [pts()[picked][0], v]); }, "From the bottom");
        const drop = button(placeRow, "boardDrop", "Remove", () => remove());
        const long = number(nextRow, "boardLong", "To the next: length", () => along()), turn = number(nextRow, "boardTurn", "direction", null, "In degrees: 0 is to the right, 90 is up, 180 to the left, 270 down"); turn.addEventListener("change", along); const add = button(nextRow, "boardAdd", "Add corner", () => {
          const l = parseFloat(long.value) * per, d = parseFloat(turn.value); if (!(l > 0)) { long.focus(); return; } const v = pts(), base = v.length ? v[v.length - 1] : [0, 0], q = B.toward(base, l, Number.isFinite(d) ? d : 0); if (v.length > 2 && same(q, v[0])) set(v, true, -1); else set((v.length ? v : [[0, 0]]).concat([q]), false, -1); fitView(); long.focus(); });
        function along() { const v = pts(); if (!done() && (picked < 0 || picked === v.length - 1)) return; const i = picked, j = (i + 1) % v.length, l = parseFloat(long.value) * per, d = parseFloat(turn.value); if (i >= 0 && l > 0 && Number.isFinite(d)) moveTo(j, B.toward(v[i], l, d)); else look(); }
        function remove() { if (picked < 0) return; const left_ = pts().filter((_, i) => i !== picked); set(left_, done(), left_.length ? Math.min(picked, left_.length - 1) : -1); }

        // One area: where it is, and more of the same.
        const area = group("Area to keep free"); right.insertBefore(area, starts); const roundRow_ = line(area), moreRow = line(area);
        const zx = number(roundRow_, "boardZoneX", "Middle across", v => { const z = round(); if (z) changeZone({ at: [v, z.at[1]], r: z.r }); }, "From the left of the border"), zy = number(roundRow_, "boardZoneY", "up", v => { const z = round(); if (z) changeZone({ at: [z.at[0], v], r: z.r }); }, "From the bottom of the border"), zr = number(roundRow_, "boardZoneWide", "Size across", v => { const z = round(); if (z && v > 0) changeZone({ at: z.at, r: +(v / 2).toFixed(6) }); else look(); }, "Its diameter");
        button(moreRow, "boardZoneCopy", "Copy", () => { const z = zone(); if (!z || z.open) return; const d = z.corners ? B.boxOf(z.corners).size[0] : 2 * z.r; setZones(now.zones.concat([B.moveZone(z, d * 1.25, 0)]), now.zones.length); }); button(moreRow, "boardZoneDrop", "Remove", () => { setZones(now.zones.filter((_, i) => i !== layer), -1); });
        button(moreRow, "boardZoneCorners", "One in each corner", () => { const z = zone(); if (z && !z.open) { const all = B.repeatCorners(z, whole().middle); setZones(now.zones.filter((_, i) => i !== layer).concat(all), now.zones.length - 1); } }, "Mirrored left to right and top to bottom, like the holes of a plate");
        const times = number(moreRow, "boardZoneTimes", "Repeat round the middle", null, "Evenly round the middle of the border, like the bolts of a flange"); times.style.width = "56px"; times.min = "2"; times.step = "1"; times.value = "4"; button(moreRow, "boardZoneRound", "times", () => { const z = zone(), k = Math.floor(parseFloat(times.value)); if (z && !z.open && k > 1 && k <= 200) setZones(now.zones.filter((_, i) => i !== layer).concat(B.repeatRound(z, k, whole().middle)), now.zones.length - 1); });

        const help = group("Help lines"), h1 = line(help), h2 = line(help), h3 = line(help), h4 = line(help);
        const snapOn = tick(h1, "boardSnap", "Snap to the grid", true, () => paint()), gridEvery = number(h2, "boardGrid", "Grid every" + label, null, "Empty: it follows the zoom"); gridEvery.placeholder = "auto"; gridEvery.addEventListener("input", () => paint());
        const straight = tick(h3, "boardStraight", "Snap to level, upright and slanted lines", true, () => paint()), showUnits = tick(h4, "boardUnits", forUnit ? "Show how they fit together" : "Show how units would fill it in rows", true, () => look());

        const pics = group("From a picture", true), fileRow = line(pics), file = make("input", undefined, "max-width:100%;"), picRow = line(pics), fade = make("input", undefined, "width:120px;"), fadeLabel = make("label", "Visible"), toneRow = line(pics), tone = make("input", undefined, "width:120px;"), toneLabel = make("label", "Colours that count as the same");
        file.type = "file"; file.accept = "image/png, image/jpeg, image/webp"; file.id = "boardFile"; file.setAttribute("aria-label", "Picture to trace"); fileRow.appendChild(file); pics.insertBefore(make("div", "It stays on this device.", "color:#a3b3c9;"), fileRow);
        [["find", "Find the shape", "Click on the shape and its edge is found, for the border or the area you chose"], ["scale", "Set its size", "Click two points whose distance you know"], ["shift", "Move the picture", "Drag it under your drawing"]].forEach(([id, name, title]) => { tools[id] = button(picRow, "boardTool-" + id, name, () => choose(id), title); });
        fade.type = "range"; fade.min = "0"; fade.max = "1"; fade.step = "0.05"; fade.value = "0.55"; fade.id = "boardFade"; fadeLabel.htmlFor = "boardFade"; fade.addEventListener("input", () => paint());
        tone.type = "range"; tone.min = "4"; tone.max = "160"; tone.value = "48"; tone.id = "boardTone"; toneLabel.htmlFor = "boardTone"; toneLabel.title = "To the right takes in more, to the left less"; toneRow.append(toneLabel, tone, fadeLabel, fade); tone.addEventListener("change", () => { if (lastFind) find(lastFind); });
        button(toneRow, "boardNoPicture", "Remove picture", () => { picture = null; lastFind = null; file.value = ""; choose("corners"); });
        const holesRow = line(left), holesGo = button(holesRow, "boardHoles", "", () => { const more = openings; openings = []; setZones(now.zones.concat(more), -1); });
        const distRow = line(pics), distance = number(distRow, "boardDistance", "Distance between the two points" + label, v => { if (spots.length !== 2 || !(v > 0)) return; const [a, b] = spots, d = Math.hypot(b[0] - a[0], b[1] - a[1]), k = v / d; picture.x = a[0] + (picture.x - a[0]) * k; picture.y = a[1] + (picture.y - a[1]) * k; picture.width *= k; lastFind = null; choose("corners"); told = "The picture has its real size now."; fitView(); look(); });
        file.addEventListener("change", () => { const f = file.files[0]; if (!f) return; const reader = new FileReader(); reader.onload = () => { const img = new Image(); img.onload = () => { if (root.isConnected) take(img); }; img.onerror = () => { told = "This picture cannot be read."; look(); }; img.src = reader.result; }; reader.readAsDataURL(f); });
        let lastFind = null, openings = [];
        function take(img) {
          const k = Math.min(1, 1600 / Math.max(img.width, img.height)), c = document.createElement("canvas"); c.width = Math.max(1, Math.round(img.width * k)); c.height = Math.max(1, Math.round(img.height * k)); c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
          const b = whole(), width = Math.max(b.size[0], b.size[1] * c.width / c.height); picture = { image: c, x: b.middle[0], y: b.middle[1], width }; choose("find"); fitView();
        }
        function find(p) {
          const b = picBox(), k = picture.image.width / b.w, s = B.shapeAt(picture.image.getContext("2d").getImageData(0, 0, picture.image.width, picture.image.height), (p[0] - b.x) * k, (b.y + b.h - p[1]) * k, parseFloat(tone.value)); if (!s) { told = "Click inside the picture."; look(); return; }
          lastFind = p; let slack = 1.3, q = B.simplify(s.points, slack); while (q.length > 400) { slack *= 1.5; q = B.simplify(s.points, slack); }
          if (q.length < 3 || s.dots < 12) { told = "There is no shape there, only a dot. Click on another part, or let more colours count."; look(); return; }
          const onBoard = list => list.map(v => [+(b.x + v[0] / k).toFixed(6), +(b.y + b.h - v[1] / k).toFixed(6)]), forArea = fresh || layer >= 0; if (round()) { fresh = true; layer = -1; }
          openings = forArea || forUnit ? [] : s.holes.map(h => ({ corners: onBoard(B.simplify(h.points, slack)) })).filter(z => !B.zoneProblems(z).length);
          told = s.atEdge ? "This shape runs to the edge of the picture. If that is the background, click on the shape itself." : "Found. If it took in too much or too little, move the slider for colours."; set(onBoard(q), true, -1);
        }

        // --- Mouse, pen and fingers. A short press is a click; a longer drag on empty ground moves the view.
        const down = new Map(); let grab = null;
        const reachOf = e => (e.pointerType === "touch" ? 20 : 13) / view.scale, same = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]) < 1e-6;
        cvs.addEventListener("pointerdown", e => {
          if (e.button > 1) return; e.preventDefault(); cvs.focus({ preventScroll: true }); try { cvs.setPointerCapture(e.pointerId); } catch (x) {} down.set(e.pointerId, [e.clientX, e.clientY]);
          if (down.size === 2) { if (stroke) { stroke = null; paint(); } if (grab && grab.what === "corner") { now = past.now(); } const [a, b] = [...down.values()]; grab = { what: "pinch", wide: Math.hypot(a[0] - b[0], a[1] - b[1]) }; return; }
          const p = from(e), i = tool === "corners" ? B.nearest(pts(), p, reachOf(e)) : -1, drawing = tool === "corners" && (fresh || !done() && !(layer < 0 && now.fixed)); at = p;
          if (tool === "round" && e.button === 0) { stroke = null; grab = { what: "newround", p: B.snap(p, { step: snapStep() }).at, r: 0, x: e.clientX, y: e.clientY }; return; }
          if (tool === "hand") { stroke = [p]; grab = { what: "stroke" }; return; }
          const z = round(), rim = tool === "corners" && z && Math.abs(Math.hypot(p[0] - z.at[0], p[1] - z.at[1]) - z.r) < Math.min(reachOf(e), z.r / 2), hit = tool === "corners" && !drawing && i < 0 && e.button === 0 ? zoneAt(p) : -1;
          grab = { what: e.button === 1 ? "view" : tool === "shift" ? "picture" : i >= 0 ? "corner" : rim ? "rim" : hit >= 0 ? "zone" : "empty", hit, was: hit >= 0 ? now.zones[hit] : z, i, p, x: e.clientX, y: e.clientY, view: Object.assign({}, view), pic: picture && [picture.x, picture.y], moved: false };
        });
        cvs.addEventListener("pointermove", e => {
          const p = at = from(e);
          if (down.has(e.pointerId)) down.set(e.pointerId, [e.clientX, e.clientY]);
          if (!grab) { paint(); return; }
          if (grab.what === "pinch") { if (down.size === 2) { const [a, b] = [...down.values()], w = Math.hypot(a[0] - b[0], a[1] - b[1]), mid = from({ clientX: (a[0] + b[0]) / 2, clientY: (a[1] + b[1]) / 2 }); if (w > 5 && grab.wide > 5) zoom(w / grab.wide, mid); grab.wide = w; } return; }
          if (grab.what === "stroke") { const l = stroke && stroke[stroke.length - 1]; if (l && Math.hypot(p[0] - l[0], p[1] - l[1]) * view.scale > 2.5) { stroke.push(p); paint(); } return; }
          if (!grab.moved && Math.hypot(e.clientX - grab.x, e.clientY - grab.y) < 5) return; grab.moved = true;
          const half = r => { const g = snapStep() / 2; return Math.max(g || 1e-6, g ? Math.round(r / g) * g : r); };
          if (grab.what === "newround") { grab.r = +half(Math.hypot(p[0] - grab.p[0], p[1] - grab.p[1])).toFixed(6); paint(); }
          else if (grab.what === "rim") { layerSet({ at: grab.was.at, r: +half(Math.hypot(p[0] - grab.was.at[0], p[1] - grab.was.at[1])).toFixed(6) }); look(true); }
          else if (grab.what === "zone") {
            layer = grab.hit; fresh = false; picked = -1; const first = grab.was.corners ? grab.was.corners[0] : grab.was.at, to = B.snap([first[0] + p[0] - grab.p[0], first[1] + p[1] - grab.p[1]], { step: snapStep() }).at; layerSet(B.moveZone(grab.was, to[0] - first[0], to[1] - first[1])); look(true);
          } else if (grab.what === "corner") {
            const v = pts(), k = grab.i, prev = v[k - 1] || (done() ? v[v.length - 1] : null), next = v[k + 1] || (done() ? v[0] : null), r = 6 / view.scale; let s = snapped(p, prev, r); if (!s.line && next) { const t = snapped(p, next, r); if (t.line) s = t; }
            const list = v.map((q, j) => j === k ? s.at : q); if (layer >= 0) layerSet(Object.assign({}, zone(), { corners: list })); else now.points = list; picked = k; look(true);
          } else if (grab.what === "picture" && picture) { picture.x = grab.pic[0] + (e.clientX - grab.x) / view.scale; picture.y = grab.pic[1] - (e.clientY - grab.y) / view.scale; lastFind = null; paint(); }
          else { view.x = grab.view.x - (e.clientX - grab.x) / view.scale; view.y = grab.view.y + (e.clientY - grab.y) / view.scale; paint(); }
        });
        const layerSet = (z) => { now = Object.assign({}, now, { zones: now.zones.map((q, i) => i === layer ? z : q) }); }, zoneAt = (p) => { for (let i = now.zones.length - 1; i >= 0; i--) if (!now.zones[i].open && B.inZone(p, now.zones[i])) return i; return -1; };
        const let_go = (e, stopped) => {
          down.delete(e.pointerId); const g = grab, p = from(e); if (!g || g.what === "pinch") { if (!down.size) grab = null; return; } grab = null;
          if (stopped) { now = past.now(); stroke = null; look(); return; }
          if (g.what === "newround") { const r = g.r > 0 ? g.r : Math.max(snapStep() || 1e-6, Math.min(...whole().size) / 20); tool = "corners"; setZones(now.zones.concat([{ at: g.p, r: +r.toFixed(6) }]), now.zones.length); return; }
          if (g.what === "stroke") {
            const q = stroke ? B.simplify(B.tidy(stroke), 2.5 / view.scale) : []; stroke = null; if (q.length > 2 && Math.abs(B.areaOf(q)) * view.scale * view.scale > 60) { choose("corners"); if (round()) { fresh = true; layer = -1; } set(q.map(v => v.map(t => +t.toFixed(6))), true, -1); } else { told = "Hold the button down and go all the way round."; look(); } return;
          }
          if (g.moved) { if (g.what === "corner") set(pts(), done(), g.i); else if (g.what === "zone" || g.what === "rim") commit(); return; }
          click(p, g.i, reachOf(e));
        };
        cvs.addEventListener("pointerup", e => let_go(e, false)); cvs.addEventListener("pointercancel", e => let_go(e, true)); cvs.addEventListener("pointerleave", () => { if (!grab) { at = null; paint(); } });
        cvs.addEventListener("wheel", e => { e.preventDefault(); zoom(Math.exp(-Math.max(-100, Math.min(100, e.deltaY)) * 0.0022), from(e)); }, { passive: false });
        function click(p, i, reach) {
          if (tool === "find" && picture) { find(p); return; }
          if (tool === "scale" && picture) { spots = spots.length === 2 ? [p] : spots.concat([p]); look(); if (spots.length === 2) { distance.value = ""; distance.focus(); } return; }
          if (tool !== "corners") return; told = ""; const open_ = fresh || !done(), idle = layer < 0 && !fresh && now.fixed;      // idle: the container of the main screen is not drawn here
          if (i >= 0) { if (open_ && i === 0 && pts().length > 2) set(pts(), true, -1); else { picked = i; look(); } return; }
          if (idle) { pickLayer(zoneAt(p)); return; }
          if (open_ && !round()) { const v = pts(), s = snapped(p, v[v.length - 1] || null, 6 / view.scale); if (v.length > 2 && same(s.at, v[0])) set(v, true, -1); else if (!v.some(q => same(q, s.at))) set(v.concat([s.at]), false, v.length); return; }
          const v = pts(), near = round() ? null : B.nearestSide(v, p, reach);
          if (!near) {                                     // another part of the drawing, or nothing
            const hit = zoneAt(p); if (hit >= 0) { pickLayer(hit); return; }
            const c = layer >= 0 && now.closed ? B.nearest(now.points, p, reach) : -1; if (c >= 0 || layer >= 0 && now.closed && B.nearestSide(now.points, p, reach)) { pickLayer(-1); picked = c; look(); return; }
            if (layer >= 0) pickLayer(-1); else { picked = -1; look(); } return;
          }
          const a = v[near.side], b = v[(near.side + 1) % v.length], g = B.snap(near.at, { step: snapStep() }).at, on = B.nearestSide([a, b], g, 1e-6, true) && [a, b].every(q => Math.hypot(q[0] - g[0], q[1] - g[1]) > 1e-9);      // on a level or upright side a new corner still sits on the grid
          set(v.slice(0, near.side + 1).concat([(on ? g : near.at).map(t => +t.toFixed(6))], v.slice(near.side + 1)), true, near.side + 1);
        }
        root.addEventListener("keydown", e => {
          const typing = /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName) && e.target.type !== "checkbox" && e.target.type !== "range", key = e.key.toLowerCase();
          if ((e.ctrlKey || e.metaKey) && !typing && (key === "z" || key === "y")) { e.preventDefault(); step(key === "z" && !e.shiftKey); return; }
          if (e.target !== cvs) return; const move = { arrowleft: [-1, 0], arrowright: [1, 0], arrowup: [0, 1], arrowdown: [0, -1] }[key];
          if (key === "tab" && pts().length && !e.altKey) { const next = picked + (e.shiftKey ? -1 : 1); if (next >= 0 && next < pts().length) { e.preventDefault(); picked = next; look(); } }      // past the last corner, Tab leaves the drawing
          else if (move && picked >= 0) { e.preventDefault(); const d = snapStep() || 1 / view.scale; moveTo(picked, pts()[picked].map((v, k) => +(v + move[k] * d).toFixed(6))); }
          else if (move && round()) { e.preventDefault(); const d = snapStep() || 1 / view.scale; changeZone(B.moveZone(zone(), move[0] * d, move[1] * d)); }
          else if ((key === "delete" || key === "backspace") && picked >= 0) { e.preventDefault(); remove(); }
          else if ((key === "delete" || key === "backspace") && layer >= 0) { e.preventDefault(); setZones(now.zones.filter((_, i) => i !== layer), -1); }
          else if (key === "enter" && !done() && pts().length > 2) { e.preventDefault(); set(pts(), true, -1); }
        });

        // --- What it says and shows
        let later = null, bad = [];
        function look(quick) {
          const v = pts(), b = v.length > 1 ? B.boxOf(v) : null, i = picked, idle = layer < 0 && !fresh && now.fixed, z = round(), open_ = !done() && !z && !idle, name = fresh || layer >= 0 ? "area" : noun; bad = done() && v.length || v.length > 2 ? B.problems(v) : [];
          showList(); corner.style.display = z || idle ? "none" : ""; sizes.style.display = z || idle ? "none" : ""; area.style.display = zone() && !zone().open ? "" : "none"; roundRow_.style.display = z ? "flex" : "none"; if (idle) starts.style.display = "none"; else starts.style.display = "";
          other.style.display = now.fixed ? "" : "none"; addDrawn.style.outline = fresh ? "2px solid #38bdf8" : ""; holesRow.style.display = openings.length ? "flex" : "none"; holesGo.textContent = "Keep the " + many(openings.length, "opening") + " in it free";
          Object.keys(tools).forEach(k => { tools[k].setAttribute("aria-pressed", String(tool === k)); tools[k].style.outline = tool === k ? "2px solid #38bdf8" : ""; });
          undo.disabled = !past.canUndo(); redo.disabled = !past.canRedo(); picRow.hidden = toneRow.hidden = !picture; distRow.hidden = !(tool === "scale" && spots.length === 2); for (const r of [picRow, toneRow, distRow]) r.style.display = r.hidden ? "none" : "flex";
          const fill = (e, t) => { if (document.activeElement !== e || !quick) e.value = t; };
          fill(wide, b ? typed(b.size[0]) : ""); fill(high, b ? typed(b.size[1]) : ""); [wide, high, roundBy].forEach(e => { e.disabled = !done() || !v.length; }); if (z) { fill(zx, typed(z.at[0])); fill(zy, typed(z.at[1])); fill(zr, typed(2 * z.r)); }
          which.textContent = i >= 0 ? "Corner " + (i + 1) + " of " + v.length : open_ ? (v.length ? "Type the next one, or click it" : "Type how far the first side goes, or click") : "Click a corner to change it, or a side to add one"; placeRow.style.display = i >= 0 ? "flex" : "none";
          if (i >= 0) { fill(cx, typed(v[i][0])); fill(cy, typed(v[i][1])); }
          const last = open_ && (i < 0 || i === v.length - 1), to = i >= 0 && !last ? B.bearing(v[i], v[(i + 1) % v.length]) : null; nextRow.style.display = i >= 0 || open_ ? "flex" : "none"; add.style.display = last ? "" : "none"; if (to) { fill(long, typed(to.length)); fill(turn, String(+to.degrees.toFixed(3))); } else if (!quick && document.activeElement !== turn) long.value = "";
          hint.textContent = told || { corners: idle ? (now.zones.length ? "Click an area to change it, or drag it. Drag the background to look around." : "Add an area: round or drawn.") : z ? "Drag it to move it, or its edge to change its size." : open_ ? (v.length > 2 ? "Click the first corner to close the " + name + "." : v.length ? "Click the next corner." : "Click where the first corner goes, or start from a shape.") : "Drag a corner to move it. Click a side to add a corner. Drag the background to look around.",
            round: "Hold at the middle and drag outward. A click makes a small one; its size can be typed.", hand: "Hold and draw the " + name + " in one go." + (v.length ? " It takes the place of the one you have." : ""), find: "Click on the shape in the picture.", scale: spots.length === 2 ? "Type the distance between the two points." : spots.length ? "Click the second point." : "Click two points whose distance you know.", shift: "Drag the picture into place." }[tool];
          clearTimeout(later); if (quick) { later = setTimeout(judge, 90); } else judge();
          paint();
        }
        // The border and every area, as buttons to choose what the tools work on.
        function showList() {
          const row = (i, name, says, id) => { const b = make("button", undefined, "display:block;width:100%;text-align:left;padding:5px 8px;margin:2px 0;" + (!fresh && layer === i ? "outline:2px solid #38bdf8;outline-offset:-2px;" : "")); b.id = id; b.setAttribute("aria-pressed", String(!fresh && layer === i)); b.append(make("b", name), " " + says); b.addEventListener("click", () => pickLayer(i)); return b; };
          const sizeOf = v => { const b = B.boxOf(v); return say(b.size[0]) + " by " + say(b.size[1]); }, active = document.activeElement && document.activeElement.id;
          list.replaceChildren(row(-1, "The border", now.fixed ? K.describeContainer(settings, settings.R, desk.unit) : now.points.length > 1 ? sizeOf(now.points) + (now.closed ? "" : ", not closed yet") : "nothing yet", "boardLayer-border"), ...now.zones.map((z, i) => row(i, "Area " + (i + 1), z.corners ? (z.open ? "not closed yet" : sizeOf(z.corners)) : "round, " + say(2 * z.r) + " across", "boardLayer-" + i))); if (/^boardLayer-/.test(active || "")) { const e = document.getElementById(active); if (e) e.focus({ preventScroll: true }); }
        }
        // One unit: its size, how well it fits together with others like it, and how many the container would hold.
        function judgeUnit(v) {
          const u = B.asUnit(v), b = B.boxOf(u.points), g = K.getGeometry("flat_shapes"), one = { shape: "drawn", params: { corners: u.points } }, a = Math.abs(B.areaOf(u.points)), out = [make("strong", "Is this your unit?"), make("div", say(b.size[0]) + " by " + say(b.size[1]) + ", " + many(u.points.length, "corner") + ", " + (settings.length === "mm" ? K.areaText(a, "mm", desk.unit) : n(+a.toFixed(1))) + (settings.length === "mm" ? "." : " in area."))];
          if (u.moved) out.push(make("div", "A unit has room for 64 corners, so this one is made simpler. No line moves more than " + say(u.moved) + "."));
          if (grab) return out;                            // while a corner is dragged the size is enough
          const s = Object.assign({}, settings, { unit: "custom", unitCorners: u.points, solveMode: "fill", bounded: true, overlap: { mode: settings.overlap.mode, value: Math.min(0, settings.overlap.value) } }), req = K.requestFrom(s), need = req.config.tolerance, p = g.pattern(one.shape, one.params, need, settings.turn === "same"), see = api.limits.previews(req.container, 0, need, req.config.legacy.unit);
          out.push(make("div", "Side by side they cover " + (100 * p.cover).toFixed(1) + "%" + (need ? " with your gap of " + say(need) : "") + (p.units.length > 1 ? ", every second one upside down" : "") + "." + (see ? " " + (see.rows ? "Your container would hold " + many(see.rows.length, "unit") + " in rows; more" : "More") + " than " + n(see.limit) + " can never fit." : ""), "color:#a3b3c9;"));
          if (showUnits.checked) {                         // the pattern, turned so that the drawn unit stands as it is drawn
            const t = -p.units[0].turn, c = Math.cos(t), z = Math.sin(t), spin = q => [q[0] * c - q[1] * z, q[0] * z + q[1] * c], A = spin(p.a), D = spin(p.b), o = p.units[0].at; ghosts = [];
            for (let i = -3; i <= 3; i++) for (let j = -3; j <= 3; j++) p.units.forEach((w, k) => { if (!i && !j && !k) return; const at = spin([w.at[0] - o[0], w.at[1] - o[1]]), x = at[0] + i * A[0] + j * D[0], y = at[1] + i * A[1] + j * D[1]; if (Math.hypot(x, y) < 2.2 * Math.max(...b.size) + need) ghosts.push(K.flatUnit(Object.assign({ id: 0, coords: [x + u.middle[0], y + u.middle[1]], orientation: [w.turn + t] }, one), "flat_shapes")); });
          }
          return out;
        }
        function judge() {
          const v = now.points, wrong = now.fixed ? [] : now.closed || v.length > 2 ? B.problems(v) : [{ code: "TOO_FEW" }], zoneBad = now.zones.map((z, i) => ({ i, open: z.open, bad: B.zoneProblems(z) })).find(q => q.open || q.bad.length), good = !wrong.length && !zoneBad; ghosts = null; let html = [];
          const reds = !!(wrong.length && wrong[0].code !== "TOO_FEW" || v.length > 2 && wrong.length || zoneBad && zoneBad.bad.length && !zoneBad.open);
          if (wrong.length) html = [make("strong", v.length > 2 || now.closed ? "This " + noun + " cannot be used yet" : "Your " + noun), make("div", wrong_(wrong[0].code, (wrong[0].sides || []).length))];
          else if (forUnit) html = judgeUnit(v);
          else if (zoneBad) html = [make("strong", "Area " + (zoneBad.i + 1) + " is not finished"), make("div", zoneBad.open ? "Close it by clicking its first corner, or remove it." : WRONG[zoneBad.bad[0].code]((zoneBad.bad[0].sides || []).length).replace("A border", "An area").replace("This border", "This area"))];
          else {
            const s = now.fixed ? null : B.settle(v), b = now.fixed ? B.boxOf(outline()) : B.boxOf(v), shift = s ? s.middle : home.map(x => -x), own = now.zones.map(z => B.moveZone(z, -shift[0], -shift[1]));
            const req = K.requestFrom(Object.assign({}, settings, s ? { shape: "custom", polygon: s.points, R: s.R } : {}, { zones: own, bounded: true, solveMode: "fill" })), room = K.getGeometry("default_circle_geometry").containers[req.container.kind].freeMeasure(req.container), full = own.length ? K.getGeometry("default_circle_geometry").containers[req.container.kind].freeMeasure(Object.assign({}, req.container, { holes: [] })) : room, see = api.limits.previews(req.container, settings.r0, req.config.tolerance, req.config.legacy.unit), sort = K.unitOf(K.cleanSettings(settings)), unitSays = sort ? K.unitWords(sort, settings.length, desk.unit) : "";
            const areaSays = a => settings.length === "mm" ? K.areaText(a, "mm", desk.unit, undefined, full) : n(Math.round(a)), container = now.fixed ? K.describeContainer(settings, settings.R, desk.unit).replace(/^./, t => t.toUpperCase()) : say(b.size[0]) + " by " + say(b.size[1]) + ", " + many(s.points.length, "corner");
            html = [make("strong", now.fixed ? (own.length ? "Are these the areas to keep free?" : "Nothing is kept free yet") : "Is this your border?"), make("div", container + ", " + areaSays(full) + (settings.length === "mm" ? "" : " in area") + ".")]; if (own.length) html.push(make("div", many(own.length, "area") + " kept free, " + areaSays(full - room) + " of it."));
            if (see) { const c = see.rows && see.rows.length; html.push(make("div", c === 0 && see.limit === 0 ? "Not even one unit fits. " + (sort ? unitSays.replace(/^./, t => t.toUpperCase()) + " are too large." : "Units are " + say(2 * settings.r0) + " across.") : (see.rows ? "In rows it would hold " + (sort ? n(c) + " " + unitSays : many(c, "unit") + " of " + say(2 * settings.r0) + " across") + ". " : "") + "More than " + n(see.limit) + " can never fit.", "color:#a3b3c9;")); if (see.rows && showUnits.checked) ghosts = see.rows.map(p => sort ? K.flatUnit(Object.assign({ id: 0, coords: [p[0] + shift[0], p[1] + shift[1]], orientation: p[2] ? [p[2]] : null }, sort), "flat_shapes") : { x: p[0] + shift[0], y: p[1] + shift[1], r: settings.r0 }); }
          }
          answerText.replaceChildren(...html); use.textContent = now.fixed ? "Use these areas" : "Use this " + noun; answer.style.cssText += good ? "background:#052e1666;border:1px solid #166534;" : reds ? "background:#450a0a66;border:1px solid #991b1b;" : "background:#1e293b;border:1px solid #475569;"; use.disabled = !good; use.style.opacity = good ? "1" : "0.45"; paint();
        }
        function paint() {
          if (!cvs.isConnected) return; const fit = api.fitCanvas(cvs), ctx = cvs.getContext("2d"), w = fit.w, h = fit.h, v = pts(), shut_ = done(), g = grid(), big = nice(70 / view.scale); ctx.setTransform(fit.dpr, 0, 0, fit.dpr, 0, 0); ctx.clearRect(0, 0, w, h); ctx.lineJoin = "round";
          const lo = [view.x - w / 2 / view.scale, view.y - h / 2 / view.scale], hi = [view.x + w / 2 / view.scale, view.y + h / 2 / view.scale];
          if (picture) { const p = picBox(); ctx.globalAlpha = parseFloat(fade.value); ctx.drawImage(picture.image, X(p.x), Y(p.y + p.h), p.w * view.scale, p.h * view.scale); ctx.globalAlpha = 1; }
          const lines = (every, color) => { ctx.strokeStyle = color; ctx.lineWidth = 1; ctx.beginPath(); for (let k = Math.ceil(lo[0] / every); k * every <= hi[0]; k++) { const x = Math.round(X(k * every)) + 0.5; ctx.moveTo(x, 0); ctx.lineTo(x, h); } for (let k = Math.ceil(lo[1] / every); k * every <= hi[1]; k++) { const y = Math.round(Y(k * every)) + 0.5; ctx.moveTo(0, y); ctx.lineTo(w, y); } ctx.stroke(); };
          const own = parseFloat(gridEvery.value) * per; lines(own > 0 && own * view.scale > 5 ? own : g, "rgba(148,163,184,0.10)"); lines(big, "rgba(148,163,184,0.24)");
          ctx.strokeStyle = "rgba(148,163,184,0.5)"; ctx.beginPath(); ctx.moveTo(X(0), 0); ctx.lineTo(X(0), h); ctx.moveTo(0, Y(0)); ctx.lineTo(w, Y(0)); ctx.stroke();
          const text = (t, x, y, color, align) => { ctx.textAlign = align || "center"; ctx.lineWidth = 3; ctx.strokeStyle = "rgba(9,13,22,0.85)"; ctx.strokeText(t, x, y); ctx.fillStyle = color; ctx.fillText(t, x, y); };
          ctx.font = "11px system-ui, sans-serif"; for (let k = Math.ceil(lo[0] / big); k * big <= hi[0]; k++) if (X(k * big) > 24) text(typed(k * big), X(k * big), h - 5, "#a3b3c9"); for (let k = Math.ceil(lo[1] / big); k * big <= hi[1]; k++) if (Y(k * big) < h - 18) text(typed(k * big), 4, Y(k * big) + 4, "#a3b3c9", "left");
          if (ghosts) { ctx.fillStyle = "rgba(34,197,94,0.16)"; ctx.strokeStyle = "rgba(34,197,94,0.45)"; ctx.lineWidth = 1; ghosts.filter(Boolean).forEach(u => { const k = view.scale; api.unitPath(ctx, { x: X(u.x), y: -Y(u.y), r: u.r * k, form: u.form && { corners: u.form.corners.map(c => [c[0] * k, c[1] * k]), round: u.form.round * k } }); ctx.fill(); if (u.r * k > 3) ctx.stroke(); }); }
          const path = (list, close) => { ctx.beginPath(); list.forEach((p, i) => i ? ctx.lineTo(X(p[0]), Y(p[1])) : ctx.moveTo(X(p[0]), Y(p[1]))); if (close) ctx.closePath(); };
          // The border under the areas; what the tools work on gets its corners on top.
          if (now.fixed || now.points.length) { if (now.fixed && place.circle) { ctx.beginPath(); ctx.arc(X(place.circle), Y(place.circle), place.circle * view.scale, 0, 2 * Math.PI); } else path(now.fixed ? place.corners : now.points, now.fixed || now.closed); if (now.fixed || now.closed) { ctx.fillStyle = "rgba(56,189,248,0.10)"; ctx.fill("evenodd"); } ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2; ctx.stroke(); }
          const drawZone = (z, mine) => {
            if (z.corners) path(z.corners, !z.open); else { ctx.beginPath(); ctx.arc(X(z.at[0]), Y(z.at[1]), z.r * view.scale, 0, 2 * Math.PI); } if (!z.open) { ctx.fillStyle = "rgba(248,113,113,0.18)"; ctx.fill("evenodd"); } ctx.strokeStyle = "#f87171"; ctx.lineWidth = mine ? 3 : 1.8; ctx.stroke(); if (z.open) return;
            const q = ends(z), x0 = X(Math.min(...q.map(p => p[0]))), x1 = X(Math.max(...q.map(p => p[0]))), y0 = Y(Math.max(...q.map(p => p[1]))), y1 = Y(Math.min(...q.map(p => p[1]))); ctx.save(); ctx.clip("evenodd"); ctx.strokeStyle = "rgba(248,113,113,0.5)"; ctx.lineWidth = 1; ctx.beginPath(); for (let k = Math.max(x0 - (y1 - y0), -h), end = Math.min(x1, w + h); k < end; k += 8) { ctx.moveTo(k, y1); ctx.lineTo(k + y1 - y0, y0); } ctx.stroke(); ctx.restore();
          };
          now.zones.forEach((z, i) => drawZone(z, i === layer)); if (grab && grab.what === "newround" && grab.r > 0) { drawZone({ at: grab.p, r: grab.r }, true); }
          const cross = B.crossings(v, !shut_); if (cross.length) { ctx.strokeStyle = "#f87171"; ctx.lineWidth = 3.5; new Set(cross.flat()).forEach(i => { path([v[i], v[(i + 1) % v.length]]); ctx.stroke(); }); }
          if (stroke) { path(stroke); ctx.strokeStyle = "#fbbf24"; ctx.lineWidth = 2; ctx.stroke(); }
          const measure = (a, b, color) => { const l = Math.hypot(b[0] - a[0], b[1] - a[1]); if (l * view.scale > 44) text(say(l), (X(a[0]) + X(b[0])) / 2 + (b[1] - a[1]) / l * outer * (9 + 0.28 * ctx.measureText(say(l)).width), (Y(a[1]) + Y(b[1])) / 2 + (b[0] - a[0]) / l * outer * 13 + 4, color); };
          ctx.font = "600 12px system-ui, sans-serif"; const outer = shut_ && B.areaOf(v) < 0 ? -1 : 1, mine = i => picked >= 0 && (i === picked || (i + 1) % v.length === picked); for (let i = 0; i < v.length - (shut_ ? 0 : 1); i++) if (v.length <= 24 || mine(i)) measure(v[i], v[(i + 1) % v.length], mine(i) ? "#fde68a" : "#bae6fd");
          if (tool === "corners" && !shut_ && at && v.length && !grab) {                      // the side that a click would make
            const a = v[v.length - 1], close = v.length > 2 && B.nearest(v.slice(0, 1), at, 13 / view.scale) === 0, s = close ? { at: v[0], line: null } : snapped(at, a, 6 / view.scale); ctx.setLineDash([5, 4]); path([a, s.at]); ctx.strokeStyle = s.line ? "#4ade80" : "#94a3b8"; ctx.lineWidth = 1.5; ctx.stroke(); ctx.setLineDash([]); ctx.beginPath(); ctx.arc(X(s.at[0]), Y(s.at[1]), 3.5, 0, 7); ctx.fillStyle = "#e2e8f0"; ctx.fill(); measure(a, s.at, "#e2e8f0");
          }
          const dot = v.length > 60 ? 2.5 : 5; v.forEach((p, i) => { ctx.beginPath(); ctx.arc(X(p[0]), Y(p[1]), i === picked ? 7 : !shut_ && i === 0 && v.length > 2 ? 8 : dot, 0, 7); ctx.fillStyle = i === picked ? "#fbbf24" : !shut_ && i === 0 && v.length > 2 ? "#22c55e" : "#e2e8f0"; ctx.fill(); ctx.strokeStyle = "#0b1220"; ctx.lineWidth = 1.5; ctx.stroke(); });
          const z = grab && grab.what === "newround" && grab.r > 0 ? { at: grab.p, r: grab.r } : round(); if (z) { ctx.fillStyle = "#fbbf24"; ctx.beginPath(); ctx.arc(X(z.at[0]), Y(z.at[1]), 3.5, 0, 7); ctx.fill(); ctx.font = "600 12px system-ui, sans-serif"; text(say(2 * z.r) + " across", X(z.at[0]), Y(z.at[1]) - 9, "#fecaca"); }
          if (tool === "scale" && spots.length) { ctx.strokeStyle = "#fbbf24"; ctx.lineWidth = 2; if (spots.length === 2) { path(spots); ctx.stroke(); } spots.forEach(p => { ctx.beginPath(); ctx.moveTo(X(p[0]) - 7, Y(p[1])); ctx.lineTo(X(p[0]) + 7, Y(p[1])); ctx.moveTo(X(p[0]), Y(p[1]) - 7); ctx.lineTo(X(p[0]), Y(p[1]) + 7); ctx.stroke(); }); }
        }
        if (wantsZones) { if (now.zones.length) tool = "corners"; else tool = "round"; }
        if (waiting) {
          const w = make("div", undefined, "display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;margin-bottom:8px;padding:8px 10px;border:1px solid #1e4e6b;border-radius:8px;background:#0c2436;"), go = make("button", "Go on with it"), no = make("button", "Forget it"); w.id = "boardWaits"; go.id = "boardGoOn"; no.id = "boardForget";
          go.addEventListener("click", () => { w.remove(); layer = -1; fresh = false; picked = -1; now = waiting; commit(); fitView(); cvs.focus({ preventScroll: true }); }); no.addEventListener("click", () => { w.remove(); draft(); }); w.append(make("span", "A drawing is waiting that you closed without using it.", "flex:1 1 220px;"), go, no); left.prepend(w);
        }
        api.watchCanvas(cvs, paint); fitView(); look(); cvs.focus({ preventScroll: true });
      }
      api.registerBorderMaker({ id: "drawing-board", apiVersion: 1, name: "Draw your own", again: "Change it", zones: true, units: true, open });
    }
  };

  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);
