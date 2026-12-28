# Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
"""Discs that may not overlap, under two ideas of distance. This is the link to what PlayCED packs. Integers only, so exact."""
import record

CHECKER = record.file_hash(__file__)


def make():
    return [record.system("round", "Discs with ordinary distance", {"plane": 2, "distance": "root of dx*dx + dy*dy", "apart": "distance >= sum of radii"}),
            record.system("square", "Discs with chessboard distance", {"plane": 2, "distance": "larger of dx and dy", "apart": "distance >= sum of radii"}),
            record.system("wrapped", "Discs on a surface that wraps around", {"plane": 2, "loop": 100, "distance": "ordinary distance, by the shortest way round", "apart": "distance >= sum of radii"})]


def gap(s, p, q):
    """How far apart in one direction. On a loop you can also go the other way round."""
    d = abs(p - q)
    return min(d % s["definition"]["loop"], -d % s["definition"]["loop"]) if "loop" in s["definition"] else d


def apart(s, a, b):
    dx, dy, r = gap(s, a[0], b[0]), gap(s, a[1], b[1]), a[2] + b[2]
    return max(dx, dy) >= r if s["id"] == "square" else dx * dx + dy * dy >= r * r


def touching(s, a, b):
    dx, dy, r = gap(s, a[0], b[0]), gap(s, a[1], b[1]), a[2] + b[2]
    return max(dx, dy) == r if s["id"] == "square" else dx * dx + dy * dy == r * r


def claims(s):
    if "loop" in s["definition"]:
        yield from wrapped_claims(s, s["definition"]["loop"])
        return
    ring = [(x, y, 1) for x in (-2, 0, 2) for y in (-2, 0, 2) if x or y]
    question = "In \"%s\": can eight equal discs all touch a ninth without overlapping?" % s["name"]
    if all(touching(s, d, (0, 0, 1)) for d in ring) and all(apart(s, a, b) for i, a in enumerate(ring) for b in ring[:i]):
        yield record.claim(s["id"] + ".eight", question, [s], "established", "exhaustive", "all 36 pairs of the example", witness="centres at %s" % [list(d[:2]) for d in ring], checker=CHECKER)
    else:
        yield record.claim(s["id"] + ".eight", question, [s], "notAttempted", reason="The one arrangement tried does not work, which says nothing about others. It is known that six is the most.", checker=CHECKER)


def wrapped_claims(s, loop):
    a, b = (0, 0, 1), (loop - 1, 0, 1)
    yield record.claim("wrapped.seam", "Two coins of radius 1 sit at 0 and %d on a loop of %d. Do they overlap?" % (loop - 1, loop), [s],
                       "refuted" if apart(s, a, b) else "established", "exhaustive", "one pair",
                       witness="%d apart one way, but only %d the other way round, and they need 2" % (loop - 1, gap(s, a[0], b[0])), checker=CHECKER)
    far = max(gap(s, 0, x) for x in range(loop))
    yield record.claim("wrapped.farthest", "You can walk along the loop forever. Is there still a farthest place?", [s], "established", "exhaustive", "all %d whole-number places" % loop,
                       witness="halfway round, %d away; past that you are coming back" % far, checker=CHECKER)
