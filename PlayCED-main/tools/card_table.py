#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Card Table, stage 1: the command-line seed of the task-card app.

  python3 tools/card_table.py status             stacks, open problems, audit meter
  python3 tools/card_table.py bundle T-0001      a folder with the card's files and a ready prompt (--open to show it)
  python3 tools/card_table.py handoff [--write]  a session handoff built from the repo
  python3 tools/card_table.py meter              the audit meter on its own
  python3 tools/card_table.py serve              the stacks page (stage 2) on this machine only

Everything is derived from git and the files in tasks/. There is no hidden database.
"""
import datetime
import glob
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import check_tasks  # noqa: E402

AUDIT_THRESHOLD = 30
PROTECTED = ("LICENSE", ".github/", "tools/check_tasks.py", "tools/card_table.py", "tools/card_table_page.py",
             "tests/test_repo.py", "tests/test_docs.py", "tests/test_tools_helpers.py", "tests/test_card_table.py")
WEIGHTS = (("core/", 5), ("plugins/", 3), ("tools/", 2), ("tests/", 2))
ROOT_CODE = re.compile(r"^(fdip_\w+|bundle_fdip|install_launcher)\.py$")


def git(root, *args):
    return subprocess.run(["git", "-C", root] + list(args), capture_output=True, text=True).stdout


def file_weight(path):
    if path in PROTECTED or any(path.startswith(p) for p in PROTECTED if p.endswith("/")):
        return 8
    for prefix, weight in WEIGHTS:
        if path.startswith(prefix):
            return weight
    return 4 if ROOT_CODE.match(path) else 1


def meter(root=ROOT):
    """Risk points of the commits since the last audited-* tag (or the last 20 commits)."""
    tags = git(root, "tag", "--list", "audited-*", "--sort=-creatordate").split()
    span = [tags[0] + "..HEAD"] if tags else ["-20"]
    log = git(root, "log", *span, "--numstat", "--format=@%H")
    total, commits, files, lines = 0, 0, [], 0
    for line in log.splitlines() + ["@end"]:
        if line.startswith("@"):
            if commits and files:
                total += max(file_weight(f) for f in files) + (lines > 200) + (lines > 1000)
            if line == "@end":
                break
            commits, files, lines = commits + 1, [], 0
        elif line.strip():
            added, deleted, path = (line.split("\t") + ["", "", ""])[:3]
            files.append(path)
            lines += (int(added) if added.isdigit() else 0) + (int(deleted) if deleted.isdigit() else 0)
    return {"points": total, "commits": commits, "since": ("since " + tags[0]) if tags else "no audit tag yet, so the last 20 commits",
            "threshold": AUDIT_THRESHOLD}


def meter_line(root=ROOT):
    m = meter(root)
    note = "  AUDIT RECOMMENDED: python3 tools/make_audit_pack.py" if m["points"] >= m["threshold"] else ""
    return "Audit meter: %d / %d risk points over %d commits, %s%s" % (
        m["points"], m["threshold"], m["commits"], m["since"], note)


def cards(root=ROOT, kind="open"):
    found = []
    for path in sorted(glob.glob(os.path.join(root, "tasks", kind, "T-*.md"))):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        name = os.path.basename(path)
        card_id = "-".join(name.split("-")[:2])
        title = (text.splitlines()[0].lstrip("# ").strip() if text else name)
        title = title[len(card_id):].strip() if title.startswith(card_id) else title
        found.append({"path": path, "id": card_id, "title": title,
                      "fields": check_tasks.parse(path), "text": text})
    return found


def known_issues(root=ROOT):
    with open(os.path.join(root, "KNOWN_ISSUES.md"), encoding="utf-8") as f:
        return re.findall(r"^### (KI-\d+) (.+)$", f.read(), re.M)


def version(root=ROOT):
    with open(os.path.join(root, "fdip_host.py"), encoding="utf-8") as f:
        return re.search(r'^VERSION = "([^"]+)"', f.read(), re.M).group(1)


def status(root=ROOT):
    lines = ["Stacks (open cards by owner)"]
    stacks = {}
    for card in cards(root):
        stacks.setdefault(card["fields"].get("Owner", "?"), []).append(card)
    for owner in sorted(stacks):
        lines.append("  %s (%d)" % (owner, len(stacks[owner])))
        lines += ["    %s  %s" % (c["id"], c["title"]) for c in stacks[owner]]
    lines.append("Done cards: %d" % len(cards(root, "done")))
    lines.append("Open known issues: %d" % len(known_issues(root)))
    lines.append(meter_line(root))
    return "\n".join(lines)


def bundle(card_id, root=ROOT, out_root=None):
    match = [c for c in cards(root) if c["id"] == card_id]
    if not match:
        raise SystemExit("No open card %s in tasks/open" % card_id)
    card = match[0]
    wanted = [p.strip() for p in card["fields"].get("Files", "").split(",") if p.strip()]
    extras = ["docs/REPO_MAP.md", "CONTRIBUTING.md"]
    out = os.path.join(out_root or os.path.join(root, "bundles"), os.path.basename(card["path"])[:-3])
    shutil.rmtree(out, ignore_errors=True)
    copied, missing, chars = [], [], 0
    for rel in wanted + extras:
        src = os.path.join(root, rel)
        if not os.path.isfile(src):
            missing.append(rel)
            continue
        dest = os.path.join(out, "files", rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copyfile(src, dest)
        copied.append(rel)
        chars += os.path.getsize(src)
    prompt = PROMPT.format(card_id=card_id, title=card["title"], files=", ".join(wanted) or "(none)", tests=card["fields"].get("Tests", "(none listed)"),
                           card=card["text"].strip(), attached="\n".join("- " + c for c in copied))
    with open(os.path.join(out, "PROMPT.md"), "w", encoding="utf-8") as f:
        f.write(prompt)
    tokens = (chars + len(prompt)) // 4
    return {"folder": out, "copied": copied, "missing": missing, "tokens": tokens,
            "owner": card["fields"].get("Owner", "?")}


PROMPT = """You are helping on PlayCED, an offline, zero-dependency math and design engine. Read card {card_id} below and
do only what it says.

