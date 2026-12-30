# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""One look for all screens: every color has a name in faces/face.css. Each list of colors can be read, and one of them by eyes that see red and green alike."""
import json
import os
import re
import threading
import unittest

import fdip_host
import fdip_launcher
import fdip_sandbox
from tests._kernel_test_util import ROOT, has_node, raise_bar, run_node_script



def text(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


def looks():
    """Every list of colors as a page gets it: a name that a look leaves out keeps the value it had."""
    css, block = text("faces", "face.css"), lambda head: dict(re.findall(r"--([a-z-]+): (#[0-9a-fA-F]{6,8});", re.search(re.escape(head) + r" \{(.*?)\}", css, re.S).group(1)))
    dark, safe = block(':root, [data-look="dark"]'), block("\n[data-safe]")
    light, contrast = dict(dark, **block('[data-look="light"]')), dict(dark, **block('[data-look="contrast"]'))
    return {"dark": dark, "light": light, "contrast": contrast, "dark, safe": dict(dark, **safe), "light, safe": dict(dict(light, **safe), **block('[data-look="light"][data-safe]')), "contrast, safe": dict(contrast, **safe)}


def rgb(color, ground=(0, 0, 0)):
    v = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    a = int(color[7:9], 16) / 255 if len(color) == 9 else 1
    return [a * c + (1 - a) * g for c, g in zip(v, ground)]


def linear(v):
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v]


def contrast(a, b):
    """How far two colors are apart in brightness, as WCAG 2 counts it: 1 for the same, 21 for black on white."""
    x, y = (0.2126 * r + 0.7152 * g + 0.0722 * b_ for r, g, b_ in (linear(a), linear(b)))
    return (max(x, y) + 0.05) / (min(x, y) + 0.05)


# What someone sees who has no working cones for long or middle waves (Machado, Oliveira and Fernandes 2009, severity 1; SOURCES.md).
EYES = {"usual": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
        "protan": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
        "deutan": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881))}


