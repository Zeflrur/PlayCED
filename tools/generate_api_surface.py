#!/usr/bin/env python3
# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Generates and checks API_SURFACE.md from fdip_host.py and fdip_sandbox.py, and the plugin list in FEATURES.md
from what each plugin says about itself."""
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")

JS_PROBE = r"""
const fs = require("fs");
const hostSrc = fs.readFileSync(process.argv.at(1), "utf8");
const sbSrc = fs.readFileSync(process.argv.at(2), "utf8");
const i = hostSrc.indexOf("// ==== KERNEL v0.4 BEGIN ====");
const j = hostSrc.indexOf("// ==== KERNEL v0.4 END ====", i);
const win = { FDIP: {} };
new Function("window", hostSrc.slice(i, j))(win);

const hostKeys = Array.of(
  "TAU", "PHI", "PRESETS", "getSessions", "getLeader", "getAttempts", "showAttempt", "getShown", "watchShown", "attemptLayout", "takeThing", "things", "getCheckpoints",
  "getContainerOutline", "renderLayout", "layoutOf", "unitPath", "fitCanvas", "watchCanvas", "layoutPrefs", "addNote", "saveRun", "saveFile", "getUnit", "runAgain", "cut", "limits", "board",
  "getConfig", "registerFormula", "addToolbarButton", "addCompletionAction",
  "onSweepComplete", "onRunComplete", "registerSkeleton", "getPlugins", "registerPart", "registerBorderMaker", "registerExample", "getExamples", "tryExample", "registerExampleWindow", "color", "openLook", "openNews", "registerStudioPart", "getStudioParts", "arrangeStudio", "addMenu", "getFace", "showPart", "onCleanup", "syncPlugins", "openPluginModal", "closePluginModal",
  "theoreticalMinRadius", "theoreticalRadiusFor", "fullSizeCircle", "containsCircle", "getAllowedOverlapUnits",
  "kernel", "registerGeometry", "registerStage", "registerSolverMode", "runPipeline", "registerConstraintTerm", "blueprint"
);

const m = sbSrc.match(/function buildMockHostAPI\(stageEl, onRuntimeErr\)\s*\{[\s\S]*?return api;\s*\}/);
const stage = { innerHTML: "", appendChild: () => {} };
const mock = new Function("TAU", "MOCK_SESSIONS", m.at(0) + "\nreturn buildMockHostAPI(arguments[2], () => {});")(
  2 * Math.PI, Array.of({ id: 1, offset: 0, units: Array.of(), eta: 0, rEff: 0, status: "leader", rExpr: "", thetaExpr: "" }), stage
);

console.log(JSON.stringify({
  apiVersion: win.FDIP.kernel.apiVersion,
  limits: win.FDIP.kernel.limits,
  formulaParams: win.FDIP.kernel.FORMULA_PARAMS,
  hostKeys,
  kernelKeys: Object.keys(win.FDIP.kernel),
  sbHostKeys: Object.keys(mock),
  sbKernelKeys: Object.keys(mock.kernel || {})
}));
"""

def build_doc():
    out = subprocess.check_output([NODE, "-e", JS_PROBE, os.path.join(ROOT, "core", "fdip_kernel.js"), os.path.join(ROOT, "fdip_sandbox.py")], text=True)
    info = json.loads(out)
    sb_h, sb_k = set(info["sbHostKeys"]), set(info["sbKernelKeys"])
    lines = [
        "# PlayCED Public JavaScript API Surface (window.FDIP)",
        "",
        f"- Kernel API Version: {info['apiVersion']}",
        f"- Default Limits: {json.dumps(info['limits'], sort_keys=True)}",
        f"- Formula Scope: {', '.join(info['formulaParams'])}",
        "",
        "## Host Plugin API",
        "",
        "| Symbol | Host | Sandbox Mock |",
        "|---|---|---|",
    ]
    for k in info["hostKeys"]:
        lines.append(f"| FDIP.{k} | Yes | {'Yes' if k in sb_h else 'No'} |")
    lines.extend(["", "## Microkernel API", "", "| Symbol | Host | Sandbox Mock |", "|---|---|---|"])
    for k in info["kernelKeys"]:
        lines.append(f"| FDIP.kernel.{k} | Yes | {'Yes' if k in sb_k else 'No'} |")
    lines.append("")
    return "\n".join(lines)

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

def main():
    md = build_doc()
    features = os.path.join(ROOT, "FEATURES.md")
    with open(features, encoding="utf-8") as f:
        was = f.read()
    now = with_plugin_list(was)
    if "--check" in sys.argv and now != was:
        sys.exit("The plugin list in FEATURES.md is stale. Run tools/generate_api_surface.py.")
    if now != was:
        with open(features, "w", encoding="utf-8", newline="\n") as f:
            f.write(now)
    target = os.path.join(ROOT, "API_SURFACE.md")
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
