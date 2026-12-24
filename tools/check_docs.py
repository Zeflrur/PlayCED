# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Check relative Markdown links, heading fragments, and image files."""
import argparse
import html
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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[1]),
                        help="repository root (default: parent of tools/)")
    parser.add_argument("--check", action="store_true", help="check links (accepted for consistency with repo tools)")
    args = parser.parse_args(argv)
    problems = check_docs(args.root)
    if problems:
        print("Documentation link check failed:", file=sys.stderr)
        for problem in problems:
            print(" - " + problem, file=sys.stderr)
        return 1
    print("Docs links verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
