#!/usr/bin/env python3
# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Record prompts, ideas, model attributions, and built-on lineage in data/prompt_log.json."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LEDGER = ROOT / "data" / "prompt_log.json"
DEFAULT_CITATIONS = ROOT / "data" / "citations.json"
ID_RE = re.compile(r"^PL-\d{4,}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
VALID_KINDS = ("request", "brainstorm", "review", "implementation", "audit", "release", "note")


def load_ledger(path: Path) -> dict:
    if not path.exists():
        return {"schemaVersion": 1, "entries": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
        raise ValueError(f"Invalid prompt ledger format: {path}")
    return data


def save_ledger(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def next_id(entries: list[dict]) -> str:
    hi = 0
    for e in entries:
        eid = str(e.get("id", ""))
        m = re.match(r"^PL-(\d+)$", eid)
        if m:
            hi = max(hi, int(m.group(1)))
    return f"PL-{hi + 1:04d}"


def normalize_list(values: list[str] | None) -> list[str]:
    out: list[str] = []
    for raw in values or []:
        for part in raw.split(","):
            s = part.strip()
            if s and s not in out:
                out.append(s)
    return out


def validate_ledger(data: dict) -> list[str]:
    issues: list[str] = []
    if data.get("schemaVersion") != 1:
        issues.append(f"Expected schemaVersion 1, got {data.get('schemaVersion')!r}")
    entries = data.get("entries")
    if not isinstance(entries, list):
        return ["'entries' must be a list"]

    by_id: dict[str, dict] = {}
    for i, e in enumerate(entries):
        if not isinstance(e, dict):
            issues.append(f"Entry #{i} is not an object")
            continue
        eid = e.get("id", "")
        if not isinstance(eid, str) or not ID_RE.match(eid):
            issues.append(f"Entry #{i} has invalid id {eid!r} (expected PL-NNNN)")
            continue
        if eid in by_id:
            issues.append(f"Duplicate entry id {eid}")
            continue
        by_id[eid] = e
        for field in ("date", "from", "to", "kind", "summary"):
            if not isinstance(e.get(field), str) or not e[field].strip():
                issues.append(f"{eid}: missing or empty '{field}'")
        d = str(e.get("date", ""))
        if d and not DATE_RE.match(d):
            issues.append(f"{eid}: invalid date {d!r} (expected YYYY-MM-DD)")
        kind = e.get("kind", "")
        if kind and kind not in VALID_KINDS:
            issues.append(f"{eid}: unknown kind {kind!r} (expected one of {', '.join(VALID_KINDS)})")
        built_on = e.get("built_on", [])
        if not isinstance(built_on, list) or not all(isinstance(x, str) for x in built_on):
            issues.append(f"{eid}: 'built_on' must be a list of PL-NNNN ids")

    for eid, e in by_id.items():
        for ref in e.get("built_on", []):
            if ref == eid:
                issues.append(f"{eid}: cannot reference itself in built_on")
            elif ref not in by_id:
                issues.append(f"{eid}: dangling built_on reference {ref!r}")

    # Cycle detection (white=0, gray=1, black=2)
    color: dict[str, int] = {}

    def dfs(node: str) -> None:
        color[node] = 1
        for dep in by_id[node].get("built_on", []):
            if dep not in by_id:
                continue
            state = color.get(dep, 0)
            if state == 1:
                issues.append(f"Cycle detected involving {node} -> {dep}")
            elif state == 0:
                dfs(dep)
        color[node] = 2

    for eid in by_id:
        if color.get(eid, 0) == 0:
            dfs(eid)

    return issues


def cmd_add(args: argparse.Namespace) -> int:
    path = Path(args.file)
    data = load_ledger(path)
    entries = data["entries"]
    built_on = normalize_list(args.built_on)
    by_id = {e.get("id") for e in entries}
    for ref in built_on:
        if ref not in by_id:
            print(f"Error: built_on reference '{ref}' does not exist in {path}", file=sys.stderr)
            return 2

    entry = {
        "id": next_id(entries),
        "date": args.date or dt.date.today().isoformat(),
        "from": args.sender.strip(),
        "to": args.recipient.strip(),
        "release": (args.release or "").strip(),
        "kind": args.kind,
        "summary": args.summary.strip(),
        "prompt": (args.prompt or "").strip(),
        "output": (args.output or "").strip(),
        "built_on": built_on,
    }
    if args.commit:
        entry["commit"] = args.commit.strip()
    if args.ideas:
        entry["ideas"] = normalize_list(args.ideas)
    if args.note:
        entry["note"] = args.note.strip()

    entries.append(entry)
    issues = validate_ledger(data)
    if issues:
        for msg in issues:
            print(f"Validation error: {msg}", file=sys.stderr)
        return 1
    save_ledger(path, data)
    print(json.dumps(entry, indent=1, ensure_ascii=False))
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    data = load_ledger(Path(args.file))
    entries = data["entries"]
    if args.recipient:
        needle = args.recipient.lower()
        entries = [e for e in entries if needle in str(e.get("to", "")).lower()]
    if args.release:
        needle = args.release.lower()
        entries = [e for e in entries if needle in str(e.get("release", "")).lower()]
    if args.kind:
        entries = [e for e in entries if e.get("kind") == args.kind]
    if args.json:
        print(json.dumps(entries, indent=1, ensure_ascii=False))
        return 0
    if not entries:
        print("No matching prompt ledger entries.")
        return 0
    for e in entries:
        rel = f" [{e['release']}]" if e.get("release") else ""
        deps = f" <- {', '.join(e['built_on'])}" if e.get("built_on") else ""
        print(f"{e['id']}  {e['date']}  {e['from']} -> {e['to']}{rel} ({e['kind']}): {e['summary']}{deps}")
    return 0


def cmd_lineage(args: argparse.Namespace) -> int:
    data = load_ledger(Path(args.file))
    entries = data["entries"]
    by_id = {e["id"]: e for e in entries if isinstance(e, dict) and "id" in e}
    target = args.entry_id.strip()
    if target not in by_id:
        print(f"Error: entry '{target}' not found.", file=sys.stderr)
        return 2
    children: dict[str, list[str]] = {eid: [] for eid in by_id}
    for eid, e in by_id.items():
        for ref in e.get("built_on", []):
            if ref in children:
                children[ref].append(eid)

    def show_ancestors(eid: str, depth: int = 0) -> None:
        e = by_id[eid]
        prefix = "  " * depth + ("└─ " if depth else "")
        rel = f" [{e['release']}]" if e.get("release") else ""
        print(f"{prefix}{eid} ({e['date']}, {e['to']}{rel}): {e['summary']}")
        for dep in e.get("built_on", []):
            if dep in by_id:
                show_ancestors(dep, depth + 1)

    def show_descendants(eid: str, depth: int = 0) -> None:
        for ch in children.get(eid, []):
            e = by_id[ch]
            prefix = "  " * depth + "├─ "
            rel = f" [{e['release']}]" if e.get("release") else ""
            print(f"{prefix}{ch} ({e['date']}, {e['to']}{rel}): {e['summary']}")
            show_descendants(ch, depth + 1)

    print("Upstream (built on):")
    show_ancestors(target)
    print("\nDownstream (built from this):")
    if children.get(target):
        show_descendants(target)
    else:
        print("  (none)")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    path = Path(args.file)
    try:
        data = load_ledger(path)
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    issues = validate_ledger(data)
    if issues:
        for msg in issues:
            print(f"FAIL: {msg}", file=sys.stderr)
        return 1
    print(f"OK: {path.name} ({len(data['entries'])} entries, valid lineage)")
    return 0


def summarize_by_model(data: dict) -> dict[str, dict]:
    summary: dict[str, dict] = {}
    for e in data.get("entries", []):
        model = str(e.get("to", "unknown")).strip()
        row = summary.setdefault(model, {"entries": 0, "releases": [], "kinds": {}})
        row["entries"] += 1
        rel = str(e.get("release", "")).strip()
        if rel and rel not in row["releases"]:
            row["releases"].append(rel)
        kind = str(e.get("kind", "note"))
        row["kinds"][kind] = row["kinds"].get(kind, 0) + 1
    return summary


def cmd_sync_citations(args: argparse.Namespace) -> int:
    ledger_path = Path(args.file)
    cit_path = Path(args.citations)
    data = load_ledger(ledger_path)
    issues = validate_ledger(data)
    if issues:
        for msg in issues:
            print(f"FAIL: {msg}", file=sys.stderr)
        return 1
    summary = summarize_by_model(data)
    print(f"Prompt ledger summary ({len(data['entries'])} entries):")
    for model, row in summary.items():
        rels = ", ".join(row["releases"]) if row["releases"] else "—"
        print(f"  - {model}: {row['entries']} entry(ies) | releases: {rels}")
    if not cit_path.exists():
        print(f"Citations file not found: {cit_path}", file=sys.stderr)
        return 1
    cit = json.loads(cit_path.read_text(encoding="utf-8"))
    if args.write:
        # Never flip record.complete — only Zeflrur sets --complete in find_models.py.
        cit["promptLedger"] = {
            "path": "data/prompt_log.json",
            "entryCount": len(data["entries"]),
            "models": summary,
        }
        cit_path.write_text(json.dumps(cit, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Updated promptLedger summary in {cit_path} (record.complete left unchanged: {cit.get('record', {}).get('complete')}).")
    else:
        print(f"Dry run (pass --write to record promptLedger summary in {cit_path.name}; record.complete={cit.get('record', {}).get('complete')}).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="PlayCED maintainer prompt & attribution ledger.")
    p.add_argument("--file", default=str(DEFAULT_LEDGER), help="Path to prompt_log.json")
    sub = p.add_subparsers(dest="cmd", required=True)

    pa = sub.add_parser("add", help="Append a new PL-NNNN entry")
    pa.add_argument("--from", dest="sender", default="Zeflrur", help="Who sent the prompt/idea")
    pa.add_argument("--to", dest="recipient", required=True, help="Model or person credited")
    pa.add_argument("--release", default="", help="Release version (e.g. 0.9.3.0)")
    pa.add_argument("--kind", choices=VALID_KINDS, default="request")
    pa.add_argument("--summary", required=True, help="Short one-line summary")
    pa.add_argument("--prompt", default="", help="Prompt or idea text (or concise paraphrase)")
    pa.add_argument("--output", default="", help="What was delivered")
    pa.add_argument("--built-on", action="append", default=[], help="Upstream PL-NNNN id(s)")
    pa.add_argument("--date", default="", help="ISO date YYYY-MM-DD (defaults to today)")
    pa.add_argument("--commit", default="", help="Git commit hash or tag")
    pa.add_argument("--ideas", action="append", default=[], help="IDEAS.md / ROADMAP.md refs")
    pa.add_argument("--note", default="", help="Optional provenance note")
    pa.set_defaults(func=cmd_add)

    pl = sub.add_parser("list", help="List ledger entries")
    pl.add_argument("--to", dest="recipient", default="")
    pl.add_argument("--release", default="")
    pl.add_argument("--kind", default="")
    pl.add_argument("--json", action="store_true")
    pl.set_defaults(func=cmd_list)

    pg = sub.add_parser("lineage", help="Show upstream and downstream provenance for an entry")
    pg.add_argument("entry_id", help="PL-NNNN entry id")
    pg.set_defaults(func=cmd_lineage)

    pc = sub.add_parser("check", help="Validate ledger schema, references, and acyclicity")
    pc.set_defaults(func=cmd_check)

    ps = sub.add_parser("sync-citations", help="Summarize ledger against data/citations.json")
    ps.add_argument("--citations", default=str(DEFAULT_CITATIONS))
    ps.add_argument("--write", action="store_true", help="Write promptLedger summary without changing record.complete")
    ps.set_defaults(func=cmd_sync_citations)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
