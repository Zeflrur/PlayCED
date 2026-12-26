// @visualTitle: Cut Files
// Plugin: cut_files.js — A finished layout as a cut file (SVG or DXF), checked before it is written
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
(function(FDIP) {
  const MODULE = {
    meta: {
      name: "cut_files", version: "1.3.1",
      title: "Cut files", summary: "Writes a layout as SVG or DXF for a laser cutter or CNC machine, after checking that it can be cut.",
      features: ["Cut out units of any shape, or cut them as holes", "Makes room for the width of the cut", "Material left over, length of the cut and cost", "Refuses a layout that cannot be cut, and offers a way to mend it"],
      requires: ["registerPart", "openPluginModal", "openResults", "renderLayout", "watchCanvas", "saveFile", "runAgain", "onRunComplete", "cut", "color"]
    },
    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== (fn === "cut" ? "object" : "function"));
      return { ok: missing.length === 0, missing };
    },
    dryRun(mock) {
      const w = mock.getLeader();
      return w && w.units && w.units.length ? { ok: true, preview: "A cut file of " + w.units.length + " units." } : { ok: false, reason: "There is no layout to cut." };
    },

    mount(api) {
      const C = api.color;                                // a color by its name, for pictures
      const K = api.kernel, KEEP = "playced_cut_v1";
      const make = (tag, text, css) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (css) e.style.cssText = css; if (tag === "button") e.type = "button"; return e; };
      // What the person chose last time. Sizes are kept in millimetres; an empty kerf stays empty, because nobody but the person knows it.
      const start = { keep: "units", kerf: null, between: 0, moved: false, fillers: false, border: false, zones: false, unit: null, scale: 1, price: null };
      let mine = Object.assign({}, start); try { mine = Object.assign(mine, JSON.parse(localStorage.getItem(KEEP) || "{}")); } catch (e) {}
      const remember = () => { try { localStorage.setItem(KEEP, JSON.stringify(mine)); } catch (e) {} };
      let waiting = false;                                 // a new sweep was started from here: what to open when it is done

      const many = (n, one, more) => n.toLocaleString("en-US") + " " + (n === 1 ? one : more || one + "s");
      const unitNow = () => mine.unit || (api.getUnit && api.getUnit() === "in" ? "in" : "mm"), per = () => api.cut.UNITS[unitNow()].per;
      const len = v => K.lengthText(Math.abs(v) < 5e-4 ? 0 : v, "mm", unitNow()), area = (v, like) => K.areaText(v, "mm", unitNow(), undefined, like);
      const far = v => unitNow() === "in" ? (v / 304.8).toFixed(1) + " ft" : (v / 1000).toFixed(2) + " m";

      // Every reason to refuse, in plain words. What the person can do about it stands beside it as a button where there is one.
      let one = "circle";                                  // what the units of the run on screen are called here
      const WHY = {
        NOT_CIRCLES: () => "Cut files are for flat units, and this run has something else.",
        SHAPE_TOO_FINE: p => many(p.count, one) + (p.count === 1 ? " has" : " have") + " a slot or a corner too narrow for this cut.",
        NO_SCALE: () => "Say how large one unit of this run is.",
        NO_CHOICE: () => "Choose what you want to keep.",
        NO_KERF: () => "Type the width of your cut. It is the strip your tool burns or mills away; cut a test piece to measure it.",
        BAD_BORDER: () => "The border of this run cannot be cut: its lines cross each other, or it holds something that is not known here.",
        BORDER_TOO_FINE: () => "The border has corners too sharp or edges too short to move by half a cut.",
        EMPTY: () => "There is nothing to cut. If the run holds only small fillers, tick them.",
        OVERLAP: p => many(p.count, "pair") + " of " + one + "s overlap" + (p.count === 1 ? "s" : "") + ", so they cannot be cut apart.",
        NO_ROOM_FOR_CUT: p => many(p.count, "gap") + (p.count === 1 ? " is" : " are") + " too narrow. The narrowest is " + len(p.least) + "; the cut needs " + len(p.need) + ".",
        HOLES_TOO_CLOSE: p => many(p.count, "strip") + " between holes " + (p.count === 1 ? "is" : "are") + " too thin. The thinnest is " + len(p.least) + (mine.between ? "; you asked for " + len(p.need) : ", so it would break") + ".",
        IN_KEPT_FREE: p => many(p.count, one) + (p.count === 1 ? " lies" : " lie") + " partly in an area kept free.",
        OUTSIDE: p => many(p.count, one) + (p.count === 1 ? " crosses" : " cross") + " the border.",
        HOLES_AT_EDGE: p => many(p.count, "hole") + (p.count === 1 ? " is" : " are") + " too close to the border or to an area kept free. The thinnest strip there is " + len(p.least) + ".",
        HOLE_SMALLER_THAN_CUT: p => many(p.count, "hole") + (p.count === 1 ? " is" : " are") + " too narrow for the cut itself.",
        CHECK_FAILED: () => "This run does not pass its own check, so nothing is written from it.",
        CUT_OVER_EDGE: p => many(p.count, "cut") + (p.count === 1 ? " runs" : " run") + " over the edge of the sheet or into an area kept free. That is fine when there is material or room; an edge margin avoids it."
      };
      const ROOM = ["IN_KEPT_FREE", "NO_ROOM_FOR_CUT", "HOLES_TOO_CLOSE", "HOLES_AT_EDGE", "OVERLAP", "OUTSIDE"];

      const smallIn = record => record.unitMeta.filter(m => m.role === "filler").length, isReal = record => record.config.length === "mm", MISSING = ["NO_KERF", "NO_SCALE", "NO_CHOICE"];
      // The one check behind the short answer in the results and the full one here: the plan, what stands in its way, and what would help.
      function check(record, sound) {
        const plan = api.cut.plan(record, { keep: mine.keep, kerf: mine.kerf, between: mine.between, moved: mine.moved, fillers: mine.fillers && smallIn(record) > 0, border: mine.border, zones: !!mine.zones, scale: mine.scale });
        const list = (sound ? [] : [{ code: "CHECK_FAILED" }]).concat(plan.problems), good = !list.length, missing = list.some(p => MISSING.includes(p.code)), room = sound && mine.keep !== "lines" && !!(plan.problems.some(p => ROOM.includes(p.code)) || good && plan.notes.length);
        return { plan, list, good, missing, asksBetween: room && mine.keep === "sheet" && !mine.between, room: room && !(mine.keep === "sheet" && !mine.between), title: good ? "\u2713 This can be cut" : missing ? "One thing first" : "This cannot be cut yet", why: list.map(p => (WHY[p.code] || (() => p.code))(p)) };
      }
      function again(record, backTo) {                       // the same run, with the room this cut needs; then this window again, or the results
        const room = (mine.keep === "units" ? mine.kerf + mine.between : mine.between) / (isReal(record) ? 1 : mine.scale);
        waiting = backTo; api.closePluginModal();
        if (!api.runAgain({ "overlap.mode": "units", "overlap.value": -room, margin: room, fullGap: true })) waiting = false;
      }
      const againButton = (record, c, backTo) => { const b = make("button", c.good ? "Place them again with a margin" : "Place them again with room for the cut"); b.addEventListener("click", () => again(record, backTo)); return b; };

      function open(record) {
        api.openPluginModal('<div id="cutWindow"></div>', { wide: true });
        const root = document.getElementById("cutWindow"), real = isReal(record), other = record.config.legacy && record.config.legacy.unit, small = smallIn(record);
        root.style.cssText = "padding:14px 16px;"; one = other ? "shape" : "circle";
        const head = make("div", undefined, "display:flex;align-items:center;gap:10px;margin-bottom:12px;"), back = make("button", "\u2190 All results"), shut = make("button", "Close");
        back.addEventListener("click", () => api.openResults()); shut.addEventListener("click", () => api.closePluginModal());
        head.append(back, make("h2", "Cut file" + (record.ext && record.ext.attemptView ? " of attempt #" + record.ext.attemptView.attempt : ""), "margin:0 auto;font-size:16px;"), shut);
        const cols = make("div", undefined, "display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start;"), left = make("div", undefined, "flex:1.2 1 340px;min-width:0;font-size:13px;line-height:1.5;"), right = make("div", undefined, "flex:1 1 320px;min-width:0;font-size:13px;line-height:1.5;");
        // The picture takes the shape of the sheet, and leaves room below it for the answer.
        const outer = record.winner && record.winner.container !== undefined ? record.winner.container : record.container, corners = outer && outer.params.vertices || null;
        const half = corners ? [0, 1].map(k => Math.max(...corners.map(p => Math.abs(p[k])))) : [1, 1], shape = Math.max(0.7, Math.min(1.9, half[0] / half[1]));
        const cvs = make("canvas", undefined, "display:block;width:100%;max-width:calc(52vh * " + shape.toFixed(3) + ");aspect-ratio:" + shape.toFixed(3) + ";margin:0 auto 12px;border-radius:6px;"); cvs.id = "cutPicture"; cvs.setAttribute("role", "img"); cvs.setAttribute("aria-label", "The lines of the cut file");
        left.appendChild(cvs); cols.append(left, right); root.append(head, cols);

        // --- The questions
        const group = title => { const f = make("fieldset", undefined, "border:1px solid var(--edge);border-radius:8px;padding:8px 10px;margin:0 0 10px;min-width:0;"); f.appendChild(make("legend", title, "font-weight:700;padding:0 4px;")); right.appendChild(f); return f; };
        const field = (box, id, label, note, value, set) => {      // a size in the unit of the file, or a plain number
          const row = make("div", undefined, "display:flex;align-items:center;gap:8px;margin:4px 0;"), l = make("label", label, "flex:1 1 auto;"), e = make("input", undefined, "width:88px;flex:none;");
          e.type = "number"; e.step = "any"; e.min = "0"; e.id = id; l.htmlFor = id; if (note) l.title = note;
          e.value = value === null ? "" : String(value); e.addEventListener("input", () => { const v = parseFloat(e.value); set(Number.isFinite(v) ? v : null); change(); }); row.append(l, e); box.appendChild(row); return e;
        };
        const tick = (box, id, label, note, on, set) => { const l = make("label", undefined, "display:block;margin:4px 0;"), e = make("input"); e.type = "checkbox"; e.id = id; e.checked = on; e.addEventListener("change", () => { set(e.checked); change(); }); l.append(e, " " + label); if (note) l.title = note; box.appendChild(l); return e; };
        const shown = v => v === null ? null : +(v / per()).toFixed(5);

        const what = group("What do you want to keep?");
        [["units", "The " + one + "s", "They are cut out of the sheet."], ["sheet", "The sheet", "The " + one + "s become holes in it."], ["lines", "Neither, only the lines", "For a pen, an engraving or your own setup. No line is moved."]].forEach(([v, name, text]) => {
          const l = make("label", undefined, "display:block;margin:3px 0;"), r = make("input"); r.type = "radio"; r.name = "cutKeep"; r.value = v; r.checked = mine.keep === v; r.addEventListener("change", () => { mine.keep = v; change(); });
          l.append(r, " ", make("strong", name), " " + text); what.appendChild(l);
        });
        const size = group("Sizes"), unitRow = make("div", undefined, "display:flex;align-items:center;gap:8px;margin:4px 0;"), unitLabel = make("label", "Sizes in the file", "flex:1 1 auto;"), pick = make("select");
        pick.id = "cutUnit"; unitLabel.htmlFor = "cutUnit"; [["mm", "Millimetres"], ["in", "Inches"]].forEach(([v, t]) => { const o = make("option", t); o.value = v; pick.appendChild(o); }); pick.value = unitNow();
        pick.addEventListener("change", () => { mine.unit = pick.value; remember(); open(record); }); unitRow.append(unitLabel, pick); size.appendChild(unitRow);
        if (!real) field(size, "cutScale", "This run is in plain numbers. 1 means, in " + api.cut.UNITS[unitNow()].label, "", shown(mine.scale), v => { mine.scale = v && v > 0 ? v * per() : null; });
        const span = make("div", "", "color:var(--soft);"); size.appendChild(span);
        const cut = group("The cut"), label = api.cut.UNITS[unitNow()].label;
        field(cut, "cutKerf", "Width of the cut (kerf), " + label, "How wide a strip the tool burns or mills away", shown(mine.kerf), v => { mine.kerf = v === null || v < 0 ? null : v * per(); });
        const strip = field(cut, "cutBetween", "Leave at least this between cuts, " + label, "Thin strips burn, bend or break", shown(mine.between), v => { mine.between = v === null || v < 0 ? 0 : v * per(); });
        tick(cut, "cutMoved", "My cutting program moves the lines for the kerf", "Then the lines stay at true size here; the room for the cut is still checked", mine.moved, v => { mine.moved = v; });
        const lists = group("What goes in the file");
        if (small) tick(lists, "cutFillers", "The " + many(small, "small filler"), "", mine.fillers, v => { mine.fillers = v; });
        const edge = record.container ? tick(lists, "cutBorder", "The edge of the sheet", "", mine.border, v => { mine.border = v; }) : null;
        const freeAreas = (outer && outer.holes || []).length; if (freeAreas) tick(lists, "cutZones", "The " + many(freeAreas, "area") + " kept free, to look at only", "On a layer of its own. Leave that layer out when you cut", mine.zones, v => { mine.zones = v; });
        if (!small && !edge && !freeAreas) lists.remove();
        const money = group("What it costs (optional)"); field(money, "cutPrice", "Price of the whole sheet", "In any currency", mine.price, v => { mine.price = v !== null && v >= 0 ? v : null; });

        // --- The answer
        const answer = make("div", undefined, "border-radius:8px;padding:10px;margin-bottom:10px;"), facts = make("div", undefined, "margin-bottom:10px;"), acts = make("div", undefined, "display:flex;flex-wrap:wrap;gap:8px;align-items:center;"), told = make("span", "", "color:var(--soft);");
        answer.id = "cutAnswer"; answer.setAttribute("role", "status"); facts.id = "cutFacts"; told.id = "cutTold";
        const save = kind => { const b = make("button", "Save " + kind.toUpperCase(), "background:var(--leaf);color:var(--on-leaf);border:none;"); b.id = "cutSave" + kind; b.addEventListener("click", () => {
          const u = unitNow(), id = record.hashes.result.slice(0, 8), version = (window.FDIP_ABOUT || {}).version || "";
          try { const text = api.cut.write(plan, kind, u, "Cut file from PlayCED " + version + ", run " + id + "."); told.textContent = "Saved " + api.saveFile("playced-" + id + "-cut-" + (u === "in" ? "inches" : "mm") + "." + kind, text, kind === "svg" ? "image/svg+xml" : "application/dxf") + ". The file was read back and measured. If your program asks, choose " + (u === "in" ? "inches" : "millimetres") + "."; }
          catch (e) { told.textContent = e.message; }
        }); acts.appendChild(b); return b; };
        const buttons = [save("svg"), save("dxf")]; acts.appendChild(told); left.append(answer, facts, acts);

        // The run itself, checked once: every step replayed and the layout measured by the engine. The plan measures again on its own.
        let sound = K.checkLayout(record).ok !== false, replayed = null, plan = null;
        const later = setTimeout(() => { try { replayed = K.verifyBlueprint(record, { mode: "fold" }).ok; } catch (e) { replayed = null; } if (replayed === false) sound = false; if (cvs.isConnected) change(); }, 30);

        function draw() {
          if (!plan) return;
          const scale = real ? 1 : mine.scale || 1, c = outer, v = corners && corners.map(p => [p[0] * scale, p[1] * scale]);
          const flat = u => { const f = K.flatUnit(u, record.geometry.id) || { x: 0, y: 0, r: 0 }; return { x: f.x * scale, y: f.y * scale, r: f.r * scale, form: f.form && { corners: f.form.corners.map(q => q.map(k => k * scale)), round: f.form.round * scale } }; };
          const lines = plan.cuts.length ? plan.cuts.map(u => u.corners ? { x: u.x, y: u.y, r: u.r, small: u.small, form: { corners: u.corners.map(q => [q[0] - u.x, q[1] - u.y]), round: 0, bulge: u.bulge } } : u) : record.finalUnits.map(flat), reach = lines.reduce((m, u) => Math.max(m, Math.hypot(u.x, u.y) + u.r), 1e-6), R = c ? c.params.R * scale : reach;
          const holes = mine.keep === "sheet", zones = (c && c.holes || []).map(h => h.kind === "disk" ? { at: h.params.center.map(q => q * scale), r: h.params.R * scale } : { corners: h.params.vertices.map(q => q.map(k => k * scale)) }), extent = Math.max(reach, v ? 0 : R);
          api.renderLayout(cvs, { units: lines.map(u => ({ x: u.x, y: u.y, r: u.r, form: u.form, gen: u.small ? 1 : 0 })), outline: { R, vertices: v, zones, bounded: !!c, extent: v ? v.reduce((m, p) => Math.max(m, Math.hypot(p[0], p[1])), 0) : R } }, {
            fill: 0.47, background: C("paper"), extent, unitStrokePx: 1.6, ruler: K.LENGTH_UNITS[unitNow()],
            palette: { gen0Fill: holes ? C("paper", 0.9) : C("grid", 0.18), gen0Stroke: C("keep"), gen1Fill: holes ? C("paper", 0.9) : C("grid", 0.18), gen1Stroke: C("best") },
            overlay: (ctx, px) => { ctx.strokeStyle = C("mark"); ctx.lineWidth = 3 / px; plan.tight.slice(0, 2000).forEach(([a, b]) => { const d = Math.hypot(b.x - a.x, b.y - a.y) || 1, x = a.x + (b.x - a.x) * a.r / d, y = a.y + (b.y - a.y) * a.r / d; ctx.beginPath(); ctx.arc(x, -y, Math.max(5 / px, 0.12 * Math.min(a.r, b.r)), 0, 2 * Math.PI); ctx.stroke(); }); }
          });
        }
        function change() {
          remember();
          const asks = mine.keep !== "lines"; ["cutKerf", "cutBetween", "cutMoved"].forEach(id => { document.getElementById(id).disabled = !asks; });
          if (edge) { edge.disabled = mine.keep === "sheet"; edge.checked = mine.keep === "sheet" || mine.border; }
          const c = check(record, sound), good = c.good, missing = c.missing; plan = c.plan; const f = plan.figures;
          span.textContent = f ? (other ? K.unitWords(other, real ? "mm" : "none", unitNow()).replace(/^./, t => t.toUpperCase()) : "Circles " + len(f.across) + " across") + (f.span ? ", sheet " + len(f.span[0]) + " by " + len(f.span[1]) : "") + "." : "";
          answer.style.cssText += good ? "background:var(--good-ground);border:1px solid var(--good-edge);" : missing ? "background:var(--card);border:1px solid var(--edge);" : "background:var(--wrong-ground);border:1px solid var(--wrong-edge);";
          answer.replaceChildren(make("strong", c.title), ...c.why.map(t => make("div", t)));
          if (good) answer.appendChild(make("div", "Measured here, apart from the engine: " + (f.leastGap === null ? "one " + one : mine.keep === "lines" ? "no " + one + "s overlap" : (mine.keep === "units" ? "the narrowest gap is " : "the thinnest strip between holes is ") + len(f.leastGap)) + (f.leastRoom === null ? "" : ", all inside the sheet" + (freeAreas ? " and outside the areas kept free" : "")) + "." + (replayed ? " Every step was replayed." : "")));
          plan.notes.forEach(p => answer.appendChild(make("div", "! " + WHY[p.code](p), "color:var(--warn);")));
          if (c.asksBetween) answer.appendChild(make("div", "Type how much to leave between the holes, then they can be placed again with that room."));
          else if (c.room) { const b = againButton(record, c, "window"); b.id = "cutAgain"; b.style.marginTop = "8px"; answer.appendChild(b); }
          buttons.forEach(b => { b.disabled = !good; b.style.opacity = good ? "1" : "0.45"; }); told.textContent = "";
          const rows = [];
          if (f && good) {
            const open_ = f.sheet - f.closed, share = f.sheet ? " (" + (f.left / open_ * 100).toFixed(1) + "%" + (f.closed > 1e-6 * f.sheet ? " of what is not kept free" : " of the sheet") + ")" : "";      // measured against the same area as in the results
            rows.push(["In the file", (f.units ? many(f.units, one) : "") + (f.units && f.fillers ? " and " : "") + (f.fillers ? many(f.fillers, "small filler") : "")]);
            rows.push(["Length of the cut", far(f.cutLength)]);
            if (f.sheet) { rows.push(["Sheet", area(f.sheet, f.sheet) + (f.closed > 1e-6 * f.sheet ? ", of which " + area(f.closed, f.sheet) + " kept free" : "")]); rows.push([mine.keep === "units" ? "Left over" : "Cut away", area(f.left, f.sheet) + share]); }
            if (mine.price !== null && f.sheet && f.units) rows.push(mine.keep === "units" ? ["Cost", "Each " + one + " " + (mine.price / f.units).toFixed(2) + ". What is left over is worth " + (mine.price * f.left / f.sheet).toFixed(2) + " if you can use it."] : ["Cost", "The finished sheet " + mine.price.toFixed(2) + ", of which " + (mine.price * f.left / f.sheet).toFixed(2) + " is cut away."]);
          }
          facts.replaceChildren(...rows.map(([k, v]) => { const d = make("div"); d.append(make("b", k + ": "), v); return d; }));
          draw();
        }
        change(); api.watchCanvas(cvs, draw);
        if (mine.keep !== "lines" && mine.kerf === null) document.getElementById("cutKerf").focus(); else back.focus();
        void strip; void later;
      }

      // The short answer in the results: can this layout be cut, and the way to the full window.
      api.registerPart({ id: "cut-files", apiVersion: 1, name: "Cut files", places: ["results.cut"], mount(box, part) {
        const record = part.record; if (!record || !record.config) return;
        const line = make("div", undefined, "display:flex;gap:8px;align-items:center;margin-bottom:8px;"), l = make("label", "Width of the cut, " + api.cut.UNITS[unitNow()].label, "flex:1 1 auto;"), kerf = make("input", undefined, "width:84px;flex:none;"), says = make("div", undefined, "line-height:1.5;"), acts = make("div", undefined, "display:flex;gap:8px;flex-wrap:wrap;margin-top:8px;"), b = make("button", "Cut file for a laser or CNC");
        box.style.fontSize = "13px"; kerf.type = "number"; kerf.min = "0"; kerf.step = "any"; kerf.id = "cutQuickKerf"; l.htmlFor = kerf.id; l.title = "How wide a strip your tool burns or mills away. Cut a test piece to measure it"; kerf.value = mine.kerf === null ? "" : String(+(mine.kerf / per()).toFixed(5)); line.append(l, kerf);
        b.id = "openCutFile"; b.title = "SVG or DXF at real size, checked first"; b.addEventListener("click", () => open(record)); says.id = "cutQuick"; says.setAttribute("role", "status"); acts.append(b); box.append(...(mine.keep === "lines" ? [] : [line]), says, acts);
        const tell = () => {
          if (!says.isConnected) return; one = record.config.legacy && record.config.legacy.unit ? "shape" : "circle"; const c = check(record, K.checkLayout(record).ok !== false), f = c.plan.figures;
          says.replaceChildren(make("strong", c.title, "color:" + (c.good ? "var(--good-ink)" : c.missing ? "var(--ink)" : "var(--wrong-ink)") + ";"), ...(c.good ? [make("div", (f.units ? many(f.units, one) : many(f.fillers, "small filler")) + ", " + far(f.cutLength) + " of cutting." + (c.plan.notes.length ? " Some cuts run over the edge." : "") + (isReal(record) ? "" : " This run is in plain numbers; 1 counts as " + len(mine.scale) + "."))] : c.why.slice(0, 2).map(t => make("div", t))));
          acts.querySelectorAll(".again").forEach(x => x.remove()); if (c.room) { const x = againButton(record, c, "results"); x.className = "again"; x.id = "cutQuickAgain"; acts.appendChild(x); }
        };
        kerf.addEventListener("input", () => { const v = parseFloat(kerf.value); mine.kerf = Number.isFinite(v) && v >= 0 ? v * per() : null; remember(); tell(); });
        const soon = setTimeout(tell, 0); return () => clearTimeout(soon);      // the window opens first; a large layout takes a moment to measure
      } });
      api.onRunComplete(record => { if (waiting) { const to = waiting; waiting = false; if (record) setTimeout(() => to === "results" ? api.openResults() : open(record), 0); } });
    }
  };

  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);
