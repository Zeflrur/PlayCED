# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Offline standard-library reference solver for the frozen PlayCED QUBO wire shape."""
import argparse
import heapq
import json
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import canonical  # noqa: E402


# DECISION: exact mode returns at most this many of the lowest-energy states.
EXACT_MAX_SAMPLES = 1000


class QuboError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def _bad(message):
    raise QuboError("BAD_QUBO", message)


def validate_problem(problem):
    if not isinstance(problem, dict):
        _bad("problem must be an object")
    if type(problem.get("schemaVersion")) is not int or problem.get("schemaVersion") != 1:
        _bad("schemaVersion must be 1")
    variables, linear = problem.get("variables"), problem.get("linear")
    quad, offset = problem.get("quadratic"), problem.get("offset")
    if not isinstance(variables, list) or not isinstance(linear, list) or len(linear) != len(variables):
        _bad("variables and linear must be arrays of equal length")
    n = len(variables)
    for i, variable in enumerate(variables):
        if not isinstance(variable, dict) or type(variable.get("index")) is not int or variable["index"] != i:
            _bad("variables must contain indexed variable objects in order")
        if type(variable.get("candidateIndex")) is not int or variable["candidateIndex"] < 0:
            _bad("each variable needs a non-negative candidateIndex")
        if "group" not in variable:
            _bad("each variable needs a group field (or null)")
    if not isinstance(quad, dict):
        _bad("quadratic must be an object")
    rows, cols, values = quad.get("rows"), quad.get("cols"), quad.get("values")
    if not all(isinstance(a, list) for a in (rows, cols, values)) or not (len(rows) == len(cols) == len(values)):
        _bad("quadratic COO arrays must have equal lengths")

    def number(v):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            _bad("coefficients must be numbers")
        try:
            v = float(v)
        except OverflowError:
            raise QuboError("NON_FINITE", "a coefficient is too large") from None
        if not math.isfinite(v):
            raise QuboError("NON_FINITE", "NaN and Infinity are forbidden")
        return v

    lin = [number(v) for v in linear]
    off = number(offset)
    edges, previous = [], None
    for row, col, value in zip(rows, cols, values):
        if isinstance(row, bool) or isinstance(col, bool) or not isinstance(row, int) or not isinstance(col, int):
            _bad("COO indices must be integers")
        if row < 0 or col < row or col >= n:
            _bad("quadratic entries must be in-range upper-triangular COO")
        key = (row, col)
        if previous is not None and key <= previous:
            _bad("quadratic COO entries must be strictly sorted")
        previous = key
        edges.append((row, col, number(value)))
    # No energy can be larger than all sizes together, so when this is a number, every answer is one.
    if not math.isfinite(abs(off) + sum(map(abs, lin)) + sum(abs(v) for _, _, v in edges)):
        raise QuboError("NON_FINITE", "the coefficients are too large to be added up")
    return n, lin, edges, off


def energy(bits, linear, edges, offset):
    total = offset + sum(a * b for a, b in zip(linear, bits))
    return total + sum(v * bits[i] * bits[j] for i, j, v in edges)


def exact_solve(n, linear, edges, offset):
    if n > 24:
        _bad("exact method supports at most 24 variables")
    neighbours = [[] for _ in range(n)]
    diagonal = [0.0] * n
    for i, j, value in edges:
        if i == j:
            diagonal[i] += value
        else:
            neighbours[i].append((j, value))
            neighbours[j].append((i, value))
    bits = [0] * n
    fields = [linear[i] + diagonal[i] for i in range(n)]
    current = offset
    # The running energy only screens states. Kept ones are recomputed directly,
    # so rounding drift cannot misorder ties. The tolerance bounds that drift.
    tolerance = 1e-8 * (1.0 + abs(offset) + sum(map(abs, linear)) + sum(abs(v) for _, _, v in edges))
    heap = []   # max-heap of the best states: (-energy, -state read as a binary number)
    limit = float("inf")
    for index in range(1 << n):
        if index:
            bit = (index & -index).bit_length() - 1  # Gray-code flip position
            old = bits[bit]
            change = 1 - 2 * old
            current += change * fields[bit]
            bits[bit] = 1 - old
            for other, value in neighbours[bit]:
                fields[other] += change * value
        if current > limit:
            continue
        order = 0
        for b in bits:
            order = order * 2 + b
        item = (-energy(bits, linear, edges, offset), -order)
        if len(heap) < EXACT_MAX_SAMPLES:
            heapq.heappush(heap, item)
        else:
            heapq.heappushpop(heap, item)
        if len(heap) == EXACT_MAX_SAMPLES:
            limit = -heap[0][0] + tolerance
    return [{"bits": format(-order, "0%db" % n) if n else "", "energy": -e, "occurrences": 1}
            for e, order in sorted(heap, reverse=True)]


