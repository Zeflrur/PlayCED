// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// What you want at hand while you work: notes that belong to a tool or a project, your projects, and the plugins and pages you made. It is the
// lower part of the basket on the home screen. Notes stay in this browser or go into a text file. Contract 55.
// Used by: faces/home.html, faces/bodies.html.

// ==== HANDY BEGIN ====
const PLAYCED_HANDY = (() => {
  "use strict";
  const KEEP = "playced_notes_v1", MOST = 300, LONG = 20000, word = (v, n) => typeof v === "string" ? v.replace(/\s+/g, " ").trim().slice(0, n) : "";
  // A note is { id, text, side, project: { id, name }, at }. side is the tool it was written for, project the one that was open there. Only known fields get in.
  function read(raw) {
    if (!raw || typeof raw !== "object" || typeof raw.text !== "string" || !raw.text.trim()) return null; const p = raw.project && typeof raw.project === "object" ? raw.project : {};
    return { id: /^[a-z0-9]{4,20}$/.test(raw.id || "") ? raw.id : Date.now().toString(36) + Math.random().toString(36).slice(2, 6), text: raw.text.trim().slice(0, LONG), side: /^[a-z][a-z-]{0,30}$/.test(raw.side || "") ? raw.side : "", project: { id: /^[a-z0-9]{4,20}$/.test(p.id || "") ? p.id : "", name: word(p.name, 60) }, at: Number.isFinite(raw.at) ? raw.at : Date.now() };
  }
  const list = () => { try { const l = JSON.parse(localStorage.getItem(KEEP)); return Array.isArray(l) ? l.map(read).filter(Boolean).slice(0, MOST) : []; } catch (e) { return []; } }, write = l => { try { localStorage.setItem(KEEP, JSON.stringify(l.slice(0, MOST))); return true; } catch (e) { return false; } };
  // Keeps one under its id, the newest first; gives it back, or null when it is empty or this browser keeps nothing.
  // It never pushes an old one out: when the list is full it keeps nothing, and refusal() says why.
  const full = () => list().length >= MOST, refusal = () => full() ? "There are " + MOST + " notes, which is all it holds. Take one out first." : "This browser keeps nothing.";
  function save(note) { const n = read(note); return n && (list().some(x => x.id === n.id) || !full()) && write([n].concat(list().filter(x => x.id !== n.id))) ? n : null; }
  const drop = id => write(list().filter(x => x.id !== id));
  // Which notes belong to what is open: { side, project: { id, name } }. A note for a project shows with that project, one for a tool with the tool.
  const fits = (n, open) => !!open && n.side === open.side && (n.project.id ? n.project.id === (open.project || {}).id : !n.project.name || n.project.name === (open.project || {}).name);
  const holds = (words, ...texts) => { const all = texts.join(" ").toLowerCase(); return String(words).toLowerCase().split(/\s+/).filter(Boolean).every(w => all.includes(w)); };
  const asText = (notes, name) => notes.map(n => new Date(n.at).toLocaleString() + (n.side ? ", " + name(n.side) : "") + (n.project.name ? ": " + n.project.name : "") + "\n" + n.text + "\n").join("\n---\n\n");

  const make = (tag, text, cls) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (cls) e.className = cls; if (tag === "button") e.type = "button"; return e; };
  let draft = "", words = "", editing = "";
  // The parts of the basket: { top, below, found }. host: { open() -> what is open or null, name(side), projects(), show(project), go(side), mine: [{ name, says, go }], say(text, label, act), again() }.
  function panel(host) {
    const at = host.open(), notes = list().filter(n => !words || holds(words, n.text, n.project.name, host.name(n.side))), here = notes.filter(n => fits(n, at)), others = notes.filter(n => !here.includes(n)), top = [], below = [], find = make("input"); find.type = "search"; find.id = "handyFind"; find.placeholder = "Find in the basket"; find.setAttribute("aria-label", find.placeholder); find.value = words; find.addEventListener("input", () => { words = find.value; host.again(); const f = document.getElementById("handyFind"); f.focus(); f.setSelectionRange(words.length, words.length); }); top.push(find);
    const called = at ? host.name(at.side) + (at.project && at.project.name ? ": " + at.project.name : "") : "", box = make("div", undefined, "note new"), t = make("textarea"), k = make("button", "Keep"); t.id = "noteText"; t.rows = 1; t.maxLength = LONG; t.placeholder = "Write a note"; t.setAttribute("aria-label", at ? "A note for " + called : "A note"); k.setAttribute("aria-label", "Keep the note"); t.value = draft; t.addEventListener("input", () => { draft = t.value; }); k.id = "noteKeep"; k.addEventListener("click", () => { if (!t.value.trim()) return t.focus(); const n = save({ text: t.value, side: at ? at.side : "", project: at ? at.project : null }); if (!n) return host.say(refusal()); draft = ""; host.again(); host.say(at ? "Kept with " + called + "." : "Kept."); }); box.append(t, k);
    top.push(make("h3", at ? "For " + called : "Notes"), ...here.map(n => card(n, host, false)), box);
    const projects = host.projects().filter(p => !words || holds(words, p.name, host.name(p.side))), shown = words ? projects : projects.slice(0, 5); if (shown.length) { below.push(make("h3", "Your projects"), ...shown.map(p => line(p.name, host.name(p.side), () => host.show(p), "handy-" + p.id))); if (projects.length > shown.length) below.push(line("All " + projects.length + " projects", "", () => host.go("projects"), "handyAll")); }
    if (others.length) { below.push(make("h3", at ? "Other notes" : "All notes"), ...(words ? others : others.slice(0, 12)).map(n => card(n, host, true))); if (!words && others.length > 12) below.push(make("p", (others.length - 12) + " more. Search finds them.")); }
    if (notes.length > 1) { const b = make("button", "Save the notes as a text"); b.id = "notesSave"; b.addEventListener("click", () => { const a = make("a"); a.href = URL.createObjectURL(new Blob([asText(notes, host.name)], { type: "text/plain" })); a.download = "playced-notes.txt"; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); }); below.push(b); }
    const mine = host.mine.filter(x => !words || holds(words, x.name, x.says)); if (mine.length) below.push(make("h3", "Plugins and pages you added"), ...mine.map((x, i) => line(x.name, x.says, x.go, "handyMine" + i))); return { top, below, found: !words || shown.length + notes.length + mine.length > 0 };
  }
  function line(name, says, act, id) { const b = make("button", undefined, "handy"); b.id = id; b.append(make("b", name)); if (says) b.append(make("small", says)); b.addEventListener("click", act); return b; }
  function card(n, host, away) {
    const e = make("div", undefined, "note"), row = make("div", undefined, "acts"), act = (text, fn, label) => { const b = make("button", text); if (label) b.setAttribute("aria-label", label); b.addEventListener("click", fn); row.append(b); return b; }; e.dataset.note = n.id;
    if (editing === n.id) { const t = make("textarea"); t.rows = Math.min(10, n.text.split("\n").length + 1); t.value = n.text; t.maxLength = LONG; t.setAttribute("aria-label", "The note"); act("Done", () => { if (t.value.trim()) save(Object.assign({}, n, { text: t.value, at: Date.now() })); editing = ""; host.again(); }); act("Remove", () => { drop(n.id); editing = ""; host.again(); host.say("The note is gone.", "Take it back", () => { if (!save(n)) host.say(refusal()); host.again(); }); }); e.append(t, row); return e; }
    const p = make("p", n.text); p.tabIndex = 0; p.setAttribute("role", "button"); p.title = "Press to change it"; const change = () => { editing = n.id; host.again(); const t = document.querySelector('[data-note="' + n.id + '"] textarea'); if (t) t.focus(); }; p.addEventListener("click", change); p.addEventListener("keydown", x => { if (x.key === "Enter") { x.preventDefault(); change(); } });
    e.append(p, make("small", (away && n.side ? host.name(n.side) + (n.project.name ? ": " + n.project.name : "") + ", " : "") + new Date(n.at).toLocaleDateString([], { day: "numeric", month: "short" }))); if (away && n.side) { const q = n.project.id ? host.projects().find(x => x.id === n.project.id) : null; act("Open", () => q ? host.show(q) : host.go(n.side), "Open what this note belongs to"); e.append(row); } return e;
  }
  // Whether something with these texts belongs in the list while somebody searches.
  const wants = (...texts) => !words || holds(words, ...texts);
  return { wants, read, list, save, refusal, drop, fits, holds, asText, panel, KEEP };
})();
// ==== HANDY END ====
