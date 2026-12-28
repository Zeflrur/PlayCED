# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""One summary and one layout check for every screen, shown by parts that can be swapped or switched off."""
import unittest

from tests import test_saved_runs
from tests._kernel_test_util import has_node

node, SET = test_saved_runs.node, test_saved_runs.SET


@unittest.skipUnless(has_node(), "Node.js not installed")
class SummaryTest(unittest.TestCase):
    def test_numbers_match_a_count_done_by_hand(self):
        node(r"""
          for (const [mode, cfg] of [["manual", {}], ["fill", {}], ["fit", { targetN: 7, legacy: legacy({ rStep: 16 }) }]]) {
            const bp = await run(Object.assign({}, cfg)).then(async x => mode === "manual" ? x : (await K.runPipeline({ solverMode: mode, stack: "legacy", container: K.containerFor("circle", 80, null), config: Object.assign({ targetN: 30, maxSteps: 300, legacy: legacy() }, cfg) }).result).blueprint);
            const s = K.summarizeRun(bp), role = new Map(bp.unitMeta.map(m => [m.id, m.role])), big = bp.finalUnits.filter(u => role.get(u.id) !== "filler");
            const area = us => us.reduce((t, u) => t + Math.PI * u.params.r ** 2, 0), R = bp.winner.container.params.R, near = (a, b) => assert.ok(Math.abs(a - b) < 1e-6 * Math.max(1, Math.abs(b)), mode + " " + a + " " + b);
            assert.strictEqual(s.mode, mode); assert.strictEqual(s.units.placed, big.length); assert.strictEqual(s.units.fillers, bp.finalUnits.length - big.length);
            near(s.material.used, area(bp.finalUnits)); near(s.material.left, Math.PI * R * R - area(bp.finalUnits)); near(s.material.share, area(bp.finalUnits) / (Math.PI * R * R));
            near(s.container.start.size, 80); near(s.container.final.size, R); near(s.container.change, Math.PI * (R * R - 6400));
            near(s.reach, Math.max(...bp.finalUnits.map(u => Math.hypot(...u.coords) + u.params.r))); assert.ok(s.reach <= R + 1e-6);
            if (mode === "fit") { assert.ok(s.container.change < 0); assert.strictEqual(s.units.missing, 0); }
            if (mode === "manual") assert.strictEqual(s.container.change, 0);
            assert.strictEqual(K.checkLayout(bp).ok, true);
          }
          const open_ = K.summarizeRun(await run({ legacy: legacy({ bounded: false }) }, null)); assert.strictEqual(open_.container, null); assert.strictEqual(open_.material.left, null);
          assert.strictEqual(K.summarizeRun({ kind: "nonsense" }), null); assert.strictEqual(K.checkLayout(null).ok, null);
        """)

    def test_the_layout_check_counts_every_problem_like_a_check_of_all_pairs(self):
        node(r"""
          const base = JSON.parse(K.exportBlueprint(await run())), g = K.getGeometry("default_circle_geometry"); let seed = 5; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
          for (let t = 0; t < 25; t++) {
            const b = JSON.parse(JSON.stringify(base)), role = new Map(b.unitMeta.map(m => [m.id, m.role]));
            for (let k = 0; k < t; k++) { const u = b.finalUnits[Math.floor(rnd() * b.finalUnits.length)]; u.coords[0] += (rnd() - 0.5) * 60; u.coords[1] += (rnd() - 0.5) * 60; }
            let overlaps = 0, outside = 0; const us = b.finalUnits;
            for (let i = 0; i < us.length; i++) { if (Math.hypot(...us[i].coords) + us[i].params.r > 80 + 1e-6) outside++; for (let j = 0; j < i; j++) if (Math.hypot(us[i].coords[0] - us[j].coords[0], us[i].coords[1] - us[j].coords[1]) < us[i].params.r + us[j].params.r - 1e-6) overlaps++; }
            const c = K.checkLayout(b); assert.deepStrictEqual([c.outside, c.overlaps, c.ok], [outside, overlaps, !(outside || overlaps)]);
            assert.ok(c.notChecked.includes("steps"), "it never claims a replay");
            const v = K.verifyBlueprint(rehash(b)); if (!c.ok) { assert.strictEqual(v.ok, false); assert.deepStrictEqual(v.firstMismatch, c.first); }
          }
        """)

    def test_compare_uses_the_real_farthest_edge(self):
        node(r"""
          const a = await run(), b = await run({ targetN: 12 }), m = K.diffBlueprints(a, b).metrics.find(x => x.key === "reach");
          assert.strictEqual(m.a, K.summarizeRun(a).reach); assert.ok(m.a <= 80 + 1e-6);
        """)


