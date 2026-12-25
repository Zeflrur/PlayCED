# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Yardsticks: the published table is copied right, no layout ever passes a proven limit, and the words fit the numbers."""
import json
import os
import unittest

from tests import test_run_history
from tests._kernel_test_util import ROOT, has_node, run_node_script

SET = test_run_history.SET


def text(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


LIMITS_JS = text("core", "fdip_limits.js").split("// ==== LIMITS BEGIN ====", 1)[1]
SETUP = LIMITS_JS + "\nconst L = PLAYCED_LIMITS(K, " + text("data", "circles_in_circle.json") + r'''), D = L.PLANE;
const run = async s => (await K.runPipeline(K.requestFrom(Object.assign({ attempts: 1, stepDown: false, maxSteps: 400 }, s))).result).blueprint;
'''


def node(body):
    run_node_script(SETUP + "(async () => {" + body + "})().catch(e => { console.error(e); process.exit(1); });")


class TableTest(unittest.TestCase):
    def test_the_table_agrees_with_the_densities_its_source_lists_apart(self):
        data = json.loads(text("data", "circles_in_circle.json"))
        density = json.loads(text("tests", "fixtures", "circles_in_circle_density.json"))["density"]
        self.assertEqual((len(data["ratio"]), len(density)), (100, 100))
        for n, (ratio, share) in enumerate(zip(data["ratio"], density), 1):
            self.assertAlmostEqual(n / ratio ** 2, share, 10, "N = %d" % n)
        self.assertEqual(data["ratio"], sorted(data["ratio"]))
        for word in ("source", "url", "read"):
            self.assertTrue(data[word])


@unittest.skipUnless(has_node(), "Node.js not installed")
class LimitsTest(unittest.TestCase):
    def test_a_limit_is_never_below_a_layout_that_exists(self):
        node(r'''
          for (let n = 1; n <= 100; n++) { const least = L.leastCircle(n, 1, 2), known = L.knownSize(n, 1, 2, 0); assert(least <= known + 1e-9, n + ": " + least + " > " + known); assert(known / least < 1.16, n + " " + known / least);
            if (n > 1) { assert(L.mostIn({ circle: known + 1e-9 }, 1, 2) >= n, "the limit forbids " + n); if (n < 100) assert(L.knownCount(known + 1e-8, 1, 2) >= n); if (known > L.knownSize(n - 1, 1, 2, 0) + 1e-6) assert.strictEqual(L.knownCount(known - 1e-6, 1, 2), n - 1); } }
          for (const n of [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 19]) assert(L.knownSize(n, 1, 2, 0) - L.leastCircle(n, 1, 2) < 3e-3, "proven best: " + n);
          assert(Math.abs(D.equal - 0.9068996821) < 1e-9 && Math.abs(D.withFillers - 0.9503079939) < 1e-9);
          // Straight and staggered rows in rectangles exist, so no limit may be lower. Three by three in a square is known exactly.
          for (let w = 2; w < 24; w += 0.73) for (let h = 2; h < 24; h += 1.37) {
            const box = { corners: [[0, 0], [w, 0], [w, h], [0, h]] }, rows = Math.floor((h - 2) / Math.sqrt(3) + 1e-9) + 1, a = Math.floor((w - 2) / 2 + 1e-9) + 1, b = w >= 3 ? Math.floor((w - 3) / 2 + 1e-9) + 1 : 0;
            assert(L.mostIn(box, 1, 2) >= Math.max(a * (Math.floor((h - 2) / 2 + 1e-9) + 1), Math.ceil(rows / 2) * a + Math.floor(rows / 2) * b), w + " x " + h);
          }
          assert.strictEqual(L.mostIn({ corners: [[0, 0], [1.9, 0], [1.9, 5], [0, 5]] }, 1, 2), 0); assert.strictEqual(L.mostIn({ corners: [[0, 0], [2, 0], [2, 9], [0, 9]] }, 1, 2), 4, "one column of four"); assert.strictEqual(L.mostIn({ circle: 0.9 }, 1, 2), 0);
        ''')

    def test_random_layouts_stay_below_the_limit(self):
        node(r'''
          let seed = 5; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
          for (let k = 0; k < 30; k++) {
            const n = 3 + Math.floor(rnd() * 6), polygon = Array.from({ length: n }, (_, i) => { const a = (i + rnd() * 0.8) / n * 2 * Math.PI, s = 50 + rnd() * 110; return [s * Math.cos(a), s * Math.sin(a)]; }), gap = k % 3 ? 0 : rnd() * 3;
            const s = { shape: ["custom", "custom", "circle", "hexagon", "square", "rectangle"][k % 6], polygon, width: 120 + rnd() * 200, height: 90 + rnd() * 150, R: 60 + rnd() * 90, r0: 5 + rnd() * 12, margin: k % 4 ? 0 : rnd() * 8, mode: k % 2 ? "rows" : "tangent", solveMode: "fill", overlap: gap ? { mode: "units", value: -gap } : { mode: "none", value: 0 } };
            const y = L.yardsticks(await run(s)); assert(y && y.mine <= y.limit && y.rows <= y.limit && (y.known === null || y.rows <= y.known && y.known <= y.limit), k + JSON.stringify([s.shape, y]));
          }
          for (const [n, shape] of [[1, "circle"], [5, "circle"], [12, "hexagon"], [20, "rectangle"], [33, "circle"]]) { const y = L.yardsticks(await run({ solveMode: "fit", targetN: n, shape, mode: "rows", r0: 9, margin: 1.5 })); assert.strictEqual(y.asks, "size"); assert(y.limit <= y.rows + 1e-6 && y.rows <= y.mine + 1e-3 && (y.known === null || y.limit <= y.known + 1e-3 && y.known <= y.rows + 1e-3), n + JSON.stringify(y)); }
        ''')

    def test_what_cannot_be_compared_gives_nothing(self):
        node(r'''
          assert.strictEqual(L.yardsticks(await run({ bounded: false, targetN: 4 })), null);
          const bp = await run({ targetN: 6 }), copy = JSON.parse(JSON.stringify(bp)); copy.finalUnits[2].params.r = 7; assert.strictEqual(L.yardsticks(copy), null, "units of two sizes");
          const y = L.yardsticks(bp); assert.deepStrictEqual([y.asks, y.mine, y.asked, y.known], ["count", 6, 6, 80]); assert(y.table.url.startsWith("https://"));
          assert.strictEqual(L.yardsticks(await run({ R: 400, r0: 8, targetN: 3 })).known, null, "beyond the table");
          const none = PLAYCED_LIMITS(K, null).yardsticks(bp); assert.strictEqual(none.known, null); assert.strictEqual(none.limit, y.limit);
        ''')


class YardstickPageTest(test_run_history.HistoryPageTest):
    BOX = "[data-panel=yardstick]"

    def test_from_a_formula_to_rows_and_on(self):
        page = self.page
        self.go(solveModeSelect="fill", maxAttemptsNum=1, innerRNum=20)
        page.evaluate("openResults()")
        text_ = page.inner_text(self.BOX)
        for part in ("This layout", "Plain rows", "Best known", "Proven limit", "Small fillers are not counted", "Source of the best known"):
            self.assertIn(part, text_)
        page.click("#tryRows")
        page.wait_for_function("history_.length === 2 && !running && history_[0].packed", timeout=60000)
        self.quiet()
        page.evaluate("openResults()")
        self.assertNotIn("Plain rows", page.inner_text(self.BOX))
        self.assertEqual(page.locator("#tryRows").count(), 0)
        page.evaluate("FDIP.closePluginModal()")
        self.go(solveModeSelect="fit", targetNNum=7)
        page.evaluate("openResults()")
        self.assertIn("this is proven", page.inner_text(self.BOX))
        page.evaluate("() => unloadPlugin('yardsticks')")
        self.assertFalse(page.locator(self.BOX).is_visible())
        self.assertEqual(self.errors, [])

    def test_the_calculator_has_them_too(self):
        page = self.page
        page.goto(page.url.rstrip("/") + "/calculator")
        page.wait_for_selector("#go")
        page.check("input[value=fill]")
        page.click("#go")
        page.wait_for_function("document.getElementById('headline').textContent === '76 units fit'", timeout=60000)
        self.assertIn("The best layout known holds 4 units more", page.inner_text("#yardstick"))
        self.assertEqual(page.locator("#tryRows").count(), 0)
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in YardstickPageTest.__dict__]:
    setattr(YardstickPageTest, _name, None)

if __name__ == "__main__":
    unittest.main()
