// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
'use strict';

const TAU = 2 * Math.PI;
const NOTICE = 'toy geometric model, not a shielding prediction';

// # DUPLICATE (intentional, consolidate after audit): independent interval-union helper.
function mergeIntervals(intervals) {
  const parts = [];
  for (const [rawA, rawB] of intervals) {
    if (!Number.isFinite(rawA) || !Number.isFinite(rawB)) throw new TypeError('BAD_INTERVAL');
    const width = rawB - rawA;
    if (width >= TAU) return [[0, TAU]];
    if (width <= 0) continue;
    const a = ((rawA % TAU) + TAU) % TAU;
    const b = a + width;
    if (b <= TAU) parts.push([a, b]);
    else { parts.push([a, TAU], [0, b - TAU]); }
  }
  parts.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const out = [];
  for (const p of parts) {
    const last = out[out.length - 1];
    if (last && p[0] <= last[1]) last[1] = Math.max(last[1], p[1]);
    else out.push(p.slice());
  }
  return out;
}

// Candidates are opaque discs (transmission tau = 0). Their angular shadows are
// unioned; this model must not be generalized to partially transmitting stacks.
function shadowIntervals(candidate, source) {
  if (!candidate || !Array.isArray(candidate.coords) || candidate.coords.length !== 2 ||
      !candidate.params || !Number.isFinite(candidate.params.r) || candidate.params.r < 0 ||
      !Array.isArray(source) || source.length !== 2 || !source.every(Number.isFinite)) {
    throw new TypeError('BAD_CANDIDATE');
  }
  const dx = candidate.coords[0] - source[0];
  const dy = candidate.coords[1] - source[1];
  const d = Math.hypot(dx, dy);
  const r = candidate.params.r;
  if (d <= r) throw new RangeError('SOURCE_INSIDE_UNIT');
  if (r === 0) return [];
  const c = Math.atan2(dy, dx);
  const h = Math.asin(Math.min(1, r / d));
  return mergeIntervals([[c - h, c + h]]);
}

