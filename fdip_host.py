#!/usr/bin/env python3
# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
PlayCED - An FDIP Engine: Modular Host & Live Software Updater (fdip_host.py)
--------------------------------------------------------
Zero-dependency Python 3 host that runs the core FDIP Multi-Viewport Simulator
and dynamically loads modular plugins from a local `./plugins/` folder (or via
the built-in Software Updater modal) so new features can be added incrementally
without ever rewriting the core program.
"""

import http.server
import json
import os
import re
import socketserver
import sys
import threading
import webbrowser
from urllib.parse import urlparse

PLUGIN_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plugins")
# Safe mode (set by the launcher): serve the core simulator with no plugins.
VERSION = "0.5.0"
PRODUCT_NAME = "PlayCED"                      # short form (logo, headers)
PRODUCT_DESCRIPTOR = "An FDIP Engine"           # full form is PRODUCT_NAME + " - " + PRODUCT_DESCRIPTOR
PRODUCT_FULL = PRODUCT_NAME + " - " + PRODUCT_DESCRIPTOR
SAFE_MODE = bool(os.environ.get("FDIP_SAFE_MODE"))

# --- Local-only request guard -------------------------------------------------
# These servers only ever talk to the page they serve on 127.0.0.1. Rejecting any
# other Host/Origin stops "drive-by" requests from other websites you may have
# open in the same browser (and DNS-rebinding tricks) from installing plugins.
MAX_BODY_BYTES = 2 * 1024 * 1024
_LOCAL_HOSTNAMES = ("127.0.0.1", "localhost")


def request_is_local(headers):
    host = headers.get("Host") or ""
    if host.rsplit(":", 1)[0] not in _LOCAL_HOSTNAMES:
        return False
    origin = headers.get("Origin")
    return origin is None or origin == "http://" + host


def safe_plugin_name(raw):
    name = re.sub(r"[^a-zA-Z0-9_-]", "_", str(raw or "")).strip("_")[:80]
    return name or "plugin"


def is_tombstone(code):
    """Files the UI 'deletes' by overwriting them with a marker comment."""
    head = (code or "").lstrip()[:40]
    return head.startswith("// Deleted") or head.startswith("// removed")


HTML_APP = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>@@PRODUCT_FULL@@: Modular Host &amp; Software Updater</title>
<style>
  :root {
    --bg: #0f172a; --panel: #1e293b; --border: #334155;
    --text: #f8fafc; --muted: #94a3b8; --accent: #38bdf8;
    --green: #22c55e; --purple: #a855f7; --red: #ef4444; --amber: #f59e0b;
  }
  * { box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
  body { margin: 0; background: var(--bg); color: var(--text); display: flex; height: 100vh; overflow: hidden; }
  #sidebar {
    width: 365px; background: var(--panel); border-right: 1px solid var(--border);
    padding: 12px; overflow-y: auto; display: flex; flex-direction: column; gap: 8px;
  }
  h1 { font-size: 16px; margin: 0 0 2px 0; color: var(--accent); }
  .card { background: #0f172a88; border: 1px solid var(--border); border-radius: 8px; padding: 9px; }
  .card-title { font-size: 11px; font-weight: 700; text-transform: uppercase; color: var(--muted); margin-bottom: 6px; letter-spacing: 0.04em; }
  .row { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 5px; }
  label { font-size: 12px; color: var(--text); }
  select, input[type="text"], input[type="number"], textarea {
    background: #0f172a; color: var(--text); border: 1px solid var(--border);
    border-radius: 5px; padding: 4px 7px; font-size: 12px;
  }
  input[type="number"] { width: 84px; text-align: right; color-scheme: dark; }
  input[type="number"]::-webkit-inner-spin-button { margin-left: 10px; }
  input[type="text"], textarea { width: 100%; font-family: monospace; }
  input[type="range"] { width: 100%; accent-color: var(--accent); cursor: pointer; }
  button {
    background: #334155; color: var(--text); border: 1px solid #475569;
    border-radius: 6px; padding: 6px 10px; font-size: 12px; font-weight: 600; cursor: pointer;
  }
  button:hover { background: #475569; }
  button.primary { background: var(--accent); color: #0f172a; border: none; }
  button.primary.running { background: var(--red); color: #fff; }
  button.success { background: var(--green); color: #052e16; border: none; }
  button.amber { background: var(--amber); color: #1c1917; border: none; }
  .btn-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
  #main { flex: 1; display: flex; flex-direction: column; position: relative; overflow: hidden; }
  #topbar {
    background: var(--panel); border-bottom: 1px solid var(--border);
    padding: 8px 14px; display: flex; justify-content: space-between; align-items: center; font-size: 12px; gap: 10px;
  }
  #statusBanner { font-weight: 600; color: var(--accent); }
  #metricsBanner { font-family: monospace; font-size: 11px; color: #e2e8f0; }
  #pluginToolbar { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
  #completionPrompt {
    display: none; background: #052e16; border-bottom: 2px solid var(--green);
    padding: 9px 14px; align-items: center; justify-content: space-between; gap: 10px;
  }
  #completionPrompt.show { display: flex; }
  #viewportGrid {
    flex: 1; padding: 12px; display: grid; gap: 10px; overflow-y: auto;
    grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); align-content: start;
  }
  .attempt-card {
    background: #090d16; border: 2px solid var(--border); border-radius: 8px;
    display: flex; flex-direction: column; overflow: hidden;
  }
  .attempt-card.leader { border-color: var(--green); box-shadow: 0 0 14px rgba(34,197,94,0.35); }
  .attempt-card.overtaken { border-color: var(--red); box-shadow: 0 0 10px rgba(239,68,68,0.25); }
  .attempt-header {
    background: #1e293b; padding: 5px 9px; font-size: 11px;
    display: flex; justify-content: space-between; align-items: center;
  }
  .attempt-badge { padding: 1px 6px; border-radius: 4px; font-weight: 700; font-size: 10px; }
  .badge-leader { background: #14532d; color: #86efac; }
  .badge-overtaken { background: #7f1d1d; color: #fca5a5; }
  .badge-testing { background: #1e3a8a; color: #93c5fd; }
  .attempt-canvas { width: 100%; height: 240px; display: block; cursor: crosshair; }   /* height is refined by script */
  .modal-backdrop {
    display: none; position: fixed; inset: 0; background: #000000aa;
    align-items: center; justify-content: center; z-index: 50;
  }
  .modal-backdrop.open { display: flex; }
  .modal {
    background: var(--panel); border: 1px solid var(--border); border-radius: 10px;
    width: 820px; max-width: 95vw; max-height: 88vh; display: flex; flex-direction: column; padding: 16px; gap: 10px; overflow-y: auto;
  }
  .modal pre {
    background: #090d16; border: 1px solid var(--border); border-radius: 6px;
    padding: 10px; overflow: auto; max-height: 360px; font-size: 12px; color: #e2e8f0; margin: 0;
  }
  .hint { font-size: 11px; color: var(--muted); }
</style>
</head>
<body>

<div id="sidebar">
  <div>
    <h1>@@PRODUCT_NAME@@ Modular Host</h1>
    <div class="hint">Offline packing engine with live plugins</div>
    <div class="hint"><a id="fdipAboutLink" href="#about" style="color:#38bdf8;text-decoration:none;">About</a></div>
  </div>

  <div class="card">
    <div class="card-title">1. Multi-Viewport &amp; Execution</div>
    <div class="row">
      <label>Visible Viewports (N)</label>
      <input type="number" id="viewportCountNum" value="1" min="1" max="16" step="1" />
    </div>
    <div class="row">
      <label>Solve Mode</label>
      <select id="solveModeSelect">
        <option value="manual" selected>Manual (Fixed R, r0, N)</option>
        <option value="fill">Fill Container (Max Units)</option>
        <option value="fit">Fit Units (Smallest Container)</option>
      </select>
    </div>
    <div class="row">
      <label>Execution Mode</label>
      <select id="execModeSelect">
        <option value="sequential">Sequential (One After Another)</option>
        <option value="parallel">Concurrent Batch (N Side-by-Side)</option>
      </select>
    </div>
    <div class="row">
      <label>Total Offset Attempts</label>
      <input type="number" id="maxAttemptsNum" value="6" min="1" max="100" step="1" />
    </div>
    <div class="row">
      <label>Offset Step Jitter</label>
      <input type="number" id="offsetStepNum" value="0.18" min="0.01" max="2.0" step="0.01" />
    </div>
  </div>

  <div class="card">
    <div class="card-title">2. Boundary &amp; Image Tracer</div>
    <div class="row">
      <label><input type="checkbox" id="enforceBoundaryCheck" checked /> Enforce Outer Boundary Clip</label>
    </div>
    <div class="row">
      <label>Container Shape</label>
      <select id="shapeSelect">
        <option value="circle">Circle</option>
        <option value="square">Square</option>
        <option value="hexagon">Hexagon</option>
        <option value="custom">Custom Traced Polygon</option>
      </select>
    </div>
    <div class="row">
      <label><input type="checkbox" id="drawToggle" /> Click-to-Draw Polygon</label>
      <button id="clearPolyBtn" style="padding:3px 7px;">Clear Trace</button>
    </div>
    <div class="row">
      <label>Trace PNG / JPG</label>
      <input type="file" id="bgFileInput" accept="image/png, image/jpeg, image/webp" style="width:180px; font-size:11px;" />
    </div>
    <div class="row">
      <label>Image Opacity</label>
      <input type="range" id="bgOpacity" min="0" max="1" step="0.05" value="0.35" style="width:140px;" />
      <button id="clearBgBtn" style="padding:3px 6px; font-size:11px;">Hide</button>
    </div>
  </div>

  <div class="card">
    <div class="card-title">3. Dimensions &amp; Auto-Scaling</div>
    <div class="row">
      <label>Outer Reference Radius (R_out)</label>
      <input type="number" id="outerRNum" value="160" step="1" />
    </div>
    <input type="range" id="outerRSlider" min="40" max="400" step="1" value="160" />

    <div class="row" style="margin-top:5px;">
      <label>Inner Unit Radius (r0)</label>
      <input type="number" id="innerRNum" value="16" step="0.5" />
    </div>
    <input type="range" id="innerRSlider" min="3" max="80" step="0.5" value="16" />

    <div class="row" style="margin-top:5px;">
      <label>Target Inner Units (N)</label>
      <input type="number" id="targetNNum" value="55" step="1" />
    </div>
    <input type="range" id="targetNSlider" min="1" max="300" step="1" value="55" />
  </div>

  <div class="card">
    <div class="card-title">4. Overlap &amp; Formula</div>
    <div class="row">
      <label><input type="checkbox" id="strictOverlap" checked /> Strict Tangent (0)</label>
      <div>
        <select id="overlapMode" disabled>
          <option value="ratio">ratio</option>
          <option value="units">units</option>
        </select>
        <input type="number" id="overlapNum" value="0" step="0.05" disabled style="width:58px;" />
      </div>
    </div>
    <input type="range" id="overlapSlider" min="-1" max="1" step="0.05" value="0" disabled />

    <div class="row" style="margin-top:6px;">
      <label>Placement Mode</label>
      <select id="placementMode">
        <option value="tangent">Tangent-Contact Snap</option>
        <option value="raw">Raw Formula Coordinates</option>
      </select>
    </div>
    <div class="row">
      <label>Growth Pattern</label>
      <select id="formulaPreset">
        <option value="swirl">Swirl (Golden Angle tau/phi^2)</option>
        <option value="branch">Branch (Hexagonal Shells)</option>
        <option value="wave">Wave (Harmonic Radial)</option>
        <option value="linear">Linear (Radial Rings)</option>
        <option value="log">Logarithmic Spiral</option>
        <option value="lava_lamp">Lava Lamp (Chaotic Flow)</option>
      </select>
    </div>
    <label>r(n) Expression</label>
    <input type="text" id="rExprInput" value="r_step * sqrt(n + offset)" style="margin-bottom:4px;" />
    <label>theta(n) Expression</label>
    <input type="text" id="thetaExprInput" value="n * tau / (phi ** 2) + offset * tau" />
  </div>

  <div class="card">
    <div class="card-title">5. Hardware Feed &amp; Options</div>
    <div class="row">
      <label>Hardware Preset</label>
      <select id="hardwarePreset">
        <option value="mobile">Mobile / Low-Power</option>
        <option value="laptop" selected>Laptop / Steam Deck</option>
        <option value="workstation">Workstation / HPC</option>
      </select>
    </div>
    <div class="row"><label><input type="checkbox" id="topSeedCheck" checked /> Start Seed at Top (when Bounded)</label></div>
    <div class="row"><label><input type="checkbox" id="stepDownCheck" checked /> Gen-1 Interstitial Step-Down Fill</label></div>
  </div>

  <div class="btn-grid">
    <button id="toggleRunBtn" class="primary">Start Sweep</button>
    <button id="openLogBtn">Attempt Ledger</button>
  </div>
</div>

<div id="main">
  <div id="topbar">
    <div>
      <div id="statusBanner">Ready &mdash; Core Host Loaded.</div>
      <div id="metricsBanner">Best &eta;: 0.00% | Completed: 0/6</div>
    </div>
    <div id="pluginToolbar">
      <button id="openUpdaterBtn" class="amber">Software Updater / Plugins (<span id="pluginCount">0</span>)</button>
    </div>
  </div>

  <div id="completionPrompt">
    <div>
      <strong style="color:#86efac;">Sweep Complete!</strong>
      <span id="promptSummaryText" style="font-size:12px; margin-left:8px;"></span>
    </div>
    <div id="promptActions" style="display:flex; gap:8px;">
      <button id="dismissPromptBtn">Dismiss</button>
    </div>
  </div>

  <div id="runBar" style="display:none; gap:12px; align-items:center; justify-content:flex-end; padding:8px 12px 0;">
      <span id="staleNote" style="color:#f59e0b; font-size:13px;"></span>
      <button type="button" id="clearResultsBtn">Clear sweep results</button>
    </div>
    <div id="viewportGrid"></div>
</div>

<!-- Attempt Ledger Modal -->
<div id="logModal" class="modal-backdrop">
  <div class="modal">
    <div class="row">
      <h2 style="margin:0; font-size:15px; color:var(--accent);">Compressed Attempt &amp; Breach Ledger</h2>
      <div>
        <button id="clearLogBtn" style="margin-right:6px;">Clear</button>
        <button id="closeLogBtn">Close</button>
      </div>
    </div>
    <pre id="logContent">No runs logged yet.</pre>
  </div>
</div>

<!-- Software Updater / Plugin Installer Modal -->
<div id="updaterModal" class="modal-backdrop">
  <div class="modal">
    <div class="row">
      <h2 style="margin:0; font-size:15px; color:var(--amber);">@@PRODUCT_NAME@@ Modular Software Updater &amp; Feature Drop-In</h2>
      <button id="closeUpdaterBtn">Close</button>
    </div>
    <div class="hint">
      Add new theorized features, analysis modals, or custom growth formulas as lightweight plugins without modifying the core simulator.
      Plugins are saved to <code>./plugins/</code> and auto-load every time you launch <code>fdip_host.py</code>.
    </div>
    <div class="row">
      <label>Plugin Module Name (e.g. <code>step2a_results</code>)</label>
      <input type="text" id="pluginNameInput" placeholder="my_feature_update" style="width:240px;" />
      <button id="reloadPluginsBtn">Reload ./plugins/</button>
    </div>
    <label>Paste Update / Feature Plugin Code (JS via <code>window.FDIP</code> API):</label>
    <textarea id="pluginCodeInput" rows="10" placeholder="// Paste plugin update code here and click Install & Apply Update..."></textarea>
    <div class="row">
      <span id="updaterStatus" class="hint">Installed plugins: none</span>
      <button id="installPluginBtn" class="success">Install &amp; Apply Update</button>
    </div>
  </div>
</div>

<!-- Dynamic Plugin Modal Container -->
<div id="pluginModalBackdrop" class="modal-backdrop">
  <div class="modal" id="pluginModalBody"></div>
</div>

<script>
const TAU = 2 * Math.PI;
const PHI = (1 + Math.sqrt(5)) / 2;

const PRESETS = {
  swirl: ["r_step * sqrt(n + offset)", "n * tau / (phi ** 2) + offset * tau"],
  branch: ["r_step * (1 + floor((n + offset) / 6))", "(n % 6) * (tau / 6) + 0.25 * floor(n / 6) + offset * tau"],
  wave: ["0.92 * r_step * sqrt(n) + 0.25 * r_step * sin(n * 0.7 + offset * tau)", "n * tau / (phi ** 2) + offset"],
  linear: ["r_step * (1 + floor(n / 8))", "(n % 8) * (tau / 8) + offset * tau"],
  log: ["r_step * exp(0.035 * (n + offset))", "n * 0.65 + offset * tau"],
  lava_lamp: ["0.95 * r_step * sqrt(n) * (1 + 0.15 * sin(n * 1.9 + offset * tau))", "n * 2.39996 + 0.4 * cos(n + offset)"]
};

const HARDWARE = {
  mobile: { batchSize: 6, delayMs: 22, maxSteps: 1200 },
  laptop: { batchSize: 18, delayMs: 10, maxSteps: 3500 },
  workstation: { batchSize: 60, delayMs: 2, maxSteps: 12000 }
};

let customPolygon = [];
let bgImage = null;
let sessions = [];
let checkpoints = [];
let running = false;
let timerId = null;
let leaderSessionId = null;
let nextAttemptIdx = 1;
let totalAttempts = 6;

// --- Public Plugin Extensibility API (window.FDIP) ---
const pluginHooks = { onSweepComplete: [] };
// The run being shown keeps the settings it was started with, so changing controls never redraws old results.
const RUN_CONTROLS = ["shapeSelect", "outerRNum", "enforceBoundaryCheck", "innerRNum", "targetNNum", "solveModeSelect",
  "strictOverlap", "overlapMode", "overlapNum", "rExprInput", "tExprInput"];
let runRecord = null;
function ctl(id) { return (runRecord && runRecord.controls[id]) || document.getElementById(id); }
function shownPolygon() { return runRecord ? runRecord.polygon : customPolygon; }
function liveSignature() {
  return JSON.stringify([RUN_CONTROLS.map(id => { const e = document.getElementById(id); return e ? [e.value, !!e.checked] : null; }), customPolygon]);
}
function captureRun() {
  const controls = {};
  RUN_CONTROLS.forEach(id => { const e = document.getElementById(id); if (e) controls[id] = { value: e.value, checked: !!e.checked }; });
  return { controls, polygon: customPolygon.map(v => v.slice()), asked: liveSignature() };
}
function refreshRunBar() {
  document.getElementById("runBar").style.display = runRecord ? "flex" : "none";
  document.getElementById("staleNote").textContent = runRecord && runRecord.asked !== liveSignature() ? "Showing last run. Settings changed." : "";
}
function clearResults(message) {
  running = false; if (timerId) clearTimeout(timerId);
  if (fitHandle) { fitHandle.cancel(); fitHandle = null; }
  runRecord = null; leaderSessionId = null;
  const btn = document.getElementById("toggleRunBtn");
  btn.textContent = "Start Sweep"; btn.classList.remove("running");
  document.getElementById("completionPrompt").classList.remove("show");
  document.getElementById("statusBanner").textContent = message || "Results cleared. Ready.";
  document.getElementById("metricsBanner").textContent = "Best \u03b7: 0.00% | Completed: 0";
  buildIdleViewports(); refreshRunBar();
}

window.FDIP = {
  TAU, PHI, PRESETS,
  getSessions: () => sessions,
  getLeader: () => sessions[0] || null,
  getCheckpoints: () => checkpoints,
  // Rendering helpers shared with plugins (see renderLayout above).
  getContainerOutline: () => getContainerOutline(),
  renderLayout: (cvs, layout, opts) => renderLayout(cvs, layout, opts),
  fitCanvas: (cvs) => fitCanvasToCss(cvs),
  watchCanvas: (cvs, fn) => watchCanvas(cvs, fn),
  layoutPrefs: { showRTheo: false },   // shared view preferences (e.g. the optional R_theo ring)
  getConfig: () => ({
    R: parseFloat(ctl("outerRNum").value) || 160,
    r0: parseFloat(ctl("innerRNum").value) || 16,
    targetN: parseInt(ctl("targetNNum").value) || 55,
    bounded: ctl("enforceBoundaryCheck").checked,
    shape: ctl("shapeSelect").value,
    solveMode: (ctl("solveModeSelect") || {}).value || "manual",
    rExpr: ctl("rExprInput").value,
    thetaExpr: document.getElementById("thetaExprInput").value,
    customPolygon: shownPolygon()
  }),
  registerFormula: (key, label, rExpr, thetaExpr) => {
    PRESETS[key] = [rExpr, thetaExpr];
    const sel = document.getElementById("formulaPreset");
    if (![...sel.options].some(o => o.value === key)) {
      const opt = document.createElement("option");
      opt.value = key; opt.textContent = label;
      sel.appendChild(opt);
    }
  },
  addToolbarButton: (label, onClick, className = "") => {
    const btn = document.createElement("button");
    btn.textContent = label;
    btn.dataset.fdipLabel = label;
    if (className) btn.className = className;
    btn.addEventListener("click", onClick);
    const bar = document.getElementById("pluginToolbar");
    // Re-registering the same label (e.g. after a hot reload) replaces the old button.
    const old = Array.from(bar.children).find(b => b.dataset && b.dataset.fdipLabel === label);
    if (old) old.replaceWith(btn); else bar.appendChild(btn);
    return btn;
  },
  addCompletionAction: (label, onClick, className = "success") => {
    const btn = document.createElement("button");
    btn.textContent = label;
    if (className) btn.className = className;
    btn.dataset.fdipLabel = label;
    btn.addEventListener("click", onClick);
    const bar = document.getElementById("promptActions");
    const old = Array.from(bar.children).find(b => b.dataset && b.dataset.fdipLabel === label);
    if (old) old.replaceWith(btn); else bar.insertBefore(btn, document.getElementById("dismissPromptBtn"));
    return btn;
  },
  // `key` lets a plugin name its hook; by default the function's source is the key,
  // so a hot-reloaded plugin replaces its old hook instead of running twice.
  onSweepComplete: (fn, key) => {
    const k = key || String(fn);
    const list = pluginHooks.onSweepComplete;
    const i = list.findIndex(h => h._fdipKey === k);
    fn._fdipKey = k;
    if (i >= 0) list[i] = fn; else list.push(fn);
  },
  openPluginModal: (htmlContent) => {
    const body = document.getElementById("pluginModalBody");
    body.innerHTML = htmlContent;
    document.getElementById("pluginModalBackdrop").classList.add("open");
  },
  closePluginModal: () => {
    document.getElementById("pluginModalBackdrop").classList.remove("open");
  },
  containsCircle: (x, y, r) => containsCircle(x, y, r),          // current container, boundary rule included
  getAllowedOverlapUnits: (r0) => getAllowedOverlapUnits(r0),    // > 0 overlap allowed, < 0 gap required
  theoreticalMinRadius: (N, r0) => r0 * (Math.sqrt(N / ((TAU / 2) / Math.sqrt(12))) + 0.5),
  // R_theo for a finished layout. Gen-1 interstitial units are much smaller than the primary units, so
  // counting every unit as full-size wildly overestimates the radius; use the area-equivalent count of
  // full-size units instead: N_eq = sum(r^2) / r_primary^2.
  theoreticalRadiusFor: (units) => {
    if (!units || !units.length) return 0;
    let r0 = 0;
    for (const u of units) r0 = Math.max(r0, u.r);
    if (r0 <= 0) return 0;
    let nEq = 0;
    for (const u of units) nEq += (u.r * u.r) / (r0 * r0);
    return FDIP.theoreticalMinRadius(nEq, r0);
  }
};

function bindAutoScale(numId, sliderId, isInt) {
  const numEl = document.getElementById(numId);
  const sldEl = document.getElementById(sliderId);
  numEl.addEventListener("input", () => {
    let v = parseFloat(numEl.value);
    if (isNaN(v) || v <= 0) return;
    if (isInt) v = Math.round(v);
    if (v > parseFloat(sldEl.max)) sldEl.max = isInt ? Math.ceil(v * 1.5) : (v * 1.5).toFixed(1);
    if (v < parseFloat(sldEl.min)) sldEl.min = isInt ? Math.max(1, Math.floor(v * 0.5)) : Math.max(0.5, v * 0.5).toFixed(1);
    sldEl.value = v;
    syncOverlapLimits();
    renderAllViewports();
  });
  sldEl.addEventListener("input", () => {
    let v = parseFloat(sldEl.value);
    numEl.value = isInt ? Math.round(v) : v;
    syncOverlapLimits();
    renderAllViewports();
  });
}

bindAutoScale("outerRNum", "outerRSlider", true);
bindAutoScale("innerRNum", "innerRSlider", false);
bindAutoScale("targetNNum", "targetNSlider", true);

function syncOverlapLimits() {
  const strict = document.getElementById("strictOverlap").checked;
  const modeEl = document.getElementById("overlapMode");
  const numEl = document.getElementById("overlapNum");
  const sldEl = document.getElementById("overlapSlider");
  const r0 = Math.max(0.5, parseFloat(document.getElementById("innerRNum").value) || 16);
  const minBound = modeEl.value === "ratio" ? -1.0 : -r0;
  const maxBound = modeEl.value === "ratio" ? 1.0 : r0;
  if (strict) {
    modeEl.disabled = true; numEl.disabled = true; sldEl.disabled = true;
    numEl.value = 0; sldEl.value = 0; return;
  }
  modeEl.disabled = false; numEl.disabled = false; sldEl.disabled = false;
  let cur = parseFloat(numEl.value);
  if (isNaN(cur)) cur = 0;
  if (cur > maxBound) cur = maxBound;
  if (cur < minBound * 2) cur = minBound * 2;
  sldEl.min = Math.min(minBound, cur);
  sldEl.max = maxBound;
  numEl.value = cur;
  sldEl.value = cur;
}

document.getElementById("strictOverlap").addEventListener("change", syncOverlapLimits);
document.getElementById("overlapMode").addEventListener("change", syncOverlapLimits);
document.getElementById("overlapNum").addEventListener("input", syncOverlapLimits);
document.getElementById("overlapSlider").addEventListener("input", () => {
  document.getElementById("overlapNum").value = document.getElementById("overlapSlider").value;
});

document.getElementById("formulaPreset").addEventListener("change", (e) => {
  const pair = PRESETS[e.target.value];
  if (pair) {
    document.getElementById("rExprInput").value = pair[0];
    document.getElementById("thetaExprInput").value = pair[1];
  }
});

document.getElementById("bgFileInput").addEventListener("change", (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = (ev) => {
    const img = new Image();
    img.onload = () => { bgImage = img; renderAllViewports(); };
    img.src = ev.target.result;
  };
  reader.readAsDataURL(file);
});

document.getElementById("bgOpacity").addEventListener("input", renderAllViewports);
document.getElementById("clearBgBtn").addEventListener("click", () => { bgImage = null; renderAllViewports(); });
document.getElementById("clearPolyBtn").addEventListener("click", () => { customPolygon = []; renderAllViewports(); });
document.getElementById("shapeSelect").addEventListener("change", renderAllViewports);
document.getElementById("enforceBoundaryCheck").addEventListener("change", renderAllViewports);
document.getElementById("viewportCountNum").addEventListener("change", () => { if (!running) buildIdleViewports(); });

function getAllowedOverlapUnits(r0) {
  if (ctl("strictOverlap").checked) return 0;
  const mode = ctl("overlapMode").value;
  const val = parseFloat(ctl("overlapNum").value) || 0;
  return mode === "ratio" ? Math.max(-2.0, Math.min(1.0, val)) * r0 : Math.max(-2.0 * r0, Math.min(r0, val));
}

function getContainerVertices(shape, R) {
  if (shape === "custom" && shownPolygon().length >= 3) return shownPolygon();
  if (shape === "square") return [[-R, -R], [R, -R], [R, R], [-R, R]];
  if (shape === "hexagon") {
    const pts = [];
    for (let k = 0; k < 6; k++) pts.push([R * Math.cos(k * TAU / 6), R * Math.sin(k * TAU / 6)]);
    return pts;
  }
  return null;
}

function distToSegment(px, py, ax, ay, bx, by) {
  const vx = bx - ax, vy = by - ay, wx = px - ax, wy = py - ay;
  const c1 = vx * wx + vy * wy;
  if (c1 <= 0) return Math.hypot(px - ax, py - ay);
  const c2 = vx * vx + vy * vy;
  if (c2 <= c1) return Math.hypot(px - bx, py - by);
  const b = c1 / c2;
  return Math.hypot(px - (ax + b * vx), py - (ay + b * vy));
}

function containsCircle(x, y, unitR) {
  if (!ctl("enforceBoundaryCheck").checked) return true;
  const shape = ctl("shapeSelect").value;
  const R = parseFloat(ctl("outerRNum").value) || 160;
  if (shape === "circle") return Math.hypot(x, y) + unitR <= R + 1e-6;
  if (shape === "square") return Math.abs(x) <= (R - unitR) + 1e-6 && Math.abs(y) <= (R - unitR) + 1e-6;
  const verts = getContainerVertices(shape, R);
  if (!verts || verts.length < 3) return Math.hypot(x, y) + unitR <= R;
  let inside = false;
  for (let i = 0, j = verts.length - 1; i < verts.length; j = i++) {
    const xi = verts[i][0], yi = verts[i][1], xj = verts[j][0], yj = verts[j][1];
    if (((yi > y) !== (yj > y)) && (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi)) inside = !inside;
  }
  if (!inside) return false;
  for (let i = 0; i < verts.length; i++) {
    const a = verts[i], b = verts[(i + 1) % verts.length];
    if (distToSegment(x, y, a[0], a[1], b[0], b[1]) < unitR - 1e-6) return false;
  }
  return true;
}

function containerArea() {
  const shape = ctl("shapeSelect").value;
  const R = parseFloat(ctl("outerRNum").value) || 160;
  if (shape === "circle") return 0.5 * TAU * R * R;
  if (shape === "square") return 4 * R * R;
  const verts = getContainerVertices(shape, R);
  if (!verts || verts.length < 3) return 0.5 * TAU * R * R;
  let s = 0;
  for (let i = 0; i < verts.length; i++) {
    const a = verts[i], b = verts[(i + 1) % verts.length];
    s += a[0] * b[1] - b[0] * a[1];
  }
  return Math.abs(s) * 0.5;
}

function computeEnclosingRadius(units) {
  if (units.length === 0) return 0;
  let cx = 0, cy = 0;
  for (const u of units) { cx += u.x; cy += u.y; }
  cx /= units.length; cy /= units.length;
  let maxR = 0;
  for (const u of units) maxR = Math.max(maxR, Math.hypot(u.x - cx, u.y - cy) + u.r);
  return maxR;
}

function computeSessionEfficiency(units) {
  const bounded = ctl("enforceBoundaryCheck").checked;
  let packed = 0;
  for (const u of units) packed += 0.5 * TAU * u.r * u.r;
  if (bounded) {
    const cArea = containerArea();
    return cArea > 0 ? packed / cArea : 0;
  }
  const rEff = computeEnclosingRadius(units);
  const hullArea = 0.5 * TAU * rEff * rEff;
  return hullArea > 0 ? packed / hullArea : 0;
}

function overlapsExisting(units, x, y, r, overlapUnits) {
  for (let i = 0; i < units.length; i++) {
    const u = units[i];
    if (Math.hypot(x - u.x, y - u.y) < (r + u.r) - overlapUnits - 1e-5) return true;
  }
  return false;
}

function findTopSeed(r0) {
  if (!ctl("enforceBoundaryCheck").checked) return [0, 0];
  const R = parseFloat(ctl("outerRNum").value) || 160;
  for (let y = R - r0; y >= -R + r0; y -= 1.0) {
    if (containsCircle(0, y, r0)) return [0, y];
    for (let dx = 1.0; dx <= R; dx += 1.0) {
      if (containsCircle(-dx, y, r0)) return [-dx, y];
      if (containsCircle(dx, y, r0)) return [dx, y];
    }
  }
  return null;
}

function snapToTangent(units, targetX, targetY, r0, overlapUnits) {
  if (units.length === 0) return null;
  const anchor = units[units.length - 1];
  const baseAng = Math.atan2(targetY - anchor.y, targetX - anchor.x);
  const pool = units.slice(-14).reverse();
  for (let p = 0; p < pool.length; p++) {
    const ref = pool[p];
    const touchDist = Math.max(0.5, (ref.r + r0) - overlapUnits);
    const candidates = [];
    for (let i = 0; i < 48; i++) {
      const sign = (i % 2 === 0) ? 1 : -1;
      const offset = Math.floor((i + 1) / 2) * (TAU / 48) * sign;
      const ang = baseAng + offset;
      const cx = ref.x + touchDist * Math.cos(ang);
      const cy = ref.y + touchDist * Math.sin(ang);
      if (!containsCircle(cx, cy, r0) || overlapsExisting(units, cx, cy, r0, overlapUnits)) continue;
      candidates.push({ score: Math.hypot(cx - targetX, cy - targetY) - cy * 0.2, cx, cy });
    }
    if (candidates.length > 0) {
      candidates.sort((a, b) => a.score - b.score);
      return [candidates[0].cx, candidates[0].cy];
    }
  }
  return null;
}

function evalCustomFormula(expr, n, rStep, r0, R, offset) {
  const fn = new Function(
    "n", "k", "r_step", "r0", "R", "offset", "tau", "pi", "phi", "sin", "cos", "tan", "sqrt", "log", "exp", "abs", "floor", "ceil", "PI", "TAU", "PHI",
    "return (" + expr + ");"
  );
  return fn(n, n, rStep, r0, R, offset, TAU, Math.PI, PHI, Math.sin, Math.cos, Math.tan, Math.sqrt, Math.log, Math.exp, Math.abs, Math.floor, Math.ceil, Math.PI, TAU, PHI);
}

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
  function utf8Bytes(str) {
    const out = new Array();
    for (let i = 0; i < str.length; i++) {
      let c = str.charCodeAt(i);
      if (c < 0x80) out.push(c);
      else if (c < 0x800) out.push(0xc0 | (c >> 6), 0x80 | (c & 0x3f));
      else if ((c & 0xfc00) === 0xd800 && i + 1 < str.length && (str.charCodeAt(i + 1) & 0xfc00) === 0xdc00) {
        c = 0x10000 + (((c & 0x3ff) << 10) | (str.charCodeAt(++i) & 0x3ff));
        out.push(0xf0 | (c >> 18), 0x80 | ((c >> 12) & 0x3f), 0x80 | ((c >> 6) & 0x3f), 0x80 | (c & 0x3f));
      } else {
        out.push(0xe0 | (c >> 12), 0x80 | ((c >> 6) & 0x3f), 0x80 | (c & 0x3f));
      }
    }
    return Uint8Array.from(out);
  }
  function sha256Bytes(bytes) {
    const bitLenHi = Math.floor((bytes.length * 8) / 0x100000000) >>> 0;
    const bitLenLo = (bytes.length * 8) >>> 0;
    const padLen = ((bytes.length + 9 + 63) >> 6) << 6;
    const buf = new Uint8Array(padLen);
    buf.set(bytes);
    buf.set(Uint8Array.of(0x80), bytes.length);
    const dv = new DataView(buf.buffer);
    dv.setUint32(padLen - 8, bitLenHi, false);
    dv.setUint32(padLen - 4, bitLenLo, false);
    let h0 = 0x6a09e667, h1 = 0xbb67ae85, h2 = 0x3c6ef372, h3 = 0xa54ff53a;
    let h4 = 0x510e527f, h5 = 0x9b05688c, h6 = 0x1f83d9ab, h7 = 0x5be0cd19;
    const w = new Uint32Array(64);
    for (let off = 0; off < padLen; off += 64) {
      for (let i = 0; i < 16; i++) w.set(Uint32Array.of(dv.getUint32(off + i * 4, false)), i);
      for (let i = 16; i < 64; i++) {
        const w15 = w.at(i - 15), w2 = w.at(i - 2);
        const s0 = ((w15 >>> 7) | (w15 << 25)) ^ ((w15 >>> 18) | (w15 << 14)) ^ (w15 >>> 3);
        const s1 = ((w2 >>> 17) | (w2 << 15)) ^ ((w2 >>> 19) | (w2 << 13)) ^ (w2 >>> 10);
        w.set(Uint32Array.of((w.at(i - 16) + s0 + w.at(i - 7) + s1) >>> 0), i);
      }
      let a = h0, b = h1, c = h2, d = h3, e = h4, f = h5, g = h6, h = h7;
      for (let i = 0; i < 64; i++) {
        const S1 = ((e >>> 6) | (e << 26)) ^ ((e >>> 11) | (e << 21)) ^ ((e >>> 25) | (e << 7));
        const ch = (e & f) ^ (~e & g);
        const temp1 = (h + S1 + ch + SHA256_K.at(i) + w.at(i)) >>> 0;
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
    function holesAllow(x, y, r, holes) {      // keep-out regions (disks only in this geometry)
      for (let i = 0; i < holes.length; i++) {
        const h = holes[i];
        if (h.kind !== "disk") throw new KernelError("UNSUPPORTED_CONTAINER", "default_circle_geometry supports disk holes only");
        const cx = h.params.center[0], cy = h.params.center[1], hr = h.params.R, m = h.margin || 0;
        if (!isNum(cx) || !isNum(cy) || !isNum(hr) || !isNum(m)) throw new KernelError("BAD_CONTAINER", "disk hole needs finite center, R and margin");
        if (hyp(x - cx, y - cy) < r + hr + m) return false;
      }
      return true;
    }

    function holeArea(c) {                     // holes are disjoint and inside by contract; wholly outside ones are ignored
      let a = 0;
      for (const h of c.holes || []) {
        if (c.kind === "disk" && hyp(h.params.center[0], h.params.center[1]) >= c.params.R + h.params.R) continue;
        a += Math.PI * h.params.R * h.params.R;
      }
      return a;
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
        if (c.holes) for (const h of c.holes) s = Math.min(s, hyp(x - h.params.center[0], y - h.params.center[1]) - (u.params.r + h.params.R + (h.margin || 0)));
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
          freeMeasure(c) { return Math.max(0, 0.5 * KTAU * c.params.R * c.params.R - holeArea(c)); },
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
            const net = (a) => Math.max(0, a - holeArea(c));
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


  // Fallback accept/reject tests for geometries that do not supply isSeparated / isContained.
  function separated(g, a, b, tol) {
    if (g.isSeparated) return g.isSeparated(a, b, tol);
    const eps = g.epsilon ? g.epsilon.pair : 0;
    return g.clearance(a, b) >= tol - eps;
  }
  function contained(g, u, c) {
    if (!c) return true;
    if (g.isContained) return g.isContained(u, c);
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
      if (n > 4096) { this.big.push(id); return; }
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
      if (total > 65536) { for (const id of this.entries.keys()) out.push(id); return out.sort((x, y) => x - y); }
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
    const scope = o.scope || "step";
    if (stage === "adjust" && scope !== "step" && scope !== "settle") throw new KernelError("BAD_STAGE", "adjust scope must be 'step' or 'settle'");
    // Re-registering an id replaces it, so a hot reload never duplicates a stage.
    stageRegistry[stage].set(o.id, { id: o.id, stage, order: o.order === undefined ? 100 : o.order, scope, handler, apiVersion: KERNEL_API, meta: o.meta || {}, trusted: !!builtin, optIn: !!builtin });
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
  function computeEta(g, units, container) {
    let packed = 0;
    for (const u of units) packed += g.measure(u);
    if (container) { const cArea = g.containers[container.kind].freeMeasure(container); return cArea > 0 ? packed / cArea : 0; }
    if (typeof g.enclosingMeasure === "function") { const m = g.enclosingMeasure(units); return m.area > 0 ? packed / m.area : 0; }
    return null;
  }
  function hashUnits(units) { return hash64(JSON.stringify(units.map(u => [u.id, u.coords, u.shape, u.params]))); }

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
    const strict = !!req.strict;
    const state = new RunState(g, limits);
    const disabled = new Set(), streak = new Map(), notes = Array.of();
    const recEv = !!req.recordEvents;
    const evLevel = (req.eventLevel === "verbose" || req.eventLevel === "standard") ? req.eventLevel : "minimal";
    const evList = Array.of();
    const emitEv = (type, stepN, data) => { if (recEv) evList.push({ attempt: attemptIndex, step: stepN, type, data }); };
    let n = isInt(cfg.firstN) ? cfg.firstN : 1;
    const progress = { step: 0, placed: 0, skipped: 0, rejectedStreak: 0, lastOutcome: "start", attemptIndex: attemptIndex, n: n, count: 0, terminal: false };
    let terminal = null, halted = null, pairChecks = 0, finished = false, rEff = null;

    const copyU = (u) => Object.freeze({ id: u.id, coords: Object.freeze(u.coords.slice()), orientation: u.orientation, shape: u.shape, params: Object.freeze(Object.assign({}, u.params)) });
    const copyM = (m) => Object.freeze(Object.assign({}, m));
    const bump = () => { if (++pairChecks > limits.maxPairChecks) throw new KernelError("PAIR_BUDGET", "more than " + limits.maxPairChecks + " pair checks in one run; reduce the unit count or use a smaller region"); };
    const margin = () => Math.max(0, tol) + (g.epsilon ? g.epsilon.pair : 0);
    function conflictIds(u, t, excludeId, firstOnly) {
      const ids = state.grid.query(g.bounds(u, Math.max(0, t) + (g.epsilon ? g.epsilon.pair : 0))), out = [];
      for (let i = 0; i < ids.length; i++) {
        const id = ids[i]; if (id === excludeId) continue;
        const o = state.unit(id); if (!o) continue;
        bump();
        if (!separated(g, o, u, t)) { out.push(id); if (firstOnly) return out; }
      }
      return out;
    }
    function mkView(stepN, ov, candId, trusted) {
      const v = {
        dim: g.dim, container: container, config: cfg, step: stepN, attemptIndex: attemptIndex, count: state.alive, geometry: g,
        unit: (id) => { const u = ov ? ov.unit(id) : state.unit(id); return u ? copyU(u) : undefined; },
        meta: (id) => { const m = ov ? ov.meta(id) : state.meta(id); return m ? copyM(m) : undefined; },
        neighbors: (u, mg) => state.grid.query(g.bounds(u, mg || 0)).filter(id => id !== candId),
        recent: (k) => state.recent(k),
        candidate: (candId === null || candId === undefined || !ov) ? null : { id: candId, unit: copyU(ov.unit(candId)), meta: copyM(ov.meta(candId)) },
      };
      if (trusted) v.internal = { g, state, container, tol, units: () => state.units(), conflicts: (u, t, ex, first) => conflictIds(u, t === undefined ? tol : t, ex, first), contained: (u) => contained(g, u, container) };
      return v;
    }
    function mkCtx(entry, stepN) {
      return { rng: makeRng(cfg.seed | 0, attemptIndex, stepN, entry.id), tolerance: tol, limits: limits, log: (code, data) => { notes.push({ code, stage: entry.id, data: data === undefined ? null : data }); } };
    }
    // Calls a handler. A KernelHalt stops the run. Any other error is recorded; three in a row disable the handler.
    function call(entry, view, ctx) {
      if (disabled.has(entry.id)) return {};
      try { const value = entry.handler(view, ctx); streak.set(entry.id, 0); return { value }; }
      catch (e) {
        if (e instanceof KernelHalt) throw e;
        if (strict) throw e;
        const c = (streak.get(entry.id) || 0) + 1; streak.set(entry.id, c); if (c >= 3) disabled.add(entry.id);
        notes.push({ code: "HANDLER_ERROR", stage: entry.id, message: String(e && e.message || e) });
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
      if (outcome === "placed") { progress.placed++; progress.rejectedStreak = 0; } else { progress.skipped++; progress.rejectedStreak++; }
      n++; progress.n = n; progress.count = state.alive;
      return { outcome, code: code || null, id: id === undefined ? null : id };
    }
    function runValidate(ov, candId, stepN) {
      const cand = ov.unit(candId), viol = [];
      if (container && !contained(g, cand, container)) {
        let sf = 0; try { sf = Math.max(0, -g.containerClearance(cand, container)); } catch (e) { sf = 0; }
        viol.push({ code: "OUTSIDE_CONTAINER", unitIds: [candId], shortfall: isNum(sf) ? sf : 0, severity: "hard" });
      }
      const bad = conflictIds(cand, tol, candId, false);
      if (bad.length) { const o = state.unit(bad[0]); const sf = Math.max(0, tol - g.clearance(o, cand)); viol.push({ code: "OVERLAP", unitIds: [candId].concat(bad), shortfall: isNum(sf) ? sf : 0, severity: "hard" }); }
      for (const e of snap.validate) {
        const r = call(e, mkView(stepN, ov, candId, e.trusted), mkCtx(e, stepN));
        if (!r.value) continue;
        const vv = validateVerdict(r.value);
        if (!vv.ok) { notes.push({ code: "BAD_VERDICT", stage: e.id, errors: vv.errors }); continue; }
        for (const x of r.value.violations) viol.push(x);
      }
      return { ok: !viol.some(v => v.severity === "hard"), violations: viol };
    }
    function step() {
      if (terminal) return { outcome: "terminal", code: terminal.code, message: terminal.message };
      if (halted) return { outcome: "halt", code: halted.code, message: halted.message };
      if (finished) throw new KernelError("RUN_FINISHED", "this run has already finished");
      const stepN = n, ov = new Overlay(state);
      progress.step++;
      let proposal = null, proposer = null;
      try {
        for (const e of snap.propose) { const r = call(e, mkView(stepN, ov, null, e.trusted), mkCtx(e, stepN)); if (r.value) { proposal = r.value; proposer = e; break; } }
      } catch (err) {
        if (err instanceof KernelHalt) { halted = { code: err.code, message: err.message }; progress.lastOutcome = "halt"; return { outcome: "halt", code: err.code, message: err.message }; }
        throw err;
      }
      if (!proposal || !proposal.unit) { emitEv("step.skip", stepN, { n: stepN, code: "NO_PROPOSAL" }); return endStep("skipped", "NO_PROPOSAL"); }
      let unit = proposal.unit, extra = { anchor: proposal.anchor || null, formula: proposal.formula || null, n: stepN }, retry = 0;
      for (;;) {
        ov.rollback();
        const stepPatches = Array.of();
        let candId;
        try { candId = ov.addCandidate(unit, Object.assign({ role: "proposed", gen: 0 }, extra)); }
        catch (e) { notes.push({ code: "BAD_UNIT", stage: proposer.id, message: e.message }); emitEv("step.skip", stepN, { n: stepN, code: "BAD_UNIT" }); return endStep("error", "BAD_UNIT"); }
        for (const e of snap.adjust) {
          if (e.scope !== "step") continue;
          const r = call(e, mkView(stepN, ov, candId, e.trusted), mkCtx(e, stepN));
          if (r.value) {
            const res = ov.apply(r.value, e.id);
            if (!res.ok) { notes.push({ code: "PATCH_REJECTED", stage: e.id, errors: res.errors }); ov.rollback(); emitEv("step.skip", stepN, { n: stepN, code: "PATCH_REJECTED" }); return endStep("error", "PATCH_REJECTED"); }
            if (recEv) stepPatches.push({ stage: "adjust", id: e.id, patch: jsonClone(r.value) });
          }
        }
        if (!ov.has(candId)) {
          ov.rollback();
          if (evLevel !== "minimal") emitEv("step.reject", stepN, { n: stepN, stage: "adjust", code: "NO_CANDIDATE" });
          emitEv("step.skip", stepN, { n: stepN, code: "NO_CANDIDATE" });
          return endStep("skipped", "NO_CANDIDATE");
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
        emitEv("step.skip", stepN, { n: stepN, code: "REJECTED" });
        return endStep("skipped", "REJECTED");
      }
    }
    function finish() {
      if (finished) return { added: 0 };
      const ov = new Overlay(state);
      const settleEvs = Array.of();
      for (const e of snap.adjust) {
        if (e.scope !== "settle") continue;
        const r = call(e, mkView(n, ov, null, e.trusted), mkCtx(e, n));
        if (r.value) {
          const res = ov.apply(r.value, e.id);
          if (!res.ok) { notes.push({ code: "PATCH_REJECTED", stage: e.id, errors: res.errors }); ov.rollback(); settleEvs.length = 0; break; }
          if (recEv) settleEvs.push({ stage: "adjust", id: e.id, patch: jsonClone(r.value), iter: 0 });
        }
      }
      for (let i = 0; i < settleEvs.length; i++) emitEv("settle.patch", n, settleEvs.at(i));
      const sum = ov.commit();
      if (cfg.validateSettle !== false) {
        for (const id of sum.added.concat(sum.updated)) {
          const u = state.unit(id); if (!u) continue;
          if (!contained(g, u, container) || conflictIds(u, tol, id, true).length) notes.push({ code: "UNSETTLED", unitId: id });
        }
      }
      finished = true; progress.count = state.alive;
      return { added: sum.added.length, notes: sum.notes };
    }
    function finalize() {
      const units = state.units(), metas = state.metas();
      units.forEach(u => { Object.freeze(u.coords); Object.freeze(u.params); Object.freeze(u); });
      metas.forEach(m => Object.freeze(m));
      return { units, unitMeta: metas, eta: computeEta(g, units, container), rEff, progress: Object.assign({}, progress), notes: notes.slice(), count: units.length, unitsHash: hashUnits(units), events: evList };
    }
    return {
      geometry: g, container, config: cfg, state,
      seed, step, finish, finalize,
      progress: () => Object.assign({}, progress),
      n: () => n, count: () => state.alive, units: () => state.units(), metas: () => state.metas(),
      eta: () => computeEta(g, state.units(), container), rEff: () => rEff,
      terminal: () => terminal, halted: () => halted, notes: () => notes.slice(), pairChecks: () => pairChecks,
    };
  }

  // ------------------------------------------------------------------------------------------
  // The 0.3.1 behaviour as built-in stages (kept out of the generic kernel; none runs unless a stack names it).
  // cfg.legacy = { R, r0, mode: 'tangent'|'raw', bounded, topSeedCheck, stepDown, rExpr, tExpr, rStep, offset, breach }
  // ------------------------------------------------------------------------------------------
  const FORMULA_PARAMS = ["n", "k", "r_step", "r0", "R", "offset", "tau", "pi", "phi", "sin", "cos", "tan", "sqrt", "log", "exp", "abs", "floor", "ceil", "PI", "TAU", "PHI"];
  const formulaCache = new Map();
  function evalFormula(expr, n, rStep, r0, R, offset) {
    let f = formulaCache.get(expr);
    if (!f) { f = new Function(...FORMULA_PARAMS, "return (" + expr + ");"); formulaCache.set(expr, f); }
    return f(n, n, rStep, r0, R, offset, KTAU, Math.PI, KPHI, Math.sin, Math.cos, Math.tan, Math.sqrt, Math.log, Math.exp, Math.abs, Math.floor, Math.ceil, Math.PI, KTAU, KPHI);
  }
  const diskUnit = (x, y, r) => ({ id: null, coords: [x, y], orientation: null, shape: "disk", params: { r: r } });
  const patchOf = (ops) => ({ schemaVersion: 1, ops: ops });

  function legacySeed(view) {              // the findTopSeed scan, then the first unit
    const L = view.config.legacy, I = view.internal, g = I.g, c = I.container, r0 = L.r0;
    if (view.config.overrides && view.config.overrides.empty) return patchOf([]);
    let sx = 0, sy = 0;
    if (L.bounded && L.topSeedCheck && c) {
      const R = L.R, tmp = { coords: [0, 0], params: { r: r0 } };
      let found = null;
      outer:
      for (let y = R - r0; y >= -R + r0; y -= 1.0) {
        tmp.coords[0] = 0; tmp.coords[1] = y;
        if (g.isContained(tmp, c)) { found = [0, y]; break; }
        for (let dx = 1.0; dx <= R; dx += 1.0) {
          tmp.coords[0] = -dx; if (g.isContained(tmp, c)) { found = [-dx, y]; break outer; }
          tmp.coords[0] = dx; if (g.isContained(tmp, c)) { found = [dx, y]; break outer; }
        }
      }
      if (found) { sx = found[0]; sy = found[1]; }
    }
    return patchOf([{ op: "add", unit: diskUnit(sx, sy, r0), role: "seed", gen: 0, n: 0 }]);
  }
  function legacyPropose(view) {           // the formula: a raw target position measured from the seed
    const L = view.config.legacy, seedU = view.internal.state.unit(0) || { coords: [0, 0] };
    let rad, ang;
    try {
      rad = evalFormula(L.rExpr, view.step, L.rStep, L.r0, L.R, L.offset);
      ang = evalFormula(L.tExpr, view.step, L.rStep, L.r0, L.R, L.offset);
    } catch (err) { throw new KernelHalt("FORMULA_ERROR", err && err.message ? err.message : String(err)); }
    const rawX = seedU.coords[0] + rad * Math.cos(ang), rawY = seedU.coords[1] + rad * Math.sin(ang);
    return { unit: diskUnit(rawX, rawY, L.r0), anchor: [rawX, rawY], formula: { rad: rad, ang: ang } };
  }
  function legacyCircleSnap(view) {        // port of snapToTangent: last 14 units, 48 angles, 0.5 floor, score biased to higher y
    const L = view.config.legacy, I = view.internal, g = I.g, tol = I.tol, r0 = L.r0;
    const cand = view.candidate, targetX = cand.unit.coords[0], targetY = cand.unit.coords[1];
    const recent = I.state.recent(14);
    const none = patchOf([{ op: "remove", id: cand.id }]);
    if (recent.length === 0) return none;
    const anchor = I.state.unit(recent[0]);
    const baseAng = Math.atan2(targetY - anchor.coords[1], targetX - anchor.coords[0]);
    const tmp = { id: -1, coords: [0, 0], params: { r: r0 } };
    for (let k = 0; k < recent.length; k++) {
      const ref = I.state.unit(recent[k]);
      const touchDist = Math.max(0.5, (ref.params.r + r0) + tol);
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
    const tolF = -(-I.tol * 0.15);          // legacy passes overlapUnits * 0.15, and tol = -overlapUnits
    const ops = [], pend = [], tmp = { id: -1, coords: [0, 0], params: { r: r1 } };
    for (let y = -scanR; y <= scanR; y += step) {
      for (let x = -scanR; x <= scanR; x += step) {
        tmp.coords[0] = x; tmp.coords[1] = y;
        if (!I.contained(tmp)) continue;
        if (I.conflicts(tmp, tolF, undefined, true).length) continue;
        let hit = false;
        for (let i = 0; i < pend.length; i++) if (!g.isSeparated(pend[i], tmp, tolF)) { hit = true; break; }
        if (hit) continue;
        pend.push({ id: -2, coords: [x, y], params: { r: r1 } });
        ops.push({ op: "add", unit: diskUnit(x, y, r1), role: "filler", gen: 1, n: view.step });
      }
    }
    return patchOf(ops);
  }
  function legacyStack(L) {
    return { seed: ["legacy_seed"], propose: ["legacy_propose"],
      adjust: (L.mode === "tangent" ? ["legacy_circle_snap"] : []).concat(L.stepDown ? ["legacy_interstitial"] : []),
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
      overrides: { index: idx, offset: (idx - 1) * (config.jitter === undefined ? 0.18 : config.jitter) } };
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

  const fillMode = {
    id: "fill", apiVersion: KERNEL_API, name: "Fill Container", controls: [], free: "units", parallelism: "independent", capabilities: [],
    begin(config, ctx) { return manualSpec(1, Object.assign({}, config, { container: config.container || (ctx && ctx.container) || null })); },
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
      return idx > total ? null : manualSpec(idx, Object.assign({}, ctx.config, { container: ctx.config.container || (ctx && ctx.container) || null }));
    },
    selectWinner(attempts) {
      const events = [];
      const ranking = attempts.slice().sort((a, b) => a.index - b.index).map(a => {
        const e = isNum(a.eta) ? a.eta : -Infinity;
        if (!isNum(a.eta)) events.push({ code: "NAN_KEY", attemptId: a.index });
        return { attemptId: a.index, key: [a.count || 0, e] };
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
      overrides: { index: idx, scale: scale, offset: isNum(config.offset) ? config.offset : 0 } };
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
      ctx._fit = { lo: 0, hi: Infinity, bestScale: null, phase: "bracket", dir: 0, rechecked: false, monotone: "ok", g, cfg: cfgWithC };
      return fitScaledSpec(1, 1.0, cfgWithC, g);
    },
    shouldContinue(progress, ctx) {
      const c = ctx.config;
      if (progress.terminal) return { continue: false, reason: progress.terminalMessage || "terminal", terminal: true };
      if (progress.count >= c.targetN) return { continue: false, reason: "Target Reached" };
      if (progress.n > c.maxSteps) return { continue: false, reason: "Step Cap Reached" };
      return { continue: true, reason: null };
    },
    adjustTarget(result, history, ctx) {
      const c = (ctx._fit && ctx._fit.cfg) || ctx.config, lim = ctx.limits || DEFAULT_LIMITS, st = ctx._fit;
      if (!st || st.done) return null;
      const idx = history.length + 1, targetN = c.targetN | 0, curS = result.spec.overrides.scale;
      const tol = isNum(c.fitTolerance) && c.fitTolerance > 0 ? c.fitTolerance : 0.05;
      const feas = result.status === "complete" && primaryCount(result) >= targetN;
      if (st.rechecked) { if (feas) st.monotone = "violated"; return null; }
      if (feas) { st.hi = Math.min(st.hi, curS); st.bestScale = st.hi; } else { st.lo = Math.max(st.lo, curS); }
      if (idx > (isInt(c.maxFitIters) ? c.maxFitIters : 24)) return null;
      let nextS = null;
      if (st.phase === "bracket") {
        if (st.dir === 0) st.dir = feas ? -1 : 1;
        if (st.dir === -1 && feas) nextS = curS * 0.5;
        else if (st.dir === 1 && !feas) nextS = curS * 2.0;
        else { st.phase = "bisect"; nextS = 0.5 * (st.lo + st.hi); }
      } else {
        if ((st.hi - st.lo) / st.hi <= tol) {
          st.rechecked = true;
          nextS = st.hi * (1 - Math.max(1e-4, tol * 0.25));
        } else { nextS = 0.5 * (st.lo + st.hi); }
      }
      if (nextS > lim.maxScaleFactor || nextS < 1 / lim.maxScaleFactor) return null;
      for (;;) {                                  // an empty size is a lower bound: move up until one has room
        try { return fitScaledSpec(idx, nextS, c, st.g); }
        catch (e) {
          if (!e || e.code !== "EMPTY_FREE_SPACE" || !Number.isFinite(st.hi)) throw e;
          st.lo = Math.max(st.lo, nextS); st.phase = "bisect";
          if ((st.hi - st.lo) / st.hi <= tol) return null;
          nextS = 0.5 * (st.lo + st.hi);
        }
      }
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
      return { winnerId: win ? win.attemptId : null, ranking, events: [], infeasible: !!win && !win.feasible };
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
    const cfg = Object.assign({}, recipe.config || {});
    if (spec.countLimit !== null && spec.countLimit !== undefined) cfg.targetN = spec.countLimit;
    cfg.overrides = spec.overrides;
    if (cfg.legacy && isNum(spec.overrides.offset)) cfg.legacy = Object.assign({}, cfg.legacy, { offset: spec.overrides.offset });
    if (cfg.legacy && isNum(spec.overrides.scale)) cfg.legacy = Object.assign({}, cfg.legacy, { R: cfg.legacy.R * spec.overrides.scale });
    const runner = createAttemptRunner({ geometry: g, container: spec.container, config: cfg, stack: recipe.stack, limits: recipe.limits, attemptIndex: index, strict: recipe.strict, recordEvents: !!recipe.recordEvents, eventLevel: recipe.eventLevel });
    runner.seed();
    let status = "complete", reason = null, terminal = false, k = 0;
    for (;;) {
      const sc = mode.shouldContinue(runner.progress(), { config: cfg, limits: Object.assign({}, DEFAULT_LIMITS, recipe.limits || {}) });
      if (!sc.continue) { reason = sc.reason; terminal = !!sc.terminal; break; }
      const r = runner.step();
      if (r.outcome === "halt") { status = "halted"; reason = r.message; break; }
      if (++k % chunk === 0) yield runner;
    }
    if (status === "complete" && !terminal) runner.finish();
    const fin = runner.finalize();
    return {
      index: index, label: spec.label, spec: spec, status: status, outcome: reason,
      placed: fin.progress.placed, skipped: fin.progress.skipped, count: fin.count, eta: fin.eta, rEff: fin.rEff,
      metrics: { eta: fin.eta, rEff: fin.rEff, count: fin.count }, units: fin.units, unitMeta: fin.unitMeta, unitsHash: fin.unitsHash, notes: fin.notes, events: fin.events,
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
  function evaluateEnergy(units, container, termIds, cfg) {
    const ids = Array.isArray(termIds) ? termIds : Array.from(constraintTerms.keys());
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
  function energySettleStage(view, ctx) {
    const cfg = view.config || {};
    if (!cfg.settle || cfg.settle.mode !== "energy") return patchOf(Array.of());
    const ids = Array.isArray(cfg.settle.termIds) ? cfg.settle.termIds : Array.from(constraintTerms.keys());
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
    for (let it = 0; it < maxIter; it++) {
      const grad = pos.map(() => new Array(dim).fill(0));
      const curUnits = rawUnits.map((u, idx) => Object.assign({}, u, { coords: pos.at(idx) }));
      for (let t = 0; t < activeTerms.length; t++) {
        const term = activeTerms.at(t), w = term.weight;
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
      }
      for (let i = 0; i < curUnits.length; i++) {
        for (let j = i + 1; j < curUnits.length; j++) {
          if (fixed.at(i) && fixed.at(j)) continue;
          const cl = g.clearance(curUnits.at(i), curUnits.at(j));
          if (cl < tol) {
            const pen = kHard * (tol - cl);
            let dist = 0;
            for (let d = 0; d < dim; d++) dist += Math.pow(pos.at(j).at(d) - pos.at(i).at(d), 2);
            dist = Math.sqrt(dist);
            for (let d = 0; d < dim; d++) {            // dE/dp_i = +pen * unit(i -> j)
              const dir = dist > 0 ? (pos.at(j).at(d) - pos.at(i).at(d)) / dist : (d === 0 ? 1 : 0);
              if (!fixed.at(i)) grad.at(i).splice(d, 1, grad.at(i).at(d) + pen * dir);
              if (!fixed.at(j)) grad.at(j).splice(d, 1, grad.at(j).at(d) - pen * dir);
            }
          }
        }
      }
      let maxStep = 0;
      for (let i = 0; i < curUnits.length; i++) {
        if (fixed.at(i)) continue;
        for (let d = 0; d < dim; d++) {
          const step = Math.max(-0.5, Math.min(0.5, -lr * grad.at(i).at(d)));
          pos.at(i).splice(d, 1, pos.at(i).at(d) + step);
          maxStep = Math.max(maxStep, Math.abs(step));
        }
      }
      if (maxStep < 1e-5) break;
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

  // K2.5 QUBO Adapter (compileQUBO / decodeQUBO / scoreQuboSamples, contracts 9.3)
  function compileQUBO(recipe, candidates, opts) {
    const rec = recipe || {};
    const o = opts || {};
    const g = (rec.geometry && typeof rec.geometry === "object") ? rec.geometry : getGeometry((rec.geometry && rec.geometry.id) || rec.geometry || "default_circle_geometry");
    const container = rec.container || null;
    const cfg = rec.config || {};
    const tol = isNum(cfg.tolerance) ? cfg.tolerance : 0;
    const rawCands = Array.isArray(candidates) ? candidates : Array.of();
    const cands = rawCands.map((c, idx) => g.canonicalize(Object.assign({}, c, { id: idx })));
    const n = cands.length;
    const termIds = Array.isArray(o.termIds) ? o.termIds : Array.from(constraintTerms.keys());
    const eCtx = { container: container, tolerance: tol };

    const diag = new Float64Array(n);
    const pairMap = new Map();
    const addQ = (i, j, v) => {
      if (!isNum(v)) throw new KernelError("NON_FINITE", "QUBO coefficient is not finite");
      if (v === 0) return;
      if (i === j) { diag[i] += v; return; }
      const a = i < j ? i : j, b = i < j ? j : i;
      const key = a + ":" + b;
      pairMap.set(key, (pairMap.get(key) || 0) + v);
    };

    let maxObjAbs = 0;
    for (let i = 0; i < n; i++) {
      const u = cands.at(i);
      const reward = isNum(o.unitReward) ? o.unitReward : g.measure(u);
      let uE = -reward;
      for (let t = 0; t < termIds.length; t++) {
        const term = constraintTerms.get(termIds.at(t));
        if (term && term.kind === "soft" && typeof term.unitEnergy === "function") uE += term.weight * term.unitEnergy(u, eCtx);
      }
      addQ(i, i, uE);
      if (Math.abs(uE) > maxObjAbs) maxObjAbs = Math.abs(uE);
      for (let j = i + 1; j < n; j++) {
        const v = cands.at(j);
        let pE = 0;
        for (let t = 0; t < termIds.length; t++) {
          const term = constraintTerms.get(termIds.at(t));
          if (term && term.kind === "soft" && typeof term.pairEnergy === "function") pE += term.weight * term.pairEnergy(u, v, eCtx);
        }
        if (pE !== 0) {
          addQ(i, j, pE);
          if (Math.abs(pE) > maxObjAbs) maxObjAbs = Math.abs(pE);
        }
      }
    }

    const penaltyWeight = isNum(o.penaltyWeight) && o.penaltyWeight > 0 ? o.penaltyWeight : Math.max(10, 4 * (maxObjAbs || 1));
    let hardViolations = 0;
    for (let i = 0; i < n; i++) {
      const u = cands.at(i);
      let badSelf = container && !contained(g, u, container);
      if (!badSelf) {
        for (let t = 0; t < termIds.length; t++) {
          const term = constraintTerms.get(termIds.at(t));
          if (term && term.kind === "hard" && typeof term.unitEnergy === "function" && term.unitEnergy(u, eCtx) > 0) { badSelf = true; break; }
        }
      }
      if (badSelf) { addQ(i, i, penaltyWeight); hardViolations++; }
      for (let j = i + 1; j < n; j++) {
        const v = cands.at(j);
        let badPair = !separated(g, u, v, tol);
        if (!badPair) {
          for (let t = 0; t < termIds.length; t++) {
            const term = constraintTerms.get(termIds.at(t));
            if (term && term.kind === "hard" && typeof term.pairEnergy === "function" && term.pairEnergy(u, v, eCtx) > 0) { badPair = true; break; }
          }
        }
        if (badPair) { addQ(i, j, penaltyWeight); hardViolations++; }
      }
    }

    if (isInt(cfg.targetN) && cfg.targetN > 0 && o.enforceCount) {
      const k = cfg.targetN;
      for (let i = 0; i < n; i++) {
        addQ(i, i, penaltyWeight * (1 - 2 * k));
        for (let j = i + 1; j < n; j++) addQ(i, j, 2 * penaltyWeight);
      }
    }

    const terms = Array.of();
    for (let i = 0; i < n; i++) if (diag[i] !== 0) terms.push(Array.of(i, i, zeroFix(diag[i])));
    const keys = Array.from(pairMap.keys()).sort();
    for (let k = 0; k < keys.length; k++) {
      const key = keys.at(k), v = pairMap.get(key);
      if (v !== 0) {
        const sp = key.split(":");
        terms.push(Array.of(Number(sp.at(0)), Number(sp.at(1)), zeroFix(v)));
      }
    }
    return {
      schemaVersion: 1,
      numVars: n,
      terms: terms,
      penaltyWeight: penaltyWeight,
      hardConstraintPairs: hardViolations,
      meta: { geometryId: g.id, tolerance: tol, candidates: cands, container: container, termIds: termIds }
    };
  }

  function scoreQuboBits(compiled, bits) {
    let e = 0;
    const terms = compiled.terms || Array.of();
    for (let t = 0; t < terms.length; t++) {
      const row = terms.at(t);
      const bi = bits[row.at(0)] ? 1 : 0;
      const bj = bits[row.at(1)] ? 1 : 0;
      if (bi && bj) e += row.at(2);
    }
    return zeroFix(e);
  }

  function decodeQUBO(result, compiled) {
    if (!isPlain(compiled) || !compiled.meta || !Array.isArray(compiled.meta.candidates)) {
      throw new KernelError("BAD_QUBO", "compiled QUBO metadata missing");
    }
    const rawBits = Array.isArray(result) ? result : (result && Array.isArray(result.bits) ? result.bits : Array.of());
    const cands = compiled.meta.candidates;
    const g = getGeometry(compiled.meta.geometryId || "default_circle_geometry");
    const container = compiled.meta.container || null;
    const tol = isNum(compiled.meta.tolerance) ? compiled.meta.tolerance : 0;
    const bits = cands.map((_, i) => rawBits[i] ? 1 : 0);
    const quboEnergy = scoreQuboBits(compiled, bits);

    const accepted = Array.of();
    const rejected = Array.of();
    for (let i = 0; i < cands.length; i++) {
      if (!bits[i]) continue;
      const u = cands.at(i);
      if (container && !contained(g, u, container)) {
        rejected.push({ index: i, reason: "OUTSIDE_CONTAINER" });
        continue;
      }
      let ok = true;
      for (let j = 0; j < accepted.length; j++) {
        if (!separated(g, u, accepted.at(j), tol)) { ok = false; break; }
      }
      if (!ok) {
        rejected.push({ index: i, reason: "OVERLAP" });
        continue;
      }
      accepted.push(Object.assign({}, u, { id: accepted.length }));
    }

    const hostEnergy = evaluateEnergy(accepted, container, compiled.meta.termIds, { tolerance: tol });
    const eta = computeEta(g, accepted, container);
    return {
      schemaVersion: 1,
      units: accepted,
      count: accepted.length,
      eta: eta,
      unitsHash: hashUnits(accepted),
      quboEnergy: quboEnergy,
      hostEnergy: hostEnergy,
      feasible: rejected.length === 0,
      rejected: rejected
    };
  }

  function scoreQuboSamples(samples, compiled) {
    const list = Array.isArray(samples) ? samples : Array.of();
    const decoded = list.map((s, idx) => Object.assign({ sampleIndex: idx }, decodeQUBO(s, compiled)));
    decoded.sort((a, b) => (b.eta - a.eta) || (a.hostEnergy.total - b.hostEnergy.total) || (a.sampleIndex - b.sampleIndex));
    return { best: decoded.at(0) || null, samples: decoded };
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

  function buildBlueprint(params) {
    const g = params.geometry;
    const mode = params.solverMode;
    const cfg = params.config || {};
    const snap = params.stackSnapshot || { seed: Array.of(), propose: Array.of(), adjust: Array.of(), validate: Array.of(), finalize: Array.of() };
    const attempts = params.attempts || Array.of();
    const winnerInfo = params.winner || null;
    const status = params.status || "complete";
    const engineVersion = (typeof VERSION !== "undefined") ? VERSION : "0.4.0";

    const geomHash = hashCanonical({ id: g.id, apiVersion: g.apiVersion, dim: g.dim, shapes: g.shapes });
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
          params: isPlainJson(entry.meta && entry.meta.params) ? jsonClone(entry.meta.params) : {}
        });
      }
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
        settle: { mode: (cfg.settle && cfg.settle.mode === "energy") ? "energy" : "sequential" },
        limits: Object.assign({}, DEFAULT_LIMITS, isPlain(params.limits) ? params.limits : {})
      },
      seedExpression: seedExpression,
      constraintStack: constraintStack
    };
    for (const k of ["maxSteps", "jitter", "totalAttempts", "patience", "fitTolerance", "maxFitIters", "validateSettle"])
      if (cfg[k] !== undefined && isPlainJson(cfg[k])) recipeObj.config[k] = jsonClone(cfg[k]);
    if (isPlain(cfg.legacy) && isPlainJson(cfg.legacy)) recipeObj.config.legacy = jsonClone(cfg.legacy);
    if (isNum(cfg.fillerTolerance)) recipeObj.config.fillerTolerance = cfg.fillerTolerance;
    else if (constraintStack.some(e => e.id === "legacy_interstitial")) recipeObj.config.fillerTolerance = zeroFix((isNum(cfg.tolerance) ? cfg.tolerance : 0) * 0.15);
    if (isPlain(cfg.executor)) recipeObj.config.executor = jsonClone(cfg.executor);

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
      skipped: Array.of(),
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
        diagnostics: { timingMs: isNum(params.timingMs) ? params.timingMs : 0, warnings: Array.of() },
        ext: {}
      }
    );
    lastBlueprint = bp;
    localBlueprints.add(bp);
    return bp;
  }

  // K2.4 Event log folding & Blueprint verification (contracts 8.3 - 8.5)
  function foldEventLog(log, upToSeq) {
    if (!isPlain(log) || !Array.isArray(log.events)) throw new KernelError("BAD_EVENT_LOG", "event log must have an events array");
    const gId = log.geometryId || "default_circle_geometry";
    const g = geometries.has(gId) ? getGeometry(gId) : getGeometry("default_circle_geometry");
    const limits = Object.assign({}, DEFAULT_LIMITS);
    let state = new RunState(g, limits);
    let curAttempt = null;
    const attemptResults = new Map();
    const checkpointsSeen = Array.of();
    const limitSeq = isInt(upToSeq) ? upToSeq : Infinity;
    for (let i = 0; i < log.events.length; i++) {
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
      } else if (ev.type === "attempt.end") {
        const units = state.units();
        const uHash = hashUnits(units);
        attemptResults.set(ev.attempt, { attempt: ev.attempt, units: units, unitsHash: uHash, expectedHash: ev.data ? ev.data.unitsHash : null });
      }
    }
    const finalUnits = state.units();
    return { units: finalUnits, unitsHash: hashUnits(finalUnits), attempts: attemptResults, checkpoints: checkpointsSeen };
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

  function verifyBlueprint(bp, opts) {
    const o = opts || {};
    const mode = o.mode === "recompute" ? "recompute" : "fold";
    const eps = isNum(o.epsilon) && o.epsilon >= 0 ? o.epsilon : 1e-9;
    const warnings = Array.of();
    if (!isPlain(bp) || bp.schemaVersion !== 1 || bp.kind !== "fdip.blueprint") {
      return { ok: false, mode, hashMatches: { recipe: false, result: false, eventLog: null }, maxDelta: null, firstMismatch: { path: "schemaVersion", reason: "INVALID_BLUEPRINT" }, warnings };
    }
    const parts = extractRecipeAndResult(bp);
    const recHash = hashCanonical(parts.recipeObj);
    const resHash = hashCanonical(parts.resultObj);
    const hashMatches = {
      recipe: !!(bp.hashes && bp.hashes.recipe === recHash),
      result: !!(bp.hashes && bp.hashes.result === resHash),
      eventLog: null
    };
    if (!hashMatches.recipe) return { ok: false, mode, hashMatches, maxDelta: null, firstMismatch: { path: "hashes.recipe", expected: bp.hashes && bp.hashes.recipe, actual: recHash }, warnings };
    if (!hashMatches.result) return { ok: false, mode, hashMatches, maxDelta: null, firstMismatch: { path: "hashes.result", expected: bp.hashes && bp.hashes.result, actual: resHash }, warnings };
    const gId = bp.geometry && bp.geometry.id;
    if (!gId || !geometries.has(gId)) {
      warnings.push("PLUGIN_MISSING");
      return { ok: false, mode, hashMatches, maxDelta: null, firstMismatch: { path: "geometry.id", reason: "PLUGIN_MISSING", id: gId }, warnings };
    }
    const g = getGeometry(gId);
    const tol = (bp.config && isNum(bp.config.tolerance)) ? bp.config.tolerance : 0;
    const tolF = (bp.config && isNum(bp.config.fillerTolerance)) ? bp.config.fillerTolerance : tol;
    const roleOf = new Map();
    if (Array.isArray(bp.unitMeta)) for (let i = 0; i < bp.unitMeta.length; i++) roleOf.set(bp.unitMeta.at(i).id, bp.unitMeta.at(i).role);
    const units = Array.isArray(bp.finalUnits) ? bp.finalUnits : Array.of();
    const winContainer = (bp.winner && bp.winner.container !== undefined) ? bp.winner.container : bp.container;
    const winAtt = (bp.winner && Array.isArray(bp.attempts)) ? bp.attempts.find(a => a.index === bp.winner.attemptIndex) : null;
    if (winAtt && winAtt.spec && canonicalJson(winContainer) !== canonicalJson(winAtt.spec.container)) return { ok: false, mode, hashMatches, maxDelta: null, firstMismatch: { path: "winner.container", reason: "CONTAINER_MISMATCH" }, warnings };
    for (let i = 0; i < units.length; i++) {
      const u = units.at(i);
      if (winContainer && !contained(g, u, winContainer)) return { ok: false, mode, hashMatches, maxDelta: null, firstMismatch: { path: "finalUnits", reason: "OUTSIDE_CONTAINER", id: u.id }, warnings };
      for (let j = i + 1; j < units.length; j++) {
        const v = units.at(j);
        const t = (roleOf.get(u.id) === "filler" || roleOf.get(v.id) === "filler") ? tolF : tol;
        if (!separated(g, u, v, t)) return { ok: false, mode, hashMatches, maxDelta: null, firstMismatch: { path: "finalUnits", reason: "OVERLAP", ids: Array.of(u.id, v.id) }, warnings };
      }
    }
    const recomputedEta = computeEta(g, units, winContainer);
    const claimedEta = bp.metrics && bp.metrics.core ? bp.metrics.core.density : null;
    let maxDelta = 0;
    if (isNum(recomputedEta) && isNum(claimedEta)) {
      maxDelta = Math.abs(recomputedEta - claimedEta);
      if (maxDelta > eps) return { ok: false, mode, hashMatches, maxDelta, firstMismatch: { path: "metrics.core.density", expected: claimedEta, actual: recomputedEta }, warnings };
    }
    if (mode === "fold") {
      const log = o.eventLog || (bp.eventLog && bp.eventLog.embedded ? bp.eventLog : null);
      if (!log || !Array.isArray(log.events)) return { ok: false, mode, hashMatches, maxDelta, firstMismatch: { path: "eventLog", reason: "MISSING_EVENT_LOG" }, warnings };
      const computedLogHash = hashCanonical({ schemaVersion: 1, recipeHash: log.recipeHash || recHash, level: log.level || "minimal", complete: !!log.complete, events: log.events });
      hashMatches.eventLog = !!(bp.hashes && bp.hashes.eventLog === computedLogHash);
      if (!hashMatches.eventLog) return { ok: false, mode, hashMatches, maxDelta, firstMismatch: { path: "hashes.eventLog", expected: bp.hashes && bp.hashes.eventLog, actual: computedLogHash }, warnings };
      const folded = foldEventLog(Object.assign({}, log, { geometryId: gId }));
      for (let c = 0; c < folded.checkpoints.length; c++) {
        const cp = folded.checkpoints.at(c);
        if (!cp.match) return { ok: false, mode, hashMatches, maxDelta, firstMismatch: { path: "eventLog.checkpoint", seq: cp.seq, expected: cp.expected, actual: cp.actual }, warnings };
      }
      if (Array.isArray(bp.attempts)) {
        for (let a = 0; a < bp.attempts.length; a++) {
          const att = bp.attempts.at(a);
          const fAtt = folded.attempts.get(att.index);
          if (!fAtt || fAtt.unitsHash !== att.unitsHash) return { ok: false, mode, hashMatches, maxDelta, firstMismatch: { path: "attempts.unitsHash", expected: att.unitsHash, actual: fAtt ? fAtt.unitsHash : null }, warnings };
        }
      }
      if (bp.winner && bp.winner.attemptIndex != null) {
        const winFold = folded.attempts.get(bp.winner.attemptIndex);
        const finalHash = hashUnits(units);
        if (!winFold || winFold.unitsHash !== finalHash) return { ok: false, mode, hashMatches, maxDelta, firstMismatch: { path: "finalUnits", expected: finalHash, actual: winFold ? winFold.unitsHash : null }, warnings };
      }
      return { ok: true, mode, hashMatches, maxDelta, firstMismatch: null, warnings };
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
      return { ok: false, mode, hashMatches, maxDelta: null, firstMismatch: { path: "config.solveMode.id", reason: "PLUGIN_MISSING", id: smId }, warnings };
    }
    const stackList = Array.isArray(bp.constraintStack) ? bp.constraintStack : Array.of();
    const stackObj = { seed: Array.of(), propose: Array.of(), adjust: Array.of(), validate: Array.of(), finalize: Array.of() };
    for (let i = 0; i < stackList.length; i++) {
      const entry = stackList.at(i);
      if (!stageRegistry[entry.role] || !stageRegistry[entry.role].has(entry.id)) {
        warnings.push("PLUGIN_MISSING");
        return { ok: false, mode, hashMatches, maxDelta: null, firstMismatch: { path: "constraintStack", reason: "PLUGIN_MISSING", id: entry.id }, warnings };
      }
      const reg = stageRegistry[entry.role].get(entry.id);
      if (sha256(String(reg.handler)) !== entry.codeHash) warnings.push("PLUGIN_HASH_MISMATCH");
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
    const rRecipe = { geometry: g, config: recomputeCfg, stack: stackObj, limits: bp.config ? bp.config.limits : undefined, solverMode: getSolverMode(smId) };
    const attList = Array.isArray(bp.attempts) ? bp.attempts : Array.of();
    let winRes = null;
    for (let i = 0; i < attList.length; i++) {
      const att = attList.at(i);
      const res = runAttemptSync(rRecipe, att.spec, att.index);
      if (bp.winner && att.index === bp.winner.attemptIndex) winRes = res;
      if (isNum(res.eta) && isNum(att.metrics && att.metrics.eta)) {
        const d = Math.abs(res.eta - att.metrics.eta);
        if (d > maxDelta) maxDelta = d;
        if (d > eps) return { ok: false, mode, hashMatches, maxDelta, firstMismatch: { path: "attempts.metrics.eta", expected: att.metrics.eta, actual: res.eta }, warnings };
      }
    }
    if (winRes) {
      if (winRes.units.length !== units.length) return { ok: false, mode, hashMatches, maxDelta, firstMismatch: { path: "finalUnits.length", expected: units.length, actual: winRes.units.length }, warnings };
      for (let i = 0; i < units.length; i++) {
        const a = units.at(i), b = winRes.units.at(i);
        for (let d = 0; d < a.coords.length; d++) {
          const diff = Math.abs(a.coords.at(d) - b.coords.at(d));
          if (diff > maxDelta) maxDelta = diff;
          if (diff > eps) return { ok: false, mode, hashMatches, maxDelta, firstMismatch: { path: "finalUnits.coords", expected: a.coords.at(d), actual: b.coords.at(d) }, warnings };
        }
      }
    }
    return { ok: true, mode, hashMatches, maxDelta, firstMismatch: null, warnings };
  }

  // runPipeline(request) -> { cancel(), progress, result: Promise }. Cooperative cancel at step boundaries.
  function runPipeline(request) {
    const req = request || {};
    const g = (req.geometry && typeof req.geometry === "object") ? req.geometry : getGeometry(req.geometry || "default_circle_geometry");
    const mode = (req.solverMode && typeof req.solverMode === "object") ? req.solverMode : getSolverMode(req.solverMode || "manual");
    const cfg = req.config || {};
    const evLevel = (req.eventLevel === "verbose" || req.eventLevel === "standard") ? req.eventLevel : "minimal";
    const recEv = req.recordEvents !== false;
    const recipe = { geometry: g, config: cfg, stack: req.stack, limits: req.limits, solverMode: mode, strict: req.strict, recordEvents: recEv, eventLevel: evLevel };
    let cancelled = false;
    const handle = { progress: { attempt: 0, status: "running" }, cancel() { cancelled = true; } };
    handle.result = (async () => {
      const baseContainer = req.container !== undefined ? req.container : (cfg.container || null);
    const attempts = [], queue = [], ctx = { config: cfg, container: baseContainer, limits: Object.assign({}, DEFAULT_LIMITS, req.limits || {}) };
      const first = mode.begin(cfg, ctx);
      if (first) queue.push(...(Array.isArray(first) ? first : [first]));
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
        limits: req.limits,
        attempts: attempts,
        winner: winner,
        status: runStatus,
        eventLog: recEv ? (() => {
          const allEvs = Array.of();
          let seq = 0;
          for (let a = 0; a < attempts.length; a++) {
            const att = attempts.at(a);
            allEvs.push({ seq: seq++, attempt: att.index, step: 0, type: "attempt.start", data: { attempt: att.index, label: att.label, spec: jsonClone(att.spec) } });
            const raw = Array.isArray(att.events) ? att.events : Array.of();
            for (let k = 0; k < raw.length; k++) {
              const e = raw.at(k);
              const d = e.type === "checkpoint" ? Object.assign({}, e.data, { seq: seq }) : e.data;
              allEvs.push({ seq: seq++, attempt: att.index, step: e.step, type: e.type, data: d });
            }
            allEvs.push({ seq: seq++, attempt: att.index, step: 0, type: "attempt.end", data: { attempt: att.index, status: att.status, unitsHash: att.unitsHash } });
          }
          return { level: evLevel, complete: !cancelled, events: allEvs };
        })() : null,
        timingMs: Date.now() - t0
      });
      handle.progress = { attempt: attempts.length, status: runStatus };
      return { status: runStatus, attempts, winner, blueprint: blueprint };
    })();
    return handle;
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
  // Public surface. The engine switch lets the page use this kernel for sweeps ("v2") or the 0.3.1 code ("v1").
  // ------------------------------------------------------------------------------------------
  let engine = "v2";
  const kernelApi = {
    apiVersion: KERNEL_API, limits: DEFAULT_LIMITS,
    getEngine: () => engine, setEngine: (v) => { engine = (v === "v2") ? "v2" : "v1"; return engine; },
    registerGeometry, getGeometry, listGeometries: () => [...geometries.keys()],
    registerStage, unregisterStage, listStages, registerSolverMode, getSolverMode,
    runPipeline, createAttemptRunner, runAttemptSync, InlineExecutor, verifyAttemptResult, validateBatchJob,
    pack, unpack, packLayout,
    validatePatch, validateVerdict, validateProgress, validateAttemptSpec,
    Overlay, RunState, GridIndex, computeEta, hash64, canonicalJson, sha256, hashCanonical, makeRng,
    computeManifestHash, computeBuildIdentity, getBuildIdentity, analyzeEffectiveFit, registerConstraintTerm, evaluateEnergy, compileQUBO, decodeQUBO, scoreQuboSamples, foldEventLog, verifyBlueprint, buildBlueprint, getLastBlueprint: () => lastBlueprint,
    makeDefaultCircleGeometry, makeDefaultNdSphereGeometry, containerFor, legacyUnitToUnit, evalFormula, FORMULA_PARAMS, legacyStack,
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
});
// ==== KERNEL v0.4 END ====

// --- Kernel v2 Page Adapter (reads DOM controls; keeps kernel pure) --------
function collectLegacyConfig(jitter) {
  const hw = HARDWARE[document.getElementById("hardwarePreset").value];
  const r0 = parseFloat(ctl("innerRNum").value) || 16;
  const R = parseFloat(ctl("outerRNum").value) || 160;
  const targetN = parseInt(ctl("targetNNum").value) || 55;
  const overlapUnits = getAllowedOverlapUnits(r0);
  const mode = document.getElementById("placementMode").value;
  const bounded = ctl("enforceBoundaryCheck").checked;
  const shape = ctl("shapeSelect").value;
  const rStep = Math.max(0.5, (2 * r0) - overlapUnits);
  const verts = shape === "circle" ? null : getContainerVertices(shape, R);
  const container = bounded ? window.FDIP.kernel.containerFor(shape, R, verts) : null;

  return {
    hw, r0, R, targetN, overlapUnits, container,
    kernelCfg: {
      tolerance: -overlapUnits,
      fillerTolerance: -(overlapUnits * 0.15),
      targetN,
      maxSteps: hw.maxSteps,
      validateSettle: false,
      legacy: {
        R, r0, mode, bounded,
        topSeedCheck: document.getElementById("topSeedCheck").checked,
        stepDown: document.getElementById("stepDownCheck").checked,
        rExpr: ctl("rExprInput").value,
        tExpr: document.getElementById("thetaExprInput").value,
        rStep, offset: 0, breach: 1.45
      }
    }
  };
}

function syncKernelUnitsMirror(sess) {
  const kUnits = sess._runner.units();
  const kMetas = sess._runner.metas();
  const g = sess._runner.geometry;
  const out = new Array(kUnits.length);
  for (let i = 0; i < kUnits.length; i++) {
    const u = kUnits[i];
    const m = kMetas[i] || {};
    const item = {
      x: u.coords[0],
      y: u.coords[1],
      r: u.params.r,
      gen: m.gen || 0,
      step: m.n != null ? m.n : 0
    };
    if (item.gen === 0 && item.step > 0 && m.formula) {
      item.rad = m.formula.rad;
      item.ang = m.formula.ang;
    }
    out[i] = item;
  }
  sess.units = out;
  sess.stepK = sess._runner.n();
  const rEff = sess._runner.rEff();
  sess.rEff = rEff != null ? rEff : sess.r0;
  const eta = window.FDIP.kernel.computeEta(g, kUnits, sess._runner.container);
  sess.eta = eta != null ? eta : 0;
}

function createAttemptSessionKernel(attemptIdx, offsetVal, r0, overrideContainer, overrideScale) {
  const snap = collectLegacyConfig(0);
  const sMode = (ctl("solveModeSelect") || {}).value || "manual";
  const sc = overrideScale || 1.0;
  const activeC = overrideContainer !== undefined ? overrideContainer : snap.container;
  const cfg = Object.assign({}, snap.kernelCfg, {
    solveMode: sMode,
    container: activeC,
    legacy: Object.assign({}, snap.kernelCfg.legacy, { R: snap.R * sc, offset: offsetVal })
  });
  const runner = window.FDIP.kernel.createAttemptRunner({
    geometry: "default_circle_geometry",
    container: activeC,
    config: cfg,
    stack: "legacy",
    attemptIndex: attemptIdx
  });
  runner.seed();
  const sess = {
    id: attemptIdx,
    offset: offsetVal,
    r0,
    units: new Array(),
    stepK: 1,
    done: false,
    eta: 0,
    rEff: r0,
    status: "testing",
    outcome: "Running...",
    rExpr: cfg.legacy.rExpr,
    thetaExpr: cfg.legacy.tExpr,
    _runner: runner,
    _targetN: snap.targetN,
    _maxSteps: snap.hw.maxSteps
  };
  syncKernelUnitsMirror(sess);
  return sess;
}

function kernelAdvanceSession(sess, batchSize) {
  const runner = sess._runner;
  const modeId = (runner.config && runner.config.solveMode) || "manual";
  const mode = window.FDIP.kernel.getSolverMode(modeId);
  for (let b = 0; b < batchSize; b++) {
    const sc = mode.shouldContinue(runner.progress(), { config: runner.config, limits: window.FDIP.kernel.limits });
    if (!sc.continue) {
      sess.done = true;
      sess.outcome = sc.reason || "Complete";
      if (!sc.terminal) runner.finish();
      syncKernelUnitsMirror(sess);
      return { halted: false, completed: true };
    }
    const res = runner.step();
    if (res.outcome === "halt") {
      return { halted: true, message: res.message || "Formula Error" };
    }
    if (res.outcome === "terminal") {
      sess.done = true;
      sess.outcome = res.message || "Outer Boundary Breach";
      syncKernelUnitsMirror(sess);
      return { halted: false, completed: true };
    }
  }
  syncKernelUnitsMirror(sess);
  return { halted: false, completed: false };
}

function kernelFinalizeLeader() {
  if (sessions.length > 0 && sessions.at(0)._runner && !sessions.at(0)._static) {
    syncKernelUnitsMirror(sessions.at(0));
  }
}

function createAttemptSession(attemptIdx, offsetVal, r0) {
  let seed = [0, 0];
  const bounded = ctl("enforceBoundaryCheck").checked;
  if (bounded && document.getElementById("topSeedCheck").checked) {
    const top = findTopSeed(r0);
    if (top) seed = top;
  }
  const units = [{ x: seed[0], y: seed[1], r: r0, gen: 0, step: 0 }];
  return {
    id: attemptIdx, offset: offsetVal, units, stepK: 1, done: false,
    eta: computeSessionEfficiency(units), rEff: r0, status: "testing", outcome: "Running...",
    rExpr: ctl("rExprInput").value,
    thetaExpr: document.getElementById("thetaExprInput").value
  };
}

function updateLeaderPromotion() {
  if (sessions.length === 0) return;
  let best = sessions[0];
  for (const s of sessions) if (s.eta > best.eta) best = s;
  if (leaderSessionId !== null && leaderSessionId !== best.id) {
    const prev = sessions.find(s => s.id === leaderSessionId);
    if (prev) prev.status = "overtaken";
  }
  leaderSessionId = best.id;
  best.status = "leader";
  const idx = sessions.indexOf(best);
  if (idx > 0) { sessions.splice(idx, 1); sessions.unshift(best); }
}

// ---------------------------------------------------------------------------
// Rendering core. One renderer draws every layout (viewports, results, replay, plugins),
// so circles stay round everywhere and every container shape is drawn the same way.
// ---------------------------------------------------------------------------

// Size a canvas's pixel buffer to its on-screen (CSS) size, with sharp output on high-DPI screens.
// The canvas must have a CSS size (width/height or aspect-ratio); the buffer is made to match it.
function fitCanvasToCss(cvs) {
  const dpr = Math.max(1, Math.min(3, window.devicePixelRatio || 1));
  if (!cvs.style.width && !cvs.style.height && !cvs.style.aspectRatio && !cvs.className) {
    cvs.style.width = (cvs.clientWidth || cvs.width) + "px";      // unstyled canvas: freeze its size
    cvs.style.height = (cvs.clientHeight || cvs.height) + "px";   // so the buffer can never feed back
  }
  const w = Math.max(1, cvs.clientWidth || cvs.width);
  const h = Math.max(1, cvs.clientHeight || cvs.height);
  const pw = Math.round(w * dpr), ph = Math.round(h * dpr);
  if (cvs.width !== pw) cvs.width = pw;
  if (cvs.height !== ph) cvs.height = ph;
  return { w, h, dpr };
}

// Redraw a canvas whenever its on-screen size changes. The latest `fn` registered for a canvas
// wins (cvs._fdipRedraw), so a plugin can take over drawing of a canvas another plugin created.
function watchCanvas(cvs, fn) {
  cvs._fdipRedraw = fn;
  if (cvs._fdipRO || !window.ResizeObserver) { if (!window.ResizeObserver) fn(); return; }
  let last = "";
  cvs._fdipRO = new ResizeObserver(() => {
    if (!cvs.isConnected) { cvs._fdipRO.disconnect(); return; }
    const key = cvs.clientWidth + "x" + cvs.clientHeight + "@" + (window.devicePixelRatio || 1);
    if (key === last) return;
    last = key;
    try { if (cvs._fdipRedraw) cvs._fdipRedraw(); } catch (e) { console.error("Canvas redraw failed:", e); }
  });
  cvs._fdipRO.observe(cvs);
}

// Describes the container so plugins can draw it. Vertices are in math coordinates (y up).
function getContainerOutline() {
  const R = parseFloat(ctl("outerRNum").value) || 160;
  const shapeValue = ctl("shapeSelect").value;
  const verts = shapeValue === "circle" ? null : getContainerVertices(shapeValue, R);
  const polygon = !!(verts && verts.length >= 3);
  const extent = polygon ? verts.reduce((m, v) => Math.max(m, Math.hypot(v[0], v[1])), 0) : R;
  return {
    shape: polygon ? shapeValue : "circle",
    R: R,
    bounded: ctl("enforceBoundaryCheck").checked,
    vertices: polygon ? verts.map(v => [v[0], v[1]]) : null,
    extent: extent,
    area: containerArea()
  };
}

// Draw a layout: container outline, optional reference rings, units. Returns the scale used.
// layout: { units, outline? }   opts: see the keys read below (all optional).
function renderLayout(cvs, layout, opts) {
  opts = opts || {};
  const fit = fitCanvasToCss(cvs);
  const w = fit.w, h = fit.h;
  const ctx = cvs.getContext("2d");
  ctx.setTransform(fit.dpr, 0, 0, fit.dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);
  if (opts.background) { ctx.fillStyle = opts.background; ctx.fillRect(0, 0, w, h); }

  const outline = layout.outline || getContainerOutline();
  const units = layout.units || [];
  const extent = Math.max(1e-6, opts.extent || outline.extent);
  const scale = (Math.min(w, h) * (opts.fill || 0.43)) / extent;   // ONE scale for x and y: circles stay round
  const pal = Object.assign({
    gen0Fill: "rgba(34, 197, 94, 0.58)", gen0Stroke: "#e2e8f0",
    gen1Fill: "rgba(168, 85, 247, 0.78)", gen1Stroke: "#e2e8f0",
    activeFill: "rgba(245, 158, 11, 0.55)", activeStroke: "#fbbf24",
    ghostStroke: "rgba(100, 116, 139, 0.22)"
  }, opts.palette || {});

  ctx.save();
  ctx.translate(w / 2, h / 2);
  ctx.scale(scale, scale);
  if (opts.underlay) opts.underlay(ctx, scale);

  if (opts.showOutline !== false) {
    ctx.save();
    ctx.strokeStyle = outline.bounded ? "#38bdf8" : "#38bdf866";
    if (!outline.bounded) ctx.setLineDash([5 / scale, 5 / scale]);
    ctx.lineWidth = 2 / scale;
    ctx.beginPath();
    if (outline.vertices) {
      const v = outline.vertices;
      ctx.moveTo(v[0][0], -v[0][1]);
      for (let i = 1; i < v.length; i++) ctx.lineTo(v[i][0], -v[i][1]);
      ctx.closePath();
    } else {
      ctx.arc(0, 0, outline.R, 0, TAU);
    }
    ctx.stroke();
    ctx.restore();
  }
  if (opts.afterOutline) opts.afterOutline(ctx, scale);

  const rings = opts.rings || {};
  if (rings.rTheo > 0) {
    ctx.save(); ctx.setLineDash([6 / scale, 4 / scale]);
    ctx.strokeStyle = rings.rTheoColor || "#f59e0b"; ctx.lineWidth = 1.5 / scale;
    ctx.beginPath(); ctx.arc(0, 0, rings.rTheo, 0, TAU); ctx.stroke(); ctx.restore();
  }
  if (rings.rEff > 0) {
    ctx.strokeStyle = rings.rEffColor || "#22c55e"; ctx.lineWidth = (rings.rEffWidth || 2) / scale;
    ctx.beginPath(); ctx.arc(0, 0, rings.rEff, 0, TAU); ctx.stroke();
  }

  const count = opts.visibleCount == null ? units.length : opts.visibleCount;
  const minR = (opts.minRadiusPx || 0) / scale;
  const strokePx = (opts.unitStrokePx || 0.8) / scale;
  for (let i = 0; i < units.length; i++) {
    const u = units[i];
    const placed = i < count, active = i === opts.activeIndex;
    if (!placed && opts.showGhosts === false) continue;
    ctx.beginPath(); ctx.arc(u.x, -u.y, Math.max(u.r, minR), 0, TAU);
    if (active) {
      ctx.fillStyle = pal.activeFill; ctx.fill();
      ctx.strokeStyle = pal.activeStroke; ctx.lineWidth = 2.4 / scale; ctx.stroke();
      if (opts.guideLine) {
        ctx.save(); ctx.setLineDash([3 / scale, 3 / scale]);
        ctx.strokeStyle = pal.activeStroke; ctx.lineWidth = 1 / scale;
        ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(u.x, -u.y); ctx.stroke(); ctx.restore();
      }
    } else if (placed) {
      const g0 = (u.gen || 0) === 0;
      ctx.fillStyle = g0 ? pal.gen0Fill : pal.gen1Fill; ctx.fill();
      ctx.strokeStyle = g0 ? pal.gen0Stroke : pal.gen1Stroke; ctx.lineWidth = strokePx; ctx.stroke();
    } else {
      ctx.strokeStyle = pal.ghostStroke; ctx.lineWidth = 0.8 / scale; ctx.stroke();
    }
  }
  if (opts.overlay) opts.overlay(ctx, scale);
  ctx.restore();
  return { scale: scale, w: w, h: h, cx: w / 2, cy: h / 2 };
}

// --- Viewport cards (the main grid) ---------------------------------------
function layoutViewportCanvas(cvs) {
  // Square when there is room, never taller than ~60 % of the window, never shorter than 240 px.
  const cardW = cvs.parentElement ? cvs.parentElement.clientWidth : 340;
  const h = Math.round(Math.max(240, Math.min(cardW, window.innerHeight * 0.6)));
  if (cvs.style.height !== h + "px") cvs.style.height = h + "px";
}

let viewportResizeObserver = null;
function refreshViewportCanvases(grid, force) {
  grid.querySelectorAll("canvas.attempt-canvas").forEach(cvs => {
    layoutViewportCanvas(cvs);
    const key = cvs.clientWidth + "x" + cvs.clientHeight;
    if (!force && cvs._lastCss === key) return;      // unchanged: nothing to redraw (also prevents resize loops)
    cvs._lastCss = key;
    drawSingleViewport(cvs, cvs._sess);
  });
}
function watchViewportGrid(grid) {
  if (viewportResizeObserver || !window.ResizeObserver) return;
  viewportResizeObserver = new ResizeObserver(() => refreshViewportCanvases(grid, false));
  viewportResizeObserver.observe(grid);
}

function rebuildViewportDOM() {
  const grid = document.getElementById("viewportGrid");
  const maxViews = Math.max(1, parseInt(document.getElementById("viewportCountNum").value) || 1);
  const visible = sessions.slice(0, maxViews);
  grid.innerHTML = "";
  visible.forEach((sess) => {
    const card = document.createElement("div");
    card.className = "attempt-card " + (sess.status === "leader" ? "leader" : sess.status === "overtaken" ? "overtaken" : "");
    const badgeClass = sess.status === "leader" ? "badge-leader" : sess.status === "overtaken" ? "badge-overtaken" : "badge-testing";
    const badgeText = sess.status === "leader" ? "LEADER" : sess.status === "overtaken" ? "OVERTAKEN" : "TESTING";
    const header = document.createElement("div");
    header.className = "attempt-header";
    header.innerHTML = `<span><b>Attempt #${sess.id}</b> (off=${sess.offset.toFixed(2)}) &bull; \u03b7=${(sess.eta * 100).toFixed(2)}%</span><span class="attempt-badge ${badgeClass}">${badgeText}</span>`;
    const cvs = document.createElement("canvas");
    cvs.className = "attempt-canvas"; cvs._sess = sess;
    cvs.addEventListener("click", (e) => {
      if (!document.getElementById("drawToggle").checked || !cvs._viewScale) return;
      if (runRecord) { document.getElementById("statusBanner").textContent = "Press Clear sweep results to draw a new border."; return; }
      const rect = cvs.getBoundingClientRect();           // CSS pixels == drawing units after the DPR transform
      customPolygon.push([((e.clientX - rect.left) - rect.width / 2) / cvs._viewScale, (rect.height / 2 - (e.clientY - rect.top)) / cvs._viewScale]);
      document.getElementById("shapeSelect").value = "custom";
      renderAllViewports();
    });
    card.appendChild(header); card.appendChild(cvs); grid.appendChild(card);
  });
  // Cards only get their final width once ALL of them are in the grid, so size and draw in a second pass.
  refreshViewportCanvases(grid, true);
  watchViewportGrid(grid);
}

function drawSingleViewport(cvs, sess) {
  const outline = getContainerOutline();
  const R = outline.R;
  const shapeValue = ctl("shapeSelect").value;
  const res = renderLayout(cvs, { units: sess && sess.units ? sess.units : [], outline: outline }, {
    // Never zoom below the nominal container size R: otherwise the view would jump while a custom polygon is being clicked out.
    extent: Math.max(outline.R, outline.extent, sess ? sess.rEff : 0, 80),
    showOutline: !(shapeValue === "custom" && shownPolygon().length < 3),   // while still clicking out a polygon, show only the dots
    underlay: (ctx) => {
      if (!bgImage) return;
      ctx.save(); ctx.globalAlpha = parseFloat(document.getElementById("bgOpacity").value);
      const scale = Math.min((R * 2) / bgImage.width, (R * 2) / bgImage.height);
      ctx.drawImage(bgImage, -(bgImage.width * scale) / 2, -(bgImage.height * scale) / 2, bgImage.width * scale, bgImage.height * scale);
      ctx.restore();
    },
    afterOutline: (ctx, scale) => {
      if (shownPolygon().length === 0) return;
      ctx.fillStyle = "#f59e0b";
      for (const pt of shownPolygon()) { ctx.beginPath(); ctx.arc(pt[0], -pt[1], 3.5 / scale, 0, TAU); ctx.fill(); }
    }
  });
  cvs._viewScale = res.scale;
}

function renderAllViewports() { rebuildViewportDOM(); }

function buildIdleViewports() {
  if (runRecord) { rebuildViewportDOM(); return; }      // changing the view count keeps the results
  const nViews = Math.max(1, parseInt(document.getElementById("viewportCountNum").value) || 1);
  sessions = [];
  for (let i = 1; i <= nViews; i++) {
    sessions.push({ id: i, offset: 0, units: [], stepK: 0, done: true, eta: 0, rEff: 0, status: "testing", outcome: "Idle" });
  }
  rebuildViewportDOM();
}

function applyInterstitialStepDown(sess, r0, overlapUnits) {
  if (!document.getElementById("stepDownCheck").checked) return;
  const r1 = r0 * 0.154701;
  if (r1 < 1.5) return;
  const bounded = ctl("enforceBoundaryCheck").checked;
  const scanR = bounded ? (parseFloat(ctl("outerRNum").value) || 160) : computeEnclosingRadius(sess.units);
  const step = Math.max(r1 * 1.15, 2.5);
  for (let y = -scanR; y <= scanR; y += step) {
    for (let x = -scanR; x <= scanR; x += step) {
      if (containsCircle(x, y, r1) && !overlapsExisting(sess.units, x, y, r1, overlapUnits * 0.15)) {
        sess.units.push({ x, y, r: r1, gen: 1, step: sess.stepK });
      }
    }
  }
  sess.eta = computeSessionEfficiency(sess.units);
}

function finishSweep(headline) {
  running = false;
  updateLeaderPromotion();
  kernelFinalizeLeader();
  renderAllViewports();
  const btn = document.getElementById("toggleRunBtn");
  btn.textContent = "Start Sweep"; btn.classList.remove("running");
  const winner = sessions[0];
  const bestPct = winner ? (winner.eta * 100).toFixed(2) : "0.00";
  document.getElementById("statusBanner").textContent = headline || ("Sweep Complete! Leader: Attempt #" + (winner ? winner.id : 1) + " (" + bestPct + "%)");
  document.getElementById("completionPrompt").classList.add("show");
  pluginHooks.onSweepComplete.forEach(fn => { try { fn(winner, sessions); } catch (e) { console.error(e); } });
  renderAllViewports();    // plugins may move units (clumping): draw the layout they left
  // Written last, from the units themselves, so it matches the picture.
  const reach = winner ? winner.units.reduce((m, u) => Math.max(m, Math.hypot(u.x, u.y) + u.r), 0) : 0;
  document.getElementById("promptSummaryText").textContent = "Leader: Attempt #" + (winner ? winner.id : 1) +
    " | Efficiency: " + (winner ? (winner.eta * 100).toFixed(2) : "0.00") + "% | Farthest unit edge: " + reach.toFixed(1);
}

// Fit mode (kernel v2): the kernel searches for the smallest container, then the page shows that answer.
let fitHandle = null;
function runFitSweep() {
  const snap = collectLegacyConfig(0);
  const status = document.getElementById("statusBanner");
  const stop = (msg) => {
    running = false; fitHandle = null;
    const btn = document.getElementById("toggleRunBtn");
    btn.textContent = "Start Sweep"; btn.classList.remove("running");
    clearResults(msg);
  };
  if (!snap.container) return stop("Fit mode needs Enforce Outer Boundary Clip.");
  status.textContent = "Fitting the smallest container...";
  const handle = window.FDIP.kernel.runPipeline({ solverMode: "fit", stack: "legacy", config: snap.kernelCfg, container: snap.container });
  fitHandle = handle;
  handle.result.then(res => {
    if (fitHandle !== handle) return;                    // stopped or replaced
    fitHandle = null;
    const win = res.winner && res.attempts.find(a => a.index === res.winner.winnerId);
    if (!win || res.status !== "complete") return stop("Fit: no feasible size found (" + res.status + "). Raise the step cap or change the formula.");
    const c = win.spec.container;
    if (runRecord) runRecord.controls.outerRNum.value = String(+c.params.R.toFixed(3));   // the run keeps its fitted size
    if (runRecord && c.params.preset === "custom" && c.params.vertices) runRecord.polygon = c.params.vertices.map(v => [v[0], v[1]]);
    const sess = { id: win.index, offset: win.spec.overrides.offset || 0, r0: snap.r0, done: true, status: "testing", outcome: "Fit Complete",
      rExpr: snap.kernelCfg.legacy.rExpr, thetaExpr: snap.kernelCfg.legacy.tExpr, stepK: win.placed + win.skipped + 1,
      eta: win.eta, rEff: win.rEff != null ? win.rEff : snap.r0,
      units: win.units.map((u, i) => {
        const m = win.unitMeta[i], o = { x: u.coords[0], y: u.coords[1], r: u.params.r, gen: m.gen || 0, step: m.n != null ? m.n : 0 };
        if (m.formula) { o.rad = m.formula.rad; o.ang = m.formula.ang; }
        return o;
      }),
      _runner: { units: () => win.units, metas: () => win.unitMeta }, _static: true };
    sessions = [sess]; leaderSessionId = null;
    checkpoints.unshift({ attempt: sess.id, offset: sess.offset, placed: sess.units.length, r_eff: +sess.rEff.toFixed(2), efficiency_pct: +(sess.eta * 100).toFixed(2), outcome: "Fit R=" + c.params.R.toFixed(2) });
    document.getElementById("logContent").textContent = JSON.stringify(checkpoints, null, 2);
    document.getElementById("metricsBanner").textContent = "Smallest R: " + c.params.R.toFixed(2) + " | Sizes tried: " + res.attempts.length;
    finishSweep("Fit Complete! Smallest container R = " + c.params.R.toFixed(2));
  }).catch(e => { if (fitHandle === handle) stop("Fit failed: " + e.message); });
}

function stepSweep() {
  if (!running) return;
  const hw = HARDWARE[document.getElementById("hardwarePreset").value];
  const r0 = parseFloat(ctl("innerRNum").value) || 16;
  const R = parseFloat(ctl("outerRNum").value) || 160;
  const targetN = parseInt(ctl("targetNNum").value) || 55;
  const overlapUnits = getAllowedOverlapUnits(r0);
  const mode = document.getElementById("placementMode").value;
  const bounded = ctl("enforceBoundaryCheck").checked;
  const execMode = document.getElementById("execModeSelect").value;
  const nViews = Math.max(1, parseInt(document.getElementById("viewportCountNum").value) || 1);
  const jitter = parseFloat(document.getElementById("offsetStepNum").value) || 0.18;
  const rStep = Math.max(0.5, (2 * r0) - overlapUnits);
  const rExpr = ctl("rExprInput").value;
  const tExpr = document.getElementById("thetaExprInput").value;

  const maxConcurrent = execMode === "parallel" ? nViews : 1;
  const activeCount = sessions.filter(s => !s.done).length;
  if (activeCount < maxConcurrent && nextAttemptIdx <= totalAttempts) {
    const toSpawn = Math.min(maxConcurrent - activeCount, totalAttempts - nextAttemptIdx + 1);
    const useV2 = window.FDIP.kernel.getEngine() === "v2";
    for (let i = 0; i < toSpawn; i++) {
      const idx = nextAttemptIdx++;
      const off = (idx - 1) * jitter;
      sessions.push(useV2 ? createAttemptSessionKernel(idx, off, r0) : createAttemptSession(idx, off, r0));
    }
  }

  const activeSessions = sessions.filter(s => !s.done);
  if (activeSessions.length === 0 && nextAttemptIdx > totalAttempts) {
    finishSweep();
    return;
  }

  for (const sess of activeSessions) {
    if (sess._runner) {
      const adv = kernelAdvanceSession(sess, hw.batchSize);
      if (adv.halted) {
        running = false;
        document.getElementById("statusBanner").textContent = "Auto-Halted: Formula Error - " + adv.message;
        return;
      }
      if (adv.completed) {
        checkpoints.unshift({
          attempt: sess.id, offset: Number(sess.offset.toFixed(4)), placed: sess.units.length,
          r_eff: Number(sess.rEff.toFixed(2)), efficiency_pct: Number((sess.eta * 100).toFixed(2)), outcome: sess.outcome
        });
        document.getElementById("logContent").textContent = JSON.stringify(checkpoints, null, 2);
      }
      continue;
    }
    for (let b = 0; b < hw.batchSize; b++) {
      if (sess.units.length >= targetN || sess.stepK > hw.maxSteps) {
        sess.done = true;
        sess.outcome = sess.units.length >= targetN ? "Target Reached" : "Step Cap Reached";
        applyInterstitialStepDown(sess, r0, overlapUnits);
        checkpoints.unshift({
          attempt: sess.id, offset: Number(sess.offset.toFixed(4)), placed: sess.units.length,
          r_eff: Number(sess.rEff.toFixed(2)), efficiency_pct: Number((sess.eta * 100).toFixed(2)), outcome: sess.outcome
        });
        document.getElementById("logContent").textContent = JSON.stringify(checkpoints, null, 2);
        break;
      }
      let rad, ang;
      try {
        rad = evalCustomFormula(rExpr, sess.stepK, rStep, r0, R, sess.offset);
        ang = evalCustomFormula(tExpr, sess.stepK, rStep, r0, R, sess.offset);
      } catch (err) {
        running = false;
        document.getElementById("statusBanner").textContent = "Auto-Halted: Formula Error - " + err.message;
        return;
      }
      const seed = sess.units[0] || { x: 0, y: 0 };
      const rawX = seed.x + rad * Math.cos(ang), rawY = seed.y + rad * Math.sin(ang);
      let cx = rawX, cy = rawY;
      if (mode === "tangent") {
        const snapped = snapToTangent(sess.units, rawX, rawY, r0, overlapUnits);
        if (!snapped) { sess.stepK++; continue; }
        cx = snapped[0]; cy = snapped[1];
      } else {
        if (bounded && !containsCircle(cx, cy, r0)) {
          if (Math.hypot(cx, cy) > R * 1.45) { sess.done = true; sess.outcome = "Outer Boundary Breach"; break; }
          sess.stepK++; continue;
        }
        if (overlapsExisting(sess.units, cx, cy, r0, overlapUnits)) { sess.stepK++; continue; }
      }
      sess.units.push({ x: cx, y: cy, r: r0, gen: 0, step: sess.stepK, rad, ang });
      sess.rEff = computeEnclosingRadius(sess.units);
      sess.eta = computeSessionEfficiency(sess.units);
      sess.stepK++;
    }
  }

  updateLeaderPromotion();
  renderAllViewports();
  const completedCount = sessions.filter(s => s.done).length;
  const bestPct = sessions.length > 0 ? (sessions[0].eta * 100).toFixed(2) : "0.00";
  document.getElementById("statusBanner").textContent = "Running (" + execMode + ")... Leader: Attempt #" + (sessions[0] ? sessions[0].id : 1);
  document.getElementById("metricsBanner").textContent = "Best \u03b7: " + bestPct + "% | Completed: " + completedCount + "/" + totalAttempts;
  timerId = setTimeout(stepSweep, hw.delayMs);
}

document.getElementById("toggleRunBtn").addEventListener("click", () => {
  if (running) {
    running = false; if (timerId) clearTimeout(timerId);
    if (fitHandle) { fitHandle.cancel(); fitHandle = null; }
    const btn = document.getElementById("toggleRunBtn");
    btn.textContent = "Start Sweep"; btn.classList.remove("running");
    document.getElementById("statusBanner").textContent = "Stopped by User.";
    if (!sessions.some(x => x.units && x.units.length)) clearResults("Stopped by User.");
    return;
  }
  document.getElementById("completionPrompt").classList.remove("show");
  totalAttempts = Math.max(1, parseInt(document.getElementById("maxAttemptsNum").value) || 6);
  runRecord = null; runRecord = captureRun(); refreshRunBar();
  sessions = []; leaderSessionId = null; nextAttemptIdx = 1; running = true;
  const btn = document.getElementById("toggleRunBtn");
  btn.textContent = "Stop Sweep"; btn.classList.add("running");
  if (window.FDIP.kernel.getEngine() === "v2" && document.getElementById("solveModeSelect").value === "fit") runFitSweep();
  else stepSweep();
});

document.getElementById("clearResultsBtn").className = document.getElementById("openLogBtn").className;
document.getElementById("clearResultsBtn").addEventListener("click", () => clearResults());
["input", "change", "click"].forEach(type => document.addEventListener(type, refreshRunBar));

document.getElementById("dismissPromptBtn").addEventListener("click", () => document.getElementById("completionPrompt").classList.remove("show"));
document.getElementById("openLogBtn").addEventListener("click", () => document.getElementById("logModal").classList.add("open"));
document.getElementById("closeLogBtn").addEventListener("click", () => document.getElementById("logModal").classList.remove("open"));
document.getElementById("clearLogBtn").addEventListener("click", () => { checkpoints = []; document.getElementById("logContent").textContent = "Log cleared."; });

// --- Software Updater / Plugin Loader Logic ---
const loadedPluginNames = new Set();

async function fetchAndLoadPlugins() {
  try {
    const res = await fetch("/api/plugins");
    const list = await res.json();
    list.forEach(p => {
      if (!loadedPluginNames.has(p.name)) {
        try {
          new Function("FDIP", p.code)(window.FDIP);
          loadedPluginNames.add(p.name);
        } catch (err) {
          console.error("Plugin error in " + p.name, err);
        }
      }
    });
    document.getElementById("pluginCount").textContent = loadedPluginNames.size;
    document.getElementById("updaterStatus").textContent =
      loadedPluginNames.size > 0 ? "Active plugins: " + [...loadedPluginNames].join(", ") : "Installed plugins: none";
  } catch (e) {
    console.error("Failed to fetch plugins:", e);
  }
}

document.getElementById("openUpdaterBtn").addEventListener("click", () => document.getElementById("updaterModal").classList.add("open"));
document.getElementById("closeUpdaterBtn").addEventListener("click", () => document.getElementById("updaterModal").classList.remove("open"));
document.getElementById("reloadPluginsBtn").addEventListener("click", fetchAndLoadPlugins);

document.getElementById("installPluginBtn").addEventListener("click", async () => {
  const name = (document.getElementById("pluginNameInput").value || "custom_update").trim();
  const code = document.getElementById("pluginCodeInput").value.trim();
  if (!code) return;
  const res = await fetch("/api/install_plugin", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, code })
  });
  const out = await res.json();
  if (out.ok) {
    document.getElementById("pluginCodeInput").value = "";
    await fetchAndLoadPlugins();
    document.getElementById("updaterStatus").textContent = "Installed & applied: " + out.saved;
  } else {
    document.getElementById("updaterStatus").textContent = "Error: " + out.error;
  }
});

function updateEngineBadge() {
  const isV2 = window.FDIP.kernel.getEngine() === "v2";
  const baseTitle = document.title.replace(/( \[KERNEL v2\])+$/, "");
  const solveSel = document.getElementById("solveModeSelect");
  if (solveSel) { solveSel.disabled = !isV2; if (!isV2) solveSel.value = "manual"; }
  document.title = isV2 ? baseTitle + " [KERNEL v2]" : baseTitle;
  const h1 = document.querySelector("#sidebar h1");
  if (h1) {
    let badge = document.getElementById("kernelEngineBadge");
    if (isV2 && !badge) {
      badge = document.createElement("span");
      badge.id = "kernelEngineBadge";
      badge.textContent = "KERNEL v2";
      badge.style.cssText = "margin-left:6px;padding:1px 5px;font-size:10px;border-radius:4px;background:#0284c7;color:#f8fafc;vertical-align:middle;";
      h1.appendChild(badge);
    } else if (!isV2 && badge) {
      badge.remove();
    }
  }
}

const _origSetEngine = window.FDIP.kernel.setEngine;
window.FDIP.kernel.setEngine = function (v) {
  const res = _origSetEngine(v);
  updateEngineBadge();
  return res;
};

const _engParam = new URLSearchParams(window.location.search).get("engine");
window.FDIP.kernel.setEngine(_engParam === "v1" ? "v1" : "v2");

syncOverlapLimits();
buildIdleViewports();
fetchAndLoadPlugins();
</script>
</body>
</html>
"""


