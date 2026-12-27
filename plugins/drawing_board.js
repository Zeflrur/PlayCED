// @visualTitle: Drawing Board
// Plugin: drawing_board.js — The mini studio: the window, the drawing with its steps back, and the room for its parts
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
//
// The tools, their settings and the panels are parts of their own (contract 35). The built-in ones are in studio_tools.js. This file
// keeps only what none of them may lose: the drawing, undo, what was closed without being used, "Use", "Close" and "Arrange".
(function(FDIP) {
  const MODULE = {
    meta: {
      name: "drawing_board", version: "2.1.1",
      title: "Mini studio", summary: "The window to draw your own border, areas to keep free and units. Its tools are parts that can be arranged, left out or replaced.",
      features: ["One window for the container, the areas and the unit", "Tools at the left, what the chosen one can do at the right", "Shows how many units would fit while you draw", "Shows how a unit fits together with others", "Undo, redo, and your last drawing is kept", "A menu on right-click", "Arrange: your own order of tools and panels"],
      requires: ["registerBorderMaker", "openPluginModal", "watchCanvas", "fitCanvas", "unitPath", "getSettings", "setSettings", "getStudioParts", "arrangeStudio", "color", "board", "limits"]
    },
    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== (fn === "board" || fn === "limits" ? "object" : "function"));
      return { ok: missing.length === 0, missing };
    },
    dryRun() { return { ok: true, preview: "A window with a grid to draw a border on." }; },

    mount(api) {
      const C = api.color, K = api.kernel, B = api.board, KEEP = "playced_drawing_v1", KEEP_UNIT = "playced_unit_drawing_v1", UNFOLDED = "playced_studio_open_v1";
      const make = (tag, text, css) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (css) e.style.cssText = css; if (tag === "button") e.type = "button"; return e; };
      const icon = (d, size) => { const g = document.createElementNS("http://www.w3.org/2000/svg", "svg"), p = document.createElementNS("http://www.w3.org/2000/svg", "path"); g.setAttribute("viewBox", "0 0 24 24"); g.setAttribute("width", size || 22); g.setAttribute("height", size || 22); g.setAttribute("aria-hidden", "true"); p.setAttribute("d", d); p.setAttribute("fill", "none"); p.setAttribute("stroke", "currentColor"); p.setAttribute("stroke-width", "1.7"); p.setAttribute("stroke-linejoin", "round"); p.setAttribute("stroke-linecap", "round"); g.append(p); return g; };
      const keep = (d, slot) => { try { localStorage.setItem(slot, JSON.stringify(d)); } catch (e) {} }, remembered = (slot) => { try { return JSON.parse(localStorage.getItem(slot)); } catch (e) { return null; } };
      const kept = (slot) => {                                 // { points, zones }, or null when there is nothing usable
        try {
          const d = remembered(slot), p = Array.isArray(d) ? d : d && d.points, z = d && Array.isArray(d.zones) ? d.zones : []; if (!Array.isArray(p) || p.length > 1e5 || B.problems(p).length || z.some(q => B.zoneProblems(q).length)) return null;
          return { points: p.map(q => [q[0], q[1]]), zones: z.map(q => B.moveZone(q, 0, 0)) };
        } catch (e) { return null; }
      };
      const WRONG = { TOO_FEW: () => "A border needs three corners or more.", CROSSING: n => n === 1 ? "Two sides cross or touch. They are red in the drawing." : "Some sides cross or touch. They are red in the drawing.", FLAT: () => "This border has no room inside.", NOT_POINTS: () => "This border cannot be read." };
      const STYLE = `
        .modal.wide:has(> #boardWindow.large) { width: 100vw; max-width: none; height: 100vh; max-height: none; border-radius: 0; border: none; }
        #boardWindow { box-sizing: border-box; height: 100%; display: flex; flex-direction: column; gap: 10px; padding: 12px; font-size: 13px; line-height: 1.5; }
        #boardTop { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px; } #boardTop h2 { margin: 0; font-size: 16px; } #boardTop > .end { margin-left: auto; }
        .studio-group { display: flex; flex-wrap: wrap; gap: 4px; align-items: center; border-left: 1px solid var(--edge); padding-left: 14px; } .studio-group button { padding: 5px 10px; }
        #boardWindow [aria-pressed=true] { background: var(--chosen); border-color: var(--sky); } #boardWindow button:disabled { opacity: 0.45; }
        #boardMain { flex: 1; min-height: 0; display: grid; grid-template-columns: auto minmax(0, 1fr) 330px; gap: 10px; }
        #boardTools { display: flex; flex-direction: column; gap: 4px; overflow: auto; } #boardTools button { width: 68px; padding: 5px 2px; display: flex; flex-direction: column; align-items: center; gap: 1px; font-size: 12px; font-weight: 400; background: transparent; border-color: transparent; flex: none; } #boardTools button[aria-pressed=true] { background: var(--chosen); border-color: var(--sky); } #boardArrange { margin-top: auto; }
        #boardDraw { min-width: 0; display: flex; flex-direction: column; } #boardCanvas { display: block; width: 100%; flex: 1 1 0; height: 0; min-height: 300px; border-radius: 8px; border: 1px solid var(--edge); background: var(--paper); touch-action: none; box-sizing: border-box; } #boardHint { color: var(--soft); min-height: 1.6em; margin-top: 6px; }
        #boardSide { min-width: 0; min-height: 0; display: flex; flex-direction: column; gap: 8px; } #boardPanels { flex: 1; min-height: 0; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; } #boardAnswer { flex: none; border-radius: 8px; padding: 10px; }
        .studio-panel { flex: none; border: 1px solid var(--edge); border-radius: 8px; padding: 8px 10px; min-width: 0; } .studio-panel > h3, .studio-panel > summary { margin: 0; font-size: 13px; font-weight: 700; } .studio-panel > summary { cursor: pointer; } .studio-panel > summary span { font-weight: 400; color: var(--soft); margin-left: 6px; } .studio-panel[open] > summary span { display: none; } .studio-panel.delve { border-color: var(--sky); } .studio-panel .leaf { border-top: 1px solid var(--edge-soft); margin-top: 8px; padding-top: 6px; } .studio-panel h4 { margin: 0; font-size: 13px; }
        .studio-line { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 8px; margin: 5px 0; } .studio-line button { padding: 5px 10px; } .studio-soft { color: var(--soft); }
        @media (max-width: 900px) { #boardWindow { height: auto; } #boardMain { grid-template-columns: minmax(0, 1fr); } #boardTools { flex-direction: row; } #boardArrange { margin: 0 0 0 auto; } #boardCanvas { flex: none; height: 56vh; } #boardPanels { overflow: visible; } }`;

      // One visit to the window can hold a border with its areas and a unit. kinds: each drawing and how to use it. fill: another unit
      // chosen here. Nothing reaches the main screen before "Use", and closing leaves everything as it was.
      let visit = null, going = false, clip = null, onMenu = null;          // clip: the shape that was copied
      function open(desk) {
        if (!going) visit = { kinds: new Map(), fill: {}, tool: null, arrange: false, large: false, focus: null }; going = false;
        const forUnit = desk.start === "unit", kind = forUnit ? "unit" : "border", mate = visit.kinds.get(forUnit ? "border" : "unit"), back = visit.kinds.get(kind), noun = forUnit ? "shape" : "border", slot = forUnit ? KEEP_UNIT : KEEP;      // one window for both: a border to fill, or one unit to fill it with
        const wrong_ = (code, n) => WRONG[code](n).replace(/border/g, noun);
        let settings, shownIn, u, per, label;
        const mix = () => { settings = K.cleanSettings(Object.assign({}, desk.settings, { length: shownIn ? "mm" : "none" }, mate && mate.ready ? mate.preview : {}, forUnit ? {} : visit.fill)); };
        const measureIn = unit => { shownIn = unit; u = unit ? K.LENGTH_UNITS[unit] : null; per = u ? u.per : 1; label = u ? ", " + u.label : ""; mix(); }; measureIn(desk.unit);
        const say = v => K.lengthText(v, settings.length, shownIn), typed = v => String(+(v / per).toFixed(u ? u.digits : 3)), n = v => v.toLocaleString("en-US"), many = (v, one) => n(v) + " " + one + (v === 1 ? "" : "s");
        // The size to begin with is that of the container chosen now.
        const corners = forUnit ? null : K.shapeVertices(settings.shape, settings.R, settings.polygon, settings), begin = forUnit ? (desk.border ? B.boxOf(desk.border).size : [2 * settings.r0, 2 * settings.r0]) : corners ? B.boxOf(corners).size : [2 * settings.R, 2 * settings.R], usual = begin.map(v => v > 0 ? v : 200);
        const old = kept(slot);                                // before this drawing takes its place
        // The drawing: a border and areas to keep free, all measured from the lower left of the border. fixed: the container of the
        // main screen is kept as it is, and only the areas are drawn. aim: what the tools work on, "border", "zones" or "unit". layer: the
        // chosen area, or -1. fresh: the next corner begins a new area.
        const home = corners ? B.boxOf(corners).min : [-settings.R, -settings.R], place = corners && settings.shape !== "custom" ? { corners: corners.map(p => [p[0] - home[0], p[1] - home[1]]) } : corners ? null : settings.shape === "custom" ? null : { circle: settings.R };
        const wantsZones = desk.start === "zones" && !forUnit, zones0 = (desk.zones || []).map(z => B.moveZone(z, -home[0], -home[1]));
        let now = back ? back.now : desk.border ? { points: B.fromCorner(desk.border), closed: true, fixed: false, zones: zones0 } : { points: [], closed: false, fixed: !!place && wantsZones, zones: zones0 }, aim = forUnit ? "unit" : wantsZones || now.fixed ? "zones" : "border", layer = -1, fresh = false, picked = -1, at = null, ghosts = null, view = { x: usual[0] / 2, y: usual[1] / 2, scale: 1 }, told = "", grab = null;
        const past = back ? back.past : B.history(now), first = back ? back.first : JSON.stringify(now), DRAFT = slot + (wantsZones ? "_areas" : "") + "_draft", stands = JSON.stringify(place), prefs = visit.prefs || (visit.prefs = { snap: true, every: 0, straight: true, units: true, along: true });
        // A drawing that was closed without being used is not gone: it waits here until one is used, or a new one takes its place.
        const waiting = back ? null : (() => {
          try {
            const d = remembered(DRAFT), at = p => Array.isArray(p) && p.length === 2 && p.every(Number.isFinite), n = d && d.now; if (!n || !Array.isArray(n.points) || !n.points.every(at) || !Array.isArray(n.zones) || n.points.length + n.zones.length > 5000) return null;
            if (!n.zones.every(z => z && (Array.isArray(z.corners) ? z.corners.every(at) : at(z.at) && z.r > 0)) || n.fixed && d.place !== stands) return null; return { points: n.points, closed: n.closed === true && n.points.length > 2, fixed: n.fixed === true, zones: n.zones };
          } catch (e) { return null; }
        })();
        const draft = () => { const same = JSON.stringify(now) === first; try { if (same || !now.points.length && !now.zones.length) localStorage.removeItem(DRAFT); else localStorage.setItem(DRAFT, JSON.stringify({ now, place: stands })); } catch (e) {} };

        // --- The window: groups above, tools at the left, the drawing, and beside it what the chosen tool can do, the panels and the answer
        api.openPluginModal("<style>" + STYLE + '</style><div id="boardWindow"></div>', { wide: true });
        const root = document.getElementById("boardWindow"), frame_ = root.parentElement, el = (tag, id, box, text) => { const e = make(tag, text); e.id = id; box.append(e); return e; }; frame_.scrollTop = 0;
        const top = el("div", "boardTop", root), title = make("h2", "Mini studio"), main = el("div", "boardMain", root), bar = el("div", "boardTools", main), left = el("div", "boardDraw", main), right = el("div", "boardSide", main), cvs = el("canvas", "boardCanvas", left), hint = el("div", "boardHint", left), panels = el("div", "boardPanels", right), answer = el("div", "boardAnswer", right);
        const shut = make("button", "Close"); shut.className = "end"; shut.addEventListener("click", () => api.closePluginModal()); top.append(title, shut); bar.setAttribute("role", "toolbar"); bar.setAttribute("aria-label", "Tools"); hint.setAttribute("role", "status");
        cvs.className = "studio-canvas"; cvs.tabIndex = 0; cvs.setAttribute("role", "application"); cvs.setAttribute("aria-label", "The drawing. Arrow keys move the chosen corner or round area, Tab goes to the next corner, Delete removes it. [ and ] turn the whole shape. Every size can be typed beside it.");
        const large = on => { visit.large = on; root.classList.toggle("large", on); };

        // --- From the drawing to the screen and back
        const box = () => ({ w: cvs.clientWidth || 600, h: cvs.clientHeight || 400 }), X = x => (x - view.x) * view.scale + box().w / 2, Y = y => box().h / 2 - (y - view.y) * view.scale, from = e => { const r = cvs.getBoundingClientRect(); return [(e.clientX - r.left - box().w / 2) / view.scale + view.x, (box().h / 2 - (e.clientY - r.top)) / view.scale + view.y]; };
        const nice = least => { const v = least / per, ten = Math.pow(10, Math.floor(Math.log10(v))); return ([1, 2, 5, 10].find(k => k * ten >= v * 0.999) || 10) * ten * per; }, grid = () => nice(14 / view.scale), reachOf = e => (e && e.pointerType === "touch" ? 20 : 13) / view.scale;
        function fitView() {
          const all = now.points.concat(outline(), ...now.zones.map(ends)); live.forEach(x => all.push(...(ask(x, "extent") || []))); if (all.length < 2) all.push([0, 0], usual);
          const b = B.boxOf(all), s = box(), room = tool.does.room || [90, 70]; view = { x: b.middle[0], y: b.middle[1], scale: (forUnit ? 0.55 : 1) * Math.min((s.w - room[0]) / Math.max(b.size[0], 1e-6), (s.h - room[1]) / Math.max(b.size[1], 1e-6)) }; paint();      // round a unit there is room for its neighbours
        }
        function zoom(f, p) { const q = p || [view.x, view.y], next = Math.max(1e-4, Math.min(1e5, view.scale * f)), k = view.scale / next; view = { x: q[0] + (view.x - q[0]) * k, y: q[1] + (view.y - q[1]) * k, scale: next }; paint(); }

        // --- Changing the drawing. Every change is one step back.
        const ends = z => z.corners || [[z.at[0] - z.r, z.at[1] - z.r], [z.at[0] + z.r, z.at[1] + z.r]], outline = () => now.fixed ? place.corners || [[0, 0], [2 * place.circle, 2 * place.circle]] : [];      // both ends of a round thing stand for it
        const zone = () => layer >= 0 ? now.zones[layer] : null, round = () => { const z = zone(); return z && !z.corners ? z : null; }, idle = () => aim === "zones" && layer < 0 && !fresh;      // idle: areas are the subject, but none is chosen
        const pts = () => zone() ? zone().corners || [] : aim === "zones" ? [] : now.points, done = () => zone() ? !zone().open : aim !== "zones" && now.closed;      // the corners the tools work on
        const whole = () => now.points.length > 1 ? B.boxOf(now.points) : now.fixed ? B.boxOf(outline()) : { min: [0, 0], size: usual, middle: usual.map(v => v / 2) };
        const zoneAt = (p) => { for (let i = now.zones.length - 1; i >= 0; i--) if (!now.zones[i].open && B.inZone(p, now.zones[i])) return i; return -1; };
        function commit() { past.push(now); if (now.closed && !B.problems(now.points).length && now.zones.every(z => !z.open)) keep({ points: now.points, zones: now.zones }, slot); draft(); look(); }
        function set(points, closed, pick) {               // new corners for what is being drawn
          const shut = closed && points.length > 2; if (aim === "zones" && layer < 0 && points.length) { layer = now.zones.length; fresh = false; now = Object.assign({}, now, { zones: now.zones.concat([{ corners: [], open: true }]) }); }
          if (layer >= 0) { const z = { corners: points }; if (!shut) z.open = true; now = Object.assign({}, now, { zones: points.length ? now.zones.map((q, i) => i === layer ? z : q) : now.zones.filter((q, i) => i !== layer) }); if (!points.length) { layer = -1; fresh = true; } }
          else now = Object.assign({}, now, { points, closed: shut, fixed: now.fixed && !points.length });
          picked = pick === undefined ? Math.min(picked, points.length - 1) : pick; commit();
        }
        function change(next, pick) { now = Object.assign({}, now, next); layer = Math.min(layer, now.zones.length - 1); fresh = false; picked = pick === undefined ? -1 : pick; commit(); }
        function setZones(list, at) { if (!forUnit) aim = "zones"; layer = at === undefined ? Math.min(layer, list.length - 1) : at; const l = layer; now = Object.assign({}, now, { zones: list }); fresh = false; picked = -1; layer = l; commit(); }
        const changeZone = (z) => setZones(now.zones.map((q, i) => i === layer ? z : q), layer), removeArea = () => setZones(now.zones.filter((_, i) => i !== layer), -1);
        function step(back) { now = back ? past.undo() : past.redo(); if (now.fixed) aim = "zones"; layer = Math.min(layer, now.zones.length - 1); fresh = false; picked = Math.min(picked, pts().length - 1); told = ""; draft(); look(); }
        function pickLayer(i, stay) { layer = i; fresh = false; picked = -1; told = ""; if (!forUnit) aim = i >= 0 || now.fixed || stay ? "zones" : "border"; if (!fits(tool.part)) take(begin_()); look(); }
        const snapStep = () => prefs.snap ? prefs.every || grid() : 0, snapped = (p, prev) => B.snap(p, { step: snapStep(), from: prev, straight: prefs.straight, reach: 6 / view.scale });
        const moveTo = (i, p) => set(pts().map((q, k) => k === i ? p : q), done(), picked);
        function removeCorner() { if (picked < 0) return; const left_ = pts().filter((_, i) => i !== picked); set(left_, done(), left_.length ? Math.min(picked, left_.length - 1) : -1); }

        // --- The whole shape: what is chosen, if it is complete. A border takes its areas along when it moves or turns, unless that is
        // switched off; stretching leaves them alone, because a bolt hole keeps its size.
        const shape = () => zone() ? (zone().open ? null : zone()) : aim !== "zones" && now.closed ? { corners: now.points } : null, still = f => z => z.open ? Object.assign(f(z), { open: true }) : f(z);
        const reshape = (base, f, alone) => layer >= 0 ? Object.assign({}, base, { zones: base.zones.map((z, i) => i === layer ? f(z) : z) }) : Object.assign({}, base, { points: f({ corners: base.points }).corners, zones: alone || !prefs.along ? base.zones : base.zones.map(still(f)) });
        const act = (f, alone) => { if (!shape()) return; told = ""; picked = -1; now = reshape(now, f, alone); commit(); if (layer < 0) fitView(); };
        const turnBy = d => { const z = shape(); if (z) { const m = B.balance(z); act(q => B.turnZone(q, d, m)); } }, flip = k => { const z = shape(); if (z) { const m = z.corners ? B.boxOf(z.corners).middle : z.at; act(q => B.mirrorZone(q, k, m)); } };
        function copy() { const z = shape(); if (!z) return; clip = JSON.parse(JSON.stringify(z)); told = "Copied. Paste it here, or choose another kind above and paste it there."; look(); }
        function paste() {
          if (!clip) return; let z = JSON.parse(JSON.stringify(clip)); if (!z.corners && aim !== "zones") z = { corners: B.STARTS.find(q => q.id === "oval").make(2 * z.r, 2 * z.r).map(p => [p[0] + z.at[0] - z.r, p[1] + z.at[1] - z.r]) }; told = "";
          if (aim === "zones") { const step = Math.max(...B.boxOf(ends(z)).size) / 5, taken = q => now.zones.some(o => JSON.stringify(o) === JSON.stringify(q)); while (taken(z)) z = B.moveZone(z, step, -step); setZones(now.zones.concat([z]), now.zones.length); } else { layer = -1; set(z.corners, true, -1); fitView(); }
        }

        // --- From one kind to another. The border and its areas are one drawing; the unit is another, with a desk of its own.
        const own_ = v => place && place.corners && v.length === place.corners.length && v.every((p, i) => p[0] === place.corners[i][0] && p[1] === place.corners[i][1]);
        let ready = false;                                     // whether the drawing can be used as it is
        function apply() { try { localStorage.removeItem(DRAFT); } catch (e) {} if (forUnit) desk.use(now.points); else if (now.fixed) desk.use(null, now.zones.map(z => B.moveZone(z, home[0], home[1]))); else desk.use(now.points, now.zones.map(z => B.moveZone(z, 0, 0))); }
        function put() {                                       // what the visit remembers of this drawing while the window shows another
          judge(); const changed = JSON.stringify(now) !== first; let preview = {};
          if (changed && ready) { if (forUnit) { preview = { unit: "custom", unitCorners: B.asUnit(now.points).points }; } else { const b = now.fixed ? null : B.settle(now.points), m = b ? b.middle : home.map(v => -v); preview = Object.assign({ zones: now.zones.map(z => B.moveZone(z, -m[0], -m[1])), bounded: true }, b ? { shape: "custom", polygon: b.points, R: b.R } : {}); } }
          visit.kinds.set(kind, { now, first, past, changed, ready: changed && ready, use: apply, preview, name: forUnit ? "unit" : now.fixed ? "areas" : "border" }); visit.tool = tool.part.id;
        }
        function goTo(to) {
          if (forUnit !== (to === "unit")) { put(); if (forUnit && visit.kinds.get("unit").ready) ["unit", "r0", "unitWidth", "unitHeight"].forEach(k => delete visit.fill[k]); going = true; desk.go(to); return; }
          if (to === aim) return; told = ""; layer = -1; fresh = false; picked = -1; aim = to;
          if (to === "zones") { if (place && (!now.points.length || own_(now.points))) { now = Object.assign({}, now, { points: [], closed: false, fixed: true }); commit(); } if (now.zones.length) layer = now.zones[0].open ? -1 : 0; }
          else if (now.fixed) { now = Object.assign({}, now, { fixed: false }, place.corners ? { points: place.corners.map(p => p.slice()), closed: true } : {}); commit(); }
          if (!fits(tool.part) || !tool.does.stays) take(begin_()); else ask(tool, "enter"); look(); if (to !== "zones") fitView();
        }
        const again = visit.again = () => { put(); going = true; desk.go(aim); };      // the same window, built anew

        // --- What a part gets. Everything it may read or do is here; it knows no other part.
        const line = (box) => { const r = make("div"); r.className = "studio-line"; box.appendChild(r); return r; }, named = [], titled = (e, text) => { const f = () => { e.textContent = text + label; }; named.push(f); f(); };
        const ui = Object.freeze({ make, icon, line, titled,          // titled: a name that has the length unit behind it
          button: (box, id, text, act, title) => { const b = make("button", text); if (id) b.id = id; if (title) b.title = title; b.addEventListener("click", act); box.appendChild(b); return b; },
          number: (row, id, text, act, title) => { const l = make("label", text), e = make("input"); e.type = "number"; e.step = "any"; e.id = id; l.htmlFor = id; if (title) l.title = e.title = title; if (act) e.addEventListener("change", () => { const v = parseFloat(e.value); if (Number.isFinite(v)) act(v * per); else look(); }); row.append(l, e); return e; },      // act gets a length in the engine's numbers
          tick: (row, id, text, on, act) => { const l = make("label"), e = make("input"); e.type = "checkbox"; e.id = id; e.checked = on; e.addEventListener("change", () => act(e.checked)); l.append(e, " " + text); row.appendChild(l); return e; },
          fill: (e, text, quick) => { if (document.activeElement !== e || !quick) e.value = text; }, show: (e, on) => { e.style.display = on ? "" : "none"; } });
        const s = Object.freeze({
          kernel: K, board: B, ui, prefs, canvas: cvs, forUnit, noun, usual, place, old: old && !desk.border && !wantsZones ? old : null, kinds: desk.go && desk.kinds && desk.kinds.length > 1 ? desk.kinds : [],
          get now() { return now; }, get kind() { return aim; }, get layer() { return layer; }, get fresh() { return fresh; }, get picked() { return picked; }, get at() { return at; }, get settings() { return settings; }, get unit() { return shownIn; }, get per() { return per; }, get label() { return label; }, get tool() { return tool.part.id; }, get scale() { return view.scale; }, get clip() { return clip; }, get busy() { return !!grab; }, get past() { return past; },
          points: pts, done, idle, zone, round, shape, whole, zoneAt, ends, snap: snapped, snapStep, say, typed, many, X, Y, reach: 13,
          set, change, setZones, changeZone, removeArea, moveTo, removeCorner, act, reshape, turn: turnBy, mirror: flip, copy, paste, step,
          preview: next => { now = next; look(true); }, commit, cancel: () => { now = past.now(); look(); },      // while something is dragged: show it, then keep it or take it back
          pick: (i) => { picked = i; look(); }, pickLayer, newArea: () => { if (forUnit) return; aim = "zones"; layer = -1; fresh = true; picked = -1; look(); }, choose, goTo, waits: k => (k === "unit" || forUnit) && !!mate && mate.ready && mate.name !== (k === "zones" ? "border" : "areas"),
          tell: text => { told = text; look(); }, look, paint: () => paint(), zoom, fit: () => fitView(), isLarge: () => !!visit.large, large: on => { large(on); look(); },
          setUnit: unit => { if (desk.setUnit) measureIn(desk.setUnit(unit).unit); named.forEach(f => f()); look(); }, canSetUnit: !!desk.setUnit, fillWith: c => { Object.assign(visit.fill, c); mix(); look(); },
          clear: () => { told = ""; layer = -1; fresh = false; picked = -1; now = { points: [], closed: false, fixed: now.fixed, zones: [] }; take(begin_()); commit(); }
        });

        // --- The parts. One that fails is left out and the others go on.
        const NONE = { part: { id: "", name: "" }, does: {} }, live = [], tools = []; let tool = NONE; const fits = p => !p.kinds || p.kinds.includes(aim);
        const lost = (x, e) => { console.error("Studio part " + x.part.id + " failed:", e); x.dead = true; if (x.box) x.box.remove(); if (x.button) x.button.remove(); told = "\"" + x.part.name + "\" made a mistake and is left out until this window opens again."; if (tool === x) { tool = NONE; now = past.now(); grab = null; setTimeout(() => { if (cvs.isConnected) { take(begin_()); look(); } }, 0); } };
        function ask(x, name, ...args) { if (x.dead || typeof x.does[name] !== "function") return undefined; try { return x.does[name](...args); } catch (e) { lost(x, e); return undefined; } }
        const delve = make("section"), delveName = make("h3"), unfolded = remembered(UNFOLDED) || {}; delve.className = "studio-panel delve"; delve.id = "boardDelve"; delve.append(delveName); panels.append(delve);
        for (const { part, shown, stoodInBy } of api.getStudioParts()) {
          if (!shown || stoodInBy || part.kinds && !part.kinds.some(k => forUnit === (k === "unit"))) continue; const x = { part, does: {} };
          try {
            x.does = part.make(s) || {}; const inside = make("div"); inside.className = "part"; inside.dataset.part = part.id;
            if (part.place === "tools") { const b = x.button = make("button"); b.id = "boardTool-" + part.id; b.title = (part.title || part.name) + (part.letter ? " (" + part.letter.toUpperCase() + ")" : ""); b.append(icon(part.icon || "M5 5h14v14H5z"), make("span", part.name)); b.addEventListener("click", () => choose(part.id)); bar.append(b); tools.push(x); if (x.does.mount) { x.box = inside; delve.append(inside); } }
            else if (part.place === "options") { x.box = inside; inside.className += " leaf"; delve.append(inside); }
            else if (part.place === "top") { x.box = inside; inside.className = "studio-group"; inside.setAttribute("role", "group"); inside.setAttribute("aria-label", part.name); top.insertBefore(inside, shut); }
            else { const f = x.box = make("details"), h = make("summary", part.name); f.className = "studio-panel"; f.dataset.part = part.id; x.value = make("span"); h.append(x.value); f.append(h, inside); f.open = part.id in unfolded ? unfolded[part.id] : part.open === true; h.addEventListener("click", () => { unfolded[part.id] = !f.open; keep(unfolded, UNFOLDED); }); panels.append(f); }
            if (x.does.mount) x.does.mount(inside); live.push(x);
          } catch (e) { lost(x, e); }
        }
        const begin_ = () => { const want = (aim === "zones" ? now.zones.length : now.points.length) ? "shape" : aim, able = tools.filter(x => !x.dead && fits(x.part)); return able.find(x => (x.does.begins || []).includes(want)) || able[0] || NONE; };
        function take(x) { if (tool === x) return; ask(tool, "leave"); tool = x; grab = null; ask(tool, "enter"); }
        function choose(id) { const x = tools.find(t => t.part.id === id && !t.dead); if (!x) return; told = ""; if (tool === x) ask(tool, "enter"); else take(x); look(); }

        // --- Arrange: which parts there are and in which order. It belongs to the window, so it is always there.
        const arrangeGo = make("button"), arrange = make("section"); arrangeGo.id = "boardArrange"; arrangeGo.title = "Choose which tools and panels you see, and their order"; arrangeGo.append(icon("M4 7h9M17 7h3M4 17h3M11 17h9M15 4.500v5M9 14.500v5"), make("span", "Arrange")); arrange.className = "studio-panel delve"; arrange.id = "boardArranging";
        if (desk.go) bar.append(arrangeGo); arrangeGo.addEventListener("click", () => { visit.arrange = !visit.arrange; again(); });
        if (visit.arrange) {
          const say_ = { tools: "Tools", options: "Settings of a tool", side: "Panels at the side", top: "Groups at the top" }, act_ = (c, id) => { api.arrangeStudio(c); visit.focus = id; again(); };
          panels.replaceChildren(arrange); arrange.append(make("h3", "Arrange the studio"), make("div", "Tick what you want to see. The arrows change the order. Plugins can add parts of their own."));
          let group = "", last = null; const all = api.getStudioParts();
          all.forEach(({ part, shown, stoodInBy }) => {
            if (part.place !== group) { group = part.place; arrange.append(make("h4", say_[group], "margin-top:8px;")); last = null; }
            const r = line(arrange), l = make("label", undefined, "flex:1;"), c = make("input"), up = make("button", "\u2191"), down = make("button", "\u2193"); r.style.margin = "2px 0"; c.type = "checkbox"; c.id = "arrange-" + part.id; c.checked = shown; c.addEventListener("change", () => act_({ id: part.id, shown: c.checked }, c.id));
            l.append(c, " " + part.name); if (stoodInBy) l.append(make("span", " (" + (all.find(x => x.part.id === stoodInBy) || { part: { name: stoodInBy } }).part.name + " stands in for it)", "color:var(--soft);"));
            up.id = "arrange-up-" + part.id; down.id = "arrange-down-" + part.id; up.setAttribute("aria-label", part.name + " up"); down.setAttribute("aria-label", part.name + " down"); up.disabled = !last; down.disabled = true; if (last) last.disabled = false; last = down; up.addEventListener("click", () => act_({ id: part.id, by: -1 }, up.id)); down.addEventListener("click", () => act_({ id: part.id, by: 1 }, down.id)); r.append(l, up, down);
          });
          const end = line(arrange); ui.button(end, "boardUsual", "The usual arrangement", () => act_("usual", "boardUsual")); ui.button(end, "boardArranged", "Done", () => { visit.arrange = false; again(); });
        }
        arrangeGo.setAttribute("aria-pressed", String(!!visit.arrange));

        const use = make("button", "Use this " + noun, "background:var(--leaf);color:var(--on-leaf);border:none;padding:8px 14px;font-weight:700;"), answerText = make("div", undefined, "margin-bottom:8px;"); answerText.setAttribute("role", "status"); use.id = "boardUse"; answer.append(answerText, use);
        const alsoReady = () => mate && mate.ready && !(!forUnit && visit.fill.unit && visit.fill.unit !== "custom");      // a ready-made unit chosen later wins over the drawn one
        use.addEventListener("click", () => { if (alsoReady()) mate.use(); apply(); if (!forUnit && Object.keys(visit.fill).length) api.setSettings(visit.fill); api.closePluginModal(); });

        // --- Mouse, pen and fingers. The tool is asked first: down() may return what holds the pointer, { drag, drop, cancel, at_once }.
        // Otherwise a drag moves the view, and a short press is a click.
        const down = new Map();
        cvs.addEventListener("pointerdown", e => {
          if (e.button > 1) return; e.preventDefault(); cvs.focus({ preventScroll: true }); try { cvs.setPointerCapture(e.pointerId); } catch (x) {} down.set(e.pointerId, [e.clientX, e.clientY]);
          if (down.size === 2) { if (grab && grab.hold) { if (grab.hold.cancel) grab.hold.cancel(); now = past.now(); look(); } const [a, b] = [...down.values()]; grab = { what: "pinch", wide: Math.hypot(a[0] - b[0], a[1] - b[1]) }; return; }
          const p = at = from(e), hold = e.button === 0 ? ask(tool, "down", p, e, reachOf(e)) : null; grab = { hold, x: e.clientX, y: e.clientY, view: Object.assign({}, view), moved: !!(hold && hold.at_once), reach: reachOf(e), button: e.button };
        });
        cvs.addEventListener("pointermove", e => {
          const p = at = from(e); if (down.has(e.pointerId)) down.set(e.pointerId, [e.clientX, e.clientY]);
          if (!grab) { cvs.style.cursor = ask(tool, "cursor", p, reachOf(e)) || tool.does.pointer || "crosshair"; paint(); return; }
          if (grab.what === "pinch") { if (down.size === 2) { const [a, b] = [...down.values()], w = Math.hypot(a[0] - b[0], a[1] - b[1]), mid = from({ clientX: (a[0] + b[0]) / 2, clientY: (a[1] + b[1]) / 2 }); if (w > 5 && grab.wide > 5) zoom(w / grab.wide, mid); grab.wide = w; } return; }
          if (!grab.moved && Math.hypot(e.clientX - grab.x, e.clientY - grab.y) < 5) return; grab.moved = true;
          if (grab.hold) { const x = tool; try { grab.hold.drag(p, e); } catch (err) { lost(x, err); } } else { view.x = grab.view.x - (e.clientX - grab.x) / view.scale; view.y = grab.view.y + (e.clientY - grab.y) / view.scale; paint(); }
        });
        const let_go = (e, stopped) => {
          down.delete(e.pointerId); const g = grab, p = from(e); if (!g || g.what === "pinch") { if (!down.size) grab = null; return; } grab = null;
          try { if (stopped) { if (g.hold && g.hold.cancel) g.hold.cancel(); now = past.now(); look(); } else if (g.hold && g.moved) g.hold.drop(p, e); else if (!g.moved && g.button === 0) ask(tool, "click", p, g.reach, e); } catch (err) { lost(tool, err); }
        };
        cvs.addEventListener("pointerup", e => let_go(e, false)); cvs.addEventListener("pointercancel", e => let_go(e, true)); cvs.addEventListener("pointerleave", () => { if (!grab) { at = null; paint(); } });
        cvs.addEventListener("wheel", e => { e.preventDefault(); zoom(Math.exp(-Math.max(-100, Math.min(100, e.deltaY)) * 0.0022), from(e)); }, { passive: false });
        root.addEventListener("keydown", e => {
          const typing = /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName) && e.target.type !== "checkbox" && e.target.type !== "range", key = e.key.toLowerCase();
          if ((e.ctrlKey || e.metaKey) && !typing && (key === "z" || key === "y")) { e.preventDefault(); step(key === "z" && !e.shiftKey); return; }
          if ((e.ctrlKey || e.metaKey) && !typing && (key === "c" && shape() && !String(window.getSelection()) || key === "v" && clip)) { e.preventDefault(); if (key === "c") copy(); else paste(); return; }
          if (e.target !== cvs || e.ctrlKey || e.metaKey || e.altKey) return; const move = { arrowleft: [-1, 0], arrowright: [1, 0], arrowup: [0, 1], arrowdown: [0, -1] }[key], d = snapStep() || 1 / view.scale, other = tools.find(x => x.part.letter === key && !x.dead && fits(x.part));
          if (ask(tool, "key", key, move && move.map(v => v * d), e) === true) { e.preventDefault(); e.stopPropagation(); return; }
          if (key === "tab" && pts().length) { const next = picked + (e.shiftKey ? -1 : 1); if (next >= 0 && next < pts().length) { e.preventDefault(); picked = next; look(); } }      // past the last corner, Tab leaves the drawing
          else if ((key === "[" || key === "]") && shape()) { e.preventDefault(); turnBy(key === "[" ? 15 : -15); }
          else if (move && picked >= 0) { e.preventDefault(); moveTo(picked, pts()[picked].map((v, k) => +(v + move[k] * d).toFixed(6))); }
          else if (move && round()) { e.preventDefault(); changeZone(B.moveZone(zone(), move[0] * d, move[1] * d)); }
          else if ((key === "delete" || key === "backspace") && picked >= 0) { e.preventDefault(); removeCorner(); }
          else if ((key === "delete" || key === "backspace") && layer >= 0) { e.preventDefault(); removeArea(); }
          else if (key === "enter" && !done() && pts().length > 2) { e.preventDefault(); set(pts(), true, -1); }
          else if (other) { e.preventDefault(); e.stopPropagation(); choose(other.part.id); }
        });

        // --- Right-click. What lies under the pointer is chosen first, so the entries speak of what you see. Every part may add some.
        onMenu = e => {
          now = past.now(); grab = null; down.clear(); const p = e.clientX > 0 || e.clientY > 0 ? from(e) : null, reach = 13 / view.scale; told = "";
          if (p) { const i = B.nearest(pts(), p, reach), hit = i < 0 ? zoneAt(p) : -1; picked = i; if (i < 0 && hit >= 0 && hit !== layer) pickLayer(hit); else if (i < 0 && hit < 0 && layer >= 0 && !(round() ? false : B.nearestSide(pts(), p, reach))) pickLayer(-1, true); look(); }
          const z = shape(), side = p && picked < 0 && z && z.corners ? B.nearestSide(z.corners, p, reach) : null, spot = { p, reach, side, shape: z };
          return live.map(x => [x.does.menuOrder || 50, ask(x, "menu", spot) || []]).sort((a, b) => a[0] - b[0]).flatMap(x => x[1].length ? ["-", ...x[1]] : []);
        };

        // --- What it says and shows
        let later = null;
        function look(quick) {
          if (!cvs.isConnected) return;
          tools.forEach(x => { if (x.dead) return; x.button.style.display = fits(x.part) ? "" : "none"; x.button.setAttribute("aria-pressed", String(tool === x)); });
          live.forEach(x => {
            if (x.dead || !x.box) return; const p = x.part, on = p.place === "tools" ? tool === x : fits(p) && (p.place !== "options" || !p.of || p.of.includes(tool.part.id)) && ask(x, "shown") !== false; if (x.dead) return;
            x.box.style.display = on ? "" : "none"; x.on = on; if (!on) return; ask(x, "look", !!quick); if (x.value && !x.dead) x.value.textContent = ask(x, "says") || "";
          });
          delveName.textContent = tool.part.name; if (!visit.arrange) delve.style.display = live.some(x => x.on && !x.dead && (x === tool && x.box || x.part.place === "options")) ? "" : "none"; if (!grab) cvs.style.cursor = tool.does.pointer || "crosshair";
          hint.textContent = told || ask(tool, "hint") || (tools.length ? "" : "There are no tools here. \"Arrange\" brings them back, or switch on the plugin \"Studio tools\".");
          clearTimeout(later); if (quick) { later = setTimeout(judge, 90); } else judge(); paint();
        }
        // One unit: its size, how well it fits together with others like it, and how many the container would hold.
        function judgeUnit(v) {
          const u = B.asUnit(v), b = B.boxOf(u.points), g = K.getGeometry("flat_shapes"), one = { shape: "drawn", params: { corners: u.points } }, a = Math.abs(B.areaOf(u.points)), out = [make("strong", "Is this your unit?"), make("div", say(b.size[0]) + " by " + say(b.size[1]) + ", " + many(u.points.length, "corner") + ", " + (settings.length === "mm" ? K.areaText(a, "mm", shownIn) : n(+a.toFixed(1))) + (settings.length === "mm" ? "." : " in area."))];
          if (u.moved) out.push(make("div", "A unit has room for 64 corners, so this one is made simpler. No line moves more than " + say(u.moved) + "."));
          if (grab) return out;                            // while a corner is dragged the size is enough
          const s = Object.assign({}, settings, { unit: "custom", unitCorners: u.points, solveMode: "fill", bounded: true, overlap: { mode: settings.overlap.mode, value: Math.min(0, settings.overlap.value) } }), req = K.requestFrom(s), need = req.config.tolerance, p = g.pattern(one.shape, one.params, need, settings.turn === "same"), see = api.limits.previews(req.container, 0, need, req.config.legacy.unit);
          out.push(make("div", "Side by side they cover " + (100 * p.cover).toFixed(1) + "%" + (need ? " with your gap of " + say(need) : "") + (p.units.length > 1 ? ", every second one upside down" : "") + "." + (see ? " " + (see.rows ? "Your container would hold " + many(see.rows.length, "unit") + " in rows; more" : "More") + " than " + n(see.limit) + " can never fit." : ""), "color:var(--soft);"));
          if (prefs.units) {                               // the pattern, turned so that the drawn unit stands as it is drawn
            const t = -p.units[0].turn, c = Math.cos(t), z = Math.sin(t), spin = q => [q[0] * c - q[1] * z, q[0] * z + q[1] * c], A = spin(p.a), D = spin(p.b), o = p.units[0].at; ghosts = [];
            for (let i = -3; i <= 3; i++) for (let j = -3; j <= 3; j++) p.units.forEach((w, k) => { if (!i && !j && !k) return; const at = spin([w.at[0] - o[0], w.at[1] - o[1]]), x = at[0] + i * A[0] + j * D[0], y = at[1] + i * A[1] + j * D[1]; if (Math.hypot(x, y) < 2.2 * Math.max(...b.size) + need) ghosts.push(K.flatUnit(Object.assign({ id: 0, coords: [x + u.middle[0], y + u.middle[1]], orientation: [w.turn + t] }, one), "flat_shapes")); });
          }
          return out;
        }
        function judge() {
          if (!cvs.isConnected) return; const v = now.points, wrong = now.fixed ? [] : now.closed || v.length > 2 ? B.problems(v) : [{ code: "TOO_FEW" }], zoneBad = now.zones.map((z, i) => ({ i, open: z.open, bad: B.zoneProblems(z) })).find(q => q.open || q.bad.length), good = !wrong.length && !zoneBad; ghosts = null; let html = [];
          const reds = !!(wrong.length && wrong[0].code !== "TOO_FEW" || v.length > 2 && wrong.length || zoneBad && zoneBad.bad.length && !zoneBad.open);
          if (wrong.length) html = [make("strong", v.length > 2 || now.closed ? "This " + noun + " cannot be used yet" : "Your " + noun), make("div", wrong_(wrong[0].code, (wrong[0].sides || []).length))];
          else if (forUnit) html = judgeUnit(v);
          else if (zoneBad) html = [make("strong", "Area " + (zoneBad.i + 1) + " is not finished"), make("div", zoneBad.open ? "Close it by clicking its first corner, or remove it." : WRONG[zoneBad.bad[0].code]((zoneBad.bad[0].sides || []).length).replace("A border", "An area").replace("This border", "This area"))];
          else {
            const s = now.fixed ? null : B.settle(v), b = now.fixed ? B.boxOf(outline()) : B.boxOf(v), shift = s ? s.middle : home.map(x => -x), own = now.zones.map(z => B.moveZone(z, -shift[0], -shift[1]));
            const req = K.requestFrom(Object.assign({}, settings, s ? { shape: "custom", polygon: s.points, R: s.R } : {}, { zones: own, bounded: true, solveMode: "fill" })), room = K.getGeometry("default_circle_geometry").containers[req.container.kind].freeMeasure(req.container), full = own.length ? K.getGeometry("default_circle_geometry").containers[req.container.kind].freeMeasure(Object.assign({}, req.container, { holes: [] })) : room, see = api.limits.previews(req.container, settings.r0, req.config.tolerance, req.config.legacy.unit), sort = K.unitOf(K.cleanSettings(settings)), unitSays = sort ? K.unitWords(sort, settings.length, shownIn) : "";
            const areaSays = a => settings.length === "mm" ? K.areaText(a, "mm", shownIn, undefined, full) : n(Math.round(a)), container = now.fixed ? K.describeContainer(settings, settings.R, shownIn).replace(/^./, t => t.toUpperCase()) : say(b.size[0]) + " by " + say(b.size[1]) + ", " + many(s.points.length, "corner");
            html = [make("strong", now.fixed ? (own.length ? "Are these the areas to keep free?" : "Nothing is kept free yet") : "Is this your border?"), make("div", container + ", " + areaSays(full) + (settings.length === "mm" ? "" : " in area") + ".")]; if (own.length) html.push(make("div", many(own.length, "area") + " kept free, " + areaSays(full - room) + " of it."));
            if (see) { const c = see.rows && see.rows.length; html.push(make("div", c === 0 && see.limit === 0 ? "Not even one unit fits. " + (sort ? unitSays.replace(/^./, t => t.toUpperCase()) + " are too large." : "Units are " + say(2 * settings.r0) + " across.") : (see.rows ? "In rows it would hold " + (sort ? n(c) + " " + unitSays : many(c, "unit") + " of " + say(2 * settings.r0) + " across") + ". " : "") + "More than " + n(see.limit) + " can never fit.", "color:var(--soft);")); if (see.rows && prefs.units) ghosts = see.rows.map(p => sort ? K.flatUnit(Object.assign({ id: 0, coords: [p[0] + shift[0], p[1] + shift[1]], orientation: p[2] ? [p[2]] : null }, sort), "flat_shapes") : { x: p[0] + shift[0], y: p[1] + shift[1], r: settings.r0 }); }
          }
          ready = good; if (mate && mate.changed) html.push(make("div", alsoReady() ? "The " + mate.name + " you drew " + (mate.name === "areas" ? "are" : "is") + " used with it." : mate.ready ? "The unit you drew is not used, because you chose another one." : "The " + mate.name + " you started " + (mate.name === "areas" ? "are" : "is") + " not finished, so nothing changes there.", "color:var(--soft);"));
          answerText.replaceChildren(...html); use.textContent = (now.fixed ? "Use these areas" : "Use this " + noun) + (alsoReady() ? " and the " + mate.name : ""); answer.style.cssText = good ? "background:var(--good-ground);border:1px solid var(--good-edge);" : reds ? "background:var(--wrong-ground);border:1px solid var(--wrong-edge);" : "background:var(--card);border:1px solid var(--edge);"; use.disabled = !good; paint();
        }
        function paint() {
          if (!cvs.isConnected) return; const fit = api.fitCanvas(cvs), ctx = cvs.getContext("2d"), w = fit.w, h = fit.h, v = pts(), shut_ = done(), g = grid(), big = nice(70 / view.scale); ctx.setTransform(fit.dpr, 0, 0, fit.dpr, 0, 0); ctx.clearRect(0, 0, w, h); ctx.lineJoin = "round";
          const lo = [view.x - w / 2 / view.scale, view.y - h / 2 / view.scale], hi = [view.x + w / 2 / view.scale, view.y + h / 2 / view.scale];
          const text = (t, x, y, color, align) => { ctx.textAlign = align || "center"; ctx.lineWidth = 3; ctx.strokeStyle = C("paper", 0.85); ctx.strokeText(t, x, y); ctx.fillStyle = color; ctx.fillText(t, x, y); }, path = (list, close) => { ctx.beginPath(); list.forEach((p, i) => i ? ctx.lineTo(X(p[0]), Y(p[1])) : ctx.moveTo(X(p[0]), Y(p[1]))); if (close) ctx.closePath(); };
          const outer = shut_ && B.areaOf(v) < 0 ? -1 : 1, measure = (a, b, color) => { const l = Math.hypot(b[0] - a[0], b[1] - a[1]); if (l * view.scale > 44) text(say(l), (X(a[0]) + X(b[0])) / 2 + (b[1] - a[1]) / l * outer * (9 + 0.28 * ctx.measureText(say(l)).width), (Y(a[1]) + Y(b[1])) / 2 + (b[0] - a[0]) / l * outer * 13 + 4, color); };
          const dot = (p, r, color) => { ctx.beginPath(); ctx.arc(X(p[0]), Y(p[1]), r, 0, 7); ctx.fillStyle = color; ctx.fill(); ctx.strokeStyle = C("paper"); ctx.lineWidth = 1.5; ctx.stroke(); }, drawZone = (z, mine) => {
            if (z.corners) path(z.corners, !z.open); else { ctx.beginPath(); ctx.arc(X(z.at[0]), Y(z.at[1]), z.r * view.scale, 0, 2 * Math.PI); } if (!z.open) { ctx.fillStyle = C("keep", 0.18); ctx.fill("evenodd"); } ctx.strokeStyle = C("keep"); ctx.lineWidth = mine ? 3 : 1.8; ctx.stroke(); if (z.open) return;
            const q = ends(z), x0 = X(Math.min(...q.map(p => p[0]))), x1 = X(Math.max(...q.map(p => p[0]))), y0 = Y(Math.max(...q.map(p => p[1]))), y1 = Y(Math.min(...q.map(p => p[1]))); ctx.save(); ctx.clip("evenodd"); ctx.strokeStyle = C("keep", 0.5); ctx.lineWidth = 1; ctx.beginPath(); for (let k = Math.max(x0 - (y1 - y0), -h), end = Math.min(x1, w + h); k < end; k += 8) { ctx.moveTo(k, y1); ctx.lineTo(k + y1 - y0, y0); } ctx.stroke(); ctx.restore();
          };
          const pen = { ctx, X, Y, path, text, measure, dot, drawZone, width: w, height: h }; live.forEach(x => ask(x, "under", ctx, pen));
          const lines = (every, color) => { ctx.strokeStyle = color; ctx.lineWidth = 1; ctx.beginPath(); for (let k = Math.ceil(lo[0] / every); k * every <= hi[0]; k++) { const x = Math.round(X(k * every)) + 0.5; ctx.moveTo(x, 0); ctx.lineTo(x, h); } for (let k = Math.ceil(lo[1] / every); k * every <= hi[1]; k++) { const y = Math.round(Y(k * every)) + 0.5; ctx.moveTo(0, y); ctx.lineTo(w, y); } ctx.stroke(); };
          lines(prefs.every > 0 && prefs.every * view.scale > 5 ? prefs.every : g, C("grid", 0.12)); lines(big, C("grid", 0.28));
          ctx.strokeStyle = C("grid", 0.5); ctx.beginPath(); ctx.moveTo(X(0), 0); ctx.lineTo(X(0), h); ctx.moveTo(0, Y(0)); ctx.lineTo(w, Y(0)); ctx.stroke();
          ctx.font = "11px system-ui, sans-serif"; for (let k = Math.ceil(lo[0] / big); k * big <= hi[0]; k++) if (X(k * big) > 24) text(typed(k * big), X(k * big), h - 5, C("soft")); for (let k = Math.ceil(lo[1] / big); k * big <= hi[1]; k++) if (Y(k * big) < h - 18) text(typed(k * big), 4, Y(k * big) + 4, C("soft"), "left");
          if (ghosts) { ctx.fillStyle = C("unit", 0.16); ctx.strokeStyle = C("unit", 0.45); ctx.lineWidth = 1; ghosts.filter(Boolean).forEach(u => { const k = view.scale; api.unitPath(ctx, { x: X(u.x), y: -Y(u.y), r: u.r * k, form: u.form && { corners: u.form.corners.map(c => [c[0] * k, c[1] * k]), round: u.form.round * k } }); ctx.fill(); if (u.r * k > 3) ctx.stroke(); }); }
          // The border under the areas; what the tools work on gets its corners on top. An empty board shows faintly what there is now.
          const faint = !now.fixed && !now.points.length && place; if (now.fixed || faint || now.points.length) { if ((now.fixed || faint) && place.circle) { ctx.beginPath(); ctx.arc(X(place.circle), Y(place.circle), place.circle * view.scale, 0, 2 * Math.PI); } else path(now.fixed || faint ? place.corners : now.points, now.fixed || faint || now.closed); if (!faint && (now.fixed || now.closed)) { ctx.fillStyle = C("best", 0.10); ctx.fill("evenodd"); } ctx.strokeStyle = faint ? C("best", 0.35) : C("best"); ctx.lineWidth = faint ? 1.2 : 2; ctx.setLineDash(faint ? [6, 6] : []); ctx.stroke(); ctx.setLineDash([]); }
          now.zones.forEach((z, i) => drawZone(z, i === layer));
          const cross = B.crossings(v, !shut_); if (cross.length) { ctx.strokeStyle = C("keep"); ctx.lineWidth = 3.5; new Set(cross.flat()).forEach(i => { path([v[i], v[(i + 1) % v.length]]); ctx.stroke(); }); }
          ctx.font = "600 12px system-ui, sans-serif"; const mine = i => picked >= 0 && (i === picked || (i + 1) % v.length === picked); for (let i = 0; i < v.length - (shut_ ? 0 : 1); i++) if (tool.does.lengths && v.length <= 24 || mine(i)) measure(v[i], v[(i + 1) % v.length], mine(i) ? C("ink") : C("soft"));
          ask(tool, "paint", ctx, pen); ctx.setLineDash([]);
          v.forEach((p, i) => { if (tool.does.dots || i === picked) dot(p, i === picked ? 7 : !shut_ && i === 0 && v.length > 2 ? 8 : v.length > 60 ? 2.5 : 5, i === picked ? C("mark") : !shut_ && i === 0 && v.length > 2 ? C("unit") : C("ink")); });
          const z = round(); if (z) { ctx.fillStyle = C("mark"); ctx.beginPath(); ctx.arc(X(z.at[0]), Y(z.at[1]), 3.5, 0, 7); ctx.fill(); ctx.font = "600 12px system-ui, sans-serif"; text(say(2 * z.r) + " across", X(z.at[0]), Y(z.at[1]) - 9, C("ink")); }
        }
        if (waiting) {
          const w = make("div", undefined, "display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;margin-bottom:8px;padding:8px 10px;border:1px solid var(--info-edge);border-radius:8px;background:var(--info);"), go = make("button", "Go on with it"), no = make("button", "Forget it"); w.id = "boardWaits"; go.id = "boardGoOn"; no.id = "boardForget";
          go.addEventListener("click", () => { w.remove(); layer = -1; fresh = false; picked = -1; now = waiting; aim = forUnit ? "unit" : now.fixed || aim === "zones" && now.zones.length ? "zones" : "border"; take(begin_()); commit(); fitView(); cvs.focus({ preventScroll: true }); }); no.addEventListener("click", () => { w.remove(); draft(); }); w.append(make("span", "A drawing is waiting that you closed without using it.", "flex:1 1 220px;"), go, no); left.prepend(w);
        }
        large(!!visit.large); const same = back && tools.find(x => x.part.id === visit.tool && fits(x.part)); take(same || begin_()); api.watchCanvas(cvs, paint); fitView(); look(); const focus = visit.focus && document.getElementById(visit.focus); visit.focus = null; (focus || cvs).focus({ preventScroll: true });
      }
      if (api.addMenu) api.addMenu({ id: "drawing", where: "#boardCanvas", items: ({ event }) => onMenu ? onMenu(event) : [] });
      if (api.addMenu) api.addMenu({ id: "studio-tools", where: "#boardTools [id^=boardTool-], #boardPanels > [data-part]", items: ({ at }) => {
        const id = at.dataset.part || at.id.slice(10), all = api.getStudioParts(), me = all.find(x => x.part.id === id); if (!me) return []; const row = all.filter(x => x.part.place === me.part.place), i = row.indexOf(me), go = c => { api.arrangeStudio(c); if (visit && visit.again) visit.again(); };
        return [{ title: me.part.name }, { label: "Move up", off: i === 0, run: () => go({ id, by: -1 }) }, { label: "Move down", off: i === row.length - 1, run: () => go({ id, by: 1 }) }, { label: "Take it out", note: "Arrange brings it back", run: () => go({ id, shown: false }) }, "-", { label: "Arrange the studio", run: () => { visit.arrange = true; visit.again(); } }];
      } });
      api.registerBorderMaker({ id: "drawing-board", apiVersion: 1, name: "Draw your own", again: "Change it", zones: true, units: true, open });
    }
  };

  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);
