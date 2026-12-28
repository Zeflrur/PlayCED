# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The first screen and the first answer: rows tried beside the formula, one set of words, and Start always in sight."""
import unittest

from tests import test_run_history
from tests._kernel_test_util import has_node, run_node_script
from tests.test_shapes import KIT, module


@unittest.skipUnless(has_node(), "Node.js not installed")
class RowsTooTest(unittest.TestCase):
    def node(self, body):
        return run_node_script(module("fdip_shapes.js", "SHAPES") + KIT + r'''
          const of = async s => { const bp = (await K.runPipeline(K.requestFrom(Object.assign({ stepDown: false }, s))).result).blueprint; return { bp, sum: K.summarizeRun(bp), how: bp.attempts.map(a => a.spec.overrides.placement || "") }; };
          (async () => {''' + body + "})().catch(e => { console.error(e); process.exit(1); });")

    def test_fill_keeps_whichever_holds_more(self):
        self.node(r'''
          const SHEET = { solveMode: "fill", shape: "rectangle", width: 300, height: 200, r0: 12.5 };
          const alone = await of(SHEET), both = await of(Object.assign({ rowsToo: true }, SHEET)), rows = await of(Object.assign({ mode: "rows" }, SHEET));
          assert.strictEqual(rows.sum.units.placed, 104); assert.strictEqual(both.sum.units.placed, 104); assert(alone.sum.units.placed < 90, "the formula alone holds far fewer");
          assert.deepStrictEqual(both.how, ["", "", "", "rows", "rows", "rows"], "the number of attempts stays what was asked for");
          assert.strictEqual(both.sum.rows, rows.sum.rows); assert.strictEqual(alone.sum.rows, null); assert.strictEqual(both.sum.equal, 3); assert.strictEqual(rows.sum.equal, 6);
          both.bp.attempts.slice(0, 3).forEach((a, i) => assert.strictEqual(a.unitsHash, alone.bp.attempts[i].unitsHash, "the attempts with the formula are the ones they were"));
          const tight = await of({ solveMode: "fill", shape: "hexagon", R: 45, rowsToo: true }); assert.strictEqual(tight.sum.units.placed, 4); assert.strictEqual(tight.sum.rows, null, "here the formula holds more, and wins");
          assert.deepStrictEqual((await of(Object.assign({ rowsToo: true, attempts: 1 }, SHEET))).how, [""]); assert.deepStrictEqual((await of(Object.assign({ rowsToo: true, attempts: 3 }, SHEET))).how, ["", "", "rows"]);
          for (const r of [both, tight]) for (const mode of ["fold", "recompute"]) { const v = K.verifyBlueprint(r.bp, { mode }); assert.strictEqual(v.ok, true, JSON.stringify(v.firstMismatch)); assert.deepStrictEqual(v.warnings, []); }
          const odd = JSON.parse(JSON.stringify(both.bp)); odd.attempts[4].spec.overrides.placement = "elsewhere"; assert.notStrictEqual(K.verifyBlueprint(odd, { mode: "recompute" }).ok, true, "a changed record is noticed");
          for (const s of [{ unit: "pentagon", r0: 14, R: 120 }, { unit: "capsule", unitWidth: 40, unitHeight: 16, shape: "square", R: 100, turn: "outward" }]) { const a = await of(Object.assign({ solveMode: "fill", rowsToo: true, attempts: 2, maxSteps: 400 }, s)), b = await of(Object.assign({ solveMode: "fill", mode: "rows", attempts: 1 }, s)); assert.strictEqual(a.sum.units.placed, b.sum.units.placed); assert.strictEqual(a.sum.rows, b.sum.rows); assert.strictEqual(K.verifyBlueprint(a.bp, { mode: "recompute" }).ok, true); assert(K.formulaText(a.bp).includes("It repeats every")); }''')

    def test_fit_is_smaller_and_quicker(self):
        self.node(r'''
          for (const [targetN, shape] of [[37, "circle"], [20, "square"], [5, "circle"]]) {
            const s = { solveMode: "fit", targetN, shape }, one = await of(s), both = await of(Object.assign({ rowsToo: true }, s)), size = r => r.sum.container.final.size;
            assert(size(both) < size(one), targetN + ": " + size(both) + " against " + size(one)); assert.strictEqual(both.sum.units.placed, targetN); assert.strictEqual(K.checkLayout(both.bp).ok, true);
            const steps = r => r.bp.attempts.reduce((n, a) => n + a.placed + a.skipped, 0); assert(steps(both) < steps(one) / 5, "a formula that has lost is not worked out to the end: " + steps(both) + " against " + steps(one));
            const first = both.how.indexOf(""), best = size(both) / 160; assert(first > 0 && both.how.slice(first).every(h => h === ""), "rows first, then the formula"); assert(Math.abs(both.bp.attempts[first].spec.overrides.scale - best) < 1e-9, "at the size to beat");
            assert.strictEqual(K.verifyBlueprint(both.bp, { mode: "recompute" }).ok, true);
          }''')

    def test_only_where_it_was_asked_for(self):
        self.node(r'''
          const plain = K.requestFrom({ solveMode: "fill" }); assert(!("rowsToo" in plain.config.legacy)); assert.strictEqual(K.cleanSettings({}).rowsToo, false, "settings from before are what they were");
          for (const s of [{ solveMode: "manual" }, { solveMode: "fill", mode: "rows" }]) assert(!("rowsToo" in K.requestFrom(Object.assign({ rowsToo: true }, s)).config.legacy), "nothing changes: " + JSON.stringify(s));
          assert.strictEqual(K.hashCanonical(K.requestFrom({ rowsToo: true })), K.hashCanonical(K.requestFrom({})), "a set number of units follows its formula");
          const fill = await of({ solveMode: "fill", targetN: 55, r0: 20 }); assert.deepStrictEqual([fill.sum.units.asked, fill.sum.units.missing, fill.sum.units.extra], [null, null, null], "Fill was not asked for a number (KI-52)");
          const some = await of({ targetN: 90 }); assert.strictEqual(some.sum.units.asked, 90); assert(some.sum.units.missing > 0);''')