class PartsPageTest(test_saved_runs.SavedRunPageTest):
    LINE = "[data-place=\"main.summary\"]"

    def text(self, place):
        """What stands there, without the audit's own line, which has a test file of its own."""
        return self.page.evaluate("p => { const e = document.querySelector(p); [...e.querySelectorAll('.audit')].forEach(a => { a.hidden = true; }); const t = e.innerText; [...e.querySelectorAll('.audit')].forEach(a => { a.hidden = false; }); return t; }", place).strip()

    def test_every_screen_tells_the_same_story_and_leads_to_the_full_one(self):
        page = self.page
        self.sweep(innerRNum=20, targetNNum=18, maxAttemptsNum=2)
        line = self.text(self.LINE).replace("See the results", "").strip()
        self.assertIn("18 of 18 units", line)
        self.assertIn("No overlaps, all inside", line)
        self.assertFalse(page.locator(self.LINE + " .to-results").is_visible(), "one button to the results at a time")
        page.click("#dismissPromptBtn")
        self.assertTrue(page.locator(self.LINE + " .to-results").is_visible())
        page.click("#openLogBtn")
        self.assertEqual(self.text("[data-place=\"ledger.summary\"]").replace("See the results", "").strip(), line)
        page.click("[data-place=\"ledger.summary\"] button")
        full = page.inner_text("[data-place=\"results.summary\"]")
        self.assertFalse(page.locator("#logModal").is_visible())
        self.assertIn("Units: 18 of 18 units", full)
        self.assertIn("Not replayed here", full)
        self.assertIn(page.evaluate("(FDIP.blueprint.get().metrics.core.density * 100).toFixed(2) + '%'"), full)
        page.evaluate("FDIP.closePluginModal()")
        page.click("#saveRunBtn")
        self.assertIn("18 of 18 units", page.inner_text("[data-place=\"save.summary\"]"))
        page.click("#saveRunClose")
        page.click("#clearResultsBtn")
        self.assertEqual(page.inner_text("[data-place=\"ledger.summary\"]"), "")
        self.assertEqual(self.errors, [])

    def test_fit_says_what_was_saved(self):
        page = self.page
        self.sweep(solveModeSelect="fit", innerRNum=16, targetNNum=7)
        page.evaluate("openResults()")
        self.assertIn("Container area saved", page.inner_text("[data-place=\"results.summary\"]"))
        self.assertIn("\u2192", page.inner_text(self.LINE))
        self.assertEqual(self.errors, [])

    def test_a_part_can_be_switched_off_replaced_or_broken_without_harm(self):
        page = self.page
        page.evaluate("""() => loadPlugin("zz_other", `FDIP.registerPart({ id: "other", apiVersion: 1, name: "Other summary", places: ["main.summary"],
          mount: (box, part) => { box.textContent = "other " + part.record.finalUnits.length; try { part.record.finalUnits.length = 0; } catch (e) {} return () => { window.gone = (window.gone || 0) + 1; }; } });
          FDIP.registerPart({ id: "bad", apiVersion: 1, name: "Broken", places: ["main.summary"], mount() { throw new Error("oops"); } });`)""")
        self.sweep(innerRNum=20, targetNNum=12, maxAttemptsNum=1)
        n = page.evaluate("FDIP.blueprint.get().finalUnits.length")
        both = page.inner_text(self.LINE)
        self.assertIn("12 of 12 units", both)
        self.assertIn("other %d" % n, both)
        self.assertGreater(n, 0)                                  # a part cannot change the run it is shown
        page.click("#pluginToolbar button:has-text('System & Settings')")
        page.click("#pluginModalBody div:has(> div > span:text-is('Screen Parts')) button")
        page.locator("#screenPartsList label:has-text('Run summary') input").first.uncheck()
        page.evaluate("FDIP.closePluginModal()")
        self.assertEqual(self.text(self.LINE), "other %d" % n)
        page.click("#openLogBtn")
        self.assertIn("12 of 12 units", page.inner_text("[data-place=\"ledger.summary\"]"))     # only that place changed
        page.click("#closeLogBtn")
        page.evaluate("unloadPlugin('zz_other')")
        self.assertEqual(self.text(self.LINE), "")
        self.assertGreaterEqual(page.evaluate("window.gone"), 1)
        page.reload()
        page.wait_for_function("window.FDIP && FDIP.getFace().some(p => p.parts.length)")
        self.assertFalse(page.evaluate("FDIP.getFace().find(p => p.place === 'main.summary').parts[0].shown"))     # the choice is kept
        page.evaluate("unloadPlugin('run_summary')")              # no summary anywhere: the sweep and the results still work
        self.sweep(innerRNum=20, targetNNum=12, maxAttemptsNum=1)
        self.assertIn("Efficiency", page.inner_text("#promptSummaryText"))
        page.click("#promptActions button:has-text('See the results')")
        page.wait_for_selector("#resultPicture")
        self.assertEqual([e for e in self.errors if "oops" not in e], [])


for _name in [n for n in dir(test_saved_runs.SavedRunPageTest) if n.startswith("test_")]:
    setattr(PartsPageTest, _name, None)


if __name__ == "__main__":
    unittest.main()