# --- About dialog (license notice, source link, credits) --------------------------------------
# Shown from a small link in every FDIP web page. Deployers who run a modified version for others
# should point FDIP_SOURCE_URL at the repository that contains *their* modified source.
SOURCE_URL = os.environ.get("FDIP_SOURCE_URL", "https://github.com/Zeflrur/PlayCED")

ABOUT_JS = r"""
(function () {
  const cfg = window.FDIP_ABOUT || {};
  function add(parent, tag, css, text) {
    const e = document.createElement(tag);
    if (css) e.style.cssText = css;
    if (text != null) e.textContent = text;
    parent.appendChild(e);
    return e;
  }
  function addLink(parent, label, href) {
    const a = add(parent, "a", "color:#38bdf8;", label);
    a.href = href; a.target = "_blank"; a.rel = "noopener noreferrer";
    return a;
  }
  function versionInfo() {
    const build = (document.title.match(/\((V1\.\d+)\)/) || [])[1];
    const lines = [cfg.app + " v" + cfg.version + (build ? " (build " + build + ")" : ""),
                   "License: AGPL-3.0-or-later", "Source: " + cfg.source,
                   "Browser: " + navigator.userAgent, "Screen: " + screen.width + "x" + screen.height + " @" + (window.devicePixelRatio || 1) + "x"];
    if (typeof loadedPluginNames !== "undefined" && loadedPluginNames.size !== undefined)
      lines.push("Plugins (" + loadedPluginNames.size + "): " + Array.from(loadedPluginNames).sort().join(", "));
    return lines.join("\n");
  }
  function close() {
    const m = document.getElementById("fdipAboutModal");
    if (m) m.remove();
    document.removeEventListener("keydown", onKey, true);
  }
  function onKey(e) { if (e.key === "Escape") { e.stopPropagation(); close(); } }
  function open() {
    close();
    const build = (document.title.match(/\((V1\.\d+)\)/) || [])[1];
    const wrap = add(document.body, "div", "position:fixed;inset:0;background:rgba(2,6,23,0.82);display:flex;align-items:center;justify-content:center;z-index:100000;padding:16px;");
    wrap.id = "fdipAboutModal";
    wrap.addEventListener("click", (e) => { if (e.target === wrap) close(); });
    const card = add(wrap, "div", "background:#1e293b;border:1px solid #475569;border-radius:10px;max-width:580px;width:100%;max-height:92vh;overflow:auto;padding:18px;color:#f8fafc;font:13px/1.5 system-ui,sans-serif;display:flex;flex-direction:column;gap:12px;");
    const head = add(card, "div", "display:flex;justify-content:space-between;align-items:flex-start;gap:10px;");
    const titles = add(head, "div");
    add(titles, "div", "font-size:17px;font-weight:700;color:#38bdf8;", "About " + (cfg.product || "PlayCED - An FDIP Engine"));
    add(titles, "div", "color:#94a3b8;", cfg.app + " \u00b7 version " + cfg.version + (build ? " \u00b7 build " + build : ""));
    const x = add(head, "button", "", "Close"); x.onclick = close;
    add(card, "div", "color:#cbd5e1;", "A zero-dependency, plugin-based engine for formula-driven layouts and packing (\u03c4 = 2\u03c0).");

    const lic = add(card, "div", "background:#0f172a;border:1px solid #334155;border-radius:8px;padding:10px;display:flex;flex-direction:column;gap:6px;");
    add(lic, "div", "font-size:11px;text-transform:uppercase;color:#94a3b8;", "License");
    add(lic, "div", "", "Copyright \u00a9 2026 Zeflrur. Free software under the GNU Affero General Public License, version 3 or (at your option) any later version.");
    add(lic, "div", "color:#fde68a;", "This program comes with ABSOLUTELY NO WARRANTY. You may redistribute and modify it under the terms of that license. If you run a modified version for other people over a network, the license requires you to offer them the corresponding source code.");
    const links = add(lic, "div", "display:flex;gap:14px;flex-wrap:wrap;");
    addLink(links, "Source code", cfg.source);
    addLink(links, "Report an issue", cfg.source.replace(/\/+$/, "") + "/issues");
    addLink(links, "License text", "https://www.gnu.org/licenses/agpl-3.0.html");

    const cr = add(card, "div", "background:#0f172a;border:1px solid #334155;border-radius:8px;padding:10px;display:flex;flex-direction:column;gap:4px;");
    add(cr, "div", "font-size:11px;text-transform:uppercase;color:#94a3b8;", "Credits");
    add(cr, "div", "", "Author & maintainer: Zeflrur");
    add(cr, "div", "", "Development assistance: Gemini (Google AI), session ref. FDIP-SANDBOX-PIPELINE-TAU; Claude (Anthropic)");
    add(cr, "div", "", "Roadmap and feature brainstorming: Claude (Anthropic)");
    add(cr, "div", "color:#94a3b8;font-size:12px;", "The AI systems were used as development tools. They are credited here for transparency and are not authors, owners or licensors of this project.");

    const row = add(card, "div", "display:flex;gap:8px;align-items:center;flex-wrap:wrap;");
    const copy = add(row, "button", "", "Copy version info");
    copy.onclick = () => {
      const text = versionInfo();
      const done = () => { copy.textContent = "Copied!"; setTimeout(() => { copy.textContent = "Copy version info"; }, 1800); };
      const fallback = () => {
        const t = add(document.body, "textarea", "position:fixed;opacity:0;", text);
        t.select(); try { document.execCommand("copy"); done(); } catch (err) { copy.textContent = "Copy not available"; }
        t.remove();
      };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, fallback);
      else fallback();
    };
    add(row, "span", "color:#94a3b8;font-size:12px;", "Versions, browser and plugin list only. Nothing is sent anywhere.");
    document.addEventListener("keydown", onKey, true);
  }
  const link = document.getElementById("fdipAboutLink");
  if (link) {
    link.textContent = "v" + cfg.version + " \u00b7 AGPL-3.0+ \u00b7 About";
    link.href = "#about";
    link.title = "License, source code and credits";
    link.onclick = (e) => { e.preventDefault(); open(); };
  }
  window.fdipShowAbout = open;
})();
"""


