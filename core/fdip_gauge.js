// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// What a page shows of the engine of wheels: its settings, the picture of its wheels, what it says when it is done, and which hardware of this
// computer may help which card. The first belong to a piece of work and are kept with it; the last belongs to the computer. Contracts 55 and 56.
// Uses: core/fdip_wheel.js, core/fdip_look.js, and the kernel for a formula as an order. Used by: faces/bodies.html, faces/engine.html.

// ==== GAUGE BEGIN ====
const PLAYCED_GAUGE = (() => {
  "use strict";
  const W = PLAYCED_WHEEL, TURN = 2 * Math.PI, KEEP = "playced_engine_v1", STROKES = [[5000, "Short"], [20000, "Usual"], [100000, "Long"]], PACES = [[0, "As fast as it goes"], [30, "Slow enough to see"], [250, "One by one"]];
  const make = (tag, text, cls) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (cls) e.className = cls; if (tag === "button") e.type = "button"; return e; }, big = v => v >= 1e6 ? (v / 1e6).toLocaleString("en-US", { maximumFractionDigits: 1 }) + " million" : v >= 1000 ? Math.round(v / 1000) + " thousand" : String(Math.round(v));
  function choice(id, name, items, get, set, wide) { const f = make("div", undefined, "field " + (wide || "half")), l = make("label", name), s = make("select"); s.id = id; l.htmlFor = id; items.forEach(([v, t]) => { const o = make("option", t); o.value = String(v); s.append(o); }); const show = () => { s.value = String(get()); }; s.addEventListener("change", () => set(items.find(x => String(x[0]) === s.value)[0])); show(); f.append(l, s); f.show = show; return f; }
  function tick(id, name, get, set, help) { const f = make("div", undefined, "field tick"), l = make("label", name), n = make("input"); n.type = "checkbox"; n.id = id; l.htmlFor = id; const show = () => { n.checked = get(); }; n.addEventListener("change", () => set(n.checked)); show(); f.append(l, n); if (help) f.append(make("small", help)); f.show = show; return f; }

  // --- Settings. start(): the usual ones. take(raw, into): what was kept or arrives, known fields only and each in its range.
  const start = () => ({ cylinders: 4, pattern: "row", own: "1-3-4-2", stroke: 20000, wheels: 3, drive: "side", counter: false, pace: 0 });
  function take(e, into) {
    if (!e || typeof e !== "object") return into; const num = (k, lo, hi) => { if (Number.isInteger(e[k]) && e[k] >= lo && e[k] <= hi) into[k] = e[k]; }, one = (k, list) => { if (list.includes(e[k])) into[k] = e[k]; };
    num("cylinders", 1, W.MOST); num("wheels", 1, 4); one("pattern", W.PATTERNS.map(p => p.id).concat("own")); one("stroke", STROKES.map(x => x[0])); one("drive", ["side", "series"]); one("pace", PACES.map(x => x[0])); if (typeof e.counter === "boolean") into.counter = e.counter; if (typeof e.own === "string") into.own = e.own.slice(0, 120); return into;
  }
  // What the choice of a pattern, a list like 1-3-4-2 or a formula comes to: { order, says }. says is empty when all is well.
  function order(K, e) {
    const n = e.cylinders, plain = says => ({ order: W.PATTERNS[0].of(n), says }), p = W.PATTERNS.find(x => x.id === e.pattern); if (p) return !p.only || p.only.includes(n) ? { order: p.of(n), says: "" } : plain(p.name + " needs " + p.only.join(" or ") + " cylinders.");
    if (/^[\d\s,;>.-]+$/.test(e.own)) { const v = W.readOrder(e.own, n); return v ? { order: v, says: "" } : plain("Name every cylinder from 1 to " + n + " once."); } const f = K.parseExpr(e.own), odd = f.ok && [...f.names].find(x => !["k", "n"].includes(x)); if (!f.ok || odd || f.type !== "num") return plain(odd ? "It knows k, the cylinder, and n, how many there are; not " + odd + "." : f.message || "A number is needed.");
    const run = K.compileExpr(f.tree); return { order: W.by(n, (k, all) => { const v = run({ k, n: all }); return Number.isFinite(v) ? v : 0; }), says: "" };
  }
  // The controls. changed(what, later): after every change; later is true while somebody is still typing.
  function panel(e, changed) {
    const box = make("div"), fill = () => box.replaceChildren(...rows()), go = (k, again) => v => { e[k] = v; if (again) fill(); changed(k, false); }, cores = navigator.hardwareConcurrency || 0;
    const rows = () => [choice("e-cylinders", "Cylinders", Array.from({ length: W.MOST }, (_, i) => [i + 1, String(i + 1)]), () => e.cylinders, go("cylinders", true)), choice("e-pattern", "They fire", W.PATTERNS.map(p => [p.id, p.name]).concat([["own", "In my own order"]]), () => e.pattern, go("pattern", true)),
      ...(e.pattern === "own" ? [(() => { const f = make("div", undefined, "field wide"), l = make("label", "A list, or a formula for cylinder k of n"), i = make("input"); i.id = "e-own"; l.htmlFor = i.id; i.spellcheck = false; i.value = e.own; i.addEventListener("input", () => { e.own = i.value.slice(0, 120); changed("own", true); }); f.append(l, i, make("small", "Such as 1-3-4-2, or (k * phi) % 1. The smallest number fires first.")); return f; })()] : []),
      choice("e-stroke", "Work in one firing", STROKES, () => e.stroke, go("stroke")), choice("e-pace", "Speed", PACES, () => e.pace, go("pace")), choice("e-wheels", "Wheels", [[1, "One for all"], [2, "Two"], [3, "Three"], [4, "As many as useful"]], () => e.wheels, go("wheels")), choice("e-drive", "They run", [["side", "Beside each other"], ["series", "One after another"]], () => e.drive, go("drive")),
      choice("e-helpers", "Helpers", [["", "Automatic (" + usual() + ")"], [0, "None"], ...[1, 2, 3, 4, 6, 8].map(n => [n, String(n)])], () => hardware().helpers === null ? "" : hardware().helpers, v => { const h = hardware(); h.helpers = v === "" ? null : v; keep(h); changed("helpers", false); }),
      tick("e-counter", "Check with a counter wheel", () => e.counter, go("counter"), "It does everything once more in the opposite order and without any help from hardware. Both have to come to the same result."),
      make("p", "Each wheel has a thread of its own, so the page stays smooth while it works; helpers do pieces for all wheels." + (cores ? " This computer can run " + cores + " threads at once; more than that share." : "") + " The order, the speed and the helpers decide when something is ready, never what comes out.")];
    fill(); return box;
  }

  // --- The hardware of this computer: how many helpers (null: as many as fit) and which lanes each card may use. It is kept in this browser and is no part of a project.
  const usual = () => W.helpers(navigator.hardwareConcurrency || 0), fresh = () => ({ helpers: null, lanes: {} });
  function hardware() { let raw = null; try { raw = JSON.parse(localStorage.getItem(KEEP)); } catch (e) {} const h = fresh(); if (!raw || typeof raw !== "object") return h; if (Number.isInteger(raw.helpers) && raw.helpers >= 0 && raw.helpers <= 16) h.helpers = raw.helpers; Object.entries(raw.lanes || {}).slice(0, 60).forEach(([id, l]) => { if (/^\w{1,30}$/.test(id) && l && typeof l === "object") { h.lanes[id] = {}; Object.keys(W.USUAL).forEach(k => { if (typeof l[k] === "boolean") h.lanes[id][k] = l[k]; }); } }); return h; }
  const keep = h => { try { localStorage.setItem(KEEP, JSON.stringify(h)); } catch (e) {} }, lanes = id => Object.assign({}, W.USUAL, hardware().lanes[id]), helpers = () => { const h = hardware().helpers; return h === null ? usual() : h; };
  function allow(id, lane, yes) { const h = hardware(); h.lanes[id] = Object.assign({}, h.lanes[id], { [lane]: yes }); keep(h); }
  // then() is called when another page of PlayCED changes it.
  const listen = then => window.addEventListener("storage", e => { if (e.key === KEEP) then(); });

  // --- What it says when it rests. names(id): what a card is called.
  const LANE = { cores: s => s.helpers + (s.helpers === 1 ? " helper" : " helpers"), native: () => "machine code", chip: () => "the graphics chip" };
  function words(s, e, seq, names) {
    const ord = seq.map(i => i + 1).join("-"); if (!s.rests) return "Firing in the order " + ord + "." + (s.note ? " " + s.note : ""); const used = Object.keys(LANE).filter(l => s.cards.some(c => c.fired && c.used && c.used[l] === "")).map(l => LANE[l](s)), lost = s.cards.map(c => c.fired && c.used && c.used.chip).find(Boolean), c = s.check; let out = "Firing order " + ord + ". " + (!s.work ? s.cards.some(c => c.state === "asks") ? "It waits for your answer." : "Nothing had to be worked out again." : big(s.work) + " steps of work in " + s.turns + (s.turns === 1 ? " turn" : " turns") + (used.length ? ", with " + (used.length > 1 ? used.slice(0, -1).join(", ") + " and " + used[used.length - 1] : used[0]) : "") + ".");
    if (lost) out += " The graphics chip was not used: " + lost + "."; if (c) out += c.same ? c.near ? " The counter wheel came to the same result: " + c.near.map(x => names(x.id) + " within " + (100 * x.off).toFixed(x.off < 0.001 ? 3 : 2) + "%, as the graphics chip rounds differently").join(", ") + (c.follow.length ? ", and " + c.follow.map(names).join(", ") + " with it" : "") + "; everything else in every bit." : " The counter wheel came to the same result in every bit." : " The counter wheel disagrees about: " + c.odd.map(names).join(", ") + ". Do not rely on this result."; return out + (s.note ? " " + s.note : "");
  }

  // --- The audit of the engine is the counter wheel (contract 65): everything once more, the other way round and without any help. box: where the line stands;
  // what(): the question in words; go(): called after the counter wheel was switched on. Every answer is written down in Saved, once.
  let noted = "";
  function audit(box, s, e, { what, go, names }) {
    const c = s.check, make = PLAYCED_LOOK.make, some = s.rests && s.cards.some(x => x.state === "done"); if (!some) return box.replaceChildren(); if (!c) { if (e.counter) return box.replaceChildren(make("span", "Auditing...", "color:var(--soft);")); const b = make("button", "Audit it", "padding:2px 10px;font-size:12px;margin-left:8px;"); b.id = "engineAuditGo"; b.title = "A counter wheel works it out once more, the other way round and without any help"; b.addEventListener("click", () => { e.counter = true; go(); }); return box.replaceChildren(make("span", "Not audited yet.", "color:var(--soft);"), b); }
    const says = c.same ? "The counter wheel came to the same result." : "The two wheels disagree about " + c.odd.map(names).join(", ") + ". Nobody is right by default: the rule, the layer and both wheels are in question."; box.replaceChildren(make("span", (c.same ? "\u2713 Audited. " : "? ") + says, "color:" + (c.same ? "var(--good-ink)" : "var(--warn)") + ";"));
    const line = what(), key = line + "|" + c.same + "|" + s.work; if (key !== noted && s.cards.some(x => x.fired) && typeof PLAYCED_SAVED !== "undefined") { noted = key; PLAYCED_SAVED.log("Audits", { at: new Date().toISOString(), playced: (window.FDIP_ABOUT || {}).version || "", what: line, state: c.same ? "holds" : "open", says, ways: [{ id: "counter wheel", ok: c.same, found: c.same ? [] : c.odd.map(names), numbers: (c.near || []).map(x => [names(x.id), "within " + x.off]) }] }); }
  }

  // --- A long calculation is not begun unasked, and whatever works can be stopped. It says what it would take; nothing is cut short in silence.
  // The time is a guess from 5 billionths of a second for a step, so it is told in round words.
  const steps = n => n < 1e9 ? big(n) : n < 1e15 ? Math.round(n / 1e9).toLocaleString("en-US") + " thousand million" : "more than a million times a thousand million";
  function span(n, men) { const t = n * 5e-9 / Math.max(1, men), about = (v, word) => "about " + Math.round(v) + " " + word + (Math.round(v) === 1 ? "" : "s"); return t < 90 ? "about a minute" : t < 5400 ? about(t / 60, "minute") : t < 172800 ? about(t / 3600, "hour") : t < 6e7 ? about(t / 86400, "day") : "years"; }
  // guard(box, does): what stands in box. does: { names(id), yes(row), lower(row) or null, stop(), go() }. Gives show(state, halted), to call whenever something changed.
  function guard(box, { names, yes, lower, stop, go }) {
    let shown = "", since = 0, last = null; const button = (id, text, run, cls) => { const b = make("button", text, cls); b.id = id; b.addEventListener("click", run); return b; };
    return function show(s, halted) {
      last = [s, halted]; const t = performance.now(), works = !halted && !s.rests; if (!works) since = 0; else if (!since) { since = t; setTimeout(() => show(...last), 1050); } const long = works && t - since > 1000, asks = halted ? [] : s.cards.filter(c => c.state === "asks"), key = JSON.stringify([!!halted, long, asks.map(c => [c.id, c.ask])]); if (key === shown) return; shown = key; box.hidden = !halted && !long && !asks.length; const rows = [];
      if (halted) rows.push(make("p", "Stopped. Nothing works in the background."), button("guardGo", "Go on", go)); if (long) rows.push(make("p", "It works, and draws power, until it is done or you stop it."), button("guardStop", "Stop", stop));
      asks.forEach(c => { const d = make("div"), men = Math.max(1, helpers()), r = make("div", undefined, "row"), less = lower(c); d.dataset.asks = c.id; d.append(make("p", "\"" + names(c.id) + "\" has not begun. It could take " + steps(c.cost) + " steps: " + span(c.cost, men) + " on a computer like this, with " + (men === 1 ? "one core" : men + " cores") + " at full power. That drains a battery. You can also save it as a file and open it on a stronger computer.")); r.append(button("yes-" + c.id, "Work it out", () => yes(c), "primary")); if (less) r.append(button("less-" + c.id, "One degree lower", less)); d.append(r); rows.push(d); }); box.replaceChildren(...rows);
    };
  }

  // --- The picture. pulse(): remembers which cylinder fired when; seen(more) takes what the engine tells.
  const pulse = () => { const p = { hot: new Map(), last: {}, seen: more => { more.did.forEach(([c]) => p.hot.set(more.wheel + "," + c, performance.now())); if (more.did.length) p.last[more.wheel] = more.did[more.did.length - 1][0]; }, live: t => [...p.hot.values()].some(x => t - x < 500) }; return p; };
  // The wheels: a circle for each cylinder, in the middle the one that fired last. Full means its work is done.
  // flash: what pulse() keeps; settings: cylinders and counter; seq: the order of firing.
  function picture(c, { state, settings, seq, flash }) {
    const k = Math.min(2, devicePixelRatio || 1), w = c.clientWidth, h = c.clientHeight; if (!w || !state) return; if (c.width !== Math.round(w * k) || c.height !== Math.round(h * k)) { c.width = Math.round(w * k); c.height = Math.round(h * k); } const g = c.getContext("2d"); g.setTransform(k, 0, 0, k, 0, 0); g.clearRect(0, 0, w, h); const all = state.wheels + (settings.counter ? 1 : 0), n = settings.cylinders, wide = w / all, t = performance.now();
    for (let i = 0; i < all; i++) { const counter = i >= state.wheels, x = wide * (i + 0.5), y = h / 2 - 8, most = Math.min(wide / 2 - 5, h / 2 - 16), r = Math.min(12, Math.max(5, most * (n > 1 ? Math.sin(Math.PI / n) * 0.8 / (1 + Math.sin(Math.PI / n) * 0.8) : 0.3))), R = most - r, rows = state.cards.filter(q => counter || q.wheel === i), spot = j => { const a = -TURN / 4 + j * TURN / n; return [x + R * Math.cos(a), y + R * Math.sin(a)]; }, live = flash.last[i]; g.strokeStyle = PLAYCED_LOOK.color("grid", 0.35); g.lineWidth = 1.2; g.beginPath(); seq.forEach((s, j) => { const p = spot(s); j ? g.lineTo(...p) : g.moveTo(...p); }); if (n > 2) g.closePath(); g.stroke(); if (live !== undefined && live < n) { g.strokeStyle = PLAYCED_LOOK.color("mark", 0.8); g.lineWidth = 3; g.beginPath(); g.moveTo(x, y); g.lineTo(...spot(live)); g.stroke(); } g.fillStyle = PLAYCED_LOOK.color("edge"); g.beginPath(); g.arc(x, y, 4, 0, TURN); g.fill();
      for (let j = 0; j < n; j++) { const mine = rows.filter(q => q.seat === j && q.state !== "off"), hot = Math.max(0, 1 - (t - (flash.hot.has(i + "," + j) ? flash.hot.get(i + "," + j) : -Infinity)) / 450), done = mine.length && mine.every(q => q.state === "done"), bad = mine.some(q => q.state === "failed"), [px, py] = spot(j); g.beginPath(); g.arc(px, py, r + hot * 3, 0, TURN); g.fillStyle = PLAYCED_LOOK.color("paper"); g.fill(); g.fillStyle = hot ? PLAYCED_LOOK.color("mark", 0.35 + 0.65 * hot) : bad ? PLAYCED_LOOK.color("keep") : PLAYCED_LOOK.color("unit", done ? 0.85 : mine.length ? 0.3 : 0); g.fill(); g.strokeStyle = PLAYCED_LOOK.color(mine.length ? "unit" : "grid", mine.length ? 1 : 0.6); g.lineWidth = 1.5; g.stroke(); g.fillStyle = done && !hot ? PLAYCED_LOOK.color("paper") : PLAYCED_LOOK.color("ink"); g.font = (r > 8 ? 11 : 9) + "px system-ui, sans-serif"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(String(j + 1), px, py + 0.5); }
      g.fillStyle = PLAYCED_LOOK.color("soft"); g.font = "11.5px system-ui, sans-serif"; g.textAlign = "center"; g.textBaseline = "alphabetic"; g.fillText(counter ? "Counter" : all > 1 ? "Wheel " + (i + 1) : "One wheel", x, h - 5); }
    c.setAttribute("aria-label", all + (all === 1 ? " wheel" : " wheels") + " with " + n + (n === 1 ? " cylinder" : " cylinders") + ", firing in the order " + seq.map(i => i + 1).join("-") + ".");
  }
  return { KEEP, STROKES, PACES, make, big, choice, tick, start, take, order, panel, hardware, keep, lanes, helpers, usual, allow, listen, words, audit, guard, steps, span, pulse, picture };
})();
// ==== GAUGE END ====
