# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The search of IDEAS 25.3 "Fake primes".

Tests 11 circle measures x 9 prime measures x 7 shifts x 3 detrending methods x 2 correlations = 4,158.
Uses only the Python standard library (principle 25) and average-rank tie handling for Spearman correlation.

Run from the PlayCED repo folder:
    python3 fake_primes_hunt.py [--trials 200] [--seed 1]
"""
import argparse
import json
import math
import os
import random


def find100(obj):
    if isinstance(obj, list) and len(obj) == 100 and all(isinstance(x, (int, float)) for x in obj):
        return obj
    children = obj.values() if isinstance(obj, dict) else obj if isinstance(obj, list) else ()
    for value in children:
        found = find100(value)
        if found is not None:
            return found
    return None


def is_prime(k):
    return k > 1 and all(k % q for q in range(2, int(k ** 0.5) + 1))


def diff(xs):
    return [xs[i + 1] - xs[i] for i in range(len(xs) - 1)]


def circle_measures(radii):
    counts = list(range(1, 101))
    inv = [1.0 / r for r in radii]
    step_r = diff(radii)
    step_inv = diff(inv)
    return {
        "R": radii[1:],
        "d": inv[1:],
        "step R": step_r,
        "step d": [-x for x in step_inv],
        "rel step": [-step_inv[i] / inv[i] for i in range(99)],
        "cover": [counts[i] * inv[i] * inv[i] for i in range(1, 100)],
        "R/sqrt n": [radii[i] / math.sqrt(counts[i]) for i in range(1, 100)],
        "d*sqrt n": [inv[i] * math.sqrt(counts[i]) for i in range(1, 100)],
        "2nd diff R": [0.0] + diff(step_r),
        "log R": [math.log(r) for r in radii[1:]],
        "zero step": [1.0 if step_r[i] < 1e-9 else 0.0 for i in range(99)],
    }


def prime_measures(primes_raw):
    primes = [float(p) for p in primes_raw[:101]]
    prime_set = {int(p) for p in primes}
    gap = diff(primes)
    ms = list(range(2, 101))
    ind = [1.0 if k in prime_set else 0.0 for k in ms]
    pi_vals = [float(sum(1 for p in primes if p <= k)) for k in ms]
    return {
        "p_n": primes[1:100],
        "gap": gap[:99],
        "gap/ln p": [gap[i] / math.log(primes[i]) for i in range(99)],
        "rel gap": [gap[i] / primes[i] for i in range(99)],
        "n is prime": ind,
        "pi(n)": pi_vals,
        "pi(n)-n/ln n": [pi_vals[i] - ms[i] / math.log(ms[i]) for i in range(99)],
        "2nd diff p": [0.0] + diff(gap)[:98],
        "log p": [math.log(p) for p in primes[1:100]],
    }


def polyfit_deg2(xs, ys):
    """Solve 3x3 normal equations for a*x^2 + b*x + c using partial pivoting."""
    s = [sum(x ** p for x in xs) for p in range(5)]
    t = [sum((x ** p) * y for x, y in zip(xs, ys)) for p in range(3)]
    mat = [
        [s[4], s[3], s[2], t[2]],
        [s[3], s[2], s[1], t[1]],
        [s[2], s[1], s[0], t[0]],
    ]
    for i in range(3):
        piv = max(range(i, 3), key=lambda r: abs(mat[r][i]))
        mat[i], mat[piv] = mat[piv], mat[i]
        scale = mat[i][i]
        mat[i] = [v / scale for v in mat[i]]
        for r in range(3):
            if r != i:
                fac = mat[r][i]
                mat[r] = [mat[r][c] - fac * mat[i][c] for c in range(4)]
    return mat[0][3], mat[1][3], mat[2][3]


def detrend(series, how):
    if how == "raw":
        return series
    if how == "fit":
        xs = [math.log(i + 2) for i in range(len(series))]
        a, b, c = polyfit_deg2(xs, series)
        return [y - (a * x * x + b * x + c) for x, y in zip(xs, series)]
    w = int(how)
    span = 2 * w + 1
    out = []
    for i in range(w, len(series) - w):
        avg = sum(series[i - w : i + w + 1]) / span
        out.append(series[i] - avg)
    return out


def pearson(a, b):
    n = len(a)
    ma = sum(a) / n
    mb = sum(b) / n
    da = [x - ma for x in a]
    db = [y - mb for y in b]
    sa = sum(x * x for x in da)
    sb = sum(y * y for y in db)
    if math.sqrt(sa / n) < 1e-12 or math.sqrt(sb / n) < 1e-12:
        return 0.0
    return sum(x * y for x, y in zip(da, db)) / math.sqrt(sa * sb)


def average_ranks(values):
    """Assign average ranks (1-based) so tied values share the same rank."""
    order = sorted(enumerate(values), key=lambda kv: kv[1])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i + 1
        while j < len(order) and order[j][1] == order[i][1]:
            j += 1
        avg_rank = (i + 1 + j) / 2.0
        for k in range(i, j):
            ranks[order[k][0]] = avg_rank
        i = j
    return ranks


def shift_pair(a, b, lag):
    if lag > 0:
        return a[lag:], b[:-lag]
    if lag < 0:
        return a[:lag], b[-lag:]
    return a, b


def search_best(circles, pside, start=0, stop=99, keep_all=False):
    # Precompute circle detrends & ranks per (measure, how, lag) for speed.
    out = []
    for how in ("fit", "3", "6"):
        for lag in range(-3, 4):
            c_prep = {}
            for cn, cx in circles.items():
                ca, _ = shift_pair(cx[start:stop], cx[start:stop], lag)
                cd = detrend(ca, how)
                c_prep[cn] = (cd, average_ranks(cd))
            for pn, px in pside.items():
                _, pb = shift_pair(px[start:stop], px[start:stop], lag)
                pd = detrend(pb, how)
                pr = average_ranks(pd)
                for cn, (cd, cr) in c_prep.items():
                    for r, kind in ((pearson(cd, pd), "pearson"), (pearson(cr, pr), "rank")):
                        out.append((abs(r), r, cn, pn, how, lag, kind))
    out.sort(reverse=True)
    return out if keep_all else out[0]


def quantile(sorted_vals, q):
    pos = q * (len(sorted_vals) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - lo
    return sorted_vals[lo] * (1 - frac) + sorted_vals[hi] * frac


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=200, help="number of fake-prime runs (default: 200)")
    parser.add_argument("--seed", type=int, default=1, help="random seed (default: 1)")
    args = parser.parse_args()

    data_path = os.path.join("data", "circles_in_circle.json")
    with open(data_path, encoding="utf-8") as f:
        diam = find100(json.load(f))
    if diam is None:
        raise ValueError(f"Could not find a 100-number list in {data_path}")
    radii = [float(x) for x in diam]
    circles = circle_measures(radii)
    real_primes = [p for p in range(2, 800) if is_prime(p)][:101]
    real_side = prime_measures(real_primes)

    results = search_best(circles, real_side, keep_all=True)
    print("ways tried:", len(results))
    for item in results[:6]:
        print(round(item[1], 3), item[2:])

    # Held-out check: best on 1-50 tested on 51-100.
    first = search_best(circles, real_side, start=0, stop=49)
    print("best on first half:", round(first[1], 3), first[2:])
    cn, pn, how, lag, kind = first[2:]
    ca, pb = shift_pair(circles[cn][49:], real_side[pn][49:], lag)
    cd, pd = detrend(ca, how), detrend(pb, how)
    held_r = pearson(cd, pd) if kind == "pearson" else pearson(average_ranks(cd), average_ranks(pd))
    print("same way on second half:", round(held_r, 3))

    if args.trials > 0:
        rng = random.Random(args.seed)
        fake_scores = []
        for _ in range(args.trials):
            seq = [2]
            k = 3
            while len(seq) < 101:
                if rng.random() < 1.0 / math.log(k):
                    seq.append(k)
                k += 1
            fake_scores.append(search_best(circles, prime_measures(seq))[0])
        fake_scores.sort()
        beat = sum(1 for s in fake_scores if s >= results[0][0]) / len(fake_scores)
        print(
            f"best |r| with FAKE primes ({args.trials} trials): "
            f"median {quantile(fake_scores, 0.5):.3f}, "
            f"95% {quantile(fake_scores, 0.95):.3f}, "
            f"share beating real {beat:.2f}"
        )


if __name__ == "__main__":
    main()
