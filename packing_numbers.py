# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Reproduces the numbers of IDEAS 25.3 (the line, fillers, primes per lattice, stacking).

Uses only the Python standard library (principle 25). Run from the PlayCED repo folder:
    python3 packing_numbers.py
"""
import itertools
import json
import math
import os


def find100(obj):
    if isinstance(obj, list) and len(obj) == 100 and all(isinstance(x, (int, float)) for x in obj):
        return obj
    children = obj.values() if isinstance(obj, dict) else obj if isinstance(obj, list) else ()
    for value in children:
        found = find100(value)
        if found is not None:
            return found
    return None


def mean(vals):
    return sum(vals) / len(vals)


def variance(vals):
    m = mean(vals)
    return sum((v - m) ** 2 for v in vals) / len(vals)


def main():
    data_path = os.path.join("data", "circles_in_circle.json")
    with open(data_path, encoding="utf-8") as f:
        diam = find100(json.load(f))
    if diam is None:
        raise ValueError(f"Could not find a 100-number list in {data_path}")
    radii = [float(x) for x in diam]  # container diameter, circle diameter 1
    counts = list(range(1, 101))
    cov = [n / (r * r) for n, r in zip(counts, radii)]

    print("== the line (n >= 10)")
    xs = [1.0 / math.sqrt(n) for n in counts[9:]]
    ys = cov[9:]
    mx, my = mean(xs), mean(ys)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    intercept = my - slope * mx
    res = [y - (slope * x + intercept) for x, y in zip(xs, ys)]
    var_y = variance(ys)
    sst = sum((y - my) ** 2 for y in ys)
    print(f"cover = {intercept:.4f} - {-slope:.4f}/sqrt(n), R2 = {1 - variance(res) / var_y:.3f}")

    honeycomb = math.pi / math.sqrt(12)
    c_forced = sum((honeycomb - y) * x for x, y in zip(xs, ys)) / sum(x * x for x in xs)
    res_forced = [y - (honeycomb - c_forced * x) for x, y in zip(xs, ys)]
    sse_forced = sum(r * r for r in res_forced)
    print(
        f"forced to end at {honeycomb:.4f}: uncentered R2 = {1 - sse_forced / sst:.3f} "
        f"(centered = {1 - variance(res_forced) / var_y:.3f})"
    )

    gaps = sorted(
        (n - (intercept + slope / math.sqrt(n)) * r * r, n)
        for n, r in zip(counts[9:], radii[9:])
    )
    print("above the line, circles:", [(n, round(g, 2)) for g, n in gaps[-6:]])
    print("below:", [(n, round(g, 2)) for g, n in gaps[:4]])

    print("== fillers 1/10 across in a honeycomb gap (circle diameter 1)")
    centers = [(0.0, 0.0), (1.0, 0.0), (0.5, math.sqrt(3) / 2)]
    gx = mean([p[0] for p in centers])
    gy = mean([p[1] for p in centers])
    r_fill = 0.05
    mids = [
        ((centers[i][0] + centers[j][0]) / 2, (centers[i][1] + centers[j][1]) / 2)
        for i, j in ((0, 1), (1, 2), (2, 0))
    ]

    def fits(pt):
        return all(math.hypot(pt[0] - q[0], pt[1] - q[1]) >= 0.5 + r_fill - 1e-12 for q in centers)

    def unit(vec):
        length = math.hypot(vec[0], vec[1])
        return (vec[0] / length, vec[1] / length)

    u0 = unit((mids[0][0] - gx, mids[0][1] - gy))
    # Binary search for the furthest point along the median that still clears all three unit circles.
    lo, hi = 0.0, 0.15
    for _ in range(60):
        mid_t = (lo + hi) / 2
        if fits((gx + mid_t * u0[0], gy + mid_t * u0[1])):
            lo = mid_t
        else:
            hi = mid_t
    placed = []
    for mx_pt, my_pt in mids:
        ux, uy = unit((mx_pt - gx, my_pt - gy))
        placed.append((gx + lo * ux, gy + lo * uy))
    pair_dist = math.hypot(placed[0][0] - placed[1][0], placed[0][1] - placed[1][1])
    cover = (math.pi + 6 * math.pi * 0.01) / (2 * math.sqrt(3))
    print(f"three fillers {pair_dist:.4f} apart, need {2 * r_fill}; cover {cover:.4f}")

    print("== primes as squared distances, up to 200")
    primes = [p for p in range(2, 200) if all(p % q for q in range(2, int(p ** 0.5) + 1))]

    def reach(dim, form, keep=lambda v: True):
        return {form(v) for v in itertools.product(range(-15, 16), repeat=dim) if keep(v)}

    lattices = (
        ("square 2D", reach(2, lambda v: v[0] ** 2 + v[1] ** 2)),
        ("honeycomb 2D", reach(2, lambda v: v[0] ** 2 + v[0] * v[1] + v[1] ** 2)),
        ("cubic 3D", reach(3, lambda v: sum(a * a for a in v))),
        ("FCC 3D, d^2/2", reach(3, lambda v: sum(a * a for a in v) // 2, lambda v: sum(v) % 2 == 0)),
    )
    for name, seen in lattices:
        print(f"{name}: missing primes {[p for p in primes if p not in seen][:8]}")

    print("== stacking, balls 1 across")
    def ball_vol(dim):
        return (math.pi ** (dim / 2)) / math.gamma(dim / 2 + 1) * (0.5 ** dim)

    cell = 1.0
    for dim, spacing in ((1, 1.0), (2, math.sqrt(3) / 2), (3, math.sqrt(2 / 3))):
        cell *= spacing
        print(f"{dim}D spacing {spacing:.4f} filled {ball_vol(dim) / cell:.4f}")
    for name, spacing in (("4D shallow hollows", math.sqrt(5 / 8)), ("4D deep hollows, D4", 1 / math.sqrt(2))):
        print(f"{name}: spacing {spacing:.4f} filled {ball_vol(4) / (cell * spacing):.4f}")


if __name__ == "__main__":
    main()
