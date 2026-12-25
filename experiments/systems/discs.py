# Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
"""Discs that may not overlap, under two ideas of distance. This is the link to what PlayCED packs. Integers only, so exact."""
import record

CHECKER = record.file_hash(__file__)


def make():
    return [record.system("round", "Discs with ordinary distance", {"plane": 2, "distance": "root of dx*dx + dy*dy", "apart": "distance >= sum of radii"}),
            record.system("square", "Discs with chessboard distance", {"plane": 2, "distance": "larger of dx and dy", "apart": "distance >= sum of radii"})]


def apart(s, a, b):
    dx, dy, r = abs(a[0] - b[0]), abs(a[1] - b[1]), a[2] + b[2]
    return dx * dx + dy * dy >= r * r if s["id"] == "round" else max(dx, dy) >= r


def touching(s, a, b):
    dx, dy, r = abs(a[0] - b[0]), abs(a[1] - b[1]), a[2] + b[2]
    return dx * dx + dy * dy == r * r if s["id"] == "round" else max(dx, dy) == r


def claims(s):
    ring = [(x, y, 1) for x in (-2, 0, 2) for y in (-2, 0, 2) if x or y]
    question = "In \"%s\": can eight equal discs all touch a ninth without overlapping?" % s["name"]
    if all(touching(s, d, (0, 0, 1)) for d in ring) and all(apart(s, a, b) for i, a in enumerate(ring) for b in ring[:i]):
        yield record.claim(s["id"] + ".eight", question, [s], "established", "exhaustive", "all 36 pairs of the example", witness="centres at %s" % [list(d[:2]) for d in ring], checker=CHECKER)
    else:
        yield record.claim(s["id"] + ".eight", question, [s], "notAttempted", reason="The one arrangement tried does not work, which says nothing about others. It is known that six is the most.", checker=CHECKER)
