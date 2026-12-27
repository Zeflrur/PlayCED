// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// The cards that make up a scene around a body: its surface, what it measures, the scenery, the wind, lines in it, things that fall, and balls inside.
// Each says what it needs and has degrees from a quick look to the finest. A degree is chosen by a person, written down with the result, and
// never changed because a computer is slow. Contract 52. Also the ready-made bodies to start from.
// Uses: core/fdip_wheel.js, core/fdip_solid.js, core/fdip_air.js, core/fdip_lanes.js. Used by: faces/bodies.html, faces/engine.html.

// ==== SCENE BEGIN ====
const PLAYCED_SCENE = (() => {
  "use strict";
  const S = PLAYCED_SOLID, A = PLAYCED_AIR, L = PLAYCED_LANES, GOLDEN = Math.PI * (3 - Math.sqrt(5)), names = (...v) => v.map(name => ({ name }));
  // The question, with everything at its start. body: section 50. Lengths in millimetres, speeds in metres per second.
  const START = { body: null, wind: { speed: 5, to: 0, ground: true }, falling: { speed: 3, bounce: 0.15, seed: 1 }, scenery: { kind: "trees", feel: false, seed: 1 }, balls: { r: 5, gap: 0, many: 0 } };
  const chance = seed => { let a = seed >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };      // mulberry32, as in the engine
  const shape = body => ({ parts: body.parts, wall: body.wall, open: body.open }), solid = b => S.build(Object.assign({ kind: "playced.body", schemaVersion: 1, name: "" }, b));

  // --- Scenery: parts like any other, spread around the body like the seeds of a sunflower, as large as the body asks for.
  function scenery(body, ask, many) {
    const box = solid(body).box; if (!box) return []; const rnd = chance(ask.seed * 7919 + 17), T = Math.max(...box.size), mid = [0, 1].map(k => (box.min[k] + box.max[k]) / 2), inner = Math.hypot(box.size[0], box.size[1]) / 2 + 0.22 * T, turn = rnd() * 7, out = [];
    for (let i = 0; i < many; i++) {
      const r = inner + 0.95 * T * Math.sqrt((i + 0.5) / many), a = turn + i * GOLDEN, x = mid[0] + r * Math.cos(a), y = mid[1] + r * Math.sin(a), s = T * (0.24 + 0.22 * rnd());
      if (ask.kind === "blocks") { const w = s * (0.35 + 0.3 * rnd()), h = s * (0.5 + 1.1 * rnd()); out.push({ kind: "box", w, d: w * (0.7 + 0.6 * rnd()), h, round: w * 0.04, at: [x, y, h / 2], turn: [0, 0, 90 * rnd()], color: "grid" }); }
      else if (ask.kind === "stones") { const w = s * (0.3 + 0.4 * rnd()); out.push({ kind: "box", w, d: w * (0.6 + 0.5 * rnd()), h: w * 0.6, round: w * 0.28, at: [x, y, w * 0.24], turn: [12 * rnd(), 12 * rnd(), 360 * rnd()], color: "grid" }); }
      else { out.push({ kind: "cylinder", r: s * 0.045, top: s * 0.035, h: s * 0.4, at: [x, y, s * 0.2], color: "rows" }, { kind: "cylinder", r: s * 0.24, top: 0, h: s * 0.8, at: [x, y, s * 0.72], color: "unit" }); }
    }
    return out.map(p => S.cleanPart(p));
  }
  // The body, and what stands around it when the wind is to feel that too.
  function together(input, around) { const own = solid(input.body); if (!around || !around.parts.length || !input.feel || own.empty) return own; const rest = S.build({ parts: around.parts, wall: 0, open: false }); return { box: own.box, f: (x, y, z) => { const a = own.f(x, y, z); return a <= 0 ? a : Math.min(a, rest.f(x, y, z)); } }; }
  const feels = q => ({ body: shape(q.body), feel: q.scenery.feel });

  // The pieces that these cards are made of, for whoever does them: helpers or the wheel itself. rule: the body they ask, as plain data; a thread builds it once.
  const built = new Map(), rule = r => { const k = JSON.stringify(r); let b = built.get(k); if (!b) { if (built.size > 6) built.clear(); b = r.parts ? S.build(r) : together(r.input, r.around); built.set(k, b); } return b; }, piece = f => function* (a) { const r = f(rule(a.rule), a); yield r.work; return r; };
  const SKIN = { sample: piece((B, a) => S.sample(B.f, a)), cross: piece((B, a) => S.cross(B.f, a)), dress: piece((B, a) => S.dress(B, a)) }, FILL = { stack: function* (a) { return yield* S.stack(rule(a.rule).room, a); }, deep: piece((B, a) => S.deep(B.room, a)) }, FLOW = { nodes: piece((B, a) => A.nodes(B.f, a)), solve: (q, lanes, note) => L.solved(A, q, lanes, note) };
  const asks = (j, r) => (name, l) => j.ask(name, l.map(a => Object.assign({ rule: r }, a)));
  // How far two winds are apart, as a share of the wind: what the check allows the graphics chip.
  const apart = (a, b) => { let most = 0; a.way.forEach((w, i) => w.forEach((v, k) => { const u = b.way[i][k]; for (let c = 0; c < v.length; c++) { const d = Math.abs(v[c] - u[c]); if (!(d <= most)) most = d; } })); return most; };

  const CELLS = [20, 36, 64, 100, 150], AIR = [32, 48, 72, 104], LINES = [40, 90, 180, 320], THINGS = [120, 300, 700, 1500], AROUND = [6, 14, 30, 60], TRIES = [8, 48, 192, 600];
  // How much a body asks for at one place, and what the cards may cost at most (contract 59).
  const weight = body => 2 + (body && body.parts || []).reduce((n, p) => n + (p.many || 1) * (p.corners ? p.corners.length : 3), 0), stands = got => got.scenery && got.scenery.parts ? weight(got.scenery) : 0, felt = (q, got) => weight(q.body) + (q.feel ? stands(got) : 0);
  function ballCost(q, degree) {
    const B = solid(q.body), { r, gap } = q.ask, w = weight(q.body); if (B.empty || !B.box) return 0; const s = B.box.size.map(v => v - 2 * r), d = 2 * r + gap; if (s.some(v => v < 0)) return 0; const places = 1.42 * s.reduce((n, v) => n * (v / d + 4), 1);
    let in8 = 0; for (let i = 0; i < 512; i++) if (B.room(...[i & 7, i >> 3 & 7, i >> 6].map((k, c) => B.box.min[c] + (k + 0.5) / 8 * B.box.size[c])) <= -r) in8++; return w * (512 + 250000 + places * (places * in8 / 512 > 3 * S.BALLS ? 1 : TRIES[degree - 1]));      // with far more room than it may give back, the first try ends it
  }
  const CARDS = [
    { id: "form", name: "Surface", says: "The body as a skin of small faces", needs: [], degrees: names("Rough", "Quick", "Good", "Fine", "Finest"), usual: 3, always: true, lanes: ["cores"], works: SKIN, cost: (q, d) => weight(q) * CELLS[d - 1] ** 3, reads: q => shape(q.body), run: function* (j) { return yield* S.surface(j.input, CELLS[j.degree - 1], asks(j, j.input)); } },
    { id: "facts", name: "Measures", says: "Volume, weight, pieces, and whether it stands", needs: ["form"], degrees: names("Whole"), usual: 1, always: true, run: function* (j) { yield j.form.who.length; return S.facts(j.form); } },
    { id: "scenery", name: "Scenery", says: "Things around it, spread by the sunflower rule", needs: [], degrees: names("A few", "Some", "Many", "A forest"), usual: 2, lanes: ["cores"], works: SKIN, reads: q => ({ body: shape(q.body), ask: { kind: q.scenery.kind, seed: q.scenery.seed } }), run: function* (j) { const parts = scenery(j.input.body, j.input.ask, AROUND[j.degree - 1]); if (!parts.length) return { parts, form: null }; const all = { parts, wall: 0, open: false }; return { parts, form: yield* S.surface(all, [70, 90, 110, 130][j.degree - 1], asks(j, all)) }; } },
    { id: "wind", name: "Wind", says: "Ideal air around it, for every direction at once", needs: [], maybe: ["scenery"], degrees: names("Rough", "Quick", "Good", "Fine"), usual: 2, act: A.ACTS.wind, lanes: ["cores", "native", "chip"], works: FLOW, near: apart, allow: 0.02, cost: (q, d, got) => (felt(q, got) + 300) * AIR[d - 1] ** 3, reads: q => Object.assign(feels(q), { ground: q.wind.ground }), run: function* (j) { const r = { input: { body: j.input.body, feel: j.input.feel }, around: j.input.feel && j.scenery ? { parts: j.scenery.parts } : null }, B = rule(r); return B.empty || !B.box ? null : yield* A.flow(B.f, B.box, AIR[j.degree - 1], j.input.ground ? Math.min(0, B.box.min[2]) : null, undefined, { nodes: l => j.ask("nodes", l.map(a => Object.assign({ rule: r }, a))), solve: l => j.ask("solve", l) }); } },
    { id: "lines", name: "Lines in the wind", says: "The ways the air takes", needs: ["wind"], maybe: ["scenery"], degrees: names("A few", "Some", "Many", "Dense"), usual: 2, cost: (q, d, got) => 400 * LINES[d - 1] * felt(q, got), reads: q => Object.assign(feels(q), { to: q.wind.to }), run: function* (j) { if (!j.wind) return null; const B = together(j.input, j.scenery); return yield* A.streaks(j.wind, B.f, B.box, j.input.to, LINES[j.degree - 1]); } },
    { id: "falling", name: "Things that fall", says: "Snow, rain or sand that meets it and bounces off", needs: [], maybe: ["wind", "scenery"], degrees: names("A few", "Some", "Many", "A storm"), usual: 2, act: A.ACTS.falling, cost: (q, d, got) => 300 * THINGS[d - 1] * felt(q, got), reads: q => Object.assign(feels(q), { to: q.wind.to, wind: q.wind.speed, ask: q.falling }), run: function* (j) { const B = together(j.input, j.scenery), q = j.input; return !B.box ? null : yield* A.falling(j.wind || null, B.f, B.box, { many: THINGS[j.degree - 1], wind: j.wind === undefined ? 0 : q.wind, degrees: q.to, fall: q.ask.speed, bounce: q.ask.bounce, size: 0.007 }, chance(q.ask.seed)); } },
    { id: "balls", name: "Balls inside", says: "How many fit into it", needs: [], degrees: names("Quick", "Good", "Thorough", "Long search"), usual: 2, lanes: ["cores"], works: FILL, cost: ballCost, reads: q => ({ body: shape(q.body), ask: q.balls }), run: function* (j) { const B = solid(j.input.body); return B.empty ? null : yield* S.fill(B.room, B.box, Object.assign({}, j.input.ask, { tries: TRIES[j.degree - 1] }), asks(j, j.input.body)); } },
  ];

  // --- What nobody asked for but somebody would want to know. Each is { text, fix? }, the most pressing first. size(v) and percent(v) write numbers.
  function notes({ body, facts, state, size, degree }) {
    const out = [], T = facts ? Math.max(...facts.size) : 0; if (!facts) return out;
    const thin = body.wall > 0 && body.wall < 1.6 * facts.fine, sure = !thin && facts.fine < 0.03 * T, slack = Math.max(1e-3 * T, 0.4 * facts.fine), last = degree === undefined || degree >= CELLS.length;      // a rough surface says little about small things
    if (thin) out.push({ id: "thin", text: "Its walls are thinner than this degree of the surface can show.", fix: last ? undefined : "finer" });
    if (sure && facts.pieces > 1) out.push({ id: "pieces", text: "It is " + facts.pieces + " separate pieces. A printer would make them loose." });
    if (sure && facts.hollows) out.push({ id: "closed", text: body.wall > 0 && !body.open ? "It is closed all around. Nothing gets in or out." : "There is a hollow inside that nothing reaches." });
    if (facts.min[2] < -slack) out.push({ id: "sunk", text: "It goes " + size(-facts.min[2]) + " into the floor.", fix: "stand" }); else if (facts.min[2] > slack) out.push({ id: "floats", text: "It hangs " + size(facts.min[2]) + " above the floor.", fix: "stand" });
    if (sure && facts.lean < 0) out.push({ id: "tips", text: "It would tip over: the middle of its weight is not above its foot." }); else if (sure && facts.lean < 0.075 * T) out.push({ id: "wobbles", text: "It stands on very little. A touch tips it over." });
    if (state && state.rests && state.work > 6e7) { const most = state.cards.reduce((a, c) => c.ops > a.ops ? c : a), card = CARDS.find(c => c.id === most.id); if (most.ops > 0.6 * state.work && most.degree > 1) out.push({ id: "heavy", text: "\"" + card.name + "\" did " + Math.round(100 * most.ops / state.work) + "% of all work this time. One degree lower is much quicker.", fix: "lower", card: most.id }); }
    return out;
  }

  // --- Bodies to start from.
  const ring = (n, f) => Array.from({ length: n }, (_, i) => { const a = 2 * Math.PI * i / n, r = f(a); return [r * Math.cos(a), r * Math.sin(a)]; }), half = Array.from({ length: 41 }, (_, i) => { const t = i / 40; return [15 + 13 * Math.sin(Math.PI * Math.min(1, t * 1.18)) ** 1.2 - 3 * t + 5 * Math.max(0, t - 0.86) / 0.14, 80 * t - 40]; }), vase = half.concat(half.slice().reverse().map(p => [-p[0], p[1]]));
  const BODIES = [
    { id: "mug", name: "Mug", says: "A handle melted on, then the inside cut out", body: { parts: [{ name: "Cup", kind: "cylinder", r: 40, top: 40, h: 95, at: [0, 0, 47.5] }, { name: "Handle", kind: "ring", r: 26, thick: 11, at: [44, 0, 48], turn: [90, 0, 0], melt: 6 }, { name: "Inside", kind: "cylinder", r: 35, top: 36, h: 95, at: [0, 0, 53.5], op: "cut", color: "best" }] } },
    { id: "car", name: "Small car", says: "Round corners in the wind", body: { parts: [{ name: "Hull", kind: "box", w: 170, d: 72, h: 30, round: 12, at: [0, 0, 29] }, { name: "Cabin", kind: "box", w: 86, d: 62, h: 34, round: 14, at: [-8, 0, 54], melt: 16, color: "best" }, { name: "Front wheels", kind: "cylinder", r: 16, top: 16, h: 12, at: [52, -33, 16], turn: [90, 0, 0], many: 2, how: "row", step: [0, 66, 0], color: "grid" }, { name: "Back wheels", kind: "cylinder", r: 16, top: 16, h: 12, at: [-54, -33, 16], turn: [90, 0, 0], many: 2, how: "row", step: [0, 66, 0], color: "grid" }] } },
    { id: "house", name: "House", says: "A roof, a door, windows in a row", body: { parts: [{ name: "Walls", kind: "box", w: 120, d: 80, h: 60, at: [0, 0, 30] }, { name: "Roof, front", kind: "ramp", w: 46, d: 132, h: 40, at: [0, -23, 80], turn: [0, 0, 90], color: "rows" }, { name: "Roof, back", kind: "ramp", w: 46, d: 132, h: 40, at: [0, 23, 80], turn: [0, 0, 270], color: "rows" }, { name: "Chimney", kind: "box", w: 14, d: 14, h: 40, at: [34, 16, 95], color: "grid" }, { name: "Door", kind: "box", w: 18, d: 12, h: 34, at: [0, -40, 17], op: "cut", color: "filler" }, { name: "Windows", kind: "box", w: 16, d: 8, h: 16, at: [-42, -40, 34], op: "cut", many: 2, how: "row", step: [84, 0, 0], color: "best" }] } },
    { id: "rocket", name: "Rocket", says: "Three fins, set around the middle by one part", body: { parts: [{ name: "Tube", kind: "cylinder", r: 18, top: 18, h: 110, at: [0, 0, 75] }, { name: "Nose", kind: "cylinder", r: 18, top: 0, h: 46, at: [0, 0, 153], color: "keep" }, { name: "Fins", kind: "ramp", w: 34, d: 4, h: 50, at: [30, 0, 25], turn: [0, 0, 180], many: 3, color: "keep" }, { name: "Nozzle", kind: "cylinder", r: 10, top: 14, h: 22, at: [0, 0, 12], color: "grid" }, { name: "Opening", kind: "cylinder", r: 8, top: 4, h: 18, at: [0, 0, 6], op: "cut", color: "mark" }] } },
    { id: "vase", name: "Vase to fill", says: "A container of your own: walls, open at the top", body: { wall: 5, open: true, parts: [{ name: "Vase", kind: "turned", corners: vase, w: 104, at: [0, 0, 80], color: "best" }] } },
    { id: "gear", name: "Gear", says: "An outline with a height, and holes in a circle", body: { parts: [{ name: "Teeth", kind: "drawn", corners: ring(192, a => 1 + 0.09 * Math.tanh(3 * Math.sin(16 * a))), w: 110, h: 18, at: [0, 0, 9] }, { name: "Hub", kind: "cylinder", r: 18, top: 16, h: 24, at: [0, 0, 16], melt: 4, color: "best" }, { name: "Shaft", kind: "cylinder", r: 9, top: 9, h: 40, at: [0, 0, 14], op: "cut", color: "mark" }, { name: "Holes", kind: "cylinder", r: 8, top: 8, h: 30, at: [32, 0, 9], op: "cut", many: 6, color: "mark" }] } },
    { id: "ball", name: "Ball in the wind", says: "The case with a known answer: 1.5 times as fast at its side", body: { parts: [{ name: "Ball", kind: "ball", r: 40, at: [0, 0, 100] }] } },
  ].map(b => Object.assign(b, { body: S.clean(Object.assign({ name: b.name }, b.body)) })); BODIES.filter(b => b.id === "vase").forEach(({ body: { parts: [p] } }) => { p.at[2] = S.KINDS.turned.half(p)[2]; });
  return { START, CARDS, BODIES, weight, notes, scenery, together, chance, THINGS };
})();
// ==== SCENE END ====
