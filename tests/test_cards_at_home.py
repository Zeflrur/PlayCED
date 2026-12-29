# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""A picture of your own behind the circles, the small tool that cuts and turns it, the cards that float, and what this computer says about itself."""
import io
import json
import os
import struct
import tempfile
import unittest
import zlib

import fdip_computer
from tests import test_run_history
from tests._kernel_test_util import has_node, run_node_script
from tests.test_shapes import module


def png(width, height, color):
    """A picture without any helper: color(x, y) gives (r, g, b)."""
    rows = b"".join(b"\0" + b"".join(bytes(color(x, y)) for x in range(width)) for y in range(height))
    part = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(rows)) + part(b"IEND", b"")


# Red at the left, blue at the right, and a green stripe on top.
FLAG = png(320, 200, lambda x, y: (0, 200, 0) if y < 40 else (220, 0, 0) if x < 160 else (0, 0, 220))


@unittest.skipUnless(has_node(), "Node.js not installed")
class PictureTest(unittest.TestCase):
    def node(self, body):
        return run_node_script(module("fdip_picture.js", "PICTURE") + "const P = PLAYCED_PICTURE;" + body)

    def test_the_frame_never_shows_an_empty_corner(self):
        self.node(r'''
          let seen = 0; for (const [w, h] of [[1600, 1000], [600, 900], [50, 50]]) for (const want of [1.6, 0.5, 3]) for (const turn of [0, 7, 45, 90, -133, 180]) for (const zoom of [1, 1.4, 6]) for (const at of [[0.5, 0.5], [0, 0], [1, 0.2]]) {
            const f = P.frame(w, h, { turn, zoom, x: at[0], y: at[1] }, want), t = turn * Math.PI / 180; assert(Math.abs(f.w / f.h - want) < 1e-9);
            for (const [u, v] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const x = u * f.w / 2, y = v * f.h / 2, px = f.cx + x * Math.cos(t) + y * Math.sin(t), py = f.cy - x * Math.sin(t) + y * Math.cos(t); assert(px > -1e-6 && px < w + 1e-6 && py > -1e-6 && py < h + 1e-6, JSON.stringify({ w, h, want, turn, zoom, at, px, py })); seen++; }
          } assert.strictEqual(seen, 3 * 3 * 6 * 3 * 3 * 4); assert.strictEqual(P.frame(1600, 1000, {}, 0).w, 1600, "without a wish it is the whole picture");''')

    def test_the_picture_follows_the_hand(self):
        self.node(r'''
          for (const turn of [0, 30, -90]) for (const mirror of [false, true]) for (const flip of [false, true]) {
            const e = P.read({ zoom: 4, turn, mirror, flip }), n = P.pushed(1000, 800, e, 1.25, 12, -7), t = turn * Math.PI / 180, spot = (edit, q) => { const f = P.frame(1000, 800, edit, 1.25), a = (q[0] - f.cx) * (edit.mirror ? -1 : 1), b = (q[1] - f.cy) * (edit.flip ? -1 : 1); return [a * Math.cos(t) - b * Math.sin(t), a * Math.sin(t) + b * Math.cos(t)]; };
            const a = spot(e, [480, 390]), b = spot(n, [480, 390]); assert(Math.abs(b[0] - a[0] - 12) < 1e-6 && Math.abs(b[1] - a[1] + 7) < 1e-6, JSON.stringify({ turn, mirror, flip, a, b }));
          }''')

    def test_only_numbers_that_make_sense_get_in(self):
        self.node(r'''
          const plain = { aspect: 0, x: 0.5, y: 0.5, zoom: 1, turn: 0, light: 0, contrast: 0, color: 0, soft: 0, mirror: false, flip: false };
          for (const bad of [null, "x", [], { zoom: "2", turn: NaN, mirror: 1 }]) assert.deepStrictEqual(P.read(bad), plain); assert.deepStrictEqual([P.read({ zoom: 99 }).zoom, P.read({ zoom: 0 }).zoom, P.read({ aspect: 0.01 }).aspect], [12, 0.3, 0.1]); assert(P.same({}, plain) && !P.same({ turn: 1 }, plain));
          const px = () => new Uint8ClampedArray([200, 100, 50, 255]); assert.deepStrictEqual([...P.tone(px(), {})], [200, 100, 50, 255]); const gray = P.tone(px(), { color: -100 }); assert(gray[0] === gray[1] && gray[1] === gray[2] && gray[3] === 255); assert(P.tone(px(), { light: 40 })[1] > 100 && P.tone(px(), { contrast: 60 })[2] < 50);''')


