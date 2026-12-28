# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Bodies in three dimensions (contracts 50 to 53): against exact volumes and a second, simpler rule of what is inside; the engine that works in any
order with one result; the air against the known answer for a ball; and the page, from a part to a printer file and back."""
import json
import struct
import unittest

from tests import test_news
from tests._kernel_test_util import enter, has_node, run_node_script
from tests.test_shapes import module

KIT = r'''
const S = PLAYCED_SOLID, W = PLAYCED_WHEEL, A = PLAYCED_AIR, C = PLAYCED_SCENE, drain = it => { let r = it.next(); while (!r.done) r = it.next(); return r.value; }, copy = o => JSON.parse(JSON.stringify(o));
let seed = 5; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647, body = (parts, more) => S.clean(Object.assign({ parts }, more)), near = (a, b, e, why) => assert(Math.abs(a - b) <= e, (why || "") + " " + a + " is not " + b);
// What is inside, said a second time without any distances: each part turned back step by step, and its plain definition.
const back = (p, k, v) => { let [x, y, z] = v.map((c, i) => c - p.at[i]); const t = p.turn.map(d => -d * Math.PI / 180); [x, y] = [x * Math.cos(t[2]) - y * Math.sin(t[2]), x * Math.sin(t[2]) + y * Math.cos(t[2])]; [x, z] = [x * Math.cos(t[1]) + z * Math.sin(t[1]), z * Math.cos(t[1]) - x * Math.sin(t[1])]; [y, z] = [y * Math.cos(t[0]) - z * Math.sin(t[0]), y * Math.sin(t[0]) + z * Math.cos(t[0])]; return [x, y, z]; };
const DEF = { box: (p, [x, y, z]) => Math.abs(x) < p.w / 2 && Math.abs(y) < p.d / 2 && Math.abs(z) < p.h / 2, ball: (p, v) => Math.hypot(...v) < p.r, ring: (p, [x, y, z]) => (Math.hypot(x, y) - p.r) ** 2 + z * z < p.thick ** 2 / 4, ramp: (p, [x, y, z]) => Math.abs(x) < p.w / 2 && Math.abs(y) < p.d / 2 && z > -p.h / 2 && z < p.h * x / p.w, cylinder: (p, [x, y, z]) => Math.abs(z) < p.h / 2 && Math.hypot(x, y) < p.r + (p.top - p.r) * (z / p.h + 0.5) };
const holds = (b, v) => b.parts.reduce((yes, p) => { let me = false; for (let k = 0; k < p.many; k++) { let q = v; if (k && p.how === "row") q = v.map((c, i) => c - k * p.step[i]); else if (k) { const a = -k * 2 * Math.PI / p.many; q = [v[0] * Math.cos(a) - v[1] * Math.sin(a), v[0] * Math.sin(a) + v[1] * Math.cos(a), v[2]]; } me = me || DEF[p.kind](p, back(p, k, q)); } return p.op === "add" ? yes || me : p.op === "cut" ? yes && !me : yes && me; }, false);
const some = n => body(Array.from({ length: n }, (_, i) => { const kind = Object.keys(DEF)[Math.floor(rnd() * 5)], r = () => 8 + rnd() * 30; return { kind, op: i && rnd() < 0.35 ? "cut" : i && rnd() < 0.1 ? "only" : "add", at: [rnd() * 40 - 20, rnd() * 40 - 20, rnd() * 40 - 20], turn: [rnd() * 360, rnd() * 360, rnd() * 360], w: r(), d: r(), h: r(), r: r(), top: rnd() < 0.3 ? 0 : r(), thick: 4 + rnd() * 6, many: rnd() < 0.3 ? 2 + Math.floor(rnd() * 4) : 1, how: rnd() < 0.5 ? "row" : "round", step: [rnd() * 20, rnd() * 20, 0] }; }));
const lines = m => { const e = new Map(); for (let q = 0; q < m.who.length; q++) for (let i = 0; i < 4; i++) { const k = m.faces[4 * q + i] + ">" + m.faces[4 * q + (i + 1) % 4]; e.set(k, (e.get(k) || 0) + 1); } return [...e].filter(([k, n]) => e.get(k.split(">").reverse().join(">")) !== n).length; };
const ask = (b, on, more) => Object.assign(copy(C.START), { body: b }, more), cards = (degree, ids) => Object.fromEntries(C.CARDS.map(c => [c.id, { on: !ids || ids.includes(c.id), degree: Math.min(degree, c.degrees.length) }]));
'''
PARTS = [("fdip_wheel.js", "WHEEL"), ("fdip_steps.js", "STEPS"), ("fdip_solid.js", "SOLID"), ("fdip_air.js", "AIR"), ("fdip_lanes.js", "LANES"), ("fdip_scene.js", "SCENE")]


def node(body, payload=None):
    return run_node_script("".join(module(f, m) for f, m in PARTS) + KIT + "(async () => {" + body + "})().catch(e => { console.error(e); process.exit(1); });", payload)


@unittest.skipUnless(has_node(), "Node.js not installed")
class SolidTest(unittest.TestCase):
    def test_volumes_that_are_known(self):
        node(r'''
          const pi = Math.PI, box = { kind: "box", w: 60, d: 40, h: 20 }, list = [[[box], 48000], [[{ kind: "ball", r: 25 }], 4 / 3 * pi * 25 ** 3], [[{ kind: "cylinder", r: 20, top: 0, h: 50 }], pi * 400 * 50 / 3], [[{ kind: "cylinder", r: 20, top: 10, h: 30 }], pi * 30 / 3 * 700], [[{ kind: "ring", r: 25, thick: 10 }], 2 * pi * pi * 625], [[{ kind: "ramp", w: 60, d: 40, h: 30 }], 36000],
            [[Object.assign({ turn: [30, 40, 50] }, box)], 48000], [[{ kind: "box", w: 60, d: 60, h: 20 }, { kind: "cylinder", r: 10, top: 10, h: 40, op: "cut" }], 72000 - 2000 * pi], [[{ kind: "box", w: 60, d: 60, h: 60 }], 91000, { wall: 5 }], [[{ kind: "box", w: 60, d: 60, h: 60 }], 216000 - 137500, { wall: 5, open: true }],
            [[{ kind: "drawn", corners: [[0, 0], [10, 0], [10, 10], [5, 4], [0, 10]], w: 50, h: 10 }], 17500], [[{ kind: "turned", corners: [[-20, -10], [20, -10], [20, 10], [-20, 10]], w: 40 }], 8000 * pi], [[{ kind: "ball", r: 8, at: [30, 0, 0], many: 6 }], 8 * pi * 512]];
          for (const [parts, v, more] of list) { const b = body(parts, more), m = drain(S.surface(b, 64)), f = S.facts(m), B = S.build(b); near(f.volume / v, 1, 0.012, parts[0].kind); near(S.volumeOf(more ? B.f : B.room, B.box, 72) / v, 1, 0.012, parts[0].kind + ", counted"); assert.strictEqual(lines(m), 0, "closed all around"); }
          const six = S.facts(drain(S.surface(body([{ kind: "ball", r: 8, at: [30, 0, 0], many: 6 }]), 64))), hollow = S.facts(drain(S.surface(body([{ kind: "box", w: 60, d: 60, h: 60 }], { wall: 5 }), 40))); assert.deepStrictEqual([six.pieces, six.hollows, hollow.pieces, hollow.hollows], [6, 0, 1, 1]);''')

    def test_any_body_is_what_its_parts_say(self):
        """Hundreds of chance bodies: inside and outside agree with the plain definition, no place claims to be deeper than it is, and the surface is closed."""
        node(r'''
          let seen = 0; for (let t = 0; t < 220; t++) { const b = some(1 + Math.floor(rnd() * 5)), B = S.build(b); if (B.empty) continue;
            for (let i = 0; i < 250; i++) { const v = B.box.min.map((c, k) => c - 5 + rnd() * (B.box.size[k] + 10)), d = B.f(...v); if (Math.abs(d) < 1e-6) continue; const inn = holds(b, v); assert.strictEqual(d < 0, inn, JSON.stringify([b.parts, v, d])); if (inn) { seen++; for (let j = 0; j < 6; j++) { const u = [rnd() - 0.5, rnd() - 0.5, rnd() - 0.5], l = Math.hypot(...u), r = -d * 0.999 * rnd(); assert(holds(b, v.map((c, k) => c + u[k] / l * r)), "a ball as deep as the rule says lies inside"); } } }
            if (t % 8 === 0) { const m = drain(S.surface(b, 24)); assert.strictEqual(lines(m), 0); for (let i = 0; i < m.points.length; i += 3 * 17) near(B.f(m.points[i], m.points[i + 1], m.points[i + 2]), 0, 1.8 * m.h, "the skin lies on the surface"); } }
          assert(seen > 3000, String(seen));
          // Melted seams and walls keep that promise too: from place to place the distance never changes by more than the way between them.
          for (let t = 0; t < 60; t++) { const b = some(4); b.parts.forEach(p => { p.melt = rnd() * 12; }); b.wall = rnd() < 0.5 ? 2 + rnd() * 4 : 0; b.open = rnd() < 0.5; const B = S.build(b); if (B.empty) continue; for (let i = 0; i < 200; i++) { const v = B.box.min.map((c, k) => c + rnd() * B.box.size[k]), w = v.map(c => c + (rnd() - 0.5) * 6), way = Math.hypot(...v.map((c, k) => c - w[k])); for (const f of [B.f, B.room]) assert(Math.abs(f(...v) - f(...w)) <= way * (1 + 1e-9) + 1e-9); } }''')

    def test_whatever_arrives_is_cleaned(self):
        node(r'''
          const full = C.BODIES[0].body; assert.deepStrictEqual(S.clean(copy(full)), full); for (const bad of [null, 1, {}, { parts: "x" }, { parts: [{ kind: "constructor" }] }, { parts: [{ kind: "drawn" }] }, { parts: [{ kind: "drawn", corners: [[0, 0], [1, 1], [2, 2]] }] }, { parts: [{ kind: "drawn", corners: [[0, 0], [1, NaN], [2, 0]] }] }, { parts: Array(3).fill({ kind: "ball", many: 200 }) }]) assert.strictEqual(S.clean(bad), null, JSON.stringify(bad));
          const odd = S.clean({ name: "x".repeat(200), wall: -1, extra: 1, parts: [{ kind: "box", w: -3, d: Infinity, h: "9", op: "x", color: "url(x)", at: [1, "2"], many: 2.5, more: 1 }] }); assert.deepStrictEqual([odd.name.length, odd.wall, odd.parts[0].w, odd.parts[0].d, odd.parts[0].h, odd.parts[0].op, odd.parts[0].color, odd.parts[0].at, odd.parts[0].many], [60, 0, 60, 40, 40, "add", "unit", [1, 0, 0], 1]); assert(!("extra" in odd) && !("more" in odd.parts[0]));
          for (const b of C.BODIES) { const f = S.facts(drain(S.surface(b.body, 64))), notes = C.notes({ body: b.body, facts: f, size: String, degree: 3 }).map(n => n.id); assert.deepStrictEqual(notes, b.id === "ball" ? ["floats", "wobbles"] : [], b.id + " is as it should be: " + notes); }
          const says = (parts, more) => C.notes({ body: body(parts, more), facts: S.facts(drain(S.surface(body(parts, more), 64))), size: String, degree: 3 }).map(n => n.id); assert.deepStrictEqual(says([{ kind: "box", w: 20, d: 20, h: 20, at: [0, 0, 5] }]), ["sunk"]); assert.deepStrictEqual(says([{ kind: "box", w: 20, d: 20, h: 20, at: [0, 0, 10] }, { kind: "box", w: 20, d: 20, h: 20, at: [50, 0, 10] }]), ["pieces"]); assert.deepStrictEqual(says([{ kind: "box", w: 10, d: 10, h: 40, at: [0, 0, 20] }, { kind: "box", w: 80, d: 10, h: 10, at: [40, 0, 45] }]), ["tips"]); assert(says([{ kind: "box", w: 100, d: 100, h: 100, at: [0, 0, 50] }], { wall: 1 }).includes("thin"));''')

    def test_balls_inside_and_the_engine_checks_them(self):
        node(r'''
          S.register(K); const run = async (b, q, tries) => { const B = S.build(b), v = drain(S.fill(B.room, B.box, Object.assign({ gap: 0, many: 0, tries: tries || 24 }, q))), out = await K.runPipeline(Object.assign(S.request(b, Object.assign({ gap: 0 }, q), v.places), { background: true })).result; return { v, bp: out.blueprint }; };
          for (let t = 0; t < 14; t++) { const b = some(3), q = { r: 1.5 + rnd() * 2, gap: rnd() < 0.5 ? rnd() : 0 }; if (S.build(b).empty) continue; const { v, bp } = await run(b, q, 8), at = bp.finalUnits.map(u => u.coords); assert.strictEqual(at.length, v.places.length, "the engine took every place"); assert.strictEqual(K.checkLayout(bp).ok, true);
            at.forEach((p, i) => { for (let j = 0; j < i; j++) assert(Math.hypot(...p.map((c, k) => c - at[j][k])) >= 2 * q.r + q.gap - 1e-9); for (let k = 0; k < 8; k++) { const u = [rnd() - 0.5, rnd() - 0.5, rnd() - 0.5], l = Math.hypot(...u); assert(holds(b, p.map((c, m) => c + u[m] / l * q.r * 0.9999)), "all of it lies inside"); } }); }
          // Five by five by five always fit into a box ten balls wide, half as wide each; and neat layers hold more.
          const cube = body([{ kind: "box", w: 100, d: 100, h: 100 }]); assert((await run(cube, { r: 10 })).v.places.length >= 125); const many = await run(cube, { r: 5 }, 48); assert(many.v.places.length >= 1000 && many.v.places.length * 4 / 3 * Math.PI * 125 / 1e6 < Math.PI / Math.sqrt(18)); assert.strictEqual((await run(cube, { r: 10, many: 7 })).v.places.length, 7); assert.strictEqual((await run(cube, { r: 51 })).v.places.length, 0);
          // Places that are wrong are refused, whoever names them.
          const wrong = await K.runPipeline(Object.assign(S.request(cube, { r: 10, gap: 0 }, [[0, 0, 0], [5, 0, 0], [45, 0, 0], [30, 0, 0]]), { background: true })).result; assert.deepStrictEqual(wrong.blueprint.finalUnits.map(u => u.coords[0]), [0, 30]);
          const text = K.exportBlueprint(many.bp), got = K.importBlueprint(text); assert(got.ok && got.blueprint.winner.container.kind === "body"); assert.strictEqual(K.checkLayout(got.blueprint).ok, true); const moved = JSON.parse(text); moved.finalUnits[1].coords = moved.finalUnits[2].coords; assert.notStrictEqual(K.checkLayout(moved).ok, true);''')

    def test_files_and_the_shadow_from_above(self):
        node(r'''
          const m = drain(S.surface(C.BODIES[0].body, 36)), v = new DataView(S.stl(m)), n = v.getUint32(80, true); assert.strictEqual(n, 2 * m.who.length); assert.strictEqual(v.byteLength, 84 + 50 * n); let sum = 0; for (let i = 0; i < n; i++) { const p = Array.from({ length: 12 }, (_, k) => v.getFloat32(84 + 50 * i + 4 * k, true)), [a, b, c] = [p.slice(3, 6), p.slice(6, 9), p.slice(9, 12)]; sum += (a[0] * (b[1] * c[2] - b[2] * c[1]) + a[1] * (b[2] * c[0] - b[0] * c[2]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6; } near(sum / S.facts(m).volume, 1, 1e-5, "the file holds the same volume, with every face outward");
          for (const b of C.BODIES) for (const most of [12, 60]) { const m2 = drain(S.surface(b.body, 36)), o = S.footprint(m2, most); assert(o.length <= most); for (let i = 0; i < m2.points.length; i += 3) o.forEach((a, j) => { const c = o[(j + 1) % o.length]; assert((c[0] - a[0]) * (m2.points[i + 1] - a[1]) - (c[1] - a[1]) * (m2.points[i] - a[0]) > -1e-3 * Math.hypot(c[0] - a[0], c[1] - a[1]), b.id + ": nothing sticks out"); }); }''')


@unittest.skipUnless(has_node(), "Node.js not installed")
class WheelTest(unittest.TestCase):
    def test_orders(self):
        node(r'''
          for (const p of W.PATTERNS) for (const n of p.only || Array.from({ length: W.MOST }, (_, i) => i + 1)) assert.deepStrictEqual(p.of(n).slice().sort((a, b) => a - b), Array.from({ length: n }, (_, i) => i), p.id + " " + n);
          const said = (id, n) => W.PATTERNS.find(p => p.id === id).of(n).map(i => i + 1).join("-"); assert.deepStrictEqual([said("four", 4), said("four", 6), said("ends", 6), said("skip", 5)], ["1-3-4-2", "1-5-3-6-2-4", "1-6-2-5-3-4", "1-3-5-2-4"]); assert.deepStrictEqual(W.readOrder("1-3-4-2", 4), [0, 2, 3, 1]); for (const t of ["1-3-3-2", "1-2-3", "0-1-2-3", "", "1-2-3-5"]) assert.strictEqual(W.readOrder(t, 4), null, t);
          assert.deepStrictEqual(W.chains(C.CARDS), [["form", "facts"], ["scenery", "wind", "lines", "falling"], ["balls"]]); const a = W.print({ x: 1, y: new Float32Array([1, 2, 3]) }); assert.strictEqual(a, W.print({ y: new Float32Array([1, 2, 3]), x: 1 })); assert.notStrictEqual(a, W.print({ x: 1, y: new Float32Array([1, 2, 3.0000002]) }));''')

    def test_the_order_never_changes_a_result(self):
        node(r'''
          const q = ask(C.BODIES[1].body); q.scenery.feel = true; const go = how => { const w = W.wheel(C.CARDS); w.ask(q, Object.assign({ cards: cards(1) }, how)); const r = w.run(); assert(r.rests && r.cards.every(c => c.state === "done"), JSON.stringify(r)); return r.cards.map(c => c.print).join(); }, first = go({});
          for (let t = 0; t < 14; t++) { const n = 1 + t % 12, mix = W.by(n, () => rnd()); assert.strictEqual(go({ cylinders: n, order: mix, stroke: [2500, 20000, 1e9][t % 3] }), first, mix.join()); }''')

    def test_only_what_the_question_touches_fires(self):
        node(r'''
          const w = W.wheel(C.CARDS), q = ask(C.BODIES[0].body), fired = () => { const r = w.run(); return r.cards.filter(c => c.fired).map(c => c.id).join(); }; w.ask(q, { cards: cards(1) }); assert.strictEqual(fired(), "form,facts,scenery,wind,lines,falling,balls"); w.ask(q, {}); assert.strictEqual(fired(), "", "nothing changed"); const was = w.value("wind");
          q.wind.to = 50; w.ask(q, {}); assert.strictEqual(fired(), "lines,falling"); assert.strictEqual(w.value("wind"), was, "the air for every direction is there already"); q.balls.r = 4; w.ask(q, {}); assert.strictEqual(fired(), "balls"); q.body = Object.assign(copy(q.body), { name: "Another name" }); w.ask(q, {}); assert.strictEqual(fired(), "", "a name changes no shape");
          w.ask(q, { cards: Object.assign(cards(1), { form: { on: true, degree: 2 } }) }); assert.strictEqual(fired(), "form,facts"); q.scenery.feel = true; w.ask(q, {}); assert.strictEqual(fired(), "wind,lines,falling"); w.ask(q, { cards: cards(1, ["form", "facts", "lines"]) }); w.run(); const c = w.report().cards.find(x => x.id === "lines"); assert.deepStrictEqual([c.state, c.why], ["lacks", "wind"]); assert.strictEqual(w.value("wind"), null);''')

    def test_a_card_that_fails_stops_nobody_else(self):
        node(r'''
          const list = [{ id: "a", degrees: [1], reads: q => q.a, run: function* (j) { yield 5; if (j.input < 0) throw new Error("no"); return j.input * 2; } }, { id: "b", needs: ["a"], degrees: [1], run: function* (j) { yield 1; return j.a + 1; } }, { id: "c", degrees: [1, 2], reads: q => q.c, run: function* (j) { for (let i = 0; i < 50; i++) yield 10; return j.input + j.degree; } }], w = W.wheel(list);
          w.ask({ a: -1, c: 3 }, { cards: { c: { degree: 2 } } }); let r = w.run(); assert.deepStrictEqual(r.cards.map(c => c.state), ["failed", "lacks", "done"]); assert.strictEqual(r.cards[0].why, "no"); assert.strictEqual(w.value("c"), 5); w.ask({ a: 4, c: 3 }, {}); r = w.run(); assert.deepStrictEqual([w.value("b"), r.cards[2].fired], [9, 0], "it recovers, and the third did not work twice");
          // The whole engine without threads: wheels beside each other, one after another, and with a counter wheel that has to agree.
          for (const how of [{ wheels: 3 }, { wheels: 1, drive: "series" }, { wheels: 4, drive: "series", counter: true }, { wheels: 2, counter: true, pace: 1 }]) { const e = await new Promise((done, no) => { const m = W.engine({ cards: list, onChange: s => { if (s.rests) done(m); } }); m.ask({ a: 1, c: 1 }, Object.assign({ stroke: 40 }, how)); setTimeout(() => no(new Error("never rests " + JSON.stringify(how))), 8000).unref(); }), s = e.state(); assert.deepStrictEqual([e.value("b"), e.value("c"), s.threads], [3, 2, 0]); assert.deepStrictEqual(s.check, how.counter ? { same: true, odd: [] } : null); assert.strictEqual(e.record().cards.length, 3); e.stop(); }
          // Two questions in a hurry, over threads whose answers take a while: the result that was already on its way is the answer to the second one too, and is not lost.
          global.URL = { createObjectURL: () => "x", revokeObjectURL: () => {} }; global.Blob = class {}; global.Worker = class { constructor() { this.serve = null; } postMessage(m) { setTimeout(() => { if (m.mine) this.serve = W.serve(list.filter(c => m.mine.includes(c.id)), x => setTimeout(() => this.onmessage({ data: x }), 25)); else this.serve(JSON.parse(JSON.stringify(m))); }, 1); } terminate() {} };
          for (const wait of [5, 15, 40]) { const m = await new Promise((done, no) => { let asked = 0; const e = W.engine({ cards: list, code: "x", onChange: s => { if (s.rests && asked === 2) done(e); } }), go = () => { asked++; e.ask({ a: wait, c: 1 }, { wheels: 2, stroke: 1e6 }); }; go(); setTimeout(go, wait); setTimeout(() => no(new Error("never rests")), 8000).unref(); }); assert.deepStrictEqual([m.value("b"), m.value("c"), m.state().threads], [2 * wait + 1, 2, 2]); m.stop(); } delete global.Worker;
          let n = 0; const loose = [{ id: "x", degrees: [1], run: function* () { yield 1; return n++; } }], s = await new Promise(done => { const m = W.engine({ cards: loose, onChange: s => { if (s.rests) done(s); } }); m.ask({}, { wheels: 1, counter: true }); }); assert.deepStrictEqual(s.check, { same: false, odd: ["x"] }, "a result that depends on when it was made is caught");''')


@unittest.skipUnless(has_node(), "Node.js not installed")
class AirTest(unittest.TestCase):
    def test_the_air_around_a_ball(self):
        """The known answer for ideal air: beside a ball of radius R the wind U becomes U (1 + R^3 / 2 r^3) - 3 R^3 / 2 r^3 (U.n) n, so 1.5 U at its side, and nothing where it meets it."""
        node(r'''
          const b = S.build(body([{ kind: "ball", r: 50 }])); let last = 1; for (const n of [32, 48, 72]) { const w = drain(A.flow(b.f, b.box, n, null)), v = [0, 0, 0], to = 30, d = [Math.cos(Math.PI / 6), Math.sin(Math.PI / 6), 0], read = A.reader(w, to); let sum = 0, c = 0; for (let i = 0; i < 1500; i++) { const z = 1 - 2 * (i + 0.5) / 1500, a = i * 2.399963, q = Math.sqrt(1 - z * z), m = [q * Math.cos(a), q * Math.sin(a), z], far = 1.1 + (i % 5) * 0.2, k = 1 / far ** 3, u = m[0] * d[0] + m[1] * d[1]; read(...m.map(x => 50 * far * x), v); sum += v.reduce((s, x, j) => s + (x - d[j] * (1 + k / 2) + 1.5 * k * u * m[j]) ** 2, 0); c++; } const e = Math.sqrt(sum / c); assert(e < last && e < 0.045, n + " cells: off by " + e); last = e;
            const side = [0, 0, 1], front = d.map(x => -x), p = A.press(w, to, Float32Array.from([...side, ...front].map(x => 50 * x)), Float32Array.from([...side, ...front])); near(p[1], 1, 0.05, "stopped in front"); if (n === 72) near(Math.sqrt(1 - p[0]), 1.5, 0.06, "faster at the side"); }''')

    def test_no_air_is_lost_whatever_stands_there(self):
        """Trees at the edge of the room once left the sums without an answer: the air ran 3,000 times as fast as the wind."""
        node(r'''
          for (const b of C.BODIES) for (const kind of ["trees", "blocks", "stones"]) { const parts = C.scenery(b.body, { kind, seed: 2 }, 60), B = C.together({ body: b.body, feel: true }, { parts }), w = drain(A.flow(B.f, B.box, 32, 0, 1e-6)); let most = 0; for (const way of w.way) for (const a of way) for (const x of a) most = Math.max(most, Math.abs(x)); assert(most < 12, b.id + " " + kind + ": " + most);
            const go = drain(A.streaks(w, B.f, B.box, 40, 60)); assert(go.fastest < 4 && go.at.length > 400, b.id + " " + kind + ": " + go.fastest); for (let i = 0; i < go.at.length; i += 4) assert(B.f(go.at[i], go.at[i + 1], go.at[i + 2]) >= 0, "no line runs through a body"); }
          // Without a body the wind stays as it is.
          const w = drain(A.flow(() => 1e6, { min: [0, 0, 0], max: [10, 10, 10], size: [10, 10, 10] }, 32, 0)), v = A.reader(w, 90)(5, 5, 5, [0, 0, 0]); near(v[0], 0, 1e-6); near(v[1], 1, 1e-6); assert.strictEqual(A.open4(1, 1, 1, 1), 1); assert.strictEqual(A.open4(1, 1, -1, -1), 0.5); near(A.open4(1, -1, -1, -1), 0.125, 1e-12);''')

    def test_things_that_fall(self):
        node(r'''
          const box = { min: [-50, -50, 0], max: [50, 50, 100], size: [100, 100, 100] }, ask2 = { many: 60, wind: 3, degrees: 90, fall: 2, bounce: 0.2, size: 0.008 }, g = drain(A.falling(null, () => 1e6, box, ask2, C.chance(1))), F = A.FRAMES, dt = g.time / (F - 1), p = (i, t) => Array.from(g.at.subarray(3 * (i * F + t), 3 * (i * F + t) + 3)); assert.strictEqual(g.met, 0); for (let i = 0; i < 60; i++) { const a = p(i, 0), b = p(i, 40), v = b.map((x, k) => (x - a[k]) / 40 / dt); near(v[2], -2000, 0.5, "as fast as asked"); near(v[1], 3000, 0.5, "and with the wind"); near(v[0], 0, 0.5); }
          // On a cube: as many as its share of the ground says, and none ends up inside.
          const c = S.build(body([{ kind: "box", w: 100, d: 100, h: 100, at: [0, 0, 50] }])), h = drain(A.falling(null, c.f, c.box, Object.assign({}, ask2, { many: 3000, wind: 0 }), C.chance(4))), share = (100 / 210) ** 2; near(h.met / 3000, share, 4 * Math.sqrt(share * (1 - share) / 3000) + 0.01); for (let i = 0; i < h.at.length; i += 3) assert(c.f(h.at[i], h.at[i + 1], h.at[i + 2]) > -1e-3 && h.at[i + 2] > -1e-3); assert.strictEqual(h.hits.length, 4 * h.met);''')


class BodiesPageTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))
    setUp, tearDown = test_news.NewsPageTest.setUp, test_news.NewsPageTest.tearDown
    RESTS = "() => { const w = document.querySelector('[data-pane=studio] iframe:not(.asleep)'), f = (w ? w.contentWindow : window).FDIP; return f && f.ready && f.body.motor.state().rests; }"

    def rests(self):
        self.page.wait_for_timeout(200)
        self.page.wait_for_function(self.RESTS, timeout=60000)
        self.page.wait_for_timeout(250)

    def start(self, name="nothing"):
        self.page.goto(self.root + "/bodies")
        self.rests()
        self.page.click("#startsGo")
        self.page.click("#start-" + name)
        self.rests()

    def test_from_a_part_to_a_printer_file(self):
        page = self.page
        self.start()
        self.assertIn("Nothing to measure", page.inner_text("#measures"))
        page.click("#add-box")
        for key, value in (("w", 100), ("d", 60), ("h", 20)):
            page.fill("#p-" + key, str(value))
        page.click("#p-stand")
        page.click("#add-cylinder")
        page.select_option("#p-op", "cut")
        for key, value in (("r", 10), ("top", 10), ("h", 60)):
            page.fill("#p-" + key, str(value))
        page.click("#p-mid")
        page.fill("#p-at-z", "10")
        page.press("#p-at-z", "Tab")
        self.rests()
        self.assertIn("113.7 cm", page.inner_text("#measures"), "120 cubic centimetres less the hole")
        self.assertEqual(page.locator("#tips div").count(), 0)
        with page.expect_download() as saved:
            page.click("#saveStl")
        data = saved.value.path().read_bytes()
        count = struct.unpack("<I", data[80:84])[0]
        self.assertEqual(len(data), 84 + 50 * count)
        top = max(struct.unpack("<12f", data[84 + 50 * i:132 + 50 * i])[5] for i in range(count))
        self.assertAlmostEqual(top, 20, delta=0.1)
        # A hint nobody asked for, with a way to mend it; and steps back.
        page.click("#part-0")
        page.fill("#p-at-z", "30")
        page.press("#p-at-z", "Tab")
        self.rests()
        self.assertIn("hangs 20 mm above the floor", page.inner_text("#tips"))
        page.click("#fix-floats")
        self.rests()
        self.assertEqual(page.locator("#tips div").count(), 0)
        page.click("#undo")
        self.rests()
        self.assertIn("above the floor", page.inner_text("#tips"))
        page.click("#undo")
        self.rests()
        self.assertEqual(page.evaluate("FDIP.getProject().body.parts.map(p => p.at[2])"), [10, 10])
        page.reload()
        self.rests()
        self.assertEqual(page.evaluate("FDIP.getProject().body.parts.length"), 2, "it is still there")
        self.assertEqual(self.errors, [])

    def test_hands_on_the_picture(self):
        page = self.page
        self.start()
        page.click("#add-box")
        self.rests()
        page.click("#seeAbove")
        page.wait_for_timeout(200)
        box = page.locator("#over").bounding_box()
        mid = (box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        spot = lambda: page.evaluate("FDIP.getProject().body.parts[0].at")
        before = spot()
        page.mouse.move(mid[0] + 8, mid[1] + 8)
        page.mouse.down()
        page.mouse.move(mid[0] + 60, mid[1] + 8, steps=5)
        page.mouse.up()
        self.rests()
        after = spot()
        self.assertGreater(after[0], before[0] + 1, "dragged to the right")
        self.assertAlmostEqual(after[1], before[1], delta=1.01)
        self.assertEqual(after[2], before[2], "along the floor")
        turned = page.evaluate("FDIP.body.see.turn")
        page.mouse.move(box["x"] + 30, box["y"] + 60)
        page.mouse.down()
        page.mouse.move(box["x"] + 130, box["y"] + 60, steps=4)
        page.mouse.up()
        self.assertNotEqual(page.evaluate("FDIP.body.see.turn"), turned, "beside the body it turns the view")
        page.focus("#over")
        page.keyboard.press("ArrowRight")
        self.assertAlmostEqual(spot()[0], after[0] + 1, places=6)
        page.keyboard.press("Control+z")
        self.assertAlmostEqual(spot()[0], after[0], places=6)
        page.keyboard.press("Control+d")
        self.assertEqual(page.locator("#parts li").count(), 2)
        page.focus("#over")
        page.keyboard.press("Delete")
        self.assertEqual(page.locator("#parts li").count(), 1)
        self.assertEqual(self.errors, [])

    def test_layers_and_the_engine(self):
        page = self.page
        self.start("ball")
        page.click("#degree-form-2")
        page.click("#on-wind")
        self.assertTrue(page.is_checked("#on-lines"), "wind comes with its lines")
        page.click("#on-falling")
        page.click("#e-counter")
        self.rests()
        self.assertIn("same result in every bit", page.inner_text("#engineSays"))
        self.assertIn("threads", json.dumps(page.evaluate("FDIP.body.motor.state()")))
        self.assertEqual(page.evaluate("FDIP.body.motor.state().threads"), 4, "three wheels and the counter wheel, each in a thread of its own")
        prints = page.evaluate("FDIP.body.motor.record().cards.map(c => c.print)")
        page.evaluate("() => { const s = document.getElementById('wind-to'); s.value = 90; s.dispatchEvent(new Event('input')); s.dispatchEvent(new Event('change')); }")
        self.rests()
        self.assertEqual(page.inner_text("#state-wind"), "kept", "the wind for every direction is there already")
        self.assertIn("steps", page.inner_text("#state-lines"))
        page.evaluate("() => { const s = document.getElementById('wind-to'); s.value = 0; s.dispatchEvent(new Event('input')); s.dispatchEvent(new Event('change')); }")
        page.select_option("#e-cylinders", "6")
        page.select_option("#e-pattern", "own")
        page.fill("#e-own", "1-5-3-6-2-4")
        page.select_option("#e-wheels", "1")
        page.select_option("#e-drive", "series")
        self.rests()
        self.assertIn("1-5-3-6-2-4", page.inner_text("#engineSays"))
        self.assertEqual(page.evaluate("FDIP.body.motor.record().cards.map(c => c.print).sort()"), sorted(prints), "another order, other wheels, the same result")
        page.fill("#e-own", "1-5-3")
        page.wait_for_timeout(300)
        self.assertIn("Name every cylinder", page.inner_text("#engineSays"))
        page.fill("#e-own", "(k * phi) % 1")
        self.rests()
        self.assertIn("5-2-4-1-6-3", page.inner_text("#engineSays"))
        self.assertRegex(page.inner_text("#says-lines"), r"1\.[45]\d times as fast")
        shot = "document.getElementById('scene').toDataURL().length"
        self.assertGreater(page.evaluate("() => { FDIP.body.redraw(); return new Promise(r => requestAnimationFrame(() => r(" + shot + "))); }"), 5000)
        self.assertEqual(self.errors, [])

    def test_balls_in_a_container_of_your_own_and_a_file(self):
        page = self.page
        self.start("vase")
        page.click("#on-balls")
        page.fill("#ball-r", "9")
        page.press("#ball-r", "Tab")
        self.rests()
        page.wait_for_function("document.getElementById('says-balls').textContent.includes('Checked by the engine')", timeout=30000)
        many = int(page.inner_text("#says-balls").split()[0])
        self.assertGreater(many, 40)
        with page.expect_download() as run:
            page.click("#saveRun")
        text = run.value.path().read_bytes()
        with page.expect_download() as places:
            page.click("#savePlaces")
        self.assertEqual(len(places.value.path().read_text(encoding="utf-8").strip().split("\n")), many + 1)
        with page.expect_download() as kept:
            page.click("#saveBody")
        project = kept.value.path().read_bytes()
        self.start()
        page.set_input_files("#bodyFile", files=[{"name": "run.json", "mimeType": "application/json", "buffer": text}])
        page.wait_for_function("document.getElementById('say').textContent.includes('as in the file')", timeout=30000)
        self.assertIn(str(many) + " balls", page.inner_text("#say"))
        page.set_input_files("#bodyFile", files=[{"name": "b.json", "mimeType": "application/json", "buffer": project}])
        page.wait_for_function("document.getElementById('bodyName').value === 'Vase to fill'")
        for bad in (b"{}", b"x", json.dumps({"kind": "playced.project", "schemaVersion": 1, "side": "bodies", "question": {"body": {"parts": [{"kind": "x"}]}}}).encode()):
            page.set_input_files("#bodyFile", files=[{"name": "b.json", "mimeType": "application/json", "buffer": bad}])
            page.wait_for_function("document.getElementById('say').textContent.includes('This is no body')")
            page.evaluate("document.getElementById('say').textContent = ''")
        # The main screen says where such a run belongs.
        page.goto(self.root + "/")
        page.wait_for_function("() => fetchAndLoadPlugins.done")
        page.evaluate("text => openRunFile(new File([text], 'body.json'))", text.decode())
        page.wait_for_function("document.body.innerText.includes('Open it in Bodies')")
        self.assertEqual(self.errors, [])

    def test_outlines_and_the_way_from_shapes_to_the_packing_box(self):
        page = self.page
        page.goto(self.root + "/home")
        enter(page, "shapes")
        room = page.frame_locator('[data-pane="studio"] iframe:not(.asleep)')
        room.locator("#boardTool-formula").wait_for(timeout=30000)
        room.locator("#boardKind-unit").click()
        room.locator("#boardTool-formula").click()
        room.locator("#boardRule-gear").click()
        page.wait_for_timeout(200)
        room.locator("#boardUse").click()
        room.locator("#name-unit").fill("Cog")
        room.locator("#high").fill("12")
        room.locator("#body-unit").click()
        page.wait_for_function("() => { const f = document.querySelector('[data-pane=studio] iframe:not(.asleep)'); return f && f.contentWindow.FDIP && f.contentWindow.FDIP.getProject && f.contentWindow.FDIP.getProject().body && f.contentWindow.FDIP.getProject().body.parts.some(p => p.name === 'Cog' && p.h === 12); }", timeout=30000)
        room.locator("#startsGo").click()
        room.locator("#start-nothing").click()
        room.locator("#add-outline").click()
        room.locator("#outlineRule").fill("cos(a)")
        self.assertIn("At 90 degrees", room.locator("#outlineLack").inner_text())
        room.locator("#outline-clover").click()
        room.locator("#outlineTurned").click()
        self.rests()
        room.locator("#toBox").click()
        placer = "[...document.querySelectorAll('[data-pane=placer] iframe')].find(f => !f.classList.contains('asleep'))"
        page.wait_for_function("() => { const f = " + placer + "; return f && f.contentWindow.FDIP && f.contentWindow.FDIP.getProject && f.contentWindow.FDIP.getProject().items && f.contentWindow.FDIP.getProject().items.some(t => t.name === 'Body' && t.shape === 'drawn' && t.high > 0); }", timeout=30000)
        self.assertEqual(self.errors, [])

    def test_without_threads_and_without_a_graphics_chip(self):
        """The backup ways: the wheels turn in the page, and a canvas draws. The result is the same."""
        page = self.page
        page.add_init_script("window.Worker = undefined;")
        page.goto(self.root + "/bodies?plain")
        self.rests()
        page.click("#on-wind")
        self.rests()
        plain = page.evaluate("[FDIP.body.motor.state().threads, FDIP.body.motor.record().cards.map(c => c.print).join()]")
        ink = page.evaluate("() => { const c = document.getElementById('scene'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, s = new Set(); for (let i = 0; i < d.length; i += 404) s.add(d[i] + ',' + d[i + 1] + ',' + d[i + 2]); return s.size; }")
        self.assertGreater(ink, 30)
        other = self.context.browser.new_context(viewport={"width": 390, "height": 800})
        phone = other.new_page()
        phone.goto(self.root + "/bodies")
        phone.wait_for_function(self.RESTS, timeout=60000)
        self.assertLessEqual(phone.evaluate("document.documentElement.scrollWidth"), 390)
        phone.click("#tab-layers")
        self.assertFalse(phone.is_visible("#parts"))
        phone.click("#on-wind")
        phone.wait_for_timeout(300)
        phone.wait_for_function(self.RESTS, timeout=60000)
        threads = phone.evaluate("[FDIP.body.motor.state().threads, FDIP.body.motor.record().cards.map(c => c.print).join()]")
        other.close()
        self.assertEqual((plain[0], threads[0] > 0), (0, True))
        self.assertEqual(plain[1], threads[1])
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
