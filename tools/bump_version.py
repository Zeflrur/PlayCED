#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Give a change its release number.

  python3 tools/bump_version.py KIND --by WHO [--label TEXT] [--dry-run]
  python3 tools/bump_version.py doi 10.5281/zenodo.NUMBER

KIND is suite, tier, feature or fix (see CONTRIBUTING, "Release numbers"). It sets VERSION in the three apps and the
version in the README, the handoff note and CITATION.cff, and files the changelog's "Unreleased" entries under the new number.
It never runs git; it prints the commands.

WHO is the AI model that wrote the change, such as "Claude Opus 5.6", or "Zeflrur" for work done by hand. It goes to the citation page
(data/citations.json), so that everyone can see which model worked on which release.

The second line is for the DOI that Zenodo gives the project: it goes into CITATION.cff and the README. Take the one for all versions.
"""
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPS = ("fdip_host.py", "fdip_sandbox.py", "fdip_launcher.py")
KINDS = ("suite", "tier", "feature", "fix")
CITATIONS = "data/citations.json"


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


def bump(root, kind, label="", today=None, dry_run=False, by="Zeflrur"):
    today = today or datetime.date.today().isoformat()
    old = current_version(root)
    new = next_version(old, kind)
    edits = {}
    for app in APPS:
        edits[app] = replace_once(read(root, app), r'^VERSION = "[^"]+"', 'VERSION = "%s"' % new, app)
    edits["README.md"] = replace_once(read(root, "README.md"), r"\(v\d+(?:\.\d+)+\)\*\*", "(v%s)**" % new, "README.md")
    edits["HANDOFF_PASSOFF.md"] = replace_once(read(root, "HANDOFF_PASSOFF.md"), r"Version \d+(?:\.\d+)+\.",
                                               "Version %s." % new, "HANDOFF_PASSOFF.md")
    cff = replace_once(read(root, "CITATION.cff"), r"^version: .*$", "version: %s" % new, "CITATION.cff")
    edits["CITATION.cff"] = replace_once(cff, r"^date-released: .*$", "date-released: %s" % today, "CITATION.cff")
    edits["CHANGELOG.md"] = release_changelog(read(root, "CHANGELOG.md"), new, today, label)
    if os.path.exists(os.path.join(root, CITATIONS)):
        edits[CITATIONS] = cite(root, by, new, today)
    if not dry_run:
        for rel, text in edits.items():
            write(root, rel, text)
    return old, new


def cite(root, by, version, today):
    """The new release on the citation page: its number, its date, and who worked on it."""
    data = json.loads(read(root, CITATIONS))
    data.update(version=version, released=today, releases=data["releases"] + 1, by=by)
    if by != "Zeflrur":
        helper = next((h for h in data["helpers"] if any(re.match(re.escape(n) + r"\b", by) for n in h.get("called", [h["name"]]))), None)
        if not helper:
            raise SystemExit("%s names no helper called %r. Add who makes it, and how to cite it, first." % (CITATIONS, by))
        row = next((w for w in helper["worked"] if w["model"] == by), None)
        if row is None:
            row = {"model": by, "from": version, "to": version, "releases": 0}
            helper["worked"].append(row)
        row.update(to=version, releases=row["releases"] + 1)
    return json.dumps(data, ensure_ascii=False, indent=1) + "\n"


def maker_of(root, by):
    return next((h["maker"] for h in json.loads(read(root, CITATIONS))["helpers"] if any(w["model"] == by for w in h["worked"])), "")


def set_doi(root, doi):
    """The name under which the project can always be found: https://doi.org/DOI."""
    if not re.fullmatch(r"10\.\d{4,9}/[\w.()/:-]+", doi):
        raise SystemExit("A DOI looks like 10.5281/zenodo.1234567, without https://doi.org/")
    cff, readme = re.sub(r"^doi: .*\n", "", read(root, "CITATION.cff"), flags=re.M), re.sub(r"^\*\*Cite it:\*\* .*\n", "", read(root, "README.md"), flags=re.M)
    line = "**Cite it:** [doi:%s](https://doi.org/%s), or press \"Cite this repository\" on GitHub.\n" % (doi, doi)
    write(root, "CITATION.cff", replace_once(cff, r"^version: ", "doi: %s\nversion: " % doi, "CITATION.cff"))
    if os.path.exists(os.path.join(root, CITATIONS)):
        write(root, CITATIONS, json.dumps(dict(json.loads(read(root, CITATIONS)), doi=doi), ensure_ascii=False, indent=1) + "\n")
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
    by = argv[argv.index("--by") + 1] if "--by" in argv[:-1] else ""
    if not by:
        raise SystemExit("Who worked on it? Add --by \"Claude Opus 5.6\" (the model that wrote it), or --by Zeflrur for work done by hand.")
    old, new = bump(ROOT, argv[0], label, dry_run="--dry-run" in argv, by=by)
    print("%s %s to %s" % ("Would move" if "--dry-run" in argv else "Moved", old, new))
    if "--dry-run" not in argv:
        print("Next: run the tests, then")
        print('  git commit -m "Release %s: %s"%s' % (new, label or argv[0], "" if by == "Zeflrur" else ' -m "Assisted-by: %s (%s)"' % (by, maker_of(ROOT, by))))
        print("  git tag v%s" % new)
        print("  git push && git push --tags")
        if argv[0] in ("suite", "tier"):
            print("This is a milestone: python3 tools/make_release.py makes the files and the text for a GitHub Release.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