class ComputerTest(unittest.TestCase):
    def test_what_it_says_is_there_or_left_out(self):
        now = fdip_computer.Computer().now(os.path.join(tempfile.gettempdir(), "not", "there", "yet"))
        self.assertEqual(set(now), {"system", "cores", "busy", "load", "memory", "disk", "warmth", "battery", "graphics", "playced"})
        self.assertGreater(now["disk"]["total"], now["disk"]["free"])
        self.assertGreaterEqual(now["cores"], 1)
        for value in (now["busy"], now["graphics"]):
            self.assertTrue(value is None or 0 <= value <= 100)
        json.dumps(now)

    def test_the_files_of_linux_are_read_as_they_are(self):
        self.assertEqual(fdip_computer.linux_ticks("cpu  100 0 50 800 50 0 0 0 0 0\ncpu0 1 2 3"), (150, 1000))
        self.assertEqual(fdip_computer.linux_memory("MemTotal:       16000 kB\nMemFree:  100 kB\nMemAvailable:    9000 kB\nHugePages_Total:       0\n"), (16384000, 9216000))
        with tempfile.TemporaryDirectory() as root:
            def put(path, text):
                path = os.path.join(root, *path.split("/"))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
            self.assertEqual((fdip_computer.linux_warmth(root), fdip_computer.linux_battery(root), fdip_computer.linux_graphics(root)), (None, None, None), "nothing is guessed")
            for path, text in (("hwmon/hwmon0/name", "nvme\n"), ("hwmon/hwmon0/temp1_input", "31000\n"), ("hwmon/hwmon4/name", "k10temp\n"), ("hwmon/hwmon4/temp1_input", "61250\n"),
                               ("power_supply/hid-mouse/type", "Battery\n"), ("power_supply/hid-mouse/scope", "Device\n"), ("power_supply/hid-mouse/capacity", "5\n"), ("power_supply/BAT1/type", "Battery\n"), ("power_supply/BAT1/capacity", "83\n"), ("power_supply/BAT1/status", "Discharging\n"),
                               ("drm/card0/device/gpu_busy_percent", "42\n")):
                put(path, text)
            self.assertEqual((fdip_computer.linux_warmth(root), fdip_computer.linux_battery(root), fdip_computer.linux_graphics(root)), (61.25, {"percent": 83.0, "charging": False}, 42.0), "the processor and not the disk, the computer and not the mouse")

    def test_busy_is_what_happened_since_the_last_look(self):
        c, looks = fdip_computer.Computer(), iter([(100, 1000), (130, 1100), (130, 1100), (230, 1300)])
        c._raw = lambda: {"ticks": next(looks)}
        self.assertAlmostEqual(c.now("")["busy"], 30)                  # the first look takes two counts
        self.assertIsNone(c.now("")["busy"], "no time has passed")
        self.assertAlmostEqual(c.now("")["busy"], 50)

    @unittest.skipUnless(has_node(), "Node.js not installed")
    def test_the_words_on_the_card(self):
        run_node_script(module("fdip_floats.js", "FLOATS") + r'''
          const F = PLAYCED_FLOATS, d = { system: "Linux", cores: 8, busy: 12.4, load: null, memory: { total: 16e9, free: 4e9 }, disk: { total: 5e11, free: 1.25e11 }, warmth: 61.25, battery: { percent: 83, charging: false }, graphics: 42, playced: { memory: 5e7, seconds: 100 } }, by = Object.fromEntries(F.lines(d).map(r => [r.id, r]));
          assert.deepStrictEqual(Object.keys(by), ["busy", "graphics", "memory", "disk", "warmth", "battery"]); assert.strictEqual(by.busy.words, "12% of 8 cores"); assert.strictEqual(by.memory.words, "12 GB of 16 GB"); assert.strictEqual(by.memory.share, 0.75); assert.strictEqual(by.disk.words, "125 GB free"); assert.strictEqual(by.battery.words, "83%");
          assert.deepStrictEqual(F.lines({ system: "macOS", cores: 8, busy: null, load: 25, memory: null, disk: null, warmth: null, battery: null, graphics: null }).map(r => r.name), ["Load"], "what is not known has no line");
          assert.deepStrictEqual(F.hands(3, 0, 0), [90, 0, 0]); assert.deepStrictEqual(F.hands(21, 30, 30), [285, 183, 180]); assert.deepStrictEqual(F.partsIn("UTC", new Date("2026-12-27T21:05:09Z")), [21, 5, 9]); assert.deepStrictEqual(F.partsIn("Asia/Tokyo", new Date("2026-12-27T21:05:09Z")), [6, 5, 9]);
          const good = { id: "abc1", kind: "note", x: 0.5, y: 2, w: 200, h: 5, data: { note: "x" } }; assert.deepStrictEqual(F.read([good, good, null, { id: "A B", kind: "note" }, { id: "abc2", kind: "../x" }]), [{ id: "abc1", kind: "note", x: 0.5, y: 1, w: 200, h: 0, data: { note: "x" } }]); assert.strictEqual(F.read(Array.from({ length: 40 }, (_, i) => ({ id: "card" + i, kind: "clock" }))).length, F.MOST); assert.deepStrictEqual(F.read([{ id: "abc", kind: "note", data: { t: "x".repeat(9000) } }])[0].data, {});''')


