// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// A sheet of rows and columns, without a screen. A column has one formula in words, such as price * count, and no row can quietly have another one:
// a row that differs says why. An empty cell stays empty and is never taken for 0. Every number can be asked how it came about, and is worked out a
// second time with fractions. It also reads what other programs copy, and draws a chart as plain data. Contract 71.
// Uses: the engine's formula language (K, fdip-expr@1); the second way comes from core/fdip_audit.js. Used by: core/fdip_work.js, faces/reports.html.

// ==== TABLE BEGIN ====
const PLAYCED_TABLE = (function (K) {
  "use strict";
  const MOST = { columns: 40, rows: 2000, text: 2000, series: 3, bars: 30 }, isNum = v => typeof v === "number" && Number.isFinite(v), own = (o, k) => Object.prototype.hasOwnProperty.call(o, k), plain = o => !!o && typeof o === "object" && !Array.isArray(o);
  const TOTALS = { sum: "total", mean: "average", min: "lowest", max: "highest", count: "how many" }, BEFORE = "before", CHARTS = { none: "No chart", bars: "Bars", line: "Line", points: "Points" };

  // --- What a table is: { columns: [{ id, name, unit, formula, places, total }], rows: [{ [id]: value }], chart: { kind, x, y: [id] }, sure: [text] }.
  // sure: the odd numbers a person has looked at and said yes to.
  // A value is a number, a text, or in a column with a formula { own, why }: this row has its own number, and the reason.
  const FORMATS = ["", "currency", "percent"];
  const ALIGNS = ["", "left", "center", "right"];
  function read(raw) {
    const r = plain(raw) ? raw : {}, seen = new Set(), text = (v, n) => typeof v === "string" ? v.replace(/[\u0000-\u001f]+/g, " ").slice(0, n) : "";
    const columns = (Array.isArray(r.columns) ? r.columns : []).slice(0, MOST.columns).filter(c => plain(c) && /^[a-z0-9]{1,12}$/.test(c.id || "") && !seen.has(c.id) && seen.add(c.id)).map(c => {
      const col = { id: c.id, name: text(c.name, 80).trim() || "Column", unit: text(c.unit, 20).trim(), formula: text(c.formula, 500).trim(), places: Number.isInteger(c.places) && c.places >= 0 && c.places <= 10 ? c.places : null, total: own(TOTALS, c.total) ? c.total : "" };
      if (FORMATS.includes(c.format) && c.format) col.format = c.format;
      if (ALIGNS.includes(c.align) && c.align) col.align = c.align;
      return col;
    });
    const cell = v => isNum(v) ? v : typeof v === "string" ? text(v, MOST.text) || undefined : plain(v) && isNum(v.own) ? { own: v.own, why: text(v.why, 300).trim() } : undefined;
    const rows = (Array.isArray(r.rows) ? r.rows : []).slice(0, MOST.rows).map(row => { const out = {}; if (plain(row)) columns.forEach(c => { let v = own(row, c.id) ? cell(row[c.id]) : undefined; if (v !== undefined && !c.formula && plain(v)) v = v.own; if (v !== undefined && !(c.formula && !plain(v))) out[c.id] = v; }); return out; });
    const ch = plain(r.chart) ? r.chart : {}, has = id => columns.some(c => c.id === id); return { columns, rows, chart: { kind: own(CHARTS, ch.kind) ? ch.kind : "none", x: has(ch.x) ? ch.x : "", y: (Array.isArray(ch.y) ? ch.y : []).filter((id, i, all) => has(id) && all.indexOf(id) === i).slice(0, MOST.series) }, sure: (Array.isArray(r.sure) ? r.sure : []).filter(s => typeof s === "string" && s.length < 60).slice(0, 200) };
  }
  const colLetter = i => { let n = i, s = ""; do { s = String.fromCharCode(65 + (n % 26)) + s; n = Math.floor(n / 26) - 1; } while (n >= 0); return s; };
  const freshId = t => { let n = t.columns.length + 1; while (t.columns.some(c => c.id === "c" + n)) n++; return "c" + n; };

  // --- The name of a column inside a formula: its heading in small letters, with _ for everything else. "Price (each)" is price_each.
  function keys(columns) {
    const taken = new Set(["row", "rows"]); return columns.map((c, i) => {
      let k = c.name.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").replace(/\u00df/g, "ss").toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "").slice(0, 40); if (!k) k = "column_" + (i + 1); if (/^\d/.test(k)) k = "n_" + k; const p = K.parseExpr(k); if (!p.ok || p.tree.op !== "name") k += "_"; const first = k; for (let n = 2; taken.has(k); n++) k = first + "_" + n; taken.add(k); return k;
    });
  }
  const namesIn = tree => { const out = []; (function go(t) { if (t.op === "name") out.push(t); t.args.forEach(go); })(tree); return out; };
  // What a name in a formula means: { column, how } with how "" for the same row, "before" for the row above, or one of the totals; or { word } for row and rows.
  function meaning(name, at) { if (at.has(name)) return { column: at.get(name), how: "" }; if (name === "row" || name === "rows") return { word: name }; const m = /^(sum|mean|min|max|count|before)_(.+)$/.exec(name); return m && at.has(m[2]) ? { column: at.get(m[2]), how: m[1] } : null; }
  // Gives a column another heading, and every formula that uses it the new name.
  function rename(t, id, name) {
    const was = keys(t.columns), i = t.columns.findIndex(c => c.id === id), next = Object.assign({}, t, { columns: t.columns.map(c => c.id === id ? Object.assign({}, c, { name }) : Object.assign({}, c)) }); if (i < 0) return t; const now = keys(next.columns), at = new Map(was.map((k, j) => [k, j]));
    next.columns.forEach(c => { if (!c.formula) return; const p = K.parseExpr(c.formula); if (!p.ok) return; namesIn(p.tree).sort((a, b) => b.from - a.from).forEach(n => { const m = meaning(n.name, at); if (m && m.column !== undefined && was[m.column] !== now[m.column]) c.formula = c.formula.slice(0, n.from) + (m.how ? m.how + "_" : "") + now[m.column] + c.formula.slice(n.from + n.name.length); }); }); return next;
  }

  // A sum that loses no digits on the way (Neumaier's way of adding).
  function add(list) { let s = 0, rest = 0; for (const v of list) { const t = s + v; rest += Math.abs(s) >= Math.abs(v) ? s - t + v : v - t + s; s = t; } return s + rest; }
  function totalsOf(values) { const n = values.filter(isNum); if (!n.length) return { sum: null, mean: null, min: null, max: null, count: 0 }; const sum = add(n); return { sum, mean: sum / n.length, min: n.reduce((a, b) => Math.min(a, b)), max: n.reduce((a, b) => Math.max(a, b)), count: n.length }; }

  // --- Everything worked out: { keys, values: [[value]], totals: [{ sum, mean, min, max, count }], problems: [{ row, column, message }], forms: [tree or null], own: [[row, column]] }.
  // A value is a number, a text, true, false, or null for empty. row is -1 when the whole column is meant.
  function work(t) {
    const name = keys(t.columns), at = new Map(name.map((k, i) => [k, i])), n = t.rows.length, problems = [], forms = t.columns.map(() => null), needs = t.columns.map(() => []), values = t.rows.map(() => t.columns.map(() => null)), ownAt = [], totals = t.columns.map(() => null);
    t.columns.forEach((c, i) => {
      if (!c.formula) return; const p = K.parseExpr(c.formula); if (!p.ok) return problems.push({ row: -1, column: i, message: p.message, at: p.at });
      const all = namesIn(p.tree).map(x => ({ node: x, is: meaning(x.name, at) })), lost = all.find(x => !x.is); if (lost) return problems.push({ row: -1, column: i, at: lost.node.from, message: "There is no column called " + lost.node.name + ". Here are: " + (name.filter((_, j) => j !== i).join(", ") || "none yet") + "." });
      forms[i] = { tree: p.tree, run: K.compileExpr(p.tree), uses: all.map(x => Object.assign({ name: x.node.name }, x.is)) }; needs[i] = [...new Set(forms[i].uses.filter(u => u.column !== undefined && !(u.column === i && u.how === BEFORE)).map(u => u.column))];
    });
    const done = new Set(), order = []; for (let more = true; more;) { more = false; t.columns.forEach((c, i) => { if (!done.has(i) && needs[i].every(j => done.has(j))) { done.add(i); order.push(i); more = true; } }); }
    const reaches = (from, to, seen = new Set()) => needs[from].some(j => j === to || !seen.has(j) && seen.add(j) && reaches(j, to, seen)), names = l => l.map(j => name[j]).join(" and ");
    t.columns.forEach((c, i) => { if (done.has(i)) return; forms[i] = null; const open = needs[i].filter(j => !done.has(j)), back = open.filter(j => reaches(j, i)); order.push(i); problems.push({ row: -1, column: i, message: needs[i].includes(i) ? "This cannot be worked out from itself. The row above is " + BEFORE + "_" + name[i] + "." : back.length ? "This goes in circles: " + name[i] + " needs " + names(back) + ", which needs " + name[i] + "." : "It waits for " + names(open) + ", which cannot be worked out." }); });
    for (const i of order) {
      const c = t.columns[i], f = forms[i]; for (let r = 0; r < n; r++) {
        const cell = t.rows[r][c.id]; if (plain(cell)) { values[r][i] = cell.own; ownAt.push([r, i]); continue; } if (!c.formula) { values[r][i] = cell === undefined ? null : cell; continue; } if (!f) continue;
        const v = known(f, values, totals, r, i, n), gap = Object.values(v).some(x => x === null), odd = Object.entries(v).find(([, x]) => x !== null && !isNum(x)); if (odd && !gap) { problems.push({ row: r, column: i, message: odd[0] + " is " + (typeof odd[1] === "boolean" ? "a yes or no" : "\"" + String(odd[1]).slice(0, 40) + "\"") + " here, and that is no number." }); continue; } if (gap) continue;      // an empty cell: the answer stays empty as well
        const out = f.run(v); if (isNum(out) || typeof out === "boolean") values[r][i] = out; else { const e = K.explainExpr(f.tree, v); problems.push({ row: r, column: i, message: e ? e.message : "This has no value." }); }
      } totals[i] = totalsOf(values.map(row => row[i]));
    } return { keys: name, values, totals, problems, forms, own: ownAt, rows: n };
  }
  const above = (values, r, i) => { while (r--) if (values[r][i] !== null) return values[r][i]; return 0; };      // the nearest one above that is not empty; 0 in the first row
  // The numbers a formula sees in one row.
  function known(f, values, totals, r, i, n) { const out = {}; f.uses.forEach(u => { out[u.name] = u.word === "row" ? r + 1 : u.word === "rows" ? n : !u.how ? values[r][u.column] : u.how === BEFORE ? above(values, r, u.column) : totals[u.column][u.how]; }); return out; }
  // Why a cell holds what it holds: { text, filled, value, uses: [[name, value]], own } or null for something typed.
  function why(t, w, r, i) {
    const c = t.columns[i], cell = (t.rows[r] || {})[c.id], f = w.forms[i], value = w.values[r][i]; if (plain(cell)) return { own: true, text: c.formula, value, why: cell.why }; if (!f) return null; const v = known(f, w.values, w.totals, r, i, w.rows);
    const filled = namesIn(f.tree).sort((a, b) => b.from - a.from).reduce((s, x) => { const y = v[x.name], put = y === null ? "?" : isNum(y) && y < 0 ? "(" + short(y) + ")" : short(y); return s.slice(0, x.from) + put + s.slice(x.from + x.name.length); }, c.formula); return { own: false, text: c.formula, filled, value, uses: Object.entries(v) };
  }
  const short = v => typeof v === "boolean" ? v ? "yes" : "no" : v === null || v === undefined ? "" : typeof v === "string" ? v : !isNum(v) ? "no value" : (a => a !== 0 && (a < 1e-6 || a >= 1e15) ? v.toPrecision(6) : String(+v.toPrecision(12)))(Math.abs(v));
  // A value as it is shown: with the places that were chosen, and a space between thousands so that nobody has to know which sign is which.
  function show(v, c) {
    if (!isNum(v)) return short(v);
    const fmt = c && c.format;
    const numVal = fmt === "percent" ? v * 100 : v;
    const places = c && c.places !== null && c.places !== undefined ? c.places : (fmt === "currency" ? 2 : null);
    let s = places !== null ? numVal.toFixed(places) : short(numVal);
    if (!/e/.test(s)) {
      const [a, b] = s.split(".");
      s = a.replace(/\B(?=(\d{3})+(?!\d))/g, a.replace("-", "").length > 4 ? "\u202f" : "") + (b ? "." + b : "");
    }
    if (fmt === "currency") return s.startsWith("-") ? "-$" + s.slice(1) : "$" + s;
    if (fmt === "percent") return s + "%";
    return s;
  }

  function sortRows(t, w, colIdx, dir) {
    const c = t.columns[colIdx];
    if (!c) return t;
    const mult = dir === "desc" ? -1 : 1;
    const pairs = t.rows.map((row, r) => ({ row, val: w && w.values[r] ? w.values[r][colIdx] : row[c.id], idx: r }));
    pairs.sort((a, b) => {
      const av = a.val, bv = b.val;
      const ae = av === null || av === undefined || av === "";
      const be = bv === null || bv === undefined || bv === "";
      if (ae && be) return a.idx - b.idx;
      if (ae) return 1;
      if (be) return -1;
      if (isNum(av) && isNum(bv)) return (av - bv) * mult || (a.idx - b.idx);
      return String(av).localeCompare(String(bv)) * mult || (a.idx - b.idx);
    });
    return Object.assign({}, t, { rows: pairs.map(p => p.row) });
  }
  function insertRow(t, at) {
    if (t.rows.length >= MOST.rows) return t;
    const idx = Math.max(0, Math.min(t.rows.length, Number.isInteger(at) ? at : t.rows.length));
    const rows = t.rows.slice();
    rows.splice(idx, 0, {});
    return Object.assign({}, t, { rows });
  }
  function duplicateRow(t, at) {
    if (t.rows.length >= MOST.rows || !t.rows[at]) return t;
    const rows = t.rows.slice();
    rows.splice(at + 1, 0, JSON.parse(JSON.stringify(t.rows[at])));
    return Object.assign({}, t, { rows });
  }
  function moveRow(t, at, delta) {
    const to = at + (delta > 0 ? 1 : -1);
    if (!t.rows[at] || to < 0 || to >= t.rows.length) return t;
    const rows = t.rows.slice();
    const [r] = rows.splice(at, 1);
    rows.splice(to, 0, r);
    return Object.assign({}, t, { rows });
  }
  function fillDown(t, colIdx, fromRow, count) {
    const c = t.columns[colIdx];
    if (!c || c.formula || !t.rows[fromRow]) return t;
    const val = t.rows[fromRow][c.id];
    const rows = t.rows.slice();
    const end = count ? Math.min(rows.length, fromRow + count + 1) : rows.length;
    for (let r = fromRow + 1; r < end; r++) {
      const next = Object.assign({}, rows[r]);
      if (val === undefined) delete next[c.id];
      else next[c.id] = JSON.parse(JSON.stringify(val));
      rows[r] = next;
    }
    return Object.assign({}, t, { rows });
  }
  const toTsv = (t, w) => [t.columns.map(c => c.name)].concat(w.values.map(r => r.map(v => short(v).replace(/[\t\r\n]+/g, " ")))).map(r => r.join("\t")).join("\n");

  // --- The one that does not fit in: a number twenty times the middle of the others, or a twentieth, with nothing near it. It asks, it never changes anything.
  function odd(t, w) {
    const out = []; t.columns.forEach((c, i) => {
      if (c.formula) return; const all = w.values.map((row, r) => [r, row[i]]).filter(([, v]) => isNum(v) && v !== 0); if (all.length < 5) return; const sizes = all.map(([, v]) => Math.abs(v)).sort((a, b) => a - b), mid = sizes[Math.floor(sizes.length / 2)], few = l => l.length > Math.max(1, all.length / 10) ? [] : l, near = sizes.filter(v => v < 20 * mid && v > mid / 20), alone = v => v > mid ? v >= 12 * near[near.length - 1] : v <= near[0] / 12, far = few(all.filter(([, v]) => Math.abs(v) >= 20 * mid)).concat(few(all.filter(([, v]) => Math.abs(v) <= mid / 20))).filter(([, v]) => alone(Math.abs(v)));      // when many are far away, or the way there has steps, the column is simply wide
      far.filter(([, v]) => !t.sure.includes(c.id + ":" + v)).forEach(([r, v]) => { const times = Math.abs(v) / mid; out.push({ row: r, column: i, value: v, times, message: show(v, c) + " is " + (times > 1 ? Math.round(times) + " times" : "1/" + Math.round(1 / times) + " of") + " the middle one of this column (" + show(mid, c) + "). Is that so?" }); });
    }); return out;
  }
  // --- Every formula cell and every total once more, with fractions or 40 digits (PLAYCED_AUDIT.sum). A generator, so a page can breathe. Gives
  // { same, wrong: [{ row, column, text }], open, says }. open: how many the second way cannot judge.
  function* audit(t, w, sum) {
    let same = 0, open = 0, count = 0; const wrong = [], look = (tree, values, value, row, column) => { const r = sum(tree, values, value); if (r.ok === true) same++; else if (r.ok === false) wrong.push({ row, column, text: r.text }); else open++; }, leaf = v => ({ op: "const", value: v, args: [], type: "num", from: 0, to: 0 }), tree = l => l.length === 1 ? leaf(l[0]) : { op: "add", args: [tree(l.slice(0, l.length >> 1)), tree(l.slice(l.length >> 1))], type: "num", from: 0, to: 0 };
    const typed = new Set(w.own.map(([r, i]) => r + ":" + i)); for (let i = 0; i < t.columns.length; i++) { const f = w.forms[i]; if (f) for (let r = 0; r < w.rows; r++) { if (w.values[r][i] === null || typed.has(r + ":" + i)) continue; look(f.tree, known(f, w.values, w.totals, r, i, w.rows), w.values[r][i], r, i); if (++count % 50 === 0) yield count; } if (t.columns[i].total === "sum" || t.columns[i].total === "mean") { const l = w.values.map(row => row[i]).filter(isNum); if (l.length) look(tree(l), {}, w.totals[i].sum, -1, i); yield count; } }
    const all = same + wrong.length + open; return { same, wrong, open, says: !all ? "Nothing here is worked out yet." : wrong.length ? wrong.length + (wrong.length === 1 ? " number comes" : " numbers come") + " out differently the second way." : same ? (same === 1 ? "1 number was" : same + " numbers were") + " worked out a second time, with the same result." + (open ? " " + open + " more the second way cannot judge." : "") : "The second way cannot judge this." };
  }

  // --- From and to other programs.
  // One cell as people write it: 1,234.50 and 12 are numbers. comma: this text writes 12,5 for twelve and a half. What is not surely a number stays a text.
  function cellOf(text, comma) {
    const s = String(text).trim(); if (!s) return undefined; let n = s.replace(/^[$\u20ac\u00a3\u00a5]\s*|\s*[$\u20ac\u00a3\u00a5]$/g, "").replace(/\u2212/g, "-"); n = comma ? /^[-+]?\d{1,3}([. \u00a0\u202f]\d{3})+(,\d+)?$|^[-+]?\d+(,\d+)?$/.test(n) ? n.replace(/[. \u00a0\u202f]/g, "").replace(",", ".") : n : /^[-+]?\d{1,3}([, \u00a0\u202f]\d{3})+(\.\d+)?$/.test(n) ? n.replace(/[, \u00a0\u202f]/g, "") : n;
    return /^[-+]?(\d+\.?\d*|\.\d+)(e[-+]?\d+)?$/i.test(n) && !/^[-+]?0\d/.test(n) && isNum(Number(n)) ? Number(n) : s.slice(0, MOST.text);      // 007 is a name, not a seven
  }
  // Rows of cells from copied text or a CSV file, with its own sign between the cells.
  function cells(text) {
    const s = String(text).replace(/^\ufeff/, "").replace(/\r\n?/g, "\n").replace(/\n$/, ""), first = s.split("\n")[0], sign = first.includes("\t") ? "\t" : (first.match(/;/g) || []).length > (first.match(/,/g) || []).length ? ";" : ",", rows = [[]]; let cell = "", quoted = false;
    for (let i = 0; i < s.length; i++) { const c = s[i]; if (quoted) { if (c !== "\"") cell += c; else if (s[i + 1] === "\"") { cell += c; i++; } else quoted = false; } else if (c === "\"" && !cell) quoted = true; else if (c === sign || c === "\n") { rows[rows.length - 1].push(cell); cell = ""; if (c === "\n") rows.push([]); } else cell += c; } rows[rows.length - 1].push(cell);
    const comma = sign !== "," && rows.some(r => r.some(c => /^\s*[-+]?\d+,\d+\s*$/.test(c))) && !rows.some(r => r.some(c => /^\s*[-+]?\d+\.\d+\s*$/.test(c))); return rows.map(r => r.map(c => cellOf(c, comma)));
  }
  function fromText(text) {
    const g = cells(text).filter(r => r.some(c => c !== undefined)), wide = Math.max(0, ...g.map(r => r.length)); if (!g.length) return { ok: false, message: "There is nothing in it." }; if (wide > MOST.columns || g.length > MOST.rows + 1) return { ok: false, message: "It has " + g.length + " rows and " + wide + " columns. A sheet holds " + MOST.rows + " and " + MOST.columns + "." };
    const head = g.length > 1 && g[0].every(c => c === undefined || typeof c === "string") && g[0].some(c => c !== undefined), columns = Array.from({ length: wide }, (_, i) => ({ id: "c" + (i + 1), name: head && g[0][i] ? g[0][i] : "Column " + (i + 1), unit: "", formula: "", places: null, total: "" })), rows = (head ? g.slice(1) : g).map(r => Object.fromEntries(r.map((c, i) => ["c" + (i + 1), c]).filter(([, c]) => c !== undefined)));
    return { ok: true, table: read({ columns, rows }) };
  }
  const csvCell = v => { const s = short(v); return /[",\n;]/.test(s) || /^[=+@]|^-[^\d.]/.test(s) ? "\"" + (/^[=+@]|^-[^\d.]/.test(s) ? "'" : "") + s.replace(/"/g, "\"\"") + "\"" : s; };      // a text that begins like a formula would run in another program, so it gets a sign in front
  const toCsv = (t, w) => [t.columns.map(c => csvCell(c.name + (c.unit ? " (" + c.unit + ")" : "")))].concat(w.values.map(r => r.map(csvCell))).map(r => r.join(",")).join("\r\n") + "\r\n";

  // --- A chart as a tree of [tag, attributes, ...children], so a page and a saved report draw the same. Colors are names of the look.
  const COLORS = ["var(--formula)", "var(--rows)", "var(--filler)"], nice = (from, to, about) => { const raw = (to - from) / about || 1, p = 10 ** Math.floor(Math.log10(raw)), k = [1, 2, 2.5, 5, 10].find(m => m * p >= raw * 0.999) * p, out = []; for (let v = Math.ceil(from / k - 1e-9) * k; v <= to + k * 1e-9; v += k) out.push(+v.toPrecision(12)); return out; }, cut = (s, n) => s.length > n ? s.slice(0, n - 1) + "\u2026" : s;
  function pick(t, w) { const nums = t.columns.map((c, i) => w.totals[i] && w.totals[i].count ? c.id : "").filter(Boolean), words = t.columns.find((c, i) => !c.formula && w.values.some(r => typeof r[i] === "string")), y = t.chart.y.filter(id => nums.includes(id)); return { nums, y: y.length ? y : nums.slice(-1), x: t.chart.x || (t.chart.kind === "bars" || t.chart.kind === "line" ? words ? words.id : "" : nums[0] || "") }; }
  function chart(t, w, wide = 560) {
    const kind = t.chart.kind; if (kind === "none") return null; const { x, y } = pick(t, w), at = id => t.columns.findIndex(c => c.id === id), xi = at(x), ys = y.map(at).filter(i => i >= 0); if (!ys.length || !w.rows) return null; const text = (tx, ty, s, more) => ["text", Object.assign({ x: +tx.toFixed(1), y: +ty.toFixed(1), fill: "var(--soft)", "font-size": 12 }, more), s], unit = c => c.unit ? " " + c.unit : "", name = r => xi < 0 ? "Row " + (r + 1) : short(w.values[r][xi]) || "Row " + (r + 1), body = [], head = ys.length > 1 ? 24 : 6;
    if (ys.length > 1) { let lx = 4; ys.forEach((i, k) => { const s = cut(t.columns[i].name, 24); body.push(["rect", { x: lx, y: 5, width: 10, height: 10, rx: 2, fill: COLORS[k] }], text(lx + 15, 14, s)); lx += 32 + s.length * 7; }); }
    const line = (x1, y1, x2, y2) => ["line", { x1: +x1.toFixed(1), y1: +y1.toFixed(1), x2: +x2.toFixed(1), y2: +y2.toFixed(1), stroke: "var(--line)", "stroke-width": 1 }], svg = (h, words) => ["svg", { viewBox: "0 0 " + wide + " " + Math.ceil(h), role: "img", "aria-label": words, class: "chart", "font-family": "system-ui, sans-serif" }, ...body];
    if (kind === "bars") {
      const rows = w.values.map((_, r) => r).filter(r => ys.some(i => isNum(w.values[r][i]))).slice(0, MOST.bars), all = rows.flatMap(r => ys.map(i => w.values[r][i])).filter(isNum), lo = Math.min(0, ...all), hi = Math.max(0, ...all), label = Math.min(170, 14 + Math.max(...rows.map(r => cut(name(r), 24).length)) * 6.8), left = label + (lo < 0 ? 46 : 0), right = wide - (ys.length === 1 ? 74 : 12), X = v => left + (v - lo) / (hi - lo || 1) * (right - left), bar = ys.length === 1 ? 18 : 11, slot = ys.length * (bar + 2) + 10, H = head + rows.length * slot + 22;
      nice(lo, hi, 5).forEach(v => body.push(line(X(v), head, X(v), H - 20), text(X(v), H - 6, show(v), { "text-anchor": "middle" })));
      rows.forEach((r, k) => { const top = head + k * slot + 4; body.push(text(label - 8, top + ys.length * (bar + 2) / 2 + 4, cut(name(r), 24), { "text-anchor": "end", fill: "var(--ink)" })); ys.forEach((i, j) => { const v = w.values[r][i]; if (!isNum(v)) return; const a = X(Math.min(0, v)), b = X(Math.max(0, v)), y0 = top + j * (bar + 2), q = Math.min(4, (b - a) / 2), d = v >= 0 ? "M" + a.toFixed(1) + " " + y0 + "H" + (b - q).toFixed(1) + "q" + q + " 0 " + q + " " + q + "V" + (y0 + bar - q) + "q0 " + q + " " + -q + " " + q + "H" + a.toFixed(1) + "z" : "M" + b.toFixed(1) + " " + y0 + "H" + (a + q).toFixed(1) + "q" + -q + " 0 " + -q + " " + q + "V" + (y0 + bar - q) + "q0 " + q + " " + q + " " + q + "H" + b.toFixed(1) + "z"; body.push(["path", { d, fill: COLORS[j] }]); if (ys.length === 1) body.push(text(v >= 0 ? b + 6 : a - 6, y0 + bar / 2 + 4, show(v, t.columns[i]), { fill: "var(--ink)", "text-anchor": v >= 0 ? "start" : "end" })); }); body.push(["rect", { x: 0, y: top - 5, width: wide, height: slot, fill: "transparent", "data-tip": name(r) + ": " + ys.map(i => t.columns[i].name + " " + show(w.values[r][i], t.columns[i]) + unit(t.columns[i])).join(", ") }]); });
      const left_ = w.rows - rows.length; if (left_ > 0 && rows.length === MOST.bars) body.push(text(wide - 4, 14, "The first " + rows.length + " of " + w.rows + " rows", { "text-anchor": "end" })); return svg(H, words(t, w));
    }
    const H = 300, byRow = kind === "line" && (xi < 0 || !w.values.some(r => isNum(r[xi]))), px = r => byRow ? r + 1 : w.values[r][xi], pts = ys.map(i => w.values.map((row, r) => [px(r), row[i], r]).filter(([a, b]) => isNum(a) && isNum(b)).sort((a, b) => kind === "line" ? a[0] - b[0] : 0)), all = pts.flat(); if (!all.length) return null;
    const span = k => { let a = Math.min(...all.map(p => p[k])), b = Math.max(...all.map(p => p[k])); if (k && a > 0 && a < b * 0.5) a = 0; if (k && b < 0 && b > a * 0.5) b = 0; if (a === b) { a -= Math.abs(a) * 0.1 || 1; b += Math.abs(b) * 0.1 || 1; } return [a, b]; }, [xa, xb] = span(0), [ya, yb] = span(1), ty = nice(ya, yb, 5), left = 16 + Math.max(...ty.map(v => show(v).length)) * 7, right = wide - (kind === "line" ? 66 : 14), top = head + 8, low = H - 34, X = v => left + 6 + (v - xa) / (xb - xa) * (right - left - 12), Y = v => low - (v - ya) / (yb - ya) * (low - top);
    ty.forEach(v => body.push(line(left, Y(v), right, Y(v)), text(left - 6, Y(v) + 4, show(v), { "text-anchor": "end" }))); if (byRow) { const n = w.rows, every = Math.ceil(n / Math.max(2, Math.floor((right - left) / 74))); for (let r = 0; r < n; r += every) body.push(text(X(r + 1), low + 16, cut(name(r), 10), { "text-anchor": "middle" })); } else nice(xa, xb, 6).forEach(v => body.push(text(X(v), low + 16, show(v), { "text-anchor": "middle" }))); if (!byRow) body.push(text((left + right) / 2, H - 4, t.columns[xi].name + (t.columns[xi].unit ? " (" + t.columns[xi].unit + ")" : ""), { "text-anchor": "middle" })); if (ys.length === 1) body.push(text(left, top - 2, t.columns[ys[0]].name + (t.columns[ys[0]].unit ? " (" + t.columns[ys[0]].unit + ")" : ""), { "font-weight": 600 }));
    const tip = p => (byRow ? name(p[2]) : (kind === "points" ? name0(p[2]) : "") + t.columns[xi].name + " " + show(p[0], t.columns[xi]) + unit(t.columns[xi])) + ": ", name0 = r => { const i = t.columns.findIndex((c, j) => !c.formula && w.values.some(row => typeof row[j] === "string")); return i < 0 ? "" : short(w.values[r][i]) + ", "; };
    pts.forEach((l, j) => { const c = t.columns[ys[j]]; if (kind === "line" && l.length) { body.push(["polyline", { points: l.map(p => X(p[0]).toFixed(1) + "," + Y(p[1]).toFixed(1)).join(" "), fill: "none", stroke: COLORS[j], "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }]); const end = l[l.length - 1]; body.push(["circle", { cx: +X(end[0]).toFixed(1), cy: +Y(end[1]).toFixed(1), r: 4, fill: COLORS[j], stroke: "var(--card)", "stroke-width": 2 }]); if (ys.length === 1) body.push(text(X(end[0]) + 8, Y(end[1]) + 4, show(end[1], c), { fill: "var(--ink)" })); } if (kind === "points") l.forEach(p => body.push(["circle", { cx: +X(p[0]).toFixed(1), cy: +Y(p[1]).toFixed(1), r: 5, fill: COLORS[j], stroke: "var(--card)", "stroke-width": 2 }])); });
    if (kind === "line") { const xs = [...new Set(all.map(p => p[0]))].sort((a, b) => a - b); xs.forEach((v, k) => { const a = k ? (X(xs[k - 1]) + X(v)) / 2 : left, b = k < xs.length - 1 ? (X(v) + X(xs[k + 1])) / 2 : right, here = pts.map((l, j) => [l.find(p => p[0] === v), t.columns[ys[j]]]).filter(([p]) => p); body.push(["rect", { x: +a.toFixed(1), y: top, width: +(b - a).toFixed(1), height: low - top, fill: "transparent", "data-tip": tip(here[0][0]) + here.map(([p, c]) => c.name + " " + show(p[1], c) + unit(c)).join(", ") }]); }); } else pts.forEach((l, j) => l.forEach(p => body.push(["circle", { cx: +X(p[0]).toFixed(1), cy: +Y(p[1]).toFixed(1), r: 14, fill: "transparent", "data-tip": tip(p) + t.columns[ys[j]].name + " " + show(p[1], t.columns[ys[j]]) + unit(t.columns[ys[j]]) }])));
    return svg(H, words(t, w));
  }
  // The chart in words, for whoever does not see it.
  function words(t, w) { const { x, y } = pick(t, w), at = id => t.columns.findIndex(c => c.id === id), xi = at(x), says = y.map(id => { const i = at(id), s = w.totals[i], c = t.columns[i]; if (!s || !s.count) return ""; const top = w.values.findIndex(r => r[i] === s.max), n = xi >= 0 && typeof w.values[top][xi] === "string" ? w.values[top][xi] : "row " + (top + 1); return c.name + " from " + show(s.min, c) + " to " + show(s.max, c) + (c.unit ? " " + c.unit : "") + ", largest at " + n; }).filter(Boolean); return CHARTS[t.chart.kind] + " of " + w.rows + (w.rows === 1 ? " row: " : " rows: ") + says.join("; ") + "."; }

  // The numbers that others may point at: [{ key, value, unit, places }]. key is what a text writes between { and }: the sheet, the column, and which number.
  function numbers(name, t, w) { return t.columns.flatMap((c, i) => { const s = w.totals[i]; if (!s || !s.count) return []; return Object.entries(TOTALS).map(([k, word]) => ({ key: [name, c.name, word].join(" ").replace(/[{}]/g, "").replace(/\s+/g, " ").trim(), value: s[k], unit: k === "count" ? "" : c.unit, places: k === "count" ? 0 : c.places })); }); }
  const blank = () => read({ columns: [{ id: "c1", name: "What", formula: "" }, { id: "c2", name: "Price" }, { id: "c3", name: "Count" }, { id: "c4", name: "Cost", formula: "price * count", total: "sum" }], rows: [{}, {}, {}], chart: { kind: "none", x: "c1", y: ["c4"] } });
  return { MOST, TOTALS, CHARTS, FORMATS, ALIGNS, colLetter, read, blank, freshId, keys, rename, work, why, odd, audit, cellOf, cells, fromText, toCsv, toTsv, sortRows, insertRow, duplicateRow, moveRow, fillDown, chart, words, numbers, show, short, pick };
})(window.FDIP.kernel);
// ==== TABLE END ====
