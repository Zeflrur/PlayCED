// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Cards of your own for the engine. Each works out a rule for every whole number k in a range and keeps the sum, the mean, the least, the most, or
// how often it is true; or it is one value and has no k. A rule can use the results of the cards above it. Contract 57.
// A rule is a formula of the engine (contract 21) and never runs as code. It is worked out piece by piece: always the same pieces, put together in
// the same order, so helpers change nothing. Machine code is made of the same formula and gives the same bits; a test holds it to that.
// Uses: core/fdip_wheel.js. Used by: faces/engine.html.

// ==== SUMS BEGIN ====
const PLAYCED_SUMS = (() => {
  "use strict";
  const SLOTS = 16, PIECE = 65536, GROUP = 16 * PIECE, MOST = 1e10, WHOLE = Number.MAX_SAFE_INTEGER, MATH = { pow: (a, b) => a ** b };
  const TAKES = [{ id: "sum", name: "Add them up" }, { id: "mean", name: "Their mean" }, { id: "least", name: "The least" }, { id: "most", name: "The most" }, { id: "count", name: "How often true", yes: true }, { id: "once", name: "Work it out once", once: true }];
  const f = name => MATH[name] || Math[name], two = { add: (a, b) => a + b, sub: (a, b) => a - b, mul: (a, b) => a * b, div: (a, b) => a / b, mod: (a, b) => a % b, pow: (a, b) => a ** b, lt: (a, b) => a < b, le: (a, b) => a <= b, gt: (a, b) => a > b, ge: (a, b) => a >= b, eq: (a, b) => a === b, ne: (a, b) => a !== b, and: (a, b) => a && b, or: (a, b) => a || b };

  // --- The tree of a rule as plain data: only what is needed to work it out. slots: which name is which card. A power of 2, 3 or 4 becomes a product,
  // because machines do not agree in the last bit of a power.
  function small(t, slots) {
    if (t.op === "const") return { op: "const", value: t.value }; if (t.op === "name") return { op: "name", name: Object.prototype.hasOwnProperty.call(slots, t.name) ? slots[t.name] : t.name }; const args = t.args.map(a => small(a, slots)), pow = t.op === "pow" || t.op === "call" && t.name === "pow";
    if (pow && args[1].op === "const" && [2, 3, 4].includes(args[1].value)) return { op: "self", n: args[1].value, args: [args[0]] }; if (pow) return { op: "call", name: "pow", args }; return t.op === "call" ? { op: "call", name: t.name, args } : { op: t.op, args };
  }
  const uses = (t, out = new Set()) => { if (t.op === "name") out.add(t.name); (t.args || []).forEach(a => uses(a, out)); return out; };
  // The plain way: v holds the values, v.k the number that is asked about. A function for every knot of the tree.
  function plain(t, v) {
    const a = (t.args || []).map(x => plain(x, v)), [x, y, z] = a; if (t.op === "const") { const c = t.value; return () => c; } if (t.op === "name") { if (t.name === "k") return () => v.k; const c = v[t.name]; return () => c; }
    if (t.op === "self") return t.n === 2 ? () => { const c = x(); return c * c; } : t.n === 3 ? () => { const c = x(); return c * c * c; } : () => { const c = x(), d = c * c; return d * d; };
    if (t.op === "neg") return () => -x(); if (t.op === "not") return () => !x(); if (t.op === "select") return () => x() ? y() : z(); if (t.op === "call") { const g = f(t.name); return a.length === 1 ? () => g(x()) : a.length === 2 ? () => g(x(), y()) : () => g(...a.map(q => q())); } const g = two[t.op]; return () => g(x(), y());
  }

  // --- The same rule as machine code: a small WebAssembly module of its own. What the processor does by itself is written out, the rest (sin, powers) is
  // called, so it is the same function as in the plain way. go(from, n) leaves what it found in s, c, at and bad.
  const leb = n => { const out = []; do { let b = n & 127; n >>>= 7; if (n) b |= 128; out.push(b); } while (n); return out; }, num = v => [0x44, ...new Uint8Array(new Float64Array([v]).buffer)], block = b => leb(b.length).concat(b), part = (id, items) => [id, ...block(leb(items.length).concat(...items))], text = s => block([...s].map(c => c.charCodeAt(0)));
  const D = 0x7c, I = 0x7f, get = i => [0x20, ...leb(i)], set = i => [0x21, ...leb(i)], tee = i => [0x22, ...leb(i)], gget = i => [0x23, i], gset = i => [0x24, i], ONE = { neg: 0x9a, abs: 0x99, ceil: 0x9b, floor: 0x9c, sqrt: 0x9f }, TWO = { add: 0xa0, sub: 0xa1, mul: 0xa2, div: 0xa3, eq: 0x61, ne: 0x62, lt: 0x63, gt: 0x64, le: 0x65, ge: 0x66, and: 0x71, or: 0x72 };
  function build(t, v, take) {
    const calls = [], own = []; const fresh = () => own.push(D) + 7;      // 0 k, 1 how many; 2 the value, 3 the sum, 4 what rounding lost, 5 a place to work, 6 the best or where it is; from 8 on for the rule
    const yes = x => ["lt", "le", "gt", "ge", "eq", "ne", "and", "or", "not"].includes(x.op) || x.op === "select" && yes(x.args[1]);
    const e = x => {
      if (x.op === "const") return num(x.value); if (x.op === "name") return x.name === "k" ? get(0) : num(v[x.name] === undefined ? NaN : v[x.name]); if (x.op === "select") return [...e(x.args[0]), 0x04, yes(x.args[1]) ? I : D, ...e(x.args[1]), 0x05, ...e(x.args[2]), 0x0b]; if (x.op === "not") return [...e(x.args[0]), 0x45];
      if (x.op === "self") { const i = fresh(), twice = [...e(x.args[0]), ...tee(i), ...get(i), 0xa2]; return x.n === 2 ? twice : x.n === 3 ? [...twice, ...get(i), 0xa2] : [...twice, ...tee(i), ...get(i), 0xa2]; }
      if (x.op === "mod") {      // for whole numbers, and for what is behind the point, a - b * floor(a / b) is exact; everything else is asked of the language
        const a = fresh(), b = fresh(), whole = i => [...get(i), ...get(i), 0x9c, 0x61]; return [...e(x.args[0]), ...set(a), ...e(x.args[1]), ...set(b), ...get(a), ...num(0), 0x64, ...get(a), ...num(2 ** 53), 0x63, 0x71, ...get(b), ...num(1), 0x61, ...whole(a), ...whole(b), 0x71, ...get(b), ...num(0), 0x64, 0x71, ...get(b), ...num(2 ** 53), 0x63, 0x71, 0x72, 0x71, 0x04, D, ...get(a), ...get(b), ...get(a), ...get(b), 0xa3, 0x9c, 0xa2, 0xa1, 0x05, ...get(a), ...get(b), ...call("mod", 2), 0x0b];
      }
      if (x.op === "neg") return [...e(x.args[0]), 0x9a]; if (x.op !== "call") return [...e(x.args[0]), ...e(x.args[1]), TWO[x.op]]; if (ONE[x.name]) return [...e(x.args[0]), ONE[x.name]]; if (x.name === "min" || x.name === "max") return x.args.map((q, i) => i ? [...e(q), x.name === "min" ? 0xa4 : 0xa5] : e(q)).flat(); return [...x.args.flatMap(e), ...call(x.name, x.args.length)];
    }, call = (name, n) => { let i = calls.findIndex(c => c.name === name && c.n === n); if (i < 0) i = calls.push({ name, n }) - 1; return [0x10, ...leb(i)]; };
    const rule = e(t), stop = [...get(0), ...gset(3), 0x0f], sound = [...get(2), ...get(2), 0xa1, ...num(0), 0x62, 0x04, 0x40, ...stop, 0x0b], keep = [...get(3), ...gset(0), ...get(4), ...gset(1), ...get(6), ...gset(2)];
    const each = take === "count" ? [...rule, 0x04, 0x40, ...get(3), ...num(0), 0x61, 0x04, 0x40, ...get(0), ...set(6), 0x0b, ...get(3), ...num(1), 0xa0, ...set(3), 0x0b]
      : take === "least" || take === "most" ? [...rule, ...set(2), ...sound, ...get(6), ...get(6), 0x62, ...get(2), ...get(3), take === "least" ? 0x63 : 0x64, 0x72, 0x04, 0x40, ...get(2), ...set(3), ...get(0), ...set(6), 0x0b]
      : [...rule, ...set(2), ...sound, ...get(3), ...get(2), 0xa0, ...set(5), ...get(4), ...get(3), 0x99, ...get(2), 0x99, 0x66, 0x04, D, ...get(3), ...get(5), 0xa1, ...get(2), 0xa0, 0x05, ...get(2), ...get(5), 0xa1, ...get(3), 0xa0, 0x0b, 0xa0, ...set(4), ...get(5), ...set(3)];
    const body = [...num(NaN), ...set(6), ...num(NaN), ...gset(3), 0x03, 0x40, ...each, ...get(0), ...num(1), 0xa0, ...set(0), ...get(1), 0x41, 1, 0x6b, ...tee(1), 0x0d, 0, 0x0b, ...keep, 0x0b], kinds = [...new Set(calls.map(c => c.n))];
    const bytes = [0, 0x61, 0x73, 0x6d, 1, 0, 0, 0, ...part(1, [[0x60, 2, D, I, 0], ...kinds.map(n => [0x60, ...leb(n), ...Array(n).fill(D), 1, D])]), ...part(2, calls.map((c, i) => [...text("m"), ...text(String(i)), 0, ...leb(1 + kinds.indexOf(c.n))])), ...part(3, [[0]]), ...part(6, Array.from({ length: 4 }, () => [D, 1, ...num(0), 0x0b])), ...part(7, [[...text("go"), 0, ...leb(calls.length)], ...["s", "c", "at", "bad"].map((n, i) => [...text(n), 3, i])]), ...part(10, [block([1, ...leb(6 + own.length), D, ...body])])];
    return new WebAssembly.Instance(new WebAssembly.Module(Uint8Array.from(bytes)), { m: Object.fromEntries(calls.map((c, i) => [i, c.name === "mod" ? two.mod : f(c.name)])) }).exports;
  }
  // One piece, the plain way. The same steps in the same order as build().
  function slow(t, v, take) {
    const rule = plain(t, v), out = { go: (from, n) => {
      let s = 0, c = 0, at = NaN; out.bad.value = NaN; for (let i = 0; i < n; i++) { const k = v.k = from + i, x = rule(); if (take === "count") { if (x) { if (s === 0) at = k; s++; } continue; } if (x - x !== 0) { out.bad.value = k; return; }
        if (take === "least" || take === "most") { if (at !== at || (take === "least" ? x < s : x > s)) { s = x; at = k; } } else { const y = s + x; c += Math.abs(s) >= Math.abs(x) ? s - y + x : x - y + s; s = y; } } out.s.value = s; out.c.value = c; out.at.value = at; }, s: {}, c: {}, at: {}, bad: {} }; return out;
  }
  // Two neighbours become one: sums with what rounding lost, the better one of two, counts.
  function join(a, b, take) { if (!a) return b; if (take === "count") return { s: a.s + b.s, c: 0, at: a.s ? a.at : b.at }; if (take === "least" || take === "most") return (take === "least" ? b.s < a.s : b.s > a.s) ? b : a; const s = a.s + b.s; return { s, c: a.c + b.c + (Math.abs(a.s) >= Math.abs(b.s) ? a.s - s + b.s : b.s - s + a.s), at: NaN }; }
  // A group of pieces, for whoever does it: { rule, values, take, from, n }.
  const built = new Map(); function* group({ rule, values, take, from, n }, lanes, note) {
    const key = lanes.native + JSON.stringify([rule, values, take]); let m = built.get(key); if (!m) { if (built.size > 40) built.clear(); m = null; if (lanes.native) try { m = build(rule, values, take); note("native"); } catch (e) { note("native", "This browser runs no such code"); } m = { it: m || slow(rule, Object.assign({}, values), take), fast: !!m }; built.set(key, m); } else if (lanes.native) note("native", m.fast ? "" : "This browser runs no such code");
    let all = null; for (let i = 0; i < n; i += PIECE) { const p = Math.min(PIECE, n - i), g = m.it; g.go(from + i, p); if (g.bad.value === g.bad.value) return { bad: g.bad.value }; all = join(all, { s: g.s.value, c: g.c.value, at: g.at.value }, take); yield p; } return all;
  }

  // --- The cards. There are SLOTS places; a place without a card is off. The question: { cards: [{ rule, from, to, take }] }, as read() gives them.
  const parts = t => (t.op === "call" && !["abs", "ceil", "floor", "sqrt", "min", "max"].includes(t.name) ? 5 : 1) + (t.args || []).reduce((n, a) => n + parts(a), 0), id = i => "own" + (i + 1), called = i => (t => [...uses(t)].filter(n => /^own\d+$/.test(n)))(i);
  const CARDS = Array.from({ length: SLOTS }, (_, i) => ({
    id: id(i), name: "Card " + (i + 1), degrees: [{ name: "Whole" }], lanes: ["cores", "native"], works: { group }, among: Array.from({ length: i }, (_, j) => id(j)), needs: q => { const c = q.cards[i]; return c ? [...new Set([c.rule, c.from, c.to].flatMap(called))] : []; }, reads: q => q.cards[i] || null,
    cost: (q, d, got) => { const v = Object.fromEntries(Object.entries(got).map(([n, r]) => [n, r.value])); return Math.max(0, plain(q.to, v)() - plain(q.from, v)() + 1) * parts(q.rule); },
    run: function* (j) {
      const { rule, take } = j.input, values = {}; [rule, j.input.from, j.input.to].flatMap(called).forEach(n => { values[n] = j[n].value; }); const end = t => { const v = plain(t, values)(); if (!Number.isInteger(v) || Math.abs(v) > WHOLE) throw new Error("It has to go from one whole number to another, and " + v + " is none."); return v; }, from = end(j.input.from), to = end(j.input.to), n = Math.max(0, to - from + 1); if (n > MOST) throw new Error("These are more than ten thousand million numbers."); values.n = n;
      let all = null; for (let i = 0; i < n; i += 64 * GROUP) { const list = []; for (let k = i; k < Math.min(n, i + 64 * GROUP); k += GROUP) list.push({ rule, values, take, from: from + k, n: Math.min(GROUP, n - k) }); for (const g of yield* j.ask("group", list)) { if (g.bad !== undefined) throw new Error("k=" + g.bad + ",n=" + n); all = join(all, g, take); } }
      if (!n && take !== "sum" && take !== "count") throw new Error("There is no number from " + from + " to " + to + "."); const s = all ? all.s + all.c : 0, value = take === "mean" ? s / n : s; if (!Number.isFinite(value)) throw new Error("This grows larger than a number can hold."); return { value, at: all && all.at === all.at ? all.at : null, n };
    }
  }));

  // --- From what a person writes to what the cards take. list: [{ name, rule, from, to, take }], everything text. Gives { cards } with, for each, what the
  // engine gets, or { lack: { field, message, at? } }. K: the kernel, whose formulas these are. A name can be used in the cards below it.
  const NAME = /^[A-Za-z_][A-Za-z0-9_]{0,23}$/, EMPTY = { name: "", rule: "", from: "1", to: "1000", take: "sum" };
  function read(K, list) {
    const slots = {}, seen = []; const one = (c, i) => {
      const lack = (field, message, at) => ({ lack: { field, message, at } }); if (!NAME.test(c.name)) return lack("name", "A name begins with a letter and has only letters, digits and _."); const own = K.parseExpr(c.name); if (["k", "n"].includes(c.name) || !own.ok || own.tree.op !== "name") return lack("name", c.name + " already means something."); if (seen.includes(c.name)) return lack("name", "There is a card called " + c.name + " above.");
      const say = (field, allowed, type) => { const p = K.parseExpr(c[field]); if (!p.ok) return { lack: { field, message: p.message, at: p.at } }; const odd = p.names.find(x => !allowed.includes(x) && !Object.prototype.hasOwnProperty.call(slots, x)); if (odd) return { lack: { field, message: field === "rule" && ["k", "n"].includes(odd) ? "A card that is worked out once has no " + odd + "." : list.some((d, j) => j >= i && d.name === odd) ? odd + " does not come before this card." : "It does not know " + odd + "." } }; return p.type === type ? { tree: p.tree } : { lack: { field, message: type === "bool" ? "To count, it needs a yes or no, such as k % 3 = 0." : field === "rule" ? "This is a yes or no. Choose \"How often true\", or write a number." : "A number is needed." } }; };
      const take = TAKES.find(t => t.id === c.take) || TAKES[0], rule = say("rule", take.once ? [] : ["k", "n"], take.yes ? "bool" : "num"); if (take.once) { const one = { op: "const", value: 1 }; return rule.lack ? rule : { tree: rule.tree, ask: { rule: small(rule.tree, slots), from: one, to: one, take: "sum" } }; } const from = rule.lack ? rule : say("from", [], "num"), to = from.lack ? from : say("to", [], "num"); if (to.lack) return to; return { tree: rule.tree, ask: { rule: small(rule.tree, slots), from: small(from.tree, slots), to: small(to.tree, slots), take: take.id } };
    };
    return list.slice(0, SLOTS).map((c, i) => { const r = one(c, i); seen.push(c.name); if (!r.lack) slots[c.name] = id(i); return r; });
  }
  const clean = raw => (Array.isArray(raw) ? raw : []).slice(0, SLOTS).filter(c => c && typeof c === "object").map(c => Object.fromEntries(Object.keys(EMPTY).map(k => [k, typeof c[k] === "string" ? c[k].slice(0, k === "rule" ? 2000 : 200) : typeof c[k] === "number" ? String(c[k]) : EMPTY[k]])));
  // Why a card gave no value, in words. why: what the engine says; values: the results of the cards by their names.
  function explain(K, card, why, values) { const m = /^k=(-?[\d.e+]+),n=([\d.e+]+)$/.exec(why); if (!m) return why; const k = +m[1], e = K.explainExpr(card.tree, Object.assign({}, values, { k, n: +m[2] })); return "At k = " + k.toLocaleString("en-US") + ": " + (e ? e.message : "this has no value."); }

  // --- Some to start from.
  const EXAMPLES = [
    { id: "series", name: "A long sum", says: "1/k\u00b2 over a hundred million numbers comes close to \u03c0\u00b2/6", cards: [["total", "1 / k^2", 1, 1e8, "sum"], ["short_of", "pi^2 / 6 - total", 1, 1, "once"]] },
    { id: "golden", name: "\u03c0 by counting", says: "Golden points in a square: how many lie in the circle?", cards: [["inside", "(k / n - 0.5)^2 + ((k * phi) % 1 - 0.5)^2 < 0.25", 1, 2e7, "count"], ["my_pi", "4 * inside / 20000000", 1, 1, "once"], ["off_by", "abs(my_pi - pi)", 1, 1, "once"]] },
    { id: "grid", name: "Units on a grid in a circle", says: "How many centres of a square grid lie in a circle 50,000 units across?", cards: [["radius", "25000", 1, 1, "once"], ["centres", "2 * floor(sqrt(radius^2 - k^2)) + 1", "-radius", "radius", "sum"], ["share", "centres / (pi * radius^2)", 1, 1, "once"]] },
    { id: "waste", name: "Cut with the least waste", says: "Pieces of 372 and 535 mm from a bar of 6 m: how many of the first?", cards: [["bar", "6000", 1, 1, "once"], ["left_over", "(bar - 372 * k) % 535", 0, "floor(bar / 372)", "least"]] }
  ].map(x => Object.assign(x, { cards: x.cards.map(([name, rule, from, to, take]) => ({ name, rule, from: String(from), to: String(to), take })) }));
  return { SLOTS, TAKES, CARDS, EMPTY, EXAMPLES, PIECE, GROUP, small, plain, build, slow, read, clean, explain, id };
})();
// ==== SUMS END ====
