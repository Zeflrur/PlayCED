# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Puts an icon for PlayCED on the desktop and into the menu."""
import os
import platform
import stat
import subprocess
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LAUNCHER_SCRIPT = os.path.join(BASE_DIR, "fdip_launcher.py")
PYTHON_EXE = sys.executable

def linux_python():
    """A desktop icon starts with a bare environment, so prefer the system Python.
    A Homebrew Python started fine in a terminal but never started from the Steam Deck icon (KI-11)."""
    system = "/usr/bin/python3"
    if os.path.exists(system):
        try:
            ok = subprocess.run([system, "-c", "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)"],
                                timeout=10).returncode == 0
        except (OSError, subprocess.SubprocessError):
            ok = False
        if ok:
            return system
    return PYTHON_EXE

def desktop_entry(python_exe):
    return f"""[Desktop Entry]
Version=1.0
Type=Application
Name=PlayCED
Comment=How many fit, and where: opens PlayCED in your browser
Exec=\"{python_exe}\" \"{LAUNCHER_SCRIPT}\"
Path={BASE_DIR}
Icon=applications-science
Terminal=false
Categories=Science;Math;Development;
"""

def install_linux_steamos():
    python_exe = linux_python()
    desktop_content = desktop_entry(python_exe)
    targets = [
        os.path.expanduser("~/Desktop/FDIP_Control_Center.desktop"),
        os.path.expanduser("~/.local/share/applications/FDIP_Control_Center.desktop"),
    ]
    for path in targets:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(desktop_content)
        st = os.stat(path)
        os.chmod(path, st.st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
        print(f"Created executable launcher shortcut: {path} (Python: {python_exe})")

def install_windows():
    bat_path = os.path.expanduser("~/Desktop/FDIP_Control_Center.bat")
    with open(bat_path, "w", encoding="utf-8") as f:
        f.write(f'@echo off\ncd /d "{BASE_DIR}"\nstart "" "{PYTHON_EXE}" "{LAUNCHER_SCRIPT}"\n')
    print(f"Created Windows desktop launcher: {bat_path}")

def install_macos():
    cmd_path = os.path.expanduser("~/Desktop/FDIP_Control_Center.command")
    with open(cmd_path, "w", encoding="utf-8") as f:
        f.write(f'#!/bin/bash\ncd "{BASE_DIR}"\n"{PYTHON_EXE}" "{LAUNCHER_SCRIPT}"\n')
    st = os.stat(cmd_path)
    os.chmod(cmd_path, st.st_mode | stat.S_IEXEC)
    print(f"Created macOS desktop launcher: {cmd_path}")

if __name__ == "__main__":
    sys_name = platform.system()
    if sys_name == "Linux":
        install_linux_steamos()
    elif sys_name == "Windows":
        install_windows()
    elif sys_name == "Darwin":
        install_macos()
    else:
        print(f"Unsupported OS ({sys_name}): run python3 fdip_launcher.py directly.")
    print("If the icon does nothing, run: gio launch ~/Desktop/FDIP_Control_Center.desktop")
    print("Desktop integration complete! You will never need to type a terminal command to start FDIP.")
