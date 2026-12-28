# Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
"""Rock-paper-scissors as an operation: x * y is the winner."""
from itertools import product

import record

NAMES = ["rock", "paper", "scissors"]
CHECKER = record.file_hash(__file__)


def make(table=((0, 1, 0), (1, 1, 2), (0, 2, 2))):
    return record.system("rps", "Rock-paper-scissors", {"elements": NAMES, "winner": [list(r) for r in table]})


def claims(s):
    t, n = s["definition"]["winner"], s["definition"]["elements"]
    R = range(len(n))

    def law(id, question, size, broken, show):
        bad = next((c for c in product(R, repeat=size) if broken(*c)), None)
        done = dict(basis="exhaustive", bound="%d cases" % len(n) ** size, checker=CHECKER)
        return record.claim("rps." + id, question, [s], "established", **done) if bad is None else record.claim("rps." + id, question, [s], "refuted", witness=show(*bad), **done)

    yield law("commutative", "Does the order of the two players never matter?", 2, lambda x, y: t[x][y] != t[y][x], lambda x, y: "%s, %s" % (n[x], n[y]))
    yield law("idempotent", "Does a shape against itself give itself?", 1, lambda x: t[x][x] != x, lambda x: n[x])
    yield law("associative", "With three players, does it never matter which two play first?", 3, lambda x, y, z: t[t[x][y]][z] != t[x][t[y][z]],
              lambda x, y, z: "%s, %s, %s: %s if the first two start, %s if the last two do" % (n[x], n[y], n[z], n[t[t[x][y]][z]], n[t[x][t[y][z]]]))
    beaten = {n[e]: next((n[x] for x in R if t[e][x] != x or t[x][e] != x), None) for e in R}
    found = [e for e, x in beaten.items() if x is None]
    yield record.claim("rps.identity", "Is there a shape that always lets the other one win?", [s], "established" if found else "refuted", "exhaustive",
                       "%d shapes" % len(n), witness=found[0] if found else "; ".join("%s beats %s" % p for p in beaten.items()), checker=CHECKER)
