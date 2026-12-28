# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "experiments", "qubo_ref"))
import qubo_ref


def problem(n, linear=None, edges=None, offset=0):
    edges = edges or []
    return {"schemaVersion": 1, "variables": [{"index": i, "candidateIndex": i, "group": None} for i in range(n)],
            "linear": linear if linear is not None else [0] * n,
            "quadratic": {"rows": [x[0] for x in edges], "cols": [x[1] for x in edges],
                          "values": [x[2] for x in edges]}, "offset": offset}


class ExactTests(unittest.TestCase):
    def test_two_variable_antiferromagnet(self):
        p = problem(2, [-1, -1], [(0, 1, 2)])
        out = qubo_ref.solve(p)
        self.assertEqual([s["bits"] for s in out["samples"][:2]], ["01", "10"])
        self.assertEqual(out["samples"][0]["energy"], -1)

    def test_triangle_max_cut(self):
        p = problem(3, [-2, -2, -2], [(0, 1, 2), (0, 2, 2), (1, 2, 2)])
        out = qubo_ref.solve(p)
        self.assertEqual(out["samples"][0]["energy"], -2)
        self.assertEqual(sum(int(c) for c in out["samples"][0]["bits"]) in (1, 2), True)

    def test_one_hot_penalty(self):
        p = problem(3, [-1, -1, -1], [(0, 1, 2), (0, 2, 2), (1, 2, 2)], 1)
        out = qubo_ref.solve(p)
        self.assertEqual(out["samples"][0]["energy"], 0)
        self.assertEqual(sum(map(int, out["samples"][0]["bits"])), 1)

    def test_gray_code_energy_matches_direct_formula(self):
        p = problem(4, [1, -2, 0.5, 3], [(0, 0, 0.2), (0, 2, -0.4), (1, 3, 2)], -1)
        out = qubo_ref.solve(p)
        for sample in out["samples"]:
            bits = list(map(int, sample["bits"]))
            self.assertAlmostEqual(sample["energy"], qubo_ref.energy(bits, p["linear"],
                list(zip(p["quadratic"]["rows"], p["quadratic"]["cols"], p["quadratic"]["values"])), p["offset"]))

    def test_numbers_that_are_too_large_are_refused(self):
        for linear in ([10 ** 400], [1.7e308, 1.7e308], [float("inf")]):
            with self.assertRaises(qubo_ref.QuboError) as caught:
                qubo_ref.solve(problem(len(linear), linear))
            self.assertEqual(caught.exception.code, "NON_FINITE")

    def test_sa_still_looks_at_the_small_numbers_beside_a_huge_penalty(self):
        """Four groups, one choice in each. The penalty for a wrong number of choices is a billion, the difference between two choices about 1."""
        rng, n, big = random.Random(3), 12, 1e9
        edges = [(i, j, 2 * big if i // 3 == j // 3 else rng.uniform(-1, 1)) for i in range(n) for j in range(i + 1, n)]
        p = problem(n, [rng.uniform(0, 1) - big for _ in range(n)], edges, 4 * big)
        best, found = qubo_ref.solve(p)["samples"][0]["bits"], qubo_ref.solve(p, "sa", shots=20, seed=1)["samples"]
        self.assertGreater(sum(s["occurrences"] for s in found if s["bits"] == best), 5)

    def test_sa_reaches_optimum_on_twenty_seeded_16_variable_problems(self):
        for seed in range(20):
            rng = random.Random(seed)
            linear = [rng.uniform(-3, 3) for _ in range(16)]
            edges = [(i, j, rng.uniform(-0.15, 0.15)) for i in range(16) for j in range(i + 1, 16)
                     if rng.random() < 0.22]
            p = problem(16, linear, edges)
            exact = qubo_ref.solve(p, "exact")["samples"][0]["energy"]
            sa = qubo_ref.solve(p, "sa", shots=24, seed=seed)["samples"][0]["energy"]
            self.assertAlmostEqual(sa, exact, places=9, msg=f"seed {seed}")

    def test_sa_solves_cardinality_penalty_problems(self):
        for seed in range(10):
            rng = random.Random(1000 + seed)
            weight = [rng.random() for _ in range(16)]
            linear = [-w - 20 * 9 for w in weight]            # pick 5 of 16, penalty 20
            edges = [(i, j, 40 + rng.random() * 0.2) for i in range(16) for j in range(i + 1, 16)]
            p = problem(16, linear, edges, 500)
            exact = qubo_ref.solve(p)["samples"][0]["energy"]
            sa = qubo_ref.solve(p, "sa", shots=24, seed=seed)["samples"][0]["energy"]
            self.assertAlmostEqual(sa, exact, places=8, msg=f"seed {seed}")

    def test_exact_keeps_the_lowest_states_with_direct_energies_in_order(self):
        p = problem(12, [0.1 * (i % 3) for i in range(12)])
        out = qubo_ref.solve(p)
        states = [([int(c) for c in format(k, "012b")], format(k, "012b")) for k in range(4096)]
        want = sorted((qubo_ref.energy(b, p["linear"], [], 0), key) for b, key in states)[:1000]
        self.assertEqual([(s["energy"], s["bits"]) for s in out["samples"]], want)
        self.assertEqual(out["solver"]["shots"], 4096)
        self.assertIsNone(out["solver"]["seed"])


class ValidationAndCliTests(unittest.TestCase):
    def assert_code(self, p, code):
        with self.assertRaises(qubo_ref.QuboError) as caught:
            qubo_ref.solve(p)
        self.assertEqual(caught.exception.code, code)

    def test_non_finite_rejected(self):
        self.assert_code(problem(1, [float("nan")]), "NON_FINITE")
        self.assert_code(problem(1, [0], offset=float("inf")), "NON_FINITE")

    def test_lower_triangle_and_unsorted_rejected(self):
        self.assert_code(problem(2, edges=[(1, 0, 1)]), "BAD_QUBO")
        self.assert_code(problem(3, edges=[(1, 2, 1), (0, 2, 1)]), "BAD_QUBO")

    def test_bad_shapes_and_duplicate_entries_rejected(self):
        self.assert_code(problem(2, [0]), "BAD_QUBO")
        self.assert_code(problem(2, edges=[(0, 1, 1), (0, 1, 2)]), "BAD_QUBO")
        malformed = problem(1)
        malformed["variables"] = [{"index": 1, "candidateIndex": 0, "group": None}]
        self.assert_code(malformed, "BAD_QUBO")

    def test_same_seed_has_byte_identical_output(self):
        p = problem(5, [-1, 2, -3, 1, -2], [(0, 1, 1), (1, 4, -0.5), (2, 3, 2)])
        a = qubo_ref.canonical.canonical_json(qubo_ref.solve(p, "sa", 12, 91))
        b = qubo_ref.canonical.canonical_json(qubo_ref.solve(p, "sa", 12, 91))
        self.assertEqual(a, b)

    def test_cli_emits_contract_shape(self):
        p = problem(2, [-1, -1], [(0, 1, 2)])
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False) as f:
            json.dump(p, f)
            path = f.name
        try:
            script = os.path.join(ROOT, "experiments", "qubo_ref", "qubo_ref.py")
            run = subprocess.run([sys.executable, script, path, "--method", "exact"], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            result = json.loads(run.stdout)
            self.assertEqual(set(result), {"schemaVersion", "problemHash", "samples", "solver", "timing"})
            self.assertEqual(result["solver"]["kind"], "exact")
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
