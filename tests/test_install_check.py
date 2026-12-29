# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for U.45 in fdip_launcher.py: --check and hardened --update FILE.zip."""
import hashlib
import os
import stat
import tempfile
import unittest
import zipfile
from pathlib import Path

import fdip_launcher


def make_install(root, version="0.9.1.6", extra=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    for name in ("fdip_host.py", "fdip_launcher.py", "fdip_sandbox.py"):
        (root / name).write_text(f'VERSION = "{version}"\n', encoding="utf-8")
    (root / "CITATION.cff").write_text(f"version: {version}\n", encoding="utf-8")
    if extra:
        for rel, body in extra.items():
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(body, encoding="utf-8")
    return root


def write_zip(path, entries, symlinks=()):
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in entries.items():
            zf.writestr(name, data)
        for name, target in symlinks:
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            zf.writestr(info, target)


class InstallCheckTest(unittest.TestCase):
    def test_clean_install_and_version_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = make_install(Path(tmp) / "PlayCED", "0.9.1.6")
            report = fdip_launcher.check_install(app)
            self.assertTrue(report["ok"], report)
            self.assertEqual(report["version"], "0.9.1.6")
            self.assertIn("Status: OK", fdip_launcher.format_install_check(report))

            (app / "fdip_sandbox.py").write_text('VERSION = "0.9.1.5"\n', encoding="utf-8")
            bad = fdip_launcher.check_install(app)
            self.assertFalse(bad["ok"])
            self.assertTrue(bad["versionMismatch"])

    def test_finds_nested_and_sibling_copies_without_touching_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = make_install(Path(tmp) / "PlayCED", "0.9.1.0")
            nested = make_install(app / "PlayCED-0.9.1.6", "0.9.1.6")
            sibling = make_install(Path(tmp) / "PlayCED-backup", "0.9.0.0")
            report = fdip_launcher.check_install(app)
            self.assertFalse(report["ok"])
            self.assertEqual(len(report["nestedCopies"]), 1)
            self.assertEqual(report["nestedCopies"][0]["version"], "0.9.1.6")
            self.assertEqual(len(report["newerCopies"]), 1)
            self.assertEqual(len(report["siblingCopies"]), 1)
            # Read-only guarantee: both copies still exist untouched.
            self.assertTrue((nested / "fdip_host.py").is_file())
            self.assertTrue((sibling / "fdip_host.py").is_file())

            # Older nested copy triggers a non-destructive cleanup tip.
            new_app = make_install(Path(tmp) / "PlayCED-new", "0.9.1.6")
            old_nested = make_install(new_app / "PlayCED-main", "0.9.1.0")
            older_rep = fdip_launcher.check_install(new_app)
            formatted = fdip_launcher.format_install_check(older_rep)
            self.assertIn("Tip:", formatted)
            self.assertIn("PlayCED-main", formatted)
            self.assertTrue((old_nested / "fdip_host.py").is_file())

    def test_checksums_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = make_install(Path(tmp) / "PlayCED", "0.9.1.6", {"README.md": "hello\n"})
            good_hash = hashlib.sha256(b"hello\n").hexdigest()
            (app / "SHA256SUMS.txt").write_text(f"{good_hash}  README.md\n", encoding="utf-8")
            self.assertTrue(fdip_launcher.check_install(app)["ok"])
            (app / "README.md").write_text("tampered\n", encoding="utf-8")
            rep = fdip_launcher.check_install(app)
            self.assertFalse(rep["ok"])
            self.assertEqual(rep["checksumMismatches"], ["README.md"])

    def test_update_flat_and_wrapped_zip_preserves_user_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            for label, prefix in (("flat", ""), ("wrapped", "PlayCED-0.9.2.0/")):
                with self.subTest(layout=label):
                    app = make_install(
                        Path(tmp) / f"app_{label}",
                        "0.9.1.6",
                        {
                            "LICENSE": "MY CUSTOM LICENSE",
                            "sandbox_plugins/mine.js": "// keep me",
                            "saved/work.json": "{}",
                            "user_notes.txt": "keep",
                        },
                    )
                    zpath = Path(tmp) / f"{label}.zip"
                    write_zip(
                        zpath,
                        {
                            f"{prefix}fdip_host.py": 'VERSION = "0.9.2.0"\n',
                            f"{prefix}fdip_launcher.py": 'VERSION = "0.9.2.0"\n',
                            f"{prefix}fdip_sandbox.py": 'VERSION = "0.9.2.0"\n',
                            f"{prefix}CITATION.cff": "version: 0.9.2.0\n",
                            f"{prefix}LICENSE": "OVERWRITE ATTEMPT",
                            f"{prefix}sandbox_plugins/mine.js": "// overwrite",
                            f"{prefix}saved/work.json": '{"bad":true}',
                            f"{prefix}core/new_file.js": "// added\n",
                        },
                    )
                    dry = fdip_launcher.update_from_zip(app, zpath, dry_run=True)
                    self.assertTrue(dry["dryRun"])
                    self.assertEqual(dry["newVersion"], "0.9.2.0")
                    self.assertFalse((app / "core" / "new_file.js").exists())

                    res = fdip_launcher.update_from_zip(app, zpath)
                    self.assertTrue(res["ok"])
                    self.assertTrue(res["afterCheck"]["ok"])
                    self.assertEqual(res["afterCheck"]["version"], "0.9.2.0")
                    self.assertTrue((app / "core" / "new_file.js").is_file())
                    self.assertTrue(Path(res["backupDir"]).is_dir())
                    self.assertEqual((app / "LICENSE").read_text(encoding="utf-8"), "MY CUSTOM LICENSE")
                    self.assertEqual((app / "sandbox_plugins" / "mine.js").read_text(encoding="utf-8"), "// keep me")
                    self.assertEqual((app / "saved" / "work.json").read_text(encoding="utf-8"), "{}")
                    self.assertEqual((app / "user_notes.txt").read_text(encoding="utf-8"), "keep")

    def test_update_rejects_unsafe_zip_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = make_install(Path(tmp) / "app", "0.9.1.6")
            cases = (
                ("zip_slip", {"../evil.py": "x", "fdip_host.py": 'VERSION = "2"\n', "fdip_launcher.py": 'VERSION = "2"\n'}, ()),
                ("abs_path", {"/tmp/evil.py": "x", "fdip_host.py": 'VERSION = "2"\n', "fdip_launcher.py": 'VERSION = "2"\n'}, ()),
                ("backslash", {"a\\..\\evil.py": "x", "fdip_host.py": 'VERSION = "2"\n', "fdip_launcher.py": 'VERSION = "2"\n'}, ()),
                ("symlink", {"fdip_host.py": 'VERSION = "2"\n', "fdip_launcher.py": 'VERSION = "2"\n'}, (("link.py", "/etc/passwd"),)),
                ("case_clash", {"fdip_host.py": 'VERSION = "2"\n', "fdip_launcher.py": 'VERSION = "2"\n', "a.txt": "1", "A.txt": "2"}, ()),
                ("not_playced", {"hello.txt": "hi"}, ()),
            )
            for name, entries, links in cases:
                with self.subTest(case=name):
                    zpath = Path(tmp) / f"{name}.zip"
                    write_zip(zpath, entries, symlinks=links)
                    with self.assertRaises(ValueError):
                        fdip_launcher.update_from_zip(app, zpath)
                    self.assertEqual(fdip_launcher.check_install(app)["version"], "0.9.1.6")

    def test_update_rolls_back_when_target_is_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = make_install(Path(tmp) / "app", "0.9.1.6", {"a.txt": "original"})
            outside = Path(tmp) / "outside.txt"
            outside.write_text("keep-outside", encoding="utf-8")
            (app / "z_link.txt").symlink_to(outside)
            zpath = Path(tmp) / "bad_target.zip"
            write_zip(
                zpath,
                {
                    "a.txt": "updated",
                    "new_created.txt": "temp",
                    "z_link.txt": "should-fail",
                    "fdip_host.py": 'VERSION = "0.9.2.0"\n',
                    "fdip_launcher.py": 'VERSION = "0.9.2.0"\n',
                },
            )
            with self.assertRaises(ValueError):
                fdip_launcher.update_from_zip(app, zpath)
            # Rolled back completely!
            self.assertEqual((app / "a.txt").read_text(encoding="utf-8"), "original")
            self.assertEqual(fdip_launcher.check_install(app)["version"], "0.9.1.6")
            self.assertFalse((app / "new_created.txt").exists())
            self.assertEqual(outside.read_text(encoding="utf-8"), "keep-outside")

    def test_workspace_status_exposes_install_check(self):
        st = fdip_launcher.get_workspace_status()
        self.assertIn("install_check", st)
        ic = st["install_check"]
        for key in ("ok", "version", "newerCopies"):
            self.assertIn(key, ic)

    def test_update_rejects_symlink_parent_with_nonexistent_subdir(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = make_install(Path(tmp) / "app", "0.9.1.6", {"a.txt": "original"})
            outside = Path(tmp) / "outside_dir"
            outside.mkdir()
            (app / "linkdir").symlink_to(outside)
            zpath = Path(tmp) / "parent_escape.zip"
            write_zip(
                zpath,
                {
                    "fdip_host.py": 'VERSION = "0.9.2.0"\n',
                    "fdip_launcher.py": 'VERSION = "0.9.2.0"\n',
                    "linkdir/newsub/escaped.txt": "escaped",
                },
            )
            with self.assertRaises(ValueError):
                fdip_launcher.update_from_zip(app, zpath)
            self.assertFalse((outside / "newsub").exists())
            self.assertEqual(fdip_launcher.check_install(app)["version"], "0.9.1.6")

    def test_inspect_rejects_exact_duplicate_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            zpath = Path(tmp) / "dup.zip"
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr("fdip_host.py", 'VERSION = "0.9.2.0"\n')
                zf.writestr("fdip_host.py", 'VERSION = "9.9.9.9"\n')
            with self.assertRaises(ValueError):
                fdip_launcher.inspect_update_zip(zpath)

    def test_bounded_zip_reader_stops_oversized_member(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = make_install(Path(tmp) / "app", "0.9.1.6")
            zpath = Path(tmp) / "big.zip"
            write_zip(
                zpath,
                {
                    "fdip_host.py": 'VERSION = "0.9.2.0"\n',
                    "fdip_launcher.py": 'VERSION = "0.9.2.0"\n',
                    "payload.bin": b"A" * 1024,
                },
            )
            old_limit = fdip_launcher.MAX_ZIP_SINGLE_BYTES
            fdip_launcher.MAX_ZIP_SINGLE_BYTES = 256
            try:
                with zipfile.ZipFile(zpath, "r") as zf:
                    with self.assertRaises(ValueError):
                        fdip_launcher._read_zip_member_bounded(zf, "payload.bin", 256)
                with self.assertRaises(ValueError):
                    fdip_launcher.update_from_zip(app, zpath)
            finally:
                fdip_launcher.MAX_ZIP_SINGLE_BYTES = old_limit
            self.assertFalse((app / "payload.bin").exists())

    def test_dot_slash_prefix_zip_inspects_and_updates(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = make_install(Path(tmp) / "app", "0.9.1.6")
            zpath = Path(tmp) / "dotslash.zip"
            write_zip(
                zpath,
                {
                    "./fdip_host.py": 'VERSION = "0.9.2.0"\n',
                    "./fdip_launcher.py": 'VERSION = "0.9.2.0"\n',
                    "./fdip_sandbox.py": 'VERSION = "0.9.2.0"\n',
                    "./CITATION.cff": "version: 0.9.2.0\n",
                },
            )
            plan = fdip_launcher.inspect_update_zip(zpath)
            self.assertEqual(plan["newVersion"], "0.9.2.0")
            self.assertIn("fdip_host.py", plan["applyEntryMap"])
            self.assertEqual(plan["applyEntryMap"]["fdip_host.py"], "./fdip_host.py")
            fdip_launcher.update_from_zip(app, zpath)
            self.assertEqual(fdip_launcher.check_install(app)["version"], "0.9.2.0")

    def test_case_variant_preserved_dir_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = make_install(Path(tmp) / "app", "0.9.1.6", {"Saved/keep.txt": "mine"})
            zpath = Path(tmp) / "case_saved.zip"
            write_zip(
                zpath,
                {
                    "fdip_host.py": 'VERSION = "0.9.2.0"\n',
                    "fdip_launcher.py": 'VERSION = "0.9.2.0"\n',
                    "fdip_sandbox.py": 'VERSION = "0.9.2.0"\n',
                    "CITATION.cff": "version: 0.9.2.0\n",
                    "SAVED/keep.txt": "theirs",
                    "Saved/keep.txt": "theirs-2",
                },
            )
            plan = fdip_launcher.inspect_update_zip(zpath)
            self.assertIn("SAVED/keep.txt", plan["preservedFiles"])
            self.assertIn("Saved/keep.txt", plan["preservedFiles"])
            self.assertNotIn("SAVED/keep.txt", plan["applyFiles"])
            fdip_launcher.update_from_zip(app, zpath)
            self.assertEqual((app / "Saved/keep.txt").read_text(encoding="utf-8"), "mine")

    def test_cli_check_and_update_flags(self):
        import io
        from contextlib import redirect_stderr, redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = fdip_launcher.main(["--check", "--json"])
        self.assertEqual(rc, 0, buf.getvalue())
        self.assertIn('"version":', buf.getvalue())

        err = io.StringIO()
        with redirect_stderr(err):
            rc2 = fdip_launcher.main(["--update"])
        self.assertEqual(rc2, 2)


if __name__ == "__main__":
    unittest.main()