def _load_optional_json(rel_path):
    full = os.path.join(os.path.dirname(os.path.abspath(__file__)), rel_path)
    if not os.path.isfile(full):
        return None
    try:
        with open(full, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def inject_about(page, app_name):
    page = page.replace("@@PRODUCT_FULL@@", PRODUCT_FULL).replace("@@PRODUCT_NAME@@", PRODUCT_NAME)
    cfg = json.dumps({"app": app_name, "product": PRODUCT_FULL, "version": VERSION, "source": SOURCE_URL}).replace("</", "<\\/")
    manifest_obj = _load_optional_json("MANIFEST.json")
    branding_obj = _load_optional_json("branding.json")
    extra_globals = ""
    if manifest_obj is not None:
        extra_globals += "window.FDIP_MANIFEST = " + json.dumps(manifest_obj).replace("</", "<\\/") + ";"
    if branding_obj is not None:
        extra_globals += "window.FDIP_BRANDING = " + json.dumps(branding_obj).replace("</", "<\\/") + ";"
    block = "<script>window.FDIP_ABOUT = " + cfg + ";" + extra_globals + "</script>\n<script>" + ABOUT_JS + "</script>\n"
    return page.replace("</body>", block + "</body>", 1)


class ModularHandler(http.server.BaseHTTPRequestHandler):
    def _send_bytes(self, status, body, ctype):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, payload, status=200):
        self._send_bytes(status, json.dumps(payload).encode("utf-8"), "application/json")

    def _read_json(self):
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if ctype != "application/json":
            raise ValueError("Content-Type must be application/json")
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            raise ValueError("Bad Content-Length")
        if length <= 0 or length > MAX_BODY_BYTES:
            raise ValueError("Request body missing or larger than 2 MB")
        data = json.loads(self.rfile.read(length).decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("JSON object expected")
        return data

    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if not request_is_local(self.headers):
            return self._send_json({"ok": False, "error": "Forbidden"}, 403)
        path = urlparse(self.path).path

        if path == "/api/plugins":
            plugins = []
            if not SAFE_MODE:
                os.makedirs(PLUGIN_DIR, exist_ok=True)
                for fname in sorted(os.listdir(PLUGIN_DIR)):
                    if fname.endswith(".js"):
                        with open(os.path.join(PLUGIN_DIR, fname), "r", encoding="utf-8") as f:
                            code = f.read()
                        if not is_tombstone(code):
                            plugins.append({"name": fname[:-3], "code": code})
            return self._send_json(plugins)

        if path.startswith("/api/"):
            return self._send_json({"ok": False, "error": "Unknown endpoint"}, 404)

        if path in ("/", "/index.html"):
            page = HTML_APP
            if SAFE_MODE:
                banner = ("<script>window.FDIP_SAFE_MODE=true;document.addEventListener('DOMContentLoaded',function(){"
                          "var b=document.createElement('div');b.textContent='SAFE MODE - plugins disabled';"
                          "b.style.cssText='position:fixed;top:0;left:50%;transform:translateX(-50%);z-index:99999;"
                          "background:#78350f;color:#fde68a;padding:2px 12px;font:700 11px system-ui;border-radius:0 0 6px 6px;';"
                          "document.body.appendChild(b);});</script>")
                page = page.replace("</head>", banner + "</head>", 1)
            page = inject_about(page, PRODUCT_NAME + " Modular Host")
            return self._send_bytes(200, page.encode("utf-8"), "text/html; charset=utf-8")

        self._send_json({"ok": False, "error": "Not found"}, 404)

    def do_POST(self):
        if not request_is_local(self.headers):
            return self._send_json({"ok": False, "error": "Forbidden"}, 403)
        path = urlparse(self.path).path
        if path != "/api/install_plugin":
            return self._send_json({"ok": False, "error": "Unknown endpoint"}, 404)
        try:
            data = self._read_json()
            safe_name = safe_plugin_name(data.get("name"))
            code = data.get("code", "")
            if not isinstance(code, str):
                raise ValueError("'code' must be a string")
            os.makedirs(PLUGIN_DIR, exist_ok=True)
            with open(os.path.join(PLUGIN_DIR, f"{safe_name}.js"), "w", encoding="utf-8", newline="\n") as f:
                f.write(code)
            self._send_json({"ok": True, "saved": f"{safe_name}.js"})
        except Exception as exc:
            self._send_json({"ok": False, "error": str(exc)}, 400)


def main():
    os.makedirs(PLUGIN_DIR, exist_ok=True)
    port, explicit = 8765, False
    if len(sys.argv) > 1 and sys.argv[1].isdigit():
        port, explicit = int(sys.argv[1]), True

    try:
        httpd = socketserver.TCPServer(("127.0.0.1", port), ModularHandler)
    except OSError:
        if explicit:
            raise
        # Default port is busy (e.g. another host is already running): use any free port.
        httpd = socketserver.TCPServer(("127.0.0.1", 0), ModularHandler)

    with httpd:
        port = httpd.server_address[1]
        url = f"http://127.0.0.1:{port}"
        print(f"{PRODUCT_NAME} Modular Host v{VERSION} running at {url}")
        print(f"Plugin directory: {PLUGIN_DIR}")
        if SAFE_MODE:
            print("SAFE MODE: plugins are disabled.")
        if not os.environ.get("FDIP_NO_BROWSER"):
            threading.Timer(0.6, lambda: webbrowser.open(url)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print(f"\nShutting down {PRODUCT_NAME} Modular Host.")


if __name__ == "__main__":
    main()
