# SPDX-License-Identifier: AGPL-3.0-or-later
"""Formulas as blocks (contract 44): text and blocks are the same thing, whatever is built; what the engine makes of it; and the page."""
import unittest

from tests import test_news
from tests._kernel_test_util import enter, has_node, run_node_script
from tests.test_shapes import module

KIT = r"""
const B = PLAYCED_BLOCKS(K); let seed = 3; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647, pick = l => l[Math.floor(rnd() * l.length)];
// A tree of any blocks, built the way a person does: one after the other into the holes.
const grown = (size, type) => { let t = B.hole(type || "num"); for (let i = 0; i < size; i++) { const h = B.holes(t); if (!h.length) break; const p = pick(h), want = p.length ? B.wants(t, p) : type || "num"; t = B.set(t, p, B.make(pick(B.TABLE.filter(b => b.gives === want)).id)); }
  for (const p of B.holes(t)) t = B.set(t, p, B.wants(t, p) === "bool" || !p.length && type === "bool" ? { op: "lt", args: [B.make("n"), { op: "const", value: 7, args: [] }] } : { op: "const", value: pick([0, 1, 2, 0.5, 1e-9, 3e21, -4, 12.25]), args: [] }); return t; };
const at = { n: 5, k: 5, r_step: 32, r0: 16, R: 160, offset: 0.18 }, same = (a, b) => Object.is(a, b) || a === b;
"""


