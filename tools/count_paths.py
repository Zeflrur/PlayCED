# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Count extension doors and execution paths so their number may only fall (U.39, IDEAS 25).

Uses only the Python standard library. Reads fdip_host.py, fdip_sandbox.py and core/*.js,
and compares against tools/path_counts_baseline.json when called with --check.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASELINE = ROOT / "tools" / "path_counts_baseline.json"

# Registration / extension functions discovered by reading source text (not runtime lists,
# so a list cannot be hidden behind a wrapper to fool the count).
_EXT_PATTERN = re.compile(
    r"\b(register[A-Z]\w*|addCompletionAction|addMenu|addToolbarButton|addSandboxToolbarButton)\b"
)

# The four distinct execution paths present in PlayCED as of 0.9.1.6.
_RUNNER_PATTERNS = {
    "host_sweep_loop": ("fdip_host.py", re.compile(r"\bfunction\s+stepSweep\s*\(")),
    "kernel_run_pipeline": ("core/fdip_kernel.js", re.compile(r"\bfunction\s+runPipeline\s*\(")),
    "wheel_runner": ("core/fdip_wheel.js", re.compile(r"\bconst\s+PLAYCED_WHEEL\s*=")),
    "legacy_engine_v1": ("fdip_host.py", re.compile(r"""getEngine\(\)\s*===\s*["']v1["']""")),
}


def scan_files(root):
    root = Path(root)
    files = []
    for name in ("fdip_host.py", "fdip_sandbox.py"):
        path = root / name
        if path.is_file():
            files.append((name, path))
    core_dir = root / "core"
    if core_dir.is_dir():
        for path in sorted(core_dir.glob("*.js")):
            files.append((f"core/{path.name}", path))
    return files


def count_paths(root=ROOT):
    root = Path(root)
    extensions = {}
    for rel, path in scan_files(root):
        text = path.read_text(encoding="utf-8", errors="ignore")
        for match in _EXT_PATTERN.finditer(text):
            name = match.group(1)
            extensions.setdefault(name, set()).add(rel)

    runners = []
    for runner_id, (rel, pattern) in _RUNNER_PATTERNS.items():
        path = root / rel
        if path.is_file() and pattern.search(path.read_text(encoding="utf-8", errors="ignore")):
            runners.append(runner_id)

    ext_names = sorted(extensions)
    runners.sort()
    return {
        "schemaVersion": 1,
        "extensionCount": len(ext_names),
        "runnerCount": len(runners),
        "extensions": ext_names,
        "runners": runners,
    }


def check_against_baseline(current, baseline):
    problems = []
    if current["extensionCount"] > baseline["extensionCount"]:
        added = sorted(set(current["extensions"]) - set(baseline["extensions"]))
        problems.append(
            f"extension doors rose from {baseline['extensionCount']} to {current['extensionCount']}"
            + (f" (added: {', '.join(added)})" if added else "")
        )
    if current["runnerCount"] > baseline["runnerCount"]:
        added = sorted(set(current["runners"]) - set(baseline["runners"]))
        problems.append(
            f"execution paths rose from {baseline['runnerCount']} to {current['runnerCount']}"
            + (f" (added: {', '.join(added)})" if added else "")
        )
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT), help="repository root")
    parser.add_argument("--baseline", default=str(DEFAULT_BASELINE), help="baseline JSON path")
    parser.add_argument("--json", action="store_true", help="print full JSON report")
    parser.add_argument("--check", action="store_true", help="fail if either count rose above baseline")
    parser.add_argument("--write-baseline", action="store_true", help="write current counts as the baseline")
    args = parser.parse_args(argv)

    current = count_paths(args.root)
    baseline_path = Path(args.baseline)

    if args.write_baseline:
        baseline_path.write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote baseline to {baseline_path}: {current['extensionCount']} extension doors, {current['runnerCount']} execution paths.")
        return 0

    if args.json:
        print(json.dumps(current, indent=2))
    else:
        print(f"Extension doors: {current['extensionCount']} ({', '.join(current['extensions'])})")
        print(f"Execution paths: {current['runnerCount']} ({', '.join(current['runners'])})")

    if args.check:
        if not baseline_path.is_file():
            print(f"Missing baseline file: {baseline_path}", file=sys.stderr)
            return 1
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        problems = check_against_baseline(current, baseline)
        if problems:
            for p in problems:
                print("FAIL: " + p, file=sys.stderr)
            return 1
        print(
            f"OK: counts did not rise (baseline: {baseline['extensionCount']} extension doors, "
            f"{baseline['runnerCount']} execution paths)."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
