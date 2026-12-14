# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import unittest
from tests._kernel_test_util import has_node, run_node_script


@unittest.skipUnless(has_node(), "Node.js not installed")
class TestKernelGeometry(unittest.TestCase):
    def test_parity_400k_predicates_and_containers(self):
        js = r"""
const g = K.getGeometry("default_circle_geometry");
const rng = K.makeRng(1337, 1, 1, "parity_400k");

function legacyDistToSegment(px, py, ax, ay, bx, by) {
  const vx = bx - ax, vy = by - ay, wx = px - ax, wy = py - ay;
  const c1 = vx * wx + vy * wy;
  if (c1 <= 0) return Math.hypot(px - ax, py - ay);
  const c2 = vx * vx + vy * vy;
  if (c2 <= c1) return Math.hypot(px - bx, py - by);
  const b = c1 / c2;
  return Math.hypot(px - (ax + b * vx), py - (ay + b * vy));
}
function legacyContainsCircle(x, y, unitR, shape, R, verts) {
  if (shape === "circle") return Math.hypot(x, y) + unitR <= R + 1e-6;
  if (shape === "square") return Math.abs(x) <= (R - unitR) + 1e-6 && Math.abs(y) <= (R - unitR) + 1e-6;
  if (!verts || verts.length < 3) return Math.hypot(x, y) + unitR <= R;
  let inside = false;
  for (let i = 0, j = verts.length - 1; i < verts.length; j = i++) {
    const xi = verts[i][0], yi = verts[i][1], xj = verts[j][0], yj = verts[j][1];
    if (((yi > y) !== (yj > y)) && (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi)) inside = !inside;
  }
  if (!inside) return false;
  for (let i = 0; i < verts.length; i++) {
    const a = verts[i], b = verts[(i + 1) % verts.length];
    if (legacyDistToSegment(x, y, a[0], a[1], b[0], b[1]) < unitR - 1e-6) return false;
  }
  return true;
}
function legacyOverlaps(u, x, y, r, overlapUnits) {
  return Math.hypot(x - u.x, y - u.y) < (r + u.r) - overlapUnits - 1e-5;
}
function legacyContainerArea(shape, R, verts) {
  if (shape === "circle") return 0.5 * TAU * R * R;
  if (shape === "square") return 4 * R * R;
  if (!verts || verts.length < 3) return 0.5 * TAU * R * R;
  let s = 0;
  for (let i = 0; i < verts.length; i++) {
    const a = verts[i], b = verts[(i + 1) % verts.length];
    s += a[0] * b[1] - b[0] * a[1];
  }
  return Math.abs(s) * 0.5;
}
function legacyEnclosingRadius(units) {
  if (units.length === 0) return 0;
  let cx = 0, cy = 0;
  for (const u of units) { cx += u.x; cy += u.y; }
  cx /= units.length; cy /= units.length;
  let maxR = 0;
  for (const u of units) maxR = Math.max(maxR, Math.hypot(u.x - cx, u.y - cy) + u.r);
  return maxR;
}

const hexVerts = (R) => Array.from({ length: 6 }, (_, k) => [R * Math.cos(k * TAU / 6), R * Math.sin(k * TAU / 6)]);
const starVerts = (R) => Array.from({ length: 10 }, (_, k) => {
  const rad = (k % 2 === 0) ? R : R * 0.45;
  return [rad * Math.cos(k * TAU / 10), rad * Math.sin(k * TAU / 10)];
});

let overlapTrue = 0, overlapFalse = 0;
const stepUp = (x) => { const b = new Float64Array([x]), u = new BigUint64Array(b.buffer); u[0] += 1n; return b[0]; };
const stepDown = (x) => { const b = new Float64Array([x]), u = new BigUint64Array(b.buffer); u[0] -= 1n; return b[0]; };

for (let i = 0; i < 250000; i++) {
  const r1 = 1 + rng() * 40, r2 = 1 + rng() * 40;
  const ov = (rng() - 0.5) * 10, ang = rng() * TAU;
  const x1 = (rng() - 0.5) * 200, y1 = (rng() - 0.5) * 200;
  const thr = (r1 + r2) - ov - 1e-5;
  const m = i % 5;
  const dist = m === 0 ? thr : m === 1 ? stepUp(thr) : m === 2 ? stepDown(thr) : thr + (rng() - 0.5) * 0.02;
  const x2 = x1 + dist * Math.cos(ang), y2 = y1 + dist * Math.sin(ang);

  const legOver = legacyOverlaps({ x: x1, y: y1, r: r1 }, x2, y2, r2, ov);
  const kerSep = g.isSeparated(
    { id: 1, coords: [x1, y1], orientation: null, shape: "disk", params: { r: r1 } },
    { id: 2, coords: [x2, y2], orientation: null, shape: "disk", params: { r: r2 } },
    -ov
  );
  assert.strictEqual(!kerSep, legOver, `Pair mismatch at i=${i}`);
  if (legOver) overlapTrue++; else overlapFalse++;
}
assert(overlapTrue > 50000 && overlapFalse > 50000);

for (const bad of [NaN, Infinity, -Infinity]) {
  const leg = legacyOverlaps({ x: 0, y: 0, r: 10 }, bad, 0, 10, 0);
  const sep = g.isSeparated(
    { id: 1, coords: [0, 0], orientation: null, shape: "disk", params: { r: 10 } },
    { id: 2, coords: [bad, 0], orientation: null, shape: "disk", params: { r: 10 } },
    0
  );
  assert.strictEqual(!sep, leg);
}

const shapes = ["circle", "square", "hexagon", "custom"];
for (let i = 0; i < 150000; i++) {
  const R = 50 + rng() * 200, r = 1 + rng() * 35, shape = shapes[i % 4];
  const verts = shape === "hexagon" ? hexVerts(R) : shape === "custom" ? starVerts(R) : null;
  const x = (rng() - 0.5) * R * 2.4, y = (rng() - 0.5) * R * 2.4;
  const legIn = legacyContainsCircle(x, y, r, shape, R, verts);
  const cont = K.containerFor(shape, R, verts);
  const kerIn = g.isContained({ id: 1, coords: [x, y], orientation: null, shape: "disk", params: { r } }, cont);
  assert.strictEqual(kerIn, legIn, `Container mismatch for ${shape} at i=${i}`);
  if (i % 100 === 0) assert.strictEqual(g.containers[cont.kind].freeMeasure(cont), legacyContainerArea(shape, R, verts));
}

for (let t = 0; t < 200; t++) {
  const n = 1 + (t % 30), legUnits = [], kerUnits = [];
  for (let j = 0; j < n; j++) {
    const x = (rng() - 0.5) * 300, y = (rng() - 0.5) * 300, r = 2 + rng() * 20;
    legUnits.push({ x, y, r });
    kerUnits.push({ id: j, coords: [x, y], orientation: null, shape: "disk", params: { r } });
  }
  assert.strictEqual(g.legacyEnclosingRadius(kerUnits), legacyEnclosingRadius(legUnits));
}
"""
        run_node_script(js)
