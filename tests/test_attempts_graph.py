# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Looking at every attempt of a run: the numbers behind the graph, the layout of an attempt that did not win, and the way back."""
import json
import unittest

from tests import test_run_history
from tests._kernel_test_util import has_node, run_node_script
from tests.test_shapes import KIT, module


@unittest.skipUnless(has_node(), "Node.js not installed")
class AttemptRecordTest(unittest.TestCase):
    def node(self, body):
        return run_node_script(module("fdip_shapes.js", "SHAPES") + KIT + "(async () => {" + body + "})().catch(e => { console.error(e); process.exit(1); });")

    def test_any_attempt_can_be_looked_at(self):
        self.node(r'''
          const pick = a => a[Math.floor(rnd() * a.length)]; let seen = 0;
          for (let i = 0; i < 24; i++) {
            const s = { solveMode: ["manual", "fill", "fit"][i % 3], targetN: 1 + Math.floor(rnd() * 20), r0: 8 + rnd() * 20, R: 40 + rnd() * 80, shape: pick(["circle", "square", "hexagon"]), mode: pick(["tangent", "raw", "rows"]), rowsToo: rnd() < 0.5, topSeedCheck: rnd() < 0.5, stepDown: rnd() < 0.6, attempts: 1 + Math.floor(rnd() * 4), unit: pick(["circle", "circle", "pentagon"]), zones: rnd() < 0.3 ? [{ at: [0, 0], r: 15 }] : [], maxSteps: 90 };
            const bp = await run(s), table = K.attemptTable(bp), before = K.canonicalJson(bp); assert.strictEqual(table.length, bp.attempts.length); assert.strictEqual(table.filter(a => a.winner).length, 1);
            for (const a of table) {
              const r = K.attemptRecord(bp, a.index), sum = K.summarizeRun(r); seen++; assert.strictEqual(K.validateBlueprint(r), null); assert.strictEqual(K.checkLayout(r).ok, true);
              assert.deepStrictEqual([sum.units.placed, sum.units.fillers, sum.winner], [a.units, a.fillers, a.index], "the table, counted from the steps, says what the rebuilt layout holds");
              assert.strictEqual(K.hashUnits ? K.hashUnits(r.finalUnits) : bp.attempts.find(x => x.index === a.index).unitsHash, bp.attempts.find(x => x.index === a.index).unitsHash);
              if (a.winner) assert.strictEqual(r.hashes.result, bp.hashes.result); else { assert.notStrictEqual(r.hashes.result, bp.hashes.result); assert.deepStrictEqual(r.ext.attemptView, { attempt: a.index, winner: bp.winner.attemptIndex }, "it says that it is only a look"); }
            }
            assert.strictEqual(K.canonicalJson(bp), before, "the run itself is untouched"); assert.strictEqual(K.attemptRecord(bp, 999), null);
          }
          assert(seen > 80);
          const bp = await run({ solveMode: "fill", rowsToo: true, attempts: 4 }), slim = K.trimBlueprint(bp, { attempts: "winner" }), other = bp.attempts.find(a => a.index !== bp.winner.attemptIndex).index;
          assert.strictEqual(K.attemptRecord(slim, other), null, "a file with the winner's steps only"); const row = K.attemptTable(slim).find(a => a.index === other); assert.deepStrictEqual([row.units, row.fillers, row.whole], [null, null, false]); assert(row.covered > 0);
          assert.strictEqual(K.verifyBlueprint(K.attemptRecord(bp, other), { mode: "recompute", allowSeedCode: true }).ok, false, "a look at another attempt never passes for a result"); assert.strictEqual(K.verifyBlueprint(K.attemptRecord(bp, bp.winner.attemptIndex), { mode: "recompute", allowSeedCode: true }).ok, true);
          const forged = JSON.parse(JSON.stringify(bp)); const step = forged.eventLog.events.find(e => e.attempt === other && e.type === "step.commit"); step.data.proposedUnit.coords[0] += 1e-3; (step.data.patches || []).length = 0;
          assert.strictEqual(K.attemptRecord(forged, other), null, "steps that do not lead to the recorded layout are not shown"); assert.deepStrictEqual(K.attemptTable({}), []);''')