class FirstScreenTest(test_run_history.HistoryPageTest):
    NUMBER = False

    def setUp(self):
        super().setUp()
        self.page.wait_for_selector("#fdipSidebarToggleHandle", state="attached")

    def test_rows_win_on_the_page(self):
        page = self.page
        self.assertTrue(page.is_checked("#rowsTooCheck"))
        page.select_option("#solveModeSelect", "manual")
        self.assertTrue(page.evaluate("() => byId('rowsTooRow').hidden"), "a set number of units follows its formula")
        page.select_option("#shapeSelect", "square")
        self.sweep(solveModeSelect="fill", innerRNum="20")
        bp = page.evaluate("() => { const b = FDIP.kernel.getLastBlueprint(), s = FDIP.kernel.summarizeRun(b); return [b.attempts.map(a => a.spec.overrides.placement || ''), s.rows, s.units.placed, FDIP.kernel.verifyBlueprint(b, { mode: 'recompute' }).ok]; }")
        self.assertEqual(bp[0], ["", "", "", "rows", "rows", "rows"])
        self.assertTrue(bp[1] and bp[3])
        self.assertIn("Rows did better than the formula", page.inner_text("#promptSummaryText"))
        self.assertIn("in rows", page.inner_text(".attempt-header"))
        page.evaluate("() => FDIP.openResults()")
        text = page.inner_text("#resultsWindow")
        for wrong in ("did not fit", "more than the", "Winning formula", "No formula was used"):
            self.assertNotIn(wrong, text)
        self.assertIn("%d units" % bp[2], text)
        self.assertEqual(self.errors, [])

    def test_one_press_answers_a_real_question(self):
        """Decided by Zeflrur on 2026-12-27: Playcer begins with "Fill the container", without small fillers."""
        page = self.page
        self.assertEqual((page.input_value("#solveModeSelect"), page.is_checked("#stepDownCheck"), page.locator("#targetNNum").is_visible()), ("fill", False, False))
        page.wait_for_function("() => /^As many as fit: unit radius 16, circle of radius 160/.test(byId('askedWords').textContent)")
        page.click("#toggleRunBtn")
        page.wait_for_function("FDIP.blueprint.get() !== null && !running", timeout=60000)
        page.wait_for_function("() => /76 units/.test(byId('main').innerText)")
        self.assertEqual(page.evaluate("() => { const u = FDIP.kernel.summarizeRun(FDIP.blueprint.get()).units; return [u.placed, u.fillers, u.asked]; }"), [76, 0, None])
        self.assertEqual(page.evaluate("() => { const s = FDIP.kernel.cleanSettings({}); return [s.solveMode, s.stepDown]; }"), ["manual", True], "settings from before are what they were")
        self.assertEqual(self.errors, [])

    def test_the_same_words_as_the_engine(self):
        """One set of words: the sidebar says what the engine's table says, so the calculator and the sidebar agree."""
        wrong = self.page.evaluate("""() => { const K = FDIP.kernel, out = [], label = e => (e.getAttribute('aria-label') || (e.labels[0] ? e.labels[0].textContent : '')).trim();
          const other = { polygon: 1, unitCorners: 1, zones: 1, maxSteps: 1, length: 1, bounded: 0, 'overlap.mode': 0, 'overlap.value': 0 };
          K.SETTINGS.forEach(d => { const e = byId(CONTROLS[d.key]); if (!e || other[d.key]) return; const says = label(e).replace(/ \\((R|r0|N)\\)$/, ''); if (says !== d.label && says !== d.label + ' shape' && says !== 'Container ' + d.label.toLowerCase()) out.push(d.key + ': ' + says + ' / ' + d.label);
            if (d.kind === 'choice' && d.key !== 'overlap.mode') { const a = [...e.options].map(o => o.textContent), b = d.choices.map(c => c.label); if (JSON.stringify(a) !== JSON.stringify(b)) out.push(d.key + ': ' + a + ' / ' + b); } });
          document.querySelectorAll('#sidebar input:not([type=file]), #sidebar select').forEach(e => { if (!label(e)) out.push(e.id + ' has no name'); });
          const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); while (walk.nextNode()) { const e = walk.currentNode.parentElement; if (/[a-z]{2}/.test(walk.currentNode.textContent) && e.offsetParent && !/SCRIPT|STYLE|OPTION/.test(e.tagName) && e.id !== 'kernelEngineBadge' && parseFloat(getComputedStyle(e).fontSize) < 11.9) out.push('small print: ' + walk.currentNode.textContent.trim()); }
          return out; }""")
        self.assertEqual(wrong, [])

    def test_what_the_goal_has_no_use_for_is_hidden(self):
        page = self.page
        shown = "() => ['targetNNum', 'targetNSlider', 'maxAttemptsNum', 'offsetStepNum', 'enforceBoundaryCheck'].filter(i => !(byId(i).hidden || byId(i).closest('[hidden]')))"
        for goal, want in (("manual", ["targetNNum", "targetNSlider", "maxAttemptsNum", "offsetStepNum", "enforceBoundaryCheck"]), ("fill", ["maxAttemptsNum", "offsetStepNum"]), ("fit", ["targetNNum", "targetNSlider"])):
            page.select_option("#solveModeSelect", goal)
            self.assertEqual(page.evaluate(shown), want, goal)

    def test_start_is_always_in_sight(self):
        page = self.page
        where = "() => { const r = byId('toggleRunBtn').getBoundingClientRect(), m = byId('main').getBoundingClientRect(), c = document.querySelector('.attempt-canvas').getBoundingClientRect(), at = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return [at === byId('toggleRunBtn') && r.top >= 0 && r.bottom <= innerHeight, document.documentElement.scrollWidth <= innerWidth, c.width > innerWidth * 0.5, m.top <= 1]; }"
        for width, height in ((1366, 768), (1920, 1080), (390, 844), (820, 1180)):
            page.set_viewport_size({"width": width, "height": height})
            page.wait_for_timeout(250)
            seen = page.evaluate(where)
            self.assertEqual(seen, [True, True, True, True], (width, height))
            page.evaluate("() => { byId('sidebar').scrollTop = 300; scrollTo(0, 500); }")
            page.wait_for_timeout(120)
            self.assertTrue(page.evaluate(where)[0], (width, height, "scrolled"))
            page.evaluate("() => { byId('sidebar').scrollTop = 0; scrollTo(0, 0); }")
        page.set_viewport_size({"width": 1280, "height": 800})
        page.keyboard.press("h")
        self.assertTrue(page.evaluate(where)[0], "also without the controls")
        self.assertEqual(page.evaluate("() => byId('startBar').parentNode.id"), "main")
        page.keyboard.press("h")
        self.assertEqual(page.evaluate("() => [byId('startBar').parentNode.id, byId('startBar').nextElementSibling.className]"), ["sidebar", "btn-grid"])
        self.assertEqual(self.errors, [])

    def test_the_examples_can_be_started_without_scrolling(self):
        page = self.page
        page.set_viewport_size({"width": 1366, "height": 768})
        page.click("#firstExampleBtn")
        page.wait_for_selector("#examplesWindow [data-example]")
        self.assertGreaterEqual(page.evaluate("() => { const m = document.querySelector('.modal.wide').getBoundingClientRect(); return [...document.querySelectorAll('[data-example]')].filter(b => b.getBoundingClientRect().bottom < m.bottom).length; }"), 4)


for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in FirstScreenTest.__dict__]:
    setattr(FirstScreenTest, _name, None)


if __name__ == "__main__":
    unittest.main()
