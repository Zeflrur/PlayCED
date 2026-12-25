# Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
"""What can be said about pairs of systems. Each clause is a claim of its own, and most say where a relation stops."""
from itertools import product

import discs
import logics
import miu
import record

CHECKER = record.file_hash(__file__)
# The exact system versions the two proofs below were written for.
MIU_V1 = "d68a5a30b940554908e9f5cca0cbd71b9b023378eccc3e3718e54fadc5efc5e9"
CLOCK_V1 = "f0b2b3c92354299646b334f1c90de2fcc585d8222eb6be03ae91474d85bd06dd"
DISCS_V1 = ("e15d4623f8e5d5e69abb410c844d9be4a1c4daedd44cf5cea99765ccbd0c1cd9",
            "5b0fb2754f0c876c8300e174c622122ce2e0062562fed10fb0b06d7b89007ed6")

WRAPPED_V1 = ("98a3f1497cc00bc325dda56e129a62f76a97433cb076e6d0a8681607636ab5de", DISCS_V1[1])


def formulas(most):
    """Every formula with p, q, not, and, or, up to `most` uses of and/or, as its values in the nine cases."""
    nine = [dict(zip("pq", c)) for c in product((0, 1, 2), repeat=2)]
    flip = lambda x: tuple(2 - i for i in x)
    level = {0: [tuple(v[a] for v in nine) for a in "pq"]}
    level[0] += [flip(x) for x in level[0]]
    for k in range(1, most + 1):
        level[k] = [z for i in range(k) for a in level[i] for b in level[k - 1 - i] for w in (min, max) for x in [tuple(map(w, a, b))] for z in (x, flip(x))]
    plain = [i for i, v in enumerate(nine) if 1 not in v.values()]
    return [x for k in level for x in level[k]], plain


def classical_and_lp(classical, lp, most=3):
    about = [classical, lp]
    all_formulas, plain = formulas(most)
    theorem = {"classical": [all(x[i] in classical["definition"]["countsAsTrue"] for i in plain) for x in all_formulas],
               "lp": [all(i in lp["definition"]["countsAsTrue"] for i in x) for x in all_formulas]}
    differ = [i for i in range(len(all_formulas)) if theorem["classical"][i] != theorem["lp"][i]]
    n = "%d formulas, %d of them always true" % (len(all_formulas), sum(theorem["lp"]))
    here, there = (logics.follows(s, "detach", "", ["p", ("or", ("not", "p"), "q")], "q") for s in about)
    broken = here["outcome"] == "established" and there["outcome"] == "refuted"
    return record.relation("classical-lp", classical, lp, "same formulas, read by each logic", "every formula stands for itself",
                           "formulas with p, q, not, and, or, up to %d uses of and/or" % most, [], [
        record.claim("classical-lp.theorems", "Are the same formulas always true in classical logic and in LP, up to %d uses of and/or?" % most, about,
                     "refuted" if differ else "established", "exhaustive", n, checker=CHECKER),
        record.claim("classical-lp.reasoning", "Does every classical way of reasoning still work in LP?", about, "refuted" if broken else "cannotDetermine", "bounded", "one way of reasoning tried",
                     witness="q follows from \"p\" and \"not p, or q\" in classical logic. In LP it does not: " + there["witness"] if broken else None,
                     reason=None if broken else "The one tried works in both.", uses=["classical.detach", "lp.detach"], checker=CHECKER)])


def rps_and_clock(rps, clock):
    t, about = rps["definition"]["winner"], [rps, clock]
    maps = [f for f in product(range(3), repeat=3) if all(f[t[x][y]] == (f[x] + f[y]) % 3 for x in range(3) for y in range(3))]
    real = [f for f in maps if len(set(f)) > 1]
    return record.relation("rps-clock", rps, clock, "a number for every shape", "all 27 ways to give the shapes numbers 0, 1, 2", "all three shapes", [], [
        record.claim("rps-clock.map", "Can the shapes get numbers, not all the same, so that winning becomes adding on a three-hour clock?", about,
                     "established" if real else "refuted", "exhaustive", "27 ways", witness=real[0] if real else None, checker=CHECKER)])


