# Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
"""Checks every system on its own, then the relations, and prints one card per question.

    python3 experiments/systems/run.py           plain cards
    python3 experiments/systems/run.py --json    the records
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import discs  # noqa: E402
import logics  # noqa: E402
import miu  # noqa: E402
import record  # noqa: E402
import rock_paper_scissors  # noqa: E402
import split_complex  # noqa: E402


def make_systems(**change):
    """[(system, the module that checks it)]. `change` replaces a system by a changed version of it."""
    pairs = [(rock_paper_scissors.make(), rock_paper_scissors), (split_complex.make(), split_complex)]
    pairs += [(s, logics) for s in logics.make()] + [(miu.make(), miu)] + [(s, discs) for s in discs.make()]
    return [(change.get(s["id"], s), m) for s, m in pairs]


def check_inside(pairs):
    """Every system by its own rules only. No relation is imported or needed here."""
    return [c for s, module in pairs for c in module.claims(s)]


def check_between(pairs):
    import relations as r
    s, clock = {s["id"]: s for s, _ in pairs}, r.make_clock()
    return [r.classical_and_lp(s["classical"], s["lp"]), r.rps_and_clock(s["rps"], clock), r.miu_and_count(s["miu"], clock),
            r.square_and_round(s["square"], s["round"]), r.split_and_discs(s["split"], s["round"])]


def main(argv):
    pairs = make_systems()
    inside, between = check_inside(pairs), check_between(pairs)
    if "--json" in argv:
        print(json.dumps({"format": record.FORMAT, "systems": [s for s, _ in pairs], "claims": inside, "relations": between}, indent=1))
        return
    names = {s["id"]: s["name"] for s, _ in pairs}
    for s, _ in pairs:
        print("\n== " + s["name"] + " ==")
        for c in inside:
            if s["id"] in c["about"]:
                print(record.card(c))
    by_hash = dict({s["hash"]: s["name"] for s, _ in pairs})
    for rel in between:
        print("\n== Between: %s / %s ==" % (by_hash.get(rel["source"]), by_hash.get(rel["target"], "Adding on a three-hour clock")))
        print("(%s; for %s)" % (rel["kind"], rel["domain"]))
        for c in rel["clauses"]:
            print(record.card(c))


if __name__ == "__main__":
    main(sys.argv[1:])
