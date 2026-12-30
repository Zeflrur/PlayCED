// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// A work: everything somebody wants to show, as parts that exist once. Texts, sheets, pictures, shapes, runs and files are tied with strings to the main
// idea in the middle. A web, a report, a sheet and a presentation are only four ways to look at the same parts. A number in a text is a string to the
// calculation: when that changes, the text says so and never changes behind your back. No screen here: trees of plain data come out. Contract 70.
// Uses: the engine (K) for formulas, core/fdip_table.js (T) for sheets. Used by: faces/reports.html.

// ==== WORK BEGIN ====
const PLAYCED_WORK = (function (K, T) {
  "use strict";
  const MOST = { parts: 120, strings: 400, steps: 120, text: 40000, seen: 400, picture: 12e6 }, plain = o => !!o && typeof o === "object" && !Array.isArray(o), isNum = v => typeof v === "number" && Number.isFinite(v), own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
  const KINDS = { text: "Text", sheet: "Sheet", picture: "Picture", shape: "Shape", run: "Layout", file: "File", show: "Presentation" }, FACES = ["web", "report", "sheet", "show"], GOAL = "goal";
  const FONTS = Object.freeze({
    serif: "Georgia,'Times New Roman',serif",
    sans: "system-ui,-apple-system,'Segoe UI',sans-serif",
    mono: "ui-monospace,SFMono-Regular,Menlo,monospace",
    display: "'Trebuchet MS','Segoe UI',system-ui,sans-serif",
    slab: "Rockwell,'Courier New',Georgia,serif",
  });
  const SIZES = Object.freeze({ small: "14px", normal: "16px", large: "19px" });
  const line = (v, n) => typeof v === "string" ? v.replace(/\s+/g, " ").trim().slice(0, n) : "", long = (v, n) => typeof v === "string" ? v.replace(/\r\n?/g, "\n").replace(/[\u0000-\u0009\u000b-\u001f]/g, " ").slice(0, n) : "", ident = v => typeof v === "string" && /^p[a-z0-9]{1,12}$/.test(v), image = v => typeof v === "string" && v.length <= MOST.picture && /^data:image\/(webp|png|jpeg);base64,[A-Za-z0-9+/=]+$/.test(v) ? v : "";

  // --- What a part holds, besides { id, what, name }. Only known fields get in, and nothing in them is ever run as code.
  const PARTS = {
    text: p => {
      const out = { text: long(p.text, MOST.text), by: p.by === "rule" ? "rule" : "you", rule: typeof p.rule === "string" && own(WRITERS, p.rule) ? p.rule : "" };
      if (typeof p.font === "string" && own(FONTS, p.font)) out.font = p.font;
      if (isNum(p.kerning) && p.kerning !== 0) out.kerning = Math.max(-2, Math.min(8, Math.round(p.kerning * 10) / 10));
      return out;
    },
    sheet: p => ({ table: T.read(p.table), shows: ["both", "chart", "table"].includes(p.shows) ? p.shows : "both", says: line(p.says, 600) }),
    picture: p => ({ image: image(p.image), edit: plain(p.edit) ? JSON.parse(JSON.stringify(p.edit)) : null, made: image(p.made), says: line(p.says, 600), by: line(p.by, 120), license: line(p.license, 80), artId: line(p.artId, 80), artHash: line(p.artHash, 80) }),
    shape: p => ({ thing: plain(p.thing) && JSON.stringify(p.thing).length < 400000 ? JSON.parse(JSON.stringify(p.thing)) : null, made: image(p.made), says: line(p.says, 600) }),
    run: p => ({ file: line(p.file, 300), made: image(p.made), says: line(p.says, 600), facts: factsOf(p.facts) }),
    file: p => ({ file: line(p.file, 300), says: line(p.says, 600) }),
    show: () => ({})
  };
  function factsOf(f) { f = plain(f) ? f : {}; const n = k => isNum(f[k]) ? f[k] : null; return { units: n("units"), fillers: n("fillers"), covered: n("covered"), container: line(f.container, 300), way: line(f.way, 300), audit: line(f.audit, 300), print: line(f.print, 80), at: line(f.at, 40) }; }
  function readPart(raw) { if (!plain(raw) || !ident(raw.id) || !own(PARTS, raw.what)) return null; return Object.assign({ id: raw.id, what: raw.what, name: line(raw.name, 100) || KINDS[raw.what] }, PARTS[raw.what](raw)); }
  // A whole work, or null when it is none. { kind, schemaVersion, id, name, as, goal, since, at, by, paper, font, textSize, parts, strings, places, order, steps, way, seen }.
  function read(raw) {
    let r = raw; if (typeof r === "string") try { r = JSON.parse(r); } catch (e) { return null; } if (!plain(r) || r.kind !== "playced.work" || r.schemaVersion !== 1) return null;
    const ids = new Set([GOAL]), parts = (Array.isArray(r.parts) ? r.parts : []).slice(0, MOST.parts).map(readPart).filter(p => p && !ids.has(p.id) && ids.add(p.id)), has = id => ids.has(id), list = (l, n) => (Array.isArray(l) ? l : []).slice(0, n), seenPair = new Set();
    const strings = list(r.strings, MOST.strings).filter(s => plain(s) && has(s.a) && has(s.b) && s.a !== s.b).map(s => ({ a: s.a, b: s.b, says: line(s.says, 80) })).filter(s => { const k = [s.a, s.b].sort().join(); return !seenPair.has(k) && seenPair.add(k); });
    const places = {}; if (plain(r.places)) Object.entries(r.places).forEach(([id, p]) => { if (has(id) && id !== GOAL && Array.isArray(p) && p.length === 2 && p.every(v => isNum(v) && Math.abs(v) < 1000)) places[id] = [+p[0].toFixed(4), +p[1].toFixed(4)]; });
    const seen = {}; if (plain(r.seen)) Object.entries(r.seen).slice(0, MOST.seen).forEach(([k, v]) => { if (k !== "__proto__" && k.length <= 300 && isNum(v)) seen[k] = v; });
    const out = { kind: "playced.work", schemaVersion: 1, id: /^[a-z0-9]{4,20}$/.test(r.id || "") ? r.id : fresh(), name: line(r.name, 100) || "Work", as: FACES.includes(r.as) ? r.as : "web", goal: line(r.goal, 400), since: isNum(r.since) ? r.since : Date.now(), at: isNum(r.at) ? r.at : Date.now(), by: line(r.by, 120), paper: r.paper === "letter" ? "letter" : "a4", parts, strings, places,
      order: list(r.order, MOST.parts).filter((id, i, all) => id !== GOAL && has(id) && all.indexOf(id) === i), steps: list(r.steps, MOST.steps).filter(plain).map(s => ({ at: list(s.at, 40).filter((id, i, all) => has(id) && all.indexOf(id) === i), title: line(s.title, 200), says: long(s.says, 4000) })), way: r.way === "slides" ? "slides" : "web", seen };
    if (typeof r.font === "string" && own(FONTS, r.font)) out.font = r.font;
    if (typeof r.textSize === "string" && own(SIZES, r.textSize)) out.textSize = r.textSize;
    return out;
  }
  const fresh = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6), blank = (name, as) => read({ kind: "playced.work", schemaVersion: 1, name, as });

  // --- Changes. Each gives a new work and leaves the old one as it was, so one step back is only the work of before.
  const part = (w, id) => w.parts.find(p => p.id === id) || null, nameOf = (w, id) => id === GOAL ? w.goal || "The main idea" : (part(w, id) || { name: "?" }).name;
  function add(w, raw, o = {}) {      // o: { to: tie it to this one, says, report: false to leave it out of the report }. Gives { work, id } or { message }
    if (w.parts.length >= MOST.parts) return { message: "A work holds " + MOST.parts + " parts. Take one out first." }; let n = w.parts.length + 1; while (part(w, "p" + n)) n++; const p = readPart(Object.assign({}, raw, { id: "p" + n })); if (!p) return { message: "This cannot be a part." };
    p.name = freeName(w, p.name); const next = Object.assign({}, w, { parts: w.parts.concat(p), strings: o.to && (o.to === GOAL || part(w, o.to)) ? w.strings.concat({ a: o.to, b: p.id, says: line(o.says, 80) }) : w.strings, order: o.report === false || p.what === "show" ? w.order : w.order.concat(p.id) }); return { work: settle(next), id: p.id };
  }
  const freeName = (w, name, but) => { let out = name; for (let n = 2; w.parts.some(p => p.id !== but && p.name.toLowerCase() === out.toLowerCase()); n++) out = name + " " + n; return out; };
  function set(w, id, change) { const was = part(w, id); if (!was) return w; const p = readPart(Object.assign({}, was, change, { id, what: was.what })); p.name = freeName(w, p.name, id); return settle(follow(w, Object.assign({}, w, { parts: w.parts.map(x => x.id === id ? p : x) }))); }
  function drop(w, id) { const places = Object.assign({}, w.places); delete places[id]; return Object.assign({}, w, { parts: w.parts.filter(p => p.id !== id), strings: w.strings.filter(s => s.a !== id && s.b !== id), order: w.order.filter(x => x !== id), places, steps: w.steps.map(s => Object.assign({}, s, { at: s.at.filter(x => x !== id) })) }); }
  const tied = (w, a, b) => w.strings.find(s => s.a === a && s.b === b || s.a === b && s.b === a), tie = (w, a, b, says) => { if (a === b || !(a === GOAL || part(w, a)) || !(b === GOAL || part(w, b))) return w; const had = tied(w, a, b), s = { a, b, says: line(says, 80) }; return Object.assign({}, w, { strings: had ? w.strings.map(x => x === had ? Object.assign({}, had, { says: s.says }) : x) : w.strings.concat(s) }); }, untie = (w, a, b) => Object.assign({}, w, { strings: w.strings.filter(s => s !== tied(w, a, b)) });
  function move(w, key, id, by) { const l = w[key].slice(), i = l.indexOf(id), j = i + by; if (i < 0 || j < 0 || j >= l.length) return w; l.splice(j, 0, l.splice(i, 1)[0]); return Object.assign({}, w, { [key]: l }); }

  // --- Numbers that a text may point at: from the sheets and the layouts. id stays the same when something gets another name.
  const worked = new WeakMap(), numCache = new WeakMap(), sheetOf = p => { if (!worked.has(p.table)) worked.set(p.table, T.work(p.table)); return worked.get(p.table); };
  function numbers(w) {
    if (w && typeof w === "object" && numCache.has(w)) return numCache.get(w);
    const out = [], ways = Object.keys(T.TOTALS); w.parts.forEach(p => {
      if (p.what === "sheet") { const s = sheetOf(p); p.table.columns.forEach((c, i) => { if (s.totals[i] && s.totals[i].count) { const five = T.numbers(p.name, { columns: [c] }, { totals: [s.totals[i]] }); five.forEach((n, k) => out.push(Object.assign({ id: p.id + ":" + c.id + ":" + ways[k], part: p.id }, n))); } }); }
      if (p.what === "run") [["units", "units", "", 0], ["covered", "covered", "%", 2], ["fillers", "small fillers", "", 0]].forEach(([k, word, unit, places]) => { if (p.facts[k] !== null) out.push({ id: p.id + "::" + k, part: p.id, key: (p.name + " " + word).replace(/[{}]/g, ""), value: p.facts[k], unit, places }); });
    }); if (w && typeof w === "object") numCache.set(w, out); return out;
  }
  const TOKEN = /\{([^{}\n]{1,300})\}/g, used = w => { const out = new Set(); w.parts.forEach(p => { if (p.what === "text") for (const m of p.text.matchAll(TOKEN)) out.add(m[1].trim()); }); return out; };
  // After a change: a number that is new in a text is taken as it is now, and one that no text uses is forgotten.
  function settle(w) { const all = new Map(numbers(w).map(n => [n.key, n])), seen = {}; used(w).forEach(k => { if (own(w.seen, k)) seen[k] = w.seen[k]; else if (all.has(k)) seen[k] = all.get(k).value; }); return Object.assign({}, w, { seen }); }
  // When a sheet or a column got another name, the texts that point at its numbers go along.
  function follow(before, after) {
    const now = new Map(numbers(after).map(n => [n.id, n.key])), other = new Map(); numbers(before).forEach(n => { const k = now.get(n.id); if (k && k !== n.key) other.set(n.key, k); }); if (!other.size) return after; const seen = {}; Object.entries(after.seen).forEach(([k, v]) => { seen[other.get(k) || k] = v; });
    return Object.assign({}, after, { seen, parts: after.parts.map(p => p.what === "text" ? Object.assign({}, p, { text: p.text.replace(TOKEN, (m, k) => other.has(k.trim()) ? "{" + other.get(k.trim()) + "}" : m) }) : p) });
  }
  const differs = (a, b) => a === null || b === null ? a !== b : Math.abs(a - b) > 1e-9 * Math.max(1e-300, Math.abs(a), Math.abs(b));
  // The numbers whose calculation has changed since somebody took them: [{ key, was, now, unit, places }]. now is null when it is gone.
  function stale(w) { const all = new Map(numbers(w).map(n => [n.key, n])); return Object.entries(w.seen).filter(([k, v]) => !all.has(k) || differs(v, all.get(k).value)).map(([key, was]) => { const n = all.get(key); return { key, was, now: n ? n.value : null, unit: n ? n.unit : "", places: n ? n.places : null }; }); }
  const accept = (w, key) => { const n = numbers(w).find(x => x.key === key), seen = Object.assign({}, w.seen); if (n) seen[key] = n.value; return Object.assign({}, w, { seen }); };
  const shown = (v, n) => T.show(v, n) + (n && n.unit ? (n.unit === "%" ? "%" : "\u00a0" + n.unit) : "");

  // --- Texts that write themselves, by plain rules and from what is there. Whoever changes one has written it. ctx: { log: { runs } } from the page.
  const list = l => l.map(x => "- " + x).join("\n"), dot = s => /[.!?]$/.test(s) ? s : s + ".", quote = s => "\"" + s + "\"", sheets = w => w.parts.filter(p => p.what === "sheet"), runs = w => w.parts.filter(p => p.what === "run"), token = (...a) => "{" + a.join(" ").replace(/[{}]/g, "").replace(/\s+/g, " ").trim() + "}";
  const headline = p => { const s = sheetOf(p), i = p.table.columns.findIndex((c, k) => c.total && s.totals[k] && s.totals[k].count); return i >= 0 ? i : p.table.columns.map((c, k) => c.formula && s.totals[k] && s.totals[k].count ? k : -1).filter(k => k >= 0).pop(); };
  const WRITERS = {
    summary: { name: "Summary", says: "What was asked and what came out", write: w => { const out = [w.goal ? "The question: " + dot(w.goal) : ""]; sheets(w).forEach(p => { const i = headline(p), s = sheetOf(p); if (i === undefined) return; const c = p.table.columns[i], how = c.total || "sum"; out.push(quote(p.name) + " has " + s.rows + (s.rows === 1 ? " row" : " rows") + ". " + ({ sum: "Together, ", mean: "On average, ", min: "The lowest ", max: "The highest ", count: "Filled in: " })[how] + (how === "count" ? "" : c.name + " is ") + token(p.name, c.name, T.TOTALS[how]) + "."); }); runs(w).forEach(p => { if (p.facts.units !== null) out.push(quote(p.name) + " holds " + token(p.name, "units") + " units" + (p.facts.container ? " in a " + p.facts.container : "") + (p.facts.covered !== null ? " and covers " + token(p.name, "covered") + " of it" : "") + "."); }); return out.filter(Boolean).join("\n\n"); } },
    how: { name: "How it was done", says: "The formulas and the ways that were used", write: w => { const out = []; sheets(w).forEach(p => { const f = p.table.columns.filter(c => c.formula); if (f.length) out.push("In " + quote(p.name) + ":\n" + list(f.map(c => c.name + " = " + c.formula))); }); runs(w).forEach(p => out.push(quote(p.name) + ": " + dot(p.facts.way || "the way is in its file") + (p.facts.audit ? " " + dot(p.facts.audit) : ""))); return out.join("\n\n") || "Nothing here is worked out yet."; } },
    ties: { name: "What belongs together", says: "Every string that has words, as a sentence", write: w => { const l = w.strings.filter(s => s.says).map(s => sentence(w, s)); return l.length ? list(l) : "No string has words yet."; } },
    open: { name: "What is still open", says: "Everything that waits for a look", write: (w, ctx) => { const l = checks(w, ctx).filter(c => c.id !== "rule").map(c => c.says); return l.length ? list(l) : "Nothing that PlayCED can see."; } },
    left: { name: "What was left out", says: "So that nobody thinks the best was picked in silence", write: (w, ctx) => { const out = w.parts.filter(p => p.what !== "show" && !w.order.includes(p.id)).map(p => p.name), n = ctx && ctx.log && isNum(ctx.log.runs) ? ctx.log.runs : null, here = runs(w).filter(p => w.order.includes(p.id)).length, t = []; if (n !== null) t.push("Since this work began, PlayCED audited " + n + (n === 1 ? " result" : " results") + ". This report shows " + here + "."); if (out.length) t.push("In the web, but not in this report:\n" + list(out)); return t.join("\n\n") || "Every part of this work is in the report."; } },
    sources: { name: "Sources", says: "The files behind it, so that somebody else can do it again", write: (w, ctx) => { const l = w.parts.filter(p => (p.what === "run" || p.what === "file") && p.file).map(p => p.name + ": " + p.file + (p.facts && p.facts.print ? ", fingerprint " + p.facts.print.slice(0, 16) : "")); w.parts.filter(p => p.what === "picture" && (p.by || p.license)).forEach(p => l.push(p.name + ": " + [p.by && "by " + p.by, p.license].filter(Boolean).join(", "))); return (l.length ? list(l) + "\n\n" : "") + "Made with PlayCED" + (ctx && ctx.version ? " " + ctx.version : "") + ". The file of this work holds every part, and PlayCED opens it."; } }
  };
  const sentence = (w, s) => dot(nameOf(w, s.a).replace(/[.!?]+$/, "") + " " + s.says + " " + nameOf(w, s.b));
  const write = (w, rule, ctx) => own(WRITERS, rule) ? WRITERS[rule].write(w, ctx || {}) : "";
  // Texts that still belong to a rule are written anew from what is there now.
  const rewrite = (w, ctx) => { let next = w; w.parts.forEach(p => { if (p.what === "text" && p.by === "rule" && p.rule) { const text = write(next, p.rule, ctx); if (text !== p.text) next = Object.assign({}, next, { parts: next.parts.map(x => x.id === p.id ? Object.assign({}, x, { text }) : x) }); } }); return next === w ? w : settle(next); };
  // How many words a person wrote and how many a rule: { you, rule }.
  function hands(w) { const n = t => (t.match(/\S+/g) || []).length, of = by => w.parts.filter(p => p.what === "text" && p.by === by && w.order.includes(p.id)).reduce((s, p) => s + n(p.text), 0); return { you: of("you"), rule: of("rule") }; }

  // --- What deserves a look before anybody else sees it: [{ id, says, part }]. It asks and warns, it never stands in the way. ctx.audits: part id -> the answer of T.audit.
  function checks(w, ctx) {
    const out = [], say = (id, says, p) => out.push({ id, says, part: p || "" }), near = new Set(w.strings.flatMap(s => [s.a, s.b]));
    if (!w.goal) say("goal", "The main idea in the middle has no words yet.", GOAL); stale(w).forEach(s => { const p = w.parts.find(x => x.what === "text" && x.text.includes("{" + s.key + "}")); say("stale", (p ? quote(p.name) + " still says " : "A text still says ") + shown(s.was, s) + " for " + s.key + (s.now === null ? ", and that number is gone." : ". It is " + shown(s.now, s) + " now."), p && p.id); });
    w.parts.forEach(p => {
      if (p.what === "sheet") { const s = sheetOf(p); s.problems.slice(0, 5).forEach(x => say("problem", quote(p.name) + ", " + p.table.columns[x.column].name + (x.row >= 0 ? ", row " + (x.row + 1) : "") + ": " + x.message, p.id)); T.odd(p.table, s).slice(0, 5).forEach(x => say("odd", quote(p.name) + ", " + p.table.columns[x.column].name + ", row " + (x.row + 1) + ": " + x.message, p.id)); s.own.forEach(([r, i]) => { const c = p.table.rows[r][p.table.columns[i].id]; if (!c.why) say("own", quote(p.name) + ", " + p.table.columns[i].name + ", row " + (r + 1) + " has a number of its own, without a reason.", p.id); }); const a = ctx && ctx.audits && ctx.audits[p.id]; if (a && a.wrong.length) say("audit", quote(p.name) + ": " + a.says, p.id); }
      if (p.what === "text" && !p.text.trim()) say("empty", quote(p.name) + " is empty.", p.id); if (p.what === "text" && p.by === "rule" && p.text.trim() && w.order.includes(p.id)) say("rule", quote(p.name) + " was written by a rule. Read it once.", p.id); if ((p.what === "picture" || p.what === "shape") && !p.says) say("words", quote(p.name) + " has no words for people who do not see it.", p.id); if (p.what === "picture" && p.artId && ctx && ctx.artHashes && own(ctx.artHashes, p.artId) && ctx.artHashes[p.artId] && ctx.artHashes[p.artId] !== p.artHash) say("art_stale", quote(p.name) + " has a newer version in Art Studio.", p.id); if (p.what === "picture" && p.artId && (!p.by || !p.license)) say("credit", quote(p.name) + " has no author or license yet.", p.id); if (p.what === "run" && /disagree|wrong/i.test(p.facts.audit)) say("audit", quote(p.name) + ": " + p.facts.audit, p.id); if (!near.has(p.id)) say("loose", quote(p.name) + " is tied to nothing.", p.id);
    }); w.strings.filter(s => !s.says).slice(0, 8).forEach(s => say("string", "The string between " + quote(nameOf(w, s.a)) + " and " + quote(nameOf(w, s.b)) + " has no words. How do they belong together?", s.b)); return out;
  }

  // --- A text as a tree. Empty lines part paragraphs, "- " makes a list, "## " a heading, **two stars** make it strong. Numbers in { } are filled in.
  function inline(text, look) {
    const out = [], push = s => { if (s) out.push(s); }; let at = 0; const re = /\*\*([^*\n]+)\*\*|\{([^{}\n]{1,300})\}|(https?:\/\/[^\s<>"{}]+[^\s<>"{}.,;:!?)\]])/g; for (const m of text.matchAll(re)) { const put = m[1] ? ["strong", {}, ...inline(m[1], look)] : m[3] ? ["a", { href: m[3], rel: "noopener", target: "_blank" }, m[3]] : look(m[2].trim()); if (!put) continue; push(text.slice(at, m.index)); out.push(put); at = m.index + m[0].length; } push(text.slice(at)); return out;
  }
  function prose(w, text) {
    const all = new Map(numbers(w).map(n => [n.key, n])), look = key => { const n = all.get(key); if (!n && !own(w.seen, key)) return null; const was = own(w.seen, key) ? w.seen[key] : n.value, old = !n || differs(was, n.value); return ["span", { class: old ? "num old" : "num", "data-key": key, title: old ? n ? "The calculation says " + shown(n.value, n) + " now" : "The calculation is gone" : key }, shown(was, n), ...(old && n ? [["i", {}, " (now " + shown(n.value, n) + ")"]] : old ? [["i", {}, " (its calculation is gone)"]] : [])]; };
    return text.split(/\n{2,}/).map(b => b.replace(/^\n+|\s+$/g, "")).filter(Boolean).flatMap(b => { const out = []; let items = null, lines = null; b.split("\n").forEach(l => { const m = /^\s*- (.*)$/.exec(l), h = /^## (.*)$/.exec(l); if (m) { lines = null; if (!items) out.push(items = ["ul", {}]); items.push(["li", {}, ...inline(m[1], look)]); } else if (h) { items = lines = null; out.push(["h3", {}, ...inline(h[1], look)]); } else { items = null; if (lines) lines.push(["br", {}], ...inline(l, look)); else out.push(lines = ["p", {}, ...inline(l, look)]); } }); return out; });
  }
  const tableTree = (p, most) => {
    const s = sheetOf(p), t = p.table, rows = s.values.slice(0, most || s.values.length), ownAt = new Map(s.own.map(([r, i]) => [r + ":" + i, t.rows[r][t.columns[i].id].why])), notes = []; const mark = (r, i) => { if (!ownAt.has(r + ":" + i)) return []; notes.push(t.columns[i].name + " of row " + (r + 1) + " is a number of its own" + (ownAt.get(r + ":" + i) ? ": " + ownAt.get(r + ":" + i) : ", without a reason")); return [["sup", {}, String(notes.length)]]; };
    const body = rows.map((row, r) => ["tr", {}, ...row.map((v, i) => ["td", { class: isNum(v) ? "n" : "" }, isNum(v) ? T.show(v, t.columns[i]) : T.short(v), ...mark(r, i)])]), foot = t.columns.some(c => c.total) ? [["tfoot", {}, ["tr", {}, ...t.columns.map((c, i) => { const v = c.total && s.totals[i] ? s.totals[i][c.total] : null; return ["td", { class: "n" }, ...(v === null ? [""] : [["small", {}, T.TOTALS[c.total] + " "], T.show(v, c.total === "count" ? null : c)])]; })]]] : [];
    return [["table", {}, ["thead", {}, ["tr", {}, ...t.columns.map((c, i) => ["th", { class: s.totals[i] && s.totals[i].count ? "n" : "", scope: "col" }, c.name, ...(c.unit ? [["small", {}, " " + c.unit]] : [])])]], ["tbody", {}, ...body], ...foot]].concat(rows.length < s.values.length ? [["p", { class: "note" }, "The first " + rows.length + " of " + s.values.length + " rows."]] : [], notes.length ? [["ol", { class: "note" }, ...notes.map(n => ["li", {}, n])]] : [], t.columns.some(c => c.formula) ? [["p", { class: "note" }, t.columns.filter(c => c.formula).map(c => c.name + " = " + c.formula).join("; ")]] : []);
  };
  const figure = (src, says, cls) => src ? [["figure", {}, ["img", { src, alt: says, class: cls || undefined }], ...(says ? [["figcaption", {}, says]] : [])]] : [["p", { class: "note" }, says || "No picture."]];
  // One part as a tree. o: { rows: most rows of a sheet }.
  function content(w, p, o = {}) {
    if (p.what === "text") {
      const blocks = prose(w, p.text);
      const styleParts = [];
      if (p.font && own(FONTS, p.font)) styleParts.push("font-family:" + FONTS[p.font]);
      if (isNum(p.kerning) && p.kerning !== 0) styleParts.push("letter-spacing:" + p.kerning + "px");
      return styleParts.length ? [["div", { style: styleParts.join(";") }, ...blocks]] : blocks;
    }
    if (p.what === "sheet") { const c = p.shows !== "table" ? T.chart(p.table, sheetOf(p), 640) : null; return (p.says ? [["p", {}, p.says]] : []).concat(c ? [c] : [], p.shows !== "chart" || !c ? tableTree(p, o.rows) : []); }
    if (p.what === "picture") return figure(p.made || p.image, p.says); if (p.what === "shape") return figure(p.made, p.says, "shape"); if (p.what === "file") return [["p", {}, ...(p.says ? [p.says, ["br", {}]] : []), ["span", { class: "note" }, "File: " + p.file]]]; if (p.what !== "run") return [];
    const f = p.facts, rows = [["Units", f.units === null ? "" : T.show(f.units)], ["Small fillers", f.fillers ? T.show(f.fillers) : ""], ["Covered", f.covered === null ? "" : shown(f.covered, { places: 2, unit: "%" })], ["Container", f.container], ["Way", f.way], ["Audit", f.audit]].filter(r => r[1]); return figure(p.made, p.says).concat([["table", { class: "facts" }, ["tbody", {}, ...rows.map(([a, b]) => ["tr", {}, ["th", { scope: "row" }, a], ["td", {}, b]])]]]);
  }
  // A few words for a bubble of the web or the card of a part.
  function brief(w, p) { if (p.what === "text") { const all = p.text.includes("{") ? new Map(numbers(w).map(n => [n.key, n])) : null; return p.text.replace(TOKEN, (m, k) => own(w.seen, k.trim()) ? shown(w.seen[k.trim()], all.get(k.trim())) : m).replace(/\*\*|^## |^- /gm, "").replace(/\s+/g, " ").trim().slice(0, 90) || "Empty"; } if (p.what === "sheet") { const s = sheetOf(p), i = headline(p); return i === undefined ? s.rows + (s.rows === 1 ? " row" : " rows") : p.table.columns[i].name + ": " + shown(s.totals[i][p.table.columns[i].total || "sum"], p.table.columns[i]); } if (p.what === "run") return p.facts.units === null ? "" : p.facts.units + " units"; if (p.what === "show") return w.steps.length + (w.steps.length === 1 ? " step" : " steps"); return p.says || ""; }

  // --- The web. Lengths are in widths of an ordinary bubble; the main idea lies at 0, 0 and is larger.
  const WIDE = { [GOAL]: 1.35 }, wide = id => WIDE[id] || 1, apart = (a, b) => (wide(a) + wide(b)) / 2 + 0.25, STEP = 1.95;      // STEP: from one bubble to the next one on its string, with room for its words
  function neighbours(w) { const n = new Map([[GOAL, []]].concat(w.parts.map(p => [p.id, []]))); w.strings.forEach(s => { n.get(s.a).push(s.b); n.get(s.b).push(s.a); }); return n; }
  // Where every bubble stands: { id: [x, y] }. What somebody put somewhere stays there; the others find room around what they are tied to. anew: all of them.
  function arrange(w, anew) {
    const at = { [GOAL]: [0, 0] }, near = neighbours(w), fixed = new Set([GOAL]); if (!anew) Object.entries(w.places).forEach(([id, p]) => { at[id] = p.slice(); fixed.add(id); });
    const loose = w.parts.map(p => p.id).filter(id => !at[id]); if (!loose.length) return at;
    if (loose.length === w.parts.length) {      // nothing stands yet: a tree around the middle, each branch as wide as it has ends
      const kids = new Map(), seen = new Set([GOAL]), todo = [GOAL]; while (todo.length) { const id = todo.shift(), k = near.get(id).filter(x => !seen.has(x)); k.forEach(x => seen.add(x)); kids.set(id, k); todo.push(...k); } const ends = id => Math.max(1, kids.get(id).reduce((s, k) => s + ends(k), 0)), all = ends(GOAL);
      const deep = id => 1 + Math.max(0, ...kids.get(id).map(deep)), step = Math.max(STEP, all * 1.3 / (2 * Math.PI) / Math.max(1, deep(GOAL) - 1)); (function lay(id, from, to, d) { let a = from; const e = ends(id); kids.get(id).forEach(k => { const b = a + (to - from) * ends(k) / e, m = (a + b) / 2; at[k] = [d * step * Math.cos(m), d * step * Math.sin(m) * 0.86]; lay(k, a, b, d + 1); a = b; }); })(GOAL, -Math.PI / 2 - Math.PI / Math.max(1, kids.get(GOAL).length), 1.5 * Math.PI - Math.PI / Math.max(1, kids.get(GOAL).length), 1);
      const alone = loose.filter(id => !at[id]), low = Math.max(0.8, ...Object.values(at).map(p => p[1])); alone.forEach((id, i) => { at[id] = [(i % 6 - (Math.min(6, alone.length) - 1) / 2) * 1.25, low + 1.4 + Math.floor(i / 6) * 1.25]; });
    } else loose.forEach(id => { const to = near.get(id).filter(x => at[x]), home = to.length ? at[to[0]] : [0, Math.max(...Object.values(at).map(p => p[1])) + 0.4], out = to.length && to[0] !== GOAL ? Math.atan2(home[1], home[0]) : null; let best = null; for (let ring = STEP; !best && ring < 14; ring += 0.35) for (let k = 0; k < 36; k++) { const a = k * Math.PI / 18, p = [home[0] + ring * Math.cos(a), home[1] + ring * Math.sin(a)]; if (Object.entries(at).some(([o, q]) => Math.hypot(p[0] - q[0], p[1] - q[1]) < apart(id, o))) continue; const cost = (out === null ? 0 : Math.abs(Math.atan2(Math.sin(a - out), Math.cos(a - out)))) + 0.05 * Math.hypot(...p) + 0.001 * k; if (!best || cost < best[0]) best = [cost, p]; } at[id] = best ? best[1] : [0, 3]; });
    const ids = Object.keys(at); for (let i = 0; i < 200; i++) { let pushed = false; ids.forEach((a, x) => ids.slice(0, x).forEach(b => { const dx = at[a][0] - at[b][0], dy = at[a][1] - at[b][1], l = Math.hypot(dx, dy), lack = apart(a, b) - l; if (lack <= 1e-3) return; const ux = l > 1e-9 ? dx / l : Math.cos(x), uy = l > 1e-9 ? dy / l : Math.sin(x), fa = fixed.has(a), fb = fixed.has(b); if (fa && fb) return; pushed = true; const s = fa || fb ? 1 : 0.5; if (!fa) { at[a][0] += ux * lack * s; at[a][1] += uy * lack * s; } if (!fb) { at[b][0] -= ux * lack * s; at[b][1] -= uy * lack * s; } })); if (!pushed) break; } return at;
  }
  // A string from edge to edge, a little bent like a real one: { d: the path, mid: [x, y] where its words stand }.
  function string(at, a, b) { const p = at[a], q = at[b], l = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, u = [(q[0] - p[0]) / l, (q[1] - p[1]) / l], from = [p[0] + u[0] * wide(a) / 2, p[1] + u[1] * wide(a) / 2], to = [q[0] - u[0] * wide(b) / 2, q[1] - u[1] * wide(b) / 2], sag = Math.min(0.14, 0.05 * l) * (u[0] >= 0 ? 1 : -1), c = [(from[0] + to[0]) / 2 - u[1] * sag * 2, (from[1] + to[1]) / 2 + u[0] * sag * 2], f = v => v.toFixed(4); return { d: "M" + f(from[0]) + " " + f(from[1]) + "Q" + f(c[0]) + " " + f(c[1]) + " " + f(to[0]) + " " + f(to[1]), mid: [(from[0] + 2 * c[0] + to[0]) / 4, (from[1] + 2 * c[1] + to[1]) / 4] }; }
  // The box around some bubbles, or around all: { x, y, w, h }.
  function boxOf(at, ids) { const l = (ids && ids.length ? ids.filter(id => at[id]) : Object.keys(at)), all = l.length ? l : Object.keys(at), lo = k => Math.min(...all.map(id => at[id][k] - wide(id) / 2)), hi = k => Math.max(...all.map(id => at[id][k] + wide(id) / 2)); return { x: lo(0), y: lo(1), w: hi(0) - lo(0), h: hi(1) - lo(1) }; }

  // --- Steps for a presentation, as a proposal: the whole, then each branch with what hangs on it, then the whole again.
  function propose(w) {
    const near = neighbours(w), inner = near.get(GOAL), of = id => near.get(id).filter(x => x !== GOAL && !inner.includes(x)), text = id => { const p = part(w, id), s = tied(w, GOAL, id); return s && s.says ? sentence(w, s) : p ? brief(w, p) : ""; };
    const mid = inner.filter(id => part(w, id).what !== "show").map(id => ({ at: [id].concat(of(id)).slice(0, 5), title: nameOf(w, id), says: text(id) })), seen = new Set(mid.flatMap(s => s.at)), rest = w.parts.filter(p => p.what !== "show" && !seen.has(p.id)).map(p => ({ at: [p.id], title: p.name, says: brief(w, p) })); return [{ at: [], title: w.goal || w.name, says: "" }].concat(mid, rest, mid.length + rest.length > 1 ? [{ at: [], title: w.goal || w.name, says: "What to take home." }] : []).slice(0, MOST.steps);
  }

  // --- Out of PlayCED: one file that needs nothing else. A tree becomes text here and only here, so nothing somebody wrote can become code.
  const esc = s => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"), VOID = ["br", "img", "circle", "line", "rect", "path", "polyline", "polygon"];
  function html(tree) { if (typeof tree === "string") return esc(tree); const [tag, attrs, ...kids] = tree, at = Object.entries(attrs || {}).filter(([k, v]) => v !== undefined && v !== "" && k !== "data-tip" && !(k === "href" && !/^https?:/.test(v))).map(([k, v]) => " " + k + "=\"" + esc(v) + "\"").join(""); return "<" + tag + at + ">" + (VOID.includes(tag) ? /^(br|img)$/.test(tag) ? "" : "</" + tag + ">" : kids.map(html).join("") + "</" + tag + ">"); }
  const STYLE = "*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 Georgia,'Times New Roman',serif}main{max-width:46rem;margin:0 auto;padding:3rem 1.4rem 4rem;background:var(--card)}h1,h2,h3,table,figcaption,.note,nav,.map{font-family:system-ui,sans-serif}h1{font-size:2rem;line-height:1.2;margin:0 0 .4rem}h2{font-size:1.25rem;margin:2.2rem 0 .5rem}h3{font-size:1.05rem;margin:1.4rem 0 .3rem}p{margin:.6rem 0}.lead{color:var(--soft);margin:0 0 1.6rem;font-family:system-ui,sans-serif;font-size:.95rem}table{border-collapse:collapse;width:100%;margin:1rem 0;font-size:.88rem;font-variant-numeric:tabular-nums}th,td{padding:.35rem .6rem;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}th{color:var(--soft);font-weight:600}.n{text-align:right}tfoot td{border-top:2px solid var(--edge);border-bottom:0;font-weight:600}small{color:var(--soft);font-weight:400}.note{color:var(--soft);font-size:.82rem}figure{margin:1.2rem 0}img,svg{max-width:100%;height:auto;display:block}img{margin:0 auto}img.shape{max-height:15rem}figcaption{color:var(--soft);font-size:.88rem;margin-top:.4rem}.num.old{background:var(--warn-ground);color:var(--warn-ink)}a{color:var(--sky)}section{break-inside:auto}h2,h3{break-after:avoid}figure,table,svg{break-inside:avoid}footer{margin-top:3rem;border-top:1px solid var(--line);padding-top:.8rem}@media print{body,main{background:none}main{max-width:none;padding:0}}";
  const fontCss = w => {
    const f = w && own(FONTS, w.font) ? FONTS[w.font] : "";
    const sz = w && own(SIZES, w.textSize) ? SIZES[w.textSize] : "";
    return (f || sz) ? "body{" + (f ? "font-family:" + f + ";" : "") + (sz ? "font-size:" + sz + ";" : "") + "}" : "";
  };
  const END = tag => "<" + "/" + tag + ">";      // written in pieces: this code stands inside a page itself, whose server looks for its own ends
  const wrap = (title, colors, style, body) => "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"UTF-8\">\n<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n<title>" + esc(title) + "</title>\n<style>:root{" + Object.entries(colors).map(([k, v]) => "--" + k + ":" + v).join(";") + "}" + style + "</style>\n" + END("head") + "\n<body>\n" + body + "\n" + END("body") + "\n</html>\n";
  const day = t => { const d = new Date(t), two = n => String(n).padStart(2, "0"); return d.getFullYear() + "-" + two(d.getMonth() + 1) + "-" + two(d.getDate()); }, madeBy = (w, ctx) => { const h = hands(w); return "Made with PlayCED" + (ctx && ctx.version ? " " + ctx.version : "") + ", " + day(w.at) + "." + (h.rule ? " " + Math.round(100 * h.you / Math.max(1, h.you + h.rule)) + "% of the words were written by a person, the others by plain rules from the parts." : ""); };
  function reportTree(w, ctx) { return [["h1", {}, w.name], ["p", { class: "lead" }, [w.goal, w.by, day(w.at)].filter(Boolean).join(" \u00b7 ")], ...w.order.map(id => part(w, id)).filter(p => p && p.what !== "show").map(p => ["section", { "data-part": p.id }, ["h2", {}, p.name], ...content(w, p)]), ["footer", { class: "note" }, madeBy(w, ctx)]]; }
  // o: { colors: { name: "#..." }, version }.
  const reportPage = (w, o) => wrap(w.name, o.colors, STYLE + fontCss(w) + "@page{size:" + (w.paper === "letter" ? "letter" : "A4") + ";margin:20mm}", "<main>\n" + reportTree(w, o).map(html).join("\n") + "\n</main>");
  function mapTree(w, at = arrange(w)) {      // the web as a drawing, for the page that is given away
    const b = boxOf(at), k = 124, wide_ = Math.ceil((b.w + 0.4) * k), X = v => +((v - b.x + 0.2) * k).toFixed(1), Y = v => +((v - b.y + 0.2) * k).toFixed(1), out = []; w.strings.forEach(s => { const t = string(at, s.a, s.b); out.push(["path", { d: t.d.replace(/(-?[\d.]+) (-?[\d.]+)/g, (m, x, y) => X(+x) + " " + Y(+y)), fill: "none", stroke: "var(--edge)", "stroke-width": 1.6 }]); if (s.says) out.push(["text", { x: X(t.mid[0]), y: Y(t.mid[1]) + 4, "text-anchor": "middle", "font-size": 12, fill: "var(--soft)", stroke: "var(--card)", "stroke-width": 5, "stroke-linejoin": "round", "paint-order": "stroke" }, s.says]); });
    const lines = (t, most) => { const l = [""]; t.split(" ").forEach(x => { if ((l[l.length - 1] + " " + x).trim().length > most && l[l.length - 1]) l.push(x); else l[l.length - 1] = (l[l.length - 1] + " " + x).trim(); }); return l.length > 4 ? l.slice(0, 4).map((x, i) => i === 3 ? x + "\u2026" : x) : l; }; [GOAL].concat(w.parts.map(p => p.id)).forEach(id => { const c = at[id], main = id === GOAL, l = lines(nameOf(w, id), main ? 18 : 15), size = main ? 15 : 13; out.push(["circle", { cx: X(c[0]), cy: Y(c[1]), r: +(wide(id) * k / 2).toFixed(1), fill: main ? "var(--sky)" : "var(--info)", stroke: "var(--sky)", "stroke-width": 1.5 }]); l.forEach((t, i) => out.push(["text", { x: X(c[0]), y: +(Y(c[1]) + (i - (l.length - 1) / 2) * size * 1.2 + size * 0.35).toFixed(1), "text-anchor": "middle", "font-size": size, "font-weight": 600, fill: main ? "var(--on-sky)" : "var(--ink)" }, t])); });
    return ["svg", { width: Math.round(wide_ * 1.3), viewBox: "0 0 " + wide_ + " " + Math.ceil((b.h + 0.4) * k), role: "img", "aria-label": "Everything around " + nameOf(w, GOAL), class: "map", "font-family": "system-ui, sans-serif" }, ...out];
  }
  const webPage = (w, o) => wrap(w.name, o.colors, STYLE + fontCss(w) + ".map{margin:1rem 0 2rem}main{max-width:62rem}@page{margin:16mm}", "<main>\n" + [["h1", {}, w.name], ["p", { class: "lead" }, [w.goal, w.by, day(w.at)].filter(Boolean).join(" \u00b7 ")], mapTree(w), ...(w.strings.some(s => s.says) ? [["h2", {}, "What belongs together"], ["ul", {}, ...w.strings.filter(s => s.says).map(s => ["li", {}, sentence(w, s)])]] : []), ...w.parts.filter(p => p.what !== "show").map(p => ["section", {}, ["h2", {}, p.name], ...content(w, p)]), ["footer", { class: "note" }, madeBy(w, o)]].map(html).join("\n") + "\n</main>");
  // One step as a slide: its title, its parts beside each other, short.
  function slide(w, s) { const ps = s.at.map(id => part(w, id)).filter(p => p && p.what !== "show"); return [["h2", {}, s.title || (ps[0] ? ps[0].name : w.name)], ...(ps.length ? [["div", { class: "on n" + Math.min(4, ps.length) }, ...ps.map(p => ["div", {}, ...(ps.length > 1 ? [["h3", {}, p.name]] : []), ...content(w, p.what === "sheet" && p.shows === "both" && T.chart(p.table, sheetOf(p)) ? Object.assign({}, p, { shows: "chart" }) : p, { rows: 8 })])]] : [mapTree(w)])]; }
  const SLIDES = "html{scroll-snap-type:y mandatory}body{font:22px/1.45 system-ui,sans-serif;background:var(--card)}.slide{min-height:100vh;scroll-snap-align:start;padding:5vh 6vw;display:flex;flex-direction:column;justify-content:center;border-bottom:1px solid var(--line);break-after:page}.slide h2{font-size:2.2rem;line-height:1.15;margin:0 0 1.2rem}.slide h3{margin:0 0 .4rem;font-size:1.1rem}.on{display:grid;gap:2.4rem;align-items:start}.on.n2,.on.n4{grid-template-columns:1fr 1fr}.on.n3{grid-template-columns:repeat(3,1fr)}.slide img,.slide svg{max-height:62vh;margin:auto}.slide .note{font-size:1rem}@media(max-width:800px){.on.n2,.on.n3,.on.n4{grid-template-columns:1fr}}@page{size:landscape;margin:12mm}@media print{.slide{min-height:0;height:calc(100vh - 2px);padding:2vh 2vw;border:0;overflow:hidden}.slide:last-child{break-after:auto}}.slide footer{margin-top:3rem}";
  const slidesPage = (w, o) => wrap(w.name, o.colors, STYLE + SLIDES + (w && own(FONTS, w.font) ? "body{font-family:" + FONTS[w.font] + "}" : ""), (w.steps.length ? w.steps : [{ at: [], title: w.name, says: "" }]).map((s, i, all) => html(["section", { class: "slide" }, ...slide(w, s), ...(i === all.length - 1 ? [["footer", { class: "note" }, madeBy(w, o)]] : [])])).join("\n"));
  // Non-blocking audit of claim lines: classifies each line as number, source, opinion, or unbacked.
  function claimAudit(text, w) {
    const known = w ? new Set(numbers(w).map(n => n.key)) : null, items = [], counts = { number: 0, source: 0, opinion: 0, unbacked: 0 };
    String(text || "").split(/\r?\n/).map(s => s.replace(/\s+/g, " ").trim().slice(0, 400)).filter(Boolean).forEach(line_ => {
      const tokens = [...line_.matchAll(TOKEN)].map(m => m[1].trim()), hasNum = tokens.length > 0 && (!known || tokens.some(k => known.has(k)));
      const hasSrc = /https:\/\/\S+|SOURCES\.md/i.test(line_), isOp = /^(?:\[opinion\]|opinion:)/i.test(line_);
      const kind = hasNum ? "number" : hasSrc ? "source" : isOp ? "opinion" : "unbacked";
      const message = kind === "number" ? "Tied to a calculated number." : kind === "source" ? "Cites a source." : kind === "opinion" ? "Marked openly as an opinion." : "Says who? Tie this claim to a {number}, cite a source (https:// or SOURCES.md), or mark it [Opinion].";
      counts[kind] += 1; items.push({ text: line_, kind, message });
    });
    return { ok: counts.unbacked === 0, items, counts };
  }
  // Multi-dimensional organization, layering, and pattern analysis (zero truncation; keeps checks() unchanged).
  const LAYER_META = Object.freeze([
    Object.freeze({ id: "trust", name: "Trust & accuracy" }),
    Object.freeze({ id: "structure", name: "Structure & ties" }),
    Object.freeze({ id: "craft", name: "Craft & clarity" }),
  ]);
  const CHECK_LAYER = Object.freeze({ stale: "trust", problem: "trust", audit: "trust", own: "trust", art_stale: "trust", odd: "trust", loose: "structure", string: "structure", unsupported: "structure", cycle: "structure", goal: "craft", empty: "craft", rule: "craft", words: "craft", credit: "craft" });
  const CHECK_TITLE = Object.freeze({ stale: "Stale numbers", problem: "Sheet problems", audit: "Audit flags", own: "Overrides without a reason", art_stale: "Outdated linked artwork", odd: "Outliers to check", loose: "Untied parts", string: "Unlabeled strings", unsupported: "Unsupported text bubbles", cycle: "Graph loops", goal: "Missing main idea", empty: "Empty text parts", rule: "Rule-written text to review", words: "Missing descriptions", credit: "Missing artwork credit" });
  const EVIDENCE_KINDS = new Set(["sheet", "run", "picture", "shape", "file"]);
  const medianOf = sorted => { const n = sorted.length; if (!n) return null; return n % 2 ? sorted[(n - 1) >> 1] : (sorted[(n >> 1) - 1] + sorted[n >> 1]) / 2; };
  function pearsonPairs(xs, ys) {
    const n = xs.length; if (n < 3) return null;
    let sx = 0, sy = 0; for (let i = 0; i < n; i++) { sx += xs[i]; sy += ys[i]; }
    const mx = sx / n, my = sy / n; let vx = 0, vy = 0, cov = 0;
    for (let i = 0; i < n; i++) { const dx = xs[i] - mx, dy = ys[i] - my; vx += dx * dx; vy += dy * dy; cov += dx * dy; }
    if (vx < 1e-18 || vy < 1e-18) return null;
    return cov / Math.sqrt(vx * vy);
  }
  function analyze(w, ctx) {
    const near = neighbours(w), allChecks = [], pushCheck = (id, says, partId) => allChecks.push({ id, says, part: partId || "", layer: CHECK_LAYER[id] || "craft" });
    const tiedSet = new Set(w.strings.flatMap(s => [s.a, s.b]));
    if (!w.goal) pushCheck("goal", "The main idea in the middle has no words yet.", GOAL);
    stale(w).forEach(s => { const p = w.parts.find(x => x.what === "text" && x.text.includes("{" + s.key + "}")); pushCheck("stale", (p ? quote(p.name) + " still says " : "A text still says ") + shown(s.was, s) + " for " + s.key + (s.now === null ? ", and that number is gone." : ". It is " + shown(s.now, s) + " now."), p && p.id); });
    const sheetPatterns = [], claimTotals = { total: 0, number: 0, source: 0, opinion: 0, unbacked: 0, byPart: [] };
    let auditedRuns = 0, pluginAuditedRuns = 0;
    w.parts.forEach(p => {
      if (p.what === "sheet") {
        const s = sheetOf(p), odds = T.odd(p.table, s);
        s.problems.forEach(x => pushCheck("problem", quote(p.name) + ", " + p.table.columns[x.column].name + (x.row >= 0 ? ", row " + (x.row + 1) : "") + ": " + x.message, p.id));
        odds.forEach(x => pushCheck("odd", quote(p.name) + ", " + p.table.columns[x.column].name + ", row " + (x.row + 1) + ": " + x.message, p.id));
        s.own.forEach(([r, i]) => { const c = p.table.rows[r][p.table.columns[i].id]; if (!c.why) pushCheck("own", quote(p.name) + ", " + p.table.columns[i].name + ", row " + (r + 1) + " has a number of its own, without a reason.", p.id); });
        const a = ctx && ctx.audits && ctx.audits[p.id]; if (a && a.wrong.length) pushCheck("audit", quote(p.name) + ": " + a.says, p.id);
        const colStats = [], numCols = [];
        p.table.columns.forEach((c, i) => {
          const vals = s.values.map(row => row[i]).filter(isNum);
          if (!vals.length) return;
          const sorted = vals.slice().sort((x, y) => x - y), outCount = odds.filter(x => x.column === i).length;
          colStats.push({ partId: p.id, partName: p.name, columnId: c.id, columnName: c.name, count: vals.length, rows: s.rows, fillRate: s.rows ? +(vals.length / s.rows).toFixed(3) : 0, min: sorted[0], median: medianOf(sorted), max: sorted[sorted.length - 1], outliers: outCount });
          if (vals.length >= 3) numCols.push({ id: c.id, name: c.name, idx: i });
        });
        const correlations = [];
        for (let i = 0; i < numCols.length; i++) {
          for (let j = i + 1; j < numCols.length; j++) {
            const xs = [], ys = [];
            for (let r = 0; r < s.rows; r++) {
              const xv = s.values[r][numCols[i].idx], yv = s.values[r][numCols[j].idx];
              if (isNum(xv) && isNum(yv)) { xs.push(xv); ys.push(yv); }
            }
            const rVal = pearsonPairs(xs, ys);
            if (rVal !== null && Math.abs(rVal) >= 0.75) {
              correlations.push({ partId: p.id, partName: p.name, a: numCols[i].name, b: numCols[j].name, r: +rVal.toFixed(3), direction: rVal > 0 ? "rise together" : "move opposite", pairs: xs.length });
            }
          }
        }
        correlations.sort((a, b) => Math.abs(b.r) - Math.abs(a.r));
        sheetPatterns.push({ partId: p.id, partName: p.name, columns: colStats, correlations });
      }
      if (p.what === "text") {
        if (!p.text.trim()) pushCheck("empty", quote(p.name) + " is empty.", p.id);
        else {
          const ca = claimAudit(p.text, w);
          claimTotals.total += ca.items.length; claimTotals.number += ca.counts.number; claimTotals.source += ca.counts.source; claimTotals.opinion += ca.counts.opinion; claimTotals.unbacked += ca.counts.unbacked;
          claimTotals.byPart.push({ id: p.id, name: p.name, counts: ca.counts });
          const hasEvidence = (near.get(p.id) || []).some(nb => { const np = part(w, nb); return np && EVIDENCE_KINDS.has(np.what); });
          if (!hasEvidence) pushCheck("unsupported", quote(p.name) + " has prose but is not tied to a sheet, run, picture, shape, or file.", p.id);
        }
        if (p.by === "rule" && p.text.trim() && w.order.includes(p.id)) pushCheck("rule", quote(p.name) + " was written by a rule. Read it once.", p.id);
      }
      if ((p.what === "picture" || p.what === "shape") && !p.says) pushCheck("words", quote(p.name) + " has no words for people who do not see it.", p.id);
      if (p.what === "picture" && p.artId && ctx && ctx.artHashes && own(ctx.artHashes, p.artId) && ctx.artHashes[p.artId] && ctx.artHashes[p.artId] !== p.artHash) pushCheck("art_stale", quote(p.name) + " has a newer version in Art Studio.", p.id);
      if (p.what === "picture" && p.artId && (!p.by || !p.license)) pushCheck("credit", quote(p.name) + " has no author or license yet.", p.id);
      if (p.what === "run") { if (p.facts.audit) { auditedRuns += 1; if (/from a plugin/i.test(p.facts.audit)) pluginAuditedRuns += 1; } if (/disagree|wrong/i.test(p.facts.audit)) pushCheck("audit", quote(p.name) + ": " + p.facts.audit, p.id); }
      if (!tiedSet.has(p.id)) pushCheck("loose", quote(p.name) + " is tied to nothing.", p.id);
    });
    const unlabeledStrings = w.strings.filter(s => !s.says);
    unlabeledStrings.forEach(s => pushCheck("string", "The string between " + quote(nameOf(w, s.a)) + " and " + quote(nameOf(w, s.b)) + " has no words. How do they belong together?", s.b));
    // BFS depths and cycle count on reachable component from GOAL.
    const depths = new Map([[GOAL, 0]]), queue = [GOAL];
    while (queue.length) { const cur = queue.shift(), d = depths.get(cur); (near.get(cur) || []).forEach(nb => { if (!depths.has(nb)) { depths.set(nb, d + 1); queue.push(nb); } }); }
    const reachableEdges = w.strings.filter(s => depths.has(s.a) && depths.has(s.b)).length;
    const cycleCount = Math.max(0, reachableEdges - Math.max(0, depths.size - 1));
    const maxDepth = Math.max(0, ...depths.values());
    const checksByNode = new Map(); allChecks.forEach(c => { const k = c.part || GOAL; if (!checksByNode.has(k)) checksByNode.set(k, []); checksByNode.get(k).push(c); });
    const nodes = [GOAL].concat(w.parts.map(p => p.id)).map(id => {
      const p = id === GOAL ? null : part(w, id), deg = (near.get(id) || []).length, hits = checksByNode.get(id) || [], inRep = id === GOAL || w.order.includes(id);
      return { id, name: nameOf(w, id), kind: id === GOAL ? "goal" : p.what, depth: depths.has(id) ? depths.get(id) : null, degree: deg, inReport: inRep, checks: hits.length, layers: [...new Set(hits.map(h => h.layer))], unsupported: hits.some(h => h.id === "unsupported"), weight: deg + hits.length + (inRep ? 1 : 0) };
    });
    const hubs = nodes.filter(n => n.id !== GOAL && n.degree >= 3).sort((a, b) => b.degree - a.degree).map(n => ({ id: n.id, name: n.name, degree: n.degree }));
    const unsupportedTexts = nodes.filter(n => n.unsupported).map(n => ({ id: n.id, name: n.name }));
    const clusterMap = new Map();
    allChecks.forEach(c => {
      const key = c.layer + ":" + c.id;
      if (!clusterMap.has(key)) clusterMap.set(key, { key, layer: c.layer, id: c.id, title: CHECK_TITLE[c.id] || c.id, count: 0, items: [] });
      const g = clusterMap.get(key); g.count += 1; g.items.push(c);
    });
    const clusters = [...clusterMap.values()].sort((a, b) => b.count - a.count || a.key.localeCompare(b.key));
    const layers = LAYER_META.map(m => ({ id: m.id, name: m.name, count: allChecks.filter(c => c.layer === m.id).length }));
    const allCorrs = sheetPatterns.flatMap(sp => sp.correlations);
    const totalOutliers = sheetPatterns.reduce((acc, sp) => acc + sp.columns.reduce((s2, c) => s2 + c.outliers, 0), 0);
    const links = { totalNumbers: numbers(w).length, staleCount: stale(w).length, auditedRuns, pluginAuditedRuns, hands: hands(w) };
    const patterns = { graph: { partCount: w.parts.length, stringCount: w.strings.length, maxDepth, reachableCount: Math.max(0, depths.size - 1), looseCount: w.parts.filter(p => !tiedSet.has(p.id)).length, unlabeledStrings: unlabeledStrings.length, cycleCount, hubs, unsupportedTexts }, sheets: sheetPatterns, claims: claimTotals, links };
    const summaryLines = [
      w.name + " — Pattern & Layer Analysis",
      "Parts: " + w.parts.length + ", strings: " + w.strings.length + ", max depth: " + maxDepth + ", loops: " + cycleCount + ", hubs: " + hubs.length,
      "Layers: " + layers.map(l => l.name + " (" + l.count + ")").join(" · "),
      allCorrs.length ? "Sheet links: " + allCorrs.slice(0, 4).map(c => c.partName + " " + c.a + " & " + c.b + " " + c.direction + " (r=" + c.r + ")").join("; ") : "Sheet links: none >= 0.75",
      "Claims: " + claimTotals.number + " number, " + claimTotals.source + " source, " + claimTotals.opinion + " opinion, " + claimTotals.unbacked + " unbacked · Outliers: " + totalOutliers,
    ];
    return { layers, checksAll: allChecks, clusters, nodes, patterns, summary: summaryLines.join("\n") };
  }
  if (typeof PLAYCED_CARD !== "undefined" && PLAYCED_CARD.shared) {
    PLAYCED_CARD.shared().register({
      cardSchemaVersion: 1,
      id: "work.analyze",
      kind: "check",
      title: "Analyze work patterns",
      origin: "builtin",
      asks: "a PlayCED work object",
      does: "organizes checks into trust, structure, and craft layers and finds graph, sheet, and claim patterns",
      gives: "layered findings, clusters, node depths/hubs, sheet correlations, and a Notes summary",
      needs: [],
      touches: [],
      shows: "reports",
      check: { input: { kind: "playced.work", schemaVersion: 1, name: "Check", as: "web" }, expected: 0 },
    }, inp => analyze(read(inp) || blank("Check", "web")).patterns.graph.partCount);
  }
  const save = w => JSON.stringify(Object.assign({}, w, { at: Date.now() }));
  return { KINDS, FACES, FONTS, SIZES, GOAL, MOST, WRITERS, LAYER_META, read, blank, part, nameOf, add, set, drop, tie, untie, tied, move, numbers, stale, accept, settle, shown, write, rewrite, hands, checks, analyze, claimAudit, sentence, prose, content, brief, sheetOf, arrange, string, boxOf, wide, neighbours, propose, html, reportTree, reportPage, webPage, slide, slidesPage, mapTree, save };
})(window.FDIP.kernel, PLAYCED_TABLE);
// ==== WORK END ====