def miu_and_count(m, clock, longest=14):
    came, about = miu.reach(m, longest), [m, clock]
    valid = lambda w: w.count("I") % 3 != 0
    short = ["M" + "".join(w) for n in range(6) for w in product("IU", repeat=n) if valid(w)]
    missing = [w for w in short if w not in came]
    escaped = next((w for w in came if not valid(w)), None)
    never = "Is the number of I's never a multiple of three?"
    if escaped:
        first = record.claim("miu-count.kept", never, about, "refuted", "bounded", "texts up to %d letters" % longest, witness=escaped, checker=CHECKER)
    else:
        first = record.by_proof("miu-count.kept", never, about, "MI has one I. The rules add none, double the number, remove three, or remove none. "
                                "Doubling or taking three from a number that is not a multiple of three never gives one.", [MIU_V1, CLOCK_V1], CHECKER)
    settled = first["outcome"] == "established"
    return record.relation("miu-count", m, clock, "a number for every text", "count the I's and keep the remainder after dividing by three", "every text that can be reached", [], [
        first,
        record.claim("miu-count.mu", "Does the count show that MU can never be reached?", about, "established" if settled else "cannotDetermine", "proofSupplied" if settled else "none",
                     None if settled else "only through the count", reason="MU has no I, and zero is a multiple of three." if settled else "The count is not known to stay valid.", uses=["miu-count.kept"], checker=CHECKER),
        record.claim("miu-count.back", "Can every text with a valid count be reached?", about, "cannotDetermine", "bounded", "texts up to %d letters on the way" % longest,
                     reason="%d of %d short texts were not reached within the limit, for example %s." % (len(missing), len(short), missing[0]) if missing else "All %d short texts were reached; longer ones were not tried. A proof is known, but nobody has written it down here." % len(short), checker=CHECKER)])


def square_and_round(square, round_):
    about, a, b = [square, round_], (0, 0, 2), (3, 3, 2)
    back = discs.apart(round_, a, b) and not discs.apart(square, a, b)
    return record.relation("square-round", square, round_, "the same discs under two distances", "every disc keeps its centre and radius", "two discs in the plane", [], [
        record.by_proof("square-round.forward", "If two discs are apart by chessboard distance, are they apart by ordinary distance?", about,
                        "The larger of dx and dy is never more than the root of dx*dx + dy*dy, so ordinary distance is at least as large.", DISCS_V1, CHECKER),
        record.claim("square-round.back", "And the other way round?", about, "refuted" if back else "cannotDetermine", "bounded", "one pair", witness="radius 2 at (0, 0) and at (3, 3)" if back else None,
                     reason=None if back else "The one pair tried is no counterexample.", checker=CHECKER)])


def wrapped_and_round(wrapped, round_):
    about, last = [wrapped, round_], wrapped["definition"]["loop"] - 1
    a, b = (0, 0, 1), (last, 0, 1)
    back = discs.apart(round_, a, b) and not discs.apart(wrapped, a, b)
    return record.relation("wrapped-round", wrapped, round_, "the same discs, with and without the wrap", "every disc keeps its centre and radius", "positions within one loop", [], [
        record.by_proof("wrapped-round.forward", "If two discs are apart on the wrapped surface, are they apart on a flat one?", about,
                        "The shortest way round is never longer than the straight way, so the flat distance is at least as large.", WRAPPED_V1, CHECKER),
        record.claim("wrapped-round.back", "If they are apart on a flat surface, are they apart once it wraps?", about, "refuted" if back else "cannotDetermine", "bounded", "one pair",
                     witness="radius 1 at 0 and at %d: far apart on the flat surface, overlapping across the seam" % last if back else None,
                     reason=None if back else "The one pair tried is no counterexample.", checker=CHECKER)])


def split_and_discs(split, round_):
    return record.relation("split-round", split, round_, "none proposed", "none", "none", [], [
        record.claim("split-round.any", "Is there a relation between split-complex numbers and discs that may not overlap?", [split, round_], "notAttempted",
                     reason="Nobody has proposed one. Both systems work without it.", checker=CHECKER)])


def make_clock():
    return record.system("clock", "Adding on a three-hour clock", {"elements": [0, 1, 2], "add": "remainder of x + y after dividing by 3"})
