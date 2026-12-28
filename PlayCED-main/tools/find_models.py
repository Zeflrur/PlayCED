#!/usr/bin/env python3
# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Which AI models helped with PlayCED: reads chat exports on this computer and adds what they say to the citation page.

  python3 tools/find_models.py FILE_OR_FOLDER... [--about WORD,WORD] [--all] [--add]
  python3 tools/find_models.py --note "MODEL" --maker "MAKER" --did "WHAT IT DID" [--from DATE] [--to DATE]
  python3 tools/find_models.py --status
  python3 tools/find_models.py --answered NUMBER
  python3 tools/find_models.py --complete | --open "WHAT IS STILL MISSING"

It reads .json, .jsonl and .zip files, as chat programs export them, and looks for the model each message names. Only chats that mention
one of the words count (PlayCED or FDIP; --about changes them, --all counts every chat). It lists the chats it found for you to look
at. Nothing is written without --add, and then only model, maker, dates and how many chats: never a title or a word of a chat. Some
exports name no model; it says so, and --note is for what you know yourself.

--status says what is still missing in the record. While it is not complete, tools/make_release.py makes no Release.
"""
import datetime
import io
import json
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CITATIONS = os.path.join("data", "citations.json")
MODEL_KEYS = ("model", "model_slug", "modelVersion", "model_version", "model_name", "modelName", "default_model_slug")
TIME_KEYS = ("create_time", "created_at", "timestamp", "createTime", "time", "date")
CHAT_KEYS = ("mapping", "chat_messages", "messages", "chunkedPrompt", "turns", "responses")
NOT_A_MODEL = {"", "auto", "default", "unknown", "none", "<synthetic>"}
MAKERS = ((r"claude", "Anthropic"), (r"gemini|gemma|bard|palm", "Google"), (r"gpt|chatgpt|\bo\d", "OpenAI"), (r"grok", "xAI"), (r"llama", "Meta"), (r"mistral|mixtral|codestral", "Mistral AI"), (r"qwen", "Alibaba"), (r"deepseek", "DeepSeek"))
MOST = 2 * 1024 ** 3      # bytes of one file; a zip that says more is not opened


def maker_of(model):
    return next((maker for pattern, maker in MAKERS if re.search(pattern, model, re.I)), "")


def day_of(value):
    """A date as YYYY-MM-DD from seconds, milliseconds or text; None when it is neither."""
    try:
        if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 1e8:
            return datetime.datetime.fromtimestamp(value / 1000 if value > 1e11 else value, datetime.timezone.utc).strftime("%Y-%m-%d")
        if isinstance(value, str) and re.match(r"\d{4}-\d\d-\d\d", value):
            return datetime.date.fromisoformat(value[:10]).isoformat()
    except (ValueError, OverflowError, OSError):
        pass
    return None


def walk(node):
    """Every dict inside, without recursion, because exports can be deep."""
    todo = [node]
    while todo:
        x = todo.pop()
        if isinstance(x, dict):
            yield x
            todo.extend(x.values())
        elif isinstance(x, list):
            todo.extend(x)


def chats_in(data):
    """The chats of a file: a list of them, or one."""
    found, todo = [], [data]
    while todo:
        x = todo.pop()
        if isinstance(x, dict):
            if any(k in x for k in CHAT_KEYS):
                found.append(x)
            else:
                todo.extend(x.values())
        elif isinstance(x, list):
            todo.extend(x)
    return found[::-1] or [data]


def look(chat, words):
    """What one chat says: { title, models: { name: how many messages }, days }. None when it is about something else."""
    if words and not re.search("|".join(re.escape(w) for w in words), json.dumps(chat, ensure_ascii=False), re.I):
        return None
    models, days, title = {}, [], ""
    for d in walk(chat):
        for k in MODEL_KEYS:
            v = d.get(k)
            if isinstance(v, str) and v.strip().lower() not in NOT_A_MODEL and len(v) < 80 and "\n" not in v:
                models[v.strip()] = models.get(v.strip(), 0) + 1
        days += [t for t in (day_of(d.get(k)) for k in TIME_KEYS) if t]
        if not title:
            title = next((d[k] for k in ("title", "name", "summary") if isinstance(d.get(k), str) and d[k].strip()), "")
    return {"title": title[:70], "models": models, "days": sorted(days)}


def texts(path):
    """(name, text) of every file in reach that can hold chats."""
    if os.path.isdir(path):
        for folder, _, names in os.walk(path):
            for name in sorted(names):
                if name.lower().endswith((".json", ".jsonl", ".zip")):
                    yield from texts(os.path.join(folder, name))
    elif path.lower().endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                if info.filename.lower().endswith((".json", ".jsonl")) and info.file_size <= MOST:
                    yield path + ":" + info.filename, io.TextIOWrapper(z.open(info), encoding="utf-8", errors="replace").read()
    else:
        with open(path, encoding="utf-8", errors="replace") as f:
            yield path, f.read()


def parse(name, text):
    if name.lower().endswith(".jsonl"):      # one message a line: the whole file is one chat
        rows = []
        for line in text.splitlines():
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
        return [{"messages": rows}] if rows else []
    try:
        return chats_in(json.loads(text))
    except ValueError:
        return []


def find(paths, words):
    out = []
    for path in paths:
        for name, text in texts(path):
            out += [dict(c, file=name) for c in (look(chat, words) for chat in parse(name, text)) if c]
    return out


def together(chats):
    """One row for each model, over all chats."""
    rows = {}
    for c in chats:
        for m in c["models"]:
            r = rows.setdefault(m, {"model": m, "maker": maker_of(m), "from": None, "to": None, "chats": 0})
            r["chats"] += 1
            if c["days"]:
                r["from"] = min(filter(None, (r["from"], c["days"][0])))
                r["to"] = max(filter(None, (r["to"], c["days"][-1])))
    return [rows[m] for m in sorted(rows, key=str.lower)]


def read(root):
    with open(os.path.join(root, CITATIONS), encoding="utf-8") as f:
        return json.load(f)


def write(root, data):
    with open(os.path.join(root, CITATIONS), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=1) + "\n")


def add(root, rows, how):
    """Puts rows on the page. The same model from the same kind of source is replaced, not counted twice."""
    data = read(root)
    for r in rows:
        entry = dict({k: v for k, v in r.items() if v}, how=how)
        data["outside"] = [x for x in data["outside"] if (x["model"], x["how"]) != (r["model"], how)] + [entry]
    data["outside"].sort(key=lambda x: (x["model"].lower(), x["how"]))
    write(root, data)
    return data


def status(data):
    r = data["record"]
    lines = ["The record of AI models is " + ("complete, said Zeflrur on %s." % r["confirmed"] if r["complete"] else "not complete yet. No Release is made until it is.")]
    lines += ["  %d. %s" % (i + 1, t) for i, t in enumerate(r["missing"])]
    lines += ["Known from outside this repository: %d" % len(data["outside"])] + ["  - %s%s, %s" % (x["model"], " (%s)" % x["maker"] if x.get("maker") else "", x["how"]) for x in data["outside"]]
    return "\n".join(lines)


def main(argv, root=ROOT):
    if not argv or "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    takes = ("--about", "--note", "--maker", "--did", "--from", "--to", "--answered", "--open")
    given, flags, paths, i = {}, set(), [], 0
    while i < len(argv):
        a = argv[i]
        if a in takes:
            if i + 1 == len(argv):
                raise SystemExit("%s needs a value." % a)
            given[a], i = argv[i + 1], i + 1
        elif a in ("--all", "--add", "--status", "--complete"):
            flags.add(a)
        elif a.startswith("--"):
            raise SystemExit("Not known: %s. See --help." % a)
        else:
            paths.append(a)
        i += 1
    data = read(root)
    if "--note" in given:
        for k in ("--from", "--to"):
            if k in given and day_of(given[k]) is None:
                raise SystemExit("%s needs a date like 2026-11-29." % k)
        maker = given.get("--maker") or maker_of(given["--note"])
        if not maker or not given.get("--did"):
            raise SystemExit("Say who makes it (--maker) and what it did (--did).")
        data = add(root, [{"model": given["--note"], "maker": maker, "from": given.get("--from"), "to": given.get("--to"), "did": given["--did"]}], "said by Zeflrur")
    elif "--answered" in given:
        n = int(given["--answered"]) if given["--answered"].isdigit() else 0
        if not 1 <= n <= len(data["record"]["missing"]):
            raise SystemExit("There is no question with that number. See --status.")
        data["record"]["missing"].pop(n - 1)
        write(root, data)
    elif "--open" in given:
        data["record"]["missing"].append(given["--open"])
        data["record"].update(complete=False, confirmed=None)
        write(root, data)
    elif "--complete" in flags:
        if data["record"]["missing"]:
            raise SystemExit(status(data) + "\nAnswer these first (--answered NUMBER).")
        data["record"].update(complete=True, confirmed=datetime.date.today().isoformat())
        write(root, data)
    elif paths:
        lost = [p for p in paths if not os.path.exists(p)]
        if lost:
            raise SystemExit("Not found: " + ", ".join(lost))
        words = [] if "--all" in flags else [w for w in given.get("--about", "PlayCED,FDIP").split(",") if w.strip()]
        chats = find(paths, [w.strip() for w in words])
        for c in chats:
            print("%-21s %-70s %s" % (c["days"][0] if c["days"] else "no date", c["title"] or "(no title)", ", ".join(sorted(c["models"])) or "names no model"))
        rows, silent = together(chats), sum(not c["models"] for c in chats)
        print("\n%d chats, %d of them name no model." % (len(chats), silent))
        for r in rows:
            print("  %s (%s): %d chats, %s to %s" % (r["model"], r["maker"] or "maker not known", r["chats"], r["from"] or "?", r["to"] or "?"))
        if not rows:
            return 0
        if "--add" not in flags:
            print("\nNothing was written. Look at the list; then the same command with --add puts these models on the citation page, without titles.")
            return 0
        data = add(root, rows, "read from a chat export")
    print(status(data))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
