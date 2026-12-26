# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""One look: every screen takes its colors from faces/face.css, so a color is changed in one place."""
import os
import re
import unittest

import fdip_host
import fdip_launcher
import fdip_sandbox
from tests._kernel_test_util import ROOT

DECLARED = re.compile(r"(?:background|color|border(?:-[a-z-]+)?|outline)\s*:\s*(?:\d+px\s+(?:solid|dashed)\s+)?(#[0-9a-fA-F]{6})(?![0-9a-fA-F])")


def text(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


class LookTest(unittest.TestCase):
    def setUp(self):
        block = re.search(r":root \{(.*?)\}", text("faces", "face.css"), re.S).group(1)
        self.colors = dict(re.findall(r"--([a-z-]+): (#[0-9a-fA-F]{6,8});", block))

    def test_every_screen_carries_the_shared_colors(self):
        pages = {"main": fdip_host.HTML_APP, "sandbox": fdip_sandbox.HTML_PAGE, "control": fdip_launcher.LAUNCHER_HTML}
        pages.update({name: page for name, (page, _) in fdip_host.FACES.items()})
        for name, page in pages.items():
            with self.subTest(name):
                self.assertNotIn("/*__FDIP_", page, "nothing was left to fill in")
                for color, value in self.colors.items():
                    self.assertIn("--%s: %s;" % (color, value), page)

    def test_a_shared_color_is_written_by_its_name(self):
        """Pictures on a canvas need the number itself; everything the browser styles takes the name."""
        shared = {v.lower(): k for k, v in self.colors.items() if len(v) == 7}
        files = [("plugins", f) for f in sorted(os.listdir(os.path.join(ROOT, "plugins"))) if f.endswith(".js")] + [("faces", f) for f in ("home.html", "calculator.html", "playground.html")] + [("core", "fdip_menu.js"), ("fdip_host.py",), ("fdip_sandbox.py",), ("fdip_launcher.py",)]
        found = []
        for path in files:
            body = text(*path)
            if path[0].endswith(".py"):
                body = re.sub(r'ABOUT_JS = r""".*?"""', "", body, flags=re.S)      # the About box is the same text in three programs
            found += ["%s: %s is var(--%s)" % ("/".join(path), m.group(0), shared[m.group(1).lower()]) for m in DECLARED.finditer(body) if m.group(1).lower() in shared]
        self.assertEqual(found, [])

    def test_names_that_are_used_exist(self):
        own = set(self.colors) | {"d", "mid", "panel", "border", "text", "muted", "accent", "green", "purple", "red", "amber"}      # the main screen's older names, and measures of the home screen and the playground
        for path in [("plugins", f) for f in os.listdir(os.path.join(ROOT, "plugins")) if f.endswith(".js")] + [("faces", f) for f in os.listdir(os.path.join(ROOT, "faces")) if f.endswith((".html", ".css"))] + [("fdip_host.py",), ("fdip_sandbox.py",), ("fdip_launcher.py",)]:
            self.assertEqual(set(re.findall(r"var\(--([a-z-]+)", text(*path))) - own, set(), path)


if __name__ == "__main__":
    unittest.main()