def anneal_solve(n, linear, edges, offset, shots, seed):
    rng = random.Random(seed)
    adjacency = [[] for _ in range(n)]
    pair = [{} for _ in range(n)]
    diagonal = [0.0] * n
    for i, j, value in edges:
        if i == j:
            diagonal[i] += value
        else:
            adjacency[i].append((j, value))
            adjacency[j].append((i, value))
            pair[i][j] = pair[j][i] = value
    sizes = [abs(x) for x in linear + [v for _, _, v in edges] if x]
    scale = max(sizes + [1.0])
    # It cools until the smallest coefficient counts too. With penalties far above the rest this takes a longer way, so it gets more steps for it.
    start_temp, end_temp = scale, min(1e-4 * scale, max(0.05 * min(sizes + [scale]), 1e-12 * scale))
    steps = int(max(4000, 400 * n) * max(1.0, math.log10(start_temp / end_temp) / 4.0))
    counts = {}
    for _ in range(shots):
        bits = [rng.randrange(2) for _ in range(n)]
        fields = [linear[i] + diagonal[i] + sum(v * bits[j] for j, v in adjacency[i]) for i in range(n)]
        for step in range(steps):
            if not n:
                break
            i = rng.randrange(n)
            flips = [i]
            delta = (1 - 2 * bits[i]) * fields[i]
            if rng.random() < 0.5:
                j = rng.randrange(n)
                if bits[j] != bits[i]:   # swap: the two changes have opposite signs
                    flips = [i, j]
                    delta += (1 - 2 * bits[j]) * fields[j] - pair[i].get(j, 0.0)
            temp = start_temp * (end_temp / start_temp) ** (step / (steps - 1))
            if delta <= 0 or rng.random() < math.exp(-delta / temp):
                for k in flips:
                    change = 1 - 2 * bits[k]
                    bits[k] = 1 - bits[k]
                    for other, value in adjacency[k]:
                        fields[other] += change * value
        key = "".join(str(x) for x in bits)
        counts[key] = counts.get(key, 0) + 1
    result = [{"bits": key, "energy": energy([int(c) for c in key], linear, edges, offset),
               "occurrences": count} for key, count in counts.items()]
    return sorted(result, key=lambda item: (item["energy"], item["bits"]))


def solve(problem, method="exact", shots=1000, seed=0):
    n, linear, edges, offset = validate_problem(problem)
    if method not in ("exact", "sa"):
        raise QuboError("BAD_QUBO", "method must be exact or sa")
    if isinstance(shots, bool) or not isinstance(shots, int) or shots < 1:
        _bad("shots must be a positive integer")
    if isinstance(seed, bool) or not isinstance(seed, int):
        _bad("seed must be an integer")
    samples = exact_solve(n, linear, edges, offset) if method == "exact" else anneal_solve(n, linear, edges, offset, shots, seed)
    return {"schemaVersion": 1, "problemHash": canonical.sha256_canonical(problem), "samples": samples,
            "solver": {"name": "PlayCED QUBO reference", "kind": "exact" if method == "exact" else "simulated-annealing",
                       "backend": "python-stdlib", "shots": (1 << n) if method == "exact" else shots,
                       "seed": None if method == "exact" else seed},
            "timing": {}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("problem", help="JSON file containing a QUBOProblem")
    parser.add_argument("--method", choices=("exact", "sa"), default="exact")
    parser.add_argument("--shots", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)
    try:
        with open(args.problem, encoding="utf-8") as stream:
            problem = json.load(stream)
        result = solve(problem, args.method, args.shots, args.seed)
        print(canonical.canonical_json(result))
    except (OSError, json.JSONDecodeError, QuboError, canonical.CanonicalError) as exc:
        code = exc.code if isinstance(exc, (QuboError, canonical.CanonicalError)) else "BAD_QUBO"
        print(json.dumps({"error": code, "message": str(exc)}, sort_keys=True), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
