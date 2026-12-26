# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Run history: every sweep is kept, whole or as a recipe; nothing goes away by itself; what cannot be put back is said."""
import unittest

from tests import test_saved_runs
from tests._kernel_test_util import has_node, run_node_script

SET, sync_playwright = test_saved_runs.SET, test_saved_runs.sync_playwright


@unittest.skipUnless(has_node(), "Node.js not installed")
class SettingsInWordsTest(unittest.TestCase):
    def test_settings_and_their_differences_in_words(self):
        run_node_script(r'''
          const a = K.cleanSettings({}), with_ = o => K.cleanSettings(Object.assign({}, a, o)), diff = (x, y) => K.changedSettings(x, y).map(c => [c.label, c.from, c.to].join("|"));
          assert.strictEqual(K.describeSettings(a), "55 units, unit radius 16, circle of radius 160, Swirl");
          assert.strictEqual(K.describeSettings(with_({ solveMode: "fill", shape: "square", rExpr: "n", overlap: { mode: "ratio", value: -0.2 } })), "unit radius 16, square with sides of 320, gap 0.2 of the unit radius, own formula");
          assert.strictEqual(K.describeSettings(with_({ solveMode: "fit", targetN: 1, shape: "hexagon" })), "1 unit, unit radius 16, hexagon, Swirl");
          assert.strictEqual(K.describeSettings(a, ["r0"]), "55 units, circle of radius 160, Swirl");
          assert.deepStrictEqual(diff(a, a), []);
          assert.deepStrictEqual(diff(a, with_({ targetN: 60, stepDown: false })), ["Units|55|60", "Fill the gaps with small units|yes|no"]);
          // Three settings hold a formula or a gap; people see one difference.
          assert.deepStrictEqual(diff(a, with_({ rExpr: K.FORMULAS[2].r, tExpr: K.FORMULAS[2].t })), ["Formula|Swirl|" + K.FORMULAS[2].label.replace(/ \(.*/, "")]);
          assert.deepStrictEqual(diff(a, with_({ overlap: { mode: "units", value: -2 } })), ["Overlap or gap|none|gap 2"]);
          assert.deepStrictEqual(diff(a, with_({ overlap: { mode: "units", value: 0 } })), []);
          // What neither of them uses is no difference.
          assert.deepStrictEqual(diff(with_({ solveMode: "fill" }), with_({ solveMode: "fill", targetN: 9 })), []);
          assert.deepStrictEqual(diff(with_({ params: { x: { k: 0.5, on: true } } }), with_({ params: { x: { k: 0.7, on: true } } })), ["k|0.5|0.7"]);
        ''')