class HomePictureTest(test_run_history.HistoryPageTest):
    def setUp(self):
        super().setUp()
        self.root = self.page.url.rstrip("/")
        self.page.goto(self.root + "/home")
        self.page.wait_for_selector("#flower.open")

    def house(self):
        return self.page.evaluate("() => JSON.parse(localStorage.getItem('playced_home_v1')).house")

    def dot(self, where, x, y):
        """The color of a canvas at a share of its width and height."""
        return self.page.evaluate("([w, x, y]) => { const c = document.querySelector(w), d = c.getContext('2d').getImageData(Math.floor(c.width * x), Math.floor(c.height * y), 1, 1).data; return [d[0], d[1], d[2]]; }", [where, x, y])

    def slide(self, name, value):
        self.page.evaluate("([i, v]) => { const e = document.getElementById(i); e.value = v; e.dispatchEvent(new Event('input')); e.dispatchEvent(new Event('change')); }", [name, value])

    def test_a_picture_goes_behind_the_circles(self):
        page = self.page
        page.set_input_files("#bring", files=[{"name": "flag.png", "mimeType": "image/png", "buffer": FLAG}])
        page.wait_for_selector("#pictureStage")
        page.click("#pictureMirror")
        self.slide("pictureColor", 10)
        page.click("#pictureBack")
        page.click("#pictureUse")
        page.wait_for_function("() => /Kept in Saved as Pictures.Home picture/.test(document.getElementById('say').textContent)", timeout=20000)
        self.assertTrue(page.is_visible("#ground"))
        left, right, top = self.dot("#ground", 0.1, 0.7), self.dot("#ground", 0.9, 0.7), self.dot("#ground", 0.5, 0.04)
        self.assertTrue(left[2] > 150 > left[0] and right[0] > 150 > right[2] and top[1] > 120, (left, right, top))
        self.assertEqual((self.house()["back"]["edit"]["mirror"], self.house()["back"]["edit"]["color"]), (True, 0), "one step back took the color away and left the mirror")
        page.reload()
        page.wait_for_selector("#ground:not([hidden])")
        self.assertGreater(self.dot("#ground", 0.9, 0.7)[0], 150, "it is there again, turned as before")
        page.click("#houseGo")
        page.click("#houseCrop")
        page.wait_for_selector("#pictureStage")
        self.assertEqual(page.get_attribute("#pictureMirror", "aria-pressed"), "true", "it can be opened again and goes on where it was")
        page.click("#pictureMirror")
        page.click("#pictureUse")
        page.wait_for_function("() => !JSON.parse(localStorage.getItem('playced_home_v1')).house.back.edit.mirror")
        page.wait_for_timeout(200)
        self.assertGreater(self.dot("#ground", 0.1, 0.7)[0], 150, "the picture itself was never changed")
        page.click("#houseNoPicture")
        self.assertTrue(page.is_hidden("#ground"))
        page.click("#sayGo")
        page.wait_for_selector("#ground:not([hidden])")
        # Its file is thrown away elsewhere: the screen says so and works on.
        name = self.house()["back"]["name"]
        page.evaluate("n => PLAYCED_SAVED.act({ act: 'drop', name: n })", name)
        page.reload()
        page.wait_for_function("() => /not in Saved any more/.test(document.getElementById('say').textContent)")
        self.assertTrue(page.is_visible('.petal[data-room="placer"]'))
        self.assertEqual(self.errors, [])

    def test_the_picture_tool_with_hand_and_keys(self):
        page = self.page
        page.set_input_files("#bring", files=[{"name": "no.png", "mimeType": "image/png", "buffer": b"nothing"}])
        page.wait_for_function("() => /cannot be read/.test(document.getElementById('say').textContent)")
        page.evaluate("b => { window.got = null; const bytes = Uint8Array.from(atob(b), c => c.charCodeAt(0)); return PLAYCED_PICTURE.load(new Blob([bytes])).then(p => { window.tool = PLAYCED_PICTURE.open({ picture: p, use: e => { window.got = e; } }); }); }", __import__("base64").b64encode(FLAG).decode())
        edit = lambda key: page.evaluate("k => tool.edit[k]", key)
        page.focus("#pictureStage")
        for _ in range(4):
            page.keyboard.press("+")
        self.assertAlmostEqual(edit("zoom"), 1.08 ** 4, 6)
        page.keyboard.press("ArrowRight")
        self.assertLess(edit("x"), 0.5, "the picture goes to the right, so the frame looks further left")
        page.keyboard.press(".")
        self.assertEqual(edit("turn"), 1)
        page.click("#pictureReset")
        box = page.locator("#pictureStage").bounding_box()
        page.select_option("#pictureFrame", label="Square")
        self.assertEqual(edit("aspect"), 1)
        page.wait_for_timeout(100)
        side = min(box["width"], box["height"]) * 0.84 / 2
        page.mouse.move(box["x"] + box["width"] / 2 + side, box["y"] + box["height"] / 2 + 60)
        page.mouse.down()
        page.mouse.move(box["x"] + box["width"] / 2 + side / 2, box["y"] + box["height"] / 2 + 60, steps=6)
        page.mouse.up()
        self.assertAlmostEqual(edit("aspect"), 0.5, delta=0.03)
        self.assertEqual(page.input_value("#pictureFrame"), "free")
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.mouse.wheel(0, -300)
        page.wait_for_timeout(100)
        self.assertGreater(edit("zoom"), 1.4)
        page.click("#pictureRight")
        self.assertEqual(edit("turn"), 90)
        page.click("#pictureUse")
        self.assertEqual(page.evaluate("got.turn"), 90)
        out = page.evaluate("async b => { const bytes = Uint8Array.from(atob(b), c => c.charCodeAt(0)), p = await PLAYCED_PICTURE.load(new Blob([bytes])), c = PLAYCED_PICTURE.render(p, { turn: 90 }, 0.625, 100), at = (x, y) => [...c.getContext('2d').getImageData(x, y, 1, 1).data]; return [c.width, c.height, at(95, 80), at(30, 20), at(30, 140)]; }", __import__("base64").b64encode(FLAG).decode())
        self.assertEqual(out[:2], [100, 160])
        self.assertTrue(out[2][1] > 150 and out[3][0] > 150 and out[4][2] > 150, ("a quarter turn to the right: the top lies at the right, the left on top", out))
        self.assertEqual(self.errors, [])

    def test_cards_float_and_stay(self):
        page = self.page
        page.click("#houseGo")
        for kind in ("note", "clock", "computer"):
            page.click("#houseCard-" + kind)
        page.click("#houseCard-computer")
        self.assertEqual(page.locator(".float").count(), 3, "one of these is enough")
        page.click("#houseShut")
        page.wait_for_timeout(400)
        page.fill(".float textarea", "Buy oak, 300 by 200")
        page.locator(".float textarea").blur()
        page.wait_for_function("() => PLAYCED_HANDY.list().some(n => n.side === 'home' && /oak/.test(n.text))")
        head = page.locator('.float[data-kind="note"] .floatHead')
        a = head.bounding_box()
        page.mouse.move(a["x"] + 40, a["y"] + 10)
        page.mouse.down()
        page.mouse.move(a["x"] + 240, a["y"] + 260, steps=8)
        page.mouse.up()
        b = head.bounding_box()
        self.assertAlmostEqual(b["x"] - a["x"], 200, delta=3)
        head.focus()
        page.keyboard.press("ArrowRight")
        self.assertAlmostEqual(head.bounding_box()["x"] - b["x"], 16, delta=2)
        page.locator('.float[data-kind="computer"] .meters span:has-text("Disk")').wait_for(timeout=10000)
        self.assertRegex(page.inner_text('.float[data-kind="computer"] .floatFoot'), r"^\w+\. PlayCED runs for ")
        page.focus(".float select")
        page.select_option(".float select", "Asia/Tokyo")
        tokyo = page.evaluate("() => new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Tokyo' })")
        self.assertIn(tokyo[:3], page.inner_text(".clockSays"))
        where = page.evaluate("() => [...document.querySelectorAll('.float')].map(e => [e.dataset.kind, e.offsetLeft, e.offsetTop])")
        page.reload()
        page.wait_for_selector(".float textarea")
        page.wait_for_timeout(300)
        self.assertEqual(page.input_value(".float textarea"), "Buy oak, 300 by 200")
        for (kind, x, y), (kind2, x2, y2) in zip(where, page.evaluate("() => [...document.querySelectorAll('.float')].map(e => [e.dataset.kind, e.offsetLeft, e.offsetTop])")):
            self.assertEqual(kind, kind2)
            self.assertLessEqual(abs(x - x2) + abs(y - y2), 40, kind)      # a card that waits for its numbers is a little lower
        page.set_viewport_size({"width": 700, "height": 520})
        page.wait_for_timeout(300)
        self.assertEqual(page.evaluate("() => document.documentElement.scrollWidth"), 700)
        page.set_viewport_size({"width": 1280, "height": 800})
        page.click('.float[data-kind="clock"] .floatShut')
        self.assertEqual(page.locator(".float").count(), 2)
        page.click("#sayGo")
        self.assertEqual(page.locator(".float").count(), 3)
        self.assertEqual(self.errors, [])

    def test_a_card_of_your_own_and_one_that_breaks(self):
        page = self.page
        page.evaluate("""() => { PLAYCED_FLOATS.add({ id: "tally", name: "Tally", says: "Counts", make: (box, card) => { const b = document.createElement("button"); b.id = "tallyGo"; const show = () => { b.textContent = String(card.data.n || 0); }; b.addEventListener("click", () => { card.keep({ n: (card.data.n || 0) + 1 }); show(); }); show(); box.append(b); } });
          PLAYCED_FLOATS.add({ id: "bad", name: "Bad", says: "", make: () => { throw new Error("no"); } }); PLAYCED_FLOATS.open("tally"); PLAYCED_FLOATS.open("bad"); }""")
        page.click("#tallyGo")
        page.click("#tallyGo")
        self.assertEqual((page.inner_text("#tallyGo"), page.inner_text('.float[data-kind="bad"] .floatIn')), ("2", "Bad did not start."))
        page.reload()
        page.wait_for_selector("#flower.open")
        self.assertEqual(page.locator(".float").count(), 0, "its file is not there")
        page.evaluate("() => { PLAYCED_FLOATS.add({ id: 'tally', name: 'Tally', says: '', make: (box, card) => { box.textContent = 'n is ' + card.data.n; } }); }")
        self.assertEqual(page.inner_text('.float[data-kind="tally"] .floatIn'), "n is 2", "it waited for the day it came back")
        with self.assertRaises(Exception):
            page.evaluate("PLAYCED_FLOATS.add({ id: 'note', name: 'x', make: () => {} })")

    def test_rings_project_face_and_house_defaults(self):
        res = self.page.evaluate("""() => {
          const overlapItems = [
            { id: 'a', x: 0, y: 0, z: 0, d: 0.6 },
            { id: 'b', x: 0, y: 0, z: 2, d: 0.6 },
            { id: 'c', x: 1.5, y: 0, z: 1, d: 0.6 },
          ];
          const proj = PLAYCED_RINGS.projectFace(overlapItems);
          const tieItems = [
            { id: 'a', x: 0, y: 0, z: 0, d: 0.5 },
            { id: 'b', x: 1, y: 0.5, z: 4, d: 0.5 },
            { id: 'c', x: 2, y: 1, z: 8, d: 0.5 },
          ];
          const tieProj = PLAYCED_RINGS.projectFace(tieItems);
          const spatial = PLAYCED_RINGS.projectFace(overlapItems, { viewMode: 'spatial' });
          return {
            plane: proj.plane,
            overlaps: proj.overlaps,
            tiePlane: tieProj.plane,
            spatialProjected: spatial.projected,
            spatialZ: spatial.items[1].z,
            defaults: PLAYCED_HOUSE.read(null),
            bad: PLAYCED_HOUSE.read({ roomView: 'invalid', helpAt: 'nowhere' }),
            good: PLAYCED_HOUSE.read({ roomView: 'bubbles', helpAt: 'corner' }),
          };
        }""")
        self.assertIn(res["plane"], ("xz", "zy"))
        self.assertEqual(res["overlaps"], 0)
        self.assertIn(res["tiePlane"], ("xz", "zy"))
        self.assertFalse(res["spatialProjected"])
        self.assertEqual(res["spatialZ"], 2)
        self.assertEqual(res["defaults"]["roomView"], "picker")
        self.assertEqual(res["defaults"]["helpAt"], "edge-top")
        self.assertEqual(res["bad"]["roomView"], "picker")
        self.assertEqual(res["bad"]["helpAt"], "edge-top")
        self.assertEqual(res["good"]["roomView"], "bubbles")
        self.assertEqual(res["good"]["helpAt"], "corner")


for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in HomePictureTest.__dict__]:
    setattr(HomePictureTest, _name, None)


if __name__ == "__main__":
    unittest.main()
