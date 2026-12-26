// @visualTitle: Efficiency Graph
// Plugin: step2b_graph.js — Sweep attempt efficiency graph
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
(function(FDIP) {
  const MODULE = {
    meta: {
      name: "step2b_graph", version: "2.2.0",
      title: "Efficiency graph", summary: "Draws the efficiency of every attempt.",
      features: ["Marks the winner and the median", "Shows how dense the best endless patterns are"],
      requires: ["getSessions", "getLeader", "registerPart", "fitCanvas", "watchCanvas"]
    },

    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== "function");
      return { ok: missing.length === 0, missing };
    },

    dryRun(mockCtx) {
      const sessions = mockCtx.getSessions();
      if (!sessions || !sessions.length) {
        return { ok: false, reason: "No sweep sessions available to plot." };
      }
      return {
        ok: true,
        preview: `Ready to plot ${sessions.length} attempt(s) against 90.69%, the density of equal circles on an endless plane.`
      };
    },

    mount(api) {
      // The densest patterns on an endless plane, with their sources in core/fdip_limits.js. A border only makes it harder.
      const IDEAL_2D = ((Math.PI) / Math.sqrt(12)) * 100, FILLED_2D = 95.03;
      // The line for the units of a run: for other shapes it is the best pattern the engine finds, for full-size units only.
      function lineFor(record) {
        const unit = record && record.config.legacy && record.config.legacy.unit; if (!unit) return { at: IDEAL_2D, says: "Equal circles without end: 90.69%", key: "Equal circles on an endless plane", circles: true };
        try { const at = api.kernel.getGeometry(record.geometry.id).pattern(unit.shape, unit.params, 0, false).cover * 100; return { at, says: "Best pattern found: " + at.toFixed(2) + "%", key: "Best repeating pattern found for this shape, full-size units" }; } catch (e) { return null; }
      }

      // Sawtooth-acknowledged median efficiency curve as a function of unit count N
      function medianOf(values) {
        const v = values.slice().sort((a, b) => a - b), m = Math.floor(v.length / 2);
        return v.length % 2 ? v.at(m) : (v.at(m - 1) + v.at(m)) / 2;
      }

      function renderChartCanvas(cvs, line) {
        const ctx = cvs.getContext("2d");
        const sessions = (api.getSessions() || []).slice().sort((a, b) => (a.id || 0) - (b.id || 0));
        const leader = api.getLeader();
        if (!sessions.length) return;

        const fit = api.fitCanvas(cvs);               // buffer matches the on-screen size: no stretched text or dots
        const W = fit.w, H = fit.h;
        ctx.setTransform(fit.dpr, 0, 0, fit.dpr, 0, 0);
        const padL = 44, padR = 18, padT = 22, padB = 30;
        const plotW = W - padL - padR;
        const plotH = H - padT - padB;

        const etas = sessions.map(s => (s.eta || 0) * 100), filled = line && line.circles && sessions.some(s => (s.units || []).some(u => u.gen));
        const medians = sessions.map(() => medianOf(etas));
        const minY = Math.max(0, Math.floor((Math.min(...etas, ...medians) - 8) / 5) * 5);
        const maxY = 100;

        const xForIdx = (i) => {
          if (sessions.length === 1) return padL + plotW / 2;
          return padL + (i / (sessions.length - 1)) * plotW;
        };
        const yForPct = (pct) => padT + plotH - ((pct - minY) / (maxY - minY)) * plotH;

        ctx.fillStyle = "#090d16";
        ctx.fillRect(0, 0, W, H);

        // Horizontal grid & Y-axis labels
        ctx.strokeStyle = "#1e293b";
        ctx.lineWidth = 1;
        ctx.font = "10px system-ui, sans-serif";
        ctx.fillStyle = "#64748b";
        for (let pct = minY; pct <= maxY; pct += 10) {
          const y = yForPct(pct);
          ctx.beginPath();
          ctx.moveTo(padL, y);
          ctx.lineTo(W - padR, y);
          ctx.stroke();
          ctx.fillText(pct + "%", 8, y + 3);
        }

        // 1. FDIP Ideal Top Envelope (Dashed Amber)
        if (line) {
          const yIdeal = yForPct(line.at);
          ctx.save();
          ctx.setLineDash(new Array(6, 4));
          ctx.strokeStyle = "#f59e0b";
          ctx.lineWidth = 1.6;
          ctx.beginPath();
          ctx.moveTo(padL, yIdeal);
          ctx.lineTo(W - padR, yIdeal);
          ctx.stroke();
          ctx.restore();
          ctx.fillStyle = "#fbbf24";
          ctx.fillText(line.says, padL + 6, yIdeal + (filled ? 13 : -5));
        }
        // With small fillers of this size the densest endless pattern covers more, so a layout may pass the line above.
        if (filled) {
          const y = yForPct(FILLED_2D);
          ctx.save(); ctx.setLineDash(new Array(6, 4)); ctx.strokeStyle = "#c084fc"; ctx.lineWidth = 1.6; ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(W - padR, y); ctx.stroke(); ctx.restore();
          ctx.fillStyle = "#d8b4fe"; ctx.fillText("With small fillers without end: 95.03%", padL + 6, y - 5);
        }

        // 2. Median of these attempts (Dashed Cyan)
        ctx.save();
        ctx.setLineDash(new Array(4, 3));
        ctx.strokeStyle = "#38bdf8";
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        sessions.forEach((s, i) => {
          const x = xForIdx(i);
          const y = yForPct(medians.at(i));
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        });
        ctx.stroke();
        ctx.restore();

        // 3. Attempt Efficiency Trajectory Line
        ctx.strokeStyle = "rgba(148, 163, 184, 0.55)";
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        sessions.forEach((s, i) => {
          const x = xForIdx(i);
          const y = yForPct(etas.at(i));
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        });
        ctx.stroke();

        // 4. Plot Attempt Nodes & Highlight Winner in Glowing Green
        sessions.forEach((s, i) => {
          const x = xForIdx(i);
          const pct = etas.at(i);
          const y = yForPct(pct);
          const isWinner = leader && s.id === leader.id;

          ctx.beginPath();
          ctx.arc(x, y, isWinner ? 6 : 3.8, 0, Math.PI * 2);
          ctx.fillStyle = isWinner ? "#22c55e" : "#ef4444";
          ctx.fill();
          ctx.strokeStyle = isWinner ? "#bbf7d0" : "#fecaca";
          ctx.lineWidth = isWinner ? 2 : 1;
          ctx.stroke();

          ctx.fillStyle = "#64748b";
          ctx.fillText("#" + (s.id || i + 1), x - 6, H - 10);

          if (isWinner) {
            ctx.fillStyle = "#86efac";
            ctx.font = "bold 11px system-ui, sans-serif";
            const label = `Winner: ${pct.toFixed(1)}% (off=${Number(s.offset || 0).toFixed(2)})`;
            const textX = Math.min(W - padR - 135, Math.max(padL + 4, x - 45));
            ctx.fillText(label, textX, Math.max(padT + 12, y - 10));
            ctx.font = "10px system-ui, sans-serif";
          }
        });
      }

      api.registerPart({ id: "efficiency-graph", apiVersion: 1, name: "Efficiency graph", places: ["results.graph"], mount(box, part) {
        const line = lineFor(part && part.record), cvs = document.createElement("canvas"), key = document.createElement("div"), draw = () => renderChartCanvas(cvs, line), one = (color, text) => { const e = document.createElement("span"); e.textContent = text; e.style.cssText = "color:" + color + ";margin-right:12px;"; return e; };
        cvs.id = "graphCanvas"; cvs.style.cssText = "width:100%;aspect-ratio:360/190;display:block;border-radius:6px;"; cvs.setAttribute("role", "img"); cvs.setAttribute("aria-label", "Efficiency of every attempt");
        key.style.cssText = "font-size:12px;margin-top:6px;"; if (line) key.append(one("#f59e0b", "-- " + line.key)); key.append(one("#38bdf8", "-- Median of attempts"), one("#22c55e", "\u25cf Winner"));
        box.append(cvs, key); api.watchCanvas(cvs, draw); draw();
      } });
    }
  };

  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);