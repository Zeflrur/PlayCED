// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Pure math behind the Ideas side of the Playground (U.49, Contract 73): circles vs primes,
// the 1/sqrt(n) cover line, honeycomb fillers, lattice prime sieves, and 1D-4D stacking.
// Zero DOM, zero network, zero external dependencies (principles 15 and 25).

// ==== IDEAS BEGIN ====
const PLAYCED_IDEAS = (() => {
  "use strict";
  const HONEYCOMB = Math.PI / Math.sqrt(12); // 0.9068996821...
  const FCC_SPACE = Math.PI / Math.sqrt(18); // 0.7404804897...

  let primeCap = 0;
  let primeCache = [];

  function primesUpTo(limit) {
    const n = Math.max(0, Math.floor(Number(limit) || 0));
    if (n < 2) return [];
    if (n <= primeCap) {
      let lo = 0, hi = primeCache.length;
      while (lo < hi) {
        const mid = (lo + hi) >> 1;
        if (primeCache[mid] <= n) lo = mid + 1;
        else hi = mid;
      }
      return primeCache.slice(0, lo);
    }
    const sieve = new Uint8Array(n + 1);
    const out = [];
    for (let p = 2; p <= n; p++) {
      if (!sieve[p]) {
        out.push(p);
        for (let m = p * p; m <= n; m += p) sieve[m] = 1;
      }
    }
    primeCap = n;
    primeCache = out;
    return out.slice();
  }

  function firstPrimes(count) {
    const want = Math.max(0, Math.floor(Number(count) || 0));
    if (want === 0) return [];
    if (primeCache.length >= want) return primeCache.slice(0, want);
    let bound = Math.max(32, Math.ceil(want * (Math.log(want + 2) + Math.log(Math.log(want + 3)) + 2)));
    let list = primesUpTo(bound);
    while (list.length < want) {
      bound *= 2;
      list = primesUpTo(bound);
    }
    return list.slice(0, want);
  }

  function mean(values) {
    if (!values.length) return 0;
    let s = 0;
    for (let i = 0; i < values.length; i++) s += values[i];
    return s / values.length;
  }

  function variance(values) {
    if (!values.length) return 0;
    const m = mean(values);
    let s = 0;
    for (let i = 0; i < values.length; i++) {
      const d = values[i] - m;
      s += d * d;
    }
    return s / values.length;
  }

  function pearson(a, b) {
    const n = Math.min(a.length, b.length);
    if (n < 2) return 0;
    let sa = 0, sb = 0;
    for (let i = 0; i < n; i++) {
      sa += a[i];
      sb += b[i];
    }
    const ma = sa / n, mb = sb / n;
    let va = 0, vb = 0, cov = 0;
    for (let i = 0; i < n; i++) {
      const da = a[i] - ma, db = b[i] - mb;
      va += da * da;
      vb += db * db;
      cov += da * db;
    }
    if (Math.sqrt(va / n) < 1e-12 || Math.sqrt(vb / n) < 1e-12) return 0;
    return cov / Math.sqrt(va * vb);
  }

  function averageRanks(values) {
    const n = values.length;
    const order = values.map((v, i) => [i, v]).sort((a, b) => a[1] - b[1]);
    const ranks = new Array(n);
    let i = 0;
    while (i < n) {
      let j = i + 1;
      while (j < n && order[j][1] === order[i][1]) j++;
      const avg = (i + 1 + j) / 2;
      for (let k = i; k < j; k++) ranks[order[k][0]] = avg;
      i = j;
    }
    return ranks;
  }

  function spearman(a, b) {
    const n = Math.min(a.length, b.length);
    if (n < 2) return 0;
    return pearson(averageRanks(a.slice(0, n)), averageRanks(b.slice(0, n)));
  }

  function polyfitDeg2(xs, ys) {
    const s = [0, 0, 0, 0, 0];
    const t = [0, 0, 0];
    for (let i = 0; i < xs.length; i++) {
      const x = xs[i], x2 = x * x;
      s[0] += 1;
      s[1] += x;
      s[2] += x2;
      s[3] += x2 * x;
      s[4] += x2 * x2;
      t[0] += ys[i];
      t[1] += x * ys[i];
      t[2] += x2 * ys[i];
    }
    const mat = [
      [s[4], s[3], s[2], t[2]],
      [s[3], s[2], s[1], t[1]],
      [s[2], s[1], s[0], t[0]],
    ];
    for (let i = 0; i < 3; i++) {
      let piv = i;
      for (let r = i + 1; r < 3; r++) {
        if (Math.abs(mat[r][i]) > Math.abs(mat[piv][i])) piv = r;
      }
      const tmp = mat[i];
      mat[i] = mat[piv];
      mat[piv] = tmp;
      const scale = mat[i][i] || 1e-18;
      for (let c = i; c < 4; c++) mat[i][c] /= scale;
      for (let r = 0; r < 3; r++) {
        if (r === i) continue;
        const fac = mat[r][i];
        for (let c = i; c < 4; c++) mat[r][c] -= fac * mat[i][c];
      }
    }
    return [mat[0][3], mat[1][3], mat[2][3]];
  }

  function detrend(values, how) {
    const mode = String(how || "raw").toLowerCase();
    if (mode === "raw") return values.slice();
    if (mode === "fit") {
      const xs = values.map((_, i) => Math.log(i + 2));
      const [a, b, c] = polyfitDeg2(xs, values);
      return values.map((y, i) => y - (a * xs[i] * xs[i] + b * xs[i] + c));
    }
    const w = mode === "ma6" || mode === "6" ? 6 : 3;
    const span = 2 * w + 1;
    const out = [];
    for (let i = w; i < values.length - w; i++) {
      let sum = 0;
      for (let k = i - w; k <= i + w; k++) sum += values[k];
      out.push(values[i] - sum / span);
    }
    return out;
  }

  function seriesFor(ratios, mode) {
    const r = ratios.map(Number);
    const kind = mode === "radius1" || mode === "container1" ? mode : "circle1";
    const cover = r.map((rv, i) => (i + 1) / (rv * rv));
    let values, label, unitNote;
    if (kind === "container1") {
      values = r.map(rv => 1 / rv);
      label = "One circle across (container = 1)";
      unitNote = "Container diameter is 1. Near 100 circles, each circle is about 0.90 / sqrt(n) across (limit: 0.952 / sqrt(n)).";
    } else if (kind === "radius1") {
      values = r.slice();
      label = "Container radius (circle radius = 1)";
      unitNote = "Circle radius is 1 (diameter 2). Same ratio numerically as circle = 1 across; container diameter is 2R.";
    } else {
      values = r.slice();
      label = "Container diameter (circle = 1 across)";
      unitNote = "Each circle is 1 across. Near 100 circles, container diameter grows roughly like 1.050 * sqrt(n).";
    }
    const steps = values.map((v, i) => (i === 0 ? 0 : v - values[i - 1]));
    const zeroSteps = [];
    for (let i = 1; i < r.length; i++) {
      if (Math.abs(r[i] - r[i - 1]) < 1e-6) zeroSteps.push(i + 1);
    }
    return {
      mode: kind,
      label,
      unitNote,
      values,
      cover,
      steps,
      zeroSteps,
      approxAt100: values[values.length - 1],
    };
  }

  // Deterministic PRNG (mulberry32, Tommy Ettinger; see SOURCES.md).
  function mulberry32(seed) {
    let a = seed >>> 0;
    return () => {
      a = (a + 0x6d2b79f5) >>> 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function compactCircleMeasures(radii) {
    const inv = radii.map(v => 1 / v);
    const stepR = [];
    const stepD = [];
    const zero = [];
    for (let i = 1; i < radii.length; i++) {
      const dr = radii[i] - radii[i - 1];
      stepR.push(dr);
      stepD.push(-(inv[i] - inv[i - 1]));
      zero.push(dr < 1e-9 ? 1 : 0);
    }
    return {
      R: radii.slice(1),
      d: inv.slice(1),
      stepR,
      stepD,
      cover: radii.slice(1).map((v, i) => (i + 2) / (v * v)),
      zero,
    };
  }

  function compactPrimeMeasures(primesRaw) {
    const p = primesRaw.slice(0, 101);
    const gaps = [];
    for (let i = 1; i < p.length; i++) gaps.push(p[i] - p[i - 1]);
    return {
      pn: p.slice(1, 100),
      logP: p.slice(1, 100).map(v => Math.log(v)),
      gap: gaps.slice(0, 99),
      gapNorm: gaps.slice(0, 99).map((g, i) => g / Math.log(p[i])),
    };
  }

  function shiftPair(a, b, lag) {
    if (lag > 0) return [a.slice(lag), b.slice(0, b.length - lag)];
    if (lag < 0) return [a.slice(0, a.length + lag), b.slice(-lag)];
    return [a, b];
  }

  function fakePrimesRun(ratios, trials, seed) {
    const numTrials = Math.max(1, Math.min(400, Math.floor(Number(trials) || 40)));
    const rng = mulberry32(Number(seed) || 1);
    const cm = compactCircleMeasures(ratios);
    const cNames = Object.keys(cm);
    const ways = ["fit", "ma3", "ma6"];
    const lags = [-2, -1, 0, 1, 2];

    // Precompute detrended circle series once for all trials.
    const cPrep = {};
    for (const how of ways) {
      cPrep[how] = {};
      for (const lag of lags) {
        cPrep[how][lag] = cNames.map(name => {
          const [ca] = shiftPair(cm[name], cm[name], lag);
          return { name, vals: detrend(ca, how) };
        });
      }
    }

    function bestAbs(primes) {
      const pm = compactPrimeMeasures(primes);
      const pNames = Object.keys(pm);
      let best = { r: 0, absR: 0, circle: "", prime: "", how: "", lag: 0 };
      for (const how of ways) {
        for (const lag of lags) {
          const cList = cPrep[how][lag];
          for (const pn of pNames) {
            const [, pb] = shiftPair(pm[pn], pm[pn], lag);
            const pd = detrend(pb, how);
            for (let ci = 0; ci < cList.length; ci++) {
              const r = pearson(cList[ci].vals, pd);
              const ar = Math.abs(r);
              if (ar > best.absR) {
                best = { r, absR: ar, circle: cList[ci].name, prime: pn, how, lag };
              }
            }
          }
        }
      }
      return best;
    }

    const realBest = bestAbs(firstPrimes(101));
    const fakeScores = [];
    for (let t = 0; t < numTrials; t++) {
      const fake = [2];
      let k = 3;
      while (fake.length < 101 && k < 4000) {
        if (rng() < 1 / Math.log(k)) fake.push(k);
        k++;
      }
      while (fake.length < 101) fake.push(k++);
      fakeScores.push(bestAbs(fake).absR);
    }
    fakeScores.sort((a, b) => a - b);
    const median = fakeScores[Math.floor(fakeScores.length / 2)];
    const p95 = fakeScores[Math.min(fakeScores.length - 1, Math.floor(fakeScores.length * 0.95))];
    const beatCount = fakeScores.filter(s => s >= realBest.absR).length;
    return {
      trials: numTrials,
      waysCount: cNames.length * 4 * ways.length * lags.length,
      realBest,
      fakeMedian: median,
      fakeP95: p95,
      beatShare: beatCount / numTrials,
    };
  }

  function coverLine(ratios) {
    const xs = [], ys = [], ns = [];
    for (let i = 9; i < ratios.length; i++) {
      const n = i + 1, r = ratios[i];
      ns.push(n);
      xs.push(1 / Math.sqrt(n));
      ys.push(n / (r * r));
    }
    const mx = mean(xs), my = mean(ys);
    let num = 0, den = 0;
    for (let i = 0; i < xs.length; i++) {
      num += (xs[i] - mx) * (ys[i] - my);
      den += (xs[i] - mx) * (xs[i] - mx);
    }
    const slope = num / den;
    const intercept = my - slope * mx;
    const res = ys.map((y, i) => y - (slope * xs[i] + intercept));
    const varY = variance(ys);
    const sst = ys.reduce((a, y) => a + (y - my) * (y - my), 0);
    const r2 = 1 - variance(res) / varY;

    let fNum = 0, fDen = 0;
    for (let i = 0; i < xs.length; i++) {
      fNum += (HONEYCOMB - ys[i]) * xs[i];
      fDen += xs[i] * xs[i];
    }
    const forcedSlope = -(fNum / fDen);
    const resForced = ys.map((y, i) => y - (HONEYCOMB + forcedSlope * xs[i]));
    const sseForced = resForced.reduce((a, v) => a + v * v, 0);
    const uncenteredR2 = 1 - sseForced / sst;
    const centeredR2 = 1 - variance(resForced) / varY;

    const points = ns.map((n, i) => {
      const r = ratios[n - 1];
      const expected = intercept + slope * xs[i];
      const gapCircles = n - expected * r * r;
      return { n, invSqrtN: xs[i], cover: ys[i], expected, gapCircles };
    });
    const sorted = points.slice().sort((a, b) => a.gapCircles - b.gapCircles);
    return {
      intercept,
      slope,
      r2,
      honeycomb: HONEYCOMB,
      forcedSlope,
      uncenteredR2,
      centeredR2,
      points,
      above: sorted.slice(-6).reverse(),
      below: sorted.slice(0, 4),
    };
  }

  // Exact placement test inside one equilateral honeycomb gap between three unit circles (diameter 1).
  function honeycombFillers(diamRatio) {
    const d = Math.max(0.01, Math.min(0.3, Number(diamRatio) || 0.1));
    const rFill = d / 2;
    const centers = [[0, 0], [1, 0], [0.5, Math.sqrt(3) / 2]];
    const gx = (centers[0][0] + centers[1][0] + centers[2][0]) / 3;
    const gy = (centers[0][1] + centers[1][1] + centers[2][1]) / 3;
    const mids = [[0.5, 0], [0.75, Math.sqrt(3) / 4], [0.25, Math.sqrt(3) / 4]];
    const fits = (px, py) => centers.every(([cx, cy]) => Math.hypot(px - cx, py - cy) >= 0.5 + rFill - 1e-12);
    const dir = (mx, my) => {
      const len = Math.hypot(mx - gx, my - gy);
      return [(mx - gx) / len, (my - gy) / len];
    };
    const [ux0, uy0] = dir(mids[0][0], mids[0][1]);
    let lo = 0, hi = 0.25;
    for (let i = 0; i < 60; i++) {
      const mid = (lo + hi) / 2;
      if (fits(gx + mid * ux0, gy + mid * uy0)) lo = mid;
      else hi = mid;
    }
    const maxShift = lo;
    const placed3 = mids.map(([mx, my]) => {
      const [ux, uy] = dir(mx, my);
      return [gx + maxShift * ux, gy + maxShift * uy];
    });
    const pairDist = Math.hypot(placed3[0][0] - placed3[1][0], placed3[0][1] - placed3[1][1]);
    // Exact thresholds in an equilateral honeycomb hollow: 3 fillers fit up to d <= 5 - 2*sqrt(6) (~0.1010),
    // 1 filler fits up to d <= 2/sqrt(3) - 1 (~0.1547), and 0 above that.
    let countPerHollow = 0;
    if (fits(gx, gy)) {
      countPerHollow = pairDist >= d - 1e-12 ? 3 : 1;
    }
    const cover = (Math.PI + 2 * countPerHollow * Math.PI * d * d) / (2 * Math.sqrt(3));
    return {
      diamRatio: d,
      countPerHollow,
      pairDist,
      needed: d,
      fitsAtCentroid: fits(gx, gy),
      cover,
      baseCover: HONEYCOMB,
    };
  }

  const LATTICES = Object.freeze({
    square2d: {
      id: "square2d",
      label: "Square 2D",
      rule: "2, and primes leaving 1 divided by 4 (Fermat, SOURCES.md).",
      note: "Gaussian integers: squared distance x^2 + y^2.",
    },
    honeycomb2d: {
      id: "honeycomb2d",
      label: "Honeycomb 2D",
      rule: "3, and primes leaving 1 divided by 3 (Eisenstein, SOURCES.md).",
      note: "Eisenstein integers: squared distance a^2 + ab + b^2.",
    },
    cubic3d: {
      id: "cubic3d",
      label: "Cubic 3D",
      rule: "Every prime except those leaving 7 divided by 8 (Legendre, SOURCES.md).",
      note: "Simple cubic grid: squared distance x^2 + y^2 + z^2.",
    },
    fcc3d: {
      id: "fcc3d",
      label: "FCC 3D",
      rule: "Every prime up to 200 (follows from Legendre, SOURCES.md).",
      note: "Orange stack (FCC): misses 14, 30, 46, 56... none prime. HCP also fills 74.05% but has non-integer squared distances like 8/3.",
    },
    square4d: {
      id: "square4d",
      label: "Square 4D",
      rule: "Every whole number (Lagrange, SOURCES.md).",
      note: "4D square grid: squared distance x^2 + y^2 + z^2 + w^2.",
    },
  });

  function latticeSieve(kind, limit) {
    const max = Math.max(2, Math.floor(Number(limit) || 200));
    const meta = LATTICES[kind] || LATTICES.square2d;
    const seen = new Uint8Array(max + 1);
    const b = Math.ceil(Math.sqrt(max));
    if (meta.id === "square2d") {
      for (let x = 0; x <= b; x++) {
        for (let y = 0; y <= b; y++) {
          const s = x * x + y * y;
          if (s <= max) seen[s] = 1;
        }
      }
    } else if (meta.id === "honeycomb2d") {
      const hb = Math.ceil(Math.sqrt((4 * max) / 3)) + 1;
      for (let y = -hb; y <= hb; y++) {
        for (let x = -hb * 2; x <= hb * 2; x++) {
          const s = x * x + x * y + y * y;
          if (s >= 0 && s <= max) seen[s] = 1;
        }
      }
    } else if (meta.id === "cubic3d") {
      for (let x = 0; x <= b; x++) {
        const x2 = x * x;
        for (let y = x; y <= b && x2 + y * y <= max; y++) {
          const xy = x2 + y * y;
          for (let z = y; z <= b && xy + z * z <= max; z++) {
            seen[xy + z * z] = 1;
          }
        }
      }
    } else if (meta.id === "fcc3d") {
      const fb = Math.ceil(Math.sqrt(2 * max));
      const max2 = max * 2;
      for (let x = 0; x <= fb; x++) {
        const x2 = x * x;
        for (let y = x; y <= fb && x2 + y * y <= max2; y++) {
          const xy = x2 + y * y;
          for (let z = y; z <= fb && xy + z * z <= max2; z++) {
            if ((x + y + z) % 2 === 0) seen[(xy + z * z) / 2] = 1;
          }
        }
      }
    } else {
      for (let x = 0; x <= b; x++) {
        const x2 = x * x;
        for (let y = x; y <= b && x2 + y * y <= max; y++) {
          const xy = x2 + y * y;
          for (let z = y; z <= b && xy + z * z <= max; z++) {
            const xyz = xy + z * z;
            for (let w = z; w <= b && xyz + w * w <= max; w++) {
              seen[xyz + w * w] = 1;
            }
          }
        }
      }
    }
    const primes = primesUpTo(max);
    const reached = [];
    const missing = [];
    for (const p of primes) {
      if (seen[p]) reached.push(p);
      else missing.push(p);
    }
    const gaps = [];
    for (let k = 1; k <= Math.min(max, 80); k++) {
      if (!seen[k]) gaps.push(k);
    }
    return {
      kind: meta.id,
      label: meta.label,
      rule: meta.rule,
      note: meta.note,
      limit: max,
      primes,
      reached,
      missing,
      gaps: gaps.slice(0, 8),
    };
  }

  function ballVolume(dim) {
    const half = dim / 2;
    const gamma = dim === 1 ? 0.5 * Math.sqrt(Math.PI)
      : dim === 2 ? 1
      : dim === 3 ? (3 / 4) * Math.sqrt(Math.PI)
      : 2;
    return (Math.pow(Math.PI, half) / gamma) * Math.pow(0.5, dim);
  }

  const STACKING = (() => {
    const s1 = 1, s2 = Math.sqrt(3) / 2, s3 = Math.sqrt(2 / 3);
    const c1 = s1, c2 = c1 * s2, c3 = c2 * s3;
    const s4Shallow = Math.sqrt(5 / 8), s4Deep = 1 / Math.sqrt(2);
    return Object.freeze([
      Object.freeze({ dim: 1, name: "1D row", builtFrom: "A row of equal units", spacing: s1, density: ballVolume(1) / c1, status: "Proven" }),
      Object.freeze({ dim: 2, name: "2D honeycomb", builtFrom: "Rows set into the gaps below", spacing: s2, density: ballVolume(2) / c2, status: "Proven (Thue, Fejes Toth)" }),
      Object.freeze({ dim: 3, name: "3D FCC / HCP", builtFrom: "Honeycomb layers in the hollows", spacing: s3, density: ballVolume(3) / c3, status: "Proven (Hales)" }),
      Object.freeze({ dim: 4, name: "4D shallow hollows", builtFrom: "3D layers in shallow hollows", spacing: s4Shallow, density: ballVolume(4) / (c3 * s4Shallow), status: "The rule breaks here" }),
      Object.freeze({ dim: 4, name: "4D deep hollows (D4)", builtFrom: "3D layers in deep hollows (D4)", spacing: s4Deep, density: ballVolume(4) / (c3 * s4Deep), status: "Densest lattice (Korkine and Zolotarev; 2026 preprint unreviewed)" }),
    ]);
  })();

  const RODS_3D = Object.freeze({
    rods: Object.freeze({ label: "Parallel rods in 3D", density: HONEYCOMB, note: "Every slice across parallel rods is the 2D honeycomb: 90.69%." }),
    balls: Object.freeze({ label: "Equal balls in 3D (FCC)", density: FCC_SPACE, note: "Closest equal-ball stacking in space: 74.05%." }),
  });

  return Object.freeze({
    HONEYCOMB, FCC_SPACE, LATTICES, STACKING, RODS_3D,
    primesUpTo, firstPrimes, seriesFor, detrend, pearson, averageRanks, spearman,
    fakePrimesRun, coverLine, honeycombFillers, latticeSieve,
  });
})();
// ==== IDEAS END ====
