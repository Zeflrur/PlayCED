// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Cards that float on the home screen: a note, a clock with hands, what this computer is doing, where you were. Each kind is a part of its own that
// can be added, also from faces/own. A card is taken by its top edge or with the arrow keys and stays where it was put. Contract 68.
// Uses: PLAYCED_HANDY (notes), PLAYCED_PROJECTS, the address /api/computer. Used by: faces/home.html, core/fdip_house.js.

// ==== FLOATS BEGIN ====
const PLAYCED_FLOATS = (() => {
  "use strict";
  const kinds = new Map(), MOST = 12, make = (tag, text, cls) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (cls) e.className = cls; if (tag === "button") e.type = "button"; return e; };
  let layer = null, host = null; const shown = new Map(), share = v => typeof v === "number" && isFinite(v) ? Math.max(0, Math.min(1, v)) : 0;

  // A kind: { id, name, says, many?, wide?, make(box, card) }. make fills its box once and may return a function that is called when the card goes. card has
  // { id, data, keep(change), shown() }: data is plain, up to 2,000 signs, and keep() writes it down. Everything in it should have an id, as in the bar.
  function add(kind) {
    if (!kind || !/^[a-zA-Z][\w-]{0,30}$/.test(kind.id || "") || typeof kind.name !== "string" || typeof kind.make !== "function") throw new Error("A card needs id, name and make(box, card).");
    if (kinds.has(kind.id)) throw new Error("There is already a card called " + kind.id + "."); kinds.set(kind.id, kind);
    const touches = kind.id === "computer" ? ["computer"] : kind.id === "note" ? ["saved"] : [];
    const cardReg = typeof PLAYCED_CARD !== "undefined" ? PLAYCED_CARD.shared().register({ cardSchemaVersion: 1, id: "float." + kind.id.toLowerCase().replace(/[^a-z0-9_.-]+/g, "-"), kind: "floating_card", title: kind.name, origin: "builtin", gives: kind.says || kind.name, touches, shows: "home.floats", check: { input: null, expected: kind.id } }, inp => inp === "open" ? Boolean(open(kind.id)) : kind.id) : null;
    if (layer) draw(); return () => { if (cardReg && cardReg.unregister) cardReg.unregister(); kinds.delete(kind.id); if (layer) draw(); };
  }
  // What is kept of a card: { id, kind, x, y, w, h, data }. x and y are shares of the room that is left, so a card at the edge stays there in every window.
  function read(raw) {
    if (!Array.isArray(raw)) return []; const seen = new Set(); return raw.filter(c => c && typeof c === "object" && /^[a-z0-9]{3,20}$/.test(c.id || "") && !seen.has(c.id) && seen.add(c.id) && /^[a-zA-Z][\w-]{0,30}$/.test(c.kind || "")).slice(0, MOST).map(c => {
      let data = {}; try { const t = JSON.stringify(c.data); if (t && t.length <= 2000 && !Array.isArray(c.data)) data = JSON.parse(t) || {}; } catch (e) { /* nothing that can be kept */ } const size = (v, low, high) => typeof v === "number" && v >= low && v <= high ? Math.round(v) : 0; return { id: c.id, kind: c.kind, x: share(c.x), y: share(c.y), w: size(c.w, 120, 900), h: size(c.h, 60, 900), data };
    });
  }
  const list = () => host.cards(), one = id => list().find(c => c.id === id);
  // The corners first, then the places between them: a new card never lands on another one that still stands where it began.
  const SPOTS = [[0, 0], [0, 1], [1, 1], [1, 0], [0, 0.5], [1, 0.5], [0.12, 0.12], [0.12, 0.88], [0.88, 0.88], [0.88, 0.12], [0.3, 0], [0.7, 1]];
  function open(kind) {
    const k = kinds.get(kind), all = list(); if (!k) return null; const had = all.find(c => c.kind === kind); if (had && !k.many) { lit(had.id); return had; } if (all.length >= MOST) { host.say("There is room for " + MOST + " cards. Take one away first."); return null; }
    const spot = SPOTS.find(([x, y]) => !all.some(c => Math.abs(c.x - x) < 0.1 && Math.abs(c.y - y) < 0.15)) || SPOTS[0], card = { id: Date.now().toString(36) + Math.random().toString(36).slice(2, 5), kind, x: spot[0], y: spot[1], w: 0, h: 0, data: {} }; all.push(card); host.remember(); draw(); lit(card.id); return card;
  }
  function lit(id) { const s = shown.get(id); if (!s) return; s.box.classList.add("arrived"); setTimeout(() => s.box.classList.remove("arrived"), 2600); s.box.scrollIntoView({ block: "nearest", inline: "nearest" }); }
  function close(id) { const all = list(), i = all.findIndex(c => c.id === id); if (i < 0) return; const [card] = all.splice(i, 1), name = (kinds.get(card.kind) || {}).name || "The card"; host.remember(); draw(); host.changed(); host.say(name + " is gone.", "Take it back", () => { list().splice(i, 0, card); host.remember(); draw(); host.changed(); }); }
  function drop(id) { const s = shown.get(id); if (!s) return; shown.delete(id); s.tall.disconnect(); if (typeof s.gone === "function") try { s.gone(); } catch (e) { console.error("Card:", e); } s.box.remove(); }

  const narrow = () => matchMedia("(max-width: 760px)").matches, roomOf = box => [Math.max(0, layer.clientWidth - box.offsetWidth), Math.max(0, layer.clientHeight - box.offsetHeight)];
  function lay(id) { const s = shown.get(id), c = one(id); if (!s || !c) return; if (narrow()) { s.box.style.left = s.box.style.top = ""; return; } const [w, h] = roomOf(s.box); s.box.style.left = c.x * w + "px"; s.box.style.top = c.y * h + "px"; }
  function build(c) {
    const k = kinds.get(c.kind), box = make("section", undefined, "float"), head = make("button", undefined, "floatHead"), x = make("button", "\u00d7", "floatShut"), inside = make("div", undefined, "floatIn"); box.dataset.card = c.id; box.dataset.kind = c.kind; box.setAttribute("aria-label", k.name); head.id = "float-" + c.kind + "-" + c.id; head.append(make("i"), make("span", k.name)); head.title = "Drag it anywhere. The arrow keys move it too"; head.setAttribute("aria-label", "Move " + k.name); x.title = "Take it away"; x.setAttribute("aria-label", "Take " + k.name + " away"); x.id = "floatShut-" + c.id; x.addEventListener("click", () => close(c.id));
    box.append(head, x, inside); if (c.w) box.style.width = c.w + "px"; else if (k.wide) box.style.width = "calc(" + k.wide + "px * var(--text, 1))"; if (c.h) inside.style.height = c.h + "px"; layer.append(box); const s = { box, gone: null, tall: new ResizeObserver(() => lay(c.id)) }; shown.set(c.id, s); s.tall.observe(box);      // what it shows may grow, and it stays in the window
    try { s.gone = k.make(inside, { id: c.id, get data() { return (one(c.id) || c).data; }, keep: change => { const now = one(c.id); if (!now) return; const next = Object.assign({}, now.data, change); if (JSON.stringify(next).length <= 2000) { now.data = next; host.remember(); } }, shown: () => !!layer && layer.offsetParent !== null && !document.hidden }); } catch (e) { console.error("Card " + c.kind + ":", e); inside.replaceChildren(make("p", k.name + " did not start.")); }
    let from = null; const top = () => { shown.forEach(o => { o.box.style.zIndex = ""; }); box.style.zIndex = 2; };
    head.addEventListener("pointerdown", e => { if (narrow() || e.button) return; head.setPointerCapture(e.pointerId); from = [e.clientX - box.offsetLeft, e.clientY - box.offsetTop]; box.classList.add("held"); top(); });
    head.addEventListener("pointermove", e => { if (!from) return; const now = one(c.id), [w, h] = roomOf(box); now.x = w ? share((e.clientX - from[0]) / w) : 0; now.y = h ? share((e.clientY - from[1]) / h) : 0; lay(c.id); });
    ["pointerup", "pointercancel"].forEach(n => head.addEventListener(n, () => { if (!from) return; from = null; box.classList.remove("held"); host.remember(); }));
    head.addEventListener("keydown", e => { const go = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]; if (!go) return; e.preventDefault(); const now = one(c.id), [w, h] = roomOf(box), step = e.shiftKey ? 80 : 16; now.x = w ? share(now.x + go[0] * step / w) : 0; now.y = h ? share(now.y + go[1] * step / h) : 0; lay(c.id); host.remember(); });
    if (k.size) { inside.classList.add("sized"); let first = true; new ResizeObserver(() => { if (first || !inside.isConnected) { first = false; return; } const now = one(c.id); if (!now || narrow() || !inside.style.height && !inside.style.width) return; now.w = Math.max(120, Math.min(900, box.offsetWidth)); now.h = Math.max(60, Math.min(900, inside.offsetHeight)); box.style.width = now.w + "px"; inside.style.width = ""; lay(c.id); clearTimeout(s.soon); s.soon = setTimeout(host.remember, 400); }).observe(inside); }
  }
  // A kind that is not here, because its file is gone or safe mode leaves it out, keeps its card for the day it comes back.
  function draw() { const all = list(); shown.forEach((s, id) => { const c = one(id); if (!c || !kinds.has(c.kind)) drop(id); }); all.forEach(c => { if (kinds.has(c.kind) && !shown.has(c.id)) build(c); }); layer.classList.toggle("some", shown.size > 0); all.forEach(c => lay(c.id)); }
  // o: { cards() -> the list that is kept, remember(), changed(): a card came or went, noted(): a note was written, say(text, label, act), go(project),
  // projects(), sideName(id) }.
  function start(element, o) { layer = element; host = o; draw(); new ResizeObserver(() => shown.forEach((s, id) => lay(id))).observe(layer); }

  // --- The kinds that PlayCED brings.
  // A note is one of those in the basket (contract 55), so it is found there as well and stands once.
  function note(box, card) {
    const t = make("textarea"), H = PLAYCED_HANDY; t.id = "floatNote-" + card.id; t.placeholder = "Write something down"; t.setAttribute("aria-label", "Note"); t.maxLength = 20000; const mine = () => H.list().find(n => n.id === card.data.note), show = () => { const n = mine(); if (document.activeElement !== t) t.value = n ? n.text : ""; }; show(); let soon = 0;
    const write = () => { clearTimeout(soon); const had = mine(), text = t.value; if (!text.trim()) { if (had) H.drop(had.id); return host.noted(); } if (had && had.text === text.trim()) return; const n = H.save({ id: had ? had.id : undefined, text, side: "home" }); if (!n) return host.say(H.refusal()); if (n.id !== card.data.note) card.keep({ note: n.id }); host.noted(); };
    t.addEventListener("input", () => { clearTimeout(soon); soon = setTimeout(write, 500); }); t.addEventListener("blur", write); window.addEventListener("pagehide", write); const other = e => { if (e.key === H.KEEP) show(); }; window.addEventListener("storage", other); box.append(t); return () => { write(); window.removeEventListener("pagehide", write); window.removeEventListener("storage", other); };
  }
  // The hands of a clock, in degrees from the top: hour, minute, second.
  const hands = (h, m, s) => [((h % 12) + m / 60) * 30, (m + s / 60) * 6, s * 6];
  function partsIn(zone, d) { const f = new Intl.DateTimeFormat("en-GB", Object.assign({ hour: "numeric", minute: "numeric", second: "numeric", hourCycle: "h23" }, zone ? { timeZone: zone } : {})), p = Object.fromEntries(f.formatToParts(d).map(x => [x.type, +x.value])); return [p.hour, p.minute, p.second]; }
  function clock(box, card) {
    const NS = "http://www.w3.org/2000/svg", svg = document.createElementNS(NS, "svg"), put = (tag, o, into = svg) => { const e = document.createElementNS(NS, tag); Object.entries(o).forEach(([k, v]) => e.setAttribute(k, v)); into.append(e); return e; }, says = make("div", undefined, "clockSays"), where = make("select"); svg.setAttribute("viewBox", "-50 -50 100 100"); svg.setAttribute("role", "img"); svg.id = "floatClock-" + card.id; svg.classList.add("dial");
    put("circle", { r: 48, class: "face" }); for (let i = 0; i < 60; i++) put("line", { x1: 0, x2: 0, y1: i % 5 ? -45 : -42, y2: -46, class: i % 5 ? "tick" : "tick hour", transform: "rotate(" + i * 6 + ")" }); [12, 3, 6, 9].forEach((n, i) => { const a = i * Math.PI / 2, e = put("text", { x: 34 * Math.sin(a), y: -34 * Math.cos(a) + 3.6, "text-anchor": "middle" }); e.textContent = n; });
    const arms = [["hourHand", 26], ["minuteHand", 38], ["secondHand", 41]].map(([cls, l]) => put("line", { x1: 0, y1: cls === "secondHand" ? 8 : 4, x2: 0, y2: -l, class: cls })); put("circle", { r: 2.4, class: "pin" });
    const zones = () => { try { return Intl.supportedValuesOf("timeZone"); } catch (e) { return ["UTC", "America/New_York", "Europe/London", "Europe/Berlin", "Asia/Tokyo"]; } }; let zone = typeof card.data.zone === "string" ? card.data.zone : ""; try { if (zone) partsIn(zone, new Date()); } catch (e) { zone = ""; } where.id = "floatZone-" + card.id; where.setAttribute("aria-label", "Time of which place");
    const fillZones = () => { if (where.options.length > 2) return; const l = zones().map(z => { const o = make("option", z.replace(/_/g, " ").replace("/", ": ")); o.value = z; return o; }); where.replaceChildren(where.options[0], ...l); where.value = zone; }, here = make("option", "Here"); here.value = ""; where.append(here); if (zone) { const o = make("option", zone.replace(/_/g, " ").replace("/", ": ")); o.value = zone; where.append(o); where.value = zone; } where.addEventListener("pointerdown", fillZones); where.addEventListener("focus", fillZones); where.addEventListener("change", () => { zone = where.value; card.keep({ zone }); tick(); });
    let minute = ""; function tick() { const d = new Date(), t = partsIn(zone, d), a = hands(...t); arms.forEach((e, i) => e.setAttribute("transform", "rotate(" + a[i].toFixed(2) + ")")); const o = zone ? { timeZone: zone } : {}, words = d.toLocaleTimeString([], Object.assign({ hour: "2-digit", minute: "2-digit" }, o)) + ", " + d.toLocaleDateString([], Object.assign({ weekday: "short", day: "numeric", month: "short" }, o)); if (words !== minute) { minute = words; says.textContent = words; svg.setAttribute("aria-label", words); } }
    box.append(svg, says, where); tick(); const t = setInterval(tick, 1000); return () => clearInterval(t);
  }
  const size = n => n >= 1e12 ? (n / 1e12).toFixed(1) + " TB" : n >= 1e9 ? (n / 1e9).toFixed(n < 1e10 ? 1 : 0) + " GB" : Math.round(n / 1e6) + " MB", lasts = s => s < 90 ? s + " s" : s < 5400 ? Math.round(s / 60) + " min" : (s / 3600).toFixed(s < 36000 ? 1 : 0) + " h";
  // One line for each value the computer tells, and the last minute of the ones that change quickly.
  function lines(d) {
    const out = [], pct = v => Math.round(v) + "%", add_ = (id, name, share_, words) => out.push({ id, name, share: share_, words }); if (typeof d.busy === "number") add_("busy", "Processor", d.busy / 100, pct(d.busy) + " of " + d.cores + (d.cores === 1 ? " core" : " cores")); else if (typeof d.load === "number") add_("load", "Load", Math.min(1, d.load / 100), pct(d.load) + " of " + d.cores + " cores");
    if (typeof d.graphics === "number") add_("graphics", "Graphics", d.graphics / 100, pct(d.graphics)); if (d.memory) add_("memory", "Memory", 1 - d.memory.free / d.memory.total, size(d.memory.total - d.memory.free) + " of " + size(d.memory.total)); if (d.disk) add_("disk", "Disk", 1 - d.disk.free / d.disk.total, size(d.disk.free) + " free"); if (typeof d.warmth === "number") add_("warmth", "Warmth", Math.min(1, d.warmth / 100), Math.round(d.warmth) + " \u00b0C"); if (d.battery) add_("battery", "Battery", d.battery.percent / 100, pct(d.battery.percent) + (d.battery.charging ? ", plugged in" : "")); return out;
  }
  function computer(box, card) {
    const table = make("div", undefined, "meters"), foot = make("p", "", "floatFoot"), past = { busy: [], graphics: [], memory: [], load: [] }; table.id = "floatComputer-" + card.id; box.append(table, foot); let wait = 0, off = false;
    async function look() {
      if (off) return; if (card.shown()) try {
        const d = await (await fetch("/api/computer")).json(), rows = lines(d); table.replaceChildren(...rows.flatMap(r => { const bar = make("i", undefined, "meter"), fillIn = make("b"); fillIn.style.width = (r.share * 100).toFixed(1) + "%"; if (r.id === "battery" ? r.share < 0.15 : r.share > 0.9) bar.classList.add("high"); bar.append(fillIn); if (past[r.id]) { past[r.id].push(r.share); if (past[r.id].length > 30) past[r.id].shift(); const NS = "http://www.w3.org/2000/svg", s = document.createElementNS(NS, "svg"), p = document.createElementNS(NS, "polyline"); s.setAttribute("viewBox", "0 0 29 10"); s.setAttribute("preserveAspectRatio", "none"); s.setAttribute("aria-hidden", "true"); p.setAttribute("points", past[r.id].map((v, i) => (29 - past[r.id].length + 1 + i) + "," + (9.5 - 9 * v).toFixed(2)).join(" ")); s.append(p); bar.append(s); } const words = make("span", r.words); words.id = "floatComputer-" + r.id + "-" + card.id; return [make("span", r.name), bar, words]; }));
        foot.textContent = d.system + ". PlayCED runs for " + lasts(d.playced.seconds) + (d.playced.memory ? " and holds " + size(d.playced.memory) : "") + "."; if (!rows.length) foot.textContent = "This system does not tell.";
      } catch (e) { foot.textContent = "PlayCED does not answer. Is it still running?"; } if (!off) wait = setTimeout(look, 2000);
    } look(); return () => { off = true; clearTimeout(wait); };
  }
  function goOn(box, card) { const show = () => { const l = host.projects().slice(0, 4); box.replaceChildren(...(l.length ? l.map((p, i) => { const b = make("button", undefined, "handy"); b.id = "floatGo" + i + "-" + card.id; b.append(make("b", p.name), make("small", host.sideName(p.side) + ", " + new Date(p.at).toLocaleDateString([], { day: "numeric", month: "short" }))); b.addEventListener("click", () => host.go(p)); return b; }) : [make("p", "What you keep as a project stands here.")])); }; show(); const t = setInterval(() => { if (card.shown()) show(); }, 4000); return () => clearInterval(t); }
  const OWN = [{ id: "note", name: "Note", says: "A few words that stay in sight. The basket has them too", many: true, wide: 230, size: true, make: note }, { id: "clock", name: "Clock", says: "With hands, and for another place if you like", many: true, wide: 190, make: clock }, { id: "computer", name: "This computer", says: "How busy it is, its memory, disk, warmth and battery", wide: 290, make: computer }, { id: "goon", name: "Go on", says: "The projects you kept last", wide: 230, make: goOn }]; OWN.forEach(add);

  return { add, read, start, open, close, draw, kinds: () => [...kinds.values()], hands, partsIn, lines, MOST };
})();
// ==== FLOATS END ====