def lab(color, eye):
    v = linear(rgb(color))
    r, g, b = (min(1, max(0, sum(m * c for m, c in zip(row, v)))) for row in EYES[eye])
    f = lambda t: t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116
    x, y, z = f((0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047), f(0.2126729 * r + 0.7151522 * g + 0.0721750 * b), f((0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883)
    return 116 * y - 16, 500 * (x - y), 200 * (y - z)


def apart(a, b, eye):
    return sum((p - q) ** 2 for p, q in zip(lab(a, eye), lab(b, eye))) ** 0.5


class LookTest(unittest.TestCase):
    def setUp(self):
        self.colors = looks()["dark"]

    def test_every_look_has_every_name_and_can_be_read(self):
        """Text needs 4.5 to 1 against its ground, and what shows where something begins needs 3 to 1 (WCAG 2.2, 1.4.3 and 1.4.11)."""
        grounds, bad = ("bg", "card", "deep", "paper"), []
        for look, c in looks().items():
            page = rgb(c["bg"]); on = lambda name: rgb(c[name], rgb(c["card"], page))
            pairs = [(t, g, 4.5) for t in ("ink", "pale", "soft", "sky", "warn") for g in grounds] + [("ink", g, 4.5) for g in ("button", "chosen", "info", "good-ground", "wrong-ground", "warn-ground")] + [("soft", g, 4.5) for g in ("good-ground", "wrong-ground", "info")]
            pairs += [("on-sky", "sky", 4.5), ("on-leaf", "leaf", 4.5), ("on-warn", "warn", 4.5), ("on-wrong", "wrong-edge", 4.5), ("sky", "chosen", 3), ("on-sun", "sun", 4.5), ("ink", "sun-soft", 4.5), ("sun-ink", "sun", 3)] + [(k + "-ink", g, 4.5) for k in ("good", "wrong", "warn") for g in ("card", "deep", k + "-ground") + ((k,) if k != "warn" else ())]
            pairs += [(d, "paper", 3) for d in ("unit-edge", "filler-edge", "best", "keep", "mark", "formula", "rows", "grid")] + [("sky", g, 3) for g in grounds] + ([("edge", g, 3) for g in grounds] if look != "dark" and look != "dark, safe" else [])
            bad += ["%s: %s on %s is %.2f" % (look, t, g, contrast(on(t), on(g))) for t, g, least in pairs if contrast(on(t), on(g)) < least - 0.005]
        self.assertEqual(bad, [])

    def test_the_safe_colors_stay_apart_for_every_eye(self):
        """Units, areas to keep free, small fillers and the edge are told apart by color alone, with 20 or more between them in CIE Lab."""
        for look in ("dark, safe", "light, safe", "contrast, safe"):
            c = looks()[look]
            for eye in EYES:
                for a, b in (("unit", "keep"), ("unit", "filler"), ("keep", "filler"), ("unit", "best"), ("keep", "best"), ("leaf", "wrong-edge"), ("good-ink", "wrong-ink"), ("formula", "rows"), ("best", "rows")):
                    with self.subTest(look=look, eye=eye, a=a, b=b):
                        self.assertGreater(apart(c[a], c[b], eye), 20)

    def test_every_screen_carries_the_shared_colors(self):
        pages = {"main": fdip_host.HTML_APP, "sandbox": fdip_sandbox.HTML_PAGE, "control": fdip_launcher.LAUNCHER_HTML}
        pages.update({name: page for name, (page, _) in fdip_host.FACES.items()})
        for name, page in pages.items():
            with self.subTest(name):
                self.assertNotIn("/*__FDIP_", page, "nothing was left to fill in")
                for color, value in self.colors.items():
                    self.assertIn("--%s: %s;" % (color, value), page)

    def test_colors_are_written_by_their_names(self):
        """A number in a screen would stay as it is when somebody changes the look. Only a shadow is black everywhere."""
        files = [("plugins", f) for f in sorted(os.listdir(os.path.join(ROOT, "plugins"))) if f.endswith(".js")] + [("faces", f) for f in sorted(os.listdir(os.path.join(ROOT, "faces"))) if f.endswith(".html")] + [("core", "fdip_draw.js"), ("core", "fdip_menu.js"), ("core", "fdip_look.js"), ("core", "fdip_about.js"), ("fdip_host.py",), ("fdip_sandbox.py",), ("fdip_launcher.py",)]
        fine, found = re.compile(r"SET_COLORS = .*|#000000[0-9a-f]{2}|\"#94a3b8\"|/issues/#\w+"), []      # the lines of one chart, shadows, and what a drawing takes when a name is missing
        for path in files:
            body = fine.sub("", text(*path))
            found += ["%s: %s" % ("/".join(path), body[max(0, m.start() - 30):m.end()]) for m in re.finditer(r"(?<![\w&/])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b|rgba?\(", body)]
        self.assertEqual(found, [])

    def test_names_that_are_used_exist(self):
        own = set(self.colors) | {"d", "wide", "high", "cap", "low", "aside", "big", "s", "mid", "panel", "border", "text", "muted", "accent", "green", "purple", "red", "amber", "name", "rail-w", "dock-w"}      # the main screen's older names, and measures of the home screen, Art Studio, and the playground
        for path in [("plugins", f) for f in os.listdir(os.path.join(ROOT, "plugins")) if f.endswith(".js")] + [("faces", f) for f in os.listdir(os.path.join(ROOT, "faces")) if f.endswith((".html", ".css"))] + [("fdip_host.py",), ("fdip_sandbox.py",), ("fdip_launcher.py",)]:
            self.assertEqual(set(re.findall(r"var\(--([a-z-]+)", text(*path))) - own, set(), path)


@unittest.skipUnless(has_node(), "Node.js not installed")
class PaletteTest(unittest.TestCase):
    def test_it_knows_every_color_and_counts_as_this_test_does(self):
        """Two hands wrote the same sums: the page's in JavaScript and this file's in Python."""
        names, some = sorted(looks()["dark"]), [(a, b) for look in ("dark", "light", "contrast, safe") for a, b in ((looks()[look][x][:7], looks()[look][y][:7]) for x, y in (("unit", "keep"), ("ink", "bg"), ("best", "rows"), ("sky", "chosen")))]
        module = text("core", "fdip_palette.js").split("// ==== PALETTE BEGIN ====", 1)[1]
        out = json.loads(run_node_script("const PLAYCED_LOOK = {};\n" + module + """
          const P = PLAYCED_PALETTE, looks = PAYLOAD.looks; assert.deepStrictEqual(P.NAMES.slice().sort(), PAYLOAD.names); assert.strictEqual(new Set(P.NAMES).size, P.NAMES.length);
          Object.entries(looks).forEach(([name, c]) => { assert.deepStrictEqual(P.hardToRead(c), [], name); if (/safe/.test(name)) assert.deepStrictEqual(P.hardToTell(c), [], name); });
          // A color that cannot be read is found, and mending changes no more than its brightness.
          const c = Object.assign({}, looks.dark, { soft: "#40506a" }), bad = P.hardToRead(c); assert(bad.length >= 4 && bad.every(p => p.a === "soft")); const better = P.mend(c, "soft"); assert.deepStrictEqual(P.hardToRead(Object.assign({}, c, { soft: better })), []);
          const none = Object.assign({}, looks.dark, { bg: "#000000", card: "#ffffff", deep: "#000000" }); assert.strictEqual(P.mend(none, "ink"), null, "no color can be read on black and on white");
          console.log(JSON.stringify({ pairs: P.pairs, sums: PAYLOAD.some.map(([a, b]) => [P.contrast(a, b), P.apart(a, b, 0), P.apart(a, b, 1), P.apart(a, b, 2)]) }));""", {"names": names, "looks": looks(), "some": some}))
        for (a, b), got in zip(some, out["sums"]):
            for mine, theirs in zip([contrast(rgb(a), rgb(b))] + [apart(a, b, eye) for eye in ("usual", "protan", "deutan")], got):
                self.assertAlmostEqual(mine, theirs, places=6)
        self.assertGreater(len(out["pairs"]), 50)


class LookPageTest(unittest.TestCase):
    """The choice itself: one for all screens, at once, also for pictures, and kept."""

    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
            cls.pw = sync_playwright().start()
            cls.browser = cls.pw.chromium.launch()
        except Exception as e:
            raise unittest.SkipTest("playwright/chromium unavailable: %s" % e)
        cls.server = fdip_host.LocalServer(("127.0.0.1", 0), fdip_host.ModularHandler)
        cls.root = "http://127.0.0.1:%d" % cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.context = self.browser.new_context(viewport={"width": 1280, "height": 800})
        self.page, self.errors = self.context.new_page(), []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))

    def tearDown(self):
        self.context.close()

    def test_one_choice_for_every_pane_and_picture(self):
        page = self.page
        page.goto(self.root + "/home#open=flat,calculator")
        placer = page.frame_locator('[data-pane="placer"] iframe')
        placer.locator(".border-maker").wait_for()
        inside = lambda js: page.evaluate("() => { const w = document.querySelector('[data-pane=\"placer\"] iframe').contentWindow, d = w.document; return %s; }" % js)
        middle = "[...d.getElementById('unitMini').getContext('2d').getImageData(12, 12, 1, 1).data].slice(0, 3)"
        ground = "w.getComputedStyle(d.body).backgroundColor"
        dark = (inside(ground), inside(middle))
        page.click("#dock")
        raise_bar(page)
        page.click("#lookGo")
        page.click("#playcedLook button:has-text('Light')")
        self.assertEqual(page.get_attribute("html", "data-look"), "light")
        page.wait_for_function("[...document.querySelectorAll('.pane iframe')].every(f => f.contentDocument.documentElement.dataset.look === 'light')", timeout=5000)      # the browser tells the panes a moment later
        self.assertEqual((inside("d.documentElement.dataset.look"), page.frame_locator('[data-pane="calculator"] iframe').locator("html").get_attribute("data-look")), ("light", "light"))
        self.assertEqual(inside(ground), "rgb(238, 242, 247)")
        page.click("#playcedLook button:has-text('Easy to tell apart')")
        page.wait_for_timeout(150)
        self.assertNotEqual(inside(middle), dark[1], "a picture is drawn again in the new colors")
        wide = inside("w.innerWidth")
        page.click("#playcedLook button:has-text('Larger')")
        self.assertAlmostEqual(inside("w.innerWidth"), wide / 1.3, delta=10, msg="the same pane, seen larger")
        page.keyboard.press("Escape")
        page.wait_for_selector("#playcedLook", state="detached")
        page.reload()
        self.assertEqual(page.evaluate("[document.documentElement.dataset.look, document.documentElement.hasAttribute('data-safe'), PLAYCED_LOOK.choice.text]"), ["light", True, 1.3], "kept, and there before anything is drawn")
        self.assertEqual(self.errors, [])

    def test_a_look_of_your_own(self):
        """Change colors, be told when they cannot be read, have them mended, save, wear, pass on, and come back."""
        page = self.page
        page.goto(self.root + "/home#open=calculator")
        page.locator("[data-pane=calculator] iframe").wait_for()
        page.click("#dock")
        raise_bar(page)
        page.click("#lookGo")
        page.click("#ownColorsGo")
        page.select_option("#ownFrom", "light")
        page.fill("#ownName", "Sand")
        for name, value in (("bg", "#f3ead7"), ("soft", "#c0b090")):
            page.click("[data-color=%s]" % name)
            page.fill("#ownHex", value)
            page.keyboard.press("Tab")
        self.assertIn("hard to read", page.inner_text("#ownTips"))
        self.assertEqual(page.locator("[data-color=soft] b").inner_text(), "!")
        shown = page.evaluate("getComputedStyle(document.querySelector('#ownShow [style*=\"--soft\"]')).color")
        self.assertEqual(shown, "rgb(192, 176, 144)", "the example wears it at once")
        page.wait_for_timeout(1000)
        self.assertEqual(page.evaluate("document.getElementById('ownShow').style.getPropertyValue('--soft')"), "#c0b090", "also after the blinking")
        self.assertEqual(page.evaluate("document.documentElement.dataset.look"), "dark", "the page does not, before it is saved")
        page.click("#ownTips button:text-is('Mend it')")
        self.assertIn("Everything in this look can be read", page.inner_text("#ownTips"))
        with page.expect_download() as saved:
            page.click("#ownFile")
        look = saved.value.path().read_text(encoding="utf-8")
        look = json.loads(look)
        self.assertEqual((look["kind"], look["name"], look["from"], look["colors"]["bg"], saved.value.suggested_filename), ("playced.look", "Sand", "light", "#f3ead7", "playced-look-sand.json"))
        page.click("#ownSave")
        ground = "getComputedStyle(document.body).backgroundColor"
        inside = "document.querySelector('[data-pane=calculator] iframe').contentWindow.getComputedStyle(document.querySelector('[data-pane=calculator] iframe').contentDocument.body).backgroundColor"
        self.assertEqual(page.evaluate(ground), "rgb(243, 234, 215)")
        page.wait_for_function(inside + " === 'rgb(243, 234, 215)'", timeout=5000)      # every pane wears it; the browser tells them a moment later
        page.reload()
        self.assertEqual(page.evaluate("[PLAYCED_LOOK.look, PLAYCED_LOOK.color('bg'), PLAYCED_LOOK.choice.mine.name]"), ["light", "#f3ead7", "Sand"])
        page.evaluate("PLAYCED_LOOK.open()")
        self.assertEqual(page.locator("#playcedLook button[aria-pressed=true]").first.inner_text().strip(), "Sand", "it stands beside the others")
        page.click("#playcedLook button:has-text('Light') >> nth=0")
        self.assertEqual(page.evaluate("PLAYCED_LOOK.color('bg')"), "#eef2f7", "nothing of it stays behind")
        # From a file, also one that somebody tampered with.
        page.click("#ownColorsGo")
        page.set_input_files("#ownOpenFile", files=[{"name": "x.json", "mimeType": "application/json", "buffer": b'{"name": "x"}'}])
        page.wait_for_function("document.getElementById('ownSays').textContent.includes('no look of PlayCED')")
        page.set_input_files("#ownOpenFile", files=[{"name": "y.json", "mimeType": "application/json", "buffer": json.dumps({"name": "Odd", "from": "nowhere", "colors": {"bg": "#101820", "ink": "red;background:url(//example.com)", "__proto__": "#000000", "not-a-name": "#123456"}}).encode()}])
        page.wait_for_function("document.getElementById('ownName').value === 'Odd'")
        page.click("#ownSave")
        mine = page.evaluate("PLAYCED_LOOK.choice.mine")
        self.assertEqual((mine["from"], mine["colors"]["bg"], mine["colors"]["ink"], "not-a-name" in mine["colors"]), ("dark", "#101820", "#f1f5f9", False))
        page.keyboard.press("Escape")
        page.evaluate("PLAYCED_PALETTE.open()")
        page.click("#ownDelete")
        self.assertEqual(page.evaluate("[PLAYCED_LOOK.choice.look, PLAYCED_LOOK.own.list().map(l => l.name)]"), ["dark", ["Sand"]])
        self.assertEqual(self.errors, [])

    def test_a_larger_pane_still_knows_where_the_mouse_is(self):
        page = self.page
        page.goto(self.root + "/home#open=flat")
        placer = page.frame_locator('[data-pane="placer"] iframe')
        placer.locator(".border-maker").wait_for()
        page.evaluate("PLAYCED_LOOK.set({ text: 1.5 })")
        placer.locator("#zonesBtn").click()
        placer.locator("#boardCanvas").wait_for()
        page.wait_for_timeout(200)
        box = placer.locator("#boardCanvas").bounding_box()                 # on the real screen
        page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        placer.locator("#boardZoneX").wait_for()
        self.assertEqual([float(placer.locator(i).input_value()) for i in ("#boardZoneX", "#boardZoneY")], [160, 160], "the middle of the picture is the middle of the drawing")
        self.assertEqual(self.errors, [])

    def test_from_the_main_screen_and_like_the_computer(self):
        page = self.page
        page.emulate_media(color_scheme="light")
        page.goto(self.root + "/")
        page.wait_for_selector(".border-maker")
        self.assertEqual(page.get_attribute("html", "data-look"), "dark", "dark is the usual look, whatever the computer wears")
        page.click('#pluginToolbar [data-fdip-label="System & Settings"]')
        page.click("[aria-label='Open or toggle Look and text size']")
        page.click("#playcedLook button:has-text('Like this computer')")
        self.assertEqual(page.get_attribute("html", "data-look"), "light")
        page.emulate_media(color_scheme="dark")
        page.wait_for_timeout(100)
        self.assertEqual(page.get_attribute("html", "data-look"), "dark")
        page.emulate_media(contrast="more")
        page.wait_for_timeout(100)
        self.assertEqual(page.get_attribute("html", "data-look"), "contrast")
        page.keyboard.press("Escape")
        page.wait_for_selector("#playcedLook", state="detached")
        self.assertEqual(page.locator("#menuBody").count(), 1, "Esc closes the window on top only")
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
