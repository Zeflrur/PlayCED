// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// A wheel of cylinders that works through cards. Each card is one layer of a picture or an answer, and says what it needs. The cylinders fire in
// the order you choose, each firing does a fixed amount of work, and only cards whose question changed fire at all. The order decides when
// something is ready and never what comes out. Several wheels can run beside each other, each in a thread of its own. Contract 51.
// A card can also say which hardware helps it (its lanes): other cores do pieces of it, machine code, the graphics chip. Contract 56.
// Used by: core/fdip_scene.js, core/fdip_sums.js, core/fdip_gauge.js, faces/bodies.html, faces/engine.html, and any page of your own.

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
  // needs can also be a function of the input, for cards that a person wires up; among then lists every id it can give.
  // lanes?: ["cores", "native", "chip"], what can help it. works?: { name: *piece(plain data, lanes, note) }, what others may do for it: run calls
  // job.ask(name, list) and gets the results in order, whoever did them. note(lane, why?) says that a lane was used, or why it was not.
  // A piece that a helper does counts as many steps as here. Where run yields a promise, the card is away: its cylinder goes on with other cards.
  // crew: the helpers of this wheel. awake(): called when a card is back.
  // cost?(what reads() gave, degree, results it needs) says beforehand how many steps it may take at most, about 5 billionths of a second each. Above how.most
  // the card asks: it does not begin until how.cards[id].yes holds the word in its report (ask), which fits this question and no other. Nothing is cut short.
  const need = (c, q) => typeof c.needs === "function" ? c.needs(q) : c.needs || [], PLAIN = { cores: false, native: false, chip: false }, USUAL = { cores: true, native: true, chip: false }, later = v => !!v && typeof v.then === "function", steps = v => Math.max(1, v || 0);
  function wheel(cards, crew, awake) {
    const all = new Map(cards.map(c => [c.id, { card: c, state: "off", key: "", it: null, ops: 0, fired: 0, value: null, print: "", degree: 0, seat: 0, why: "", fresh: false, lanes: PLAIN, used: {}, send: undefined, cost: 0, mark: "" }])); let input = {}, set = { cylinders: 4, order: list(4), stroke: 20000, cards: {} }, at = 0, turns = 0, stops = [];
    const wants = s => need(s.card, input).concat((s.card.maybe || []).filter(id => all.has(id) && all.get(id).state !== "off")), key = s => JSON.stringify([s.card.id, s.degree, s.card.reads ? s.card.reads(input) : null, wants(s).map(id => all.has(id) ? all.get(id).key : "?")].concat(s.lanes.chip ? ["chip"] : []));      // only the graphics chip rounds differently, so only that makes it another question
    // What it may cost. A card that cannot tell because its question is unsound begins, and fails with the reason; one that gives no number asks.
    const guess = s => { if (!s.card.cost) return 0; const got = {}; wants(s).forEach(k => { got[k] = all.get(k).value; }); try { const n = s.card.cost(s.card.reads ? s.card.reads(input) : null, s.degree, got); return n >= 0 ? n : Infinity; } catch (e) { return 0; } };
    // A new question. Cards for which nothing changed keep their result and do not fire.
    function ask(next, how) {
      input = next; set = Object.assign({}, set, how); set.cylinders = Math.max(1, Math.min(MOST, Math.round(set.cylinders))); if (!set.order || set.order.length !== set.cylinders) set.order = list(set.cylinders); at = 0; turns = 0; stops = [];
      let i = 0; all.forEach((s, id) => { const c = set.cards[id] || {}; if (c.on === false) { Object.assign(s, { state: "off", it: null, value: null, key: "", print: "", why: "" }); return; } if (s.state === "off") s.state = "waits"; s.degree = Math.max(1, Math.min(s.card.degrees.length, c.degree || 1)); s.seat = (c.seat >= 0 ? c.seat : i) % set.cylinders; i++; const has = s.card.lanes || [], l = Object.assign({}, USUAL, c.lanes); s.lanes = { cores: has.includes("cores") && !!l.cores, native: has.includes("native") && !!l.native, chip: has.includes("chip") && l.chip || false }; });
      all.forEach(s => { s.ops = 0; s.fired = 0; }); sort();
    }
    function sort() {      // which cards have to work anew. A card stands behind those it needs, so one pass is enough
      all.forEach((s, id) => {
        if (s.state === "off") return; const its = wants(s), lost = its.find(n => !all.has(n) || ["off", "failed", "lacks"].includes(all.get(n).state)); if (lost) { Object.assign(s, { state: "lacks", why: lost, it: null, value: null, key: "", print: "" }); return; }
        const k = key(s); if (k !== s.key) Object.assign(s, { key: k, state: "waits", it: null, value: null, print: "", why: "", fresh: false, cost: 0, mark: print([id, s.degree, s.card.reads ? s.card.reads(input) : null, its.map(n => all.get(n).mark)]) }); if (s.state === "lacks") s.state = "waits"; const waits = s.state === "waits" && its.every(n => all.get(n).state === "done"); if (waits) s.cost = guess(s); const asks = s.cost > (set.most === undefined ? Infinity : set.most) && (set.cards[id] || {}).yes !== s.mark; if (asks && (waits || ["ready", "works", "away"].includes(s.state))) Object.assign(s, { state: "asks", it: null }); else if (!asks && (waits || s.state === "asks")) s.state = "ready";
      });
    }
    // Pieces of a card, done by helpers or right here. Whatever goes wrong with a helper, the pieces are done here.
    function* pieces(s, name, list) {
      const it = s.it, work = s.card.works[name], note = (lane, why) => { if (s.it === it && !(s.used[lane] === "")) s.used[lane] = why || ""; };
      if (crew && s.lanes.cores && list.length > 1) { const got = yield crew.ask(s.card.id, name, list, s.lanes, () => s.it === it); if (got) { note("cores"); for (const g of got) { Object.entries(g.used).forEach(([l, why]) => note(l, why)); yield g.did; } return got.map(g => g.value); } }
      const out = []; for (const a of list) out.push(yield* work(a, s.lanes, note)); return out;
    }
    const fail = (s, e) => Object.assign(s, { state: "failed", why: String(e && e.message || e), it: null, value: null });
    // The card waits for somebody else. When its question changes meanwhile, what comes back is for nobody.
    function away(s, promise) { const it = s.it; s.state = "away"; const back = f => v => { if (s.it !== it) return; f(v); if (awake) awake(); }; promise.then(back(v => { s.send = v; s.state = "works"; }), back(e => { fail(s, e); sort(); })); }
    // The next cylinder in the order that has something to do does one stroke. A cylinder without work is passed over. null: all rest.
    function fire() {
      for (let n = 0; n < set.cylinders; n++) {
        const cylinder = set.order[at]; at = (at + 1) % set.cylinders; if (!at) turns++; const s = [...all.values()].find(x => x.seat === cylinder && (x.state === "ready" || x.state === "works")); if (!s) continue; const id = s.card.id; let did = 0;
        try {
          if (!s.it) { const job = { input: s.card.reads ? JSON.parse(JSON.stringify(s.card.reads(input))) : null, degree: s.degree }; job.lanes = s.lanes; job.ask = (name, l) => pieces(s, name, l); wants(s).forEach(k => { job[k] = all.get(k).value; }); s.used = {}; s.send = undefined; s.it = s.card.run(job); s.state = "works"; }
          while (did < set.stroke) { const r = s.it.next(s.send); s.send = undefined; if (r.done) { s.value = r.value === undefined ? null : r.value; s.state = "done"; s.print = print(s.value); s.it = null; s.fresh = true; break; } if (later(r.value)) { away(s, r.value); break; } did += steps(r.value); }
        } catch (e) { fail(s, e); }
        s.ops += did; s.fired++; if (s.state !== "works" && s.state !== "away") sort(); return { cylinder, id, did, state: s.state };
      }
      return null;
    }
    const some = (...states) => [...all.values()].some(s => states.includes(s.state)), rests = () => !some("ready", "works", "away");
    // What a person or another program wants to know. record: enough to do the same again.
    const report = () => ({ turns, rests: rests(), cards: [...all.values()].map(s => ({ id: s.card.id, state: s.state, why: s.why, degree: s.degree, seat: s.seat, ops: s.ops, fired: s.fired, print: s.print, used: Object.assign({}, s.used), cost: s.cost, ask: s.state === "asks" ? s.mark : "" })) });
    return { ask, fire, rests, waits: () => !some("ready", "works") && some("away"), report, value: id => all.get(id) ? all.get(id).value : null, fresh: () => { const out = {}; all.forEach((s, id) => { if (s.fresh) { out[id] = s.value; s.fresh = false; } }); return out; }, run: () => { while (fire()); return report(); } };
  }

  // --- Which cards belong together: whoever needs another stands on the same wheel, so nothing is waited for from outside.
  function chains(cards) { const of = new Map(); cards.forEach(c => { const mine = (c.among || c.needs || []).concat(c.maybe || []).map(id => of.get(id)).filter(Boolean), one = mine[0] || []; mine.slice(1).forEach(x => { if (x !== one) x.splice(0).forEach(id => { one.push(id); of.set(id, one); }); }); one.push(c.id); of.set(c.id, one); }); return [...new Set(of.values())]; }

  // --- Helpers: threads that do pieces for any wheel, one at a time each. crew(ports) is the end in the wheel, helper(cards) the other one.
  // ask() gives, for every piece, { value, did, used }, or null when a helper could not do one of them. alive(): whether anybody still wants it.
  function crew(ports) {
    const free = ports.map((_, i) => i).reverse(), line = [], out = new Map(), dead = new Set(); let count = 0;
    const give = () => { while (free.length && line.length) { const x = line.shift(); if (!x.alive() || x.lost()) continue; const i = free.pop(), n = ++count; out.set(n, Object.assign(x, { i })); ports[i].postMessage({ n, id: x.id, name: x.name, arg: x.arg, lanes: x.lanes }); } }, back = (n, r) => { const x = out.get(n); if (!x) return; out.delete(n); if (!r.dead) free.push(x.i); x.done(r); give(); };
    ports.forEach(p => { p.onmessage = e => back(e.data.n, e.data); });
    return {
      size: ports.length, ask: (id, name, list, lanes, alive) => dead.size === ports.length ? Promise.resolve(null) : new Promise(tell => { const got = []; let left = list.length, lost = false; list.forEach((arg, k) => line.push({ id, name, arg, lanes, alive, lost: () => lost, done: r => { if (r.error || r.gone || r.dead) { if (!lost) { lost = true; tell(null); } return; } got[k] = r; if (!--left && !lost) tell(got); } })); give(); }),
      tidy: () => out.forEach((x, n) => { if (!x.alive()) ports[x.i].postMessage({ drop: n }); }),      // nobody waits for these any more
      lose: i => { dead.add(i); const at = free.indexOf(i); if (at >= 0) free.splice(at, 1); [...out].filter(([, x]) => x.i === i).forEach(([n]) => back(n, { dead: true })); if (!free.length && !out.size) line.splice(0).forEach(x => x.done({ dead: true })); }
    };
  }
  const buffers = v => { const out = new Set(); (function walk(x) { if (ArrayBuffer.isView(x)) out.add(x.buffer); else if (x && typeof x === "object") Object.values(x).forEach(walk); })(v); return [...out]; };
  // Works through what arrives at its ports. It looks up every now and then, so that something nobody wants any more can be dropped.
  function helper(cards) {
    const of = new Map(cards.map(c => [c.id, c])), line = [], drop = new Set(); let busy = false;
    async function one(port, m, gone) {
      const used = {}; let did = 0, end = performance.now() + 100; try {
        const it = of.get(m.id).works[m.name](m.arg, m.lanes, (lane, why) => { if (used[lane] !== "") used[lane] = why || ""; }); let r = it.next();
        while (!r.done) { let send; if (later(r.value)) send = await r.value; else did += steps(r.value); if (performance.now() > end) { await new Promise(go => setTimeout(go, 0)); if (gone()) return port.postMessage({ n: m.n, gone: true }); end = performance.now() + 100; } r = it.next(send); }
        port.postMessage({ n: m.n, value: r.value, did, used }, buffers(r.value));
      } catch (e) { port.postMessage({ n: m.n, error: String(e && e.message || e) }); }
    }
    async function go() { busy = true; while (line.length) { const [port, m, key] = line.shift(), gone = () => drop.has(key); if (gone()) port.postMessage({ n: m.n, gone: true }); else await one(port, m, gone); drop.delete(key); } busy = false; }
    let names = 0; return port => { const me = ++names; port.onmessage = e => { const m = e.data; if (m.drop) { if (line.some(x => x[2] === me + " " + m.drop) || busy) drop.add(me + " " + m.drop); return; } line.push([port, m, me + " " + m.n]); if (!busy) go(); }; };
  }

  // --- The other end of a thread: a wheel that listens. It looks up now and then for a new question; how often changes nothing in a result.
  // pace: so many milliseconds between two firings, to watch it; 0 is as fast as it goes. men: its crew, or nothing.
  function serve(cards, post, men) {
    let stamp = 0, going = false, pace = 0, over = false; const w = wheel(cards, men, () => wake(0));
    const wake = wait => { if (!going && !over) { going = true; setTimeout(loop, wait); } };
    const loop = () => { const end = performance.now() + 24, did = []; let f = true; while (performance.now() < end && (f = w.fire())) { if (did.length < 40) did.push([f.cylinder, f.id]); if (pace) break; } const r = w.report(); going = false; post({ stamp, report: r, did, values: w.fresh() }); if (!r.rests && !w.waits()) wake(pace); };
    return m => { if (m.stop) { over = true; return; } if (m.lose >= 0) { if (men) men.lose(m.lose); return; } stamp = m.stamp; pace = m.pace || 0; w.ask(m.input, m.how); if (men) men.tidy(); wake(0); };
  }
  // What a thread of the engine runs: it becomes a wheel or a helper, whichever it is told first. The code of a thread ends with a call of this.
  function listen(cards) { let me = null, help = null; onmessage = e => { const m = e.data; if (m.mine) me = serve(cards.filter(c => m.mine.includes(c.id)), x => postMessage(x), m.ports && m.ports.length ? crew(m.ports) : null); else if (m.help) { help = help || helper(cards); help(m.help); } else if (me) me(m); }; }

  // --- The engine: all cards, spread over wheels. code: the text of a worker that calls PLAYCED_WHEEL.listen; without it, or when the browser has no
  // threads, the wheels turn in the page itself, in short pieces, with the same results.
  // how: { wheels: 1 to 4, drive: "side" (all at once) or "series" (one wheel after another), counter: also run every card on one more wheel, in the
  // opposite order and without any help from hardware, and compare, helpers: how many threads do pieces for the wheels }, and everything that a wheel
  // takes. onChange(state) is told after every piece of work.
  function engine({ cards, code, onChange }) {
    const own = chains(cards); let how = null, input = null, stamp = 0, wheels = [], men = [], values = {}, slow = "", seen = {}; const of = new Map(cards.map(c => [c.id, c])), chip = id => { const l = (how.cards[id] || {}).lanes; return !!(l && l.chip && (of.get(id).lanes || []).includes("chip")); };
    // A helper that dies takes nothing with it: the wheels do its pieces themselves.
    const hire = n => { for (let i = 0; i < n; i++) try { const url = URL.createObjectURL(new Blob([code], { type: "text/javascript" })), t = new Worker(url), x = { t, stop: () => { t.terminate(); URL.revokeObjectURL(url); } }; t.onerror = e => { e.preventDefault(); x.lost = true; wheels.forEach(w => { if (w.thread && !w.counter) w.tell({ lose: i }); }); }; men.push(x); } catch (e) { return; } }, meet = () => men.map(x => { const c = new MessageChannel(); x.t.postMessage({ help: c.port1 }, [c.port1]); return c.port2; });
    const start = (ids, counter) => {
      const mine = cards.filter(c => ids.includes(c.id)), x = { ids, counter, report: null, did: [], asked: 0, thread: false, values: {} }; let tell = null; const hear = m => {      // A result is sent once, so it is taken even when a newer question is on its way: it may be the answer to that one too. Only the report has to be about the last question.
        const got = Object.keys(m.values).filter(id => !counter && !(how.cards[id] && how.cards[id].on === false)); got.forEach(id => { values[id] = m.values[id]; }); if (counter) Object.keys(m.values).filter(chip).forEach(id => { x.values[id] = m.values[id]; }); if (m.stamp === x.asked) { x.report = m.report; x.did = m.did; next(); } else if (!got.length) return; change(m.did, x, got); };
      if (code && typeof Worker === "function") try { const url = URL.createObjectURL(new Blob([code], { type: "text/javascript" })), t = new Worker(url); x.thread = true; t.onmessage = e => { x.alive = true; hear(e.data); }; t.onerror = e => { e.preventDefault(); if (x.alive) { slow = e.message || "A wheel stopped."; change([], x, []); return; } slow = "This browser gives no thread of its own, so the wheels turn in the page."; x.thread = false; tell = serve(mine, hear); x.stop = () => tell({ stop: true }); if (x.sent) tell(x.sent); }; tell = m => t.postMessage(m); const ports = counter ? [] : meet(); t.postMessage({ mine: ids, ports }, ports); x.stop = () => { t.terminate(); URL.revokeObjectURL(url); }; } catch (e) { x.thread = false; }
      if (!x.thread) { tell = serve(mine, hear); x.stop = () => tell({ stop: true }); } x.tell = m => { if (m.how) x.sent = m; tell(m); }; return x;
    };
    const send = x => { x.asked = stamp; x.report = null; const o = how.order && how.order.length === how.cylinders ? how.order : list(how.cylinders); x.tell({ stamp, input, pace: how.pace || 0, how: { cylinders: how.cylinders, order: x.counter ? o.slice().reverse() : o, stroke: how.stroke, most: how.most, cards: x.counter ? Object.fromEntries(cards.map(c => [c.id, Object.assign({}, how.cards[c.id], { lanes: PLAIN })])) : Object.assign({}, how.cards) } }); };
    const next = () => { if (!how || how.drive !== "series") return; const w = wheels.find(x => x.asked !== stamp); if (w && wheels.filter(x => x.asked === stamp).every(x => x.report && x.report.rests)) send(w); };      // in series the next wheel starts when the ones before it rest
    // Fewer wheels than chains: a wheel takes several. More would have nothing to do.
    function spread(n) { const k = Math.max(1, Math.min(n, own.length)), out = list(k).map(() => []); own.forEach((c, i) => out[i % k].push(...c)); return out; }
    function ask(nextInput, nextHow) {
      // A long calculation that somebody said yes to, and that is no longer wanted, gives its threads back at once.
      if (how && wheels.length && cards.some(c => (how.cards[c.id] || {}).yes) && !state().rests && cards.some(c => { const a = how.cards[c.id] || {}, b = (nextHow.cards || {})[c.id] || {}; return a.on !== b.on || a.degree !== b.degree || c.reads && JSON.stringify(c.reads(input)) !== JSON.stringify(c.reads(nextInput)); })) stop();
      input = nextInput; const plan = JSON.stringify([nextHow.wheels, !!nextHow.counter, nextHow.helpers || 0]); how = Object.assign({ cylinders: 4, stroke: 20000, wheels: 2, drive: "side", counter: false, helpers: 0, cards: {} }, nextHow); stamp++;
      if (plan !== seen.plan) { stop(); seen.plan = plan; values = {}; if (code && typeof Worker === "function" && typeof MessageChannel === "function") hire(Math.max(0, Math.min(16, Math.round(how.helpers)))); wheels = spread(how.wheels).map(ids => start(ids, false)); if (how.counter) wheels.push(start(cards.map(c => c.id), true)); }
      Object.keys(how.cards).forEach(id => { if (how.cards[id].on === false) delete values[id]; }); if (how.drive === "series") send(wheels[0]); else wheels.forEach(send);
    }
    const stop = () => { wheels.forEach(x => x.stop()); men.forEach(x => x.stop()); wheels = []; men = []; seen = {}; };
    // The graphics chip rounds differently, so a card that used it is held to a bound of its own, and the cards that need it follow. Everything else has to be the same in every bit.
    function compare(odd, other) {
      const own = odd.filter(chip); if (!own.length) return { same: !odd.length, odd }; const near = own.map(id => { const c = of.get(id), a = values[id], b = other.values[id]; return { id, off: a && b && c.near ? c.near(a, b) : Infinity, allow: c.allow || 0 }; }), fine = near.filter(x => x.off <= x.allow).map(x => x.id), follow = [];
      odd.forEach(id => { if (!fine.includes(id) && need(of.get(id), input).concat(of.get(id).maybe || []).some(n => fine.includes(n) || follow.includes(n))) follow.push(id); }); const rest = odd.filter(id => !fine.includes(id) && !follow.includes(id)); return { same: !rest.length, odd: rest, near, follow };
    }
    function state() {
      const main = wheels.filter(x => !x.counter), rows = main.flatMap((x, i) => x.report && x.asked === stamp ? x.report.cards.map(c => Object.assign({ wheel: i }, c)) : x.ids.map(id => ({ wheel: i, id, state: "waits", why: "", degree: 0, seat: 0, ops: 0, fired: 0, print: "", used: {} }))), rests = wheels.length > 0 && wheels.every(x => x.asked === stamp && x.report && x.report.rests), other = wheels.find(x => x.counter); let check = null;
      if (other && rests) { const odd = rows.filter(r => { const o = other.report.cards.find(c => c.id === r.id); return !o || o.print !== r.print; }).map(r => r.id); check = compare(odd, other); }
      return { rests, cards: rows, check, threads: wheels.filter(x => x.thread).length, helpers: wheels.some(x => x.thread) ? men.filter(x => !x.lost).length : 0, wheels: main.length, note: slow, turns: main.reduce((s, x) => s + (x.report ? x.report.turns : 0), 0), work: rows.reduce((s, r) => s + r.ops, 0) };
    }
    // value: the last result there was, for a picture that should not go dark. sure: only the result of the question as it stands, for everything that is written down.
    const sure = id => { const x = wheels.find(w => !w.counter && w.ids.includes(id)), r = x && x.asked === stamp && x.report && x.report.cards.find(c => c.id === id); return r && r.state === "done" ? values[id] || null : null; };
    const change = (did, x, fresh) => { if (onChange) onChange(state(), { did, wheel: wheels.indexOf(x), counter: x.counter, fresh }); };
    // What a run was asked and what came out, as plain data. The same record means the same result, in this version of the browser.
    const record = () => ({ kind: "playced.engine", schemaVersion: 1, cylinders: how.cylinders, order: (how.order || list(how.cylinders)).map(i => i + 1), stroke: how.stroke, wheels: how.wheels, drive: how.drive, helpers: how.helpers, cards: state().cards.map(({ id, state: s, degree, ops, print: p, used }) => ({ id, state: s, degree, ops, print: p, used: Object.keys(used).filter(l => used[l] === "") })) });
    return { ask, stop, state, record, sure, value: id => values[id] || null, chains: own };
  }
  // How many helpers a computer gets when nobody says otherwise: one core stays free for the page. It changes how long things take and nothing else.
  const helpers = cores => cores > 2 ? Math.min(6, cores - 1) : cores === 2 ? 2 : 0;
  // More steps than this and a page asks first: about 15 seconds of one core. It is the same on every computer.
  const MUCH = 3e9;
  return { MOST, MUCH, PATTERNS, PLAIN, USUAL, by, readOrder, print, wheel, chains, crew, helper, serve, listen, helpers, engine };
})();
// ==== WHEEL END ====