class HistoryPageTest(test_saved_runs.SavedRunPageTest):
    def go(self, **fields):
        """One sweep, until it has been kept."""
        for key, value in fields.items():
            self.page.evaluate(SET, [key, value])
        self.page.evaluate("() => { window.count = history_.length; }")
        self.page.click("#toggleRunBtn")
        self.page.wait_for_function("history_.length === count + 1 && !running && history_[0].packed", timeout=90000)
        self.quiet()

    def quiet(self):
        self.page.evaluate("() => document.getElementById('completionPrompt').classList.remove('show')")

    def small(self, **more):
        self.go(**dict(dict(innerRNum=25, targetNNum=12, maxAttemptsNum=1, stepDownCheck=False), **more))

    def rows(self):
        self.page.evaluate("openHistory()")
        return self.page.locator("#historyList [data-run]").all_inner_texts()

    def again(self):
        self.page.reload()
        self.page.wait_for_selector('#pluginToolbar [data-fdip-label="Tolerance & Clumping"]', state="attached")

    def test_a_run_comes_back_after_the_page_was_closed(self):
        page = self.page
        self.small()
        self.small(targetNNum=14)
        want = page.evaluate("FDIP.blueprint.get().hashes.result")
        rows = self.rows()
        self.assertEqual(len(rows), 2)
        self.assertIn("14 units", rows[0])
        self.assertIn("Units: 12 \u2192 14", rows[0])
        self.assertIn("12 units, unit radius 25", rows[1])
        self.again()
        page.wait_for_selector("#showLastBtn", state="visible")
        self.assertIn("Your last run is kept", page.inner_text("#staleNote"))
        page.click("#showLastBtn")
        self.wait("Opened the run of today")
        self.assertEqual(page.evaluate("FDIP.blueprint.get().hashes.result"), want)
        self.assertFalse(page.locator("#showLastBtn").is_visible())
        page.evaluate("openHistory()")
        page.locator("#historyList [data-run]").nth(1).get_by_text("Show", exact=True).click()
        page.wait_for_function("!fileCheck && FDIP.blueprint.get().finalUnits.length === 12")
        self.assertEqual(page.evaluate("history_.length"), 2, "looking at a run is not a new run")
        self.assertEqual(self.errors, [])

    def test_settings_come_back_also_those_of_a_plugin(self):
        page = self.page
        page.evaluate("() => forceControls.get('tc_clump_settle').setParams({ clumpStrength: 0.3 })")
        self.small(shapeSelect="hexagon", rExprInput="12 * sqrt(n)", outerRNum=150)
        first = page.evaluate("FDIP.blueprint.get().hashes")
        self.assertEqual(page.evaluate("history_[0].settings.params.tc_clump_settle.clumpStrength"), 0.3)
        page.evaluate("() => forceControls.get('tc_clump_settle').setParams({ clumpStrength: 0.9, mode: 'nonsense', tolerance: NaN })")
        self.small(shapeSelect="circle", rExprInput="r_step * sqrt(n)", outerRNum=170)
        self.assertIn("Container radius: 150 \u2192 170", self.rows()[0])
        page.locator("#historyList [data-run]").nth(1).get_by_text("More", exact=True).click()
        page.click("#historyList button:has-text('Run it again')")
        page.wait_for_function("history_.length === 3 && !running && history_[0].packed", timeout=90000)
        self.assertEqual(page.evaluate("FDIP.blueprint.get().hashes.recipe"), first["recipe"])
        self.assertEqual(page.evaluate("FDIP.blueprint.get().hashes.result"), first["result"])
        self.assertIn("Clumping 30%", page.inner_text("#sidebar"))
        self.assertIn("the same result as today", page.inner_text("#statusBanner"))
        self.assertFalse(page.locator("#askBar").is_visible())
        self.assertEqual(self.errors, [])

    def test_what_cannot_be_put_back_is_said_before_running(self):
        page = self.page
        self.small()
        page.evaluate("""() => loadPlugin("zz_force", `FDIP.registerStage("adjust", () => null, { id: "zz_pull", scope: "settle", order: 90, params: () => ({ k: 1 }) });`)""")
        self.quiet()
        page.evaluate("openHistory()")
        page.click("#historyList button:has-text('More')")
        page.click("#historyList button:has-text('Run it again')")
        self.assertIn("is on now, and was not then", page.inner_text("#askText"))
        self.assertFalse(page.evaluate("running"))
        self.assertEqual(page.evaluate("history_.length"), 1)
        page.click("#askActions button:has-text('Run it anyway')")
        page.wait_for_function("history_.length === 2 && !running && history_[0].packed", timeout=90000)
        page.evaluate("() => unloadPlugin('zz_force')")
        page.evaluate("() => takeSettings(history_[0].settings, history_[0])")
        self.assertIn("zz_pull, which is not switched on now", page.inner_text("#askText"))
        self.assertEqual(self.errors, [])

    def test_a_stopped_a_failed_and_a_cut_off_sweep_are_kept_as_recipes(self):
        page = self.page
        page.evaluate(SET, ["maxAttemptsNum", 500])
        page.click("#toggleRunBtn")
        page.wait_for_function("checkpoints.length > 0", timeout=60000)
        self.assertIn("Running now", self.rows()[0])
        page.click("#closeLogBtn")
        page.click("#toggleRunBtn")
        self.assertRegex(self.rows()[0], r"Stopped after \d+ of 500 attempts: \d+ units")
        page.wait_for_function("history_[0].packed", timeout=30000)
        self.assertTrue(page.locator("#historyList [data-run]").first.get_by_text("Show", exact=True).is_visible(), "what was done before the stop is kept")
        page.click("#closeLogBtn")
        page.click("#clearResultsBtn")
        page.evaluate(SET, ["rExprInput", "nothing_like_this(n)"])
        page.click("#toggleRunBtn")
        page.wait_for_function("history_.length === 2 && !running && history_[0].end === 'failed'", timeout=60000)
        self.assertEqual(page.inner_text("#toggleRunBtn"), "Start Sweep")
        self.assertIn("nothing_like_this", self.rows()[0])
        page.click("#closeLogBtn")
        page.evaluate(SET, ["rExprInput", "r_step * sqrt(n + offset)"])
        page.click("#toggleRunBtn")
        page.wait_for_function("checkpoints.length > 0", timeout=60000)
        self.again()
        page.wait_for_function("history_.length === 3")
        self.assertIn("Cut off when the page closed", self.rows()[0])
        self.assertTrue(page.locator("#showLastBtn").is_visible(), "the stopped run left a result")
        page.locator("#historyList [data-run]").first.get_by_text("Use settings", exact=True).click()
        self.assertEqual(page.input_value("#maxAttemptsNum"), "500")
        self.assertIn("are back", page.inner_text("#statusBanner"))
        self.assertEqual(self.errors, [])

    def test_a_pause_changes_nothing_but_the_time(self):
        page = self.page
        self.small(maxAttemptsNum=60)
        want = page.evaluate("FDIP.blueprint.get().hashes.result")
        self.assertFalse(page.locator("#pauseBtn").is_visible())
        page.click("#toggleRunBtn")
        page.wait_for_function("nextAttemptIdx > 1")
        page.click("#pauseBtn")
        where = "sessions.map(s => s.units.length).join() + '/' + nextAttemptIdx"
        before = page.evaluate(where)
        self.assertIn("Paused", self.rows()[0])
        page.wait_for_timeout(400)
        self.assertEqual(page.evaluate(where), before)
        page.click("#closeLogBtn")
        self.assertEqual(page.inner_text("#pauseBtn"), "Continue")
        page.click("#pauseBtn")
        page.wait_for_function("history_.length === 2 && !running && history_[0].packed", timeout=60000)
        self.assertEqual(page.evaluate("FDIP.blueprint.get().hashes.result"), want)
        self.assertIn("same result", self.rows()[0])
        # Stopping and clearing work from a pause too.
        page.click("#closeLogBtn")
        self.quiet()
        page.evaluate(SET, ["maxAttemptsNum", 2000])
        for button in ("#toggleRunBtn", "#clearResultsBtn"):
            page.click("#toggleRunBtn")
            page.click("#pauseBtn")
            page.click(button)
            self.assertEqual(page.evaluate("[running, history_[0].end].join()"), "false,stopped")
            self.assertFalse(page.locator("#pauseBtn").is_visible())
        self.assertEqual(self.errors, [])

    def test_hundreds_of_attempts_stay_quick_to_list(self):
        page = self.page
        self.small(innerRNum=60, targetNNum=2, maxAttemptsNum=320)
        self.assertEqual(page.evaluate("[history_[0].tries, history_[0].attempts.length]"), [320, 300])
        self.assertIn("2 units", self.rows()[0])
        page.click("#historyList button:has-text('More')")
        self.assertIn("The first 300 of 320 attempts. The others are in the run itself.", page.inner_text("#historyList"))
        self.assertEqual(page.evaluate("keptBlueprint(history_[0]).then(bp => bp.attempts.length)"), 320)

    def test_clearing_the_screen_as_a_sweep_ends_does_not_call_it_stopped(self):
        page = self.page
        page.evaluate("() => { const f = finishSweep; finishSweep = () => { f(); clearResults(); }; }")
        page.evaluate(SET, ["targetNNum", 5])
        page.click("#toggleRunBtn")
        page.wait_for_function("history_.length === 1 && history_[0].end !== 'running'", timeout=60000)
        self.assertEqual(page.evaluate("history_[0].end"), "done")
        page.wait_for_selector("#showLastBtn", state="visible")

    def test_two_runs_side_by_side(self):
        page = self.page
        self.small()
        self.small(targetNNum=13)
        page.evaluate("openHistory()")
        self.assertTrue(page.is_disabled("#historyCompare"))
        ticks = page.locator("#historyList input[type=checkbox]")
        ticks.nth(0).check()
        ticks.nth(1).check()
        page.click("#historyCompare")
        page.wait_for_selector("#compareBody canvas")
        self.assertIn("Target units", page.inner_text("#compareBody"))
        self.assertEqual(self.errors, [])

    def test_comparing_two_goals_does_not_claim_that_code_changed(self):
        page = self.page
        self.small()
        self.small(solveModeSelect="fill", innerRNum=40)
        page.evaluate("openHistory()")
        page.locator("#historyList input[type=checkbox]").nth(0).check()
        page.locator("#historyList input[type=checkbox]").nth(1).check()
        page.click("#historyCompare")
        page.wait_for_selector("#compareBody canvas")
        self.assertIn("Solve mode", page.inner_text("#compareBody"))
        self.assertNotIn("also changed", page.inner_text("#compareBody"))

    def test_clearing_spares_the_stars_and_can_be_undone(self):
        page = self.page
        for n in (12, 13, 14):
            self.small(targetNNum=n)
        page.evaluate("openHistory()")
        page.locator("#historyList button[aria-label^='Star']").nth(1).click()
        page.wait_for_function("history_[1].star")
        page.click("#clearLogBtn")
        page.wait_for_function("kept().length === 1")
        self.assertIn("13 units", self.rows()[0])
        self.assertIn("2 runs taken away", page.inner_text("#historyList"))
        self.again()
        page.wait_for_function("history_.length === 3")
        page.evaluate("openHistory()")
        page.click("#historyList button:has-text('Bring back')")
        page.wait_for_function("kept().length === 3")
        page.locator("#historyList button:has-text('More')").first.click()
        page.locator("#historyList button:has-text('Take away')").click()
        page.click("#historyList button:has-text('Delete for good')")
        page.wait_for_function("history_.length === 2")
        self.again()
        page.wait_for_function("history_.length > 0")
        self.assertEqual(page.evaluate("history_.length"), 2)
        self.assertEqual(page.evaluate("historyStore.all('r/').then(x => x.length)"), 2, "the space is free again")

    def test_a_name_an_html_name_and_a_file(self):
        page = self.page
        self.small()
        page.evaluate("openHistory()")
        page.click("#historyList button:has-text('More')")
        page.fill("#historyList input[type=text]", "<img src=x onerror=alert(1)>")
        page.keyboard.press("Tab")
        page.wait_for_function("history_[0].name")
        self.assertIn("<img src=x", self.rows()[0])
        self.assertEqual(page.locator("#historyList img[src='x']").count(), 0)
        with page.expect_download() as got:
            page.click("#historyList button:has-text('Save to a file')")
        with open(got.value.path(), "rb") as f:
            data = f.read()
        page.click("#closeLogBtn")
        page.click("#clearResultsBtn")
        self.give(got.value.suggested_filename, data)
        self.wait("Opened playced-run")
        self.assertEqual(self.errors, [])

    def test_the_switch_off_keeps_nothing_new(self):
        page = self.page
        self.small()
        page.evaluate("openHistory()")
        page.uncheck("#historyKeep")
        page.click("#closeLogBtn")
        page.evaluate(SET, ["targetNNum", 13])
        page.evaluate("() => { window.before = FDIP.blueprint.get(); }")
        page.click("#toggleRunBtn")
        page.wait_for_function("FDIP.blueprint.get() && FDIP.blueprint.get() !== before && !running", timeout=60000)
        self.assertEqual(page.evaluate("history_.length"), 1)
        self.again()
        page.wait_for_function("history_.length === 1")
        page.evaluate("openHistory()")
        self.assertFalse(page.is_checked("#historyKeep"))

    def test_without_a_database_the_runs_stay_while_the_window_is_open(self):
        page = self.page
        page.add_init_script("Object.defineProperty(window, 'indexedDB', { value: undefined });")
        self.again()
        self.small()
        self.assertIn("12 units", self.rows()[0])
        self.assertIn("would not store", page.inner_text("#historySize"))
        page.locator("#historyList [data-run]").first.get_by_text("Show", exact=True).click()
        self.wait("Opened the run of today")
        self.assertEqual(self.errors, [])

    def test_two_windows_share_one_history(self):
        both = self.page.context.browser.new_context()
        page, other = both.new_page(), both.new_page()
        for window in (page, other):
            window.goto(self.page.url)
            window.wait_for_selector('#pluginToolbar [data-fdip-label="Tolerance & Clumping"]', state="attached")
        page.evaluate(SET, ["maxAttemptsNum", 500])
        page.click("#toggleRunBtn")
        page.wait_for_function("checkpoints.length > 0", timeout=60000)
        other.evaluate("openHistory()")
        other.wait_for_function("history_.length === 1")
        self.assertIn("Running in another window", other.inner_text("#historyList"))
        other.locator("#historyList button[aria-label^='Star']").click()
        other.wait_for_function("history_[0].star")
        page.click("#toggleRunBtn")
        page.wait_for_function("history_[0].star", timeout=10000)       # the star given over there was not lost
        other.evaluate("openHistory()")
        other.wait_for_function("history_[0].end === 'stopped'")

    def test_a_saved_run_says_which_version_wrote_it(self):
        self.small()
        self.assertEqual(self.page.evaluate("FDIP.blueprint.get().stamp.engineVersion"), test_saved_runs.fdip_host.VERSION)

    def test_a_formula_that_is_code_is_not_offered_from_a_file(self):
        page = self.page
        self.small(rExprInput="[20 * Math.sqrt(n)][0]")
        page.evaluate("openHistory()")
        page.click("#historyList button:has-text('More')")
        with page.expect_download() as got:
            page.click("#historyList button:has-text('Save to a file')")
        with open(got.value.path(), "rb") as f:
            data = f.read()
        page.locator("#historyList [data-run]").first.get_by_text("Show", exact=True).click()
        self.wait("Opened the run of today")
        self.assertTrue(page.locator("#useSettingsBtn").is_visible(), "a run of your own")
        self.give(got.value.suggested_filename, data)
        self.wait("Opened playced-run")
        self.assertFalse(page.locator("#useSettingsBtn").is_visible(), "a file from somewhere")
        self.assertEqual(self.errors, [])


# Only the helpers of the page test are wanted here, not its tests a second time.
for _name in [n for n in dir(test_saved_runs.SavedRunPageTest) if n.startswith("test_")]:
    setattr(HistoryPageTest, _name, None)

if __name__ == "__main__":
    unittest.main()
