# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The QUBO export follows contract 9.3: an outside solver reads it unchanged, and its best answer is the right layout."""
import json
import unittest

from experiments.qubo_ref import qubo_ref
from tests._kernel_test_util import has_node, run_node_script

SETUP = r'''
const box = R => K.containerFor("circle", R, null), at = (x, y, r, group) => Object.assign({ coords: [x, y], shape: "disk", params: { r: r || 10 } }, group === undefined ? {} : { group });
const code = f => { try { f(); return "none"; } catch (e) { return e.code; } };
// Small repeatable random problems, and the right answer by trying every choice against the real rules.
const problem = seed => { const r = K.makeRng(seed, 1, 1, "qubo"), n = 6 + Math.floor(r() * 5);
  return Array.from({ length: n }, () => at(r() * 60 - 30, r() * 60 - 30, 6 + r() * 6)); };
K.registerConstraintTerm({ id: "near", apiVersion: 1, kind: "soft", weight: 3, optIn: true, range: 12, pairEnergy: (a, b) => -40 / (1 + Math.hypot(a.coords[0] - b.coords[0], a.coords[1] - b.coords[1])) });
const right = req => { const g = K.getGeometry("default_circle_geometry"), us = req.candidates.map((c, id) => Object.assign({ id }, c)), t = req.tolerance || 0, card = req.cardinality; let best = null;
  for (let m = 0; m < 1 << us.length; m++) {
    const pick = us.filter((u, i) => m >> i & 1); let ok = pick.every(u => g.isContained(u, req.container)), e = 0;
    for (let i = 0; ok && i < pick.length; i++) for (let j = 0; j < i; j++) { const c = g.clearance(pick[j], pick[i]); if (!g.isSeparated(pick[j], pick[i], t)) ok = false; else if (req.termIds.includes("near") && c <= 12) e += 3 * -40 / (1 + c + pick[i].params.r + pick[j].params.r); }
    if (!ok || (card && pick.length > card.target)) continue;
    pick.forEach(u => { e -= g.measure(u); }); const miss = card && card.mode === "exact" ? card.target - pick.length : 0;
    if (!best || miss < best.miss || (miss === best.miss && e < best.e - 1e-9)) best = { miss, e, set: pick.map(u => u.id) };
  } return best; };
'''


def node(body, payload=None):
    return run_node_script(SETUP + body, payload)


