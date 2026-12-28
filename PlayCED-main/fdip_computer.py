# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""What this computer is doing right now, for the card "This computer" on the home screen: how busy it is, memory, disk, warmth, battery and graphics.
It only reads what the system tells everybody, asks nothing of the internet, and keeps nothing. What a system does not say is left out, never guessed. Contract 69."""
import glob
import os
import platform
import shutil
import sys
import threading
import time

STARTED = time.time()


def _read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def _number(text, scale=1.0):
    try:
        return float(text.strip()) / scale
    except ValueError:
        return None


# --- Linux, and so the Steam Deck: plain files that every program may read.
def linux_ticks(stat):
    """(busy, all) from the first line of /proc/stat."""
    parts = [int(p) for p in stat.split("\n", 1)[0].split()[1:9]]
    idle = parts[3] + (parts[4] if len(parts) > 4 else 0)
    return sum(parts) - idle, sum(parts)


def linux_memory(info):
    """(all, free for programs) in bytes from /proc/meminfo."""
    found = {line.split(":")[0]: int(line.split()[1]) * 1024 for line in info.splitlines() if ":" in line and line.split()[1:] and line.split()[1].isdigit()}
    return found["MemTotal"], found.get("MemAvailable", found.get("MemFree", 0))


def linux_warmth(root="/sys/class"):
    """Degrees of the processor, by the sensor that is named after it."""
    for hw in sorted(glob.glob(os.path.join(root, "hwmon", "hwmon*"))):
        if _read(os.path.join(hw, "name")).strip() in ("k10temp", "coretemp", "zenpower", "cpu_thermal"):
            value = _number(_read(os.path.join(hw, "temp1_input")), 1000)
            if value is not None and 0 < value < 130:
                return value
    for zone in sorted(glob.glob(os.path.join(root, "thermal", "thermal_zone*"))):
        if _read(os.path.join(zone, "type")).strip() in ("x86_pkg_temp", "cpu-thermal", "cpu_thermal"):
            value = _number(_read(os.path.join(zone, "temp")), 1000)
            if value is not None and 0 < value < 130:
                return value
    return None


def linux_battery(root="/sys/class"):
    for supply in sorted(glob.glob(os.path.join(root, "power_supply", "*"))):
        if _read(os.path.join(supply, "type")).strip() == "Battery" and _read(os.path.join(supply, "scope")).strip() != "Device":      # not the one of a mouse
            value = _number(_read(os.path.join(supply, "capacity")))
            if value is not None:
                return {"percent": value, "charging": _read(os.path.join(supply, "status")).strip() in ("Charging", "Full", "Not charging")}
    return None


def linux_graphics(root="/sys/class"):
    """How busy the graphics chip is. The drivers of AMD chips say it, such as the one in a Steam Deck; others do not."""
    for card in sorted(glob.glob(os.path.join(root, "drm", "card[0-9]*", "device", "gpu_busy_percent"))):
        value = _number(_read(card))
        if value is not None and 0 <= value <= 100:
            return value
    return None


# --- Windows: three calls that every version since 2000 has.
def _windows():
    import ctypes
    from ctypes import wintypes

    class Memory(ctypes.Structure):
        _fields_ = [("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD)] + [(n, ctypes.c_ulonglong) for n in ("total", "free", "pageTotal", "pageFree", "virtualTotal", "virtualFree", "extended")]

    class Power(ctypes.Structure):
        _fields_ = [(n, ctypes.c_ubyte) for n in ("line", "flag", "percent", "saver")] + [("left", wintypes.DWORD), ("full", wintypes.DWORD)]

    idle, kernel, user, memory, power = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME(), Memory(), Power()
    memory.dwLength = ctypes.sizeof(Memory)
    out, k = {}, ctypes.windll.kernel32
    ticks = lambda t: (t.dwHighDateTime << 32) + t.dwLowDateTime
    if k.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
        whole = ticks(kernel) + ticks(user)                  # the time of the kernel holds the idle time
        out["ticks"] = (whole - ticks(idle), whole)
    if k.GlobalMemoryStatusEx(ctypes.byref(memory)):
        out["memory"] = (memory.total, memory.free)
    if k.GetSystemPowerStatus(ctypes.byref(power)) and power.percent <= 100:
        out["battery"] = {"percent": float(power.percent), "charging": power.line == 1}
    return out


class Computer:
    """Keeps the last count of the processor's time, because "busy" is always busy since the last look."""

    def __init__(self):
        self._lock, self._last = threading.Lock(), None

    def _raw(self):
        if sys.platform.startswith("linux"):
            out = {}
            try:
                out["ticks"] = linux_ticks(_read("/proc/stat"))
            except (ValueError, IndexError):
                pass
            try:
                out["memory"] = linux_memory(_read("/proc/meminfo"))
            except (ValueError, KeyError, IndexError):
                pass
            out.update(warmth=linux_warmth(), battery=linux_battery(), graphics=linux_graphics())
            return out
        if sys.platform.startswith("win"):
            try:
                return _windows()
            except (OSError, AttributeError, ImportError, ValueError):
                return {}
        return {}                                             # a Mac tells its load below, and the rest only to programs made for it

    def _busy(self, ticks):
        if not ticks:
            return None
        if self._last is None:
            self._last = ticks
            time.sleep(0.12)
            ticks = self._raw().get("ticks") or ticks
        busy, whole = ticks[0] - self._last[0], ticks[1] - self._last[1]
        if whole > 0:
            self._last = ticks
        return max(0.0, min(100.0, 100.0 * busy / whole)) if whole > 0 else None

    def now(self, folder):
        """Plain data. A value is None when the system does not say it."""
        with self._lock:
            raw, cores = self._raw(), os.cpu_count() or 1
            busy = self._busy(raw.get("ticks"))
        load = os.getloadavg()[0] / cores * 100 if busy is None and hasattr(os, "getloadavg") else None
        memory = raw.get("memory")
        while folder and not os.path.isdir(folder) and os.path.dirname(folder) != folder:      # the folder may not be there yet
            folder = os.path.dirname(folder)
        try:
            disk = shutil.disk_usage(folder or os.sep)
        except OSError:
            disk = None
        own = [int(line.split()[1]) * 1024 for line in _read("/proc/self/status").splitlines() if line.startswith("VmRSS:")]
        return {"system": {"Darwin": "macOS"}.get(platform.system(), platform.system()), "cores": cores, "busy": busy, "load": load,
                "memory": {"total": memory[0], "free": memory[1]} if memory else None, "disk": {"total": disk.total, "free": disk.free} if disk else None,
                "warmth": raw.get("warmth"), "battery": raw.get("battery"), "graphics": raw.get("graphics"),
                "playced": {"memory": own[0] if own else None, "seconds": int(time.time() - STARTED)}}
