// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Formulas as blocks: a block holds other blocks, and the whole is a formula of the engine (fdip-expr@1, contract 21). Text and
// blocks are two views of the same tree, so nothing is lost on the way from one to the other. No screen in here. Contract 44.
// Uses: the engine (K). Used by: faces/studio.html.

// ==== BLOCKS BEGIN ====
const PLAYCED_BLOCKS = function (K) {
  "use strict";
  const isNum = v => typeof v === "number" && Number.isFinite(v), N = "num", B = "bool";

  // --- One table for the shelf, the checks, the text and the words. show: what stands between the holes, "_" is a hole. say: the same in
  // words. A block of another kind is a line more; ready ones are made of the others and written as text.
  const TABLE = [
    { id: "number", group: "Numbers", op: "const", takes: [], gives: N, label: "Number", says: "Any number. Type it in" },
    ...[["n", "unit number", "The number of the unit: 1, 2, 3 and so on"], ["r_step", "one step", "The distance of two units that touch"], ["r0", "unit radius", "How large a unit is"], ["R", "container radius", "How large the container is"], ["offset", "shift", "Each attempt starts a little further on"]].map(([name, label, says]) => ({ id: name, group: "Numbers", op: "name", name, takes: [], gives: N, label, says })),
    ...[["tau", "full turn", "6.283, once around the circle"], ["pi", "half turn", "3.142, half around the circle"], ["phi", "golden ratio", "1.618, the number behind sunflower heads"]].map(([name, label, says]) => ({ id: name, group: "Numbers", op: "const", name, takes: [], gives: N, label, says })),
    ...[["add", "_ + _", "_ plus _", "Adds two numbers"], ["sub", "_ \u2212 _", "_ minus _", "Takes the second away from the first"], ["mul", "_ \u00d7 _", "_ times _", "Multiplies two numbers"], ["div", "_ \u00f7 _", "_ divided by _", "Divides the first by the second"], ["mod", "rest of _ \u00f7 _", "what is left over when _ is divided by _", "What is left over. It makes things repeat"], ["pow", "_ to the power of _", "_ to the power of _", "Multiplies the first by itself that many times"], ["neg", "minus _", "minus _", "Turns the sign around"]].map(([op, show, say, says]) => ({ id: op, group: "Arithmetic", op, takes: op === "neg" ? [N] : [N, N], gives: N, show, say, says })),
    ...[["sqrt", "\u221a _", "the square root of _", "Grows fast at first, then slower"], ["floor", "_ rounded down", "_ rounded down", "Cuts off what is behind the point. It makes steps"], ["ceil", "_ rounded up", "_ rounded up", "The next whole number"], ["abs", "_ without its sign", "_ without its sign", "Never below zero"], ["sin", "sine of _", "the sine of _", "Swings between -1 and 1"], ["cos", "cosine of _", "the cosine of _", "Swings between -1 and 1, a quarter turn ahead"], ["tan", "tangent of _", "the tangent of _", "Sine divided by cosine"], ["exp", "e to the power of _", "e to the power of _", "Grows faster and faster"], ["log", "logarithm of _", "the logarithm of _", "Grows slower and slower"]].map(([name, show, say, says]) => ({ id: name, group: "Functions", op: "call", name, takes: [N], gives: N, show, say, says })),
    { id: "select", group: "Choose", op: "select", takes: [B, N, N], gives: N, show: "if _ then _ else _", say: "_ if _, else _", order: [1, 0, 2], says: "Takes one of two numbers" },
    ...[["lt", "_ < _", "_ is less than _"], ["le", "_ \u2264 _", "_ is at most _"], ["gt", "_ > _", "_ is more than _"], ["ge", "_ \u2265 _", "_ is at least _"], ["eq", "_ = _", "_ equals _"], ["ne", "_ \u2260 _", "_ differs from _"]].map(([op, show, say]) => ({ id: op, group: "Choose", op, takes: [N, N], gives: B, show, say, says: "Yes or no: " + say.replace("_", "one").replace("_", "the other") })),
    { id: "and", group: "Choose", op: "and", takes: [B, B], gives: B, show: "_ and _", say: "_ and _", says: "Yes when both are" }, { id: "or", group: "Choose", op: "or", takes: [B, B], gives: B, show: "_ or _", say: "_ or _", says: "Yes when one of them is" }, { id: "not", group: "Choose", op: "not", takes: [B], gives: B, show: "not _", say: "not _", says: "Yes becomes no" },
    { id: "golden", group: "Ready-made", gives: N, label: "golden turn", text: "n * tau / phi ** 2", says: "Every unit a golden angle further on, as in a sunflower" }, { id: "spread", group: "Ready-made", gives: N, label: "even spread", text: "r_step * sqrt(n + offset)", says: "Outward so that every unit gets the same area" },
    { id: "rings", group: "Ready-made", gives: N, label: "rings of 6", text: "r_step * (1 + floor(n / 6))", says: "Six units, then the next ring" }, { id: "turns", group: "Ready-made", gives: N, label: "6 around", text: "n % 6 * tau / 6", says: "Six directions, again and again" }, { id: "wave", group: "Ready-made", gives: N, label: "wave", text: "sin(n * 0.7 + offset * tau)", says: "Up and down between -1 and 1" },
  ];
  const GROUPS = [...new Set(TABLE.map(b => b.group))], byId = new Map(TABLE.map(b => [b.id, b])), ofNode = t => t.op === "hole" ? null : t.op === "call" ? byId.get(t.name) || null : t.op === "const" ? t.name ? byId.get(t.name.toLowerCase()) : byId.get("number") : t.op === "name" ? byId.get(t.name) || null : byId.get(t.op);

  // --- The tree: { op, args, value?, name? } as the engine's, without places in a text, and with holes: { op: "hole", type, args: [] }.
  const hole = type => ({ op: "hole", type: type || N, args: [] }), takesOf = t => t.op === "call" ? t.args.map(() => N) : (byId.get(t.op) || { takes: [] }).takes, typeOf = t => t.op === "hole" ? t.type : ["lt", "le", "gt", "ge", "eq", "ne", "and", "or", "not"].includes(t.op) ? B : N;
  function plain(t) { if (t.op === "neg" && t.args[0].op === "const" && !t.args[0].name && t.args[0].value >= 0 && !Object.is(t.args[0].value, -0)) return { op: "const", value: -t.args[0].value, args: [] }; const o = { op: t.op, args: t.args.map(plain) }; if (t.op === "const") o.value = t.value; if (t.name) o.name = t.name; if (t.op === "hole") o.type = t.type; return o; }
  // { ok: true, tree } or { ok: false, at, message } in the engine's own words. type: what is needed, a number unless said otherwise.
  function read(text, type) { const p = K.parseExpr(text); if (!p.ok) return p; if (p.type !== (type || N)) return { ok: false, at: 0, message: type === B ? "A yes or no is needed here, such as n > 3." : "A number is needed here, and this is a yes or no." }; const odd = p.names.find(n => !K.FORMULA_PARAMS.includes(n)); if (odd) return { ok: false, at: Math.max(0, text.indexOf(odd)), message: "\"" + odd + "\" is not known here." }; const tree = plain(p.tree), far = calls(tree).find(c => !byId.has(c)); if (far) return { ok: false, at: Math.max(0, text.indexOf(far)), message: "\"" + far + "\" has no block yet." }; return { ok: true, tree }; }
  const calls = t => (t.op === "call" ? [t.name] : []).concat(t.args.flatMap(calls));
  // A tree from outside, such as the one this browser kept: the same tree with nothing else in it, or null.
  function check(t, type, deep) {
    if (!t || typeof t !== "object" || !Array.isArray(t.args) || (deep || 0) > MOST.depth) return null; if (t.op === "hole") return t.args.length ? null : hole(type); if (t.op === "const" && !t.name) return isNum(t.value) && !t.args.length && type === N ? { op: "const", value: t.value, args: [] } : null; if (typeof t.op !== "string") return null;
    const b = TABLE.find(x => x.op === t.op && (x.name || "") === String(t.name || "").replace(/^(PI|TAU|PHI)$/, s => s.toLowerCase())); if (!b || b.gives !== type || b.takes.length !== t.args.length) return null; const now = make(b.id); now.args = t.args.map((a, i) => check(a, b.takes[i], (deep || 0) + 1)); return now.args.every(Boolean) ? now : null;
  }
  // The text of a tree, with no more brackets than needed. The engine and JavaScript both read it back as the same tree.
  const LEVEL = { select: 1, or: 2, and: 3, lt: 4, le: 4, gt: 4, ge: 4, eq: 4, ne: 4, add: 5, sub: 5, mul: 6, div: 6, mod: 6, neg: 7, not: 7, pow: 8 }, SIGN = { or: "||", and: "&&", lt: "<", le: "<=", gt: ">", ge: ">=", eq: "==", ne: "!=", add: "+", sub: "-", mul: "*", div: "/", mod: "%", pow: "**" };
  const levelOf = t => t.op === "const" && !t.name && (t.value < 0 || Object.is(t.value, -0)) ? 7 : LEVEL[t.op] || 9;
  function text(t) {
    const need = (a, least) => { const s = text(a); return levelOf(a) < least ? "(" + s + ")" : s; }, a = t.args, l = LEVEL[t.op];
    if (t.op === "hole") return "_"; if (t.op === "const") return t.name || (Object.is(t.value, -0) ? "-0" : String(t.value)); if (t.op === "name") return t.name; if (t.op === "call") return t.name + "(" + a.map(text).join(", ") + ")"; if (t.op === "select") return need(a[0], 2) + " ? " + text(a[1]) + " : " + text(a[2]);
    if (t.op === "neg" || t.op === "not") return (t.op === "neg" ? "-" : "!") + need(a[0], a[0].op === "pow" || levelOf(a[0]) === 7 && a[0].op === "const" || a[0].op === t.op ? 10 : 7); if (t.op === "pow") return need(a[0], 9) + " ** " + need(a[1], 7);
    return need(a[0], l === 4 ? 5 : l) + " " + SIGN[t.op] + " " + need(a[1], l + 1);
  }
  // The same in words, for people and for screen readers.
  function words(t, inside) {
    if (t.op === "hole") return t.type === B ? "a yes or no that is missing" : "a number that is missing"; if (t.op === "const" && !t.name) return String(t.value); const b = ofNode(t); if (!t.args.length) return b ? (b.op === "name" || b.op === "const" ? "the " : "") + b.label : t.name; if (!b || !b.say) return t.name + " of " + t.args.map(a => words(a, true)).join(" and ");
    const order = b.order || t.args.map((_, i) => i); let i = 0; const s = b.say.replace(/_/g, () => words(t.args[order[i++]], true)); return inside && t.args.length > 1 ? "(" + s + ")" : s;
  }

  // --- Changing it. A place is a list of numbers: which argument, and in that one which. Nothing is changed in place: each gives a new tree.
  const at = (t, path) => path.reduce((x, i) => x && x.args[i], t) || null, set = (t, path, b) => path.length ? Object.assign({}, t, { args: t.args.map((a, i) => i === path[0] ? set(a, path.slice(1), b) : a) }) : b;
  const wants = (t, path) => path.length ? takesOf(at(t, path.slice(0, -1)))[path[path.length - 1]] || N : N;      // what kind belongs in that place; the whole is a number
  function make(id) { const b = byId.get(id); if (!b) throw new Error("There is no block called " + id + "."); if (b.text) return read(b.text).tree; if (b.op === "const") return b.name ? { op: "const", name: b.name, value: { tau: 2 * Math.PI, pi: Math.PI, phi: (1 + Math.sqrt(5)) / 2 }[b.name], args: [] } : { op: "const", value: 1, args: [] }; const t = { op: b.op, args: b.takes.map(hole) }; if (b.name) t.name = b.name; return t; }
  const fits = (id, type) => byId.get(id).gives === type, depth = t => 1 + t.args.reduce((m, a) => Math.max(m, depth(a)), 0), count = t => 1 + t.args.reduce((s, a) => s + count(a), 0), MOST = { depth: 60, blocks: 400 };
  // Puts a new block into a place. What was there goes into its first empty hole of that kind, so nothing you built gets lost; a block without
  // holes takes its place. Returns { tree, path } with the place to go on, or { error }.
  function put(tree, path, block) {
    const b = typeof block === "string" ? make(block) : block, want = wants(tree, path), old = at(tree, path); if (typeOf(b) !== want) return { error: want === B ? "A yes or no belongs here, such as a comparison." : "A number belongs here, and this is a yes or no." };
    let now = b; const empty = b.args.findIndex((a, i) => a.op === "hole" && takesOf(b)[i] === typeOf(old)); if (old.op !== "hole" && empty >= 0) now = set(b, [empty], old); const next = set(tree, path, now); if (depth(next) > MOST.depth || count(next) > MOST.blocks) return { error: "This formula is getting too large." };
    const first = holes(now)[0]; return { tree: next, path: first ? path.concat(first) : path };
  }
  function holes(t, path) { path = path || []; return t.op === "hole" ? [path] : t.args.flatMap((a, i) => holes(a, path.concat(i))); }
  const take = (t, path) => set(t, path, hole(wants(t, path)));      // leaves a hole
  function unwrap(t, path) { const x = at(t, path), i = x.args.findIndex(a => a.op !== "hole" && typeOf(a) === typeOf(x)); return i < 0 ? null : set(t, path, x.args[i]); }      // keeps only what is inside
  // One block from here to there. What was there goes where the block came from. null when one lies in the other or the kinds do not fit.
  function move(t, from, to) { const same = (a, b) => b.length >= a.length && a.every((v, i) => v === b[i]); if (same(from, to) || same(to, from)) return null; const a = at(t, from), b = at(t, to); if (!a || !b || a.op === "hole" || typeOf(a) !== wants(t, to) || typeOf(b) !== wants(t, from)) return null; return set(set(t, from, b), to, a); }

  // --- What it gives. values: { n, r_step, ... }. Each block on its own, so a page can show how a number comes about.
  const work = (t, values) => holes(t).length ? null : K.compileExpr(t)(Object.assign({ k: values.n }, values)), why = (t, values) => { const e = holes(t).length ? { message: "Something is still missing." } : K.explainExpr(t, Object.assign({ k: values.n }, values)); return e ? e.message : null; };
  // Where the first `count` units stand by these two formulas alone, before the engine pushes any: [{ n, r, t, x, y } or null].
  function places(r, t, many, values) { if (holes(r).length || holes(t).length) return []; const f = K.compileExpr(r), g = K.compileExpr(t); return Array.from({ length: many }, (_, i) => { const v = Object.assign({}, values, { n: i + 1, k: i + 1 }), a = f(v), b = g(v); return isNum(a) && isNum(b) ? { n: i + 1, r: a, t: b, x: a * Math.cos(b), y: a * Math.sin(b) } : null; }); }

  return { TABLE, GROUPS, read, check, text, words, make, fits, put, take, unwrap, move, plain, at, set, wants, typeOf, holes, hole, ofNode, work, why, places, count };
};
// ==== BLOCKS END ====
