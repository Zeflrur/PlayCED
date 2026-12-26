// @visualTitle: Screen Parts
// Plugin: screen_parts.js — Choose which parts of the screen are shown where
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
(function(FDIP) {
  const MODULE = {
    meta: { name: "screen_parts", version: "1.0.3",
      title: "Screen parts", summary: "Lets you choose which parts of the screen are shown where.",
      features: ["One tick per part and place", "Remembers your choice in this browser"],
      requires: ["getFace", "showPart", "addToolbarButton", "openPluginModal"] },
    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== "function");
      return { ok: missing.length === 0, missing };
    },
    dryRun() { return { ok: true, preview: "A list of screen parts to switch on and off." }; },

    mount(api) {
      api.addToolbarButton("Screen Parts", () => {
        api.openPluginModal(`<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
          <h3 style="margin:0;color:var(--sky);font-size:15px;">Screen parts</h3><button onclick="FDIP.closePluginModal()">Close</button></div>
          <p style="font-size:13px;margin:0 0 10px;">Tick what you want to see in each place. Plugins can add parts beside the built-in ones. Your choice is kept in this browser.</p>
          <div id="screenPartsList" style="font-size:13px;line-height:1.7;"></div>`);
        const list = document.getElementById("screenPartsList");
        api.getFace().forEach(p => {
          const head = document.createElement("div");
          head.textContent = p.name + (p.size === "full" ? " (full version)" : " (one line)"); head.style.cssText = "font-weight:700;margin-top:8px;";
          list.appendChild(head);
          if (!p.parts.length) list.appendChild(document.createTextNode("No parts for this place."));
          p.parts.forEach(x => {
            const l = document.createElement("label"), c = document.createElement("input");
            c.type = "checkbox"; c.checked = x.shown; l.style.display = "block";
            c.addEventListener("change", () => api.showPart(p.place, x.id, c.checked));
            l.append(c, " " + x.name); list.appendChild(l);
          });
        });
      }, { group: "system" });
    }
  };

  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);
