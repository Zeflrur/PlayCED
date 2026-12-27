// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// A wheel of cylinders that works through cards. Each card is one layer of a picture or an answer, and says what it needs. The cylinders fire in
// the order you choose, each firing does a fixed amount of work, and only cards whose question changed fire at all. The order decides when
// something is ready and never what comes out. Several wheels can run beside each other, each in a thread of its own. Contract 51.
// Used by: core/fdip_scene.js, faces/bodies.html, and any page of your own.

// ==== WHEEL BEGIN ====
const PLAYCED_WHEEL = (() => {
  "use strict";
  const MOST = 12, PHI = (1 + Math.sqrt(5)) / 2, list = n => Array.from({ length: n }, (_, i) => i);
  // --- The order of firing: a list with every cylinder once. by(rule) sorts them by a number that a rule gives for cylinder 1, 2, 3 and so on.
  const by = (n, rule) => list(n).map(i => [rule(i + 1, n), i]).sort((a, b) => a[0] - b[0] || a[1] - b[1]).map(x => x[1]);
  const PATTERNS = [
    { id: "row", name: "One after another", of: n => list(n) }, { id: "skip", name: "Every second one", of: n => by(n, k => k % 2 ? k : k + n) },
    { id: "ends", name: "From both ends", of: n => by(n, k => Math.min(2 * k - 1, 2 * (n - k) + 2)) }, { id: "golden", name: "Golden steps", of: n => by(n, k => (k * PHI) % 1) },
    { id: "four", name: "As in a car engine", only: [4, 6], of: n => (n === 6 ? [1, 5, 3, 6, 2, 4] : [1, 3, 4, 2]).map(k => k - 1) }
  ];
  // "1-3-4-2" -> [0, 2, 3, 1], or null when a cylinder is missing or named twice.
  function readOrder(text, n) { const v = String(text).split(/[^0-9]+/).filter(Boolean).map(x => +x - 1); return v.length === n && new Set(v).size === n && v.every(i => i >= 0 && i < n) ? v : null; }

  // --- A print of a result: 16 letters that are the same only when every number in it is. For comparing, not for safety.
  function print(value) {
    let a = 0x811c9dc5, b = 0x9e3779b9; const eat = x => { a = Math.imul(a ^ x, 0x01000193); b = Math.imul(b ^ x, 0x85ebca6b); b ^= b >>> 13; }, text = s => { for (let i = 0; i < s.length; i++) eat(s.charCodeAt(i)); eat(0); };
    (function walk(v) { if (ArrayBuffer.isView(v)) { const u = new Uint8Array(v.buffer, v.byteOffset, v.byteLength), n = u.length - u.length % 4, w = v.byteOffset % 4 ? null : new Int32Array(v.buffer, v.byteOffset, n / 4); text(v.constructor.name + v.length); if (w) w.forEach(eat); else for (let i = 0; i < n; i += 4) eat(u[i] | u[i + 1] << 8 | u[i + 2] << 16 | u[i + 3] << 24); for (let i = n; i < u.length; i++) eat(u[i]); } else if (Array.isArray(v)) { text("[" + v.length); v.forEach(walk); } else if (v && typeof v === "object") { text("{"); Object.keys(v).sort().forEach(k => { text(k); walk(v[k]); }); } else text(typeof v + String(v)); })(value);
    return [a, b].map(x => (x >>> 0).toString(16).padStart(8, "0")).join("");
  }

  // --- One wheel. A card is { id, name, needs: [ids], maybe?: [ids], degrees: [{ name }], reads(input) -> plain data, *run(job) }. job has what
  // reads() gave, the degree from 1 up, and the results it needs under their ids. run yields how much it did since the last time, in small steps, and returns a result.
  // needs: it waits for these. maybe: it waits for these when they are on, and does without them when they are off.
  function wheel(cards) {
    const all = new Map(cards.map(c => [c.id, { card: c, state: "off", key: "", it: null, ops: 0, fired: 0, value: null, print: "", degree: 0, seat: 0, why: "", fresh: false }])); let input = {}, set = { cylinders: 4, order: list(4), stroke: 20000, cards: {} }, at = 0, turns = 0, stops = [];
    const wants = s => (s.card.needs || []).concat((s.card.maybe || []).filter(id => all.has(id) && all.get(id).state !== "off")), key = s => JSON.stringify([s.card.id, s.degree, s.card.reads ? s.card.reads(input) : null, wants(s).map(id => all.has(id) ? all.get(id).key : "?")]);
    // A new question. Cards for which nothing changed keep their result and do not fire.
    function ask(next, how) {
      input = next; set = Object.assign({}, set, how); set.cylinders = Math.max(1, Math.min(MOST, Math.round(set.cylinders))); if (!set.order || set.order.length !== set.cylinders) set.order = list(set.cylinders); at = 0; turns = 0; stops = [];
      let i = 0; all.forEach((s, id) => { const c = set.cards[id] || {}; if (c.on === false) { Object.assign(s, { state: "off", it: null, value: null, key: "", print: "", why: "" }); return; } if (s.state === "off") s.state = "waits"; s.degree = Math.max(1, Math.min(s.card.degrees.length, c.degree || 1)); s.seat = (c.seat >= 0 ? c.seat : i) % set.cylinders; i++; });
      all.forEach(s => { s.ops = 0; s.fired = 0; }); sort();
    }
    function sort() {      // which cards have to work anew. A card stands behind those it needs, so one pass is enough
      all.forEach((s, id) => {
        if (s.state === "off") return; const need = wants(s), lost = need.find(n => !all.has(n) || ["off", "failed", "lacks"].includes(all.get(n).state)); if (lost) { Object.assign(s, { state: "lacks", why: lost, it: null, value: null, key: "", print: "" }); return; }
        const k = key(s); if (k !== s.key) Object.assign(s, { key: k, state: "waits", it: null, value: null, print: "", why: "", fresh: false }); if (s.state === "lacks") s.state = "waits"; if (s.state === "waits" && need.every(n => all.get(n).state === "done")) s.state = "ready";
      });
    }
    // The next cylinder in the order that has something to do does one stroke. A cylinder without work is passed over. null: all rest.
    function fire() {
      for (let n = 0; n < set.cylinders; n++) {
        const cylinder = set.order[at]; at = (at + 1) % set.cylinders; if (!at) turns++; const s = [...all.values()].find(x => x.seat === cylinder && (x.state === "ready" || x.state === "works")); if (!s) continue; const id = s.card.id; let did = 0;
        try {
          if (!s.it) { const job = { input: s.card.reads ? JSON.parse(JSON.stringify(s.card.reads(input))) : null, degree: s.degree }; wants(s).forEach(k => { job[k] = all.get(k).value; }); s.it = s.card.run(job); s.state = "works"; }
          while (did < set.stroke) { const r = s.it.next(); if (r.done) { s.value = r.value === undefined ? null : r.value; s.state = "done"; s.print = print(s.value); s.it = null; s.fresh = true; break; } did += Math.max(1, r.value || 0); }
        } catch (e) { Object.assign(s, { state: "failed", why: String(e && e.message || e), it: null, value: null }); }
        s.ops += did; s.fired++; if (s.state !== "works") sort(); return { cylinder, id, did, state: s.state };
      }
      return null;
    }
    const rests = () => ![...all.values()].some(s => s.state === "ready" || s.state === "works");
    // What a person or another program wants to know. record: enough to do the same again.
    const report = () => ({ turns, rests: rests(), cards: [...all.values()].map(s => ({ id: s.card.id, state: s.state, why: s.why, degree: s.degree, seat: s.seat, ops: s.ops, fired: s.fired, print: s.print })) });
    return { ask, fire, rests, report, value: id => all.get(id) ? all.get(id).value : null, fresh: () => { const out = {}; all.forEach((s, id) => { if (s.fresh) { out[id] = s.value; s.fresh = false; } }); return out; }, run: () => { while (fire()); return report(); } };
  }

  // --- Which cards belong together: whoever needs another stands on the same wheel, so nothing is waited for from outside.
  function chains(cards) { const of = new Map(); cards.forEach(c => { const mine = (c.needs || []).concat(c.maybe || []).map(id => of.get(id)).filter(Boolean), one = mine[0] || []; mine.slice(1).forEach(x => { if (x !== one) x.splice(0).forEach(id => { one.push(id); of.set(id, one); }); }); one.push(c.id); of.set(c.id, one); }); return [...new Set(of.values())]; }

  // --- The other end of a thread: a wheel that listens. It looks up now and then for a new question; how often changes nothing in a result.
  // pace: so many milliseconds between two firings, to watch it; 0 is as fast as it goes.
  function serve(cards, post) {
    const w = wheel(cards); let stamp = 0, going = false, pace = 0;
    const loop = () => { const end = performance.now() + 24, did = []; let f = true; while (performance.now() < end && (f = w.fire())) { if (did.length < 40) did.push([f.cylinder, f.id]); if (pace) break; } const r = w.report(); post({ stamp, report: r, did, values: w.fresh() }); going = !r.rests; if (going) setTimeout(loop, pace); };
    return m => { if (m.stop) { going = false; return; } stamp = m.stamp; pace = m.pace || 0; w.ask(m.input, m.how); if (!going) { going = true; setTimeout(loop, 0); } };
  }

  // --- The engine: all cards, spread over wheels. code: the text of a worker that calls PLAYCED_WHEEL.serve; without it, or when the browser has no
  // threads, the wheels turn in the page itself, in short pieces, with the same results.
  // how: { wheels: 1 to 4, drive: "side" (all at once) or "series" (one wheel after another), counter: also run every card on one more wheel, in the
  // opposite order, and compare }, and everything that a wheel takes. onChange(state) is told after every piece of work.
  function engine({ cards, code, onChange }) {
    const own = chains(cards); let how = null, input = null, stamp = 0, wheels = [], values = {}, prints = {}, slow = "", seen = {};
    const start = (ids, counter) => {
      const mine = cards.filter(c => ids.includes(c.id)), x = { ids, counter, report: null, did: [], asked: 0, thread: false }; let tell = null; const hear = m => {      // A result is sent once, so it is taken even when a newer question is on its way: it may be the answer to that one too. Only the report has to be about the last question.
        const got = Object.keys(m.values).filter(id => !counter && !(how.cards[id] && how.cards[id].on === false)); got.forEach(id => { values[id] = m.values[id]; }); if (m.stamp === x.asked) { x.report = m.report; x.did = m.did; next(); } else if (!got.length) return; change(m.did, x, got); };
      if (code && typeof Worker === "function") try { const url = URL.createObjectURL(new Blob([code], { type: "text/javascript" })), t = new Worker(url); x.thread = true; t.onmessage = e => { x.alive = true; hear(e.data); }; t.onerror = e => { e.preventDefault(); if (x.alive) { slow = e.message || "A wheel stopped."; change([], x, []); return; } slow = "This browser gives no thread of its own, so the wheels turn in the page."; x.thread = false; tell = serve(mine, hear); x.stop = () => tell({ stop: true }); if (x.sent) tell(x.sent); }; tell = m => t.postMessage(m); t.postMessage({ mine: ids }); x.stop = () => { t.terminate(); URL.revokeObjectURL(url); }; } catch (e) { x.thread = false; }
      if (!x.thread) { tell = serve(mine, hear); x.stop = () => tell({ stop: true }); } x.tell = m => { x.sent = m; tell(m); }; return x;
    };
    const send = x => { x.asked = stamp; x.report = null; const o = how.order && how.order.length === how.cylinders ? how.order : list(how.cylinders); x.tell({ stamp, input, pace: how.pace || 0, how: { cylinders: how.cylinders, order: x.counter ? o.slice().reverse() : o, stroke: how.stroke, cards: Object.assign({}, how.cards) } }); };
    const next = () => { if (!how || how.drive !== "series") return; const w = wheels.find(x => x.asked !== stamp); if (w && wheels.filter(x => x.asked === stamp).every(x => x.report && x.report.rests)) send(w); };      // in series the next wheel starts when the ones before it rest
    // Fewer wheels than chains: a wheel takes several. More would have nothing to do.
    function spread(n) { const k = Math.max(1, Math.min(n, own.length)), out = list(k).map(() => []); own.forEach((c, i) => out[i % k].push(...c)); return out; }
    function ask(nextInput, nextHow) {
      input = nextInput; const plan = JSON.stringify([nextHow.wheels, !!nextHow.counter]); how = Object.assign({ cylinders: 4, stroke: 20000, wheels: 2, drive: "side", counter: false, cards: {} }, nextHow); stamp++;
      if (plan !== seen.plan) { stop(); seen.plan = plan; values = {}; wheels = spread(how.wheels).map(ids => start(ids, false)); if (how.counter) wheels.push(start(cards.map(c => c.id), true)); }
      Object.keys(how.cards).forEach(id => { if (how.cards[id].on === false) delete values[id]; }); if (how.drive === "series") send(wheels[0]); else wheels.forEach(send);
    }
    const stop = () => { wheels.forEach(x => x.stop()); wheels = []; seen = {}; };
    function state() {
      const main = wheels.filter(x => !x.counter), rows = main.flatMap((x, i) => x.report && x.asked === stamp ? x.report.cards.map(c => Object.assign({ wheel: i }, c)) : x.ids.map(id => ({ wheel: i, id, state: "waits", why: "", degree: 0, seat: 0, ops: 0, fired: 0, print: "" }))), rests = wheels.length > 0 && wheels.every(x => x.asked === stamp && x.report && x.report.rests), other = wheels.find(x => x.counter); let check = null;
      if (other && rests) { const odd = rows.filter(r => { const o = other.report.cards.find(c => c.id === r.id); return !o || o.print !== r.print; }).map(r => r.id); check = { same: !odd.length, odd }; }
      return { rests, cards: rows, check, threads: wheels.filter(x => x.thread).length, wheels: main.length, note: slow, turns: main.reduce((s, x) => s + (x.report ? x.report.turns : 0), 0), work: rows.reduce((s, r) => s + r.ops, 0) };
    }
    const change = (did, x, fresh) => { if (onChange) onChange(state(), { did, wheel: wheels.indexOf(x), counter: x.counter, fresh }); };
    // What a run was asked and what came out, as plain data. The same record means the same result, in this version of the browser.
    const record = () => ({ kind: "playced.engine", schemaVersion: 1, cylinders: how.cylinders, order: (how.order || list(how.cylinders)).map(i => i + 1), stroke: how.stroke, wheels: how.wheels, drive: how.drive, cards: state().cards.map(({ id, state: s, degree, ops, print: p }) => ({ id, state: s, degree, ops, print: p })) });
    return { ask, stop, state, record, value: id => values[id] || null, chains: own };
  }
  return { MOST, PATTERNS, by, readOrder, print, wheel, chains, serve, engine };
})();
// ==== WHEEL END ====
