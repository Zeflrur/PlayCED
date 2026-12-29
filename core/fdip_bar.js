// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// The bar at the bottom of the home screen: small things you set or look up, in groups. It is a thin line with the time until the
// pointer comes near, or until you press it. Every group is a part of its own that can be switched off, replaced or added. Contract 43.
// Uses: PLAYCED_LOOK (looks and text size), PLAYCED_MENU, PLAYCED_HOME (citations). Used by: faces/home.html and the parts in faces/own.

// ==== BAR BEGIN ====
const PLAYCED_BAR = (function () {
  "use strict";
  const parts = new Map(), make = (tag, text, cls) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (cls) e.className = cls; if (tag === "button") e.type = "button"; return e; };
  let bar = null, row = null, grip = null, kept = { off: [], open: false }, remember = () => {}, timer = 0, since = 0, near = false;

  const LAYERS = Object.freeze([
    Object.freeze({ id: "identity", name: "Identity", wide: "Top-left header corners", slim: "Compact top corners + bottom bar" }),
    Object.freeze({ id: "help", name: "Help", wide: "Top-left of sidebar (movable)", slim: "Bottom bar quick action or pinned corner" }),
    Object.freeze({ id: "nav", name: "Navigation", wide: "Sidebar + Home rooms", slim: "Bottom bar quick nav + full-width picker" }),
    Object.freeze({ id: "tool", name: "Tool", wide: "Main room workspace", slim: "Single-column workspace" }),
    Object.freeze({ id: "adjust", name: "Adjust", wide: "Bar and room controls", slim: "Collapsed tap-toggle bottom bar" }),
    Object.freeze({ id: "system", name: "System", wide: "About, Citations, Clock, Screen", slim: "Inside tap-toggle bottom bar" }),
  ]);

  // A part: { id, name, says, make(box) }. make fills its box once; everything in it should have an id, so that "Report a problem" can say
  // which code works there. It may return a function that is called when the part goes. add() returns a function that takes it out again.
  function add(part) {
    if (!part || !/^[a-zA-Z][\w-]{0,30}$/.test(part.id || "") || typeof part.name !== "string" || typeof part.make !== "function") throw new Error("A part of the bar needs id, name and make(box).");
    if (parts.has(part.id)) throw new Error("There is already a part called " + part.id + ".");
    parts.set(part.id, Object.assign({ box: null, gone: null }, part));
    const cardReg = typeof PLAYCED_CARD !== "undefined" ? PLAYCED_CARD.shared().register({ cardSchemaVersion: 1, id: "bar." + part.id.toLowerCase().replace(/[^a-z0-9_.-]+/g, "-"), kind: "setting", title: part.name, origin: "builtin", gives: part.says || part.name, touches: [], shows: "bar", check: { input: null, expected: part.id } }, () => part.id) : null;
    if (bar) draw(part.id); return () => { if (cardReg && cardReg.unregister) cardReg.unregister(); drop(part.id); parts.delete(part.id); };
  }
  function drop(id) { const p = parts.get(id); if (!p || !p.box) return; if (typeof p.gone === "function") p.gone(); p.box.remove(); p.box = p.gone = null; }
  // A part that fails says so in its place; the others go on.
  function draw(id) {
    const p = parts.get(id); drop(id); if (kept.off.includes(id)) return; const box = make("div", undefined, "part"); box.id = "bar-" + id; box.dataset.layer = p.layer || (id === "help" || id === "clock" || id === "screen" ? "system" : id === "quick" ? "nav" : "adjust"); box.setAttribute("role", "group"); box.setAttribute("aria-label", p.name); box.title = "";
    try { p.gone = p.make(box); } catch (e) { console.error("Bar, " + id + ":", e); box.replaceChildren(make("span", p.name + " did not start")); }
    p.box = box; const next = [...parts.keys()].slice([...parts.keys()].indexOf(id) + 1).map(k => parts.get(k).box).find(Boolean); row.insertBefore(box, next || row.querySelector("#barWhat"));
  }

  // Shown or only the line. It never takes room away unless you keep it open.
  const isOpen = () => bar.classList.contains("open"), inside = e => !!e && bar.contains(e);
  function show(on) { clearTimeout(timer); if ((on || kept.open) && !isOpen()) since = performance.now(); bar.classList.toggle("open", on || kept.open); grip.setAttribute("aria-expanded", String(isOpen())); if (!isOpen()) closePops(); }
  const soon = () => { clearTimeout(timer); timer = setTimeout(() => show(true), 120); };      // whoever only passes on the way out of the window does not raise it
  function later() { clearTimeout(timer); timer = setTimeout(() => { if (bar.matches(":hover") || inside(document.activeElement) && document.activeElement.matches("select, :focus-visible")) return; if (inside(document.activeElement)) document.activeElement.blur(); show(false); }, 450); }
  function keepOpen(on, first) { kept.open = on; bar.classList.toggle("kept", on); room(); const b = document.getElementById("barKeep"); if (b) { b.setAttribute("aria-pressed", String(on)); b.title = on ? "Let it hide again" : "Keep the bar open"; b.setAttribute("aria-label", b.title); } show(on); if (!first) remember(); }
  // How much of the window the page has to leave free at the bottom: the line, or the whole bar when it is kept open.
  function room() { document.body.style.setProperty("--low", (grip.offsetHeight + (kept.open ? row.offsetHeight : 0)) + "px"); }
  function turn(id, on) { kept.off = kept.off.filter(x => x !== id).concat(on ? [] : id); draw(id); remember(); }

  // A small window above a button of the bar, one at a time.
  function pop(button, id, fill) {
    const had = document.getElementById(id); closePops(); if (had) return null; const p = make("div", undefined, "barPop"); p.id = id; p.setAttribute("role", "dialog"); p.setAttribute("aria-label", button.getAttribute("aria-label") || button.textContent); fill(p); bar.append(p); button.setAttribute("aria-expanded", "true"); p._by = button;
    const b = button.getBoundingClientRect(), w = p.offsetWidth; p.style.bottom = grip.offsetHeight + row.offsetHeight + 6 + "px"; p.style.left = Math.max(8, Math.min(innerWidth - w - 8, b.left + b.width / 2 - w / 2)) + "px"; return p;
  }
  function closePops() { if (bar) bar.querySelectorAll(".barPop").forEach(p => { p._by.setAttribute("aria-expanded", "false"); p.remove(); }); }

  // o: { kept: { off, open }, remember }. The page keeps what was chosen.
  function start(host, o) {
    kept = { off: Array.isArray(o.kept.off) ? o.kept.off.filter(x => typeof x === "string").slice(0, 60) : [], open: o.kept.open === true }; remember = () => o.remember(kept); bar = host; bar.classList.add("bar"); bar.dataset.layer = "adjust"; grip = make("button", undefined, "grip"); grip.id = "barGrip"; grip.setAttribute("aria-label", "Settings bar"); grip.setAttribute("aria-controls", "barRow"); grip.title = "Settings: look, text size, clock and more";
    const cue = make("span", "Menu", "cue"); cue.id = "barCue";
    const time = make("span"); time.id = "barTime"; grip.append(make("i"), cue, time); row = make("div", undefined, "row"); row.id = "barRow"; row.dataset.layer = "adjust"; const what = make("button", "\u22ef"), keep = make("button", "Pin"); what.title = "Choose what stands here"; what.setAttribute("aria-label", what.title); what.id = "barWhat"; keep.id = "barKeep"; what.setAttribute("aria-expanded", "false"); row.append(what, keep); bar.replaceChildren(row, grip);
    what.addEventListener("click", () => pop(what, "barChoose", p => { p.append(make("p", "What stands in the bar")); parts.forEach(q => { const l = make("label"), c = make("input"); c.type = "checkbox"; c.id = "bar-on-" + q.id; c.checked = !kept.off.includes(q.id); c.addEventListener("change", () => turn(q.id, c.checked)); l.append(c, make("span", q.name)); if (q.says) l.append(make("small", q.says)); p.append(l); }); }));
    keep.addEventListener("click", () => keepOpen(!kept.open)); grip.addEventListener("click", () => { if (kept.open) return keepOpen(false); if (isOpen() && performance.now() - since < 600) return; show(!isOpen()); });      // the pointer that came to press it has raised it already
    bar.addEventListener("pointerenter", e => { if (e.pointerType === "mouse" && !isOpen()) soon(); }); bar.addEventListener("pointerleave", e => { if (e.pointerType === "mouse") later(); });
    bar.addEventListener("focusin", e => { if (e.target !== grip && e.target.matches(":focus-visible")) show(true); }); bar.addEventListener("focusout", later); bar.addEventListener("keydown", e => { if (e.key !== "Escape") return; e.stopPropagation(); if (bar.querySelector(".barPop")) return closePops(); show(false); grip.focus(); });
    document.addEventListener("pointerdown", e => { if (!inside(e.target)) show(false); else if (!e.target.closest(".barPop, [aria-expanded=true]")) closePops(); }); window.addEventListener("blur", () => { if (!bar.matches(":hover")) show(false); });      // a press into a tool leaves this page
    // Near is enough, and going away again without a touch lets it hide. Over a tool this page hears nothing, so there only the line itself counts.
    document.addEventListener("pointermove", e => { if (e.pointerType !== "mouse" || inside(e.target) || document.querySelector("dialog[open]")) return; const was = near; near = e.clientY > innerHeight - 40; if (near && !was && !isOpen()) soon(); else if (was && !near && !kept.open) later(); });
    parts.forEach((p, id) => draw(id)); const tick = () => { time.textContent = clock(new Date()); }; tick(); setInterval(tick, 5000); new ResizeObserver(room).observe(row); keepOpen(kept.open, true);
    if (typeof PLAYCED_MENU !== "undefined") PLAYCED_MENU.add({ id: "bar", where: "#bar", items: () => [{ label: "Keep it open", on: kept.open, run: () => keepOpen(!kept.open) }, "-", ...[...parts.values()].map(p => ({ label: p.name, on: !kept.off.includes(p.id), run: () => turn(p.id, kept.off.includes(p.id)) }))] });
  }

  // --- The parts that need nothing but this page.
  const clock = d => d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }), button = (box, id, text, label, act) => { const b = make("button", text); b.id = id; if (label) { b.title = label; b.setAttribute("aria-label", label); } b.addEventListener("click", act); box.append(b); return b; };
  function lookPart(box) {
    const row = make("span", undefined, "looks"), all = [["dark", "Dark"], ["light", "Light"], ["contrast", "High contrast"]].map(([v, t]) => { const b = make("button", undefined, "swatch"); b.id = "barLook-" + v; b.title = t; b.setAttribute("aria-label", "Look: " + t); b.dataset.look = v; b.addEventListener("click", () => PLAYCED_LOOK.set({ look: v })); row.append(b); return b; });
    const mark = () => all.forEach(b => b.setAttribute("aria-pressed", String(PLAYCED_LOOK.choice.look === b.dataset.look))); box.append(row); button(box, "lookGo", "More", "More looks: your own colors, colors for every eye, and the size of the text", () => PLAYCED_LOOK.open()); mark(); return PLAYCED_LOOK.onChange(mark);
  }
  const SIZES = [1, 1.15, 1.3, 1.5];
  function textPart(box) {
    const step = by => { const i = SIZES.indexOf(PLAYCED_LOOK.choice.text) + by; if (SIZES[i]) PLAYCED_LOOK.set({ text: SIZES[i] }); }, less = button(box, "barLess", "A\u2212", "Smaller text", () => step(-1)), more = button(box, "barMore", "A+", "Larger text", () => step(1));
    const mark = () => { const v = PLAYCED_LOOK.choice.text; [less, more].forEach(b => { b.title = b.getAttribute("aria-label") + ". Now " + Math.round(v * 100) + "%"; }); less.disabled = v === SIZES[0]; more.disabled = v === SIZES[SIZES.length - 1]; }; mark(); return PLAYCED_LOOK.onChange(mark);
  }
  function screenPart(box) {
    const b = button(box, "barFull", "Full screen", "", () => { if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen().catch(() => { b.textContent = "Not allowed here"; }); }), mark = () => { b.textContent = document.fullscreenElement ? "Leave full screen" : "Full screen"; b.setAttribute("aria-pressed", String(!!document.fullscreenElement)); }; mark(); document.addEventListener("fullscreenchange", mark); return () => document.removeEventListener("fullscreenchange", mark);
  }
  // The weeks of a month: rows of seven days, null outside the month. first: the day a week begins with, 0 for Sunday.
  function weeks(year, month, first) { const start = (new Date(year, month, 1).getDay() - first + 7) % 7, n = new Date(year, month + 1, 0).getDate(), out = []; for (let i = 0; i < start + n; i++) { if (i % 7 === 0) out.push([null, null, null, null, null, null, null]); if (i >= start) out[out.length - 1][i % 7] = i - start + 1; } return out; }
  function firstDay() { try { const l = new Intl.Locale(navigator.language), w = l.getWeekInfo ? l.getWeekInfo() : l.weekInfo; if (w) return w.firstDay % 7; } catch (e) {} return 1; }
  function clockPart(box) {
    const b = button(box, "barClock", "", "", () => pop(b, "barMonth", p => { const now = new Date(); month(p, now.getFullYear(), now.getMonth()); })), mark = () => { const d = new Date(); b.textContent = clock(d) + ", " + d.toLocaleDateString([], { weekday: "short", day: "numeric", month: "short" }); }; b.title = "Show the month"; b.setAttribute("aria-expanded", "false"); mark(); const t = setInterval(mark, 5000); return () => clearInterval(t);
  }
  function month(p, y, m) {
    const d = new Date(y, m, 1), now = new Date(), first = firstDay(), head = make("div", undefined, "monthHead"), grid = make("div", undefined, "month"), go = (id, text, label, by) => { const b = button(head, id, text, label, () => { month(p, new Date(y, m + by, 1).getFullYear(), new Date(y, m + by, 1).getMonth()); document.getElementById(id).focus(); }); return b; };
    go("barMonthBack", "\u2039", "The month before", -1); head.append(make("b", d.toLocaleDateString([], { month: "long", year: "numeric" }))); go("barMonthOn", "\u203a", "The next month", 1); for (let i = 0; i < 7; i++) grid.append(make("small", new Date(2023, 0, 1 + (first + i) % 7).toLocaleDateString([], { weekday: "narrow" })));
    weeks(d.getFullYear(), d.getMonth(), first).flat().forEach(n => { const s = make("span", n === null ? "" : String(n)); if (n === now.getDate() && d.getMonth() === now.getMonth() && d.getFullYear() === now.getFullYear()) { s.className = "today"; s.setAttribute("aria-current", "date"); } grid.append(s); }); p.replaceChildren(head, grid);
  }
  function helpPart(box) { if (window.PLAYCED_HOME) button(box, "citeGo", "Citations", "How to cite PlayCED, and whose work it uses", () => window.PLAYCED_HOME.open("citations")); const a = make("a"); a.id = "fdipAboutLink"; a.href = "#about"; box.append(a); if (window.fdipDoor) window.fdipDoor(a); }
  const OWN = [{ id: "look", name: "Look", says: "Dark, light, high contrast or your own", layer: "adjust", make: lookPart }, { id: "text", name: "Text size", says: "For every tool at once", layer: "adjust", make: textPart }, { id: "screen", name: "Full screen", says: "The whole screen for PlayCED", layer: "system", make: screenPart }, { id: "clock", name: "Clock and month", says: "The time, and a month when you press it", layer: "system", make: clockPart }, { id: "help", name: "About", says: "Citations, version, license and source", layer: "system", make: helpPart }];

  return { LAYERS, add, start, show: on => show(on), parts: OWN, list: () => [...parts.values()].map(p => ({ id: p.id, name: p.name, says: p.says || "", layer: p.layer || "adjust", on: !kept.off.includes(p.id) })), weeks, button };
})();
// ==== BAR END ====
