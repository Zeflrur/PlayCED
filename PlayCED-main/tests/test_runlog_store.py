# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import fdip_runlog as runlog
from tests._kernel_test_util import ROOT


class RunLogStoreTests(unittest.TestCase):
    def setUp(self):
        # Keep the caller's FDIP_RUN_LOGS out of the tests.
        patcher = mock.patch.dict(os.environ)
        patcher.start()
        self.addCleanup(patcher.stop)
        os.environ.pop("FDIP_RUN_LOGS", None)

    def test_default_paths_are_pure_and_platform_specific(self):
        self.assertEqual(runlog.default_data_dir({}, "linux", "/home/u"),
                         "/home/u/.local/share/PlayCED")
        self.assertEqual(runlog.default_data_dir({"XDG_DATA_HOME": "/data"}, "linux", "/h"),
                         "/data/PlayCED")
        self.assertEqual(runlog.default_data_dir({}, "darwin", "/Users/u"),
                         "/Users/u/Library/Application Support/PlayCED")
        self.assertEqual(runlog.default_data_dir({"APPDATA": r"C:\Users\u\Roaming"}, "win32", r"C:\u"),
                         r"C:\Users\u\Roaming\PlayCED")
        self.assertEqual(runlog.default_data_dir({"FDIP_DATA_DIR": "/custom"}, "linux", "/h"), "/custom")

    def test_truncates_only_at_line_boundary_and_appends_marker(self):
        with tempfile.TemporaryDirectory() as folder:
            store = runlog.RunLogStore(folder, per_run_cap=40, total_cap=100)
            result = store.save("run-1", ["1234567890", "abcdefghij", "this line is too long"])
            self.assertTrue(result.truncated)
            with open(result.path, "rb") as stream:
                self.assertEqual(stream.read(), b"1234567890\n" +
                                 b'{"type":"log.truncated"}\n')
            self.assertLessEqual(result.bytes_written, 40)

    def test_oldest_files_evicted_but_current_file_is_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            store = runlog.RunLogStore(folder, per_run_cap=100, total_cap=12)
            a = store.save("a", ["1234"])
            os.utime(a.path, (1, 1))
            b = store.save("b", ["5678"])
            os.utime(b.path, (2, 2))
            c = store.save("c", ["abcd"])
            self.assertEqual(c.evicted, (a.path,))
            self.assertFalse(os.path.exists(a.path))
            self.assertTrue(os.path.exists(b.path))
            self.assertTrue(os.path.exists(c.path))
            self.assertEqual(store.usage()["bytes"], 10)  # current file is never evicted

    def test_several_programs_can_save_into_one_folder(self):
        code = ("import sys, fdip_runlog as r\ns = r.RunLogStore(sys.argv[1], total_cap=400, env={})\n"
                "for i in range(120):\n    s.save('%s-%d' % (sys.argv[2], i % 9), ['x' * 60])\n")
        with tempfile.TemporaryDirectory() as folder:
            work = [subprocess.Popen([sys.executable, "-c", code, folder, str(k)], cwd=ROOT, stderr=subprocess.PIPE, text=True) for k in range(4)]
            for w in work:
                self.assertEqual((w.communicate()[1], w.returncode), ("", 0))
            store = runlog.RunLogStore(folder, total_cap=400)
            self.assertLessEqual(store.usage()["bytes"], 400)
            self.assertEqual([n for n in os.listdir(store.runlogs_dir) if not n.endswith(".ndjson")], [], "nothing half written is left")
            for name in os.listdir(store.runlogs_dir):
                with open(os.path.join(store.runlogs_dir, name), encoding="utf-8") as f:
                    self.assertEqual(f.read(), "x" * 60 + "\n")

    def test_rejects_traversal_and_symlink_targets(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as outside:
            store = runlog.RunLogStore(folder)
            for bad in ("../escape", "a/b", "..", "/tmp/x", "a\x00b"):
                with self.assertRaises(ValueError):
                    store.save(bad, ["{}"])
            os.makedirs(store.runlogs_dir, exist_ok=True)
            victim = os.path.join(outside, "victim")
            with open(victim, "w") as stream:
                stream.write("safe")
            os.symlink(victim, os.path.join(store.runlogs_dir, "linked.ndjson"))
            with self.assertRaisesRegex(ValueError, "RUNLOG_PATH_UNSAFE"):
                store.save("linked", ["{}"])
            with open(victim, encoding="utf-8") as stream:
                self.assertEqual(stream.read(), "safe")

    def test_write_failure_leaves_no_final_or_temporary_file(self):
        with tempfile.TemporaryDirectory() as folder:
            store = runlog.RunLogStore(folder)
            original = store._line_bytes
            calls = 0
            def fail_second(line):
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise OSError("simulated disk failure")
                return original(line)
            with mock.patch.object(store, "_line_bytes", side_effect=fail_second):
                with self.assertRaises(OSError):
                    store.save("failed", ["first", "second"])
            self.assertFalse(os.path.exists(os.path.join(store.runlogs_dir, "failed.ndjson")))
            self.assertEqual(os.listdir(store.runlogs_dir), [])

    def test_notice_sequence_first_near_and_cap_once(self):
        with tempfile.TemporaryDirectory() as folder:
            store = runlog.RunLogStore(folder, per_run_cap=64, total_cap=25, warn_ratio=0.8)
            first = store.save("one", ["123456789"])
            self.assertEqual(first.notice.kind, "first_save")
            self.assertIn(store.runlogs_dir, first.notice.body)
            self.assertIn("layouts and formulas", first.notice.body)
            self.assertIn("FDIP_RUN_LOGS=0", first.notice.body)
            near = store.save("two", ["123456789"])
            self.assertEqual(near.notice.kind, "near_cap")
            capped = store.save("three", ["123456789"])
            self.assertEqual(capped.notice.kind, "cap_reached")
            later = store.save("four", ["x"])
            self.assertIsNone(later.notice)

    def test_truncation_on_first_save_defers_cap_notice_once(self):
        with tempfile.TemporaryDirectory() as folder:
            store = runlog.RunLogStore(folder, per_run_cap=30, total_cap=100)
            first = store.save("large", ["a" * 40])
            self.assertTrue(first.truncated)
            self.assertEqual(first.notice.kind, "first_save")
            second = store.save("small", ["ok"])
            self.assertEqual(second.notice.kind, "cap_reached")
            third = store.save("small2", ["ok"])
            self.assertIsNone(third.notice)

    def test_disabled_store_skips_writes_and_warns(self):
        with tempfile.TemporaryDirectory() as folder:
            store = runlog.RunLogStore(folder, enabled=False)
            self.assertEqual(store.save("r", ["{}"]),
                             runlog.SaveResult(None, 0, False, (), None, True))
            notice = store.set_enabled(False)
            self.assertEqual(notice.kind, "disabled_warning")
            self.assertFalse(os.path.exists(store.runlogs_dir))

    def test_usage_before_first_save_is_zero_and_creates_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            store = runlog.RunLogStore(folder)
            self.assertEqual((store.usage()["files"], store.usage()["bytes"]), (0, 0))
            self.assertFalse(os.path.exists(store.runlogs_dir))

    def test_eviction_never_touches_files_that_are_not_run_logs(self):
        with tempfile.TemporaryDirectory() as folder:
            store = runlog.RunLogStore(folder, total_cap=12)
            os.makedirs(store.runlogs_dir)
            others = [os.path.join(store.runlogs_dir, n) for n in ("notes.txt", ".runlog-x.tmp")]
            for path in others:
                with open(path, "w") as stream:
                    stream.write("x" * 30)
                os.utime(path, (1, 1))
            self.assertEqual(store.save("run", ["abcd"]).evicted, ())
            self.assertTrue(all(map(os.path.exists, others)))
            self.assertEqual(store.usage()["bytes"], 5)

    def test_environment_variable_named_in_notices_turns_saving_off(self):
        with tempfile.TemporaryDirectory() as folder:
            store = runlog.RunLogStore(folder, env={"FDIP_RUN_LOGS": "0"})
            self.assertTrue(store.save("r", ["{}"]).skipped)
            self.assertFalse(os.path.exists(store.runlogs_dir))


if __name__ == "__main__":
    unittest.main()
