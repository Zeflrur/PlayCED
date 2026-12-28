// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Draws faces, balls and moving lines in three dimensions, with the graphics chip (WebGL 2) or, without one, plainly on a canvas. It knows
// nothing of what they mean. A view turns places in the room into places on the screen and back. Contract 53.
// Used by: faces/bodies.html, and any page of your own.

// ==== STAGE BEGIN ====
const PLAYCED_STAGE = (() => {
  "use strict";
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], WIDE = 0.62;      // how wide the eye is open, in radians, over the shorter side
  // cam: { turn, tilt, far, look: [x, y, z] }. turn 0 and tilt 0 is the front, with x to the right and z up.
  function view(cam, w, h) {
    const ct = Math.cos(cam.turn), st = Math.sin(cam.turn), cp = Math.cos(cam.tilt), sp = Math.sin(cam.tilt), right = [ct, st, 0], ahead = [-st * cp, ct * cp, -sp], up = [-st * sp, ct * sp, cp], eye = cam.look.map((v, i) => v - ahead[i] * cam.far), k = Math.min(w, h) / 2 / Math.tan(WIDE / 2), N = cam.far * 0.02, F = cam.far * 30, A = (F + N) / (F - N), B = -2 * F * N / (F - N), row = (v, s) => [v[0] * s, v[1] * s, v[2] * s, -dot(v, eye) * s], X = row(right, 2 * k / w), Y = row(up, 2 * k / h), Z = row(ahead, 1), M = new Float32Array(16);
    for (let i = 0; i < 4; i++) { M[4 * i] = X[i]; M[4 * i + 1] = Y[i]; M[4 * i + 2] = A * Z[i] + (i === 3 ? B : 0); M[4 * i + 3] = Z[i]; }
    return { w, h, k, eye, right, up, ahead, matrix: M, look: cam.look, far: cam.far,
      put: p => { const d = [p[0] - eye[0], p[1] - eye[1], p[2] - eye[2]], z = dot(d, ahead); return z > N ? [w / 2 + dot(d, right) * k / z, h / 2 - dot(d, up) * k / z, z] : null; },      // a place on the screen, and how far away
      ray: (x, y) => { const a = (x - w / 2) / k, b = (h / 2 - y) / k, v = ahead.map((c, i) => c + a * right[i] + b * up[i]), l = Math.hypot(...v); return { from: eye, way: v.map(c => c / l) }; } };
  }
  // How far away everything within `radius` of the look is in sight.
  const farFor = radius => radius / Math.sin(WIDE / 2) * 1.04;

  // A ball of triangles: an icosahedron, each face cut in four n times.
  function globe(n) {
    const t = (1 + Math.sqrt(5)) / 2, one = v => { const l = Math.hypot(...v); return v.map(c => c / l); }; let v = [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]].map(one), f = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]];
    for (; n > 0; n--) { const seen = new Map(), mid = (a, b) => { const k = a < b ? a + "," + b : b + "," + a; if (!seen.has(k)) { seen.set(k, v.length); v.push(one([0, 1, 2].map(i => v[a][i] + v[b][i]))); } return seen.get(k); }; f = f.flatMap(([a, b, c]) => { const x = mid(a, b), y = mid(b, c), z = mid(c, a); return [[a, x, z], [b, y, x], [c, z, y], [x, y, z]]; }); }
    return { points: Float32Array.from(v.flat()), faces: Uint16Array.from(f.flat()) };
  }

  const LIGHT = "vec3 lit(vec3 c, vec3 n) { float a = max(0.0, dot(n, uSun)), b = 0.5 + 0.5 * n.z, e = pow(1.0 - abs(dot(n, uSee)), 3.0); return c * (0.34 + 0.30 * b + 0.55 * a) + vec3(0.10 * a * a) + 0.10 * e; }\n", HEAD = "#version 300 es\nprecision highp float;\n";
  const SHADERS = {
    faces: [HEAD + "layout(location=0) in vec3 aAt; layout(location=1) in vec3 aWay; layout(location=2) in vec4 aColor; uniform mat4 uView; uniform float uFlat, uFloor; out vec3 vWay, vAt; out vec4 vColor; void main() { vec3 p = aAt; if (uFlat > 0.5) { p.xy += vec2(-0.35, 0.25) * max(0.0, aAt.z - uFloor); p.z = uFloor; } vAt = aAt; vWay = aWay; vColor = aColor; gl_Position = uView * vec4(p, 1.0); }",
      HEAD + "in vec3 vWay, vAt; in vec4 vColor; uniform vec3 uSun, uSee; uniform float uCut, uFlat, uFade; uniform vec4 uInner, uShade; out vec4 oColor; " + LIGHT + "void main() { if (vAt.z > uCut) discard; if (uFlat > 0.5) { oColor = uShade; return; } if (!gl_FrontFacing) { oColor = vec4(uInner.rgb, 1.0); return; } oColor = vec4(lit(vColor.rgb, normalize(vWay)), vColor.a * uFade); }"],
    balls: [HEAD + "layout(location=0) in vec3 aAt; layout(location=1) in vec3 iAt; uniform mat4 uView; uniform float uSize; out vec3 vWay; out float vZ; void main() { vWay = aAt; vec3 p = iAt + aAt * uSize; vZ = p.z; gl_Position = uView * vec4(p, 1.0); }",
      HEAD + "in vec3 vWay; in float vZ; uniform vec3 uSun, uSee; uniform vec4 uColor; uniform float uCut; out vec4 oColor; " + LIGHT + "void main() { if (vZ > uCut) discard; if (!gl_FrontFacing) { oColor = vec4(uColor.rgb * 0.62, uColor.a); return; } oColor = vec4(lit(uColor.rgb, normalize(vWay)), uColor.a); }"],
    lines: [HEAD + "layout(location=0) in vec2 aCorner; layout(location=1) in vec4 iA; layout(location=2) in vec4 iB; uniform mat4 uView; uniform vec2 uScreen; uniform float uWide; out float vT; void main() { vec4 a = uView * vec4(iA.xyz, 1.0), b = uView * vec4(iB.xyz, 1.0); if (a.w < 1e-6 || b.w < 1e-6) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; } vec2 d = (b.xy / b.w - a.xy / a.w) * uScreen; float l = length(d); d = l > 1e-6 ? d / l : vec2(1.0, 0.0); vec4 p = mix(a, b, aCorner.x); p.xy += vec2(-d.y, d.x) * aCorner.y * uWide / uScreen * p.w; vT = mix(iA.w, iB.w, aCorner.x); gl_Position = p; }",
      HEAD + "in float vT; uniform vec4 uColor; uniform float uTime, uEvery, uRest; out vec4 oColor; void main() { float a = 1.0; if (uEvery > 0.0) { float x = fract((uTime - vT) / uEvery); a = uRest + (1.0 - uRest) * pow(1.0 - x, 3.0); } oColor = vec4(uColor.rgb, uColor.a * a); }"]
  };

  // --- With the graphics chip. draw(items, view, { ground, inner, shade: colors as [r, g, b, a] from 0 to 1, cut: a height, floor }).
  // items: { faces: { points, normals, colors }, fade?, shadow? }, { balls: places, size, color }, { lines: [ax, ay, az, at, bx, by, bz, bt ...], wide, color, time?, every?, rest? }.
  // Lists are kept on the chip as long as the same list is drawn. moves: true for places that change with every picture.
  function chip(canvas) {
    const g = canvas.getContext("webgl2", { antialias: true, alpha: false, stencil: true, powerPreference: "high-performance" }); if (!g) return null; let own = null;
    function make() {
      const programs = {}; Object.entries(SHADERS).forEach(([name, texts]) => { const p = g.createProgram(); texts.forEach((t, i) => { const s = g.createShader(i ? g.FRAGMENT_SHADER : g.VERTEX_SHADER); g.shaderSource(s, t); g.compileShader(s); if (!g.getShaderParameter(s, g.COMPILE_STATUS) && !g.isContextLost()) throw new Error(name + ": " + g.getShaderInfoLog(s)); g.attachShader(p, s); }); g.linkProgram(p); const at = {}; programs[name] = { p, at: n => n in at ? at[n] : at[n] = g.getUniformLocation(p, n) }; });
      own = { programs, kept: new Map(), quads: null, quadsFor: 0, globes: {}, corner: g.createBuffer(), shape: g.createVertexArray(), tick: 0 }; g.bindBuffer(g.ARRAY_BUFFER, own.corner); g.bufferData(g.ARRAY_BUFFER, new Float32Array([0, -1, 0, 1, 1, -1, 1, 1]), g.STATIC_DRAW);
    }
    make(); canvas.addEventListener("webglcontextlost", e => { e.preventDefault(); own = null; }); canvas.addEventListener("webglcontextrestored", () => { make(); canvas.dispatchEvent(new Event("stageready")); });
    const buffer = (list, moves) => { let b = own.kept.get(list); if (!b) { b = { b: g.createBuffer() }; own.kept.set(list, b); g.bindBuffer(g.ARRAY_BUFFER, b.b); g.bufferData(g.ARRAY_BUFFER, list, moves ? g.DYNAMIC_DRAW : g.STATIC_DRAW); } else if (moves) { g.bindBuffer(g.ARRAY_BUFFER, b.b); g.bufferSubData(g.ARRAY_BUFFER, 0, list); } b.tick = own.tick; return b.b; };
    const feed = (place, b, size, type, whole, step, from, each) => { g.bindBuffer(g.ARRAY_BUFFER, b); g.enableVertexAttribArray(place); g.vertexAttribPointer(place, size, type, whole, step, from); g.vertexAttribDivisor(place, each); };
    const globeFor = n => own.globes[n] || (own.globes[n] = (m => { const a = g.createBuffer(), b = g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER, a); g.bufferData(g.ARRAY_BUFFER, m.points, g.STATIC_DRAW); g.bindBuffer(g.ELEMENT_ARRAY_BUFFER, b); g.bufferData(g.ELEMENT_ARRAY_BUFFER, m.faces, g.STATIC_DRAW); return { a, b, n: m.faces.length }; })(globe(n)));
    function quads(n) { if (own.quadsFor < n) { const v = new Uint32Array(6 * n); for (let i = 0; i < n; i++) v.set([4 * i, 4 * i + 1, 4 * i + 2, 4 * i, 4 * i + 2, 4 * i + 3], 6 * i); own.quads = own.quads || g.createBuffer(); g.bindBuffer(g.ELEMENT_ARRAY_BUFFER, own.quads); g.bufferData(g.ELEMENT_ARRAY_BUFFER, v, g.STATIC_DRAW); own.quadsFor = n; } g.bindBuffer(g.ELEMENT_ARRAY_BUFFER, own.quads); }
    function draw(items, v, o) {
      if (!own || g.isContextLost()) return; own.tick++; g.viewport(0, 0, canvas.width, canvas.height); g.clearColor(o.ground[0], o.ground[1], o.ground[2], 1); g.clear(g.COLOR_BUFFER_BIT | g.DEPTH_BUFFER_BIT | g.STENCIL_BUFFER_BIT); g.stencilFunc(g.EQUAL, 0, 255); g.stencilOp(g.KEEP, g.KEEP, g.INCR); g.enable(g.DEPTH_TEST); g.enable(g.BLEND); g.blendFunc(g.SRC_ALPHA, g.ONE_MINUS_SRC_ALPHA); g.bindVertexArray(own.shape);
      const sun = [v.right[0] * 0.45 + v.up[0] * 0.55 - v.ahead[0] * 0.7, v.right[1] * 0.45 + v.up[1] * 0.55 - v.ahead[1] * 0.7, v.right[2] * 0.45 + v.up[2] * 0.55 - v.ahead[2] * 0.7], sl = Math.hypot(...sun), cut = o.cut === undefined || o.cut === null ? 1e30 : o.cut;
      const use = name => { const q = own.programs[name]; g.useProgram(q.p); g.uniformMatrix4fv(q.at("uView"), false, v.matrix); if (name !== "lines") { g.uniform3f(q.at("uSun"), sun[0] / sl, sun[1] / sl, sun[2] / sl); g.uniform3f(q.at("uSee"), v.ahead[0], v.ahead[1], v.ahead[2]); g.uniform1f(q.at("uCut"), cut); } return q; };
      items.forEach(it => {
        if (it.faces && it.faces.points.length) {
          const f = it.faces, q = use("faces"), n = f.points.length / 12; feed(0, buffer(f.points), 3, g.FLOAT, false, 0, 0, 0); feed(1, buffer(f.normals), 3, g.FLOAT, false, 0, 0, 0); feed(2, buffer(f.colors), 4, g.UNSIGNED_BYTE, true, 0, 0, 0); quads(n); g.uniform4fv(q.at("uInner"), o.inner); g.uniform4fv(q.at("uShade"), o.shade); g.uniform1f(q.at("uFloor"), (o.floor || 0) + v.far * 2e-4); g.uniform1f(q.at("uFade"), it.fade === undefined ? 1 : it.fade); g.uniform1f(q.at("uFlat"), it.shadow ? 1 : 0); g.depthFunc(g.LEQUAL); if (it.shadow) { g.enable(g.STENCIL_TEST); g.depthMask(false); } g.drawElements(g.TRIANGLES, 6 * n, g.UNSIGNED_INT, 0); if (it.shadow) { g.disable(g.STENCIL_TEST); g.depthMask(true); }      // a shadow darkens each spot once, however much stands above it
         
        } else if (it.balls && it.balls.length) {
          const q = use("balls"), n = it.balls.length / 3, m = globeFor(n > 900 ? 1 : n > 150 ? 2 : 3); feed(0, m.a, 3, g.FLOAT, false, 0, 0, 0); feed(1, buffer(it.balls, it.moves), 3, g.FLOAT, false, 0, 0, 1); g.disableVertexAttribArray(2); g.bindBuffer(g.ELEMENT_ARRAY_BUFFER, m.b); g.uniform1f(q.at("uSize"), it.size); g.uniform4fv(q.at("uColor"), it.color); g.drawElementsInstanced(g.TRIANGLES, m.n, g.UNSIGNED_SHORT, 0, n);
        } else if (it.lines && it.lines.length) {
          const q = use("lines"), b = buffer(it.lines, it.moves), s = canvas.width / v.w; feed(0, own.corner, 2, g.FLOAT, false, 0, 0, 0); feed(1, b, 4, g.FLOAT, false, 32, 0, 1); feed(2, b, 4, g.FLOAT, false, 32, 16, 1); g.uniform2f(q.at("uScreen"), canvas.width, canvas.height); g.uniform1f(q.at("uWide"), (it.wide || 1) * s); g.uniform4fv(q.at("uColor"), it.color); g.uniform1f(q.at("uTime"), it.time || 0); g.uniform1f(q.at("uEvery"), it.every || 0); g.uniform1f(q.at("uRest"), it.rest || 0); g.depthMask(false); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, it.lines.length / 8); g.depthMask(true);
        }
      });
      own.kept.forEach((b, list) => { if (b.tick < own.tick - 2) { g.deleteBuffer(b.b); own.kept.delete(list); } });
    }
    return { draw, kind: "chip" };
  }

  // --- Without a graphics chip: the same items, from the back to the front. Slower, and where things go through each other the edge is rough.
  function plain(canvas) {
    const g = canvas.getContext("2d"), css = (c, f, a) => "rgba(" + [0, 1, 2].map(i => Math.round(255 * Math.min(1, c[i] * f))).join() + "," + (a === undefined ? 1 : a) + ")";
    function draw(items, v, o) {
      const s = canvas.width / v.w, cut = o.cut === undefined || o.cut === null ? Infinity : o.cut, todo = []; g.setTransform(s, 0, 0, s, 0, 0); g.fillStyle = css(o.ground, 1); g.fillRect(0, 0, v.w, v.h);
      items.forEach(it => {
        if (it.faces && !it.shadow) { const f = it.faces, n = f.points.length / 12, skip = Math.max(1, Math.ceil(n / 40000)); for (let q = 0; q < n; q += skip) { const p = []; let z = 0; for (let i = 0; i < 4; i++) { const a = 12 * q + 3 * i, h = f.points[a + 2]; if (h > cut) break; const at = v.put([f.points[a], f.points[a + 1], h]); if (!at) break; p.push(at); z += at[2] / 4; } if (p.length < 4) continue; const turned = (p[1][0] - p[0][0]) * (p[2][1] - p[0][1]) - (p[1][1] - p[0][1]) * (p[2][0] - p[0][0]) > 0; if (turned && cut === Infinity) continue; const w = f.normals.subarray(12 * q, 12 * q + 3), b = 0.45 + 0.55 * Math.max(0, -dot(w, v.ahead)), c = f.colors; todo.push([z, () => { g.beginPath(); p.forEach((a, i) => i ? g.lineTo(a[0], a[1]) : g.moveTo(a[0], a[1])); g.closePath(); g.fillStyle = g.strokeStyle = turned ? css(o.inner, 1) : css([c[16 * q] / 255, c[16 * q + 1] / 255, c[16 * q + 2] / 255], b); g.fill(); g.lineWidth = 0.6; g.stroke(); }]); } }
        else if (it.balls) for (let i = 0; i < it.balls.length; i += 3) { if (it.balls[i + 2] > cut) continue; const at = v.put(it.balls.subarray(i, i + 3)); if (at) todo.push([at[2], () => { g.beginPath(); g.arc(at[0], at[1], Math.max(0.7, it.size * v.k / at[2]), 0, 2 * Math.PI); g.fillStyle = css(it.color, 0.9); g.fill(); g.lineWidth = 0.5; g.strokeStyle = css(it.color, 0.5); g.stroke(); }]); }
        else if (it.lines) for (let i = 0; i < it.lines.length; i += 8) { const a = v.put(it.lines.subarray(i, i + 3)), b = v.put(it.lines.subarray(i + 4, i + 7)); if (!a || !b) continue; const x = it.every ? ((it.time - it.lines[i + 3]) / it.every % 1 + 1) % 1 : 0, f = it.every ? it.rest + (1 - it.rest) * (1 - x) ** 3 : 1; todo.push([(a[2] + b[2]) / 2 + (it.every ? 0 : v.far), () => { g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.lineWidth = 2 * (it.wide || 1); g.strokeStyle = css(it.color, 1, it.color[3] * f); g.stroke(); }]); }
      }); todo.sort((a, b) => b[0] - a[0]).forEach(t => t[1]());
    }
    return { draw, kind: "plain" };
  }
  // simple: true asks for the plain way, also where there is a chip.
  const on = (canvas, simple) => { let s = null; if (!simple) try { s = chip(canvas); } catch (e) { console.error(e); } return s || plain(canvas); };
  return { on, view, farFor, globe };
})();
// ==== STAGE END ====
