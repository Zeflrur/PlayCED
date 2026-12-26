# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
import hashlib
import http.server
import json
import os
import re
import socketserver
import threading
import webbrowser
from urllib.parse import urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HOST_PLUGIN_DIR = os.path.join(BASE_DIR, "plugins")
SANDBOX_PLUGIN_DIR = os.path.join(BASE_DIR, "sandbox_plugins")
VERSION = "0.7.29.0"
# The Control Center that started this server, if one did. It knows the way back to the other tools.
CONTROL_URL = os.environ.get("FDIP_CONTROL_URL") if re.fullmatch(r"http://127\.0\.0\.1:\d{1,5}", os.environ.get("FDIP_CONTROL_URL") or "") else None
PRODUCT_NAME = "PlayCED"                      # short form (logo, headers)
PRODUCT_DESCRIPTOR = "An FDIP Engine"           # full form is PRODUCT_NAME + " - " + PRODUCT_DESCRIPTOR
PRODUCT_FULL = PRODUCT_NAME + " - " + PRODUCT_DESCRIPTOR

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


# The browser lets a page of this server talk to this server only (see the same list in fdip_host.py).
PAGE_RULES = "; ".join(("default-src 'self'", "script-src 'self' 'unsafe-inline' 'unsafe-eval' blob:", "style-src 'self' 'unsafe-inline'", "img-src 'self' data: blob:", "media-src 'self' data: blob:",
                        "connect-src 'self' data: blob:", "font-src 'self' data:", "worker-src 'self' blob:", "frame-src 'self' blob: data:", "object-src 'none'", "base-uri 'none'", "form-action 'none'", "frame-ancestors 'none'"))


def may_promote(name, code):
    """A built-in part of the main app is not replaced from a page, unless the server was started with FDIP_DEV=1."""
    if os.environ.get("FDIP_DEV") == "1" or HOST_PLUGIN_DIR != os.path.join(BASE_DIR, "plugins"):
        return True
    try:
        with open(os.path.join(BASE_DIR, "data", "shipped_plugins.json"), encoding="utf-8") as f:
            want = {k.lower(): v for k, v in json.load(f).items()}.get(name.lower())
    except (OSError, ValueError, AttributeError):
        return True
    return want is None or hashlib.sha256(code.encode("utf-8")).hexdigest() == want


def safe_plugin_name(raw):
    name = re.sub(r"[^a-zA-Z0-9_-]", "_", str(raw or "")).strip("_")[:80]
    return name or "plugin"


