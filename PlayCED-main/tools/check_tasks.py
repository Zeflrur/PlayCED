#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Check the open task cards in tasks/open: required fields, and no two cards owning the same file."""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWNERS = ("claude", "gemini", "local", "maintainer")
REQUIRED = ("Owner", "Files", "Tests", "Done when")


def parse(path):
    fields = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            match = re.match(r"^([A-Za-z ]+):\s*(.*)$", line.strip())
            if match and match.group(1) in REQUIRED + ("Status", "Docs"):
                fields[match.group(1)] = match.group(2)
    return fields


def check(folder):
    problems, owned = [], {}
    for path in sorted(glob.glob(os.path.join(folder, "T-*.md"))):
        name = os.path.basename(path)
        fields = parse(path)
        for key in REQUIRED:
            if not fields.get(key):
                problems.append("%s: missing '%s:'" % (name, key))
        if fields.get("Owner") and fields["Owner"] not in OWNERS:
            problems.append("%s: Owner must be one of %s" % (name, ", ".join(OWNERS)))
        for target in [p.strip() for p in fields.get("Files", "").split(",") if p.strip()]:
            if target in owned:
                problems.append("%s: %s is also in %s" % (name, target, owned[target]))
            owned[target] = name
    return problems


def main(argv):
    folder = argv[0] if argv else os.path.join(ROOT, "tasks", "open")
    problems = check(folder)
    for p in problems:
        print(p)
    print("Task cards OK." if not problems else "%d problem(s)." % len(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
