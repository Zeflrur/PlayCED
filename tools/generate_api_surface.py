#!/usr/bin/env python3
# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Generates and checks API_SURFACE.md from fdip_host.py and fdip_sandbox.py."""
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
  "TAU", "PHI", "PRESETS", "getSessions", "getLeader", "getCheckpoints",
  "getContainerOutline", "renderLayout", "fitCanvas", "watchCanvas", "layoutPrefs", "addNote", "saveRun",
  "getConfig", "registerFormula", "addToolbarButton", "addCompletionAction",
  "onSweepComplete", "onRunComplete", "registerPart", "getFace", "showPart", "onCleanup", "syncPlugins", "openPluginModal", "closePluginModal",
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
  sbHostKeys: Object.keys(mock).filter(k => k !== "registerSkeleton"),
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

def main():
    md = build_doc()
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