Rules
- Change only these files: {files}. Do not touch anything else.
- Python standard library only; no network; deterministic where results are recorded.
- Make these tests pass and keep every other test passing: {tests}. If behaviour changes, add a test that fails without your change.
- Update the docs the card lists.
- Reply with ONE unified diff that `git apply` accepts, then a short list of what you changed and anything you doubt.

Card
{card}

Attached files
{attached}
"""


def open_folder(path):
    if sys.platform.startswith("win"):
        os.startfile(path)  # noqa: B606
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path])


def handoff(root=ROOT):
    with open(os.path.join(root, "docs", "HANDOFF_TEMPLATE.md"), encoding="utf-8") as f:
        template = f.read()
    log = git(root, "log", "--oneline", "-8").strip()
    open_cards = ["- %s %s (%s)" % (c["id"], c["title"], c["fields"].get("Owner", "?")) for c in cards(root)]
    issues = ["- %s %s" % (n, t) for n, t in known_issues(root)]
    state = "\n".join(["Version %s. Date %s." % (version(root), datetime.date.today().isoformat()), "",
                       "Recent commits (check these against what you have applied):", log, "",
                       "Open task cards:"] + (open_cards or ["- none"]) + ["", "Open known issues:"] +
                      (issues or ["- none"]) + ["", meter_line(root)])
    return template.replace("{{STATE}}", state)


def main(argv):
    command = argv[0] if argv else "status"
    if command == "status":
        print(status())
    elif command == "meter":
        print(meter_line())
    elif command == "bundle" and len(argv) > 1:
        result = bundle(argv[1])
        print("Bundle: " + result["folder"])
        print("Suggested helper: %s   Estimated size: about %d tokens in" % (result["owner"], result["tokens"]))
        if result["tokens"] > 30000:
            print("That is large: consider slicing the card.")
        if result["missing"]:
            print("Not found (check the card's Files line): " + ", ".join(result["missing"]))
        print("Next: give the helper PROMPT.md and the files folder.")
        if "--open" in argv:
            open_folder(result["folder"])
    elif command == "serve":
        import card_table_page
        return card_table_page.serve(argv[1:])
    elif command == "handoff":
        text = handoff()
        if "--write" in argv:
            folder = os.path.join(ROOT, "handoffs")
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, "SESSION_HANDOFF_%s.md" % datetime.date.today().isoformat())
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            print("Wrote " + path)
        else:
            print(text)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
