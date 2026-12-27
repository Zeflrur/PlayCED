# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Check the docs: links, pictures, formatting, the shared status block and that no approved idea is lost.

--write copies the status block from ROADMAP.md and records new or longer idea sections. The rules are in CONTRIBUTING.md."""
import argparse
import html
import json
import os
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import unquote, urlsplit

_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_INLINE_CODE = re.compile(r"(`+).*?\1")
_HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$")
_SETEXT = re.compile(r"^ {0,3}(=+|-+)\s*$")
_LINK_END = re.compile(r"(?<!\\)\]\(")
_HTML_ID = re.compile(r"<[a-z][^>]*?\s(?:id|name)\s*=\s*(['\"])(.*?)\1", re.I)
_REF_DEF = re.compile(r"^\s{0,3}\[([^\]]+)\]:\s*(<[^>]+>|\S+)")
_REF_USE = re.compile(r"(!?)\[([^\]]+)\](?:\[([^\]]*)\])?(?!\s*\()")
_HTML_ATTR = re.compile(r"<(img|a)\b[^>]*?\b(src|href)\s*=\s*(['\"])(.*?)\3", re.I)


def _mask_fences(text):
    lines = text.splitlines(keepends=True)
    in_fence = None
    for index, line in enumerate(lines):
        match = _FENCE.match(line)
        if in_fence:
            if match and match.group(1)[0] == in_fence[0] and len(match.group(1)) >= len(in_fence):
                in_fence = None
            lines[index] = "\n" if line.endswith("\n") else ""
        elif match:
            in_fence = match.group(1)
            lines[index] = "\n" if line.endswith("\n") else ""
    text = "".join(lines)
    return re.sub(r"<!--.*?-->", lambda m: re.sub(r"[^\n]", " ", m.group()), text, flags=re.S)

def _mask_code(text):
    text = _mask_fences(text)
    return _INLINE_CODE.sub(lambda m: re.sub(r"[^\n]", " ", m.group()), text)


def _heading_text(text):
    """The heading as GitHub renders it; code spans keep their text literally."""
    parts = re.split(r"(`+)(.+?)\1", text)   # [plain, ticks, code, plain, ...]
    for index in range(0, len(parts), 3):
        plain = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", parts[index])
        plain = re.sub(r"<[^>]+>", "", plain)
        plain = re.sub(r"(?<!\w)(_{1,3})(?=\S)(.+?)(?<=\S)\1(?!\w)", r"\2", plain)
        parts[index] = html.unescape(plain)
    return "".join(part for index, part in enumerate(parts) if index % 3 != 1).strip()


def github_slug(text):
    """GitHub-style heading slug: keeps letters, numbers, hyphens and underscores."""
    return "".join(
        "-" if char == " " else char
        for char in _heading_text(text).lower()
        if char in " -_" or unicodedata.category(char)[0] in "LMN")


def _anchors(text):
    clean = _mask_fences(text)
    lines = clean.splitlines()
    anchors = {m.group(2) for m in _HTML_ID.finditer(_mask_code(text))}
    counts = {}
    previous = None
    for line in lines:
        match = _HEADING.match(line)
        if match:
            heading = match.group(2)
        elif previous is not None and _SETEXT.match(line):
            heading = previous
        else:
            previous = line.strip() if line.strip() else None
            continue
        slug = github_slug(heading)
        unique = slug
        while unique in counts:
            counts[slug] += 1
            unique = f"{slug}-{counts[slug]}"
        counts[unique] = 0
        anchors.add(unique)
        previous = None
    return anchors


def _destinations(text):
    clean = _mask_code(text)
    lines = clean.splitlines()
    references = {}
    for line in lines:
        definition = _REF_DEF.match(line)
        if definition:
            raw = definition.group(2)
            dest = raw[1:-1] if raw.startswith("<") else raw
            label = " ".join(definition.group(1).lower().split())
            references[label] = dest
    for match in _LINK_END.finditer(clean):
        # Walk back to the matching "[", so badges and wrapped link text are seen.
        depth, opening = 1, match.start()
        while depth and opening > 0 and clean[opening - 1:opening + 1] != "\n\n":
            opening -= 1
            depth += {"]": 1, "[": -1}.get(clean[opening], 0)
        if depth:
            continue
        line_end = clean.find("\n", match.end())
        rest = clean[match.end():line_end if line_end >= 0 else len(clean)]
        depth = 1
        for pos, char in enumerate(rest):
            depth += {"(": 1, ")": -1}.get(char, 0)
            if not depth:
                break
        if depth:
            continue
        raw = rest[:pos].strip()
        if raw.startswith("<") and ">" in raw:
            dest = raw[1:raw.index(">")]
        else:
            dest = re.split(r"\s+['\"]", raw, maxsplit=1)[0]
        yield clean.count("\n", 0, match.start()) + 1, dest, clean[opening - 1:opening] == "!"
    for line_no, line in enumerate(lines, 1):
        if not _REF_DEF.match(line):
            for match in _REF_USE.finditer(line):
                label = " ".join((match.group(3) or match.group(2)).lower().split())
                if label in references:
                    yield line_no, references[label], bool(match.group(1))
        for tag in _HTML_ATTR.finditer(line):
            yield line_no, tag.group(4), tag.group(1).lower() == "img"


def check_docs(root):
    """Return deterministic diagnostics for Markdown files in root and docs/."""
    root = Path(root).resolve()
    markdown = sorted(set(root.glob("*.md")) | set((root / "docs").glob("*.md")))
    contents = {path: path.read_text(encoding="utf-8") for path in markdown}
    anchors = {path: _anchors(text) for path, text in contents.items()}
    problems = []
    for source in markdown:
        for line_no, destination, is_image in _destinations(contents[source]):
            destination = html.unescape(destination).strip()
            if not destination or destination.startswith("#") or destination.startswith("//"):
                if destination.startswith("#"):
                    fragment = unquote(destination[1:])
                    if fragment and fragment not in anchors[source]:
                        problems.append(f"{source.relative_to(root)}:{line_no}: missing anchor #{fragment}")
                continue
            parsed = urlsplit(destination)
            if parsed.scheme or parsed.netloc:
                continue
            rel = unquote(parsed.path)
            if not rel:
                target = source
            else:
                # "/docs/a.md" is relative to the repository root on GitHub.
                target = (root / rel.lstrip("/") if rel.startswith("/") else source.parent / rel).resolve()
            try:
                target.relative_to(root)
            except ValueError:
                problems.append(f"{source.relative_to(root)}:{line_no}: link escapes repository: {destination}")
                continue
            if not target.exists():
                kind = "missing image" if is_image else "missing file"
                problems.append(f"{source.relative_to(root)}:{line_no}: {kind}: {destination}")
                continue
            if parsed.fragment and target.suffix.lower() == ".md":
                target_anchors = anchors.get(target)
                if target_anchors is None and target.is_file():
                    target_anchors = _anchors(target.read_text(encoding="utf-8"))
                fragment = unquote(parsed.fragment)
                if fragment and (target_anchors is None or fragment not in target_anchors):
                    problems.append(f"{source.relative_to(root)}:{line_no}: missing anchor {destination}")
    return sorted(set(problems))


STATUS = re.compile(r"<!-- status:start.*?<!-- status:end -->", re.S)
STATUS_COPIES = ("README.md", "IDEAS.md")
KEPT = "docs/KEPT_IDEAS.txt"
FORMATTED = ("README.md", "ROADMAP.md", "IDEAS.md", "FEATURES.md", "KNOWN_ISSUES.md", "CONTRIBUTING.md", "HANDOFF_PASSOFF.md", "SOURCES.md")
_CHAT = re.compile(r"\b(Here is an? .*you can|Here are some|Certainly[,!]|As requested|Let me know if|Hope this helps|as an AI|un-sanitized)\b|\(yours\)", re.I)
_TEX = re.compile(r"\\(eta|epsilon|vert|delta|hat|frac|theta|cdot|times)\b|\\%")


def _cells(line):
    return len(re.split(r"(?<!\\)\|", line.rstrip()))


def check_format(name, text):
    """Formatting that GitHub shows wrongly, and leftovers from pasted chats."""
    problems, lines, raw = [], _mask_code(text).split("\n"), text.split("\n")
    for i, line in enumerate(lines):
        before = lines[i - 1] if i else ""
        def bad(what):
            problems.append(f"{name}:{i + 1}: {what}")
        if line.lstrip().startswith("\u2022"):
            bad("pasted bullet; use '- '")
        if raw[i].endswith(" ") and line.strip():
            bad("spaces at the end of the line")
        if _CHAT.search(line):
            bad("chat phrase left in: " + _CHAT.search(line).group())
        if _TEX.search(line):
            bad("maths code; use ordinary characters")
        if line.startswith("|") and before.startswith("|") and _cells(line) != _cells(before):
            bad("table row with a different number of cells")
        if name in ("ROADMAP.md", "IDEAS.md") and i and ((_HEADING.match(line) and before.strip()) or (_HEADING.match(before) and line.strip())):
            bad("no blank line around a heading")
    return problems


def idea_sections(text):
    """Words in each numbered section of IDEAS.md, subsections counted on their own."""
    parts = re.split(r"(?m)^#{2,4} (\d+(?:\.\d+)*)\.? (.*)$", text)
    return {parts[i]: (len(re.findall(r"\w+", parts[i + 2])), parts[i + 1]) for i in range(1, len(parts), 3)}


def _kept(root):
    path = root / KEPT
    rows = [line.split(" | ", 2) for line in path.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")] if path.exists() else []
    return {number: (int(words), title) for number, words, title in rows}


def _section(text, number):
    match = re.search(r"(?ms)^#+ " + re.escape(number) + r" .*?\n(.*?)(?=^#|\Z)", text)
    return match.group(1).strip() if match else None


def check_content(root):
    """Status copies, the newest feature, pictures of features, and ideas that must stay."""
    root, problems = Path(root), []
    text = {name: (root / name).read_text(encoding="utf-8") for name in FORMATTED + ("CHANGELOG.md",)}
    for name in FORMATTED:
        problems += check_format(name, text[name])
    source = STATUS.search(text["ROADMAP.md"])
    if not source:
        return problems + ["ROADMAP.md: the status block is missing"]
    for name in STATUS_COPIES:
        copy = STATUS.search(text[name])
        if not copy or copy.group() != source.group():
            problems.append(f"{name}: the status block differs from ROADMAP.md; run tools/check_docs.py --write")
    newest = re.search(r"(?m)^## (\d+\.\d+\.\d+\.0) ", text["CHANGELOG.md"])
    if newest and newest.group(1) not in source.group():
        problems.append(f"ROADMAP.md: 'Recently added' does not mention {newest.group(1)}")
    for part in re.split(r"(?m)^(?=#{2,3} )", text["FEATURES.md"])[1:]:
        if "![" not in part and "**No picture:**" not in part:
            problems.append("FEATURES.md: no picture, and no reason, under " + part.split("\n")[0].strip("# "))
    now = idea_sections(text["IDEAS.md"])
    kept = _kept(root)
    for number, (words, title) in kept.items():
        if number not in now:
            problems.append(f"IDEAS.md: section {number} ({title}) is gone")
        elif now[number][0] < words:
            problems.append(f"IDEAS.md: section {number} ({title}) shrank from {words} to {now[number][0]} words")
    problems += [f"{KEPT}: section {number} is not recorded; run tools/check_docs.py --write" for number in now if number not in kept]
    if not _section(text["IDEAS.md"], "16.3") or _section(text["IDEAS.md"], "16.3") != _section(text["ROADMAP.md"], "16.3"):
        problems.append("ROADMAP.md: section 16.3 must be present and the same as in IDEAS.md")
    return problems


def _links(text):
    """Every web address in a text, written one way."""
    found = re.findall(r"\]\((https://(?:[^()\s]|\([^()\s]*\))+)\)|(?:doi:|https://doi\.org/)(10\.\d{4,9}/[^\s,;\]]+)|arXiv:((?:[a-z-]+/)?\d[\d.]*\d)", text)
    return {(a or (b and "https://doi.org/" + b.rstrip(".")) or "https://arxiv.org/abs/" + c).replace("%28", "(").replace("%29", ")").rstrip("/") for a, b, c in found}


def check_citations(root):
    """The gate of a release: the citation page (data/citations.json) and SOURCES.md name the same works, and the page says which
    version this is, how many releases there were, and who worked on the last one."""
    root, problems = Path(root), []
    text = {name: (root / name).read_text(encoding="utf-8") for name in ("SOURCES.md", "IDEAS.md", "CHANGELOG.md", "CITATION.cff")}
    data = json.loads((root / "data" / "citations.json").read_text(encoding="utf-8"))
    ours = ("https://github.com/Zeflrur/PlayCED", "https://www.packomania.com/cci/txt/")      # this project, and the tables of a page that is named
    shown = _links("\n".join(t for w in data["works"] for t in w["list"]))
    named = {u for u in _links(text["SOURCES.md"]) if not u.startswith(ours)}
    problems += ["data/citations.json: SOURCES.md also names " + u for u in sorted(named - shown)]
    problems += ["SOURCES.md: the citation page also names " + u for u in sorted(shown - named - _links(text["IDEAS.md"]))]
    problems += ["data/citations.json: %s is not in the order of the alphabet" % t[:40] for w in data["works"] for a, t in zip(w["list"], w["list"][1:]) if a.strip("*").lower() > t.strip("*").lower()]
    releases, version = re.findall(r"(?m)^## (\d[\d.]*) - (\S+)", text["CHANGELOG.md"]), re.search(r"(?m)^version: (\S+)", text["CITATION.cff"]).group(1)
    if (data["version"], data["released"], data["releases"]) != (releases[0][0], releases[0][1], len(releases)) or data["version"] != version:
        problems.append("data/citations.json: it says %s of %s, release number %d; the changelog says %s of %s, number %d" % (data["version"], data["released"], data["releases"], releases[0][0], releases[0][1], len(releases)))
    if not data.get("by"):
        problems.append("data/citations.json: nobody is named for the last release; see tools/bump_version.py --by")
    elif data["by"] != "Zeflrur" and not any(w["model"] == data["by"] and w["to"] == data["version"] for h in data["helpers"] for w in h["worked"]):
        problems.append("data/citations.json: %s made the last release, but its entry does not say so" % data["by"])
    return problems


def check_record(root):
    """What a Release waits for besides: Zeflrur has said that the record of AI models is complete (tools/find_models.py)."""
    record = json.loads((Path(root) / "data" / "citations.json").read_text(encoding="utf-8")).get("record") or {}
    if record.get("complete") is True and not record.get("missing"):
        return []
    return ["The record of AI models is not complete: " + t for t in record.get("missing") or ["Zeflrur has not said yet that it is. See tools/find_models.py --status"]]


def write_docs(root):
    """Copy the status block and record sections that are new or longer. Never lowers a recorded size."""
    root = Path(root)
    block = STATUS.search((root / "ROADMAP.md").read_text(encoding="utf-8")).group()
    for name in STATUS_COPIES:
        text = (root / name).read_text(encoding="utf-8")
        (root / name).write_text(STATUS.sub(lambda _: block, text), encoding="utf-8")
    kept = _kept(root)
    for number, (words, title) in idea_sections((root / "IDEAS.md").read_text(encoding="utf-8")).items():
        if words > kept.get(number, (-1, ""))[0]:
            kept[number] = (words, title)
    order = sorted(kept, key=lambda n: [int(p) for p in n.split(".")])
    head = "# Words in each section of IDEAS.md. A check fails if a section disappears or shrinks.\n# Only the maintainer lowers or deletes a line, and the changelog says so. Written by tools/check_docs.py --write.\n"
    (root / KEPT).write_text(head + "".join(f"{n} | {kept[n][0]} | {kept[n][1]}\n" for n in order), encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[1]),
                        help="repository root (default: parent of tools/)")
    parser.add_argument("--check", action="store_true", help="check links (accepted for consistency with repo tools)")
    parser.add_argument("--write", action="store_true", help="update the copied status block and the list of kept ideas, then check")
    args = parser.parse_args(argv)
    if args.write:
        write_docs(args.root)
    problems = check_docs(args.root) + check_content(args.root) + check_citations(args.root)
    if problems:
        print("Documentation check failed:", file=sys.stderr)
        for problem in problems:
            print(" - " + problem, file=sys.stderr)
        return 1
    print("Docs verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
