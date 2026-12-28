// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// The PlayCED engine. It needs no page: run it with `new Function("window", source)(win)`, where win is
// { FDIP: {} }, and read win.FDIP.kernel. fdip_host.py inlines the text between the two markers into the page
// byte for byte; bundle_fdip.py embeds it so standalone builds stay one file. Contracts: docs/KERNEL_CONTRACTS.md.

// ==== KERNEL v0.4 BEGIN ====
window.FDIP.kernel = (function () {
  // ---------------------------------------------------------------------------------------------
  // KERNEL v0.4: shape-blind microkernel (docs/KERNEL_CONTRACTS.md). Everything here is pure data
  // and pure functions: the kernel never reads the page. See section 3 (geometry), 5 (pipeline).
  // ---------------------------------------------------------------------------------------------
  const KERNEL_API = 1;
  const KTAU = (typeof TAU !== "undefined") ? TAU : 2 * Math.PI;
  const KPHI = (typeof PHI !== "undefined") ? PHI : (1 + Math.sqrt(5)) / 2;
  const DEFAULT_LIMITS = { maxUnits: 20000, maxRetriesPerStep: 8, maxScaleFactor: 256, maxPairChecks: 50000000, opsCeiling: 200000, maxDim: 32 };

  class KernelError extends Error {
    constructor(code, message, data) { super(message || code); this.name = "KernelError"; this.code = code; this.data = data; }
  }
  // A handler throws KernelHalt to stop the whole run with a message (used for formula errors).
  class KernelHalt extends Error {
    constructor(code, message) { super(message); this.name = "KernelHalt"; this.code = code; }
  }

  const isNum = (x) => typeof x === "number" && Number.isFinite(x);
  const isInt = (x) => Number.isInteger(x) && x >= 0;
  const isPlain = (o) => o !== null && typeof o === "object" && !Array.isArray(o) &&
    (Object.getPrototypeOf(o) === Object.prototype || Object.getPrototypeOf(o) === null);
  // True when v is plain JSON: finite numbers, strings, booleans, null, arrays, plain objects, bounded depth.
  function isPlainJson(v, depth) {
    if (depth === undefined) depth = 8;
    if (depth < 0) return false;
    if (v === null || typeof v === "string" || typeof v === "boolean") return true;
    if (typeof v === "number") return Number.isFinite(v);
    if (Array.isArray(v)) { for (let i = 0; i < v.length; i++) if (!isPlainJson(v[i], depth - 1)) return false; return true; }
    if (isPlain(v)) { for (const k of Object.keys(v)) { if (k === "__proto__" || k === "constructor") return false; if (!isPlainJson(v[k], depth - 1)) return false; } return true; }
    return false;
  }
  function jsonClone(v) { return v === undefined ? undefined : JSON.parse(JSON.stringify(v)); }
  function zeroFix(n) { return n === 0 ? 0 : n; }   // -0 becomes 0

  const LONE_SURROGATE = /[\ud800-\udbff](?![\udc00-\udfff])|(?<![\ud800-\udbff])[\udc00-\udfff]/;
  function jcsString(v) {
    if (LONE_SURROGATE.test(v)) throw new KernelError("BAD_STRING", "canonicalJson forbids lone surrogates");
    return JSON.stringify(v);
  }

  // RFC 8785 JSON Canonicalization Scheme (JCS). Rejects NaN/Infinity; maps -0 to 0.
  function canonicalJson(val) {
    if (val === null) return "null";
    const t = typeof val;
    if (t === "boolean") return val ? "true" : "false";
    if (t === "number") {
      if (!Number.isFinite(val)) throw new KernelError("NON_FINITE", "canonicalJson forbids NaN and Infinity");
      return Object.is(val, -0) ? "0" : String(val);
    }
    if (t === "string") return jcsString(val);
    if (Array.isArray(val)) {
      const items = new Array(val.length);
      for (let i = 0; i < val.length; i++) items.splice(i, 1, val.at(i) === undefined ? "null" : canonicalJson(val.at(i)));
      return "[" + items.join(",") + "]";
    }
    if (t === "object") {
      if (typeof val.toJSON === "function") return canonicalJson(val.toJSON());
      const keys = Object.keys(val).filter(k => Reflect.get(val, k) !== undefined).sort();
      const parts = new Array();
      for (let i = 0; i < keys.length; i++) {
        const k = keys.at(i);
        parts.push(jcsString(k) + ":" + canonicalJson(Reflect.get(val, k)));
      }
      return "{" + parts.join(",") + "}";
    }
    throw new KernelError("BAD_SCHEMA", "unsupported type in canonicalJson: " + t);
  }

  // Bundled pure-JS SHA-256 (FIPS 180-4) over UTF-8 strings -> lowercase hex (no crypto.subtle dependency).
  const SHA256_K = Uint32Array.of(
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
  );
  // Writes into typed arrays, with no allocation per byte: hashing dominates the check of a large log.
  function utf8Bytes(str) {
    let size = 0;
    for (let i = 0; i < str.length; i++) { const c = str.charCodeAt(i); size += c < 0x80 ? 1 : c < 0x800 ? 2 : 3; }     // a pair needs 4, counted as 6
    const out = new Uint8Array(size);
    let n = 0;
    for (let i = 0; i < str.length; i++) {
      let c = str.charCodeAt(i);
      if (c < 0x80) { out[n++] = c; continue; }
      if (c < 0x800) out[n++] = 0xc0 | (c >> 6);
      else if ((c & 0xfc00) === 0xd800 && i + 1 < str.length && (str.charCodeAt(i + 1) & 0xfc00) === 0xdc00) {
        c = 0x10000 + (((c & 0x3ff) << 10) | (str.charCodeAt(++i) & 0x3ff));
        out[n++] = 0xf0 | (c >> 18); out[n++] = 0x80 | ((c >> 12) & 0x3f); out[n++] = 0x80 | ((c >> 6) & 0x3f);
      } else { out[n++] = 0xe0 | (c >> 12); out[n++] = 0x80 | ((c >> 6) & 0x3f); }
      out[n++] = 0x80 | (c & 0x3f);
    }
    return out.subarray(0, n);
  }
  function sha256Bytes(bytes) {
    const bitLenHi = Math.floor((bytes.length * 8) / 0x100000000) >>> 0;
    const bitLenLo = (bytes.length * 8) >>> 0;
    const padLen = ((bytes.length + 9 + 63) >> 6) << 6;
    const buf = new Uint8Array(padLen);
    buf.set(bytes);
    buf[bytes.length] = 0x80;
    const dv = new DataView(buf.buffer);
    dv.setUint32(padLen - 8, bitLenHi, false);
    dv.setUint32(padLen - 4, bitLenLo, false);
    let h0 = 0x6a09e667, h1 = 0xbb67ae85, h2 = 0x3c6ef372, h3 = 0xa54ff53a;
    let h4 = 0x510e527f, h5 = 0x9b05688c, h6 = 0x1f83d9ab, h7 = 0x5be0cd19;
    const w = new Uint32Array(64), K = SHA256_K;
    for (let off = 0; off < padLen; off += 64) {
      for (let i = 0; i < 16; i++) w[i] = dv.getUint32(off + i * 4, false);
      for (let i = 16; i < 64; i++) {
        const w15 = w[i - 15], w2 = w[i - 2];
        const s0 = ((w15 >>> 7) | (w15 << 25)) ^ ((w15 >>> 18) | (w15 << 14)) ^ (w15 >>> 3);
        const s1 = ((w2 >>> 17) | (w2 << 15)) ^ ((w2 >>> 19) | (w2 << 13)) ^ (w2 >>> 10);
        w[i] = (w[i - 16] + s0 + w[i - 7] + s1) >>> 0;
      }
      let a = h0, b = h1, c = h2, d = h3, e = h4, f = h5, g = h6, h = h7;
      for (let i = 0; i < 64; i++) {
        const S1 = ((e >>> 6) | (e << 26)) ^ ((e >>> 11) | (e << 21)) ^ ((e >>> 25) | (e << 7));
        const ch = (e & f) ^ (~e & g);
        const temp1 = (h + S1 + ch + K[i] + w[i]) >>> 0;
        const S0 = ((a >>> 2) | (a << 30)) ^ ((a >>> 13) | (a << 19)) ^ ((a >>> 22) | (a << 10));
        const maj = (a & b) ^ (a & c) ^ (b & c);
        const temp2 = (S0 + maj) >>> 0;
        h = g; g = f; f = e; e = (d + temp1) >>> 0;
        d = c; c = b; b = a; a = (temp1 + temp2) >>> 0;
      }
      h0 = (h0 + a) >>> 0; h1 = (h1 + b) >>> 0; h2 = (h2 + c) >>> 0; h3 = (h3 + d) >>> 0;
      h4 = (h4 + e) >>> 0; h5 = (h5 + f) >>> 0; h6 = (h6 + g) >>> 0; h7 = (h7 + h) >>> 0;
    }
    return Array.of(h0, h1, h2, h3, h4, h5, h6, h7).map(x => x.toString(16).padStart(8, "0")).join("");
  }
  function sha256(str) { return sha256Bytes(utf8Bytes(String(str))); }
  function hashCanonical(obj) { return sha256(canonicalJson(obj)); }

  // 64-bit FNV-style hash of a string (two 32-bit lanes). Informal: K2 replaces it with SHA-256 over canonical JSON.
  function hash64(str) {
    let a = 0x811c9dc5 | 0, b = 0x9e3779b9 | 0;
    for (let i = 0; i < str.length; i++) {
      const c = str.charCodeAt(i);
      a = Math.imul(a ^ c, 16777619);
      b = Math.imul(b ^ c, 0x85ebca6b); b = (b << 13) | (b >>> 19);
    }
    return (a >>> 0).toString(16).padStart(8, "0") + (b >>> 0).toString(16).padStart(8, "0");
  }
  // Seeded stream per (seed, attempt, step, plugin id): adding a plugin never shifts another plugin's numbers.
  function makeRng(seed, attempt, step, id) {
    let h = parseInt(hash64([seed, attempt, step, id].join("|")).slice(0, 8), 16) >>> 0;
    return function () {   // mulberry32
      h = (h + 0x6D2B79F5) >>> 0;
      let t = h;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  // ------------------------------------------------------------------------------------------
  // Default circle geometry: a bit-for-bit port of the 0.3.1 predicates (see contracts 3.2, 3.5, 3.5a).
  // The epsilons live HERE, inside the predicates, and nowhere else. Rejection is written as
  // "d < threshold" and acceptance as "!(d < threshold)" so a NaN behaves exactly as it did in 0.3.1.
  // ------------------------------------------------------------------------------------------
  function makeDefaultCircleGeometry() {
    const EPS_PAIR = 1e-5, EPS_CONT = 1e-6;
    const hyp = Math.hypot;

    function distToSegment(px, py, ax, ay, bx, by) {
      const vx = bx - ax, vy = by - ay, wx = px - ax, wy = py - ay;
      const c1 = vx * wx + vy * wy;
      if (c1 <= 0) return hyp(px - ax, py - ay);
      const c2 = vx * vx + vy * vy;
      if (c2 <= c1) return hyp(px - bx, py - by);
      const b = c1 / c2;
      return hyp(px - (ax + b * vx), py - (ay + b * vy));
    }
    const vertsOf = (c) => { const v = c && c.params && c.params.vertices; return (Array.isArray(v) && v.length >= 3) ? v : null; };
    function insidePoly(x, y, verts) {
      let inside = false;
      for (let i = 0, j = verts.length - 1; i < verts.length; j = i++) {
        const xi = verts[i][0], yi = verts[i][1], xj = verts[j][0], yj = verts[j][1];
        if (((yi > y) !== (yj > y)) && (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi)) inside = !inside;
      }
      return inside;
    }
    function containedDisk(x, y, r, R) { return hyp(x, y) + r <= R + EPS_CONT; }
    function containedSquare(x, y, r, R) { return Math.abs(x) <= (R - r) + EPS_CONT && Math.abs(y) <= (R - r) + EPS_CONT; }
    function containedPolygon(x, y, r, verts, R) {
      if (!verts) return hyp(x, y) + r <= R;
      if (!insidePoly(x, y, verts)) return false;
      for (let i = 0; i < verts.length; i++) {
        const a = verts[i], b = verts[(i + 1) % verts.length];
        if (distToSegment(x, y, a[0], a[1], b[0], b[1]) < r - 1e-6) return false;
      }
      return true;
    }
    // Keep-out regions: disks { center, R } and polygons { vertices }, each with an optional margin.
    function cornersOf(h) {
      const v = h.kind === "polygon" && h.params && h.params.vertices;
      if (!v) throw new KernelError("UNSUPPORTED_CONTAINER", "default_circle_geometry supports disk and polygon holes only");
      if (!Array.isArray(v) || v.length < 3 || !v.every(p => Array.isArray(p) && isNum(p[0]) && isNum(p[1])) || !isNum(h.margin || 0)) throw new KernelError("BAD_CONTAINER", "polygon hole needs three finite vertices or more and a finite margin");
      return v;
    }
    const toEdge = (x, y, v) => { let d = Infinity; for (let i = 0; i < v.length; i++) { const a = v[i], b = v[(i + 1) % v.length]; d = Math.min(d, distToSegment(x, y, a[0], a[1], b[0], b[1])); } return d; };
    function holesAllow(x, y, r, holes) {
      for (let i = 0; i < holes.length; i++) {
        const h = holes[i];
        if (h.kind !== "disk") {
          const v = cornersOf(h); if (toEdge(x, y, v) < r + (h.margin || 0) - 1e-6 || insidePoly(x, y, v)) return false;
          continue;
        }
        const cx = h.params.center[0], cy = h.params.center[1], hr = h.params.R, m = h.margin || 0;
        if (!isNum(cx) || !isNum(cy) || !isNum(hr) || !isNum(m)) throw new KernelError("BAD_CONTAINER", "disk hole needs finite center, R and margin");
        if (hyp(x - cx, y - cy) < r + hr + m) return false;
      }
      return true;
    }

    // The part of a container that its holes take away. Disks that lie inside and apart are simply added up. Anything else may
    // stick out, touch or lie over another, so the area that is left is measured along its edge.
    function holeArea(c, whole) {
      const holes = c.holes || []; if (!holes.length) return 0;
      const R = c.params.R, v = vertsOf(c), square = c.kind === "polygon" && c.params.preset === "square", outer = square ? { corners: [[-R, -R], [R, -R], [R, R], [-R, R]] } : c.kind === "polygon" && v ? { corners: v } : { x: 0, y: 0, R };
      const list = holes.map(h => h.kind === "disk" ? { x: h.params.center[0], y: h.params.center[1], R: h.params.R } : { corners: cornersOf(h) });
      const inside = (h) => outer.corners ? insidePoly(h.x, h.y, outer.corners) && toEdge(h.x, h.y, outer.corners) >= h.R : hyp(h.x, h.y) + h.R <= R, far = (h) => !outer.corners && hyp(h.x, h.y) >= R + h.R;
      if (list.every((h, i) => !h.corners && (inside(h) || far(h)) && list.every((k, j) => j <= i || hyp(h.x - k.x, h.y - k.y) >= h.R + k.R))) return list.reduce((a, h) => far(h) ? a : a + Math.PI * h.R * h.R, 0);
      return whole - freeArea(outer, list);
    }
    // Area inside one shape and outside all the others: { corners } or a circle { x, y, R }. Every edge is cut where another one
    // meets it. A piece with free room on one side only is part of the edge of what is left, and Green's theorem adds those up.
    function freeArea(outer, holes) {
      const all = [outer].concat(holes), size = outer.corners ? outer.corners.reduce((m, p) => Math.max(m, Math.abs(p[0]), Math.abs(p[1])), 0) : hyp(outer.x, outer.y) + outer.R, e = 1e-7 * size, within = (s, x, y) => s.corners ? insidePoly(x, y, s.corners) : hyp(x - s.x, y - s.y) < s.R;
      const free = (x, y) => { if (!within(outer, x, y)) return false; for (const h of holes) if (within(h, x, y)) return false; return true; }, away = (s, x, y) => s.corners ? toEdge(x, y, s.corners) : Math.abs(hyp(x - s.x, y - s.y) - s.R);
      const onLine = (a, b, c) => { const dx = b[0] - a[0], dy = b[1] - a[1], fx = a[0] - c.x, fy = a[1] - c.y, A = dx * dx + dy * dy, B = fx * dx + fy * dy, D = B * B - A * (fx * fx + fy * fy - c.R * c.R); return D < 0 || !A ? [] : [(-B - Math.sqrt(D)) / A, (-B + Math.sqrt(D)) / A]; };
      const sides = (s) => s.corners.map((a, i) => [a, s.corners[(i + 1) % s.corners.length]]);
      let sum = 0;
      const piece = (i, x, y, nx, ny, area) => {               // (nx, ny) points to the left of the way it is walked
        const left = free(x + e * nx, y + e * ny), right = free(x - e * nx, y - e * ny); if (left === right) return;
        for (let k = 0; k < i; k++) if (away(all[k], x, y) < e / 4) return;                   // two edges on one line count once
        sum += left ? area : -area;
      };
      all.forEach((s, i) => {
        if (s.corners) for (const [a, b] of sides(s)) {
          const dx = b[0] - a[0], dy = b[1] - a[1], L = hyp(dx, dy); if (!(L > 0)) continue; const cuts = [0, 1];
          all.forEach((o, j) => {
            if (j === i) return; if (!o.corners) { cuts.push(...onLine(a, b, o)); return; }
            for (const [c, d] of sides(o)) {
              const ex = d[0] - c[0], ey = d[1] - c[1], w = dx * ey - dy * ex; if (Math.abs(w) > 1e-12 * L * hyp(ex, ey)) cuts.push(((c[0] - a[0]) * ey - (c[1] - a[1]) * ex) / w);
              for (const q of [c, d]) if (Math.abs((q[0] - a[0]) * dy - (q[1] - a[1]) * dx) < e * L) cuts.push(((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / (L * L));
            }
          });
          const t = cuts.filter(x => x >= 0 && x <= 1).sort((x, y) => x - y);
          for (let k = 1; k < t.length; k++) { const u = t[k - 1], w = t[k]; if (w - u < 1e-12) continue; const p = [a[0] + u * dx, a[1] + u * dy], q = [a[0] + w * dx, a[1] + w * dy]; piece(i, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, -dy / L, dx / L, (p[0] * q[1] - q[0] * p[1]) / 2); }
        } else {
          const at = (x, y) => { const g = Math.atan2(y - s.y, x - s.x); return g < 0 ? g + KTAU : g; }, cuts = [0, KTAU];
          all.forEach((o, j) => {
            if (j === i) return;
            if (o.corners) { for (const [a, b] of sides(o)) for (const t of onLine(a, b, s)) if (t >= 0 && t <= 1) cuts.push(at(a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))); return; }
            const d = hyp(o.x - s.x, o.y - s.y); if (!(d > 0) || d > s.R + o.R || d < Math.abs(s.R - o.R)) return;
            const m = Math.atan2(o.y - s.y, o.x - s.x), h = Math.acos(Math.max(-1, Math.min(1, (d * d + s.R * s.R - o.R * o.R) / (2 * d * s.R)))); cuts.push(((m - h) % KTAU + KTAU) % KTAU, ((m + h) % KTAU + KTAU) % KTAU);
          });
          const t = cuts.sort((x, y) => x - y);
          for (let k = 1; k < t.length; k++) { const u = t[k - 1], w = t[k]; if (w - u < 1e-12) continue; const g = (u + w) / 2, cx = Math.cos(g), cy = Math.sin(g); piece(i, s.x + s.R * cx, s.y + s.R * cy, -cx, -cy, s.R * (s.R * (w - u) + s.x * (Math.sin(w) - Math.sin(u)) - s.y * (Math.cos(w) - Math.cos(u))) / 2); }
        }
      });
      return Math.max(0, +sum.toPrecision(13));
    }

    const geometry = {
      id: "default_circle_geometry", apiVersion: KERNEL_API, dim: 2,
      axes: [{ name: "x", kind: "spatial", weight: 1, unit: null }, { name: "y", kind: "spatial", weight: 1, unit: null }],
      orientation: { kind: "none", length: 0 },
      shapes: { disk: { paramsSchema: { r: "number>0" }, pairsWith: ["disk"] } },
      epsilon: { pair: EPS_PAIR, container: EPS_CONT },
      packSchema: { paramNames: ["r"] },
      exact: true, clearanceError: 0,

      validateUnit(u) {
        const e = [];
        if (!u || !Array.isArray(u.coords) || u.coords.length !== 2) e.push("BAD_COORDS");
        else if (!isNum(u.coords[0]) || !isNum(u.coords[1])) e.push("NON_FINITE");
        if (!u || u.shape !== "disk") e.push("BAD_SHAPE");
        if (!u || !isPlain(u.params) || !isNum(u.params.r) || !(u.params.r > 0)) e.push("BAD_PARAMS");
        if (u && u.orientation !== null && u.orientation !== undefined) e.push("BAD_ORIENTATION");
        return e;
      },
      canonicalize(u) {
        return { id: u.id, coords: [zeroFix(u.coords[0]), zeroFix(u.coords[1])], orientation: null, shape: "disk", params: { r: zeroFix(u.params.r) } };
      },
      bounds(u, margin) {
        const m = margin || 0, r = u.params.r;
        return { min: [u.coords[0] - r - m, u.coords[1] - r - m], max: [u.coords[0] + r + m, u.coords[1] + r + m] };
      },
      clearance(a, b) { return hyp(a.coords[0] - b.coords[0], a.coords[1] - b.coords[1]) - (a.params.r + b.params.r); },
      // tol is the contract tolerance: tol = -overlapUnits of 0.3.1. ((ra + rb) + tol) - eps equals the legacy
      // ((r + u.r) - overlapUnits) - 1e-5 exactly (checked by the parity fuzz).
      isSeparated(a, b, tol) {
        const thr = ((a.params.r + b.params.r) + tol) - EPS_PAIR;
        return !(hyp(a.coords[0] - b.coords[0], a.coords[1] - b.coords[1]) < thr);
      },
      isContained(u, c) {
        if (!c) return true;                         // no container: unbounded
        const x = u.coords[0], y = u.coords[1], inset = c.inset || 0, r = inset ? u.params.r + inset : u.params.r;
        let ok;
        if (c.kind === "disk") ok = containedDisk(x, y, r, c.params.R);
        else if (c.kind === "polygon") ok = c.params.preset === "square" ? containedSquare(x, y, r, c.params.R) : containedPolygon(x, y, r, vertsOf(c), c.params.R);
        else throw new KernelError("UNSUPPORTED_CONTAINER", "unknown container kind " + c.kind);
        if (ok && c.holes && c.holes.length) ok = holesAllow(x, y, u.params.r, c.holes);
        return ok;
      },
      containerClearance(u, c) {
        if (!c) return Infinity;
        const x = u.coords[0], y = u.coords[1], r = u.params.r + (c.inset || 0);
        let s;
        if (c.kind === "disk") s = c.params.R - (hyp(x, y) + r);
        else if (c.params.preset === "square") s = Math.min(c.params.R - r - Math.abs(x), c.params.R - r - Math.abs(y));
        else {
          const verts = vertsOf(c);
          if (!verts) s = c.params.R - (hyp(x, y) + r);
          else {
            let d = Infinity;
            for (let i = 0; i < verts.length; i++) { const a = verts[i], b = verts[(i + 1) % verts.length]; d = Math.min(d, distToSegment(x, y, a[0], a[1], b[0], b[1])); }
            s = (insidePoly(x, y, verts) ? d : -d) - r;
          }
        }
        if (c.holes) for (const h of c.holes) {
          if (h.kind === "disk") { s = Math.min(s, hyp(x - h.params.center[0], y - h.params.center[1]) - (u.params.r + h.params.R + (h.margin || 0))); continue; }
          const v = cornersOf(h), d = toEdge(x, y, v); s = Math.min(s, (insidePoly(x, y, v) ? -d : d) - (u.params.r + (h.margin || 0)));
        }
        return s;
      },
      // Written exactly as the legacy area expression so sums match to the bit.
      measure(u) { return 0.5 * KTAU * u.params.r * u.params.r; },
      // 0.3.1 "enclosing radius": centroid of the centres, then the farthest edge. (Not a minimal enclosing circle.)
      legacyEnclosingRadius(units) {
        if (units.length === 0) return 0;
        let cx = 0, cy = 0;
        for (const u of units) { cx += u.coords[0]; cy += u.coords[1]; }
        cx /= units.length; cy /= units.length;
        let maxR = 0;
        for (const u of units) maxR = Math.max(maxR, hyp(u.coords[0] - cx, u.coords[1] - cy) + u.params.r);
        return maxR;
      },
      enclosingMeasure(units) { const r = geometry.legacyEnclosingRadius(units); return { radius: r, area: 0.5 * KTAU * r * r }; },
      containers: {
        disk: {
          paramsSchema: { R: "number>0" },
          bounds(c) { const R = c.params.R; return { min: [-R, -R], max: [R, R] }; },
          freeMeasure(c) { const whole = 0.5 * KTAU * c.params.R * c.params.R; return Math.max(0, whole - holeArea(c, whole)); },
          scale(c, s) { return Object.assign({}, c, { params: Object.assign({}, c.params, { R: c.params.R * s }) }); },
        },
        polygon: {
          paramsSchema: { R: "number>0", vertices: "array|null", preset: "string|null" },
          bounds(c) {
            const v = vertsOf(c), R = c.params.R;
            if (!v) return { min: [-R, -R], max: [R, R] };
            let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
            for (const p of v) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
            return { min: [x0, y0], max: [x1, y1] };
          },
          freeMeasure(c) {                           // port of containerArea(), net of holes
            const net = (a) => Math.max(0, a - holeArea(c, a));
            const R = c.params.R;
            if (c.params.preset === "square") return net(4 * R * R);
            const verts = vertsOf(c);
            if (!verts) return net(0.5 * KTAU * R * R);
            let s = 0;
            for (let i = 0; i < verts.length; i++) { const a = verts[i], b = verts[(i + 1) % verts.length]; s += a[0] * b[1] - b[0] * a[1]; }
            return net(Math.abs(s) * 0.5);
          },
          scale(c, s) {
            const p = Object.assign({}, c.params, { R: c.params.R * s });
            if (Array.isArray(c.params.vertices)) p.vertices = c.params.vertices.map(v => [v[0] * s, v[1] * s]);
            return Object.assign({}, c, { params: p });
          },
        },
      },
    };
    return geometry;
  }

  // ------------------------------------------------------------------------------------------
  // Geometry registry. A provider is checked at registration so mistakes fail early, not mid-run.
  // ------------------------------------------------------------------------------------------
  const geometries = new Map();
  function checkGeometryProvider(g) {
    const bad = (m) => { throw new KernelError("BAD_GEOMETRY", "registerGeometry: " + m); };
    if (!g || typeof g !== "object") bad("provider must be an object");
    if (typeof g.id !== "string" || !g.id) bad("id must be a non-empty string");
    if (g.apiVersion !== KERNEL_API) bad("apiVersion must be " + KERNEL_API);
    if (!Number.isInteger(g.dim) || g.dim < 1 || g.dim > DEFAULT_LIMITS.maxDim) bad("dim must be an integer from 1 to " + DEFAULT_LIMITS.maxDim);
    if (!Array.isArray(g.axes) || g.axes.length !== g.dim) bad("axes must list one axis per dimension");
    if (!isPlain(g.shapes) || Object.keys(g.shapes).length === 0) bad("shapes must declare at least one shape");
    for (const m of ["validateUnit", "canonicalize", "bounds", "clearance", "containerClearance", "measure"]) if (typeof g[m] !== "function") bad("missing required method " + m);
    if (!isPlain(g.containers)) bad("containers must be an object");
    for (const [k, c] of Object.entries(g.containers)) for (const m of ["bounds", "freeMeasure", "scale"]) if (typeof c[m] !== "function") bad("container kind " + k + " is missing " + m);
    // every declared shape pair must be defined, in both directions
    const names = Object.keys(g.shapes);
    for (const a of names) {
      const pw = g.shapes[a].pairsWith;
      if (pw !== "*" && !Array.isArray(pw)) bad("shape " + a + " needs pairsWith ('*' or a list)");
      for (const b of names) {
        const ab = pw === "*" || pw.includes(b), pb = g.shapes[b].pairsWith, ba = pb === "*" || (Array.isArray(pb) && pb.includes(a));
        if (ab !== ba) bad("shape pair " + a + "/" + b + " is declared in one direction only");
        if (!ab) bad("shape pair " + a + "/" + b + " is not defined");
      }
    }
    if (g.epsilon !== undefined && !(isPlain(g.epsilon) && isNum(g.epsilon.pair) && isNum(g.epsilon.container))) bad("epsilon must be {pair, container}");
  }
  function registerGeometry(g) { checkGeometryProvider(g); geometries.set(g.id, g); return g.id; }
  function getGeometry(id) { const g = geometries.get(id); if (!g) throw new KernelError("UNKNOWN_GEOMETRY", "no geometry registered as " + id); return g; }
  registerGeometry(makeDefaultCircleGeometry());
  // The built-in geometries give a number for every valid unit, so they skip the undefined-distance check.
  const alwaysDefined = new WeakSet([getGeometry("default_circle_geometry")]);

  // K3.1: N-D Sphere Geometry & Containers (dim 1..32)
  function lgamma(z) {
    const c = Array.of(76.18009172947146, -86.50532032941677, 24.01409824083091,
      -1.231739572450155, 0.1208650973866179e-2, -0.5395239384953e-5);
    let x = z, y = z, tmp = x + 5.5;
    tmp -= (x + 0.5) * Math.log(tmp);
    let ser = 1.000000000190015;
    for (let j = 0; j < 6; j++) ser += c.at(j) / ++y;
    return -tmp + Math.log(2.5066282746310005 * ser / x);
  }
  function ndBallLogVol(dim, r) {
    return (dim / 2) * Math.log(Math.PI) - lgamma(dim / 2 + 1) + dim * Math.log(r);
  }
  function ndBallVol(dim, r) {
    return r <= 0 ? 0 : Math.exp(ndBallLogVol(dim, r));
  }
  function solveLinear(A, b) {
    const n = b.length;
    const M = A.map((row, i) => row.concat(Array.of(b.at(i))));
    for (let col = 0; col < n; col++) {
      let piv = col;
      for (let r = col + 1; r < n; r++) if (Math.abs(M.at(r).at(col)) > Math.abs(M.at(piv).at(col))) piv = r;
      if (Math.abs(M.at(piv).at(col)) < 1e-14) return null;
      const tmp = M.at(col); M.splice(col, 1, M.at(piv)); M.splice(piv, 1, tmp);
      const div = M.at(col).at(col);
      for (let c = col; c <= n; c++) M.at(col).splice(c, 1, M.at(col).at(c) / div);
      for (let r = 0; r < n; r++) {
        if (r === col) continue;
        const f = M.at(r).at(col);
        for (let c = col; c <= n; c++) M.at(r).splice(c, 1, M.at(r).at(c) - f * M.at(col).at(c));
      }
    }
    return M.map(row => row.at(n));
  }
  function simplexDet(verts) {
    const d = verts.length - 1;
    if (d <= 0) return 0;
    const v0 = verts.at(0);
    const M = Array.from({ length: d }, (_, i) =>
      Array.from({ length: d }, (_, j) => verts.at(i + 1).at(j) - v0.at(j))
    );
    let det = 1;
    for (let col = 0; col < d; col++) {
      let piv = col;
      for (let r = col + 1; r < d; r++) if (Math.abs(M.at(r).at(col)) > Math.abs(M.at(piv).at(col))) piv = r;
      if (Math.abs(M.at(piv).at(col)) < 1e-14) return 0;
      if (piv !== col) { const t = M.at(col); M.splice(col, 1, M.at(piv)); M.splice(piv, 1, t); det = -det; }
      det *= M.at(col).at(col);
      for (let r = col + 1; r < d; r++) {
        const f = M.at(r).at(col) / M.at(col).at(col);
        for (let c = col; c < d; c++) M.at(r).splice(c, 1, M.at(r).at(c) - f * M.at(col).at(c));
      }
    }
    return Math.abs(det);
  }

  function makeDefaultNdSphereGeometry(dim, customId) {
    if (!Number.isInteger(dim) || dim < 1 || dim > DEFAULT_LIMITS.maxDim) {
      throw new KernelError("BAD_GEOMETRY", "dim must be an integer from 1 to " + DEFAULT_LIMITS.maxDim);
    }
    const EPS_PAIR = 1e-7, EPS_CONT = 1e-7;
    const axisNames = Array.of("x", "y", "z", "w");
    const axes = Array.from({ length: dim }, (_, i) => ({
      name: i < 4 ? axisNames.at(i) : "x" + i, kind: "spatial", weight: 1, unit: null
    }));
    function normDiff(a, b) {
      let s = 0;
      for (let d = 0; d < dim; d++) { const v = a.at(d) - b.at(d); s += v * v; }
      return Math.sqrt(s);
    }
    function halfExtentsOf(p, d) {
      if (Array.isArray(p.halfExtents) && p.halfExtents.length === d) return p.halfExtents;
      const R = isNum(p.R) ? p.R : 1;
      return new Array(d).fill(R);
    }
    function simplexClearance(pt, r, verts) {
      const d = pt.length;
      if (!Array.isArray(verts) || verts.length !== d + 1) return -Infinity;
      const v0 = verts.at(0);
      const A = Array.from({ length: d }, (_, row) =>
        Array.from({ length: d }, (_, col) => verts.at(col + 1).at(row) - v0.at(row))
      );
      const rhs = Array.from({ length: d }, (_, row) => pt.at(row) - v0.at(row));
      const w = solveLinear(A, rhs);
      if (!w) return -Infinity;
      let w0 = 1;
      for (let i = 0; i < d; i++) w0 -= w.at(i);
      const bary = Array.of(w0).concat(w);
      let inside = true;
      for (let i = 0; i <= d; i++) if (bary.at(i) < -1e-12) inside = false;
      let minFacetDist = Infinity;
      for (let f = 0; f <= d; f++) {
        const base = verts.at(f === 0 ? 1 : 0);
        const basis = Array.of();
        for (let k = 0; k <= d; k++) {
          if (k === f || k === (f === 0 ? 1 : 0)) continue;
          const vec = Array.from({ length: d }, (_, c) => verts.at(k).at(c) - base.at(c));
          for (let b = 0; b < basis.length; b++) {
            let dot = 0;
            for (let c = 0; c < d; c++) dot += vec.at(c) * basis.at(b).at(c);
            for (let c = 0; c < d; c++) vec.splice(c, 1, vec.at(c) - dot * basis.at(b).at(c));
          }
          const nrm = Math.sqrt(vec.reduce((acc, x) => acc + x * x, 0));
          if (nrm > 1e-14) basis.push(vec.map(x => x / nrm));
        }
        const opp = verts.at(f);
        const nVec = Array.from({ length: d }, (_, c) => base.at(c) - opp.at(c));
        for (let b = 0; b < basis.length; b++) {
          let dot = 0;
          for (let c = 0; c < d; c++) dot += nVec.at(c) * basis.at(b).at(c);
          for (let c = 0; c < d; c++) nVec.splice(c, 1, nVec.at(c) - dot * basis.at(b).at(c));
        }
        const nLen = Math.sqrt(nVec.reduce((acc, x) => acc + x * x, 0)) || 1;
        let signed = 0;
        for (let c = 0; c < d; c++) signed += (pt.at(c) - base.at(c)) * (nVec.at(c) / nLen);
        minFacetDist = Math.min(minFacetDist, -signed);
      }
      return (inside ? minFacetDist : -Math.abs(minFacetDist)) - r;
    }

    function sdfSample(pt, r, p) {
      const d = pt.length, grid = p.sdf, dims = p.dims, origin = p.origin, sp = p.spacing;
      if (!Array.isArray(grid) || !Array.isArray(dims) || !Array.isArray(origin) || !isNum(sp) || sp <= 0) return -Infinity;
      let cells = 1;
      for (let k = 0; k < d; k++) { if (!(Number.isInteger(dims.at(k)) && dims.at(k) >= 2)) return -Infinity; cells *= dims.at(k); }
      if (grid.length !== cells) return -Infinity;
      const idx = new Array(d), frac = new Array(d);
      for (let k = 0; k < d; k++) {
        const u = (pt.at(k) - origin.at(k)) / sp;
        if (u < 0 || u > dims.at(k) - 1) return -Infinity;
        const i0 = Math.min(dims.at(k) - 2, Math.max(0, Math.floor(u)));
        idx.splice(k, 1, i0);
        frac.splice(k, 1, u - i0);
      }
      const strides = new Array(d).fill(1);
      for (let k = d - 2; k >= 0; k--) strides.splice(k, 1, strides.at(k + 1) * dims.at(k + 1));
      const corners = 1 << d;
      let val = 0;
      for (let mask = 0; mask < corners; mask++) {
        let w = 1, flat = 0;
        for (let k = 0; k < d; k++) {
          const bit = (mask >> k) & 1;
          w *= bit ? frac.at(k) : (1 - frac.at(k));
          flat += (idx.at(k) + bit) * strides.at(k);
        }
        val += w * grid.at(flat);
      }
      return -val - r;
    }
    function regionClearance(pt, r, kind, params) {
      const d = pt.length;
      if (kind === "hyperball") return params.R - (Math.sqrt(pt.reduce((s, x) => s + x * x, 0)) + r);
      if (kind === "hyperbox") {
        const he = halfExtentsOf(params, d);
        let m = Infinity;
        for (let k = 0; k < d; k++) m = Math.min(m, he.at(k) - r - Math.abs(pt.at(k)));
        return m;
      }
      if (kind === "prism") {
        const ax = isInt(params.axis) && params.axis < d ? params.axis : d - 1;
        const halfH = (isNum(params.height) ? params.height : 1) * 0.5;
        const axialClear = halfH - r - Math.abs(pt.at(ax));
        const subPt = pt.filter((_, k) => k !== ax);
        const base = params.base || { kind: "hyperball", params: { R: 1 } };
        return Math.min(axialClear, regionClearance(subPt, r, base.kind, base.params));
      }
      if (kind === "simplex") return simplexClearance(pt, r, params.vertices);
      if (kind === "mesh" || kind === "sdf") return sdfSample(pt, r, params);
      throw new KernelError("UNSUPPORTED_CONTAINER", "unknown container kind " + kind);
    }
    function regionMeasure(kind, params, d) {
      if (kind === "hyperball") return ndBallVol(d, params.R);
      if (kind === "hyperbox") {
        const he = halfExtentsOf(params, d);
        let prod = 1;
        for (let k = 0; k < d; k++) prod *= 2 * he.at(k);
        return prod;
      }
      if (kind === "prism") {
        const base = params.base || { kind: "hyperball", params: { R: 1 } };
        return (isNum(params.height) ? params.height : 1) * regionMeasure(base.kind, base.params, d - 1);
      }
      if (kind === "simplex") {
        let fact = 1;
        for (let k = 2; k <= d; k++) fact *= k;
        return simplexDet(params.vertices) / fact;
      }
      if (kind === "mesh" || kind === "sdf") {
        const grid = params.sdf || Array.of(), sp = params.spacing || 1;
        let insideCnt = 0;
        for (let i = 0; i < grid.length; i++) if (grid.at(i) <= 0) insideCnt++;
        return insideCnt * Math.pow(sp, d);
      }
      return 0;
    }

    function regionBounds(kind, params, d) {
      if (kind === "hyperball") { const R = params.R; return { min: new Array(d).fill(-R), max: new Array(d).fill(R) }; }
      if (kind === "hyperbox") { const he = halfExtentsOf(params, d); return { min: he.map(v => -v), max: he.slice() }; }
      if (kind === "prism") {
        const ax = isInt(params.axis) && params.axis < d ? params.axis : d - 1;
        const halfH = (isNum(params.height) ? params.height : 1) * 0.5;
        const base = params.base || { kind: "hyperball", params: { R: 1 } };
        const bb = regionBounds(base.kind, base.params, d - 1);
        const mn = bb.min.slice(), mx = bb.max.slice();
        mn.splice(ax, 0, -halfH); mx.splice(ax, 0, halfH);
        return { min: mn, max: mx };
      }
      if (kind === "simplex") {
        const verts = params.vertices || Array.of();
        const mn = new Array(d).fill(Infinity), mx = new Array(d).fill(-Infinity);
        for (const v of verts) for (let k = 0; k < d; k++) { mn.splice(k, 1, Math.min(mn.at(k), v.at(k))); mx.splice(k, 1, Math.max(mx.at(k), v.at(k))); }
        return { min: mn, max: mx };
      }
      const dims = params.dims || new Array(d).fill(1), origin = params.origin || new Array(d).fill(0), sp = params.spacing || 1;
      return { min: origin.slice(), max: origin.map((o, k) => o + (dims.at(k) - 1) * sp) };
    }
    function regionScale(kind, params, s) {
      const p = Object.assign({}, params);
      if (kind === "hyperball") p.R = params.R * s;
      else if (kind === "hyperbox") {
        if (Array.isArray(params.halfExtents)) p.halfExtents = params.halfExtents.map(v => v * s);
        if (isNum(params.R)) p.R = params.R * s;
      } else if (kind === "prism") {
        p.height = (isNum(params.height) ? params.height : 1) * s;
        if (params.base) p.base = Object.assign({}, params.base, { params: regionScale(params.base.kind, params.base.params, s) });
      } else if (kind === "simplex" && Array.isArray(params.vertices)) {
        p.vertices = params.vertices.map(v => v.map(x => x * s));
      } else if (kind === "mesh" || kind === "sdf") {
        if (isNum(params.spacing)) p.spacing = params.spacing * s;
        if (Array.isArray(params.origin)) p.origin = params.origin.map(o => o * s);
        if (Array.isArray(params.sdf)) p.sdf = params.sdf.map(v => v * s);
      }
      return p;
    }
    const mkContainerKind = (k, schema) => ({
      paramsSchema: schema,
      bounds(c) { return regionBounds(k, c.params, dim); },
      freeMeasure(c) {
        let vol = regionMeasure(k, c.params, dim);
        if (Array.isArray(c.holes)) for (const h of c.holes) vol -= regionMeasure(h.kind, h.params, dim);
        return Math.max(0, vol);
      },
      scale(c, s) { return Object.assign({}, c, { params: regionScale(k, c.params, s) }); },
      enclose(units) {
        if (!units.length) return { kind: "hyperball", dim, params: { R: 1 }, holes: Array.of(), inset: 0 };
        let cx = new Array(dim).fill(0);
        for (const u of units) for (let d = 0; d < dim; d++) cx.splice(d, 1, cx.at(d) + u.coords.at(d));
        cx = cx.map(v => v / units.length);
        let maxR = 0;
        for (const u of units) maxR = Math.max(maxR, normDiff(u.coords, cx) + u.params.r);
        return { kind: "hyperball", dim, params: { R: maxR }, holes: Array.of(), inset: 0 };
      }
    });

    return {
      id: customId || (dim === 3 ? "default_nd_sphere_geometry" : "nd_sphere_" + dim + "d"),
      apiVersion: KERNEL_API, dim, axes,
      orientation: { kind: "none", length: 0 },
      shapes: { sphere: { paramsSchema: { r: "number>0" }, pairsWith: Array.of("sphere") } },
      epsilon: { pair: EPS_PAIR, container: EPS_CONT },
      packSchema: { paramNames: Array.of("r") },
      exact: true, clearanceError: 0,
      validateUnit(u) {
        const e = Array.of();
        if (!u || !Array.isArray(u.coords) || u.coords.length !== dim) e.push("BAD_COORDS");
        else if (!u.coords.every(isNum)) e.push("NON_FINITE");
        if (!u || u.shape !== "sphere") e.push("BAD_SHAPE");
        if (!u || !isPlain(u.params) || !isNum(u.params.r) || !(u.params.r > 0)) e.push("BAD_PARAMS");
        if (u && u.orientation !== null && u.orientation !== undefined) e.push("BAD_ORIENTATION");
        return e;
      },
      canonicalize(u) {
        return { id: u.id, coords: u.coords.map(zeroFix), orientation: null, shape: "sphere", params: { r: zeroFix(u.params.r) } };
      },
      bounds(u, margin) {
        const m = (margin || 0) + u.params.r;
        return { min: u.coords.map(c => c - m), max: u.coords.map(c => c + m) };
      },
      clearance(a, b) { return normDiff(a.coords, b.coords) - (a.params.r + b.params.r); },
      isSeparated(a, b, tol) {
        const thr = ((a.params.r + b.params.r) + tol) - EPS_PAIR;
        return !(normDiff(a.coords, b.coords) < thr);
      },
      containerClearance(u, c) {
        if (!c) return Infinity;
        const rEff = u.params.r + (c.inset || 0);
        let s = regionClearance(u.coords, rEff, c.kind, c.params);
        if (Array.isArray(c.holes)) {
          for (const h of c.holes) {
            const at = h.params.center;                 // optional translation of the hole
            const rel = Array.isArray(at) ? u.coords.map((x, k) => x - at.at(k)) : u.coords;
            const hClear = regionClearance(rel, 0, h.kind, h.params);
            s = Math.min(s, -hClear - u.params.r - (h.margin || 0));
          }
        }
        return Number.isNaN(s) ? -Infinity : s;        // malformed params must never accept
      },
      isContained(u, c) { return !c ? true : !(this.containerClearance(u, c) < -EPS_CONT); },
      measure(u) { return ndBallVol(dim, u.params.r); },
      logMeasure(u) { return ndBallLogVol(dim, u.params.r); },
      containers: {
        hyperball: mkContainerKind("hyperball", { R: "number>0" }),
        hyperbox: mkContainerKind("hyperbox", { halfExtents: "array|null", R: "number|null" }),
        prism: mkContainerKind("prism", { base: "object", height: "number>0", axis: "int|null" }),
        simplex: mkContainerKind("simplex", { vertices: "array" }),
        mesh: mkContainerKind("mesh", { sdf: "array", origin: "array", spacing: "number>0", dims: "array" }),
        sdf: mkContainerKind("sdf", { sdf: "array", origin: "array", spacing: "number>0", dims: "array" })
      }
    };
  }
  registerGeometry(makeDefaultNdSphereGeometry(3, "default_nd_sphere_geometry"));
  alwaysDefined.add(getGeometry("default_nd_sphere_geometry"));


  // Fallback accept/reject tests for geometries that do not supply isSeparated / isContained.
  // A distance that is not a number is never accepted, whatever form the geometry's own test takes (contract 3.2).
  // Infinity is a number here: it states that two units never touch.
  // A geometry can say of itself, with alwaysNumber: true, that every distance it gives is a number. It then vouches for its distances: they are
  // not probed either (see unsoundWith). Those that come with PlayCED do, and have tests of their own.
  function undefinedDistance(g, a, b) { return !alwaysDefined.has(g) && g.alwaysNumber !== true && Number.isNaN(Number(g.clearance(a, b))); }
  function undefinedContainment(g, u, c) { return !!c && !alwaysDefined.has(g) && g.alwaysNumber !== true && Number.isNaN(Number(g.containerClearance(u, c))); }
  function separated(g, a, b, tol) {
    if (g.isSeparated) return g.isSeparated(a, b, tol) && !undefinedDistance(g, a, b);
    const eps = g.epsilon ? g.epsilon.pair : 0;
    return g.clearance(a, b) >= tol - eps;
  }
  // A geometry from outside may be wrong in two ways that would let overlaps through: its distance depends on which unit comes first, or its bounds are
  // too small, so that the search for neighbours never sees a unit that is in the way. So such a pair is asked both ways round, without the search.
  const PROBED = 64, WHOLE = 1500, vouched = (g) => alwaysDefined.has(g) || g.alwaysNumber === true;
  function unsoundWith(g, u, o, tol, seen) {        // seen: whether the search found o near u. A sentence, or ""
    if (undefinedDistance(g, o, u) || undefinedDistance(g, u, o)) return "";      // no number at all has a name of its own: DISTANCE_UNDEFINED
    const there = separated(g, o, u, tol), back = separated(g, u, o, tol);
    return there !== back ? "its distance changes when the two units change places" : !there && !seen ? "its bounds are too small: two units that overlap were not found near each other" : "";
  }
  function contained(g, u, c) {
    if (!c) return true;
    if (g.isContained) return g.isContained(u, c) && !undefinedContainment(g, u, c);
    const eps = g.epsilon ? g.epsilon.container : 0;
    return g.containerClearance(u, c) >= -eps;
  }

  // ------------------------------------------------------------------------------------------
  // Broadphase: a uniform grid over unit bounding boxes (dimension 1 to 3), brute force above.
  // Hash collisions only add candidate cells, never remove them, so no conflict is ever missed.
  // ------------------------------------------------------------------------------------------
  class GridIndex {
    constructor(dim) { this.dim = dim; this.cell = 0; this.cells = new Map(); this.big = []; this.entries = new Map(); this.mark = []; this.stamp = 0; this.on = dim <= 3; }
    _key(c0, c1, c2) { return (Math.imul(c0 | 0, 73856093) ^ Math.imul(c1 | 0, 19349663) ^ Math.imul(c2 | 0, 83492791)) | 0; }
    _span(bb) {
      const out = [], cell = this.cell;
      for (let d = 0; d < 3; d++) {
        if (d < this.dim) out.push([Math.floor(bb.min[d] / cell), Math.floor(bb.max[d] / cell)]); else out.push([0, 0]);
      }
      return out;
    }
    // Past 1e15 adding 1 to a cell number no longer changes it, so a loop over cells would never end.
    _far(s) { return s.some(r => !(Math.abs(r[0]) <= 1e15 && Math.abs(r[1]) <= 1e15)); }
    insert(id, bb) {
      if (!this.on) { this.entries.set(id, bb); return; }
      let ext = 0;
      for (let d = 0; d < this.dim; d++) ext = Math.max(ext, bb.max[d] - bb.min[d]);
      if (this.cell === 0) this.cell = Math.max(ext, 1e-9);
      else if (ext > this.cell * 4) this._rebuild(Math.max(ext, this.cell));
      this.entries.set(id, bb);
      this._add(id, bb);
    }
    _add(id, bb) {
      const s = this._span(bb);
      const n = (s[0][1] - s[0][0] + 1) * (s[1][1] - s[1][0] + 1) * (s[2][1] - s[2][0] + 1);
      if (this._far(s) || n > 4096) { this.big.push(id); return; }
      for (let a = s[0][0]; a <= s[0][1]; a++) for (let b = s[1][0]; b <= s[1][1]; b++) for (let c = s[2][0]; c <= s[2][1]; c++) {
        const k = this._key(a, b, c); let arr = this.cells.get(k); if (!arr) { arr = []; this.cells.set(k, arr); } arr.push(id);
      }
    }
    _rebuild(cell) { this.cell = cell; this.cells = new Map(); this.big = []; for (const [id, bb] of this.entries) this._add(id, bb); }
    remove(id) {
      const bb = this.entries.get(id); if (!bb) return;
      this.entries.delete(id);
      if (!this.on) return;
      const s = this._span(bb);
      this.big = this.big.filter(x => x !== id);
      if (this._far(s)) return;
      for (let a = s[0][0]; a <= s[0][1]; a++) for (let b = s[1][0]; b <= s[1][1]; b++) for (let c = s[2][0]; c <= s[2][1]; c++) {
        const arr = this.cells.get(this._key(a, b, c)); if (arr) { const i = arr.indexOf(id); if (i >= 0) arr.splice(i, 1); }
      }
    }
    // ids whose cells touch the box (a superset of the units whose boxes intersect it), ascending
    query(bb) {
      const out = [];
      if (!this.on || this.cell === 0) { for (const id of this.entries.keys()) out.push(id); return out.sort((x, y) => x - y); }
      this.stamp++;
      const s = this._span(bb);
      const total = (s[0][1] - s[0][0] + 1) * (s[1][1] - s[1][0] + 1) * (s[2][1] - s[2][0] + 1);
      if (this._far(s) || total > 65536) { for (const id of this.entries.keys()) out.push(id); return out.sort((x, y) => x - y); }
      for (let a = s[0][0]; a <= s[0][1]; a++) for (let b = s[1][0]; b <= s[1][1]; b++) for (let c = s[2][0]; c <= s[2][1]; c++) {
        const arr = this.cells.get(this._key(a, b, c)); if (!arr) continue;
        for (let i = 0; i < arr.length; i++) { const id = arr[i]; if (this.mark[id] !== this.stamp) { this.mark[id] = this.stamp; out.push(id); } }
      }
      for (const id of this.big) if (this.mark[id] !== this.stamp) { this.mark[id] = this.stamp; out.push(id); }
      return out.sort((x, y) => x - y);
    }
  }

  // ------------------------------------------------------------------------------------------
  // Adapters between the 0.3.1 shapes and the kernel shapes (pure; the page is never read here).
  // ------------------------------------------------------------------------------------------
  function containerFor(shape, R, verts) {
    if (shape === "circle") return { kind: "disk", dim: 2, params: { R: R }, holes: [], inset: 0 };
    return { kind: "polygon", dim: 2, params: { R: R, preset: shape, vertices: verts || null }, holes: [], inset: 0 };
  }
  function legacyUnitToUnit(u, id) { return { id: id === undefined ? null : id, coords: [u.x, u.y], orientation: null, shape: "disk", params: { r: u.r } }; }

  // ------------------------------------------------------------------------------------------
  // Data shapes (contracts 5.5, 5.6): Patch, Verdict, Progress, AttemptSpec validators.
  // Each returns { ok, errors: [{ op, code, message }] }. A bad op rejects the whole patch (atomic).
  // ------------------------------------------------------------------------------------------
  const ROLES = ["seed", "filler", "fixed", "proposed"];
  function hasNonFinite(v, depth) {
    if (depth === undefined) depth = 8;
    if (depth < 0) return false;
    if (typeof v === "number") return !Number.isFinite(v);
    if (Array.isArray(v)) return v.some(x => hasNonFinite(x, depth - 1));
    if (v && typeof v === "object") return Object.keys(v).some(k => hasNonFinite(v[k], depth - 1));
    return false;
  }
  function opsCap(limits, count) { return Math.min(limits.opsCeiling, Math.max(limits.maxUnits, 2 * count)); }

  // env: { geometry, getUnit(id), getMeta(id), count, limits }
  function validatePatch(patch, env) {
    const errors = [];
    const E = (op, code, message) => errors.push({ op: op, code: code, message: message });
    if (!isPlain(patch) || patch.schemaVersion !== 1 || !Array.isArray(patch.ops)) { E(-1, "BAD_SCHEMA", "a patch is { schemaVersion: 1, ops: [...] }"); return { ok: false, errors }; }
    const limits = env.limits || DEFAULT_LIMITS, g = env.geometry;
    const cap = opsCap(limits, env.count || 0);
    if (patch.ops.length > cap) { E(-1, "TOO_MANY_OPS", "a patch may hold at most " + cap + " ops here, got " + patch.ops.length); return { ok: false, errors }; }
    const gone = new Set();
    patch.ops.forEach((op, i) => {
      if (!isPlain(op) || typeof op.op !== "string") { E(i, "BAD_OP", "each op must be an object with an 'op' name"); return; }
      switch (op.op) {
        case "add": {
          if (!isPlain(op.unit)) { E(i, "BAD_UNIT", "add needs a unit object"); break; }
          if (op.unit.id !== null && op.unit.id !== undefined) { E(i, "DUPLICATE_ADD", "a proposed unit must have id null; the kernel assigns ids"); break; }
          if (hasNonFinite(op.unit)) { E(i, "NON_FINITE", "unit contains NaN or Infinity"); break; }
          if (!isPlainJson(op.unit.params, 4)) { E(i, "BAD_PARAMS", "params must be plain JSON, depth at most 4"); break; }
          const ue = g.validateUnit(op.unit);
          if (ue.length) { E(i, ue[0], "invalid unit: " + ue.join(", ")); break; }
          if (op.role !== undefined && ROLES.indexOf(op.role) < 0) E(i, "BAD_ROLE", "role must be one of " + ROLES.join(", "));
          if (op.anchor !== undefined && op.anchor !== null && !(Array.isArray(op.anchor) && op.anchor.length === g.dim && op.anchor.every(isNum))) E(i, "BAD_ANCHOR", "anchor must be null or one finite number per axis");
          break;
        }
        case "update": {
          if (!isInt(op.id)) { E(i, "UNKNOWN_ID", "update needs an integer id"); break; }
          const u = gone.has(op.id) ? undefined : env.getUnit(op.id);
          if (!u) { E(i, "UNKNOWN_ID", "no unit with id " + op.id); break; }
          const m = env.getMeta(op.id);
          if (m && m.role === "fixed") { E(i, "FIXED_UNIT", "unit " + op.id + " is fixed and cannot be changed"); break; }
          if (!isPlain(op.set)) { E(i, "BAD_OP", "update needs a 'set' object"); break; }
          const keys = Object.keys(op.set);
          if (keys.indexOf("shape") >= 0) { E(i, "SHAPE_IMMUTABLE", "shape cannot change; remove the unit and add a new one"); break; }
          if (keys.some(k => k !== "coords" && k !== "orientation" && k !== "params")) { E(i, "BAD_OP", "set may only contain coords, orientation, params"); break; }
          if (hasNonFinite(op.set)) { E(i, "NON_FINITE", "set contains NaN or Infinity"); break; }
          const merged = { id: u.id, coords: op.set.coords || u.coords, orientation: op.set.orientation === undefined ? u.orientation : op.set.orientation, shape: u.shape, params: op.set.params || u.params };
          if (op.set.params && !isPlainJson(op.set.params, 4)) { E(i, "BAD_PARAMS", "params must be plain JSON"); break; }
          const ue = g.validateUnit(merged);
          if (ue.length) E(i, ue[0], "update would make the unit invalid: " + ue.join(", "));
          break;
        }
        case "remove": {
          if (!isInt(op.id) || gone.has(op.id) || !env.getUnit(op.id)) { E(i, "UNKNOWN_ID", "no unit with id " + op.id); break; }
          const m = env.getMeta(op.id);
          if (m && m.role === "fixed") { E(i, "FIXED_UNIT", "unit " + op.id + " is fixed and cannot be removed"); break; }
          gone.add(op.id);
          break;
        }
        case "note":
          if (typeof op.code !== "string" || !op.code) E(i, "BAD_OP", "note needs a non-empty code");
          else if (op.data !== undefined && !isPlainJson(op.data)) E(i, "BAD_OP", "note data must be plain JSON");
          break;
        case "metric":
          if (typeof op.key !== "string" || !op.key) E(i, "BAD_OP", "metric needs a key");
          else if (!(op.value === null || isNum(op.value))) E(i, "NON_FINITE", "metric value must be a finite number or null");
          break;
        default: E(i, "BAD_OP", "unknown op '" + op.op + "'");
      }
    });
    return { ok: errors.length === 0, errors };
  }

  function validateVerdict(v) {
    const errors = [], E = (code, message) => errors.push({ op: -1, code, message });
    if (!isPlain(v) || typeof v.ok !== "boolean" || !Array.isArray(v.violations)) { E("BAD_SCHEMA", "a verdict is { ok, violations: [] }"); return { ok: false, errors }; }
    let hard = false;
    v.violations.forEach((x, i) => {
      if (!isPlain(x) || typeof x.code !== "string" || !Array.isArray(x.unitIds) || !x.unitIds.every(isInt) || !isNum(x.shortfall) || x.shortfall < 0 || (x.severity !== "hard" && x.severity !== "soft"))
        E("BAD_VIOLATION", "violation " + i + " must be { code, unitIds: int[], shortfall >= 0, severity: 'hard'|'soft' }");
      else if (x.severity === "hard") hard = true;
    });
    if (errors.length === 0 && v.ok === hard) E("INCONSISTENT", "ok must be false exactly when a hard violation is present");
    return { ok: errors.length === 0, errors };
  }
  function validateProgress(p) {
    const errors = [], E = (code, message) => errors.push({ op: -1, code, message });
    if (!isPlain(p)) { E("BAD_SCHEMA", "progress must be an object"); return { ok: false, errors }; }
    for (const k of ["step", "placed", "skipped", "rejectedStreak", "attemptIndex"]) if (!isInt(p[k])) E("BAD_FIELD", k + " must be a non-negative integer");
    if (typeof p.lastOutcome !== "string") E("BAD_FIELD", "lastOutcome must be a string");
    return { ok: errors.length === 0, errors };
  }
  function validateContainer(c, dim) {
    if (c === null) return null;
    if (!isPlain(c) || typeof c.kind !== "string" || !isPlain(c.params)) return "container must be null or { kind, dim, params, holes, inset }";
    if (c.dim !== undefined && c.dim !== dim) return "container dim does not match the geometry";
    if (c.holes !== undefined && !Array.isArray(c.holes)) return "holes must be a list";
    if (c.inset !== undefined && !(isNum(c.inset) && c.inset >= 0)) return "inset must be a finite number >= 0";
    return null;
  }
  function validateAttemptSpec(s, dim) {
    const errors = [], E = (code, message) => errors.push({ op: -1, code, message });
    if (!isPlain(s)) { E("BAD_SCHEMA", "an attempt spec is an object"); return { ok: false, errors }; }
    if (typeof s.label !== "string") E("BAD_FIELD", "label must be a string");
    if (s.container === undefined) E("BAD_FIELD", "container must be a container or null");
    else { const ce = validateContainer(s.container, dim === undefined ? (s.container && s.container.dim) : dim); if (ce) E("BAD_CONTAINER", ce); }
    if (!(s.countLimit === null || isInt(s.countLimit))) E("BAD_FIELD", "countLimit must be null or a non-negative integer");
    if (!isPlain(s.overrides) || !isPlainJson(s.overrides)) E("BAD_FIELD", "overrides must be free-form plain JSON (an object)");
    return { ok: errors.length === 0, errors };
  }

  // ------------------------------------------------------------------------------------------
  // Run state and the copy-on-write Overlay. Units are treated as immutable: an update makes a new object,
  // so a rollback leaves the committed state byte-identical.
  // ------------------------------------------------------------------------------------------
  class RunState {
    constructor(geometry, limits) {
      this.g = geometry; this.limits = limits; this.entries = []; this.byId = new Map(); this.nextId = 0; this.nextIndex = 0; this.alive = 0;
      this.grid = new GridIndex(geometry.dim);
    }
    unit(id) { const e = this.byId.get(id); return e && e.alive ? e.unit : undefined; }
    meta(id) { const e = this.byId.get(id); return e && e.alive ? e.meta : undefined; }
    recent(k) { const out = []; for (let i = this.entries.length - 1; i >= 0 && out.length < k; i--) if (this.entries[i].alive) out.push(this.entries[i].unit.id); return out; }
    units() { const out = []; for (const e of this.entries) if (e.alive) out.push(e.unit); return out; }
    metas() { const out = []; for (const e of this.entries) if (e.alive) out.push(e.meta); return out; }
    addCommitted(unit, meta) {
      const e = { unit, meta, alive: true }; this.entries.push(e); this.byId.set(unit.id, e); this.alive++;
      this.grid.insert(unit.id, this.g.bounds(unit, 0));
    }
    updateCommitted(id, unit, meta) { const e = this.byId.get(id); this.grid.remove(id); e.unit = unit; if (meta) e.meta = meta; this.grid.insert(id, this.g.bounds(unit, 0)); }
    removeCommitted(id) { const e = this.byId.get(id); e.alive = false; this.alive--; this.grid.remove(id); }
    snapshot() { return JSON.stringify({ n: this.nextId, i: this.nextIndex, e: this.entries.map(e => [e.alive, e.unit, e.meta]) }); }
  }

  class Overlay {
    constructor(state) { this.s = state; this.adds = []; this.upd = new Map(); this.updMeta = new Map(); this.rem = new Set(); this.notes = []; this.metrics = {}; this.nextId = state.nextId; this.nextIndex = state.nextIndex; }
    unit(id) {
      if (this.rem.has(id)) return undefined;
      if (this.upd.has(id)) return this.upd.get(id);
      for (const a of this.adds) if (a.unit.id === id) return a.unit;
      return this.s.unit(id);
    }
    meta(id) {
      if (this.rem.has(id)) return undefined;
      if (this.updMeta.has(id)) return this.updMeta.get(id);
      for (const a of this.adds) if (a.unit.id === id) return a.meta;
      return this.s.meta(id);
    }
    has(id) { return this.unit(id) !== undefined; }
    count() { return this.s.alive + this.adds.length - this.rem.size; }
    env() { return { geometry: this.s.g, getUnit: (id) => this.unit(id), getMeta: (id) => this.meta(id), count: this.count(), limits: this.s.limits }; }
    // Adds a proposed unit as the pending candidate (not a patch op: the kernel does this after Propose).
    addCandidate(unit, extra) {
      const g = this.s.g; const ue = g.validateUnit(unit);
      if (ue.length) throw new KernelError("BAD_UNIT", "proposed unit is invalid: " + ue.join(", "));
      const id = this.nextId++;
      const u = g.canonicalize(Object.assign({}, unit, { id }));
      const meta = Object.assign({ id, index: this.nextIndex++, gen: 0, role: "proposed", anchor: null, moved: {}, n: null, formula: null }, extra || {}, { id });
      this.adds.push({ unit: u, meta });
      return id;
    }
    // Atomic: validate the whole patch first, then apply every op. Returns { ok, errors }.
    apply(patch, source) {
      const v = validatePatch(patch, this.env());
      if (!v.ok) return v;
      const g = this.s.g;
      for (const op of patch.ops) {
        if (op.op === "add") {
          const id = this.nextId++;
          const u = g.canonicalize(Object.assign({}, op.unit, { id }));
          this.adds.push({ unit: u, meta: { id, index: this.nextIndex++, gen: op.gen || 0, role: op.role || "proposed", tags: op.tags, anchor: op.anchor || null, moved: {}, n: op.n === undefined ? null : op.n, formula: op.formula || null } });
        } else if (op.op === "update") {
          const old = this.unit(op.id), m = this.meta(op.id);
          const merged = { id: old.id, coords: op.set.coords ? op.set.coords.slice() : old.coords, orientation: op.set.orientation === undefined ? old.orientation : op.set.orientation, shape: old.shape, params: op.set.params ? jsonClone(op.set.params) : old.params };
          const nu = g.canonicalize(merged);
          let d = 0; for (let k = 0; k < old.coords.length; k++) d += (nu.coords[k] - old.coords[k]) * (nu.coords[k] - old.coords[k]);
          const nm = Object.assign({}, m, { moved: Object.assign({}, m.moved) }); if (source) nm.moved[source] = (nm.moved[source] || 0) + Math.sqrt(d);
          const ai = this.adds.findIndex(a => a.unit.id === op.id);
          if (ai >= 0) this.adds[ai] = { unit: nu, meta: nm }; else { this.upd.set(op.id, nu); this.updMeta.set(op.id, nm); }
        } else if (op.op === "remove") {
          const ai = this.adds.findIndex(a => a.unit.id === op.id);
          if (ai >= 0) this.adds.splice(ai, 1); else { this.rem.add(op.id); this.upd.delete(op.id); this.updMeta.delete(op.id); }
        } else if (op.op === "note") this.notes.push({ code: op.code, data: op.data === undefined ? null : op.data, source });
        else if (op.op === "metric") this.metrics[op.key] = op.value;
      }
      return { ok: true, errors: [] };
    }
    commit() {
      const s = this.s, out = { added: [], updated: [], removed: [] };
      for (const a of this.adds) { s.addCommitted(a.unit, a.meta); out.added.push(a.unit.id); }
      for (const [id, u] of this.upd) { s.updateCommitted(id, u, this.updMeta.get(id)); out.updated.push(id); }
      for (const id of this.rem) { s.removeCommitted(id); out.removed.push(id); }
      s.nextId = this.nextId; s.nextIndex = this.nextIndex;
      out.notes = this.notes; out.metrics = this.metrics;
      this.adds = []; this.upd = new Map(); this.updMeta = new Map(); this.rem = new Set();
      return out;
    }
    rollback() { this.adds = []; this.upd = new Map(); this.updMeta = new Map(); this.rem = new Set(); this.notes = []; this.metrics = {}; this.nextId = this.s.nextId; this.nextIndex = this.s.nextIndex; }
  }

  // ------------------------------------------------------------------------------------------
  // Stage registry (contracts 5.1-5.4). Handlers are pure and stateless: they read a read-only view and
  // return data (a Patch, a Verdict, a proposed unit). The registry is snapshotted when a run starts.
  // ------------------------------------------------------------------------------------------
  const STAGE_NAMES = ["seed", "propose", "adjust", "validate", "finalize"];
  const stageRegistry = {}; STAGE_NAMES.forEach(s => { stageRegistry[s] = new Map(); });
  function registerStageImpl(stage, handler, opts, builtin) {
    if (STAGE_NAMES.indexOf(stage) < 0) throw new KernelError("BAD_STAGE", "stage must be one of " + STAGE_NAMES.join(", "));
    if (typeof handler !== "function") throw new KernelError("BAD_STAGE", "handler must be a function");
    const o = opts || {};
    if (typeof o.id !== "string" || !o.id) throw new KernelError("BAD_STAGE", "opts.id must be a non-empty string");
    if (o.apiVersion !== undefined && o.apiVersion !== KERNEL_API) throw new KernelError("BAD_STAGE", "apiVersion must be " + KERNEL_API);
    if (o.order !== undefined && !isNum(o.order)) throw new KernelError("BAD_STAGE", "order must be a number");
    if (o.allows !== undefined && typeof o.allows !== "function") throw new KernelError("BAD_STAGE", "allows must be a function that returns the overlap the stage may leave");
    if (o.params !== undefined && typeof o.params !== "function") throw new KernelError("BAD_STAGE", "params must be a function that returns the stage's settings");
    const scope = o.scope || "step";
    if (stage === "adjust" && scope !== "step" && scope !== "settle") throw new KernelError("BAD_STAGE", "adjust scope must be 'step' or 'settle'");
    // Re-registering an id replaces it, so a hot reload never duplicates a stage.
    stageRegistry[stage].set(o.id, { id: o.id, stage, order: o.order === undefined ? 100 : o.order, scope, handler, apiVersion: KERNEL_API, meta: o.meta || {}, params: o.params || null, allows: o.allows || null, trusted: !!builtin, optIn: !!builtin || o.optIn === true });      // optIn: only runs when a request names it
    return o.id;
  }
  function registerStage(stage, handler, opts) { return registerStageImpl(stage, handler, opts, false); }
  function unregisterStage(stage, id) { return stageRegistry[stage] ? stageRegistry[stage].delete(id) : false; }
  function listStages() { const out = {}; STAGE_NAMES.forEach(s => { out[s] = [...stageRegistry[s].values()].map(e => ({ id: e.id, order: e.order, scope: e.scope, builtin: e.optIn })); }); return out; }
  const byOrder = (a, b) => (a.order - b.order) || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
  // stack: undefined = every registered non-built-in handler, ordered by (order, id);
  //        { seed: [ids], propose: [ids], adjust: [ids], validate: [ids], finalize: [ids] } = exactly these, in this order.
  function snapshotRegistry(stack) {
    const out = {};
    for (const s of STAGE_NAMES) {
      let list;
      if (stack && stack[s]) list = stack[s].map(id => { const e = stageRegistry[s].get(id); if (!e) throw new KernelError("UNKNOWN_STAGE", "no " + s + " stage registered as " + id); return e; });
      else if (stack) list = [];
      else list = [...stageRegistry[s].values()].filter(e => !e.optIn).sort(byOrder);
      out[s] = list.slice();
    }
    return out;
  }

  // Stage settings are read once when a run starts, handed to every handler call as ctx.params, and saved in the
  // Blueprint. `given` holds saved settings, so a recompute uses those and not the ones on screen.
  // Settings that cannot be read are left out: the stage gets {} and the Blueprint does not claim to hold them.
  function resolveStageParams(snap, given) {
    const out = {};
    for (const s of STAGE_NAMES) for (const e of snap[s]) {
      if (given && isPlain(given[e.id])) { out[e.id] = jsonClone(given[e.id]); continue; }
      let p = null;
      try { p = e.params ? e.params() : e.meta.params; } catch (err) { p = null; }
      if (isPlain(p) && isPlainJson(p)) out[e.id] = jsonClone(p);
    }
    return out;
  }

  // The overlap a settle stage may leave on purpose, with these settings: { pair, filler } lengths, or null for none.
  function stageAllowance(e, params, cfg) {
    if (!e.allows) return null;
    let a = null; try { a = e.allows(jsonClone(params || {}), jsonClone(isPlainJson(cfg.legacy) ? cfg.legacy : {})); } catch (err) { return null; }
    const len = (v) => isNum(v) && v > 0 ? v : 0;
    return a && (len(a.pair) || len(a.filler)) ? { pair: len(a.pair), filler: len(a.filler) } : null;
  }
  // The tolerances a finished layout is judged by: the run's own, widened by what its stages say they may leave.
  function layoutTolerance(bp) {
    const c = bp.config || {}, out = { pair: isNum(c.tolerance) ? c.tolerance : 0 };
    out.filler = isNum(c.fillerTolerance) ? c.fillerTolerance : out.pair;
    for (const e of Array.isArray(bp.constraintStack) ? bp.constraintStack : []) if (isPlain(e.allows)) {
      if (isNum(e.allows.pair)) out.pair = Math.min(out.pair, -e.allows.pair);
      if (isNum(e.allows.filler)) out.filler = Math.min(out.filler, -e.allows.filler);
    }
    return out;
  }

  const solverModes = new Map();
  function registerSolverMode(mode) {
    const bad = (m) => { throw new KernelError("BAD_SOLVER_MODE", "registerSolverMode: " + m); };
    if (!mode || typeof mode.id !== "string" || !mode.id) bad("id must be a non-empty string");
    if (mode.apiVersion !== KERNEL_API) bad("apiVersion must be " + KERNEL_API);
    for (const m of ["begin", "shouldContinue", "adjustTarget", "selectWinner"]) if (typeof mode[m] !== "function") bad("missing method " + m);
    if (["none", "units", "containerScale"].indexOf(mode.free) < 0) bad("free must be 'none', 'units' or 'containerScale'");
    if (["independent", "sequential"].indexOf(mode.parallelism) < 0) bad("parallelism must be 'independent' or 'sequential'");
    solverModes.set(mode.id, mode); return mode.id;
  }
  function getSolverMode(id) { const m = solverModes.get(id); if (!m) throw new KernelError("UNKNOWN_SOLVER_MODE", "no solver mode registered as " + id); return m; }

  // ------------------------------------------------------------------------------------------
  // Efficiency exactly as 0.3.1 computes it: units summed in creation order, then divided by the container area
  // (bounded) or by the area of the 0.3.1 enclosing circle (unbounded).
  // ------------------------------------------------------------------------------------------
  function measureEta(g, units, container) {
    const overflow = { eta: null, overflow: true };
    let packed = 0;
    for (const u of units) {
      const measure = g.measure(u);
      if (!isNum(measure)) return overflow;
      packed += measure;
      if (!isNum(packed)) return overflow;
    }
    let area;
    if (container) {
      area = g.containers[container.kind].freeMeasure(container);
    } else if (typeof g.enclosingMeasure === "function") {
      const enclosing = g.enclosingMeasure(units);
      area = enclosing && enclosing.area;
    } else {
      return { eta: null, overflow: false };
    }
    if (!isNum(area)) return overflow;
    if (area <= 0) return { eta: 0, overflow: false };
    const eta = packed / area;
    return isNum(eta) ? { eta, overflow: false } : overflow;
  }
  function computeEta(g, units, container) {
    return measureEta(g, units, container).eta;
  }
  function hashUnits(units) { return hash64(JSON.stringify(units.map(u => u.orientation ? [u.id, u.coords, u.shape, u.params, u.orientation] : [u.id, u.coords, u.shape, u.params]))); }

  // ------------------------------------------------------------------------------------------
  // The attempt runner: Seed, then per step Propose -> Adjust(step) -> Validate -> commit, then Adjust(settle) at
  // finish. Each step is a transaction on an Overlay: it commits whole or rolls back whole.
  // ------------------------------------------------------------------------------------------
  function createAttemptRunner(req) {
    const g = (req.geometry && typeof req.geometry === "object") ? req.geometry : getGeometry(req.geometry || "default_circle_geometry");
    const container = req.container === undefined ? null : req.container;
    const cfg = req.config || {};
    const limits = Object.assign({}, DEFAULT_LIMITS, req.limits || {});
    const tol = isNum(cfg.tolerance) ? cfg.tolerance : 0;
    const attemptIndex = isInt(req.attemptIndex) ? req.attemptIndex : 1;
    const stack = req.stack === "legacy" ? legacyStack(cfg.legacy || {}) : req.stack;
    const snap = snapshotRegistry(stack);       // registry snapshot: later registrations only affect later runs
    const stageParams = resolveStageParams(snap, req.stageParams), badParams = [];
    for (const s of STAGE_NAMES) for (const e of snap[s]) if (e.params && !stageParams[e.id]) badParams.push({ code: "BAD_STAGE_PARAMS", stage: e.id });
    const strict = !!req.strict;
    const state = new RunState(g, limits);
    const disabled = new Set(), streak = new Map(), notes = Array.of();
    const recEv = !!req.recordEvents;
    const evLevel = (req.eventLevel === "verbose" || req.eventLevel === "standard") ? req.eventLevel : "minimal";
    const evList = Array.of();
    const emitEv = (type, stepN, data) => { if (recEv) evList.push({ attempt: attemptIndex, step: stepN, type, data }); };
    let n = isInt(cfg.firstN) ? cfg.firstN : 1;
    // Every remark goes to the caller and into the event log. The log holds plain data only, so a plugin's remark that
    // cannot be saved is logged as unreadable instead of spoiling the whole record.
    const note = (x) => {
      notes.push(x);
      if (!recEv) return;
      const data = {};
      for (const k of Object.keys(x)) if (k !== "code" && x[k] !== undefined && x[k] !== null) data[k] = x[k];
      let safe = null;
      try { safe = checkJsonShape(data) === null ? JSON.parse(canonicalJson(data)) : null; } catch (e) { safe = null; }
      const code = String(x.code).slice(0, 200);
      emitEv("note", n, { code: LONE_SURROGATE.test(code) ? "UNREADABLE_CODE" : code, data: safe || (x.stage ? { stage: x.stage, unreadable: true } : { unreadable: true }) });
    };
    badParams.forEach(note);
    const progress = { step: 0, placed: 0, skipped: 0, rejectedStreak: 0, lastOutcome: "start", attemptIndex: attemptIndex, n: n, count: 0, terminal: false };
    const skippedSteps = [];
    let terminal = null, halted = null, pairChecks = 0, finished = false, rEff = null;

    const copyU = (u) => Object.freeze({ id: u.id, coords: Object.freeze(u.coords.slice()), orientation: u.orientation, shape: u.shape, params: Object.freeze(Object.assign({}, u.params)) });
    const copyM = (m) => Object.freeze(Object.assign({}, m));
    const bump = () => { if (++pairChecks > limits.maxPairChecks) throw new KernelError("PAIR_BUDGET", "more than " + limits.maxPairChecks + " pair checks in one run; reduce the unit count or use a smaller region"); };
    const margin = () => Math.max(0, tol) + (g.epsilon ? g.epsilon.pair : 0);
    let undefinedSeen = false;                   // in this step: a pair whose distance is not a number
    function conflictIds(u, t, excludeId, firstOnly) {
      const ids = state.grid.query(g.bounds(u, Math.max(0, t) + (g.epsilon ? g.epsilon.pair : 0))), out = [];
      for (let i = 0; i < ids.length; i++) {
        const id = ids[i]; if (id === excludeId) continue;
        const o = state.unit(id); if (!o) continue;
        bump();
        if (!separated(g, o, u, t)) { if (undefinedDistance(g, o, u)) undefinedSeen = true; out.push(id); if (firstOnly) return out; }
      }
      return out;
    }
    function mkView(stepN, ov, candId, trusted) {
      const v = {
        dim: g.dim, container: container, contains: u => contained(g, u, container), config: cfg, step: stepN, attemptIndex: attemptIndex, count: state.alive, geometry: g,
        unit: (id) => { const u = ov ? ov.unit(id) : state.unit(id); return u ? copyU(u) : undefined; },
        meta: (id) => { const m = ov ? ov.meta(id) : state.meta(id); return m ? copyM(m) : undefined; },
        neighbors: (u, mg) => state.grid.query(g.bounds(u, mg || 0)).filter(id => id !== candId),
        recent: (k) => state.recent(k),
        candidate: (candId === null || candId === undefined || !ov) ? null : { id: candId, unit: copyU(ov.unit(candId)), meta: copyM(ov.meta(candId)) },
      };
      if (trusted) v.internal = { g, state, container, tol, units: () => state.units(), conflicts: (u, t, ex, first) => conflictIds(u, t === undefined ? tol : t, ex, first), contained: (u) => contained(g, u, container), sample: recEv && evLevel === "verbose" ? (data) => emitEv("settle.iter", stepN, data) : null };
      return v;
    }
    function mkCtx(entry, stepN) {
      return { rng: makeRng(cfg.seed | 0, attemptIndex, stepN, entry.id), tolerance: tol, fillerTolerance: cfg.legacy && cfg.legacy.fullGap ? tol : tol * 0.15, limits: limits, params: jsonClone(stageParams[entry.id] || {}), log: (code, data) => { note({ code, stage: entry.id, data: data === undefined ? null : data }); } };
    }
    // Calls a handler. A KernelHalt stops the run. Any other error is recorded; three in a row disable the handler.
    function call(entry, view, ctx) {
      if (disabled.has(entry.id)) return {};
      try { const value = entry.handler(view, ctx); streak.set(entry.id, 0); return { value }; }
      catch (e) {
        if (e instanceof KernelHalt) throw e;
        if (strict) throw e;
        const c = (streak.get(entry.id) || 0) + 1; streak.set(entry.id, c); if (c >= 3) disabled.add(entry.id);
        note({ code: "HANDLER_ERROR", stage: entry.id, message: String(e && e.message || e) });
        return { error: e };
      }
    }

    function seed() {
      const ov = new Overlay(state);
      for (const e of snap.seed) {
        const r = call(e, mkView(0, ov, null, e.trusted), mkCtx(e, 0));
        if (r.value) {
          const res = ov.apply(r.value, e.id);
          if (!res.ok) throw new KernelError("PATCH_REJECTED", "seed patch from " + e.id + " rejected: " + res.errors.at(0).code, res.errors);
          emitEv("seed.patch", 0, { stage: "seed", id: e.id, patch: jsonClone(r.value) });
        }
      }
      ov.commit();
      progress.count = state.alive;
      rEff = typeof g.legacyEnclosingRadius === "function" ? g.legacyEnclosingRadius(state.units()) : null;
    }
    function endStep(outcome, code, id) {
      progress.lastOutcome = outcome;
      if (outcome === "placed") { progress.placed++; progress.rejectedStreak = 0; } else { progress.skipped++; progress.rejectedStreak++; skippedSteps.push({ n, code: code || outcome }); }
      n++; progress.n = n; progress.count = state.alive;
      return { outcome, code: code || null, id: id === undefined ? null : id };
    }
    function runValidate(ov, candId, stepN) {
      const cand = ov.unit(candId), viol = [];
      if (container && !contained(g, cand, container)) {
        let sf = 0; try { sf = Math.max(0, -g.containerClearance(cand, container)); } catch (e) { sf = 0; }
        viol.push({ code: undefinedContainment(g, cand, container) ? "DISTANCE_UNDEFINED" : "OUTSIDE_CONTAINER", unitIds: [candId], shortfall: isNum(sf) ? sf : 0, severity: "hard" });
      }
      const bad = conflictIds(cand, tol, candId, false);
      if (!vouched(g)) for (let i = 0, asked = 0; i < state.entries.length && asked < PROBED; i++) {
        const e = state.entries[i]; if (!e.alive || e.unit.id === candId) continue; asked++; bump();
        const wrong = unsoundWith(g, cand, e.unit, tol, bad.includes(e.unit.id)); if (wrong) throw new KernelHalt("GEOMETRY_UNSOUND", "The geometry " + g.id + " cannot be used: " + wrong + ".");
      }
      if (bad.length) { const o = state.unit(bad[0]); const sf = Math.max(0, tol - g.clearance(o, cand)); const lost = bad.some(id => undefinedDistance(g, state.unit(id), cand)); viol.push({ code: lost ? "DISTANCE_UNDEFINED" : "OVERLAP", unitIds: [candId].concat(bad), shortfall: isNum(sf) ? sf : 0, severity: "hard" }); }
      for (const e of snap.validate) {
        const r = call(e, mkView(stepN, ov, candId, e.trusted), mkCtx(e, stepN));
        if (!r.value) continue;
        const vv = validateVerdict(r.value);
        if (!vv.ok) { note({ code: "BAD_VERDICT", stage: e.id, errors: vv.errors }); continue; }
        for (const x of r.value.violations) viol.push(x);
      }
      return { ok: !viol.some(v => v.severity === "hard"), violations: viol };
    }
    function step() {
      if (terminal) return { outcome: "terminal", code: terminal.code, message: terminal.message };
      if (halted) return { outcome: "halt", code: halted.code, message: halted.message };
      if (finished) throw new KernelError("RUN_FINISHED", "this run has already finished");
      const stepN = n, ov = new Overlay(state);
      progress.step++; undefinedSeen = false;
      let proposal = null, proposer = null;
      try {
        for (const e of snap.propose) { const r = call(e, mkView(stepN, ov, null, e.trusted), mkCtx(e, stepN)); if (r.value) { proposal = r.value; proposer = e; break; } }
      } catch (err) {
        if (err instanceof KernelHalt) { halted = { code: err.code, message: err.message }; progress.lastOutcome = "halt"; return { outcome: "halt", code: err.code, message: err.message }; }
        throw err;
      }
      if (proposal && proposal.done === true) {              // the stage has no more places to offer
        terminal = { code: "NO_MORE_PLACES", message: String(proposal.message || "No more places") }; progress.terminal = true; progress.terminalMessage = terminal.message; progress.lastOutcome = "terminal";
        return { outcome: "terminal", code: terminal.code, message: terminal.message };
      }
      if (!proposal || !proposal.unit) { emitEv("step.skip", stepN, { n: stepN, code: "NO_PROPOSAL" }); return endStep("skipped", "NO_PROPOSAL"); }
      let unit = proposal.unit, extra = { anchor: proposal.anchor || null, formula: proposal.formula || null, n: stepN }, retry = 0;
      for (;;) {
        ov.rollback();
        const stepPatches = Array.of();
        let candId;
        try { candId = ov.addCandidate(unit, Object.assign({ role: "proposed", gen: 0 }, extra)); }
        catch (e) { note({ code: "BAD_UNIT", stage: proposer.id, message: e.message }); emitEv("step.skip", stepN, { n: stepN, code: "BAD_UNIT" }); return endStep("error", "BAD_UNIT"); }
        for (const e of snap.adjust) {
          if (e.scope !== "step") continue;
          const r = call(e, mkView(stepN, ov, candId, e.trusted), mkCtx(e, stepN));
          if (r.error) {
            ov.rollback();
            emitEv("step.skip", stepN, { n: stepN, code: "HANDLER_ERROR", stage: e.id });
            return endStep("error", "HANDLER_ERROR");
          }
          if (r.value) {
            const res = ov.apply(r.value, e.id);
            if (!res.ok) { note({ code: "PATCH_REJECTED", stage: e.id, errors: res.errors }); ov.rollback(); emitEv("step.skip", stepN, { n: stepN, code: "PATCH_REJECTED" }); return endStep("error", "PATCH_REJECTED"); }
            if (recEv) stepPatches.push({ stage: "adjust", id: e.id, patch: jsonClone(r.value) });
          }
        }
        if (!ov.has(candId)) {
          ov.rollback();
          const why = undefinedSeen ? "DISTANCE_UNDEFINED" : "NO_CANDIDATE";
          if (evLevel !== "minimal") emitEv("step.reject", stepN, { n: stepN, stage: "adjust", code: why });
          emitEv("step.skip", stepN, { n: stepN, code: why });
          return endStep("skipped", why);
        }
        const verdict = runValidate(ov, candId, stepN);
        if (verdict.ok) {
          const done = ov.commit();
          const addedId = done.added.at(0);
          if (typeof g.legacyEnclosingRadius === "function") rEff = g.legacyEnclosingRadius(state.units());
          emitEv("step.commit", stepN, { n: stepN, unit: copyU(state.unit(addedId)), proposedUnit: jsonClone(unit), anchor: extra.anchor ? extra.anchor.slice() : null, patches: stepPatches });
          const out = endStep("placed", null, addedId);
          if (recEv && progress.placed % 500 === 0) emitEv("checkpoint", stepN, { seq: null, unitsHash: hashUnits(state.units()) });
          return out;
        }
        if (evLevel !== "minimal") emitEv("step.reject", stepN, { n: stepN, stage: "validate", code: verdict.violations.at(0) ? verdict.violations.at(0).code : "REJECTED" });
        const term = verdict.violations.find(v => v.terminal);
        if (term) { ov.rollback(); terminal = { code: term.code, message: term.message || term.code }; progress.terminal = true; progress.terminalMessage = terminal.message; progress.lastOutcome = "terminal"; emitEv("step.skip", stepN, { n: stepN, code: terminal.code }); return { outcome: "terminal", code: terminal.code, message: terminal.message }; }
        if (retry < limits.maxRetriesPerStep && proposer && typeof proposer.handler.onReject === "function") {
          retry++;
          let next = null;
          try { next = proposer.handler.onReject(mkView(stepN, ov, null, proposer.trusted), mkCtx(proposer, stepN), { violations: verdict.violations, attempt: retry }); } catch (e) { if (strict) throw e; next = null; }
          if (next && next.unit) { unit = next.unit; if (next.anchor) extra.anchor = next.anchor; if (next.formula) extra.formula = next.formula; continue; }
        }
        ov.rollback();
        const why = verdict.violations.some(v => v.code === "DISTANCE_UNDEFINED") ? "DISTANCE_UNDEFINED" : "REJECTED";
        emitEv("step.skip", stepN, { n: stepN, code: why });
        return endStep("skipped", why);
      }
    }
    function finish() {
      if (finished) return { added: 0 };
      const settleEvs = Array.of(), sum = { added: [], updated: [], notes: [] };
      for (const e of snap.adjust) {
        if (e.scope !== "settle") continue;
        // One overlay per stage: a later stage (the gap fill) must see where an earlier one (clumping) moved units.
        const ov = new Overlay(state);
        const r = call(e, mkView(n, ov, null, e.trusted), mkCtx(e, n));
        if (!r.value) continue;
        const res = ov.apply(r.value, e.id);
        if (!res.ok) { note({ code: "PATCH_REJECTED", stage: e.id, errors: res.errors }); ov.rollback(); continue; }
        if (recEv) settleEvs.push({ stage: "adjust", id: e.id, patch: jsonClone(r.value), iter: 0 });
        const c = ov.commit();
        sum.added.push(...c.added); sum.updated.push(...c.updated); sum.notes.push(...(c.notes || []));
      }
      for (let i = 0; i < settleEvs.length; i++) emitEv("settle.patch", n, settleEvs.at(i));
      if (cfg.validateSettle !== false) {
        for (const id of sum.added.concat(sum.updated)) {
          const u = state.unit(id); if (!u) continue;
          if (!contained(g, u, container) || conflictIds(u, tol, id, true).length) note({ code: "UNSETTLED", unitId: id });
        }
      }
      finished = true; progress.count = state.alive;
      return { added: sum.added.length, notes: sum.notes };
    }
    function finalize() {
      const units = state.units(), metas = state.metas();
      units.forEach(u => { Object.freeze(u.coords); Object.freeze(u.params); Object.freeze(u); });
      metas.forEach(m => Object.freeze(m));
      const measured = measureEta(g, units, container);
      if (measured.overflow && !notes.some(note => note.code === "MEASURE_OVERFLOW")) note({ code: "MEASURE_OVERFLOW" });
      return { units, unitMeta: metas, eta: measured.eta, rEff, progress: Object.assign({}, progress), notes: notes.slice(), skippedSteps: skippedSteps.slice(), count: units.length, unitsHash: hashUnits(units), events: evList };
    }
    return {
      geometry: g, container, config: cfg, state, stageParams,
      seed, step, finish, finalize,
      progress: () => Object.assign({}, progress),
      n: () => n, count: () => state.alive, units: () => state.units(), metas: () => state.metas(),
      eta: () => computeEta(g, state.units(), container), rEff: () => rEff,
      terminal: () => terminal, halted: () => halted, notes: () => notes.slice(), pairChecks: () => pairChecks,
    };
  }

  // ------------------------------------------------------------------------------------------
  // fdip-expr@1: a formula as data (roadmap 4.3, contract 21). It can do arithmetic and compare, and nothing else: there are no
  // names to reach the page with, no loops and no memory. Text goes in, a tree comes out, and the tree is worked out by the
  // functions below. A formula from a stranger is therefore safe to work out.
  // ------------------------------------------------------------------------------------------
  const EXPR_FUNCS = { sin: [1, Math.sin], cos: [1, Math.cos], tan: [1, Math.tan], asin: [1, Math.asin], acos: [1, Math.acos], atan: [1, Math.atan], atan2: [2, Math.atan2], sqrt: [1, Math.sqrt],
    log: [1, Math.log], log2: [1, Math.log2], log10: [1, Math.log10], exp: [1, Math.exp], abs: [1, Math.abs], floor: [1, Math.floor], ceil: [1, Math.ceil], round: [1, Math.round], sign: [1, Math.sign],
    min: [-1, Math.min], max: [-1, Math.max], hypot: [-1, Math.hypot], pow: [2, (a, b) => a ** b] };
  const EXPR_CONSTS = { pi: Math.PI, tau: KTAU, phi: KPHI, PI: Math.PI, TAU: KTAU, PHI: KPHI }, EXPR_MOST = { text: 2000, depth: 120 };
  const EXPR_SIGNS = { "\u00d7": "*", "\u00b7": "*", "\u00f7": "/", "\u2212": "-", "\u2264": "<=", "\u2265": ">=", "\u2260": "!=", "\u03c0": "pi", "\u03c4": "tau", "\u03c6": "phi" };
  const EXPR_WORDS = { and: "&&", or: "||", not: "!" };
  const EXPR_COMPARE = { "<": "lt", "<=": "le", ">": "gt", ">=": "ge", "==": "eq", "=": "eq", "===": "eq", "!=": "ne", "!==": "ne" };
  const EXPR_OPS = { add: (a, b) => a + b, sub: (a, b) => a - b, mul: (a, b) => a * b, div: (a, b) => a / b, mod: (a, b) => a % b, pow: (a, b) => a ** b, neg: a => -a,
    lt: (a, b) => a < b, le: (a, b) => a <= b, gt: (a, b) => a > b, ge: (a, b) => a >= b, eq: (a, b) => a === b, ne: (a, b) => a !== b, not: a => !a };
  const hasOwn = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
  // { ok: true, type: "num" | "bool", names, tree, sameAsJs } or { ok: false, at, message }. sameAsJs: JavaScript reads the same
  // text the same way, bit for bit, so an old formula may be worked out here instead of being run as code.
  function parseExpr(text) {
    const wrong = (at, message) => { const e = new Error(message); e.at = at; e.expr = true; return e; };
    try {
      if (typeof text !== "string") throw wrong(0, "This is not text.");
      if (text.length > EXPR_MOST.text) throw wrong(EXPR_MOST.text, "This formula is longer than " + EXPR_MOST.text + " signs.");
      let js = true; const toks = [], names = new Set(), used = new Set();
      for (let i = 0; i < text.length;) {
        const rest = text.slice(i), c = text[i]; let m;
        if (/\s/.test(c)) { i++; continue; }
        if (hasOwn(EXPR_SIGNS, c)) { const t = EXPR_SIGNS[c]; toks.push({ kind: /[a-z]/.test(t) ? "name" : "sign", t, at: i, to: i + 1 }); js = false; i++; continue; }
        if ((m = /^(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?/.exec(rest))) { if (/^0\d/.test(m[0])) js = false; toks.push({ kind: "num", t: m[0], v: Number(m[0]), at: i, to: i + m[0].length }); i += m[0].length; continue; }
        if ((m = /^[A-Za-z_][A-Za-z0-9_]*/.exec(rest))) { const word = hasOwn(EXPR_WORDS, m[0]) && EXPR_WORDS[m[0]]; if (word) js = false; toks.push({ kind: word ? "sign" : "name", t: word || m[0], at: i, to: i + m[0].length }); i += m[0].length; continue; }
        if ((m = /^(?:===|!==|\*\*|<=|>=|==|!=|&&|\|\||[-+*\/%^()<>=!?:,])/.exec(rest))) { if (m[0] === "^" || m[0] === "=") js = false; toks.push({ kind: "sign", t: m[0], at: i, to: i + m[0].length }); i += m[0].length; continue; }
        throw wrong(i, "\"" + c + "\" does not belong in a formula.");
      }
      if (!toks.length) throw wrong(0, "There is nothing here yet.");
      let p = 0, depth = 0;
      const end = text.length, peek = (...t) => p < toks.length && toks[p].kind === "sign" && t.includes(toks[p].t), here = () => p < toks.length ? toks[p].at : end;
      const need = (node, type) => { if (node.type !== type) throw wrong(node.from, type === "num" ? "A number is needed here, and this is a yes or no." : "A yes or no is needed here, such as x > 3, and this is a number."); return node; };
      const make = (op, args, type) => ({ op, args, type, from: args[0].from, to: args.at(-1).to });
      const deeper = (fn) => { if (++depth > EXPR_MOST.depth) throw wrong(here(), "This formula is nested too deeply."); const r = fn(); depth--; return r; };
      const close = (from) => { if (!peek(")")) throw wrong(here(), p < toks.length ? "A sign is missing before \"" + toks[p].t + "\"." : "The bracket at place " + (from + 1) + " is never closed."); return toks[p++].to; };
      const choice = () => deeper(() => {
        const c = either(); if (!peek("?")) return c;
        need(c, "bool"); p++; const a = choice(); if (!peek(":")) throw wrong(here(), "A \":\" with the other value is missing here."); p++;
        return make("select", [c, a, need(choice(), a.type)], a.type);
      });
      const either = () => { let a = both(); while (peek("||")) { need(a, "bool"); p++; a = make("or", [a, need(both(), "bool")], "bool"); } return a; };
      const both = () => { let a = compare(); while (peek("&&")) { need(a, "bool"); p++; a = make("and", [a, need(compare(), "bool")], "bool"); } return a; };
      const compare = () => {                      // 0 < x < 5 means both, as in mathematics
        let left = sum(), all = null;
        while (peek("<", "<=", ">", ">=", "=", "==", "===", "!=", "!==")) {
          const op = EXPR_COMPARE[toks[p++].t]; need(left, "num"); const right = need(sum(), "num"), one = make(op, [left, right], "bool");
          if (all) js = false;
          all = all ? make("and", [all, one], "bool") : one; left = right;
        }
        return all || left;
      };
      const sum = () => { let a = product(); while (peek("+", "-")) { const op = toks[p++].t === "+" ? "add" : "sub"; need(a, "num"); a = make(op, [a, need(product(), "num")], "num"); } return a; };
      const product = () => { let a = signed(); while (peek("*", "/", "%")) { const op = { "*": "mul", "/": "div", "%": "mod" }[toks[p++].t]; need(a, "num"); a = make(op, [a, need(signed(), "num")], "num"); } return a; };
      const signed = () => deeper(() => {
        if (!peek("-", "+", "!")) return power();
        const t = toks[p++], a = signed();
        if (a.op === "pow" && !a.wrapped) js = false;             // JavaScript refuses -x ** 2; here it is -(x ** 2)
        if (t.t === "+") { need(a, "num"); return Object.assign({}, a, { from: t.at }); }
        return { op: t.t === "-" ? "neg" : "not", args: [need(a, t.t === "-" ? "num" : "bool")], type: a.type, from: t.at, to: a.to };
      });
      const power = () => { const a = atom(); if (!peek("**", "^")) return a; p++; need(a, "num"); return make("pow", [a, need(signed(), "num")], "num"); };
      const atom = () => {
        const t = toks[p];
        if (!t) throw wrong(end, "Something is missing at the end.");
        if (t.kind === "num") { p++; if (!isNum(t.v)) throw wrong(t.at, "This number is too large."); return { op: "const", value: t.v, args: [], type: "num", from: t.at, to: t.to }; }
        if (t.kind === "sign" && t.t === "(") { p++; const a = choice(), to = close(t.at); return Object.assign({}, a, { from: t.at, to, wrapped: true }); }
        if (t.kind === "sign") throw wrong(t.at, "A number or a name is missing before \"" + t.t + "\".");
        p++;
        if (!peek("(")) {
          if (hasOwn(EXPR_FUNCS, t.t)) throw wrong(t.at, t.t + " needs a value in brackets, such as " + t.t + "(x).");
          if (hasOwn(EXPR_CONSTS, t.t)) { used.add(t.t); return { op: "const", value: EXPR_CONSTS[t.t], name: t.t, args: [], type: "num", from: t.at, to: t.to }; }
          names.add(t.t); return { op: "name", name: t.t, args: [], type: "num", from: t.at, to: t.to };
        }
        if (!hasOwn(EXPR_FUNCS, t.t)) throw wrong(t.at, "There is no function called " + t.t + ". To multiply, write " + t.t + " * (...).");
        const open = toks[p++], args = [], most = EXPR_FUNCS[t.t][0];
        used.add(t.t);
        if (!peek(")")) for (;;) { args.push(need(choice(), "num")); if (!peek(",")) break; p++; }
        const to = close(open.at);
        if (most > 0 ? args.length !== most : !args.length) throw wrong(t.at, t.t + " needs " + (most > 0 ? most + (most === 1 ? " value" : " values") : "at least one value") + ", not " + args.length + ".");
        return { op: "call", name: t.t, args, type: "num", from: t.at, to };
      };
      const tree = choice();
      if (p < toks.length) throw wrong(toks[p].at, toks[p].t === ")" ? "This bracket was never opened." : "A sign is missing before \"" + toks[p].t + "\".");
      return { ok: true, type: tree.type, names: Array.from(names), tree, sameAsJs: js && [...used].every(x => FORMULA_PARAMS.includes(x)) };
    } catch (e) { if (!e.expr) throw e; return { ok: false, at: Math.min(e.at, String(text).length), message: e.message }; }
  }
  // Works out a tree with { name: number }. A name without a value counts as NaN.
  function compileExpr(tree) {
    const a = tree.args.map(compileExpr);
    if (tree.op === "const") return () => tree.value;
    if (tree.op === "name") return (v) => hasOwn(v, tree.name) ? v[tree.name] : NaN;
    if (tree.op === "call") { const f = EXPR_FUNCS[tree.name][1]; return a.length === 1 ? (v) => f(a[0](v)) : (v) => f(...a.map(x => x(v))); }
    if (tree.op === "select") return (v) => a[0](v) ? a[1](v) : a[2](v);
    if (tree.op === "and") return (v) => a[0](v) && a[1](v);
    if (tree.op === "or") return (v) => a[0](v) || a[1](v);
    const f = EXPR_OPS[tree.op];
    return a.length === 1 ? (v) => f(a[0](v)) : (v) => f(a[0](v), a[1](v));
  }
  // Why a tree gives no usable number with these values, or null when it does: { from, to, message }, for the first place it goes wrong.
  function explainExpr(tree, values) {
    if (tree.op === "select") { const c = explainExpr(tree.args[0], values); return c || explainExpr(tree.args[compileExpr(tree.args[0])(values) ? 1 : 2], values); }
    for (const a of tree.args) { const e = explainExpr(a, values); if (e) return e; }
    const v = compileExpr(tree)(values);
    if (typeof v === "boolean" || isNum(v)) return null;
    const x = tree.args.map(a => compileExpr(a)(values)), say = (message) => ({ from: tree.from, to: tree.to, message });
    if (tree.op === "name") return say(tree.name + " has no value.");
    if ((tree.op === "div" || tree.op === "mod") && x[1] === 0) return say("This divides by zero.");
    if (tree.name === "sqrt" && x[0] < 0) return say("The square root of a negative number (" + x[0] + ") has no value here.");
    if (/^log/.test(tree.name || "") && x[0] <= 0) return say("The logarithm of " + x[0] + " has no value; it needs more than 0.");
    if ((tree.name === "asin" || tree.name === "acos") && Math.abs(x[0]) > 1) return say(tree.name + " needs a value from -1 to 1, and got " + x[0] + ".");
    if (Number.isNaN(v)) return say("This has no value for these numbers.");
    return say("This grows larger than a number can hold.");
  }

  // ------------------------------------------------------------------------------------------
  // The 0.3.1 behaviour as built-in stages (kept out of the generic kernel; none runs unless a stack names it).
  // cfg.legacy = { R, r0, mode: 'tangent'|'raw', bounded, topSeedCheck, stepDown, rExpr, tExpr, rStep, offset, breach }
  // ------------------------------------------------------------------------------------------
  const FORMULA_PARAMS = ["n", "k", "r_step", "r0", "R", "offset", "tau", "pi", "phi", "sin", "cos", "tan", "sqrt", "log", "exp", "abs", "floor", "ceil", "PI", "TAU", "PHI"];
  const formulaCache = new Map();
  function evalFormula(expr, n, rStep, r0, R, offset) {
    let f = formulaCache.get(expr);
    if (!f) {
      const p = parseExpr(expr);                       // most formulas are plain arithmetic and never run as code
      if (p.ok && p.type === "num" && p.sameAsJs && p.names.every(x => FORMULA_PARAMS.includes(x))) { const work = compileExpr(p.tree); f = (n_, k, r_step, r0_, R_, offset_) => work({ n: n_, k, r_step, r0: r0_, R: R_, offset: offset_ }); }
      else try { f = new Function(...FORMULA_PARAMS, "return (" + expr + ");"); } catch (e) { throw p.ok ? e : new Error(p.message); }      // the plain words, not the browser's
      formulaCache.set(expr, f);
    }
    return f(n, n, rStep, r0, R, offset, KTAU, Math.PI, KPHI, Math.sin, Math.cos, Math.tan, Math.sqrt, Math.log, Math.exp, Math.abs, Math.floor, Math.ceil, Math.PI, KTAU, KPHI);
  }
  const diskUnit = (x, y, r) => ({ id: null, coords: [x, y], orientation: null, shape: "disk", params: { r: r } });
  // The 0.3.1 steps below are lengths made for units of radius 3 and up. Smaller units get them in proportion, so a design in
  // small numbers comes out like the same design in large ones.
  const fineness = (r0) => isNum(r0) && r0 > 0 ? Math.min(1, r0 / 3) : 1;
  const patchOf = (ops) => ({ schemaVersion: 1, ops: ops });

  // Placement in rows: no formula, but the places of a plain grid, staggered (every second row half a step along) or straight.
  // Rows can run both ways, start in a corner or lie around the middle, and be shifted; the arrangement that holds the most
  // units is used. Every attempt tries other shifts. Returns { places: [[x, y]], holes: [[x, y]], tags } in the order of placing.
  const rowPlans = new WeakMap(), ROW_SHIFTS = 24, ROW_CELLS = 400000;
  function rowPlan(view) {
    const L = view.config.legacy, I = view.internal, known = rowPlans.get(I.state); if (known) return known;
    const best = rowArrangement({ geometry: I.g, container: L.bounded ? I.container : null, r0: L.r0, tolerance: I.tol, want: isInt(L.rowsWant) ? L.rowsWant : null, offset: L.offset, maxUnits: view.limits && view.limits.maxUnits, close: L.rowsClose === true });
    rowPlans.set(I.state, best); return best;
  }
  // A few circles in a round container lie closest in no rows and on no spiral. So they are thrown in at random and pushed apart, while the circle around
  // them shrinks, again and again; the best try is kept. closeCircles(n) gives n places that are at least 1 apart and all within `reach` of the middle.
  // It only uses + - * / and roots, and chance that starts the same for the same n, so every computer finds the same places. Contract 63.
  const CLOSE_MOST = 61, closest = new Map();
  function closeCircles(n) {
    if (closest.has(n)) return closest.get(n);
    const x = new Float64Array(n), y = new Float64Array(n), tries = Math.max(40, Math.min(160, Math.round(1e5 / (n * n)))), sweeps = 900; let chance = 12345 + n, best = null;
    const random = () => { chance = (Math.imul(chance, 1103515245) + 12345) & 0x7fffffff; return chance / 0x7fffffff; };
    // How good it is as it lies: the farthest from the middle, when the two that are closest are 1 apart. True for every arrangement, finished or not.
    const look = () => { let far = 0, near = Infinity; for (let i = 0; i < n; i++) { far = Math.max(far, x[i] * x[i] + y[i] * y[i]); for (let j = 0; j < i; j++) near = Math.min(near, (x[i] - x[j]) * (x[i] - x[j]) + (y[i] - y[j]) * (y[i] - y[j])); } return { reach: Math.sqrt(far / near), one: Math.sqrt(near) }; };
    for (let t = 0; t < tries; t++) {
      let R = best ? best.reach : Math.sqrt(n) * 0.75, mine = null;
      for (let i = 0; i < n; i++) { do { x[i] = 2 * random() - 1; y[i] = 2 * random() - 1; } while (x[i] * x[i] + y[i] * y[i] > 1); x[i] *= R; y[i] *= R; }
      for (let s = 1; s <= sweeps; s++) {
        for (let i = 0; i < n; i++) {
          for (let j = 0; j < i; j++) { const u = x[i] - x[j], v = y[i] - y[j], q = u * u + v * v; if (q < 1) { const d = Math.sqrt(q) || 1e-9, k = 0.5 * (1 - d) / d; x[i] += u * k; y[i] += v * k; x[j] -= u * k; y[j] -= v * k; } }      // too close: each gives way by half
          const q = x[i] * x[i] + y[i] * y[i]; if (q > R * R) { const k = R / Math.sqrt(q); x[i] *= k; y[i] *= k; }      // outside: back to the edge
        }
        if (s % 25) continue;
        const now = look(); if (now.one > 0 && (!mine || now.reach < mine.reach)) mine = { reach: now.reach, places: Array.from(x, (v, i) => [v / now.one, y[i] / now.one]) };
        if (now.reach < R * 1.0005) R = Math.min(R, now.reach) * 0.998; else if (s > 0.4 * sweeps && now.reach > R * 1.03) break;      // they have room: a smaller circle. Or they are stuck: another try
      }
      if (mine && (!best || mine.reach < best.reach)) best = mine;
    }
    best.places.sort((a, b) => b[1] - a[1] || a[0] - b[0]); closest.set(n, best); return best;
  }
  // The search itself, for anyone who only wants to know what rows would hold.
  function rowArrangement(o) {
    const g = o.geometry || getGeometry("default_circle_geometry"), c = o.container || null, r0 = o.r0, d = Math.max(0.5 * fineness(r0), 2 * r0 + (o.tolerance || 0)), want = isInt(o.want) ? o.want : null, tmp = { coords: [0, 0], params: { r: r0 } };
    const fits = (x, y) => { tmp.coords[0] = x; tmp.coords[1] = y; return !c || g.isContained(tmp, c); };
    const ck = c && g.containers[c.kind], edge = r0 + (c && c.inset || 0), far = d * (Math.sqrt(want || 1) + 2), b = ck ? ck.bounds(c) : { min: [-far, -far], max: [far, far] };
    const lo = c ? [b.min[0] + edge, b.min[1] + edge] : b.min, hi = c ? [b.max[0] - edge, b.max[1] - edge] : b.max, mid = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2], most = isInt(o.maxUnits) ? o.maxUnits : DEFAULT_LIMITS.maxUnits;
    // One arrangement. along: 0 when the rows run along x, 1 along y. from: the first unit of the first row; rows go on in both directions.
    const lay = (kind, along, from, odd) => {
      const stag = kind === "staggered", h = stag ? d * Math.sqrt(3) / 2 : d, across = 1 - along, places = [], holes = [], slack = 1e-9 * d;
      // The first row is the top one, or the one on the left when they stand upright.
      const s = across === 1 ? -1 : 1, start = across === 1 ? hi[1] : lo[0], end = across === 1 ? lo[1] : hi[0], i0 = Math.ceil((s * (start - from[across]) - slack) / h), i1 = Math.floor((s * (end - from[across]) + slack) / h);
      const t = along === 0 ? 1 : -1, a0 = along === 0 ? lo[0] : hi[1], a1 = along === 0 ? hi[0] : lo[1], at = (u, v) => along === 0 ? [u, v] : [v, u];
      for (let i = i0; i <= i1; i++) {
        const v = from[across] + s * i * h, shift = stag && ((i & 1) === 1) !== !!odd ? d / 2 : 0, begin = from[along] + t * shift, j0 = Math.ceil((t * (a0 - begin) - slack) / d), j1 = Math.floor((t * (a1 - begin) + slack) / d);
        for (let j = j0; j <= j1; j++) { const p = at(begin + t * j * d, v); if (fits(p[0], p[1])) places.push(p); }
        // The middles between three or four units, where a small filler sits best.
        for (let j = j0 - 1; j <= j1; j++) for (const k of stag ? [1, 2] : [1.5]) holes.push(at(begin + t * (j + (k === 2 ? 1 : 0.5)) * d, v + s * h * k / 3));
        if (places.length > most) break;
      }
      return { places, holes, tags: ["rows", kind, along === 0 ? "across" : "upright"] };
    };
    let best = null; const wide = (hi[0] - lo[0]) / d + 2, high = (hi[1] - lo[1]) / d + 2, few = !!o.quick || wide * high * 60 > ROW_CELLS;
    const score = (p) => want === null ? p.places.length : Math.min(p.places.length, want);
    const consider = (p) => { if (!best || score(p) > score(best)) best = p; return want !== null && score(best) >= want; };
    const search = () => {
      if (!(hi[0] >= lo[0]) || !(hi[1] >= lo[1]) || wide * high > 4e6) return;
      if (c) for (const kind of ["staggered", "straight"]) for (const along of [0, 1]) for (const odd of kind === "staggered" ? [false, true] : [false]) if (consider(lay(kind, along, [lo[0], hi[1]], odd))) return;
      if (few && c) return;                                  // so many places that the shift hardly matters
      const sets = [["staggered", 0, 0], ["staggered", 0.5, 0], ["staggered", 0.5, 1 / 3], ["straight", 0, 0], ["straight", 0.5, 0.5], ["straight", 0.5, 0]];
      if (c) for (let k = 0; k < ROW_SHIFTS; k++) { const z = (o.offset || 0) + k; sets.push([k % 4 === 3 ? "straight" : "staggered", ((z * 0.7548776662466927) % 1 + 1) % 1, ((z * 0.5698402909980532) % 1 + 1) % 1]); }
      for (const [kind, u, w] of sets) for (const along of [0, 1]) {
        const h = kind === "staggered" ? d * Math.sqrt(3) / 2 : d, from = along === 0 ? [mid[0] + u * d, mid[1] + w * h] : [mid[0] + w * h, mid[1] + u * d], p = lay(kind, along, from, false);
        if (!c) {                                            // no container: the units around the middle, as close together as they get
          const off = (q) => Math.hypot(q[0], q[1]); p.places.sort((a, q) => off(a) - off(q) || a[0] - q[0] || a[1] - q[1]); if (want !== null) p.places.length = Math.min(want, p.places.length);
          const reach = p.places.length ? off(p.places[p.places.length - 1]) : 0; if (!best || reach < best.reach - 1e-9) best = Object.assign(p, { reach });
        } else if (consider(p)) return;
      }
    };
    search();
    if (o.close && c && c.kind === "disk" && !(c.holes || []).length) {      // when rows do not hold enough: as close together as they were found to lie
      const room = hi[0] - mid[0], lies = (n) => n > 1 && n <= CLOSE_MOST && closeCircles(n).reach * d <= room * (1 + 1e-12); let n = best ? best.places.length : 0;
      if (want !== null) n = n < want && lies(want) ? want : 0; else { const rows = n; while (n < most && lies(n + 1)) n++; if (n === rows) n = 0; }
      if (n) return { places: closeCircles(n).places.map(p => [mid[0] + p[0] * d, mid[1] + p[1] * d]), holes: [], tags: ["close"] };
    }
    return best || { places: [], holes: [], tags: ["rows"] };
  }
  function legacySeed(view) {              // the findTopSeed scan, then the first unit
    const L = view.config.legacy, I = view.internal, g = I.g, c = I.container, r0 = L.r0;
    if (view.config.overrides && view.config.overrides.empty) return patchOf([]);
    if (L.mode === "rows") { const p = rowPlan(view); return patchOf(p.places.length ? [{ op: "add", unit: diskUnit(p.places[0][0], p.places[0][1], r0), role: "seed", gen: 0, n: 0, tags: p.tags }] : []); }
    let sx = 0, sy = 0;
    if (L.bounded && L.topSeedCheck && c) {
      const R = L.R, tmp = { coords: [0, 0], params: { r: r0 } }, by = r0 < 3 ? Math.max(fineness(r0), R / 500) : 1.0;
      const top = c.params.preset === "rectangle" && c.params.vertices ? Math.max(...c.params.vertices.map(p => p[1])) : R;
      let found = null;
      outer:
      for (let y = top - r0 - (c.inset || 0); y >= -R + r0; y -= by) {
        tmp.coords[0] = 0; tmp.coords[1] = y;
        if (g.isContained(tmp, c)) { found = [0, y]; break; }
        for (let dx = by; dx <= R; dx += by) {
          tmp.coords[0] = -dx; if (g.isContained(tmp, c)) { found = [-dx, y]; break outer; }
          tmp.coords[0] = dx; if (g.isContained(tmp, c)) { found = [dx, y]; break outer; }
        }
      }
      if (found) { sx = found[0]; sy = found[1]; }
    }
    if (L.bounded && c && c.holes && c.holes.length && !(L.topSeedCheck) && !g.isContained({ coords: [0, 0], params: { r: r0 } }, c)) {      // the middle is kept free: start at the nearest place that is not
      const t = { coords: [0, 0], params: { r: r0 } }, by = Math.max(r0 / 8, L.R / 400);
      out: for (let d = by; d <= 1.5 * L.R; d += by) for (let k = 0, m = Math.max(12, Math.ceil(KTAU * d / by)); k < m; k++) { t.coords = [d * Math.cos(k * KTAU / m), d * Math.sin(k * KTAU / m)]; if (g.isContained(t, c)) { sx = t.coords[0]; sy = t.coords[1]; break out; } }
    }
    // Not even one unit fits: place none, instead of one that sticks out and counts.
    if (L.bounded && c && !g.isContained({ coords: [sx, sy], params: { r: r0 } }, c)) return patchOf([]);
    return patchOf([{ op: "add", unit: diskUnit(sx, sy, r0), role: "seed", gen: 0, n: 0 }]);
  }
  function legacyPropose(view) {           // the formula: a raw target position measured from the seed
    const L = view.config.legacy, seedU = view.internal.state.unit(0) || { coords: [0, 0] };
    if (L.mode === "rows") { const at = rowPlan(view).places[view.step]; return at ? { unit: diskUnit(at[0], at[1], L.r0), anchor: at.slice() } : { done: true, message: "Every row is full" }; }
    let rad, ang;
    try {
      rad = evalFormula(L.rExpr, view.step, L.rStep, L.r0, L.R, L.offset);
      ang = evalFormula(L.tExpr, view.step, L.rStep, L.r0, L.R, L.offset);
    } catch (err) { throw new KernelHalt("FORMULA_ERROR", err && err.message ? err.message : String(err)); }
    if (typeof rad !== "number") rad = NaN;       // null, true, "" and [] would quietly count as 0 or 1
    if (typeof ang !== "number") ang = NaN;
    const rawX = seedU.coords[0] + rad * Math.cos(ang), rawY = seedU.coords[1] + rad * Math.sin(ang);
    return { unit: diskUnit(rawX, rawY, L.r0), anchor: [rawX, rawY], formula: { rad: rad, ang: ang } };
  }
  function legacyCircleSnap(view) {        // port of snapToTangent: last 14 units, 48 angles, 0.5 floor, score biased to higher y
    const L = view.config.legacy, I = view.internal, g = I.g, tol = I.tol, r0 = L.r0, least = 0.5 * fineness(r0);
    const cand = view.candidate, targetX = cand.unit.coords[0], targetY = cand.unit.coords[1];
    const recent = I.state.recent(14);
    const none = patchOf([{ op: "remove", id: cand.id }]);
    if (recent.length === 0) return none;
    const anchor = I.state.unit(recent[0]);
    const baseAng = Math.atan2(targetY - anchor.coords[1], targetX - anchor.coords[0]);
    const tmp = { id: -1, coords: [0, 0], params: { r: r0 } };
    for (let k = 0; k < recent.length; k++) {
      const ref = I.state.unit(recent[k]);
      const touchDist = Math.max(least, (ref.params.r + r0) + tol);
      const candidates = [];
      for (let i = 0; i < 48; i++) {
        const sign = (i % 2 === 0) ? 1 : -1;
        const offset = Math.floor((i + 1) / 2) * (KTAU / 48) * sign;
        const ang = baseAng + offset;
        const cx = ref.coords[0] + touchDist * Math.cos(ang), cy = ref.coords[1] + touchDist * Math.sin(ang);
        tmp.coords[0] = cx; tmp.coords[1] = cy;
        if (!I.contained(tmp) || I.conflicts(tmp, tol, undefined, true).length) continue;
        candidates.push({ score: Math.hypot(cx - targetX, cy - targetY) - cy * 0.2, cx, cy });
      }
      if (candidates.length > 0) {
        candidates.sort((a, b) => a.score - b.score);
        return patchOf([{ op: "update", id: cand.id, set: { coords: [candidates[0].cx, candidates[0].cy] } }]);
      }
    }
    return none;
  }
  function legacyBreach(view) {            // raw mode only: far outside the container ends the attempt
    const L = view.config.legacy, I = view.internal, c = view.candidate;
    if (L.mode !== "tangent" && L.bounded && I.container && !I.contained(c.unit) && Math.hypot(c.unit.coords[0], c.unit.coords[1]) > L.R * (L.breach || 1.45))
      return { ok: false, violations: [{ code: "BOUNDARY_BREACH", unitIds: [c.id], shortfall: 0, severity: "hard", terminal: true, message: "Outer Boundary Breach" }] };
    return { ok: true, violations: [] };
  }
  function legacyInterstitial(view) {      // port of applyInterstitialStepDown: one grid scan of small fillers
    const L = view.config.legacy, I = view.internal, g = I.g, c = I.container, r0 = L.r0;
    const r1 = r0 * 0.154701;
    if (r1 < 1.5) return patchOf([]);
    const scanR = L.bounded ? L.R : g.legacyEnclosingRadius(I.units());
    const step = Math.max(r1 * 1.15, 2.5);
    const tolF = L.fullGap ? I.tol : -(-I.tol * 0.15);          // legacy passes overlapUnits * 0.15, and tol = -overlapUnits
    const ops = [], pend = [], tmp = { id: -1, coords: [0, 0], params: { r: r1 } };
    if (L.mode === "rows") {                 // first the middles between the units, where a filler fits exactly; the scan below often misses them
      const small = Math.min(r1, r0 * 0.1547005), near = { id: -1, coords: [0, 0], params: { r: small } };
      for (const [x, y] of rowPlan(view).holes) {
        near.coords[0] = x; near.coords[1] = y;
        if (!I.contained(near) || I.conflicts(near, tolF, undefined, true).length || pend.some(p => !separated(g, p, near, tolF))) continue;
        pend.push({ id: -2, coords: [x, y], params: { r: small } }); ops.push({ op: "add", unit: diskUnit(x, y, small), role: "filler", gen: 1, n: view.step });
      }
    }
    for (let y = -scanR; y <= scanR; y += step) {
      for (let x = -scanR; x <= scanR; x += step) {
        tmp.coords[0] = x; tmp.coords[1] = y;
        if (!I.contained(tmp)) continue;
        if (I.conflicts(tmp, tolF, undefined, true).length) continue;
        let hit = false;
        for (let i = 0; i < pend.length; i++) if (!separated(g, pend[i], tmp, tolF)) { hit = true; break; }
        if (hit) continue;
        pend.push({ id: -2, coords: [x, y], params: { r: r1 } });
        ops.push({ op: "add", unit: diskUnit(x, y, r1), role: "filler", gen: 1, n: view.step });
      }
    }
    return patchOf(ops);
  }
  // Forces such as clumping squeeze the first fillers together, so the gaps are filled once more after the last force.
  // legacy.fillAfter "each" fills after every force instead. The list is saved in the Blueprint, so older runs keep their order.
  function legacyStack(L) {
    // stages: other handlers for the same jobs, for units that are not circles (contract 26).
    const own = Object.assign({ seed: "legacy_seed", propose: "legacy_propose", snap: "legacy_circle_snap", fill: "legacy_interstitial" }, isPlain(L.stages) ? L.stages : {});
    const fill = L.stepDown ? [own.fill] : [];
    // settlePlugins: true runs every installed force, a list of ids runs only those.
    const wanted = (e) => !Array.isArray(L.settlePlugins) || L.settlePlugins.indexOf(e.id) >= 0;
    const forces = L.settlePlugins ? Array.from(stageRegistry.adjust.values()).filter(e => !e.trusted && !e.optIn && e.scope === "settle" && wanted(e)).sort(byOrder).map(e => e.id) : [];
    const last = forces.length - 1;
    const settle = (isPlain(L.stages) && last >= 0 ? [] : fill).concat(...forces.map((id, i) => L.fillAfter === "each" || i === last ? [id].concat(fill) : [id]));
    return { seed: [own.seed], propose: [own.propose],
      adjust: (L.mode === "tangent" ? [own.snap] : []).concat(settle),
      validate: ["legacy_breach"], finalize: [] };
  }
  registerStageImpl("seed", legacySeed, { id: "legacy_seed" }, true);
  registerStageImpl("propose", legacyPropose, { id: "legacy_propose" }, true);
  registerStageImpl("adjust", legacyCircleSnap, { id: "legacy_circle_snap", scope: "step", order: 10 }, true);
  registerStageImpl("adjust", legacyInterstitial, { id: "legacy_interstitial", scope: "settle", order: 90 }, true);
  registerStageImpl("validate", legacyBreach, { id: "legacy_breach" }, true);

  // ------------------------------------------------------------------------------------------
  // Solver driver (contracts 6): the Manual mode reproduces the 0.3.1 sweep. selectWinner is deterministic:
  // eta descending, then attempt index ascending (0.3.1's in-place reordering is NOT copied).
  // ------------------------------------------------------------------------------------------
  function manualSpec(idx, config) {
    return { label: "Attempt #" + idx, container: config.container === undefined ? null : config.container,
      countLimit: config.targetN === undefined ? null : config.targetN,
      overrides: { index: idx, offset: (isNum(config.offsetStart) ? config.offsetStart : 0) + (idx - 1) * (config.jitter === undefined ? 0.18 : config.jitter) } };
  }
  const manualMode = {
    id: "manual", apiVersion: KERNEL_API, name: "Manual (0.3.1 behaviour)", controls: [], free: "none", parallelism: "independent", capabilities: [],
    begin(config, ctx) { return manualSpec(1, Object.assign({}, config, { container: config.container || (ctx && ctx.container) || null })); },
    shouldContinue(progress, ctx) {
      const c = ctx.config;
      if (progress.terminal) return { continue: false, reason: progress.terminalMessage || "terminal", terminal: true };
      if (progress.count >= c.targetN) return { continue: false, reason: "Target Reached" };
      if (progress.n > c.maxSteps) return { continue: false, reason: "Step Cap Reached" };
      return { continue: true, reason: null };
    },
    adjustTarget(result, history, ctx) {
      const total = ctx.config.totalAttempts === undefined ? 1 : ctx.config.totalAttempts;
      const idx = history.length + 1;
      return idx > total ? null : manualSpec(idx, Object.assign({}, ctx.config, { container: ctx.config.container || (ctx && ctx.container) || null }));
    },
    selectWinner(attempts) {
      const events = [];
      const ranking = attempts.slice().sort((a, b) => a.index - b.index).map(a => {
        const e = a.eta;
        if (!isNum(e)) events.push({ code: "NAN_KEY", attemptId: a.index });
        return { attemptId: a.index, key: [isNum(e) ? e : -Infinity] };
      });
      ranking.sort((a, b) => (b.key[0] - a.key[0]) || (a.attemptId - b.attemptId));
      return { winnerId: ranking.length ? ranking[0].attemptId : null, ranking, events };
    },
    describeResult(winner) { return { headline: "Attempt #" + winner.index + " (" + (winner.eta * 100).toFixed(2) + "%)", free: null }; },
  };
  registerSolverMode(manualMode);

  // Fill and Fit can try rows beside the formula: `config.legacy.rowsToo` holds what rows need, and the attempt that uses them says
  // `overrides.placement: "rows"`. In Fill the second half of the attempts are in rows, so their number stays what was asked for.
  const hasRows = (config) => isPlain(config.legacy) && isPlain(config.legacy.rowsToo) && config.legacy.mode !== "rows";
  function fillSpec(idx, config) {
    const total = config.totalAttempts === undefined ? 1 : config.totalAttempts, own = hasRows(config) ? Math.ceil(total / 2) : total, spec = manualSpec(idx, config);
    if (idx > own) { spec.label += ", in rows"; spec.overrides.offset = manualSpec(idx - own, config).overrides.offset; spec.overrides.placement = "rows"; }
    return spec;
  }
  // The settings of one attempt: the run's own, with what this attempt does differently.
  function attemptConfig(config, overrides) {
    const o = overrides || {}, cfg = Object.assign({}, config, { overrides: o }); if (!cfg.legacy) return cfg;
    if (isNum(o.offset)) cfg.legacy = Object.assign({}, cfg.legacy, { offset: o.offset });
    if (isNum(o.scale)) cfg.legacy = Object.assign({}, cfg.legacy, { R: cfg.legacy.R * o.scale });
    if (o.placement === "rows") cfg.legacy = Object.assign({}, cfg.legacy, isPlain(cfg.legacy.rowsToo) ? cfg.legacy.rowsToo : {}, { mode: "rows" });
    return cfg;
  }
  const fillMode = {
    id: "fill", apiVersion: KERNEL_API, name: "Fill Container", controls: [], free: "units", parallelism: "independent", capabilities: [],
    begin(config, ctx) { return fillSpec(1, Object.assign({}, config, { container: config.container || (ctx && ctx.container) || null })); },
    shouldContinue(progress, ctx) {
      const c = ctx.config, lim = ctx.limits || DEFAULT_LIMITS;
      const patience = isInt(c.patience) && c.patience > 0 ? c.patience : 48;
      if (progress.terminal) return { continue: false, reason: progress.terminalMessage || "terminal", terminal: true };
      if (progress.count >= lim.maxUnits) return { continue: false, reason: "Max Units Reached" };
      if (progress.rejectedStreak >= patience) return { continue: false, reason: "Container Saturated" };
      if (progress.n > c.maxSteps) return { continue: false, reason: "Step Cap Reached" };
      return { continue: true, reason: null };
    },
    adjustTarget(result, history, ctx) {
      const total = ctx.config.totalAttempts === undefined ? 1 : ctx.config.totalAttempts;
      const idx = history.length + 1;
      return idx > total ? null : fillSpec(idx, Object.assign({}, ctx.config, { container: ctx.config.container || (ctx && ctx.container) || null }));
    },
    selectWinner(attempts) {
      const events = [];
      const ranking = attempts.slice().sort((a, b) => a.index - b.index).map(a => {
        const e = isNum(a.eta) ? a.eta : -Infinity;
        if (!isNum(a.eta)) events.push({ code: "NAN_KEY", attemptId: a.index });
        // Gap fillers do not count: more of them can mean fewer full-size units.
        const full = Array.isArray(a.unitMeta) ? a.unitMeta.filter(m => m.role !== "filler").length : a.count || 0;
        return { attemptId: a.index, key: [full, e] };
      });
      ranking.sort((a, b) => (b.key[0] - a.key[0]) || (b.key[1] - a.key[1]) || (a.attemptId - b.attemptId));
      return { winnerId: ranking.length ? ranking[0].attemptId : null, ranking, events };
    },
    describeResult(w) { return { headline: "Attempt #" + w.index + " (" + w.count + " units, " + ((w.eta || 0) * 100).toFixed(2) + "%)", free: { count: w.count } }; },
  };
  registerSolverMode(fillMode);

  // Requested units only: gap fillers never count toward Fit's N.
  const primaryCount = (a) => a.unitMeta.filter(m => m.role !== "filler").length;
  function fitScaledSpec(idx, scale, config, g) {
    const base = config.container;
    if (!base) throw new KernelError("BAD_CONTAINER", "fit mode requires a bounded container");
    const ck = g.containers && g.containers[base.kind];
    if (!ck || typeof ck.scale !== "function") throw new KernelError("UNSUPPORTED_CONTAINER", "container kind lacks scale()");
    const scaled = ck.scale(base, scale);
    if (ck.freeMeasure(scaled) <= 0) throw new KernelError("EMPTY_FREE_SPACE", "scaled container has non-positive freeMeasure");
    return { label: "Fit s=" + scale.toFixed(4), container: scaled, countLimit: config.targetN,
      overrides: Object.assign({ index: idx, scale: scale, offset: isNum(config.offset) ? config.offset : 0 }, config.placement ? { placement: config.placement } : {}, config.giveUp ? { patience: config.giveUp } : {}) };
  }
  const fitStart = (g, cfg, more) => Object.assign({ lo: 0, hi: Infinity, bestScale: null, phase: "bracket", dir: 0, monotone: "ok", scanScales: [], scanIndex: 0, g, cfg }, more);
  function fitNextSize(result, history, ctx) {
    const c = (ctx._fit && ctx._fit.cfg) || ctx.config, lim = ctx.limits || DEFAULT_LIMITS, st = ctx._fit;
    if (!st || st.done) return null;
    const idx = history.length + 1, targetN = c.targetN | 0, curS = result.spec.overrides.scale;
    const tol = isNum(c.fitTolerance) && c.fitTolerance > 0 ? c.fitTolerance : 0.05;
    const feas = result.status === "complete" && primaryCount(result) >= targetN;
    const maxIters = (isInt(c.maxFitIters) ? c.maxFitIters : 24) + (st.before || 0);
    if (st.known && !feas && history.length === st.before + 1) Object.assign(st, { phase: "coarse_scan", scanScales: [curS * 0.97, curS * 0.94] });      // it lost at the size to beat; a formula can still do better a little lower
    const minScale = 1 / lim.maxScaleFactor;
    const nextScanSpec = () => {
      while (st.scanIndex < st.scanScales.length) {
        if (idx > maxIters) return null;
        const scanS = st.scanScales[st.scanIndex++];
        if (scanS < minScale || scanS > lim.maxScaleFactor) continue;
        try { return fitScaledSpec(idx, scanS, c, st.g); }
        catch (e) { if (!e || e.code !== "EMPTY_FREE_SPACE") throw e; }
      }
      return null;
    };
    if (st.phase === "coarse_scan") return nextScanSpec();
    const startScan = (v) => {
      st.monotone = "violated";
      st.phase = "coarse_scan";
      st.scanScales = [];
      for (let k = 1; k <= 12; k++) {
        const scanS = v * Math.pow(1 - tol, k);
        if (scanS < minScale) break;
        st.scanScales.push(scanS);
      }
      st.scanIndex = 0;
    };
    if (st.phase === "refine") {
      if (feas && curS <= st.lo) {
        startScan(curS);
        return nextScanSpec();
      }
      if (feas) st.hi = Math.min(st.hi, curS);
      else st.lo = Math.max(st.lo, curS);
      st.phase = "deep";
      const deepS = st.hi * (1 - 2 * tol);
      if (idx > maxIters || deepS < minScale || deepS > lim.maxScaleFactor) return null;
      try { return fitScaledSpec(idx, deepS, c, st.g); }
      catch (e) { if (e && e.code === "EMPTY_FREE_SPACE") return null; throw e; }
    }
    if (st.phase === "deep") {
      if (feas) {
        startScan(curS);
        return nextScanSpec();
      }
      return null;
    }
    if (feas) { st.hi = Math.min(st.hi, curS); st.bestScale = st.hi; } else { st.lo = Math.max(st.lo, curS); }
    if (idx > maxIters) return null;
    let nextS = null;
    if (st.phase === "bracket") {
      if (st.dir === 0) st.dir = feas ? -1 : 1;
      if (st.dir === -1 && feas) nextS = curS * (st.before ? 0.85 : 0.5);
      else if (st.dir === 1 && !feas) nextS = curS * 2.0;
      else { st.phase = "bisect"; nextS = 0.5 * (st.lo + st.hi); }
    } else {
      if ((st.hi - st.lo) / st.hi <= tol) {
        st.phase = "refine";
        nextS = st.hi * (1 - Math.max(1e-4, tol * 0.25));
      } else { nextS = 0.5 * (st.lo + st.hi); }
    }
    if (nextS > lim.maxScaleFactor || nextS < minScale) return null;
    for (;;) {                                  // an empty size is a lower bound: move up until one has room
      try { return fitScaledSpec(idx, nextS, c, st.g); }
      catch (e) {
        if (e && e.code === "EMPTY_FREE_SPACE" && st.phase === "refine") {
          st.phase = "deep";
          const deepS = st.hi * (1 - 2 * tol);
          if (deepS < minScale || deepS > lim.maxScaleFactor) return null;
          try { return fitScaledSpec(idx, deepS, c, st.g); }
          catch (deepError) { if (deepError && deepError.code === "EMPTY_FREE_SPACE") return null; throw deepError; }
        }
        if (!e || e.code !== "EMPTY_FREE_SPACE" || !Number.isFinite(st.hi)) throw e;
        st.lo = Math.max(st.lo, nextS); st.phase = "bisect";
        if ((st.hi - st.lo) / st.hi <= tol) return null;
        nextS = 0.5 * (st.lo + st.hi);
      }
    }
  }
  const fitMode = {
    id: "fit", apiVersion: KERNEL_API, name: "Fit Units", controls: [], free: "containerScale", parallelism: "sequential", capabilities: ["container.scale"],
    begin(config, ctx) {
      const g = (config.geometry && typeof config.geometry === "object") ? config.geometry : getGeometry(config.geometry || "default_circle_geometry");
      const cfgWithC = Object.assign({}, config, { container: config.container || (ctx && ctx.container) || null });
      const targetN = isInt(cfgWithC.targetN) ? cfgWithC.targetN : 0;
      if (targetN === 0) {
        ctx._fit = { g, cfg: cfgWithC, done: true };
        return { label: "Fit N=0", container: cfgWithC.container, countLimit: 0, overrides: { index: 1, scale: 1, offset: 0, empty: true } };
      }
      const rows = hasRows(cfgWithC) ? Object.assign({}, cfgWithC, { placement: "rows", fitTolerance: 0.002 }) : null;      // rows are quick, so their search can be finer
      ctx._fit = fitStart(g, rows || cfgWithC, rows ? { then: Object.assign({}, cfgWithC, { giveUp: isInt(cfgWithC.patience) && cfgWithC.patience > 0 ? cfgWithC.patience : 48 }) } : {});
      return fitScaledSpec(1, 1.0, ctx._fit.cfg, g);
    },
    shouldContinue(progress, ctx) {
      const c = ctx.config;
      if (progress.terminal) return { continue: false, reason: progress.terminalMessage || "terminal", terminal: true };
      if (progress.count >= c.targetN) return { continue: false, reason: "Target Reached" };
      if (progress.n > c.maxSteps) return { continue: false, reason: "Step Cap Reached" };
      if (c.overrides && isInt(c.overrides.patience) && progress.rejectedStreak >= c.overrides.patience) return { continue: false, reason: "Container Saturated" };      // the formula after rows, as in Fill
      return { continue: true, reason: null };
    },
    // Rows search first, because they are quick and mostly better. Then the formula starts at the size they reached: when it fails
    // there and a little below, it has lost, and nobody has to wait for the size it would have needed. It also gives up as Fill does,
    // after as many steps in a row without a place.
    adjustTarget(result, history, ctx) {
      const st = ctx._fit, next = fitNextSize(result, history, ctx);
      if (next || !st || !st.then) return next;
      const n = st.then.targetN | 0, sizes = history.filter(a => a.status === "complete" && primaryCount(a) >= n).map(a => a.spec.overrides.scale), known = sizes.length > 0;
      ctx._fit = fitStart(st.g, st.then, { dir: known ? -1 : 0, before: history.length, known });
      return fitScaledSpec(history.length + 1, known ? Math.min(...sizes) : 1, st.then, st.g);
    },
    selectWinner(attempts, ctx) {
      const targetN = (ctx && ctx.config && ctx.config.targetN) | 0;
      const g = (ctx && ctx._fit && ctx._fit.g) || getGeometry("default_circle_geometry");
      const ranking = attempts.slice().sort((a, b) => a.index - b.index).map(a => {
        const feas = a.status === "complete" && primaryCount(a) >= targetN;
        const m = (feas && a.spec.container) ? g.containers[a.spec.container.kind].freeMeasure(a.spec.container) : Infinity;
        return { attemptId: a.index, key: [feas ? 0 : 1, m, a.index], scale: a.spec.overrides.scale, measure: m, feasible: feas };
      });
      ranking.sort((a, b) => (a.key[0] - b.key[0]) || (a.key[1] - b.key[1]) || (a.attemptId - b.attemptId));
      const win = ranking.find(r => r.feasible) || ranking[0] || null;
      return { winnerId: win ? win.attemptId : null, ranking, events: [], infeasible: !!win && !win.feasible,
        monotone: ctx && ctx._fit && ctx._fit.monotone === "violated" ? "violated" : "ok" };
    },
    describeResult(w) {
      const s = w && w.spec && w.spec.overrides ? w.spec.overrides.scale : 1;
      return { headline: "Fit scale " + s.toFixed(4) + " (" + w.count + " units)", free: { scale: s } };
    },
  };
  registerSolverMode(fitMode);



  // ------------------------------------------------------------------------------------------
  // Running whole attempts. A generator so a long run can yield to the page (runPipeline) or be drained at once
  // (InlineExecutor). recipe = { geometry, config, stack, limits, solverMode, strict }.
  // ------------------------------------------------------------------------------------------
  function* attemptSteps(recipe, spec, index, chunk) {
    const g = (recipe.geometry && typeof recipe.geometry === "object") ? recipe.geometry : getGeometry(recipe.geometry || "default_circle_geometry");
    const mode = (recipe.solverMode && typeof recipe.solverMode === "object") ? recipe.solverMode : getSolverMode(recipe.solverMode || "manual");
    const cfg = attemptConfig(recipe.config || {}, spec.overrides), rows = spec.overrides.placement === "rows";
    if (spec.countLimit !== null && spec.countLimit !== undefined) cfg.targetN = spec.countLimit;
    // Rows have their places, so nothing snaps them. A saved run brings its stages as a list, which holds the formula's snap.
    const own = cfg.legacy && isPlain(cfg.legacy.stages) && cfg.legacy.stages.snap || "legacy_circle_snap", stack = rows && isPlain(recipe.stack) ? Object.assign({}, recipe.stack, { adjust: (recipe.stack.adjust || []).filter(e => (isPlain(e) ? e.id : e) !== own) }) : recipe.stack;
    const runner = createAttemptRunner({ geometry: g, container: spec.container, config: cfg, stack, limits: recipe.limits, stageParams: recipe.stageParams, attemptIndex: index, strict: recipe.strict, recordEvents: !!recipe.recordEvents, eventLevel: recipe.eventLevel });
    runner.seed();
    let status = "complete", reason = null, k = 0;
    for (;;) {
      const sc = mode.shouldContinue(runner.progress(), { config: cfg, limits: Object.assign({}, DEFAULT_LIMITS, recipe.limits || {}) });
      if (!sc.continue) { reason = sc.reason; break; }
      const r = runner.step();
      if (r.outcome === "halt") { status = "halted"; reason = r.message; break; }
      if (++k % chunk === 0) yield runner;
    }
    if (status === "complete") runner.finish();       // also after a boundary breach: whoever runs it, the gaps are filled
    const fin = runner.finalize();
    return {
      index: index, label: spec.label, spec: spec, status: status, outcome: reason,
      placed: fin.progress.placed, skipped: fin.progress.skipped, count: fin.count, eta: fin.eta, rEff: fin.rEff,
      metrics: { eta: fin.eta, rEff: fin.rEff, count: fin.count }, units: fin.units, unitMeta: fin.unitMeta, unitsHash: fin.unitsHash, notes: fin.notes, skippedSteps: fin.skippedSteps, events: fin.events,
    };
  }
  function runAttemptSync(recipe, spec, index) {
    const it = attemptSteps(recipe, spec, index, 1 << 30);
    for (;;) { const s = it.next(); if (s.done) return s.value; }
  }
  const tick = () => new Promise(r => (typeof setTimeout === "function" ? setTimeout(r, 0) : r()));

  // K2.3 Unified Constraint Energy & Energy Settle (contracts section 7)
  const constraintTerms = new Map();
  function checkTermGradient(term, g) {
    const dim = g.dim, eps = 1e-6, shape = Object.keys(g.shapes).at(0);
    const params = shape === "disk" ? { r: 1 } : {};
    const mk = (id, x) => g.canonicalize({ id, coords: x, orientation: null, shape, params });
    const ctx = { container: null, tolerance: 0 };
    if (typeof term.unitEnergy === "function" && typeof term.unitGradient === "function") {
      const c = Array.from({ length: dim }, (_, i) => 0.37 * (i + 1));
      const u = mk(0, c), grad = term.unitGradient(u, ctx);
      if (!Array.isArray(grad) || grad.length !== dim) throw new KernelError("BAD_TERM", "unitGradient wrong length");
      for (let d = 0; d < dim; d++) {
        const cp = c.slice(), cm = c.slice(); cp.splice(d, 1, c.at(d) + eps); cm.splice(d, 1, c.at(d) - eps);
        const fd = (term.unitEnergy(mk(0, cp), ctx) - term.unitEnergy(mk(0, cm), ctx)) / (2 * eps);
        const denom = Math.max(1, Math.abs(fd), Math.abs(grad.at(d)));
        if (Math.abs(fd - grad.at(d)) / denom > 1e-4) throw new KernelError("BAD_GRADIENT", "unitGradient failed finite-diff check");
      }
    }
    if (typeof term.pairEnergy === "function" && typeof term.pairGradient === "function") {
      const ca = Array.from({ length: dim }, (_, i) => 0.19 * (i + 1));
      const cb = Array.from({ length: dim }, (_, i) => 1.43 * (i + 1));
      const ua = mk(0, ca), ub = mk(1, cb), pg = term.pairGradient(ua, ub, ctx);
      if (!pg || !Array.isArray(pg.a) || !Array.isArray(pg.b)) throw new KernelError("BAD_TERM", "pairGradient must return a and b");
      for (let d = 0; d < dim; d++) {
        const cp = ca.slice(), cm = ca.slice(); cp.splice(d, 1, ca.at(d) + eps); cm.splice(d, 1, ca.at(d) - eps);
        const fd = (term.pairEnergy(mk(0, cp), ub, ctx) - term.pairEnergy(mk(0, cm), ub, ctx)) / (2 * eps);
        const denom = Math.max(1, Math.abs(fd), Math.abs(pg.a.at(d)));
        if (Math.abs(fd - pg.a.at(d)) / denom > 1e-4) throw new KernelError("BAD_GRADIENT", "pairGradient.a failed finite-diff check");
      }
    }
  }
  function registerConstraintTerm(term) {
    if (!isPlain(term) || typeof term.id !== "string" || !term.id) throw new KernelError("BAD_TERM", "term needs string id");
    if (term.apiVersion !== KERNEL_API) throw new KernelError("BAD_TERM", "apiVersion must be " + KERNEL_API);
    if (term.kind !== "hard" && term.kind !== "soft") throw new KernelError("BAD_TERM", "kind must be hard or soft");
    const w = term.weight === undefined ? 1 : term.weight;
    if (!isNum(w) || w < 0) throw new KernelError("BAD_TERM", "weight must be >= 0");
    if (term.range !== undefined && term.range !== null && (!isNum(term.range) || term.range <= 0)) throw new KernelError("BAD_TERM", "range must be > 0 or null");
    const g = geometries.get(term.geometryId || "default_circle_geometry");
    if (g) checkTermGradient(term, g);
    const entry = Object.assign({}, term, { weight: w, range: term.range === undefined ? null : term.range });
    constraintTerms.set(term.id, entry);
    return term.id;
  }
  function unregisterConstraintTerm(id) { return constraintTerms.delete(id); }
  // Terms used when a caller names none. An optIn term (a plugin's extra force) must be asked for by id.
  function defaultTermIds() { return Array.from(constraintTerms.values()).filter(t => !t.optIn).map(t => t.id); }
  function evaluateEnergy(units, container, termIds, cfg) {
    const ids = Array.isArray(termIds) ? termIds : defaultTermIds();
    const ctx = { container: container || null, tolerance: (cfg && isNum(cfg.tolerance)) ? cfg.tolerance : 0 };
    let total = 0; const byTerm = {};
    for (let t = 0; t < ids.length; t++) {
      const term = constraintTerms.get(ids.at(t));
      if (!term) continue;
      let e = 0;
      if (typeof term.unitEnergy === "function") for (let i = 0; i < units.length; i++) e += term.unitEnergy(units.at(i), ctx);
      if (typeof term.pairEnergy === "function") {
        for (let i = 0; i < units.length; i++) for (let j = i + 1; j < units.length; j++) {
          const a = units.at(i), b = units.at(j);
          const pairE = a.id <= b.id ? term.pairEnergy(a, b, ctx) : term.pairEnergy(b, a, ctx);
          e += pairE;
        }
      }
      e *= term.weight;
      byTerm[term.id] = zeroFix(e);
      total += e;
    }
    return { total: zeroFix(total), byTerm };
  }
  function termWeight(settle, term) {
    const w = isPlain(settle.termWeights) ? settle.termWeights[term.id] : undefined;
    return isNum(w) && w >= 0 ? w : term.weight;
  }
  // Two units on one spot have no direction between them, so the choice is a stated rule: `direction`, turned by a
  // seeded angle of at most `spread` degrees. 0 is always that direction; 180 allows any. Keyed by the pair, so other
  // units never change it. Runs only when a pair coincides.
  function sameSpotDirection(rule, dim, key) {
    const r = rule === undefined ? {} : rule, spread = isPlain(r) && r.spread !== undefined ? r.spread : 0;
    let base = isPlain(r) && r.direction !== undefined ? r.direction : null;
    if (base === null) base = new Array(dim).fill(0).map((v, d) => d === 0 ? 1 : 0);
    const len = Array.isArray(base) && base.length === dim && base.every(isNum) ? Math.hypot(...base) : 0;
    if (!isPlain(r) || !(len > 0) || !isNum(len) || !isNum(spread) || spread < 0 || spread > 180)
      throw new KernelError("BAD_SAME_SPOT", "settle.sameSpot needs a non-zero direction with one number per axis and a spread from 0 to 180 degrees");
    base = base.map(v => v / len);
    if (spread === 0) return base;
    const rng = makeRng(key.seed, key.attempt, key.step, "same_spot|" + key.a + "|" + key.b);
    const turn = spread * Math.PI / 180 * rng();
    if (dim === 1) return turn > Math.PI / 2 ? [-base[0]] : base;
    let side, size = 0;
    while (!(size > 1e-6)) {                 // a random direction at right angles to base
      side = base.map(() => Math.sqrt(-2 * Math.log(1 - rng())) * Math.cos(2 * Math.PI * rng()));
      const along = side.reduce((s, v, d) => s + v * base[d], 0);
      side = side.map((v, d) => v - along * base[d]); size = Math.hypot(...side);
    }
    return base.map((v, d) => v * Math.cos(turn) + side[d] / size * Math.sin(turn));
  }
  function energySettleStage(view, ctx) {
    const cfg = view.config || {};
    if (!cfg.settle || cfg.settle.mode !== "energy") return patchOf(Array.of());
    const ids = Array.isArray(cfg.settle.termIds) ? cfg.settle.termIds : defaultTermIds();
    const activeTerms = ids.map(id => constraintTerms.get(id)).filter(Boolean);
    if (!activeTerms.length) return patchOf(Array.of());
    const g = view.geometry, dim = g.dim, tol = ctx.tolerance || 0;
    const rawUnits = view.internal ? view.internal.units() : view.units;
    const pos = rawUnits.map(u => u.coords.slice());
    const fixed = rawUnits.map(u => { const m = view.meta(u.id); return !!(m && m.role === "fixed"); });
    const kHard = (cfg.settle && isNum(cfg.settle.stiffness)) ? cfg.settle.stiffness : 8.0;
    const lr = (cfg.settle && isNum(cfg.settle.stepSize)) ? cfg.settle.stepSize : 0.04;
    const maxIter = (cfg.settle && isInt(cfg.settle.maxIter)) ? cfg.settle.maxIter : 60;
    const eCtx = { container: view.container, tolerance: tol };
    const sample = view.internal && view.internal.sample;      // only at log level "verbose"
    for (let it = 0; it < maxIter; it++) {
      let overlapEnergy = 0;
      const grad = pos.map(() => new Array(dim).fill(0));
      const curUnits = rawUnits.map((u, idx) => Object.assign({}, u, { coords: pos.at(idx) }));
      for (let t = 0; t < activeTerms.length; t++) {
        const term = activeTerms.at(t), w = termWeight(cfg.settle, term), before = grad.map(v => v.slice());
        if (typeof term.unitGradient === "function") {
          for (let i = 0; i < curUnits.length; i++) if (!fixed.at(i)) {
            const ug = term.unitGradient(curUnits.at(i), eCtx);
            for (let d = 0; d < dim; d++) grad.at(i).splice(d, 1, grad.at(i).at(d) + w * ug.at(d));
          }
        }
        if (typeof term.pairGradient === "function") {
          for (let i = 0; i < curUnits.length; i++) for (let j = i + 1; j < curUnits.length; j++) {
            const pg = term.pairGradient(curUnits.at(i), curUnits.at(j), eCtx);
            for (let d = 0; d < dim; d++) {
              if (!fixed.at(i)) grad.at(i).splice(d, 1, grad.at(i).at(d) + w * pg.a.at(d));
              if (!fixed.at(j)) grad.at(j).splice(d, 1, grad.at(j).at(d) + w * pg.b.at(d));
            }
          }
        }
        if (!grad.every(v => v.every(isNum))) {       // one broken term must not stop the others (contracts 7.2)
          for (let i = 0; i < grad.length; i++) grad[i] = before[i];
          activeTerms.splice(t--, 1);
          ctx.log("TERM_DISABLED", { term: term.id, iter: it });
        }
      }
      for (let i = 0; i < curUnits.length; i++) {
        for (let j = i + 1; j < curUnits.length; j++) {
          if (fixed.at(i) && fixed.at(j)) continue;
          const cl = g.clearance(curUnits.at(i), curUnits.at(j));
          if (cl < tol) {
            const pen = kHard * (tol - cl);
            overlapEnergy += 0.5 * pen * (tol - cl);
            let dist = 0;
            for (let d = 0; d < dim; d++) dist += Math.pow(pos.at(j).at(d) - pos.at(i).at(d), 2);
            dist = Math.sqrt(dist);
            const apart = dist > 0 ? null : sameSpotDirection(cfg.settle.sameSpot, dim, { seed: cfg.seed | 0, attempt: view.attemptIndex, step: view.step, a: curUnits.at(i).id, b: curUnits.at(j).id });
            for (let d = 0; d < dim; d++) {            // dE/dp_i = +pen * unit(i -> j)
              const dir = dist > 0 ? (pos.at(j).at(d) - pos.at(i).at(d)) / dist : apart[d];
              if (!fixed.at(i)) grad.at(i).splice(d, 1, grad.at(i).at(d) + pen * dir);
              if (!fixed.at(j)) grad.at(j).splice(d, 1, grad.at(j).at(d) - pen * dir);
            }
          }
        }
      }
      let maxStep = 0;
      for (let i = 0; i < curUnits.length; i++) {
        if (fixed.at(i)) continue;
        const length = lr * Math.hypot(...grad.at(i));     // limit the length, not each axis, so the direction survives
        const shrink = length > 0.5 ? 0.5 / length : 1;
        for (let d = 0; d < dim; d++) {
          const step = -lr * grad.at(i).at(d) * shrink;
          pos.at(i).splice(d, 1, pos.at(i).at(d) + step);
          maxStep = Math.max(maxStep, Math.abs(step));
        }
      }
      const last = maxStep < 1e-5 || it === maxIter - 1;
      if (sample && (it % 10 === 0 || last)) {             // the energy and steepest pull at the start of this iteration
        let energy = overlapEnergy;
        for (const term of activeTerms) {
          let e = 0;
          if (typeof term.unitEnergy === "function") for (const u of curUnits) e += term.unitEnergy(u, eCtx);
          if (typeof term.pairEnergy === "function") for (let i = 0; i < curUnits.length; i++) for (let j = i + 1; j < curUnits.length; j++) e += term.pairEnergy(curUnits[i], curUnits[j], eCtx);
          energy += termWeight(cfg.settle, term) * e;
        }
        const steepest = grad.reduce((m, v, i) => fixed.at(i) ? m : Math.max(m, Math.hypot(...v)), 0);
        sample({ iter: it, energy: isNum(energy) ? zeroFix(energy) : null, maxGrad: isNum(steepest) ? steepest : null });
      }
      if (last) break;
    }
    const ops = Array.of();
    for (let i = 0; i < rawUnits.length; i++) {
      if (fixed.at(i)) continue;
      const oldC = rawUnits.at(i).coords, newC = pos.at(i);
      if (oldC.some((v, d) => v !== newC.at(d))) ops.push({ op: "update", id: rawUnits.at(i).id, set: { coords: newC } });
    }
    return patchOf(ops);
  }
  registerStageImpl("adjust", energySettleStage, { id: "energy_settle", scope: "settle", order: 80 }, true);

  // K2.5 QUBO Adapter (contracts 9.3): "which of these candidate placements?" written as a yes/no problem an outside solver
  // can take. Energy = offset + sum(linear * x) + sum(quadratic * x * x); lower is better. A selected unit earns its reward.
  const QUBO_ASK_ABOVE = 500;               // variables; larger problems need confirmLarge
  function compileQUBO(request) {
    const o = request;
    const bad = (message) => { throw new KernelError("BAD_QUBO", message); };
    if (!isPlain(o) || arguments.length > 1) bad("compileQUBO takes one request object: { candidates, container, tolerance, termIds, cardinality, penalty, limits }");
    const g = isPlain(o.geometry) || typeof o.geometry === "object" && o.geometry ? o.geometry : getGeometry(o.geometry || "default_circle_geometry");
    const container = o.container || null, tol = o.tolerance === undefined ? 0 : o.tolerance, limits = o.limits || {};
    if (!isNum(tol)) bad("tolerance must be a finite number");
    const supplied = typeof o.discretizer === "function" ? o.discretizer({ geometry: g, container, tolerance: tol }) : o.candidates;
    if (!Array.isArray(supplied)) bad("candidates must be a list, or discretizer a function that returns one");
    const clean = (list, what) => list.map((c, k) => {
      const u = Object.assign({ orientation: null }, c, { id: k }), errs = isPlain(c) ? g.validateUnit(u) : ["not an object"];
      if (errs.length) bad(what + " " + k + " is not a valid unit: " + errs.join(", "));
      const { group, ...plain } = u;
      return g.canonicalize(plain);
    });
    const cands = clean(supplied, "candidate"), fixed = clean(Array.isArray(o.fixed) ? o.fixed : Array.of(), "fixed unit");
    const groupOf = supplied.map(c => c.group === undefined || c.group === null ? null : c.group);
    if (groupOf.some(x => x !== null && typeof x !== "string" && !isInt(x))) bad("a candidate's group must be a string or a whole number");

    const termIds = Array.isArray(o.termIds) ? o.termIds.slice() : defaultTermIds();
    const terms = termIds.map(id => constraintTerms.get(id) || bad("no term registered as " + id));
    let reach = Math.max(0, tol) + (g.epsilon ? g.epsilon.pair : 0);
    for (const t of terms) {
      if (typeof t.globalEnergy === "function") throw new KernelError("NOT_QUADRATIC", "term " + t.id + " looks at the whole layout, which pairs of yes/no choices cannot express");
      if (typeof t.pairEnergy === "function") {
        if (!isNum(t.range)) throw new KernelError("MISSING_RANGE", "term " + t.id + " needs a finite range before its pairs can be listed");
        reach = Math.max(reach, t.range);
      }
    }
    const card = o.cardinality || null;
    if (card && (!isInt(card.target) || card.target < 1 || (card.mode !== undefined && card.mode !== "max" && card.mode !== "exact"))) bad("cardinality is { mode: 'max' | 'exact', target } with a target of 1 or more");
    const exact = !!card && card.mode === "exact", target = card ? card.target : null;
    const reward = o.reward === undefined ? "measure" : o.reward;
    if (reward !== "measure" && !isNum(reward)) bad("reward must be 'measure' or a finite number");

    // Rules between two units. Pair terms count only up to their range, measured between surfaces.
    const eCtx = { container, tolerance: tol }, finite = (v, what) => { if (!isNum(v)) throw new KernelError("NON_FINITE", what + " is not a finite number"); return v; };
    const soft = terms.filter(t => t.kind === "soft"), hard = terms.filter(t => t.kind === "hard");
    const inOrder = (f, a, b) => a.id <= b.id ? f(a, b, eCtx) : f(b, a, eCtx);
    const near = (t, a, b) => g.clearance(a, b) <= t.range;
    const clash = (a, b) => !separated(g, a, b, tol) || hard.some(t => typeof t.pairEnergy === "function" && near(t, a, b) && finite(inOrder(t.pairEnergy, a, b), "pair energy of " + t.id) > 0);
    const pull = (a, b) => soft.reduce((e, t) => typeof t.pairEnergy === "function" && near(t, a, b) ? e + t.weight * finite(inOrder(t.pairEnergy, a, b), "pair energy of " + t.id) : e, 0);

    // Candidates that can never be used are left out before anything is counted.
    const removed = Array.of(), variables = Array.of(), linear = Array.of();
    for (let k = 0; k < cands.length; k++) {
      const u = cands[k];
      const reason = container && !contained(g, u, container) ? "OUTSIDE_CONTAINER"
        : hard.some(t => typeof t.unitEnergy === "function" && finite(t.unitEnergy(u, eCtx), "energy of " + t.id) > 0) ? "HARD_TERM"
        : fixed.some(f => clash(f, u)) ? "FIXED_UNIT" : null;
      if (reason) { removed.push({ candidateIndex: k, reason }); continue; }
      let e = -finite(reward === "measure" ? g.measure(u) : reward, "reward");
      for (const t of soft) if (typeof t.unitEnergy === "function") e += t.weight * finite(t.unitEnergy(u, eCtx), "energy of " + t.id);
      for (const f of fixed) e += pull(f, u);
      variables.push({ index: variables.length, candidateIndex: k, group: groupOf[k] });
      linear.push(finite(e, "coefficient"));
    }
    const n = variables.length;
    // "At most" needs a few helper variables that count the unused places. They sit after the candidates, in group "slack".
    const count = new Array(n).fill(1);
    if (card && !exact && target < n) for (let left = target, bit = 1; left > 0; bit *= 2) { const c = Math.min(bit, left); count.push(c); left -= c; }
    const counted = !!card && (exact || target < n), total = counted ? count.length : n;

    // Neighbours come from the grid. The size is known before the heavy work, and a large problem asks first.
    const grid = new GridIndex(g.dim), pairs = Array.from({ length: n }, () => Array.of());
    for (let b = 0; b < n; b++) {
      const u = cands[variables[b].candidateIndex];
      for (const a of grid.query(g.bounds(u, reach))) pairs[a].push(b);
      grid.insert(b, g.bounds(u, 0));
    }
    const byGroup = new Map();
    variables.forEach(v => { if (v.group !== null) { const l = byGroup.get(v.group); if (l) l.push(v.index); else byGroup.set(v.group, Array.of(v.index)); } });
    let grouped = 0; byGroup.forEach(l => { grouped += l.length * (l.length - 1) / 2; });
    const entries = counted ? total * (total - 1) / 2 : Math.min(n * (n - 1) / 2, pairs.reduce((m, l) => m + l.length, 0) + grouped);
    const size = { variables: total, entries, bytes: Math.round(entries * 30 + total * 60) }, over = (m, own) => { throw new KernelError("TOO_LARGE", m, Object.assign({ canConfirm: !own }, size)); };
    if (isInt(limits.maxQuboVars) && total > limits.maxQuboVars) over(total + " variables, more than the limit of " + limits.maxQuboVars, true);
    if (isInt(limits.maxEntries) && entries > limits.maxEntries) over("about " + entries + " entries, more than the limit of " + limits.maxEntries, true);
    if (total > QUBO_ASK_ABOVE && o.confirmLarge !== true) over(total + " variables and up to " + entries + " entries, about " + Math.max(1, Math.round(size.bytes / 1e6)) + " MB as a file. Pass confirmLarge: true to go on", false);

    const conflict = Array.from({ length: n }, () => new Set()), quad = Array.from({ length: n }, () => new Map());
    for (let a = 0; a < n; a++) for (const b of pairs[a]) {
      const u = cands[variables[a].candidateIndex], v = cands[variables[b].candidateIndex];
      if (clash(u, v)) { conflict[a].add(b); continue; }          // never both, so their pull on each other does not matter
      const e = pull(u, v);
      if (e !== 0) quad[a].set(b, finite(e, "coefficient"));
    }
    byGroup.forEach(l => { for (let x = 0; x < l.length; x++) for (let y = x + 1; y < l.length; y++) { conflict[l[x]].add(l[y]); quad[l[x]].delete(l[y]); } });

    // Penalties large enough that breaking a rule never pays. gain: the most one unit can lower the energy. range: the most
    // the whole objective can vary. An exact count outranks the objective; overlaps outrank the count, so a count that does
    // not fit is missed rather than met with overlapping units.
    const helps = linear.map(e => -e); let up = 0, down = 0;
    linear.forEach(e => { if (e > 0) up += e; else down -= e; });
    quad.forEach((row, a) => row.forEach((e, b) => { if (e < 0) { helps[a] -= e; helps[b] -= e; down -= e; } else up += e; }));
    const gain = helps.reduce((m, h) => Math.max(m, h), 0) || 1, range = (up + down) || 1;
    const need = { count: counted ? (exact ? range : gain) : 0 };
    const own = o.penalty && o.penalty.values ? o.penalty.values : null, factor = o.penalty && o.penalty.factor !== undefined ? o.penalty.factor : 1.5;
    if (own ? ![own.hard, own.count].every(v => v === undefined || (isNum(v) && v > 0)) : !(isNum(factor) && factor > 1)) bad("penalty is { factor } above 1, or { values: { hard, count } } above 0");
    const pCount = counted ? (own && own.count !== undefined ? own.count : factor * need.count) : 0;
    need.hard = gain + (exact ? pCount * (2 * target - 1) : 0);
    const pHard = own && own.hard !== undefined ? own.hard : factor * need.hard;
    const enough = pHard > need.hard && (!counted || pCount > need.count);

    const lin = linear.concat(count.slice(n).map(() => 0)), rows = Array.of(), cols = Array.of(), values = Array.of(), degree = new Array(total).fill(0);
    let offset = 0;
    if (counted) { offset = pCount * target * target; for (let a = 0; a < total; a++) lin[a] += pCount * count[a] * (count[a] - 2 * target); }
    const put = (a, b, v) => { if (v === 0) return; rows.push(a); cols.push(b); values.push(finite(v, "coefficient")); degree[a]++; degree[b]++; };
    for (let a = 0; a < total; a++) {
      const row = a < n ? quad[a] : new Map(), never = a < n ? conflict[a] : new Set(), at = (b) => (never.has(b) ? pHard : row.get(b) || 0) + (counted ? 2 * pCount * count[a] * count[b] : 0);
      if (counted) for (let b = a + 1; b < total; b++) put(a, b, at(b));
      else for (const b of Array.from(new Set([...row.keys(), ...never])).sort((x, y) => x - y)) put(a, b, at(b));
    }
    lin.forEach(v => finite(v, "coefficient")); finite(offset, "offset");
    for (let a = n; a < total; a++) variables.push({ index: a, candidateIndex: cands.length + a - n, group: "slack" });
    const core = { schemaVersion: 1, variables, linear: lin.map(zeroFix), quadratic: { rows, cols, values }, offset };
    return Object.assign({}, core, {
      penalties: { hard: pHard, count: pCount, auto: !own, enough },
      stats: { n: total, nnz: values.length, density: total > 1 ? values.length / (total * (total - 1) / 2) : 0, maxDegree: degree.reduce((m, d) => Math.max(m, d), 0), slack: total - n, removed },
      hashes: { candidates: hashCanonical(cands), problem: hashCanonical(core) },
      context: { geometryId: g.id, container, tolerance: tol, termIds, cardinality: card ? { mode: exact ? "exact" : "max", target } : null, candidates: cands, fixed }
    });
  }

  function quboBits(bits, n) {
    const list = typeof bits === "string" ? bits.split("") : (isPlain(bits) && bits.bits !== undefined ? quboBits(bits.bits, n) : bits);
    if (!Array.isArray(list) || list.length !== n || !list.every(b => b === 0 || b === 1 || b === "0" || b === "1" || b === true || b === false)) throw new KernelError("BAD_QUBO", "a sample needs one 0 or 1 for each of the " + n + " variables");
    return list.map(b => (b === 1 || b === "1" || b === true) ? 1 : 0);
  }
  function quboEnergy(problem, x) {
    let e = problem.offset;
    problem.linear.forEach((v, i) => { if (x[i]) e += v; });
    const q = problem.quadratic;
    for (let k = 0; k < q.values.length; k++) if (x[q.rows[k]] && x[q.cols[k]]) e += q.values[k];
    return zeroFix(e);
  }
  // Turns a solver's answer into an ordinary patch. Nothing is trusted: energy and conflicts are worked out again here, and
  // the patch still goes through Validate. repair drops clashing units, lowest reward first, and then any beyond the count.
  function decodeQUBO(problem, bits, opts) {
    const c = isPlain(problem) ? problem.context : null;
    if (!isPlain(c) || !Array.isArray(c.candidates) || !Array.isArray(problem.variables)) throw new KernelError("BAD_QUBO", "this is not a problem made by compileQUBO");
    const x = quboBits(bits, problem.variables.length), g = getGeometry(c.geometryId), cands = c.candidates, fixed = c.fixed || Array.of();
    const hard = (c.termIds || Array.of()).map(id => constraintTerms.get(id)).filter(t => t && t.kind === "hard" && typeof t.pairEnergy === "function"), eCtx = { container: c.container, tolerance: c.tolerance };
    const clash = (a, b) => !separated(g, a, b, c.tolerance) || hard.some(t => g.clearance(a, b) <= t.range && (a.id <= b.id ? t.pairEnergy(a, b, eCtx) : t.pairEnergy(b, a, eCtx)) > 0);
    let picked = problem.variables.filter(v => x[v.index] && v.candidateIndex < cands.length);
    const conflictsOf = (list) => {
      const out = Array.of(), grid = new GridIndex(g.dim), groups = new Map(), reach = Math.max(0, c.tolerance, ...hard.map(t => t.range)) + (g.epsilon ? g.epsilon.pair : 0);
      list.forEach((v, k) => {
        const u = cands[v.candidateIndex];
        if (c.container && !contained(g, u, c.container)) out.push({ kind: "OUTSIDE_CONTAINER", candidates: Array.of(v.candidateIndex) });
        if (fixed.some(f => clash(f, u))) out.push({ kind: "FIXED_UNIT", candidates: Array.of(v.candidateIndex) });
        for (const m of grid.query(g.bounds(u, reach))) if (clash(cands[list[m].candidateIndex], u)) out.push({ kind: "OVERLAP", candidates: Array.of(list[m].candidateIndex, v.candidateIndex) });
        if (v.group !== null && groups.has(v.group)) out.push({ kind: "GROUP", candidates: Array.of(groups.get(v.group), v.candidateIndex) }); else if (v.group !== null) groups.set(v.group, v.candidateIndex);
        grid.insert(k, g.bounds(u, 0));
      });
      return out;
    };
    const conflicts = conflictsOf(picked), limit = c.cardinality, selected = picked.length;
    if (limit && (selected > limit.target || (limit.mode === "exact" && selected < limit.target))) conflicts.push({ kind: "COUNT", selected, target: limit.target, mode: limit.mode });
    let repaired = false;
    if (opts && opts.repair && conflicts.length) {
      const worth = (v) => g.measure(cands[v.candidateIndex]), keep = Array.of();
      for (const v of picked.slice().sort((a, b) => (worth(b) - worth(a)) || (a.index - b.index))) {
        if (limit && keep.length >= limit.target) break;
        if (!conflictsOf(keep.concat(Array.of(v))).length) keep.push(v);
      }
      repaired = keep.length !== picked.length;
      picked = keep.sort((a, b) => a.index - b.index);
    }
    const left = repaired ? conflictsOf(picked) : conflicts.filter(k => k.kind !== "COUNT");
    const units = picked.map(v => cands[v.candidateIndex]);
    return {
      patch: patchOf(picked.map(v => { const u = cands[v.candidateIndex]; return { op: "add", unit: { id: null, coords: u.coords.slice(), orientation: u.orientation, shape: u.shape, params: Object.assign({}, u.params) }, role: "proposed", gen: 0 }; })),
      feasible: left.length === 0 && !(limit && (units.length > limit.target || (limit.mode === "exact" && units.length < limit.target))), conflicts, repaired,
      candidates: picked.map(v => v.candidateIndex), count: { placed: units.length, target: limit ? limit.target : null, mode: limit ? limit.mode : null, reached: !limit || limit.mode !== "exact" || units.length === limit.target },
      energy: quboEnergy(problem, x), eta: left.length ? null : computeEta(g, fixed.concat(units), c.container)
    };
  }
  // Checks a solver's whole answer (contracts 9.4, QuboSamples, or a plain list of samples) and ranks it: usable answers
  // first, then lowest energy as worked out here, then the solver's own order.
  function scoreQuboSamples(result, problem, opts) {
    const list = Array.isArray(result) ? result : isPlain(result) && Array.isArray(result.samples) ? result.samples : null;
    if (!list) throw new KernelError("BAD_QUBO", "samples must be a list, or an object that holds one");
    const samples = list.map((s, k) => {
      const d = decodeQUBO(problem, s, opts), said = isPlain(s) && s.energy !== undefined ? s.energy : null;
      return Object.assign({ sampleIndex: k, claimedEnergy: said, energyMatches: said === null ? null : isNum(said) && Math.abs(said - d.energy) <= 1e-9 * Math.max(1, Math.abs(d.energy), Math.abs(problem.offset)) }, d);
    });
    samples.sort((a, b) => (Number(b.feasible) - Number(a.feasible)) || (a.energy - b.energy) || (a.sampleIndex - b.sampleIndex));
    const claimed = isPlain(result) ? result.problemHash : undefined;
    return { best: samples.length ? samples[0] : null, samples, problemMatches: claimed === undefined ? null : claimed === hashCanonical(problem) || claimed === problem.hashes.problem };
  }

  // K4.5 Stage 1: Unsigned BuildIdentity & manifestHash
  function computeManifestHash(manifest) {
    if (!isPlain(manifest)) return null;
    const unsigned = Object.assign({}, manifest);
    delete unsigned.signature;
    return hashCanonical(unsigned);
  }

  function computeBuildIdentity(manifest, branding) {
    const hasManifest = isPlain(manifest);
    const manifestHash = hasManifest ? computeManifestHash(manifest) : null;
    const hasValidBranding = isPlain(branding) && typeof branding.name === "string" && branding.name.trim().length > 0;
    let badgeState = "developer-build";
    let originKind = "official-dev";
    if (hasManifest) {
      badgeState = "unverified-build";
      originKind = "custom";
    } else if (hasValidBranding) {
      badgeState = "custom-build";
      originKind = "custom";
    }
    const buildMeta = (hasManifest && isPlain(manifest.build)) ? manifest.build : {};
    const catMeta = (hasManifest && isPlain(manifest.catalog)) ? manifest.catalog : {};
    return {
      schemaVersion: 1,
      origin: {
        kind: originKind,
        source: typeof buildMeta.source === "string" ? buildMeta.source : (hasValidBranding && typeof branding.sourceUrl === "string" ? branding.sourceUrl : null),
        commit: typeof buildMeta.commit === "string" ? buildMeta.commit : null
      },
      manifestHash: manifestHash,
      catalog: { id: typeof catMeta.id === "string" ? catMeta.id : null, trust: "none" },
      modified: false,
      badgeState: badgeState
    };
  }

  function getBuildIdentity() {
    const gObj = typeof window !== "undefined" ? window : globalThis;
    const manifest = (gObj && isPlain(gObj.FDIP_MANIFEST)) ? gObj.FDIP_MANIFEST : null;
    const branding = (gObj && isPlain(gObj.FDIP_BRANDING)) ? gObj.FDIP_BRANDING : null;
    return computeBuildIdentity(manifest, branding);
  }

  // K2.2 Post-settlement effective-fit analyzer (schemaVersion: 1)
  function wrapAnglePi(a) {
    if (!isNum(a)) return null;
    const TWO_PI = 2 * Math.PI;
    let w = (a + Math.PI) % TWO_PI;
    if (w < 0) w += TWO_PI;
    w -= Math.PI;
    if (w <= -Math.PI) w += TWO_PI;
    return zeroFix(w);
  }

  function inferEffectiveFitForm(dim, seedForm) {
    if (seedForm === "polar2" || seedForm === "spherical3" || seedForm === "hyper" || seedForm === "cartesian" || seedForm === "custom") {
      return seedForm;
    }
    if (dim === 2) return "polar2";
    if (dim === 3) return "spherical3";
    if (dim > 3) return "hyper";
    return "cartesian";
  }

  function coordsToForm(pt, origin, form) {
    const dim = pt.length;
    const d = new Array(dim);
    for (let i = 0; i < dim; i++) {
      const o = (origin && isNum(origin.at(i))) ? origin.at(i) : 0;
      d.splice(i, 1, pt.at(i) - o);
    }
    if (form === "cartesian" || form === "custom" || dim === 1) {
      return d.map(zeroFix);
    }
    if (form === "polar2" && dim >= 2) {
      const x = d.at(0), y = d.at(1);
      const r = Math.hypot(x, y);
      const theta = r === 0 ? null : zeroFix(Math.atan2(y, x));
      return Array.of(zeroFix(r), theta);
    }
    if (form === "spherical3" && dim >= 3) {
      const x = d.at(0), y = d.at(1), z = d.at(2);
      const r = Math.hypot(x, y, z);
      if (r === 0) return Array.of(0, null, null);
      const cz = Math.max(-1, Math.min(1, z / r));
      const theta = zeroFix(Math.acos(cz));
      const phi = (x === 0 && y === 0) ? null : zeroFix(Math.atan2(y, x));
      return Array.of(zeroFix(r), theta, phi);
    }
    let sumSq = 0;
    for (let i = 0; i < dim; i++) sumSq += d.at(i) * d.at(i);
    const r = Math.sqrt(sumSq);
    if (r === 0) {
      const out = Array.of(0);
      for (let i = 1; i < dim; i++) out.push(null);
      return out;
    }
    const out = Array.of(zeroFix(r));
    for (let i = 0; i < dim - 1; i++) {
      let remSq = 0;
      for (let j = i; j < dim; j++) remSq += d.at(j) * d.at(j);
      if (remSq === 0) {
        out.push(null);
      } else if (i === dim - 2) {
        out.push(zeroFix(Math.atan2(d.at(dim - 1), d.at(dim - 2))));
      } else {
        const c = Math.max(-1, Math.min(1, d.at(i) / Math.sqrt(remSq)));
        out.push(zeroFix(Math.acos(c)));
      }
    }
    return out;
  }

  function formDelta(seedTerms, actualTerms, form) {
    const len = seedTerms.length;
    const delta = new Array(len);
    for (let i = 0; i < len; i++) {
      const s = seedTerms.at(i), a = actualTerms.at(i);
      if (!isNum(s) || !isNum(a)) {
        delta.splice(i, 1, null);
        continue;
      }
      const isAngular =
        (form === "polar2" && i === 1) ||
        (form === "spherical3" && (i === 1 || i === 2)) ||
        (form === "hyper" && i >= 1);
      delta.splice(i, 1, isAngular ? wrapAnglePi(a - s) : zeroFix(a - s));
    }
    return delta;
  }

  function analyzeEffectiveFit(params) {
    const p = params || {};
    const units = Array.isArray(p.units) ? p.units : (Array.isArray(p.finalUnits) ? p.finalUnits : Array.of());
    const metas = Array.isArray(p.unitMeta) ? p.unitMeta : Array.of();
    const dim = isInt(p.dim) && p.dim >= 1 ? p.dim : (units.at(0) && Array.isArray(units.at(0).coords) ? units.at(0).coords.length : 2);
    const seedForm = (p.seedExpression && p.seedExpression.form) || p.form || null;
    const form = inferEffectiveFitForm(dim, seedForm);

    const metaById = new Map();
    for (let i = 0; i < metas.length; i++) {
      const m = metas.at(i);
      if (m && isInt(m.id)) metaById.set(m.id, m);
    }

    let origin = new Array(dim).fill(0);
    for (let i = 0; i < metas.length; i++) {
      const m = metas.at(i);
      if (m && m.role === "seed") {
        const su = units.find(u => u.id === m.id);
        if (su && Array.isArray(su.coords) && su.coords.length === dim) {
          origin = su.coords.map(zeroFix);
          break;
        }
      }
    }

    const samples = Array.of();
    const byStage = {};
    let fillersCount = 0, movedCount = 0, totalDisp = 0, maxDisp = 0;

    for (let i = 0; i < units.length; i++) {
      const u = units.at(i);
      const m = metaById.get(u.id) || {};
      if (m.role === "filler" || (m.gen || 0) > 0) {
        fillersCount++;
        continue;
      }
      if (!Array.isArray(m.anchor) || m.anchor.length !== dim) continue;

      let sq = 0;
      for (let d = 0; d < dim; d++) {
        const diff = u.coords.at(d) - m.anchor.at(d);
        sq += diff * diff;
      }
      const disp = zeroFix(Math.sqrt(sq));
      totalDisp += disp;
      if (disp > maxDisp) maxDisp = disp;
      if (disp > 1e-12) movedCount++;

      const movedMap = {};
      if (isPlain(m.moved)) {
        const stageKeys = Object.keys(m.moved).sort();
        for (let k = 0; k < stageKeys.length; k++) {
          const sk = stageKeys.at(k);
          const sv = m.moved[sk];
          if (isNum(sv)) {
            movedMap[sk] = zeroFix(sv);
            if (!byStage[sk]) byStage[sk] = { totalDisplacement: 0, unitsAffected: 0 };
            byStage[sk].totalDisplacement = zeroFix(byStage[sk].totalDisplacement + sv);
            if (sv > 1e-12) byStage[sk].unitsAffected++;
          }
        }
      }

      const seedTerms = coordsToForm(m.anchor, origin, form);
      const actualTerms = coordsToForm(u.coords, origin, form);
      const deltaTerms = formDelta(seedTerms, actualTerms, form);

      samples.push({
        n: m.n === undefined ? null : m.n,
        id: u.id,
        seed: seedTerms,
        actual: actualTerms,
        delta: deltaTerms,
        displacement: disp,
        moved: movedMap
      });
    }

    const termCount = samples.length ? samples.at(0).delta.length : dim;
    const sumSq = new Array(termCount).fill(0);
    const validCounts = new Array(termCount).fill(0);
    const maxTerms = new Array(termCount).fill(0);

    for (let i = 0; i < samples.length; i++) {
      const d = samples.at(i).delta;
      for (let t = 0; t < termCount; t++) {
        const v = d.at(t);
        if (isNum(v)) {
          const av = Math.abs(v);
          sumSq.splice(t, 1, sumSq.at(t) + v * v);
          validCounts.splice(t, 1, validCounts.at(t) + 1);
          if (av > maxTerms.at(t)) maxTerms.splice(t, 1, zeroFix(av));
        }
      }
    }

    const rms = new Array(termCount);
    const maxArr = new Array(termCount);
    for (let t = 0; t < termCount; t++) {
      const vc = validCounts.at(t);
      rms.splice(t, 1, vc > 0 ? zeroFix(Math.sqrt(sumSq.at(t) / vc)) : null);
      maxArr.splice(t, 1, vc > 0 ? zeroFix(maxTerms.at(t)) : null);
    }

    return {
      schemaVersion: 1,
      form: form,
      frame: { origin: origin, basis: null },
      samples: samples,
      summary: {
        count: samples.length,
        fillersCount: fillersCount,
        rms: rms,
        max: maxArr,
        meanDisplacement: samples.length ? zeroFix(totalDisp / samples.length) : 0,
        maxDisplacement: zeroFix(maxDisp),
        fractionMoved: samples.length ? zeroFix(movedCount / samples.length) : 0,
        byStage: byStage
      },
      fit: null
    };
  }

  // K2.1 Distilled Solution Blueprint (schemaVersion: 1)
  let lastBlueprint = null;
  const localBlueprints = new WeakSet();   // built in this page, so their formulas are already trusted

  function settleRecord(settle) {          // everything energySettleStage reads
    if (!settle || settle.mode !== "energy") return { mode: "sequential" };
    const out = { mode: "energy", termIds: (Array.isArray(settle.termIds) ? settle.termIds : defaultTermIds()).slice() };
    for (const k of ["stiffness", "stepSize", "maxIter"]) if (isNum(settle[k])) out[k] = settle[k];
    if (isPlainJson(settle.sameSpot)) out.sameSpot = jsonClone(settle.sameSpot);
    return out;
  }
  function termCodeHash(t) {
    return sha256(["unitEnergy", "pairEnergy", "globalEnergy", "unitGradient", "pairGradient"].map(k => k + ":" + String(t[k])).join("\n"));
  }

  // What a geometry is, for a record. One that came with the engine is its name and version, as ever. Any other is its code as well.
  const geometryHead = (g) => hashCanonical({ id: g.id, apiVersion: g.apiVersion, dim: g.dim, shapes: g.shapes });
  function geometryCodeHash(g) {
    if (alwaysDefined.has(g)) return geometryHead(g); const lines = [];
    const walk = (v, path, depth) => { if (typeof v === "function") lines.push(path + ":" + String(v)); else if (isPlain(v) && depth < 6) Object.keys(v).sort().forEach(k => walk(v[k], path + "." + k, depth + 1)); };
    walk(g, "", 0); return hashCanonical({ id: g.id, apiVersion: g.apiVersion, dim: g.dim, shapes: g.shapes, code: sha256(lines.join("\n")) });
  }

  function buildBlueprint(params) {
    const g = params.geometry;
    const mode = params.solverMode;
    const cfg = params.config || {};
    const snap = params.stackSnapshot || { seed: Array.of(), propose: Array.of(), adjust: Array.of(), validate: Array.of(), finalize: Array.of() };
    const attempts = params.attempts || Array.of();
    const winnerInfo = params.winner || null;
    const status = params.status || "complete";
    const engineVersion = (typeof VERSION !== "undefined") ? VERSION : (window.FDIP_ABOUT || {}).version || "0.4.0";

    const geomHash = geometryCodeHash(g);
    const modeHash = hashCanonical({ id: mode.id, apiVersion: mode.apiVersion, free: mode.free, parallelism: mode.parallelism });

    const constraintStack = Array.of();
    for (const role of STAGE_NAMES) {
      const list = snap[role] || Array.of();
      for (let i = 0; i < list.length; i++) {
        const entry = list.at(i);
        constraintStack.push({
          role: role,
          id: entry.id,
          version: (entry.meta && entry.meta.version) || "1.0.0",
          apiVersion: entry.apiVersion || KERNEL_API,
          codeHash: sha256(String(entry.handler)),
          order: entry.order,
          scope: role === "adjust" ? (entry.scope || "step") : null,
          params: jsonClone((params.stageParams && params.stageParams[entry.id]) || {})
        });
        if (entry.params && params.stageParams && params.stageParams[entry.id]) constraintStack.at(-1).paramsDeclared = true;
        const allows = stageAllowance(entry, params.stageParams && params.stageParams[entry.id], cfg);
        if (allows) constraintStack.at(-1).allows = allows;
      }
    }
    const settle = settleRecord(cfg.settle);
    for (const id of settle.termIds || []) {
      const t = constraintTerms.get(id);
      if (t) constraintStack.push({
        role: "term", id: id, version: "1.0.0", apiVersion: t.apiVersion, codeHash: termCodeHash(t), order: 100, scope: null,
        params: { weight: termWeight(cfg.settle, t), range: t.range }
      });
    }

    const legacyCfg = isPlain(cfg.legacy) ? cfg.legacy : {};
    const seedExpression = {
      formulaId: typeof cfg.formulaId === "string" ? cfg.formulaId : "custom",
      language: typeof cfg.seedLanguage === "string" ? cfg.seedLanguage : "js-legacy",
      form: typeof cfg.seedForm === "string" ? cfg.seedForm : "polar2",
      terms: Array.of(
        { name: "r", source: typeof legacyCfg.rExpr === "string" ? legacyCfg.rExpr : "" },
        { name: "theta", source: typeof legacyCfg.tExpr === "string" ? legacyCfg.tExpr : "" }
      ),
      vars: { r0: isNum(legacyCfg.r0) ? legacyCfg.r0 : null, R: isNum(legacyCfg.R) ? legacyCfg.R : null, r_step: isNum(legacyCfg.rStep) ? legacyCfg.rStep : null }
    };

    const recipeObj = {
      space: { dim: g.dim, axes: jsonClone(g.axes) },
      geometry: { id: g.id, apiVersion: g.apiVersion, codeHash: geomHash, params: isPlainJson(cfg.geometryParams) ? jsonClone(cfg.geometryParams) : {} },
      container: params.container ? jsonClone(params.container) : null,
      config: {
        seed: (cfg.seed | 0),
        tolerance: isNum(cfg.tolerance) ? cfg.tolerance : 0,
        count: isInt(cfg.targetN) ? cfg.targetN : null,
        unitDefaults: isPlainJson(cfg.unitDefaults) ? jsonClone(cfg.unitDefaults) : { shape: Object.keys(g.shapes).at(0) || "disk", params: isNum(legacyCfg.r0) ? { r: legacyCfg.r0 } : {} },
        solveMode: { id: mode.id, apiVersion: mode.apiVersion, codeHash: modeHash, params: isPlainJson(cfg.solveModeParams) ? jsonClone(cfg.solveModeParams) : {} },
        settle: settle,
        limits: Object.assign({}, DEFAULT_LIMITS, isPlain(params.limits) ? params.limits : {})
      },
      seedExpression: seedExpression,
      constraintStack: constraintStack
    };
    for (const k of ["maxSteps", "jitter", "offsetStart", "totalAttempts", "patience", "fitTolerance", "maxFitIters", "validateSettle", "firstN"])
      if (cfg[k] !== undefined && isPlainJson(cfg[k])) recipeObj.config[k] = jsonClone(cfg[k]);
    if (isPlain(cfg.legacy) && isPlainJson(cfg.legacy)) recipeObj.config.legacy = jsonClone(cfg.legacy);
    if (isNum(cfg.fillerTolerance)) recipeObj.config.fillerTolerance = cfg.fillerTolerance;
    else if (constraintStack.some(e => e.id === "legacy_interstitial" || isPlain(legacyCfg.stages) && e.id === legacyCfg.stages.fill)) recipeObj.config.fillerTolerance = zeroFix((isNum(cfg.tolerance) ? cfg.tolerance : 0) * 0.15);
    if (isPlain(cfg.executor)) recipeObj.config.executor = jsonClone(cfg.executor);
    if (cfg.length === "mm") recipeObj.config.length = "mm";      // every length in this record is in millimetres

    const winAttempt = winnerInfo && winnerInfo.winnerId != null
      ? (attempts.find(a => a.index === winnerInfo.winnerId) || attempts.at(0) || null)
      : (attempts.at(0) || null);
    const winRank = (winnerInfo && Array.isArray(winnerInfo.ranking) && winAttempt)
      ? winnerInfo.ranking.find(r => r.attemptId === winAttempt.index)
      : null;

    const attemptSummaries = attempts.map(a => ({
      index: a.index, label: a.label, spec: jsonClone(a.spec), status: a.status,
      placed: a.placed, skipped: a.skipped, metrics: jsonClone(a.metrics), unitsHash: a.unitsHash
    }));

    const finalUnits = winAttempt ? winAttempt.units.map(u => ({ id: u.id, coords: Array.from(u.coords), orientation: u.orientation ? Array.from(u.orientation) : null, shape: u.shape, params: Object.assign({}, u.params) })) : Array.of();
    const unitMeta = winAttempt ? winAttempt.unitMeta.map(m => Object.assign({}, m, { anchor: m.anchor ? Array.from(m.anchor) : null, moved: Object.assign({}, m.moved) })) : Array.of();
    const freeMeasure = (winAttempt && winAttempt.spec && winAttempt.spec.container) ? g.containers[winAttempt.spec.container.kind].freeMeasure(winAttempt.spec.container) : null;

    const resultObj = {
      status: status,
      attempts: attemptSummaries,
      winner: winAttempt ? {
        attemptIndex: winAttempt.index,
        key: (winRank ? Array.from(winRank.key) : Array.of(winAttempt.eta)).map(k => isNum(k) ? k : null),
        container: winAttempt.spec ? jsonClone(winAttempt.spec.container) : null,
        free: null
      } : null,
      finalUnits: finalUnits,
      unitMeta: unitMeta,
      skipped: winAttempt && Array.isArray(winAttempt.skippedSteps) ? jsonClone(winAttempt.skippedSteps) : Array.of(),
      effectiveFit: analyzeEffectiveFit({ dim: g.dim, units: finalUnits, unitMeta: unitMeta, seedExpression: seedExpression }),
      metrics: {
        core: { density: winAttempt && !(winAttempt.count === 0 && cfg.targetN === 0) ? winAttempt.eta : null, placed: winAttempt ? winAttempt.count : 0, requested: isInt(cfg.targetN) ? cfg.targetN : null, freeMeasure: freeMeasure, rEff: winAttempt ? winAttempt.rEff : null },
        plugins: {}
      }
    };

    const engineHash = hashCanonical({
      engineVersion: engineVersion, kernelApi: KERNEL_API, geometry: geomHash, solveMode: modeHash,
      stack: constraintStack.map(s => ({ id: s.id, role: s.role, codeHash: s.codeHash }))
    });
    const recipeHash = hashCanonical(recipeObj);
    const resultHash = hashCanonical(resultObj);
    const buildId = getBuildIdentity();

    const bp = Object.assign(
      {
        schemaVersion: 1,
        kind: "fdip.blueprint",
        stamp: {
          engineVersion: engineVersion, kernelApi: KERNEL_API, createdAt: new Date().toISOString(),
          tool: typeof window !== "undefined" ? "host" : "cli",
          build: { badgeState: buildId.badgeState, manifestHash: buildId.manifestHash, originKind: buildId.origin.kind, catalogId: buildId.catalog.id, commit: buildId.origin.commit }
        }
      },
      recipeObj,
      resultObj,
      {
        hashes: {
          engine: engineHash, recipe: recipeHash, result: resultHash,
          eventLog: (params.eventLog && params.eventLog.complete) ? hashCanonical({
            schemaVersion: 1, recipeHash: params.eventLog.recipeHash || recipeHash,
            level: params.eventLog.level, complete: true, events: params.eventLog.events
          }) : null
        },
        eventLog: params.eventLog ? {
          embedded: true, schemaVersion: 1, recipeHash: params.eventLog.recipeHash || recipeHash,
          count: params.eventLog.events.length, level: params.eventLog.level,
          complete: !!params.eventLog.complete, events: params.eventLog.events
        } : { embedded: false, count: 0, level: "minimal", complete: false },
        diagnostics: { timingMs: isNum(params.timingMs) ? params.timingMs : 0,
          warnings: winnerInfo && winnerInfo.monotone === "violated" ? ["MONOTONE_VIOLATED"] : Array.of() },
        ext: {}
      }
    );
    if (!params.background) lastBlueprint = bp;
    localBlueprints.add(bp);
    return bp;
  }

  // K2.4 Event log folding & Blueprint verification (contracts 8.3 - 8.5)
  function foldEventLog(log, upToSeq) {
    const it = foldSteps(log, upToSeq);
    for (;;) { const r = it.next(); if (r.done) return r.value; }
  }
  function* foldSteps(log, upToSeq) {
    if (!isPlain(log) || !Array.isArray(log.events)) throw new KernelError("BAD_EVENT_LOG", "event log must have an events array");
    const gId = log.geometryId || "default_circle_geometry";
    const g = geometries.has(gId) ? getGeometry(gId) : getGeometry("default_circle_geometry");
    const limits = Object.assign({}, DEFAULT_LIMITS);
    let state = new RunState(g, limits);
    let curAttempt = null;
    const attemptResults = new Map();
    const checkpointsSeen = Array.of(), notes = Array.of();
    let winner = null, status = null;
    const limitSeq = isInt(upToSeq) ? upToSeq : Infinity;
    for (let i = 0; i < log.events.length; i++) {
      if (i && i % 2000 === 0) yield { phase: "fold", done: i, of: log.events.length };
      const ev = log.events.at(i);
      if (isInt(ev.seq) && ev.seq > limitSeq) break;
      if (ev.type === "attempt.start") {
        curAttempt = ev.attempt;
        state = new RunState(g, limits);
      } else if (ev.type === "seed.patch" && ev.data && ev.data.patch) {
        const ov = new Overlay(state);
        const res = ov.apply(ev.data.patch, ev.data.id || "seed");
        if (!res.ok) throw new KernelError("FOLD_ERROR", "seed.patch failed at seq " + ev.seq);
        ov.commit();
      } else if (ev.type === "step.commit" && ev.data) {
        const ov = new Overlay(state);
        const prop = ev.data.proposedUnit || ev.data.unit;
        ov.addCandidate(prop, { role: "proposed", gen: 0, anchor: ev.data.anchor || null, n: ev.data.n });
        const patches = Array.isArray(ev.data.patches) ? ev.data.patches : Array.of();
        for (let p = 0; p < patches.length; p++) {
          const item = patches.at(p);
          if (item && item.patch) {
            const res = ov.apply(item.patch, item.id || "adjust");
            if (!res.ok) throw new KernelError("FOLD_ERROR", "step patch failed at seq " + ev.seq);
          }
        }
        ov.commit();
      } else if (ev.type === "settle.patch" && ev.data && ev.data.patch) {
        const ov = new Overlay(state);
        const res = ov.apply(ev.data.patch, ev.data.id || "settle");
        if (!res.ok) throw new KernelError("FOLD_ERROR", "settle.patch failed at seq " + ev.seq);
        ov.commit();
      } else if (ev.type === "checkpoint" && ev.data) {
        const uHash = hashUnits(state.units());
        checkpointsSeen.push({ seq: ev.seq, expected: ev.data.unitsHash, actual: uHash, match: uHash === ev.data.unitsHash });
      } else if (ev.type === "note" && ev.data) {
        notes.push({ attempt: ev.attempt, step: ev.step, code: ev.data.code, data: ev.data.data });
      } else if (ev.type === "select.winner" && ev.data) {
        winner = ev.data;
      } else if (ev.type === "run.end" && ev.data) {
        status = ev.data.status;
      } else if (ev.type === "attempt.end") {
        const units = state.units();
        const uHash = hashUnits(units);
        attemptResults.set(ev.attempt, { attempt: ev.attempt, units: units, metas: state.metas(), unitsHash: uHash, expectedHash: ev.data ? ev.data.unitsHash : null, status: ev.data ? ev.data.status : undefined });
      }
    }
    const finalUnits = state.units();
    return { units: finalUnits, unitsHash: hashUnits(finalUnits), attempts: attemptResults, checkpoints: checkpointsSeen, notes: notes, winner: winner, status: status };
  }

  function extractRecipeAndResult(bp) {
    const recipeObj = {
      space: bp.space, geometry: bp.geometry, container: bp.container,
      config: bp.config, seedExpression: bp.seedExpression, constraintStack: bp.constraintStack
    };
    const resultObj = {
      status: bp.status, attempts: bp.attempts, winner: bp.winner,
      finalUnits: bp.finalUnits, unitMeta: bp.unitMeta, skipped: bp.skipped,
      effectiveFit: bp.effectiveFit, metrics: bp.metrics
    };
    return { recipeObj, resultObj };
  }

  // A file from outside can hold anything, so its shape is checked before any other code reads it.
  // Walks without recursion: depth, text length and number type first, then the fields the checker reads.
  const FILE_DEPTH = 64, FILE_STRING = 1 << 20;
  function checkJsonShape(root) {
    const stack = [{ v: root, keys: null, i: 0, k: "" }];
    const bad = (k, reason) => ({ path: stack.slice(1).map(f => f.k).concat(k === null ? [] : [k]).join("."), reason });
    const leaf = (v) => typeof v === "string" ? (v.length > FILE_STRING ? "TEXT_TOO_LONG" : null)
      : typeof v === "number" ? (Number.isFinite(v) ? null : "NON_FINITE")
      : v === null || v === undefined || typeof v === "boolean" ? null
      : typeof v !== "object" || !(Array.isArray(v) || isPlain(v)) ? "NOT_PLAIN_DATA" : "open";
    const first = leaf(root);
    if (first !== "open") return first ? bad(null, first) : null;
    while (stack.length) {
      const f = stack[stack.length - 1], list = Array.isArray(f.v);
      if (!list && f.keys === null) f.keys = Object.keys(f.v);
      if (f.i >= (list ? f.v.length : f.keys.length)) { stack.pop(); continue; }
      const k = list ? f.i : f.keys[f.i]; f.i++;
      if (k === "__proto__") return bad(k, "FORBIDDEN_KEY");
      const v = f.v[k], r = leaf(v);
      if (r === null) continue;
      if (r !== "open") return bad(String(k), r);
      if (stack.length > FILE_DEPTH) return bad(String(k), "TOO_DEEP");
      stack.push({ v, keys: null, i: 0, k: String(k) });
    }
    return null;
  }
  // null when every field the checker reads has the right type, else { path, reason }.
  function validateBlueprint(bp) {
    if (!isPlain(bp) || bp.schemaVersion !== 1 || bp.kind !== "fdip.blueprint") return { path: "schemaVersion", reason: "INVALID_BLUEPRINT" };
    const shape = checkJsonShape(bp);
    if (shape) return shape;
    let bad = null;
    const no = (path) => { if (!bad) bad = { path, reason: "INVALID_BLUEPRINT" }; return false; };
    const str = (v) => typeof v === "string", opt = (v, f) => v === undefined || v === null || f(v), nums = (v) => Array.isArray(v) && v.every(isNum);
    const need = (ok, path) => ok || no(path);
    const each = (list, path, f) => { if (need(Array.isArray(list), path)) for (let i = 0; i < list.length && !bad; i++) if (need(isPlain(list[i]), path + "." + i)) f(list[i], path + "." + i); };
    const box = (c, path) => need(c === null || (isPlain(c) && str(c.kind) && isPlain(c.params) && opt(c.holes, h => Array.isArray(h) && h.every(isPlain)) && opt(c.inset, isNum)), path);
    need(isPlain(bp.hashes) && str(bp.hashes.recipe) && str(bp.hashes.result) && opt(bp.hashes.eventLog, str), "hashes");
    need(isPlain(bp.geometry) && str(bp.geometry.id), "geometry.id");
    box(bp.container, "container");
    const c = bp.config;
    if (need(isPlain(c), "config")) {
      need(isNum(c.tolerance), "config.tolerance"); need(opt(c.fillerTolerance, isNum), "config.fillerTolerance");
      need(isPlain(c.solveMode) && str(c.solveMode.id) && opt(c.solveMode.params, isPlain), "config.solveMode");
      need(opt(c.unitDefaults, u => isPlain(u) && opt(u.params, isPlain)), "config.unitDefaults");
      need(opt(c.settle, isPlain), "config.settle"); need(opt(c.length, str), "config.length"); need(opt(c.executor, isPlain), "config.executor");
      need(opt(c.limits, l => isPlain(l) && Object.keys(l).every(k => isNum(l[k]))), "config.limits");
      need(opt(c.count, isInt), "config.count"); need(opt(c.maxSteps, isInt), "config.maxSteps");
      need(opt(c.legacy, l => isPlain(l) && opt(l.rExpr, str) && opt(l.tExpr, str)), "config.legacy");
    }
    const s = bp.seedExpression;
    if (need(opt(s, isPlain), "seedExpression") && s) {
      need(opt(s.vars, x => isPlain(x) && Object.keys(x).every(k => opt(x[k], isNum))), "seedExpression.vars");
      if (s.terms !== undefined) each(s.terms, "seedExpression.terms", (t, p) => need(str(t.name) && opt(t.source, str), p));
    }
    each(bp.constraintStack, "constraintStack", (e, p) => need(str(e.role) && str(e.id) && str(e.codeHash) && opt(e.params, isPlain) && opt(e.allows, isPlain), p));
    const seen = new Set();
    each(bp.attempts, "attempts", (a, p) => {
      need(isInt(a.index) && !seen.has(a.index), p + ".index"); seen.add(a.index);
      need(str(a.unitsHash), p + ".unitsHash"); need(opt(a.metrics, isPlain), p + ".metrics");
      // An animated sweep records no countLimit; that means none.
      if (need(isPlain(a.spec) && validateAttemptSpec(Object.assign({ countLimit: null }, a.spec)).ok, p + ".spec")) box(a.spec.container, p + ".spec.container");
    });
    const w = bp.winner;
    if (need(w === null || (isPlain(w) && isInt(w.attemptIndex) && seen.has(w.attemptIndex)), "winner") && w && w.container !== undefined) box(w.container, "winner.container");
    const ids = new Set(), metaIds = new Set();
    each(bp.finalUnits, "finalUnits", (u, p) => {
      need(isInt(u.id) && !ids.has(u.id), p + ".id"); ids.add(u.id);
      need(nums(u.coords) && u.coords.length > 0, p + ".coords"); need(str(u.shape), p + ".shape"); need(isPlain(u.params), p + ".params");
      need(opt(u.orientation, nums), p + ".orientation");
    });
    each(bp.unitMeta, "unitMeta", (m, p) => { need(ids.has(m.id) && !metaIds.has(m.id) && str(m.role) && opt(m.gen, isInt) && opt(m.n, isInt), p); metaIds.add(m.id); });
    need(Array.isArray(bp.skipped) || bp.skipped === undefined, "skipped");
    need(isPlain(bp.metrics) && isPlain(bp.metrics.core), "metrics.core"); need(opt(bp.ext, isPlain), "ext");
    const log = bp.eventLog;
    if (need(isPlain(log) && typeof log.embedded === "boolean", "eventLog") && log.embedded) {
      need(typeof log.complete === "boolean", "eventLog.complete"); need(opt(log.recipeHash, str), "eventLog.recipeHash"); need(opt(log.level, str), "eventLog.level");
      need(log.attempts === undefined || (Array.isArray(log.attempts) && log.attempts.every(i => seen.has(i))), "eventLog.attempts");
      each(log.events, "eventLog.events", (e, p) => need(str(e.type) && opt(e.seq, isInt) && opt(e.attempt, isInt) && opt(e.data, isPlain), p));
    }
    return bad;
  }
  function eventLogHash(log, recipeHash) {
    const h = { schemaVersion: 1, recipeHash: log.recipeHash || recipeHash, level: log.level || "minimal", complete: !!log.complete, events: log.events };
    if (log.attempts !== undefined) h.attempts = log.attempts;       // only present when some attempts were left out
    return hashCanonical(h);
  }

  // Answers { ok, mode, hashMatches, maxDelta, firstMismatch, warnings, checked }. ok is true (checked), false (shown
  // wrong) or null (could not be checked here). It never throws, whatever the file holds.
  function verifyBlueprint(bp, opts) {
    const it = verifyBlueprintSteps(bp, opts);
    for (;;) { const r = it.next(); if (r.done) return r.value.answer; }
  }
  // One layout checker for everyone: sizes, edges and overlaps of a finished layout, against its own overlap setting.
  // `stopAtFirst` ends at the first problem (the replay check); otherwise everything is counted. Overlaps go through
  // the neighbour grid, like the engine itself: the cost grows with the units, not with their pairs.
  function* layoutSteps(g, units, meta, container, tol, tolF, stopAtFirst) {
    const roleOf = new Map(), out = { invalid: 0, outside: 0, overlaps: 0, first: null };
    if (Array.isArray(meta)) for (let i = 0; i < meta.length; i++) roleOf.set(meta[i].id, meta[i].role);
    const grid = new GridIndex(g.dim), reach = Math.max(0, tol, tolF) + (g.epsilon ? g.epsilon.pair : 0), all = !vouched(g) && units.length <= WHOLE;      // all: every pair, both ways round, because the bounds may be wrong
    const found = (kind, problem) => { out[kind]++; if (!out.first) out.first = problem; return stopAtFirst; };
    for (let i = 0; i < units.length; i++) {
      const u = units[i], errs = g.validateUnit(u);
      if (errs.length) { if (found("invalid", { path: "finalUnits", reason: "BAD_UNIT", id: u.id, message: errs.join(", ") })) return out; continue; }
      if (container && !contained(g, u, container) && found("outside", { path: "finalUnits", reason: "OUTSIDE_CONTAINER", id: u.id })) return out;
      for (const j of all ? Array.from({ length: i }, (_, k) => k) : grid.query(g.bounds(u, reach))) {
        const w = units[j], t = (roleOf.get(u.id) === "filler" || roleOf.get(w.id) === "filler") ? tolF : tol;
        if (!(separated(g, w, u, t) && (!all || separated(g, u, w, t))) && found("overlaps", { path: "finalUnits", reason: "OVERLAP", ids: Array.of(w.id, u.id) })) return out;
      }
      grid.insert(i, g.bounds(u, 0));
      if (i % 2000 === 1999) yield { phase: "layout", done: i + 1, of: units.length };
    }
    return out;
  }
  const winnerBox = (bp) => (bp.winner && bp.winner.container !== undefined) ? bp.winner.container : bp.container;
  // Is this layout sound? { ok, units, invalid, outside, overlaps, first, checked, notChecked }. ok is null when it
  // cannot be judged here. It looks at the layout only and says so: the steps are the job of verifyBlueprint.
  function checkLayout(bp) {
    const cannot = (reason) => ({ ok: null, units: 0, invalid: 0, outside: 0, overlaps: 0, first: { reason }, checked: [], notChecked: ["sizes", "overlaps", "container", "steps"] });
    if (validateBlueprint(bp)) return cannot("INVALID_BLUEPRINT");
    if (!geometries.has(bp.geometry.id)) return cannot("PLUGIN_MISSING");
    const g = getGeometry(bp.geometry.id), box = winnerBox(bp), tol = layoutTolerance(bp);
    if (validateContainer(box, g.dim) || box && !Object.prototype.hasOwnProperty.call(g.containers, box.kind)) return cannot("BAD_CONTAINER");
    try {
      const it = layoutSteps(g, bp.finalUnits, bp.unitMeta, box, tol.pair, tol.filler, false);
      for (;;) {
        const r = it.next(); if (!r.done) continue;
        const v = r.value;
        return Object.assign({ ok: !(v.invalid || v.outside || v.overlaps), units: bp.finalUnits.length }, v,
          { checked: ["sizes", "overlaps"].concat(box ? ["container"] : []), notChecked: (box ? [] : ["container"]).concat("steps") });
      }
    } catch (e) { return cannot("CHECK_FAILED"); }
  }
  // From the middle of the container to the outer edge of the farthest unit. (metrics.core.rEff is another number: the
  // radius around the middle of the units, as in 0.3.1.) null when a unit is not round.
  function reachOf(units, g) {
    let far = 0;
    if (g && typeof g.farthest === "function") { try { for (const u of units) far = Math.max(far, g.farthest(u)); } catch (e) { return null; } return units.length && isNum(far) ? far : null; }
    for (const u of units) { if (!u.params || !isNum(u.params.r)) return null; far = Math.max(far, Math.hypot(...u.coords) + u.params.r); }
    return units.length && isNum(far) ? far : null;
  }
  // { width, height } when a container really is an upright rectangle around the middle, whatever it calls itself; else null.
  function rectangleOf(c) {
    const p = c && c.kind === "polygon" && c.params, v = p && p.preset === "rectangle" && Array.isArray(p.vertices) && p.vertices.length === 4 ? p.vertices : null;
    if (!v || !v.every(q => Array.isArray(q) && isNum(q[0]) && isNum(q[1]))) return null;
    const w = v[2][0], h = v[2][1];
    return w > 0 && h > 0 && [[-w, -h], [w, -h], [w, h], [-w, h]].every((q, i) => q[0] === v[i][0] && q[1] === v[i][1]) ? { width: 2 * w, height: 2 * h } : null;
  }
  const isClose = (tags) => Array.isArray(tags) && tags[0] === "close";
  // How the winner's rows lie, in words, or null when a formula placed the units.
  function rowsText(bp) {
    const win = bp.winner && bp.attempts.find(a => a.index === bp.winner.attemptIndex), own = win && isPlain(win.spec.overrides) && win.spec.overrides.placement === "rows";
    if (!isPlain(bp.config.legacy) || bp.config.legacy.mode !== "rows" && !own) return null;
    if (isPlain(bp.config.legacy.unit)) { const t = (bp.unitMeta.find(m => m.role === "seed") || {}).tags; return (Array.isArray(t) && t[1] === "grid" ? "A plain grid" : "A pattern that repeats") + (Array.isArray(t) && t[1] === "paired" ? ", every second unit upside down" : "") + (Array.isArray(t) && t.includes("more") ? ", and more units where it left room" : ""); }
    const t = (bp.unitMeta.find(m => m.role === "seed") || {}).tags; if (isClose(t)) return "Close together, found by trying"; if (!Array.isArray(t) || t[0] !== "rows" || t.length < 3) return "Rows";
    return (t[1] === "straight" ? "Straight rows" : "Staggered rows") + (t[2] === "upright" ? ", standing upright" : ", side to side");
  }
  // The two full-size units that stand closest, measured on the layout itself: { gap, ids }, below 0 when they overlap; null with fewer than two.
  function closestPair(bp) {
    if (validateBlueprint(bp) || !geometries.has(bp.geometry.id)) return null;
    const g = getGeometry(bp.geometry.id), role = new Map(bp.unitMeta.map(m => [m.id, m.role])), units = bp.finalUnits.filter(u => role.get(u.id) !== "filler"); if (units.length < 2 || typeof g.clearance !== "function") return null;
    const spread = units.map(u => { const b = g.bounds(u, 0); return b.max.reduce((m, v, k) => Math.max(m, v - b.min[k]), 0); }), wide = Math.max(...spread);
    for (let cell = wide * 1.5 + 1e-9, turn = 0; turn < 60; turn++) {
      const grid = new Map(), key = (c) => c.map(v => Math.floor(v / cell)).join(","); let best = null;
      units.forEach((u, i) => { const k = key(u.coords); if (grid.has(k)) grid.get(k).push(i); else grid.set(k, [i]); });
      const dirs = units[0].coords.reduce((list) => list.flatMap(d => [-1, 0, 1].map(v => d.concat(v))), [[]]);
      units.forEach((u, i) => { const at = u.coords.map(v => Math.floor(v / cell)); for (const d of dirs) for (const j of grid.get(at.map((v, k) => v + d[k]).join(",")) || []) if (j > i) { const gap = g.clearance(u, units[j]); if (isNum(gap) && (!best || gap < best.gap)) best = { gap, ids: [u.id, units[j].id] }; } });
      const need = best ? best.gap + 2 * wide : cell * 2; if (best && need <= cell) return best; cell = Math.max(need * (1 + 1e-9), cell * 1.01);      // a closer pair could hide outside the cells that were looked at
    }
    return null;
  }
  // Two attempts that came out equally good: as many units, as much covered, the same container.
  const alike = (a, b) => a === b || a.status === b.status && isPlain(a.metrics) && isPlain(b.metrics) && a.metrics.count === b.metrics.count && Math.abs(a.metrics.eta - b.metrics.eta) < 1e-9 && canonicalJson(a.spec.container) === canonicalJson(b.spec.container);
  // What a run achieved, as plain numbers from its record. Every screen that sums up a run reads this one answer.
  function summarizeRun(bp) {
    if (validateBlueprint(bp)) return null;
    const g = geometries.has(bp.geometry.id) ? getGeometry(bp.geometry.id) : null, box = winnerBox(bp), mode = bp.config.solveMode.id;
    const area = (c) => { try { const a = g && c ? g.containers[c.kind].freeMeasure(c) : null; return isNum(a) ? a : null; } catch (e) { return null; } };
    const size = (c) => c && c.params && isNum(c.params.R) ? c.params.R : null;
    const role = new Map(bp.unitMeta.map(m => [m.id, m.role]));
    let used = 0, fillers = 0, fillerUsed = 0;
    for (const u of bp.finalUnits) {
      let m = null; try { m = g ? g.measure(u) : null; } catch (e) { /* counted as unknown */ }
      if (role.get(u.id) === "filler") { fillers++; fillerUsed += isNum(m) ? m : NaN; }
      used += isNum(m) ? m : NaN;
    }
    const num = (v) => isNum(v) ? v : null, start = area(bp.container), final = area(box), placed = bp.finalUnits.length - fillers, asked = mode === "fill" ? null : bp.config.count;      // Fill asks for as many as fit, so no number was asked for
    const win = bp.winner ? bp.attempts.find(a => a.index === bp.winner.attemptIndex) : null;
    return { schemaVersion: 1, mode, status: bp.status, attempts: bp.attempts.length, winner: win ? win.index : null, equal: win ? bp.attempts.filter(a => alike(a, win)).length : 0, offset: win ? num((win.spec.overrides || {}).offset) : null,
      // How the winner's formula steps ended. unusable: the formula gave no position there, so it is no judgement of the packing.
      steps: win && isInt(win.placed) && isInt(win.skipped) ? { placed: win.placed, skipped: win.skipped, unusable: bp.skipped.filter(s => s.code === "BAD_UNIT").length } : null,
      units: { asked, placed, fillers, missing: isInt(asked) ? Math.max(0, asked - placed) : null, extra: isInt(asked) ? Math.max(0, placed - asked) : null },
      container: box ? { kind: box.kind, shape: (box.params && box.params.preset) || box.kind, sides: rectangleOf(box), span: box.params && box.params.preset === "custom" && Array.isArray(box.params.vertices) && box.params.vertices.length > 2 ? [0, 1].map(k => Math.max(...box.params.vertices.map(p => p[k])) - Math.min(...box.params.vertices.map(p => p[k]))) : null, start: { size: size(bp.container), area: start }, final: { size: size(box), area: final },
        zones: Array.isArray(box.holes) ? box.holes.length : 0, change: start !== null && final !== null ? num(final - start) : null } : null,
      unit: isPlain(bp.config.legacy) && isPlain(bp.config.legacy.unit) ? jsonClone(bp.config.legacy.unit) : null,      // null for circles
      rows: rowsText(bp), close: bp.unitMeta.some(m => isClose(m.tags)), length: bp.config.length === "mm" ? "mm" : null, margin: box && isNum(box.inset) ? box.inset : 0,      // every length and area here is in millimetres, or a plain number
      material: { used: num(used), fillers: num(fillerUsed), left: box && final !== null ? num(final - used) : null, share: num(bp.metrics.core.density) },
      reach: reachOf(bp.finalUnits, g), overlapAllowed: layoutTolerance(bp).pair < 0, asked: { gap: Math.max(0, isNum(bp.config.tolerance) ? bp.config.tolerance : 0), overlap: Math.max(0, -layoutTolerance(bp).pair), attempts: mode !== "fit" && isInt(bp.config.totalAttempts) ? bp.config.totalAttempts : null } };
  }
  // The same check in small pieces, so a page can show progress and stop it. Returns { answer, folded }.
  function* verifyBlueprintSteps(bp, opts) {
    const keep = { folded: null, hashMatches: { recipe: false, result: false, eventLog: null }, warnings: Array.of() };
    try { return { answer: yield* verifySteps(bp, opts, keep), folded: keep.folded }; }
    catch (e) {
      const known = e instanceof KernelError, code = known ? e.code : "CHECK_FAILED";
      if (!known) keep.warnings.push("CHECK_FAILED");
      return { answer: { ok: known ? false : null, mode: opts && opts.mode === "recompute" ? "recompute" : "fold", hashMatches: keep.hashMatches, maxDelta: null,
        firstMismatch: { path: code === "FOLD_ERROR" ? "eventLog" : "", reason: code, message: String(e && e.message) }, warnings: keep.warnings }, folded: null };
    }
  }
  function* verifySteps(bp, opts, keep) {
    const o = opts || {};
    const mode = o.mode === "recompute" ? "recompute" : "fold";
    const eps = isNum(o.epsilon) && o.epsilon >= 0 ? o.epsilon : 1e-9;
    const warnings = keep.warnings;
    const invalid = validateBlueprint(bp);
    if (invalid) return { ok: false, mode, hashMatches: keep.hashMatches, maxDelta: null, firstMismatch: invalid, warnings };
    if (bp.ext && bp.ext.attemptView) return { ok: false, mode, hashMatches: keep.hashMatches, maxDelta: null, firstMismatch: { path: "ext.attemptView", reason: "NOT_A_RESULT" }, warnings };      // made by attemptRecord, for looking at
    const parts = extractRecipeAndResult(bp);
    const recHash = hashCanonical(parts.recipeObj);
    const resHash = hashCanonical(parts.resultObj);
    const hashMatches = keep.hashMatches = {
      recipe: !!(bp.hashes && bp.hashes.recipe === recHash),
      result: !!(bp.hashes && bp.hashes.result === resHash),
      eventLog: null
    };
    if (!hashMatches.recipe) return { ok: false, mode, hashMatches, maxDelta: null, firstMismatch: { path: "hashes.recipe", expected: bp.hashes && bp.hashes.recipe, actual: recHash }, warnings };
    if (!hashMatches.result) return { ok: false, mode, hashMatches, maxDelta: null, firstMismatch: { path: "hashes.result", expected: bp.hashes && bp.hashes.result, actual: resHash }, warnings };
    const gId = bp.geometry && bp.geometry.id;
    if (!gId || !geometries.has(gId)) {
      warnings.push("PLUGIN_MISSING");
      return { ok: null, mode, hashMatches, maxDelta: null, firstMismatch: { path: "geometry.id", reason: "PLUGIN_MISSING", id: gId }, warnings };
    }
    const g = getGeometry(gId);
    // Records from before 0.8.12.0 hold the name of the geometry only, so for them a change of its code cannot be told.
    if (bp.geometry.codeHash !== geometryCodeHash(g) && bp.geometry.codeHash !== geometryHead(g)) warnings.push("PLUGIN_HASH_MISMATCH");
    const tol = isNum(bp.config.tolerance) ? bp.config.tolerance : 0, leave = layoutTolerance(bp);
    const units = bp.finalUnits, winContainer = winnerBox(bp), smode = bp.config.solveMode && bp.config.solveMode.id;
    const winAtt = bp.winner ? bp.attempts.find(a => a.index === bp.winner.attemptIndex) : null;
    const wrong = (firstMismatch) => ({ ok: false, mode, hashMatches, maxDelta: null, firstMismatch, warnings });
    if (winAtt && canonicalJson(winContainer) !== canonicalJson(winAtt.spec.container)) return wrong({ path: "winner.container", reason: "CONTAINER_MISMATCH" });
    const boxOk = (c) => !validateContainer(c, g.dim) && (c === null || Object.prototype.hasOwnProperty.call(g.containers, c.kind));
    if (!boxOk(bp.container) || !boxOk(winContainer)) return wrong({ path: "container", reason: "BAD_CONTAINER" });
    const badBox = bp.attempts.find(a => !boxOk(a.spec.container));
    if (badBox) return wrong({ path: "attempts.spec.container", reason: "BAD_CONTAINER", id: badBox.index });
    const layout = yield* layoutSteps(g, units, bp.unitMeta, winContainer, leave.pair, leave.filler, true);
    if (layout.first) return wrong(layout.first);
    const recomputedEta = computeEta(g, units, winContainer);
    const claimedEta = bp.metrics && bp.metrics.core ? bp.metrics.core.density : null;
    let maxDelta = 0;
    if (isNum(recomputedEta) && isNum(claimedEta)) {
      maxDelta = Math.abs(recomputedEta - claimedEta);
      if (maxDelta > eps) return { ok: false, mode, hashMatches, maxDelta, firstMismatch: { path: "metrics.core.density", expected: claimedEta, actual: recomputedEta }, warnings };
    }
    // The other stated numbers, worked out from the layout. An older file may lack one; a wrong one is refused.
    const core = bp.metrics && isPlain(bp.metrics.core) ? bp.metrics.core : {};
    const room = winContainer ? g.containers[winContainer.kind].freeMeasure(winContainer) : null;
    const facts = [["metrics.core.placed", core.placed, units.length], ["metrics.core.requested", core.requested, isInt(bp.config.count) ? bp.config.count : null], ["metrics.core.freeMeasure", core.freeMeasure, isNum(room) ? room : null]];
    if (winAtt && winAtt.metrics) facts.push(["metrics.core.rEff", core.rEff, winAtt.metrics.rEff], ["attempts.metrics.count", winAtt.metrics.count, units.length]);
    for (const [path, said, is] of facts) if (said !== undefined && is !== undefined && !(said === is || (isNum(said) && isNum(is) && Math.abs(said - is) <= 1e-9 * Math.max(1, Math.abs(is))))) return wrong({ path, expected: said, actual: is });
    // Would this mode pick the same winner from these attempts? `strict` when the record is new enough to use today's rule.
    const pickAgain = (list, strict) => {
      const m = solverModes.get(bp.config.solveMode && bp.config.solveMode.id);
      if (!m || typeof m.selectWinner !== "function" || !bp.winner || !list.length) return null;
      let won; try { won = m.selectWinner(list, { config: { targetN: bp.config.count }, container: bp.container, limits: DEFAULT_LIMITS }); } catch (e) { return null; }
      if (!won || !Array.isArray(won.ranking)) return null;
      const mine = won.ranking.find(r => r.attemptId === bp.winner.attemptIndex), near = (x, y) => (x === y) || (!isNum(x) && y === null) || (isNum(x) && isNum(y) && Math.abs(x - y) <= Math.max(eps, 1e-9 * Math.abs(x)));
      const sameRule = !!mine && Array.isArray(bp.winner.key) && mine.key.length === bp.winner.key.length && mine.key.every((k, i) => near(k, bp.winner.key[i]));
      if (won.winnerId === bp.winner.attemptIndex && (sameRule || !strict)) return null;
      if (!sameRule && !strict) { warnings.push("WINNER_RULE_CHANGED"); return null; }
      const best = won.ranking.find(r => r.attemptId === won.winnerId);
      // Attempts that tie within rounding are not a wrong winner: another machine may round the last digit the other way.
      if (sameRule && best && best.key.every((k, i) => near(k, mine.key[i]))) return null;
      return wrong({ path: "winner", expected: bp.winner.attemptIndex, actual: won.winnerId });
    };
    if (mode === "fold") {
      const log = o.eventLog || (bp.eventLog && bp.eventLog.embedded ? bp.eventLog : null);
      if (!log || !Array.isArray(log.events)) {        // the layout passed; there are no steps to replay
        warnings.push("MISSING_EVENT_LOG");
        return { ok: null, mode, hashMatches, maxDelta, firstMismatch: { path: "eventLog", reason: "MISSING_EVENT_LOG" }, warnings };
      }
      const computedLogHash = eventLogHash(log, recHash);
      hashMatches.eventLog = !!(bp.hashes && bp.hashes.eventLog === computedLogHash);
      if (!hashMatches.eventLog) return { ok: false, mode, hashMatches, maxDelta, firstMismatch: { path: "hashes.eventLog", expected: bp.hashes && bp.hashes.eventLog, actual: computedLogHash }, warnings };
      const folded = keep.folded = yield* foldSteps(Object.assign({}, log, { geometryId: gId }));
      for (let c = 0; c < folded.checkpoints.length; c++) {
        const cp = folded.checkpoints.at(c);
        if (!cp.match) return { ok: false, mode, hashMatches, maxDelta, firstMismatch: { path: "eventLog.checkpoint", seq: cp.seq, expected: cp.expected, actual: cp.actual }, warnings };
      }
      const held = log.attempts ? bp.attempts.filter(a => log.attempts.indexOf(a.index) >= 0) : bp.attempts;
      if (held.length < bp.attempts.length) warnings.push("PARTIAL_EVENT_LOG");
      const checked = { attempts: held.length, of: bp.attempts.length };
      for (let a = 0; a < held.length; a++) {
        const att = held[a], fAtt = folded.attempts.get(att.index);
        if (!fAtt || fAtt.unitsHash !== att.unitsHash) return { ok: false, mode, hashMatches, maxDelta, firstMismatch: { path: "attempts.unitsHash", expected: att.unitsHash, actual: fAtt ? fAtt.unitsHash : null }, warnings };
        if (fAtt.expectedHash !== null && fAtt.expectedHash !== undefined && fAtt.expectedHash !== fAtt.unitsHash) return { ok: false, mode, hashMatches, maxDelta, firstMismatch: { path: "eventLog.attempt.end", id: att.index, expected: fAtt.expectedHash, actual: fAtt.unitsHash }, warnings };
        if (fAtt.status !== undefined && fAtt.status !== att.status) return { ok: false, mode, hashMatches, maxDelta, firstMismatch: { path: "attempts.status", id: att.index, expected: att.status, actual: fAtt.status }, warnings };
        const claimed = att.metrics ? att.metrics.eta : undefined;
        if (claimed === undefined) continue;
        const eta = computeEta(g, fAtt.units, att.spec.container), d = isNum(eta) && isNum(claimed) ? Math.abs(eta - claimed) : (isNum(eta) === isNum(claimed) ? 0 : Infinity);
        if (d > eps) return { ok: false, mode, hashMatches, maxDelta: Math.max(maxDelta, d), firstMismatch: { path: "attempts.metrics.eta", id: att.index, expected: claimed, actual: eta }, warnings };
        if (d > maxDelta) maxDelta = d;
      }
      // Logs from before 0.6.7.0 do not say who won or how the run ended.
      if (folded.winner && (!bp.winner || folded.winner.attemptIndex !== bp.winner.attemptIndex || canonicalJson(folded.winner.key) !== canonicalJson(bp.winner.key)))
        return { ok: false, mode, hashMatches, maxDelta, firstMismatch: { path: "winner", expected: bp.winner && bp.winner.attemptIndex, actual: folded.winner.attemptIndex }, warnings };
      // With every attempt replayed the winner is picked again from the layouts. With some of them, only a mode that goes by
      // stated efficiency can be asked.
      const again = held.length === bp.attempts.length
        ? pickAgain(bp.attempts.map(a => { const f = folded.attempts.get(a.index); return { index: a.index, status: a.status, spec: a.spec, eta: computeEta(g, f.units, a.spec.container), count: f.units.length, units: f.units, unitMeta: f.metas }; }), !!folded.winner)
        : smode === "manual" ? pickAgain(bp.attempts.map(a => ({ index: a.index, status: a.status, spec: a.spec, eta: a.metrics ? a.metrics.eta : null })), true) : null;
      if (again) return again;
      if (folded.status !== null && folded.status !== bp.status) return { ok: false, mode, hashMatches, maxDelta, firstMismatch: { path: "status", expected: bp.status, actual: folded.status }, warnings };
      if (bp.winner && bp.winner.attemptIndex != null) {
        const winFold = folded.attempts.get(bp.winner.attemptIndex);
        const finalHash = hashUnits(units);
        if (!winFold || winFold.unitsHash !== finalHash) return { ok: false, mode, hashMatches, maxDelta, firstMismatch: { path: "finalUnits", expected: finalHash, actual: winFold ? winFold.unitsHash : null }, warnings };
      }
      return { ok: true, mode, hashMatches, maxDelta, firstMismatch: null, warnings, checked };
    }
    if (bp.config && bp.config.executor && bp.config.executor.deterministic === false) {
      warnings.push("NONREPRODUCIBLE_SOURCE");
      return { ok: null, mode, hashMatches, maxDelta: null, firstMismatch: null, warnings };
    }
    const hasCode = !!(bp.seedExpression && Array.isArray(bp.seedExpression.terms) && bp.seedExpression.terms.some(t => t && t.source));
    if (hasCode && !localBlueprints.has(bp) && o.allowSeedCode !== true) {
      warnings.push("SEED_CODE_NOT_CONFIRMED");
      return { ok: null, mode, hashMatches, maxDelta: null, firstMismatch: null, warnings };
    }
    const smId = bp.config && bp.config.solveMode && bp.config.solveMode.id;
    if (!smId || !solverModes.has(smId)) {
      warnings.push("PLUGIN_MISSING");
      return { ok: null, mode, hashMatches, maxDelta: null, firstMismatch: { path: "config.solveMode.id", reason: "PLUGIN_MISSING", id: smId }, warnings };
    }
    const stackList = Array.isArray(bp.constraintStack) ? bp.constraintStack : Array.of();
    const stackObj = { seed: Array.of(), propose: Array.of(), adjust: Array.of(), validate: Array.of(), finalize: Array.of() };
    const savedParams = {}, termWeights = {};
    const savedSettle = bp.config && isPlain(bp.config.settle) ? bp.config.settle : { mode: "sequential" };
    // Records from before 0.6.3.0, and plugins that declare no settings: a mismatch may only mean a setting changed.
    let settingsMissing = savedSettle.mode === "energy" && !Array.isArray(savedSettle.termIds);
    for (let i = 0; i < stackList.length; i++) {
      const entry = stackList.at(i);
      if (entry.role === "term") {
        const t = constraintTerms.get(entry.id);
        if (!t) {
          warnings.push("PLUGIN_MISSING");
          return { ok: null, mode, hashMatches, maxDelta: null, firstMismatch: { path: "constraintStack", reason: "PLUGIN_MISSING", id: entry.id }, warnings };
        }
        if (termCodeHash(t) !== entry.codeHash) warnings.push("PLUGIN_HASH_MISMATCH");
        if (entry.params && isNum(entry.params.weight)) termWeights[entry.id] = entry.params.weight;
        continue;
      }
      if (!stageRegistry[entry.role] || !stageRegistry[entry.role].has(entry.id)) {
        warnings.push("PLUGIN_MISSING");
        return { ok: null, mode, hashMatches, maxDelta: null, firstMismatch: { path: "constraintStack", reason: "PLUGIN_MISSING", id: entry.id }, warnings };
      }
      const reg = stageRegistry[entry.role].get(entry.id);
      if (sha256(String(reg.handler)) !== entry.codeHash) warnings.push("PLUGIN_HASH_MISMATCH");
      if (entry.paramsDeclared === true && isPlain(entry.params)) savedParams[entry.id] = entry.params;
      else if (!reg.trusted) settingsMissing = true;
      stackObj[entry.role].push(entry.id);
    }
    const seedVars = (bp.seedExpression && bp.seedExpression.vars) || {};
    const terms = (bp.seedExpression && Array.isArray(bp.seedExpression.terms)) ? bp.seedExpression.terms : Array.of();
    const rTerm = terms.find(t => t.name === "r");
    const tTerm = terms.find(t => t.name === "theta");
    const unitR = (bp.config && bp.config.unitDefaults && bp.config.unitDefaults.params && isNum(bp.config.unitDefaults.params.r)) ? bp.config.unitDefaults.params.r : seedVars.r0;
    const stored = (bp.config && isPlain(bp.config.legacy)) ? bp.config.legacy : null;   // absent in 0.5.0 blueprints
    const recomputeCfg = {
      seed: bp.config ? (bp.config.seed | 0) : 0, tolerance: tol, targetN: bp.config ? bp.config.count : null,
      maxSteps: (bp.config && (bp.config.maxSteps || (bp.config.limits && bp.config.limits.maxSteps))) || 3500,
      patience: bp.config ? bp.config.patience : undefined, validateSettle: bp.config ? bp.config.validateSettle : undefined,
      firstN: bp.config ? bp.config.firstN : undefined,
      solveModeParams: bp.config.solveMode.params,
      settle: Object.assign({}, savedSettle, { termWeights: termWeights }),
      legacy: {
        R: isNum(seedVars.R) ? seedVars.R : (bp.container && bp.container.params ? bp.container.params.R : 160),
        r0: isNum(unitR) ? unitR : 16,
        mode: stackObj.adjust.indexOf("legacy_circle_snap") >= 0 ? "tangent" : "raw",
        bounded: bp.container !== null, topSeedCheck: true,
        stepDown: stackObj.adjust.indexOf("legacy_interstitial") >= 0,
        rExpr: rTerm ? rTerm.source : "", tExpr: tTerm ? tTerm.source : "",
        rStep: isNum(seedVars.r_step) ? seedVars.r_step : (2 * (isNum(unitR) ? unitR : 16) + tol),
        offset: 0, breach: 1.45
      }
    };
    if (stored) recomputeCfg.legacy = Object.assign({}, stored, { rExpr: recomputeCfg.legacy.rExpr, tExpr: recomputeCfg.legacy.tExpr });
    const rRecipe = { geometry: g, config: recomputeCfg, stack: stackObj, stageParams: savedParams, limits: bp.config ? bp.config.limits : undefined, solverMode: getSolverMode(smId) };
    const mismatch = (firstMismatch) => {
      if (settingsMissing) warnings.push("SETTINGS_NOT_RECORDED");
      return { ok: settingsMissing ? null : false, mode, hashMatches, maxDelta, firstMismatch, warnings };
    };
    const attList = Array.isArray(bp.attempts) ? bp.attempts : Array.of();
    let winRes = null;
    const rerun = [];
    for (let i = 0; i < attList.length; i++) {
      const att = attList.at(i);
      const it = attemptSteps(rRecipe, att.spec, att.index, 200);
      let res = null;
      for (let k = 0; res === null; k++) {
        yield { phase: "recompute", done: i, of: attList.length, steps: k * 200 };
        const r = it.next(); if (r.done) res = r.value;
      }
      if (bp.winner && att.index === bp.winner.attemptIndex) winRes = res;
      rerun.push(res);
      if (isNum(res.eta) && isNum(att.metrics && att.metrics.eta)) {
        const d = Math.abs(res.eta - att.metrics.eta);
        if (d > maxDelta) maxDelta = d;
        if (d > eps) return mismatch({ path: "attempts.metrics.eta", expected: att.metrics.eta, actual: res.eta });
      }
    }
    if (winRes) {
      if (winRes.units.length !== units.length) return mismatch({ path: "finalUnits.length", expected: units.length, actual: winRes.units.length });
      for (let i = 0; i < units.length; i++) {
        const a = units.at(i), b = winRes.units.at(i);
        if (a.coords.length !== b.coords.length) return mismatch({ path: "finalUnits.coords", id: a.id });
        for (let d = 0; d < a.coords.length; d++) {
          const diff = Math.abs(a.coords.at(d) - b.coords.at(d));
          if (diff > maxDelta) maxDelta = diff;
          if (diff > eps) return mismatch({ path: "finalUnits.coords", expected: a.coords.at(d), actual: b.coords.at(d) });
        }
      }
    }
    const again = pickAgain(rerun, false);
    if (again) return again;
    return { ok: true, mode, hashMatches, maxDelta, firstMismatch: null, warnings, checked: { attempts: attList.length, of: attList.length } };
  }

  // The text of a saved run (contracts 8.4). attempts: "all" keeps every attempt's steps, "winner" only the winner's:
  // the other attempts keep their results, and eventLog.attempts says whose steps are held.
  const EVENT_LEVELS = { minimal: 0, standard: 1, verbose: 2 }, EVENT_NEEDS = { "step.reject": 1, "settle.iter": 2 };
  function exportBlueprint(bp, opts) {
    const out = trimBlueprint(bp, opts);
    try { return JSON.stringify(out); }
    catch (e) { throw new KernelError("TOO_LONG_FOR_TEXT", "this run is longer than one text can be in this browser; export the winner only"); }
  }
  // The same choice as an object: a shallow copy that shares everything it keeps.
  function trimBlueprint(bp, opts) {
    const o = opts || {}, attempts = o.attempts === undefined ? "all" : o.attempts;
    if (!bp) throw new KernelError("NO_BLUEPRINT", "there is no finished run to export");
    if (attempts !== "all" && attempts !== "winner") throw new KernelError("BAD_OPTION", "attempts must be 'all' or 'winner'");
    if (o.level !== undefined && !Object.prototype.hasOwnProperty.call(EVENT_LEVELS, o.level)) throw new KernelError("BAD_OPTION", "level must be 'minimal', 'standard' or 'verbose'");
    const out = Object.assign({}, bp), log = bp.eventLog;
    if (!log || !log.embedded || o.includeEvents === false) {
      out.eventLog = { embedded: false, count: 0, level: (log && log.level) || "minimal", complete: false };
      out.hashes = Object.assign({}, bp.hashes, { eventLog: null });
    } else {
      const have = EVENT_LEVELS[log.level] || 0, want = o.level === undefined ? have : Math.min(have, EVENT_LEVELS[o.level]);
      const win = attempts === "winner" && bp.winner ? bp.winner.attemptIndex : null;
      const trim = win !== null && bp.attempts.length > 1 && !(log.attempts && log.attempts.length === 1);
      if (trim || want < have) {
        const next = Object.assign({}, log, { level: Object.keys(EVENT_LEVELS)[want],
          events: log.events.filter(e => (!trim || e.attempt === win || !isInt(e.attempt)) && (EVENT_NEEDS[e.type] || 0) <= want) });
        if (trim) next.attempts = Array.of(win);
        next.count = next.events.length;
        out.eventLog = next;
        out.hashes = Object.assign({}, bp.hashes, { eventLog: log.complete ? eventLogHash(next, bp.hashes.recipe) : null });
      }
    }
    return out;
  }

  // Every attempt of a run as plain numbers, for a graph or a table. units and fillers are null when the record holds no steps of it.
  function attemptTable(bp) {
    if (validateBlueprint(bp)) return [];
    const g = geometries.has(bp.geometry.id) ? getGeometry(bp.geometry.id) : null, log = bp.eventLog && bp.eventLog.embedded ? bp.eventLog.events : [], full = new Map(), whole = new Set(), close = new Set();
    const add = (a, n) => full.set(a, (full.get(a) || 0) + n);
    for (const e of log) {
      if (e.type === "attempt.start") add(e.attempt, 0); else if (e.type === "attempt.end") whole.add(e.attempt);
      else if (e.type === "step.commit") add(e.attempt, 1); else if (e.type === "seed.patch" && isPlain(e.data) && isPlain(e.data.patch) && Array.isArray(e.data.patch.ops)) { add(e.attempt, e.data.patch.ops.filter(o => isPlain(o) && o.op === "add").length); if (e.data.patch.ops.some(o => isPlain(o) && isClose(o.tags))) close.add(e.attempt); }
    }
    if (bp.winner && bp.unitMeta.some(m => isClose(m.tags))) close.add(bp.winner.attemptIndex);
    const win = bp.winner ? bp.winner.attemptIndex : null, own = bp.unitMeta.filter(m => m.role !== "filler").length;
    return bp.attempts.map(a => {
      const o = a.spec.overrides || {}, c = a.spec.container, m = a.metrics || {}, num = (v) => isNum(v) ? v : null, count = num(m.count), units = a.index === win ? own : full.has(a.index) ? full.get(a.index) : null;
      let area = null; try { area = g && c ? num(g.containers[c.kind].freeMeasure(c)) : null; } catch (e) { /* unknown */ }
      return { index: a.index, status: typeof a.status === "string" ? a.status : null, placement: o.placement === "rows" || isPlain(bp.config.legacy) && bp.config.legacy.mode === "rows" ? "rows" : "formula", close: close.has(a.index), offset: num(o.offset), scale: num(o.scale),
        size: c && c.params && isNum(c.params.R) ? c.params.R : null, area, units, fillers: units === null || count === null ? null : Math.max(0, count - units), count, covered: num(m.eta), reach: num(m.rEff), skipped: num(a.skipped), winner: a.index === win, whole: a.index === win || whole.has(a.index) };
    });
  }
  // The record of a run with another of its attempts in the winner's place, rebuilt from its steps: for looking at that attempt with
  // everything that reads a record. It says so in `ext.attemptView`, and it is no result. null when the steps are not there.
  function attemptRecord(bp, index) {
    if (validateBlueprint(bp)) return null;
    const att = bp.attempts.find(a => a.index === index), log = bp.eventLog, g = geometries.has(bp.geometry.id) ? getGeometry(bp.geometry.id) : null; if (!att || !g) return null;
    const plain = Object.assign({}, bp, { eventLog: { embedded: false, count: 0, level: (log && log.level) || "minimal", complete: false }, hashes: Object.assign({}, bp.hashes, { eventLog: null }) });
    if (bp.winner && bp.winner.attemptIndex === index) return plain;
    if (!log || !log.embedded) return null;
    const events = log.events.filter(e => e.attempt === index); let f = null; try { f = foldEventLog({ events, geometryId: bp.geometry.id }).attempts.get(index); } catch (e) { return null; }
    if (!f || f.unitsHash !== att.unitsHash) return null;
    const c = att.spec.container, m = att.metrics || {}; let area = null; try { area = c ? g.containers[c.kind].freeMeasure(c) : null; } catch (e) { /* unknown */ }
    const own = Object.assign(plain, { winner: { attemptIndex: index, key: [isNum(m.eta) ? m.eta : null], container: jsonClone(c), free: null }, finalUnits: jsonClone(f.units), unitMeta: jsonClone(f.metas),
      skipped: events.filter(e => e.type === "step.skip" && isPlain(e.data)).map(e => ({ n: e.data.n, code: e.data.code })), effectiveFit: analyzeEffectiveFit({ dim: g.dim, units: f.units, unitMeta: f.metas, seedExpression: bp.seedExpression }),
      metrics: Object.assign({}, bp.metrics, { core: Object.assign({}, bp.metrics.core, { density: isNum(m.eta) ? m.eta : null, placed: f.units.length, freeMeasure: isNum(area) ? area : null, rEff: isNum(m.rEff) ? m.rEff : null }) }),
      ext: Object.assign({}, bp.ext, { attemptView: { attempt: index, winner: bp.winner ? bp.winner.attemptIndex : null } }) });
    own.hashes.result = hashCanonical(extractRecipeAndResult(own).resultObj);
    return own;
  }

  // What differs between two runs (contracts 8.4). Changes read from a to b; delta is b minus a. Pure: runs nothing.
  function diffBlueprints(a, b) {
    for (const bp of [a, b]) { const bad = validateBlueprint(bp); if (bad) throw new KernelError("INVALID_BLUEPRINT", "cannot compare: " + (bad.path || "the file") + " " + bad.reason); }
    const recipe = Array.of();
    const same = (x, y) => (x === undefined || y === undefined) ? x === y : canonicalJson(x) === canonicalJson(y);
    const walk = (x, y, path) => {
      if (same(x, y)) return;
      const lists = Array.isArray(x) && Array.isArray(y);
      if (!lists && !(isPlain(x) && isPlain(y))) { recipe.push({ path, a: x, b: y }); return; }
      const keys = lists ? Array.from({ length: Math.max(x.length, y.length) }, (_, i) => String(i)) : Array.from(new Set(Object.keys(x).concat(Object.keys(y)))).sort();
      for (const k of keys) walk(x[k], y[k], path + "." + k);
    };
    for (const k of ["space", "geometry", "container", "config", "seedExpression"]) walk(a[k], b[k], k);
    // Stages are matched by name and turn, so one added stage does not make every later one look changed.
    const named = (bp) => { const seen = {}, out = new Map(); for (const e of bp.constraintStack) { const k = e.role + ":" + e.id; seen[k] = (seen[k] || 0) + 1; out.set(seen[k] > 1 ? k + "#" + seen[k] : k, e); } return out; };
    const sa = named(a), sb = named(b);
    for (const k of new Set([...sa.keys(), ...sb.keys()])) walk(sa.get(k), sb.get(k), "constraintStack." + k);
    const shared = (x, y) => Array.from(x.keys()).filter(k => y.has(k));
    if (shared(sa, sb).join() !== shared(sb, sa).join()) recipe.push({ path: "constraintStack.order", a: Array.from(sa.keys()), b: Array.from(sb.keys()) });

    const split = (bp) => {
      const meta = new Map(bp.unitMeta.map(m => [m.id, m])), full = new Map(), fillers = Array.of();
      for (const u of bp.finalUnits) {
        const m = meta.get(u.id) || {};
        if (m.role === "filler") { fillers.push(u); continue; }
        // A unit is the same unit when the same formula step placed it. Without a step, or twice in one step: by index.
        let key = isInt(m.n) ? "n" + m.n : "i" + (isInt(m.index) ? m.index : u.id);
        if (full.has(key)) key = "i" + (isInt(m.index) ? m.index : u.id) + "/" + u.id;
        full.set(key, { unit: u, ref: { n: isInt(m.n) ? m.n : null, index: isInt(m.index) ? m.index : null, id: u.id } });
      }
      return { full, fillers };
    };
    const ua = split(a), ub = split(b), far = (p, q) => p.length === q.length ? Math.hypot(...p.map((v, d) => v - q[d])) : Infinity;
    const units = { moved: Array.of(), changed: Array.of(), onlyA: Array.of(), onlyB: Array.of(), same: 0, fillers: { a: ua.fillers.length, b: ub.fillers.length, same: 0 } };
    for (const [k, x] of ua.full) {
      const y = ub.full.get(k);
      if (!y) { units.onlyA.push(x.ref); continue; }
      const dist = far(x.unit.coords, y.unit.coords), other = x.unit.shape !== y.unit.shape || !same(x.unit.params, y.unit.params) || !same(x.unit.orientation, y.unit.orientation);
      if (dist > 1e-9) units.moved.push(Object.assign({}, x.ref, { dist: isNum(dist) ? dist : null }));
      if (other) units.changed.push(Object.assign({}, x.ref, { a: x.unit.params, b: y.unit.params }));
      if (!(dist > 1e-9) && !other) units.same++;
    }
    for (const [k, y] of ub.full) if (!ua.full.has(k)) units.onlyB.push(y.ref);
    const spot = (u) => canonicalJson([u.coords, u.shape, u.params]), spots = new Map();
    ua.fillers.forEach(u => { const s = spot(u); spots.set(s, (spots.get(s) || 0) + 1); });
    ub.fillers.forEach(u => { const s = spot(u), n = spots.get(s) || 0; if (n) { units.fillers.same++; spots.set(s, n - 1); } });

    const metrics = Array.of(), pair = (list, key, x, y) => { if (isNum(x) || isNum(y)) list.push({ key, a: isNum(x) ? x : null, b: isNum(y) ? y : null, delta: isNum(x) && isNum(y) ? zeroFix(y - x) : null }); };
    for (const k of new Set(Object.keys(a.metrics.core).concat(Object.keys(b.metrics.core)))) pair(metrics, k, a.metrics.core[k], b.metrics.core[k]);
    pair(metrics, "fullSizeUnits", ua.full.size, ub.full.size); pair(metrics, "fillers", ua.fillers.length, ub.fillers.length); pair(metrics, "attempts", a.attempts.length, b.attempts.length); pair(metrics, "reach", reachOf(a.finalUnits, geometries.get(a.geometry.id)), reachOf(b.finalUnits, geometries.get(b.geometry.id)));
    const fit = Array.of(), sum = (bp) => (isPlain(bp.effectiveFit) && isPlain(bp.effectiveFit.summary) ? bp.effectiveFit.summary : {});
    for (const k of ["count", "meanDisplacement", "maxDisplacement", "fractionMoved"]) pair(fit, k, sum(a)[k], sum(b)[k]);

    // Where the two winners part ways: the first formula step that did not end the same. null when a log is missing.
    const story = (bp) => {
      const log = bp.eventLog, win = bp.winner ? bp.winner.attemptIndex : null;
      if (!log.embedded || win === null || (log.attempts && log.attempts.indexOf(win) < 0)) return null;
      const out = new Map();
      for (const e of log.events) if (e.attempt === win && isPlain(e.data) && isInt(e.data.n)) {
        if (e.type === "step.commit" && isPlain(e.data.unit) && Array.isArray(e.data.unit.coords)) out.set(e.data.n, { outcome: "placed", coords: e.data.unit.coords, form: canonicalJson([e.data.unit.shape === undefined ? null : e.data.unit.shape, e.data.unit.params === undefined ? null : e.data.unit.params, e.data.unit.orientation === undefined ? null : e.data.unit.orientation]) });
        else if (e.type === "step.skip") out.set(e.data.n, { outcome: "skipped", code: String(e.data.code) });
      }
      return out;
    };
    const ta = story(a), tb = story(b), none = { outcome: "not reached" };
    let firstStep = null;
    if (ta && tb) for (const n of Array.from(new Set([...ta.keys(), ...tb.keys()])).sort((x, y) => x - y)) {
      const x = ta.get(n) || none, y = tb.get(n) || none;
      if (x.outcome !== y.outcome || x.code !== y.code || x.form !== y.form || (x.coords && !(far(x.coords, y.coords) <= 1e-9))) { firstStep = { n, a: x, b: y }; break; }
    }
    const own = (bp) => { const p = extractRecipeAndResult(bp); return { recipe: hashCanonical(p.recipeObj), result: hashCanonical(p.resultObj) }; }, ha = own(a), hb = own(b);
    return { same: { recipe: ha.recipe === hb.recipe, result: ha.result === hb.result }, recipe, metrics, units, effectiveFit: fit, firstStep, stepsCompared: !!(ta && tb) };
  }
  // Opens the text of a saved run for viewing. Runs nothing from it, and answers { ok, blueprint, error }.
  const BLUEPRINT_KEYS = ["schemaVersion", "kind", "stamp", "space", "geometry", "container", "config", "seedExpression", "constraintStack", "status", "attempts", "winner",
    "finalUnits", "unitMeta", "skipped", "effectiveFit", "metrics", "hashes", "eventLog", "diagnostics", "ext"];
  function importBlueprint(text, opts) {
    const fail = (reason, path, message) => ({ ok: false, blueprint: null, error: { path: path || "", reason, message: message || "" } });
    if (opts && opts.mode !== undefined && opts.mode !== "view") return fail("BAD_OPTION", "mode", "the only mode is 'view'");
    if (typeof text !== "string") return fail("NOT_TEXT");
    let bp;
    try { bp = JSON.parse(text.charCodeAt(0) === 0xFEFF ? text.slice(1) : text); } catch (e) { return fail("NOT_JSON", "", String(e && e.message)); }
    if (isPlain(bp) && bp.kind === undefined && Array.isArray(bp.units) && typeof bp.rExpr === "string") return fail("SAVED_LAYOUT");
    if (isPlain(bp) && bp.kind === "fdip.blueprint" && isNum(bp.schemaVersion) && bp.schemaVersion > 1) return fail("NEWER_VERSION", "schemaVersion");
    const bad = validateBlueprint(bp);
    if (bad) return fail(bad.reason, bad.path);
    const extra = Object.keys(bp).filter(k => BLUEPRINT_KEYS.indexOf(k) < 0);
    if (extra.length) {
      bp.ext = Object.assign({}, bp.ext);
      for (const k of extra) { if (!Object.prototype.hasOwnProperty.call(bp.ext, k)) bp.ext[k] = bp[k]; delete bp[k]; }
    }
    return { ok: true, blueprint: bp, error: null };
  }

  // runPipeline(request) -> { cancel(), progress, result: Promise }. Cooperative cancel at step boundaries.
  function runPipeline(request) {
    const req = request || {};
    const g = (req.geometry && typeof req.geometry === "object") ? req.geometry : getGeometry(req.geometry || "default_circle_geometry");
    const mode = (req.solverMode && typeof req.solverMode === "object") ? req.solverMode : getSolverMode(req.solverMode || "manual");
    const cfg = req.config || {};
    const evLevel = (req.eventLevel === "verbose" || req.eventLevel === "standard") ? req.eventLevel : "minimal";
    const recEv = req.recordEvents !== false;
    const runParams = resolveStageParams(snapshotRegistry(req.stack === "legacy" ? legacyStack(cfg.legacy || {}) : req.stack),
      req.ran && req.ran.length ? req.ran[0].runner.stageParams : req.stageParams);
    const recipe = { geometry: g, config: cfg, stack: req.stack, stageParams: runParams, limits: req.limits, solverMode: mode, strict: req.strict, recordEvents: recEv, eventLevel: evLevel };
    let cancelled = false;
    const handle = { progress: { attempt: 0, status: "running" }, cancel() { cancelled = true; } };
    handle.result = (async () => {
      const baseContainer = req.container !== undefined ? req.container : (cfg.container || null);
    const attempts = [], queue = [], ctx = { config: cfg, container: baseContainer, limits: Object.assign({}, DEFAULT_LIMITS, req.limits || {}) };
      const first = mode.begin(cfg, ctx);
      // req.ran: attempts the caller already stepped (the page's animated sweep). Record them, don't rerun.
      (req.ran || []).forEach(o => {
        const r = o.runner, fin = r.finalize();
        attempts.push({ index: o.index, label: "attempt " + o.index, spec: { label: "attempt " + o.index, overrides: Object.assign({ offset: o.offset }, o.placement ? { placement: o.placement } : {}), container: r.container },
          status: "complete", outcome: o.outcome, placed: fin.progress.placed, skipped: fin.progress.skipped, count: fin.count, eta: fin.eta, rEff: fin.rEff,
          metrics: { eta: fin.eta, rEff: fin.rEff, count: fin.count }, units: fin.units, unitMeta: fin.unitMeta, unitsHash: fin.unitsHash, notes: fin.notes, skippedSteps: fin.skippedSteps, events: fin.events });
      });
      if (first && !req.ran) queue.push(...(Array.isArray(first) ? first : [first]));
      while (queue.length && !cancelled) {
        const spec = queue.shift(), v = validateAttemptSpec(spec, g.dim);
        if (!v.ok) throw new KernelError("BAD_ATTEMPT_SPEC", "attempt spec rejected: " + v.errors[0].code + " " + v.errors[0].message, v.errors);
        const index = attempts.length + 1;
        handle.progress = { attempt: index, status: "running" };
        const it = attemptSteps(recipe, spec, index, 256);
        let res;
        for (;;) { const s = it.next(); if (s.done) { res = s.value; break; } await tick(); if (cancelled) break; }
        if (!res) break;
        attempts.push(res);
        const next = mode.adjustTarget(res, attempts, ctx);
        if (next) queue.push(...(Array.isArray(next) ? next : [next]));
      }
      const t0 = Date.now();
      const winner = attempts.length && typeof mode.selectWinner === "function" ? mode.selectWinner(attempts, ctx) : null;
      const runStatus = cancelled ? "cancelled" : (winner && winner.infeasible ? "infeasible" : "complete");
      const resolvedStack = req.stack === "legacy" ? legacyStack(cfg.legacy || {}) : req.stack;
      const blueprint = buildBlueprint({
        geometry: g,
        solverMode: mode,
        container: first && !Array.isArray(first) ? first.container : (attempts.at(0) ? attempts.at(0).spec.container : null),
        config: cfg,
        stackSnapshot: snapshotRegistry(resolvedStack),
        stageParams: runParams,
        limits: req.limits,
        attempts: attempts,
        winner: winner,
        status: runStatus,
        eventLog: recEv ? (() => {
          const allEvs = Array.of();
          let seq = 0;
          const whole = (type, data) => allEvs.push({ seq: seq++, attempt: null, step: null, type, data });
          whole("run.start", { status: "running" });
          for (let a = 0; a < attempts.length; a++) {
            const att = attempts.at(a);
            allEvs.push({ seq: seq++, attempt: att.index, step: 0, type: "attempt.start", data: { attempt: att.index, label: att.label, spec: jsonClone(att.spec) } });
            const raw = Array.isArray(att.events) ? att.events : Array.of();
            for (let k = 0; k < raw.length; k++) {
              const e = raw.at(k);
              const d = e.type === "checkpoint" ? Object.assign({}, e.data, { seq: seq }) : e.data;
              allEvs.push({ seq: seq++, attempt: att.index, step: e.step, type: e.type, data: d });
            }
            allEvs.push({ seq: seq++, attempt: att.index, step: 0, type: "attempt.end", data: { attempt: att.index, status: att.status, unitsHash: att.unitsHash, metrics: jsonClone(att.metrics) } });
          }
          if (winner && winner.winnerId != null) {
            const won = (winner.ranking || []).find(r => r.attemptId === winner.winnerId);
            whole("select.winner", { attemptIndex: winner.winnerId, key: won ? won.key.map(k => isNum(k) ? k : null) : [] });
          }
          whole("run.end", { status: runStatus });
          return { level: evLevel, complete: !cancelled, events: allEvs };
        })() : null,
        timingMs: Date.now() - t0,
        background: !!req.background          // a sweep set runs beside the page and must not replace the run on screen
      });
      if (cancelled && !req.background) lastBlueprint = null;    // a stopped run leaves no record
      handle.progress = { attempt: attempts.length, status: runStatus };
      return { status: runStatus, attempts, winner, blueprint: blueprint };
    })();
    return handle;
  }

  // run(request) -> Promise of one result record (F.2). Same request as runPipeline.
  // units, eta and count are the winning attempt's, so views need nothing else.
  function run(request) {
    return runPipeline(request).result.then(out => {
      const id = out.winner ? out.winner.winnerId : null;
      const w = out.attempts.find(a => a.index === id) || null;
      return {
        status: out.status, winnerId: id, blueprint: out.blueprint, attempts: out.attempts,
        units: w ? w.units : [], count: w ? w.count : 0, eta: w ? w.eta : null,
        rEff: w ? w.rEff : null, unitsHash: w ? w.unitsHash : null
      };
    });
  }

  // ------------------------------------------------------------------------------------------
  // BatchExecutor (contracts 9.1): InlineExecutor runs attempts one after another in this page. Executors get a
  // pure-JSON recipe, never live state; results come back in index order. verifyAttemptResult is the host's
  // check of anything an executor returns: recompute the numbers, revalidate the layout.
  // ------------------------------------------------------------------------------------------
  function validateBatchJob(job) {
    const e = [];
    if (!isPlain(job) || job.schemaVersion !== 1) e.push("schemaVersion must be 1");
    else {
      if (typeof job.jobId !== "string" || !job.jobId) e.push("jobId must be a non-empty string");
      if (!isPlain(job.recipe) || !isPlainJson(job.recipe, 12)) e.push("recipe must be plain JSON");
      if (!Array.isArray(job.attempts) || job.attempts.length === 0) e.push("attempts must be a non-empty list of attempt specs");
      else job.attempts.forEach((s, i) => { const v = validateAttemptSpec(s); if (!v.ok) e.push("attempt " + i + ": " + v.errors[0].code); });
      if (job.baseSeed !== undefined && !Number.isInteger(job.baseSeed)) e.push("baseSeed must be an integer");
    }
    return { ok: e.length === 0, errors: e };
  }
  function verifyAttemptResult(recipe, result) {
    const errors = [], E = (code, message) => errors.push({ code, message });
    const g = (recipe.geometry && typeof recipe.geometry === "object") ? recipe.geometry : getGeometry(recipe.geometry || "default_circle_geometry");
    if (!isPlain(result) || !Array.isArray(result.units)) { E("BAD_RESULT", "result must hold a units list"); return { ok: false, errors }; }
    const seen = new Set(); let finite = true;
    for (const u of result.units) {
      if (hasNonFinite(u)) { finite = false; E("NON_FINITE", "a returned unit contains NaN or Infinity"); break; }
      const ue = g.validateUnit(u); if (ue.length) { E(ue[0], "returned unit " + u.id + " is invalid"); break; }
      if (seen.has(u.id)) { E("DUPLICATE_ID", "unit id " + u.id + " appears twice"); break; } seen.add(u.id);
    }
    if (!finite || errors.length) return { ok: false, errors };
    const container = result.spec ? result.spec.container : null, cfg = recipe.config || {};
    const tol = isNum(cfg.tolerance) ? cfg.tolerance : 0, tolF = isNum(cfg.fillerTolerance) ? cfg.fillerTolerance : tol;
    const eta = computeEta(g, result.units, container);
    if (eta !== result.eta && !(Number.isNaN(eta) && Number.isNaN(result.eta))) E("ETA_MISMATCH", "returned eta " + result.eta + " differs from the recomputed " + eta);
    if (hashUnits(result.units) !== result.unitsHash) E("HASH_MISMATCH", "unitsHash does not match the returned units");
    // f64 revalidation of the layout itself: containment, then every pair (grid-accelerated).
    const roleOf = new Map(); (result.unitMeta || []).forEach(m => roleOf.set(m.id, m.role));
    const grid = new GridIndex(g.dim), byId = new Map();
    for (const u of result.units) {
      if (!contained(g, u, container)) { E("OUTSIDE_CONTAINER", "unit " + u.id + " is outside the container"); break; }
      const t = roleOf.get(u.id) === "filler" ? tolF : tol;
      const ids = grid.query(g.bounds(u, Math.max(0, t) + (g.epsilon ? g.epsilon.pair : 0)));
      let bad = false;
      for (const id of ids) { const o = byId.get(id); if (!separated(g, o, u, t)) { bad = true; E("OVERLAP", "units " + id + " and " + u.id + " overlap"); break; } }
      if (bad) break;
      byId.set(u.id, u); grid.insert(u.id, g.bounds(u, 0));
    }
    return { ok: errors.length === 0, errors };
  }
  const InlineExecutor = {
    id: "inline", apiVersion: KERNEL_API, trust: "local",
    capabilities: { maxConcurrency: 1, precision: "f64", cancel: true, streaming: true, transport: "inline" },
    run(job, ctx) {
      const v = validateBatchJob(job);
      if (!v.ok) throw new KernelError("BAD_BATCH_JOB", "batch job rejected: " + v.errors[0], v.errors);
      const progressFns = [], queue = [], waiters = []; let finished = false, cancelled = false, failure = null;
      const recipe = Object.assign({}, job.recipe, { config: Object.assign({ seed: job.baseSeed | 0 }, job.recipe.config || {}) });
      const wake = () => { while (waiters.length) waiters.shift()(); };
      const summary = (async () => {
        try {
          for (let i = 0; i < job.attempts.length && !cancelled; i++) {
            await tick();
            const res = runAttemptSync(recipe, job.attempts[i], i + 1);
            if (ctx && ctx.verify) { const chk = verifyAttemptResult(recipe, res); if (!chk.ok) { res.status = "rejected_result"; res.verifyErrors = chk.errors; } }
            res.executor = { id: "inline", version: KERNEL_API, precision: "f64", transport: "inline", deterministic: true };
            queue.push(res); progressFns.forEach(f => { try { f({ done: i + 1, total: job.attempts.length }); } catch (e) { /* a progress listener must not stop the job */ } });
            wake();
          }
        } catch (e) { failure = e; }
        finished = true; wake();
        if (failure) throw failure;
        return { jobId: job.jobId, status: cancelled ? "cancelled" : "complete", count: queue.length };
      })();
      summary.catch(() => {});
      async function* results() {
        let i = 0;
        for (;;) {
          if (i < queue.length) { yield queue[i++]; continue; }
          if (finished) { if (failure) throw failure; return; }
          await new Promise(r => waiters.push(r));
        }
      }
      return { cancel() { cancelled = true; }, onProgress(fn) { progressFns.push(fn); }, results: results(), done: summary };
    },
  };

  // ------------------------------------------------------------------------------------------
  // PackBuffer (contracts 9.2): a flat Float64Array snapshot, structure-of-arrays. element(column c, row i) is
  // data[c * capacity + i]. pack() copies; unpack() returns a normal Patch (or errors) and never touches live state.
  // ------------------------------------------------------------------------------------------
  function packLayout(g) {
    const paramNames = (g.packSchema && g.packSchema.paramNames) || [];
    const spec = [["ids", 1], ["shapeIndex", 1], ["active", 1], ["coords", g.dim], ["orientation", g.orientation ? g.orientation.length : 0], ["params", paramNames.length], ["anchor", g.dim], ["hasAnchor", 1], ["fixed", 1]];
    let off = 0; const planes = spec.map(([name, len]) => { const p = { name, offset: off, len }; off += len; return p; });
    return { planes, columns: off, paramNames };
  }
  function pack(units, metas, g) {
    const L = packLayout(g), count = units.length, capacity = Math.max(4, Math.ceil(count / 4) * 4);
    const data = new Float64Array(L.columns * capacity), P = {}; L.planes.forEach(p => { P[p.name] = p; });
    const shapeNames = Object.keys(g.shapes), at = (plane, c, i) => (plane.offset + c) * capacity + i;
    const metaById = new Map(); (metas || []).forEach(m => metaById.set(m.id, m));
    units.forEach((u, i) => {
      data[at(P.ids, 0, i)] = u.id; data[at(P.shapeIndex, 0, i)] = shapeNames.indexOf(u.shape); data[at(P.active, 0, i)] = 1;
      for (let d = 0; d < g.dim; d++) data[at(P.coords, d, i)] = u.coords[d];
      if (u.orientation) for (let d = 0; d < P.orientation.len; d++) data[at(P.orientation, d, i)] = u.orientation[d];
      L.paramNames.forEach((name, c) => { const x = u.params[name]; data[at(P.params, c, i)] = isNum(x) ? x : 0; });
      const m = metaById.get(u.id);
      if (m && m.anchor) { for (let d = 0; d < g.dim; d++) data[at(P.anchor, d, i)] = m.anchor[d]; data[at(P.hasAnchor, 0, i)] = 1; }
      data[at(P.fixed, 0, i)] = m && m.role === "fixed" ? 1 : 0;
    });
    return { schemaVersion: 1, header: { dim: g.dim, count, capacity, geometryId: g.id, layout: "soa", planes: L.planes, paramNames: L.paramNames }, data };
  }
  function unpack(buf, units, metas, g) {
    const errors = [], E = (code, message) => errors.push({ code, message });
    const h = buf && buf.header;
    if (!h || buf.schemaVersion !== 1 || h.layout !== "soa" || h.geometryId !== g.id || h.dim !== g.dim || !(buf.data instanceof Float64Array)) { E("BAD_HEADER", "not a PackBuffer for this geometry"); return { ok: false, patch: null, errors }; }
    const L = packLayout(g);
    if (h.capacity % 4 !== 0 || h.capacity < h.count || buf.data.length !== L.columns * h.capacity) { E("BAD_HEADER", "capacity or data length is inconsistent"); return { ok: false, patch: null, errors }; }
    if (h.count !== units.length) { E("COUNT_CHANGED", "the buffer holds " + h.count + " rows but the state has " + units.length + " units"); return { ok: false, patch: null, errors }; }
    const cap = h.capacity, P = {}; L.planes.forEach(p => { P[p.name] = p; });
    const at = (plane, c, i) => (plane.offset + c) * cap + i, shapeNames = Object.keys(g.shapes);
    const metaById = new Map(); (metas || []).forEach(m => metaById.set(m.id, m));
    for (let c = 0; c < L.columns; c++) for (let i = 0; i < cap; i++) {
      const x = buf.data[c * cap + i];
      if (!Number.isFinite(x)) { E("NON_FINITE", "a value in column " + c + " row " + i + " is NaN or Infinity"); return { ok: false, patch: null, errors }; }
      if (i >= h.count && x !== 0) { E("PADDING_CHANGED", "padding row " + i + " must stay zero"); return { ok: false, patch: null, errors }; }
    }
    const ops = [];
    units.forEach((u, i) => {
      if (buf.data[at(P.ids, 0, i)] !== u.id) E("ID_CHANGED", "row " + i + " no longer holds unit " + u.id);
      if (buf.data[at(P.shapeIndex, 0, i)] !== shapeNames.indexOf(u.shape)) E("SHAPE_CHANGED", "row " + i + " changed shape");
      if (buf.data[at(P.active, 0, i)] !== 1) E("ACTIVE_CHANGED", "row " + i + " must stay active");
      const m = metaById.get(u.id), fixed = m && m.role === "fixed";
      const coords = []; for (let d = 0; d < g.dim; d++) coords.push(buf.data[at(P.coords, d, i)]);
      const set = {};
      if (coords.some((x, d) => x !== u.coords[d])) set.coords = coords;
      if (L.paramNames.length) {
        const np = Object.assign({}, u.params); let ch = false;
        L.paramNames.forEach((name, c) => { const x = buf.data[at(P.params, c, i)]; if (isNum(u.params[name]) && x !== u.params[name]) { np[name] = x; ch = true; } });
        if (ch) set.params = np;
      }
      if (P.orientation.len && u.orientation) {
        const o = []; for (let d = 0; d < P.orientation.len; d++) o.push(buf.data[at(P.orientation, d, i)]);
        if (o.some((x, d) => x !== u.orientation[d])) set.orientation = o;
      }
      if (Object.keys(set).length) { if (fixed) E("FIXED_UNIT", "row " + i + " is a fixed unit and was changed"); else ops.push({ op: "update", id: u.id, set }); }
    });
    if (errors.length) return { ok: false, patch: null, errors };
    return { ok: true, patch: { schemaVersion: 1, ops }, errors: [] };
  }

  // ------------------------------------------------------------------------------------------
  // Settings (contract 20): what a person can choose, as plain data. This table is the one place that says what each
  // setting is called, what it may be and what it starts as. A screen shows some or all of it, `cleanSettings` makes it
  // usable, and `requestFrom` turns it into what the engine takes. So any screen gets the same run from the same choices.
  // ------------------------------------------------------------------------------------------
  const FORMULAS = [
    { id: "swirl", label: "Swirl (Golden Angle tau/phi^2)", r: "r_step * sqrt(n + offset)", t: "n * tau / (phi ** 2) + offset * tau" },
    { id: "branch", label: "Branch (Hexagonal Shells)", r: "r_step * (1 + floor((n + offset) / 6))", t: "(n % 6) * (tau / 6) + 0.25 * floor(n / 6) + offset * tau" },
    { id: "wave", label: "Wave (Harmonic Radial)", r: "0.92 * r_step * sqrt(n) + 0.25 * r_step * sin(n * 0.7 + offset * tau)", t: "n * tau / (phi ** 2) + offset" },
    { id: "linear", label: "Linear (Radial Rings)", r: "r_step * (1 + floor(n / 8))", t: "(n % 8) * (tau / 8) + offset * tau" },
    { id: "log", label: "Logarithmic Spiral", r: "r_step * exp(0.035 * (n + offset))", t: "n * 0.65 + offset * tau" },
    { id: "lava_lamp", label: "Lava Lamp (Chaotic Flow)", r: "0.95 * r_step * sqrt(n) * (1 + 0.15 * sin(n * 1.9 + offset * tau))", t: "n * 2.39996 + 0.4 * cos(n + offset)" },
  ];
  // The engine counts in plain numbers. With `length` "mm" every length in a run is in millimetres; centimetres and inches are
  // ways to show and type them, so choosing another one never changes a layout. length: true marks a setting that is a length.
  const LENGTH_UNITS = { mm: { label: "mm", name: "Millimetres", per: 1, digits: 2 }, cm: { label: "cm", name: "Centimetres", per: 10, digits: 3 }, m: { label: "m", name: "Metres", per: 1000, digits: 4 }, in: { label: "in", name: "Inches", per: 25.4, digits: 4 } };
  const unitFor = (length, shown) => length !== "mm" ? null : LENGTH_UNITS[Object.prototype.hasOwnProperty.call(LENGTH_UNITS, shown) ? shown : "mm"];
  const grouped = (v, digits) => v.toLocaleString("en-US", { maximumFractionDigits: digits });
  // length: "mm" or anything else for plain numbers. shown: "mm" (the usual), "cm" or "in". digits: only for plain numbers.
  function lengthText(v, length, shown, digits) {
    const u = unitFor(length, shown); if (!isNum(v)) return "unknown";
    return u ? grouped(v / u.per, u.digits + (u.per === 1 && Math.abs(v) < 1 ? 1 : 0)) + " " + u.label : digits === undefined ? short(v) : grouped(v, digits);
  }
  // like: another area whose unit to use, so numbers that belong together can be compared.
  function areaText(v, length, shown, digits, like) {
    const u = unitFor(length, shown); if (!isNum(v)) return "unknown";
    if (!u) return grouped(v, digits === undefined ? 0 : digits);
    if (u.label === "in") return grouped(v / 645.16, 2) + " in\u00b2";
    const a = Math.abs(isNum(like) ? like : v); return a < 1e4 ? grouped(v, 1) + " mm\u00b2" : a < 1e6 ? grouped(v / 100, 1) + " cm\u00b2" : grouped(v / 1e6, 3) + " m\u00b2";
  }
  const settingIsLength = (d, s) => !!d.length || d.key === "overlap.value" && getSetting(s, "overlap.mode") === "units";
  // kind: number, whole, choice, switch, formula, points, map. above / min / max: what is accepted. unusedIn: goals that ignore it.
  // main: worth showing first. ask: a run cannot start without it, so a screen asks instead of filling it in.
  const pick = (value, label, needs) => needs ? { value, label, needs } : { value, label };
  const SETTINGS = [
    { key: "solveMode", label: "Goal", kind: "choice", start: "manual", main: true, choices: [pick("manual", "Place this many units"), pick("fill", "Fill the container"), pick("fit", "Find the smallest container")] },
    { key: "length", label: "Real sizes", kind: "choice", start: "none", choices: [pick("none", "Plain numbers"), pick("mm", "Millimetres")] },
    { key: "targetN", label: "Units", kind: "whole", min: 1, start: 55, main: true, ask: true, unusedIn: ["fill"], help: "How many full-size units to place." },
    { key: "r0", label: "Unit radius", kind: "number", length: true, above: 0, start: 16, main: true, ask: true, when: { key: "unit", notIn: ["rectangle", "capsule", "custom"] }, help: "Half of its side for a square, from the middle to a corner for the other shapes." },
    { key: "unit", label: "Unit shape", kind: "choice", start: "circle", main: true, choices: [pick("circle", "Circle"), pick("square", "Square"), pick("rectangle", "Rectangle"), pick("hexagon", "Hexagon"), pick("triangle", "Triangle"), pick("pentagon", "Pentagon"), pick("octagon", "Octagon"), pick("capsule", "Capsule (round ends)"), pick("custom", "Drawn shape", "unitCorners")] },
    { key: "unitWidth", label: "Unit width", kind: "number", above: 0, start: 40, length: true, main: true, ask: true, when: { key: "unit", in: ["rectangle", "capsule"] } },
    { key: "unitHeight", label: "Unit height", kind: "number", above: 0, start: 24, length: true, main: true, ask: true, when: { key: "unit", in: ["rectangle", "capsule"] } },
    { key: "unitRound", label: "Corners rounded by", kind: "number", min: 0, start: 0, length: true, when: { key: "unit", in: ["square", "rectangle"] } },
    { key: "unitCorners", label: "Drawn unit", kind: "points", start: [], when: { key: "unit", is: "custom" } },
    { key: "turn", label: "How units stand", kind: "choice", start: "free", choices: [pick("free", "Turned as it fits best"), pick("same", "All the same way"), pick("outward", "Away from the middle")], when: { key: "unit", not: "circle" }, help: "In rows, 'as it fits best' may stand every second unit upside down." },
    { key: "turnBy", label: "Turned by (degrees)", kind: "number", start: 0, when: { key: "unit", not: "circle" } },
    { key: "R", label: "Container radius", kind: "number", length: true, above: 0, start: 160, main: true, ask: true, unusedIn: ["fit"], when: { key: "shape", not: "rectangle" }, help: "From the middle to the edge of a circle or square, or to a corner of a hexagon." },
    { key: "shape", label: "Container", kind: "choice", start: "circle", main: true, choices: [pick("circle", "Circle"), pick("square", "Square"), pick("hexagon", "Hexagon"), pick("rectangle", "Rectangle"), pick("custom", "Drawn border", "polygon")] },
    { key: "width", label: "Width", kind: "number", length: true, above: 0, start: 320, main: true, ask: true, when: { key: "shape", is: "rectangle" }, help: "For the smallest container only the proportion of width and height counts." },
    { key: "height", label: "Height", kind: "number", length: true, above: 0, start: 200, main: true, ask: true, when: { key: "shape", is: "rectangle" } },
    { key: "bounded", label: "Keep inside the container", kind: "switch", start: true, when: { key: "solveMode", is: "manual" } },
    { key: "margin", label: "Edge margin", kind: "number", length: true, min: 0, start: 0, when: { key: "bounded", is: true }, help: "Room to keep free along the edge of the container." },
    { key: "polygon", label: "Drawn shape", kind: "points", start: [] },
    { key: "zones", label: "Areas to keep free", kind: "zones", start: [], help: "Round ones { at: [x, y], r } and drawn ones { corners }, measured from the middle of the container." },
    { key: "overlap.mode", label: "Overlap or gap", kind: "choice", start: "none", choices: [pick("none", "Just touching"), pick("ratio", "Part of the unit radius"), pick("units", "Fixed length")] },
    { key: "overlap.value", label: "Overlap (+) or gap (-)", kind: "number", start: 0, when: { key: "overlap.mode", not: "none" } },
    { key: "mode", label: "Placement", kind: "choice", start: "tangent", choices: [pick("tangent", "Snap to touch"), pick("raw", "Exactly where the formula says"), pick("rows", "In rows, without a formula")] },
    { key: "rExpr", label: "Distance from the middle, r(n)", kind: "formula", start: FORMULAS[0].r, when: { key: "mode", not: "rows" } },
    { key: "tExpr", label: "Angle, theta(n)", kind: "formula", start: FORMULAS[0].t, when: { key: "mode", not: "rows" } },
    { key: "rowsToo", label: "Try rows as well", kind: "switch", start: false, when: { key: "mode", not: "rows" }, unusedIn: ["manual"], help: "Some attempts place the units in rows instead, and up to 61 circles in a round container as close together as they get. Whatever is best wins." },
    { key: "topSeedCheck", label: "First unit at the top", kind: "switch", start: true, when: { key: "mode", not: "rows" } },
    { key: "stepDown", label: "Fill the gaps with small units", kind: "switch", start: true },
    { key: "fillEach", label: "Fill the gaps after every force", kind: "switch", start: false, when: { key: "stepDown", is: true } },
    { key: "fullGap", label: "Small units keep the whole gap", kind: "switch", start: false, when: { key: "stepDown", is: true }, help: "Without it a gap counts for 15% beside a small unit." },
    { key: "attempts", label: "Attempts", kind: "whole", min: 1, max: 100000, start: 6, main: true, unusedIn: ["fit"], help: "Each attempt starts the formula a little further on. The best one wins." },
    { key: "jitter", label: "Offset step", kind: "number", above: 0, start: 0.18, unusedIn: ["fit"], help: "How much further each attempt starts." },
    { key: "offset", label: "First offset", kind: "number", start: 0 },
    { key: "maxSteps", label: "Most steps per attempt", kind: "whole", min: 1, max: 1000000, start: 3500 },
    { key: "forces", label: "Settling", kind: "names", start: null },
    { key: "params", label: "Plugin settings", kind: "map", start: {} },
  ];
  const ownKey = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
  function getSetting(s, key) {
    return key.split(".").reduce((o, k) => o && typeof o === "object" && ownKey(o, k) ? o[k] : undefined, s);
  }
  function putSetting(s, key, value) {                  // changes and returns s
    if (!SETTINGS.some(d => d.key === key)) throw new KernelError("BAD_SETTING", "there is no setting called " + key);
    const path = key.split("."), last = path.pop(), at = path.reduce((o, k) => o[k] || (o[k] = {}), s);
    at[last] = value; return s;
  }
  // An area that units have to stay out of, as the settings hold it: { at: [x, y], r } or { corners: [[x, y], ...] }.
  const isPlace = (p) => Array.isArray(p) && isNum(p[0]) && isNum(p[1]), isZone = (z) => isPlain(z) && (z.corners !== undefined ? Array.isArray(z.corners) && z.corners.length > 2 && z.corners.every(isPlace) : isPlace(z.at) && isNum(z.r) && z.r > 0);
  const holesFrom = (zones, margin) => zones.map(z => ({ kind: z.corners ? "polygon" : "disk", params: z.corners ? { vertices: z.corners.map(p => [p[0], p[1]]) } : { center: [z.at[0], z.at[1]], R: z.r }, margin: margin || 0 }));
  // The same areas read back from a container, or null when it holds a kind that settings cannot say.
  function zonesOf(c) {
    const list = (c && c.holes || []).map(h => !isPlain(h) || !isPlain(h.params) ? null : h.kind === "disk" ? { at: h.params.center, r: h.params.R } : h.kind === "polygon" ? { corners: h.params.vertices } : null);
    return list.every(z => z && isZone(z)) ? list.map(z => z.corners ? { corners: z.corners.map(p => [p[0], p[1]]) } : { at: [z.at[0], z.at[1]], r: z.r }) : null;
  }
  // Is this value usable for this setting? Returns { ok, value }: the value in its exact form, or the start value.
  function settingValue(d, v) {
    const start = () => ({ ok: false, value: JSON.parse(JSON.stringify(d.start)) }), ok = (value) => ({ ok: true, value });
    if (d.kind === "number" || d.kind === "whole") {
      if (!isNum(v)) return start();
      const x = d.kind === "whole" ? Math.floor(v) : v;
      return (d.above !== undefined && !(x > d.above)) || (d.min !== undefined && x < d.min) || (d.max !== undefined && x > d.max) ? start() : ok(x);
    }
    if (d.kind === "choice") return d.choices.some(c => c.value === v) ? ok(v) : start();
    if (d.kind === "switch") return typeof v === "boolean" ? ok(v) : start();
    if (d.kind === "formula") return typeof v === "string" && v.trim() ? ok(v) : start();
    if (d.kind === "points") return Array.isArray(v) && v.every(p => Array.isArray(p) && isNum(p[0]) && isNum(p[1])) ? ok(v.map(p => [p[0], p[1]])) : start();
    if (d.kind === "zones") return Array.isArray(v) && v.every(isZone) ? ok(v.map(z => z.corners ? { corners: z.corners.map(p => [p[0], p[1]]) } : { at: [z.at[0], z.at[1]], r: z.r })) : start();
    if (d.kind === "names") return v === null || (Array.isArray(v) && v.every(x => typeof x === "string")) ? ok(v && v.slice()) : start();
    return isPlain(v) ? ok(JSON.parse(JSON.stringify(v))) : start();
  }
  // Settings from anywhere, made complete and usable: what is missing or makes no sense gets its start value.
  function cleanSettings(raw) {
    const out = {};
    SETTINGS.forEach(d => putSetting(out, d.key, settingValue(d, getSetting(raw, d.key)).value));
    if (out.shape === "rectangle") out.R = Math.max(out.width, out.height) / 2;      // like a square: half the (longer) side
    if (out.unit === "rectangle" || out.unit === "capsule") out.r0 = Math.max(out.unitWidth, out.unitHeight) / 2;      // the same for units that bring their own size
    if (out.unit === "custom" && out.unitCorners.length > 2) out.r0 = out.unitCorners.reduce((m, p) => Math.max(m, Math.hypot(p[0], p[1])), 0) || out.r0;
    return out;
  }
  // What a screen has to ask about before a run: [{ key, label, message }]. An empty list means it can start.
  function checkSettings(raw) {
    const bareUnit = getSetting(raw, "unit") === "custom" && !(Array.isArray(getSetting(raw, "unitCorners")) && getSetting(raw, "unitCorners").length > 2);
    const over = unitOf(cleanSettings(raw)) && overlapLength(cleanSettings(raw)) > 0;
    const boxed = getSetting(raw, "bounded") !== false || getSetting(raw, "solveMode") !== "manual", drawn = getSetting(raw, "polygon"), bare = boxed && getSetting(raw, "shape") === "custom" && !(Array.isArray(drawn) && drawn.length > 2);
    return (bare ? [{ key: "polygon", label: "Drawn shape", message: "Nothing is drawn yet." }] : []).concat(bareUnit ? [{ key: "unitCorners", label: "Drawn unit", message: "The unit is not drawn yet." }] : [], over ? [{ key: "overlap.value", label: "Overlap", message: "Only circles can overlap." }] : [], SETTINGS.filter(d => (d.ask || (d.kind === "formula" && getSetting(raw, d.key) !== undefined)) && settingMatters(d, raw) && !settingValue(d, getSetting(raw, d.key)).ok)
      .map(d => ({ key: d.key, label: settingLabel(d, raw), message: settingLabel(d, raw) + (d.kind === "formula" ? " is empty." : d.min ? " must be " + d.min + " or more." : " must be more than " + d.above + ".") })));
  }
  // Corners of a container, or null for a circle or an unfinished drawing. sides: { width, height } of a rectangle; R scales them.
  function shapeVertices(shape, R, polygon, sides) {
    if (shape === "rectangle") {
      if (!sides || !(sides.width > 0) || !(sides.height > 0)) return null;
      const k = R / Math.max(sides.width, sides.height), w = sides.width * k, h = sides.height * k;
      return [[-w, -h], [w, -h], [w, h], [-w, h]];
    }
    if (shape === "custom") return polygon && polygon.length >= 3 ? polygon : null;
    if (shape === "square") return [[-R, -R], [R, -R], [R, R], [-R, R]];
    if (shape === "hexagon") return Array.from({ length: 6 }, (_, k) => [R * Math.cos(k * 2 * Math.PI / 6), R * Math.sin(k * 2 * Math.PI / 6)]);
    return null;
  }
  function overlapLength(s) {                           // > 0 may overlap, < 0 must keep a gap
    const o = s.overlap, r0 = s.r0;
    return o.mode === "none" ? 0 : o.mode === "ratio" ? Math.max(-2, Math.min(1, o.value)) * r0 : Math.max(-2 * r0, Math.min(r0, o.value));
  }
  // What is placed when it is not a circle: { shape, params } for the geometry "flat_shapes" (contract 26), or null for a circle.
  const SIDES = { triangle: 3, pentagon: 5, hexagon: 6, octagon: 8 };
  function unitOf(settings) {
    const s = settings, r = s.r0, w = s.unitWidth, h = s.unitHeight, round = (most) => { const v = Math.min(s.unitRound || 0, most); return v > 0 ? { round: v } : {}; };
    if (s.unit === "square") return { shape: "box", params: Object.assign({ w: 2 * r, h: 2 * r }, round(r)) };
    if (s.unit === "rectangle") return { shape: "box", params: Object.assign({ w, h }, round(Math.min(w, h) / 2)) };
    if (s.unit === "capsule") return { shape: "box", params: { w, h, round: Math.min(w, h) / 2 } };
    if (s.unit === "custom") return Array.isArray(s.unitCorners) && s.unitCorners.length > 2 ? { shape: "drawn", params: { corners: s.unitCorners.map(p => [p[0], p[1]]) } } : null;
    return ownKey(SIDES, s.unit) ? { shape: "ngon", params: { n: SIDES[s.unit], r } } : null;
  }
  // The same settings with units of another size: r is half the longer side, or from the middle to the farthest corner.
  function withUnitSize(settings, r) {
    const s = Object.assign({}, settings), k = r / s.r0, sized = (v) => +(v * k).toPrecision(12); s.r0 = r; if (s.unitRound) s.unitRound = sized(s.unitRound);
    if (s.unit === "rectangle" || s.unit === "capsule") { s.unitWidth = sized(s.unitWidth); s.unitHeight = sized(s.unitHeight); }
    if (s.unit === "custom") s.unitCorners = s.unitCorners.map(p => p.map(sized));
    return s;
  }
  // Units in words: "hexagons with sides of 16".
  function unitWords(unit, length, shown) {
    const p = unit.params, say = (v) => lengthText(v, length, shown), names = { 3: "triangles", 5: "pentagons", 6: "hexagons", 8: "octagons" };
    if (unit.shape === "disk") return "circles of radius " + say(p.r);
    if (unit.shape === "ngon") return (names[p.n] || "shapes with " + p.n + " sides") + (names[p.n] ? " with sides of " : ", each ") + say(2 * p.r * Math.sin(Math.PI / p.n));
    if (unit.shape === "box") { const least = Math.min(p.w, p.h), full = p.round >= least / 2 - 1e-9 * least; return full && p.w !== p.h ? "capsules of " + say(p.w) + " by " + say(p.h) : (p.w === p.h ? "squares with sides of " + say(p.w) : "rectangles of " + say(p.w) + " by " + say(p.h)) + (p.round ? ", corners rounded by " + say(p.round) : ""); }
    if (unit.shape === "drawn") return "drawn units of " + [0, 1].map(k => say(Math.max(...p.corners.map(q => q[k])) - Math.min(...p.corners.map(q => q[k])))).join(" by ");
    return "units";
  }
  // The settings that a unit shape comes from: what `unitOf` gives, the other way round. null for one that settings cannot say.
  function unitSettings(spec, r0) {
    const p = spec && spec.params, turn = { turn: spec && ["free", "same", "outward"].includes(spec.how) ? spec.how : "free", turnBy: spec && isNum(spec.by) ? +(spec.by * 180 / Math.PI).toFixed(9) : 0 }; if (!isPlain(p)) return null;
    if (spec.shape === "ngon") { const kind = Object.keys(SIDES).find(k => SIDES[k] === p.n); return kind ? Object.assign({ unit: kind, r0: p.r }, turn) : null; }
    if (spec.shape === "box") { const full = isNum(p.round) && p.round >= Math.min(p.w, p.h) / 2 * (1 - 1e-9); return Object.assign(p.w === p.h ? { unit: "square", r0: p.w / 2, unitRound: p.round || 0 } : { unit: full ? "capsule" : "rectangle", unitWidth: p.w, unitHeight: p.h, unitRound: full ? 0 : p.round || 0 }, turn); }
    if (spec.shape === "drawn" && Array.isArray(p.corners)) return Object.assign({ unit: "custom", unitCorners: p.corners.map(q => [q[0], q[1]]), r0 }, turn);
    return null;
  }
  // A unit as a picture needs it: { x, y, r }, and for a shape that is no circle also form: { corners, round }, around x, y and
  // already turned. r reaches its outermost point. null for what is not flat, or makes no sense.
  function flatUnit(u, geometryId) {
    if (!u || !Array.isArray(u.coords) || u.coords.length !== 2 || !u.coords.every(isNum) || !isPlain(u.params)) return null;
    const [x, y] = u.coords; if (u.shape === "disk") return isNum(u.params.r) && u.params.r > 0 ? { x, y, r: u.params.r } : null;
    const g = geometryId && geometries.has(geometryId) ? getGeometry(geometryId) : null; if (!g || typeof g.outline !== "function" || g.validateUnit(u).length) return null;
    const o = g.outline(u), corners = o.corners.map(p => [p[0] - x, p[1] - y]); return { x, y, r: corners.reduce((m, p) => Math.max(m, Math.hypot(p[0], p[1])), 0) + o.round, form: { corners, round: o.round } };
  }
  // The container these settings ask for, or null.
  function containerOf(settings) {
    const s = cleanSettings(settings), container = s.bounded ? containerFor(s.shape, s.R, shapeVertices(s.shape, s.R, s.polygon, s)) : null;
    if (container && s.margin) container.inset = s.margin;
    if (container && s.zones.length) container.holes = holesFrom(s.zones, s.margin);      // the margin counts around them too
    return container;
  }
  // The request for `runPipeline` (or `run`) that these settings ask for.
  function requestFrom(settings) {
    const s = cleanSettings(settings), r0 = s.r0, over = overlapLength(s), container = containerOf(s);
    const config = { tolerance: -over, fillerTolerance: -(over * 0.15), targetN: s.targetN, maxSteps: s.maxSteps, validateSettle: false, totalAttempts: s.attempts, jitter: s.jitter,
      legacy: Object.assign({ R: s.R, r0, mode: s.mode, bounded: s.bounded, topSeedCheck: s.topSeedCheck, stepDown: s.stepDown, rExpr: s.rExpr, tExpr: s.tExpr, rStep: Math.max(0.5 * fineness(r0), 2 * r0 - over), offset: 0, breach: 1.45,
        settlePlugins: s.forces || true }, s.fillEach ? { fillAfter: "each" } : {}) };
    const both = s.rowsToo && s.mode !== "rows" && s.solveMode !== "manual" && container ? { } : null, rows = s.mode === "rows" ? config.legacy : both;      // where the settings of rows go, if there are any
    if (rows) rows.rowsWant = s.solveMode === "fill" ? null : s.targetN;      // how many the rows have to hold; null for as many as they can
    if (both) config.legacy.rowsToo = both;
    if (both && container.kind === "disk" && s.unit === "circle") both.rowsClose = true;      // and as close together as a few circles get, since 0.8.12.0
    if (s.fullGap && over < 0) { config.fillerTolerance = -over; config.legacy.fullGap = true; }      // only for a gap, and only when asked
    if (s.length === "mm") config.length = "mm";                    // only when it is so: a run in plain numbers stays the run it was
    if (s.mode === "rows" && s.solveMode === "fit") config.fitTolerance = 0.002;                     // rows are quick, so the search can be finer
    if (s.offset) { config.offsetStart = s.offset; if (s.solveMode === "fit") config.offset = s.offset; }
    const unit = unitOf(s); if (!unit) return { solverMode: s.solveMode, stack: "legacy", container, config, stageParams: s.params };
    // Units of another shape: the same run, with the geometry that knows them and the stages that place them.
    const g = getGeometry("flat_shapes"), gap = Math.max(0, -over), one = g.canonicalize({ id: null, coords: [0, 0], orientation: null, shape: unit.shape, params: unit.params });
    config.tolerance = zeroFix(gap); if (config.fillerTolerance < 0) config.fillerTolerance = 0;      // these units never overlap
    config.unitDefaults = { shape: one.shape, params: one.params };
    Object.assign(config.legacy, { rStep: 2 * Math.sqrt(g.measure(one) / Math.PI) + gap,             // a circle of the same area would be this wide
      stages: { seed: "shape_seed", propose: "shape_propose", snap: "shape_snap", fill: "shape_fill" }, unit: { shape: one.shape, params: one.params, how: s.turn, by: zeroFix(s.turnBy * Math.PI / 180) } });
    if (rows) { rows.rowsMore = true; rows.rowsGrid = true; }                                            // and more units where the pattern leaves room; a plain grid is tried too, since 0.7.24.0
    if (one.shape === "drawn") config.legacy.patternBy = 2;                                              // patterns are searched from corner to corner too, since 0.7.21.1
    if (rows) rows.pattern = g.pattern(one.shape, one.params, gap, s.turn === "same");      // saved with the run, so nobody has to find it again
    return { solverMode: s.solveMode, geometry: "flat_shapes", stack: "legacy", container, config, stageParams: s.params };
  }

  // Does this setting matter with these ones? A screen may hide it when it does not.
  function settingMatters(d, raw) {
    if ((d.unusedIn || []).includes(getSetting(raw, "solveMode"))) return false;
    const v = d.when ? getSetting(raw, d.when.key) : undefined;
    if (d.when && d.when.in) return d.when.in.includes(v);
    if (d.when && d.when.notIn) return !d.when.notIn.includes(v);
    if (d.when && d.when.key === "unit" && v === undefined) return false;                          // settings from before there were other shapes
    return !d.when || (Object.prototype.hasOwnProperty.call(d.when, "is") ? v === d.when.is : v !== d.when.not);
  }
  // What a setting is called with these ones: the size of a unit is a radius only for a circle.
  function settingLabel(d, raw) {
    if (d.key !== "r0") return d.label; const u = getSetting(raw, "unit");
    return u === "square" ? "Half its side" : ["rectangle", "capsule"].includes(u) ? "Half its longer side" : u && u !== "circle" ? "Middle to corner" : d.label;
  }
  // Settings in words, so every screen says them the same way. leave: keys that are not part of the question.
  const short = (v) => String(+(+v).toPrecision(6)), formulaOf = (s) => FORMULAS.find(f => f.r === s.rExpr && f.t === s.tExpr), choiceOf = (key, v) => { const d = SETTINGS.find(x => x.key === key), c = d.choices.find(x => x.value === v); return c ? c.label : String(v); };
  // shown: the unit to say lengths in, for settings that are real sizes.
  function describeContainer(s, R, shown) {
    const name = choiceOf("shape", s.shape).toLowerCase(), say = (v) => lengthText(v, s.length, shown);
    if (s.shape === "rectangle") {
      if (!(s.width > 0) || !(s.height > 0)) return name;
      const k = R === undefined ? 1 : 2 * R / Math.max(s.width, s.height);
      return name + (R === undefined && s.solveMode === "fit" ? " in the proportion " + short(s.width) + " to " + short(s.height) : " of " + say(s.width * k) + " by " + say(s.height * k));
    }
    // A drawn shape is as large as its corners reach from left to right and from bottom to top.
    const v = s.shape === "custom" && s.R > 0 && (s.span || Array.isArray(s.polygon) && s.polygon.length > 2 && [0, 1].map(k => Math.max(...s.polygon.map(p => p[k])) - Math.min(...s.polygon.map(p => p[k]))));
    if (v && R !== undefined) return name + " of " + v.map(x => say(x * R / s.R)).join(" by ");
    return R === undefined ? name : name + (s.shape === "square" ? " with sides of " + say(2 * R) : s.shape === "hexagon" ? " with sides of " + say(R) : (s.shape === "custom" ? " of size " : " of radius ") + say(R));
  }
  function describeOverlap(s, shown) { const o = s.overlap; return o.mode === "none" || !o.value ? "none" : (o.value < 0 ? "gap " : "overlap ") + (o.mode === "ratio" ? short(Math.abs(o.value)) + " of the unit radius" : lengthText(Math.abs(o.value), s.length, shown)); }
  const zonesText = (zones) => zones.length ? zones.length + (zones.length === 1 ? " area" : " areas") + " kept free" : "none";
  const formulaName = (f) => f.label.replace(/ \(.*/, "");
  function describeSettings(settings, leave, shown) {
    const s = cleanSettings(settings), skip = leave || [], bits = [], f = formulaOf(s), over = describeOverlap(s, shown);
    if (s.solveMode !== "fill" && !skip.includes("targetN")) bits.push(short(s.targetN) + (s.targetN === 1 ? " unit" : " units"));
    const unit = unitOf(s);
    if (unit) { if (!skip.includes("r0") || !skip.includes("unit")) bits.push((skip.includes("r0") ? unitWords(unit, s.length, shown).replace(/ (of|with|each) .*$/, "") : unitWords(unit, s.length, shown)) + (s.turn === "outward" ? ", facing outward" : "") + (s.turnBy && s.turn !== "free" ? ", turned by " + short(s.turnBy) + "\u00b0" : "")); }
    else if (s.unit === "custom") bits.push("units that are not drawn yet");
    else if (!skip.includes("r0")) bits.push("unit radius " + lengthText(s.r0, s.length, shown));
    bits.push(!s.bounded && s.solveMode === "manual" ? "no container" : describeContainer(s, s.solveMode === "fit" || skip.includes("R") ? undefined : s.R, shown));
    if (s.zones.length && (s.bounded || s.solveMode !== "manual")) bits.push(zonesText(s.zones));
    if (s.margin && (s.bounded || s.solveMode !== "manual")) bits.push("edge margin " + lengthText(s.margin, s.length, shown));
    if (over !== "none") bits.push(over);
    bits.push(s.mode === "rows" ? "in rows" : (f ? formulaName(f) : "own formula") + (s.rowsToo && s.solveMode !== "manual" ? " or rows" : ""));
    return bits.join(", ");
  }
  // The winner's positions as a table for a spreadsheet: full precision, x to the right and y up from the middle of the container.
  // shown: "mm", "cm" or "in" for a run in real sizes; the names of the columns say which.
  function positionsTable(bp, shown) {
    const problem = validateBlueprint(bp); if (problem) throw new KernelError("BAD_BLUEPRINT", problem.reason);
    const meta = new Map(bp.unitMeta.map(m => [m.id, m])), dim = bp.finalUnits.length ? bp.finalUnits[0].coords.length : 2, flat = dim === 2, u_ = unitFor(bp.config.length, shown), per = u_ ? u_.per : 1, tag = u_ ? "_" + u_.label : "", cell = (v) => isNum(v) ? String(v) : "", len = (v) => cell(v / per);
    const shapes = bp.finalUnits.some(u => !isNum(u.params.r) || u.shape !== "disk" && u.shape !== "sphere"), turned = (u) => cell(zeroFix(+((((Array.isArray(u.orientation) && isNum(u.orientation[0]) ? u.orientation[0] : 0) * 180 / Math.PI) % 360 + 360) % 360).toFixed(9)) % 360), far = (u) => { const f = flat ? flatUnit(u, bp.geometry.id) : null; return f ? f.r : u.params.r; };      // a shape also has a way it stands; its radius reaches the farthest corner
    const lines = [["unit", "kind", "n"].concat(flat ? ["x" + tag, "y" + tag] : bp.finalUnits.length ? bp.finalUnits[0].coords.map((_, i) => "x" + (i + 1) + tag) : [], ["radius" + tag], flat ? ["distance_from_middle" + tag, "angle_degrees"] : [], shapes ? ["shape", "turned_degrees"] : []).join(",")];
    bp.finalUnits.forEach((u, i) => {
      const m = meta.get(u.id) || {}, small = m.role === "filler", [x, y] = u.coords;
      lines.push([String(i + 1), small ? "small filler" : "full size", small ? "" : cell(m.n)].concat(u.coords.map(len), [len(far(u))], flat ? [len(Math.hypot(x, y)), cell((Math.atan2(y, x) * 180 / Math.PI + 360) % 360)] : [], shapes ? [String(u.shape), turned(u)] : []).join(","));
    });
    return lines.join("\r\n") + "\r\n";
  }
  // The formula of a run in plain text, with what its names stand for, so someone can use it elsewhere.
  function formulaText(bp) {
    const problem = validateBlueprint(bp); if (problem) throw new KernelError("BAD_BLUEPRINT", problem.reason);
    const kind = isPlain(bp.config.legacy) && isPlain(bp.config.legacy.unit) ? bp.config.legacy.unit : null, of = kind ? "The units are " + unitWords(kind, bp.config.length) + "." : "";
    if (kind && rowsText(bp)) { const p = bp.config.legacy.pattern || isPlain(bp.config.legacy.rowsToo) && bp.config.legacy.rowsToo.pattern, at = (v) => "(" + v.map(x => lengthText(x, bp.config.length)).join(", ") + ")"; return ["A layout from PlayCED, without a formula", "", of, rowsText(bp) + "." + (isPlain(p) ? " It repeats every " + at(p.a) + " and every " + at(p.b) + " (x, y), before it was turned to fit." : ""), "", "Written by PlayCED " + bp.stamp.engineVersion + ", " + bp.stamp.createdAt.slice(0, 10), "https://github.com/Zeflrur/PlayCED", ""].join("\r\n"); }
    if (rowsText(bp)) return ["A layout from PlayCED, without a formula", "", rowsText(bp) + ". Two units in a row are " + lengthText(2 * bp.config.unitDefaults.params.r + bp.config.tolerance, bp.config.length) + " apart, from middle to middle.", "", "Written by PlayCED " + bp.stamp.engineVersion + ", " + bp.stamp.createdAt.slice(0, 10), "https://github.com/Zeflrur/PlayCED", ""].join("\r\n");
    const term = (name) => String((bp.seedExpression.terms.find(t => t.name === name) || {}).source || ""), r = term("r"), t = term("theta"), l = isPlain(bp.config.legacy) ? bp.config.legacy : {}, sum = summarizeRun(bp), known = FORMULAS.find(f => f.r === r && f.t === t), size = sum && sum.container && sum.container.final.size;
    const say = (v) => lengthText(v, bp.config.length), units = (n, one) => n + " " + one + (n === 1 ? "" : "s"), names = [["n", "the number of the step: 0, 1, 2 and so on"], ["r_step", isNum(l.rStep) ? say(l.rStep) + ", " + (kind ? "how wide a circle as large as a unit would be" : "the distance between two touching units") : ""], ["r0", isNum(l.r0) ? say(l.r0) + (kind ? ", from the middle of a unit to its " + (kind.shape === "box" ? "farther side" : "farthest corner") : ", the unit radius") : ""],
      ["R", isNum(size) || isNum(l.R) ? say(isNum(size) ? size : l.R) + ", the size of the container" : ""], ["offset", sum && isNum(sum.offset) ? short(sum.offset) + " in the attempt that won" : ""], ["tau", "6.28319, a full turn"], ["phi", "1.61803, the golden ratio"], ["pi", "3.14159, half a turn"]];
    return ["A formula from PlayCED" + (known ? ": " + formulaName(known) : ""), "", "r(n) = " + r, "theta(n) = " + t, ""].concat(of ? [of, ""] : [], [
      "r is the distance from the middle, theta the angle. In them:"], names.filter(([name, say]) => say && new RegExp("(^|[^A-Za-z0-9_])(" + name + (/^(tau|phi|pi)$/.test(name) ? "|" + name.toUpperCase() : "") + ")($|[^A-Za-z0-9_])").test(r + " " + t)).map(([name, say]) => "  " + name + ": " + say),
      sum ? ["", "What it gave: " + units(sum.units.placed, "unit") + (sum.units.fillers ? " and " + units(sum.units.fillers, "small filler") : "") + (size ? ", in a " + describeContainer(containerWords(sum), size) : "") + (sum.material.share === null ? "" : ", " + (sum.material.share * 100).toFixed(2) + "% covered") + ".",
        "The app also snaps units together, fills gaps and settles them, so the formula alone gives a looser picture."] : [], ["", "Written by PlayCED " + bp.stamp.engineVersion + ", " + bp.stamp.createdAt.slice(0, 10), "https://github.com/Zeflrur/PlayCED", ""]).join("\r\n");
  }
  // The part of a summary that describeContainer needs.
  const containerWords = (sum) => { const c = sum.container, shape = c.shape === "disk" ? "circle" : c.sides ? "rectangle" : ["square", "hexagon"].includes(c.shape) ? c.shape : "custom"; return Object.assign({ shape, length: sum.length }, c.sides, c.span ? { span: c.span, R: c.final.size } : {}); };
  // What differs between two sets of settings, in words: [{ key, label, from, to }]. What neither of them uses is left out.
  function changedSettings(before, after, shown) {
    const a = cleanSettings(before), b = cleanSettings(after), out = [], fa = formulaOf(a), fb = formulaOf(b);
    const say = (d, s) => { const v = getSetting(s, d.key); if (d.kind === "switch") return v ? "yes" : "no"; if (d.kind === "choice") return choiceOf(d.key, v); if (d.kind === "number" || d.kind === "whole") return settingIsLength(d, s) ? lengthText(v, s.length, shown) : short(v); return d.kind === "formula" ? String(v) : d.kind === "zones" ? zonesText(v) : ""; };
    for (const d of SETTINGS) {
      if (d.kind === "map" || !settingMatters(d, a) && !settingMatters(d, b) || canonicalJson(getSetting(a, d.key)) === canonicalJson(getSetting(b, d.key))) continue;
      if (d.key === "polygon" && a.shape !== "custom" && b.shape !== "custom") continue;
      if (d.kind === "formula" && fa && fb) { if (!out.some(x => x.key === "formula")) out.push({ key: "formula", label: "Formula", from: formulaName(fa), to: formulaName(fb) }); continue; }
      if (/^overlap\./.test(d.key)) { const x = describeOverlap(a, shown), y = describeOverlap(b, shown); if (x !== y && !out.some(o => o.key === "overlap")) out.push({ key: "overlap", label: "Overlap or gap", from: x, to: y }); continue; }
      out.push({ key: d.key, label: settingLabel(d, b), from: say(d, a), to: say(d, b) + (d.kind === "zones" && a.zones.length === b.zones.length ? ", but others" : "") });
    }
    const pa = a.params, pb = b.params, text = (v) => v === undefined ? "" : typeof v === "boolean" ? (v ? "yes" : "no") : isNum(v) ? short(v) : typeof v === "string" ? v : canonicalJson(v);
    for (const id of new Set(Object.keys(pa).concat(Object.keys(pb)))) for (const k of new Set(Object.keys(pa[id] || {}).concat(Object.keys(pb[id] || {})))) {
      const x = (pa[id] || {})[k], y = (pb[id] || {})[k];
      if (canonicalJson(x === undefined ? null : x) !== canonicalJson(y === undefined ? null : y)) out.push({ key: "params." + id + "." + k, label: k, from: text(x), to: text(y) });
    }
    return out;
  }
  // Finds a unit size that holds every unit in every planned attempt. Smaller does not always fit better with these formulas,
  // so it walks down from the largest size the area allows until one fits, then looks for a larger one above it. The answer
  // fits with this formula and overlap; it is not a proven largest one. Yields { trying, best } before every attempt, so a
  // screen can show it and stop; the last value is { best }, 0 when no size was found.
  function* unitSizeSteps(settings) {
    const s = cleanSettings(settings), n = s.targetN;
    const unit = unitOf(s), geo = unit ? "flat_shapes" : "default_circle_geometry", big = unit ? getGeometry(geo).measure({ coords: [0, 0], orientation: null, shape: unit.shape, params: unit.params }) / (s.r0 * s.r0) : Math.PI;      // the area of a unit of size 1
    const requestAt = (r) => requestFrom(Object.assign({}, withUnitSize(s, r), { solveMode: "manual", bounded: true, maxSteps: Math.min(s.maxSteps, 4 * n + 50), stepDown: false, forces: [] }));
    const cut = (r) => Math.floor(r * grain) / grain;     // test the size that will be used, not one that is rounded afterwards
    const c = requestAt(1).container, top = Math.sqrt(getGeometry("default_circle_geometry").containers[c.kind].freeMeasure(c) / (n * big));
    if (!(top > 0)) return { best: 0 };                   // the areas kept free leave no room at all
    const grain = Math.pow(10, Math.max(3, 2 - Math.floor(Math.log10(top))));      // three decimals, or three digits for tiny ones
    let best = 0;
    function* fits(r) {
      const req = requestAt(r);
      for (let k = 0; k < s.attempts; k++) {
        yield { trying: r, best };
        if (runAttemptSync({ solverMode: "manual", geometry: req.geometry, stack: "legacy", config: req.config }, { label: "size " + r, container: req.container, countLimit: n, overrides: { index: k + 1, offset: s.offset + k * s.jitter } }, k + 1).count < n) return false;
      }
      return true;
    }
    for (let i = 0; i < 120 && !best; i++) { const r = cut(top * Math.pow(0.97, i)); if (r > 0 && (yield* fits(r))) best = r; }
    let hi = top;
    for (let i = 0; i < 10 && best; i++) { const r = cut((best + hi) / 2); if (r <= best) break; if (yield* fits(r)) best = r; else hi = r; }
    return { best };
  }

  // ------------------------------------------------------------------------------------------
  // Public surface. The engine switch lets the page use this kernel for sweeps ("v2") or the 0.3.1 code ("v1").
  // ------------------------------------------------------------------------------------------
  let engine = "v2";
  const kernelApi = {
    apiVersion: KERNEL_API, limits: DEFAULT_LIMITS,
    getEngine: () => engine, setEngine: (v) => { engine = (v === "v2") ? "v2" : "v1"; return engine; },
    registerGeometry, getGeometry, listGeometries: () => [...geometries.keys()],
    registerStage, unregisterStage, listStages, registerSolverMode, getSolverMode,
    runPipeline, createAttemptRunner, attemptConfig, attemptSpec: fillSpec, runAttemptSync, InlineExecutor, verifyAttemptResult, validateBatchJob,
    pack, unpack, packLayout,
    validatePatch, validateVerdict, validateProgress, validateAttemptSpec,
    Overlay, RunState, GridIndex, computeEta, hash64, canonicalJson, sha256, hashCanonical, makeRng,
    computeManifestHash, computeBuildIdentity, getBuildIdentity, analyzeEffectiveFit, registerConstraintTerm, unregisterConstraintTerm, evaluateEnergy, compileQUBO, decodeQUBO, scoreQuboSamples, foldEventLog, checkLayout, summarizeRun, verifyBlueprint, verifyBlueprintSteps, validateBlueprint, exportBlueprint, trimBlueprint, attemptTable, attemptRecord, closestPair, importBlueprint, diffBlueprints, buildBlueprint, getLastBlueprint: () => lastBlueprint, setLastBlueprint: (bp) => { lastBlueprint = bp || null; }, clearLastBlueprint: () => { lastBlueprint = null; }, run,
    makeDefaultCircleGeometry, makeDefaultNdSphereGeometry, containerFor, legacyUnitToUnit, evalFormula, FORMULA_PARAMS, parseExpr, compileExpr, explainExpr, EXPR_FUNCS: Object.keys(EXPR_FUNCS), legacyStack,
    FORMULAS, SETTINGS, getSetting, putSetting, settingValue, cleanSettings, checkSettings, settingMatters, settingLabel, LENGTH_UNITS, lengthText, areaText, settingIsLength, fineness, rowArrangement, layoutTolerance, rectangleOf, rowsText, containerWords, describeSettings, describeContainer, unitOf, unitSettings, withUnitSize, unitWords, flatUnit, containerOf, zonesOf, zonesText, changedSettings, positionsTable, formulaText, requestFrom, unitSizeSteps, shapeVertices, overlapLength,
    KernelError, KernelHalt,
  };
  return kernelApi;
})();
window.FDIP.registerGeometry = window.FDIP.kernel.registerGeometry;
window.FDIP.registerStage = window.FDIP.kernel.registerStage;
window.FDIP.registerSolverMode = window.FDIP.kernel.registerSolverMode;
window.FDIP.runPipeline = window.FDIP.kernel.runPipeline;
window.FDIP.registerConstraintTerm = window.FDIP.kernel.registerConstraintTerm;
window.FDIP.blueprint = Object.assign(window.FDIP.blueprint || {}, {
  get: () => window.FDIP.kernel.getLastBlueprint(),
  canonicalize: window.FDIP.kernel.canonicalJson,
  hash: window.FDIP.kernel.hashCanonical,
  analyzeFit: function (bp) { return window.FDIP.kernel.analyzeEffectiveFit(bp || window.FDIP.kernel.getLastBlueprint()); },
  verify: function (bp, opts) { return window.FDIP.kernel.verifyBlueprint(bp || window.FDIP.kernel.getLastBlueprint(), opts); },
  export: function (opts) { return window.FDIP.kernel.exportBlueprint(window.FDIP.kernel.getLastBlueprint(), opts); },
  import: function (text, opts) { return window.FDIP.kernel.importBlueprint(text, opts); },
  diff: function (a, b) { return window.FDIP.kernel.diffBlueprints(a, b || window.FDIP.kernel.getLastBlueprint()); },
  effectiveFit: function (bp) { return window.FDIP.kernel.analyzeEffectiveFit(bp || window.FDIP.kernel.getLastBlueprint()); },
  // log: an event log, or a Blueprint that holds one. seq: stop after this event.
  fold: function (log, seq) {
    const from = log || window.FDIP.kernel.getLastBlueprint();
    return window.FDIP.kernel.foldEventLog(from && from.kind === "fdip.blueprint" ? Object.assign({}, from.eventLog, { geometryId: from.geometry.id }) : from, seq);
  },
});
// ==== KERNEL v0.4 END ====
