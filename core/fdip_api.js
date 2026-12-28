// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// What a plugin can count on. The plugin API has one number, and a plugin says in meta.api for which it was written. The app and the sandbox ask the
// same question here before they start a plugin, so no plugin has to check anything itself. Contract 62; for people: docs/PLUGIN_AUTHORING.md.
// Uses: nothing. Used by: fdip_host.py, fdip_sandbox.py, tools/generate_api_surface.py.

// ==== API BEGIN ====
const PLAYCED_API = (() => {
  "use strict";
  // VERSION goes up only when something is taken away or comes to mean something else. What is added never raises it.
  // OLDEST is the oldest number whose plugins still run. LEAVING: what goes with the next number, since when that is known, and what to use then.
  const VERSION = 1, OLDEST = 1, LEAVING = Object.freeze({ "bar-class": Object.freeze({ what: "A class name as the last word of addToolbarButton or addCompletionAction", since: "0.8.12.0", use: "{ className: \"...\" }" }) });
  const has = (api, path) => { let at = api; for (const k of path.split(".")) { if (at === null || at === undefined) return false; at = at[k]; } return at !== undefined && at !== null; };
  // Why this plugin cannot start here, in a sentence, or "".
  function problem(meta, api) {
    const m = meta && typeof meta === "object" ? meta : {}, n = m.api === undefined ? 1 : m.api, needs = m.requires === undefined ? [] : m.requires; if (!Number.isInteger(n) || n < 1) return "meta.api has to be the number of the plugin API it was written for, such as api: " + VERSION + ".";
    if (n > VERSION) return "It was written for plugin API " + n + ", and this PlayCED has " + VERSION + ". A newer PlayCED can run it."; if (n < OLDEST) return "It was written for plugin API " + n + ", which this PlayCED no longer has. It needs a newer version of the plugin.";
    if (!Array.isArray(needs) || !needs.every(x => typeof x === "string")) return "meta.requires has to be a list of names, such as [\"getLeader\"]."; const missing = needs.filter(x => !has(api, x)); return missing.length ? "It needs something this version does not have: " + missing.join(", ") : "";
  }
  // The license rule (decided by Zeflrur on 2026-12-27): what PlayCED passes on stays open like PlayCED itself. A plugin of your own on your own computer may be
  // anything. APPROVED holds the other licenses that are welcome: together with PlayCED the network rule of the AGPL holds for them too (section 13 of both).
  // This only says what the author should still say, or "".
  const LICENSE = "AGPL-3.0-or-later", APPROVED = Object.freeze([LICENSE, "AGPL-3.0-only", "GPL-3.0-or-later"]);
  function licenseSays(meta) { const l = meta && meta.license; return typeof l !== "string" || !l.trim() ? "Say which license it has: license: \"" + LICENSE + "\" in meta, and whose work it uses: credits: [\"...\"]. PlayCED only passes on plugins under this license, under GPL-3.0-or-later, or under one that was approved because it keeps the whole source open as well." : APPROVED.includes(l.trim()) ? "" : "Its license is " + l.trim().slice(0, 60) + ". Before PlayCED passes it on, that license has to be approved: it must keep the whole source open, as the AGPL does."; }
  // Starts a plugin, or throws the reason. Every page that can hold plugins does it this way.
  function start(module, api) {
    const wrong = problem(module && module.meta, api); if (wrong) throw new Error(wrong); const own = typeof module.validate === "function" ? module.validate(api) : { ok: true };      // a check of its own, for what a list of names cannot say
    if (!own.ok) throw new Error("It needs something this version does not have: " + (own.missing || []).join(", ")); if (typeof module.mount === "function") module.mount(api);
  }
  return Object.freeze({ VERSION, OLDEST, LEAVING, LICENSE, APPROVED, problem, licenseSays, start });
})();
// ==== API END ====
