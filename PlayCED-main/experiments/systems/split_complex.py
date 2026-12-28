# Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
"""Numbers a + bj where j times j is 1 (a table lets you change that). All arithmetic is exact, with integers."""
from itertools import product
from random import Random

import record

CHECKER = record.file_hash(__file__)


def make(j_times_j=1):
    # times[x][y] is the product of building blocks x and y, written as [part without j, part with j]
    return record.system("split", "Split-complex numbers", {"blocks": ["1", "j"], "times": [[[1, 0], [0, 1]], [[0, 1], [j_times_j, 0]]]})


def multiply(s, x, y):
    t = s["definition"]["times"]
    return [sum(x[a] * y[b] * t[a][b][k] for a in range(2) for b in range(2)) for k in range(2)]


def show(x):
    return "%d%+dj" % tuple(x)


def claims(s):
    one, mul = [[1, 0], [0, 1]], lambda x, y: multiply(s, x, y)
    # Both sides of these two laws are linear in every factor, so agreeing on the building blocks means agreeing everywhere.
    for id, question, size, broken in (
            ("commutative", "Is x times y always y times x?", 2, lambda x, y: mul(x, y) != mul(y, x)),
            ("associative", "Is (x times y) times z always x times (y times z)?", 3, lambda x, y, z: mul(mul(x, y), z) != mul(x, mul(y, z)))):
        bad = next((c for c in product(one, repeat=size) if broken(*c)), None)
        yield record.claim("split." + id, question, [s], "refuted" if bad else "established", "exactBasis", "%d combinations" % 2 ** size,
                           witness=", ".join(map(show, bad)) if bad else None, checker=CHECKER)
    small = [list(v) for v in product(range(-3, 4), repeat=2) if any(v)]
    zero = next(((x, y) for x in small for y in small if mul(x, y) == [0, 0]), None)
    yield record.claim("split.no_zero_products", "If neither number is zero, is their product never zero?", [s], "refuted" if zero else "notFound", "bounded",
                       "parts from -3 to 3", witness="(%s) times (%s) is 0" % tuple(map(show, zero)) if zero else None, checker=CHECKER)
    size = lambda x: x[0] ** 2 - x[1] ** 2
    rnd, bad = Random(1), None
    for _ in range(500):
        x, y = [[rnd.randint(-999, 999), rnd.randint(-999, 999)] for _ in "xy"]
        if size(mul(x, y)) != size(x) * size(y):
            bad = (x, y)
            break
    yield record.claim("split.size", "With size a*a - b*b, is the size of a product always the product of the sizes?", [s], "refuted" if bad else "notFound", "sampled",
                       "500 random pairs, seed 1", witness=", ".join(map(show, bad)) if bad else None, checker=CHECKER)
