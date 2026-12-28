// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
'use strict';

const TAU = 2 * Math.PI;
const ANGLE_EPS = 1e-12;
// Operation counts for the exact tier. Warn first, refuse later; both can be set by the caller.
const WARN_OPERATIONS = 180000000;
const MAX_OPERATIONS = 1800000000;

function validateUnits(units) {
  if (!Array.isArray(units)) throw new TypeError('units must be an array');
  return units.map((u, i) => {
    const x = u && u.coords ? u.coords[0] : undefined;      // as it is: Number(null) would be a 0 that nobody wrote
    const y = u && u.coords ? u.coords[1] : undefined;
    const r = u && u.params ? u.params.r : undefined;
    if (![x, y, r].every(Number.isFinite) || r < 0) throw new TypeError('BAD_UNIT_' + i);
    return { x, y, r };
  });
}
function pointOf(p) {
  if (!Array.isArray(p) || p.length !== 2 || !p.every(Number.isFinite)) throw new TypeError('point must be [x,y]');
  return p;
}
function mergeIntervals(intervals) {
  if (!intervals.length) return [];
  intervals.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const out = [[intervals[0][0], intervals[0][1]]];
  for (let i = 1; i < intervals.length; i++) {
    const last = out[out.length - 1], cur = intervals[i];
    if (cur[0] <= last[1] + ANGLE_EPS) last[1] = Math.max(last[1], cur[1]);
    else out.push([cur[0], cur[1]]);
  }
  return out;
}
function blockedIntervalsFromPoint(units, p) {
  const [px, py] = pointOf(p), blocked = [];
  for (const u of validateUnits(units)) {
    const dx = u.x - px, dy = u.y - py, d = Math.hypot(dx, dy);
    if (u.r === 0) continue;
    const eps = 1e-9 * u.r;
    if (d < u.r - eps) throw new RangeError('SOURCE_INSIDE_UNIT');
    const h = Math.abs(d - u.r) <= eps ? Math.PI / 2 : Math.asin(Math.min(1, u.r / d));
    const c = Math.atan2(dy, dx);
    let start = c - h, end = c + h;
    while (start < 0) { start += TAU; end += TAU; }
    while (start >= TAU) { start -= TAU; end -= TAU; }
    if (end <= TAU) blocked.push([start, end]);
    else { blocked.push([start, TAU], [0, end - TAU]); }
  }
  return mergeIntervals(blocked);
}
function openIntervalsFromPoint(units, p) {
  const blocked = blockedIntervalsFromPoint(units, p), open = [];
  let cursor = 0;
  for (const [a, b] of blocked) {
    if (a > cursor + ANGLE_EPS) open.push([cursor, a]);
    cursor = Math.max(cursor, b);
  }
  if (cursor < TAU - ANGLE_EPS) open.push([cursor, TAU]);
  return open;
}
function openFractionFromPoint(units, p) {
  return openIntervalsFromPoint(units, p).reduce((s, v) => s + v[1] - v[0], 0) / TAU;
}
function trackIntervalsValidated(n, theta, R) {
  const s = Math.sin(theta), c = Math.cos(theta), spans = [];
  for (const u of n) {
    const p = u.y * c - u.x * s;
    const a = Math.max(-R, p - u.r), b = Math.min(R, p + u.r);
    if (b > a) spans.push([a, b]);
  }
  spans.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  let covered = 0, widestGap = 0, end = -R;
  for (const span of spans) {
    if (span[0] > end) { widestGap = Math.max(widestGap, span[0] - end); covered += span[1] - span[0]; end = span[1]; }
    else if (span[1] > end) { covered += span[1] - end; end = span[1]; }
  }
  widestGap = Math.max(widestGap, R - end);
  return { T: Math.max(0, Math.min(1, 1 - covered / (2 * R))), widestGap };
}
function trackIntervals(units, theta, R) { return trackIntervalsValidated(validateUnits(units), theta, R); }
function trackTransmission(units, theta, R) {
  if (!Number.isFinite(theta) || !Number.isFinite(R) || R <= 0) throw new RangeError('BAD_TRACK_ARGUMENT');
  return trackIntervals(units, theta, R);
}
function sweepTracks(units, R, nAngles) {
  if (!Number.isInteger(nAngles) || nAngles < 1) throw new RangeError('BAD_ANGLE_COUNT');
  if (!Number.isFinite(R) || R <= 0) throw new RangeError('BAD_RADIUS');
  const valid = validateUnits(units), angles = [], results = []; let sum = 0, worst = -Infinity, best = Infinity;
  for (let i = 0; i < nAngles; i++) {
    const theta = Math.PI * i / nAngles, v = trackIntervalsValidated(valid, theta, R);
    angles.push(theta * 180 / Math.PI); results.push(v); sum += v.T;
    if (v.T > worst) { worst = v.T; var worstI = i; }
    if (v.T < best) { best = v.T; var bestI = i; }
  }
  return { angles: angles.map((thetaDeg, i) => ({ thetaDeg, ...results[i] })), summary: {
    tier: 'sampled', nAngles, mean: sum / nAngles, worstT: worst, worstThetaDeg: angles[worstI],
    bestT: best, bestThetaDeg: angles[bestI], widestGapAtWorst: results[worstI].widestGap
  } };
}
function chordLength(r, s) {
  if (![r, s].every(Number.isFinite) || r < 0) throw new RangeError('BAD_CHORD_ARGUMENT');
  return Math.abs(s) >= r ? 0 : 2 * Math.sqrt(Math.max(0, r * r - s * s));
}
function addAngle(out, theta) {
  theta %= Math.PI;
  if (theta < 0) theta += Math.PI;
  if (theta < ANGLE_EPS || Math.PI - theta < ANGLE_EPS) theta = 0;
  out.push(theta);
}
function rootsFor(A, B, value, out) {
  const D = Math.hypot(A, B);
  if (D === 0 || Math.abs(value) > D + 1e-12 * Math.max(1, D)) return;
  const alpha = Math.atan2(B, A), q = Math.acos(Math.max(-1, Math.min(1, value / D)));
  addAngle(out, alpha + q); addAngle(out, alpha - q);
}
function breakpoints(units, R) {
  const angles = [0], n = units.length;
  for (let i = 0; i < n; i++) {
    const a = units[i];
    rootsFor(a.y, -a.x, R - a.r, angles); rootsFor(a.y, -a.x, -R - a.r, angles);
    rootsFor(a.y, -a.x, R + a.r, angles); rootsFor(a.y, -a.x, -R + a.r, angles);
    for (let j = i + 1; j < n; j++) {
      const b = units[j], dx = a.x - b.x, dy = a.y - b.y;
      for (const si of [-1, 1]) for (const sj of [-1, 1]) rootsFor(dy, -dx, sj * b.r - si * a.r, angles);
    }
  }
  angles.sort((a, b) => a - b);
  const unique = [];
  for (const a of angles) if (!unique.length || a - unique[unique.length - 1] > ANGLE_EPS) unique.push(a);
  if (unique[unique.length - 1] !== Math.PI) unique.push(Math.PI);
  return unique;
}
function coveredModelValidated(n, theta, R) {
  const c = Math.cos(theta), s = Math.sin(theta), spans = [];
  for (const u of n) {
    const p = u.y * c - u.x * s, lo = p - u.r, hi = p + u.r;
    if (hi <= -R || lo >= R || hi <= lo) continue;
    const L = lo < -R ? { v: -R, c0: -R, A: 0, B: 0 } : { v: lo, c0: -u.r, A: u.y, B: -u.x };
    const H = hi > R ? { v: R, c0: R, A: 0, B: 0 } : { v: hi, c0: u.r, A: u.y, B: -u.x };
    if (H.v > L.v) spans.push({ L, H });
  }
  spans.sort((a, b) => a.L.v - b.L.v || a.H.v - b.H.v);
  const model = { c0: 0, A: 0, B: 0 };
  if (!spans.length) return model;
  let lo = spans[0].L, hi = spans[0].H;
  function add(end, start) { model.c0 += end.c0 - start.c0; model.A += end.A - start.A; model.B += end.B - start.B; }
  for (let i = 1; i < spans.length; i++) {
    const q = spans[i];
    if (q.L.v <= hi.v + 1e-12) { if (q.H.v > hi.v) hi = q.H; }
    else { add(hi, lo); lo = q.L; hi = q.H; }
  }
  add(hi, lo);
  return model;
}
function coveredLengthModelAt(units, theta, R) { return coveredModelValidated(validateUnits(units), theta, R); }
function modelValue(m, theta) { return m.c0 + m.A * Math.cos(theta) + m.B * Math.sin(theta); }
// n values plus a sort of them, n * ceil(log2 n) comparisons.
function sortedPassOperations(n) { return n < 1 ? 1 : n * (1 + Math.ceil(Math.log2(n))); }
// Every pair of discs gives at most 8 angles and every disc 8 more: 4n^2 + 4n, then sorted.
function breakpointOperations(n) { return sortedPassOperations(4 * n * (n + 1)); }
function budgetOption(options, name, fallback) {
  const value = options && options[name] !== undefined ? options[name] : fallback;
  if (!Number.isSafeInteger(value) || value < 1) throw new RangeError('BAD_OPERATION_BUDGET');
  return value;
}
// options: maxOperations (refuse above), warnOperations (warn above), onWarning(message), called before the slow part.
function worstTrackExact(units, R, options) {
  if (!Number.isFinite(R) || R <= 0) throw new RangeError('BAD_RADIUS');
  const n = validateUnits(units);
  const maxOperations = budgetOption(options, 'maxOperations', MAX_OPERATIONS);
  const warnOperations = budgetOption(options, 'warnOperations', WARN_OPERATIONS);
  let warning = null;
  function checkCost(estimate) {
    if (estimate > maxOperations) throw new RangeError('OPERATION_BUDGET_EXCEEDED estimate=' + estimate + ' budget=' + maxOperations);
    if (estimate > warnOperations && warning === null) {
      warning = 'LONG_CALCULATION discs=' + n.length + ' estimate=' + estimate + ' operations, warning level=' + warnOperations;
      if (options && typeof options.onWarning === 'function') options.onWarning(warning);
    }
  }
  const setup = breakpointOperations(n.length), perPiece = sortedPassOperations(n.length);
  checkCost(setup);
  const angles = breakpoints(n, R);
  checkCost(setup + (angles.length - 1) * perPiece);
  let minCovered = Infinity, thetaAtMin = 0, operations = setup;
  for (let i = 0; i + 1 < angles.length; i++) {
    const a = angles[i], b = angles[i + 1];
    if (b - a <= ANGLE_EPS) continue;
    const m = coveredModelValidated(n, (a + b) / 2, R);
    operations += perPiece;
    const candidates = [a, b];
    if (m.A !== 0 || m.B !== 0) {
      let t = Math.atan2(m.B, m.A) + Math.PI;
      while (t < a) t += TAU;
      if (t > a && t < b) candidates.push(t);
    }
    for (const t of candidates) {
      const value = modelValue(m, t);
      if (value < minCovered) { minCovered = value; thetaAtMin = t; }
    }
  }
  const T = Math.max(0, Math.min(1, 1 - minCovered / (2 * R)));
  return { tier: 'exact', T, thetaDeg: thetaAtMin * 180 / Math.PI, pieces: angles.length - 1, operations, warning };
}
module.exports = { openIntervalsFromPoint, blockedIntervalsFromPoint, openFractionFromPoint, trackTransmission,
  sweepTracks, worstTrackExact, chordLength, coveredLengthModelAt };
