// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// What a computer can do besides counting one number after another: machine code with the vector unit of the processor, the graphics chip, and
// more cores. Which card can use which is said in the card. Contract 56.
// The rule: hardware decides how fast something is done and never quietly what comes out. Machine code and helpers give the same bits as the plain
// way. The graphics chip rounds differently, so it only proposes: the processor checks what it says and brings it to the same exactness.
// Used by: core/fdip_scene.js, core/fdip_sums.js, faces/engine.html, faces/bodies.html.

// ==== LANES BEGIN ====
const PLAYCED_LANES = (() => {
  "use strict";
  const LANES = [
    { id: "cores", name: "Helpers", says: "Other cores do pieces of it at the same time", good: "Work that falls apart into pieces which need nothing from each other", same: true },
    { id: "native", name: "Machine code", says: "Its inner loop runs as WebAssembly, on the vector unit where that helps", good: "Long loops of the same few sums", same: true },
    { id: "chip", name: "Graphics chip", says: "Thousands of cells at once. It rounds differently, so the processor checks it and finishes it", good: "The same sums for hundreds of thousands of cells that stay on the chip", same: false }
  ];

  // --- Machine code for the air. The bytes are tools/wat/air.wat; a test compares what comes out with the plain way.
  const AIR = "AGFzbQEAAAABKwZgAABgAAF8YAJ7ewBgCX9/f39/f39/fwBgB399f39/f38AYAV/fX9/fwADCAcAAQECAwQFBQMBAAEGQAN7Af0MAAAAAAAAAAAAAAAAAAAAAAt7Af0MAAAAAAAAAAAAAAAAAAAAAAt7Af0MAAAAAAAAAAAAAAAAAAAAAAsHNQcGbWVtb3J5AgAFY2xlYXIAAANzdW0AAQRtb3N0AAIFdGltZXMABARzdGVwAAUEdHVybgAGCpgFBz4A/QwAAAAAAAAAAAAAAAAAAAAAJAD9DAAAAAAAAAAAAAAAAAAAAAAkAf0MAAAAAAAAAAAAAAAAAAAAACQCCxkAIwD9IQAjAP0hAaAjAf0hACMB/SEBoKALGgAjAv0fACMC/R8BlyMC/R8CIwL9HwOXl7sLTgAjACAA/V8gAf1f/fIB/fABJAAjASAAIAD9DQgJCgsMDQ4PCAkKCwwNDg/9XyABIAH9DQgJCgsMDQ4PCAkKCwwNDg/9X/3yAf3wASQBC/YBAgN/AXsDQCAFIAlqIQogBCAJav0ABAAgCv0ABAD95gEhDCABIAlqIQsgDCALQQRr/QAEACAKQQRr/QAEAP3mAf3lASEMIAwgC/0ABAAgCv0ABAT95gH95QEhDCACIAlqIQsgDCALIAdr/QAEACAKIAdr/QAEAP3mAf3lASEMIAwgC/0ABAAgCiAHav0ABAD95gH95QEhDCADIAlqIQsgDCALIAhr/QAEACAKIAhr/QAEAP3mAf3lASEMIAwgC/0ABAAgCiAIav0ABAD95gH95QEhDCAGIAlqIAz9CwQAIAr9AAQAIAwQAyAJQRBqIgkgAEkNAAsLjwECAX8DeyAB/RMhCANAIAIgB2ogAiAHav0ABAAgCCAEIAdq/QAEAP3mAf3kAf0LBAAgAyAHav0ABAAgCCAFIAdq/QAEAP3mAf3lASEJIAMgB2ogCf0LBAAgCSAGIAdq/QAEAP3mASEKIwIgCf3gAf3pASAK/eAB/ekBJAIgCSAKEAMgB0EQaiIHIABJDQALC0oCAX8BeyAB/RMhBgNAIAMgBWogAiAFav0ABAAgBCAFav0ABAD95gEgBiADIAVq/QAEAP3mAf3kAf0LBAAgBUEQaiIFIABJDQALCw==";
  let code = null, tried = false;
  function machine() { if (tried) return code; tried = true; try { const text = atob(AIR), b = Uint8Array.from(text, c => c.charCodeAt(0)); code = new WebAssembly.Instance(new WebAssembly.Module(b)).exports; } catch (e) { code = null; } return code; }
  const native = () => !!machine();
  // `solve` of core/fdip_air.js on the vector unit: the same steps in the same order, so the same bits. air: PLAYCED_AIR.
  function* solve(air, q) {
    const m = machine(); if (!m) return yield* air.solve(q); const { n, X, L, E, F, G, D, p, tol } = q, M = n + 2 * L, a = air.begin(q), H = L + 3 & ~3, { first } = a, need = 64 + 9 * (4 * M + 16);
    if (m.memory.buffer.byteLength < need) m.memory.grow(Math.ceil((need - m.memory.buffer.byteLength) / 65536)); let at = 64; const buffer = m.memory.buffer, [e, f, g, d, P, R, S, Q, I] = [E, F, G, D, p, a.r, a.s, a.w, a.I].map(v => { const o = at; new Float32Array(buffer, o, M).set(v); at += 4 * M + 15 & ~15; return o + 4 * L; });
    let rz = a.rz, turns = 0, by = null, left = a.left; yield n;
    for (; turns < 2000 && left >= tol * first && rz > 0; turns++) {
      const turn = (from, to) => { if (to > from) m.turn(4 * (to - from), by, R + 4 * from, S + 4 * from, I + 4 * from); }; m.clear(); if (by !== null) turn(0, Math.min(n, H));
      for (let c = 0; c < n; c += H) { const o = 4 * c; if (by !== null) turn(Math.min(n, c + H), Math.min(n, c + 2 * H)); m.times(4 * (Math.min(n, c + H) - c), e + o, f + o, g + o, d + o, S + o, Q + o, 4 * X, 4 * L); } const sq = m.sum(); if (!(sq > 0)) break;
      m.clear(); m.step(4 * n, rz / sq, P, R, S, Q, I); left = m.most(); const next = m.sum(); yield n; by = Math.fround(next / rz); rz = next;
    } p.set(new Float32Array(m.memory.buffer, P - 4 * L, M)); return { p, turns };
  }

  // --- The graphics chip, through WebGPU. The same way of solving, in 32 bits, with everything kept on the chip; only one small word comes back now and then.
  // A cell is worked on together with 255 others, their sums are gathered in three steps, and the chip itself decides how far to go in each turn.
  const GROUP = 256, ROUND = 24, WGSL = `
    struct Ask { n: u32, X: u32, L: u32, groups: u32, second: u32, goal: f32, a: u32, b: u32 }
    struct Word { rz: f32, go: f32, by: f32, left: f32, turns: f32, done: f32 }
    @group(0) @binding(0) var<uniform> q: Ask;
    @group(0) @binding(1) var<storage, read> open: array<vec4f>;
    @group(0) @binding(2) var<storage, read_write> p: array<f32>;
    @group(0) @binding(3) var<storage, read_write> r: array<f32>;
    @group(0) @binding(4) var<storage, read_write> s: array<f32>;
    @group(0) @binding(5) var<storage, read_write> w: array<f32>;
    @group(0) @binding(6) var<storage, read_write> part: array<vec2f>;
    @group(0) @binding(7) var<storage, read_write> word: Word;
    var<workgroup> mine: array<vec2f, 256>;
    fn gather(k: u32) -> vec2f { var h = 128u; loop { if (h == 0u) { break; } workgroupBarrier(); if (k < h) { let o = mine[k + h]; mine[k] = vec2f(mine[k].x + o.x, max(mine[k].y, o.y)); } h = h / 2u; } return mine[0]; }
    fn share(c: u32) -> f32 { let d = open[c].w; return select(0.0, 1.0 / d, d > 1e-6); }
    @compute @workgroup_size(256) fn times(@builtin(global_invocation_id) g: vec3u, @builtin(local_invocation_index) k: u32, @builtin(workgroup_id) at: vec3u) {
      var v = 0.0; if (g.x < q.n && word.done == 0.0) { let c = g.x + q.L; let o = open[c];
        v = o.w * s[c] - open[c - 1u].x * s[c - 1u] - o.x * s[c + 1u] - open[c - q.X].y * s[c - q.X] - o.y * s[c + q.X] - open[c - q.L].z * s[c - q.L] - o.z * s[c + q.L]; w[c] = v; v = v * s[c]; }
      mine[k] = vec2f(v, 0.0); let sum = gather(k); if (k == 0u) { part[at.x] = sum; } }
    @compute @workgroup_size(256) fn step(@builtin(global_invocation_id) g: vec3u, @builtin(local_invocation_index) k: u32, @builtin(workgroup_id) at: vec3u) {
      var v = vec2f(0.0); if (g.x < q.n && word.done == 0.0) { let c = g.x + q.L; p[c] = p[c] + word.go * s[c]; let e = r[c] - word.go * w[c]; let z = e * share(c); r[c] = e; v = vec2f(e * z, max(abs(e), abs(z))); }
      mine[k] = v; let sum = gather(k); if (k == 0u) { part[at.x] = sum; } }
    @compute @workgroup_size(256) fn turn(@builtin(global_invocation_id) g: vec3u) { if (g.x < q.n && word.done == 0.0) { let c = g.x + q.L; s[c] = r[c] * share(c) + word.by * s[c]; } }
    @compute @workgroup_size(256) fn fold(@builtin(global_invocation_id) g: vec3u, @builtin(local_invocation_index) k: u32, @builtin(workgroup_id) at: vec3u) { mine[k] = select(vec2f(0.0), part[g.x], g.x < q.groups); let sum = gather(k); if (k == 0u) { part[q.groups + at.x] = sum; } }
    @compute @workgroup_size(256) fn along(@builtin(local_invocation_index) k: u32) { mine[k] = select(vec2f(0.0), part[q.groups + k], k < q.second); let sum = gather(k); if (k == 0u && word.done == 0.0) { if (sum.x > 0.0) { word.go = word.rz / sum.x; } else { word.done = 2.0; } } }
    @compute @workgroup_size(256) fn after(@builtin(local_invocation_index) k: u32) { mine[k] = select(vec2f(0.0), part[q.groups + k], k < q.second); let sum = gather(k); if (k == 0u && word.done == 0.0) { word.by = sum.x / word.rz; word.rz = sum.x; word.left = sum.y; word.turns = word.turns + 1.0; if (sum.y < q.goal || !(sum.x > 0.0)) { word.done = 1.0; } } }`;
  const STEPS = ["times", "step", "turn", "fold", "along", "after"]; let chip = null;
  // Opens the chip once in each thread. soft: also take a stand-in that only pretends to be one, for tests. Gives { device, ... } or { why }.
  async function open(soft) {
    const refuse = c => c.stand && !soft ? { why: "The browser only has a stand-in here, which is slower than the processor", name: c.name, stand: true } : c; if (chip) return refuse(chip); const gpu = typeof navigator === "object" && navigator.gpu; if (!gpu) return { why: "This browser gives no way to use it" }; const adapter = await gpu.requestAdapter({ powerPreference: "high-performance" }); if (!adapter) return { why: "The browser finds none it can use" };
    const info = adapter.info || {}, name = [info.vendor, info.architecture, info.description].filter(Boolean).join(" ") || "Graphics chip", stand = !!(info.isFallbackAdapter || adapter.isFallbackAdapter) || /swiftshader|llvmpipe/i.test(name); if (stand && !soft) return refuse({ name, stand });
    const most = Math.min(adapter.limits.maxStorageBufferBindingSize, adapter.limits.maxBufferSize), device = await adapter.requestDevice({ requiredLimits: { maxStorageBufferBindingSize: most, maxBufferSize: most } }), mod = device.createShaderModule({ code: WGSL }), layout = device.createBindGroupLayout({ entries: ["uniform", "read-only-storage", ...Array(6).fill("storage")].map((type, binding) => ({ binding, visibility: 4, buffer: { type } })) }), lay = device.createPipelineLayout({ bindGroupLayouts: [layout] }), run = {};
    for (const n of STEPS) run[n] = await device.createComputePipelineAsync({ layout: lay, compute: { module: mod, entryPoint: n } }); const me = chip = { device, layout, run, name, stand, most }; device.lost.then(() => { if (chip === me) chip = null; }); return me;
  }
  // What the chip says to q, as { turns }, with its answer put into q.p; or { why }.
  async function ask(q, a, soft) {
    let c = null; const made = []; try {
      c = await open(soft); if (c.why) return { why: c.why }; const { device: d, run } = c, { n, X, L, E, F, G, D, p, tol } = q, M = n + 2 * L, groups = Math.ceil(n / GROUP), second = Math.ceil(groups / GROUP); if (16 * M > c.most || groups > 65535 || second > GROUP) return { why: "It is too much for the memory of the chip" };
      d.pushErrorScope("out-of-memory"); d.pushErrorScope("validation"); const buffer = (size, usage, data) => { const b = d.createBuffer({ size, usage: usage | 8 }); made.push(b); if (data) d.queue.writeBuffer(b, 0, data); return b; }, four = new Float32Array(4 * M); for (let i = 0; i < M; i++) { four[4 * i] = E[i]; four[4 * i + 1] = F[i]; four[4 * i + 2] = G[i]; four[4 * i + 3] = D[i]; }
      const ask = new ArrayBuffer(32); new Uint32Array(ask).set([n, X, L, groups, second]); new Float32Array(ask)[5] = 0.8 * tol * a.first; const all = [buffer(32, 64, ask), buffer(16 * M, 128, four), buffer(4 * M, 128 | 4, p), buffer(4 * M, 128, a.r), buffer(4 * M, 128, a.s), buffer(4 * M, 128), buffer(8 * (groups + second), 128), buffer(24, 128 | 4, new Float32Array([a.rz, 0, 0, a.left, 0, 0]))], bound = d.createBindGroup({ layout: c.layout, entries: all.map((b, binding) => ({ binding, resource: { buffer: b } })) }), out = d.createBuffer({ size: Math.max(24, 4 * M), usage: 1 | 8 }); made.push(out);
      const read = async (from, size) => { const e = d.createCommandEncoder(); e.copyBufferToBuffer(from, 0, out, 0, size); d.queue.submit([e.finish()]); await out.mapAsync(1, 0, size); const v = new Float32Array(out.getMappedRange(0, size).slice(0)); out.unmap(); return v; }; let word = null, turns = 0;
      while (turns < 2000) { const e = d.createCommandEncoder(), g = e.beginComputePass(); g.setBindGroup(0, bound); const go = (name, k) => { g.setPipeline(run[name]); g.dispatchWorkgroups(k); }; for (let i = 0; i < ROUND; i++) { go("times", groups); go("fold", second); go("along", 1); go("step", groups); go("fold", second); go("after", 1); go("turn", groups); } g.end(); d.queue.submit([e.finish()]); turns += ROUND; word = await read(all[7], 24); if (word[5] || !(word[0] > 0)) break; }
      const v = await read(all[2], 4 * M), bad = await d.popErrorScope() || await d.popErrorScope(); if (bad) { chip = null; return { why: "The chip refused: " + bad.message.slice(0, 160) }; } if (!v.every(Number.isFinite)) return { why: "The chip gave no sound answer" }; p.set(v); return { turns: word[4] };
    } catch (e) { chip = null; return { why: "The chip stopped: " + String(e && e.message || e).slice(0, 160) }; } finally { made.forEach(b => b.destroy()); }
  }
  // Puts the lanes together: the chip proposes, and the processor goes on from there until it is as exact as it has to be. note(lane, why): what was used.
  // solve() counts along how far off it is, and after a very wrong start that count is wrong too. So behind the chip it is worked out afresh from the
  // answer itself; when it does not hold even after going on, all is done again without the chip. propose: who proposes, for tests.
  function* solved(air, q, lanes, note, propose) {
    const fast = lanes.native && native(), run = x => fast ? solve(air, x) : air.solve(x); if (lanes.native) note("native", fast ? "" : "This browser runs no such code"); if (!lanes.chip) return yield* run(q);
    const begun = q.p.slice(), got = yield (propose || ask)(q, air.begin(q), lanes.chip === "soft"); if (!got.turns) { note("chip", got.why || "It gave no answer"); q.p.set(begun); return yield* run(q); } yield q.n * got.turns;
    const holds = p => { const a = air.begin(Object.assign({}, q, { p })); return a.left <= q.tol * a.first; }; let r = null; for (let i = 0; i < 2; i++) { r = yield* run(r ? Object.assign({}, q, { p: r.p }) : q); yield q.n; if (holds(r.p)) { note("chip", ""); return { p: r.p, turns: r.turns, chip: got.turns }; } }
    note("chip", "What it said did not hold, so it was done again without it"); q.p.set(begun); return yield* run(q);
  }
  // What this computer has, for people to read. soft as in open().
  async function look(soft) {
    const nav = typeof navigator === "object" ? navigator : {}, out = { cores: nav.hardwareConcurrency || 0, memory: nav.deviceMemory || 0, native: native(), chip: { name: "", why: "" } }; try { const c = await open(soft); out.chip = { name: c.name || "", why: c.why || "", stand: !!c.stand }; } catch (e) { out.chip.why = "The browser did not open it"; } return out;
  }
  return { LANES, native, solve, solved, look, bytes: AIR };
})();
// ==== LANES END ====
