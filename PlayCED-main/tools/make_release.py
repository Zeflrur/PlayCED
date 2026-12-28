#!/usr/bin/env python3
# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Everything a GitHub Release needs, in one folder.

  python3 tools/make_release.py [--since VERSION] [--out DIR]

It takes the last commit, not what lies around unfinished, and writes to dist/VERSION/: the two single-file programs, their SHA-256
checksums, and RELEASE_NOTES.md. The notes come from data/news.json: what a person would notice since the last Release (--since, or
everything). It publishes nothing; it prints the steps. It makes nothing while the citation page or the
record of AI models (tools/find_models.py --status) is not complete.
"""
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_docs  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = (("fdip_standalone.py", "playced-%s.py", "All of PlayCED in one file, without the pictures of \"What's new\""),
         ("fdip_sandbox_standalone.py", "playced-sandbox-%s.py", "The sandbox alone, to test a plugin"))


def numbers(version):
    return tuple(int(p) for p in version.split("."))


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True).stdout


def notes(version, title, entries, files, source):
    lines = ["**This is a pre-release.** It works and is tested, and it can still change before 1.0." if numbers(version) < (1, 0, 0, 0) else "", "",
             "PlayCED shows how many units fit into a container and where, how good that layout is, and writes cut files. It is free, runs on your own computer and sends nothing anywhere.", "", "## What is new", ""]
    for e in entries:
        lines.append("- **%s.** %s ([more](%s/blob/v%s/FEATURES.md#%s))" % (e["title"].rstrip("."), " ".join(e["text"]), source, version, e["more"]))
    lines += ["", "## Start it", "", "You need Python 3.8 or newer and a browser. Nothing else has to be installed.", "",
              "- **All of it:** download \"Source code (zip)\" below, unpack it, and run `python3 fdip_launcher.py` in that folder.",
              "- **One file:** download `%s` and run `python3 %s`." % (files[0][0], files[0][0]), "", "## Files", "", "| File | What it is | SHA-256 |", "|---|---|---|"]
    lines += ["| `%s` | %s | `%s` |" % f for f in files]
    lines += ["", "Every change is in the [changelog](%s/blob/v%s/CHANGELOG.md), and what does not work yet in the [known issues](%s/blob/v%s/KNOWN_ISSUES.md). License: AGPL-3.0-or-later." % (source, version, source, version), ""]
    return "\n".join(lines).lstrip("\n")


def make(since=None, out=None):
    if git("status", "--porcelain").strip():
        raise SystemExit("There are changes that are not committed. Commit them first, so that the Release is what the tag says.")
    wrong = check_docs.check_citations(ROOT) + check_docs.check_record(ROOT)
    if wrong:
        raise SystemExit("The citation page is not ready for a Release:\n  " + "\n  ".join(wrong))
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(fileobj=io.BytesIO(git("archive", "--format=tar", "HEAD"))) as tar:
            tar.extractall(tmp, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))
        read = lambda name: Path(tmp, name).read_text(encoding="utf-8")
        version = re.search(r'^VERSION = "([^"]+)"', read("fdip_host.py"), re.M).group(1)
        source = re.search(r"^repository-code: (\S+)", read("CITATION.cff"), re.M).group(1)
        heading = re.search(r"^## %s - \S+(?: - (.+))?$" % re.escape(version), read("CHANGELOG.md"), re.M)
        if not heading:
            raise SystemExit("The changelog has no entry for %s." % version)
        title = re.sub(r"^Tier: ", "", heading.group(1) or "").strip()
        subprocess.run([sys.executable, "bundle_fdip.py"], cwd=tmp, check=True, capture_output=True)
        folder = os.path.join(out or os.path.join(ROOT, "dist"), version)
        shutil.rmtree(folder, ignore_errors=True)
        os.makedirs(folder)
        files = []
        for made, name, what in FILES:
            name = name % version
            shutil.copyfile(os.path.join(tmp, made), os.path.join(folder, name))
            with open(os.path.join(folder, name), "rb") as f:
                files.append((name, what, hashlib.sha256(f.read()).hexdigest()))
        with open(os.path.join(tmp, "data", "news.json"), encoding="utf-8") as f:
            entries = [e for e in json.load(f)["entries"] if numbers(e["version"]) <= numbers(version) and (since is None or numbers(e["version"]) > numbers(since))]
    for name, text in (("SHA256SUMS.txt", "".join("%s  %s\n" % (sha, name) for name, _, sha in files)), ("RELEASE_NOTES.md", notes(version, title, entries, files, source))):
        with open(os.path.join(folder, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return version, title, folder, source


def main(argv):
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    value = lambda key: argv[argv.index(key) + 1] if key in argv else None
    version, title, folder, source = make(value("--since"), value("--out"))
    tagged = ("v" + version) in git("tag", "--points-at", "HEAD").decode().split()
    print("Made %s\n" % folder)
    if not tagged:
        print("The last commit has no tag v%s yet: git tag v%s && git push --tags\n" % (version, version))
    print("Before that: open PlayCED and read its citation page once (Home, \"Citations\"). What a Release says about others stays.\n")
    print("To publish it (only you can do that):")
    print("  1. Open %s/releases/new?tag=v%s" % (source, version))
    print("  2. Title: PlayCED %s%s" % (version, ": " + title if title else ""))
    print("  3. Paste RELEASE_NOTES.md into the text, and drop the other files of the folder below it.")
    print("  4. Tick \"Set as a pre-release\" and press \"Publish release\"." if numbers(version) < (1, 0, 0, 0) else "  4. Press \"Publish release\".")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
