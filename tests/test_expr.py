# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""fdip-expr@1 (roadmap 4.3): formulas as data. The same numbers as before, to the last bit, and no way to run code."""
import unittest

from tests._kernel_test_util import has_node, run_node_script


@unittest.skipUnless(has_node(), "Node.js not installed")
class ExprTest(unittest.TestCase):
    def test_the_same_numbers_as_javascript_to_the_last_bit(self):
        run_node_script(r'''
          const P = K.FORMULA_PARAMS, js = t => new Function(...P, "return (" + t + ");"), args = v => [v.n, v.k, v.r_step, v.r0, v.R, v.offset, TAU, Math.PI, PHI, Math.sin, Math.cos, Math.tan, Math.sqrt, Math.log, Math.exp, Math.abs, Math.floor, Math.ceil, Math.PI, TAU, PHI];
          const same = (t, v) => { const p = K.parseExpr(t); assert.strictEqual(p.ok, true, t + " " + JSON.stringify(p)); assert.strictEqual(p.sameAsJs, true, t);
            const a = K.compileExpr(p.tree)(v), b = js(t)(...args(v)); assert.ok(Object.is(a, b), t + " " + JSON.stringify(v) + ": " + a + " and " + b); assert.ok(Object.is(K.evalFormula(t, v.n, v.r_step, v.r0, v.R, v.offset), b), t); };
          const at = n => ({ n, k: n, r_step: 31.7, r0: 15.9, R: 160, offset: 0.18 * (n % 7) });
          for (const f of K.FORMULAS) for (const t of [f.r, f.t]) for (let n = 1; n < 400; n++) same(t, at(n));
          // formulas made at random, from every kind of piece
          let seed = 7; const rnd = m => { seed = (seed * 1103515245 + 12345) % 2147483648; return Math.floor(seed / 2147483648 * m); }, one = l => l[rnd(l.length)];
          const num = d => d <= 0 ? one(["n", "r0", "R", "offset", "r_step", "tau", "phi", "PI", "3", "0.5", ".25", "1e-3", "2"]) : one([() => "(" + num(d - 1) + " " + one(["+", "-", "*", "/", "%"]) + " " + num(d - 1) + ")", () => num(d - 1) + one([" + ", " - ", " * ", " / "]) + num(d - 1),
            () => one(["sin", "cos", "tan", "sqrt", "log", "exp", "abs", "floor", "ceil"]) + "(" + num(d - 1) + ")", () => "(" + num(d - 1) + ") ** " + one(["2", "0.5", "-1", "(" + num(d - 2) + ")"]), () => "-" + num(0), () => "(" + yes(d - 1) + " ? " + num(d - 1) + " : " + num(d - 1) + ")"])();
          const yes = d => d <= 0 ? num(0) + one([" < ", " >= ", " === ", " != "]) + num(0) : one([() => "(" + yes(d - 1) + one([" && ", " || "]) + yes(d - 1) + ")", () => "!(" + yes(d - 1) + ")", () => num(d - 1) + " > " + num(d - 1)])();
          let tried = 0; for (let i = 0; i < 6000; i++) { const t = num(1 + rnd(4)); if (t.length < 1500) { same(t, at(1 + rnd(300))); tried++; } }
          assert.ok(tried > 5500);''')

    def test_mathematics_as_people_write_it(self):
        run_node_script(r'''
          const v = { x: 3, y: 4, a: 2 }, go = t => { const p = K.parseExpr(t); if (!p.ok) throw new Error(t + ": " + p.message); return K.compileExpr(p.tree)(v); };
          for (const [t, want] of [["x^2 + y^2", 25], ["-x^2", -9], ["2^3^2", 512], ["2^-1", 0.5], ["(-x)^2", 9], ["7 % 4", 3], ["\u03c0 \u00d7 a", Math.PI * 2], ["min(x, y, a)", 2], ["hypot(x, y)", 5], ["pow(a, 10)", 1024], ["round(2.5)", 3],
            ["0 < x < 5", true], ["0 < x < 2", false], ["x \u2264 3 and not (y = 5)", true], ["x > 9 or y >= 4", true], ["x > 2 ? 10 : 20", 10], ["010", 10], ["+x", 3], ["1/2/2", 0.25], ["x - y - a", -3]]) assert.strictEqual(go(t), want, t);
          for (const t of ["x^2", "0 < x < 5", "x and y > 1", "010", "min(1, 2)", "-n ** 2", "n = 3"]) assert.notStrictEqual(K.parseExpr(t).sameAsJs, true, t);
          assert.deepStrictEqual(K.parseExpr("width * height - 2 * door + pi").names, ["width", "height", "door"]); assert.strictEqual(K.parseExpr("x < 3").type, "bool");''')

    def test_what_is_wrong_is_said_in_plain_words_with_its_place(self):
        run_node_script(r'''
          const bad = (t, at, words) => { const p = K.parseExpr(t); assert.strictEqual(p.ok, false, t); assert.strictEqual(p.at, at, t + " " + JSON.stringify(p)); assert.ok(p.message.includes(words), t + " " + p.message); };
          bad("", 0, "nothing here yet"); bad("2 +", 3, "missing at the end"); bad("(2 + 3", 6, "never closed"); bad("2 + 3)", 5, "never opened"); bad("2x", 1, "sign is missing"); bad("sine(3)", 0, "no function called sine"); bad("sin", 0, "sin(x)");
          bad("sqrt(1, 2)", 0, "1 value"); bad("atan2(1)", 0, "2 values"); bad("a.b", 1, "does not belong"); bad("x[0]", 1, "does not belong"); bad("`x`", 0, "does not belong"); bad("(x > 1) + 2", 0, "yes or no"); bad("x ? 1 : 2", 0, "yes or no is needed"); bad("x > 1 ? 2", 9, "other value");
          bad("* 3", 0, "missing before"); bad("1e999", 0, "too large"); bad("(".repeat(70) + "1" + ")".repeat(70), 60, "nested too deeply"); bad("1+".repeat(1100) + "1", 2000, "longer than");
          assert.strictEqual(K.parseExpr(null).ok, false); assert.strictEqual(K.compileExpr(K.parseExpr("1+".repeat(900) + "1").tree)({}), 901);
          const why = (t, v) => { const e = K.explainExpr(K.parseExpr(t).tree, v || {}); return e && [t.slice(e.from, e.to), e.message]; };
          assert.deepStrictEqual(why("1 + 2 / (x - 3)", { x: 3 }), ["2 / (x - 3)", "This divides by zero."]); assert.deepStrictEqual(why("sqrt(x) + 1", { x: -4 }), ["sqrt(x)", "The square root of a negative number (-4) has no value here."]);
          assert.deepStrictEqual(why("x + y", { x: 1 }), ["y", "y has no value."]); assert.strictEqual(why("x + 1", { x: 1 }), null); assert.ok(why("exp(x)", { x: 1e4 })[1].includes("larger than")); assert.strictEqual(why("x > 0 ? 1 : 1 / 0", { x: 1 }), null);''')

    def test_a_formula_cannot_reach_anything(self):
        run_node_script(r'''
          const names = ["constructor", "__proto__", "toString", "window", "globalThis", "process", "Function", "eval", "hasOwnProperty", "valueOf"];
          for (const x of names) { const p = K.parseExpr(x); if (p.ok) { assert.deepStrictEqual(p.names, [x]); assert.ok(Number.isNaN(K.compileExpr(p.tree)({})), x); } assert.strictEqual(K.parseExpr(x + "(1)").ok, false, x); }
          for (const t of ["window.alert(1)", "(() => 1)()", "x = > 1", "a; b", "new Date()", "[1]", "{}", "'a'", "\"a\"", "x => x", "a, b", "/x/", "import('fs')", "\\u0061"]) assert.strictEqual(K.parseExpr(t).ok, false, t);
          // the built-in formulas never go through the code path any more
          const F = global.Function; let code = 0; global.Function = function (...a) { code++; return F(...a); };
          try { for (const f of K.FORMULAS) { K.evalFormula(f.r, 3, 32, 16, 160, 0.1); K.evalFormula(f.t, 3, 32, 16, 160, 0.1); } assert.strictEqual(code, 0); K.evalFormula("n ^ 2", 3, 32, 16, 160, 0); assert.strictEqual(code, 1, "JavaScript reads ^ another way, so an old formula with it still runs as JavaScript"); } finally { global.Function = F; }
          assert.strictEqual(K.evalFormula("n ^ 2", 3, 32, 16, 160, 0), 1); assert.throws(() => K.evalFormula("nonsense(n)", 1, 1, 1, 1, 0));''')


if __name__ == "__main__":
    unittest.main()
