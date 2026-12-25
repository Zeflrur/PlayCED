# Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
"""One honest way to write down what is known about a system, and how it is known.

A system is plain data. A claim is one question about one or more systems, with its answer. A relation is a list of
claims about two systems. Systems never mention claims or relations, so deleting those changes no system.
"""
import hashlib
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
import canonical  # noqa: E402

# The format. Frozen on 2026-12-24, before the sixth system was chosen; a test pins it.
FORMAT = {
    "system": ["id", "name", "definition", "hash"],
    "claim": ["id", "question", "about", "outcome", "basis", "bound", "witness", "reason", "uses", "checker"],
    "relation": ["id", "source", "target", "kind", "mapping", "domain", "adds", "clauses"],
    "outcome": ["established", "refuted", "notFound", "notAttempted", "cannotDetermine", "notApplicable"],
    # exhaustive: every case tried. exactBasis: checked on the building blocks, which settles all combinations.
    # proofSupplied: a person wrote a proof; this program does not check proofs. sampled, bounded: only part was tried.
    "basis": ["exhaustive", "exactBasis", "proofSupplied", "sampled", "bounded", "none"],
}
SETTLES = ("exhaustive", "exactBasis", "proofSupplied")


class RecordError(ValueError):
    pass


def digest(value):
    return canonical.sha256_canonical(value)


def file_hash(path):
    with open(path, encoding="utf-8") as f:
        return hashlib.sha256(f.read().encode("utf-8")).hexdigest()


def system(id, name, definition):
    return {"id": id, "name": name, "definition": definition, "hash": digest(definition)}


def claim(id, question, about, outcome, basis="none", bound=None, witness=None, reason=None, uses=(), checker=None):
    """A claim that says more than its basis allows is refused here, so no caller can write one by accident."""
    if outcome not in FORMAT["outcome"] or basis not in FORMAT["basis"]:
        raise RecordError("unknown outcome or basis: %s, %s" % (outcome, basis))
    if outcome == "established" and basis not in SETTLES:
        raise RecordError(id + ": a partial check cannot establish anything")
    if outcome == "refuted" and witness is None and basis not in SETTLES:
        raise RecordError(id + ": a refutation needs a counterexample or a complete check")
    if outcome in ("notFound", "cannotDetermine") and not bound:
        raise RecordError(id + ": say how far was looked")
    if basis in ("sampled", "bounded") and not bound:
        raise RecordError(id + ": say how much was tried")
    if outcome in ("notAttempted", "cannotDetermine", "notApplicable") and not reason:
        raise RecordError(id + ": say why")
    return {"id": id, "question": question, "about": {s["id"]: s["hash"] for s in about}, "outcome": outcome, "basis": basis,
            "bound": bound, "witness": witness, "reason": reason, "uses": list(uses), "checker": checker}


def by_proof(id, question, about, text, written_for, checker=None, uses=()):
    """A proof belongs to the exact systems it was written for. For any other version it proves nothing."""
    if [s["hash"] for s in about] == list(written_for):
        return claim(id, question, about, "established", "proofSupplied", reason=text, checker=checker, uses=uses)
    return claim(id, question, about, "notAttempted", reason="The proof was written for another version of the system.", checker=checker, uses=uses)


def relation(id, source, target, kind, mapping, domain, adds, clauses):
    return {"id": id, "source": source["hash"], "target": target["hash"], "kind": kind, "mapping": mapping, "domain": domain,
            "adds": list(adds), "clauses": clauses}


def outdated(claims, systems):
    """Ids of claims that no longer speak about these systems, directly or through a claim they use."""
    now = {s["id"]: s["hash"] for s in systems}
    old = {c["id"] for c in claims if any(now.get(k) != h for k, h in c["about"].items())}
    while True:
        more = {c["id"] for c in claims if c["id"] not in old and old.intersection(c["uses"])}
        if not more:
            return old
        old |= more


SAYS = {"established": "Yes", "refuted": "No", "notFound": "No counterexample found, which is not a proof", "notAttempted": "Not checked",
        "cannotDetermine": "Could not tell", "notApplicable": "The question does not apply"}
HOW = {"exhaustive": "every case was tried", "exactBasis": "checked exactly on the building blocks, which settles every combination",
       "proofSupplied": "a person wrote a proof; this program did not check it", "sampled": "random cases were tried",
       "bounded": "searched up to a limit", "none": ""}


def card(c):
    """The claim as plain sentences, for a reader who did not write it."""
    lines = ["%s\n  %s." % (c["question"], SAYS[c["outcome"]])]
    if c["witness"] is not None:
        lines.append("  %s: %s" % ("Counterexample" if c["outcome"] == "refuted" else "Example", c["witness"]))
    if c["witness"] is not None and c["outcome"] in ("refuted", "established"):
        lines.append("  How: the example was checked, and one is enough.")
    elif HOW[c["basis"]]:
        lines.append("  How: " + HOW[c["basis"]] + (" (%s)." % c["bound"] if c["bound"] else "."))
    if c["reason"]:
        lines.append("  %s: %s" % ("Proof" if c["basis"] == "proofSupplied" else "Why", c["reason"]))
    if c["uses"]:
        lines.append("  Relies on: " + ", ".join(c["uses"]))
    return "\n".join(lines)
