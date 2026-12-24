# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Opt-in, atomic local NDJSON run-log storage. Not imported by the application."""
from dataclasses import dataclass
import ntpath
import os
import posixpath
import re
import sys
import tempfile
import threading
import time
from typing import Optional


# DECISION: proposed defaults; the maintainer should set final retention limits.
DEFAULT_PER_RUN_CAP = 32 * 1024 * 1024
DEFAULT_TOTAL_CAP = 256 * 1024 * 1024
DEFAULT_WARN_RATIO = 0.8
TURN_OFF_TEXT = "Set FDIP_RUN_LOGS=0 to turn run-log saving off."
_TRUNCATED_LINE = b'{"type":"log.truncated"}\n'
_RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


@dataclass(frozen=True)
class Notice:
    kind: str
    title: str
    body: str
    path: str
    bytes: int
    cap: int


@dataclass(frozen=True)
class SaveResult:
    path: Optional[str]
    bytes_written: int
    truncated: bool
    evicted: tuple
    notice: Optional[Notice]
    skipped: bool


def default_data_dir(env=None, platform=None, home=None):
    """Return the platform data folder without creating it."""
    env = os.environ if env is None else env
    platform = sys.platform if platform is None else platform
    home = os.path.expanduser("~") if home is None else home
    override = env.get("FDIP_DATA_DIR")
    if override:
        return override
    if platform.startswith("win") or platform == "nt":
        path = env.get("APPDATA") or ntpath.join(home, "AppData", "Roaming")
        return ntpath.join(path, "PlayCED")
    if platform == "darwin" or platform == "mac":
        return posixpath.join(home, "Library", "Application Support", "PlayCED")
    path = env.get("XDG_DATA_HOME") or posixpath.join(home, ".local", "share")
    return posixpath.join(path, "PlayCED")


