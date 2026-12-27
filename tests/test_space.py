# SPDX-License-Identifier: AGPL-3.0-or-later
"""Balls in three dimensions (contract 40): every layout against a check written apart from the engine, the search against published
packings, the slices against counting points, and the page from the question to the saved file and back."""
import json
import os
import unittest

from tests import test_news
from tests._kernel_test_util import ROOT, enter, has_node, run_node_script

# The largest least distance between n points in a cube of side 1: Th. Gensane, "Dense Packings of Equal Spheres in a Cube",
# Electronic Journal of Combinatorics 11 (2004) #R33, table 2 (SOURCES.md). Proven for 2 to 6 and 8 to 10, else the best known there.
IN_A_CUBE = {2: 1.732050807568, 3: 1.414213562373, 4: 1.414213562373, 5: 1.118033988749, 6: 1.060660171779, 7: 1.001089824549, 8: 1, 9: 0.866025403784, 10: 0.75, 11: 0.710116382462,
             12: 0.707106806467, 13: 0.707106781186, 14: 0.707106781186, 15: 0.625, 16: 0.606667120726, 17: 0.606091526731, 18: 0.600925212577, 19: 0.578209612716, 20: 0.554761174904,
             21: 0.549038105677, 22: 0.530330085890, 23: 0.523539214257, 24: 0.517638090205, 25: 0.505135865094, 26: 0.501074021252, 27: 0.5, 28: 0.471410634842, 32: 0.471404520791}

KIT = r'''
const S = PLAYCED_SPACE(K), prepare = raw => { const it = S.prepare(raw); let r = it.next(); while (!r.done) r = it.next(); return r.value; };
const solve = async raw => { const p = prepare(raw), run = await K.runPipeline(Object.assign(p.request, { background: true })).result; return { p, bp: run.blueprint, s: S.summary(run.blueprint) }; };
// Written apart from the engine and from fdip_space.js: how far any ball is from being wrong. Not below 0 when all is well.
const worst = (bp, gap) => { const c = bp.winner.container, us = bp.finalUnits, r = us.length ? us[0].params.r : 1; let m = Infinity;
  us.forEach(({ coords: [x, y, z] }, i) => { m = Math.min(m, c.kind === "hyperball" ? c.params.R - r - Math.hypot(x, y, z) : c.kind === "prism" ? Math.min(c.params.base.params.R - r - Math.hypot(x, y), c.params.height / 2 - r - Math.abs(z)) : Math.min(...[x, y, z].map((v, k) => c.params.halfExtents[k] - r - Math.abs(v))));
    for (let j = 0; j < i; j++) { const q = us[j].coords; m = Math.min(m, Math.hypot(x - q[0], y - q[1], z - q[2]) - 2 * r - gap); } }); return m; };
let seed = 11; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
'''


def space_js():
    with open(os.path.join(ROOT, "core", "fdip_space.js"), encoding="utf-8") as f:
        return f.read().split("// ==== SPACE BEGIN ====", 1)[1] + KIT


