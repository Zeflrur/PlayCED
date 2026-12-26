// @visualTitle: Results Window
// Plugin: step2a_results.js — The results window: the finished layout, its details and its formula, and room for other parts
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
(function(FDIP) {
  const MODULE = {
    meta: {
      name: "step2a_results", version: "2.4.1",
      title: "Results window", summary: "Shows the finished layout large, with its details, formula and what other plugins add.",
      features: ["Large picture of the winner, and a wide view of it", "Shows any other attempt, with a way back to the winner", "The proven smallest circle for round containers", "Works before the first sweep too"],
      requires: ["getLeader", "getConfig", "fullSizeCircle", "openPluginModal", "closePluginModal", "addCompletionAction", "registerPart", "registerToolbarGroup", "getToolbar", "fillPlaces", "getContainerOutline", "renderLayout", "watchCanvas", "saveFile", "color"]
    },
    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== "function");
      return { ok: missing.length === 0, missing };
    },
    dryRun(mock) {
      const w = mock.getLeader();
      return w && w.units && w.units.length ? { ok: true, preview: w.units.length + " units drawn" } : { ok: false, reason: "Winner session contains zero placed units." };
    },

    mount(api) {
      const C = api.color;                                // a color by its name, for pictures
      const make = (tag, text, cls) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (cls) e.className = cls; if (tag === "button") e.type = "button"; return e; };
      const winner = () => { const w = (api.getShown || api.getLeader)(); return w && w.units && w.units.length ? w : null; };      // or the attempt that is looked at
      const CSS = `
        #resultsWindow { display: flex; flex-direction: column; min-height: 100%; }
        .rw-head { position: sticky; top: 0; z-index: 2; display: flex; align-items: center; gap: 10px; padding: 10px 16px; background: var(--panel); border-bottom: 1px solid var(--border); }
        .rw-head h2 { margin: 0 auto; font-size: 16px; } .rw-head h2:has(+ .rw-shown:not([hidden])) { margin-right: 4px; }
        .rw-body { padding: 14px 16px 18px; } .rw-grid { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr); gap: 14px; align-items: start; }
        .rw-grid > div { display: grid; gap: 14px; } .rw-panel { background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 10px; min-width: 0; }
        .rw-panel:not(:has(> [data-place] > * > *)) { display: none; } .rw-bare { background: none; border: none; padding: 0; }
        .rw-title { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 8px; font-size: 13px; font-weight: 700; color: var(--ink); } .rw-title button { padding: 3px 10px; }
        .rw-picture { display: block; width: 100%; aspect-ratio: 1; border-radius: 6px; } .rw-note { font-size: 12px; color: var(--soft); margin-top: 6px; line-height: 1.5; }
        [data-view=finished] .rw-grid { grid-template-columns: minmax(0, 2.1fr) minmax(0, 1fr); } [data-view=finished] #resultPicture { aspect-ratio: auto; height: calc(90vh - 150px); } [data-view=finished] [data-panel=replay] { display: none; }
        [data-view=replay] .rw-grid { grid-template-columns: minmax(0, 1fr); } [data-view=replay] .rw-grid > div:first-child, [data-view=replay] [data-panel=formula], [data-view=replay] [data-panel=yardstick], [data-view=replay] [data-panel=graph] { display: none; }
        [data-view=graph] .rw-grid { grid-template-columns: minmax(0, 1.7fr) minmax(0, 1fr); } [data-view=graph] :is([data-panel=yardstick], [data-panel=replay], [data-panel=formula]) { display: none; }
        .rw-shown { display: flex; align-items: center; gap: 8px; }
        .rw-low { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 250px), 1fr)); gap: 14px; align-items: start; } .rw-low > div:last-child { display: grid; gap: 14px; }
        .rw-empty { margin: auto; text-align: center; max-width: 420px; padding: 40px 16px; } .rw-empty p { color: var(--pale); margin: 0 0 14px; }
        @media (max-width: 860px) { .rw-grid, [data-view=finished] .rw-grid, [data-view=graph] .rw-grid { grid-template-columns: minmax(0, 1fr); } [data-view=finished] #resultPicture { height: auto; aspect-ratio: 1; } .rw-head { flex-wrap: wrap; } .rw-head h2 { font-size: 14px; } }`;

      function open(view) {
        const has = !!winner();
        api.openPluginModal('<div id="resultsWindow"></div>', { wide: true });
        const root = document.getElementById("resultsWindow"), head = make("div", undefined, "rw-head"), back = make("button", "\u2190 Main screen"), all = make("button", "\u2190 All results"), down = make("button", "Exports \u2193");
        const style = document.createElement("style"); style.textContent = CSS;
        back.addEventListener("click", () => api.closePluginModal());
        const title = make("h2", "Results"), shown = make("div", undefined, "rw-shown"); title.setAttribute("role", "status"); shown.hidden = true;
        head.append(back, all, title, shown, down); root.append(style, head);
        // Buttons that other plugins add to the group "results" stand here, also before the first sweep.
        const tools = () => {
          const p = make("div", undefined, "rw-tools"), more = api.getToolbar("results"), row = make("div"); if (!more.length) return p;
          row.style.cssText = "display:flex;gap:8px;flex-wrap:wrap;"; p.style.marginTop = "14px"; p.append(make("div", "More tools", "rw-title"), row);
          more.forEach(b => { const x = make("button", b.label); x.title = b.note; x.addEventListener("click", b.press); row.appendChild(x); });
          return p;
        };
        if (!has) {
          all.hidden = down.hidden = true;
          const empty = make("div", undefined, "rw-empty"), go = make("button", "Start a sweep", "primary");
          empty.append(make("p", "There is no finished sweep yet. The layout, its numbers and the replay appear here after one."), go);
          go.addEventListener("click", () => { api.closePluginModal(); document.getElementById("toggleRunBtn").click(); });
          empty.appendChild(tools()); root.appendChild(empty); return;
        }
        // Every panel is a place. What stands in it comes from parts, and a place without parts takes no room.
        const body = make("div", undefined, "rw-body"), grid = make("div", undefined, "rw-grid"), left = make("div"), right = make("div");
        const panel = (place, title, wide, bare) => {
          const p = make("div", undefined, "rw-panel" + (bare ? " rw-bare" : "")), spot = make("div"); p.dataset.panel = place; spot.dataset.place = "results." + place;
          if (title) { const t = make("div", undefined, "rw-title"); t.appendChild(make("span", title)); if (wide) { const b = make("button", "Wide view"); b.addEventListener("click", () => show(root.dataset.view === wide ? "" : wide)); b.dataset.wide = wide; t.appendChild(b); } p.appendChild(t); }
          p.appendChild(spot); return p;
        };
        const details = panel("summary", "", "", true), low = make("div", undefined, "rw-low"), side = make("div"), exports = panel("exports", "Exports"), picture = panel("picture", "Finished layout", "finished"), graph = panel("graph", "All attempts", "graph"); exports.style.marginTop = "14px";
        side.append(panel("change", "Change it and run again"), panel("cut", "Can it be cut?")); low.append(details, side);
        const beside = [panel("formula", "How they were placed"), panel("yardstick", "How good is it?"), graph, panel("replay", "Replay", "replay")];
        const before = make("button", "\u2190"), after = make("button", "\u2192"), home = make("button", "Back to the winner", "primary"); shown.id = "shownAttempt"; title.id = "resultsTitle"; home.id = "backToWinner";
        [[before, "The attempt before it"], [after, "The attempt after it"]].forEach(([b, t]) => { b.title = t; b.setAttribute("aria-label", t); });
        shown.append(before, after, home); grid.append(left, right); body.append(grid, exports); root.appendChild(body);
        // Another attempt than the winner is on show: the title says so and offers the way back. It stays in sight, and nothing below it moves.
        const list = () => (api.getAttempts ? api.getAttempts() : []).filter(a => a.whole), sayShown = () => {
          const w = winner(), own = list(), at = w ? own.findIndex(a => a.index === w.id) : -1, a = own[at], other = !!a && !a.winner;
          shown.hidden = !other; title.textContent = other ? "Attempt #" + a.index + ", " + (a.placement === "rows" ? "in rows" : "by the formula") + ": not the winner" : "Results"; picture.querySelector(".rw-title span").textContent = other ? "Attempt #" + a.index : "Finished layout"; if (!other) return;
          before.disabled = at <= 0; after.disabled = at >= own.length - 1; before.onclick = () => api.showAttempt(own[at - 1].index); after.onclick = () => api.showAttempt(own[at + 1].index);
        };
        home.addEventListener("click", () => api.showAttempt(null)); if (api.watchShown) { const undo = api.watchShown(() => { if (root.isConnected) sayShown(); else undo(); }); } sayShown();
        function show(v) {
          root.dataset.view = v; all.hidden = !v;
          left.append(...(v === "graph" ? [graph] : v === "finished" ? [picture] : [picture, low])); right.append(...(v === "graph" ? [picture, low] : v === "finished" ? [low] : []), ...beside.filter(p => v !== "graph" || p !== graph));
          root.querySelectorAll("[data-wide]").forEach(b => { b.textContent = b.dataset.wide === v ? "Normal view" : "Wide view"; });
          root.closest(".modal").scrollTop = 0; window.dispatchEvent(new Event("resize"));
        }
        all.addEventListener("click", () => show(""));
        down.addEventListener("click", () => exports.scrollIntoView({ behavior: "smooth", block: "end" }));
        show(["finished", "replay", "graph"].includes(view) ? view : "");
        body.appendChild(tools());
        api.fillPlaces();
        back.focus();
      }
      api.registerToolbarGroup("results");
      api.addCompletionAction("See the results", (ev) => open(ev && ev.currentTarget ? ev.currentTarget.dataset.view : ""), { opens: "results" });

      // --- The finished layout
      api.registerPart({ id: "finished-layout", apiVersion: 1, name: "Finished layout", places: ["results.picture"], mount(box) {
        const w = winner(); if (!w) return;
        const outline = w.outline || api.getContainerOutline(), round = outline.shape === "circle", group = api.fullSizeCircle(w.units), limit = group.limit, cvs = make("canvas", undefined, "rw-picture"), note = make("div", undefined, "rw-note");
        const shape = outline.shape.charAt(0).toUpperCase() + outline.shape.slice(1);
        cvs.id = "resultPicture"; cvs.setAttribute("role", "img"); cvs.setAttribute("aria-label", "The finished layout: " + w.units.length + " units in a " + outline.shape);
        const draw = () => {
          const ring = round && !!api.layoutPrefs.showRTheo;
          // Zoom to the container and the achieved layout; the dashed ring only widens the view when switched on.
          const extent = Math.max(w.rEff, outline.extent, ring ? Math.hypot(group.x, group.y) + limit : 0);
          api.renderLayout(cvs, { units: w.units, outline }, { extent, fill: 0.47, background: C("paper"), minRadiusPx: 1.5, unitStrokePx: 1.2, palette: { gen0Fill: C("best", 0.4), gen0Stroke: C("best"), gen1Fill: C("filler", 0.22), gen1Stroke: C("filler-edge", 0.5) },
            rings: round ? { rEff: w.rEff, rTheo: ring ? limit : 0, rTheoAt: group } : {} });
        };
        const key = (color, text) => { const s = make("span", text); s.style.cssText = "color:" + color + "; margin-right:14px;"; return s; };
        note.append(key("var(--sky)", "\u25cf Full-size units"), ...(w.units.some(u => u.gen) ? [key("var(--filler-edge)", "\u25cf Small gap fillers")] : []), round ? key("var(--leaf)", "\u25cb Farthest unit edge") : key("var(--sky)", "\u25ad " + shape + " container"));
        if (round && limit > 0) {
          const l = make("label"), t = make("input"), above = Math.max(0, (group.radius / limit - 1) * 100), say = make("div");
          t.type = "checkbox"; t.id = "showLimit"; t.checked = !!api.layoutPrefs.showRTheo; t.addEventListener("change", () => { api.layoutPrefs.showRTheo = t.checked; draw(); });
          l.style.color = "var(--warn)"; l.append(t, " show the smallest possible circle (dashed)");
          say.title = "No arrangement of the full-size units at this spacing can fit in a smaller circle. Small gap fillers are not counted.";
          say.append(make("b", "Smallest possible circle for " + group.count + " full-size units: "), limit.toFixed(2) + ". Around them now: " + group.radius.toFixed(2) + " (" + (above < 0.05 ? "at the limit" : above.toFixed(1) + "% wider") + ")");
          note.append(l, say);
        }
        const save = make("button", "Save picture"); save.style.cssText = "margin-top:8px; padding:4px 10px;";
        save.addEventListener("click", () => cvs.toBlob(b => api.saveFile("playced-layout.png", b)));
        note.appendChild(make("div")).appendChild(save);
        box.append(cvs, note); api.watchCanvas(cvs, draw); draw();
        if (api.addMenu) return api.addMenu({ id: "finished layout", where: "#resultPicture", items: () => { const wide = document.querySelector('#resultsWindow [data-wide="finished"]'), home = document.getElementById("backToWinner"); return [{ label: "Save this picture", run: () => save.click() }, wide && { label: wide.textContent, run: () => wide.click() }, home && home.getClientRects().length > 0 && { label: home.textContent, run: () => home.click() }]; } });
      } });

      // --- The formula. The backup engine keeps no record for the summary, so its few numbers are shown here.
      api.registerPart({ id: "winning-formula", apiVersion: 1, name: "Winning formula", places: ["results.formula"], mount(box, part) {
        const w = winner(), cfg = api.getConfig(); if (!w) return;
        const line = (name, text) => { const d = make("div"); d.style.cssText = "font-family:monospace; font-size:13px; line-height:1.6; overflow-wrap:anywhere;"; d.append(make("b", name + " = "), text); return d; };
        const rows = part.record && part.summary().rows;
        if (rows) box.append(make("div", rows + "."), make("div", "Of all the rows that were tried, these hold the most units." + (part.record.config.legacy.mode === "rows" ? "" : " They did better than the formula."), "rw-note")); else box.append(line("r(n)", w.rExpr || cfg.rExpr), line("theta(n)", w.thetaExpr || cfg.thetaExpr), line("offset", String(+Number(w.offset || 0).toFixed(4))));
        if (!part.record) { const full = w.units.filter(u => !u.gen).length; box.appendChild(make("div", "Efficiency " + ((w.eta || 0) * 100).toFixed(2) + "%. " + full + " units and " + (w.units.length - full) + " small fillers.", "rw-note")); }
      } });
    }
  };

  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);
