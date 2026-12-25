# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The event log tells the whole story of a run, at every level, and the replay check holds it to that story."""
import unittest

from tests._kernel_test_util import has_node, run_node_script
from tests import test_saved_runs

SETUP = r'''
const legacy = o => Object.assign({ R: 80, r0: 8, mode: "tangent", bounded: true, topSeedCheck: true, stepDown: true,
  rExpr: "r_step * sqrt(n + offset)", tExpr: "n * tau / (phi ** 2) + offset * tau", rStep: 16, offset: 0 }, o || {});
const LEVELS = ["minimal", "standard", "verbose"];
const run = (level, cfg, more) => K.runPipeline(Object.assign({ solverMode: "manual", stack: "legacy", container: K.containerFor("circle", 80, null), eventLevel: level,
  config: Object.assign({ targetN: 30, maxSteps: 300, totalAttempts: 2, legacy: legacy() }, cfg || {}) }, more || {})).result.then(r => r.blueprint);
const types = bp => { const t = {}; bp.eventLog.events.forEach(e => { t[e.type] = (t[e.type] || 0) + 1; }); return t; };
const notes = bp => bp.eventLog.events.filter(e => e.type === "note");
const stack = adjust => ({ seed: ["legacy_seed"], propose: ["legacy_propose"], adjust, validate: ["legacy_breach"], finalize: [] });
const relog = bp => { const l = bp.eventLog, h = { schemaVersion: 1, recipeHash: l.recipeHash, level: l.level, complete: l.complete, events: l.events };
  if (l.attempts) h.attempts = l.attempts; bp.hashes.eventLog = K.hashCanonical(h); return bp; };
const copy = bp => JSON.parse(K.exportBlueprint(bp));
const pull = (id, weight) => K.registerConstraintTerm({ id, apiVersion: 1, kind: "soft", weight, optIn: true,
  unitEnergy: u => 0.5 * (u.coords[0] ** 2 + u.coords[1] ** 2), unitGradient: u => [u.coords[0], u.coords[1]] });
'''


def node(body):
    run_node_script(SETUP + "(async () => {" + body + "})().catch(e => { console.error(e); process.exit(1); });")


