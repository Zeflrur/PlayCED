// @visualTitle: Step2a Results
// Plugin: step2a_results.js — Enlarged Winner Geometry & Highlighted Formula Modal
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
(function(FDIP) {
  const MODULE = {
    meta: {
      name: "step2a_results",
      version: "1.2.0",
      requires: new Array("getLeader", "getConfig", "theoreticalMinRadius", "fullSizeCircle", "openPluginModal", "addCompletionAction", "getContainerOutline", "renderLayout", "watchCanvas")
    },

    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== "function");
      return { ok: missing.length === 0, missing };
    },

    dryRun(mockCtx) {
      const w = mockCtx.getLeader();
      if (!w || !w.units || w.units.length === 0) {
        return { ok: false, reason: "Winner session contains zero placed units." };
      }
      const firstUnit = w.units.at(0) || { r: 10 };
      const rTheo = mockCtx.theoreticalMinRadius(w.units.length, firstUnit.r || 10);
      return {
        ok: true,
        preview: `Rendered ${w.units.length} units | Eta: ${(w.eta * 100).toFixed(2)}% | Smallest possible circle: ${rTheo.toFixed(1)}`
      };
    },

    mount(api) {
      const ANALYSIS_PALETTE = {
        gen0Fill: "rgba(56, 189, 248, 0.32)", gen0Stroke: "#38bdf8",
        gen1Fill: "rgba(168, 85, 247, 0.45)", gen1Stroke: "#c084fc"
      };

      api.addCompletionAction("View Test Results & Analysis", () => {
        const w = api.getLeader();
        const cfg = api.getConfig();
        if (!w || !w.units || !w.units.length) return;

        const outline = api.getContainerOutline();
        const isCircle = outline.shape === "circle";
        const shapeLabel = outline.shape.charAt(0).toUpperCase() + outline.shape.slice(1);
        const firstUnit = w.units.at(0) || {};
        const r0 = firstUnit.r || cfg.r0 || 10;
        const group = api.fullSizeCircle(w.units), rTheo = group.limit;
        const gen0Count = w.units.filter(u => (u.gen || 0) === 0).length;
        const gen1Count = w.units.length - gen0Count;
        const above = rTheo > 0 ? Math.max(0, (group.radius / rTheo - 1) * 100) : 0;

        // This limit is for circles in a circle, so it is only meaningful for circular containers.
        const containerRows = isCircle
          ? `<div title="No arrangement of the full-size units at this spacing can fit in a smaller circle. Small gap fillers are not counted."><b>Smallest possible circle for ${group.count} full-size units:</b> ${rTheo.toFixed(2)}</div>
             <div><b>Circle around them now:</b> ${group.radius.toFixed(2)} (${above < 0.05 ? "at the limit" : above.toFixed(1) + "% wider"})</div>`
          : `<div><b>Container:</b> ${shapeLabel} (size R = ${outline.R})</div>
             <div><b>Container Area:</b> ${outline.area.toFixed(0)} sq units</div>`;
        const legend = isCircle
          ? `<span style="color:#38bdf8;">&#9679; Primary (Gen 0)</span> &nbsp;|&nbsp;
             <span style="color:#a855f7;">&#9679; Interstitial (Gen 1)</span> &nbsp;|&nbsp;
             <span style="color:#22c55e;">&#9675; Farthest unit edge (R_eff)</span>
             <div style="margin-top:4px;"><label style="color:#f59e0b;cursor:pointer;"><input id="step2aShowTheo" type="checkbox" /> show the smallest possible circle (dashed)</label></div>`
          : `<span style="color:#38bdf8;">&#9679; Primary (Gen 0)</span> &nbsp;|&nbsp;
             <span style="color:#a855f7;">&#9679; Interstitial (Gen 1)</span> &nbsp;|&nbsp;
             <span style="color:#38bdf8;">&#9645; ${shapeLabel} container</span>`;

        api.openPluginModal(`
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
            <h2 style="margin:0;font-size:16px;color:#22c55e;">Winning layout and formula</h2>
            <button onclick="FDIP.closePluginModal()">Close</button>
          </div>
          <div id="step2aLayoutGrid" style="display:grid;grid-template-columns:1.3fr 1fr;gap:14px;align-items:start;">
            <div style="background:#090d16;border:1px solid #334155;border-radius:8px;padding:10px;text-align:center;">
              <canvas id="step2aCanvas" style="width:100%;aspect-ratio:1/1;display:block;border-radius:6px;"></canvas>
              <div style="font-size:11px;color:#94a3b8;margin-top:6px;">${legend}</div>
            </div>
            <div id="step2aMetricsCol" style="display:flex;flex-direction:column;gap:10px;font-size:12px;">
              <div style="background:#0f172a;border:1px solid #334155;border-radius:8px;padding:10px;">
                <div style="color:#94a3b8;font-size:11px;text-transform:uppercase;margin-bottom:6px;">Achieved Packing Metrics</div>
                <div><b>Packing Efficiency (&eta;):</b> <span style="color:#22c55e;font-size:14px;">${(w.eta * 100).toFixed(2)}%</span></div>
                <div><b>Farthest unit edge from center (R_eff):</b> ${w.rEff.toFixed(2)} units</div>
                ${containerRows}
                <div><b>Units Placed:</b> ${w.units.length} total (${gen0Count} primary, ${gen1Count} Gen-1)</div>
                <div><b>Winning Sweep Offset:</b> ${Number(w.offset || 0).toFixed(4)}</div>
              </div>
              <div style="background:#052e16;border:1px solid #22c55e;border-radius:8px;padding:10px;">
                <div style="color:#86efac;font-size:11px;text-transform:uppercase;margin-bottom:6px;">Highlighted Winning Formula</div>
                <div style="font-family:monospace;color:#f8fafc;margin-bottom:4px;"><b>r(n) =</b> ${w.rExpr || cfg.rExpr}</div>
                <div style="font-family:monospace;color:#f8fafc;"><b>&theta;(n) =</b> ${w.thetaExpr || cfg.thetaExpr}</div>
              </div>
            </div>
          </div>
        `);

        function draw() {
          const cvs = document.getElementById("step2aCanvas");
          if (!cvs) return;
          const showTheo = isCircle && !!api.layoutPrefs.showRTheo;
          // Zoom to the container and the achieved layout; the dashed ring only widens the view when switched on.
          let extent = Math.max(w.rEff, outline.extent);
          if (showTheo) extent = Math.max(extent, Math.hypot(group.x, group.y) + rTheo);
          api.renderLayout(cvs, { units: w.units, outline: outline }, {
            extent: extent,
            background: "#090d16",
            palette: ANALYSIS_PALETTE,
            minRadiusPx: 1.5,
            unitStrokePx: 1.2,
            rings: isCircle ? { rEff: w.rEff, rTheo: showTheo ? rTheo : 0, rTheoAt: group } : {}
          });
        }

        setTimeout(() => {
          const cvs = document.getElementById("step2aCanvas");
          if (!cvs) return;
          // The slow-motion replay docks onto this canvas and, if present, owns its drawing; only draw it ourselves
          // when nothing else has claimed it (otherwise a resize would overwrite the replay frame).
          if (!cvs._fdipRedraw) {
            api.watchCanvas(cvs, draw);
            draw();
          }
          const toggle = document.getElementById("step2aShowTheo");
          if (toggle) {
            toggle.checked = !!api.layoutPrefs.showRTheo;
            // Whoever owns the canvas right now (this view, or the replay docked onto it) redraws.
            toggle.onchange = () => { api.layoutPrefs.showRTheo = toggle.checked; if (cvs._fdipRedraw) cvs._fdipRedraw(); };
          }
        }, 20);
      });
    }
  };

  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);