// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// A calculator that says why: reads a line as people type it on a calculator, works it out with the engine, and tells every step with
// its reason, what a number in it may become before there is no answer, and which exact number the answer looks like. No screen here.
// Uses: the engine (K, fdip-expr@1) and its blocks (B, core/fdip_blocks.js). Used by: faces/calculator.html. Contract 46.

// ==== CALC BEGIN ====
const PLAYCED_CALC = function (K, B) {
  "use strict";
  const isNum = v => typeof v === "number" && Number.isFinite(v), own = (o, k) => Object.prototype.hasOwnProperty.call(o, k), CONST = ["pi", "tau", "phi", "PI", "TAU", "PHI"], TURNS = ["sin", "cos", "tan"], BACK = ["asin", "acos", "atan", "atan2"];

  // --- From what people type to what the engine reads. Each change is told, so nothing happens behind your back.
  // 50% is 50 / 100; after + or - it is a share of what stands before, as on every pocket calculator. 2pi and 3(4 + 5) are products.
  function engineText(line) {
    let s = String(line).replace(/\u221a\s*(?=\()/g, "sqrt").replace(/\u221a\s*([\d.]+|[A-Za-z_]\w*)/g, "sqrt($1)").replace(/\u00b2/g, "^2").replace(/\u00b3/g, "^3").replace(/\bln\s*\(/g, "log(").replace(/\u00b0/g, ""), notes = [];
    // A number or a closing bracket, and then something else to work with: a sign for "times" is meant.
    s = s.replace(/(\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+)(\s*)([A-Za-z_(\u03c0\u03c4\u03c6])?/g, (m, num, gap, next, at) => !next || /[A-Za-z_]$/.test(s.slice(0, at)) || /^(and|or)\b/.test(s.slice(at + m.length - 1)) ? m : num + " * " + next).replace(/\)\s*(?=[\w(\u03c0\u03c4\u03c6])/g, (m, at) => /^\s*(and|or)\b/.test(s.slice(at + 1)) ? m : ") * ").replace(/\b(pi|tau|phi|ans)\s*(?=\()/gi, "$1 * ");
    for (let guard = 0; guard < 50; guard++) {
      const m = /%(?=\s*(?:$|[-+*\/^)<>=!?:,&|\u00d7\u00f7\u2212]|and\b|or\b))/.exec(s); if (!m) break; let i = m.index, a = i; while (a > 0 && /\s/.test(s[a - 1])) a--; const end = a;      // [a, end) is what the percent belongs to
      if (s[a - 1] === ")") { let deep = 0; do { a--; if (s[a] === ")") deep++; else if (s[a] === "(") deep--; } while (a > 0 && deep); while (a > 0 && /\w/.test(s[a - 1])) a--; } else while (a > 0 && /[\w.]/.test(s[a - 1])) a--; const part = s.slice(a, end); if (!part) break;
      let sign = a; while (sign > 0 && /\s/.test(s[sign - 1])) sign--; const op = s[sign - 1]; let from = sign - 1, deep = 0; while (from > 0) { const c = s[from - 1]; if (c === ")") deep++; else if (c === "(") { if (!deep) break; deep--; } else if (!deep && /[,<>=!?:&|]/.test(c)) break; from--; } const base = op && /[-+\u2212]/.test(op) ? s.slice(from, sign - 1).trim() : "";
      const put = base && !/[-+*\/^(]$/.test(base) ? "(" + base + ") * " + part + " / 100" : "(" + part + " / 100)"; notes.push(base && put[0] === "(" && put !== "(" + part + " / 100)" ? part + "% of " + base : part + "% is " + part + " / 100"); s = s.slice(0, a) + put + s.slice(i + 1);
    }
    return { text: s, notes };
  }
  // In degrees the angle is turned into the engine's radians, as a visible part of the tree: x * pi / 180.
  const node = (op, ...args) => ({ op, args, type: "num", from: args[0].from, to: args[args.length - 1].to }), num = v => ({ op: "const", value: v, args: [], type: "num", from: 0, to: 0 }), PI = () => ({ op: "const", name: "pi", value: Math.PI, args: [], type: "num", from: 0, to: 0 });
  function inDegrees(t) { const a = t.args.map(inDegrees), o = Object.assign({}, t, { args: a }); if (t.op !== "call") return o; if (TURNS.includes(t.name)) o.args = [Object.assign(node("div", node("mul", a[0], PI()), num(180)), { degrees: "in" })]; else if (BACK.includes(t.name)) return Object.assign(node("div", node("mul", o, num(180)), PI()), { degrees: "out", wrapped: t.wrapped }); return o; }
  // A line: { ok, name, tree, type, asks, notes, text } or { ok: false, at, message }. known: names that have a value. "area = 3 * 4" gives it a name.
  function read(line, o) {
    o = o || {}; const known = o.known || {}, head = /^\s*([A-Za-z_]\w*)\s*=(?!=)/.exec(line), body = head ? line.slice(head[0].length) : line; if (head) { const n = K.parseExpr(head[1]); if (!n.ok || n.tree.op !== "name" || /^(ans|ln)$/i.test(head[1])) return { ok: false, at: 0, message: head[1] + " already means something else. Choose another name." }; }
    const e = engineText(body), p = K.parseExpr(e.text); if (!p.ok) return { ok: false, at: Math.min(line.length, (head ? head[0].length : 0) + p.at), message: p.message }; if (head && p.names.includes(head[1]) && !own(known, head[1])) return { ok: false, at: 0, message: head[1] + " cannot be worked out from itself." };
    const tree = o.degrees ? inDegrees(p.tree) : p.tree, turns = o.degrees && B.text(tree) !== B.text(p.tree); return { ok: true, name: head ? head[1] : "", tree, type: p.type, names: p.names, asks: p.names.filter(n => !own(known, n)), notes: e.notes.concat(turns ? ["Angles are in degrees"] : []), text: B.text(tree) };
  }
  const value = (tree, known) => K.compileExpr(tree)(known), why = (tree, known) => { const e = K.explainExpr(tree, known); return e ? e.message : null; };
  const show = v => typeof v === "boolean" ? v ? "yes" : "no" : !isNum(v) ? "no value" : (a => a !== 0 && (a < 1e-9 || a >= 1e15) ? (+v.toPrecision(12)).toExponential().replace("e", " \u00d7 10^").replace("+", "") : String(+v.toPrecision(12)))(Math.abs(v));

  // --- Every step, in the order it is done, with the reason for that order. { text, value, why }
  const LEVEL = { select: 1, or: 2, and: 3, lt: 4, le: 4, gt: 4, ge: 4, eq: 4, ne: 4, add: 5, sub: 5, mul: 6, div: 6, mod: 6, neg: 7, not: 7, pow: 8 }, SIGN = { or: "or", and: "and", lt: "<", le: "\u2264", gt: ">", ge: "\u2265", eq: "=", ne: "\u2260", add: "+", sub: "\u2212", mul: "\u00d7", div: "\u00f7", mod: "%", pow: "^" }, CALLED = { pow: "Powers", mul: "Times", div: "Dividing", mod: "The rest", add: "Plus", sub: "Minus", neg: "The sign" }, LESS = { add: "plus", sub: "minus", mul: "times", div: "dividing", mod: "the rest" };
  const WHAT = { sqrt: "The number that gives this when multiplied by itself", sin: "How far up a point stands after this turn around a circle of radius 1", cos: "How far to the right a point stands after this turn around a circle of radius 1", tan: "Sine divided by cosine", log: "How often e has to be multiplied by itself", log10: "How often 10 has to be multiplied by itself", log2: "How often 2 has to be multiplied by itself", floor: "Only the whole part, downward", ceil: "The next whole number upward", round: "The nearest whole number", abs: "Without its sign", exp: "e multiplied by itself that often", min: "The smallest", max: "The largest", hypot: "The long side of a right triangle", asin: "The turn that has this sine", acos: "The turn that has this cosine", atan: "The turn that has this tangent" };
  function steps(tree, known) {
    const out = [], part = v => typeof v === "number" && (v < 0 || Object.is(v, -0)) ? "(" + show(v) + ")" : show(v);
    const go = (t, up, i) => {
      if (t.op === "const") return t.value; if (t.op === "name") { const v = value(t, known); if (!out.some(s => s.name === t.name)) out.push({ name: t.name, text: t.name, value: v, why: t.name === "ans" ? "The last answer" : "Its value" }); return v; }
      if (t.op === "select") { const c = go(t.args[0], t, 0); return go(t.args[c ? 1 : 2], t, 1); }
      const inner = t.op === "call" && t.args[0].degrees === "in", a = inner ? [go(t.args[0].args[0].args[0], t, 0)] : t.degrees === "out" ? [t.args[0].args[0]] : t.args.map((x, k) => go(x, t, k)), v = value(t, known); let text, reason = "";
      if (t.degrees === "out") { const c = t.args[0].args[0], b = c.args.map((x, k) => go(x, c, k)); text = c.name + "(" + b.map(show).join(", ") + ")"; reason = (WHAT[c.name] || "") + ", in degrees"; } else if (t.op === "call") { text = t.name + "(" + a.map(show).join(", ") + (inner ? "\u00b0" : "") + ")"; reason = WHAT[t.name] || ""; }
      else if (t.op === "neg") text = "\u2212" + part(a[0]); else if (t.op === "not") text = "not " + show(a[0]); else if (LEVEL[t.op] === 4 && a[0] !== a[1] && show(a[0]) === show(a[1])) { text = a[0] + " " + SIGN[t.op] + " " + a[1]; reason = "The computer rounded, so the last digits differ"; } else text = part(a[0]) + " " + SIGN[t.op] + " " + part(a[1]);
      if (!reason && up) { const l = LEVEL[t.op], u = LEVEL[up.op]; if (up.op === "call") reason = ""; else if (t.wrapped && l <= u) reason = "Brackets go first"; else if (l > u && CALLED[t.op] && LESS[up.op]) reason = CALLED[t.op] + " before " + LESS[up.op]; else if (l === u && i === 0 && t.op !== "pow") reason = "From left to right"; } out.push({ text, value: v, why: reason }); return v;
    };
    go(tree, null, 0); return out;
  }

  // --- The numbers in a line, and what each may become. A place is a list of argument numbers, as for blocks.
  function numbers(tree) { const out = [], go = (t, path) => { if (t.degrees) return go(t.degrees === "in" ? t.args[0].args[0] : t.args[0].args[0], path.concat(0, 0)); if (t.op === "const" && !t.name) out.push({ path, value: t.value }); t.args.forEach((a, i) => go(a, path.concat(i))); }; go(tree, []); return out; }
  const withNumber = (tree, path, v) => B.set(tree, path, Object.assign({}, B.at(tree, path), { value: v })), at = (tree, path, known) => { const spot = { value: 0 }, t = B.set(tree, path, { op: "name", name: "\u0000", args: [], type: "num", from: 0, to: 0 }), f = K.compileExpr(t), all = Object.assign({}, known); return x => { all["\u0000"] = x; const v = f(all); return typeof v === "boolean" ? v : isNum(v) ? v : null; }; };
  // From where to where there is an answer around the number that stands there now: { from, to, low, high }; null means as far as was tried,
  // which is from low to high. Found by trying and halving, so a gap narrower than one step of the trying can be missed.
  function room(tree, path, known) {
    const f = at(tree, path, known), now = B.at(tree, path).value, wide = Math.max(10, Math.abs(now) * 10), n = 2000, ok = x => f(x) !== null; if (!ok(now)) return null;
    const look = way => { let good = now; for (let i = 1; i <= n; i++) { const x = now + way * wide * i / n; if (!ok(x)) { let bad = x; for (let k = 0; k < 80; k++) { const m = (good + bad) / 2; if (ok(m)) good = m; else bad = m; } const near = Math.round(good * 1e9) / 1e9; return { at: Math.abs(near - good) < 1e-9 ? near : good, holds: ok(near) }; } good = x; } return null; };
    const a = look(-1), b = look(1); return { from: a ? a.at : null, to: b ? b.at : null, fromHolds: a ? a.holds : true, toHolds: b ? b.holds : true, low: now - wide, high: now + wide };
  }
  const curve = (tree, path, known, from, to, count) => { const f = at(tree, path, known); return Array.from({ length: count }, (_, i) => { const x = from + (to - from) * i / (count - 1), y = f(x); return { x, y: typeof y === "boolean" ? y ? 1 : 0 : y }; }); };

  // --- Which exact number it looks like. It compares twelve digits, so it says "looks like" and never "is".
  function fraction(v, most) { let a = Math.abs(v), p0 = 0, q0 = 1, p1 = 1, q1 = 0; for (let k = 0; k < 20; k++) { const w = Math.floor(a + 1e-13 * Math.max(1, a)); [p0, q0, p1, q1] = [p1, q1, w * p1 + p0, w * q1 + q0]; if (q1 > most) return null; if (Math.abs(Math.abs(v) - p1 / q1) <= 1e-12 * Math.max(1e-3, Math.abs(v))) return [v < 0 ? -p1 : p1, q1]; const rest = a - w; if (rest <= 0) return null; a = 1 / rest; } return null; }
  function looksLike(v) {
    if (!isNum(v) || v === 0 || Math.abs(v) > 1e9 || Math.abs(v) < 1e-6 || Number.isInteger(+(v * 10).toPrecision(13)) && Math.abs(v % 1) !== 0.5) return null; const f = fraction(v, 1000); if (f && f[1] > 1) return f[0] + "/" + f[1] + (Math.abs(f[0]) > f[1] ? ", which is " + Math.trunc(f[0] / f[1]) + " and " + Math.abs(f[0] % f[1]) + "/" + f[1] : "");
    const p = fraction(v / Math.PI, 24); if (p) return (Math.abs(p[0]) === 1 ? p[0] < 0 ? "\u2212" : "" : p[0]) + "\u03c0" + (p[1] > 1 ? "/" + p[1] : ""); const s = fraction(v * v, 60); if (s && s[0] < 1e5) { let [a, b] = s, out = 1; a *= b; for (let k = Math.floor(Math.sqrt(a)); k > 1; k--) if (a % (k * k) === 0) { out = k; a /= k * k; break; } const g = (x, y) => y ? g(y, x % y) : x, d = g(out, b); out /= d; b /= d; return (v < 0 ? "\u2212" : "") + (out > 1 ? out : "") + "\u221a" + a + (b > 1 ? "/" + b : ""); } return null;
  }

  // --- Formulas to take: short, in plain names. What a name stands for is asked when the formula is on the line.
  const LIBRARY = [
    ["Area of a circle", "pi * r^2"], ["Way around a circle", "tau * r"], ["Volume of a ball", "4 / 3 * pi * r^3"], ["Long side of a right triangle", "sqrt(a^2 + b^2)"], ["Distance of two points", "hypot(x2 - x1, y2 - y1)"], ["Angle of a point, in radians", "atan2(y, x)"],
    ["Circles in one row", "floor(width / across)"], ["Rows in a honeycomb", "1 + floor((height - across) / (across * sqrt(3) / 2))"], ["Share that circles in a honeycomb cover", "pi / sqrt(12)"], ["Share that circles in a square grid cover", "pi / 4"], ["Densest share of balls in space", "pi / sqrt(18)"], ["Price after a discount", "price * (1 - percent / 100)"], ["Money with interest", "money * (1 + percent / 100)^years"], ["Whole sheets to buy", "ceil(parts / parts_per_sheet)"],
  ].map(([name, text]) => ({ name, text }));

  // The tape as a sheet of formulas (core/fdip_sheet.js): every line a step with a name of its own, and the numbers it asked for as example.
  // lines: [{ line, degrees }], oldest first. known: the numbers that were filled in. Lines that give a yes or no have no place in a sheet.
  function toSheet(lines, known) {
    const steps = [], now = {}, taken = new Set(Object.keys(known || {})), example = {}; let last = "";
    lines.forEach((l, i) => {
      const names = Object.assign({}, known, Object.fromEntries(Object.keys(now).map(k => [k, 0])), last ? { ans: 0 } : {}), r = read(l.line, { known: names, degrees: l.degrees }); if (!r.ok || r.type !== "num" || r.asks.length) return;
      const swap = t => t.op === "name" ? Object.assign({}, t, { name: t.name === "ans" ? last : now[t.name] || t.name }) : Object.assign({}, t, { args: t.args.map(swap) }), tree = swap(r.tree); r.names.forEach(n => { if (n !== "ans" && !now[n] && own(known || {}, n)) example[n] = known[n]; });
      let name = r.name || "line_" + (i + 1); while (taken.has(name)) name += "_2"; taken.add(name); steps.push(name + " = " + B.text(tree)); if (r.name) now[r.name] = name; last = name;
    }); return { title: "From the calculator", formula: steps.join("\n"), rule: "", example };
  }
  return { LIBRARY, toSheet, read, engineText, value, why, show, steps, numbers, withNumber, room, curve, looksLike };
};
// ==== CALC END ====