function measure(intervals) { return intervals.reduce((sum, [a, b]) => sum + b - a, 0); }
function intersectionMeasure(a, b) {
  let i = 0, j = 0, total = 0;
  while (i < a.length && j < b.length) {
    total += Math.max(0, Math.min(a[i][1], b[j][1]) - Math.max(a[i][0], b[j][0]));
    if (a[i][1] < b[j][1]) i++; else j++;
  }
  return total;
}
function unionMeasure(sets) { return measure(mergeIntervals(sets.flat())); }
function validateK(m, k) {
  if (!Number.isInteger(k) || k < 0 || k > m) throw new RangeError('BAD_CARDINALITY');
}
function combinations(m, k) {
  if (m > 20) throw new RangeError('TOO_MANY_CANDIDATES');
  const out = [];
  function visit(start, chosen) {
    if (chosen.length === k) { out.push(chosen.slice()); return; }
    for (let i = start; i <= m - (k - chosen.length); i++) { chosen.push(i); visit(i + 1, chosen); chosen.pop(); }
  }
  visit(0, []);
  return out;
}
function bitsOf(indices, m) { const s = new Set(indices); return Array.from({length: m}, (_, i) => s.has(i) ? 1 : 0); }
function quboEnergy(problem, bits) {
  let e = problem.offset;
  for (let i = 0; i < bits.length; i++) e += problem.linear[i] * bits[i];
  for (let q = 0; q < problem.quadratic.values.length; q++) e += problem.quadratic.values[q] * bits[problem.quadratic.rows[q]] * bits[problem.quadratic.cols[q]];
  return e;
}
function buildProblem(candidates, source, k) {
  const m = candidates.length;
  validateK(m, k);
  const shadows = candidates.map(c => shadowIntervals(c, source));
  const a = shadows.map(measure);
  const overlap = Array.from({length: m}, () => Array(m).fill(0));
  for (let i = 0; i < m; i++) for (let j = i + 1; j < m; j++) overlap[i][j] = intersectionMeasure(shadows[i], shadows[j]);
  let pBound = 0;
  for (let i = 0; i < m; i++) {
    let flipBound = a[i];
    for (let j = 0; j < m; j++) if (i !== j) flipBound += overlap[Math.min(i, j)][Math.max(i, j)];
    pBound = Math.max(pBound, flipBound);
  }
  const P = pBound + 1e-9;
  const linear = a.map(v => -v + P * (1 - 2 * k));
  const rows = [], cols = [], values = [];
  for (let i = 0; i < m; i++) for (let j = i + 1; j < m; j++) {
    rows.push(i); cols.push(j); values.push(overlap[i][j] + 2 * P);
  }
  // P exceeds every single-variable objective flip bound. For a count error
  // m>=1, moving one bit toward k saves P(2m-1)>=P in penalty while changing
  // the coverage objective by less than P; hence every global QUBO optimum
  // satisfies sum(x)=k. This remains true for near-duplicate, heavily
  // overlapping candidates because P includes every pair-overlap contribution.
  // hashes is null: this offline experiment does not compute contract 9.3 hashes.
  return {
    problem: {schemaVersion: 1, variables: candidates.map((_, index) => ({index, candidateIndex: index, group: null})),
      linear, quadratic: {rows, cols, values}, offset: P * k * k,
      penalties: {cardinality: P}, stats: {n: m, nnz: m + values.length,
        density: m ? (m + values.length) / (m * (m + 1) / 2) : 0,
        maxDegree: Math.max(0, m - 1)}, hashes: null},
    shadows, single: a, overlaps: overlap, penalty: P
  };
}
function exactBest(shadows, k) {
  const sets = combinations(shadows.length, k);
  let best = null;
  for (const indices of sets) {
    const coverage = unionMeasure(indices.map(i => shadows[i]));
    if (!best || coverage > best.coverage + 1e-15 || (Math.abs(coverage - best.coverage) <= 1e-15 && indices.join(',') < best.indices.join(','))) best = {indices, coverage};
  }
  return best || {indices: [], coverage: 0};
}
function surrogateBest(built, k) {
  const m = built.shadows.length;
  let best = null;
  for (const indices of combinations(m, k)) {
    const bits = bitsOf(indices, m);
    const energy = quboEnergy(built.problem, bits);
    if (!best || energy < best.energy - 1e-12 || (Math.abs(energy - best.energy) <= 1e-12 && indices.join(',') < best.indices.join(','))) {
      best = {indices, energy, coverage: unionMeasure(indices.map(i => built.shadows[i]))};
    }
  }
  return best || {indices: [], energy: quboEnergy(built.problem, []), coverage: 0};
}
function greedyBest(shadows, k) {
  const chosen = [];
  const remaining = new Set(shadows.map((_, i) => i));
  let coverage = 0;
  while (chosen.length < k) {
    let pick = null, gainBest = -Infinity;
    for (const i of remaining) {
      const gain = unionMeasure([...chosen, i].map(j => shadows[j])) - coverage;
      if (gain > gainBest + 1e-15 || (Math.abs(gain - gainBest) <= 1e-15 && (pick === null || i < pick))) { gainBest = gain; pick = i; }
    }
    chosen.push(pick); remaining.delete(pick);
    coverage = unionMeasure(chosen.map(j => shadows[j]));
  }
  return {indices: chosen, coverage};
}
function mulberry32(seed) {
  let a = seed >>> 0;
  return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}
function seededInstance(seed, m = 10, k = 3) {
  const rand = mulberry32(seed);
  const candidates = [];
  for (let i = 0; i < m; i++) {
    const angle = rand() * TAU;
    const distance = 18 + rand() * 55;
    const radius = 1.5 + rand() * 8;
    candidates.push({coords: [Math.cos(angle) * distance, Math.sin(angle) * distance], params: {r: radius}});
  }
  return {source: [0, 0], candidates, k};
}
function runExperiment({seed = 1, instances = 30, m = 10, k = 3} = {}) {
  if (!Number.isInteger(instances) || instances < 1 || instances > 1000) throw new RangeError('BAD_INSTANCE_COUNT');
  const ratios = {surrogate: [], greedy: []};
  for (let s = 0; s < instances; s++) {
    const input = seededInstance((seed + s) >>> 0, m, k);
    const built = buildProblem(input.candidates, input.source, k);
    const opt = exactBest(built.shadows, k);
    const surrogate = surrogateBest(built, k);
    const greedy = greedyBest(built.shadows, k);
    ratios.surrogate.push(opt.coverage > 0 ? surrogate.coverage / opt.coverage : 1);
    ratios.greedy.push(opt.coverage > 0 ? greedy.coverage / opt.coverage : 1);
  }
  const stats = values => ({mean: values.reduce((a, b) => a + b, 0) / values.length, min: Math.min(...values)});
  return {notice: NOTICE, label: 'opaque discs (transmission tau = 0); ratios use exact union coverage / exact brute-force optimum',
    seed, instances, candidates: m, k, table: {surrogate: stats(ratios.surrogate), greedy: stats(ratios.greedy), exact: {mean: 1, min: 1}}};
}

