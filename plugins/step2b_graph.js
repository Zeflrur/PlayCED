// @visualTitle: Graph of All Attempts
// Plugin: step2b_graph.js — Every attempt as a point: point at it to see it, click it to look at its layout
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
(function(FDIP) {
  const MODULE = {
    meta: {
      name: "step2b_graph", version: "3.0.1",
      title: "Graph of all attempts", summary: "Shows every attempt as a point you can look at.",
      features: ["Point at an attempt to see its layout and numbers", "Click it to see it large, and go back to the winner", "Choose what each axis shows", "Lines for what is possible", "The same as a table"],
      requires: ["getLeader", "getSessions", "registerPart", "renderLayout", "color"]
    },

    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== "function");
      return { ok: missing.length === 0, missing };
    },
    dryRun(mock) {
      const n = (mock.getSessions() || []).length;
      return n ? { ok: true, preview: "Ready to draw " + n + (n === 1 ? " attempt." : " attempts.") } : { ok: false, reason: "There are no attempts to draw." };
    },

    mount(api) {
      const SVG = "http://www.w3.org/2000/svg", KEEP = "playced_graph_v1", K = api.kernel;
      const make = (tag, text, css) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (css) e.style.cssText = css; if (tag === "button") e.type = "button"; return e; };
      const draw = (tag, at, inside) => { const e = document.createElementNS(SVG, tag); Object.entries(at).forEach(([k, v]) => e.setAttribute(k, v)); if (inside !== undefined) e.textContent = inside; return e; };
      const FORMULA = "var(--formula)", ROWS = "var(--rows)", WINNER = "var(--leaf)", PAPER = "var(--paper)", QUIET = "var(--soft)", INK = "var(--ink)";      // the first two are checked for colour blindness; shape tells them apart too
      const n = (v, d) => v.toLocaleString("en-US", { maximumFractionDigits: d === undefined ? 2 : d });

      // What an axis can show. Whoever adds a measure adds one line.
      const MEASURES = {
        index: { name: "Attempt", whole: true, say: v => "#" + v },
        covered: { name: "Covered", of: a => a.covered === null ? null : a.covered * 100, say: v => v.toFixed(2) + "%", tick: v => n(v, 1) + "%" },
        units: { name: "Full-size units", whole: true },
        fillers: { name: "Small fillers", whole: true },
        size: { name: "Container size", length: true },
        offset: { name: "Offset" },
        reach: { name: "Farthest from the middle", length: true },
        skipped: { name: "Steps without a place", whole: true }
      };
      const valueOf = (key, a) => { const m = MEASURES[key], v = m.of ? m.of(a) : a[key]; return typeof v === "number" && isFinite(v) ? v : null; };

      // The attempts as numbers. The backup engine keeps no record, so there they come from its sessions.
      function attemptsOf(record) {
        if (record && api.getAttempts) return api.getAttempts();
        const lead = api.getLeader();
        return (api.getSessions() || []).filter(s => s.units && s.units.length).map(s => { const full = s.units.filter(u => !u.gen).length; return { index: s.id, status: "complete", placement: "formula", offset: s.offset, size: null, units: full, fillers: s.units.length - full, covered: s.eta, reach: s.rEff, skipped: null, winner: s === lead, whole: false }; }).sort((a, b) => a.index - b.index);
      }

      // Lines that say what is possible, for the measure on the upright axis. The densest patterns and their sources are in core/fdip_limits.js.
      function linesFor(key, record, list) {
        const legacy = record && record.config.legacy || {}, unit = legacy.unit, out = [];
        if (key === "covered") {
          if (unit) try { const at = K.getGeometry(record.geometry.id).pattern(unit.shape, unit.params, 0, false).cover * 100; out.push({ at, says: "Best pattern found: " + at.toFixed(2) + "%", note: "Best repeating pattern found for this shape, full-size units" }); } catch (e) { /* no pattern for it */ }
          else {
            out.push({ at: Math.PI / Math.sqrt(12) * 100, says: "Equal circles without end: 90.69%", note: "Equal circles on an endless plane. A border only makes it harder" });
            if (list.some(a => a.fillers)) out.push({ at: 95.03, says: "With small fillers without end: 95.03%", note: "The densest pattern known with fillers of this size" });
          }
          if (list.length > 2) { const v = list.map(a => valueOf(key, a)).filter(x => x !== null).sort((a, b) => a - b), at = v.length ? (v[Math.floor((v.length - 1) / 2)] + v[Math.ceil((v.length - 1) / 2)]) / 2 : null; if (at !== null) out.push({ at, says: "Median: " + at.toFixed(2) + "%", note: "Half of the attempts are above it", quiet: true }); }
        }
        if (key === "units" && record && api.limits) {
          let y = null; try { y = api.limits.yardsticks(record); } catch (e) { /* nothing to compare with */ }
          if (y && y.asks === "count") {
            if (y.known !== null) out.push({ at: y.known, says: "Best known: " + y.known, note: "Published; not always proven" });
            if (y.limit !== null) out.push({ at: y.limit, says: "Proven limit: " + y.limit, note: "More can never fit" });
          }
          if (record.config.solveMode.id !== "fill" && record.config.count) out.push({ at: record.config.count, says: "Asked for: " + record.config.count, note: "The number in the settings" });
        }
        return out;
      }

      // Round steps for an axis: 1, 2 or 5 times a power of ten.
      function ticksOf(lo, hi, most, whole) {
        const raw = (hi - lo) / Math.max(1, most), ten = Math.pow(10, Math.floor(Math.log10(raw))), step = Math.max(whole ? 1 : 0, [1, 2, 5, 10].map(k => k * ten).find(s => s >= raw * 0.999)), out = [];
        for (let v = Math.ceil(lo / step - 1e-9) * step; v <= hi + step * 1e-9; v += step) out.push(+v.toPrecision(12));
        return out;
      }

      api.registerPart({ id: "efficiency-graph", apiVersion: 1, name: "Graph of all attempts", places: ["results.graph"], whole: true, mount(box, part) {
        const record = part && part.record, list = attemptsOf(record), mode = record ? record.config.solveMode.id : "manual"; if (!list.length) return;
        const say = (key, v) => MEASURES[key].say ? MEASURES[key].say(v) : MEASURES[key].length && record && record.config.length === "mm" ? K.lengthText(v, "mm", part.unit) : n(v);
        const varies = key => new Set(list.map(a => valueOf(key, a)).filter(v => v !== null)).size > 1, usable = Object.keys(MEASURES).filter(key => key === "index" || varies(key));
        const alike = !["covered", "units", "size"].some(varies);
        // The first look depends on the goal: what was asked for goes up, what was varied goes across.
        const first = mode === "fit" ? { x: "size", y: "units" } : mode === "fill" ? { x: "index", y: "units" } : { x: "index", y: "covered" };
        let kept = {}; try { kept = JSON.parse(localStorage.getItem(KEEP)) || {}; } catch (e) {}
        const own = Object.assign({}, first, kept[mode]), axis = { x: usable.includes(own.x) ? own.x : "index", y: usable.includes(own.y) && own.y !== "index" ? own.y : varies("units") ? "units" : "covered" };

        const bar = make("div", undefined, "display:flex;flex-wrap:wrap;gap:6px 14px;font-size:12px;margin-bottom:6px;"), wrap = make("div", undefined, "position:relative;"), key = make("div", undefined, "display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12px;margin-top:6px;color:var(--pale);");
        const svg = draw("svg", { id: "attemptGraph", role: "group", "aria-label": "Every attempt as a point. Arrow keys go from one to the next, Enter shows its layout" }); svg.style.cssText = "display:block;width:100%;border-radius:6px;background:" + PAPER + ";touch-action:manipulation;";
        const tip = make("div", undefined, "position:absolute;z-index:3;display:flex;gap:10px;pointer-events:none;max-width:min(330px,96%);padding:8px;background:var(--card);border:1px solid var(--edge);border-radius:8px;box-shadow:0 6px 20px #00000080;font-size:12px;line-height:1.5;"), small = make("canvas", undefined, "width:104px;height:104px;flex:none;border-radius:5px;"), words = make("div");
        tip.id = "attemptTip"; tip.setAttribute("role", "status"); tip.hidden = true; tip.append(small, words); wrap.append(svg, tip);
        const choose = (id, label, keys, which) => {
          const l = make("label", label + " "), s = make("select"); s.id = id; keys.forEach(k => { const o = make("option", MEASURES[k].name); o.value = k; s.appendChild(o); }); s.value = axis[which];
          s.addEventListener("change", () => { axis[which] = s.value; kept[mode] = { x: axis.x, y: axis.y }; try { localStorage.setItem(KEEP, JSON.stringify(kept)); } catch (e) {} paint(); }); l.appendChild(s); bar.appendChild(l);
        };
        if (list.length > 1) { const up = usable.filter(k => k !== "index"); choose("graphY", "Up:", up.length ? up : ["covered"], "y"); choose("graphX", "Across:", usable, "x"); }
        if (list.length > 1 && alike) box.appendChild(make("div", "All " + list.length + " attempts came out equally good.", "font-size:13px;margin-bottom:6px;"));
        box.append(bar, wrap, key);

        let points = [], hot = null, shown = null, size = "";
        const nameOf = a => "Attempt #" + a.index + (a.placement === "rows" ? ", in rows" : ", by the formula"), short = a => mode === "fit" && record.config.count && a.units !== null && a.units < record.config.count;      // Fit: a size that did not hold them all
        const facts = a => [a.units === null ? a.count ? n(a.count) + " units with small fillers" : null : n(a.units) + (a.units === 1 ? " unit" : " units") + (a.fillers ? ", " + n(a.fillers) + " small fillers" : ""), a.covered === null ? null : (a.covered * 100).toFixed(2) + "% covered",
          varies("size") && a.size !== null ? "Container size " + say("size", a.size) : null, a.offset ? "Offset " + n(a.offset, 4) : null, a.skipped ? n(a.skipped) + (a.skipped === 1 ? " step" : " steps") + " without a place" : null, short(a) ? "Not all of them fit" : null].filter(Boolean);

        function paint() {
          const W = Math.max(260, wrap.clientWidth), wide = !!box.closest('[data-view="graph"]'), H = Math.round(wide ? Math.max(300, Math.min(window.innerHeight * 0.58, W * 0.62)) : W * 0.56), lines = linesFor(axis.y, record, list), pad = { l: 52, r: 16, t: 16, b: 38 }, w = W - pad.l - pad.r, h = H - pad.t - pad.b;
          svg.setAttribute("viewBox", "0 0 " + W + " " + H); svg.style.height = H + "px"; svg.replaceChildren(); size = W + "x" + wide;
          const xs = list.map(a => valueOf(axis.x, a)), ys = list.map(a => valueOf(axis.y, a)), span = (v, more, whole) => { const all = v.filter(x => x !== null).concat(more); let lo = Math.min(...all), hi = Math.max(...all); if (!all.length) return [0, 1]; const room = hi - lo ? (hi - lo) * 0.07 : whole ? 1 : Math.abs(hi) * 0.05 || 1; return [lo - room, hi + room]; };
          const X = span(xs, [], MEASURES[axis.x].whole), Y = span(ys, lines.map(l => l.at), MEASURES[axis.y].whole); if (axis.y === "covered") Y[1] = Math.min(100, Y[1]);
          const px = v => pad.l + (v - X[0]) / (X[1] - X[0]) * w, py = v => pad.t + h - (v - Y[0]) / (Y[1] - Y[0]) * h, tick = (k, v) => (MEASURES[k].tick || (MEASURES[k].length ? x => say(k, x).replace(/ .*/, "") : MEASURES[k].say || (x => n(x))))(v);
          ticksOf(Y[0], Y[1], h / 42, MEASURES[axis.y].whole).forEach(v => svg.append(draw("line", { x1: pad.l, x2: W - pad.r, y1: py(v), y2: py(v), stroke: "var(--card)" }), draw("text", { x: pad.l - 8, y: py(v) + 4, "text-anchor": "end", fill: QUIET, "font-size": 12 }, tick(axis.y, v))));
          ticksOf(X[0], X[1], w / 64, MEASURES[axis.x].whole).filter(v => axis.x !== "index" || list.some(a => a.index === v)).forEach(v => svg.append(draw("text", { x: px(v), y: H - pad.b + 18, "text-anchor": "middle", fill: QUIET, "font-size": 12 }, tick(axis.x, v))));
          svg.append(draw("text", { x: pad.l + w / 2, y: H - 5, "text-anchor": "middle", fill: QUIET, "font-size": 12 }, MEASURES[axis.x].name));
          const said = []; lines.sort((a, b) => b.at - a.at).forEach(l => {      // the words of two close lines stand on both sides of them
            const y = py(l.at), above = y - 5, at = said.some(s => Math.abs(s - above) < 14) || above < 12 ? y + 14 : above; said.push(at);
            const line = draw("line", { x1: pad.l, x2: W - pad.r, y1: y, y2: y, stroke: l.quiet ? "var(--soft)" : "var(--warn)", "stroke-width": 1.5, "stroke-dasharray": l.quiet ? "2 4" : "6 4" }), text = draw("text", { x: pad.l + 6, y: at, fill: INK, "font-size": 12 }, l.says); [line, text].forEach(e => e.appendChild(draw("title", {}, l.note))); svg.append(line, text);
          });
          if (["index", "offset"].includes(axis.x)) ["formula", "rows"].forEach(kind => {      // these run on, one step after the other
            const path = list.map((a, i) => [a, i]).filter(([a, i]) => a.placement === kind && xs[i] !== null && ys[i] !== null).sort((p, q) => xs[p[1]] - xs[q[1]]).map(([, i], k) => (k ? "L" : "M") + px(xs[i]).toFixed(1) + " " + py(ys[i]).toFixed(1)).join("");
            if (path) svg.append(draw("path", { d: path, fill: "none", stroke: kind === "rows" ? ROWS : FORMULA, "stroke-opacity": 0.45, "stroke-width": 1.5 }));
          });
          points = list.map((a, i) => ({ a, x: xs[i] === null ? null : px(xs[i]), y: ys[i] === null ? null : py(ys[i]) })).filter(p => p.x !== null && p.y !== null);
          const r = points.length > 60 ? 3.5 : 5; points.sort((p, q) => p.a.winner - q.a.winner).forEach(p => {
            const a = p.a, color = a.placement === "rows" ? ROWS : FORMULA, g = draw("g", { role: "button", tabindex: -1, "data-attempt": a.index, "aria-label": nameOf(a) + (a.winner ? ", the winner" : "") + ". " + facts(a).join(". ") }), look = { fill: short(a) ? PAPER : color, stroke: short(a) ? color : PAPER, "stroke-width": 1.5 };
            if (a.winner) g.append(draw("circle", { cx: p.x, cy: p.y, r: r + 5, fill: "none", stroke: WINNER, "stroke-width": 2 }));
            g.append(draw("circle", { cx: p.x, cy: p.y, r: r + 7, fill: "none", stroke: "var(--ink)", "stroke-width": 2, visibility: "hidden", class: "ring" }), a.placement === "rows" ? draw("rect", Object.assign({ x: p.x - r, y: p.y - r, width: 2 * r, height: 2 * r, rx: 1.5 }, look)) : draw("circle", Object.assign({ cx: p.x, cy: p.y, r }, look)));
            g.style.cssText = "cursor:pointer;outline:none;"; g.addEventListener("focus", () => point(p)); p.g = g; svg.appendChild(g);
            if (a.winner) { const left = p.x > W - 80; svg.appendChild(draw("text", { x: p.x + (left ? -14 : 14), y: p.y + (p.y < pad.t + 14 ? 18 : -9), "text-anchor": left ? "end" : "start", fill: INK, "font-size": 12, "font-weight": 700 }, "Winner")); }
          });
          points.sort((p, q) => p.x - q.x || q.y - p.y); if (points.length) (points.find(p => p.a.index === shown) || points.find(p => p.a.winner) || points[0]).g.setAttribute("tabindex", 0);
          mark();
        }
        // The attempt that is looked at has a white ring.
        function mark() { points.forEach(p => { p.g.querySelector(".ring").setAttribute("visibility", hot === p || shown !== null && p.a.index === shown ? "visible" : "hidden"); }); }
        function point(p) {
          if (hot === p) return; hot = p; mark(); if (!p) { tip.hidden = true; return; }
          const also = points.filter(q => q !== p && Math.hypot(q.x - p.x, q.y - p.y) < 4).map(q => "#" + q.a.index), pic = p.a.whole && api.attemptLayout ? api.attemptLayout(p.a.index) : null;
          words.replaceChildren(make("div", nameOf(p.a) + (p.a.winner ? ". The winner" : ""), "font-weight:700;"), ...facts(p.a).map(t => make("div", t)), ...(also.length ? [make("div", "Also here: " + also.slice(0, 6).join(", ") + (also.length > 6 ? " and " + (also.length - 6) + " more" : ""), "color:" + QUIET)] : []),
            ...(list.length > 1 ? [make("div", pic ? p.a.index === (shown === null ? winner : shown) ? "On show now" : "Click to see it large" : p.a.winner ? "" : "This record holds only the winner's steps", "color:var(--sky);")] : []));
          tip.hidden = false; small.hidden = !pic; if (pic) api.renderLayout(small, pic, { fill: 0.46, background: api.color("paper"), unitStrokePx: 0.7, minRadiusPx: 0.6 });
          const W = wrap.clientWidth, w = tip.offsetWidth, h = tip.offsetHeight, right = p.x + 16 + w <= W; tip.style.left = Math.max(0, right ? p.x + 16 : Math.max(0, p.x - 16 - w)) + "px"; tip.style.top = Math.max(0, Math.min(svg.clientHeight - h, p.y - h / 2)) + "px";
        }
        const winner = (list.find(a => a.winner) || {}).index, near = e => { const b = svg.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top; let best = null, d = 36; points.forEach(p => { const q = Math.hypot(p.x - x, p.y - y); if (q < d) { d = q; best = p; } }); return best; };
        // What stands above the graph can get taller or shorter with another attempt. The window scrolls along, so the point stays under the pointer.
        const go = p => {
          if (!p || !p.a.whole || !api.showAttempt) return; const at = svg.getBoundingClientRect().top; api.showAttempt(p.a.index);
          const view = box.closest(".modal"), moved = svg.getBoundingClientRect().top - at; if (view && moved) view.scrollTop += moved;
        };
        svg.addEventListener("pointermove", e => { const p = near(e); svg.style.cursor = p ? "pointer" : ""; point(p); }); svg.addEventListener("pointerleave", () => point(null)); svg.addEventListener("click", e => { const p = near(e); go(p); hot = null; point(p); });
        svg.addEventListener("focusout", e => { if (!svg.contains(e.relatedTarget)) point(null); });
        svg.addEventListener("keydown", e => {
          const at = points.findIndex(p => p.g === document.activeElement), step = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key]; if (at < 0) return;
          if (step) { e.preventDefault(); points[at].g.setAttribute("tabindex", -1); const p = points[Math.max(0, Math.min(points.length - 1, at + step))]; p.g.setAttribute("tabindex", 0); p.g.focus(); } else if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(points[at]); hot = null; point(points[at]); }
        });

        const legend = (mark, text) => { const s = make("span"); s.append(make("span", mark[0] + " ", "color:" + mark[1]), text); key.appendChild(s); };
        if (list.some(a => a.placement === "formula")) legend(["\u25cf", FORMULA], "By the formula"); if (list.some(a => a.placement === "rows")) legend(["\u25a0", ROWS], "In rows"); if (list.some(short)) legend(["\u25cb", INK], "Too small for all of them");
        // The same numbers for whoever would rather read them. It is filled when it is opened.
        const more = make("details", undefined, "font-size:12px;margin-top:6px;"), scroll = make("div", undefined, "overflow:auto;max-height:260px;margin-top:6px;"), cols = ["index", ...Object.keys(MEASURES).filter(k => k !== "index" && list.some(a => valueOf(k, a) !== null))]; more.append(make("summary", "As a table"), scroll); more.id = "graphTable";
        more.addEventListener("toggle", () => {
          if (!more.open || scroll.firstChild) return; const t = make("table", undefined, "border-collapse:collapse;width:100%;"), cell = (tag, text, css) => make(tag, text, "padding:3px 8px;border-bottom:1px solid var(--edge);white-space:nowrap;text-align:right;" + (css || "")), top = make("tr"); cols.forEach(k => top.appendChild(cell("th", MEASURES[k].name, "color:" + QUIET + ";font-weight:600;"))); top.appendChild(cell("th", "Placed", "color:" + QUIET + ";font-weight:600;")); t.appendChild(top);
          list.forEach(a => { const row = make("tr", undefined, a.winner ? "font-weight:700;" : ""); cols.forEach(k => { const v = valueOf(k, a), td = cell("td", k === "index" ? "" : v === null ? "" : say(k, v)); if (k === "index") { const b = make("button", "#" + a.index + (a.winner ? " (winner)" : ""), "padding:1px 8px;font-size:12px;"); b.disabled = !a.whole || !api.showAttempt; b.addEventListener("click", () => api.showAttempt(a.index)); td.appendChild(b); } row.appendChild(td); }); row.appendChild(cell("td", a.placement === "rows" ? "in rows" : "by the formula")); t.appendChild(row); });
          scroll.appendChild(t);
        });
        if (list.length > 1) box.appendChild(more);

        const undo = api.watchShown ? api.watchShown(index => { shown = index; mark(); }) : null, watch = window.ResizeObserver ? new ResizeObserver(() => { if (Math.max(260, wrap.clientWidth) + "x" + !!box.closest('[data-view="graph"]') !== size) { hot = null; tip.hidden = true; paint(); } }) : null;
        if (watch) watch.observe(wrap); paint();
        return () => { if (undo) undo(); if (watch) watch.disconnect(); };
      } });
    }
  };

  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);
