# Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
"""Checks every system on its own, then the relations, and prints one card per question.

    python3 experiments/systems/run.py           what there is to look at
    python3 experiments/systems/run.py discs     one of them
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
import tokens  # noqa: E402


def make_systems(**change):
    """[(system, the module that checks it)]. `change` replaces a system by a changed version of it."""
    pairs = [(rock_paper_scissors.make(), rock_paper_scissors), (split_complex.make(), split_complex)]
    pairs += [(s, logics) for s in logics.make()] + [(miu.make(), miu), (tokens.make(), tokens)] + [(s, discs) for s in discs.make()]
    return [(change.get(s["id"], s), m) for s, m in pairs]


def check_inside(pairs):
    """Every system by its own rules only. No relation is imported or needed here."""
    return [c for s, module in pairs for c in module.claims(s)]


def check_between(pairs):
    import relations as r
    s, clock = {s["id"]: s for s, _ in pairs}, r.make_clock()
    return [r.classical_and_lp(s["classical"], s["lp"]), r.rps_and_clock(s["rps"], clock), r.miu_and_count(s["miu"], clock),
            r.square_and_round(s["square"], s["round"]),
            r.wrapped_and_round(s["wrapped"], s["round"]), r.split_and_discs(s["split"], s["round"])]


# Word used on the command line: (module, what it is, why it is here). For the reader only; not part of the records.
TOPICS = {
    "discs": (discs, "Coins on a table. They may touch but not overlap. What counts as \"touching\" depends on how you measure distance, so the same\n"
              "packing problem is tried with three ways to measure: with a ruler; by the longer side, so that a \"disc\" is really a square;\n"
              "and on a surface that wraps around, where leaving on the right brings you back on the left.",
              "This is packing. Round coins have at most 6 neighbours and always leave gaps. Squares have 8 and leave none."),
    "rps": (rock_paper_scissors, "Rock-paper-scissors, treated like adding: two shapes go in and the winner comes out.",
            "With three players, who plays first changes the result. Ordinary adding never does that, so code that assumes it would go wrong here."),
    "split": (split_complex, "Numbers with an extra part j, where j times j is 1.", "Two numbers that are not zero can multiply to zero, so \"divide both sides\" is not always allowed."),
    "logics": (logics, "Three sets of rules for true and false. Two of them have a middle value.", "They disagree about what follows from what, so an answer has to say whose rules it used."),
    "miu": (miu, "A game with the letters M, I and U. They mean nothing; only these four rules count:\n"
            "  1. If it ends in I, you may add U.      2. You may double everything after the M.\n"
            "  3. You may trade III for U.             4. You may drop UU.\n"
            "You start with MI.", "It has no numbers and no true or false, only \"can you get there?\"."),
    "tokens": (tokens, "Tokens A, B and C. Three moves: swap A for B, swap two B's for C, swap C for two A's.", "Chosen by an outside reviewer, to see if a system its author did not pick would fit."),
}


def show_topic(word, pairs, inside):
    module, what, why = TOPICS[word]
    print("== %s ==\n%s\nWhy it is here: %s" % (word, what, why))
    for s, m in pairs:
        if m is module:
            print("\n-- %s --" % s["name"])
            print("\n".join(record.card(c) for c in inside if s["id"] in c["about"]))


def show_between(between, names):
    print("== between ==\nThe same things looked at in two systems. What carries over, and where does it stop?")
    for rel in between:
        print("\n-- %s / %s --" % (names[rel["source"]], names[rel["target"]]))
        print("\n".join(record.card(c) for c in rel["clauses"]))


def main(argv):
    pairs = make_systems()
    inside, between = check_inside(pairs), check_between(pairs)
    if "--json" in argv:
        print(json.dumps({"format": record.FORMAT, "systems": [s for s, _ in pairs], "claims": inside, "relations": between}, indent=1))
        return 0
    names = {s["hash"]: s["name"] for s, _ in pairs}
    names.update({r["target"]: "Adding on a three-hour clock" for r in between if r["target"] not in names})
    words = list(TOPICS) + ["between"] if argv == ["all"] else argv
    unknown = [w for w in words if w not in TOPICS and w != "between"]
    if words and not unknown:
        for i, word in enumerate(words):
            print("\n" * (2 * (i > 0)), end="")
            show_between(between, names) if word == "between" else show_topic(word, pairs, inside)
        return 0
    if unknown:
        print("There is no \"%s\" here.\n" % unknown[0])
    print("Very different kinds of mathematics, each looked at by its own rules. Pick one:\n")
    for word, (_, what, why) in TOPICS.items():
        print("  %-8s %s" % (word, what.split(". ")[0].split("\n")[0].rstrip(".:") + "."))
    print("  between  How some of them relate to each other.\n  all      Everything at once (long).\n\nFor example: python3 experiments/systems/run.py discs")
    return 1 if unknown else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
