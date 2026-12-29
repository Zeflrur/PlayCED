# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST_PATH = os.path.join(ROOT, "core", "fdip_kernel.js")   # the engine file
GOLDEN_PATH = os.path.join(ROOT, "tests", "fixtures", "golden_0_3_1.json")


def has_node():
    return shutil.which("node") is not None


def extract_kernel_js():
    with open(HOST_PATH, "r", encoding="utf-8") as f:
        src = f.read()
    m = re.search(
        r"// ==== KERNEL v0\.4 BEGIN ====\n(.*?)\n// ==== KERNEL v0\.4 END ====",
        src,
        re.DOTALL,
    )
    if not m:
        raise RuntimeError("Could not find KERNEL v0.4 markers in core/fdip_kernel.js")
    return m.group(1)


def run_node_script(js_body, payload=None):
    kernel_js = extract_kernel_js()
    prelude = (
        "const assert = require('assert');\n"
        "const TAU = 2 * Math.PI;\n"
        "const PHI = (1 + Math.sqrt(5)) / 2;\n"
        "global.window = { FDIP: {} };\n"
        + kernel_js
        + "\nconst K = window.FDIP.kernel;\n"
        + "const PAYLOAD = "
        + json.dumps(payload)
        + ";\n"
    )
    fd, tmp_path = tempfile.mkstemp(suffix=".js", prefix="fdip_ktest_")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(prelude + "\n" + js_body)
        proc = subprocess.run(
            ("node", tmp_path),
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        if proc.returncode != 0:
            raise AssertionError(
                f"Node test failed (exit {proc.returncode}):\nSTDERR:\n{proc.stderr}\nSTDOUT:\n{proc.stdout}"
            )
        return proc.stdout
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def begin_with_a_number(test):
    """Lets the main screen begin as it did before 0.8.14.0, with 55 units and small fillers, until the test is over. Most tests are about a set number of
    units, and the first question of a new person has a test of its own (tests/test_first_answer.py). test: a TestCase, or its class in setUpClass."""
    import fdip_host
    was = page = fdip_host.HTML_APP
    for now, then in (('<option value="manual">', '<option value="manual" selected>'), ('<option value="fill" selected>', '<option value="fill">'), ('id="stepDownCheck" />', 'id="stepDownCheck" checked />')):
        if page.count(now) != 1:
            raise AssertionError("The first screen changed: " + now)
        page = page.replace(now, then)
    fdip_host.HTML_APP = page
    (test.addClassCleanup if isinstance(test, type) else test.addCleanup)(setattr, fdip_host, "HTML_APP", was)


def enter(page, tool):
    """Goes to a tool from the home screen: through its circle if it has one, else behind the "+". Playcer opens on its flat side, and the
    sides of the Studio open through the default picker (or circles when switched)."""
    if tool in ("shapes", "art", "blocks", "bodies", "engine"):
        page.click('.petal[data-room="studio"]')
        page.wait_for_selector('#roomPick [data-room="%s"], .petal[data-room="%s"]' % (tool, tool))
    if page.locator('#roomPick [data-room="%s"]' % tool).count():
        page.click('#roomPick [data-room="%s"]' % tool)
        return
    if page.locator('.petal[data-room="%s"]' % tool).count():
        page.click('.petal[data-room="%s"]' % tool)
        if tool == "placer" and page.get_attribute('[data-pane="placer"]', "data-mode") == "projects":
            side(page, "flat")
        return
    page.click("#moreGo")
    page.click('[data-tool="%s"] .go' % tool)


def side(page, name):
    """Turns Playcer to one of its sides, through its projects."""
    if page.get_attribute('[data-pane="placer"]', "data-mode") != "projects":
        page.click('[data-pane="placer"] [data-mode=projects]')
    projects = page.frame_locator('[data-pane="placer"] iframe:not(.asleep)')
    projects.locator("#examples .card").first.wait_for(timeout=30000)
    if projects.locator("[data-go=%s]" % name).count():
        projects.locator("[data-go=%s]" % name).click()
    else:
        projects.locator("[data-new=%s]" % name).click()
    page.wait_for_function("n => document.querySelector('[data-pane=\"placer\"]').dataset.mode === n", arg=name)


def raise_bar(page):
    """Shows the bar at the bottom of the home screen."""
    if page.get_attribute("#barGrip", "aria-expanded") != "true":
        page.click("#barGrip")
    page.wait_for_timeout(300)