@unittest.skipUnless(has_node(), "Node.js not installed")
class BlocksTest(unittest.TestCase):
    def node(self, body):
        return run_node_script(module("fdip_blocks.js", "BLOCKS") + module("fdip_things.js", "THINGS") + KIT + "(async () => {" + body + "})().catch(e => { console.error(e); process.exit(1); });")

    def test_text_and_blocks_are_the_same(self):
        self.node(r"""
          for (let k = 0; k < 4000; k++) {
            const t = B.plain(grown(1 + Math.floor(rnd() * 25))), s = B.text(t), back = B.read(s); assert(back.ok, s + ": " + back.message); assert.strictEqual(B.text(back.tree), s, "there and back"); assert.deepStrictEqual(back.tree, t, s);
            const p = K.parseExpr(s); assert(p.sameAsJs, "JavaScript reads it alike: " + s); const mine = B.work(t, at), js = new Function(...K.FORMULA_PARAMS, "return (" + s + ");")(5, 5, 32, 16, 160, 0.18, 2 * Math.PI, Math.PI, (1 + Math.sqrt(5)) / 2, Math.sin, Math.cos, Math.tan, Math.sqrt, Math.log, Math.exp, Math.abs, Math.floor, Math.ceil, Math.PI, 2 * Math.PI, (1 + Math.sqrt(5)) / 2);
            assert(same(mine, js), s + " gives " + mine + " and " + js); if (!Number.isFinite(mine)) assert(B.why(t, at), "it says why there is no number: " + s); assert(!/undefined|_/.test(B.words(t)), B.words(t));
          }
          // Every formula that comes with PlayCED can be taken apart, and it stays what it was.
          for (const f of K.FORMULAS) for (const s of [f.r, f.t]) { const r = B.read(s); assert(r.ok, s); for (let n = 1; n < 60; n++) assert(same(B.work(r.tree, Object.assign({}, at, { n })), K.evalFormula(s, n, 32, 16, 160, 0.18)), s); }
          assert.strictEqual(B.text(B.read("((n)) * ((tau / (phi ** 2)))").tree), "n * (tau / phi ** 2)", "no more brackets than needed"); assert.strictEqual(B.words(B.read("r_step * sqrt(n + offset)").tree), "the one step times the square root of (the unit number plus the shift)");
          for (const [s, says] of [["n +", /missing/], ["n > 3", /number is needed/], ["alert(1)", /no function/], ["window", /not known/], ["min(n, 3)", /no block yet/], ["", /nothing here/]]) { const r = B.read(s); assert(!r.ok); assert(says.test(r.message), s + ": " + r.message); }""")

    def test_building_loses_nothing(self):
        self.node(r"""
          // A block that can hold takes what was there; one that cannot takes its place.
          let t = B.read("n").tree, r = B.put(t, [], "sqrt"); assert.strictEqual(B.text(r.tree), "sqrt(n)"); r = B.put(r.tree, [], "mul"); assert.strictEqual(B.text(r.tree), "sqrt(n) * _"); assert.deepStrictEqual(r.path, [1], "and goes on in the next hole"); r = B.put(r.tree, r.path, "r_step"); assert.strictEqual(B.text(r.tree), "sqrt(n) * r_step"); assert.deepStrictEqual(r.path, [1]);
          assert.strictEqual(B.text(B.put(r.tree, [0, 0], "tau").tree), "sqrt(tau) * r_step"); assert.strictEqual(B.text(B.put(r.tree, [0], "select").tree), "(_ ? sqrt(n) : _) * r_step", "into the hole of its own kind");
          assert(/number belongs/.test(B.put(r.tree, [0], "lt").error)); const c = B.put(r.tree, [0], "select"); assert(/yes or no belongs/.test(B.put(c.tree, [0, 0], "n").error)); assert.strictEqual(B.text(B.put(c.tree, [0, 0], "gt").tree), "(_ > _ ? sqrt(n) : _) * r_step");
          assert.strictEqual(B.text(B.take(r.tree, [0])), "_ * r_step"); assert.strictEqual(B.text(B.unwrap(r.tree, [0])), "n * r_step"); assert.strictEqual(B.unwrap(r.tree, [1]), null); assert.strictEqual(B.text(B.move(r.tree, [0], [1])), "r_step * sqrt(n)"); assert.strictEqual(B.move(r.tree, [0], [0, 0]), null, "not into itself"); assert.strictEqual(B.move(B.read("n > 3 ? 1 : 2").tree, [0], [1]), null, "kinds have to fit");
          assert.strictEqual(B.text(r.tree), "sqrt(n) * r_step", "the old tree is as it was");
          // Whatever is pressed in whatever place: what comes out is a sound tree, and its text can be read.
          for (let k = 0; k < 400; k++) { let x = grown(6); for (let i = 0; i < 25; i++) { const all = []; const walk = (y, p) => { all.push(p); y.args.forEach((a, j) => walk(a, p.concat(j))); }; walk(x, []); const p = pick(all), was = x, how = Math.floor(rnd() * 5); if (how < 2) { const o = B.put(x, p, pick(B.TABLE).id); if (!o.error) x = o.tree; } else x = (how === 2 ? B.take(x, p) : how === 3 ? B.unwrap(x, p) : B.move(x, p, pick(all))) || was; }
            const kinds = (y, want) => { assert.strictEqual(B.typeOf(y), want); y.args.forEach((a, j) => kinds(a, B.wants(y, [j]))); }; kinds(x, "num"); for (const h of B.holes(x)) x = B.set(x, h, B.wants(x, h) === "bool" ? B.read("n > 1", "bool").tree : B.make("number")); assert(B.read(B.text(x)).ok, B.text(x)); }
          for (let k = 0; k < 300; k++) { const t = B.take(grown(8), []), u = grown(8); for (const x of [t, u]) assert.deepStrictEqual(B.check(JSON.parse(JSON.stringify(x)), "num"), x); assert.strictEqual(B.check(u, "bool"), null); }
          for (const bad of [null, 5, {}, { op: "call", name: "alert", args: [] }, { op: "add", args: [B.make("n")] }, { op: "constructor", args: [] }, { op: "const", value: "1", args: [] }, { op: "add", args: [B.make("n"), B.make("lt")] }, { op: "name", name: "window", args: [] }]) assert.strictEqual(B.check(bad, "num"), null, JSON.stringify(bad));
          let big = B.read("n").tree, stopped = false; for (let i = 0; i < 100 && !stopped; i++) { const o = B.put(big, [], "sqrt"); if (o.error) stopped = true; else big = o.tree; } assert(stopped, "there is an end");""")

    def test_what_is_built_places_units(self):
        self.node(r"""
          for (const f of K.FORMULAS) {
            const r = B.read(f.r).tree, t = B.read(f.t).tree, thing = PLAYCED_THINGS.read(K, { kind: "fdip.thing", schemaVersion: 1, what: "question", name: "Mine", settings: { mode: "raw", rExpr: B.text(r), tExpr: B.text(t) } }); assert(thing, "Playcer takes it: " + B.text(r));
            const mine = K.cleanSettings({ r0: 9, R: 300, targetN: 12, width: 33 }), now = PLAYCED_THINGS.into(K, mine, thing); assert.deepStrictEqual([now.r0, now.R, now.targetN, now.width, now.mode], [9, 300, 12, 33, "raw"], "only the formula changes");
            const at = B.places(r, t, 2000, { r_step: 18, r0: 9, R: 300, offset: 0 }), run = (await K.runPipeline(K.requestFrom(Object.assign({}, now, { targetN: 40, attempts: 1, stepDown: false, topSeedCheck: false, bounded: false }))).result).blueprint;
            run.finalUnits.slice(1).forEach(u => { assert(at.some(p => p && Math.hypot(p.x - u.coords[0], p.y - u.coords[1]) < 1e-6), f.id + ": a unit stands where the blocks say"); });
          }""")


class StudioPageTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))
    setUp, tearDown = test_news.NewsPageTest.setUp, test_news.NewsPageTest.tearDown

    def test_building_by_pressing_typing_and_dragging(self):
        page = self.page
        page.goto(self.root + "/blocks")
        text = lambda w: page.input_value("#text-" + w)
        self.assertEqual((text("r"), page.input_value("#starter")), ("r_step * sqrt(n + offset)", "swirl"), "it starts with the formula PlayCED starts with")
        page.select_option("#starter", "empty")
        self.assertTrue(page.is_disabled("#place"))
        self.assertIn("Fill every empty place", page.inner_text("#says"))
        page.click("#take-mul")                            # pressing goes on in the next empty place by itself
        page.click("#take-r_step")
        page.click("#tree-r .hole")
        page.click("#take-sqrt")
        page.click("#take-n")
        self.assertEqual(text("r"), "r_step * sqrt(n)")
        page.click("#tree-t .hole")
        page.click("#take-lt")
        self.assertIn("A number belongs here", page.inner_text("#say"))
        page.click("#take-select")
        self.assertLess(page.locator("#take-gt").bounding_box()["y"], page.locator("#take-n").bounding_box()["y"], "what fits stands first")
        page.click("#take-gt")
        page.click("#take-n")
        page.locator("#tree-t .hole").first.focus()
        page.keyboard.type("8")                            # and the next press goes to the block you press
        for block in ("golden", "turns"):
            page.locator("#tree-t .hole").first.click()
            page.click("#take-" + block)
        self.assertEqual(text("t"), "n > 8 ? n * tau / phi ** 2 : n % 6 * tau / 6")
        self.assertFalse(page.is_disabled("#place"))
        # A number may be a small formula. A wrong text changes nothing and says what is wrong.
        page.locator("#tree-t input").first.fill("2 * pi")
        page.keyboard.press("Tab")
        self.assertTrue(text("t").startswith("n > 2 * pi ?"))
        page.fill("#text-t", "n * ")
        self.assertRegex(page.inner_text("#lack-t"), "missing")
        page.fill("#text-t", "n * tau / 7")
        self.assertTrue(page.is_hidden("#lack-t"))
        self.assertEqual(page.locator("#tree-t .blk").count(), 5)
        # Marked, wrapped, unwrapped, taken out, and back again.
        page.locator('#tree-t [data-path="0"]').click(position={"x": 3, "y": 8})
        self.assertRegex(page.inner_text("#marked"), r"^The unit number times the full turn\. For unit 7 it gives 43\.98\.$")
        page.click("#take-floor")
        self.assertEqual(text("t"), "floor(n * tau) / 7")
        page.click("#inside")
        self.assertEqual(text("t"), "n * tau / 7")
        page.click("#takeOut")
        self.assertEqual(text("t"), "_ / 7")
        page.keyboard.press("Control+z")
        self.assertEqual(text("t"), "n * tau / 7")
        page.click("#on")
        page.click("#back")
        # Dragging: from the shelf, and two blocks that change places.
        page.drag_and_drop("#take-phi", '#tree-t [data-path="1"]', target_position={"x": 4, "y": 6})
        self.assertEqual(text("t"), "n * tau / phi")
        page.drag_and_drop('#tree-t [data-path="0.0"]', '#tree-t [data-path="1"]')
        self.assertEqual(text("t"), "phi * tau / n")
        page.click("#back")
        # The arrows walk through the blocks.
        page.locator('#tree-t [data-path=""]').focus()
        for key, path in (("ArrowDown", "0"), ("ArrowDown", "0.0"), ("ArrowRight", "0.1"), ("ArrowUp", "0"), ("ArrowLeft", "")):
            page.keyboard.press(key)
            self.assertEqual(page.evaluate("document.activeElement.dataset.path"), path, key)
        self.assertEqual(self.errors, [])

    def test_the_picture_the_way_to_playcer_and_coming_back(self):
        page = self.page
        page.goto(self.root + "/home")
        enter(page, "blocks")
        inside = page.frame_locator("[data-pane=studio] iframe:not(.asleep)")
        inside.locator("#starter").select_option("linear")
        self.assertRegex(inside.locator("#says").inner_text(), r"^Unit 7: 32 from the middle, 315\u00b0 around\. \d+ units lie on an earlier one\.")
        inside.locator("#values").check()
        self.assertEqual(inside.locator('#tree-r [data-path=""] > .gives').inner_text(), "32")
        inside.locator("#unitNo").evaluate("e => { e.value = 9; e.dispatchEvent(new Event('input')); }")
        self.assertEqual(inside.locator('#tree-r [data-path=""] > .gives').inner_text(), "64", "the next ring")
        inside.locator("#play").click()
        page.wait_for_timeout(700)
        inside.locator("#play").click()
        self.assertNotEqual(inside.locator("#unitSays").inner_text(), "9 of 55")
        inside.locator("#viewEngine").click()
        inside.locator("#says:has-text('No overlaps, all inside')").wait_for(timeout=30000)
        inside.locator("#text-r").fill("r_step * (1 + floor(n / 9))")
        page.wait_for_timeout(400)
        page.evaluate("() => { const w = window; w.before = null; }")
        inside.locator("#keep").click()
        self.assertIn("in the basket", inside.locator("#say").inner_text())
        inside.locator("#place").click()
        placer = page.frame_locator("[data-pane=placer] iframe")
        placer.locator("#tookBar").wait_for(timeout=30000)
        asked = page.evaluate("() => { const s = document.querySelector('[data-pane=placer] iframe').contentWindow.FDIP.getSettings(); return [s.rExpr, s.mode, s.targetN, s.r0]; }")
        self.assertEqual(asked, ["r_step * (1 + floor(n / 9))", "tangent", 55, 16])
        placer.locator("#toggleRunBtn").click()
        page.wait_for_function("() => document.querySelector('[data-pane=placer] iframe').contentWindow.FDIP.kernel.getLastBlueprint()", timeout=60000)
        page.reload()
        inside.locator("#text-r").wait_for(timeout=30000)
        self.assertEqual(inside.locator("#text-r").input_value(), "r_step * (1 + floor(n / 9))", "it is there again")
        inside.locator("#drawing").click()
        inside.locator("#boardCanvas").wait_for(timeout=30000)      # the other side of the Studio
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
