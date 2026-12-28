# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The folder "Saved": one place on this computer for everything a person keeps, and for the logs. Pages reach it through fdip_host.py and never see a path
outside of it. Large texts are packed and unpacked by themselves, a name that is taken gets a number, and what is thrown away lies in a bin first. Contract 64."""
import gzip
import io
import ntpath
import os
import posixpath
import re
import shutil
import sys
import tempfile
import threading
import time
import zipfile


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


class SavedError(ValueError):
    """Something the person should read."""


class SavedFolder:
    DEEP = 3                                  # folders and file name together
    LARGE = 64 * 1024 * 1024                  # the most one file may hold
    PACK_FROM = 64 * 1024                     # texts from this size on are packed
    PART = 1024 * 1024                        # a log begins a new part after this, and the full one is packed
    SPARE = 100 * 1024 * 1024                 # what stays free on the disk
    TEXTS = (".json", ".ndjson", ".txt", ".csv", ".svg", ".dxf", ".stl", ".html", ".js", ".md")
    BIN = ".bin"
    _PART = re.compile(r"^[^\x00-\x1f\x7f/\\:*?\"<>|]{1,120}$")
    _TAKEN = re.compile(r"^(con|prn|aux|nul|com\d|lpt\d)(\.|$)", re.I)      # names that Windows keeps for itself

    def __init__(self, base=None):
        self.base = os.path.abspath(base or os.path.join(default_data_dir(), "saved"))
        self._lock = threading.RLock()

    def _parts(self, name):
        parts = name.split("/") if isinstance(name, str) else []
        if not 1 <= len(parts) <= self.DEEP or not all(self._PART.match(p) and p[0] != "." and p[-1] not in ". " and p[0] != " " and not self._TAKEN.match(p) for p in parts):
            raise SavedError("This name cannot be used: %s" % str(name)[:80])
        return parts

    def _path(self, name):
        """Where a name lies. It cannot lead out of the folder, not even through a link."""
        parts, at = self._parts(name), self.base
        for part in parts:
            at = os.path.join(at, part)
            if os.path.islink(at):
                raise SavedError("A link is not followed: %s" % name)
        return at

    def _there(self, name):
        """The file as it lies on the disk: the path and whether it is packed, or None."""
        path = self._path(name)
        for p, packed in ((path, False), (path + ".gz", True)):
            if os.path.isfile(p) and not os.path.islink(p):
                return p, packed
        return None

    def _put(self, path, data):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if shutil.disk_usage(os.path.dirname(path)).free < len(data) + self.SPARE:
            raise SavedError("The disk is almost full, so nothing was saved.")
        fd, part = tempfile.mkstemp(prefix=".part-", dir=os.path.dirname(path))
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            os.replace(part, path)            # nobody ever reads half a file
        except BaseException:
            if os.path.exists(part):
                os.unlink(part)
            raise

    def free_name(self, name):
        """The name, or the first one with a number that is free."""
        head, tail = os.path.splitext(name)
        out, n = name, 2
        while self._there(out):
            out, n = "%s %d%s" % (head, n, tail), n + 1
        return out

    def write(self, name, data, again=False):
        """Save bytes under a name and return the name they got. again: take the place of what is there; the old one goes to the bin."""
        with self._lock:
            path = self._path(name)
            if len(data) > self.LARGE:
                raise SavedError("This file is larger than %d MB." % (self.LARGE >> 20))
            if self._there(name):
                if again:
                    self.drop(name)
                else:
                    name = self.free_name(name)
                    path = self._path(name)
            if len(data) >= self.PACK_FROM and name.lower().endswith(self.TEXTS):
                path, data = path + ".gz", gzip.compress(data, 6)
            self._put(path, data)
            return name

    def read(self, name):
        there = self._there(name)
        if not there:
            raise SavedError("There is no %s here." % name)
        with (gzip.open if there[1] else open)(there[0], "rb") as f:
            data = f.read(self.LARGE + 1)
        if len(data) > self.LARGE:
            raise SavedError("This file is larger than %d MB." % (self.LARGE >> 20))
        return data

    def _walk(self, top, deep=1):
        if not os.path.isdir(top) or os.path.islink(top):
            return
        for entry in sorted(os.scandir(top), key=lambda e: e.name):
            if entry.name.startswith(".") or entry.is_symlink():
                continue
            if entry.is_dir():
                if deep < self.DEEP:
                    yield from self._walk(entry.path, deep + 1)
            elif entry.is_file():
                yield entry

    def _entry(self, e, top):
        packed, stat = e.name.endswith(".gz"), e.stat()
        name = os.path.relpath(e.path, top).replace(os.sep, "/")
        return {"name": name[:-3] if packed else name, "size": stat.st_size, "at": int(stat.st_mtime * 1000), "packed": packed}

    def list(self):
        with self._lock:
            files, away = [self._entry(e, self.base) for e in self._walk(self.base)], os.path.join(self.base, self.BIN)
            gone = [dict(self._entry(e, away), away=True) for e in self._walk(away, 0)]
        return {"folder": self.base, "files": files, "bin": gone, "used": sum(f["size"] for f in files + gone)}

    def move(self, name, to):
        with self._lock:
            there, target = self._there(name), self._path(to)
            if not there:
                raise SavedError("There is no %s here." % name)
            if self._there(to):
                raise SavedError("There is already a %s." % to)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            os.replace(there[0], target + (".gz" if there[1] else ""))
            self._tidy(name)
            return to

    def drop(self, name):
        """Into the bin. Returns what back() wants."""
        with self._lock:
            there = self._there(name)
            if not there:
                raise SavedError("There is no %s here." % name)
            stamp = time.strftime("%Y-%m-%d %H%M%S")
            slot, n = stamp, 2
            while os.path.exists(os.path.join(self.base, self.BIN, slot)):
                slot, n = "%s-%d" % (stamp, n), n + 1
            target = os.path.join(self.base, self.BIN, slot, *name.split("/")) + (".gz" if there[1] else "")
            os.makedirs(os.path.dirname(target), exist_ok=True)
            os.replace(there[0], target)
            self._tidy(name)
            return slot + "/" + name

    def back(self, token):
        with self._lock:
            slot, _, name = token.partition("/") if isinstance(token, str) else ("", "", "")
            if not re.match(r"^\d{4}-\d\d-\d\d \d{6}(-\d+)?$", slot):
                raise SavedError("This is not in the bin.")
            self._parts(name)
            at = os.path.join(self.base, self.BIN, slot, *name.split("/"))
            packed = not os.path.isfile(at)
            if packed and not os.path.isfile(at + ".gz"):
                raise SavedError("This is not in the bin.")
            out = self.free_name(name)
            target = self._path(out) + (".gz" if packed else "")
            os.makedirs(os.path.dirname(target), exist_ok=True)
            os.replace(at + (".gz" if packed else ""), target)
            shutil.rmtree(os.path.join(self.base, self.BIN, slot), ignore_errors=True)
            return out

    def empty_bin(self):
        with self._lock:
            shutil.rmtree(os.path.join(self.base, self.BIN), ignore_errors=True)

    def _tidy(self, name):
        for i in range(name.count("/"), 0, -1):      # a folder that is empty now is no folder any more
            try:
                os.rmdir(os.path.join(self.base, *name.split("/")[:i]))
            except OSError:
                break

    def log(self, name, line):
        """Add a line to a log. A full part gets a number and is packed, so a log can grow for ever and only its newest part is ever rewritten."""
        with self._lock:
            path = self._path(name)
            if not name.endswith(".ndjson"):
                raise SavedError("A log ends in .ndjson")
            data = line.encode("utf-8") + b"\n"
            if b"\n" in data[:-1] or len(data) > self.PART:
                raise SavedError("One line of a log is one short piece of JSON.")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            if shutil.disk_usage(os.path.dirname(path)).free < self.SPARE:
                raise SavedError("The disk is almost full, so nothing was written down.")
            if os.path.isfile(path) and os.path.getsize(path) + len(data) > self.PART:
                n = 1
                while self._there("%s-%03d.ndjson" % (name[:-7], n)):
                    n += 1
                with open(path, "rb") as f:
                    self._put(self._path("%s-%03d.ndjson" % (name[:-7], n)) + ".gz", gzip.compress(f.read(), 6))
                os.unlink(path)
            with open(path, "ab") as f:
                f.write(data)

    def zip(self, folder=""):
        """Everything, or one folder, as a zip in memory. Packed texts are unpacked in it, so any program can read them."""
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for f in self.list()["files"]:
                if not folder or f["name"].startswith(folder + "/"):
                    z.writestr(zipfile.ZipInfo(f["name"], time.localtime(f["at"] / 1000)[:6]), self.read(f["name"]), zipfile.ZIP_DEFLATED)
        return out.getvalue()