@unittest.skipUnless(has_node(), "Node.js not installed")
class SpaceTest(unittest.TestCase):
    def node(self, body, payload=None):
        return run_node_script(space_js() + "(async () => {" + body + "})().catch(e => { console.error(e); process.exit(1); });", payload)

    def test_every_layout_holds_whatever_is_asked(self):
        self.node(r'''
          for (let k = 0; k < 130; k++) {
            const shape = ["box", "tube", "ball"][k % 3], way = ["layers", "poured", "formula"][Math.floor(k / 3) % 3], goal = ["fill", "manual", "fit"][Math.floor(k / 9) % 3], scale = 10 ** (rnd() * 4 - 1.5), r0 = scale * (0.12 + rnd() * 0.4), gap = rnd() < 0.4 ? r0 * rnd() * 0.5 : 0;
            const raw = S.clean({ goal, shape, way, r0, gap, width: scale * (1 + rnd() * 3), depth: scale * (1 + rnd() * 3), height: scale * (1 + rnd() * 3), R: scale * (0.6 + rnd()), targetN: 1 + Math.floor(rnd() * 40), grow: rnd() < 0.5 ? "height" : "all", attempts: 1 + Math.floor(rnd() * 2), seed: k });
            if (S.lacking(raw).length) { assert(prepare(raw).request === null || (await solve(raw)).s.count === 0 || goal === "fit", JSON.stringify(raw)); continue; }
            const { bp, s, p } = await solve(raw), at = JSON.stringify(raw) + " -> " + s.count; assert(worst(bp, gap) > -1e-5 - 1e-9 * scale, at + " is wrong by " + worst(bp, gap)); assert.strictEqual(K.checkLayout(bp).ok, true, at); assert.strictEqual(bp.skipped.length, 0, "the engine took every place: " + at);
            assert(s.count >= 1, at); if (goal !== "fill") assert(s.count <= raw.targetN, at); if (goal === "fit") assert.strictEqual(s.count, raw.targetN, at); if (s.never !== null) assert(s.count <= s.never, at + ", proven at most " + s.never); assert(s.most <= 12, at);
            assert.deepStrictEqual(S.fits(JSON.parse(K.exportBlueprint(bp))), s, "a saved run says the same: " + at);
          }''')

    def test_the_layers_against_published_packings(self):
        """In a cube the best known packings of 2, 3, 4, 8, 9, 13, 14, 27 and 32 balls are layers, so the search has to find them. For no number may
        it find a smaller cube than the best known, because then something would be wrong."""
        self.node(r'''
          const found = {}; for (const [n, m] of Object.entries(PAYLOAD)) { const p = prepare({ goal: "fit", grow: "all", targetN: +n, shape: "box", width: 1, depth: 1, height: 1, r0: 0.1, way: "layers" }), best = 0.2 + 0.2 / m; found[n] = p.size / best; assert(p.size > best * (1 - 1e-6), n + " balls in a cube smaller than any that is known: " + p.size + " against " + best); }
          for (const n of [2, 3, 4, 8, 9, 13, 14, 27, 32]) assert(found[n] < 1 + 1e-6, n + ": " + found[n]); assert(Object.values(found).every(v => v < 1.13), JSON.stringify(found));
          // In a large box the walls matter less, and the layers come close to the densest there is (74.05%).
          const big = await solve({ goal: "fill", shape: "box", width: 40, depth: 40, height: 40, r0: 1, way: "layers" }); assert(big.s.share > 0.66, String(big.s.share));''', IN_A_CUBE)

    def test_poured_balls_lie_as_real_ones(self):
        """Away from walls, floor and top a poured heap is less full than one that was shaken (63.66%, Scott and Kilgour), and nothing hangs in the air."""
        self.node(r'''
          const { bp, s } = await solve({ goal: "fill", shape: "box", width: 26, depth: 26, height: 30, r0: 1, way: "poured", attempts: 1 }), us = bp.finalUnits; assert(s.count > 2000);
          let hit = 0; const N = 30000; for (let i = 0; i < N; i++) { const p = [(rnd() - 0.5) * 16, (rnd() - 0.5) * 16, (rnd() - 0.5) * 16 - 2]; if (us.some(u => (u.coords[0] - p[0]) ** 2 + (u.coords[1] - p[1]) ** 2 + (u.coords[2] - p[2]) ** 2 < 1)) hit++; } const share = hit / N; assert(share > 0.53 && share < S.KNOWN.shaken, "inner share " + share);
          // What a ball lies on: others, the floor and the walls. Three hold it, unless it stands on a point like a pencil, which is rare.
          const reach = 2 * (1 + 1e-6), near = (v, half) => Math.abs(v) > half - 1 - 1e-6 ? 1 : 0, held = us.map(u => { const [x, y, z] = u.coords; return us.filter(b => b !== u && Math.hypot(b.coords[0] - x, b.coords[1] - y, b.coords[2] - z) <= reach).length + near(x, 13) + near(y, 13) + (z < -14 + 1e-6 ? 3 : 0); }), loose = held.filter(n => n < 3).length; assert(loose / us.length < 0.005, loose + " of " + us.length + " hang in the air");''')

    def test_slices_and_levels_are_exact(self):
        self.node(r'''
          for (const shape of ["box", "tube", "ball"]) {
            const { bp, s } = await solve({ goal: "fill", shape, width: 9, depth: 7, height: 8, R: 4, r0: 1, way: shape === "tube" ? "poured" : "layers", attempts: 1 }), m = s.inside, levels = S.profile(bp.finalUnits, s.box, 50);
            const z = 0.37, cut = S.slice(bp.finalUnits, s.box, z); let hit = 0, all = 0; for (let i = 0; i < 60000; i++) { const x = (rnd() * 2 - 1) * (m.X || m.R), y = (rnd() * 2 - 1) * (m.Y || m.R); if (shape !== "box" && x * x + y * y > (shape === "ball" ? m.R * m.R - z * z : m.R * m.R)) continue; all++; if (bp.finalUnits.some(u => (u.coords[0] - x) ** 2 + (u.coords[1] - y) ** 2 + (u.coords[2] - z) ** 2 < 1)) hit++; }
            assert(Math.abs(hit / all - cut.share) < 0.012, shape + " " + hit / all + " " + cut.share); assert.strictEqual(cut.circles.length, bp.finalUnits.filter(u => Math.abs(u.coords[2] - z) < 1).length);
            const area = v => shape === "ball" ? m.R * m.R * 0.16 - v * v * 0.16 - 0.16 ** 3 / 12 : 1, sum = levels.reduce((a, p) => a + area(p.z), 0), mean = levels.reduce((a, p) => a + p.share * area(p.z), 0) / sum; assert(Math.abs(mean - s.share) < 1e-9, shape + ": all levels together are the whole: " + mean + " " + s.share);
          }''')

    def test_the_same_question_gives_the_same_layout(self):
        self.node(r'''
          for (const way of ["layers", "poured", "formula"]) { const q = { goal: "fill", shape: "tube", R: 5, height: 9, r0: 1, way, seed: 3 }, a = await solve(q), b = await solve(q), c = await solve(Object.assign({}, q, { seed: 4 })), hash = t => t.bp.attempts.map(x => x.unitsHash).join(); assert.strictEqual(hash(a), hash(b)); assert.strictEqual(hash(a) === hash(c), way !== "poured"); }
          // A saved run is checked again when it is opened: its balls, its container and its question belong together.
          const { bp } = await solve({ goal: "fill", shape: "ball", R: 5, r0: 1, way: "layers" }), text = K.exportBlueprint(bp), odd = change => { const o = JSON.parse(text); change(o); return S.fits(o); }; assert(S.fits(JSON.parse(text)));
          assert.strictEqual(odd(o => { o.finalUnits[0].params.r = 0.5; }), null); assert.strictEqual(odd(o => { o.config.legacy.space.size = 2; }), null); assert.strictEqual(odd(o => { o.config.legacy.space.question.R = 50; }), null); assert.strictEqual(odd(o => { delete o.config.legacy.space; }), null); assert.strictEqual(S.fits(null), null);''')

    def test_questions_that_cannot_be_asked(self):
        self.node(r'''
          const keys = raw => S.lacking(Object.assign(S.clean({}), raw)).map(x => x.key); assert.deepStrictEqual(keys({}), []); assert.deepStrictEqual(keys({ r0: null, targetN: 2.5 }), ["targetN", "r0"]); assert.deepStrictEqual(keys({ r0: 100 }), ["width", "depth", "height"]); assert.deepStrictEqual(keys({ goal: "fit", r0: 100, grow: "all" }), []); assert.deepStrictEqual(keys({ goal: "fit", r0: 70, grow: "height" }), ["depth"]);
          assert.deepStrictEqual(keys({ way: "formula", turn: "n * window" }), ["turn"]); assert.deepStrictEqual(keys({ way: "formula", rise: "n > 3" }), ["rise"]); assert.deepStrictEqual(keys({ way: "layers", turn: "n * window" }), [], "what is out of sight does not matter");
          const q = S.clean({ goal: "x", r0: "9", shape: "toString", way: "constructor", targetN: 1e9, width: Infinity, extra: 1 }); assert.deepStrictEqual(q, S.clean(null)); assert(!("extra" in q));
          // Another way is added beside these, and the engine still checks what it says.
          const off = S.addWay({ id: "wrong", label: "Wrong", places: function* () { return { places: [[0, 0, 0], [0.1, 0, 0], [999, 0, 0], [3, 0, 0]], words: "" }; } }); const { bp, s } = await solve({ goal: "manual", targetN: 4, way: "wrong", r0: 1 }); assert.strictEqual(s.count, 2); assert.strictEqual(bp.skipped.length, 2); assert.strictEqual(K.checkLayout(bp).ok, true); off(); assert(!S.ways.has("wrong")); assert.throws(() => S.addWay({ id: "layers", label: "x", places: () => {} }));''')


class SpacePageTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))
    setUp, tearDown = test_news.NewsPageTest.setUp, test_news.NewsPageTest.tearDown

    def ready(self):
        self.page.wait_for_function("document.getElementById('go').textContent === 'Place the balls' && !document.getElementById('result').hidden", timeout=60000)
        self.page.wait_for_timeout(150)

    def test_from_the_question_to_a_file_and_back(self):
        page = self.page
        page.goto(self.root + "/space")
        self.ready()
        self.assertEqual(page.inner_text("#headline"), "All 60 balls fit", "the first time an answer stands there at once")
        self.assertIn("No overlaps, all inside", page.inner_text("#verdict"))
        page.select_option("#unit", "cm")
        page.click("input[value=fill]")
        for key, value in (("r0", "1"), ("width", "10"), ("depth", "10"), ("height", "10")):
            page.fill("#s-" + key, value)
        page.click("#go")
        page.wait_for_function("document.getElementById('headline').textContent !== 'All 60 balls fit'")
        self.ready()
        many = int(page.inner_text("#headline").split()[0])
        self.assertGreaterEqual(many, 125, "five by five by five always fit")
        self.assertIn("radius 1 cm, in a box of 10 cm by 10 cm, 10 cm high", page.inner_text("#asked"))
        middle = "() => { const c = document.getElementById('picture'); return [...c.getContext('2d').getImageData(c.width / 2 - 40, c.height / 2 - 40, 80, 80).data].join().length; }"
        picture = "document.getElementById('picture').toDataURL()"
        before = page.evaluate(picture)
        self.assertGreater(page.evaluate(middle), 100)
        page.focus("#picture")
        page.keyboard.press("ArrowLeft")
        page.wait_for_timeout(100)
        self.assertNotEqual(page.evaluate(picture), before, "it turns")
        page.click("#above")
        page.wait_for_timeout(100)
        box = page.locator("#picture").bounding_box()
        page.mouse.click(box["x"] + box["width"] / 2 + 6, box["y"] + box["height"] / 2 + 6)
        self.assertRegex(page.inner_text("#picked"), r"^Ball \d+: its middle is [\d.]+ cm high, .* It touches \d+ others?\.$")
        page.evaluate("const c = document.getElementById('cut'); c.value = 500; c.dispatchEvent(new Event('input'))")
        page.wait_for_timeout(100)
        self.assertRegex(page.inner_text("#sliceSays"), r"^Cut at 5 cm: [\d.]+% is ball$")
        page.click("#others")
        page.wait_for_timeout(50)
        self.ready()
        self.assertEqual(page.locator("#ways .bar").count(), 3)
        self.assertEqual(int(page.inner_text("#headline").split()[0]), many, "the others stand beside it, not in its place")
        with page.expect_download() as saved:
            page.click("#savePlaces")
        rows = saved.value.path().read_text(encoding="utf-8").strip().split("\n")
        self.assertEqual((len(rows), rows[0].strip()), (many + 1, "Ball,x (cm),y (cm),Height of its middle (cm),Radius (cm)"))
        self.assertTrue(all(1 - 1e-6 <= float(r.split(",")[3]) <= 9 + 1e-6 for r in rows[1:]))
        with page.expect_download() as run:
            page.click("#saveRun")
        text = run.value.path().read_bytes()
        page.click("input[value=manual]")
        page.click("#go")
        page.wait_for_function("document.getElementById('headline').textContent.startsWith('All')")
        self.ready()
        page.set_input_files("#runFile", files=[{"name": "run.json", "mimeType": "application/json", "buffer": text}])
        page.wait_for_function("document.getElementById('say').textContent.startsWith('Opened')")
        self.assertEqual(int(page.inner_text("#headline").split()[0]), many)
        self.assertEqual(page.input_value("#s-r0"), "1")
        moved = json.loads(text)
        moved["finalUnits"][3]["coords"] = moved["finalUnits"][4]["coords"]
        page.set_input_files("#runFile", files=[{"name": "run.json", "mimeType": "application/json", "buffer": json.dumps(moved).encode()}])
        page.wait_for_function("document.getElementById('verdict').textContent.includes('did not pass')")
        page.set_input_files("#runFile", files=[{"name": "run.json", "mimeType": "application/json", "buffer": b"{}"}])
        page.wait_for_function("document.getElementById('say').textContent.includes('no run made in Space')")
        self.assertEqual(self.errors, [])
        # The main screen shows two dimensions. It says where this run belongs.
        page.goto(self.root + "/")
        page.wait_for_function("() => fetchAndLoadPlugins.done")
        page.evaluate("text => openRunFile(new File([text], 'space.json'))", text.decode())
        page.wait_for_function("document.body.innerText.includes('Open it in Space')")
        self.assertEqual(self.errors, [])

    def test_it_can_be_stopped_and_stands_in_the_house(self):
        page = self.page
        page.goto(self.root + "/home")
        enter(page, "placer")
        page.click("[data-mode=space]")
        inside = page.frame_locator("[data-pane=placer] iframe:not(.asleep)")
        inside.locator("#picture").wait_for(timeout=30000)
        inside.locator("input[value=fit]").click()
        inside.locator("#s-targetN").fill("3000")
        inside.locator("#s-way").select_option("poured")
        inside.locator("#go").click()
        inside.locator("#go.busy").wait_for()
        page.wait_for_timeout(700)
        inside.locator("#go").click()
        inside.locator("#go:not(.busy)").wait_for(timeout=10000)
        self.assertEqual(inside.locator("#say").inner_text(), "Stopped.")
        inside.locator("#s-r0").fill("")
        inside.locator("#go").click()
        self.assertEqual(inside.locator("#s-r0-lack").inner_text(), "A number is needed here.")
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
