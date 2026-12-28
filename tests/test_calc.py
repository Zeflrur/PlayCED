# SPDX-License-Identifier: AGPL-3.0-or-later
"""The calculator (contract 46): lines as people type them, every step against the whole, the limits of a number, and the page."""
import json
import unittest

from tests import test_news
from tests._kernel_test_util import enter, has_node, run_node_script
from tests.test_shapes import module

KIT = r"""
const B = PLAYCED_BLOCKS(K), C = PLAYCED_CALC(K, B), ans = (line, known, degrees) => { const r = C.read(line, { known: known || {}, degrees }); return r.ok ? C.value(r.tree, known || {}) : r.message; }, near = (a, b, why) => assert(a === b || Math.abs(a - b) <= 1e-12 * Math.max(1, Math.abs(b)), (why || "") + " " + a + " " + b);
let seed = 9; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647, pick = l => l[Math.floor(rnd() * l.length)];
"""


@unittest.skipUnless(has_node(), "Node.js not installed")
class CalcTest(unittest.TestCase):
    def node(self, body):
        return run_node_script(module("fdip_blocks.js", "BLOCKS") + module("fdip_calc.js", "CALC") + KIT + body)

    def test_lines_as_people_type_them(self):
        self.node(r"""
          for (const [line, want] of [["3 + 4 * 2", 11], ["(3 + 4) * 2", 14], ["2pi", 2 * Math.PI], ["3(4 + 5)", 27], ["(1 + 2)(3 + 4)", 21], ["2^3^2", 512], ["-3^2", -9], ["\u221a16 + 1", 5], ["\u221a(9 + 16)", 5], ["5\u00b2", 25], ["6 \u00f7 4 \u00d7 2", 3], ["10 % 4", 2], ["17 % (3 + 2)", 2], ["1e3 + 2", 1002], [".5 * 4", 2], ["ln(1)", 0], ["log10(1000)", 3], ["7 \u2212 9", -2],
              ["50%", 0.5], ["200 + 10%", 220], ["200 - 10%", 180], ["200 * 10%", 20], ["(100 + 100) + 10%", 220], ["100 + 50 - 10%", 135], ["3 * (200 + 10%)", 660], ["max(100 + 10%, 5)", 110], ["100 + (5 + 5)%", 110], ["50% + 50%", 0.75], ["10% * 10%", 0.01], ["2(50%)", 1]]) {
            const v = ans(line); if (want === null) assert.strictEqual(typeof v, "string", line); else { assert.strictEqual(typeof v, "number", line + ": " + v); near(v, want, line); } }
          near(ans("sin(30)", {}, true), 0.5); near(ans("asin(0.5)", {}, true), 30); near(ans("tan(45) + cos(60)", {}, true), 1.5); near(ans("atan2(1, 1)", {}, true), 45); near(ans("sin(asin(0.3))", {}, true), 0.3); near(ans("sin(pi / 6)"), 0.5);
          assert.deepStrictEqual(C.read("200 + 10%").notes, ["10% of 200"]); assert.deepStrictEqual(C.read("50% * 8").notes, ["50% is 50 / 100"]); assert.deepStrictEqual(C.read("sin(30)", { degrees: true }).notes, ["Angles are in degrees"]); assert.deepStrictEqual(C.read("2 + 30", { degrees: true }).notes, []);
          const r = C.read("area = width * 3", { known: { width: 2 } }); assert.strictEqual(r.name, "area"); assert.strictEqual(C.value(r.tree, { width: 2 }), 6); assert.deepStrictEqual(C.read("a * b + a").asks, ["a", "b"]); assert.strictEqual(C.value(C.read("x = x + 1", { known: { x: 4 } }).tree, { x: 4 }), 5);
          for (const bad of ["", "3 +", "(3", "x = x + 1", "pi = 3", "sin = 2", "3 $ 4", "foo(3)", "ans = 4"]) { const e = C.read(bad); assert.strictEqual(e.ok, false, bad); assert(e.message.length > 5); }
          // Whatever is typed, it answers or says what is wrong, and never hangs.
          for (let k = 0; k < 20000; k++) { const s = Array.from({ length: 1 + Math.floor(rnd() * 14) }, () => pick(["1", "2.5", "%", "+", "-", "*", "/", "(", ")", "pi", "sin(", "\u221a", "\u00b2", "x", " ", "^", ",", "=", "<", "?", ":", "ans", "e"])).join(""), e = C.read(s, { known: { x: 3 }, degrees: k % 2 === 0 }); if (e.ok) { C.value(e.tree, { x: 3, ans: 1, e: 2 }); assert(K.parseExpr(e.text).ok, s + " -> " + e.text); } else assert(typeof e.message === "string"); }""")

    def test_every_step_and_its_reason(self):
        self.node(r"""
          const say = (line, known, d) => C.steps(C.read(line, { known, degrees: d }).tree, known || {}).map(s => s.text + " = " + C.show(s.value) + (s.why ? " (" + s.why + ")" : ""));
          assert.deepStrictEqual(say("3 + 4 * 2"), ["4 \u00d7 2 = 8 (Times before plus)", "3 + 8 = 11"]); assert.deepStrictEqual(say("(3 + 4) * 2"), ["3 + 4 = 7 (Brackets go first)", "7 \u00d7 2 = 14"]); assert.deepStrictEqual(say("10 - 4 - 3"), ["10 \u2212 4 = 6 (From left to right)", "6 \u2212 3 = 3"]); assert.deepStrictEqual(say("2 * 3^2"), ["3 ^ 2 = 9 (Powers before times)", "2 \u00d7 9 = 18"]);
          assert.deepStrictEqual(say("sin(30)", {}, true), ["sin(30\u00b0) = 0.5 (How far up a point stands after this turn around a circle of radius 1)"]); assert.deepStrictEqual(say("x > 3 ? 1 / x : 0", { x: 4 }), ["x = 4 (Its value)", "4 > 3 = yes", "1 \u00f7 4 = 0.25"]);
          // The last step is the answer, whatever the line.
          for (let k = 0; k < 3000; k++) { let s = String(1 + Math.floor(rnd() * 9)); for (let i = 0; i < 1 + rnd() * 7; i++) s = pick([() => s + " " + pick(["+", "-", "*", "/"]) + " " + Math.floor(rnd() * 20), () => "(" + s + ") " + pick(["+", "*", "^"]) + " 2", () => pick(["sqrt", "abs", "cos", "atan"]) + "(" + s + ")", () => "x - (" + s + ")", () => s + " + 5%"])(); const d = rnd() < 0.5, r = C.read(s, { known: { x: 2 }, degrees: d }); assert(r.ok, s); const all = C.steps(r.tree, { x: 2 }), v = C.value(r.tree, { x: 2 }); assert(Object.is(all[all.length - 1].value, v) || Number.isNaN(v), s); near(K.compileExpr(K.parseExpr(r.text).tree)({ x: 2 }) || 0, v || 0, "the text for a sheet gives the same: " + s); }""")

    def test_the_tape_becomes_a_sheet(self):
        run_node_script(module("fdip_blocks.js", "BLOCKS") + module("fdip_calc.js", "CALC") + module("fdip_sheet.js", "SHEET") + KIT + r"""
          const lines = ["width * 3", "ans + 10%", "side = \u221a(ans)", "side = side * 2", "sin(30) * side", "3 > 2", "ans / 7"].map(line => ({ line, degrees: true })), known = { width: 12 }, now = Object.assign({}, known); let last;
          for (const l of lines) { const r = C.read(l.line, { known: Object.assign({ ans: last }, now), degrees: true }), v = C.value(r.tree, Object.assign({ ans: last }, now)); if (r.type !== "num") continue; last = v; if (r.name) now[r.name] = v; }
          const s = C.toSheet(lines, known), r = PLAYCED_SHEET.report(s, 0.1); assert(r.ok, s.formula + JSON.stringify(r.problems)); near(r.result.value, last, s.formula); assert.deepStrictEqual(s.example, { width: 12 }); assert.strictEqual(r.steps.length, 6);
          for (const f of C.LIBRARY) { const x = C.read(f.text); assert(x.ok, f.name); const v = C.value(x.tree, Object.fromEntries(x.asks.map((n, i) => [n, 40 - i * 7]))); assert(Number.isFinite(v), f.name); } near(C.value(C.read("pi / sqrt(12)").tree, {}), 0.9068996821171089);""")

    def test_the_room_of_a_number(self):
        self.node(r"""
          const room = (line, i, known, d) => { const t = C.read(line, { known, degrees: d }).tree; return C.room(t, C.numbers(t)[i].path, known || {}); };
          let r = room("sqrt(9 - 4)", 1); assert.strictEqual(r.from, null); assert.strictEqual(r.to, 9); assert.strictEqual(r.toHolds, true); r = room("1 / (x - 3)", 1, { x: 5 }); assert.strictEqual(r.to, null, "one point without an answer is passed over unless the trying hits it"); r = room("log(5)", 0); assert.strictEqual(r.from, 0); assert.strictEqual(r.fromHolds, false); r = room("asin(0.5) * 2", 0, {}, true); assert.strictEqual(r.from, -1); assert.strictEqual(r.to, 1); assert.strictEqual(room("sqrt(0 - 4)", 1), null, "no answer now");
          const t = C.read("2 * 3 + 4").tree, n = C.numbers(t); assert.deepStrictEqual(n.map(x => x.value), [2, 3, 4]); assert.strictEqual(C.value(C.withNumber(t, n[1].path, 10), {}), 24); assert.strictEqual(B.text(C.withNumber(t, n[2].path, 7)), "2 * 3 + 7"); assert.deepStrictEqual(C.curve(t, n[0].path, {}, 0, 4, 3).map(p => p.y), [4, 10, 16]);
          const d = C.read("sin(30) * 2", { degrees: true }).tree; assert.deepStrictEqual(C.numbers(d).map(x => x.value), [30, 2], "180 and pi are not yours");""")

    def test_what_a_number_looks_like(self):
        self.node(r"""
          for (const [v, want] of [[1 / 3, "1/3"], [-0.75, "-3/4"], [7 / 3, "7/3, which is 2 and 1/3"], [Math.PI / 4, "\u03c0/4"], [2 * Math.PI, "2\u03c0"], [-Math.PI, "\u2212\u03c0"], [Math.sqrt(2), "\u221a2"], [Math.sqrt(12), "2\u221a3"], [Math.sqrt(3) / 2, "\u221a3/2"], [5, null], [0, null], [Math.E, null], [0.1 + 0.2, null], [2.5, "5/2, which is 2 and 1/2"], [61.6, null], [0.35, "7/20"], [1.23456789, null], [NaN, null]]) assert.strictEqual(C.looksLike(v), want, String(v));
          for (let k = 0; k < 4000; k++) { const v = rnd() * 100; assert.strictEqual(C.looksLike(v), null, "chance numbers look like nothing: " + v); } for (let q = 2; q < 60; q++) for (let p = 1; p < 40; p++) { const s = C.looksLike(p / q); if (p % q && 10 * p % q) assert(s && Math.abs(eval(s.split(",")[0]) - p / q) < 1e-12, p + "/" + q + " " + s); }
          const odd = C.steps(C.read("0.1 + 0.2 == 0.3").tree, {}).pop(); assert.strictEqual(odd.text, "0.30000000000000004 = 0.3"); assert(/rounded/.test(odd.why)); assert.strictEqual(C.steps(C.read("1 + 2 == 3").tree, {}).pop().text, "3 = 3");
          assert.strictEqual(C.show(0.1 + 0.2), "0.3"); assert.strictEqual(C.show(2 ** 60), "1.15292150461 \u00d7 10^18"); assert.strictEqual(C.show(1e-12), "1 \u00d7 10^-12"); assert.strictEqual(C.show(true), "yes");""")


class CalculatorPageTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))
    setUp, tearDown = test_news.NewsPageTest.setUp, test_news.NewsPageTest.tearDown

    def keys(self, *names):
        for n in names:
            self.page.click("#key-" + n)

    def type(self, line, enter=False):
        self.page.fill("#line", line)
        if enter:
            self.page.press("#line", "Enter")

    def tape(self):
        return [t.split("\n") for t in self.page.locator("#tape .again").all_inner_texts()]

    def test_keys_and_tape_as_on_any_calculator(self):
        page, result = self.page, lambda: self.page.inner_text("#result")
        page.goto(self.root + "/calculator")
        self.assertEqual(result(), "0")
        self.keys("7", "times", "8")
        self.assertEqual(result(), "56", "it counts while you type")
        self.keys("equals", "plus", "1", "0", "percent")
        self.assertEqual((page.input_value("#line"), result()), ("ans + 10%", "61.6"), "a sign goes on from the last answer")
        self.assertEqual("10% of ans", page.inner_text("#aside"))
        self.keys("equals", "root", "9", "close", "back", "back", "1", "6", "close")
        self.assertEqual((page.input_value("#line"), result()), ("\u221a(16)", "4"))
        self.keys("keep", "wipe", "3", "divide", "recall")
        self.assertEqual(result(), "0.75")
        self.assertIn("Looks like 3/4", page.inner_text("#aside"))
        self.keys("wipe", "sin", "3", "0", "close")
        self.assertEqual(result(), "0.5")
        self.keys("angle")
        self.assertRegex(result(), r"^-0\.988")
        self.type("1 / 0")
        self.assertEqual(result(), "no value")
        self.assertEqual("This divides by zero.", page.inner_text("#aside"))
        self.keys("angle")
        self.type("side = 3 * 4", True)
        self.type("side ^ 2", True)
        self.assertEqual(self.tape(), [["7 \u00d7 8", "56"], ["ans + 10%", "61.6"], ["side = 3 * 4", "12"], ["side ^ 2", "144"]])
        page.reload()
        self.assertEqual(len(self.tape()), 4, "the tape is kept in this browser")
        self.type("side / 5")
        self.assertEqual(result(), "2.4")
        page.click("#clear")
        self.assertEqual(self.tape(), [])
        page.click("#say button")
        self.assertEqual(len(self.tape()), 4)
        page.locator("#tape .gone").first.click()
        page.locator("#tape .again").first.click()
        self.assertEqual(page.input_value("#line"), "ans + 10%")
        self.assertEqual(self.errors, [])

    def test_the_reasons_and_the_limits(self):
        page = self.page
        page.goto(self.root + "/calculator")
        self.type("sqrt(9 - x) + 3 * 2")
        self.assertEqual(page.inner_text("#result"), "?")
        self.assertIn("Fill in x", page.inner_text("#aside"))
        page.fill("#name-x", "4")
        self.assertEqual([t.replace("\n", " | ") for t in page.locator("#steps li").all_inner_texts()], ["x = 4 | Its value", "9 \u2212 4 = 5", "sqrt(5) = 2.2360679775 | The number that gives this when multiplied by itself", "3 \u00d7 2 = 6 | Times before plus", "2.2360679775 + 6 = 8.2360679775"])
        self.assertIn("There is an answer from 4 upward. Beyond that: the square root of a negative number", page.inner_text("#limits"))
        page.evaluate("() => { const s = document.getElementById('slide'); s.value = 400; s.dispatchEvent(new Event('input')); }")
        self.assertRegex(page.inner_text("#slideSays"), r"^18 gives 9\.74")
        page.click("#useIt")
        self.assertEqual(page.input_value("#line"), "sqrt(18 - x) + 3 * 2")
        page.locator("#chips button").nth(2).click()
        self.assertIn("There is an answer for every number", page.inner_text("#limits"))
        self.assertGreater(page.evaluate("() => { const c = document.getElementById('curve'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, s = new Set(); for (let i = 0; i < d.length; i += 4) s.add([d[i], d[i + 1], d[i + 2]].join()); return s.size; }"), 5)
        page.press("#line", "Enter")
        self.assertEqual(page.locator("#steps li").count(), 5, "the reasons stay after the answer")
        page.click("#take summary")
        page.locator("#library button", has_text="Area of a circle").click()
        page.fill("#name-r", "10")
        self.assertIn("Looks like 100\u03c0", page.inner_text("#aside"))
        page.set_viewport_size({"width": 390, "height": 800})
        page.wait_for_timeout(200)
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 390)
        self.assertEqual(self.errors, [])

    def test_a_room_with_three_sides_and_a_sheet_from_the_tape(self):
        page = self.page
        page.goto(self.root + "/home")
        enter(page, "calculator")
        inside = page.frame_locator('[data-pane="calculator"] iframe:not(.asleep)')
        self.assertEqual(page.locator('[data-pane="calculator"] header [data-mode]').all_inner_texts(), ["Calculate", "Formula sheet", "How many fit"])
        for line in ("width * 2", "ans + 10%"):
            inside.locator("#line").fill(line)
            if inside.locator("#name-width").count():
                inside.locator("#name-width").fill("5")
            inside.locator("#line").press("Enter")
        inside.locator("#toSheet").click()
        page.wait_for_function("() => document.querySelector('[data-pane=\"calculator\"]').dataset.mode === 'sheet'")
        inside.locator("#headline:text-is('line 2 = 11')").wait_for(timeout=30000)
        self.assertEqual(inside.locator("#x-width").input_value(), "5")
        page.click('[data-pane="calculator"] header [data-mode=fits]')
        inside.locator("#go:visible").wait_for(timeout=30000)
        page.click('[data-pane="calculator"] header [data-mode=calculate]')
        self.assertEqual(inside.locator("#tape li").count(), 2, "it went on all the while")
        self.assertEqual(self.errors, [])

    def test_what_is_kept_can_be_spoiled(self):
        page = self.page
        for kept in ("{", "null", "[]", json.dumps({"tape": [{"line": 5}, None, {"line": "1 +"}, {"line": "alert(1)"}, {"line": "2 + 2"}], "names": {"a b": 1, "x": "y", "ok": 3}, "line": {}}), json.dumps({"tape": "x", "names": 4, "line": "x" * 5000})):
            page.goto(self.root + "/calculator")
            page.evaluate("k => localStorage.setItem('playced_calc_v1', k)", kept)
            page.reload()
            self.type("1 + 1")
            self.assertEqual(page.inner_text("#result"), "2")
            self.assertLessEqual(len(self.tape()), 1)
        self.assertEqual(self.errors, [])
