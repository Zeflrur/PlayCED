#!/usr/bin/env python3
# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Golden harness: runs a complete FDIP sweep in headless Chromium, deterministically, and returns everything
needed to prove a later engine gives identical results.

Why this exists: the 0.3.1 core functions read their settings straight from page elements and are global
functions, so the only faithful way to run them is the real host page. This harness
  * starts fdip_host.py in safe mode (plugins off, so no clumping changes the numbers),
  * fills the form controls from a plain dict,
  * replaces setTimeout with a stub so the whole sweep runs in one call (no wall-clock dependence),
  * wraps overlapsExisting and containsCircle to record a compact call stream.

Needs `playwright` + Chromium (a dev tool, not a runtime dependency). Used by tools/record_golden.py and tests.
"""
import hashlib
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Runs one sweep. cfg = { controls: {id: value}, customPolygon: [[x,y],...]|null, kernel: bool|null }.
RUN_JS = r"""
async (cfg) => {
  const set = (id, v) => {
    const el = document.getElementById(id);
    if (el.type === 'checkbox') el.checked = !!v; else el.value = String(v);
  };
  for (const [k, v] of Object.entries(Object.assign({ solveModeSelect: 'manual', stepDownCheck: true }, cfg.controls))) set(k, v);      // what the page began with when these runs were recorded
  if (cfg.customPolygon) customPolygon = cfg.customPolygon;
  if (cfg.kernel !== null && cfg.kernel !== undefined && window.FDIP && window.FDIP.kernel) window.FDIP.kernel.setEngine(cfg.kernel ? 'v2' : 'v1');

  const first = []; let nO = 0, nOT = 0, nC = 0, nCT = 0, total = 0;
  // A rolling 64-bit hash of the whole call stream (no storage, so millions of calls are fine).
  let h1 = 0x811c9dc5 | 0, h2 = 0x9e3779b9 | 0;
  const f64 = new Float64Array(1), u32 = new Uint32Array(f64.buffer);
  const feed = (x) => {
    f64[0] = x; const a = u32[0], b = u32[1];
    h1 = Math.imul(h1 ^ a, 16777619); h1 = Math.imul(h1 ^ b, 16777619);
    h2 = Math.imul(h2 ^ b, 0x85ebca6b); h2 = (h2 << 13) | (h2 >>> 19); h2 = Math.imul(h2 ^ a, 0xc2b2ae35);
  };
  const oO = window.overlapsExisting, oC = window.containsCircle;
  if (cfg.record !== false) {
    window.overlapsExisting = (u, x, y, r, ov) => {
      const res = oO(u, x, y, r, ov); nO++; if (res) nOT++; total++;
      feed(1); feed(x); feed(y); feed(r); feed(ov); feed(u.length); feed(res ? 1 : 0);
      if (first.length < 500) first.push('O|' + x + '|' + y + '|' + r + '|' + ov + '|' + u.length + '|' + (res ? 1 : 0));
      return res;
    };
    window.containsCircle = (x, y, r) => {
      const res = oC(x, y, r); nC++; if (res) nCT++; total++;
      feed(2); feed(x); feed(y); feed(r); feed(res ? 1 : 0);
      if (first.length < 500) first.push('C|' + x + '|' + y + '|' + r + '|' + (res ? 1 : 0));
      return res;
    };
  }
  const realST = window.setTimeout; let pending = null;
  window.setTimeout = (fn) => { pending = fn; return 1; };
  const realRender = window.renderAllViewports; window.renderAllViewports = () => {};
  let ticks = 0, error = null;
  try {
    document.getElementById('toggleRunBtn').click();
    while (running && pending && ticks < 5000000) { const f = pending; pending = null; f(); ticks++; }
  } catch (e) { error = String(e && e.message || e); }
  window.setTimeout = realST; window.renderAllViewports = realRender; window.overlapsExisting = oO; window.containsCircle = oC;

  const hex = (v) => (v >>> 0).toString(16).padStart(8, '0');
  const streamHash = cfg.record === false ? null : hex(h1) + hex(h2);
  const hashUnits = (units) => {
    let g1 = 0x811c9dc5 | 0, g2 = 0x9e3779b9 | 0;
    const ff = new Float64Array(1), uu = new Uint32Array(ff.buffer);
    const add = (x) => { ff[0] = x; const a = uu[0], b = uu[1];
      g1 = Math.imul(g1 ^ a, 16777619); g1 = Math.imul(g1 ^ b, 16777619);
      g2 = Math.imul(g2 ^ b, 0x85ebca6b); g2 = (g2 << 13) | (g2 >>> 19); g2 = Math.imul(g2 ^ a, 0xc2b2ae35); };
    for (const u of units) { add(u.x); add(u.y); add(u.r); add(u.gen); add(u.step); add(u.rad === undefined ? -1 : u.rad); add(u.ang === undefined ? -1 : u.ang); }
    return hex(g1) + hex(g2);
  };
  const attempts = sessions.map(s => ({
    id: s.id, offset: s.offset, eta: s.eta, rEff: s.rEff, outcome: s.outcome, status: s.status, stepK: s.stepK, done: s.done,
    unitCount: s.units.length,
    fillerCount: s.units.filter(u => u.gen !== 0).length,
    unitsHash: hashUnits(s.units),
    primary: s.units.filter(u => u.gen === 0).map(u => [u.x, u.y, u.r, u.step, u.rad === undefined ? null : u.rad, u.ang === undefined ? null : u.ang]),
    units: cfg.units === true ? s.units.map(u => [u.x, u.y, u.r, u.gen, u.step]) : undefined,
  }));
  return {
    error, ticks, attempts, banner: document.getElementById('statusBanner').textContent,
    leaderId: sessions[0] ? sessions[0].id : null,
    order: sessions.map(s => s.id),
    calls: { overlap: nO, overlapTrue: nOT, contains: nC, containsTrue: nCT, total, first, streamHash64: streamHash },
    engine: (window.FDIP && window.FDIP.kernel && window.FDIP.kernel.getEngine) ? window.FDIP.kernel.getEngine() : 'v1',
  };
}
"""


class HostSession:
    """Context manager: a safe-mode host server plus one Chromium page. Call run(cfg) for each sweep."""

    def __init__(self, safe_mode=True, env_extra=None):
        self.safe_mode = safe_mode
        self.env_extra = env_extra or {}

    def __enter__(self):
        from playwright.sync_api import sync_playwright
        env = dict(os.environ, FDIP_NO_BROWSER="1")
        if self.safe_mode:
            env["FDIP_SAFE_MODE"] = "1"
        env.update(self.env_extra)
        self.proc = subprocess.Popen([sys.executable, "-u", os.path.join(ROOT, "fdip_host.py")], cwd=ROOT, env=env,
                                     stdout=subprocess.PIPE, text=True)
        self.url = re.search(r"http://127\.0\.0\.1:\d+", self.proc.stdout.readline()).group(0)
        self._pw = sync_playwright().start()
        self.browser = self._pw.chromium.launch()
        self.page_errors = []
        return self

    def __exit__(self, *exc):
        try:
            self.browser.close()
            self._pw.stop()
        finally:
            self.proc.terminate()
            self.proc.wait(timeout=10)
            self.proc.stdout.close()

    @property
    def chromium_version(self):
        return self.browser.version

    def fresh_page(self):
        page = self.browser.new_page()
        page.on("pageerror", lambda e: self.page_errors.append(str(e)))
        page.goto(self.url)
        page.wait_for_function("window.FDIP && typeof sessions !== 'undefined'")
        return page

    def run(self, cfg):
        page = self.fresh_page()
        try:
            return page.evaluate(RUN_JS, cfg)
        finally:
            page.close()

    def evaluate(self, js, arg=None):
        """Run arbitrary JS on a fresh page (used by kernel tests)."""
        page = self.fresh_page()
        try:
            return page.evaluate(js, arg)
        finally:
            page.close()


def canonical_sha256(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
