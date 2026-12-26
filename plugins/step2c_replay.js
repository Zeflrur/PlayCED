// @visualTitle: Slow-Motion Replay
// Plugin: step2c_replay.js — Slow-Motion Placement & Live Formula Calculation Replay
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
(function(FDIP) {
  const MODULE = {
    meta: {
      name: "step2c_replay", version: "2.2.1",
      title: "Slow-motion replay", summary: "Replays how the formula placed each unit, step by step.",
      features: ["Play, single steps and four speeds", "Small fillers at once, faster or one by one", "Shows the math of each step", "Saves the replay as a video"],
      requires: ["getLeader", "getConfig", "registerPart", "getContainerOutline", "renderLayout", "watchCanvas", "saveFile", "color"]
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
      const C = api.color;                                // a color by its name, for pictures
      const make = (tag, text, css) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (css) e.style.cssText = css; if (tag === "button") e.type = "button"; return e; };
      const pick = (id, label, options, chosen) => { const l = make("label", label + " ", "font-size:12px;"), s = make("select"); s.id = id; options.forEach(([v, t]) => { const o = make("option", t); o.value = v; s.appendChild(o); }); s.value = chosen; l.appendChild(s); return [l, s]; };

      api.registerPart({ id: "slow-motion-replay", apiVersion: 1, name: "Slow-motion replay", places: ["results.replay"], mount(box, part) {
        const w = (api.getShown || api.getLeader)(), cfg = api.getConfig(); if (!w || !w.units || !w.units.length) return;
        const outline = w.outline || api.getContainerOutline(), round = outline.shape === "circle", rExpr = w.rExpr || cfg.rExpr, tExpr = w.thetaExpr || cfg.thetaExpr, filler = u => (u.gen || 0) !== 0;
        const rows = part && part.record ? part.summary().rows : null;
        const wrap = make("div", undefined, "display:flex;flex-wrap:wrap;gap:12px;align-items:flex-start;"), cvs = make("canvas", undefined, "flex:1 1 240px;min-width:0;width:100%;max-width:calc(90vh - 190px);aspect-ratio:1;border-radius:6px;"), side = make("div", undefined, "flex:1 1 240px;min-width:0;");
        const play = make("button", "Play", "background:var(--leaf);color:var(--on-leaf);border:none;"), back = make("button", "-1 step"), next = make("button", "+1 step"), first = make("button", "Start over"), bar = make("div", undefined, "display:flex;flex-wrap:wrap;gap:6px;align-items:center;"), scrub = make("input"), say = make("div", undefined, "background:var(--bg);border:1px solid var(--card);border-radius:6px;padding:8px;font-family:monospace;font-size:12px;line-height:1.55;color:var(--ink);overflow-wrap:anywhere;margin-top:8px;");
        const [speedBox, speed] = pick("replaySpeed", "Units", [["450", "0.5x"], ["220", "1x"], ["100", "2x"], ["35", "5x"]], "220"), [fillBox, fill] = pick("replayFillers", "Small fillers", [["once", "all at once"], ["fast", "10x faster"], ["same", "same speed"]], "once");
        cvs.id = "replayPicture"; cvs.setAttribute("role", "img"); cvs.setAttribute("aria-label", "How the layout was built");
        play.id = "replayPlay"; back.id = "replayBack"; next.id = "replayStep"; first.id = "replayStart"; scrub.id = "replayScrub"; say.id = "replayReadout"; scrub.type = "range"; scrub.min = "1"; scrub.style.cssText = "width:100%;margin-top:8px;"; scrub.setAttribute("aria-label", "Step");
        // The replay shows how many units are down at each step. Fillers taken together are one step.
        let steps = [], at = 0, timer = null;
        const plan = () => { const seen = steps[at] || 1; steps = []; w.units.forEach((u, i) => { if (fill.value !== "once" || !filler(u) || i + 1 === w.units.length || !filler(w.units[i + 1])) steps.push(i + 1); }); at = Math.max(0, steps.findIndex(n => n >= seen)); scrub.max = String(steps.length); };
        const draw = (on) => api.renderLayout(on || cvs, { units: w.units, outline }, { extent: Math.max(w.rEff, outline.extent), fill: 0.47, background: C("paper"), minRadiusPx: 1.5, unitStrokePx: 1.2, visibleCount: steps[at], activeIndex: on && at === steps.length - 1 ? -1 : steps[at] - 1, guideLine: true,      // a film ends on the plain layout
          palette: { gen0Fill: C("best", 0.4), gen0Stroke: C("best"), gen1Fill: C("filler", 0.22), gen1Stroke: C("filler-edge", 0.5) }, rings: round ? { rEff: w.rEff, rEffColor: C("unit", 0.45), rEffWidth: 1.5 } : {} });
        // How far each unit ended from where the formula wanted it, measured on the layout on screen.
        let fits = null;
        const fitOf = n => { if (fits === null) { fits = new Map(); try { if (w._runner) api.kernel.analyzeEffectiveFit({ dim: 2, units: w._runner.units().map((u, i) => w.units[i] ? Object.assign({}, u, { coords: [w.units[i].x, w.units[i].y] }) : u), unitMeta: w._runner.metas() }).samples.forEach(s => fits.set(s.n, s)); } catch (e) { /* no such numbers for this run */ } } return fits.get(n); };
        const row = (name, text, color) => { const d = make("div"); d.append(make("span", name + ": ", "color:" + color + ";"), text); return d; };
        const show = i => {
          at = Math.max(0, Math.min(steps.length - 1, i)); scrub.value = String(at + 1); draw();
          const u = w.units[steps[at] - 1], n = u.step !== undefined ? u.step : steps[at] - 1, turn = (Math.atan2(u.y, u.x) + 2 * Math.PI) % (2 * Math.PI), together = filler(u) && fill.value === "once" ? steps[at] - (steps[at - 1] || 0) : 0, s = filler(u) ? null : fitOf(n);
          say.replaceChildren(make("div", "Step " + (at + 1) + " / " + steps.length + (together ? ": " + together + " small fillers" : filler(u) ? ": a small filler" : ": unit n = " + n), "color:var(--warn);font-weight:700;"));
          if (together) return;
          if (!filler(u) && rows) say.append(row("Place", rows + ", place " + (n + 1), "var(--good-ink)")); else if (!filler(u)) say.append(row("Formula", "r(" + n + ") = " + rExpr + ", theta(" + n + ") = " + tExpr, "var(--good-ink)"));
          say.append(row("It ended at", "r = " + Math.hypot(u.x, u.y).toFixed(2) + ", theta = " + turn.toFixed(3) + " (" + (turn / (2 * Math.PI)).toFixed(3) + " turns), x = " + u.x.toFixed(2) + ", y = " + u.y.toFixed(2), "var(--sky)"));
          if (s) say.append(row("From the formula's place", s.displacement.toFixed(2) + " away (r " + (Number(s.delta[0]) || 0).toFixed(2) + ", theta " + (Number(s.delta[1]) || 0).toFixed(3) + ")", "var(--filler-edge)"));
        };
        const pace = i => (+speed.value || 220) / (fill.value === "fast" && filler(w.units[steps[i] - 1]) ? 10 : 1);
        const stop = () => { clearTimeout(timer); timer = null; play.textContent = "Play"; if (film) film.end(false); };
        const go = () => { show(at + 1); if (at >= steps.length - 1) return film ? film.end(true) : stop(); timer = setTimeout(go, pace(at)); };
        // The browser films a picture of its own while the replay plays, so the video takes as long to make as to watch.
        const kind = typeof MediaRecorder === "function" && HTMLCanvasElement.prototype.captureStream ? ["video/webm;codecs=vp9", "video/webm", "video/mp4"].find(t => MediaRecorder.isTypeSupported(t)) : null, video = make("button", "Save as video"), filming = make("span", undefined, "font-size:12px;color:var(--soft);");
        let film = null; video.id = "replayVideo"; filming.setAttribute("role", "status"); video.title = "Films the replay from the start, at the speed and with the fillers you chose";
        const startFilm = () => {
          stop(); show(0);
          const big = make("canvas"); big.width = big.height = 1080;
          const frame = () => { draw(big); const c = big.getContext("2d"); c.setTransform(1, 0, 0, 1, 0, 0); c.font = "600 26px system-ui, sans-serif"; c.fillStyle = C("grid"); c.fillText(steps[at] + " of " + w.units.length + " placed", 28, 1048); if (film) { let left = 0; for (let i = at + 1; i < steps.length; i++) left += pace(i); filming.textContent = "Filming, " + Math.ceil(left / 1000) + " s left. Keep this tab in view."; } };
          const rec = new MediaRecorder(big.captureStream(30), { mimeType: kind, videoBitsPerSecond: 6e6 }), parts = [], away = () => { if (rec.state === "inactive") return; if (document.hidden) { clearTimeout(timer); rec.pause(); } else { rec.resume(); timer = setTimeout(go, pace(at)); } };
          frame(); rec.ondataavailable = e => { if (e.data.size) parts.push(e.data); }; rec.start(500);
          const beat = setInterval(frame, 40);                                 // also while nothing changes, or the last picture would be gone at once
          document.addEventListener("visibilitychange", away);                 // a hidden tab is slowed down by the browser, so the film waits
          film = { end: keep => {
            const done = () => { clearInterval(beat); document.removeEventListener("visibilitychange", away); rec.onstop = () => { if (keep) filming.textContent = "Saved " + api.saveFile("playced-replay" + (/mp4/.test(kind) ? ".mp4" : ".webm"), new Blob(parts, { type: kind.split(";")[0] })); }; if (rec.state !== "inactive") rec.stop(); };
            film = null; clearTimeout(timer); timer = null; play.textContent = "Play"; speed.disabled = fill.disabled = false; video.textContent = "Save as video"; filming.textContent = keep ? "Finishing..." : "Not saved.";
            if (keep) setTimeout(done, 1500); else done();
          } };
          speed.disabled = fill.disabled = true; video.textContent = "Stop filming"; play.textContent = "Pause"; timer = setTimeout(go, 700);
        };
        video.addEventListener("click", () => { if (film) stop(); else startFilm(); });
        play.addEventListener("click", () => { if (timer) return stop(); if (at >= steps.length - 1) show(0); play.textContent = "Pause"; timer = setTimeout(go, +speed.value || 220); });
        next.addEventListener("click", () => { stop(); show(at + 1); }); back.addEventListener("click", () => { stop(); show(at - 1); }); first.addEventListener("click", () => { stop(); show(0); });
        scrub.addEventListener("input", () => { stop(); show(parseInt(scrub.value, 10) - 1); }); fill.addEventListener("change", () => { plan(); show(at); });
        bar.append(play, back, next, first); const speeds = make("div", undefined, "display:flex;flex-wrap:wrap;gap:6px 14px;margin-top:8px;"); speeds.append(speedBox, fillBox); if (kind) speeds.append(video, filming);
        side.append(bar, scrub, speeds, say); wrap.append(cvs, side); box.appendChild(wrap);
        plan(); show(0); api.watchCanvas(cvs, draw);
        return stop;
      } });
    }
  };

  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);