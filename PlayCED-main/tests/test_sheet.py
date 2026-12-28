# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""A sheet: formula, rules and one example in, a report out (core/fdip_sheet.js, the playground's engine)."""
import os
import unittest

from tests._kernel_test_util import ROOT, has_node, run_node_script


def node(body):
    with open(os.path.join(ROOT, "core", "fdip_sheet.js"), encoding="utf-8") as f:
        sheet = f.read()
    run_node_script(sheet + "\nconst S = PLAYCED_SHEET, near = (a, b, e) => assert.ok(Math.abs(a - b) <= (e || 1e-9) * Math.max(1, Math.abs(b)), a + ' is not ' + b);\n"
                    "const paint = { title: 'Paint', formula: 'area = width * height - doors * 1.8   # square metres\\n\\nlitres = area * coats / 10\\ncost = ceil(litres / tin) * price',"
                    " rule: 'cost <= budget\\nlitres > 1', example: { width: 4, height: 2.5, doors: 1, coats: 2, tin: 2.5, price: 30, budget: 100 } };\n" + body)


@unittest.skipUnless(has_node(), "Node.js not installed")
class SheetTest(unittest.TestCase):
    def test_a_report_says_what_comes_out_and_whether_the_rules_hold(self):
        node(r'''
          const r = S.report(paint); assert.strictEqual(r.ok, true); assert.deepStrictEqual(JSON.parse(JSON.stringify(r)), r, "plain data");
          assert.deepStrictEqual(r.steps.map(s => [s.name, +s.value.toFixed(6), s.filled, s.note]), [["area", 8.2, "4 * 2.5 - 1 * 1.8", "square metres"], ["litres", 1.64, "8.2 * 2 / 10", ""], ["cost", 30, "ceil(1.64 / 2.5) * 30", ""]]);
          assert.deepStrictEqual(r.result, { name: "cost", value: 30 }); assert.deepStrictEqual(r.rules.map(x => [x.holds, x.filled]), [[true, "30 <= 100"], [true, "1.64 > 1"]]); near(r.rules[0].room, 70); near(r.rules[1].room, 0.64);
          assert.deepStrictEqual(S.read(paint).inputs, ["width", "height", "doors", "coats", "tin", "price", "budget"]);
          assert.ok(/None of it is a proof/.test(r.method));
          const neg = S.run(S.read({ formula: "y = x ^ 2 - x" }), { x: -3 }); assert.strictEqual(neg.steps[0].filled, "(-3) ^ 2 - (-3)"); assert.strictEqual(neg.result.value, 12);
          assert.deepStrictEqual(S.read({ formula: "2 * r\n3 * r" }).steps.map(s => s.name), ["result", "result_2"]);''')

    def test_impact_is_the_change_one_number_makes(self):
        node(r'''
          const r = S.report({ formula: "y = a ^ 2 * b + 0 * c", example: { a: 3, b: 5, c: 7 } });
          assert.deepStrictEqual(r.impact.map(x => x.name), ["a", "b", "c"]); near(r.impact[0].up.value, 3.3 ** 2 * 5); near(r.impact[0].change, 0.21); near(r.impact[1].change, 0.1); assert.strictEqual(r.impact[2].change, 0); near(r.impact[1].down.value, 9 * 4.5);
          near(S.report({ formula: "a * b", example: { a: 2, b: 3 } }, 0.5).impact[0].change, 0.5);
          const z = S.report({ formula: "a + 1", example: { a: 0 } }).impact[0]; near(z.up.to, 0.1); near(z.up.value, 1.1);
          const edge = S.report({ formula: "sqrt(x - 10)", example: { x: 10.5 } }).impact[0]; assert.strictEqual(edge.down.value, null); assert.strictEqual(edge.change, Infinity);''')

    def test_reach_finds_where_the_rules_start_or_stop_to_hold(self):
        node(r'''
          const one = (formula, rule, example, name) => { const s = S.read({ formula, rule }); assert.strictEqual(s.ok, true, JSON.stringify(s.problems)); return S.reach(s, example, name); };
          let r = one("y = x * 4", "y <= 50\ny >= 8", { x: 5 }, "x"); assert.strictEqual(r.holds, true); near(r.up, 12.5, 1e-9); near(r.down, 2, 1e-9);
          r = one("y = x * 4", "y <= 50", { x: 20 }, "x"); assert.strictEqual(r.holds, false); near(r.down, 12.5); assert.strictEqual(r.up, null);
          r = one("y = x * 4", "y <= 50", { x: -5 }, "x"); near(r.up === null ? 0 : r.up, 0); assert.strictEqual(r.down, null);
          r = one("y = x + k", "y < 3", { x: 0, k: 1 }, "x"); near(r.up, 2); assert.strictEqual(r.down, null);
          r = one("y = 1 / (x - 2)", "y > 0", { x: 3 }, "x"); near(r.down, 2, 1e-9); assert.strictEqual(r.up, null);
          r = one("y = ceil(x)", "y <= 4", { x: 2.5 }, "x"); near(r.up, 4); assert.ok(r.up > 4, "the first value that breaks it");
          const c = S.curve(S.read({ formula: "y = 1 / x", rule: "y < 1" }), { x: 1 }, "x", 0, 2, 5); assert.deepStrictEqual(c.map(p => [p.x, p.y, p.holds]), [[0, null, null], [0.5, 2, false], [1, 1, false], [1.5, 1 / 1.5, true], [2, 0.5, true]]);''')

    def test_problems_name_the_line_and_say_what_to_do(self):
        node(r'''
          const p = (formula, rule) => S.read({ formula, rule }).problems.map(x => [x.where, x.line, x.message]), has = (formula, rule, where, line, words) => { const l = p(formula, rule); assert.ok(l.some(x => x[0] === where && x[1] === line && x[2].includes(words)), JSON.stringify(l)); };
          has("a = 1\nb = (a", "", "formula", 2, "never closed"); has("a = 1\na = 2", "", "formula", 2, "already worked out on line 1"); has("b = a + 1\na = 2", "", "formula", 2, "used on line 1 before"); has("a = a + 1", "", "formula", 1, "from itself");
          has("sin = 3", "", "formula", 1, "means something else"); has("pi = 3", "", "formula", 1, "means something else"); has("a = x > 3", "", "formula", 1, "yes or no"); has("a = 1", "a + 1", "rule", 1, "needs a comparison");
          assert.strictEqual(S.read({ formula: Array.from({ length: 70 }, (_, i) => "a" + i + " = 1").join("\n") }).problems.length, 1);
          assert.strictEqual(S.read({ formula: "# only a note" }).ok, false);
          const lack = S.report({ formula: "a * b", example: { a: 1 } }); assert.strictEqual(lack.ok, false); assert.strictEqual(lack.problems[0].name, "b");
          const no = S.report({ formula: "a = 1 / x\nb = a + 1", rule: "b > 0", example: { x: 0 } }); assert.strictEqual(no.ok, false); assert.deepStrictEqual([no.problems[0].line, no.problems[0].message], [1, "This divides by zero."]);
          assert.strictEqual(S.report({ formula: "a = x", rule: "sqrt(a) > 1", example: { x: -1 } }).rules[0].holds, null);''')

    def test_a_sheet_from_a_file_is_only_text_and_numbers(self):
        node(r'''
          const back = S.open(S.save(paint)); assert.strictEqual(back.ok, true); assert.deepStrictEqual(back.sheet, Object.assign({ kept: [] }, paint)); assert.deepStrictEqual(S.open(S.save(Object.assign({ kept: [{ width: 2 }, { width: "x" }] }, paint))).sheet.kept, [{ width: 2 }, {}]);
          const file = o => JSON.stringify(Object.assign({ kind: "playced.sheet", schemaVersion: 1, title: "", formula: "a", rule: "", example: {} }, o));
          for (const [t, words] of [["{", "cannot be read"], ["{}", "not a PlayCED sheet"], [file({ schemaVersion: 2 }), "newer"], [file({ formula: 3 }), "damaged"], [file({ formula: "a".repeat(30000) }), "damaged"], [file({ example: null }), "damaged"]]) { const r = S.open(t); assert.strictEqual(r.ok, false); assert.ok(r.message.includes(words), r.message); }
          assert.deepStrictEqual(S.open(file({ example: { a: 1, b: "2", "x y": 3, c: null } }).replace('"a":1', '"a":1,"__proto__":5')).sheet.example, { a: 1 });
          for (const evil of ["constructor.constructor('return 1')()", "window", "__proto__", "a = process.exit()"]) { const r = S.report({ formula: evil, example: { a: 1, window: 1 } }); assert.ok(!r.ok || r.result.value === 1, evil); }''')


if __name__ == "__main__":
    unittest.main()
