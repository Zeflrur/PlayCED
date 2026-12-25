#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Build audit_pack.txt: what a reviewer needs to audit recent work, and nothing more.

Usage: python3 tools/make_audit_pack.py [--since TAG_OR_COMMIT] [--max-chars N]
Default --since is the newest tag starting with "audited-", else the last 10 commits.
After an audit, mark it:  git tag audited-2026-12-20
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECKLIST = """Auditor checklist
- Does each change do what its task card says, and nothing else?
- Are the tests meaningful (would they fail without the change)?
- Is anything not deterministic (random, clock, unordered loops)?
- Do the docs match: README, FEATURES, KNOWN_ISSUES, ROADMAP, IDEAS, CHANGELOG, handoff?
- Were files outside the card's list touched?
Reply with findings as new task cards (see tasks/TEMPLATE.md).
"""


def git(*args):
    return subprocess.run(["git", "-C", ROOT] + list(args), capture_output=True, text=True).stdout


def default_since():
    tags = git("tag", "--list", "audited-*", "--sort=-creatordate").split()
    return tags[0] if tags else "HEAD~10"


def build(since, max_chars):
    parts = ["AUDIT PACK  since %s\n" % since, CHECKLIST, "Commits\n" + git("log", "--oneline", since + "..HEAD"),
             "Files changed\n" + git("diff", "--stat", since, "HEAD")]
    for kind in ("open", "done"):
        folder = os.path.join(ROOT, "tasks", kind)
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            if name.startswith("T-"):
                with open(os.path.join(folder, name), encoding="utf-8") as f:
                    parts.append("Task card (%s): %s\n%s" % (kind, name, f.read()))
    diff = git("diff", since, "HEAD", "--", ".", ":(exclude)*.png", ":(exclude)*.gif", ":(exclude)*.webp", ":(exclude)docs/REPO_MAP.md")
    if len(diff) > max_chars:
        diff = diff[:max_chars] + "\n[diff cut at %d characters; ask for the rest by file name]\n" % max_chars
    parts.append("Diff\n" + diff)
    return "\n\n".join(parts)


def main(argv):
    since = argv[argv.index("--since") + 1] if "--since" in argv else default_since()
    limit = int(argv[argv.index("--max-chars") + 1]) if "--max-chars" in argv else 60000
    text = build(since, limit)
    out = os.path.join(ROOT, "audit_pack.txt")
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    print("Wrote audit_pack.txt (%d characters)" % len(text))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
