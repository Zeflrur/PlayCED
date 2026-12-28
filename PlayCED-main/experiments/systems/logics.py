# Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
"""Three logics over the same formulas. Each is judged only by its own values and its own idea of "counts as true".

Values are 0 (false), 1 (in between) and 2 (true). K3 reads the middle as "neither" and LP reads it as "both".
"""
from itertools import product

import record

CHECKER = record.file_hash(__file__)
VALUE = {0: "false", 1: "in between", 2: "true"}


def make():
    rules = {"not": "2 - x", "and": "the smaller", "or": "the larger"}
    return [record.system(id, name, dict(rules, values=values, countsAsTrue=true)) for id, name, values, true in (
        ("classical", "Classical logic", [0, 2], [2]), ("k3", "Strong Kleene logic (K3)", [0, 1, 2], [2]), ("lp", "Logic of paradox (LP)", [0, 1, 2], [1, 2]))]


def value(f, v):
    if isinstance(f, str):
        return v[f]
    if f[0] == "not":
        return 2 - value(f[1], v)
    return (min if f[0] == "and" else max)(value(f[1], v), value(f[2], v))


def cases(s, names=("p", "q")):
    return [dict(zip(names, c)) for c in product(s["definition"]["values"], repeat=len(names))]


def follows(s, id, question, given, then):
    """Does `then` count as true whenever everything in `given` does? Tried for every case, so it is settled."""
    true, all_cases = s["definition"]["countsAsTrue"], cases(s)
    bad = next((v for v in all_cases if all(value(f, v) in true for f in given) and value(then, v) not in true), None)
    return record.claim("%s.%s" % (s["id"], id), "In %s: %s" % (s["name"], question), [s], "refuted" if bad else "established", "exhaustive", "%d cases" % len(all_cases),
                        witness=", ".join("%s is %s" % (k, VALUE[x]) for k, x in bad.items()) if bad else None, checker=CHECKER)


def claims(s):
    no_p = ("not", "p")
    yield follows(s, "either_or", "is \"p or not p\" always true?", [], ("or", "p", no_p))
    yield follows(s, "explosion", "does anything at all follow from \"p\" and \"not p\" together?", ["p", no_p], "q")
    yield follows(s, "detach", "does \"q\" follow from \"p\" and \"not p, or q\"?", ["p", ("or", no_p, "q")], "q")
