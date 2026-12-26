// @visualTitle: Run Summary
// Plugin: run_summary.js — What a run achieved, in one line or in full, from one source
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
(function(FDIP) {
  const MODULE = {
    meta: { name: "run_summary", version: "1.5.1",
      title: "Run summary", summary: "Shows what a run achieved, in one line or in full, from one source.",
      features: ["Units, fillers, area and container", "Layout check for overlaps and units outside", "Real sizes in your own unit", "Can be hidden or replaced in Screen Parts"],
      requires: ["registerPart"] },
    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== "function");
      return { ok: missing.length === 0, missing };
    },
    dryRun() { return { ok: true, preview: "One summary of a run, for every screen that shows one." }; },

    mount(api) {
      const MODES = { manual: "Manual", fill: "Fill", fit: "Fit" };
      const count = (n, one, many) => n.toLocaleString("en-US") + " " + (n === 1 ? one : many);
      const num = (v, d) => v === null ? "unknown" : v.toLocaleString("en-US", { maximumFractionDigits: d === undefined ? 1 : d });
      const pct = v => v === null ? "unknown" : (v * 100).toFixed(2) + "%";
      const cap = t => t === "disk" ? "Circle" : t.charAt(0).toUpperCase() + t.slice(1);
      const make = (tag, text, css) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (css) e.style.cssText = css; return e; };

      function unitsText(s) {
        const u = s.units;
        if (u.asked === null) return count(u.placed, "unit", "units");
        return u.placed + " of " + count(u.asked, "unit", "units");
      }
      const closest = part => { try { return part.record && K.closestPair ? K.closestPair(part.record) : null; } catch (e) { return null; } };
      const unusableText = s => "The formula gave no usable position for " + s.steps.unusable + " of " + (s.steps.placed + s.steps.skipped) + " steps";
      const K = api.kernel, sizes = (s, part) => ({ len: (v, d) => s.length ? K.lengthText(v, s.length, part.unit) : num(v, d), area: v => s.length ? K.areaText(v, s.length, part.unit, undefined, s.container && s.container.final.area) : num(v, 0) });
      // One sentence for the check. It names what was looked at, so "sound" is never read as "replayed".
      // near: the two full-size units that stand closest, measured on the layout. Where units overlap, nobody is told that none do.
      function healthText(h, s, near, len) {
        if (h.ok === null) return { mark: "?", color: "var(--warn)", text: "Layout not checked here" };
        const inside = h.checked.includes("container"), over = s && s.asked ? s.asked.overlap : 0;
        if (h.ok && over > 0) return { mark: "\u2713", color: "var(--ink)", text: (near && near.gap < -1e-6 ? "Units overlap by up to " + len(-near.gap, 2) + ", as you allowed" : "Overlaps stay within what you allowed") + (inside ? ", all inside" : "") };
        if (h.ok) return { mark: "\u2713", color: "var(--good-ink)", text: "No overlaps" + (inside ? ", all inside" : "") };
        const say = [];
        if (h.overlaps) say.push(count(h.overlaps, "overlap", "overlaps") + " beyond the setting");
        if (h.outside) say.push(count(h.outside, "unit", "units") + " outside the container");
        if (h.invalid) say.push(count(h.invalid, "unit", "units") + " with no valid size or place");
        return { mark: "!", color: "var(--wrong-ink)", text: cap(say.join(", ")) };
      }

      // Lengths and areas: in the person's own unit for a run in real sizes, else as plain numbers.
      // How a container of this shape and size is said. The engine has the words, so every screen uses the same ones.
      const named = (s, size, part) => cap(K.describeContainer(K.containerWords(s), size === null ? undefined : size, part.unit));
      function line(box, part) {
        const s = part.summary(), in_ = sizes(s, part), near = closest(part), h = healthText(part.health(), s, near, in_.len);
        const c = s.container, bits = [unitsText(s), s.units.fillers ? count(s.units.fillers, "small filler", "small fillers") : null, pct(s.material.share) + (s.overlapAllowed ? " of the area (overlaps count twice)" : " covered")];
        if (c) bits.push(c.change && c.start.size !== null ? c.sides ? named(s, c.final.size, part) + ", was " + in_.len(c.sides.width * c.start.size / c.final.size, 2) + " by " + in_.len(c.sides.height * c.start.size / c.final.size, 2) : "size " + in_.len(c.start.size, 2) + " \u2192 " + in_.len(c.final.size, 2) : named(s, c.final.size, part)); if (c && c.zones) bits.push(count(c.zones, "area", "areas") + " kept free");
        const row = make("div", undefined, "display:flex;gap:4px 14px;align-items:center;flex-wrap:wrap;font-size:13px;");
        bits.filter(Boolean).forEach(t => row.appendChild(make("span", t)));
        if (s.steps && s.steps.unusable) row.appendChild(make("span", "! " + unusableText(s), "color:var(--warn);"));
        row.appendChild(make("span", h.mark + " " + h.text, "color:" + h.color + ";"));
        if (part.openResults) {
          const b = make("button", "See the results", "padding:2px 10px;font-size:12px;"); b.className = "to-results";
          b.type = "button"; b.addEventListener("click", part.openResults); row.appendChild(b);
        }
        box.appendChild(row);
      }

      function full(box, part) {
        const s = part.summary(), found = part.health(), c = s.container, m = s.material, rows = [], in_ = sizes(s, part), near = closest(part), h = healthText(found, s, near, in_.len);
        rows.push(s.overlapAllowed ? ["Area of the units", pct(m.share) + " of the container. Overlaps count twice, so less than that is covered"] : ["Covered", pct(m.share), true]);
        rows.push(["Units", unitsText(s) + (s.units.missing ? ", " + s.units.missing + " did not fit" : "")]);
        if (s.units.fillers) rows.push(["Small gap fillers", num(s.units.fillers, 0)]);
        // Read back from the layout, not from the settings: the gap that is there, beside the one that was asked for.
        if (near) { const gap = s.asked ? s.asked.gap : 0, short = gap > 0 && near.gap < gap - 1e-4 * Math.max(1, gap); rows.push(["Closest units", (Math.abs(near.gap) < 1e-6 * Math.max(1, s.reach || 1) ? "touching" : near.gap > 0 ? in_.len(near.gap, 3) + " apart" : "overlap by " + in_.len(-near.gap, 3)) + (short ? ". You asked for a gap of " + in_.len(gap, 3) : gap > 0 ? ", as you asked" : ""), short ? "warn" : false]); }
        if (c) {
          rows.push(["Container", named(s, c.final.size, part) + (c.change && c.start.size !== null ? ", at the start " + (c.sides ? in_.len(c.sides.width * c.start.size / c.final.size, 2) + " by " + in_.len(c.sides.height * c.start.size / c.final.size, 2) : in_.len(c.start.size, 2)) : "") + (s.margin ? ", edge margin " + in_.len(s.margin, 2) : "")]);
          if (c.change) rows.push([c.change < 0 ? "Container area saved" : "Extra container area needed", in_.area(Math.abs(c.change)) + " (" + (Math.abs(c.change) / c.start.area * 100).toFixed(1) + "%)"]);
        } else rows.push(["Container", "None. Covered is measured in the circle around the layout"]);
        if (c && c.zones) rows.push(["Kept free", count(c.zones, "area", "areas") + ". No unit is in them, and they do not count as container"]);
        rows.push(["Area used", in_.area(m.used) + (m.fillers ? ", of which fillers " + in_.area(m.fillers) : "") + (s.overlapAllowed ? " (overlapping parts count twice)" : "")]);
        if (m.left !== null) rows.push(["Area left over", in_.area(m.left) + " (" + pct(Math.max(0, m.left) / c.final.area) + ")"]);
        if (s.rows) rows.push(["Placed in", s.rows.charAt(0).toLowerCase() + s.rows.slice(1)]);
        if (s.steps && s.steps.unusable) rows.push(["Formula", unusableText(s)]);
        rows.push(["Farthest unit edge from the center", in_.len(s.reach, 2)]);
        const seen = part.record.ext && part.record.ext.attemptView;      // another attempt than the winner is looked at
        if (seen) rows.push(["Attempt", "#" + seen.attempt + " of " + s.attempts + (s.offset === null || s.rows ? "" : ", offset " + num(s.offset, 4)) + ". The winner is #" + seen.winner]);
        else rows.push(["Winner", (s.winner === null ? "none" : s.equal > 1 && s.equal === s.attempts ? "all " + s.attempts + " attempts came out equally good" : "attempt #" + s.winner + " of " + s.attempts + (s.offset === null || s.rows ? "" : ", offset " + num(s.offset, 4))) + (s.asked && s.asked.attempts > s.attempts ? "; stopped before the other " + (s.asked.attempts - s.attempts) : "") + ". Mode: " + (MODES[s.mode] || s.mode)]);
        const card = make("div", undefined, "background:var(--bg);border:1px solid var(--edge);border-radius:8px;padding:10px;font-size:12px;line-height:1.55;");
        card.appendChild(make("div", "Summary", "color:var(--soft);font-size:12px;margin-bottom:6px;"));
        rows.forEach(([k, v, big]) => { const r = make("div"); r.append(make("b", k + ": "), make("span", v, big === "warn" ? "color:var(--wrong-ink);font-weight:700;" : big ? "color:var(--leaf);font-size:15px;" : "")); card.appendChild(r); });
        card.appendChild(make("div", h.mark + " " + h.text + (found.ok === null ? "." : ". Checked: every unit's size, " + (found.checked.includes("container") ? "every edge" : "no container to check") + " and every close pair. Not replayed here."), "margin-top:6px;color:" + h.color + ";"));
        box.appendChild(card);
      }

      api.registerPart({ id: "run-summary", apiVersion: 1, name: "Run summary", places: ["main.summary", "results.summary", "ledger.summary", "save.summary"],
        mount: (box, part) => part.size === "full" ? full(box, part) : line(box, part) });
    }
  };

  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);