class AttemptGraphTest(test_run_history.HistoryPageTest):
    AT = "i => { const r = document.querySelector('#attemptGraph [data-attempt=\"' + i + '\"] :is(circle, rect):last-child').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }"
    SUMMARY = '[data-place="results.summary"]'

    def results(self, **fields):
        self.sweep(**fields)
        self.page.evaluate("() => { FDIP.openResults(); document.querySelector('#attemptGraph').scrollIntoView({ block: 'center' }); }")
        self.page.wait_for_selector("#attemptGraph [data-attempt]")
        self.page.wait_for_function("at => !/Auditing/.test(document.querySelector(at).innerText)", arg=self.SUMMARY)      # the audit writes its line when it is done

    def test_point_click_and_back(self):
        page = self.page
        self.results(solveModeSelect="fill", innerRNum="20")
        table = page.evaluate("() => FDIP.getAttempts()")
        winner = page.inner_text(self.SUMMARY)
        x, y = page.evaluate(self.AT, 2)
        page.mouse.move(x, y)
        tip = page.inner_text("#attemptTip")
        self.assertIn("Attempt #2, by the formula", tip)
        self.assertIn("%d units" % table[1]["units"], tip)
        self.assertIn("%.2f%% covered" % (table[1]["covered"] * 100), tip)
        self.assertGreater(page.evaluate("() => { const c = document.querySelector('#attemptTip canvas'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; return new Set(d).size; }"), 20, "a small picture of it")
        page.mouse.click(x, y)
        for was, now in zip((x, y), page.evaluate(self.AT, 2)):
            self.assertAlmostEqual(was, now, delta=1, msg="the point stays under the pointer")
        self.assertIn("Attempt #2", page.inner_text("#resultsTitle"))
        text = page.inner_text(self.SUMMARY)
        self.assertIn("%d units" % table[1]["units"], text)
        self.assertRegex(text, r"Attempt: #2 of 6, offset 0\.18\. The winner is #4")
        self.assertEqual(page.evaluate("() => FDIP.getShown().units.length"), table[1]["count"])
        self.assertIn("r(n)", page.inner_text('[data-place="results.formula"]'))
        self.assertIn("attempt #2", page.inner_text('[data-place="results.exports"]'))
        self.assertEqual(page.evaluate("() => FDIP.kernel.getLastBlueprint().winner.attemptIndex"), 4, "the run is what it was")
        self.assertEqual(page.evaluate("() => [FDIP.getLeader().id, FDIP.showAttempt(77), FDIP.getShown().id]"), [4, False, 2])
        page.click("#shownAttempt button >> nth=1")
        self.assertIn("Attempt #3", page.inner_text("#resultsTitle"))
        page.click("#backToWinner")
        self.assertEqual(page.inner_text(self.SUMMARY), winner)
        self.assertEqual(page.inner_text("#resultsTitle"), "Results")
        self.assertTrue(page.evaluate("() => document.getElementById('shownAttempt').hidden"))
        page.evaluate("() => { FDIP.showAttempt(1); FDIP.closePluginModal(); }")
        page.wait_for_timeout(200)
        page.evaluate("() => FDIP.openResults()")
        self.assertEqual(page.inner_text("#resultsTitle"), "Results", "the next look starts at the winner")
        self.assertEqual(self.errors, [])

    def test_axes_large_view_keys_and_table(self):
        page = self.page
        self.results(solveModeSelect="fit", targetNNum="12", innerRNum="16")
        self.assertEqual(page.evaluate("() => [graphX.value, graphY.value]"), ["size", "units"], "sizes across, and how many each one held")
        self.assertIn("Asked for: 12", page.inner_html("#attemptGraph"))
        page.select_option("#graphY", "covered")
        page.select_option("#graphX", "index")
        self.assertIn("Equal circles without end: 90.69%", page.inner_html("#attemptGraph"))
        page.click('[data-wide="graph"]')
        page.wait_for_timeout(200)
        wide = page.evaluate("() => [attemptGraph.clientWidth, attemptGraph.clientHeight, document.querySelector('#resultPicture').clientWidth, document.querySelector('[data-panel=\"replay\"]').offsetParent]")
        self.assertGreater(wide[0], 500)
        self.assertGreater(wide[1], 290)
        self.assertGreater(wide[2], 200, "the layout stands beside it")
        self.assertIsNone(wide[3])
        page.evaluate("() => document.querySelector('#attemptGraph [tabindex=\"0\"]').focus()")
        at = page.evaluate("() => +document.activeElement.dataset.attempt")
        page.keyboard.press("ArrowLeft")
        self.assertEqual(page.evaluate("() => +document.activeElement.dataset.attempt"), at - 1)
        self.assertIn("Attempt #%d" % (at - 1), page.inner_text("#attemptTip"))
        page.keyboard.press("Enter")
        self.assertIn("Attempt #%d" % (at - 1), page.inner_text("#resultsTitle"))
        size = page.evaluate("() => FDIP.getAttempts()[FDIP.getShown().id - 1].size")
        self.assertAlmostEqual(page.evaluate("() => FDIP.getShown().outline.R"), size, places=9, msg="drawn in the size of that attempt")
        page.click("#graphTable summary")
        page.wait_for_selector("#graphTable tr")
        self.assertEqual(page.evaluate("() => document.querySelectorAll('#graphTable tr').length - 1"), page.evaluate("() => FDIP.getAttempts().length"))
        page.evaluate("() => FDIP.closePluginModal()")
        page.wait_for_timeout(200)
        page.evaluate("() => FDIP.openResults('graph')")
        self.assertEqual(page.evaluate("() => [document.getElementById('resultsWindow').dataset.view, graphX.value, graphY.value]"), ["graph", "index", "covered"], "the axes are remembered")
        self.assertEqual(self.errors, [])

    def test_runs_that_cannot_show_everything(self):
        page = self.page
        self.results(solveModeSelect="fill", innerRNum="22")
        slim = page.evaluate("() => FDIP.kernel.exportBlueprint(FDIP.kernel.getLastBlueprint(), { attempts: 'winner' })")
        page.evaluate("() => FDIP.closePluginModal()")
        page.set_input_files("#openRunFile", {"name": "slim.json", "mimeType": "application/json", "buffer": slim.encode()})
        page.wait_for_function("() => /Opened slim/.test(document.getElementById('statusBanner').textContent)", timeout=60000)
        page.evaluate("() => { FDIP.openResults(); document.querySelector('#attemptGraph').scrollIntoView({ block: 'center' }); }")
        win = json.loads(slim)["winner"]["attemptIndex"]
        other = 1 if win != 1 else 2
        x, y = page.evaluate(self.AT, other) if page.evaluate("i => !!document.querySelector('#attemptGraph [data-attempt=\"' + i + '\"]')", other) else (0, 0)
        if x == 0:                                       # units are not known without the steps, so the covered share is on show
            page.select_option("#graphY", "covered")
            x, y = page.evaluate(self.AT, other)
        page.mouse.move(x, y)
        self.assertIn("only the winner's steps", page.inner_text("#attemptTip"))
        page.mouse.click(x, y)
        self.assertEqual(page.inner_text("#resultsTitle"), "Results")
        page.evaluate("() => FDIP.closePluginModal()")
        self.results(solveModeSelect="fill", placementMode="rows", innerRNum="20", maxAttemptsNum="3")
        self.assertIn("All 3 attempts came out equally good", page.inner_text('[data-place="results.graph"]'))
        page.evaluate("() => FDIP.closePluginModal()")
        self.results(maxAttemptsNum="1")
        self.assertEqual(page.evaluate("() => [document.querySelectorAll('#attemptGraph [data-attempt]').length, !!document.getElementById('graphX')]"), [1, False])
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in AttemptGraphTest.__dict__]:
    setattr(AttemptGraphTest, _name, None)


if __name__ == "__main__":
    unittest.main()
