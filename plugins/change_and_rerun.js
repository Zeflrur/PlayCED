// @visualTitle: Change and Run Again
// Plugin: change_and_rerun.js — Change one thing about the run in the results, run it again, and see what it made of it
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
(function(FDIP) {
  const MODULE = {
    meta: {
      name: "change_and_rerun", version: "1.0.1",
      title: "Change and run again", summary: "Change the gap, the margin or the number of units from the results, and compare.",
      features: ["Smallest gap between units, room along the edge, number of units, small fillers", "Says what the change brought", "One press goes back"],
      requires: ["registerPart", "openResults", "closePluginModal", "runAgain", "onRunComplete"]
    },
    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== "function");
      return { ok: missing.length === 0, missing };
    },
    dryRun() { return { ok: true, preview: "Three fields and a button beside the summary." }; },

    mount(api) {
      const K = api.kernel, make = (tag, text, css) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (css) e.style.cssText = css; if (tag === "button") e.type = "button"; return e; };
      let waiting = null, last = null;                     // the run that was changed, until the new one is done; and what the two gave

      // What of a run can be changed here: how to read it from the record, and which settings it becomes.
      const box_ = r => r.winner && r.winner.container || r.container;
      const FIELDS = [
        { key: "gap", label: "Smallest gap between units", length: true, min: 0, note: "Also for the small fillers", read: r => Math.max(0, r.config.tolerance), puts: v => ({ "overlap.mode": v > 0 ? "units" : "none", "overlap.value": v > 0 ? -v : 0, fullGap: true }) },
        { key: "margin", label: "Room along the edge", length: true, min: 0, needs: r => !!r.container, read: r => box_(r).inset || 0, puts: v => ({ margin: v }) },
        { key: "units", label: "Units", min: 1, whole: true, needs: r => r.config.solveMode.id !== "fill", read: r => r.config.count, puts: v => ({ targetN: v }) },
        { key: "fill", label: "Fill the gaps with small units", tick: true, read: r => !!(r.config.legacy && r.config.legacy.stepDown), puts: v => ({ stepDown: v }) }
      ];
      const FIGURES = [["Units", s => s.units.placed, 0], ["Small fillers", s => s.units.fillers, 0], ["Covered", s => s.material.share === null ? null : s.material.share * 100, 2, "%"], ["Container size", s => s.mode === "fit" && s.container ? s.container.final.size : null, 2]];
      const figuresOf = r => { const s = K.summarizeRun(r); return FIGURES.map(([, of]) => of(s)); };

      function start(record, changes) {
        waiting = { figures: figuresOf(record), back: Object.fromEntries(FIELDS.filter(f => !f.needs || f.needs(record)).flatMap(f => Object.entries(f.puts(f.read(record))))) };
        const legacy = record.config.legacy || {}; waiting.back.fullGap = legacy.fullGap === true; if (record.config.tolerance < 0) Object.assign(waiting.back, { "overlap.mode": "units", "overlap.value": -record.config.tolerance });
        api.closePluginModal(); if (!api.runAgain(changes)) waiting = null;
      }
      api.onRunComplete(record => {
        if (!waiting) { last = null; return; } const was = waiting; waiting = null;
        last = record ? { before: was.figures, after: figuresOf(record), back: was.back, of: record.hashes.result } : null; if (record) setTimeout(() => api.openResults(), 0);
      });

      api.registerPart({ id: "change-and-rerun", apiVersion: 1, name: "Change and run again", places: ["results.change"], whole: true, mount(box, part) {
        const record = part.record; if (!record) return;
        const mm = record.config.length === "mm", per = mm && part.unit ? K.LENGTH_UNITS[part.unit].per : 1, unit = mm && part.unit ? ", " + K.LENGTH_UNITS[part.unit].label : "", inputs = [], go = make("button", "Run again", "margin-top:6px;"), say = make("div", undefined, "margin-top:8px;line-height:1.5;"); box.style.fontSize = "13px"; go.className = "primary"; go.id = "changeRun";
        FIELDS.filter(f => !f.needs || f.needs(record)).forEach(f => {
          const e = make("input"), l = make("label", undefined, "display:flex;gap:8px;align-items:center;margin:4px 0;"), was = f.read(record), shown = f.tick ? was : +(was / (f.length ? per : 1)).toFixed(5); if (f.note) l.title = f.note; e.id = "change-" + f.key;
          if (f.tick) { e.type = "checkbox"; e.checked = was; l.append(e, f.label); } else { e.type = "number"; e.min = f.min; e.step = f.whole ? "1" : "any"; e.style.cssText = "width:84px;flex:none;"; e.value = shown; l.append(make("span", f.label + (f.length ? unit : ""), "flex:1 1 auto;"), e); }
          const now = () => { if (f.tick) return e.checked; const v = parseFloat(e.value); return !Number.isFinite(v) || v < f.min ? null : f.whole ? Math.floor(v) : v * (f.length ? per : 1); };
          inputs.push({ f, now, changed: () => f.tick ? e.checked !== was : e.value !== String(shown) }); e.addEventListener("input", ready); e.addEventListener("change", ready); e.addEventListener("keydown", x => { if (x.key === "Enter" && !go.disabled) go.click(); }); box.appendChild(l);
        });
        function ready() { go.disabled = !inputs.some(i => i.changed()) || inputs.some(i => i.changed() && i.now() === null); }
        go.addEventListener("click", () => start(record, Object.assign({}, ...inputs.filter(i => i.changed()).map(i => i.f.puts(i.now())))));
        box.append(go, say); ready();
        if (!last || last.of !== record.hashes.result) return;
        // What the change brought, beside what there was before.
        const t = make("table", undefined, "border-collapse:collapse;"), cell = (tag, text, css) => make(tag, text, "padding:1px 14px 1px 0;text-align:left;font-weight:" + (tag === "th" ? 600 : 400) + ";" + (css || "")), head = make("tr"), num = (v, d) => v.toLocaleString("en-US", { maximumFractionDigits: d, minimumFractionDigits: d });
        ["", "Before", "Now"].forEach(x => head.appendChild(cell("th", x, "color:var(--soft);"))); t.appendChild(head); t.id = "changeResult";
        FIGURES.forEach(([name, , digits, after], i) => { const [a, b] = [last.before[i], last.after[i]]; if (a === null || b === null || !a && !b) return; const row = make("tr"), d = b - a; row.append(cell("th", name), cell("td", num(a, digits) + (after || "")), cell("td", num(b, digits) + (after || "") + (Math.abs(d) < 0.5 * Math.pow(10, -digits) ? "" : " (" + (d > 0 ? "+" : "\u2212") + num(Math.abs(d), digits) + ")"))); t.appendChild(row); });
        const undo = make("button", "Back to how it was", "margin-top:6px;"), old = last.back; undo.id = "changeBack"; undo.addEventListener("click", () => start(record, old)); say.append(t, undo);
      } });
    }
  };

  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);