@unittest.skipUnless(has_node(), "Node.js not installed")
class EventLogTest(unittest.TestCase):
    def test_the_log_starts_ends_and_names_the_winner_at_every_level(self):
        node(r'''
          for (const level of LEVELS) for (const mode of ["manual", "fill", "fit"]) {
            const bp = await run(level, {}, { solverMode: mode }), ev = bp.eventLog.events, last = ev[ev.length - 1], win = ev[ev.length - 2];
            assert.deepStrictEqual([ev[0].type, ev[0].attempt, ev[0].step, last.type, last.data.status], ["run.start", null, null, "run.end", bp.status]);
            assert.deepStrictEqual([win.type, win.data], ["select.winner", { attemptIndex: bp.winner.attemptIndex, key: bp.winner.key }]);
            assert.ok(ev.every((e, i) => e.seq === i));
            const end = ev.find(e => e.type === "attempt.end"); assert.deepStrictEqual(end.data.metrics, bp.attempts[0].metrics);
            for (const which of ["all", "winner"]) assert.strictEqual(K.verifyBlueprint(JSON.parse(K.exportBlueprint(bp, { attempts: which }))).ok, true, level + mode + which);
            const folded = K.foldEventLog(bp.eventLog);
            for (const a of bp.attempts) assert.strictEqual(folded.attempts.get(a.index).unitsHash, a.unitsHash);
          }
        ''')

    def test_levels_only_add_and_never_change_the_run(self):
        node(r'''
          const [a, b, c] = await Promise.all(LEVELS.map(l => run(l, { targetN: 200 })));
          assert.ok(types(b)["step.reject"] > 0); assert.strictEqual(types(a)["step.reject"], undefined);
          assert.strictEqual(a.hashes.result, b.hashes.result); assert.strictEqual(b.hashes.result, c.hashes.result);
          const down = JSON.parse(K.exportBlueprint(c, { level: "minimal" }));
          assert.strictEqual(K.canonicalJson(down.eventLog.events.map(e => [e.type, e.data.seq === undefined ? e.data : 0])), K.canonicalJson(a.eventLog.events.map(e => [e.type, e.data.seq === undefined ? e.data : 0])));
          assert.strictEqual(K.verifyBlueprint(down).ok, true);
        ''')

    def test_a_log_that_contradicts_the_run_fails(self):
        node(r'''
          const bp = await run("minimal"), at = type => b => b.eventLog.events.find(e => e.type === type).data;
          const cases = [["winner", b => { at("select.winner")(b).attemptIndex = 3 - bp.winner.attemptIndex; }], ["winner", b => { at("select.winner")(b).key = [1]; }],
            ["status", b => { at("run.end")(b).status = "infeasible"; }], ["attempts.status", b => { at("attempt.end")(b).status = "halted"; }],
            ["eventLog.attempt.end", b => { at("attempt.end")(b).unitsHash = "0"; }]];
          for (const [path, change] of cases) { const b = copy(bp); change(b); const v = K.verifyBlueprint(relog(b)); assert.deepStrictEqual([v.ok, v.firstMismatch.path], [false, path]); }
          const old = copy(bp); old.eventLog.events = old.eventLog.events.filter(e => !["run.start", "run.end", "select.winner"].includes(e.type));
          assert.strictEqual(K.verifyBlueprint(relog(old)).ok, true, "files from earlier versions do not hold these");
        ''')

    def test_notes_are_logged_and_a_bad_one_cannot_spoil_the_record(self):
        node(r'''
          const odd = [["FINE", { unit: 3, why: "close" }], ["NONE"], ["NAN", { v: NaN }], ["FN", { f: () => 1 }], ["LONE", { t: "\ud800" }], ["LONG", { t: "x".repeat(2e6) }]];
          K.registerStage("adjust", (view, ctx) => { odd.forEach(([c, d]) => ctx.log(c, d)); throw new Error("on purpose"); }, { id: "noisy", scope: "settle", order: 50 });
          const bp = await run("minimal", { totalAttempts: 1 }, { stack: stack(["legacy_circle_snap", "noisy"]) }), got = Object.fromEntries(notes(bp).map(e => [e.data.code, e.data.data]));
          assert.deepStrictEqual(got.FINE, { stage: "noisy", data: { unit: 3, why: "close" } }); assert.deepStrictEqual(got.NONE, { stage: "noisy" });
          for (const c of ["NAN", "FN", "LONE", "LONG"]) assert.deepStrictEqual(got[c], { stage: "noisy", unreadable: true }, c);
          assert.deepStrictEqual(got.HANDLER_ERROR, { stage: "noisy", message: "on purpose" });
          const back = K.importBlueprint(K.exportBlueprint(bp)); assert.strictEqual(back.ok, true, JSON.stringify(back.error));
          assert.strictEqual(K.verifyBlueprint(back.blueprint).ok, true);
          assert.deepStrictEqual(K.foldEventLog(bp.eventLog).notes.map(x => x.code), notes(bp).map(e => e.data.code));
        ''')

    def test_energy_settle_logs_its_iterations_only_at_the_verbose_level(self):
        node(r'''
          pull("pull", 0.5); const cfg = { totalAttempts: 1, legacy: legacy({ stepDown: false }), settle: { mode: "energy", termIds: ["pull"], maxIter: 35 } }, more = { stack: stack(["energy_settle"]) };
          const quiet = await run("standard", cfg, more), full = await run("verbose", cfg, more), it = full.eventLog.events.filter(e => e.type === "settle.iter");
          assert.strictEqual(types(quiet)["settle.iter"], undefined); assert.strictEqual(quiet.hashes.result, full.hashes.result);
          assert.deepStrictEqual(it.map(e => e.data.iter), [0, 10, 20, 30, 34]);
          assert.ok(it.every(e => e.data.energy > 0 && e.data.maxGrad > 0)); assert.ok(it[4].data.energy < it[0].data.energy);
          // The pull leaves units overlapping, which the full check reports, so replay the log on its own.
          assert.strictEqual(K.foldEventLog(full.eventLog).attempts.get(1).unitsHash, full.attempts[0].unitsHash);
        ''')

    def test_a_broken_energy_term_is_switched_off_and_the_others_carry_on(self):
        node(r'''
          pull("good", 0.5); let calls = 0;
          K.registerConstraintTerm({ id: "bad", apiVersion: 1, kind: "soft", weight: 1, optIn: true, unitEnergy: () => 0, unitGradient: u => (calls++ < 1 ? [0, 0] : [NaN, 0]) });
          const go = ids => run("minimal", { totalAttempts: 1, legacy: legacy({ stepDown: false }), settle: { mode: "energy", termIds: ids, maxIter: 20 } }, { stack: stack(["energy_settle"]) });
          const alone = await go(["good"]), both = await go(["bad", "good"]), still = await go(["none"]);
          assert.strictEqual(both.attempts[0].unitsHash, alone.attempts[0].unitsHash); assert.notStrictEqual(alone.attempts[0].unitsHash, still.attempts[0].unitsHash);
          assert.deepStrictEqual(notes(both).filter(e => e.data.code === "TERM_DISABLED").map(e => e.data.data), [{ stage: "energy_settle", data: { term: "bad", iter: 0 } }]);
          assert.strictEqual(notes(alone).filter(e => e.data.code === "TERM_DISABLED").length, 0);
        ''')


class OpenedRunNotesTest(test_saved_runs.SavedRunPageTest):
    def test_an_opened_run_shows_its_known_remarks_only(self):
        page = self.page
        page.evaluate("""() => FDIP.registerStage("adjust", (view, ctx) => { ctx.log("UNSETTLED", { unit: 1 }); ctx.log("<b>made up</b>"); return { schemaVersion: 1, ops: [] }; },
          { id: "talker", scope: "settle", order: 10 })""")
        self.sweep(targetNNum=12, maxAttemptsNum=2, innerRNum=20)
        name, data = self.save()
        page.reload()
        page.wait_for_selector('#pluginToolbar [data-fdip-label="Tolerance & Clumping"]', state="attached")
        self.give(name, data)
        self.wait("replayed and checked")
        self.assertEqual(page.evaluate("techNotes.map(n => n.code)"), ["UNSETTLED"])
        self.assertFalse(page.locator("#techNoteBar").is_visible())
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(test_saved_runs.SavedRunPageTest) if n.startswith("test_")]:
    setattr(OpenedRunNotesTest, _name, None)


if __name__ == "__main__":
    unittest.main()
