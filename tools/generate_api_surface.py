#!/usr/bin/env python3
# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Generates and checks API_SURFACE.md from fdip_host.py and fdip_sandbox.py, and the plugin list in FEATURES.md
from what each plugin says about itself. And the skeleton in docs/PLUGINS.md from docs/plugin_skeleton_template.txt."""
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")
sys.path.insert(0, ROOT)
import fdip_host  # noqa: E402
import fdip_sandbox  # noqa: E402

# What the pages of PlayCED use among themselves. It is no part of the plugin API and may change at any time.
OWN = ("getProject", "giveThings", "openFile", "openProject", "takeThings", "takes")
JS_PROBE = r"""
const fs = require("fs"), { page, sandbox } = JSON.parse(fs.readFileSync(0, "utf8")), win = { FDIP: {} };
const part = (text, a, b) => text.slice(text.indexOf(a), text.indexOf(b, text.indexOf(a)));
new Function("window", part(page, "// ==== KERNEL v0.4 BEGIN ====", "// ==== KERNEL v0.4 END ===="))(win);
const API = new Function(part(page, "const PLAYCED_API", "// ==== API END ====") + "; return PLAYCED_API;")();
// The names in the page's own object. Its functions are not run, and every word it uses from elsewhere is an empty one here.
const at = page.indexOf("window.FDIP = {"), text = page.slice(at + 14, page.indexOf("\n};", at) + 2), any = new Proxy({}, { has: (t, k) => k !== Symbol.unscopables, get: (t, k) => k === "PLAYCED_API" ? API : k === Symbol.unscopables ? undefined : {} });
const names = Object.getOwnPropertyNames(new Function("any", "with (any) { return " + text + "; }")(any)).concat(Array.from(page.matchAll(/window\.FDIP\.(\w+) = /g), m => m[1]));
const mockText = /function buildMockHostAPI\(stageEl, onRuntimeErr\)\s*\{[\s\S]*?return api;\s*\}/.exec(sandbox)[0], stage = { innerHTML: "", appendChild: () => {} };
const mock = new Function("TAU", "MOCK_SESSIONS", "PLAYCED_API", mockText + "\nreturn buildMockHostAPI(arguments[3], () => {});")(2 * Math.PI, [{ id: 1, offset: 0, units: [], eta: 0, rEff: 0, status: "leader", rExpr: "", thetaExpr: "" }], API, stage);
const K = win.FDIP.kernel;
console.log(JSON.stringify({ api: { version: API.VERSION, oldest: API.OLDEST, leaving: Object.values(API.LEAVING) }, apiVersion: K.apiVersion, limits: K.limits, formulaParams: K.FORMULA_PARAMS, hostKeys: Array.from(new Set(names.concat(Object.keys(win.FDIP)))), kernelKeys: Object.keys(K), sbHostKeys: Object.keys(mock), sbKernelKeys: Object.keys(mock.kernel || {}) }));
"""

def build_doc():
    info = json.loads(subprocess.check_output([NODE, "-e", JS_PROBE], input=json.dumps({"page": fdip_host.HTML_APP, "sandbox": fdip_sandbox.HTML_PAGE}), text=True))
    sb_h, sb_k, api = set(info["sbHostKeys"]), set(info["sbKernelKeys"]), info["api"]
    lines = [
        "# PlayCED Public JavaScript API Surface (window.FDIP)",
        "",
        f"- Plugin API Version: {api['version']}, plugins written for {api['oldest']} still run",
        f"- Kernel API Version: {info['apiVersion']}",
        f"- Default Limits: {json.dumps(info['limits'], sort_keys=True)}",
        f"- Formula Scope: {', '.join(info['formulaParams'])}",
        "",
        "Nothing in the two lists below is taken away while its version stays the same. What that means for a plugin is in",
        "[docs/PLUGIN_AUTHORING.md](docs/PLUGIN_AUTHORING.md), and what the functions do in [docs/PLUGINS.md](docs/PLUGINS.md).",
        "",
        "## Leaving",
        "",
        "What goes with the next plugin API. It still works, and a quiet note under the run history says which plugin uses it.",
        "",
        "| What | Known since | Use instead |",
        "|---|---|---|",
    ]
    lines += [f"| {x['what']} | {x['since']} | `{x['use']}` |" for x in api["leaving"]]
    lines += ["", "## Host Plugin API", "", "| Symbol | Host | Sandbox Mock |", "|---|---|---|"]
    lines += [f"| FDIP.{k} | Yes | {'Yes' if k in sb_h else 'No'} |" for k in info["hostKeys"] if k not in OWN]
    lines += ["", "## Microkernel API", "", "| Symbol | Host | Sandbox Mock |", "|---|---|---|"]
    lines += [f"| FDIP.kernel.{k} | Yes | {'Yes' if k in sb_k else 'No'} |" for k in info["kernelKeys"]]
    lines += ["", "## Not for plugins", "", "PlayCED's own pages use these among themselves. They may change at any time: " + ", ".join("`FDIP.%s`" % k for k in OWN) + ".", ""]
    return "\n".join(lines)

def promises(doc):
    """What a list promises: { "plugin" or "kernel": (version, names) }."""
    number = lambda name: int((re.search(name + r" API Version: (\d+)", doc) or [0, 1])[1])
    names = set(re.findall(r"^\| (FDIP\.[\w.]+) \|", doc, re.M))
    return {"plugin": (number("Plugin"), {n for n in names if not n.startswith("FDIP.kernel.")}), "kernel": (number("Kernel"), {n for n in names if n.startswith("FDIP.kernel.")})}

def broken(old, new):
    """The names the new list no longer has although its version says that nothing was taken away."""
    was, now = promises(old), promises(new)
    return sorted(n for kind, (version, names) in was.items() if now[kind][0] == version for n in names - now[kind][1])

PLUGIN_PROBE = r"""
const fs = require("fs"), path = require("path"), dir = process.argv.at(1), out = [];
for (const f of fs.readdirSync(dir).filter(f => f.endsWith(".js")).sort()) {
  let meta = null;
  const FDIP = { registerSkeleton(m) { meta = m.meta; throw "enough"; } };
  global.window = { FDIP };
  try { new Function("FDIP", "window", fs.readFileSync(path.join(dir, f), "utf8"))(FDIP, global.window); } catch (e) { if (e !== "enough") throw e; }
  out.push(Object.assign({ file: f }, meta));
}
console.log(JSON.stringify(out));
"""
MARKS = ("<!-- plugins:start (written by tools/generate_api_surface.py) -->", "<!-- plugins:end -->")

def with_plugin_list(text):
    found = json.loads(subprocess.check_output([NODE, "-e", PLUGIN_PROBE, os.path.join(ROOT, "plugins")], text=True))
    rows = ["| Plugin | What it does |", "|---|---|"]
    for m in sorted(found, key=lambda m: m.get("title") or m["file"]):
        if not m.get("title") or not m.get("summary"):
            sys.exit(m["file"] + ": meta needs a title and a summary.")
        rows.append("| **%s** (`%s`) | %s %s |" % (m["title"], m["file"], m["summary"], "; ".join(m.get("features") or []) + "."))
    head, rest = text.split(MARKS[0], 1)
    return head + MARKS[0] + "\n\n" + "\n".join(rows) + "\n\n" + MARKS[1] + rest.split(MARKS[1], 1)[1]

SKELETON = ("<!-- skeleton:start (written by tools/generate_api_surface.py) -->", "<!-- skeleton:end -->")

def with_skeleton(text):
    head, rest = text.split(SKELETON[0], 1)
    return head + SKELETON[0] + "\n```javascript\n" + fdip_sandbox.SKELETON + "```\n" + SKELETON[1] + rest.split(SKELETON[1], 1)[1]

def main():
    md = build_doc()
    for name, made in (("FEATURES.md", with_plugin_list), (os.path.join("docs", "PLUGINS.md"), with_skeleton)):
        path = os.path.join(ROOT, name)
        with open(path, encoding="utf-8") as f:
            was = f.read()
        now = made(was)
        if "--check" in sys.argv and now != was:
            sys.exit(name + " is stale. Run tools/generate_api_surface.py.")
        if now != was:
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(now)
    target = os.path.join(ROOT, "API_SURFACE.md")
    if os.path.isfile(target):
        with open(target, encoding="utf-8") as f:
            gone = broken(f.read(), md)
        if gone:
            sys.exit("Plugins count on these, and they are gone: " + ", ".join(gone) + ". Bring them back, or raise the version (contract 62).")
    if "--check" in sys.argv:
        if not os.path.isfile(target) or open(target, encoding="utf-8").read() != md:
            sys.exit("API_SURFACE.md is missing or stale.")
        print("API_SURFACE.md verified.")
        return
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        f.write(md)
    print("Generated API_SURFACE.md")

if __name__ == "__main__":
    main()