class RunLogStore:
    def __init__(self, base_dir, enabled=True, per_run_cap=DEFAULT_PER_RUN_CAP,
                 total_cap=DEFAULT_TOTAL_CAP, warn_ratio=DEFAULT_WARN_RATIO,
                 clock=time.time, env=None):
        if per_run_cap < len(_TRUNCATED_LINE) or total_cap < 0:
            raise ValueError("invalid storage cap")
        if not 0 < warn_ratio <= 1:
            raise ValueError("warn_ratio must be in (0, 1]")
        self.base_dir = os.path.abspath(os.fspath(base_dir))
        self.runlogs_dir = os.path.join(self.base_dir, "runlogs")
        env = os.environ if env is None else env
        # The notices name FDIP_RUN_LOGS=0, so the store itself honours it.
        self.enabled = bool(enabled) and env.get("FDIP_RUN_LOGS") != "0"
        self.per_run_cap = int(per_run_cap)
        self.total_cap = int(total_cap)
        self.warn_ratio = float(warn_ratio)
        self.clock = clock
        self._lock = threading.RLock()
        self._first_notice_sent = False
        self._near_notice_sent = False
        self._cap_notice_sent = False
        self._cap_event_pending = False

    def _safe_folder(self, create=False):
        base = os.path.realpath(self.base_dir)
        if os.path.lexists(self.runlogs_dir) and os.path.islink(self.runlogs_dir):
            raise ValueError("RUNLOG_PATH_UNSAFE")
        if create:
            os.makedirs(self.runlogs_dir, exist_ok=True)
        folder = os.path.realpath(self.runlogs_dir)
        if os.path.commonpath((base, folder)) != base or not os.path.isdir(folder):
            raise ValueError("RUNLOG_PATH_UNSAFE")
        return folder

    def _target(self, run_id, folder):
        if not isinstance(run_id, str) or not _RUN_ID.fullmatch(run_id) or ".." in run_id:
            raise ValueError("INVALID_RUN_ID")
        target = os.path.join(folder, run_id + ".ndjson")
        if os.path.lexists(target) and os.path.islink(target):
            raise ValueError("RUNLOG_PATH_UNSAFE")
        resolved = os.path.realpath(target)
        if os.path.commonpath((folder, resolved)) != folder:
            raise ValueError("RUNLOG_PATH_UNSAFE")
        return target

    @staticmethod
    def _line_bytes(line):
        if isinstance(line, bytes):
            data = line
        elif isinstance(line, str):
            data = line.encode("utf-8")
        else:
            raise TypeError("run-log lines must be str or bytes")
        if not data.endswith(b"\n"):
            data += b"\n"
        return data

    def _usage_unlocked(self, folder=None):
        if folder is None:
            # Nothing saved yet: report zero without creating anything.
            folder = self._safe_folder() if os.path.lexists(self.runlogs_dir) else None
        files = []
        for name in os.listdir(folder) if folder else ():
            # Only run logs count and can be evicted; never other people's files.
            if not (name.endswith(".ndjson") and _RUN_ID.fullmatch(name[:-7])):
                continue
            path = os.path.join(folder, name)
            if os.path.islink(path) or not os.path.isfile(path):
                continue
            stat = os.stat(path)
            files.append((name, stat.st_size, stat.st_mtime))
        used = sum(item[1] for item in files)
        return {"files": len(files), "bytes": used, "cap": self.total_cap,
                "ratio": used / self.total_cap if self.total_cap else (1.0 if used else 0.0)}, files

    def usage(self):
        with self._lock:
            return self._usage_unlocked()[0]

    def set_enabled(self, enabled):
        with self._lock:
            self.enabled = bool(enabled)
            if not self.enabled:
                return Notice("disabled_warning", "Run-log saving is off",
                              "New run logs will not be saved. " + TURN_OFF_TEXT,
                              self.runlogs_dir, 0, self.total_cap)
            return None

    def _notice(self, kind, title, body, size):
        return Notice(kind, title, body, self.runlogs_dir, size, self.total_cap)

    def save(self, run_id, lines):
        with self._lock:
            if not self.enabled:
                return SaveResult(None, 0, False, (), None, True)
            folder = self._safe_folder(create=True)
            target = self._target(run_id, folder)
            fd, temp_path = tempfile.mkstemp(prefix=".runlog-", suffix=".tmp", dir=folder)
            truncated = False
            written = 0
            try:
                with os.fdopen(fd, "wb") as stream:
                    line_sizes = []
                    for line in lines:
                        data = self._line_bytes(line)
                        if written + len(data) <= self.per_run_cap:
                            stream.write(data)
                            written += len(data)
                            line_sizes.append(len(data))
                            continue
                        truncated = True
                        while line_sizes and written + len(_TRUNCATED_LINE) > self.per_run_cap:
                            size = line_sizes.pop()
                            stream.seek(-size, os.SEEK_END)
                            stream.truncate()
                            written -= size
                        stream.seek(0, os.SEEK_END)
                        stream.write(_TRUNCATED_LINE)
                        written += len(_TRUNCATED_LINE)
                        break
                    stream.flush()
                    os.fsync(stream.fileno())
                if os.path.lexists(target) and os.path.islink(target):
                    raise ValueError("RUNLOG_PATH_UNSAFE")
                os.replace(temp_path, target)
                temp_path = None
                stamp = float(self.clock())
                os.utime(target, (stamp, stamp))
            finally:
                if temp_path and os.path.exists(temp_path):
                    os.unlink(temp_path)

            usage, files = self._usage_unlocked(folder)
            evicted = []
            for name, size, modified in sorted(files, key=lambda item: (item[2], item[0])):
                if usage["bytes"] <= self.total_cap:
                    break
                if name == os.path.basename(target):
                    continue
                os.unlink(os.path.join(folder, name))
                evicted.append(os.path.join(folder, name))
                usage["bytes"] -= size
                usage["files"] -= 1
            usage["ratio"] = (usage["bytes"] / self.total_cap if self.total_cap
                              else (1.0 if usage["bytes"] else 0.0))

            notice = None
            near = usage["ratio"] >= self.warn_ratio
            cap_event = bool(evicted) or truncated
            if cap_event and not self._cap_notice_sent:
                self._cap_event_pending = True
            if not self._first_notice_sent:
                extra = " Storage is nearing its total cap." if near else ""
                body = ("Run logs save the run's layouts and formulas in this folder: "
                        f"{self.runlogs_dir}. Each run is capped at {self.per_run_cap} bytes; "
                        f"all run logs together are capped at {self.total_cap} bytes. "
                        "Logs stay on this computer. " + TURN_OFF_TEXT + extra)
                notice = self._notice("first_save", "Run logs are saved on this computer", body,
                                      usage["bytes"])
                self._first_notice_sent = True
                if near:
                    self._near_notice_sent = True
            elif self._cap_event_pending and not self._cap_notice_sent:
                notice = self._notice("cap_reached", "Run-log storage limit reached",
                                      "A run log was truncated or older logs were evicted to respect storage limits.",
                                      usage["bytes"])
                self._cap_notice_sent = True
                self._cap_event_pending = False
            elif near and not self._near_notice_sent:
                notice = self._notice("near_cap", "Run-log storage is nearly full",
                                      f"Run-log storage has reached {usage['ratio']:.0%} of its total cap.",
                                      usage["bytes"])
                self._near_notice_sent = True
            return SaveResult(target, written, truncated, tuple(evicted), notice, False)
