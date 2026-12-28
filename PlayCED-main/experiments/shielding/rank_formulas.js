// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
'use strict';

const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { sweepTracks, worstTrackExact } = require('./exposure');
const ROOT = path.resolve(__dirname, '../..');
const R = 100;
const FORMULAS = [
  { name: 'sqrt', expression: 'r_step * sqrt(n + offset)' },
  { name: 'linear', expression: 'r_step * (n + 1)' },
  { name: 'power-0.45', expression: 'r_step * ((n + 1) ** 0.45)' },
  { name: 'power-0.60', expression: 'r_step * ((n + 1) ** 0.60)' }
];
function loadKernel() {
  const src = fs.readFileSync(path.join(ROOT, 'core/fdip_kernel.js'), 'utf8');
  const match = src.match(/\/\/ ==== KERNEL v0\.4 BEGIN ====\n([\s\S]*?)\n\/\/ ==== KERNEL v0\.4 END ====/);
  if (!match) throw new Error('Could not find KERNEL v0.4 markers');
  const sandbox = { window: { FDIP: {} }, console, Math, Promise, setTimeout, clearTimeout };
  vm.runInNewContext(match[1], sandbox, { filename: 'core/fdip_kernel.js' });
  if (!sandbox.window.FDIP.kernel) throw new Error('Kernel did not register window.FDIP.kernel');
  return sandbox.window.FDIP.kernel;
}
async function runOne(K, formula, nAngles) {
  const config = { targetN: 0, maxSteps: 4000, legacy: { R, r0: 6, mode: 'tangent', bounded: true,
    topSeedCheck: true, stepDown: false, rExpr: formula.expression,
    tExpr: 'n * tau / (phi ** 2) + offset * tau', rStep: 12, offset: 0 } };
  const result = await K.runPipeline({ solverMode: 'fill', stack: 'legacy', container: K.containerFor('circle', R, null), config }).result;
  const attempt = result.attempts.find(a => a.index === result.winner.winnerId);
  const units = attempt && (attempt.units || attempt.blueprint && attempt.blueprint.units);
  if (!units) throw new Error('Could not locate placed units for ' + formula.name);
  const exposure = sweepTracks(units, R, nAngles).summary;
  const exact = worstTrackExact(units, R, { onWarning: m => process.stderr.write(formula.name + ': ' + m + '\n') });
  const area = units.reduce((sum, u) => sum + Math.PI * u.params.r * u.params.r, 0);
  return { formula: formula.name, unitsPlaced: units.length, packingDensity: area / (Math.PI * R * R),
    sampledMeanT: exposure.mean, sampledWorstT: exposure.worstT, sampledWorstThetaDeg: exposure.worstThetaDeg,
    exactWorstT: exact.T, exactWorstThetaDeg: exact.thetaDeg, sampledWidestGapAtSampledWorst: exposure.widestGapAtWorst };
}
function table(rows) {
  const cols = ['formula', 'units', 'density', 'sampled mean T', 'sampled worst T', 'sampled worst angle',
    'exact worst T', 'exact worst angle', 'sampled widest gap'];
  const values = rows.map(r => [r.formula, r.unitsPlaced, r.packingDensity.toFixed(6), (100*r.sampledMeanT).toFixed(4)+'%',
    (100*r.sampledWorstT).toFixed(4)+'%', r.sampledWorstThetaDeg.toFixed(4)+'°',
    (100*r.exactWorstT).toFixed(4)+'%', r.exactWorstThetaDeg.toFixed(4)+'°', r.sampledWidestGapAtSampledWorst.toFixed(4)]);
  const widths = cols.map((c, i) => Math.max(c.length, ...values.map(v => String(v[i]).length)));
  const line = v => '| ' + v.map((x, i) => String(x).padEnd(widths[i])).join(' | ') + ' |';
  return [line(cols), '| ' + widths.map(w => '-'.repeat(w)).join(' | ') + ' |', ...values.map(line)].join('\n');
}
async function main() {
  const args = process.argv.slice(2), json = args.includes('--json');
  const nAt = args.indexOf('--angles'), nAngles = nAt >= 0 ? Number(args[nAt + 1]) : 720;
  if (!Number.isInteger(nAngles) || nAngles < 1) throw new Error('--angles must be a positive integer');
  const K = loadKernel(), rows = [];
  for (const f of FORMULAS) rows.push(await runOne(K, f, nAngles));
  rows.sort((a, b) => a.exactWorstT - b.exactWorstT || a.formula.localeCompare(b.formula));
  process.stdout.write(json ? JSON.stringify({ notice: 'toy geometric model, not a shielding prediction', nAngles, rows }, null, 2) + '\n'
    : 'toy geometric model, not a shielding prediction\n' + table(rows) + '\n');
}
if (require.main === module) main().catch(err => { process.stderr.write(String(err.stack || err) + '\n'); process.exitCode = 1; });
module.exports = { FORMULAS, loadKernel, runOne };