module.exports = {mergeIntervals, shadowIntervals, intersectionMeasure, unionMeasure, buildProblem,
  quboEnergy, exactBest, surrogateBest, greedyBest, seededInstance, runExperiment};

const USAGE = 'usage: qubo_shadow.js [--report [SEED]] [--json]  or  qubo_shadow.js FILE [--problem]';
function parseArgs(args) {
  const out = {file: null, seed: 1, json: false, problem: false}, rest = [];
  let report = false;
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--json') out.json = true;
    else if (args[i] === '--problem') out.problem = true;
    else if (args[i] === '--report') {
      report = true;
      if (i + 1 < args.length && !args[i + 1].startsWith('--')) {
        const text = args[++i];
        out.seed = Number(text);
        if (!/^\d+$/.test(text) || out.seed > 0xffffffff) throw new Error(`BAD_SEED ${text}: use a whole number from 0 to 4294967295`);
      }
    } else if (args[i].startsWith('--')) throw new Error(`UNKNOWN_OPTION ${args[i]}`);
    else rest.push(args[i]);
  }
  if (rest.length > 1 || (report && rest.length)) throw new Error('TOO_MANY_ARGUMENTS');
  if (out.problem && !rest.length) throw new Error('--problem needs an input file');
  out.file = rest.length ? rest[0] : null;
  return out;
}

if (require.main === module) {
  const fs = require('fs');
  let options;
  try { options = parseArgs(process.argv.slice(2)); }
  catch (e) { process.stderr.write(`${e.message}\n${USAGE}\n`); process.exit(2); }
  const problemOnly = options.problem;   // print a bare 9.3 problem.json; the notice goes to stderr
  let input;
  if (options.file !== null) input = JSON.parse(fs.readFileSync(options.file, 'utf8'));
  if (input && problemOnly) {
    process.stderr.write(NOTICE + '\n');
    process.stdout.write(JSON.stringify(buildProblem(input.candidates, input.source, input.k).problem, null, 2) + '\n');
  } else if (input) {
    const built = buildProblem(input.candidates, input.source, input.k);
    const exact = exactBest(built.shadows, input.k);
    const surrogate = surrogateBest(built, input.k);
    const greedy = greedyBest(built.shadows, input.k);
    process.stdout.write(JSON.stringify({notice: NOTICE, label: 'opaque discs (transmission tau = 0)', problem: built.problem,
      selected: {surrogate: surrogate.indices, exact: exact.indices, greedy: greedy.indices},
      exactUnionCoverage: {surrogate: surrogate.coverage, exact: exact.coverage, greedy: greedy.coverage}}, null, 2) + '\n');
  } else {
    const report = runExperiment({seed: options.seed, instances: 30, m: 10, k: 3});
    if (options.json) process.stdout.write(JSON.stringify(report, null, 2) + '\n');
    else {
      process.stdout.write(`${NOTICE}\n${report.label}\nseed=${report.seed}, instances=${report.instances}, M=${report.candidates}, k=${report.k}\n`);
      process.stdout.write('method     mean ratio   min ratio\n');
      for (const [name, row] of Object.entries(report.table)) process.stdout.write(`${name.padEnd(10)} ${row.mean.toFixed(6).padStart(10)} ${row.min.toFixed(6).padStart(10)}\n`);
    }
  }
}
