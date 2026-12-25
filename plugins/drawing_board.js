// @visualTitle: Drawing Board
// Plugin: drawing_board.js — Draw your own border: by corners, by hand, by size, or from a picture
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
(function(FDIP) {
  const MODULE = {
    meta: {
      name: "drawing_board", version: "1.0.0",
      title: "Drawing board", summary: "A place to draw your own border: click its corners, draw it by hand, type its sizes, or take it from a picture.",
      features: ["Corners that snap to a grid and to straight lines", "Real sizes: type a length, a place or a total width", "Finds the edge of a shape in a picture", "Shows how many units would fit while you draw", "Undo, redo, and your last drawing is kept"],
      requires: ["registerBorderMaker", "openPluginModal", "watchCanvas", "fitCanvas", "board", "limits"]
    },
    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== (fn === "board" || fn === "limits" ? "object" : "function"));
      return { ok: missing.length === 0, missing };
    },
    dryRun() { return { ok: true, preview: "A window with a grid to draw a border on." }; },

    mount(api) {
      const K = api.kernel, B = api.board, KEEP = "playced_drawing_v1";
      const make = (tag, text, css) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (css) e.style.cssText = css; if (tag === "button") e.type = "button"; return e; };
      const keep = (points) => { try { localStorage.setItem(KEEP, JSON.stringify(points)); } catch (e) {} }, kept = () => { try { const p = JSON.parse(localStorage.getItem(KEEP)); return Array.isArray(p) && p.length < 1e5 && p.length > 2 && p.every(q => Array.isArray(q) && Number.isFinite(q[0]) && Number.isFinite(q[1])) ? p.map(q => [q[0], q[1]]) : null; } catch (e) { return null; } };
      const WRONG = { TOO_FEW: () => "A border needs three corners or more.", CROSSING: n => n === 1 ? "Two sides cross or touch. They are red in the drawing." : "Some sides cross or touch. They are red in the drawing.", FLAT: () => "This border has no room inside.", NOT_POINTS: () => "This border cannot be read." };

      function open(desk) {
        const settings = desk.settings, u = desk.unit ? K.LENGTH_UNITS[desk.unit] : null, per = u ? u.per : 1, label = u ? ", " + u.label : "";
        const say = v => K.lengthText(v, settings.length, desk.unit), typed = v => String(+(v / per).toFixed(u ? u.digits : 3)), n = v => v.toLocaleString("en-US"), many = (v, one) => n(v) + " " + one + (v === 1 ? "" : "s");
        // The size to begin with is that of the container chosen now.
        const corners = K.shapeVertices(settings.shape, settings.R, settings.polygon, settings), begin = corners ? B.boxOf(corners).size : [2 * settings.R, 2 * settings.R], usual = begin.map(v => v > 0 ? v : 200);
        const old = kept();                                // before this drawing takes its place
        let now = desk.border ? { points: B.fromCorner(desk.border), closed: true } : { points: [], closed: false }, picked = -1, tool = "corners", at = null, picture = null, ghosts = null, spots = [], view = { x: usual[0] / 2, y: usual[1] / 2, scale: 1 }, stroke = null, told = "";
        const past = B.history(now);

        api.openPluginModal('<div id="boardWindow"></div>', { wide: true });
        const root = document.getElementById("boardWindow"); root.style.cssText = "padding:14px 16px;font-size:13px;line-height:1.5;";
        const head = make("div", undefined, "display:flex;align-items:center;gap:10px;margin-bottom:10px;"), shut = make("button", "Close"); shut.addEventListener("click", () => api.closePluginModal());
        head.append(make("h2", "Draw your border", "margin:0 auto 0 0;font-size:16px;"), shut);
        const cols = make("div", undefined, "display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start;"), left = make("div", undefined, "flex:2 1 380px;min-width:0;"), right = make("div", undefined, "flex:1 1 280px;min-width:0;");
        const bar = make("div", undefined, "display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px;"), cvs = make("canvas", undefined, "display:block;width:100%;height:clamp(300px,min(64vh,115vw),720px);border-radius:8px;border:1px solid #334155;background:#0b1220;touch-action:none;cursor:crosshair;"), hint = make("div", "", "color:#a3b3c9;min-height:1.6em;margin-top:6px;");
        cvs.id = "boardCanvas"; cvs.tabIndex = 0; cvs.setAttribute("role", "application"); cvs.setAttribute("aria-label", "Drawing of the border. Arrow keys move the chosen corner, Tab goes to the next one, Delete removes it. Every size can be typed beside it."); hint.id = "boardHint"; hint.setAttribute("role", "status");
        left.append(bar, cvs, hint); cols.append(left, right); root.append(head, cols);

        // --- From the drawing to the screen and back
        const box = () => ({ w: cvs.clientWidth || 600, h: cvs.clientHeight || 400 }), X = x => (x - view.x) * view.scale + box().w / 2, Y = y => box().h / 2 - (y - view.y) * view.scale, from = e => { const r = cvs.getBoundingClientRect(); return [(e.clientX - r.left - box().w / 2) / view.scale + view.x, (box().h / 2 - (e.clientY - r.top)) / view.scale + view.y]; };
        const nice = least => { const v = least / per, ten = Math.pow(10, Math.floor(Math.log10(v))); return ([1, 2, 5, 10].find(k => k * ten >= v * 0.999) || 10) * ten * per; }, grid = () => nice(14 / view.scale);
        const picBox = () => { const w = picture.width, h = w * picture.image.height / picture.image.width; return { x: picture.x - w / 2, y: picture.y - h / 2, w, h }; };
        function fitView() {
          const all = now.points.slice(); if (picture) { const p = picBox(); all.push([p.x, p.y], [p.x + p.w, p.y + p.h]); } if (all.length < 2) all.push([0, 0], usual);
          const b = B.boxOf(all), s = box(); view = { x: b.middle[0], y: b.middle[1], scale: Math.min((s.w - 90) / Math.max(b.size[0], 1e-6), (s.h - 70) / Math.max(b.size[1], 1e-6)) }; paint();
        }
        function zoom(f, p) { const q = p || [view.x, view.y], next = Math.max(1e-4, Math.min(1e5, view.scale * f)), k = view.scale / next; view = { x: q[0] + (view.x - q[0]) * k, y: q[1] + (view.y - q[1]) * k, scale: next }; paint(); }

        // --- Changing the drawing. Every change is one step back.
        function set(points, closed, pick) { now = { points, closed: closed && points.length > 2 }; picked = pick === undefined ? Math.min(picked, points.length - 1) : pick; past.push(now); if (now.closed && !B.problems(points).length) keep(points); look(); }
        function step(back) { now = back ? past.undo() : past.redo(); picked = Math.min(picked, now.points.length - 1); look(); }
        const snapStep = () => snapOn.checked ? (parseFloat(gridEvery.value) > 0 ? parseFloat(gridEvery.value) * per : grid()) : 0;
        const snapped = (p, prev, reach) => B.snap(p, { step: snapStep(), from: prev, straight: straight.checked, reach });

        // --- The tools above the drawing
        const button = (box, id, text, act, title) => { const b = make("button", text, "padding:5px 10px;"); b.id = id; if (title) b.title = title; b.addEventListener("click", act); box.appendChild(b); return b; };
        const TOOLS = [["corners", "Corners", "Click corner after corner. Drag one to move it"], ["hand", "Draw by hand", "Hold and draw the whole border in one go"]], tools = {};
        TOOLS.forEach(([id, name, title]) => { tools[id] = button(bar, "boardTool-" + id, name, () => choose(id), title); });
        const undo = button(bar, "boardUndo", "Undo", () => step(true), "Ctrl + Z"), redo = button(bar, "boardRedo", "Redo", () => step(false), "Ctrl + Y");
        button(bar, "boardEmpty", "Start over", () => { told = ""; choose("corners"); set([], false, -1); });
        const space = make("span", undefined, "flex:1 1 0;"); bar.appendChild(space); button(bar, "boardOut", "\u2212", () => zoom(1 / 1.3), "Smaller").setAttribute("aria-label", "Zoom out"); button(bar, "boardIn", "+", () => zoom(1.3), "Larger").setAttribute("aria-label", "Zoom in"); button(bar, "boardFit", "Show all", fitView);
        function choose(id) { tool = id; spots = []; stroke = null; told = ""; look(); }

        // --- Beside the drawing
        const group = (title, shut) => { const f = make(shut ? "details" : "fieldset", undefined, "border:1px solid #334155;border-radius:8px;padding:8px 10px;margin:0 0 10px;min-width:0;"), t = make(shut ? "summary" : "legend", title, "font-weight:700;padding:0 4px;" + (shut ? "cursor:pointer;" : "")); f.appendChild(t); right.appendChild(f); return f; };
        const line = (box) => { const r = make("div", undefined, "display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;margin:4px 0;"); box.appendChild(r); return r; };
        const number = (row, id, text, act, title) => { const l = make("label", text), e = make("input", undefined, "width:84px;"); e.type = "number"; e.step = "any"; e.id = id; l.htmlFor = id; if (title) l.title = e.title = title; if (act) e.addEventListener("change", () => { const v = parseFloat(e.value); if (Number.isFinite(v)) act(v * per); else look(); }); row.append(l, e); return e; };
        const tick = (row, id, text, on, act) => { const l = make("label"), e = make("input"); e.type = "checkbox"; e.id = id; e.checked = on; e.addEventListener("change", act); l.append(e, " " + text); row.appendChild(l); return e; };

        const answer = make("div", undefined, "border-radius:8px;padding:10px;margin-bottom:10px;"), use = make("button", "Use this border", "background:#22c55e;color:#052e16;border:none;padding:8px 14px;font-weight:700;"), answerText = make("div", undefined, "margin-bottom:8px;"); answer.id = "boardAnswer"; answerText.setAttribute("role", "status"); use.id = "boardUse";
        use.addEventListener("click", () => { desk.use(now.points); api.closePluginModal(); }); answer.append(answerText, use); right.appendChild(answer);

        const starts = group("Start from"), startRow = line(starts);
        if (old && !desk.border) button(startRow, "boardLast", "Your last drawing", () => { set(old, true, -1); fitView(); });
        B.STARTS.forEach(s => button(startRow, "boardStart-" + s.id, s.name, () => { const b = now.closed && B.boxOf(now.points), size = b && b.size.every(v => v > 0) ? b.size : usual; told = ""; choose("corners"); set(s.make(size[0], size[1]), true, -1); fitView(); }));

        const sizes = group("Size" + label), sizeRow = line(sizes);
        const stretch = (k, v) => { const b = B.boxOf(now.points); if (!(v > 0) || !b || !(b.size[k] > 0)) return look(); set(now.points.map(p => { const q = p.slice(); q[k] = +(b.min[k] + (p[k] - b.min[k]) * v / b.size[k]).toFixed(6); return q; }), now.closed); fitView(); };
        const wide = number(sizeRow, "boardWide", "Width", v => stretch(0, v), "The whole border from left to right. Type another size to stretch it"), high = number(sizeRow, "boardHigh", "Height", v => stretch(1, v), "The whole border from bottom to top. Type another size to stretch it");
        const roundRow = line(sizes), roundBy = number(roundRow, "boardRound", "Round every corner by", null, "The radius of the round"); button(roundRow, "boardRoundGo", "Round", () => { const r = parseFloat(roundBy.value) * per; if (r > 0) set(B.roundCorners(now.points, r), true, -1); });

        const corner = group("Corner"), which = make("div", "", "color:#a3b3c9;"), placeRow = line(corner), nextRow = line(corner); corner.insertBefore(which, placeRow);
        const moveTo = (i, p) => set(now.points.map((q, k) => k === i ? p : q), now.closed, picked);
        const cx = number(placeRow, "boardX", "Across", v => { if (picked >= 0) moveTo(picked, [v, now.points[picked][1]]); }, "From the left"), cy = number(placeRow, "boardY", "Up", v => { if (picked >= 0) moveTo(picked, [now.points[picked][0], v]); }, "From the bottom");
        const drop = button(placeRow, "boardDrop", "Remove", () => remove());
        const long = number(nextRow, "boardLong", "To the next: length", () => along()), turn = number(nextRow, "boardTurn", "direction", null, "In degrees: 0 is to the right, 90 is up, 180 to the left, 270 down"); turn.addEventListener("change", along); const add = button(nextRow, "boardAdd", "Add corner", () => {
          const l = parseFloat(long.value) * per, d = parseFloat(turn.value); if (!(l > 0)) { long.focus(); return; } const base = now.points.length ? now.points[now.points.length - 1] : [0, 0], q = B.toward(base, l, Number.isFinite(d) ? d : 0); if (now.points.length > 2 && same(q, now.points[0])) set(now.points, true, -1); else set((now.points.length ? now.points : [[0, 0]]).concat([q]), false, -1); fitView(); long.focus(); });
        function along() { if (!now.closed && (picked < 0 || picked === now.points.length - 1)) return; const i = picked, j = (i + 1) % now.points.length, l = parseFloat(long.value) * per, d = parseFloat(turn.value); if (i >= 0 && l > 0 && Number.isFinite(d)) moveTo(j, B.toward(now.points[i], l, d)); else look(); }
        function remove() { if (picked < 0) return; const left_ = now.points.filter((_, i) => i !== picked); set(left_, now.closed, left_.length ? Math.min(picked, left_.length - 1) : -1); }

        const help = group("Help lines"), h1 = line(help), h2 = line(help), h3 = line(help), h4 = line(help);
        const snapOn = tick(h1, "boardSnap", "Snap to the grid", true, () => paint()), gridEvery = number(h2, "boardGrid", "Grid every" + label, null, "Empty: it follows the zoom"); gridEvery.placeholder = "auto"; gridEvery.addEventListener("input", () => paint());
        const straight = tick(h3, "boardStraight", "Snap to level, upright and slanted lines", true, () => paint()), showUnits = tick(h4, "boardUnits", "Show how units would fill it in rows", true, () => look());

        const pics = group("From a picture", true), fileRow = line(pics), file = make("input", undefined, "max-width:100%;"), picRow = line(pics), fade = make("input", undefined, "width:120px;"), fadeLabel = make("label", "Visible"), toneRow = line(pics), tone = make("input", undefined, "width:120px;"), toneLabel = make("label", "Colours that count as the same");
        file.type = "file"; file.accept = "image/png, image/jpeg, image/webp"; file.id = "boardFile"; file.setAttribute("aria-label", "Picture to trace"); fileRow.appendChild(file); pics.insertBefore(make("div", "It stays on this device.", "color:#a3b3c9;"), fileRow);
        [["find", "Find the shape", "Click on the shape and its edge is found"], ["scale", "Set its size", "Click two points whose distance you know"], ["shift", "Move the picture", "Drag it under your drawing"]].forEach(([id, name, title]) => { tools[id] = button(picRow, "boardTool-" + id, name, () => choose(id), title); });
        fade.type = "range"; fade.min = "0"; fade.max = "1"; fade.step = "0.05"; fade.value = "0.55"; fade.id = "boardFade"; fadeLabel.htmlFor = "boardFade"; fade.addEventListener("input", () => paint());
        tone.type = "range"; tone.min = "4"; tone.max = "160"; tone.value = "48"; tone.id = "boardTone"; toneLabel.htmlFor = "boardTone"; toneLabel.title = "To the right takes in more, to the left less"; toneRow.append(toneLabel, tone, fadeLabel, fade); tone.addEventListener("change", () => { if (lastFind) find(lastFind); });
        button(toneRow, "boardNoPicture", "Remove picture", () => { picture = null; lastFind = null; file.value = ""; choose("corners"); });
        const distRow = line(pics), distance = number(distRow, "boardDistance", "Distance between the two points" + label, v => { if (spots.length !== 2 || !(v > 0)) return; const [a, b] = spots, d = Math.hypot(b[0] - a[0], b[1] - a[1]), k = v / d; picture.x = a[0] + (picture.x - a[0]) * k; picture.y = a[1] + (picture.y - a[1]) * k; picture.width *= k; lastFind = null; choose("corners"); told = "The picture has its real size now."; fitView(); look(); });
        file.addEventListener("change", () => { const f = file.files[0]; if (!f) return; const reader = new FileReader(); reader.onload = () => { const img = new Image(); img.onload = () => { if (root.isConnected) take(img); }; img.onerror = () => { told = "This picture cannot be read."; look(); }; img.src = reader.result; }; reader.readAsDataURL(f); });
        let lastFind = null;
        function take(img) {
          const k = Math.min(1, 1600 / Math.max(img.width, img.height)), c = document.createElement("canvas"); c.width = Math.max(1, Math.round(img.width * k)); c.height = Math.max(1, Math.round(img.height * k)); c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
          const b = now.points.length > 1 ? B.boxOf(now.points) : { middle: [usual[0] / 2, usual[1] / 2], size: usual }, width = Math.max(b.size[0], b.size[1] * c.width / c.height); picture = { image: c, x: b.middle[0], y: b.middle[1], width }; choose("find"); fitView();
        }
        function find(p) {
          const b = picBox(), k = picture.image.width / b.w, s = B.shapeAt(picture.image.getContext("2d").getImageData(0, 0, picture.image.width, picture.image.height), (p[0] - b.x) * k, (b.y + b.h - p[1]) * k, parseFloat(tone.value)); if (!s) { told = "Click inside the picture."; look(); return; }
          lastFind = p; let slack = 1.3, q = B.simplify(s.points, slack); while (q.length > 400) { slack *= 1.5; q = B.simplify(s.points, slack); }
          if (q.length < 3 || s.dots < 12) { told = "There is no shape there, only a dot. Click on another part, or let more colours count."; look(); return; }
          told = s.atEdge ? "This shape runs to the edge of the picture. If that is the background, click on the shape itself." : "Found. If it took in too much or too little, move the slider for colours."; set(q.map(v => [+(b.x + v[0] / k).toFixed(6), +(b.y + b.h - v[1] / k).toFixed(6)]), true, -1);
        }

        // --- Mouse, pen and fingers. A short press is a click; a longer drag on empty ground moves the view.
        const down = new Map(); let grab = null;
        const reachOf = e => (e.pointerType === "touch" ? 20 : 13) / view.scale, same = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]) < 1e-6;
        cvs.addEventListener("pointerdown", e => {
          if (e.button > 1) return; e.preventDefault(); cvs.focus({ preventScroll: true }); try { cvs.setPointerCapture(e.pointerId); } catch (x) {} down.set(e.pointerId, [e.clientX, e.clientY]);
          if (down.size === 2) { if (stroke) { stroke = null; paint(); } if (grab && grab.what === "corner") { now = past.now(); } const [a, b] = [...down.values()]; grab = { what: "pinch", wide: Math.hypot(a[0] - b[0], a[1] - b[1]) }; return; }
          const p = from(e), i = tool === "corners" ? B.nearest(now.points, p, reachOf(e)) : -1; at = p;
          if (tool === "hand") { stroke = [p]; grab = { what: "stroke" }; return; }
          grab = { what: e.button === 1 ? "view" : tool === "shift" ? "picture" : i >= 0 ? "corner" : "empty", i, p, x: e.clientX, y: e.clientY, view: Object.assign({}, view), pic: picture && [picture.x, picture.y], moved: false };
        });
        cvs.addEventListener("pointermove", e => {
          const p = at = from(e);
          if (down.has(e.pointerId)) down.set(e.pointerId, [e.clientX, e.clientY]);
          if (!grab) { paint(); return; }
          if (grab.what === "pinch") { if (down.size === 2) { const [a, b] = [...down.values()], w = Math.hypot(a[0] - b[0], a[1] - b[1]), mid = from({ clientX: (a[0] + b[0]) / 2, clientY: (a[1] + b[1]) / 2 }); if (w > 5 && grab.wide > 5) zoom(w / grab.wide, mid); grab.wide = w; } return; }
          if (grab.what === "stroke") { const l = stroke && stroke[stroke.length - 1]; if (l && Math.hypot(p[0] - l[0], p[1] - l[1]) * view.scale > 2.5) { stroke.push(p); paint(); } return; }
          if (!grab.moved && Math.hypot(e.clientX - grab.x, e.clientY - grab.y) < 5) return; grab.moved = true;
          if (grab.what === "corner") {
            const v = now.points, k = grab.i, prev = v[k - 1] || (now.closed ? v[v.length - 1] : null), next = v[k + 1] || (now.closed ? v[0] : null), r = 6 / view.scale; let s = snapped(p, prev, r); if (!s.line && next) { const t = snapped(p, next, r); if (t.line) s = t; }
            now.points = v.map((q, j) => j === k ? s.at : q); picked = k; look(true);
          } else if (grab.what === "picture" && picture) { picture.x = grab.pic[0] + (e.clientX - grab.x) / view.scale; picture.y = grab.pic[1] - (e.clientY - grab.y) / view.scale; lastFind = null; paint(); }
          else { view.x = grab.view.x - (e.clientX - grab.x) / view.scale; view.y = grab.view.y + (e.clientY - grab.y) / view.scale; paint(); }
        });
        const let_go = (e, stopped) => {
          down.delete(e.pointerId); const g = grab, p = from(e); if (!g || g.what === "pinch") { if (!down.size) grab = null; return; } grab = null;
          if (stopped) { now = past.now(); stroke = null; look(); return; }
          if (g.what === "stroke") {
            const q = stroke ? B.simplify(B.tidy(stroke), 2.5 / view.scale) : []; stroke = null; if (q.length > 2 && Math.abs(B.areaOf(q)) * view.scale * view.scale > 60) { choose("corners"); set(q.map(v => v.map(t => +t.toFixed(6))), true, -1); } else { told = "Hold the button down and go all the way round."; look(); } return;
          }
          if (g.moved) { if (g.what === "corner") set(now.points, now.closed, g.i); return; }
          click(p, g.i, reachOf(e));
        };
        cvs.addEventListener("pointerup", e => let_go(e, false)); cvs.addEventListener("pointercancel", e => let_go(e, true)); cvs.addEventListener("pointerleave", () => { if (!grab) { at = null; paint(); } });
        cvs.addEventListener("wheel", e => { e.preventDefault(); zoom(Math.exp(-Math.max(-100, Math.min(100, e.deltaY)) * 0.0022), from(e)); }, { passive: false });
        function click(p, i, reach) {
          if (tool === "find" && picture) { find(p); return; }
          if (tool === "scale" && picture) { spots = spots.length === 2 ? [p] : spots.concat([p]); look(); if (spots.length === 2) { distance.value = ""; distance.focus(); } return; }
          if (tool !== "corners") return; told = "";
          if (i >= 0) { if (!now.closed && i === 0 && now.points.length > 2) set(now.points, true, -1); else { picked = i; look(); } return; }
          if (!now.closed) { const v = now.points, s = snapped(p, v[v.length - 1] || null, 6 / view.scale); if (v.length > 2 && same(s.at, v[0])) set(v, true, -1); else if (!v.some(q => same(q, s.at))) set(v.concat([s.at]), false, v.length); return; }
          const near = B.nearestSide(now.points, p, reach);
          if (!near) { picked = -1; look(); return; }
          const a = now.points[near.side], b = now.points[(near.side + 1) % now.points.length], g = B.snap(near.at, { step: snapStep() }).at, on = B.nearestSide([a, b], g, 1e-6, true) && [a, b].every(q => Math.hypot(q[0] - g[0], q[1] - g[1]) > 1e-9);      // on a level or upright side a new corner still sits on the grid
          set(now.points.slice(0, near.side + 1).concat([(on ? g : near.at).map(v => +v.toFixed(6))], now.points.slice(near.side + 1)), true, near.side + 1);
        }
        root.addEventListener("keydown", e => {
          const typing = /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName) && e.target.type !== "checkbox" && e.target.type !== "range", key = e.key.toLowerCase();
          if ((e.ctrlKey || e.metaKey) && !typing && (key === "z" || key === "y")) { e.preventDefault(); step(key === "z" && !e.shiftKey); return; }
          if (e.target !== cvs) return; const move = { arrowleft: [-1, 0], arrowright: [1, 0], arrowup: [0, 1], arrowdown: [0, -1] }[key];
          if (key === "tab" && now.points.length && !e.altKey) { const next = picked + (e.shiftKey ? -1 : 1); if (next >= 0 && next < now.points.length) { e.preventDefault(); picked = next; look(); } }      // past the last corner, Tab leaves the drawing
          else if (move && picked >= 0) { e.preventDefault(); const d = snapStep() || 1 / view.scale; moveTo(picked, now.points[picked].map((v, k) => +(v + move[k] * d).toFixed(6))); }
          else if ((key === "delete" || key === "backspace") && picked >= 0) { e.preventDefault(); remove(); }
          else if (key === "enter" && !now.closed && now.points.length > 2) { e.preventDefault(); set(now.points, true, -1); }
        });

        // --- What it says and shows
        let later = null, bad = [];
        function look(quick) {
          const v = now.points, b = v.length > 1 ? B.boxOf(v) : null, i = picked, open_ = !now.closed; bad = now.closed || v.length > 2 ? B.problems(v) : [];
          Object.keys(tools).forEach(k => { tools[k].setAttribute("aria-pressed", String(tool === k)); tools[k].style.outline = tool === k ? "2px solid #38bdf8" : ""; });
          undo.disabled = !past.canUndo(); redo.disabled = !past.canRedo(); picRow.hidden = toneRow.hidden = !picture; distRow.hidden = !(tool === "scale" && spots.length === 2); for (const r of [picRow, toneRow, distRow]) r.style.display = r.hidden ? "none" : "flex";
          const fill = (e, t) => { if (document.activeElement !== e || !quick) e.value = t; };
          fill(wide, b ? typed(b.size[0]) : ""); fill(high, b ? typed(b.size[1]) : ""); [wide, high, roundBy].forEach(e => { e.disabled = !now.closed; });
          which.textContent = i >= 0 ? "Corner " + (i + 1) + " of " + v.length : open_ ? (v.length ? "Type the next one, or click it" : "Type how far the first side goes, or click") : "Click a corner to change it, or a side to add one"; placeRow.style.display = i >= 0 ? "flex" : "none";
          if (i >= 0) { fill(cx, typed(v[i][0])); fill(cy, typed(v[i][1])); }
          const last = open_ && (i < 0 || i === v.length - 1), to = i >= 0 && !last ? B.bearing(v[i], v[(i + 1) % v.length]) : null; nextRow.style.display = i >= 0 || open_ ? "flex" : "none"; add.style.display = last ? "" : "none"; if (to) { fill(long, typed(to.length)); fill(turn, String(+to.degrees.toFixed(3))); } else if (!quick && document.activeElement !== turn) long.value = "";
          hint.textContent = told || { corners: open_ ? (v.length > 2 ? "Click the first corner to close the border." : v.length ? "Click the next corner." : "Click where the first corner goes, or start from a shape.") : "Drag a corner to move it. Click a side to add a corner. Drag the background to look around.",
            hand: "Hold and draw the border in one go." + (v.length ? " It takes the place of the drawing you have." : ""), find: "Click on the shape in the picture.", scale: spots.length === 2 ? "Type the distance between the two points." : spots.length ? "Click the second point." : "Click two points whose distance you know.", shift: "Drag the picture into place." }[tool];
          clearTimeout(later); if (quick) { later = setTimeout(judge, 90); } else judge();
          paint();
        }
        function judge() {
          const v = now.points, good = v.length > 2 && !bad.length; ghosts = null; let html = [];
          if (!good) html = [make("strong", v.length > 2 || now.closed ? "This border cannot be used yet" : "Your border"), make("div", bad.length ? WRONG[bad[0].code]((bad[0].sides || []).length) : "Three corners or more make a border.")];
          else {
            const s = B.settle(v), b = B.boxOf(v), req = K.requestFrom(Object.assign({}, settings, { shape: "custom", polygon: s.points, R: s.R, bounded: true, solveMode: "fill" })), see = api.limits.previews(req.container, settings.r0, req.config.tolerance);
            html = [make("strong", "Is this your border?"), make("div", say(b.size[0]) + " by " + say(b.size[1]) + ", " + many(s.points.length, "corner") + ", " + (settings.length === "mm" ? K.areaText(Math.abs(B.areaOf(v)), "mm", desk.unit) : n(Math.round(Math.abs(B.areaOf(v)))) + " in area") + ".")];
            if (see) { const c = see.rows && see.rows.length; html.push(make("div", c === 0 && see.limit === 0 ? "Not even one unit fits. Units are " + say(2 * settings.r0) + " across." : (see.rows ? "In rows it would hold " + many(c, "unit") + " of " + say(2 * settings.r0) + " across. " : "") + "More than " + n(see.limit) + " can never fit.", "color:#a3b3c9;")); if (see.rows && showUnits.checked) ghosts = see.rows.map(p => [p[0] + b.middle[0], p[1] + b.middle[1]]); }
          }
          answerText.replaceChildren(...html); answer.style.cssText += good ? "background:#052e1666;border:1px solid #166534;" : bad.length ? "background:#450a0a66;border:1px solid #991b1b;" : "background:#1e293b;border:1px solid #475569;"; use.disabled = !good; use.style.opacity = good ? "1" : "0.45"; paint();
        }
        function paint() {
          if (!cvs.isConnected) return; const fit = api.fitCanvas(cvs), ctx = cvs.getContext("2d"), w = fit.w, h = fit.h, v = now.points, g = grid(), big = nice(70 / view.scale); ctx.setTransform(fit.dpr, 0, 0, fit.dpr, 0, 0); ctx.clearRect(0, 0, w, h); ctx.lineJoin = "round";
          const lo = [view.x - w / 2 / view.scale, view.y - h / 2 / view.scale], hi = [view.x + w / 2 / view.scale, view.y + h / 2 / view.scale];
          if (picture) { const p = picBox(); ctx.globalAlpha = parseFloat(fade.value); ctx.drawImage(picture.image, X(p.x), Y(p.y + p.h), p.w * view.scale, p.h * view.scale); ctx.globalAlpha = 1; }
          const lines = (every, color) => { ctx.strokeStyle = color; ctx.lineWidth = 1; ctx.beginPath(); for (let k = Math.ceil(lo[0] / every); k * every <= hi[0]; k++) { const x = Math.round(X(k * every)) + 0.5; ctx.moveTo(x, 0); ctx.lineTo(x, h); } for (let k = Math.ceil(lo[1] / every); k * every <= hi[1]; k++) { const y = Math.round(Y(k * every)) + 0.5; ctx.moveTo(0, y); ctx.lineTo(w, y); } ctx.stroke(); };
          const own = parseFloat(gridEvery.value) * per; lines(own > 0 && own * view.scale > 5 ? own : g, "rgba(148,163,184,0.10)"); lines(big, "rgba(148,163,184,0.24)");
          ctx.strokeStyle = "rgba(148,163,184,0.5)"; ctx.beginPath(); ctx.moveTo(X(0), 0); ctx.lineTo(X(0), h); ctx.moveTo(0, Y(0)); ctx.lineTo(w, Y(0)); ctx.stroke();
          const text = (t, x, y, color, align) => { ctx.textAlign = align || "center"; ctx.lineWidth = 3; ctx.strokeStyle = "rgba(9,13,22,0.85)"; ctx.strokeText(t, x, y); ctx.fillStyle = color; ctx.fillText(t, x, y); };
          ctx.font = "11px system-ui, sans-serif"; for (let k = Math.ceil(lo[0] / big); k * big <= hi[0]; k++) if (X(k * big) > 24) text(typed(k * big), X(k * big), h - 5, "#a3b3c9"); for (let k = Math.ceil(lo[1] / big); k * big <= hi[1]; k++) if (Y(k * big) < h - 18) text(typed(k * big), 4, Y(k * big) + 4, "#a3b3c9", "left");
          if (ghosts) { const r = settings.r0 * view.scale; ctx.fillStyle = "rgba(34,197,94,0.16)"; ctx.strokeStyle = "rgba(34,197,94,0.45)"; ctx.lineWidth = 1; ghosts.forEach(p => { ctx.beginPath(); ctx.arc(X(p[0]), Y(p[1]), r, 0, 2 * Math.PI); ctx.fill(); if (r > 3) ctx.stroke(); }); }
          const path = (list, close) => { ctx.beginPath(); list.forEach((p, i) => i ? ctx.lineTo(X(p[0]), Y(p[1])) : ctx.moveTo(X(p[0]), Y(p[1]))); if (close) ctx.closePath(); };
          if (v.length) { path(v, now.closed); if (now.closed) { ctx.fillStyle = "rgba(56,189,248,0.10)"; ctx.fill("evenodd"); } ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2; ctx.stroke(); }
          const cross = B.crossings(v, !now.closed); if (cross.length) { ctx.strokeStyle = "#f87171"; ctx.lineWidth = 3.5; new Set(cross.flat()).forEach(i => { path([v[i], v[(i + 1) % v.length]]); ctx.stroke(); }); }
          if (stroke) { path(stroke); ctx.strokeStyle = "#fbbf24"; ctx.lineWidth = 2; ctx.stroke(); }
          const measure = (a, b, color) => { const l = Math.hypot(b[0] - a[0], b[1] - a[1]); if (l * view.scale > 44) text(say(l), (X(a[0]) + X(b[0])) / 2 + (b[1] - a[1]) / l * outer * (9 + 0.28 * ctx.measureText(say(l)).width), (Y(a[1]) + Y(b[1])) / 2 + (b[0] - a[0]) / l * outer * 13 + 4, color); };
          ctx.font = "600 12px system-ui, sans-serif"; const outer = now.closed && B.areaOf(v) < 0 ? -1 : 1, mine = i => picked >= 0 && (i === picked || (i + 1) % v.length === picked); for (let i = 0; i < v.length - (now.closed ? 0 : 1); i++) if (v.length <= 24 || mine(i)) measure(v[i], v[(i + 1) % v.length], mine(i) ? "#fde68a" : "#bae6fd");
          if (tool === "corners" && !now.closed && at && v.length && !grab) {                      // the side that a click would make
            const a = v[v.length - 1], close = v.length > 2 && B.nearest(v.slice(0, 1), at, 13 / view.scale) === 0, s = close ? { at: v[0], line: null } : snapped(at, a, 6 / view.scale); ctx.setLineDash([5, 4]); path([a, s.at]); ctx.strokeStyle = s.line ? "#4ade80" : "#94a3b8"; ctx.lineWidth = 1.5; ctx.stroke(); ctx.setLineDash([]); ctx.beginPath(); ctx.arc(X(s.at[0]), Y(s.at[1]), 3.5, 0, 7); ctx.fillStyle = "#e2e8f0"; ctx.fill(); measure(a, s.at, "#e2e8f0");
          }
          const dot = v.length > 60 ? 2.5 : 5; v.forEach((p, i) => { ctx.beginPath(); ctx.arc(X(p[0]), Y(p[1]), i === picked ? 7 : !now.closed && i === 0 && v.length > 2 ? 8 : dot, 0, 7); ctx.fillStyle = i === picked ? "#fbbf24" : !now.closed && i === 0 && v.length > 2 ? "#22c55e" : "#e2e8f0"; ctx.fill(); ctx.strokeStyle = "#0b1220"; ctx.lineWidth = 1.5; ctx.stroke(); });
          if (tool === "scale" && spots.length) { ctx.strokeStyle = "#fbbf24"; ctx.lineWidth = 2; if (spots.length === 2) { path(spots); ctx.stroke(); } spots.forEach(p => { ctx.beginPath(); ctx.moveTo(X(p[0]) - 7, Y(p[1])); ctx.lineTo(X(p[0]) + 7, Y(p[1])); ctx.moveTo(X(p[0]), Y(p[1]) - 7); ctx.lineTo(X(p[0]), Y(p[1]) + 7); ctx.stroke(); }); }
        }
        api.watchCanvas(cvs, paint); fitView(); look(); cvs.focus({ preventScroll: true });
      }
      api.registerBorderMaker({ id: "drawing-board", apiVersion: 1, name: "Draw your own", again: "Change it", open });
    }
  };

  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);