def is_tombstone(code):
    """Files the UI 'deletes' by overwriting them with a marker comment."""
    head = (code or "").lstrip()[:40]
    return head.startswith("// Deleted") or head.startswith("// removed")


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>@@PRODUCT_FULL@@: Lite Sandbox &amp; Updater</title>
<style>
  * { box-sizing: border-box; }
  body { margin: 0; background: #0f172a; color: #f8fafc; font-family: system-ui, sans-serif; padding: 14px; display: flex; flex-direction: column; gap: 12px; }
  .topbar { display: flex; justify-content: space-between; align-items: center; background: #1e293b; padding: 10px 14px; border-radius: 8px; border: 1px solid #334155; }
  h2 { margin: 0; font-size: 15px; color: #38bdf8; }
  .grid { display: grid; grid-template-columns: 1.15fr 1fr; gap: 12px; }
  .card { background: #1e293b; border: 1px solid #334155; border-radius: 8px; padding: 12px; display: flex; flex-direction: column; gap: 8px; }
  textarea { width: 100%; height: 250px; background: #090d16; color: #e2e8f0; border: 1px solid #334155; border-radius: 6px; padding: 10px; font-family: monospace; font-size: 12px; line-height: 1.45; resize: vertical; }
  input { background: #090d16; color: #f8fafc; border: 1px solid #475569; border-radius: 6px; padding: 6px 8px; font-size: 12px; }
  button { background: #334155; color: #fff; border: 1px solid #475569; border-radius: 6px; padding: 7px 12px; font-size: 12px; font-weight: 600; cursor: pointer; }
  button:disabled { opacity: 0.45; cursor: not-allowed; }
  button.primary { background: #38bdf8; color: #0f172a; border: none; }
  button.success { background: #22c55e; color: #052e16; border: none; }
  button.amber { background: #f59e0b; color: #0f172a; border: none; }
  .row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
  #reportBox { background: #090d16; border: 1px solid #334155; border-radius: 6px; padding: 10px; font-family: monospace; font-size: 12px; min-height: 85px; white-space: pre-wrap; }
  #mountStage { background: #090d16; border: 1px dashed #475569; border-radius: 6px; padding: 10px; min-height: 120px; }
  .badge { font-size: 11px; padding: 3px 8px; border-radius: 999px; background: #334155; color: #e2e8f0; }
</style>
</head>
<body>
  <div class="topbar">
    <div class="row">
      <!--WAY_BACK--><h2>@@PRODUCT_NAME@@ Lite Sandbox</h2>
      <span id="depthBadge" class="badge">Tier 0 (Max Depth: 1)</span>
      <span id="gateBadge" class="badge">Status: Untested</span>
      <a id="fdipAboutLink" href="#about" style="color:#38bdf8;font-size:12px;text-decoration:none;">About</a>
    </div>
    <div class="row" id="sandboxToolbar">
      <button class="amber" id="toggleUpdaterBtn">Sandbox Updater (<span id="sbCount">0</span>)</button>
    </div>
  </div>

  <div id="updaterDrawer" class="card" style="display:none; border-color:#f59e0b;">
    <div class="row" style="justify-content:space-between;">
      <strong style="color:#f59e0b; font-size:13px;">Sandbox Self-Updater (Installs to ./sandbox_plugins/)</strong>
      <button onclick="document.getElementById('updaterDrawer').style.display='none'">Close</button>
    </div>
    <div class="row">
      <input id="sbModName" placeholder="Upgrade name (e.g. line_numbers_and_version)" style="flex:1;" />
      <button class="amber" id="installSbBtn">Install Sandbox Upgrade</button>
    </div>
    <textarea id="sbModCode" style="height:120px;" placeholder="Paste sandbox upgrade plugin (function(SANDBOX){ ... })(window.SANDBOX)"></textarea>
  </div>

  <div class="grid">
    <div class="card" id="editorCard">
      <div class="row" style="justify-content:space-between;">
        <span style="font-size:12px; color:#94a3b8;">Host Plugin Code Under Test:</span>
        <span id="metaReadout" style="font-size:11px; color:#38bdf8;">No module parsed</span>
      </div>
      <div id="editorWrap" style="display:flex; width:100%;">
        <textarea id="codeArea" placeholder="Paste FDIP host plugin skeleton here..."></textarea>
      </div>
      <div class="row">
        <button class="primary" id="testBtn">Run / Retry Validation</button>
        <button class="success" id="promoteBtn" disabled>Promote to ./plugins/</button>
      </div>
    </div>

    <div class="card">
      <span style="font-size:12px; color:#94a3b8;">Verification &amp; Runtime Feedback:</span>
      <div id="reportBox">Waiting for code input...</div>
      <span style="font-size:12px; color:#94a3b8;">Live Mounted Preview Stage:</span>
      <div id="mountStage"></div>
    </div>
  </div>
<script>
const TAU = 2 * Math.PI;
let isVerified = false;
let verifiedName = "custom_plugin";
let verifiedCode = "";

const MOCK_UNITS = Array.from({ length: 36 }, (_, i) => ({
  x: Math.cos(i * 2.39996) * Math.sqrt(i) * 18,
  y: Math.sin(i * 2.39996) * Math.sqrt(i) * 18,
  r: 14, gen: i < 30 ? 0 : 1, step: i
}));

const MOCK_SESSIONS = Array.of(
  { id: 2, offset: 0.15, units: MOCK_UNITS, eta: 0.835, rEff: 138.0, status: "leader", rExpr: "r_step * sqrt(n + offset)", thetaExpr: "n * tau / (phi ** 2)" },
  { id: 1, offset: 0.00, units: MOCK_UNITS.slice(0, 28), eta: 0.742, rEff: 146.0, status: "overtaken", rExpr: "r_step * sqrt(n + offset)", thetaExpr: "n * tau / (phi ** 2)" }
);

function lockPromotion(reason) {
  isVerified = false;
  document.getElementById("promoteBtn").disabled = true;
  const badge = document.getElementById("gateBadge");
  badge.textContent = "Status: " + reason;
  badge.style.background = "#78350f";
  badge.style.color = "#fde68a";
}

function unlockPromotion(name, code) {
  isVerified = true;
  verifiedName = name;
  verifiedCode = code;
  document.getElementById("promoteBtn").disabled = false;
  const badge = document.getElementById("gateBadge");
  badge.textContent = "Status: PASS (Ready to Promote)";
  badge.style.background = "#14532d";
  badge.style.color = "#86efac";
}

function buildMockHostAPI(stageEl, onRuntimeErr) {
  const claims = [], claim = (kind, id) => { claims.push({ kind, id: String(id) }); };      // what the plugin adds under a name of its own
  stageEl.innerHTML = "";
  const api = {
    TAU, PHI: (1 + Math.sqrt(5)) / 2, PRESETS: {},
    getSessions: () => MOCK_SESSIONS,
    getLeader: () => MOCK_SESSIONS.at(0),
    getAttempts: () => MOCK_SESSIONS.map((s, i) => ({ index: s.id, status: "complete", placement: "formula", offset: s.offset, scale: null, size: null, area: null, units: s.units.length, fillers: 0, count: s.units.length, covered: s.eta, reach: s.rEff, skipped: 0, winner: i === 0, whole: true })),
    takeThing: () => true, things: { TYPE: "application/x-playced+json", NAMES: {}, pack: (K, what, settings, name) => ({ kind: "fdip.thing", schemaVersion: 1, what, name, settings }), read: () => null, into: (K, settings) => settings, words: () => "", picture: () => null, offer: () => {}, accept: () => () => {}, knock: async () => false, send: async () => "new", listen: () => () => {} },
    showAttempt: () => true, getShown: () => MOCK_SESSIONS.at(0), watchShown: () => () => {}, attemptLayout: () => null,
    getCheckpoints: () => Array.of({ attempt: 2, offset: 0.15, placed: 36, r_eff: 138.0, efficiency_pct: 83.5, outcome: "Target Reached" }),
    getConfig: () => ({ R: 150, r0: 14, targetN: 36, bounded: true, shape: "circle", rExpr: MOCK_SESSIONS.at(0).rExpr, thetaExpr: MOCK_SESSIONS.at(0).thetaExpr }),
    theoreticalMinRadius: (N, r0) => N >= 1 ? r0 * (1 + 2 * (Math.sqrt(9.8696 + 14.5104 * (N - 1)) - 3.1416) / 7.2552) : 0,   // the host also knows the proven small counts
    fullSizeCircle: (units) => ({ count: (units || []).length, limit: api.theoreticalRadiusFor(units), x: 0, y: 0, radius: 150 }),
    containsCircle: (x, y, r) => Math.hypot(x, y) + r <= 150 + 1e-6,
    getAllowedOverlapUnits: () => 0,
    theoreticalRadiusFor: (units) => api.theoreticalMinRadius((units || []).length, ((units || [])[0] || { r: 10 }).r),
    registerFormula: (k, label) => { claim("formula", k); const d = document.createElement("div"); d.textContent = "+ Formula: " + label; stageEl.appendChild(d); },
    addToolbarButton: (label, fn) => {
      claim("button", label);
      const b = document.createElement("button"); b.textContent = "[Toolbar] " + label;
      b.onclick = () => { try { fn(); } catch (e) { onRuntimeErr(e); } };
      stageEl.appendChild(b);
    },
    registerToolbarGroup: (group) => { claim("toolbar group", group); },
    getToolbar: () => [],
    openResults: () => {}, openSweepSet: () => {}, fillPlaces: () => {},
    addCompletionAction: (label, fn) => {
      claim("result button", label);
      const b = document.createElement("button"); b.textContent = "[Action] " + label; b.className = "primary";
      b.onclick = () => { try { fn(); } catch (e) { onRuntimeErr(e); } };
      stageEl.appendChild(b);
    },
    onSweepComplete: (fn) => { try { fn(MOCK_SESSIONS.at(0), MOCK_SESSIONS); } catch (e) { onRuntimeErr(e); } },
    onRunComplete: (fn) => { try { fn(Object.freeze({ schemaVersion: 1, kind: "fdip.blueprint", mock: true, attempts: [], finalUnits: [], unitMeta: [] })); } catch (e) { onRuntimeErr(e); } },
    openPluginModal: (html) => {
      const box = document.createElement("div");
      box.style.cssText = "margin-top:8px;padding:8px;background:#1e293b;border:1px solid #38bdf8;border-radius:6px;";
      box.innerHTML = html;
      stageEl.appendChild(box);
    },
    closePluginModal: () => {},
    onCleanup: () => {},
    registerBorderMaker: (m) => { if (!m || !m.id || m.apiVersion !== 1 || typeof m.open !== "function") throw new Error("A border maker needs id, apiVersion 1, name and open(desk)."); },
    registerPart: (part) => {
      claim("screen part", part.id);
      const record = Object.freeze({ schemaVersion: 1, kind: "fdip.blueprint", mock: true, attempts: [], finalUnits: [], unitMeta: [] });
      part.places.forEach(place => {
        const box = document.createElement("div"); box.style.cssText = "margin-top:8px;padding:8px;border:1px dashed #475569;border-radius:6px;"; stageEl.appendChild(box);
        try { part.mount(box, { place, size: place === "results.summary" ? "full" : "line", record, summary: () => api.kernel.summarizeRun(record), health: () => api.kernel.checkLayout(record), openResults: () => {} }); } catch (e) { onRuntimeErr(e); }
      });
    },
    getSettings: () => Object.assign(api.kernel.cleanSettings({}), _settings),
    setSettings: (changes) => { Object.assign(_settings, changes); return api.getSettings(); },
    addMenu: (menu) => { if (!menu || !menu.id || typeof menu.where !== "string" || typeof menu.items !== "function") throw new Error("A menu needs id, where and items()."); claim("menu", menu.id); return () => {}; },
    getFace: () => [],
    showPart: () => {},
    getPlugins: async () => [],
    syncPlugins: async () => ({ changed: 0, failed: [] }),
    // Rendering helpers (simplified for the mock host; the real host draws the actual layout)
    layoutPrefs: { showRTheo: false },
    addNote: () => {},
    registerExample: () => {}, getExamples: () => [], tryExample: () => true, registerExampleWindow: () => {}, layoutOf: () => null,
    unitPath: (ctx, u) => { ctx.beginPath(); ctx.arc(u.x, -u.y, u.r, 0, 2 * Math.PI); },
    saveRun: () => {}, saveFile: (name) => name, getUnit: () => null, runAgain: () => false, board: { problems: () => [], settle: (points) => ({ points, R: 1 }), asUnit: (points) => ({ points, R: 1, middle: [0, 0], moved: 0 }), roundCorners: (points) => points, STARTS: [] }, limits: { PLANE: { equal: 0.9069, withFillers: 0.9503 }, yardsticks: () => null, previews: () => null, leastCircle: () => 0 }, cut: { UNITS: { mm: { label: "mm", per: 1, digits: 4 } }, plan: () => ({ ok: false, problems: [], notes: [], cuts: [], border: null, figures: null, tight: [] }), write: () => "" },
    getContainerOutline: () => ({ shape: "circle", R: 150, bounded: true, vertices: null, extent: 150, area: Math.PI * 150 * 150 }),
    fitCanvas: (cvs) => ({ w: cvs.width, h: cvs.height, dpr: 1 }),
    watchCanvas: (cvs, fn) => { cvs._fdipRedraw = fn; try { fn(); } catch (e) { onRuntimeErr(e); } },
    renderLayout: (cvs) => {
      const ctx = cvs.getContext("2d");
      ctx.fillStyle = "#090d16"; ctx.fillRect(0, 0, cvs.width, cvs.height);
      return { scale: 1, w: cvs.width, h: cvs.height, cx: cvs.width / 2, cy: cvs.height / 2 };
    },
    // Kernel v0.4 mock mirror (keeps Sandbox API surface aligned with fdip_host.py)
    kernel: (function () {
      let _engine = "v1";
      const _settings = {};
      const _geoms = new Map([["default_circle_geometry", { id: "default_circle_geometry", apiVersion: 1, dim: 2 }]]);
      const _stages = { seed: new Map(), propose: new Map(), adjust: new Map(), validate: new Map(), finalize: new Map() };
      const _modes = new Map([["manual", { id: "manual", apiVersion: 1 }]]);
      class KernelError extends Error { constructor(code, msg, data) { super(msg || code); this.code = code; this.data = data; } }
      class KernelHalt extends Error { constructor(code, msg) { super(msg || code); this.code = code; } }
      const _ok = () => ({ ok: true, errors: [] });
      return {
        apiVersion: 1,
        limits: { maxUnits: 20000, maxRetriesPerStep: 8, maxScaleFactor: 256, maxPairChecks: 50000000, opsCeiling: 200000, maxDim: 32 },
        getEngine: () => _engine,
        setEngine: (v) => { _engine = (v === "v2") ? "v2" : "v1"; return _engine; },
        registerGeometry: (g) => { _geoms.set(g.id, g); return g.id; },
        getGeometry: (id) => _geoms.get(id),
        listGeometries: () => Array.from(_geoms.keys()),
        registerStage: (stage, fn, opts) => { const id = (opts && opts.id) || "mock_stage"; if (_stages[stage]) _stages[stage].set(id, { id, stage }); return id; },
        unregisterStage: (stage, id) => !!(_stages[stage] && _stages[stage].delete(id)),
        listStages: () => ({ seed: [], propose: [], adjust: [], validate: [], finalize: [] }),
        registerSolverMode: (m) => { _modes.set(m.id, m); return m.id; },
        getSolverMode: (id) => _modes.get(id),
        run: () => Promise.resolve({ status: "complete", winnerId: null, blueprint: null, attempts: [], units: [], count: 0, eta: null, rEff: null, unitsHash: null }),
        clearLastBlueprint: () => {}, setLastBlueprint: () => {},
        exportBlueprint: () => "{}", importBlueprint: () => ({ ok: false, blueprint: null, error: { path: "", reason: "SANDBOX_MOCK", message: "" } }), validateBlueprint: () => null, trimBlueprint: (bp) => bp, attemptTable: () => [], attemptRecord: () => null, closestPair: () => null, diffBlueprints: () => ({ mock: true, same: { recipe: false, result: false }, recipe: [], metrics: [], units: { moved: [], changed: [], onlyA: [], onlyB: [], same: 0, fillers: { a: 0, b: 0, same: 0 } }, effectiveFit: [], firstStep: null, stepsCompared: false }),
        verifyBlueprintSteps: function* () { return { answer: api.kernel.verifyBlueprint(), folded: null }; },
        runPipeline: () => ({
          cancel: () => {},
          progress: { attempt: 1, status: "complete" },
          result: Promise.resolve({ status: "complete", attempts: [], winner: null, blueprint: null })
        }),
        attemptSpec: (index) => ({ label: "Attempt #" + index, container: null, countLimit: null, overrides: { index, offset: 0 } }), attemptConfig: (config, overrides) => Object.assign({}, config, { overrides }),
        createAttemptRunner: () => ({
          seed: () => {}, step: () => ({ outcome: "placed" }), finish: () => ({ added: 0 }),
          finalize: () => ({ units: [], unitMeta: [], eta: 0, rEff: 0, progress: {}, notes: [], count: 0, unitsHash: "0000000000000000" }),
          progress: () => ({ step: 0, placed: 0, skipped: 0, rejectedStreak: 0, attemptIndex: 1, lastOutcome: "start" }),
          n: () => 1, count: () => 0, units: () => [], metas: () => [], eta: () => 0, rEff: () => 0,
          terminal: () => null, halted: () => null, notes: () => [], pairChecks: () => 0
        }),
        runAttemptSync: () => ({ index: 1, label: "Mock", status: "complete", outcome: "Target Reached", placed: 0, skipped: 0, count: 0, eta: 0, rEff: 0, units: [], unitMeta: [], unitsHash: "0000000000000000", notes: [] }),
        InlineExecutor: { id: "inline", apiVersion: 1, trust: "local", capabilities: { maxConcurrency: 1, precision: "f64", cancel: true, streaming: true, transport: "inline" }, run: () => ({ cancel: () => {}, onProgress: () => {}, results: (async function* () {})(), done: Promise.resolve({ status: "complete", count: 0 }) }) },
        verifyAttemptResult: () => ({ ok: false, mock: true, mode: "fold", hashMatches: null, maxDelta: null, firstMismatch: null, warnings: ["SANDBOX_MOCK: nothing was verified"] }),
        validateBatchJob: _ok,
        pack: (units) => ({ schemaVersion: 1, header: { dim: 2, count: (units || []).length, capacity: 4, geometryId: "default_circle_geometry", layout: "soa", planes: [], paramNames: ["r"] }, data: new Float64Array(36) }),
        unpack: () => ({ ok: true, patch: { schemaVersion: 1, ops: [] }, errors: [] }),
        packLayout: () => ({ planes: [], columns: 9, paramNames: ["r"] }),
        validatePatch: _ok,
        validateVerdict: _ok,
        validateProgress: _ok,
        validateAttemptSpec: _ok,
        Overlay: function () {},
        RunState: function () {},
        GridIndex: function () {},
        computeEta: () => 0,
        hash64: () => "0000000000000000", canonicalJson: (v) => JSON.stringify(v), sha256: () => "0".repeat(64), hashCanonical: () => "0".repeat(64), computeManifestHash: () => null, computeBuildIdentity: () => ({ schemaVersion: 1, badgeState: "developer-build" }), getBuildIdentity: () => ({ schemaVersion: 1, badgeState: "developer-build" }), analyzeEffectiveFit: () => ({ schemaVersion: 1, form: "polar2", frame: { origin: Array.of(0, 0), basis: null }, samples: Array.of(), summary: { count: 0, fillersCount: 0, rms: Array.of(null, null), max: Array.of(null, null), meanDisplacement: 0, maxDisplacement: 0, fractionMoved: 0, byStage: {} }, fit: null }), foldEventLog: () => ({ units: Array.of(), unitsHash: "0000000000000000", attempts: new Map(), checkpoints: Array.of() }), checkLayout: () => ({ ok: null, mock: true, units: 0, invalid: 0, outside: 0, overlaps: 0, first: null, checked: [], notChecked: ["sizes", "overlaps", "container", "steps"] }), summarizeRun: () => ({ mock: true, schemaVersion: 1, mode: "manual", status: "complete", attempts: 6, winner: 2, offset: 0.15, units: { asked: 40, placed: 38, fillers: 0, missing: 2, extra: 0 }, container: { kind: "circle", shape: "circle", start: { size: 150, area: 70686 }, final: { size: 150, area: 70686 }, change: 0 }, material: { used: 53000, fillers: 0, left: 17686, share: 0.75 }, reach: 150, overlapAllowed: false }), verifyBlueprint: () => ({ ok: false, mock: true, mode: "fold", hashMatches: null, maxDelta: null, firstMismatch: null, warnings: ["SANDBOX_MOCK: nothing was verified"] }), unregisterConstraintTerm: () => true, registerConstraintTerm: (t) => t.id, evaluateEnergy: () => ({ total: 0, byTerm: {} }), compileQUBO: () => ({ mock: true, schemaVersion: 1, variables: [], linear: [], quadratic: { rows: [], cols: [], values: [] }, offset: 0, penalties: { hard: 0, count: 0, auto: true, enough: true }, stats: { n: 0, nnz: 0, density: 0, maxDegree: 0, slack: 0, removed: [] }, hashes: { candidates: "", problem: "" }, context: {} }), decodeQUBO: () => ({ mock: true, patch: { schemaVersion: 1, ops: [] }, feasible: true, conflicts: [], repaired: false, candidates: [], count: { placed: 0, target: null, mode: null, reached: true }, energy: 0, eta: 0 }), scoreQuboSamples: () => ({ mock: true, best: null, samples: [], problemMatches: null }), buildBlueprint: () => null, getLastBlueprint: () => null,
        // Settings (contract 20): a few rows of the real table, so a control built from it can be tried here.
        parseExpr: () => ({ ok: false, at: 0, message: "The sandbox does not work out formulas." }), compileExpr: () => () => 0, explainExpr: () => null, EXPR_FUNCS: [],
        FORMULAS: [{ id: "swirl", label: "Swirl", r: "r_step * sqrt(n + offset)", t: "n * tau / (phi ** 2) + offset * tau" }],
        SETTINGS: [{ key: "targetN", label: "Units", kind: "whole", start: 55, min: 1, main: true, ask: true, help: "" }, { key: "r0", label: "Unit radius", kind: "number", start: 16, above: 0, main: true, ask: true, help: "" },
          { key: "R", label: "Container radius", kind: "number", start: 160, above: 0, main: true, ask: true, help: "" }, { key: "bounded", label: "Keep units inside the container", kind: "switch", start: true, help: "" }],
        getSetting: (s, key) => key.split(".").reduce((o, k) => (o === null || o === undefined ? undefined : o[k]), s),
        putSetting: (s, key, v) => { const p = key.split("."), last = p.pop(); let o = s; p.forEach(k => { o = o[k] = o[k] || {}; }); o[last] = v; return s; },
        settingValue: (d, raw) => { const v = d.kind === "number" || d.kind === "whole" ? parseFloat(raw) : raw, ok = v !== undefined && v === v; return { value: ok ? v : d.start, ok }; },
        cleanSettings: (s) => { const out = Object.assign({}, s); api.kernel.SETTINGS.forEach(d => { out[d.key] = api.kernel.settingValue(d, out[d.key]).value; }); return out; },
        checkSettings: () => [], settingMatters: () => true, unitSizeSteps: function* () { return { best: 16 }; }, LENGTH_UNITS: { mm: { label: "mm", name: "Millimetres", per: 1, digits: 2 } }, lengthText: (v) => String(v), areaText: (v) => String(v), settingIsLength: () => false, fineness: () => 1, zonesOf: () => [], zonesText: (z) => z && z.length ? z.length + " areas kept free" : "none", rowArrangement: () => ({ places: [], holes: [], tags: ["rows"] }), layoutTolerance: () => ({ pair: 0, filler: 0 }), rectangleOf: () => null, rowsText: () => null, containerWords: () => ({ shape: "circle", length: null }), describeSettings: () => "55 units, unit radius 16", describeContainer: () => "circle", changedSettings: () => [], positionsTable: () => "", formulaText: () => "", shapeVertices: () => null, overlapLength: () => 0,
        containerOf: () => null, unitOf: () => null, unitSettings: () => null, withUnitSize: (s, r) => Object.assign({}, s, { r0: r }), unitWords: () => "circles", settingLabel: (d) => d.label,
        flatUnit: (u) => ({ x: u.coords[0], y: u.coords[1], r: u.params.r }),
        requestFrom: (s) => ({ solverMode: "manual", stack: "legacy", container: null, config: Object.assign({}, s), stageParams: {} }),
        makeRng: () => () => 0.5,
        makeDefaultCircleGeometry: () => _geoms.get("default_circle_geometry"),
        makeDefaultNdSphereGeometry: (d, id) => _geoms.get(id || "default_nd_sphere_geometry"),
        containerFor: (shape, R, vertices) => ({ kind: shape === "circle" ? "disk" : "polygon", dim: 2, params: { R, preset: shape, vertices: vertices || null }, holes: [], inset: 0 }),
        legacyUnitToUnit: (u, id) => ({ id: id == null ? null : id, coords: [u.x, u.y], orientation: null, shape: "disk", params: { r: u.r } }),
        evalFormula: () => 0,
        FORMULA_PARAMS: ["n", "k", "r_step", "r0", "R", "offset", "tau", "pi", "phi", "sin", "cos", "tan", "sqrt", "log", "exp", "abs", "floor", "ceil", "PI", "TAU", "PHI"],
        legacyStack: () => ({ seed: ["legacy_seed"], propose: ["legacy_propose"], adjust: [], validate: ["legacy_breach"], finalize: [] }),
        KernelError,
        KernelHalt
      };
    })(),
    registerGeometry: (g) => api.kernel.registerGeometry(g),
    registerStage: (s, fn, opts) => { claim("stage", s + ":" + ((opts || {}).id)); return api.kernel.registerStage(s, fn, opts); },
    registerSolverMode: (m) => api.kernel.registerSolverMode(m),
    runPipeline: (req) => api.kernel.runPipeline(req),
    registerConstraintTerm: (t) => api.kernel.registerConstraintTerm(t),
    blueprint: { get: () => null, canonicalize: (v) => api.kernel.canonicalJson(v), hash: (v) => api.kernel.hashCanonical(v), analyzeFit: () => api.kernel.analyzeEffectiveFit(), verify: () => api.kernel.verifyBlueprint(), export: () => api.kernel.exportBlueprint(), import: () => api.kernel.importBlueprint(), diff: () => api.kernel.diffBlueprints(), effectiveFit: () => api.kernel.analyzeEffectiveFit(), fold: () => api.kernel.foldEventLog() },
    registerSkeleton: (mod) => { api._captured = mod; },
    _claims: claims
  };
  return api;
}

window.SANDBOX = {
  DEPTH: 0,
  MAX_DEPTH: 1,
  getEditor: () => document.getElementById("codeArea"),
  getEditorWrap: () => document.getElementById("editorWrap"),
  getReportBox: () => document.getElementById("reportBox"),
  addSandboxToolbarButton: (label, fn) => {
    const b = document.createElement("button");
    b.textContent = label;
    b.onclick = fn;
    document.getElementById("sandboxToolbar").appendChild(b);
  },
  onTestRun: [],
  // What the plugin says about itself, or what is missing. Both ways of testing a plugin ask here.
  // Names this plugin wants that an installed one has already. The app would refuse to start it, so say it here.
  hostNames: [],
  taken: (name, api) => {
    const hit = (api._claims || []).map(c => ({ c, by: window.SANDBOX.hostNames.find(h => h.kind === c.kind && h.id === c.id && h.plugin !== name) })).find(x => x.by);
    return hit ? "The " + hit.c.kind + " \"" + hit.c.id + "\" belongs to the installed plugin " + hit.by.plugin + ". Give yours another name, or save it as " + hit.by.plugin + " if it is a new version of that plugin." : "";
  },
  describe: (mod) => {
    const m = (mod && mod.meta) || {};
    if (!m.title || !m.summary) return { problem: "Say what the plugin does: add title and summary to meta. People see them before they switch it on. For example: title: 'Edge glow', summary: 'Lights up units that touch the edge.', features: ['Adjustable color']" };
    return { text: m.title + ": " + m.summary + (Array.isArray(m.features) ? m.features.map(f => "\n- " + f).join("") : "") };
  },
  createReadOnlyMirror: () => {
    if (window.SANDBOX.DEPTH >= window.SANDBOX.MAX_DEPTH) {
      throw new Error("Depth Guard: Cannot nest beyond Tier 1 Mirror.");
    }
    return {
      DEPTH: 1,
      MAX_DEPTH: 1,
      MOCK_SESSIONS,
      buildMockHostAPI
    };
  }
};

window.addEventListener("error", (ev) => {
  const msg = ev.message || "Uncaught script error";
  document.getElementById("reportBox").style.color = "#ef4444";
  document.getElementById("reportBox").textContent = "RUNTIME ERROR (Promotion Locked):\n" + msg;
  lockPromotion("Runtime Error");
});

document.getElementById("codeArea").addEventListener("input", () => {
  lockPromotion("Modified - Retry Required");
});

document.getElementById("testBtn").addEventListener("click", () => {
  const code = document.getElementById("codeArea").value.trim();
  const report = document.getElementById("reportBox");
  const stage = document.getElementById("mountStage");
  if (!code) return;

  const fail = (err) => {
    report.style.color = "#ef4444";
    report.textContent = "FAILED:\n" + (err.stack || err.message || err);
    lockPromotion("Error Found");
  };

  const api = buildMockHostAPI(stage, fail);
  try {
    new Function("FDIP", code)(api);
    const mod = api._captured;
    let modName = "custom_plugin";
    let modVer = "unversioned";

    if (mod && mod.meta) {
      modName = mod.meta.name || modName;
      modVer = mod.meta.version || modVer;
      const words = window.SANDBOX.describe(mod);
      if (words.problem) return fail(words.problem);
      document.getElementById("metaReadout").textContent = modName + " v" + modVer;
      if (typeof mod.validate === "function") {
        const v = mod.validate(api);
        if (!v.ok) return fail("Missing API hooks: " + v.missing.join(", "));
      }
      if (typeof mod.dryRun === "function") {
        const d = mod.dryRun(api);
        if (!d.ok) return fail("Dry-run rejected: " + d.reason);
      }
      if (typeof mod.mount === "function") {
        mod.mount(api);
      }
    }
    const taken = window.SANDBOX.taken(modName, api);
    if (taken) return fail(taken);

    report.style.color = "#22c55e";
    const says = mod && mod.meta ? window.SANDBOX.describe(mod).text + "\n\n" : "";
    report.textContent = "PASS [" + modName + " (" + modVer + ")]\n" + says + "All checks succeeded. Click preview buttons below or Promote.";
    unlockPromotion(modName, code);
    window.SANDBOX.onTestRun.forEach(fn => { try { fn({ name: modName, version: modVer, ok: true }); } catch (e) {} });
  } catch (err) {
    fail(err);
    window.SANDBOX.onTestRun.forEach(fn => { try { fn({ name: "error", version: "-", ok: false }); } catch (e) {} });
  }
});

document.getElementById("promoteBtn").addEventListener("click", async () => {
  if (!isVerified || !verifiedCode) return;
  const res = await fetch("/api/promote", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name: verifiedName, code: verifiedCode })
  });
  const data = await res.json();
  document.getElementById("reportBox").textContent += "\n\nPROMOTED -> Saved to " + data.saved;
});

document.getElementById("toggleUpdaterBtn").addEventListener("click", () => {
  const d = document.getElementById("updaterDrawer");
  d.style.display = d.style.display === "none" ? "flex" : "none";
});

fetch("/api/host_names").then(r => r.json()).then(list => { window.SANDBOX.hostNames = list; }).catch(() => {});

async function loadSandboxPlugins() {
  const res = await fetch("/api/sandbox_plugins");
  const list = await res.json();
  document.getElementById("sbCount").textContent = list.length;
  list.forEach(p => {
    try { new Function("SANDBOX", p.code)(window.SANDBOX); }
    catch (e) { console.error("Sandbox plugin error:", p.name, e); }
  });
}

document.getElementById("installSbBtn").addEventListener("click", async () => {
  const name = (document.getElementById("sbModName").value || "sb_upgrade").trim();
  const code = document.getElementById("sbModCode").value.trim();
  if (!code) return;
  await fetch("/api/install_sandbox_plugin", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, code })
  });
  location.reload();
});

loadSandboxPlugins();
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
    add(cr, "div", "", "Development assistance: Gemini (Google AI), session ref. FDIP-SANDBOX-PIPELINE-TAU; Claude (Anthropic); ChatGPT (OpenAI)");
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


def inject_about(page, app_name):
    page = page.replace("@@PRODUCT_FULL@@", PRODUCT_FULL).replace("@@PRODUCT_NAME@@", PRODUCT_NAME)
    cfg = json.dumps({"app": app_name, "product": PRODUCT_FULL, "version": VERSION, "source": SOURCE_URL}).replace("</", "<\\/")
    block = "<script>window.FDIP_ABOUT = " + cfg + ";</script>\n<script>" + ABOUT_JS + "</script>\n"
    return page.replace("</body>", block + "</body>", 1)


NAME_CALLS = (("button", r"addToolbarButton\(\s*([\"'`])(.+?)\1"), ("result button", r"addCompletionAction\(\s*([\"'`])(.+?)\1"),
              ("formula", r"registerFormula\(\s*([\"'`])(.+?)\1"), ("toolbar group", r"registerToolbarGroup\(\s*([\"'`])(.+?)\1"),
              ("screen part", r"registerPart\(\s*\{[^{}]*?\bid:\s*([\"'`])(.+?)\1"))


def host_names(folder):
    """The names the installed plugins use, read from their text. The app itself decides when a plugin starts."""
    out = []
    for fname in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if fname.endswith(".js"):
            with open(os.path.join(folder, fname), "r", encoding="utf-8") as f:
                code = f.read()
            out += [{"plugin": fname[:-3], "kind": "stage", "id": ":".join(hit)} for hit in re.findall(r"registerStage\(\s*[\"'](\w+)[\"'].*?\{\s*id:\s*[\"']([^\"']+)", code, re.S)]
            out += [{"plugin": fname[:-3], "kind": kind, "id": hit[1]} for kind, pattern in NAME_CALLS for hit in re.findall(pattern, code)]
    return out


class LocalServer(socketserver.ThreadingTCPServer):
    """A connection that says nothing (browsers open them ahead of time) must not hold up the others."""
    daemon_threads = True
    allow_reuse_address = os.name != "nt"      # after a restart the old address is free again at once. Windows means something else by it


class SandboxHandler(http.server.BaseHTTPRequestHandler):
    timeout = 30                          # seconds without a word before a connection is closed
    changing = threading.Lock()           # requests that change something go one at a time

    def _send_bytes(self, status, body, ctype):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")      # no other page may show this one inside itself
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", PAGE_RULES)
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

        if path == "/api/sandbox_plugins":
            os.makedirs(SANDBOX_PLUGIN_DIR, exist_ok=True)
            items = []
            for fname in sorted(os.listdir(SANDBOX_PLUGIN_DIR)):
                if fname.endswith(".js"):
                    with open(os.path.join(SANDBOX_PLUGIN_DIR, fname), "r", encoding="utf-8") as f:
                        code = f.read()
                    # Tombstones stay listed: the Manage Loose Plugins UI filters them itself.
                    items.append({"name": fname[:-3], "code": code})
            return self._send_json(items)

        if path == "/api/host_names":
            return self._send_json(host_names(HOST_PLUGIN_DIR))

        if path.startswith("/api/"):
            return self._send_json({"ok": False, "error": "Unknown endpoint"}, 404)

        if path in ("/", "/index.html"):
            back = f'<a id="wayBack" href="{CONTROL_URL}/go/back" title="Back to where you were in {PRODUCT_NAME}" style="color:#38bdf8;font-size:13px;text-decoration:none;">\u2190 Home</a>' if CONTROL_URL else ""
            return self._send_bytes(200, inject_about(HTML_PAGE.replace("<!--WAY_BACK-->", back), PRODUCT_NAME + " Lite Sandbox").encode("utf-8"), "text/html; charset=utf-8")

        self._send_json({"ok": False, "error": "Not found"}, 404)

    def do_POST(self):
        with self.changing:
            self._post()

    def _post(self):
        if not request_is_local(self.headers):
            return self._send_json({"ok": False, "error": "Forbidden"}, 403)
        path = urlparse(self.path).path
        if path not in ("/api/install_sandbox_plugin", "/api/promote"):
            return self._send_json({"ok": False, "error": "Unknown endpoint"}, 404)
        try:
            data = self._read_json()
            safe = safe_plugin_name(data.get("name"))
            code = data.get("code", "")
            if not isinstance(code, str):
                raise ValueError("'code' must be a string")
            if path == "/api/install_sandbox_plugin":
                folder, label = SANDBOX_PLUGIN_DIR, f"sandbox_plugins/{safe}.js"
            else:
                if not may_promote(safe, code):
                    return self._send_json({"ok": False, "error": f"{safe} is a built-in part and stays as it is. Give yours a name of its own."}, 403)
                folder, label = HOST_PLUGIN_DIR, f"plugins/{safe}.js"
            os.makedirs(folder, exist_ok=True)
            target = os.path.join(folder, f"{safe}.js")
            with open(target + ".part", "w", encoding="utf-8", newline="\n") as f:
                f.write(code)
            os.replace(target + ".part", target)          # nobody ever reads half a plugin
            self._send_json({"ok": True, "saved": label})
        except Exception as exc:
            self._send_json({"ok": False, "error": str(exc)}, 400)


def main():
    os.makedirs(SANDBOX_PLUGIN_DIR, exist_ok=True)
    with LocalServer(("127.0.0.1", 0), SandboxHandler) as httpd:
        port = httpd.server_address[1]
        url = f"http://127.0.0.1:{port}"
        print(f"{PRODUCT_NAME} Lite Sandbox v{VERSION} running at {url}")
        if not os.environ.get("FDIP_NO_BROWSER"):
            threading.Timer(0.4, lambda: webbrowser.open(url)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print(f"\nShutting down {PRODUCT_NAME} Lite Sandbox.")

if __name__ == "__main__":
    main()


