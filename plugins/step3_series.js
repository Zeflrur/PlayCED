// @visualTitle: Compare Formulas
// Plugin: step3_series.js — What to do with a result: save it, or compare it with other formulas in a sweep set
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
(function(FDIP) {
  const MODULE = {
    meta: {
      name: "step3_series", version: "2.1.1",
      title: "Compare formulas", summary: "Compares formulas in a sweep set, with your settings, and adds four more to choose from.",
      features: ["Every formula run by the engine itself", "Four extra growth patterns", "Save the run, its positions as a table, or its formula as text"],
      requires: ["registerFormula", "registerPart", "openSweepSet", "closePluginModal", "saveRun", "saveFile"]
    },
    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== "function");
      return { ok: missing.length === 0, missing };
    },
    dryRun() { return { ok: true, preview: "Four formulas, and a way to compare them all." }; },

    mount(api) {
      [["series_tight", "Tight Phyllotaxis", "r_step * sqrt(n + 0.5 + offset)", "n * 2.39996323"], ["series_tree", "Branching Tree", "r_step * (1 + floor(n / 6) + offset)", "(n % 6) * (tau / 6) + floor(n / 6) * 0.25"],
        ["series_wave", "Harmonic Wave", "r_step * sqrt(n + offset) * (1 + 0.12 * sin(n))", "n * tau / (phi ** 2)"], ["series_vortex", "Logarithmic Vortex", "r_step * log(n + 2 + offset) * 2.1", "n * 0.6180339 * tau"]].forEach(f => api.registerFormula(...f));

      const compare = () => { api.closePluginModal(); api.openSweepSet("formula"); };
      api.registerPart({ id: "result-exports", apiVersion: 1, name: "Save and compare", places: ["results.exports"], mount(box, part) {
        const row = document.createElement("div"); row.style.cssText = "display:flex;gap:8px;flex-wrap:wrap;";
        const add = (text, title, fn) => { const b = document.createElement("button"); b.type = "button"; b.textContent = text; b.title = title; b.addEventListener("click", fn); row.appendChild(b); };
        if (part.record) {                                 // the backup engine leaves nothing to save
          const name = "playced-" + part.record.hashes.result.slice(0, 8);
          add("Save run to a file", "The whole run. It can be opened, checked and compared later", () => api.saveRun());
          add("Save positions as a table", "Every unit with its position and size, for a spreadsheet or another program", () => api.saveFile(name + "-positions.csv", api.kernel.positionsTable(part.record, part.unit), "text/csv"));
          if (!part.summary().rows) add("Save formula as text", "The formula, what its names stand for, and what it gave", () => api.saveFile(name + "-formula.txt", api.kernel.formulaText(part.record)));
        }
        add("Compare with other formulas", "Runs every formula you tick with these settings, one after the other", compare);
        box.appendChild(row);
        if (part.record && part.attempt) { const note = document.createElement("div"); note.style.cssText = "font-size:12px;color:var(--soft);margin-top:6px;"; note.textContent = "\"Save run\" saves the whole run with its winner. The other buttons are for attempt #" + part.attempt + ", which you are looking at."; box.appendChild(note); }
      } });
    }
  };

  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);
