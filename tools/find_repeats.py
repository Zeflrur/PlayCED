#!/usr/bin/env python3
# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Lists code that stands word for word in more than one file: a beginning for the audit of repeated systems (roadmap W.8). It changes nothing.

  python3 tools/find_repeats.py [--least 70]    least: how many signs a piece needs to be listed

A repeat is a question, not a mistake. The three servers can each run alone, for example, and a few short words are cheaper twice than shared."""
import argparse
import collections
import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WHERE = ("core/*.js", "faces/*.html", "plugins/*.js", "*.py", "tools/*.py")


def repeats(least=70):
    """[(signs that are too many, files, text)], the largest first."""
    found = collections.defaultdict(set)
    for path in sorted(p for w in WHERE for p in glob.glob(os.path.join(ROOT, w))):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = re.sub(r"\s+", " ", line.strip())
                for piece in re.split(r"(?<=[;}]) (?=(?:const|let|function|async|if|for|return)\b)", line):
                    if len(piece) >= least and not piece.startswith(("//", "<!--", "*", "/*", "#")):
                        found[piece].add(os.path.relpath(path, ROOT).replace(os.sep, "/"))
    return sorted(((len(k) * (len(v) - 1), sorted(v), k) for k, v in found.items() if len(v) > 1), reverse=True)


if __name__ == "__main__":
    ask = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ask.add_argument("--least", type=int, default=70)
    got = repeats(ask.parse_args().least)
    for size, files, text in got:
        print("%5d  %s\n       %s" % (size, text[:110], ", ".join(files)))
    print("%d pieces stand in more than one file, %d signs in all." % (len(got), sum(g[0] for g in got)))
