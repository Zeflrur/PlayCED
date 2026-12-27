# SPDX-License-Identifier: AGPL-3.0-or-later
"""The Playground and its first game (contract 47): the ring is right, nobody gets a better score than the layout is worth, and the page plays."""
import json
import os
import unittest

from tests import test_news
from tests._kernel_test_util import ROOT, enter, has_node, run_node_script
from tests.test_shapes import module


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


BEST = json.loads(read("data", "circles_in_circle.json"))["ratio"]
GAMES = {g["id"]: g for g in json.loads(read("data", "games.json"))["games"]}


@unittest.skipUnless(has_node(), "Node.js not installed")
class CoinsTest(unittest.TestCase):
    def node(self, body):
        return run_node_script(module("fdip_coins.js", "COINS") + "const C = PLAYCED_COINS; let seed = 5; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;" + body, {"best": BEST, "levels": GAMES["room"]["coins"]})

    def test_the_ring_is_the_smallest_one(self):
        self.node(r"""
          for (let k = 0; k < 400; k++) { const n = 1 + Math.floor(rnd() * 12), p = Array.from({ length: n }, () => ({ x: Math.round(rnd() * 8), y: Math.round(rnd() * 8) })), c = C.around(p); let most = 0;      // whole numbers, so that points share a place or a line
            p.forEach(q => { most = Math.max(most, Math.hypot(q.x - c.x, q.y - c.y)); }); assert(Math.abs(most - c.r) < 1e-9, "it holds them all and touches one");
            for (let t = 0; t < 60; t++) { const a = rnd() * 6.283, d = rnd() * 0.5, x = c.x + d * Math.cos(a), y = c.y + d * Math.sin(a); assert(Math.max(...p.map(q => Math.hypot(q.x - x, q.y - y))) > c.r - 1e-9, "no other middle does with less"); } }
          assert.deepStrictEqual(C.around([]), { x: 0, y: 0, r: 0 }); assert.strictEqual(C.worth([{ x: 3, y: 4 }]).ratio, 1);""")

    def test_pressing_is_honest(self):
        self.node(r"""
          for (const n of PAYLOAD.levels.filter(n => n < 20)) for (let k = 1; k < 4; k++) { const p = C.thrown(n, 31 * k), before = C.worth(p); assert(before.coin > 1 - 1e-6, "they lie apart"); assert.deepStrictEqual(C.thrown(n, 31 * k), p, "the same number throws the same");
            const step = C.presser(p); let last = before.ring, i = 0; while (!step()) { assert(++i < 3000); const now = C.worth(p); assert(now.ring < last + 1e-4, "it never grows"); last = now.ring; }
            const w = C.worth(p); assert(w.coin > 1 - 2e-5); assert(w.ratio >= PAYLOAD.best[n - 1] * (1 - 1e-9), n + ": better than anyone has published? " + w.ratio); assert(w.ratio < PAYLOAD.best[n - 1] * 1.25); }
          const seven = [{ x: 0, y: 0 }].concat([0, 1, 2, 3, 4, 5].map(i => ({ x: 2 * Math.cos(i * Math.PI / 3), y: 2 * Math.sin(i * Math.PI / 3) }))); assert(Math.abs(C.worth(seven).ratio - 3) < 1e-12);
          const cheat = seven.map(p => ({ x: p.x * 0.99, y: p.y * 0.99 })); assert(Math.abs(C.worth(cheat).ratio - 3) < 1e-9, "overlapping gains nothing"); assert.strictEqual(C.worth([{ x: 1, y: 1 }, { x: 1, y: 1 }]).ratio, Infinity);
          const heap = Array.from({ length: 9 }, () => ({ x: 0, y: 0 })); C.apart(heap, 3000); assert(C.worth(heap).coin > 1 - 1e-3, "coins in one place find room");
          const held = [{ x: 0, y: 0 }, { x: 0.5, y: 0 }, { x: 2.1, y: 0 }]; C.apart(held, 500, 0, 0); assert.deepStrictEqual(held[0], { x: 0, y: 0 }); assert(C.worth(held).coin > 1 - 1e-6);
          assert.deepStrictEqual([3, 3.0029, 3.05, 3.17, 3.2].map(r => C.stars(r, 3)), [3, 3, 2, 1, 0]);""")

    def test_what_is_planned_stands_on_the_roadmap(self):
        plan = read("ROADMAP.md")
        for g in GAMES.values():
            self.assertNotEqual("coins" in g, bool(g.get("planned")), g["id"])
            if g.get("planned"):
                self.assertIn(g["needs"], plan)
        self.assertTrue(all(1 < n <= len(BEST) for n in GAMES["room"]["coins"]))


class PlaygroundPageTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))
    setUp, tearDown = test_news.NewsPageTest.setUp, test_news.NewsPageTest.tearDown

    def level(self, n):
        self.page.locator("#levels button[aria-label^='%d coins']" % n).click()

    def state(self):
        return self.page.evaluate("() => FDIP.game.state()")

    def pressed(self):
        self.page.wait_for_function("() => document.getElementById('press').textContent === 'Press together'", timeout=30000)

    def test_a_game_against_the_engine(self):
        page = self.page
        page.goto(self.root + "/playground")
        self.level(3)
        page.wait_for_function("() => FDIP.game.engine()", timeout=30000)
        self.assertAlmostEqual(page.evaluate("() => FDIP.game.engine().ratio"), BEST[2], places=3)
        self.assertIn("Proven", page.inner_text("#score .known"))
        self.assertIn("none yet", page.inner_text("#score"))
        page.click("#press")
        self.pressed()
        self.assertIn("Three stars. This is proven", page.inner_text("#say"))
        self.assertIn("as small as the best known, after 1 move", page.inner_text("#score"))
        self.assertIn("3 of 63", page.inner_text("#stars"))
        page.click("#undo")
        self.assertEqual(self.state()["strokes"], 0)
        self.level(12)
        page.wait_for_function("() => FDIP.game.engine()", timeout=30000)
        page.click("#showEngine")
        self.assertEqual(page.get_attribute("#showEngine", "aria-pressed"), "true")
        page.click("#again")
        self.assertEqual(page.get_attribute("#showEngine", "aria-pressed"), "false")
        page.reload()
        self.assertEqual(self.state()["coins"], 12, "you go on where you were")
        self.assertIn("3 of 63", page.inner_text("#stars"))
        self.assertEqual(self.errors, [])

    def test_pushing_by_hand_and_by_keys(self):
        page = self.page
        page.goto(self.root + "/playground")
        self.level(5)
        page.evaluate("() => FDIP.openProject({ question: { game: 'room', coins: 5, at: [[0, 0], [2.2, 0], [4.4, 0], [0, 4], [3, 4]], strokes: 0, seed: 1 } })")
        page.wait_for_timeout(200)
        spot = page.evaluate("""() => { const c = document.getElementById('table').getBoundingClientRect(), s = FDIP.game.state(), w = PLAYCED_COINS.worth(s.at.map(([x, y]) => ({ x, y }))), k = Math.min(c.width, c.height) / 2 / (w.ring * 1.06 + 0.35);
          const at = (x, y) => [c.x + c.width / 2 + (x - w.x) * k, c.y + c.height / 2 - (y - w.y) * k]; return [at(0, 0), at(1.6, 0)]; }""")
        page.mouse.move(*spot[0])
        page.mouse.down()
        page.mouse.move(*spot[1], steps=6)
        page.mouse.up()
        s = self.state()
        self.assertEqual(s["strokes"], 1)
        self.assertGreater(s["at"][1][0], 3.4, "the second coin made way")
        self.assertGreater(s["at"][2][0], 5.3, "and pushed the third")
        self.assertEqual(s["at"][3], [0, 4])
        page.keyboard.press("Tab")
        page.focus("#table")
        for key in ("n", "n", "ArrowUp", "ArrowUp"):
            page.keyboard.press(key)
        t = self.state()
        self.assertEqual((t["strokes"], len(t["at"])), (3, 5))
        self.assertAlmostEqual(sum(b[1] - a[1] for a, b in zip(s["at"], t["at"])), 0.2, places=3)
        page.keyboard.press("z")
        page.keyboard.press("z")
        self.assertEqual(self.state()["at"], s["at"])
        page.keyboard.press("Enter")
        self.pressed()
        self.assertEqual(page.evaluate("() => Object.keys(FDIP.game.stars())"), ["5"])
        page.set_viewport_size({"width": 390, "height": 800})
        page.wait_for_timeout(200)
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 390)
        self.assertEqual(self.errors, [])

    def test_what_is_kept_can_be_spoiled(self):
        page = self.page
        for kept in ("{", "null", json.dumps({"now": {"coins": 7, "at": [[0, 0]]}, "room": {"7": {"ratio": 1}, "8": 5, "9": {"ratio": "x"}}}), json.dumps({"now": {"coins": 3, "at": [[0, 0], [1e300, 0], [0, None]]}, "room": []})):
            page.goto(self.root + "/playground")
            page.evaluate("k => localStorage.setItem('playced_games_v1', k)", kept)
            page.reload()
            self.assertEqual((self.state()["coins"], page.evaluate("() => Object.keys(FDIP.game.stars())")), (7, []), "a score nobody can reach is not kept")
        self.assertFalse(page.evaluate("() => FDIP.openProject({ question: { coins: 7 } })"))
        self.assertEqual(self.errors, [])

    def test_from_the_home_screen_and_on_to_the_placer(self):
        page = self.page
        page.goto(self.root + "/home")
        enter(page, "playground")
        inside = page.frame_locator('[data-pane="playground"] iframe')
        inside.locator("details summary").first.click()
        inside.locator("#toPlacer").click()
        placer = page.frame_locator('[data-pane="placer"] iframe:not(.asleep)')
        placer.locator("#toggleRunBtn").wait_for(timeout=30000)
        page.wait_for_function("() => { const f = document.querySelector('[data-pane=\"placer\"] iframe:not(.asleep)'); return f && f.contentWindow.FDIP && f.contentWindow.FDIP.getSettings && f.contentWindow.FDIP.getSettings().targetN === 7; }", timeout=30000)
        self.assertEqual(page.evaluate("() => { const s = document.querySelector('[data-pane=\"placer\"] iframe:not(.asleep)').contentWindow.FDIP.getSettings(); return [s.solveMode, s.r0, s.stepDown]; }"), ["fit", 10, False])
        self.assertEqual(self.errors, [])
