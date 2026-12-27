# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The engine and the hardware under it (contracts 56 and 57): helpers and machine code give the same bits as the plain way, whoever does which piece and
whatever goes wrong with a helper; the graphics chip is checked and held to a bound; cards of your own agree with the engine's formulas; and the page."""
import unittest

from tests import test_news
from tests._kernel_test_util import enter, has_node, run_node_script
from tests.test_bodies import KIT, PARTS
from tests.test_shapes import module

MORE = r'''
const L = PLAYCED_LANES, U = PLAYCED_SUMS, same = (a, b) => Object.is(a, b) || a !== a && b !== b, NONE = { cores: false, native: false, chip: false };
// A wheel with helpers, as in threads: the helpers sit behind real ports. how: what every card may use. Gives the report when it rests.
const open = []; const ports = (cards, n, each) => Array.from({ length: n }, (_, i) => { const c = new MessageChannel(); open.push(c.port1); (each || (h => h))(W.helper(cards), i)(c.port1); return c.port2; });
const turn = (cards, q, how, men) => new Promise((done, no) => { let w = null; const go = () => { while (w.fire()); if (w.rests()) done({ r: w.report(), w }); }; w = W.wheel(cards, men, go); w.ask(q, how); go(); setTimeout(() => no(new Error("never rests " + JSON.stringify(w.report()))), 30000).unref(); });
const allow = (cards, lanes, o) => Object.fromEntries(cards.map(c => [c.id, Object.assign({ on: true, degree: 1, lanes }, (o || {})[c.id])])), end = () => { open.splice(0).forEach(p => p.close()); };
const own = list => { const read = U.read(K, list); read.forEach(r => assert(!r.lack, JSON.stringify(r.lack))); return { cards: read.map(r => r.ask) }; }, some2 = (n, lanes) => Object.fromEntries(U.CARDS.map((c, i) => [c.id, { on: i < n, lanes }]));
'''


def node(body, payload=None):
    return run_node_script("".join(module(f, m) for f, m in PARTS + [("fdip_sums.js", "SUMS")]) + KIT + MORE + "(async () => {" + body + "; end(); process.exit(0); })().catch(e => { console.error(e); process.exit(1); });", payload)


