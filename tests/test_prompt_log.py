# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for tools/log_prompt.py and data/prompt_log.json."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools" / "log_prompt.py"
REAL_LEDGER = ROOT / "data" / "prompt_log.json"


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )


class TestPromptLog(unittest.TestCase):
    def test_real_ledger_valid(self) -> None:
        r = run_cli("--file", str(REAL_LEDGER), "check")
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn("OK:", r.stdout)
        data = json.loads(REAL_LEDGER.read_text(encoding="utf-8"))
        ids = [e["id"] for e in data["entries"]]
        self.assertIn("PL-0001", ids)
        self.assertIn("PL-0008", ids)

    def test_add_list_lineage_and_sync_temp(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ledger = Path(td) / "prompt_log.json"
            citations = Path(td) / "citations.json"
            citations.write_text(json.dumps({"schemaVersion": 1, "record": {"complete": False}}), encoding="utf-8")

            r1 = run_cli(
                "--file", str(ledger), "add",
                "--from", "Zeflrur", "--to", "Model A",
                "--release", "0.9.3.0", "--kind", "brainstorm",
                "--summary", "First idea", "--date", "2026-12-30",
            )
            self.assertEqual(r1.returncode, 0, r1.stderr)
            e1 = json.loads(r1.stdout)
            self.assertEqual(e1["id"], "PL-0001")

            r2 = run_cli(
                "--file", str(ledger), "add",
                "--from", "Zeflrur", "--to", "Model B",
                "--release", "0.9.3.1", "--kind", "implementation",
                "--summary", "Built on first idea", "--built-on", "PL-0001",
                "--date", "2026-12-30",
            )
            self.assertEqual(r2.returncode, 0, r2.stderr)
            e2 = json.loads(r2.stdout)
            self.assertEqual(e2["id"], "PL-0002")

            rl = run_cli("--file", str(ledger), "list", "--to", "Model B", "--json")
            self.assertEqual(rl.returncode, 0, rl.stderr)
            listed = json.loads(rl.stdout)
            self.assertEqual(len(listed), 1)
            self.assertEqual(listed[0]["id"], "PL-0002")

            rlin = run_cli("--file", str(ledger), "lineage", "PL-0002")
            self.assertEqual(rlin.returncode, 0, rlin.stderr)
            self.assertIn("PL-0001", rlin.stdout)

            rlin_up = run_cli("--file", str(ledger), "lineage", "PL-0001")
            self.assertEqual(rlin_up.returncode, 0, rlin_up.stderr)
            self.assertIn("PL-0002", rlin_up.stdout)

            # Dangling ref rejected
            rbad = run_cli(
                "--file", str(ledger), "add",
                "--to", "Model C", "--summary", "Bad ref", "--built-on", "PL-9999",
            )
            self.assertNotEqual(rbad.returncode, 0)

            # sync-citations --write updates summary without flipping record.complete
            rs = run_cli("--file", str(ledger), "sync-citations", "--citations", str(citations), "--write")
            self.assertEqual(rs.returncode, 0, rs.stderr)
            cit_after = json.loads(citations.read_text(encoding="utf-8"))
            self.assertFalse(cit_after["record"]["complete"])
            self.assertEqual(cit_after["promptLedger"]["entryCount"], 2)

    def test_detects_cycle(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ledger = Path(td) / "cycle.json"
            ledger.write_text(json.dumps({
                "schemaVersion": 1,
                "entries": [
                    {"id": "PL-0001", "date": "2026-12-30", "from": "Z", "to": "A", "kind": "note", "summary": "a", "built_on": ["PL-0002"]},
                    {"id": "PL-0002", "date": "2026-12-30", "from": "Z", "to": "B", "kind": "note", "summary": "b", "built_on": ["PL-0001"]},
                ],
            }), encoding="utf-8")
            rc = run_cli("--file", str(ledger), "check")
            self.assertNotEqual(rc.returncode, 0)
            self.assertIn("Cycle", rc.stderr)


if __name__ == "__main__":
    unittest.main()
