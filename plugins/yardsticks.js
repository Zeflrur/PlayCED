// @visualTitle: Yardsticks
// Plugin: yardsticks.js — How good a layout is: beside plain rows, the best known one and the proven limit
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
(function(FDIP) {
  const MODULE = {
    meta: {
      name: "yardsticks", version: "1.0.1",
      title: "Yardsticks", summary: "Shows how good a layout is: beside plain rows, the best known layout and the proven limit.",
      features: ["The most that can ever fit, by a proven bound", "The best published layouts for circles in a circle", "What plain rows would hold, with a way to try them"],
      requires: ["registerPart", "limits"]
    },
    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== (fn === "limits" ? "object" : "function"));
      return { ok: missing.length === 0, missing };
    },
    dryRun() { return { ok: true, preview: "Four bars: this layout, plain rows, the best known one and the proven limit." }; },

    mount(api) {
      const make = (tag, text, css) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (css) e.style.cssText = css; if (tag === "button") e.type = "button"; return e; };
      api.registerPart({ id: "yardsticks", apiVersion: 1, name: "How good is it?", places: ["results.yardstick"], mount(box, part) {
        const record = part.record; if (!record) return;
        const y = api.limits.yardsticks(record);
        if (!y) { box.appendChild(make("div", record.container ? "There is no yardstick for this kind of layout." : "Without a container there is nothing to measure it by.", "font-size:12px;color:var(--soft);")); return; }
        const K = api.kernel, count = y.asks === "count", s = part.summary(), n = v => v.toLocaleString("en-US"), units = v => n(v) + (v === 1 ? " unit" : " units"), near = (a, b) => Math.abs(a - b) <= 1e-4 * Math.max(a, b);
        // A size in the words of its container, and how much larger one is than another.
        const words = K.containerWords(s), size = v => K.describeContainer(words, v, part.unit).replace(/^.*? (of radius |with sides of |of size |of )/, ""), more = (a, b) => ((a / b - 1) * 100).toFixed(1) + "%";
        const show = v => count ? n(v) : size(v), rows = [["This layout", y.mine, "var(--leaf)", ""]];
        const byRows = !!s.rows, best = count ? Math.max : Math.min, rowsBest = y.rows === null ? null : byRows ? best(y.rows, y.mine) : y.rows;
        if (rowsBest !== null && !(byRows && (count ? y.mine >= y.rows : y.mine <= y.rows * 1.003))) rows.push(["Plain rows", rowsBest, "var(--sky)", "Worked out here"]);
        if (y.known !== null) rows.push(["Best known", y.known, "var(--filler-edge)", "Published; not always proven"]);
        if (y.limit !== null) rows.push(["Proven limit", y.limit, "var(--warn)", count ? "More can never fit" : "Smaller is impossible"]);
        const top = Math.max(...rows.map(r => r[1])) || 1, table = make("div", undefined, "display:grid;grid-template-columns:auto minmax(60px,1fr) auto;gap:6px 10px;align-items:center;font-size:12px;"); table.setAttribute("role", "table"); table.setAttribute("aria-label", "This layout beside its yardsticks");
        rows.forEach(([name, v, color, note], i) => {
          const bar = make("div", undefined, "height:12px;border-radius:0 4px 4px 0;background:" + color + ";opacity:" + (i ? 0.75 : 1) + ";width:" + Math.max(1, v / top * 100).toFixed(1) + "%;"), line = make("div"), one = make("div", undefined, "display:contents;"), label = make("div", name, i ? "" : "font-weight:700;");
          one.setAttribute("role", "row"); line.setAttribute("role", "presentation"); label.setAttribute("role", "rowheader"); label.title = note; line.appendChild(bar);
          const value = make("div", show(v), "text-align:right;" + (i ? "" : "font-weight:700;")); value.setAttribute("role", "cell"); one.append(label, line, value); table.appendChild(one);
        });
        box.appendChild(table);

        const say = [], note = make("div", undefined, "font-size:12px;color:var(--soft);margin-top:8px;line-height:1.5;");
        const all = count && y.asked !== null && y.mine >= y.asked, better = y.rows !== null && !byRows && (count ? y.rows > y.mine : y.rows < y.mine * 0.998);
        if (count) {
          if (y.mine >= y.limit) say.push("Nothing can hold more: this is proven.");
          else if (all) say.push("All " + units(y.asked) + " fit, with room to spare.");
          else if (y.known !== null && y.mine >= y.known) say.push("As many as in the best layout known.");
          else if (y.known !== null) say.push("The best layout known holds " + units(y.known - y.mine) + " more.");
          else say.push("At most " + units(y.limit - y.mine) + " more could ever fit; how many really can is not known.");
          if (better && !all) say.push("Plain rows would hold " + units(y.rows - y.mine) + " more.");
        } else {
          if (y.limit !== null && near(y.mine, y.limit)) say.push("No container of this shape can be smaller: this is proven.");
          else if (y.known !== null) say.push(near(y.mine, y.known) ? "As small as the best layout known." : "The best layout known fits a container " + more(y.mine, y.known) + " smaller across.");
          else if (y.limit !== null) say.push("At most " + more(y.mine, y.limit) + " larger across than the smallest possible.");
          if (better) say.push("Plain rows would fit a smaller one.");
        }
        say.push("Small fillers are not counted.");
        note.appendChild(make("span", say.join(" ")));
        if (y.known !== null && y.table.url) { const a = make("a", "Source of the best known layouts"); a.href = y.table.url; a.target = "_blank"; a.rel = "noopener noreferrer"; a.title = y.table.source; a.style.color = "var(--sky)"; note.append(" ", a); }
        box.appendChild(note);
        if (better && !all && typeof api.runAgain === "function") { const b = make("button", "Place them in rows", "margin-top:8px;padding:4px 10px;"); b.id = "tryRows"; b.addEventListener("click", () => { api.closePluginModal(); api.runAgain({ mode: "rows" }); }); box.appendChild(b); }
      } });
    }
  };

  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);
