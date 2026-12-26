// @visualTitle: Tolerance And Clumping
// Plugin: tolerance_and_clumping.js — Signed Overlap/Clearance & Rigid Gauss-Seidel Clumping
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
(function(FDIP) {
  const MODULE = {
    meta: {
      name: "tolerance_and_clumping", version: "1.8.1",
      title: "Spacing and clumping", summary: "Pulls units inward after they were placed.",
      features: ["Clumping strength", "Keeps the first unit in place if you want", "Shows and changes the gap or overlap of the run"],
      requires: ["getSessions", "getConfig", "addToolbarButton", "onSweepComplete"]
    },

    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== "function");
      return { ok: missing.length === 0, missing };
    },

    dryRun(mockCtx) {
      const s = mockCtx.getSessions();
      if (!s || !s.length) return { ok: false, reason: "No sessions available to compact." };
      return { ok: true, preview: "Signed tolerance & inward clumping pass ready." };
    },

    mount(api) {
      const state = {
        mode: "ratio",       // "ratio" (-1.0 to +1.0 of r0) or "units" (-r0 to +r0)
        tolerance: 0.0,      // an extra overlap (> 0) or gap (< 0) made after placing. Only runs from before 0.7.25.0 have one; now the run's own gap is set, which always holds
        clumpStrength: 0.65, // 0.0 (raw) to 1.0 (maximum inward compaction)
        pinSeed: true        // keep unit 0 (the formula's seed) fixed while the rest compacts around it
      };

      // Two centres stay at least this far apart, whatever the overlap; in proportion for small units.
      const least = r0 => 0.5 * (api.kernel && api.kernel.fineness ? api.kernel.fineness(r0) : 1);
      // The setting in words, in the unit on screen when it is a real length.
      const sayTolerance = (v, mode) => { const unit = (mode || state.mode) === "units" && api.getUnit ? api.getUnit() : null; return unit ? (v < 0 ? "-" : "") + api.kernel.lengthText(Math.abs(v), "mm", unit) : v.toFixed(2); };

      function getEffectiveSpacing(r0) {
        let overlapUnits = 0;
        if (state.mode === "ratio") {
          const clamped = Math.max(-2.0, Math.min(1.0, state.tolerance));
          overlapUnits = clamped * r0;
        } else {
          overlapUnits = Math.max(-r0 * 2.0, Math.min(r0, state.tolerance));
        }
        return Math.max(least(r0), (2 * r0) - overlapUnits);
      }

      // Rigid Gauss-Seidel projection: for every pair closer than its allowed distance, move the two
      // circles apart along the line between their centres, one pair after another (so later pairs
      // see earlier corrections). Neighbour lookup uses a uniform grid so large N stays fast.
      function projectOnce(units, pinned, pairTarget, cell) {
        const grid = new Map();
        for (let i = 0; i < units.length; i++) {
          const key = Math.floor(units[i].x / cell) + "," + Math.floor(units[i].y / cell);
          const bucket = grid.get(key);
          if (bucket) bucket.push(i); else grid.set(key, [i]);
        }
        let worst = 0;
        for (let i = 0; i < units.length; i++) {
          const a = units[i];
          const cx = Math.floor(a.x / cell), cy = Math.floor(a.y / cell);
          for (let gx = cx - 1; gx <= cx + 1; gx++) {
            for (let gy = cy - 1; gy <= cy + 1; gy++) {
              const bucket = grid.get(gx + "," + gy);
              if (!bucket) continue;
              for (let k = 0; k < bucket.length; k++) {
                const j = bucket[k];
                if (j <= i) continue;
                const b = units[j];
                const target = pairTarget(a, b);
                let dx = b.x - a.x, dy = b.y - a.y;
                let d = Math.hypot(dx, dy);
                if (d >= target) continue;
                if (d < 1e-9) { dx = 1e-6 * (j - i); dy = 0; d = Math.abs(dx); }
                const nx = dx / d, ny = dy / d;
                const gap = target - d;
                worst = Math.max(worst, gap);
                const aFixed = pinned && i === 0;
                if (aFixed) {
                  b.x += nx * gap; b.y += ny * gap;
                } else {
                  a.x -= nx * gap * 0.5; a.y -= ny * gap * 0.5;
                  b.x += nx * gap * 0.5; b.y += ny * gap * 0.5;
                }
              }
            }
          }
        }
        return worst;
      }

      // Largest overlap between any pair (read-only check, grid-accelerated).
      function maxViolation(units, pairTarget, cell) {
        const grid = new Map();
        for (let i = 0; i < units.length; i++) {
          const key = Math.floor(units[i].x / cell) + "," + Math.floor(units[i].y / cell);
          const bucket = grid.get(key);
          if (bucket) bucket.push(i); else grid.set(key, [i]);
        }
        let worst = 0;
        for (let i = 0; i < units.length; i++) {
          const a = units[i];
          const cx = Math.floor(a.x / cell), cy = Math.floor(a.y / cell);
          for (let gx = cx - 1; gx <= cx + 1; gx++) {
            for (let gy = cy - 1; gy <= cy + 1; gy++) {
              const bucket = grid.get(gx + "," + gy);
              if (!bucket) continue;
              for (let k = 0; k < bucket.length; k++) {
                const j = bucket[k];
                if (j <= i) continue;
                const b = units[j];
                const gap = pairTarget(a, b) - Math.hypot(b.x - a.x, b.y - a.y);
                if (gap > worst) worst = gap;
              }
            }
          }
        }
        return worst;
      }

      // Inward "gravity" pass: each unit slides straight toward the target point, stopping the
      // instant it would come closer than its allowed distance to any neighbour. A valid layout
      // therefore stays valid by construction (no overlap can be created), even in jammed packings.
      function slideInward(units, pinned, pairTarget, cell, tx, ty, maxStep, deadline, inside) {
        const grid = new Map();
        const cellKey = (u) => Math.floor(u.x / cell) + "," + Math.floor(u.y / cell);
        for (let i = 0; i < units.length; i++) {
          const key = cellKey(units[i]);
          const bucket = grid.get(key);
          if (bucket) bucket.push(i); else grid.set(key, [i]);
        }
        const order = units.map((u, i) => i).filter(i => !(pinned && i === 0));
        order.sort((i, j) => Math.hypot(units[i].x - tx, units[i].y - ty) - Math.hypot(units[j].x - tx, units[j].y - ty));

        let moved = 0;
        for (let n = 0; n < order.length; n++) {
          if ((n & 63) === 0 && Date.now() > deadline) break;
          const i = order[n];
          const u = units[i];
          const toX = tx - u.x, toY = ty - u.y;
          const dist = Math.hypot(toX, toY);
          if (dist < 1e-9) continue;
          const dx = toX / dist, dy = toY / dist;
          let limit = Math.min(maxStep, dist);

          const cx = Math.floor(u.x / cell), cy = Math.floor(u.y / cell);
          const reach = Math.ceil(limit / cell);          // also look ahead along the path
          for (let gx = cx - 1 - reach; gx <= cx + 1 + reach; gx++) {
            for (let gy = cy - 1 - reach; gy <= cy + 1 + reach; gy++) {
              const bucket = grid.get(gx + "," + gy);
              if (!bucket) continue;
              for (let k = 0; k < bucket.length; k++) {
                const j = bucket[k];
                if (j === i) continue;
                const q = units[j];
                const wx = u.x - q.x, wy = u.y - q.y;
                const target = pairTarget(u, q);
                const dw = dx * wx + dy * wy;                // < 0 means we are heading toward q
                if (dw >= 0) continue;
                const disc = dw * dw - (wx * wx + wy * wy - target * target);
                if (disc < 0) continue;                      // path never gets that close
                const t = -dw - Math.sqrt(disc);             // first contact along the ray
                if (t < limit) limit = Math.max(0, t);
              }
            }
          }
          if (limit <= 1e-9) continue;
          if (inside(u.x, u.y, u.r) && !inside(u.x + dx * limit, u.y + dy * limit, u.r)) continue;
          const oldKey = cellKey(u);
          u.x += dx * limit; u.y += dy * limit;
          moved += limit;
          const newKey = cellKey(u);
          if (newKey !== oldKey) {
            const ob = grid.get(oldKey);
            ob.splice(ob.indexOf(i), 1);
            const nb = grid.get(newKey);
            if (nb) nb.push(i); else grid.set(newKey, [i]);
          }
        }
        return moved;
      }

      // opts.deterministic (kernel stage): no wall-clock budget, so the same input gives the same output.
      function compactSession(session, opts) {
        if (!session || !session.units || session.units.length < 2) return;
        const cfg = api.getConfig();
        const units = session.units;
        const r0 = units.at(0).r || cfg.r0 || 10;
        const scale = getEffectiveSpacing(r0) / (2 * r0);
        // Slider at 0 means "no override": keep the host's overlap or gap, including its 0.15 filler rule.
        const runAllow = opts && typeof opts.allow === "number" ? opts.allow : null;   // the run's own overlap, not the screen's
        const hostAllow = state.tolerance !== 0 ? null
          : runAllow !== null ? runAllow
          : typeof api.getAllowedOverlapUnits === "function" ? api.getAllowedOverlapUnits(r0) : null;
        const fillerAllow = opts && typeof opts.allowFiller === "number" ? opts.allowFiller : hostAllow * 0.15;      // a gap counts less beside a small unit, unless the run says otherwise
        const pairTarget = hostAllow === null
          ? (a, b) => (a.r + b.r) * scale
          : (a, b) => a.r + b.r - ((a.gen || b.gen) ? fillerAllow : hostAllow);
        const inside = (opts && opts.inside) || (typeof api.containsCircle === "function" ? api.containsCircle : () => true);
        const wasInside = units.map(u => inside(u.x, u.y, u.r));
        const passes = Math.round(state.clumpStrength * 35);
        if (passes <= 0 && Math.abs(state.tolerance) < 1e-6) return;

        // Snapshot so a failed compaction can never leave the user with a worse, invalid layout.
        const snapshot = units.map(u => ({ x: u.x, y: u.y }));
        const maxR = units.reduce((m, u) => Math.max(m, u.r), r0);
        const cell = Math.max(1e-6, 2 * maxR * Math.max(scale, 1) + Math.max(0, -(hostAllow || 0)));
        const pinned = state.pinSeed;
        const t0 = Date.now();
        const BUDGET_MS = (opts && opts.deterministic === true) ? Infinity : 500;
        const tol = 2e-5 * r0;
        const revert = (why) => {
          units.forEach((u, i) => { u.x = snapshot[i].x; u.y = snapshot[i].y; });
          session.compaction = { reverted: true, reason: why, iterations: 0, residual: 0 };
        };

        // Step 1 - make the starting layout valid for the chosen tolerance (rigid Gauss-Seidel projection).
        let residual = maxViolation(units, pairTarget, cell);
        let iters = 0;
        while (residual >= tol && iters < 150 && Date.now() - t0 < BUDGET_MS * 0.4) {
          residual = projectOnce(units, pinned, pairTarget, cell);
          iters++;
        }
        if (residual >= tol) residual = maxViolation(units, pairTarget, cell);
        if (residual >= tol * 50) return revert("could not reach a valid non-overlapping start");

        // Step 2 - inward radial clumping toward the seed (or centroid).
        let tx = 0, ty = 0;
        if (pinned) { tx = units[0].x; ty = units[0].y; }
        else { units.forEach(u => { tx += u.x; ty += u.y; }); tx /= units.length; ty /= units.length; }
        const maxStep = r0 * (0.2 + 0.8 * state.clumpStrength);
        let passCount = 0;
        for (let p = 0; p < passes && Date.now() - t0 < BUDGET_MS; p++) {
          const moved = slideInward(units, pinned, pairTarget, cell, tx, ty, maxStep, t0 + BUDGET_MS, inside);
          passCount++;
          if (moved < 1e-3 * r0) break;               // nothing left to gain
        }

        // Step 3 - verify. Sliding cannot create overlaps, but never trust, always check.
        residual = maxViolation(units, pairTarget, cell);
        if (residual >= tol * 50) return revert("final overlap check failed");
        if (units.some((u, i) => wasInside[i] && !inside(u.x, u.y, u.r))) return revert("would push units outside the container");
        session.compaction = { reverted: false, residual: residual, iterations: iters + passCount, ms: Date.now() - t0 };

        // Recompute the achieved radius from the validated layout
        let outerR = 0;
        let areaSum = 0;
        units.forEach(u => {
          outerR = Math.max(outerR, Math.hypot(u.x, u.y) + u.r);
          areaSum += Math.PI * u.r * u.r;
        });
        session.rEff = outerR;
        // Inside a container, efficiency is area / container area and moving units cannot change it.
        if (cfg.bounded) return;
        const hullArea = Math.PI * outerR * outerR;
        session.eta = hullArea > 0 ? Math.min(0.999, areaSum / hullArea) : session.eta;
      }

            if (typeof api.registerConstraintTerm === "function") {
        api.registerConstraintTerm({
          id: "tc_inward_gravity", apiVersion: 1, kind: "soft", weight: 1, optIn: true,
          unitEnergy(u) {
            if (!(state.clumpStrength > 0)) return 0;
            const c = u.coords;
            return 0.5 * state.clumpStrength * (c.at(0) * c.at(0) + c.at(1) * c.at(1));
          },
          unitGradient(u) {
            if (!(state.clumpStrength > 0)) return Array.of(0, 0);
            const c = u.coords;
            return Array.of(state.clumpStrength * c.at(0), state.clumpStrength * c.at(1));
          }
        });
      }
      if (typeof api.registerStage === "function") {
        api.registerStage("adjust", function(view, ctx) {
          const ops = Array.of();
          const onScreen = Object.assign({}, state);
          Object.keys(state).forEach(k => { if (k in ctx.params) state[k] = ctx.params[k]; });   // this run's settings, not the sliders
          try {
          if (!view.candidate && view.count >= 2 && (state.clumpStrength > 0 || Math.abs(state.tolerance) >= 1e-6)) {
            const ids = view.recent(view.count).reverse();
            // Units that are not circles know themselves how far they can be pulled. The extra overlap or gap is for circles only.
            if (view.geometry && typeof view.geometry.pullIn === "function") {
              if (Math.abs(state.tolerance) >= 1e-6 && ctx.log) ctx.log("SPACING_NOT_APPLIED", { mode: state.mode, value: state.tolerance });
              if (!(state.clumpStrength > 0)) return { schemaVersion: 1, ops };
              const units = ids.map(id => view.unit(id)), mid = [0, 1].map(k => units.reduce((m, u) => m + u.coords[k], 0) / units.length), r0 = (view.config.legacy || {}).r0 || 10;
              view.geometry.pullIn({ units, small: ids.map(id => (view.meta(id) || {}).role === "filler"), to: state.pinSeed ? units[0].coords : mid, passes: Math.round(state.clumpStrength * 35), step: r0 * (0.2 + 0.8 * state.clumpStrength), pinned: state.pinSeed, need: ctx.tolerance, needSmall: ctx.fillerTolerance, container: view.container })
                .forEach((p, i) => { if (p[0] !== units[i].coords[0] || p[1] !== units[i].coords[1]) ops.push({ op: "update", id: ids[i], set: { coords: p } }); });
              return { schemaVersion: 1, ops };
            }
            const sim = ids.map(id => { const u = view.unit(id); return { id, x: u.coords.at(0), y: u.coords.at(1), r: u.params.r, gen: (view.meta(id) || {}).gen || 0 }; });
            const sess = { units: sim };
            // Check the attempt's own container, which in Fit differs from the one on screen.
            const inside = view.container && view.contains && ((x, y, r) => view.contains({ id: -1, coords: [x, y], shape: "disk", params: { r } }));
            compactSession(sess, { deterministic: true, inside, allow: ctx.tolerance === 0 ? 0 : -ctx.tolerance, allowFiller: typeof ctx.fillerTolerance === "number" ? (ctx.fillerTolerance === 0 ? 0 : -ctx.fillerTolerance) : undefined });
            // The person asked for a spacing and did not get it: say so, with what they asked for.
            if (sess.compaction && sess.compaction.reverted && Math.abs(state.tolerance) >= 1e-6 && ctx.log) ctx.log("SPACING_NOT_APPLIED", { mode: state.mode, value: state.tolerance });
            for (let i = 0; i < sim.length; i++) {
              const orig = view.unit(sim.at(i).id);
              if (orig.coords.at(0) !== sim.at(i).x || orig.coords.at(1) !== sim.at(i).y) {
                ops.push({ op: "update", id: sim.at(i).id, set: { coords: Array.of(sim.at(i).x, sim.at(i).y) } });
              }
            }
          }
          } finally { Object.assign(state, onScreen); }
          return { schemaVersion: 1, ops };
        }, { id: "tc_clump_settle", scope: "settle", order: 70, params: () => Object.assign({}, state),
          // Run history gives a run's settings back.
          setParams: (p) => { Object.keys(state).forEach(k => { if (typeof p[k] === typeof state[k] && (typeof p[k] !== "number" || isFinite(p[k])) && (k !== "mode" || p[k] === "ratio" || p[k] === "units")) state[k] = p[k]; }); },
          // The overlap this stage may leave with these settings. It is saved with the run, so a later check judges the run by it.
          allows: (p, legacy) => {
            const r0 = legacy.r0 || 0, over = p.mode === "ratio" ? Math.max(-2, Math.min(1, p.tolerance || 0)) * r0 : Math.max(-2 * r0, Math.min(r0, p.tolerance || 0));
            if (!(over > 0)) return null;
            const part = 1 - Math.max(least(r0), 2 * r0 - over) / (2 * r0);      // of the distance between two centres
            return { pair: 2 * r0 * part + 1e-3 * r0, filler: 1.154701 * r0 * part + 1e-3 * r0 };
          } });
      }
      api.onSweepComplete((winner, allSessions) => {
        // Sessions the engine already settled must not move again, or the screen leaves the record.
        (allSessions || []).filter(s => !s.settled).forEach(s => compactSession(s));
      });

      api.addToolbarButton("Tolerance & Clumping", () => {
        const cfg = api.getConfig();
        const r0 = cfg.r0 || 10;
        // The gap or overlap is one setting of the run, the same one as under "Placement" in the sidebar. This window shows and changes that one.
        const now = () => { const o = api.getSettings ? api.getSettings().overlap : { mode: "none", value: 0 }; return { mode: o.mode === "units" ? "units" : "ratio", value: o.mode === "none" ? 0 : o.value }; };
        const put = (mode, value) => { const v = +value.toFixed(6); try { api.setSettings({ "overlap.mode": v ? mode : "none", "overlap.value": v }); } catch (e) { /* the screen says why */ } };
        const own = now(), maxBound = own.mode === "ratio" ? 1.0 : r0, minBound = -maxBound;

        api.openPluginModal(`
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
            <h3 style="margin:0;color:var(--sky);font-size:15px;">Tolerance &amp; Clumping</h3>
            <button onclick="FDIP.closePluginModal()">Close</button>
          </div>
          <div style="display:flex;flex-direction:column;gap:10px;font-size:12px;">
            <label>Overlap (+) or gap (-) as
              <select id="tcModeSel">
                <option value="ratio" ${own.mode === "ratio" ? "selected" : ""}>Part of the unit radius</option>
                <option value="units" ${own.mode === "units" ? "selected" : ""}>Fixed length</option>
              </select>
            </label>
            <label>Overlap (+) or gap (-): <b id="tcTolVal">${sayTolerance(own.value, own.mode)}</b>
              <input id="tcTolRange" type="range" min="${minBound}" max="${maxBound}" step="${own.mode === "ratio" ? 0.05 : +(maxBound / 40).toPrecision(1)}" value="${own.value}" style="width:100%;" />
            </label>
            <div style="color:var(--soft);">The same setting as under "Placement" in the sidebar. Units are placed with it, so it always holds.</div>
            <div id="tcOld" ${Math.abs(state.tolerance) < 1e-6 ? "hidden" : ""} style="color:var(--warn);">The settings you brought back also move the units after placing, for an extra ${state.tolerance > 0 ? "overlap" : "gap"} of ${sayTolerance(Math.abs(state.tolerance))}${state.mode === "ratio" ? " of the unit radius" : ""}. That does not always work. <button id="tcOldOff">Leave it out</button></div>
            <label>Clumping strength: <b id="tcClumpVal">${Math.round(state.clumpStrength * 100)}%</b>
              <input id="tcClumpRange" type="range" min="0" max="1" step="0.05" value="${state.clumpStrength}" style="width:100%;" />
            </label>
            <label style="display:flex;gap:8px;align-items:center;">
              <input id="tcPinSeed" type="checkbox" ${state.pinSeed ? "checked" : ""} />
              Keep the first unit in place while the others move toward it
            </label>
            <div style="color:var(--soft);font-size:11px;">
              Clumping pulls the units inward at the end of every attempt. It does not change your formula.
            </div>
          </div>
        `);

        setTimeout(() => {
          const modeSel = document.getElementById("tcModeSel");
          const tolRange = document.getElementById("tcTolRange");
          const tolVal = document.getElementById("tcTolVal");
          const clumpRange = document.getElementById("tcClumpRange");
          const clumpVal = document.getElementById("tcClumpVal");
          if (!modeSel) return;

          modeSel.onchange = () => {
            // The same gap, said another way.
            const mode = modeSel.value, size = api.getConfig().r0 || 10, was = now().value, v = mode === now().mode ? was : mode === "units" ? was * size : was / size, lim = mode === "ratio" ? 1.0 : size;
            tolRange.min = -lim; tolRange.max = lim; tolRange.step = mode === "ratio" ? 0.05 : +(lim / 40).toPrecision(1);
            tolRange.value = Math.max(-lim, Math.min(lim, v)); put(mode, parseFloat(tolRange.value));
            tolVal.textContent = sayTolerance(parseFloat(tolRange.value), mode);
          };
          tolRange.oninput = () => {
            put(modeSel.value, parseFloat(tolRange.value));
            tolVal.textContent = sayTolerance(parseFloat(tolRange.value), modeSel.value);
          };
          const oldOff = document.getElementById("tcOldOff");
          if (oldOff) oldOff.onclick = () => { state.tolerance = 0; document.getElementById("tcOld").hidden = true; };
          const pinBox = document.getElementById("tcPinSeed");
          if (pinBox) pinBox.onchange = () => { state.pinSeed = pinBox.checked; };
          clumpRange.oninput = () => {
            state.clumpStrength = parseFloat(clumpRange.value);
            clumpVal.textContent = Math.round(state.clumpStrength * 100) + "%";
          };
        }, 20);
      }, { group: "sidebar",
        state: () => (state.clumpStrength ? "Clumping " + Math.round(state.clumpStrength * 100) + "%" : "No clumping") +
          (Math.abs(state.tolerance) < 1e-6 ? "" : ", and an extra " + (state.tolerance > 0 ? "overlap " : "gap ") + sayTolerance(Math.abs(state.tolerance)) + (state.mode === "ratio" ? " of the unit radius" : "") + " after placing") });
    }
  };

   const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);