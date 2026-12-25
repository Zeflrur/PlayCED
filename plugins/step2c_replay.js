// @visualTitle: Slow-Motion Replay
// Plugin: step2c_replay.js — Slow-Motion Placement & Live Formula Calculation Replay
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
(function(FDIP) {
  const MODULE = {
    meta: {
      name: "step2c_replay", version: "1.1.4",
      title: "Slow-motion replay", summary: "Replays how the formula placed each unit, step by step.",
      features: ["Play, single steps and four speeds", "Shows the math of each step"],
      requires: new Array("getLeader", "getConfig", "theoreticalMinRadius", "fullSizeCircle", "addToolbarButton", "openPluginModal", "getContainerOutline", "renderLayout", "watchCanvas")
    },

    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== "function");
      return { ok: missing.length === 0, missing };
    },

    dryRun(mockCtx) {
      const w = mockCtx.getLeader();
      if (!w || !w.units || !w.units.length) {
        return { ok: false, reason: "No leader units available for slow-motion replay." };
      }
      return {
        ok: true,
        preview: `Slow-motion replay ready for ${w.units.length} units.`
      };
    },

    mount(api) {
      let replayTimer = null;

      function stopTimer() {
        if (replayTimer) {
          clearInterval(replayTimer);
          replayTimer = null;
        }
      }

      function buildReplayPanelHtml(prefix) {
        return `
          <div id="${prefix}Box" style="margin-top:10px;background:#0f172a;border:1px solid #334155;border-radius:8px;padding:10px;text-align:left;font-size:12px;">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;flex-wrap:wrap;gap:6px;">
              <strong style="color:#f59e0b;font-size:11px;text-transform:uppercase;">Slow-motion formula replay</strong>
              <div style="display:flex;gap:5px;align-items:center;">
                <button id="${prefix}PlayBtn" style="background:#22c55e;color:#052e16;border:none;padding:4px 10px;font-size:11px;">Play</button>
                <button id="${prefix}StepBtn" style="padding:4px 8px;font-size:11px;">+1 Step</button>
                <button id="${prefix}ResetBtn" style="padding:4px 8px;font-size:11px;">Reset</button>
                <select id="${prefix}SpeedSel" style="background:#1e293b;color:#f8fafc;border:1px solid #475569;border-radius:4px;padding:3px 6px;font-size:11px;">
                  <option value="450">0.5x</option>
                  <option value="220" selected>1x</option>
                  <option value="100">2x</option>
                  <option value="35">5x</option>
                </select>
              </div>
            </div>
            <input id="${prefix}Scrub" type="range" min="1" max="1" value="1" style="width:100%;margin-bottom:8px;" />
            <div id="${prefix}CalcReadout" style="background:#090d16;border:1px solid #1e293b;border-left:3px solid #f59e0b;border-radius:6px;padding:8px;font-family:monospace;font-size:11px;line-height:1.5;color:#e2e8f0;">
              Click <b>Play</b> or <b>+1 Step</b> to inspect step-by-step placement math.
            </div>
          </div>
        `;
      }

      function attachReplayController(prefix, canvasId) {
        const w = api.getLeader();
        const cfg = api.getConfig();
        const cvs = document.getElementById(canvasId);
        const playBtn = document.getElementById(prefix + "PlayBtn");
        const stepBtn = document.getElementById(prefix + "StepBtn");
        const resetBtn = document.getElementById(prefix + "ResetBtn");
        const speedSel = document.getElementById(prefix + "SpeedSel");
        const scrub = document.getElementById(prefix + "Scrub");
        const readout = document.getElementById(prefix + "CalcReadout");
        if (!w || !w.units || !w.units.length || !cvs || !playBtn) return;

        const total = w.units.length;
        const r0 = w.units.at(0).r || cfg.r0 || 10;
        const group = api.fullSizeCircle(w.units), rTheo = group.limit;
        const rExpr = w.rExpr || cfg.rExpr || "r_step * sqrt(n + offset)";
        const thetaExpr = w.thetaExpr || cfg.thetaExpr || "n * tau / (phi ** 2)";
        const offVal = Number(w.offset || 0).toFixed(4);

        scrub.max = total;
        scrub.value = 1;
        let currentCount = 1;

        const outline = api.getContainerOutline();
        const isCircle = outline.shape === "circle";
        const REPLAY_PALETTE = {
          gen0Fill: "rgba(56, 189, 248, 0.32)", gen0Stroke: "#38bdf8",
          gen1Fill: "rgba(168, 85, 247, 0.45)", gen1Stroke: "#c084fc"
        };

        function drawFrame(count) {
          const showTheo = isCircle && !!api.layoutPrefs.showRTheo;
          let extent = Math.max(w.rEff, outline.extent);
          if (showTheo) extent = Math.max(extent, Math.hypot(group.x, group.y) + rTheo);
          api.renderLayout(cvs, { units: w.units, outline: outline }, {
            extent: extent,
            background: "#090d16",
            palette: REPLAY_PALETTE,
            minRadiusPx: 1.5,
            unitStrokePx: 1.2,
            visibleCount: count,
            activeIndex: count - 1,
            guideLine: true,
            rings: isCircle ? { rEff: w.rEff, rEffColor: "rgba(34, 197, 94, 0.45)", rEffWidth: 1.5, rTheo: showTheo ? rTheo : 0, rTheoAt: group } : {}
          });

          // Update live highlighted formula calculation readout
          const activeUnit = w.units.at(Math.max(0, count - 1));
          const stepN = activeUnit.step !== undefined ? activeUnit.step : (count - 1);
          const distR = Math.hypot(activeUnit.x, activeUnit.y);
          let ang = Math.atan2(activeUnit.y, activeUnit.x);
          if (ang < 0) ang += Math.PI * 2;
          const turnsTau = ang / (Math.PI * 2);
          const genTag = (activeUnit.gen || 0) === 0 ? "Primary (Gen 0)" : "Interstitial (Gen 1)";

          let fitLine = "";
          if (api.kernel && typeof api.kernel.analyzeEffectiveFit === "function" && w._runner) {
            // Measure the layout on screen (post-clumping), not the kernel's pre-clumping copy.
            const shown = w._runner.units().map((u, i) => w.units[i] ? Object.assign({}, u, { coords: new Array(w.units[i].x, w.units[i].y) }) : u);
            const fit = api.kernel.analyzeEffectiveFit({ dim: 2, units: shown, unitMeta: w._runner.metas() });
            const smp = fit.samples.find(s => s.n === stepN);
            if (smp) fitLine = `<div><span style="color:#c084fc;">Effective Fit &Delta;:</span> &Delta;r = <b>${Number(smp.delta.at(0) || 0).toFixed(2)}</b>, &Delta;&theta; = <b>${Number(smp.delta.at(1) || 0).toFixed(3)} rad</b>, disp = <b>${smp.displacement.toFixed(2)}</b></div>`;
          }
          readout.innerHTML =
            `<div><span style="color:#fbbf24;font-weight:700;">Step ${count} / ${total}</span> &bull; n = <b>${stepN}</b> &bull; offset = <b>${offVal}</b> &bull; <span style="color:#38bdf8;">${genTag}</span></div>` +
            `<div style="margin-top:3px;"><span style="color:#86efac;">Formula:</span> r(${stepN}) = <code>${rExpr}</code>, &theta;(${stepN}) = <code>${thetaExpr}</code></div>` +
            `<div><span style="color:#38bdf8;">Solved Polar:</span> r = <b>${distR.toFixed(2)}</b> units, &theta; = <b>${ang.toFixed(3)} rad</b> (${turnsTau.toFixed(3)} &tau;)</div>` +
            fitLine +
            `<div><span style="color:#94a3b8;">Solved Coords:</span> (x = <b>${activeUnit.x.toFixed(2)}</b>, y = <b>${activeUnit.y.toFixed(2)}</b>, r = <b>${activeUnit.r.toFixed(1)}</b>)</div>`;
        }

        // The docked replay shares the results picture, so it leaves the finished layout alone until you use it.
        let touched = canvasId !== "step2aCanvas";
        const redraw = () => drawFrame(currentCount);
        function setStep(nextCount) {
          if (!touched) { touched = true; api.watchCanvas(cvs, redraw); }
          currentCount = Math.max(1, Math.min(total, nextCount));
          scrub.value = currentCount;
          drawFrame(currentCount);
        }

        playBtn.onclick = () => {
          if (replayTimer) {
            stopTimer();
            playBtn.textContent = "Play";
            return;
          }
          if (!touched) setStep(1);
          if (currentCount >= total) currentCount = 0;
          playBtn.textContent = "Pause";
          const delay = parseInt(speedSel.value, 10) || 220;
          replayTimer = setInterval(() => {
            if (currentCount >= total) {
              stopTimer();
              playBtn.textContent = "Play";
              return;
            }
            setStep(currentCount + 1);
          }, delay);
        };

        stepBtn.onclick = () => {
          stopTimer();
          playBtn.textContent = "Play";
          setStep(!touched || currentCount >= total ? 1 : currentCount + 1);
        };

        resetBtn.onclick = () => {
          stopTimer();
          playBtn.textContent = "Play";
          setStep(1);
        };

        speedSel.onchange = () => {
          if (replayTimer) {
            playBtn.click();
            playBtn.click();
          }
        };

        scrub.oninput = () => {
          stopTimer();
          playBtn.textContent = "Play";
          setStep(parseInt(scrub.value, 10));
        };

        if (touched) { api.watchCanvas(cvs, redraw); drawFrame(currentCount); }
        else readout.textContent = "Showing the finished layout. Press Play to watch it being built from step 1.";
      }

      // Auto-dock into Step 2A's left canvas column whenever the Results Modal opens
      const observer = new MutationObserver(() => {
        const cvs = document.getElementById("step2aCanvas");
        if (cvs && !document.getElementById("step2cModalBox")) {
          stopTimer();
          cvs.parentElement.insertAdjacentHTML("beforeend", buildReplayPanelHtml("step2cModal"));
          attachReplayController("step2cModal", "step2aCanvas");
        }
      });
      observer.observe(document.body, { childList: true, subtree: true });
      if (api.onCleanup) api.onCleanup(() => { observer.disconnect(); stopTimer(); });

      // Standalone toolbar button if user wants to launch replay directly
      api.addToolbarButton("Slow-Motion Replay", () => {
        stopTimer();
        api.openPluginModal(`
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
            <h3 style="margin:0;color:#f59e0b;font-size:15px;">Slow-motion formula replay</h3>
            <button onclick="FDIP.closePluginModal()">Close</button>
          </div>
          <div style="text-align:center;background:#090d16;border:1px solid #334155;border-radius:8px;padding:10px;">
            <canvas id="step2cSoloCanvas" style="width:100%;max-width:520px;aspect-ratio:1/1;display:block;margin:0 auto;border-radius:6px;"></canvas>
            ${buildReplayPanelHtml("step2cSolo")}
          </div>
        `);
        setTimeout(() => attachReplayController("step2cSolo", "step2cSoloCanvas"), 25);
      }, { group: "results" });
    }
  };

  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);