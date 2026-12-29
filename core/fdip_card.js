// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// The card shape, gate, shared registry and single execution door (U.39, U.44, Contract 72). Pure data and checks: never touches a page, DOM, or audio (principles 15 and 39).
// Used by: core/fdip_bar.js, core/fdip_floats.js, core/fdip_menu.js, core/fdip_audit.js, faces/home.html, fdip_host.py, tests/test_card_schema.py.

// ==== CARD BEGIN ====
const PLAYCED_CARD = (() => {
  "use strict";
  const SCHEMA_VERSION = 1;
  const PROMPT_VERSION = 2;
  const PROMPT_AUDITED_AT = "2026-12-28";
  const HANDOFF_KIND = "playced.handoff";
  const HANDOFF_SCHEMA_VERSION = 1;
  const KINDS = Object.freeze([
    "tool", "setting", "look", "sign", "floating_card", "audit",
    "container", "unit", "growth", "weight_view", "screen_type",
    "art_tool", "writer", "project", "check", "menu",
  ]);
  const SIDES = Object.freeze(["Read", "Adjust", "Audit", "Feedback"]);
  const ALLOWED_TOUCHES = Object.freeze([
    "files", "computer", "internet", "cards", "saved", "clipboard", "audio",
  ]);
  const REF_RE = /^[a-z][a-z0-9_./-]{1,127}$/;
  const SHA256_RE = /^[0-9a-f]{64}$/i;

  // Basic ASCII/digit confusable folding for the secondary impersonation warning.
  // Primary defense is always namespaceId() (builtin/ vs local/ vs plugin/<origin>/).
  const FOLD = Object.freeze({ "0": "o", "1": "l", "i": "l", "|": "l", "5": "s", "3": "e", "4": "a", "8": "b" });
  const foldName = text => String(text || "").toLowerCase().replace(/[^a-z0-9|]/g, "").split("").map(ch => FOLD[ch] || ch).join("");

  function slug(raw) {
    return String(raw || "").trim().toLowerCase().replace(/[^a-z0-9_-]+/g, "-").replace(/^-+|-+$/g, "") || "unknown";
  }

  function idSlug(raw) {
    return String(raw || "").trim().toLowerCase().replace(/[^a-z0-9_.-]+/g, "-").replace(/^[.-]+|[.-]+$/g, "") || "unknown";
  }

  function namespaceId(origin, id) {
    const cleanId = idSlug(id);
    if (!origin || origin === "builtin") return "builtin/" + cleanId;
    if (origin === "local") return "local/" + cleanId;
    return "plugin/" + slug(origin) + "/" + cleanId;
  }

  function looksLikeBuiltin(title, builtinNames) {
    const folded = foldName(title);
    if (!folded) return "";
    for (const name of builtinNames || []) {
      if (foldName(name) === folded) return name;
    }
    return "";
  }

  function _fail(message, principle, extra) {
    return Object.assign({ ok: false, message, principle }, extra || {});
  }

  // Deterministic canonical JSON fallback when kernel.hashCanonical (SHA-256) is not loaded.
  function canonicalText(value) {
    if (value === null || typeof value !== "object") return JSON.stringify(value);
    if (Array.isArray(value)) return "[" + value.map(v => v === undefined ? "null" : canonicalText(v)).join(",") + "]";
    const keys = Object.keys(value).filter(k => value[k] !== undefined).sort();
    return "{" + keys.map(k => JSON.stringify(k) + ":" + canonicalText(value[k])).join(",") + "}";
  }

  function cloneData(value) {
    if (value === undefined) return undefined;
    try { return JSON.parse(JSON.stringify(value)); } catch (e) { return value; }
  }

  // Validates a card descriptor and returns { ok: true, message: "", principle: null }
  // or { ok: false, message: "<one plain sentence>", principle: <number> }.
  function problem(card, opts) {
    const options = opts || {};
    if (!card || typeof card !== "object" || Array.isArray(card)) {
      return _fail("A card must be a JSON object describing one module.", 39);
    }
    if (card.cardSchemaVersion !== SCHEMA_VERSION) {
      return _fail("cardSchemaVersion must be " + SCHEMA_VERSION + " so older and newer cards are told apart.", 39);
    }
    if (typeof card.id !== "string" || !/^[a-z][a-z0-9_.-]{1,63}$/.test(card.id)) {
      return _fail("id must be 2 to 64 lowercase letters, digits, dots, underscores or hyphens starting with a letter.", 17);
    }
    if (typeof card.kind !== "string" || !KINDS.includes(card.kind)) {
      return _fail("kind must be one of the known card kinds: " + KINDS.join(", ") + ".", 39);
    }
    if (typeof card.title !== "string" || !card.title.trim()) {
      return _fail("title must name the card in plain words.", 18);
    }
    if (typeof card.gives !== "string" || !card.gives.trim()) {
      return _fail("gives must say in plain words what the card returns or changes.", 8);
    }
    if (!Array.isArray(card.touches) || !card.touches.every(t => typeof t === "string" && ALLOWED_TOUCHES.includes(t))) {
      return _fail("touches must be a list of known rights (empty for none): " + ALLOWED_TOUCHES.join(", ") + ".", 29);
    }
    if (!card.check || typeof card.check !== "object" || !("expected" in card.check) || !("input" in card.check)) {
      return _fail("check must include one input and its expected answer so the card can test itself.", 7);
    }
    if (card.origin && card.origin !== "builtin" && Array.isArray(options.builtinNames)) {
      const twin = looksLikeBuiltin(card.title, options.builtinNames);
      if (twin) {
        return _fail("This external card's title looks like the built-in name \"" + twin + "\". Choose a distinct name.", 33);
      }
    }
    if (card.origin && card.origin !== "builtin" && card.origin !== "local") {
      if (typeof card.credits !== "string" && !Array.isArray(card.credits)) {
        return _fail("External cards must name who made them in credits.", 33);
      }
    }
    if (card.extends !== undefined && card.extends !== null) {
      if (typeof card.extends !== "string" || !REF_RE.test(card.extends)) {
        return _fail("extends must name a base card id or namespaced id.", 39);
      }
      if (card.extends === card.id || card.extends === namespaceId(card.origin || "local", card.id)) {
        return _fail("A card cannot extend itself.", 39);
      }
    }
    if (card.overrides !== undefined && card.overrides !== null) {
      if (typeof card.overrides !== "object" || Array.isArray(card.overrides)) {
        return _fail("overrides must be a plain JSON object of explicit changes over the base card.", 39);
      }
    }
    return { ok: true, message: "", principle: null };
  }

  function deepEqual(a, b) {
    if (a === b) return true;
    if (a === null || b === null || typeof a !== "object" || typeof b !== "object") return false;
    if (Array.isArray(a) !== Array.isArray(b)) return false;
    const ka = Object.keys(a), kb = Object.keys(b);
    if (ka.length !== kb.length) return false;
    return ka.every(k => Object.prototype.hasOwnProperty.call(b, k) && deepEqual(a[k], b[k]));
  }

  function touchesDiff(oldCard, newCard) {
    const before = new Set((oldCard && Array.isArray(oldCard.touches)) ? oldCard.touches : []);
    const after = new Set((newCard && Array.isArray(newCard.touches)) ? newCard.touches : []);
    const added = [...after].filter(t => !before.has(t)).sort();
    const removed = [...before].filter(t => !after.has(t)).sort();
    return { added, removed };
  }

  function verifyCheck(card, runFn) {
    const check = problem(card);
    if (!check.ok) return check;
    if (typeof runFn !== "function") {
      return _fail("A runner function is needed to check this card.", 7);
    }
    const got = runFn(card.check.input, card);
    if (!deepEqual(got, card.check.expected)) {
      return _fail("Self-check failed: expected " + JSON.stringify(card.check.expected) + ", got " + JSON.stringify(got) + ".", 7);
    }
    return { ok: true, message: "", principle: null };
  }

  // Read-only descriptor for the four sides of an open card (IDEAS 25.1 / 25.4).
  // Never wraps hot-loop steps; UI faces render these descriptors directly.
  function openSides(card, meta) {
    const m = meta || {};
    const overrides = (m.overrides && typeof m.overrides === "object" && !Array.isArray(m.overrides))
      ? cloneData(m.overrides)
      : (card.overrides && typeof card.overrides === "object" && !Array.isArray(card.overrides) ? cloneData(card.overrides) : {});
    return Object.freeze({
      Read: {
        asks: card.asks || "",
        does: card.does || "",
        gives: card.gives || "",
        extends: card.extends || null,
        lineage: Array.isArray(m.lineage) ? m.lineage.slice() : [],
      },
      Adjust: {
        values: card.defaults || {},
        overrides,
      },
      Audit: {
        check: card.check || null,
        origin: card.origin || "local",
        touches: card.touches || [],
        credits: card.credits || [],
        hash: m.hash || null,
        hashKind: m.hashKind || null,
      },
      Feedback: {
        lastChange: m.lastChange || null,
        steps: m.values ? m.values.ops : null,
        values: m.values ? Object.assign({}, m.values) : null,
      },
    });
  }

  function stepOpsOf(tree, stepsMod) {
    const planned = stepsMod.plan(tree);
    return (planned && Array.isArray(planned.steps)) ? planned.steps.map(s => s.op + (s.name ? ":" + s.name : "")) : [];
  }

  function seqDiffCount(a, b) {
    const n = Math.max(a.length, b.length);
    let diff = 0;
    for (let i = 0; i < n; i++) {
      if (a[i] !== b[i]) diff++;
    }
    return diff;
  }

  // Unified card registry and single execution door for single-step cards (Contract 72).
  // Uses kernel SHA-256 (hashCanonical) when present, never PLAYCED_WHEEL.print().
  function registry(opts) {
    const options = opts || {};
    const kernelHash = (typeof options.hashFn === "function")
      ? options.hashFn
      : (typeof window !== "undefined" && window.FDIP && window.FDIP.kernel && typeof window.FDIP.kernel.hashCanonical === "function")
        ? window.FDIP.kernel.hashCanonical
        : null;
    const hashKind = kernelHash ? "sha256" : "canonical";
    const computeHash = obj => kernelHash ? kernelHash(obj) : canonicalText(obj);
    const builtinNames = Array.isArray(options.builtinNames) ? options.builtinNames.slice() : [];
    const entries = new Map();
    const policyAuditors = new Map();

    function resolve(idOrFqid) {
      if (!idOrFqid) return null;
      if (entries.has(idOrFqid)) return entries.get(idOrFqid);
      const builtinKey = "builtin/" + idSlug(idOrFqid);
      if (entries.has(builtinKey)) return entries.get(builtinKey);
      const matches = [...entries.values()].filter(e => e.card.id === idOrFqid);
      return matches.length === 1 ? matches[0] : null;
    }

    function extendsCycle(startFqid, startExtends, startId) {
      const seen = new Set([startFqid]);
      if (startId) seen.add(startId);
      const path = [startFqid];
      let nextRef = startExtends;
      while (nextRef) {
        const target = resolve(nextRef);
        const key = target ? target.fqid : nextRef;
        if (seen.has(key) || (target && seen.has(target.card.id))) {
          return path.concat([key]);
        }
        seen.add(key);
        if (target) seen.add(target.card.id);
        path.push(key);
        nextRef = target && target.card.extends ? target.card.extends : null;
      }
      return null;
    }

    function lineage(idOrFqid) {
      const start = resolve(idOrFqid);
      if (!start) return [];
      const chain = [];
      const seen = new Set();
      let cur = start;
      while (cur && !seen.has(cur.fqid)) {
        seen.add(cur.fqid);
        chain.push({
          id: cur.fqid,
          cardId: cur.card.id,
          title: cur.card.title,
          kind: cur.card.kind,
          origin: cur.card.origin,
        });
        cur = cur.card.extends ? resolve(cur.card.extends) : null;
      }
      return chain.reverse();
    }

    function effectiveCard(idOrFqid) {
      const e = resolve(idOrFqid);
      if (!e) return null;
      const chainEntries = [];
      const seen = new Set();
      let cur = e;
      while (cur && !seen.has(cur.fqid)) {
        seen.add(cur.fqid);
        chainEntries.push(cur);
        cur = cur.card.extends ? resolve(cur.card.extends) : null;
      }
      chainEntries.reverse();
      const baseEntry = chainEntries[0];
      const base = cloneData(baseEntry.card);
      const overrides = {};
      for (let i = 0; i < chainEntries.length; i++) {
        const ov = chainEntries[i].card.overrides;
        if (ov && typeof ov === "object" && !Array.isArray(ov)) {
          Object.assign(overrides, cloneData(ov));
        }
      }
      const merged = Object.assign({}, cloneData(base), cloneData(overrides), {
        id: e.card.id,
        origin: e.card.origin,
        extends: e.card.extends || null,
      });
      if (base.defaults && typeof base.defaults === "object" && !Array.isArray(base.defaults)
        && overrides.defaults && typeof overrides.defaults === "object" && !Array.isArray(overrides.defaults)) {
        merged.defaults = Object.assign({}, cloneData(base.defaults), cloneData(overrides.defaults));
      }
      return { base, overrides, merged };
    }

    function recomputeWeights() {
      for (const e of entries.values()) e.values.weight = 0;
      for (const e of entries.values()) {
        const needs = Array.isArray(e.card.needs) ? e.card.needs : [];
        for (const req of needs) {
          const target = resolve(req);
          if (target) target.values.weight += 1;
        }
      }
    }

    function publicEntry(e) {
      return {
        id: e.fqid,
        fqid: e.fqid,
        card: e.card,
        values: Object.assign({}, e.values),
        hash: e.hash,
        hashKind,
        runnable: typeof e.impl === "function",
      };
    }

    function register(card, impl, regOpts) {
      const check = problem(card, { builtinNames });
      if (!check.ok) return check;
      const origin = card.origin || "local";
      const fqid = namespaceId(origin, card.id);
      if (card.extends) {
        const cycle = extendsCycle(fqid, card.extends, card.id);
        if (cycle) {
          return _fail("Circular extends chain detected: " + cycle.join(" -> ") + ".", 39, { cycle });
        }
      }
      const prev = entries.get(fqid);
      if (prev) {
        if (prev.card.origin === "builtin" && !(regOpts && regOpts.allowBuiltinReplace)) {
          return _fail("Built-in card \"" + fqid + "\" cannot be overwritten.", 29);
        }
        const diff = touchesDiff(prev.card, card);
        if (diff.added.length > 0 && !(regOpts && regOpts.allowNewTouches)) {
          return _fail(
            "Update asks for new rights (" + diff.added.join(", ") + "); confirm explicitly to allow them.",
            29,
            { addedTouches: diff.added }
          );
        }
      }
      // Values are measured, never claimed: strip any self-declared values field.
      const clean = cloneData(card);
      delete clean.values;
      clean.origin = origin;
      if (!Array.isArray(clean.needs)) clean.needs = [];
      const digest = computeHash(clean);
      const entry = {
        fqid,
        card: clean,
        impl: typeof impl === "function" ? impl : null,
        values: prev ? Object.assign({}, prev.values) : { runs: 0, ops: 0, lastAt: null, weight: 0 },
        lastChange: prev ? prev.lastChange : null,
        hash: digest,
        builtInHash: origin === "builtin" ? digest : null,
      };
      entries.set(fqid, entry);
      if (origin === "builtin" && !builtinNames.includes(clean.title)) builtinNames.push(clean.title);
      recomputeWeights();
      const unregister = () => {
        if (entries.get(fqid) === entry) {
          entries.delete(fqid);
          recomputeWeights();
        }
      };
      return { ok: true, id: fqid, fqid, card: entry.card, hash: entry.hash, hashKind, unregister };
    }

    function get(idOrFqid) {
      const e = resolve(idOrFqid);
      return e ? publicEntry(e) : null;
    }

    function list(filter) {
      const f = filter || {};
      const q = typeof f.query === "string" ? f.query.trim().toLowerCase() : "";
      const out = [];
      for (const e of entries.values()) {
        if (f.kind && e.card.kind !== f.kind) continue;
        if (f.origin && e.card.origin !== f.origin) continue;
        if (q) {
          const hay = [
            e.fqid, e.card.id, e.card.title, e.card.kind,
            e.card.gives || "", e.card.asks || "", e.card.does || "",
            e.card.shows || "", e.card.origin || "",
          ].join(" ").toLowerCase();
          if (!hay.includes(q)) continue;
        }
        out.push(publicEntry(e));
      }
      return out;
    }

    function run(idOrFqid, input, runOpts) {
      const e = resolve(idOrFqid);
      if (!e) return _fail("No card named \"" + String(idOrFqid) + "\" is registered.", 39);
      if (typeof e.impl !== "function") {
        return _fail("Card \"" + e.card.title + "\" is a record only and has no runner.", 39);
      }
      const ops = (runOpts && Number.isFinite(runOpts.ops) && runOpts.ops >= 0) ? runOpts.ops : 1;
      const before = e.lastChange ? e.lastChange.after : null;
      const value = e.impl(input, e.card);
      e.values.runs += 1;
      e.values.ops += ops;
      e.values.lastAt = Date.now();
      e.lastChange = { before, after: cloneData(value), ops };
      return { ok: true, id: e.fqid, value, ops, values: Object.assign({}, e.values) };
    }

    function rehearse(card, impl, sampleInput) {
      const check = problem(card, { builtinNames });
      if (!check.ok) return check;
      if (card.touches.length > 0) {
        return _fail("Only a card that asks for no rights can be rehearsed safely before installation.", 29);
      }
      if (typeof impl !== "function") {
        return _fail("A runner function is needed to rehearse this card.", 7);
      }
      const selfCheck = verifyCheck(card, impl);
      if (!selfCheck.ok) return { ok: false, output: null, check: selfCheck, message: selfCheck.message, principle: selfCheck.principle };
      const output = impl(sampleInput, card);
      return { ok: true, output, check: selfCheck, message: "", principle: null };
    }

    function whatDependsOn(idOrFqid) {
      const target = resolve(idOrFqid);
      const matchIds = new Set([idOrFqid]);
      if (target) {
        matchIds.add(target.fqid);
        matchIds.add(target.card.id);
      }
      const out = [];
      for (const e of entries.values()) {
        const needs = Array.isArray(e.card.needs) ? e.card.needs : [];
        if (needs.some(n => matchIds.has(n))) out.push(publicEntry(e));
      }
      return out;
    }

    function findSimilar(card, stepsMod) {
      if (!card || !card.tree || !stepsMod || typeof stepsMod.plan !== "function") return [];
      const mine = stepOpsOf(card.tree, stepsMod);
      if (!mine.length) return [];
      const hits = [];
      for (const e of entries.values()) {
        if (!e.card.tree || e.card.id === card.id) continue;
        const theirs = stepOpsOf(e.card.tree, stepsMod);
        const diff = seqDiffCount(mine, theirs);
        if (diff <= 1) hits.push({ id: e.fqid, title: e.card.title, diff });
      }
      return hits;
    }

    function swapTest(kind, runInput, assertFn) {
      const group = list({ kind });
      if (group.length < 2) {
        return _fail("Kind \"" + kind + "\" needs at least two examples to pass the swap test.", 16, { tested: group.length });
      }
      const tested = [];
      for (const item of group.slice(0, 2)) {
        const ran = run(item.fqid, runInput);
        if (!ran.ok) return _fail("Swap test failed when running \"" + item.card.title + "\": " + ran.message, 16, { tested: tested.length });
        if (typeof assertFn === "function" && !assertFn(ran.value, item.card)) {
          return _fail("Swap test output for \"" + item.card.title + "\" did not satisfy the slot contract.", 16, { tested: tested.length });
        }
        tested.push(item.fqid);
      }
      return { ok: true, tested, message: "", principle: null };
    }

    function open(idOrFqid) {
      const e = resolve(idOrFqid);
      if (!e) return null;
      const eff = effectiveCard(e.fqid);
      return openSides(e.card, {
        hash: e.hash,
        hashKind,
        lastChange: e.lastChange,
        values: e.values,
        lineage: lineage(e.fqid),
        overrides: eff ? eff.overrides : (e.card.overrides || {}),
      });
    }

    function verifyBuiltins() {
      const changed = [];
      for (const e of entries.values()) {
        if (e.card.origin !== "builtin") continue;
        if (computeHash(e.card) !== e.builtInHash) changed.push(e.fqid);
      }
      return { ok: changed.length === 0, changed, hashKind };
    }

    function auditGraph() {
      const cycles = [];
      const seenCycles = new Set();
      const orphanRefs = [];
      const variantBuckets = new Map();
      for (const e of entries.values()) {
        if (e.card.extends) {
          const cycle = extendsCycle(e.fqid, e.card.extends);
          if (cycle) {
            const key = cycle.slice().sort().join("|");
            if (!seenCycles.has(key)) {
              seenCycles.add(key);
              cycles.push(cycle);
            }
          }
          const base = resolve(e.card.extends);
          if (!base) {
            orphanRefs.push({ id: e.fqid, kind: "extends", missing: e.card.extends });
          } else {
            const bucketKey = base.fqid + "::" + canonicalText(e.card.overrides || {});
            if (!variantBuckets.has(bucketKey)) variantBuckets.set(bucketKey, { base: base.fqid, overridesKey: canonicalText(e.card.overrides || {}), ids: [] });
            variantBuckets.get(bucketKey).ids.push(e.fqid);
          }
        }
        const needs = Array.isArray(e.card.needs) ? e.card.needs : [];
        for (const req of needs) {
          if (!resolve(req)) orphanRefs.push({ id: e.fqid, kind: "needs", missing: req });
        }
      }
      const duplicateVariants = [...variantBuckets.values()].filter(b => b.ids.length > 1);
      return {
        ok: cycles.length === 0 && orphanRefs.length === 0 && duplicateVariants.length === 0,
        cycles,
        orphanRefs,
        duplicateVariants,
      };
    }

    // Two-Tier Card Audit Stack (IDEAS 25.4 / Q8): Tier 1 core safety floor is built-in and non-bypassable;
    // Tier 2 policy auditors are pluggable and tagged "builtin" or "plugin:<name>".
    function attachAuditor(auditor) {
      if (!auditor || typeof auditor !== "object") {
        return _fail("An auditor must be an object with id and run(card, eff, ctx).", 39);
      }
      if (auditor.tier === "core") {
        return _fail("Tier 1 core safety floor checks are built-in and cannot be replaced or overridden.", 29);
      }
      const id = slug(auditor.id || auditor.name || "");
      if (!id || id === "unknown" || typeof auditor.run !== "function") {
        return _fail("An auditor needs an id and a run(card, eff, ctx) function.", 39);
      }
      const rawSource = typeof auditor.source === "string" ? auditor.source.trim() : "";
      const source = rawSource === "builtin"
        ? "builtin"
        : rawSource.startsWith("plugin:")
          ? "plugin:" + slug(rawSource.slice(7))
          : "plugin:" + slug(rawSource || id);
      const entry = {
        id,
        name: typeof auditor.name === "string" && auditor.name.trim() ? auditor.name.trim() : id,
        tier: "policy",
        source,
        run: auditor.run,
      };
      policyAuditors.set(id, entry);
      const detach = () => {
        if (policyAuditors.get(id) === entry) policyAuditors.delete(id);
      };
      return { ok: true, id, tier: "policy", source, detach, unregister: detach };
    }

    function auditCard(idOrFqid, ctx) {
      const e = resolve(idOrFqid);
      if (!e) {
        return {
          ok: false,
          state: "blocked",
          id: String(idOrFqid || ""),
          tier1Blocked: true,
          overridden: false,
          overrideReason: "",
          tier1: { ok: false, findings: [{ source: "builtin", ok: false, message: "No card found for \"" + String(idOrFqid || "") + "\".", principle: 39 }] },
          tier2: { ok: true, disagreed: false, findings: [] },
          findings: [{ source: "builtin", tier: "core", ok: false, message: "No card found for \"" + String(idOrFqid || "") + "\".", principle: 39 }],
        };
      }
      const context = ctx && typeof ctx === "object" ? ctx : {};
      const eff = effectiveCard(e.fqid);
      const tier1Findings = [];
      const schemaCheck = problem(e.card, { builtinNames });
      if (!schemaCheck.ok) {
        tier1Findings.push({ auditorId: "core.schema", source: "builtin", tier: "core", ok: false, message: schemaCheck.message, principle: schemaCheck.principle });
      }
      if (e.card.extends) {
        const cycle = extendsCycle(e.fqid, e.card.extends);
        if (cycle) {
          tier1Findings.push({ auditorId: "core.lineage", source: "builtin", tier: "core", ok: false, message: "Circular extends chain: " + cycle.join(" -> ") + ".", principle: 39 });
        }
      }
      if (e.card.origin === "builtin" && computeHash(e.card) !== e.builtInHash) {
        tier1Findings.push({ auditorId: "core.integrity", source: "builtin", tier: "core", ok: false, message: "Built-in card digest changed after registration.", principle: 29 });
      }
      if (e.card.origin !== "builtin" && ((e.card.overrides && e.card.overrides.origin === "builtin") || (eff && eff.overrides && eff.overrides.origin === "builtin"))) {
        tier1Findings.push({ auditorId: "core.origin", source: "builtin", tier: "core", ok: false, message: "Non-built-in card cannot override origin to builtin.", principle: 33 });
      }
      const effTouchSet = new Set(Array.isArray(e.card.touches) ? e.card.touches : []);
      if (eff && eff.overrides && Object.prototype.hasOwnProperty.call(eff.overrides, "touches")) {
        const ovTouches = eff.overrides.touches;
        if (!Array.isArray(ovTouches) || !ovTouches.every(t => typeof t === "string" && ALLOWED_TOUCHES.includes(t))) {
          tier1Findings.push({ auditorId: "core.touches", source: "builtin", tier: "core", ok: false, message: "Overrides contain invalid touches entries.", principle: 29 });
        } else {
          const addedByOverride = ovTouches.filter(t => !effTouchSet.has(t)).sort();
          ovTouches.forEach(t => effTouchSet.add(t));
          if (addedByOverride.length > 0) {
            tier1Findings.push({ auditorId: "core.touches", source: "builtin", tier: "core", ok: false, message: "Overrides cannot add undeclared rights (" + addedByOverride.join(", ") + ").", principle: 29 });
          }
        }
      }
      const effTouches = [...effTouchSet].sort();
      if (Array.isArray(context.prevTouches)) {
        const diff = touchesDiff({ touches: context.prevTouches }, { touches: effTouches });
        if (diff.added.length > 0 && !context.allowNewTouches) {
          tier1Findings.push({ auditorId: "core.touches", source: "builtin", tier: "core", ok: false, message: "Touch escalation requires explicit approval (" + diff.added.join(", ") + ").", principle: 29 });
        }
      }
      const tier1Ok = tier1Findings.length === 0;

      const tier2List = [...policyAuditors.values()];
      const seenAudIds = new Set(tier2List.map(a => a.id));
      for (const cand of entries.values()) {
        if (cand.card.kind === "audit" && cand.card.role === "card_auditor" && typeof cand.impl === "function") {
          const aid = idSlug(cand.card.id);
          if (seenAudIds.has(aid)) continue;
          seenAudIds.add(aid);
          const src = cand.card.origin === "builtin" ? "builtin" : "plugin:" + slug(cand.card.origin || aid);
          tier2List.push({
            id: aid,
            name: cand.card.title || aid,
            tier: "policy",
            source: src,
            run: (cardObj, effObj, ctxObj) => cand.impl({ card: cardObj, eff: effObj, ctx: ctxObj }, cand.card),
          });
        }
      }

      const tier2Findings = [];
      let passCount = 0;
      let failCount = 0;
      for (const aud of tier2List) {
        let res;
        let invalidReturn = false;
        try {
          res = aud.run(cloneData(e.card), cloneData(eff), context);
        } catch (err) {
          res = { ok: false, message: "Auditor error: " + String(err && err.message ? err.message : err), principle: 7 };
        }
        let ok;
        if (typeof res === "boolean") {
          ok = res;
        } else if (res && typeof res === "object" && typeof res.ok === "boolean") {
          ok = res.ok;
        } else {
          ok = false;
          invalidReturn = true;
        }
        if (ok) passCount += 1;
        else failCount += 1;
        tier2Findings.push({
          auditorId: aud.id,
          name: aud.name,
          source: aud.source,
          tier: "policy",
          ok,
          message: invalidReturn
            ? "Auditor returned an invalid result (expected boolean or { ok: boolean })."
            : (res && typeof res.message === "string") ? res.message : (ok ? "Passed" : "Failed policy check"),
          principle: (res && typeof res.principle === "number") ? res.principle : (invalidReturn ? 7 : null),
        });
      }
      const disagreed = passCount > 0 && failCount > 0;
      const tier2Ok = failCount === 0;
      const reason = typeof context.overrideReason === "string" ? context.overrideReason.trim() : "";

      let ok = tier1Ok && tier2Ok;
      let state = ok ? "ok" : "blocked";
      let overridden = false;
      let overrideReason = "";
      if (!tier1Ok) {
        ok = false;
        state = "blocked";
      } else if (disagreed) {
        state = "open";
        if (reason) {
          overridden = true;
          overrideReason = reason;
          ok = true;
          state = "overridden";
        }
      } else if (!tier2Ok && reason) {
        overridden = true;
        overrideReason = reason;
        ok = true;
        state = "overridden";
      }

      return {
        ok,
        state,
        id: e.fqid,
        tier1Blocked: !tier1Ok,
        overridden,
        overrideReason,
        tier1: { ok: tier1Ok, findings: tier1Findings },
        tier2: { ok: tier2Ok, disagreed, findings: tier2Findings },
        findings: tier1Findings.concat(tier2Findings),
      };
    }

    function registryHash() {
      const snap = [...entries.values()]
        .sort((a, b) => a.fqid.localeCompare(b.fqid))
        .map(e => ({ fqid: e.fqid, hash: e.hash }));
      return computeHash(snap);
    }

    function buildPrompt(principlesList, wish) {
      const rules = Array.isArray(principlesList) && principlesList.length
        ? principlesList.map(p => "- " + p).join("\n")
        : "- Zero dependencies, plain words, honest measured values, explicit touches and one self-check.";
      const all = list();
      const exampleCards = all.slice(0, 2).map(e => ({
        id: e.card.id,
        kind: e.card.kind,
        title: e.card.title,
        gives: e.card.gives,
        touches: e.card.touches,
        check: e.card.check,
      }));
      const catalog = all.map(e => e.fqid + " (" + e.card.kind + "): " + e.card.gives).join("\n");
      const regDigest = registryHash();
      return [
        "Write one PlayCED card JSON object (cardSchemaVersion: " + SCHEMA_VERSION + ").",
        "Prompt version: " + PROMPT_VERSION,
        "Prompt audited: " + PROMPT_AUDITED_AT,
        "Registry hash: " + regDigest,
        ...(wish ? ["Wish: " + wish] : []),
        "",
        "Values & multi-session handoff:",
        "- Keep changes modular, readable, zero-dependency, and strictly honest about limits.",
        "- If a complete answer would exceed one safe pass, pause and output numbered chunks using " + HANDOFF_KIND + "@" + HANDOFF_SCHEMA_VERSION + " JSON ({ kind: \"" + HANDOFF_KIND + "\", schemaVersion: " + HANDOFF_SCHEMA_VERSION + ", sessionId, part, total, body, sha256? }) so the user can say \"continue\" and verify combined output in the sandbox.",
        "",
        "Principles:",
        rules,
        "",
        "Known kinds: " + KINDS.join(", "),
        "Allowed touches: " + ALLOWED_TOUCHES.join(", "),
        "",
        "Registered cards right now (" + all.length + "):",
        catalog || "(none yet)",
        "",
        "Live examples from this registry:",
        JSON.stringify(exampleCards, null, 2),
      ].join("\n");
    }

    function auditPromptFreshness(promptText, opts) {
      const o = opts && typeof opts === "object" ? opts : {};
      const text = String(promptText || "");
      const maxAgeDays = Number.isFinite(o.maxAgeDays) && o.maxAgeDays > 0 ? o.maxAgeDays : 90;
      const nowMs = Number.isFinite(o.nowMs) ? o.nowMs : Date.now();
      const reasons = [];
      const mVer = text.match(/^Prompt version:\s*(\d+)\s*$/m);
      const mDate = text.match(/^Prompt audited:\s*(\d{4}-\d{2}-\d{2})\s*$/m);
      const mHash = text.match(/^Registry hash:\s*(.+)\s*$/m);
      const promptVersion = mVer ? Number(mVer[1]) : null;
      const promptAuditedAt = mDate ? mDate[1] : null;
      const recordedHash = mHash ? mHash[1].trim() : null;
      const liveHash = registryHash();
      const registryHashMatch = Boolean(recordedHash && recordedHash === liveHash);
      if (promptVersion !== PROMPT_VERSION) {
        reasons.push("Prompt version " + String(promptVersion) + " does not match current version " + PROMPT_VERSION + ".");
      }
      if (!promptAuditedAt) {
        reasons.push("Missing Prompt audited date.");
      } else {
        const auditedMs = Date.parse(promptAuditedAt + "T00:00:00Z");
        if (!Number.isFinite(auditedMs)) {
          reasons.push("Invalid Prompt audited date.");
        } else if ((nowMs - auditedMs) / 86400000 > maxAgeDays) {
          reasons.push("Prompt audit date " + promptAuditedAt + " is older than " + maxAgeDays + " days.");
        }
      }
      if (!registryHashMatch) {
        reasons.push("Registry hash does not match the live card registry.");
      }
      return {
        ok: reasons.length === 0,
        stale: reasons.length > 0,
        reasons,
        promptVersion,
        currentVersion: PROMPT_VERSION,
        promptAuditedAt,
        currentAuditedAt: PROMPT_AUDITED_AT,
        recordedHash,
        liveHash,
        registryHashMatch,
      };
    }

    return Object.freeze({
      hashKind,
      promptVersion: PROMPT_VERSION,
      promptAuditedAt: PROMPT_AUDITED_AT,
      register,
      get,
      list,
      run,
      rehearse,
      lineage,
      effectiveCard,
      whatDependsOn,
      findSimilar,
      swapTest,
      open,
      verifyBuiltins,
      auditGraph,
      attachAuditor,
      auditCard,
      registryHash,
      buildPrompt,
      auditPromptFreshness,
    });
  }

  // Zero-trust combiner for multi-session playced.handoff@1 chunks (IDEAS 25.4 / Q8).
  // Never executes content; verifies contiguous 1..total parts and optional SHA-256 digests.
  function combineHandoffChunks(chunks, opts) {
    const o = opts && typeof opts === "object" ? opts : {};
    if (!Array.isArray(chunks) || !chunks.length) {
      return _fail("Provide a non-empty list of playced.handoff@1 chunks.", 7, { needsZeroTrustScan: true });
    }
    const parsed = [];
    let hasDigests = false;
    for (let i = 0; i < chunks.length; i++) {
      let c = chunks[i];
      if (typeof c === "string") {
        try { c = JSON.parse(c); } catch (e) {
          return _fail("Chunk " + (i + 1) + " is not valid JSON.", 7, { needsZeroTrustScan: true });
        }
      }
      if (!c || typeof c !== "object" || Array.isArray(c)) {
        return _fail("Chunk " + (i + 1) + " must be a JSON object.", 7, { needsZeroTrustScan: true });
      }
      if (c.kind !== HANDOFF_KIND || c.schemaVersion !== HANDOFF_SCHEMA_VERSION) {
        return _fail("Chunk " + (i + 1) + " must declare kind \"" + HANDOFF_KIND + "\" and schemaVersion " + HANDOFF_SCHEMA_VERSION + ".", 7, { needsZeroTrustScan: true });
      }
      if (typeof c.sessionId !== "string" || !c.sessionId.trim()) {
        return _fail("Chunk " + (i + 1) + " is missing a sessionId.", 7, { needsZeroTrustScan: true });
      }
      if (!Number.isInteger(c.total) || c.total < 1 || !Number.isInteger(c.part) || c.part < 1 || c.part > c.total) {
        return _fail("Chunk " + (i + 1) + " has an invalid part/total range.", 7, { needsZeroTrustScan: true });
      }
      const body = typeof c.body === "string" ? c.body : (typeof c.payload === "string" ? c.payload : null);
      if (body === null) {
        return _fail("Chunk " + c.part + " is missing a string body.", 7, { needsZeroTrustScan: true });
      }
      if (c.sha256 !== undefined && c.sha256 !== null && c.sha256 !== "") {
        hasDigests = true;
        if (typeof c.sha256 !== "string" || !SHA256_RE.test(c.sha256)) {
          return _fail("Chunk " + c.part + " has an invalid sha256 digest format.", 29, { needsZeroTrustScan: true });
        }
        if (typeof o.sha256Fn === "function") {
          const got = String(o.sha256Fn(body) || "").toLowerCase();
          if (got !== c.sha256.toLowerCase()) {
            return _fail("Chunk " + c.part + " sha256 digest did not match its body.", 29, { needsZeroTrustScan: true });
          }
        }
      }
      parsed.push({ sessionId: c.sessionId.trim(), part: c.part, total: c.total, body, sha256: c.sha256 || null });
    }
    const verifierPresent = typeof o.sha256Fn === "function";
    const allHaveDigests = parsed.every(p => Boolean(p.sha256));
    if (o.requireSha256 === true && (!allHaveDigests || !verifierPresent)) {
      return _fail("SHA-256 verification was required but could not be completed.", 29, { needsZeroTrustScan: true });
    }
    const sessionId = parsed[0].sessionId;
    const total = parsed[0].total;
    const byPart = new Map();
    for (const c of parsed) {
      if (c.sessionId !== sessionId) {
        return _fail("Chunks come from different sessionId values.", 7, { needsZeroTrustScan: true });
      }
      if (c.total !== total) {
        return _fail("Chunks disagree on total part count.", 7, { needsZeroTrustScan: true });
      }
      if (byPart.has(c.part)) {
        return _fail("Duplicate chunk for part " + c.part + ".", 7, { needsZeroTrustScan: true });
      }
      byPart.set(c.part, c);
    }
    const ordered = [];
    for (let p = 1; p <= total; p++) {
      if (!byPart.has(p)) {
        return _fail("Missing chunk " + p + " of " + total + ".", 7, { needsZeroTrustScan: true });
      }
      ordered.push(byPart.get(p));
    }
    const unverifiedDigests = hasDigests && !verifierPresent;
    return {
      ok: true,
      sessionId,
      total,
      combined: ordered.map(c => c.body).join(""),
      parts: ordered.map(c => ({ part: c.part, total: c.total, sha256: c.sha256 })),
      digestsVerified: allHaveDigests && verifierPresent,
      unverifiedDigests,
      needsZeroTrustScan: true,
    };
  }

  let _shared = null;
  function shared() {
    if (!_shared) _shared = registry();
    return _shared;
  }

  // Interchangeable example pairs for core kinds (IDEAS 25.1 swap test & U.39 milestone).
  const EXAMPLES = Object.freeze([
    Object.freeze({
      cardSchemaVersion: SCHEMA_VERSION,
      id: "half_full",
      kind: "check",
      title: "Half full",
      origin: "builtin",
      asks: "covered (%), from the layout in front of you",
      does: "covered < 50",
      gives: "yes or no whether less than half the container is covered",
      needs: [],
      touches: [],
      shows: "a line under the result",
      check: Object.freeze({ input: Object.freeze({ covered: 40 }), expected: true }),
    }),
    Object.freeze({
      cardSchemaVersion: SCHEMA_VERSION,
      id: "nearly_full",
      kind: "check",
      title: "Nearly full",
      origin: "builtin",
      asks: "covered (%), from the layout in front of you",
      does: "covered >= 80",
      gives: "yes or no whether four fifths or more of the container is covered",
      needs: [],
      touches: [],
      shows: "a line under the result",
      check: Object.freeze({ input: Object.freeze({ covered: 85 }), expected: true }),
    }),
    Object.freeze({
      cardSchemaVersion: SCHEMA_VERSION,
      id: "text_size",
      kind: "setting",
      title: "Text size",
      origin: "builtin",
      asks: "chosen scale factor",
      does: "clamp between 0.8 and 1.6",
      gives: "the text size multiplier used on every screen",
      needs: [],
      touches: Object.freeze(["saved"]),
      shows: "a slider in Settings",
      defaults: Object.freeze({ scale: 1.0 }),
      check: Object.freeze({ input: Object.freeze({ scale: 2.0 }), expected: 1.6 }),
    }),
    Object.freeze({
      cardSchemaVersion: SCHEMA_VERSION,
      id: "less_movement",
      kind: "setting",
      title: "Less movement",
      origin: "builtin",
      asks: "motion preference boolean",
      does: "return true when reduced motion is requested",
      gives: "whether screens skip transitions and settle immediately",
      needs: [],
      touches: Object.freeze(["saved"]),
      shows: "a switch in Settings",
      defaults: Object.freeze({ calm: false }),
      check: Object.freeze({ input: Object.freeze({ calm: true }), expected: true }),
    }),
    Object.freeze({
      cardSchemaVersion: SCHEMA_VERSION,
      id: "count_points",
      kind: "audit",
      title: "Count points",
      origin: "builtin",
      asks: "placed units list",
      does: "count units independently from the solver",
      gives: "whole number of placed units",
      needs: [],
      touches: [],
      shows: "a row in Audit",
      check: Object.freeze({ input: Object.freeze({ units: Object.freeze([1, 2, 3]) }), expected: 3 }),
    }),
    Object.freeze({
      cardSchemaVersion: SCHEMA_VERSION,
      id: "whole_numbers",
      kind: "audit",
      title: "Whole numbers only",
      origin: "builtin",
      asks: "placed units list",
      does: "verify every unit count without rounding",
      gives: "whole number of verified units",
      needs: [],
      touches: [],
      shows: "a row in Audit",
      check: Object.freeze({ input: Object.freeze({ units: Object.freeze([1, 2, 3]) }), expected: 3 }),
    }),
    Object.freeze({
      cardSchemaVersion: SCHEMA_VERSION,
      id: "dark_look",
      kind: "look",
      title: "Dark",
      origin: "builtin",
      asks: "theme request",
      does: "select dark palette token set",
      gives: "dark look colors from faces/face.css",
      needs: [],
      touches: Object.freeze(["saved"]),
      shows: "a swatch in Look settings",
      check: Object.freeze({ input: Object.freeze({ look: "dark" }), expected: "dark" }),
    }),
    Object.freeze({
      cardSchemaVersion: SCHEMA_VERSION,
      id: "contrast_look",
      kind: "look",
      title: "High contrast",
      origin: "builtin",
      asks: "theme request",
      does: "select high-contrast palette token set",
      gives: "high-contrast look colors from faces/face.css",
      needs: [],
      touches: Object.freeze(["saved"]),
      shows: "a swatch in Look settings",
      check: Object.freeze({ input: Object.freeze({ look: "contrast" }), expected: "contrast" }),
    }),
  ]);

  return Object.freeze({
    SCHEMA_VERSION, PROMPT_VERSION, PROMPT_AUDITED_AT, HANDOFF_KIND, HANDOFF_SCHEMA_VERSION,
    KINDS, SIDES, ALLOWED_TOUCHES, EXAMPLES,
    namespaceId, looksLikeBuiltin, touchesDiff, problem, verifyCheck, openSides, combineHandoffChunks, registry, shared,
  });
})();
// ==== CARD END ====
