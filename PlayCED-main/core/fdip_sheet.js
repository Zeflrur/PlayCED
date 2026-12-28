// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// A sheet: a few lines of formula, a few rules and one example. Out comes a report: what the example gives, whether the rules
// hold, which number matters most, and how far each one can go. Everything here is plain data in and plain data out; it needs
// the engine's formula language (fdip-expr@1) and no page. Pages carry the text between the two markers. Contract 21.

// ==== SHEET BEGIN ====
const PLAYCED_SHEET = (function (K) {
  const MOST = { lines: 60, inputs: 40, kept: 500 };
  const isNum = (x) => typeof x === "number" && Number.isFinite(x), names = (tree, out) => { if (tree.op === "name") out.push(tree); tree.args.forEach(a => names(a, out)); return out; };

  // { ok, steps: [{ name, text, note, line, tree }], rules: [{ text, note, line, tree }], inputs: [names], problems: [{ where, line, at, message }] }
  function read(sheet) {
    const steps = [], rules = [], inputs = [], problems = [], known = new Map(), asked = new Map();      // asked: input -> the first line that uses it
    const lines = (where, take) => String(sheet[where] || "").split(/\r?\n/).forEach((raw, i) => {
      const cut = raw.indexOf("#"), text = cut < 0 ? raw : raw.slice(0, cut), note = cut < 0 ? "" : raw.slice(cut + 1).trim();
      if (!text.trim()) return;
      if (i >= MOST.lines) { if (i === MOST.lines) problems.push({ where, line: i + 1, at: 0, message: "A sheet has at most " + MOST.lines + " lines." }); return; }
      take(text, note, i + 1, (at, message) => problems.push({ where, line: i + 1, at, message }));
    });
    const use = (tree, line) => names(tree, []).forEach(n => { if (!known.has(n.name) && !asked.has(n.name)) { asked.set(n.name, line); inputs.push(n.name); } });
    lines("formula", (text, note, line, bad) => {
      const head = /^(\s*)([A-Za-z_][A-Za-z0-9_]*)\s*=(?!=)/.exec(text), body = head ? text.slice(head[0].length) : text, lead = head ? head[0].length : 0, name = head ? head[2] : steps.some(s => s.name === "result") ? "result_" + line : "result";
      if (head) {
        const own = K.parseExpr(name);
        if (!own.ok || own.tree.op !== "name") return bad(head[1].length, name + " already means something else. Choose another name.");
        if (known.has(name)) return bad(head[1].length, name + " is already worked out on line " + known.get(name) + ". Give this one another name.");
        if (asked.has(name)) return bad(head[1].length, name + " is used on line " + asked.get(name) + " before it is worked out here. Move this line up.");
      }
      const p = K.parseExpr(body);
      if (!p.ok) return bad(lead + p.at, p.message);
      if (p.type !== "num") return bad(lead, "This is a yes or no. Put it under the rules, or use it to choose: x > 3 ? 10 : 20.");
      use(p.tree, line);
      if (asked.has(name)) return bad(head ? head[1].length : 0, name + " cannot be worked out from itself.");
      known.set(name, line); steps.push({ name, text: body.trim(), note, line, tree: p.tree, lead: body.length - body.trimStart().length });
    });
    lines("rule", (text, note, line, bad) => {
      const p = K.parseExpr(text);
      if (!p.ok) return bad(p.at, p.message);
      if (p.type !== "bool") return bad(0, "A rule needs a comparison, such as cost <= 500.");
      use(p.tree, line); rules.push({ text: text.trim(), note, line, tree: p.tree, lead: text.length - text.trimStart().length });
    });
    if (inputs.length > MOST.inputs) problems.push({ where: "formula", line: 1, at: 0, message: "A sheet can ask for at most " + MOST.inputs + " numbers." });
    steps.concat(rules).forEach(s => { s.work = K.compileExpr(s.tree); });
    return { ok: !problems.length && steps.length > 0, steps, rules, inputs, problems };
  }

  const short = (v) => { if (typeof v === "boolean") return v ? "yes" : "no"; if (!isNum(v)) return "no value"; const a = Math.abs(v); return a !== 0 && (a < 1e-4 || a >= 1e12) ? v.toPrecision(5) : String(+v.toPrecision(a >= 1e6 ? 10 : 7)); };
  // The text of a line with its numbers filled in.
  function filled(s, values) {
    return names(s.tree, []).sort((a, b) => b.from - a.from).reduce((t, n) => { const v = short(values[n.name]), at = n.from - s.lead; return t.slice(0, at) + (/^-/.test(v) ? "(" + v + ")" : v) + t.slice(at + n.name.length); }, s.text);
  }
  const RULE_ROOM = { le: (a, b) => b - a, lt: (a, b) => b - a, ge: (a, b) => a - b, gt: (a, b) => a - b, eq: (a, b) => -Math.abs(a - b) };
  // The example: { ok, values, steps: [{ name, value, filled }], result: { name, value }, rules: [{ text, holds, filled, room }], problem }
  function run(sheet, example) {
    const values = Object.assign({}, example), out = { ok: true, values, steps: [], result: null, rules: [], problem: null };
    for (const s of sheet.steps) {
      const v = s.work(values);
      if (!isNum(v)) { const e = K.explainExpr(s.tree, values); return Object.assign(out, { ok: false, problem: { where: "formula", line: s.line, name: s.name, message: e ? e.message : "This has no value." } }); }
      values[s.name] = v; out.steps.push({ name: s.name, value: v, filled: filled(s, values), note: s.note });
    }
    out.result = { name: out.steps.at(-1).name, value: out.steps.at(-1).value };
    out.rules = sheet.rules.map(r => {
      const e = K.explainExpr(r.tree, values), sides = r.tree.args.map(a => K.compileExpr(a)(values)), room = !e && RULE_ROOM[r.tree.op] ? RULE_ROOM[r.tree.op](sides[0], sides[1]) : null;
      const plain = !e && sides.length === 2 && sides.every(isNum);      // one comparison of two numbers
      return { text: r.text, note: r.note, holds: e ? null : r.work(values), filled: filled(r, values), op: r.tree.op, sides: plain ? sides : null, room: isNum(room) ? room : null, problem: e ? e.message : null };
    });
    return out;
  }
  const holds = (r) => r.ok && r.rules.every(x => x.holds === true);

  // What one number does to the answer when it alone changes by a share (0.1 is ten percent), biggest effect first:
  // [{ name, from, down: { to, value }, up: { to, value }, change }]. change: the larger of the two effects, as a part of the answer.
  function impact(sheet, example, share) {
    const base = run(sheet, example), part = share === undefined ? 0.1 : share;
    if (!base.ok) return [];
    const at = (name, to) => { const r = run(sheet, Object.assign({}, example, { [name]: to })); return { to, value: r.ok ? r.result.value : null, holds: holds(r) }; }, scale = Math.abs(base.result.value) || 1;
    return sheet.inputs.map(name => {
      const from = example[name], step = from === 0 ? part : Math.abs(from) * part, down = at(name, from - step), up = at(name, from + step), size = (x) => x.value === null ? Infinity : Math.abs(x.value - base.result.value) / scale;
      return { name, from, down, up, change: Math.max(size(down), size(up)) };
    }).sort((a, b) => (Math.abs(b.change - a.change) <= 1e-9 * (1 + Math.abs(a.change)) ? 0 : b.change - a.change) || (sheet.inputs.indexOf(a.name) - sheet.inputs.indexOf(b.name)));
  }
  // How far one number can go, the others staying as they are, before the answer to "do all rules hold?" changes:
  // { name, now, holds, down, up, searched: [low, high] }. null: it did not change within the search. A positive number is
  // searched from 0 to a thousand times itself, in steps, so a change that comes and goes between two steps can be missed.
  function reach(sheet, example, name) {
    const now = example[name], test = (x) => holds(run(sheet, Object.assign({}, example, { [name]: x }))), is = test(now), unit = Math.abs(now) || 1, sign = now < 0 ? -1 : 1;
    const out = [], away = [];
    for (let g = 0.001; g < 1000; g *= 1.05) out.push(now + sign * unit * g);
    out.push(now + sign * unit * 999);
    if (now === 0) out.forEach(x => away.push(-x)); else for (let j = 1; j <= 400; j++) away.push(now * (1 - j / 400));
    const first = (list) => {
      let near = now;
      for (const x of list) {
        if (test(x) === is) { near = x; continue; }
        let a = near, b = x;
        for (let i = 0; i < 80 && (a + b) / 2 !== a && (a + b) / 2 !== b; i++) { const m = (a + b) / 2; if (test(m) === is) a = m; else b = m; }
        return b;
      }
      return null;
    };
    const far = first(out), back = first(away), low = now === 0 ? away.at(-1) : 0;
    return sign > 0 ? { name, now, holds: is, down: back, up: far, searched: [low, out.at(-1)] } : { name, now, holds: is, down: far, up: back, searched: [out.at(-1), low] };
  }
  // The answer along one number: [{ x, y, holds }], y null where there is none.
  function curve(sheet, example, name, from, to, count) {
    return Array.from({ length: count }, (_, i) => { const x = from + (to - from) * i / (count - 1), r = run(sheet, Object.assign({}, example, { [name]: x })); return { x, y: r.ok ? r.result.value : null, holds: r.ok ? holds(r) : null }; });
  }
  // Everything at once, as plain data that can be saved, shown or compared.
  function report(doc, share) {
    const sheet = read(doc), example = {};
    if (!sheet.ok) return { schemaVersion: 1, kind: "playced.report", ok: false, problems: sheet.problems };
    sheet.inputs.forEach(n => { example[n] = doc.example ? doc.example[n] : undefined; });
    const lack = sheet.inputs.filter(n => !isNum(example[n]));
    if (lack.length) return { schemaVersion: 1, kind: "playced.report", ok: false, problems: lack.map(n => ({ where: "example", name: n, message: n + " needs a number." })) };
    const r = run(sheet, example);
    return { schemaVersion: 1, kind: "playced.report", ok: r.ok, title: doc.title || "", example, steps: r.steps, result: r.result, rules: r.rules, problems: r.problem ? [r.problem] : [],
      impact: impact(sheet, example, share), share: share === undefined ? 0.1 : share, reach: r.ok && sheet.rules.length ? sheet.inputs.map(n => reach(sheet, example, n)) : [],
      method: "Worked out for this one example. Each impact changes one number and leaves the others. Limits were found by trying values step by step. None of it is a proof for other numbers." };
  }
  // A sheet from a file: { ok, sheet } or { ok: false, message }. It holds text and numbers only, and nothing in it is ever run as code.
  function open(text) {
    let d; try { d = JSON.parse(text); } catch (e) { return { ok: false, message: "This file cannot be read." }; }
    const isText = (v, most) => typeof v === "string" && v.length <= most;
    if (!d || d.kind !== "playced.sheet") return { ok: false, message: "This is not a PlayCED sheet." };
    if (d.schemaVersion !== 1) return { ok: false, message: "This sheet was made by a newer PlayCED." };
    if (!isText(d.title, 200) || !isText(d.formula, 20000) || !isText(d.rule, 20000) || !d.example || typeof d.example !== "object") return { ok: false, message: "This sheet is damaged." };
    const numbers = (o) => { const out = {}; if (o && typeof o === "object") Object.keys(o).slice(0, MOST.inputs).forEach(k => { if (/^[A-Za-z_][A-Za-z0-9_]*$/.test(k) && k !== "__proto__" && isNum(o[k])) out[k] = o[k]; }); return out; };
    return { ok: true, sheet: { title: d.title, formula: d.formula, rule: d.rule, example: numbers(d.example), kept: Array.isArray(d.kept) ? d.kept.slice(0, MOST.kept).map(numbers) : [] } };
  }
  const save = (doc) => JSON.stringify({ kind: "playced.sheet", schemaVersion: 1, title: doc.title || "", formula: doc.formula || "", rule: doc.rule || "", example: doc.example || {}, kept: doc.kept || [] }, null, 2);
  return { MOST, read, run, impact, reach, curve, report, open, save, short };
})(window.FDIP.kernel);
// ==== SHEET END ====