@unittest.skipUnless(has_node(), "Node.js not installed")
class LanesTest(unittest.TestCase):
    def test_machine_code_gives_the_same_bits(self):
        node(r'''
          assert(L.native()); for (const [id, cells] of [["car", 48], ["rocket", 32], ["vase", 32], ["mug", 39]]) { const B = S.build(C.BODIES.find(b => b.id === id).body), go = f => { let turns = []; const w = drain(A.flow(B.f, B.box, cells, 0, undefined, { nodes: function* (l) { return l.map(a => A.nodes(B.f, a)); }, solve: function* (l) { const out = []; for (const q of l) { const r = yield* f(q); turns.push(r.turns); out.push(r); } return out; } })); return W.print(w) + " " + turns; }, plain = go(q => A.solve(q)); assert.strictEqual(go(q => L.solve(A, q)), plain, id); assert(plain.split(" ")[1].split(",").every(t => t > 5 && t < 400), plain); }
          // One after the other in the same memory, large and small: nothing is left over from the one before.
          const B = S.build(C.BODIES[1].body), at = n => W.print(drain(A.flow(B.f, B.box, n, 0, undefined, { nodes: function* (l) { return l.map(a => A.nodes(B.f, a)); }, solve: function* (l) { const out = []; for (const q of l) out.push(yield* L.solve(A, q)); return out; } }))); const a = at(32), b = at(24); assert.deepStrictEqual([at(32), at(24)], [a, b]);''')

    def test_whoever_does_a_piece_the_result_is_the_same(self):
        node(r'''
          const q = ask(C.BODIES[1].body); q.scenery.feel = true; const plain = await turn(C.CARDS, q, { cards: allow(C.CARDS, NONE) }), want = plain.r.cards.map(c => c.print + " " + c.ops); assert(plain.r.cards.every(c => c.state === "done" && !Object.keys(c.used).length), JSON.stringify(plain.r));
          for (const [n, lanes, stroke] of [[1, {}, 20000], [3, {}, 1e9], [2, { native: false }, 2500], [0, {}, 20000]]) { const { r } = await turn(C.CARDS, q, { cards: allow(C.CARDS, lanes), stroke }, n ? W.crew(ports(C.CARDS, n)) : null); assert.deepStrictEqual(r.cards.map(c => c.print + " " + c.ops), want, n + " helpers, " + JSON.stringify(lanes)); const wind = r.cards.find(c => c.id === "wind").used; assert.deepStrictEqual(Object.keys(wind).sort(), [n ? "cores" : "", lanes.native === false ? "" : "native"].filter(Boolean)); assert.strictEqual("cores" in r.cards.find(c => c.id === "form").used, n > 0); }
          // Switching help on or off is no new question.
          const w = plain.w; w.ask(q, { cards: allow(C.CARDS, {}) }); assert.strictEqual(w.fire(), null, "nothing fires"); w.ask(q, { cards: allow(C.CARDS, { chip: true }) }); w.run(); assert.deepStrictEqual(w.report().cards.filter(c => c.fired).map(c => c.id), ["wind"], "the graphics chip is one, because it rounds differently"); const c = w.report().cards.find(x => x.id === "wind"); assert.strictEqual(c.state, "away");''')

    def test_a_helper_that_fails_or_dies_costs_only_time(self):
        node(r'''
          const work = function* (a) { for (let i = 0; i < 40; i++) yield 10; return a * a; }, list = [{ id: "a", degrees: [1], lanes: ["cores"], works: { sq: work }, reads: q => q.n, run: function* (j) { const got = yield* j.ask("sq", Array.from({ length: j.input }, (_, i) => i)); return got.reduce((s, x) => s + x, 0); } }, { id: "b", needs: ["a"], degrees: [1], run: function* (j) { yield 1; return j.a + 1; } }], good = await turn(list, { n: 30 }, { cards: allow(list, {}) });
          assert.strictEqual(good.w.value("b"), 8556); const broken = list.map(c => Object.assign({}, c, { works: { sq: function* (a) { yield 1; if (a === 17) throw new Error("no memory"); return a * a; } } }));
          let t = await turn(list, { n: 30 }, { cards: allow(list, {}) }, W.crew(ports(broken, 2))); assert.deepStrictEqual([t.w.value("b"), t.r.cards[0].ops, "cores" in t.r.cards[0].used], [8556, good.r.cards[0].ops, false], "one piece fails there, and all are done here");
          // One of two never answers and is reported lost; then the last one goes too.
          const c = [new MessageChannel(), new MessageChannel()]; open.push(c[0].port1, c[1].port1); W.helper(list)(c[0].port1); const men = W.crew(c.map(x => x.port2)); setTimeout(() => men.lose(1), 60); t = await turn(list, { n: 30 }, { cards: allow(list, {}) }, men); assert.strictEqual(t.w.value("b"), 8556); men.lose(0); t = await turn(list, { n: 31 }, { cards: allow(list, {}) }, men); assert.strictEqual(t.w.value("b"), 9456);
          // A card whose promise breaks fails and stops nobody else.
          const odd = [{ id: "x", degrees: [1], run: function* () { yield Promise.reject(new Error("gone")); } }, { id: "y", needs: ["x"], degrees: [1], run: function* () { return 1; } }, { id: "z", degrees: [1], run: function* () { const v = yield Promise.resolve(4); yield 1; return v; } }]; t = await turn(odd, {}, { cards: allow(odd, {}) }); assert.deepStrictEqual(t.r.cards.map(x => x.state + x.why), ["failedgone", "lacksx", "done"]); assert.strictEqual(t.w.value("z"), 4);''')

    def test_a_question_that_changes_while_helpers_work(self):
        node(r'''
          let begun = 0; const slow = function* (a) { begun++; const end = performance.now() + 30; while (performance.now() < end) yield 1; return a.k * a.by; }, list = [{ id: "a", degrees: [1], lanes: ["cores"], works: { slow }, reads: q => q.by, run: function* (j) { return (yield* j.ask("slow", Array.from({ length: 40 }, (_, k) => ({ k, by: j.input })))).reduce((s, x) => s + x, 0); } }];
          const got = []; const tell = W.serve(list, m => { if (m.report.rests) got.push([m.stamp, m.values.a]); }, W.crew(ports(list, 2))), how = { cards: allow(list, {}) }; tell({ stamp: 1, input: { by: 1 }, how }); await new Promise(r => setTimeout(r, 100)); tell({ stamp: 2, input: { by: 2 }, how }); await new Promise(r => setTimeout(r, 45)); tell({ stamp: 3, input: { by: 3 }, how });
          while (!got.length) await new Promise(r => setTimeout(r, 20)); assert.deepStrictEqual(got, [[3, 2340]], "only the last question is answered"); assert(begun < 75, "what nobody wants any more is not begun: " + begun); tell({ stop: true });''')

    def test_the_check_when_the_graphics_chip_helped(self):
        """The chip cannot give the same bits. A card that used it has a bound; what needs that card follows it; everything else has to be the same."""
        node(r'''
          const make = off => [{ id: "wind", degrees: [1], lanes: ["chip"], near: (a, b) => Math.abs(a - b), allow: 0.01, run: function* (j) { yield 1; return 1 + (j.lanes.chip ? off : 0); } }, { id: "lines", needs: ["wind"], degrees: [1], run: function* (j) { yield 1; return j.wind * 2; } }, { id: "last", maybe: ["lines"], degrees: [1], run: function* (j) { yield 1; return j.lines; } }, { id: "alone", degrees: [1], run: function* () { yield 1; return 5; } }];
          const check = (list, chip) => new Promise(done => { const m = W.engine({ cards: list, onChange: s => { if (s.rests) { m.stop(); done(s.check); } } }); m.ask({}, { wheels: 2, counter: true, cards: { wind: { lanes: { chip } } } }); });
          assert.deepStrictEqual(await check(make(0.004), false), { same: true, odd: [] }); const near = await check(make(0.004), true); assert(near.same); assert.deepStrictEqual([near.odd, near.near[0].id, near.follow], [[], "wind", ["lines", "last"]]); assert.deepStrictEqual((await check(make(0.05), true)).odd, ["wind", "lines", "last"], "too far off is said, and so is what came of it"); assert((await check(make(NaN), true)).odd.includes("wind"));
          // Without a chip the processor does it all, with the same bits, and says why.
          const q = ask(C.BODIES[1].body), one = async lanes => (await turn(C.CARDS, q, { cards: allow(C.CARDS, lanes, { form: { on: false }, balls: { on: false }, scenery: { on: false }, falling: { on: false }, facts: { on: false }, lines: { on: false } }) })).r.cards.find(c => c.id === "wind"), a = await one({}), b = await one({ chip: true }); assert.strictEqual(a.print, b.print); assert(/\w/.test(b.used.chip) && b.used.native === ""); const c = await L.look(); assert(c.native && !c.chip.name && c.chip.why);''')


