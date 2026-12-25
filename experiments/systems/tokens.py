# Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
"""Tokens in places A, B and C, and moves that swap some tokens for others.

The system and both questions were chosen by an outside reviewer (a GPT model, 2026-12-24) after the format was frozen.
"""
import record

CHECKER = record.file_hash(__file__)


def make(moves=(("A", "B"), ("BB", "C"), ("C", "AA"))):
    return record.system("tokens", "Swapping tokens", {"places": ["A", "B", "C"], "moves": [list(m) for m in moves]})


def after(state, move):
    """The state with the move's left side taken and its right side added, or None if a token is missing."""
    left = list(state)
    for t in move[0]:
        if t not in left:
            return None
        left.remove(t)
    return "".join(sorted(left + list(move[1])))


def claims(s, most=10000):
    for start, goal in (("AA", "C"), ("A", "C")):
        came, todo = {start: None}, [start]
        for state in todo:
            for move in s["definition"]["moves"]:
                new = after(state, move)
                if new is not None and new not in came and len(came) < most:
                    came[new] = (state, move)
                    todo.append(new)
        id, question = "tokens.%s-%s" % (start, goal), "Starting with %s, can you end with exactly %s?" % (" and ".join(start), goal)
        if goal in came:
            path, at = [], goal
            while came[at]:
                path.append("%s (swap %s for %s)" % (at, *came[at][1]))
                at = came[at][0]
            yield record.claim(id, question, [s], "established", "exhaustive", "every step of the path was checked", witness=", then ".join([start] + path[::-1]), checker=CHECKER)
        elif len(came) < most:       # nothing new can happen any more, so this is settled, unlike a search that hits a limit
            yield record.claim(id, question, [s], "refuted", "exhaustive", "all %d situations that can come up: %s" % (len(came), ", ".join(came)), checker=CHECKER)
        else:
            yield record.claim(id, question, [s], "cannotDetermine", "bounded", "%d situations" % most, reason="There are too many situations to try them all.", checker=CHECKER)
