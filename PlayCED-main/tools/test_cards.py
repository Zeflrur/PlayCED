#!/usr/bin/env python3
# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Runs the tests that a change can touch, and says why. It is the rule of the engine (contract 51): only a card whose question has changed fires.

  python3 tools/test_cards.py            run what has to run, the quick ones first
  python3 tools/test_cards.py --plan     only say what would run, and why
  python3 tools/test_cards.py --why NAME what the tests with NAME in their name depend on
  python3 tools/test_cards.py --all      run everything, whatever was kept

Every test is a card. While it runs, this watches what it reads: files, folders, the pages it asks the host for, the programs it starts. That is its
question. A card whose question is the same as when it last passed keeps its result. What cannot be watched counts as changed, so a doubt runs a test
and never skips one. When a quick card fails, the slow ones are held back until it is mended. A few of the kept cards run anyway, the longest unseen
first: if one of those fails, the choice was wrong, and it says so. The plain way stays `python3 -m unittest discover -s tests -t .`.
"""
import argparse
import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEPT = os.path.join(ROOT, ".fdip_tests.json")
FORMAT = 1
QUICK = 5            # seconds: a file of tests that needs less belongs to the first round
EXTRA = 30           # seconds of kept cards that run anyway
SKIP = ("__pycache__", ".git", "bundles", "dist", "runs", "handoffs")
WATCH = "FDIP_CARDS_LOG"


# --- Watching. This part runs inside the tests and inside every Python program they start. It writes one line for each thing that is read.
def place(path):
    """Where a path lies in the project, or None. A copy of the project in another folder counts as the project."""
    try:
        full = os.path.abspath(os.fsdecode(path))
    except (TypeError, ValueError):
        return None
    if full == ROOT:
        return "."
    if full.startswith(ROOT + os.sep):
        rel = full[len(ROOT) + 1:].replace(os.sep, "/")
        return None if rel.split("/")[0] in SKIP or "__pycache__" in rel or rel.endswith(".pyc") or rel == os.path.basename(KEPT) else rel
    if not full.startswith(tempfile.gettempdir() + os.sep):
        return None
    parts = full.split(os.sep)
    for i in range(3, len(parts)):
        rel = "/".join(parts[i:])
        if os.path.exists(os.path.join(ROOT, rel)) and not rel.split("/")[0] in SKIP:
            return rel
    return None


def is_host(name):
    return os.path.basename(str(name)).startswith("fdip_host")


def watch(tell):
    """Calls tell(kind, name) for what is read from now on. kind: file, code, list, page, writes, git, unknown."""
    inside = threading.local()

    def frames():
        f = sys._getframe(2)
        while f is not None:
            yield f
            f = f.f_back

    def saw_open(path, mode, flags):
        rel = place(path)
        if rel is None or os.path.isdir(os.path.join(ROOT, rel)):
            return
        if isinstance(mode, str) and any(c in mode for c in "wax+") or isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR):
            if os.path.abspath(os.fsdecode(path)).startswith(ROOT + os.sep):
                tell("writes", rel)
            return
        for f in frames():
            base = os.path.basename(f.f_code.co_filename)
            if base == "shutil.py" and f.f_code.co_name in ("copytree", "_copytree"):
                return            # a copy of a whole folder: what is read from the copy counts, not the copying
            if f.f_code.co_filename.startswith("<frozen importlib") or base == "linecache.py":
                return            # code, which "exec" tells; and lines of code that an error message shows
            if f.f_code.co_name == "<module>" and is_host(f.f_code.co_filename):
                return            # the host puts all pages together when it starts: the page that is asked for counts
        tell("file", rel)

    def hook(event, args):
        if event not in ("open", "exec", "os.listdir", "os.scandir", "subprocess.Popen") or getattr(inside, "on", False):
            return
        inside.on = True
        try:
            if event == "open":
                saw_open(args[0], args[1], args[2])
            elif event == "exec":
                rel = place(getattr(args[0], "co_filename", ""))
                if rel and rel.endswith(".py"):
                    tell("code", rel)
            elif event == "subprocess.Popen":
                command, env = [os.fsdecode(a) for a in ([args[1]] if isinstance(args[1], (str, bytes)) else args[1])], args[3]
                name = os.path.basename(str(args[0] or command[0]))
                if name.startswith("git"):
                    tell("git", "")
                elif name.startswith(("python", "node")) and env is not None and WATCH not in {os.fsdecode(k) for k in env}:
                    tell("unknown", "a program that cannot be watched: " + name)
                for a in command:
                    rel = place(a) if os.path.isfile(a) else None
                    if rel:
                        tell("code" if rel.endswith(".py") else "file", rel)
            else:
                rel = place(args[0] if args and args[0] else os.getcwd())
                if rel is not None and not any(os.path.basename(f.f_code.co_filename) == "shutil.py" or f.f_code.co_filename.startswith("<frozen importlib") for f in frames()):
                    tell("list", rel)
        except Exception as e:      # a watcher that fails must not make the choice too small
            tell("unknown", "the watcher stopped: " + repr(e))
        finally:
            inside.on = False

    sys.addaudithook(hook)
    import http.server
    plain = http.server.BaseHTTPRequestHandler.parse_request

    def parse_request(self):
        ok = plain(self)
        home = getattr(sys.modules.get(type(self).__module__), "__file__", "") or ""
        if ok and is_host(home):
            tell("page", self.path.split("?")[0].split("#")[0])
        return ok
    http.server.BaseHTTPRequestHandler.parse_request = parse_request


NODE = r"""
const fs = require("fs"), path = require("path"), out = process.env.FDIP_CARDS_LOG, root = process.env.FDIP_CARDS_ROOT, tmp = require("os").tmpdir();
if (out && !/playwright/.test(process.argv[1] || "")) {
  const add = fs.appendFileSync, there = fs.existsSync, tell = p => { try { const full = path.resolve(String(p)); let rel = null; if (full.startsWith(root + path.sep)) rel = full.slice(root.length + 1); else if (full.startsWith(tmp + path.sep)) { const parts = full.split(path.sep); for (let i = 3; i < parts.length && !rel; i++) if (there(path.join(root, ...parts.slice(i)))) rel = parts.slice(i).join("/"); } if (rel) add(out, JSON.stringify(["file", rel]) + "\n"); } catch (e) {} };
  for (const k of ["readFileSync", "readFile", "openSync", "createReadStream"]) { const was = fs[k]; fs[k] = function (p, ...more) { if (typeof p === "string") tell(p); return was.call(this, p, ...more); }; } if (process.argv[1]) tell(process.argv[1]);
}
"""


def child_env(folder, log):
    """What a program that a test starts needs, so that it is watched too."""
    with open(os.path.join(folder, "sitecustomize.py"), "w", encoding="utf-8") as f:
        f.write("import os, sys\nif os.environ.get(%r):\n    sys.path.insert(0, %r)\n    import test_cards as _t, json as _j\n    sys.path.pop(0)\n"
                "    def _tell(kind, name, _f=os.open(os.environ[%r], os.O_WRONLY | os.O_APPEND | os.O_CREAT)):\n        os.write(_f, (_j.dumps([kind, name]) + '\\n').encode())\n    _t.watch(_tell)\n"
                % (WATCH, os.path.join(ROOT, "tools"), WATCH))
    with open(os.path.join(folder, "watch.js"), "w", encoding="utf-8") as f:
        f.write(NODE)
    path = os.environ.get("PYTHONPATH")
    os.environ.update({WATCH: log, "FDIP_CARDS_ROOT": ROOT, "PYTHONPATH": folder + (os.pathsep + path if path else ""), "PYTHONDONTWRITEBYTECODE": "1",
                       "NODE_OPTIONS": (os.environ.get("NODE_OPTIONS", "") + " --require " + os.path.join(folder, "watch.js")).strip()})


def work(module, names, out):
    """Runs the tests of one file and writes, for each, how it went and what it read. It is started as a program of its own."""
    import unittest
    sys.path.insert(0, ROOT)
    os.chdir(ROOT)
    with tempfile.TemporaryDirectory(prefix="fdip_cards_") as folder:
        log = os.path.join(folder, "children.log")
        open(log, "w").close()
        child_env(folder, log)
        state = {"now": set(), "read": 0}
        watch(lambda kind, name: state["now"].add((kind, name)))

        def children():
            with open(log, encoding="utf-8", errors="replace") as f:
                f.seek(state["read"])
                text = f.read()
                end = text.rfind("\n") + 1
                state["read"] += len(text[:end].encode("utf-8"))
            for line in text[:end].splitlines():
                try:
                    state["now"].add(tuple(json.loads(line)))
                except ValueError:
                    state["now"].add(("unknown", "a line that cannot be read"))

        host = sys.modules.get("fdip_host")
        suite = unittest.defaultTestLoader.loadTestsFromNames(names) if names else unittest.defaultTestLoader.loadTestsFromName(module)
        host = sys.modules.get("fdip_host")
        if host is not None:      # a test that looks into the host itself depends on what it takes from there
            own = type(host)

            class Host(own):
                def __getattribute__(self, name):
                    value = own.__getattribute__(self, name)
                    if name.isupper() and isinstance(value, (str, dict, list, tuple, set)):
                        state["now"].add(("value", name))
                    return value
            host.__class__ = Host
        children()
        whole, shared, results = set(state["now"]), {}, {}
        state["now"] = set()

        class Result(unittest.TestResult):
            def startTest(self, test):
                super().startTest(test)
                children()
                shared.setdefault(type(test), set()).update(state["now"])      # what was read since the last test belongs to the whole class
                state["now"], self.began, self.how = set(), time.perf_counter(), ["ok", ""]

            def stopTest(self, test):
                super().stopTest(test)
                children()
                run = getattr(type(test), test._testMethodName, None)
                code = getattr(run, "__code__", None)
                rel = place(code.co_filename) if code else None
                if rel:
                    state["now"].add(("self", rel + "#" + run.__qualname__))
                results[test.id()] = {"test": test, "reads": state["now"], "how": self.how[0], "text": self.how[1], "seconds": round(time.perf_counter() - self.began, 2)}
                state["now"] = set()

            def note(self, how, text):
                self.how = [how, (self.how[1] + "\n" + text).strip()]

            def addError(self, test, err):
                text = self._exc_info_to_string(err, test) if hasattr(test, "_testMethodName") else str(err[1])
                if hasattr(self, "how") and hasattr(test, "_testMethodName"):
                    self.note("failed", text)
                else:
                    loose.append(str(test) + "\n" + text)

            def addFailure(self, test, err):
                self.note("failed", self._exc_info_to_string(err, test))

            def addSubTest(self, test, part, err):
                if err is not None:
                    self.note("failed", str(part) + "\n" + self._exc_info_to_string(err, test))

            def addSkip(self, test, reason):
                if hasattr(test, "_testMethodName") and hasattr(self, "how"):
                    self.how = ["skipped", reason]
                else:
                    loose_skips.append(str(test) + ": " + reason)

            def addUnexpectedSuccess(self, test):
                self.note("failed", "It passes, although it is marked as failing.")
        loose, loose_skips, began = [], [], time.perf_counter()
        suite.run(Result())
        spent = time.perf_counter() - began
        between = max(0, spent - sum(r["seconds"] for r in results.values())) / max(1, len(results))
        data = {"loose": loose, "skips": loose_skips, "tests": {i: {"reads": sorted(whole | shared.get(type(r["test"]), set()) | r["reads"]), "how": r["how"], "text": r["text"], "seconds": round(r["seconds"] + between, 2)} for i, r in results.items()}}
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f)


# --- The question of a card: for each thing it read, a fingerprint of what stands there now.
def digest(data):
    return hashlib.sha256(data if isinstance(data, bytes) else str(data).encode("utf-8", "surrogatepass")).hexdigest()[:20]


class Prints:
    def __init__(self):
        self.known, self.host, self.trees, self.began = {}, None, {}, time.time()

    def of(self, kind, name):
        key = kind + ":" + name
        if key not in self.known:
            try:
                self.known[key] = getattr(self, "of_" + kind)(name)
            except Exception as e:
                self.known[key] = "unknown " + type(e).__name__ + " " + str(time.time())      # it cannot be told, so it counts as changed
        return self.known[key]

    def read(self, rel):
        with open(os.path.join(ROOT, rel), "rb") as f:
            return f.read()

    # Somebody who works on a file while the tests run must not get an old result for the new text.
    def still(self, *rels):
        for rel in rels:
            full = os.path.join(ROOT, rel)
            for path in [full] if os.path.isfile(full) else [os.path.join(d, f) for d, _, fs in os.walk(full) for f in fs]:
                if os.path.getmtime(path) > self.began:
                    raise RuntimeError(rel + " changed while the tests ran")

    def of_file(self, rel):
        full = os.path.join(ROOT, rel)
        self.still(rel)
        return digest(self.read(rel)) if os.path.isfile(full) else "not there"

    def of_list(self, rel):
        full = os.path.join(ROOT, rel)
        return digest("\n".join(sorted(n for n in os.listdir(full) if n not in SKIP and n != os.path.basename(KEPT) and not n.endswith(".pyc")))) if os.path.isdir(full) else "not there"

    def tree(self, rel):
        if rel not in self.trees:
            self.trees[rel] = ast.parse(self.read(rel))
        return self.trees[rel]

    # Comments and empty lines are no change. Of a file of tests only what all its tests share counts here, and each test counts by itself (of_self).
    def of_code(self, rel):
        self.still(rel)
        if is_host(rel):
            return self.server(rel)
        if not os.path.isfile(os.path.join(ROOT, rel)):
            return "not there"
        if not rel.startswith("tests/"):
            return digest(self.plain(ast.dump(self.tree(rel))))

        class Strip(ast.NodeTransformer):
            def visit_ClassDef(self, node):
                node.body = [n for n in node.body if not (isinstance(n, ast.FunctionDef) and n.name.startswith("test"))] or [ast.Pass()]
                return node
        return digest(self.plain(ast.dump(Strip().visit(ast.parse(self.read(rel))))))

    def of_self(self, name):
        rel, path = name.split("#")
        node = self.tree(rel)
        for part in path.split("."):
            if part == "<locals>":
                return self.of_file(rel)
            node = next((n for n in node.body if getattr(n, "name", "") == part), None)
            if node is None:
                return self.of_file(rel)
        return digest(ast.dump(node))

    def plain(self, text):
        return text.replace(self.version(), "@") if self.version() else text      # a new number alone is no change

    def version(self):
        if "version" not in self.known:
            m = re.search(rb'^VERSION = "([^"]+)"', self.read("fdip_host.py"), re.M)
            self.known["version"] = m.group(1).decode() if m else ""
        return self.known["version"]

    # The host without its pages: those are counted one by one, as they are asked for.
    def server(self, rel):
        makers = {"read_page_file", "read_kernel_js", "with_parts", "page_code"}

        def is_page(node):
            if not isinstance(node, ast.Assign):
                return False
            return any(isinstance(n, ast.Call) and getattr(n.func, "id", "") in makers or isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) > 2000 for n in ast.walk(node.value)) or any(getattr(t, "id", "") in ("PAGE_PARTS", "VERSION") for t in node.targets)
        return digest(self.plain("\n".join(ast.dump(n) for n in self.tree(rel).body if not is_page(n))))

    def started(self):
        if self.host is None:
            sys.path.insert(0, ROOT)
            import fdip_host
            httpd = fdip_host.LocalServer(("127.0.0.1", 0), fdip_host.ModularHandler)
            httpd.RequestHandlerClass.log_message = lambda *a: None
            threading.Thread(target=httpd.serve_forever, daemon=True).start()
            self.host = (fdip_host, httpd.server_address[1])
        return self.host

    def of_page(self, path):
        import urllib.error
        import urllib.request
        host, port = self.started()
        self.still("core", "faces", "data", "fdip_host.py")
        if path == "/api/plugins":
            return self.of_file("data/shipped_plugins.json")
        if path.startswith("/api/") or path == "/favicon.ico":
            return "an answer of the host"
        try:
            with urllib.request.urlopen("http://127.0.0.1:%d%s" % (port, path), timeout=20) as r:
                body = r.read()
        except urllib.error.HTTPError as e:
            return "answer %d" % e.code
        return digest(body.replace(self.version().encode(), b"@").replace(str(port).encode(), b"@"))

    def of_value(self, name):
        value = getattr(self.started()[0], name)
        return digest(self.plain(json.dumps(sorted(map(repr, value)) if isinstance(value, set) else value, default=repr, sort_keys=True)))

    def of_writes(self, rel):
        return "-"

    def of_git(self, _):
        def ask(*words):
            return subprocess.run(("git", "-C", ROOT) + words, capture_output=True, text=True).stdout
        return digest(ask("rev-parse", "HEAD") + ask("ls-files", "-s") + ask("status", "--porcelain")) if shutil.which("git") else "no git"

    def of_programs(self, _):
        def ask(*words):
            try:
                return subprocess.run(words, capture_output=True, text=True, timeout=20).stdout.strip()
            except (OSError, subprocess.TimeoutExpired):
                return "none"
        try:
            from importlib.metadata import version
            play = version("playwright")
        except Exception:
            play = "none"
        return "python %d.%d, node %s, playwright %s" % (sys.version_info[0], sys.version_info[1], ask("node", "--version") if shutil.which("node") else "none", play)

    def of_unknown(self, _):
        return "unknown " + str(time.time())


SAYS = {"file": "%s", "code": "%s", "list": "the files in %s", "page": "the page %s", "value": "%s of the host", "self": "the test itself", "git": "the state of git", "programs": "Python, Node or the browser", "unknown": "%s"}


def say(dep):
    kind, _, name = dep.partition(":")
    text = SAYS.get(kind, "%s")
    return text % (name.split("#")[0] if name != "." else "the main folder") if "%s" in text else text


# --- Which cards there are, and which of them have to run.
def all_tests():
    import unittest
    code = ("import sys, unittest, json\nsys.path.insert(0, %r)\nout = []\ndef walk(s):\n    for t in s:\n        walk(t) if isinstance(t, unittest.TestSuite) else out.append(t.id())\n"
            "walk(unittest.defaultTestLoader.discover('tests', top_level_dir='.'))\njson.dump(out, open(sys.argv[1], 'w'))" % ROOT)
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "all.json")
        done = subprocess.run([sys.executable, "-c", code, path], cwd=ROOT, capture_output=True, text=True)
        if done.returncode:
            sys.exit("The tests cannot be read:\n" + done.stderr[-3000:])
        with open(path) as f:
            return json.load(f)


def load():
    try:
        with open(KEPT, encoding="utf-8") as f:
            data = json.load(f)
        return data["cards"] if data.get("format") == FORMAT else {}
    except (OSError, ValueError, KeyError):
        return {}


def store(cards):
    with open(KEPT + ".new", "w", encoding="utf-8") as f:
        json.dump({"format": FORMAT, "says": "Written by tools/test_cards.py. It can be deleted: then everything runs once.", "cards": cards}, f, indent=0, sort_keys=True)
    os.replace(KEPT + ".new", KEPT)


def reasons(card, prints):
    """Why a card has to run: what changed since it last passed. Empty when nothing did."""
    if not card:
        return ["it is new here"]
    if card["how"] == "failed":
        return ["it failed last time"]
    if card["how"] == "skipped":
        return ["it was skipped last time"]
    return sorted({say(dep) + " changed" for dep, was in card["reads"].items() if prints.of(*dep.split(":", 1)) != was})


def module_of(test, modules):
    return next((m for m in modules if test.startswith(m + ".")), test.rsplit(".", 2)[0])


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--plan", action="store_true", help="only say what would run, and why")
    p.add_argument("--why", metavar="NAME", help="what the tests with NAME in their name depend on")
    p.add_argument("--all", action="store_true", help="run everything")
    p.add_argument("--go-on", action="store_true", help="run the slow ones too when a quick one failed")
    p.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) // 2), help="how many files of tests at once (default: half the cores)")
    p.add_argument("--extra", type=float, default=EXTRA, help="seconds of kept cards that run anyway (default %d)" % EXTRA)
    p.add_argument("names", nargs="*", help="only tests with one of these words in their name")
    p.add_argument("--work", nargs=2, metavar=("MODULE", "OUT"), help=argparse.SUPPRESS)
    a = p.parse_args()
    if a.work:
        return work(a.work[0], a.names, a.work[1])
    began, kept, prints, every = time.time(), load(), Prints(), all_tests()
    if a.names:
        every = [t for t in every if any(n in t for n in a.names)]
    if a.why:
        for t in [t for t in every if a.why in t]:
            card = kept.get(t)
            print("\n" + t + ("" if card else "\n  It has not run here yet."))
            if card:
                print("  %s, %.1f s, on %s" % (card["how"], card["seconds"], time.strftime("%Y-%m-%d %H:%M", time.localtime(card["at"]))))
                for dep, was in sorted(card["reads"].items()):
                    print("  %s %s" % ("same   " if prints.of(*dep.split(":", 1)) == was else "CHANGED", say(dep)))
        return 0
    why = {t: ["you asked for everything"] if a.all else reasons(kept.get(t), prints) for t in every}
    needed = [t for t in every if why[t]]
    rest = sorted((t for t in every if not why[t]), key=lambda t: kept[t]["at"])
    extra, budget = [], a.extra if needed or not a.plan else 0
    for t in rest:
        if kept[t]["seconds"] <= budget:
            extra.append(t)
            budget -= kept[t]["seconds"]
    known = sum(kept[t]["seconds"] for t in needed if t in kept)
    print("%d cards. %d have to run%s, %d are kept: nothing they read has changed." % (len(every), len(needed), " (about %d s of work)" % known if known else "", len(rest)))
    count = {}
    for t in needed:
        for r in why[t]:
            count[r] = count.get(r, 0) + 1
    for r, n in sorted(count.items(), key=lambda x: (-x[1], x[0]))[:14]:
        print("  %4d  %s" % (n, r))
    if len(count) > 14:
        print("        and %d more reasons; --why NAME tells all of one card" % (len(count) - 14))
    if a.plan:
        return 0
    if extra:
        print("%d kept cards run as well, to see whether the choice is right." % len(extra))
    modules = sorted({"tests." + f[:-3] for f in os.listdir(os.path.join(ROOT, "tests")) if f.startswith("test") and f.endswith(".py")}, key=len, reverse=True)
    groups = {}
    for t in needed + extra:
        groups.setdefault(module_of(t, modules), []).append(t)
    cost = {m: sum(kept[t]["seconds"] if t in kept else 4 for t in ts) + 1 for m, ts in groups.items()}
    alone = {m for m, ts in groups.items() if any(d.startswith("writes:") for t in ts for d in kept.get(t, {}).get("reads", {}))}      # they change files of the project for a moment
    failed, shaky, ran, lock, programs = [], [], 0, threading.Lock(), prints.of("programs", "")

    def one(m, ts):
        nonlocal ran
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "out.json")
            run = subprocess.run([sys.executable, os.path.abspath(__file__), "--work", m, out] + ts, cwd=ROOT, capture_output=True, text=True)
            if not os.path.isfile(out):
                return [(m, "The tests of this file could not run.\n" + run.stderr[-3000:])]
            with open(out, encoding="utf-8") as f:
                data = json.load(f)
        bad = [(m, x) for x in data["loose"]]
        with lock:
            for t, r in data["tests"].items():
                reads = {k + ":" + n: prints.of(k, n) for k, n in r["reads"]}
                reads["programs:"] = programs
                kept[t] = {"how": r["how"], "seconds": r["seconds"], "at": round(time.time()), "reads": reads}
                ran += 1
                if r["how"] == "failed":
                    bad.append((t, r["text"]))
            store(kept)
        return bad

    def round_of(ms, jobs):
        line, bad = sorted(ms, key=lambda m: cost[m]), []

        def go():
            while True:
                with lock:
                    if not line:
                        return
                    m = line.pop(0)
                got = one(m, groups[m])
                with lock:
                    bad.extend(got)
                    print("  %s %s, %d cards%s" % ("FAILED" if got else "ok    ", m[6:], len(groups[m]), ": " + ", ".join(sorted({t.rsplit(".", 1)[-1] for t, _ in got})) if got else ""), flush=True)
        threads = [threading.Thread(target=go) for _ in range(max(1, jobs))]
        [t.start() for t in threads]
        [t.join() for t in threads]
        # Something can fail only because the computer had too much to do at once. So what failed beside others runs again, alone.
        if jobs > 1:
            for t, text in list(bad):
                if t in kept and not one(module_of(t, modules), [t]):
                    bad.remove((t, text))
                    shaky.append(t)
        return bad

    quick = [m for m in groups if cost[m] <= QUICK and m not in alone]
    slow = [m for m in groups if m not in quick and m not in alone]
    for ms, jobs in ((quick, a.jobs), (sorted(alone & set(groups)), 1), (slow, a.jobs)):
        if failed and not a.go_on:
            held = sum(len(groups[m]) for m in ms)
            if held:
                print("Held back: %d slower cards. Mend what failed first, or add --go-on." % held)
            continue
        failed += round_of(ms, jobs)
    for t, text in failed:
        print("\n" + "=" * 70 + "\n" + t + "\n" + "\n".join(x[:400] for x in text.split("\n") if x.strip(" ^~")))
    print("\n%d cards ran in %d s." % (ran, time.time() - began), end=" ")
    if shaky:
        print("%d failed beside others and passed alone: %s." % (len(shaky), ", ".join(shaky)), end=" ")
    wrong = [t for t, _ in failed if t in extra]
    if wrong:
        print("\nThese were kept although they fail, so the choice was wrong. Run --all, and report it: " + ", ".join(wrong))
    print("%d FAILED." % len(failed) if failed else "All pass.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