@unittest.skipUnless(has_node(), "Node.js not installed")
class SumsTest(unittest.TestCase):
    def test_chance_rules_agree_in_every_bit(self):
        """Machine code against the plain way, both against the engine's formulas: the same place without a value, the same sum, the same best place."""
        node(r'''
          const pick = l => l[Math.floor(rnd() * l.length)], gen = d => { if (d <= 0 || rnd() < 0.12) return pick(["k", "k", "k", "n", "pi", "0.1", "7", "2", "1", "0"]); const a = () => gen(d - 1), b = () => "(" + a() + pick([" < ", " <= ", " > ", " >= ", " = ", " != "]) + a() + ")", two = () => "(" + a() + pick([" + ", " - ", " * ", " / ", " % "]) + a() + ")"; return pick([two, two, two, () => "(" + a() + ")^" + pick(["2", "3", "4", "0.5", "5"]), () => pick(["sin", "cos", "sqrt", "abs", "floor", "ceil", "round", "sign", "atan", "exp", "log"]) + "(" + a() + ")", () => pick(["min", "max", "hypot"]) + "(" + a() + ", " + a() + ", " + a() + ")", () => "atan2(" + a() + ", " + a() + ")", () => "(" + pick([b, () => "(" + b() + pick([" and ", " or "]) + b() + ")", () => "not " + b()])() + " ? " + a() + " : " + a() + ")", () => "-" + a()])(); };
          let sound = 0, bad = 0; for (let t = 0; t < 5000; t++) { const text = gen(4), p = K.parseExpr(text); if (!p.ok) throw new Error(text + ": " + p.message); const tree = U.small(p.tree, {}), v = { n: 41 }, take = pick(["sum", "least", "most"]), from = pick([-20, 0, 1, 1e6, 2 ** 40]), m = U.build(tree, v, take), s = U.slow(tree, Object.assign({}, v), take); m.go(from, 41); s.go(from, 41); assert(same(m.bad.value, s.bad.value), text); const kernel = K.compileExpr(p.tree); if (s.bad.value === s.bad.value) { bad++; assert(!Number.isFinite(kernel({ k: s.bad.value, n: 41 })), text); continue; } sound++; for (const g of ["s", "c", "at"]) assert(same(m[g].value, s[g].value), g + " of " + text);
            if (!/\^/.test(text)) for (const k of [from, from + 7]) assert(same(U.plain(tree, { k, n: 41 })(), kernel({ k, n: 41 })), "as the engine works it out: " + text); }
          assert(sound > 3500 && bad > 300, sound + " " + bad); for (let t = 0; t < 600; t++) { const p = K.parseExpr(gen(3) + pick([" < ", " >= ", " = "]) + gen(3)); if (!p.ok || p.type !== "bool") continue; const tree = U.small(p.tree, {}), m = U.build(tree, { n: 9 }, "count"), s = U.slow(tree, { n: 9 }, "count"); m.go(-4, 60); s.go(-4, 60); assert(same(m.s.value, s.s.value) && same(m.at.value, s.at.value)); }
          // The remainder, where machines are most often wrong: against the language, for whole numbers up to the end and for what is behind the point.
          const tree = U.small(K.parseExpr("a % b").tree, {}); for (let t = 0; t < 4000; t++) { const a = pick([() => Math.floor(rnd() * 2 ** 53), () => Math.floor(rnd() * 1e5), () => rnd() * 1e6, () => -rnd() * 50, () => 2 ** 53 - 1, () => 0])(), b = pick([() => 1 + Math.floor(rnd() * 1e3), () => 1, () => rnd() * 10, () => -3, () => Math.floor(rnd() * 2 ** 53)])(); const m = U.build(tree, { a, b }, "sum"); m.go(0, 1); assert(same(m.bad.value === 0 ? NaN : m.s.value + 0, a % b + 0), a + " % " + b); }''')

    def test_known_sums_and_the_same_bits_for_every_crew(self):
        node(r'''
          const N = 3e6 + 17, list = U.clean([{ name: "whole", rule: "k", to: N }, { name: "thirds", rule: "k % 3 = 0", to: N, take: "count" }, { name: "wave", rule: "sin(k) / k", to: N }, { name: "low", rule: "(k - 1234567.25)^2", to: N, take: "least" }, { name: "mid", rule: "wave * k", to: "thirds", take: "mean" }, { name: "end", rule: "mid / wave + low", take: "once" }]), q = own(list), prints = [];
          for (const [n, lanes] of [[0, {}], [0, { native: false }], [2, {}], [3, { native: false }], [0, NONE]]) { const { r, w } = await turn(U.CARDS, q, { cards: some2(6, lanes) }, n ? W.crew(ports(U.CARDS, n)) : null), v = i => w.value(U.id(i)); prints.push(r.cards.map(c => c.print + c.ops).join()); assert.strictEqual(v(0).value, N * (N + 1) / 2); assert.deepStrictEqual([v(1).value, v(1).at], [Math.floor(N / 3), 3]); near(v(2).value, (Math.PI - 1) / 2, 1 / N); assert.deepStrictEqual([v(3).value, v(3).at], [0.0625, 1234567]); near(v(4).value / v(2).value, (Math.floor(N / 3) + 1) / 2, 1e-6); near(v(5).value, (Math.floor(N / 3) + 1) / 2 + 0.0625, 1e-5); assert.strictEqual(r.cards.filter(c => c.state !== "off").length, 6); }
          assert.strictEqual(new Set(prints).size, 1); // What rounding loses is kept: ten million tenths are a million.
          const { w } = await turn(U.CARDS, own(U.clean([{ name: "a", rule: "0.1", to: "10000000" }])), { cards: some2(1, {}) }); assert.strictEqual(w.value("own1").value, 1e6);
          for (const x of U.EXAMPLES) { const got = await turn(U.CARDS, own(U.clean(x.cards)), { cards: some2(x.cards.length, {}) }); assert(got.r.cards.slice(0, x.cards.length).every(c => c.state === "done"), x.id); if (x.id === "waste") assert.deepStrictEqual([got.w.value("own2").value, got.w.value("own2").at], [23, 6]); if (x.id === "grid") { let n = 0; for (let k = -25000; k <= 25000; k++) n += 2 * Math.floor(Math.sqrt(625e6 - k * k)) + 1; assert.strictEqual(got.w.value("own2").value, n); } }''')

    def test_only_what_changed_fires(self):
        node(r'''
          const w = W.wheel(U.CARDS), list = U.clean([{ name: "a", rule: "k" }, { name: "b", rule: "a + k" }, { name: "c", rule: "1 / k" }]), go = () => { w.ask(own(list), { cards: some2(list.length, {}) }); const r = w.run(); return r.cards.filter(c => c.fired).map(c => c.id).join(); }; assert.strictEqual(go(), "own1,own2,own3"); assert.strictEqual(go(), ""); list[2].rule = "2 / k"; assert.strictEqual(go(), "own3"); list[0].to = "500"; assert.strictEqual(go(), "own1,own2"); list[0].name = "first"; list[1].rule = "first + k"; assert.strictEqual(go(), "", "another name is no other question"); assert.deepStrictEqual(W.chains(U.CARDS).length, 1);''')

    def test_what_cannot_be_worked_out_is_said(self):
        node(r'''
          const says = (...l) => { const r = U.read(K, U.clean(l)), x = r[r.length - 1].lack; return x ? x.field + ": " + x.message : ""; }; assert.strictEqual(says({ name: "a", rule: "k" }), ""); for (const [c, want] of [[{ name: "2x", rule: "k" }, /^name: A name begins/], [{ name: "k", rule: "1" }, /already means/], [{ name: "phi", rule: "1" }, /already means/], [{ name: "sin", rule: "1" }, /already means/], [{ name: "a", rule: "k +" }, /^rule: .*missing/], [{ name: "a", rule: "x + 1" }, /does not know x/], [{ name: "a", rule: "a + 1" }, /a does not come before/], [{ name: "a", rule: "k > 2" }, /yes or no/], [{ name: "a", rule: "k", take: "count" }, /needs a yes or no/], [{ name: "a", rule: "k", to: "k" }, /^to: /], [{ name: "a", rule: "k", take: "once" }, /has no k/], [{ name: "constructor", rule: "toString" }, /does not know toString/]]) assert(want.test(says(c)), JSON.stringify(c) + " " + says(c)); assert(/above/.test(says({ name: "a", rule: "k" }, { name: "a", rule: "k" })));
          assert.deepStrictEqual(U.clean([{ name: 5, rule: "k", extra: 1 }, null, "x"]), [{ name: "5", rule: "k", from: "1", to: "1000", take: "sum" }]); assert.strictEqual(U.clean(Array(99).fill({})).length, U.SLOTS);
          const why = async (...l) => { const list = U.clean(l), read = U.read(K, list), { r } = await turn(U.CARDS, own(list), { cards: some2(list.length, {}) }), c = r.cards[0]; return [c.state, U.explain(K, read[0], c.why, {}), r.cards[1].state]; };
          assert.deepStrictEqual(await why({ name: "a", rule: "1 / (k - 70000)", to: "2000000" }, { name: "b", rule: "a" }), ["failed", "At k = 70,000: This divides by zero.", "lacks"]); assert(/whole number/.test((await why({ name: "a", rule: "k", to: "2.5" }))[1])); assert(/more than/.test((await why({ name: "a", rule: "k", to: "1e11" }))[1])); assert(/no number from 5 to 1/.test((await why({ name: "a", rule: "k", from: "5", to: "1", take: "least" }))[1])); assert(/larger than/.test((await why({ name: "a", rule: "1e308", to: "9" }))[1])); assert.strictEqual((await why({ name: "a", rule: "k", from: "5", to: "1" }))[0], "done");''')


class EnginePageTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))
    setUp, tearDown = test_news.NewsPageTest.setUp, test_news.NewsPageTest.tearDown

    def rests(self, where=None):
        where = where or self.page
        self.page.wait_for_timeout(400)
        where.wait_for_function("() => { const f = window.FDIP; return f && f.ready && (f.engine || f.body).motor.state().rests; }", timeout=60000)
        self.page.wait_for_timeout(150)

    def test_cards_of_your_own(self):
        page = self.page
        page.goto(self.root + "/engine")
        self.rests()
        self.assertEqual(page.inner_text("#c-1-out"), "3.1415968")
        page.click("#startsGo")
        page.click("#start-waste")
        self.rests()
        self.assertEqual(page.inner_text("#c-1-out"), "23")
        self.assertIn("at k = 6", page.inner_text("#c-1-foot"))
        page.click("#cardNew")
        page.fill("#c-2-name", "both")
        page.fill("#c-2-rule", "left_over * k")
        page.fill("#c-2-to", "100")
        self.rests()
        self.assertEqual(page.inner_text("#c-2-out"), "116,150")
        page.fill("#c-2-rule", "left_over / (k - 3)")
        self.rests()
        self.assertIn("At k = 3: This divides by zero.", page.inner_text("#c-2-foot"))
        page.fill("#c-2-rule", "left_ovr")
        self.rests()
        self.assertIn("does not know left_ovr", page.inner_text("#c-2-foot"))
        self.assertEqual(page.inner_text("#c-1-out"), "23", "the others keep their results")
        page.fill("#c-1-name", "rest")
        page.fill("#c-2-rule", "rest / k")
        page.click("#settings summary")
        page.click("#e-counter")
        self.rests()
        self.assertIn("same result in every bit", page.inner_text("#engineSays"))
        self.assertEqual(page.evaluate("FDIP.engine.motor.state().threads"), 2)
        page.reload()
        self.rests()
        self.assertEqual(page.evaluate("FDIP.getProject().cards.map(c => c.name)"), ["bar", "rest", "both"], "it is still there")
        page.click("#c-2-gone")
        page.click("#startsGo")
        page.click("#start-series")
        page.click("#sayDo")
        self.rests()
        self.assertEqual(page.evaluate("FDIP.getProject().cards.map(c => c.name)"), ["bar", "rest"])
        self.assertEqual(self.errors, [])

    def test_from_the_plus_and_what_is_chosen_holds_in_bodies(self):
        page = self.page
        page.goto(self.root + "/home")
        page.wait_for_selector("#moreGo")
        page.click("#moreGo")
        page.click('[data-tool="card"] .go')
        frame = lambda name: next(f for f in page.frames if f.url.split("?")[0].endswith("/" + name))
        page.wait_for_function("() => [...document.querySelectorAll('iframe')].some(f => f.src.includes('/engine'))")
        page.wait_for_timeout(500)
        engine = frame("engine")
        self.rests(engine)
        for name in ("cores", "native", "chip"):
            self.assertTrue(engine.inner_text("#has-" + name + " b"))
        engine.click("#measure")
        engine.wait_for_function("() => !FDIP.engine.measuring()", timeout=120000)
        times = engine.evaluate("FDIP.engine.times()")
        self.assertEqual(sorted(times), ["balls", "form", "own", "scenery", "wind"])
        for t in times.values():
            self.assertNotIn("odd", t, "every way came to the same result")
            self.assertGreater(t["alone"], 0)
        engine.click("#quickest")
        engine.uncheck("#lane-form-cores")
        kept = page.evaluate("JSON.parse(localStorage.getItem('playced_engine_v1')).lanes")
        self.assertIs(kept["form"]["cores"], False)
        self.assertNotIn("chip", kept["wind"], "the graphics chip is never chosen by time")
        engine.click("#measure")
        page.wait_for_timeout(120)
        engine.click("#measure")
        engine.wait_for_function("() => !FDIP.engine.measuring()", timeout=5000)
        self.assertIn("Stopped", engine.inner_text("#benchSays"))
        page.click('[data-mode="bodies"]')
        page.wait_for_function("() => [...document.querySelectorAll('iframe')].some(f => f.src.includes('/bodies'))")
        page.wait_for_timeout(500)
        bodies = frame("bodies")
        self.rests(bodies)
        used = bodies.evaluate("Object.fromEntries(FDIP.body.motor.state().cards.map(c => [c.id, c.used]))")
        self.assertEqual(used["form"], {}, "what was switched off there is off here")
        bodies.click("#on-wind")
        self.rests(bodies)
        self.assertRegex(bodies.inner_text("#engineSays"), "machine code|helper")
        bodies.click("#toEngine")
        page.wait_for_timeout(400)
        self.assertEqual(page.locator('[data-mode="engine"][aria-pressed="true"]').count(), 1)
        self.assertEqual(self.errors, [])

    def test_on_a_phone(self):
        self.page.set_viewport_size({"width": 390, "height": 780})
        self.page.goto(self.root + "/engine")
        self.rests()
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)
        self.assertEqual(self.errors, [])


