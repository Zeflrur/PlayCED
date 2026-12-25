# Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
"""Hofstadter's MIU puzzle: start from MI and rewrite. It has no equations and no true or false, only "can be reached"."""
import record

CHECKER = record.file_hash(__file__)


def make(extra_rules=()):
    return record.system("miu", "The MIU puzzle", {"start": "MI", "rules": [
        ["ends with", "I", "add U"], ["any", "", "double what follows M"], ["contains", "III", "U"], ["contains", "UU", ""]] + [list(r) for r in extra_rules]})


def steps(s, text):
    for kind, what, then in s["definition"]["rules"]:
        if kind == "ends with" and text.endswith(what):
            yield text + "U"
        elif kind == "any":
            yield "M" + text[1:] * 2
        elif kind == "contains":
            for i in range(1, len(text) - len(what) + 1):
                if text.startswith(what, i):
                    yield text[:i] + then + text[i + len(what):]


def why(s, old, new):
    """Which rule turns `old` into `new`, in words."""
    for kind, what, then in s["definition"]["rules"]:
        if new in steps({"definition": {"rules": [[kind, what, then]]}}, old):
            return {"ends with": "it ends in %s, so add U" % what, "any": "double everything after M"}.get(kind) or (
                "trade %s for %s" % (what, then) if then else "drop %s" % what)


def reach(s, longest):
    came = {s["definition"]["start"]: None}
    todo = list(came)
    for text in todo:
        for new in steps(s, text):
            if len(new) <= longest and new not in came:
                came[new] = text
                todo.append(new)
    return came


def claims(s, longest=14):
    came = reach(s, longest)
    for goal in ("MUI", "MU"):
        path, at = [], goal
        while at in came and at is not None:
            path.append(at)
            at = came[at]
        question = "Can %s be reached?" % goal
        if path:       # a path is a complete proof, whatever the limit of the search was
            yield record.claim("miu." + goal, question, [s], "established", "exhaustive", "every step of the path was checked", witness=", then ".join([path[-1]] + ["%s (%s)" % (new, why(s, old, new)) for old, new in zip(path[::-1], path[-2::-1])]), checker=CHECKER)
        else:
            yield record.claim("miu." + goal, question, [s], "cannotDetermine", "bounded", "texts up to %d letters" % longest,
                               reason="It was not reached. A longer detour could still exist.", checker=CHECKER)
