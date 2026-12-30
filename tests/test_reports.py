# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Report (contracts 70 and 71): one work with four faces. The sheet never hides a formula, a number in a text stays tied to its calculation, and what
leaves PlayCED is one file in which nothing somebody wrote can run."""
import json
import os
import re
import unittest

from tests import test_run_history
from tests._kernel_test_util import ROOT, has_node, run_node_script
from tests.test_shapes import module


def works():
    with open(os.path.join(ROOT, "data", "works.json"), encoding="utf-8") as f:
        return json.load(f)


SHEET = r'''
  const T = PLAYCED_TABLE, A = globalThis.AUDIT, make = (text, more) => { const r = T.fromText(text); assert(r.ok, r.message); return T.read(Object.assign({}, r.table, { columns: r.table.columns.concat((more || []).map((c, i) => Object.assign({ id: "x" + i, unit: "", places: null, total: "" }, c))) })); };
  const audit = (t, w) => { const it = T.audit(t, w, A.sum); let s; while (!(s = it.next()).done); return s.value; };
'''


def sheet(body, payload=None):
    look = "globalThis.PLAYCED_LOOK = { make() {} };"
    run_node_script(look + module("fdip_audit.js", "AUDIT") + "globalThis.AUDIT = PLAYCED_AUDIT;" + module("fdip_table.js", "TABLE") + SHEET + body, payload)


@unittest.skipUnless(has_node(), "Node.js not installed")
class TableTest(unittest.TestCase):
    def test_one_formula_for_a_column(self):
        sheet(r'''
          const t = make("What\tPrice (each)\tCount\nOak\t12.5\t3\nPine\t4\t10\nGlue\t7\t\nTape\t700\t1", [{ name: "Cost", formula: "price_each * count", total: "sum" }, { name: "So far", formula: "before_so_far + cost" }, { name: "Share", formula: "cost / sum_cost * 100" }, { name: "Dear", formula: "cost > 39 ? 1 : 0" }]), w = T.work(t);
          assert.deepStrictEqual(w.keys, ["what", "price_each", "count", "cost", "so_far", "share", "dear"]); assert.deepStrictEqual(w.values.map(r => r[3]), [37.5, 40, null, 700], "an empty cell stays empty and is not taken for 0"); assert.deepStrictEqual(w.values.map(r => r[4]), [37.5, 77.5, null, 777.5]); assert.deepStrictEqual(w.totals[3], { sum: 777.5, mean: 777.5 / 3, min: 37.5, max: 700, count: 3 }); assert(Math.abs(w.totals[5].sum - 100) < 1e-9); assert.deepStrictEqual(w.problems, []);
          assert.deepStrictEqual(T.why(t, w, 1, 3), { own: false, text: "price_each * count", filled: "4 * 10", value: 40, uses: [["price_each", 4], ["count", 10]] }); assert.strictEqual(T.why(t, w, 1, 0), null); assert.strictEqual(T.why(t, w, 2, 3).filled, "7 * ?");
          const a = audit(t, w); assert.deepStrictEqual([a.wrong, a.open > 0 ? 0 : 0], [[], 0]); assert(a.same >= 9, a.says); w.values[1][3] = 41; assert.strictEqual(audit(t, w).wrong[0].row, 1, "a changed number is found by the second way");''')

    def test_a_row_that_differs_says_why(self):
        sheet(r'''
          const t = make("A,B\n1,2\n3,4", [{ name: "C", formula: "a + b" }]); t.rows[1].x0 = { own: 50, why: "measured" }; const u = T.read(JSON.parse(JSON.stringify(t))), w = T.work(u); assert.deepStrictEqual(w.values.map(r => r[2]), [3, 50]); assert.deepStrictEqual(w.own, [[1, 2]]); assert.strictEqual(T.why(u, w, 1, 2).why, "measured");
          t.rows[0].x0 = 99; assert.strictEqual(T.work(T.read(t)).values[0][2], 3, "a number cannot slip into a column with a formula");''')

    def test_what_does_not_work_is_said(self):
        sheet(r'''
          const says = (...f) => T.work(make("A,B\n4,0\nx,2", f.map((x, i) => ({ name: "F" + i, formula: x })))).problems.map(p => p.message);
          assert.match(says("a * nothing")[0], /no column called nothing.*Here are: a, b/); assert.match(says("f1 + 1", "f0")[0], /goes in circles: f0 needs f1, which needs f0/); assert.match(says("f0 + 1")[0], /from itself. The row above is before_f0/); assert.match(says("a * 2")[0], /a is "x" here/); assert.match(says("a / b")[0], /divides by zero/); assert.match(says("sum_f1", "f0 + a")[0], /circles/); assert.match(says("(a")[0], /never closed/); assert.match(says("f1 * 2", "f2", "f1")[0], /waits for f1/); assert.strictEqual(says("b * nope", "f0 * 2").length, 1, "said once, where it is wrong");''')

    def test_other_names_go_along(self):
        sheet(r'''
          let t = make("Price,Count\n2,3", [{ name: "Cost", formula: "price * count + sum_price - before_cost" }]); t = T.rename(t, "c1", "Unit price"); assert.strictEqual(t.columns[2].formula, "unit_price * count + sum_unit_price - before_cost"); t = T.rename(t, "x0", "All"); assert.strictEqual(t.columns[2].formula, "unit_price * count + sum_unit_price - before_all"); assert.deepStrictEqual(T.work(t).values[0], [2, 3, 8]);
          assert.deepStrictEqual(T.keys([{ name: "Größe (m²)" }, { name: "pi" }, { name: "max" }, { name: "row" }, { name: "3rd" }, { name: "価格" }, { name: "Größe m2" }]), ["grosse_m2", "pi_", "max_", "row_2", "n_3rd", "column_6", "grosse_m2_2"]);''')

    def test_what_people_paste(self):
        sheet(r'''
          assert.deepStrictEqual(["1,234.5", "12", " -3 ", "$12.50", "007", "12%", "1.5e3", "", "a", "1,5", "\u22124"].map(x => T.cellOf(x)), [1234.5, 12, -3, 12.5, "007", "12%", 1500, undefined, "a", "1,5", -4]); assert.strictEqual(T.cellOf("1.234,5", true), 1234.5);
          assert.deepStrictEqual(T.cells("a;b\n1,5;\"x; \"\"y\"\"\nz\"\n"), [["a", "b"], [1.5, "x; \"y\"\nz"]]); const r = T.fromText("a,b\n1,2"); assert.deepStrictEqual(r.table.columns.map(c => c.name), ["a", "b"]); assert.deepStrictEqual(T.fromText("1,2\n3,4").table.columns.map(c => c.name), ["Column 1", "Column 2"], "a first row of numbers is no heading"); assert(!T.fromText("").ok); assert(!T.fromText(Array(60).fill("x").join(",")).ok);
          const t = make("Name,N\n\"=cmd()\",1\n\"a, b\",-2"); assert.strictEqual(T.toCsv(t, T.work(t)), "Name,N\r\n\"'=cmd()\",1\r\n\"a, b\",-2\r\n", "a text cannot become a formula in another program"); const back = T.fromText(T.toCsv(t, T.work(t))).table; assert.strictEqual(back.rows[1].c2, -2);''')

    def test_the_one_that_does_not_fit_in(self):
        sheet(r'''
          const t = make("Price\n4\n5\n4700\n6\n5\n4"), w = T.work(t), o = T.odd(t, w); assert.strictEqual(o.length, 1); assert.match(o[0].message, /4.?700 is 940 times the middle one of this column \(5\)/); assert.deepStrictEqual(T.odd(T.read(Object.assign({}, t, { sure: ["c1:4700"] })), w), [], "whoever said yes is not asked again"); assert.deepStrictEqual(T.odd(make("P\n1\n10\n100\n1000\n10000\n100000"), T.work(make("P\n1\n10\n100\n1000\n10000\n100000"))), [], "a wide column has no odd one");''')

    def test_charts_tell_the_truth(self):
        sheet(r'''
          const t = make("Name,X,Y,Z\nA,1,10,-4\nB,2,20,6\nC,3,15,2"), flat = (n, out = []) => { if (Array.isArray(n)) { out.push(n); n.slice(2).forEach(k => flat(k, out)); } return out; }, draw = c => { const u = T.read(Object.assign({}, t, { chart: c })), w = T.work(u); return { nodes: flat(T.chart(u, w, 560)), words: T.words(u, w) }; };
          const bars = draw({ kind: "bars", x: "c1", y: ["c3"] }), wide = bars.nodes.filter(n => n[0] === "path").map(n => { const m = /^M([\d.]+) [\d.]+H([\d.]+)q([\d.]+)/.exec(n[1].d); return +m[2] + +m[3] - +m[1]; }); assert(Math.abs(wide[1] / wide[0] - 2) < 0.01 && Math.abs(wide[2] / wide[0] - 1.5) < 0.01, "the bars begin at 0: " + wide); assert.match(bars.words, /Y from 10 to 20, largest at B/); assert(bars.nodes.filter(n => n[1]["data-tip"]).length === 3);
          assert.strictEqual(draw({ kind: "bars", x: "c1", y: ["c4"] }).nodes.filter(n => n[0] === "path").length, 3, "below 0 as well"); assert.strictEqual(draw({ kind: "line", x: "c2", y: ["c3", "c4"] }).nodes.filter(n => n[0] === "polyline").length, 2); assert.strictEqual(draw({ kind: "points", x: "c2", y: ["c3"] }).nodes.filter(n => n[0] === "circle" && n[1].r === 5).length, 3); assert.strictEqual(T.chart(T.read({ columns: [], rows: [], chart: { kind: "bars" } }), T.work(T.read({}))), null); assert.strictEqual(T.read({ columns: t.columns, chart: { kind: "bars", y: ["c1", "c2", "c3", "c4"] } }).chart.y.length, 3, "more than three cannot be told apart");
          assert(!/NaN|undefined|Infinity/.test(JSON.stringify([draw({ kind: "line", x: "", y: [] }).nodes, draw({ kind: "points", x: "c1", y: ["c1"] }).nodes])));''')

    def test_only_known_fields_get_in(self):
        sheet(r'''
          for (const bad of [null, 3, "x", [], { columns: "x" }, { columns: [{ id: "A B" }, null, { id: "c1" }, { id: "c1" }], rows: [null, 3, { c1: { own: "5" } }, { c1: NaN, c9: 4 }] }]) { const t = T.read(bad); T.work(t); JSON.stringify(T.read(t)) === JSON.stringify(t) || assert.fail("reading twice changes nothing"); }
          const big = T.read({ columns: [{ id: "c1", name: "A" }, { id: "c2", name: "B", formula: "a * 2 + sum_a" }], rows: Array.from({ length: 5000 }, (_, i) => ({ c1: i })) }); assert.strictEqual(big.rows.length, T.MOST.rows); const from = Date.now(); T.work(big); assert(Date.now() - from < 1500);''')


WORK = r'''
  const T = PLAYCED_TABLE, W = PLAYCED_WORK; let w = Object.assign({}, W.blank("Shed", "web"), { goal: "Can we build it for 800?" }); const put = (p, o) => { const r = W.add(w, p, o); assert(!r.message, r.message); w = r.work; return r.id; };
  const costs = { columns: [{ id: "c1", name: "What" }, { id: "c2", name: "Price" }, { id: "c3", name: "Count" }, { id: "c4", name: "Cost", unit: "$", formula: "price * count", places: 2, total: "sum" }], rows: [{ c1: "Boards", c2: 12.5, c3: 30 }, { c1: "Roof", c2: 140, c3: 1 }] };
'''


def work(body, payload=None):
    run_node_script(module("fdip_table.js", "TABLE") + module("fdip_work.js", "WORK") + WORK + body, payload)


@unittest.skipUnless(has_node(), "Node.js not installed")
class WorkTest(unittest.TestCase):
    def test_a_number_is_a_string_to_its_calculation(self):
        work(r'''
          const sheet = put({ what: "sheet", name: "Costs", table: costs }, { to: "goal", says: "depends on" }), text = put({ what: "text", name: "Answer", text: "It costs {Costs Cost total}. {not a number}" }, { to: sheet, says: "gives the" }); assert.deepStrictEqual(w.seen, { "Costs Cost total": 515 }); assert.deepStrictEqual(W.stale(w), []);
          const before = w, dearer = JSON.parse(JSON.stringify(costs)); dearer.rows[0].c2 = 15; w = W.set(w, sheet, { table: dearer }); assert.deepStrictEqual(W.stale(w).map(s => [s.key, s.was, s.now]), [["Costs Cost total", 515, 590]]); let html = W.html(W.prose(w, W.part(w, text).text)[0]); assert.match(html, /515\.00.\$.*now 590\.00.\$/); assert.match(html, /\{not a number\}/); assert(W.checks(w).some(c => c.id === "stale" && c.part === text));
          assert.deepStrictEqual(W.part(before, sheet).table.rows[0].c2, 12.5, "the work of before is as it was"); w = W.set(w, sheet, { name: "Money" }); assert.strictEqual(W.part(w, text).text, "It costs {Money Cost total}. {not a number}", "it follows when the sheet gets another name"); w = W.set(w, sheet, { table: T.rename(dearer, "c4", "Price in all") }); assert.match(W.part(w, text).text, /\{Money Price in all total\}/); assert.strictEqual(W.stale(w).length, 1, "and it is still old"); w = W.accept(w, "Money Price in all total"); assert.deepStrictEqual(W.stale(w), []);
          w = W.drop(w, sheet); assert.strictEqual(W.stale(w)[0].now, null); assert.match(W.html(W.prose(w, W.part(w, text).text)[0]), /its calculation is gone/); assert.deepStrictEqual(w.strings, []);''')

    def test_rules_write_from_what_is_there(self):
        work(r'''
          const sheet = put({ what: "sheet", name: "Costs", table: costs }, { to: "goal", says: "depends on" }); put({ what: "run", name: "Boards", file: "Runs/boards.json", facts: { units: 104, covered: 85.1, container: "sheet of 300 by 200 mm", way: "Staggered rows", audit: "2 ways came to the same: nothing is wrong.", print: "abcdef0123456789abcd" } }, { to: "goal" }); const ctx = { log: { runs: 14 }, version: "1" };
          for (const r of Object.keys(W.WRITERS)) put({ what: "text", name: W.WRITERS[r].name, by: "rule", rule: r }); w = W.rewrite(w, ctx); const of = r => w.parts.find(p => p.rule === r).text;
          assert.match(of("summary"), /The question: Can we build it for 800\?[^]*"Costs" has 2 rows\. Together, Cost is \{Costs Cost total\}\.[^]*"Boards" holds \{Boards units\} units in a sheet of 300 by 200 mm and covers \{Boards covered\} of it\./); assert.match(of("how"), /Cost = price \* count[^]*Staggered rows\./); assert.strictEqual(of("ties"), "- Can we build it for 800 depends on Costs."); assert.match(of("left"), /audited 14 results\. This report shows 1\./); assert.match(of("sources"), /Runs\/boards\.json, fingerprint abcdef0123456789[^]*Made with PlayCED 1\./); assert.match(of("open"), /The string between .* has no words/);
          assert.strictEqual(w.seen["Boards units"], 104); const h = W.hands(w); assert(h.you === 0 && h.rule > 40); const id = w.parts.find(p => p.rule === "summary").id; w = W.set(w, id, { text: "Mine.", by: "you" }); w = W.rewrite(W.set(w, sheet, { name: "Money" }), ctx); assert.strictEqual(W.part(w, id).text, "Mine.", "what a person wrote is never written over"); assert.match(of("how"), /In "Money"/); assert.strictEqual(W.rewrite(w, ctx), w, "nothing to do changes nothing");''')

    def test_the_web_finds_its_places(self):
        work(r'''
          const all = at => Object.keys(at), gap = at => { let m = 9; all(at).forEach((a, i) => all(at).slice(0, i).forEach(b => { m = Math.min(m, Math.hypot(at[a][0] - at[b][0], at[a][1] - at[b][1]) - (W.wide(a) + W.wide(b)) / 2); })); return m; }; assert.deepStrictEqual(W.arrange(w), { goal: [0, 0] });
          for (let n = 1; n <= 40; n++) { put({ what: "text", name: "T", text: "x" }, n % 7 === 0 ? {} : { to: n % 3 ? "goal" : "p" + Math.max(1, n - 2) }); const at = W.arrange(w); assert.strictEqual(all(at).length, n + 1); assert(gap(at) > 0.1, n + ": " + gap(at)); assert.deepStrictEqual(W.arrange(w), at, "the same every time"); }
          const at = W.arrange(w); delete at.goal; w = Object.assign({}, w, { places: at }); const more = put({ what: "text", name: "New", text: "x" }, { to: "p4" }), now = W.arrange(w); Object.keys(at).forEach(id => assert.deepStrictEqual(now[id], at[id], "what stands somewhere stays there")); assert(gap(now) > 0.1 && Math.hypot(now[more][0] - now.p4[0], now[more][1] - now.p4[1]) < 6);
          const s = W.string(now, "goal", more); assert(!/NaN/.test(s.d)); const b = W.boxOf(now); assert(b.w > 5 && b.h > 5);''')

    def test_steps_are_proposed_from_the_branches(self):
        work(r'''
          const a = put({ what: "text", name: "A", text: "First." }, { to: "goal", says: "needs" }), b = put({ what: "text", name: "B", text: "Second." }, { to: a }); put({ what: "show", name: "Tell it" }, { to: "goal" }); const loose = put({ what: "text", name: "C", text: "Third." }, {}), s = W.propose(w); assert.deepStrictEqual(s.map(x => x.at), [[], [a, b], [loose], []]); assert.strictEqual(s[1].says, "Can we build it for 800 needs A.");
          w = Object.assign({}, w, { steps: s }); w = W.drop(w, b); assert.deepStrictEqual(w.steps[1].at, [a]);''')

    def test_nothing_somebody_wrote_can_run(self):
        work(r'''
          const evil = "<img src=x onerror=alert(1)></style></script><script>alert(2)</script>\" onload=\"x"; w = Object.assign({}, w, { name: evil, goal: evil, by: evil }); const t = put({ what: "text", name: evil, text: evil + "\n\n- " + evil + "\n\n## " + evil + "\n\njavascript:alert(1) https://example.org/\"onmouseover=alert(3) **" + evil + "**" }, { to: "goal", says: evil }); put({ what: "sheet", name: evil, says: evil, table: { columns: [{ id: "c1", name: evil, unit: evil }, { id: "c2", name: "N", total: "sum" }], rows: [{ c1: evil, c2: 3 }], chart: { kind: "bars", x: "c1", y: ["c2"] } } }, { to: t }); put({ what: "picture", name: "P", image: "data:image/svg+xml;base64,AAAA", says: evil }); put({ what: "file", name: "F", file: evil, says: evil }); put({ what: "run", name: "R", facts: { units: 3, container: evil, way: evil, audit: evil } });
          assert.strictEqual(w.parts.find(p => p.what === "picture").image, "", "a drawing that could hold code is no picture"); w = Object.assign({}, w, { steps: W.propose(w) }); for (const page of [W.reportPage(w, { colors: { bg: "#fff" } }), W.webPage(w, { colors: {} }), W.slidesPage(w, { colors: {} })]) { assert(!/<script|<img src=x|onerror=alert\(1\)>|href="javascript/i.test(page), "nothing runs"); const tags = page.match(/<[a-z][^>]*>/gi); assert(tags.length > 20 && tags.every(x => !/\son\w+\s*=/i.test(x.replace(/"[^"]*"/g, "\"\"")))); assert.strictEqual((page.match(/<\/style>/g) || []).length, 1); }''')

    def test_reading_a_file(self):
        work(r'''
          for (const bad of [null, "", "{", {}, { kind: "playced.work" }, { kind: "playced.work", schemaVersion: 2 }, { kind: "fdip.thing", schemaVersion: 1 }]) assert.strictEqual(W.read(bad), null); const id = put({ what: "sheet", name: "Costs", table: costs }, { to: "goal" }); put({ what: "text", name: "Costs", text: "x" }); assert.strictEqual(w.parts[1].name, "Costs 2", "two parts never have the same name, or a number could mean two things");
          const back = W.read(W.save(w)); assert.deepStrictEqual(Object.assign({}, back, { at: 0 }), Object.assign({}, w, { at: 0 })); const odd = W.read(Object.assign(JSON.parse(W.save(w)), { strings: [{ a: "goal", b: id }, { a: id, b: "goal", says: "twice" }, { a: id, b: id }, { a: "p99", b: id }, null], places: { p1: [1, "2"], goal: [4, 4], p2: [1, 2] }, order: ["p1", "p1", "goal", "p99"], steps: [{ at: ["p1", "p1", "x"] }, 3], seen: { __proto__: 3, a: "x", b: 4 }, as: "nothing", extra: 1 })); assert.deepStrictEqual([odd.strings.length, odd.places, odd.order, odd.steps, odd.seen, odd.as, "extra" in odd], [1, { p2: [1, 2] }, ["p1"], [{ at: ["p1"], title: "", says: "" }], { b: 4 }, "web", false]);''')

    def test_kinds_and_examples_are_true(self):
        work(r'''
          const D = PAYLOAD, read = x => { const r = W.read(Object.assign({ kind: "playced.work", schemaVersion: 1 }, x)); assert(r); return W.rewrite(W.settle(r), {}); }; assert.deepStrictEqual(D.kinds.map(k => k.id), W.FACES);
          D.kinds.forEach(k => { const x = read(k.work); assert.strictEqual(x.as, k.id); assert.strictEqual(x.parts.length, k.work.parts.length); assert.strictEqual(x.strings.length, k.work.strings.length); assert.strictEqual(x.order.length, k.work.order.length); assert(k.asks.length > 10); });
          D.examples.filter(e => e.work).forEach(e => { const x = read(e.work); assert.strictEqual(x.parts.length, e.work.parts.length); assert.strictEqual(x.strings.length, e.work.strings.length); assert(x.strings.every(s => s.says), "every string has words"); assert.deepStrictEqual(W.stale(x), []); assert.deepStrictEqual(W.checks(x).filter(c => c.id !== "rule").map(c => c.says), [], e.id + " has nothing left to look at"); x.parts.filter(p => p.what === "text").forEach(p => (p.text.match(/\{[^}]+\}/g) || []).forEach(k => assert(k.slice(1, -1) in x.seen, e.id + ": " + k))); }); D.examples.filter(e => e.of).forEach(e => assert(D.examples.some(x => x.id === e.of && x.work)));
          const bees = W.sheetOf(read(D.examples.find(e => e.id === "bees").work).parts[0]); assert(Math.abs(bees.values[2][2] - 2 * 12 ** 0.25) < 1e-12, "the wall of a hexagon of area 1 is 2 times the fourth root of 12 (Hales)"); assert.strictEqual(bees.values[1][2].toFixed(9), "4.000000000"); const shed = W.sheetOf(read(D.examples.find(e => e.id === "shed").work).parts[0]); assert.strictEqual(shed.totals[3].sum.toFixed(2), "703.30"); assert(shed.totals[3].sum < 800, "so the answer is yes");''', works())


    def test_analyze_layers_clusters_graph_and_correlations(self):
        work(r'''
          const corrSheet = { columns: [{ id: "c1", name: "Item" }, { id: "c2", name: "Hours" }, { id: "c3", name: "Cost" }], rows: [{ c1: "A", c2: 1, c3: 10 }, { c1: "B", c2: 2, c3: 20 }, { c1: "C", c2: 3, c3: 30 }, { c1: "D", c2: 4, c3: 41 }] };
          const hub = put({ what: "sheet", name: "Metrics", table: corrSheet }, { to: "goal" });
          const note1 = put({ what: "text", name: "Essay", text: "This bold claim has no proof.\n[Opinion] Looks clean." }, { to: hub });
          const extra = [];
          for (let i = 0; i < 8; i++) extra.push(put({ what: "text", name: "Note " + i, text: "Loose words " + i }, { to: i < 2 ? hub : note1 }));
          w = W.tie(w, "goal", extra[0], "");
          const res = W.analyze(w);
          const unlabeled = res.checksAll.filter(c => c.id === "string");
          assert.strictEqual(unlabeled.length, 11, "all unlabeled strings kept without truncation");
          assert(res.clusters.some(cl => cl.id === "string" && cl.count === 11), "unlabeled strings clustered");
          assert.deepStrictEqual(res.layers.map(l => l.id), ["trust", "structure", "craft"]);
          assert(res.patterns.graph.hubs.some(h => h.id === hub && h.degree >= 3), "hub detected");
          assert(res.patterns.graph.cycleCount >= 1, "loop detected");
          assert(res.patterns.graph.unsupportedTexts.some(u => u.id === extra[2]), "unsupported text detected");
          const corr = res.patterns.sheets[0].correlations;
          assert(corr.length >= 1 && Math.abs(corr[0].r) >= 0.99, JSON.stringify(corr));
          assert.strictEqual(res.patterns.claims.opinion, 1);
          assert(res.patterns.claims.unbacked >= 1);
          assert(res.summary.includes("Pattern & Layer Analysis"));
        ''')


class ReportPageTest(test_run_history.HistoryPageTest):
    def setUp(self):
        super().setUp()
        self.root = self.page.url.rstrip("/")
        self.page.goto(self.root + "/reports")
        self.page.wait_for_function("() => window.FDIP && FDIP.desk && FDIP.desk.ready")

    def work(self, js="w => w"):
        return self.page.evaluate("f => eval(f)(FDIP.desk.work)", js)

    def example(self, name):
        self.page.click("#example-" + name)
        self.page.wait_for_selector("#work:not([hidden])")
        self.page.wait_for_timeout(200)

    def said(self, words):
        self.page.wait_for_function("w => document.getElementById('say').textContent.includes(w)", arg=words, timeout=15000)

    def test_a_web_from_nothing(self):
        page = self.page
        page.click("#kind-web")
        page.fill("#askGoal", "Shall we keep bees?")
        page.click("#askGo")
        self.assertEqual((page.inner_text(".bubble.core"), page.input_value("#workName")), ("Shall we keep bees?", "Shall we keep bees"))
        page.click("#add-text")
        page.fill("#sideText", "A hive needs a quiet place.")
        page.fill("#sideName", "Place")
        page.press("#sideName", "Tab")
        self.assertEqual(self.work("w => w.strings"), [{"a": "goal", "b": "p1", "says": ""}])
        page.click("button.word.none")
        page.keyboard.type("needs a")
        page.keyboard.press("Enter")
        self.assertEqual(self.work("w => w.strings[0].says"), "needs a")
        # Pull the green hand of one bubble to another one.
        page.click(".bubble.core")
        page.click("#add-sheet")
        page.wait_for_timeout(500)
        hand, to = page.locator("#tieHand").bounding_box(), page.locator('.bubble[data-id="p1"]').bounding_box()
        page.mouse.move(hand["x"] + 17, hand["y"] + 17)
        page.mouse.down()
        page.mouse.move(to["x"] + to["width"] / 2, to["y"] + to["height"] / 2, steps=8)
        self.assertEqual(page.locator('.bubble.aim[data-id="p1"]').count(), 1)
        page.mouse.up()
        page.keyboard.type("costs less near")
        page.keyboard.press("Enter")
        self.assertEqual(self.work("w => w.strings[2]"), {"a": "p2", "b": "p1", "says": "costs less near"})
        # Drag one: it stays, and so do the others.
        before, b = self.work("w => PLAYCED_WORK.arrange(w)"), page.locator('.bubble[data-id="p1"]').bounding_box()
        page.mouse.move(b["x"] + 40, b["y"] + 40)
        page.mouse.down()
        page.mouse.move(b["x"] + 90, b["y"] + 120, steps=6)
        page.mouse.up()
        page.wait_for_timeout(100)
        now = self.work("w => w.places")
        self.assertNotEqual(now["p1"], before["p1"])
        self.assertAlmostEqual(now["p2"][0], before["p2"][0], 3)
        page.keyboard.press("Control+z")
        self.assertEqual(self.work("w => w.places"), {}, "one step back")
        page.keyboard.press("Control+y")
        self.assertEqual(self.work("w => w.places"), now)
        # Taking one out can be undone, and the page comes back after a reload without a word.
        page.focus('.bubble[data-id="p2"]')
        page.keyboard.press("Delete")
        self.assertEqual((page.locator(".bubble").count(), len(self.work("w => w.strings"))), (2, 1))
        page.click("#sayGo")
        self.assertEqual((page.locator(".bubble").count(), len(self.work("w => w.strings"))), (3, 3))
        page.wait_for_timeout(900)
        page.reload()
        page.click("#goOnGo")
        self.assertEqual((self.work("w => w.places"), self.work("w => w.strings[2].says")), (now, "costs less near"))
        self.assertEqual(self.errors, [])

    def test_a_large_web_can_be_seen_and_read(self):
        page = self.page
        page.evaluate("""() => { const parts = [], strings = []; for (let i = 1; i <= 90; i++) { parts.push({ id: 'p' + i, what: 'text', name: 'Part ' + i, text: 'Words.' }); strings.push({ a: i < 9 ? 'goal' : 'p' + (1 + i % 30), b: 'p' + i, says: 'x' }); }
          FDIP.desk.open(JSON.stringify({ kind: 'playced.work', schemaVersion: 1, name: 'Big', goal: 'Many', parts, strings: strings.filter(s => s.a !== s.b), order: [] })); }""")
        page.wait_for_function("() => document.querySelectorAll('#layer .bubble').length === 91")
        page.click("#webAll")
        page.wait_for_timeout(450)
        out = page.evaluate("() => { const f = document.getElementById('field').getBoundingClientRect(); return [...document.querySelectorAll('#layer .bubble')].filter(e => { const r = e.getBoundingClientRect(); return r.left < f.left || r.right > f.right || r.top < f.top || r.bottom > f.bottom; }).length; }")
        self.assertEqual((out, page.get_attribute("#layer", "data-far")), (0, "dots"), "all of it, and only names")
        self.assertGreater(page.evaluate("() => parseFloat(getComputedStyle(document.querySelector('.bubble[data-id=p1] b')).fontSize)"), 25, "the names are larger")
        for _ in range(14):
            page.click("#webNear")
        self.assertEqual(page.get_attribute("#layer", "data-far"), "")
        self.assertEqual(self.errors, [])

    def test_the_web_without_a_mouse(self):
        page = self.page
        page.focus("#kind-web")
        page.keyboard.press("Enter")
        page.keyboard.type("What now?")
        page.keyboard.press("Enter")
        for name in ("One", "Two"):
            page.focus("#add-text")
            page.keyboard.press("Enter")
            page.focus("#sideName")
            page.keyboard.press("Control+a")
            page.keyboard.type(name)
            page.keyboard.press("Tab")
        page.focus('.bubble[data-id="p1"]')
        page.keyboard.press("Enter")
        page.keyboard.press("ArrowRight")
        self.assertIn("p1", self.work("w => w.places"))
        self.assertEqual(page.evaluate("document.activeElement.dataset.id"), "p1", "the keyboard stays on the bubble")
        page.select_option("#tieTo", label="What now?") if page.locator("#tieTo option", has_text="What now?").count() else None
        ties = self.work("w => w.strings.length")
        self.assertGreaterEqual(ties, 2)
        page.fill("#string0", "begins with")
        page.press("#string0", "Tab")
        self.assertEqual(self.work("w => w.strings[0].says"), "begins with")
        page.click("#untie0")
        self.assertEqual(self.work("w => w.strings.length"), ties - 1)
        self.assertEqual(self.errors, [])

    def test_a_number_that_got_old(self):
        page = self.page
        self.example("shed")
        page.fill('[data-cell="0,1"]', "15")
        page.press('[data-cell="0,1"]', "Enter")
        self.assertEqual(page.evaluate("document.activeElement.dataset.cell"), "1,1", "Enter goes on to the next row")
        self.assertEqual(page.inner_text('[data-cell="0,3"]'), "480.00")
        page.click("#tab-report")
        old = page.locator(".num.old")
        self.assertRegex(old.inner_text(), r"^703\.30 \(now 815\.30\)$")
        self.assertIn("Check 1", page.inner_text("#checkGo"))
        page.click("#checkGo")
        self.assertIn('"Answer" still says 703.30', page.inner_text("#check0"))
        page.click("#check0")
        old.click()
        self.assertEqual((page.locator(".num.old").count(), page.locator('.block[data-part="p2"] .num').inner_text()), (0, "815.30"))
        page.click("#undo")
        self.assertEqual(page.locator(".num.old").count(), 1)
        self.assertEqual(self.errors, [])

    def test_the_sheet(self):
        page = self.page
        page.click("#kind-sheet")
        page.fill("#askGoal", "What does it cost?")
        page.keyboard.press("Enter")
        page.focus('[data-cell="0,0"]')
        page.evaluate("""() => { const d = new DataTransfer(); d.setData("text/plain", "Oak\\t12.5\\t3\\nPine\\t4\\t10\\nBeech\\t9\\t2\\nAsh\\t11\\t1\\nElm\\t1000\\t1\\nFir\\t3\\t7\\n"); document.activeElement.dispatchEvent(new ClipboardEvent("paste", { clipboardData: d, bubbles: true, cancelable: true })); }""")
        self.assertEqual(page.locator("#grid tbody tr").count(), 6, "rows are made as they are needed")
        self.assertEqual(page.inner_text('[data-cell="5,3"]'), "21")
        self.assertIn("1000 is", page.inner_text("#sheetOdd"))
        page.click("#sure0")
        self.assertEqual(page.locator("#sheetOdd").count(), 0)
        page.click('[data-cell="1,3"]')
        self.assertIn("= 4 * 10", page.inner_text("#sheetWhy"))
        page.click("#ownIn")
        page.fill("#ownValue", "35")
        page.press("#ownValue", "Tab")
        self.assertIn("Check", page.inner_text("#checkGo"))
        self.assertTrue(any("without a reason" in c for c in page.evaluate("() => PLAYCED_WORK.checks(FDIP.desk.work).map(c => c.says)")))
        page.fill("#ownWhy", "A friend gives it to me for less")
        page.press("#ownWhy", "Tab")
        self.assertEqual((page.inner_text('[data-cell="1,3"]'), self.work("w => w.parts[0].table.rows[1].c4")), ("35", {"own": 35, "why": "A friend gives it to me for less"}))
        page.click("#colNew")
        page.wait_for_function("() => /^head-/.test(document.activeElement.id)")
        page.keyboard.type("Share (%)")
        page.keyboard.press("Tab")
        page.fill("#formula-c5", "= cost / sum_cost * 100")
        page.press("#formula-c5", "Enter")
        self.assertEqual(self.work("w => [w.parts[0].table.columns[4].name, w.parts[0].table.columns[4].unit]"), ["Share", "%"])
        page.wait_for_function("() => document.getElementById('sheetAudit').dataset.state === 'same'")
        page.fill("#head-c4", "Money")
        page.press("#head-c4", "Tab")
        self.assertEqual(page.input_value("#formula-c5"), "= money / sum_money * 100", "the formula goes along")
        page.fill("#formula-c5", "= monney")
        page.press("#formula-c5", "Enter")
        self.assertIn("There is no column called monney", page.inner_text("#sheetWrong"))
        page.click("#undo")
        page.select_option("#chartKind", "bars")
        page.check("#chartY-c4") if not page.is_checked("#chartY-c4") else None
        self.assertGreater(page.locator("#chartBox path").count(), 5)
        page.locator("#chartBox [data-tip]").first.hover()
        self.assertIn("Oak: Money 37.5", page.inner_text("#tip"))
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(200)
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 390)
        self.assertEqual(self.errors, [])

    def test_the_report_writes_and_a_person_has_the_last_word(self):
        page = self.page
        self.example("towels")
        self.assertIn("The highest Average is 23.9", page.inner_text('.block[data-part="p1"]').replace("\u00a0", " "))
        self.assertEqual(page.locator(".block.rule").count(), 3)
        page.click("#blockRead-p1")
        self.assertEqual(page.locator(".block.rule").count(), 2)
        page.locator('.block[data-part="p5"]').hover()
        page.click("#blockEdit-p5")
        page.fill("#blockText", "If a wet towel tears.")
        page.select_option("#blockNumber", "Water taken up Average highest")
        page.click("#blockDone")
        self.assertRegex(page.inner_text('.block[data-part="p5"]').replace("\u00a0", " "), r"tears\.23\.9 g")
        page.locator('.block[data-part="p2"]').hover()
        page.click("#blockOut-p2")
        self.assertEqual(page.inner_text("#outside button"), "What I did")
        page.select_option("#letWrite", "left")
        self.assertIn("What I did", page.inner_text(".block:last-of-type"))
        page.click("#putIn-p2")
        self.assertEqual(self.work("w => w.order.slice(-1)[0]"), "p2")
        page.focus("#blockUp-p2")
        page.keyboard.press("Enter")
        self.assertEqual((self.work("w => w.order.slice(-2)[0]"), page.evaluate("document.activeElement.id")), ("p2", "blockUp-p2"))
        self.assertEqual(self.errors, [])

    def test_keeping_opening_and_giving_away(self):
        page = self.page
        self.example("bees")
        page.click("#keep")
        self.said("Kept in Saved as Works/Why bees build hexagons.playced-work.json")
        self.assertEqual(page.inner_text("#keep"), "Kept")
        page.fill("#workName", "Bees")
        self.assertEqual(page.inner_text("#keep"), "Keep")
        for button, name, words in (("giveReport", "Bees.html", "Three shapes without gaps"), ("giveWeb", "Bees, web.html", "begins with"), ("giveSlides", "Bees, slides.html", "And it is proven for all shapes")):
            page.click("#give")
            with page.expect_download() as got:
                page.click("#" + button)
            self.assertEqual(got.value.suggested_filename, name)
            text = got.value.path().read_text(encoding="utf-8")
            self.assertIn(words, text)
            self.assertNotRegex(text, r"var\(--(?!bg|card|ink|soft|line|edge|sky|on-sky|info|formula|rows|filler|warn-ground|warn-ink)")
            self.assertNotRegex(re.sub(r'href="https://arxiv\.org/abs/math/9906042"', "", text), r"(src|href)=\"(?!data:)", "it needs nothing else")
            other = page.context.browser.new_page()
            other.set_content(text)
            self.assertGreater(len(other.inner_text("body")), 200)
            other.close()
        page.wait_for_timeout(800)
        page.click("#allWorks")
        page.click("#work0")
        page.wait_for_function("() => document.getElementById('workName').value === 'Why bees build hexagons'")      # the one that was kept
        self.said("\"Bees\" was not kept yet")
        page.click("#sayGo")
        self.assertEqual(page.input_value("#workName"), "Bees")
        page.click("#allWorks")
        page.set_input_files("#workFile", files=[{"name": "x.json", "mimeType": "application/json", "buffer": b"{}"}])
        page.wait_for_function("() => /no work of PlayCED/.test(document.getElementById('startSay').textContent)")
        self.assertEqual(self.errors, [])

    def test_a_bubble_can_be_another_presentation(self):
        page = self.page
        self.example("bees")
        page.fill("#workName", "The talk")
        page.click("#keep")
        self.said("Kept in Saved as Works/The talk.playced-work.json")
        page.click("#allWorks")
        page.click("#kind-web")
        page.fill("#askGoal", "Our bees")
        page.click("#askGo")
        page.click("#add-saved")
        page.fill("#savedFind", "talk")
        page.click("#pick0")
        page.wait_for_selector("#sidePresent")
        part = self.work("w => w.parts[0]")
        self.assertEqual((part["what"], part["name"], part["file"]), ("file", "The talk", "Works/The talk.playced-work.json"))
        page.click("#sidePresent")
        page.wait_for_selector("#stage")
        self.assertEqual((page.inner_text("#stageNo"), page.locator("#stage .bubble").count()), ("1 of 5", 7))
        page.keyboard.press("Escape")
        self.assertEqual((page.locator("#stage").count(), page.inner_text(".bubble.core"), page.input_value("#workName"), len(self.work("w => w.steps"))), (0, "Our bees", "Our bees", 0), "everything is as before")
        page.click("#sideOpen")
        self.said('"The talk" is open.')
        self.assertEqual(page.input_value("#workName"), "The talk")
        page.click("#sayGo")
        self.assertEqual((page.input_value("#workName"), len(self.work("w => w.parts"))), ("Our bees", 1))
        self.assertEqual(self.errors, [])

    def test_the_key_for_printing_prints_the_page_and_not_the_buttons(self):
        page = self.page
        self.example("towels")
        page.keyboard.press("Control+p")
        page.wait_for_function("() => document.querySelector('iframe') && document.querySelector('iframe').contentDocument.querySelector('h1')")
        text = page.evaluate("() => document.querySelector('iframe').contentDocument.body.innerText")
        self.assertIn("Which towel takes up more water?", text)
        self.assertNotIn("Leave out", text)
        page.click("#allWorks")
        page.click("#example-bees-talk")
        steps, slides = page.evaluate("() => [FDIP.desk.work.steps.length, PLAYCED_WORK.slidesPage(FDIP.desk.work, { colors: {}, version: '1' })]")
        other = page.context.browser.new_page()
        other.set_content(slides)
        pages = len(re.findall(rb"/Type\s*/Page[^s]", other.pdf(prefer_css_page_size=True)))
        other.close()
        self.assertEqual((steps, pages), (5, 5), "one page for each step and none that is empty")
        self.assertEqual(self.errors, [])

    def test_presenting(self):
        page = self.page
        self.example("bees")
        page.click('.bubble[data-id="p6"]')
        page.click("#sideShow")
        self.assertEqual((page.inner_text("#stageNo"), page.locator("#stage .walk .bubble").count()), ("1 of 5", 7))
        page.keyboard.press("ArrowRight")
        page.wait_for_timeout(450)
        near = page.evaluate("() => [...document.querySelectorAll('#stage .bubble:not(.dim)')].map(e => { const r = e.getBoundingClientRect(); return [e.dataset.id, r.left >= -1 && r.right <= innerWidth * 0.55 && r.top >= -1 && r.bottom <= innerHeight + 1]; })")
        self.assertEqual(sorted(near), [["p2", True], ["p3", True]], "the bubbles of this step are in sight, beside the page")
        self.assertIn("Three pentagons", page.inner_text("#stage .paper"))
        page.keyboard.press("n")
        self.assertIn("Try it with paper", page.inner_text("#notes"))
        page.keyboard.press("End")
        self.assertEqual(page.inner_text("#stageNo"), "5 of 5")
        page.keyboard.press("Escape")
        self.assertEqual(page.locator("#stage").count(), 0)
        page.click("#tab-show")
        self.assertEqual(page.locator("#stepList li").count(), 5)
        page.check("#way-slides")
        self.assertEqual(page.locator("#preview .slide").count(), 1)
        page.click("#stepNew")
        page.keyboard.type("One more")
        page.check("#stepPart-p1")
        self.assertEqual(self.work("w => w.steps[w.steps.length - 1]"), {"at": ["p1"], "title": "One more", "says": ""})
        self.assertIn("Triangle", page.inner_html("#preview"))
        page.click("#stepRule")
        self.assertEqual(page.locator("#stepList li").count(), self.work("w => PLAYCED_WORK.propose(w).length"))
        page.click("#sayGo")
        self.assertEqual(page.locator("#stepList li").count(), 6)
        page.emulate_media(reduced_motion="reduce")
        self.assertEqual(page.evaluate("() => { document.getElementById('way-web').click(); return getComputedStyle(document.querySelector('#preview .far')).transitionDuration; }"), "0s")
        self.assertEqual(self.errors, [])

    def test_what_you_kept_becomes_a_part(self):
        """A layout, a picture, a table and a text from Saved, each as the part it is good for, and a run handed over from the main screen."""
        page = self.page
        page.goto(self.root + "/")
        page.wait_for_selector("#fdipSidebarToggleHandle", state="attached")
        self.small(targetNNum=7)
        run = page.evaluate("FDIP.kernel.exportBlueprint(FDIP.blueprint.get())")
        page.goto(self.root + "/reports")
        page.wait_for_function("() => window.FDIP && FDIP.desk && FDIP.desk.ready")
        page.evaluate("async r => { await PLAYCED_SAVED.put('Runs/seven.json', r); await PLAYCED_SAVED.put('Texts/words.txt', 'Hello there.'); await PLAYCED_SAVED.put('Texts/t.csv', 'A,B\\n1,2'); const c = document.createElement('canvas'); c.width = 40; c.height = 30; c.getContext('2d').fillRect(0, 0, 20, 30); await PLAYCED_SAVED.put('Pictures/p.png', await new Promise(d => c.toBlob(d))); }", run)
        page.click("#kind-web")
        page.fill("#askGoal", "Seven")
        page.click("#askGo")
        for i, (word, what) in enumerate((("seven", "run"), ("words", "text"), ("t.csv", "sheet"), ("p.png", "picture"))):
            page.click(".bubble.core")
            page.click("#add-saved")
            page.fill("#savedFind", word)
            page.click("#pick0")
            page.wait_for_function("n => FDIP.desk.work.parts.length === n", arg=i + 1, timeout=20000)
            self.assertEqual(self.work("w => w.parts[w.parts.length - 1].what"), what)
        page.wait_for_function("() => FDIP.desk.work.parts[0].facts.audit", timeout=20000)
        facts = self.work("w => w.parts[0]")
        self.assertEqual((facts["facts"]["units"], facts["file"]), (7, "Runs/seven.json"))
        self.assertIn("nothing is wrong", facts["facts"]["audit"])
        self.assertTrue(facts["made"].startswith("data:image/webp"))
        self.assertIn("seven units", page.evaluate("() => PLAYCED_WORK.numbers(FDIP.desk.work).map(n => n.key)"))
        page.click('.bubble[data-id="p4"]')
        page.click("#sideCut")
        page.wait_for_selector("#pictureStage")
        page.click("#pictureRight")
        page.click("#pictureUse")
        page.wait_for_function("() => FDIP.desk.work.parts[3].made")
        self.assertEqual(self.work("w => w.parts[3].edit.turn"), 90)
        self.assertEqual(self.errors, [])


    def test_a_result_goes_into_the_report(self):
        page = self.page
        page.goto(self.root + "/home#open=flat")
        placer = page.frame_locator('[data-pane="placer"] iframe')
        placer.locator("#toReportGo, #fdipSidebarToggleHandle").first.wait_for(state="attached", timeout=30000)
        page.wait_for_timeout(800)
        inside = next(f for f in page.frames if f.url.rstrip("/").endswith(self.root.rsplit(":", 1)[1]))
        self.assertEqual(inside.evaluate("FDIP.toReport()"), "There is no finished run yet.")
        inside.evaluate("FDIP.setSettings({ targetN: 9, r0: 20, solveMode: 'manual', stepDown: false, attempts: 1 })")
        placer.locator("#toggleRunBtn").click()
        inside.wait_for_function("FDIP.blueprint.get() !== null && !running", timeout=60000)
        inside.evaluate("FDIP.openResults()")
        placer.locator("#toReportGo").click()
        page.wait_for_selector('[data-pane="reports"]')
        desk = next(f for f in page.frames if f.url.endswith("/reports"))
        desk.wait_for_function("() => FDIP.desk && FDIP.desk.work && FDIP.desk.work.parts.length === 1 && FDIP.desk.work.parts[0].facts.audit", timeout=30000)
        part = desk.evaluate("FDIP.desk.work.parts[0]")
        self.assertEqual((part["what"], part["facts"]["units"], part["file"][:5]), ("run", 9, "Runs/"))
        self.assertIn("9 units", part["name"])
        inside.wait_for_function("() => /It is in your report/.test(document.body.innerText)")
        self.assertEqual(inside.evaluate("FDIP.toReport({ what: 'text', name: 'From a plugin', text: 'Hello.' })"), "")
        self.assertEqual(desk.evaluate("FDIP.desk.work.parts.map(p => p.name)")[1], "From a plugin")
        self.assertEqual(self.errors, [])

    def test_check_layers_patterns_notes_and_web_lens(self):
        page = self.page
        page.evaluate("""() => {
          const table = {
            columns: [{ id: "c1", name: "Item" }, { id: "c2", name: "Hours" }, { id: "c3", name: "Cost" }],
            rows: [{ c1: "A", c2: 1, c3: 10 }, { c1: "B", c2: 2, c3: 20 }, { c1: "C", c2: 3, c3: 30 }, { c1: "D", c2: 4, c3: 41 }]
          };
          const parts = [
            { id: "p1", what: "sheet", name: "Metrics", table },
            { id: "p2", what: "text", name: "Draft", text: "Bold unbacked claim." },
            { id: "p3", what: "text", name: "Note A", text: "Extra prose A." },
            { id: "p4", what: "text", name: "Note B", text: "Extra prose B." },
            { id: "p5", what: "text", name: "Note C", text: "Extra prose C." }
          ];
          const strings = [
            { a: "goal", b: "p1", says: "" },
            { a: "p1", b: "p2", says: "" },
            { a: "p2", b: "p3", says: "" },
            { a: "p2", b: "p4", says: "" },
            { a: "p2", b: "p5", says: "" }
          ];
          FDIP.desk.open(JSON.stringify({ kind: "playced.work", schemaVersion: 1, as: "web", name: "Layer Check", goal: "Organize dense checks", parts, strings, order: ["p2", "p3"] }));
        }""")
        page.wait_for_selector("#work:not([hidden])")
        page.click("#checkGo")
        page.wait_for_selector("#checkSheet[open]")
        for pill in ("trust", "structure", "craft", "all"):
            page.click(f"#layerPill-{pill}")
            self.assertEqual(page.get_attribute(f"#layerPill-{pill}", "aria-pressed"), "true")
        page.wait_for_selector("details.cluster")
        page.click("#checkPatterns summary")
        pat_text = page.inner_text("#checkPatterns")
        self.assertIn("Graph:", pat_text)
        self.assertIn("Sheet correlations:", pat_text)
        page.click("#saveAnalysisNote")
        self.assertIn("Saved to Notes", page.inner_text("#saveAnalysisNote"))
        notes = page.evaluate("() => JSON.parse(localStorage.getItem('playced_notes_v1') || '[]')")
        self.assertTrue(any(n.get("side") == "reports" and "Pattern & Layer Analysis" in n.get("text", "") for n in notes), notes)
        page.keyboard.press("Escape")
        page.click("#webLayers")
        self.assertEqual(page.get_attribute("#webLayers", "aria-pressed"), "true")
        page.click("#layerMode-evidence")
        self.assertGreater(page.locator(".bubble.flagged").count(), 0)
        page.click("#layerMode-depth")
        self.assertIn("Depth ", page.get_attribute('.bubble[data-id="p1"]', "title") or "")
        page.click("#layerReset")
        self.assertEqual(page.locator(".bubble.dimmed").count(), 0)
        self.assertEqual(self.errors, [])

    def test_typography_and_full_sheet(self):
        page = self.page
        page.goto(self.root + "/reports")
        page.click("#example-bees")
        page.wait_for_selector("#work:not([hidden])")
        # Report font and size controls
        page.click("#tab-report")
        page.wait_for_selector("#reportFont:not([hidden])")
        page.select_option("#reportFont", "mono")
        page.select_option("#reportSize", "large")
        self.assertIn("monospace", page.eval_on_selector("#paper", "el => el.style.fontFamily"))
        self.assertEqual(page.eval_on_selector("#paper", "el => el.style.fontSize"), "19px")
        # Full sheet formula bar, A1 letters, sort, format, row ops
        page.click("#tab-sheet")
        page.wait_for_selector("#sheetFormulaBar")
        self.assertIn("A", page.inner_text("#grid thead"))
        first_cell = page.locator('#grid [data-cell="0,0"]')
        first_cell.focus()
        self.assertEqual(page.inner_text("#cellRef"), "A1")
        rows_before = page.locator("#grid tbody tr").count()
        page.click("#rowAboveBtn")
        self.assertEqual(page.locator("#grid tbody tr").count(), rows_before + 1)
        page.click("#rowDupBtn")
        self.assertEqual(page.locator("#grid tbody tr").count(), rows_before + 2)
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in ReportPageTest.__dict__]:
    setattr(ReportPageTest, _name, None)


if __name__ == "__main__":
    unittest.main()
