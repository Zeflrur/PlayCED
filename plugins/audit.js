// @visualTitle: Audit
// Plugin: audit.js — Has every finished run looked at by ways that share nothing with the engine, and says what they found
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
FDIP.registerSkeleton({
  meta: { name: "audit", version: "1.0.0", api: 1,
    title: "Audit", summary: "Has every result checked by ways that share nothing with the engine, and says what they found.",
    features: ["You choose which ways look at it, and other plugins can add some", "When two ways disagree, nobody is right by default", "Every audit is written down in Saved", "Switched off, every result says that it was not audited"],
    requires: ["registerPart", "audit.line"] },
  dryRun() { return { ok: true, preview: "One line under a result, and a window with every way and what it found." }; },
  // The audit itself is core/fdip_audit.js, the same on every screen. This gives it a place on the main screen and in the results.
  mount(api) {
    api.registerPart({ id: "audit", apiVersion: 1, name: "Audit", places: ["main.summary", "results.summary"], order: 10, mount(box, part) { if (!part.record) return; const line = api.audit.line(part.record); line.style.marginTop = part.size === "full" ? "8px" : "4px"; box.append(line); } });
  }
});
