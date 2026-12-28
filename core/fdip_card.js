// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// The card shape, gate, shared registry and single execution door (U.39, U.44, Contract 72). Pure data and checks: never touches a page, DOM, or audio (principles 15 and 39).
// Used by: core/fdip_bar.js, core/fdip_floats.js, core/fdip_menu.js, core/fdip_audit.js, faces/home.html, fdip_host.py, tests/test_card_schema.py.

// ==== CARD BEGIN ====
const PLAYCED_CARD = (() => {
  "use strict";
  const SCHEMA_VERSION = 1;
  const KINDS = Object.freeze([
    "tool", "setting", "look", "sign", "floating_card", "audit",
    "container", "unit", "growth", "weight_view", "screen_type",
    "art_tool", "writer", "project", "check", "menu",
  ]);
  const SIDES = Object.freeze(["Read", "Adjust", "Audit", "Feedback"]);
  const ALLOWED_TOUCHES = Object.freeze([
    "files", "computer", "internet", "cards", "saved", "clipboard", "audio",
  ]);

  // Basic ASCII/digit confusable folding for the secondary impersonation warning.
  // Primary defense is always namespaceId() (builtin/ vs local/ vs plugin/<origin>/).
  const FOLD = Object.freeze({ "0": "o", "1": "l", "i": "l", "|": "l", "5": "s", "3": "e", "4": "a", "8": "b" });
  const foldName = text => String(text || "").toLowerCase().replace(/[^a-z0-9|]/g, "").split("").map(ch => FOLD[ch] || ch).join("");

  function slug(raw) {
    return String(raw || "").trim().toLowerCase().replace(/[^a-z0-9_-]+/g, "-").replace(/^-+|-+$/g, "") || "unknown";
  }

  function namespaceId(origin, id) {
    const cleanId = slug(id);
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
    if (Array.isArray(value)) return "[" + value.map(canonicalText).join(",") + "]";
    const keys = Object.keys(value).sort();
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

  // Read-only descriptor for the four sides of an open card (IDEAS 25.1).
  // Never wraps hot-loop steps; UI faces render these descriptors directly.
  function openSides(card, meta) {
    const m = meta || {};
    return Object.freeze({
      Read: { asks: card.asks || "", does: card.does || "", gives: card.gives || "" },
      Adjust: { values: card.defaults || {} },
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

    function resolve(idOrFqid) {
      if (entries.has(idOrFqid)) return entries.get(idOrFqid);
      const builtinKey = "builtin/" + slug(idOrFqid);
      if (entries.has(builtinKey)) return entries.get(builtinKey);
      const matches = [...entries.values()].filter(e => e.card.id === idOrFqid);
      return matches.length === 1 ? matches[0] : null;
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
      const prev = entries.get(fqid);
      if (prev) {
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
      return openSides(e.card, {
        hash: e.hash,
        hashKind,
        lastChange: e.lastChange,
        values: e.values,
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
      return [
        "Write one PlayCED card JSON object (cardSchemaVersion: " + SCHEMA_VERSION + ").",
        wish ? "Wish: " + wish : "",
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
      ].filter(line => line !== "").join("\n");
    }

    return Object.freeze({
      hashKind,
      register,
      get,
      list,
      run,
      rehearse,
      whatDependsOn,
      findSimilar,
      swapTest,
      open,
      verifyBuiltins,
      buildPrompt,
    });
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
    SCHEMA_VERSION, KINDS, SIDES, ALLOWED_TOUCHES, EXAMPLES,
    namespaceId, looksLikeBuiltin, touchesDiff, problem, verifyCheck, openSides, registry, shared,
  });
})();
// ==== CARD END ====