class ChipTest(unittest.TestCase):
    """The graphics chip through WebGPU. Without one, the stand-in of the browser shows that the program is right; it says nothing about speed."""
    def test_it_comes_to_the_same_wind(self):
        try:
            from playwright.sync_api import sync_playwright
            pw = sync_playwright().start()
            browser = pw.chromium.launch(args=["--enable-unsafe-webgpu"])
        except Exception as e:
            raise unittest.SkipTest("playwright/chromium unavailable: %s" % e)
        try:
            page = browser.new_page()
            page.route("**/*", lambda r: r.fulfill(content_type="text/html", body="<!DOCTYPE html><title>chip</title>"))
            page.goto("http://localhost/chip")
            page.add_script_tag(content="".join(module(f, m).replace("const ", "var ", 1) for f, m in PARTS))
            got = page.evaluate(r"""async () => {
              const A = PLAYCED_AIR, L = PLAYCED_LANES, has = await L.look(true); if (has.chip.why) return { none: has.chip.why }; const refused = await L.look(false); const B = PLAYCED_SOLID.build({ parts: [PLAYCED_SOLID.cleanPart({ kind: "ball", r: 50 })], wall: 0, open: false });
              const go = async lanes => { const said = {}, it = A.flow(B.f, B.box, 24, null, undefined, { nodes: function* (l) { return l.map(a => A.nodes(B.f, a)); }, solve: function* (l) { const out = []; for (const q of l) out.push(yield* L.solved(A, q, lanes, (l, why) => { said[l] = why || ""; })); return out; } }); let r = it.next(); while (!r.done) r = it.next(r.value && r.value.then ? await r.value : undefined); return { w: r.value, said }; };
              const a = await go({ native: true, chip: false }), b = await go({ native: true, chip: "soft" }); let most = 0, moved = 0; a.w.way.forEach((w, i) => w.forEach((v, k) => v.forEach((x, c) => { const d = Math.abs(x - b.w.way[i][k][c]); most = Math.max(most, d); if (d) moved++; }))); return { most, moved, said: b.said, stand: has.chip.stand, refused: refused.chip.why }; }""")
            if got.get("none"):
                self.skipTest("no graphics chip and no stand-in: " + got["none"])
            self.assertEqual(got["said"], {"chip": "", "native": ""})
            self.assertGreater(got["moved"], 0, "the chip really did it")
            self.assertLess(got["most"], 0.01)
            if got["stand"]:
                self.assertIn("stand-in", got["refused"], "a stand-in is slower than the processor and is not used")
        finally:
            browser.close()
            pw.stop()


if __name__ == "__main__":
    unittest.main()
