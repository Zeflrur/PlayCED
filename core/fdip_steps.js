// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// A calculation as a list of steps, written once and used in every form: words for people, the plain way, machine code, and the language of the
// graphics chip. A step that is needed more than once stands in the list once and is pointed to, as a packed file does with words that come again.
// So nothing that runs is unreadable: machine code is made here, from the steps, when it is needed, and can be shown beside them. Contract 60.
// Used by: core/fdip_lanes.js, core/fdip_sums.js, faces/engine.html.

// ==== STEPS BEGIN ====
const PLAYCED_STEPS = (() => {
  "use strict";
  // --- The list. add() gives the number of a step, and the number it has already when the same step is there. What needs k, the number that changes, is live;
  // everything else is worked out once, before it begins.
  const SWAPS = ["add", "mul", "eq", "ne"], same = v => Object.is(v, -0) ? "-0" : String(v);
  function list() {
    const steps = [], seen = new Map(); return { steps, add(op, args, more) {
      const a = SWAPS.includes(op) && args[0] > args[1] ? [args[1], args[0]] : args || [], m = more || {}, key = [op, a, m.name, same(m.value), m.n, m.at].join("|"); if (seen.has(key)) return seen.get(key);
      steps.push(Object.assign({ op, args: a, live: op === "k" || op === "load" || a.some(i => steps[i].live) }, m)); seen.set(key, steps.length - 1); return steps.length - 1;
    } };
  }
  const LEAF = ["const", "value", "k", "load", "scalar"], leaf = s => LEAF.includes(s.op);
  // How often each step is needed for these roots.
  function uses(steps, roots) { const n = steps.map(() => 0), go = i => { if (++n[i] === 1) steps[i].args.forEach(go); }; roots.forEach(go); return n; }

  // --- A formula (a small tree, see fdip_sums.js) as steps: { steps, root, uses, written }. written: how many steps it would be without pointing back.
  function plan(tree) {
    const l = list(); let written = 0; const go = t => { if (t.op === "const") return l.add("const", [], { value: t.value }); if (t.op === "name") return t.name === "k" ? l.add("k") : l.add("value", [], { name: t.name }); written++; const a = t.args.map(go), square = x => l.add("square", [x]); if (t.op === "self") return t.n === 2 ? square(a[0]) : t.n === 3 ? l.add("mul", [square(a[0]), a[0]]) : square(square(a[0])); return t.op === "mul" && a[0] === a[1] ? square(a[0]) : l.add(t.op, a, t.op === "call" ? { name: t.name } : {}); }, root = go(tree); return { steps: l.steps, root, uses: uses(l.steps, [root]), written };
  }
  // What is worked out for each number, and what only once.
  const each = p => p.steps.filter((s, i) => p.uses[i] && !leaf(s) && s.live), once = p => p.steps.filter((s, i) => p.uses[i] && !leaf(s) && !s.live);

  // --- In words: [{ n, text, times, once }], one line for every step. name(id): what a value from elsewhere is called.
  const SIGNS = { add: "+", sub: "-", mul: "\u00d7", div: "/", mod: "%", lt: "<", le: "\u2264", gt: ">", ge: "\u2265", eq: "=", ne: "\u2260", and: "and", or: "or" }, KNOWN = [[Math.PI, "\u03c0"], [(1 + Math.sqrt(5)) / 2, "phi"], [2 * Math.PI, "2\u03c0"], [Math.E, "e"]];
  function words(p, name) {
    const lines = p.steps.map((s, i) => i).filter(i => p.uses[i] && !leaf(p.steps[i])), at = new Map(lines.map((i, k) => [i, k + 1])), of = i => { const s = p.steps[i]; return s.op === "const" ? (KNOWN.find(k => k[0] === s.value) || [0, String(s.value)])[1] : s.op === "k" ? "k" : s.op === "value" ? name ? name(s.name) : s.name : "[" + at.get(i) + "]"; };
    return lines.map(i => { const s = p.steps[i], a = s.args.map(of), text = SIGNS[s.op] ? a[0] + " " + SIGNS[s.op] + " " + a[1] : s.op === "neg" ? "-" + a[0] : s.op === "not" ? "not " + a[0] : s.op === "square" ? a[0] + "^2" : s.op === "select" ? "if " + a[0] + " then " + a[1] + ", else " + a[2] : s.name + "(" + a.join(", ") + ")"; return { n: at.get(i), text, times: p.uses[i], once: !s.live }; });
  }

  // --- The plain way: a function for every step. v holds the values, v.k the number that is asked about.
  const MATH = { pow: (a, b) => a ** b, mod: (a, b) => a % b }, math = name => MATH[name] || Math[name];
  const TWO = { add: (a, b) => a + b, sub: (a, b) => a - b, mul: (a, b) => a * b, div: (a, b) => a / b, mod: MATH.mod, lt: (a, b) => a < b, le: (a, b) => a <= b, gt: (a, b) => a > b, ge: (a, b) => a >= b, eq: (a, b) => a === b, ne: (a, b) => a !== b, and: (a, b) => a && b, or: (a, b) => a || b };
  function plain(p, v) {
    const kept = [], ahead = []; const get = i => { const s = p.steps[i]; if (s.op === "k") return () => v.k; if (s.op === "const" || s.op === "value") { const c = s.op === "const" ? s.value : v[s.name]; return () => c; } if (!s.live) { const c = make(s)(); return () => c; } return p.uses[i] > 1 ? () => kept[i] : make(s); };
    const make = s => {
      const a = s.args.map(get), [x, y, z] = a; if (s.op === "square") return () => { const c = x(); return c * c; };
      if (s.op === "neg") return () => -x(); if (s.op === "not") return () => !x(); if (s.op === "select") return () => x() ? y() : z(); const g = s.op === "call" ? math(s.name) : TWO[s.op]; return a.length === 1 ? () => g(x()) : a.length === 2 ? () => g(x(), y()) : () => g(...a.map(q => q()));
    };
    p.steps.forEach((s, i) => { if (p.uses[i] > 1 && s.live && !leaf(s)) ahead.push([i, make(s)]); }); const root = get(p.root); return ahead.length ? () => { for (const [i, f] of ahead) kept[i] = f(); return root(); } : root;
  }

  // --- Machine code. An instruction is [what it is called, its bytes], so the text beside it cannot say anything else than what runs. The names and numbers are
  // those of the WebAssembly specification.
  const leb = n => { const out = []; do { let b = n & 127; n >>>= 7; if (n) b |= 128; out.push(b); } while (n); return out; }, bytesOf = p => p.flatMap(x => x[1]);
  const OPS = { "i32.eqz": 0x45, "i32.lt_u": 0x49, "i32.add": 0x6a, "i32.sub": 0x6b, "i32.and": 0x71, "i32.or": 0x72, "f64.eq": 0x61, "f64.ne": 0x62, "f64.lt": 0x63, "f64.gt": 0x64, "f64.le": 0x65, "f64.ge": 0x66, "f32.max": 0x97, "f64.abs": 0x99, "f64.neg": 0x9a, "f64.ceil": 0x9b, "f64.floor": 0x9c, "f64.sqrt": 0x9f, "f64.add": 0xa0, "f64.sub": 0xa1, "f64.mul": 0xa2, "f64.div": 0xa3, "f64.min": 0xa4, "f64.max": 0xa5, "f64.promote_f32": 0xbb, else: 0x05, end: 0x0b, return: 0x0f };
  const FOUR = { "f32x4.splat": 19, "f64x2.promote_low_f32x4": 95, "f32x4.abs": 224, "f32x4.neg": 225, "f32x4.add": 228, "f32x4.sub": 229, "f32x4.mul": 230, "f32x4.div": 231, "f32x4.max": 233, "f64x2.add": 240, "f64x2.mul": 242 };
  const D = 0x7c, I = 0x7f, F = 0x7d, V = 0x7b, TYPE = { [D]: "f64", [I]: "i32", [F]: "f32", [V]: "v128" };
  const op = name => [name, name in OPS ? [OPS[name]] : [0xfd, ...leb(FOUR[name])]], on = (name, code) => i => [name + " " + i, [code, ...leb(i)]], get = on("local.get", 0x20), set = on("local.set", 0x21), tee = on("local.tee", 0x22), gget = on("global.get", 0x23), gset = on("global.set", 0x24), call = on("call", 0x10), num = v => ["f64.const " + same(v), [0x44, ...new Uint8Array(new Float64Array([v]).buffer)]], small = v => ["i32.const " + v, [0x41, v]], start = (name, code) => type => [name + (type ? " (result " + TYPE[type] + ")" : ""), [code, type || 0x40]], test = start("if", 0x04), loop = start("loop", 0x03), again = i => ["br_if " + i, [0x0d, i]];
  const load = ["v128.load", [0xfd, 0, 2, 0]], keep = ["v128.store", [0xfd, 11, 2, 0]], high = ["i8x16.shuffle 8..15", [0xfd, 13, 8, 9, 10, 11, 12, 13, 14, 15, 8, 9, 10, 11, 12, 13, 14, 15]], lane = (kind, i) => [kind + ".extract_lane " + i, [0xfd, kind === "f32x4" ? 31 : 33, i]];
  // A whole module. calls: [{ name, n }], functions of Math with n numbers; parts: [{ name, takes, gives, room, body }]; globals: [{ name?, type }]; memory: whether it has one.
  function module({ calls = [], parts, globals = [], memory }) {
    const block = b => leb(b.length).concat(b), text = s => block([...s].map(c => c.charCodeAt(0))), part = (id, items) => items.length ? [id, ...block(leb(items.length).concat(...items))] : [], types = [], type = (a, b) => { const key = [0x60, ...block(a), ...block(b)], i = types.findIndex(t => t.join() === key.join()); return i < 0 ? types.push(key) - 1 : i; };
    const brought = calls.map((c, i) => [...text("m"), ...text(String(i)), 0, ...leb(type(Array(c.n).fill(D), [D]))]), made = parts.map(p => leb(type(p.takes, p.gives))), zero = t => t === V ? [0xfd, 12, ...Array(16).fill(0)] : bytesOf([num(0)]);
    const bytes = Uint8Array.from([0, 0x61, 0x73, 0x6d, 1, 0, 0, 0, ...part(1, types), ...part(2, brought), ...part(3, made), ...part(5, memory ? [[0, 1]] : []), ...part(6, globals.map(g => [g.type, 1, ...zero(g.type), 0x0b])), ...part(7, [...parts.map((p, i) => [...text(p.name), 0, ...leb(calls.length + i)]), ...globals.map((g, i) => g.name ? [...text(g.name), 3, ...leb(i)] : null).filter(Boolean), ...(memory ? [[...text("memory"), 2, 0]] : [])]), ...part(10, parts.map(p => block([...leb(p.room.length), ...p.room.flatMap(t => [1, t]), ...bytesOf(p.body), 0x0b])))]);
    return { bytes, text: parts.map(p => ({ name: p.name, lines: p.body.map(x => x[0]) })) };
  }
  const run = m => new WebAssembly.Instance(new WebAssembly.Module(m.bytes), { m: Object.fromEntries((m.calls || []).map((c, i) => [i, math(c.name)])) }).exports;
  const callsIn = calls => (name, n) => { let i = calls.findIndex(c => c.name === name && c.n === n); if (i < 0) i = calls.push({ name, n }) - 1; return call(i); };

  // The steps of a formula as instructions that leave its value. v: the values from elsewhere; k is local 0; room(type) gives a new local; ask(name, n) calls a function of Math.
  function code(p, v, room, ask) {
    const at = new Map(), BOOL = ["lt", "le", "gt", "ge", "eq", "ne", "and", "or", "not"], yes = i => { const s = p.steps[i]; return BOOL.includes(s.op) || s.op === "select" && yes(s.args[1]); }, ONE = ["abs", "ceil", "floor", "sqrt"], N = { add: "f64.add", sub: "f64.sub", mul: "f64.mul", div: "f64.div", eq: "f64.eq", ne: "f64.ne", lt: "f64.lt", gt: "f64.gt", le: "f64.le", ge: "f64.ge", and: "i32.and", or: "i32.or" };
    const single = i => plain({ steps: p.steps, uses: p.uses, root: i }, v)(), e = i => { const s = p.steps[i]; if (s.op === "k") return [get(0)]; if (!s.live) { const c = single(i); return yes(i) ? [small(c ? 1 : 0)] : [num(c === undefined ? NaN : c)]; } return at.has(i) ? [get(at.get(i))] : make(s, i); };
    const make = (s, i) => {
      const [x, y, z] = s.args; if (s.op === "select") return [...e(x), test(yes(y) ? I : D), ...e(y), op("else"), ...e(z), op("end")]; if (s.op === "not") return [...e(x), op("i32.eqz")]; if (s.op === "neg") return [...e(x), op("f64.neg")];
      if (s.op === "square") { if (at.has(x) || leaf(p.steps[x])) return [...e(x), ...e(x), op("f64.mul")]; const r = room(D); return [...e(x), tee(r), get(r), op("f64.mul")]; }
      if (s.op === "mod") {      // for whole numbers, and for what is behind the point, a - b * floor(a / b) is exact; everything else is asked of the language
        const a = room(D), b = room(D), whole = r => [get(r), get(r), op("f64.floor"), op("f64.eq")], under = r => [get(r), num(0), op("f64.gt"), get(r), num(2 ** 53), op("f64.lt"), op("i32.and")];
        return [...e(x), set(a), ...e(y), set(b), ...under(a), get(b), num(1), op("f64.eq"), ...whole(a), ...whole(b), op("i32.and"), ...under(b), op("i32.and"), op("i32.or"), op("i32.and"), test(D), get(a), get(b), get(a), get(b), op("f64.div"), op("f64.floor"), op("f64.mul"), op("f64.sub"), op("else"), get(a), get(b), ask("mod", 2), op("end")];
      }
      if (s.op !== "call") return [...e(x), ...e(y), op(N[s.op])]; if (ONE.includes(s.name)) return [...e(x), op("f64." + s.name)]; if (s.name === "min" || s.name === "max") return s.args.flatMap((q, n) => n ? [...e(q), op("f64." + s.name)] : e(q)); return [...s.args.flatMap(e), ask(s.name, s.args.length)];
    };
    const first = p.steps.flatMap((s, i) => { if (!(p.uses[i] > 1 && s.live && !leaf(s))) return []; const c = make(s, i), r = room(yes(i) ? I : D); at.set(i, r); return [...c, set(r)]; }); return [...first, ...e(p.root)];
  }

  // --- Loops over long rows of 32-bit numbers, written as formulas. A text such as
  //   turn(r, s, I; b)
  //     s = r * I + b * s
  // names the rows, then single numbers. A row stands for its number at the place where the loop is; s[-1] is the one before, s[+X] the one X places on. "sum += a * b"
  // adds up in 64 bits, with a sum of its own for every fourth place, "most a, b" keeps the largest size. "#" begins a remark. The same text makes the machine code,
  // four places at a time, and the program of the graphics chip.
  function loops(text) {
    const out = []; let now = null; text.split("\n").forEach((line, row) => {
      const bare = line.replace(/#.*/, "").trim(), bad = why => new Error("Line " + (row + 1) + ": " + why); if (!bare) { const says = /#\s*(.*)/.exec(line); if (says && says[1]) out.says = ((out.says || "") + " " + says[1]).trim(); return; } const head = /^(\w+)\(([^;)]*)(?:;([^)]*))?\)$/.exec(bare), names = s => (s || "").split(",").map(x => x.trim()).filter(Boolean);
      if (head) { now = { name: head[1], rows: names(head[2]), singles: names(head[3]), says: out.says || "", lines: [], text: [] }; out.says = ""; out.push(now); return; } if (!now) throw bad("a loop begins with its name"); now.text.push(bare);
      const keep = /^(\w+)\s*(\+?=)\s*(.+)$/.exec(bare), most = /^most\s+(.+)$/.exec(bare); if (most) return now.lines.push({ most: most[1].split(",").map(x => tree(x, bad)) }); if (!keep || keep[2] === "+=" && keep[1] !== "sum") throw bad("it needs name = formula, sum += a * b, or most a, b"); const t = tree(keep[3], bad); if (keep[2] === "+=" && t.op !== "mul") throw bad("a sum adds products"); now.lines.push(keep[2] === "+=" ? { sum: t } : { to: keep[1], tree: t });
    }); return out;
  }
  function tree(text, bad) {
    const parts = text.match(/[A-Za-z_]\w*(?:\[[+-]\w+\])?|\d+(?:\.\d+)?|[-+*/()]|\S/g) || []; let i = 0; const atom = () => { const p = parts[i++]; if (p === "(") { const t = sum(); if (parts[i++] !== ")") throw bad("a bracket is open"); return t; } if (p === undefined || /^[-+*/)]$/.test(p)) throw bad("something is missing"); const m = /^([A-Za-z_]\w*)(?:\[([+-]\w+)\])?$/.exec(p); if (m) return { op: "name", name: m[1], at: m[2] || "" }; if (/^\d/.test(p)) return { op: "const", value: +p }; throw bad("it does not know " + p); };
    const product = () => { let t = atom(); while (parts[i] === "*" || parts[i] === "/") t = { op: parts[i++] === "*" ? "mul" : "div", args: [t, atom()] }; return t; }, sum = () => { let t = product(); while (parts[i] === "+" || parts[i] === "-") t = { op: parts[i++] === "+" ? "add" : "sub", args: [t, product()] }; return t; }, t = sum(); if (i < parts.length) throw bad("it does not understand " + parts[i]); return t;
  }
  // The machine code of such a text: { bytes, text, order }. order[name]: what the function takes, in this order: "n", how many bytes it goes through, a multiple of 16; single
  // numbers; where each row begins; how far a shift such as X goes, in bytes. clear() before sums; sum() and most() give them.
  function vector(text) {
    const N = { add: "f32x4.add", sub: "f32x4.sub", mul: "f32x4.mul", div: "f32x4.div" }, order = {}, parts = loops(text).map(l => {
      const shifts = [...new Set(l.lines.flatMap(function find(x) { return x.op === "name" ? /[A-Za-z]/.test(x.at) ? [x.at.slice(1)] : [] : Object.values(x).filter(v => v && typeof v === "object").flatMap(v => Array.isArray(v) ? v.flatMap(find) : find(v)); }))], takes = ["n", ...l.singles, ...l.rows, ...shifts], room = [], fresh = t => takes.length + room.push(t) - 1, param = name => takes.indexOf(name); order[l.name] = takes;
      const s = list(), now = new Map(), done = [], begin = [], where = new Map(), i = fresh(I), A = fresh(V), B = fresh(V), M = fresh(V), kept = new Set(), at = new Map();
      const step = t => { if (t.op === "const") return s.add("const", [], { value: t.value }); if (t.op !== "name") return s.add(t.op, t.args.map(step)); if (l.singles.includes(t.name)) return s.add("scalar", [], { name: t.name }); if (!t.at && now.has(t.name)) return now.get(t.name); if (!l.rows.includes(t.name)) throw new Error(l.name + " does not know " + t.name); if (t.at && kept.has(t.name)) throw new Error(l.name + " looks at places beside it in " + t.name + ", which it has changed"); return s.add("load", [], { name: t.name, at: t.at }); };
      l.lines.forEach(x => { if (x.sum) done.push({ sum: x.sum.args.map(step) }); else if (x.most) done.push({ most: x.most.map(step) }); else { const v = step(x.tree); now.set(x.to, v); if (l.rows.includes(x.to)) { kept.add(x.to); done.push({ row: x.to, v }); } } });
      const n = uses(s.steps, done.flatMap(x => x.sum || x.most || [x.v])), place = (name, at) => { const key = name + at; if (!where.has(key)) { if (!at) where.set(key, param(name)); else { const r = fresh(I), far = at.slice(1); begin.push(get(param(name)), /^\d+$/.test(far) ? small(4 * far) : get(param(far)), op(at[0] === "-" ? "i32.sub" : "i32.add"), set(r)); where.set(key, r); } } return [get(where.get(key)), get(i), op("i32.add")]; }, single = new Map();
      const e = k => { const x = s.steps[k]; if (at.has(k)) return [get(at.get(k))]; if (x.op === "scalar" || x.op === "const") { const key = x.op === "const" ? same(x.value) : x.name; if (!single.has(key)) { const r = fresh(V); begin.push(...(x.op === "const" ? [["f32.const " + x.value, [0x43, ...new Uint8Array(new Float32Array([x.value]).buffer)]]] : [get(param(x.name))]), op("f32x4.splat"), set(r)); single.set(key, r); } return [get(single.get(key))]; } const c = x.op === "load" ? [...place(x.name, x.at), load] : [...x.args.flatMap(e), op(N[x.op])]; if (n[k] < 2) return c; const r = fresh(V); at.set(k, r); return [...c, tee(r)]; };
      const wide = (x, half) => half ? [...x, ...x, high, op("f64x2.promote_low_f32x4")] : [...x, op("f64x2.promote_low_f32x4")], first = p => { const c = e(p); if (at.has(p)) return [c, [get(at.get(p))]]; const r = fresh(V); return [[...c, tee(r)], [get(r)]]; };
      const body = done.flatMap(x => { if (x.row) { const a = place(x.row, ""); return [...a, ...e(x.v), keep]; } if (x.most) return [get(M), ...x.most.flatMap(q => [...e(q), op("f32x4.abs"), op("f32x4.max")]), set(M)]; const [[a1, a2], [b1, b2]] = x.sum.map(first); return [get(A), ...wide(a1), ...wide(b1), op("f64x2.mul"), op("f64x2.add"), set(A), get(B), ...wide(a2, true), ...wide(b2, true), op("f64x2.mul"), op("f64x2.add"), set(B)]; });
      return { name: l.name, takes: [I, ...l.singles.map(() => F), ...l.rows.map(() => I), ...shifts.map(() => I)], gives: [], room, body: [gget(0), set(A), gget(1), set(B), gget(2), set(M), ...begin, loop(), ...body, get(i), small(16), op("i32.add"), tee(i), get(0), op("i32.lt_u"), again(0), op("end"), get(A), gset(0), get(B), gset(1), get(M), gset(2)] };
    }), four = (g, k) => [gget(g), lane("f32x4", k)], two = (g, k) => [gget(g), lane("f64x2", k)], none = ["v128.const 0", [0xfd, 12, ...Array(16).fill(0)]];
    parts.push({ name: "clear", takes: [], gives: [], room: [], body: [0, 1, 2].flatMap(g => [none, gset(g)]) }, { name: "sum", takes: [], gives: [D], room: [], body: [...two(0, 0), ...two(0, 1), op("f64.add"), ...two(1, 0), ...two(1, 1), op("f64.add"), op("f64.add")] }, { name: "most", takes: [], gives: [D], room: [], body: [...four(2, 0), ...four(2, 1), op("f32.max"), ...four(2, 2), ...four(2, 3), op("f32.max"), op("f32.max"), op("f64.promote_f32")] });
    return Object.assign(module({ parts, globals: [V, V, V].map(type => ({ type })), memory: true }), { order });
  }
  // The lines of a loop for one place, in the language of the graphics chip (WGSL). row(name, at): how a place of a row is written there, single(name): a single number.
  // What was changed is used from then on. The sum is in "sum", the largest size in "top".
  function shader(l, row, single) {
    const now = new Set(), say = t => t.op === "const" ? t.value.toFixed(6) : t.op !== "name" ? "(" + say(t.args[0]) + " " + { add: "+", sub: "-", mul: "*", div: "/" }[t.op] + " " + say(t.args[1]) + ")" : l.singles.includes(t.name) ? single(t.name) : !t.at && now.has(t.name) ? "new_" + t.name : row(t.name, t.at);
    return l.lines.map(x => { if (x.sum) return "sum = sum + " + x.sum.args.map(say).join(" * ") + ";"; if (x.most) return x.most.map(t => "top = max(top, abs(" + say(t) + "));").join(" "); const out = "let new_" + x.to + " = " + say(x.tree) + ";" + (l.rows.includes(x.to) ? " " + row(x.to, "") + " = new_" + x.to + ";" : ""); now.add(x.to); return out; }).join("\n        ");
  }

  return { plan, each, once, words, plain, code, module, run, callsIn, loops, vector, shader, op, get, set, tee, gset, num, small, test, loop, again, D, I, math };
})();
// ==== STEPS END ====