@unittest.skipUnless(has_node(), "Node.js not installed")
class QuboContractTest(unittest.TestCase):
    CASES = 'const cases = []; for (let s = 1; s <= 8; s++) for (const cardinality of [null, { mode: "max", target: 2 }, { target: 3 }, { mode: "exact", target: 3 }, { mode: "exact", target: 6 }]) '\
            'cases.push({ candidates: problem(s), container: box(34), tolerance: s % 3 - 1, termIds: s % 2 ? ["near"] : [], cardinality });'

    def test_the_reference_solver_finds_the_right_layout(self):
        problems = json.loads(node(self.CASES + "console.log(JSON.stringify(cases.map(c => K.compileQUBO(c))));"))
        self.assertEqual(len(problems), 40)
        answers = []
        for p in problems:
            answer = qubo_ref.solve(p, "exact")
            answer["samples"] = answer["samples"][:3]
            answers.append(answer)
        node(self.CASES + r'''
          let missed = 0;
          cases.forEach((c, k) => {
            const p = K.compileQUBO(c), out = K.scoreQuboSamples(PAYLOAD[k], p), want = right(c), top = out.samples.find(s => s.sampleIndex === 0);
            assert.strictEqual(out.problemMatches, true); assert.ok(out.samples.every(s => s.energyMatches === true));
            assert.deepStrictEqual(top.candidates, want.set, "case " + k);
            assert.deepStrictEqual(top.conflicts.filter(x => x.kind !== "COUNT"), []); assert.strictEqual(p.penalties.enough, true);
            assert.strictEqual(top.count.reached, want.miss === 0); if (want.miss) { missed++; assert.strictEqual(top.feasible, false); }
          });
          assert.ok(missed > 3, "some exact counts cannot be met: " + missed);
        ''', answers)

    def test_shape_order_and_numbers(self):
        node(r'''
          const cands = Array.from({ length: 24 }, (_, i) => at((i % 6) * 9 - 22, Math.floor(i / 6) * 9 - 14, 5)), p = K.compileQUBO({ candidates: cands, container: box(60), termIds: [], cardinality: { target: 5 } }), q = p.quadratic;
          for (let k = 1; k < q.rows.length; k++) assert.ok(q.rows[k - 1] < q.rows[k] || (q.rows[k - 1] === q.rows[k] && q.cols[k - 1] < q.cols[k]), "sorted as numbers");
          assert.ok(q.rows.every((r, k) => r < q.cols[k])); assert.strictEqual(p.stats.nnz, q.values.length); assert.strictEqual(p.stats.slack, 3);
          assert.deepStrictEqual(p.variables.slice(-3).map(v => [v.group, v.candidateIndex]), [["slack", 24], ["slack", 25], ["slack", 26]]);
          assert.strictEqual(K.compileQUBO({ candidates: cands, container: box(60), termIds: [], cardinality: { target: 24 } }).stats.slack, 0, "a count that cannot be passed needs no helpers");
          const text = JSON.stringify(p), back = JSON.parse(text); assert.strictEqual(K.canonicalJson(back), K.canonicalJson(p)); assert.strictEqual(K.decodeQUBO(back, "0".repeat(27)).count.placed, 0);
          assert.strictEqual(p.hashes.problem, K.compileQUBO({ candidates: cands, container: box(60), termIds: [], cardinality: { mode: "max", target: 5 } }).hashes.problem);
        ''')

    def test_refusals_say_why(self):
        node(r'''
          const two = [at(0, 0), at(30, 0)], go = o => () => K.compileQUBO(Object.assign({ candidates: two, termIds: [] }, o)), term = (id, more) => K.registerConstraintTerm(Object.assign({ id, apiVersion: 1, kind: "soft", weight: 1, optIn: true }, more));
          term("whole", { globalEnergy: () => 0 }); term("endless", { pairEnergy: () => 1 }); term("nan", { unitEnergy: () => NaN }); term("nanpair", { range: 50, pairEnergy: () => Infinity });
          assert.strictEqual(code(go({ termIds: ["whole"] })), "NOT_QUADRATIC"); assert.strictEqual(code(go({ termIds: ["endless"] })), "MISSING_RANGE");
          assert.strictEqual(code(go({ termIds: ["nan"] })), "NON_FINITE"); assert.strictEqual(code(go({ termIds: ["nanpair"] })), "NON_FINITE"); assert.strictEqual(code(go({ reward: 1e308 * 10 })), "BAD_QUBO");
          for (const o of [{ candidates: 5 }, { candidates: [{}] }, { termIds: ["gone"] }, { cardinality: { target: 0 } }, { cardinality: { mode: "about", target: 2 } }, { penalty: { factor: 1 } }, { penalty: { values: { hard: -1 } } }, { tolerance: NaN }]) assert.strictEqual(code(go(o)), "BAD_QUBO", JSON.stringify(o));
          assert.strictEqual(code(() => K.compileQUBO({}, two)), "BAD_QUBO", "the old two-argument form is refused, not misread");
          const p = go({})(); assert.strictEqual(code(() => K.decodeQUBO(p, [1])), "BAD_QUBO"); assert.strictEqual(code(() => K.decodeQUBO(p, [1, 2])), "BAD_QUBO"); assert.strictEqual(code(() => K.decodeQUBO({}, [1, 1])), "BAD_QUBO");
        ''')

    def test_large_problems_ask_first_and_a_callers_limit_is_final(self):
        node(r'''
          const many = Array.from({ length: 625 }, (_, i) => at((i % 25) * 8 - 96, Math.floor(i / 25) * 8 - 96, 5)), req = { candidates: many, container: box(200), termIds: [] };
          let e; try { K.compileQUBO(req); } catch (x) { e = x; }
          assert.deepStrictEqual([e.code, e.data.canConfirm, e.data.variables], ["TOO_LARGE", true, 625]); assert.ok(e.data.entries > 1000 && e.data.entries < 625 * 624 / 2 && e.data.bytes > 0); assert.match(e.message, /confirmLarge/);
          const p = K.compileQUBO(Object.assign({ confirmLarge: true }, req)); assert.strictEqual(p.stats.n, 625); assert.ok(p.stats.nnz <= e.data.entries); assert.ok(p.stats.density < 0.05);
          try { K.compileQUBO(Object.assign({ confirmLarge: true, limits: { maxQuboVars: 600 } }, req)); assert.fail(); } catch (x) { assert.deepStrictEqual([x.code, x.data.canConfirm], ["TOO_LARGE", false]); }
          assert.strictEqual(code(() => K.compileQUBO({ candidates: many.slice(0, 50), container: box(200), termIds: [], cardinality: { target: 3 }, limits: { maxEntries: 100 } })), "TOO_LARGE");
        ''')

    def test_a_count_that_does_not_fit_and_a_weak_penalty(self):
        node(r'''
          const same = { candidates: [at(0, 0), at(2, 0)], container: box(40), termIds: [], cardinality: { mode: "exact", target: 2 } }, best = p => ["00", "01", "10", "11"].map(b => [K.decodeQUBO(p, b).energy, b]).sort((a, b) => a[0] - b[0])[0][1];
          const p = K.compileQUBO(same), one = K.decodeQUBO(p, best(p));
          assert.deepStrictEqual([one.count, one.feasible, one.conflicts], [{ placed: 1, target: 2, mode: "exact", reached: false }, false, [{ kind: "COUNT", selected: 1, target: 2, mode: "exact" }]]);
          const weak = K.compileQUBO(Object.assign({ penalty: { values: { hard: 1 } } }, same)); assert.deepStrictEqual([weak.penalties.enough, weak.penalties.auto, best(weak)], [false, false, "11"]);
          const both = K.decodeQUBO(weak, "11"); assert.deepStrictEqual([both.feasible, both.eta, both.conflicts[0].kind], [false, null, "OVERLAP"]);
          const fixed = K.decodeQUBO(weak, "11", { repair: true }); assert.deepStrictEqual([fixed.repaired, fixed.candidates, fixed.count.reached], [true, [0], false]);
        ''')

    def test_groups_fixed_units_removed_candidates_and_the_patch(self):
        node(r'''
          const req = { candidates: [at(-20, 0, 8, "a"), at(20, 0, 9, "a"), at(0, 25, 7), at(100, 0), at(1, 1)], fixed: [at(0, 0)], container: box(45), termIds: [], cardinality: null }, p = K.compileQUBO(req);
          assert.deepStrictEqual(p.stats.removed, [{ candidateIndex: 3, reason: "OUTSIDE_CONTAINER" }, { candidateIndex: 4, reason: "FIXED_UNIT" }]);
          assert.deepStrictEqual(p.variables.map(v => [v.candidateIndex, v.group]), [[0, "a"], [1, "a"], [2, null]]);
          assert.deepStrictEqual(K.decodeQUBO(p, "111").conflicts, [{ kind: "GROUP", candidates: [0, 1] }]); assert.deepStrictEqual(K.decodeQUBO(p, "111", { repair: true }).candidates, [1, 2]);
          const good = K.decodeQUBO(p, "011"), g = K.getGeometry("default_circle_geometry"), state = new K.RunState(g, K.limits), ov = new K.Overlay(state);
          assert.strictEqual(ov.apply(good.patch, "qubo").ok, true); ov.commit(); assert.deepStrictEqual(state.units().map(u => u.coords), [[20, 0], [0, 25]]);
          const lied = K.scoreQuboSamples({ problemHash: "no", samples: [{ bits: "111", energy: -9999 }, { bits: "011", energy: good.energy }] }, p);
          assert.deepStrictEqual([lied.problemMatches, lied.best.sampleIndex, lied.samples.map(s => s.energyMatches)], [false, 1, [true, false]]);
          const made = K.compileQUBO({ discretizer: c => [at(0, 0), at(c.container.params.R, 0)], container: box(45), termIds: [] }); assert.strictEqual(made.stats.removed.length, 1);
        ''')


if __name__ == "__main__":
    unittest.main()
