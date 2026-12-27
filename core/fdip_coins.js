// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// The game "Make room" without a screen: coins of radius 1 that push each other, the smallest ring around them, and what a layout is worth.
// Pages carry the text between the two markers. It needs nothing else. Used by: faces/playground.html. Contract 47.
//
// How it presses: a ring around the coins gets a little smaller, the coins make way, and when they cannot any more it tries half as much.
// So it finds the best place near the one you laid out, never a quite different one. That part is yours.

// ==== COINS BEGIN ====
const PLAYCED_COINS = (() => {
  // --- The smallest circle around points: { x, y, r }. Two or three points hold it; the others are inside.
  function around(points) {
    const inside = (c, p) => Math.hypot(p.x - c.x, p.y - c.y) <= c.r * (1 + 1e-12) + 1e-12, two = (a, b) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, r: Math.hypot(a.x - b.x, a.y - b.y) / 2 });
    const three = (a, b, c) => { const bx = b.x - a.x, by = b.y - a.y, cx = c.x - a.x, cy = c.y - a.y, d = 2 * (bx * cy - by * cx); if (Math.abs(d) < 1e-14) return [two(a, b), two(a, c), two(b, c)].sort((p, q) => q.r - p.r)[0]; const p = bx * bx + by * by, q = cx * cx + cy * cy, x = (cy * p - by * q) / d, y = (bx * q - cx * p) / d; return { x: a.x + x, y: a.y + y, r: Math.hypot(x, y) }; };
    if (!points.length) return { x: 0, y: 0, r: 0 }; let c = { x: points[0].x, y: points[0].y, r: 0 };
    for (let i = 1; i < points.length; i++) if (!inside(c, points[i])) { c = { x: points[i].x, y: points[i].y, r: 0 }; for (let j = 0; j < i; j++) if (!inside(c, points[j])) { c = two(points[i], points[j]); for (let k = 0; k < j; k++) if (!inside(c, points[k])) c = three(points[i], points[j], points[k]); } } return c;
  }
  // What a layout is worth: how many times as wide as a coin the ring is. If two coins overlap by a hair, all are taken as that much smaller, so nobody gains by it.
  function worth(points) { let near = 2; for (let i = 0; i < points.length; i++) for (let j = 0; j < i; j++) near = Math.min(near, Math.hypot(points[i].x - points[j].x, points[i].y - points[j].y)); const ring = around(points), coin = near / 2; return { x: ring.x, y: ring.y, ring: ring.r + 1, coin, ratio: coin > 0 ? (ring.r + coin) / coin : Infinity }; }

  // Moves coins that overlap apart, and inside a ring around the middle if there is one. held stays where it is. Gives the overlap that is left.
  function apart(points, rounds, wall, held) {
    let left = 0; for (let t = 0; t < rounds; t++) {
      left = 0; for (let i = 0; i < points.length; i++) for (let j = 0; j < i; j++) {
        const a = points[i], b = points[j]; let dx = a.x - b.x, dy = a.y - b.y, d = Math.hypot(dx, dy); if (d >= 2) continue; if (d < 1e-9) { const w = i * 2.399963 + j; dx = Math.cos(w); dy = Math.sin(w); d = 1; left = 2; } else left = Math.max(left, 2 - d);
        const push = (2 - (d === 1 && left === 2 ? 0 : d)) / d, ka = i === held ? 0 : j === held ? 1 : 0.5; a.x += dx * push * ka; a.y += dy * push * ka; b.x -= dx * push * (1 - ka); b.y -= dy * push * (1 - ka); }
      if (wall) for (const p of points) { const d = Math.hypot(p.x, p.y), over = d + 1 - wall; if (over > 0) { left = Math.max(left, over); p.x -= p.x / d * over; p.y -= p.y / d * over; } } if (left < 1e-9) break;
    } return left;
  }
  // Presses the coins together. Each call of the function it gives does a little and tells whether it is finished.
  function presser(points) {
    let c = worth(points), at = points.map(p => ({ x: p.x - c.x, y: p.y - c.y })), wall = c.ring, less = 0.03; const put = () => at.forEach((p, i) => { points[i].x = p.x + c.x; points[i].y = p.y + c.y; });
    return () => { const next = wall * (1 - less), q = at.map(p => ({ x: p.x, y: p.y })); if (next > 1 - 1e-9 && apart(q, 400, next) < 2e-5) { at = q; wall = next; put(); } else less /= 2; return less < 1e-5; };
  }
  // Coins thrown on the table: loose, and the same for the same number.
  function thrown(n, seed) { let s = (Math.abs(Math.trunc(seed)) % 2147483646) + 1; const rnd = () => (s = s * 16807 % 2147483647) / 2147483647, wide = 1.9 * Math.sqrt(n) + 0.6, out = []; for (let i = 0; i < n; i++) { const a = 2 * Math.PI * rnd(), d = wide * Math.sqrt(rnd()); out.push({ x: d * Math.cos(a), y: d * Math.sin(a) }); } apart(out, 400); return out; }

  // Three stars: as good as the best layout anyone has published (within one part in a thousand), within 2 percent, within 6 percent.
  const STARS = [0.06, 0.02, 0.001], stars = (ratio, best) => STARS.filter(s => ratio <= best * (1 + s)).length;
  return { around, worth, apart, presser, thrown, stars, STARS };
})();
// ==== COINS END ====
