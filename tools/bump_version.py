#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Give a change its release number.

  python3 tools/bump_version.py KIND [--label TEXT] [--dry-run]
  python3 tools/bump_version.py doi 10.5281/zenodo.NUMBER

KIND is suite, tier, feature or fix (see CONTRIBUTING, "Release numbers"). It sets VERSION in the three apps and the
version in the README, the handoff note and CITATION.cff, and files the changelog's "Unreleased" entries under the new number.
It never runs git; it prints the commands.

The second line is for the DOI that Zenodo gives the project: it goes into CITATION.cff and the README. Take the one for all versions.
"""
import datetime
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPS = ("fdip_host.py", "fdip_sandbox.py", "fdip_launcher.py")
KINDS = ("suite", "tier", "feature", "fix")


def read(root, rel):
    with open(os.path.join(root, rel), encoding="utf-8") as f:
        return f.read()


def write(root, rel, text):
    with open(os.path.join(root, rel), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def current_version(root=ROOT):
    return re.search(r'^VERSION = "([^"]+)"', read(root, APPS[0]), re.M).group(1)


def next_version(current, kind):
    if kind not in KINDS:
        raise SystemExit("KIND must be one of: " + ", ".join(KINDS))
    parts = ([int(p) for p in current.split(".")] + [0, 0, 0, 0])[:4]
    place = KINDS.index(kind)
    parts[place] += 1
    for i in range(place + 1, 4):
        parts[i] = 0
    return ".".join(str(p) for p in parts)


def replace_once(text, pattern, replacement, where):
    text, count = re.subn(pattern, lambda m: replacement, text, flags=re.M)
    if count != 1:
        raise SystemExit("%s: expected one match for %r, found %d" % (where, pattern, count))
    return text


def release_changelog(text, version, today, label):
    marker = "## Unreleased\n"
    if marker not in text:
        raise SystemExit("CHANGELOG.md has no '## Unreleased' heading")
    i = text.index(marker) + len(marker)
    j = text.find("\n## ", i)
    j = len(text) if j == -1 else j
    body = text[i:j]
    if not body.strip():
        raise SystemExit("Nothing under Unreleased in CHANGELOG.md: write the entry first.")
    heading = "## %s - %s%s" % (version, today, (" - " + label) if label else "")
    return text[:i] + "\n" + heading + "\n" + body + text[j:]


def bump(root, kind, label="", today=None, dry_run=False):
    today = today or datetime.date.today().isoformat()
    old = current_version(root)
    new = next_version(old, kind)
    edits = {}
    for app in APPS:
        edits[app] = replace_once(read(root, app), r'^VERSION = "[^"]+"', 'VERSION = "%s"' % new, app)
    edits["README.md"] = replace_once(read(root, "README.md"), r"\(v\d+(?:\.\d+)+\)\*\*", "(v%s)**" % new, "README.md")
    edits["HANDOFF_PASSOFF.md"] = replace_once(read(root, "HANDOFF_PASSOFF.md"), r"Version \d+(?:\.\d+)+\.",
                                               "Version %s." % new, "HANDOFF_PASSOFF.md")
    cite = replace_once(read(root, "CITATION.cff"), r"^version: .*$", "version: %s" % new, "CITATION.cff")
    edits["CITATION.cff"] = replace_once(cite, r"^date-released: .*$", "date-released: %s" % today, "CITATION.cff")
    edits["CHANGELOG.md"] = release_changelog(read(root, "CHANGELOG.md"), new, today, label)
    if not dry_run:
        for rel, text in edits.items():
            write(root, rel, text)
    return old, new


def set_doi(root, doi):
    """The name under which the project can always be found: https://doi.org/DOI."""
    if not re.fullmatch(r"10\.\d{4,9}/[\w.()/:-]+", doi):
        raise SystemExit("A DOI looks like 10.5281/zenodo.1234567, without https://doi.org/")
    cite, readme = re.sub(r"^doi: .*\n", "", read(root, "CITATION.cff"), flags=re.M), re.sub(r"^\*\*Cite it:\*\* .*\n", "", read(root, "README.md"), flags=re.M)
    line = "**Cite it:** [doi:%s](https://doi.org/%s), or press \"Cite this repository\" on GitHub.\n" % (doi, doi)
    write(root, "CITATION.cff", replace_once(cite, r"^version: ", "doi: %s\nversion: " % doi, "CITATION.cff"))
    write(root, "README.md", replace_once(readme, r"^\*\*License:\*\*", line.replace("\n", "  \n") + "**License:**", "README.md"))


def main(argv):
    if len(argv) == 2 and argv[0] == "doi":
        set_doi(ROOT, argv[1])
        print("CITATION.cff and README.md name %s now." % argv[1])
        return 0
    if not argv or argv[0] not in KINDS:
        print(__doc__)
        return 2
    label = argv[argv.index("--label") + 1] if "--label" in argv else ""
    old, new = bump(ROOT, argv[0], label, dry_run="--dry-run" in argv)
    print("%s %s to %s" % ("Would move" if "--dry-run" in argv else "Moved", old, new))
    if "--dry-run" not in argv:
        print("Next: run the tests, then")
        print('  git commit -m "Release %s: %s" -m "Assisted-by: Claude (Anthropic)"' % (new, label or argv[0]))
        print("  git tag v%s" % new)
        print("  git push && git push --tags")
        if argv[0] in ("suite", "tier"):
            print("This is a milestone: python3 tools/make_release.py makes the files and the text for a GitHub Release.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
