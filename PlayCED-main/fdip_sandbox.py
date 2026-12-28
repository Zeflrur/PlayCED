# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The sandbox: a server and a page to try a plugin before it is used. The plugin runs against stand-ins for the app (buildMockHostAPI), on an
address of its own, so it cannot reach your work."""
import hashlib
import http.server
import json
import os
import re
import socketserver
import threading
import webbrowser
import urllib.request
from urllib.parse import urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HOST_PLUGIN_DIR = os.path.join(BASE_DIR, "plugins")
SANDBOX_PLUGIN_DIR = os.path.join(BASE_DIR, "sandbox_plugins")
VERSION = "0.9.1.0"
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
# The empty page that code under test is put into. It belongs to no address at all (sandbox), and may load nothing and talk to nobody.
STAGE_RULES = ("sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval'; style-src 'unsafe-inline'; img-src data: blob:; media-src data: blob:; "
               "font-src data:; connect-src 'none'; frame-src 'none'; form-action 'none'; base-uri 'none'; frame-ancestors http://localhost:* http://127.0.0.1:*")
STAGE_PAGE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>Test</title><div id="stage"></div><script>
addEventListener("message", function boot(e) { if (e.source !== parent || !e.data || !e.data.boot) return; removeEventListener("message", boot);
  const s = document.createElement("style"); s.textContent = e.data.boot.css; document.head.append(s); new Function(e.data.boot.script)(); });
parent.postMessage({ stage: true, hello: true }, "*");
</script></html>
"""
PAGE_RULES = "; ".join(("default-src 'self'", "script-src 'self' 'unsafe-inline' 'unsafe-eval' blob:", "style-src 'self' 'unsafe-inline'", "img-src 'self' data: blob:", "media-src 'self' data: blob:",
                        "connect-src 'self' data: blob:", "font-src 'self' data:", "worker-src 'self' blob:", "frame-src 'self' blob: data: http://stage.localhost:*", "object-src 'none'", "base-uri 'none'", "form-action 'none'", "frame-ancestors 'none'"))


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
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>@@PRODUCT_FULL@@: Sandbox</title>
<style>
/*__FDIP_FACE_CSS__*/
/* ==== THIS PAGE ==== */
  body { min-height: 100vh; display: flex; flex-direction: column; }
  header, main { max-width: 1500px; width: 100%; } header .row { margin-left: auto; }
  main { flex: 1; min-height: 0; margin: 0 auto; padding: 14px 20px 20px; display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr); grid-template-rows: auto minmax(180px, 1fr); gap: 14px; }
  .card { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 14px 16px; display: flex; flex-direction: column; gap: 10px; min-height: 0; } #editorCard { grid-row: 1 / span 2; }
  h2 { font-size: 15px; margin: 0; } .row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; } .row .away { margin-left: auto; } small, .soft { color: var(--soft); font-size: 13px; }
  #editorWrap { flex: 1; min-height: 340px; contain: size; display: flex; border: 1px solid var(--edge); border-radius: 8px; overflow: hidden; background: var(--bg); } #editorWrap:focus-within { border-color: var(--sky); }
  #codeArea, #sbLineGutter { margin: 0; padding: 10px; border: 0; border-radius: 0; font: 12.5px/1.5 ui-monospace, monospace; white-space: pre; } #codeArea { flex: 1; resize: none; overflow: auto; outline: none; background: none; }
  #sbLineGutter { flex: none; min-width: 44px; text-align: right; color: var(--soft); background: var(--deep); overflow: hidden; user-select: none; }
  #reportBox { min-height: 90px; max-height: 38vh; overflow: auto; white-space: pre-wrap; overflow-wrap: anywhere; background: var(--bg); border: 1px solid var(--line); border-radius: 8px; padding: 10px 12px; font: 13px/1.5 ui-monospace, monospace; }
  #mountStage { flex: 1; min-height: 160px; width: 100%; background: var(--bg); border: 1px dashed var(--edge); border-radius: 8px; }
  #risk { display: flex; flex-wrap: wrap; gap: 8px 14px; align-items: center; max-width: 1500px; width: calc(100% - 40px); margin: 12px auto 0; padding: 10px 14px; border: 1px solid var(--warn-edge); border-radius: 10px; background: var(--warn-ground); font-size: 13.5px; } #risk p { margin: 0; flex: 1 1 340px; } #risk[hidden] { display: none; }
  .badge { font-size: 12.5px; padding: 2px 10px; border-radius: 99px; background: var(--button); } .badge.good { background: var(--good); color: var(--good-ink); } .badge.bad { background: var(--wrong); color: var(--wrong-ink); }
  dialog { width: min(760px, calc(100vw - 32px)); max-height: calc(100vh - 48px); color: var(--ink); background: var(--card); border: 1px solid var(--edge); border-radius: 12px; padding: 18px; } dialog::backdrop { background: var(--veil); } dialog pre { max-height: 260px; overflow: auto; background: var(--bg); border: 1px solid var(--line); border-radius: 8px; padding: 10px; font: 12px/1.5 ui-monospace, monospace; }
  dialog ul { list-style: none; margin: 12px 0 0; padding: 0; } dialog li { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; padding: 8px 0; border-top: 1px solid var(--line); }
  @media (max-width: 900px) { main { grid-template-columns: minmax(0, 1fr); grid-template-rows: none; } #editorCard { grid-row: auto; } }
</style>
</head>
<body>
  <header>
    <h1>@@PRODUCT_NAME@@ Sandbox</h1>
    <p>Try a plugin here before you use it. It meets a stand-in for the app with a made-up run, so your own work is not touched.</p>
    <!--WAY_BACK--><a id="fdipAboutLink" href="#about">About</a>
    <div class="row" id="sandboxToolbar">
      <button type="button" id="templateBtn">Start from a template</button>
      <button type="button" id="askAiBtn">Write it with an AI</button>
      <button type="button" id="upgradesBtn" title="Additions to this sandbox itself">Sandbox upgrades (<span id="sbCount">0</span>)</button>
      <button type="button" id="testsBtn">Earlier tests</button>
    </div>
  </header>
  <div id="risk" role="note" hidden><p><strong>This room runs code that nobody has checked.</strong> While you test it, the browser keeps it away from your runs, your files and the internet. Once you add it to @@PRODUCT_NAME@@ it can reach your runs and settings, so add only what you trust.</p><button type="button" id="riskSeen">I understand</button></div>
  <main>
    <section class="card" id="editorCard" aria-labelledby="step1">
      <div class="row"><h2 id="step1">1. The plugin</h2><small id="metaReadout" class="away"></small></div>
      <div class="row"><label for="customPluginNameInput">Name</label><input id="customPluginNameInput" placeholder="Empty: the name in the code" style="flex:1;" /></div>
      <div id="editorWrap"><pre id="sbLineGutter" aria-hidden="true">1</pre><textarea id="codeArea" wrap="off" spellcheck="false" autocapitalize="off" aria-label="The plugin's code" placeholder="Paste a plugin here, or start from a template."></textarea></div>
      <div class="row"><button type="button" class="primary" id="testBtn">Test it</button><button type="button" id="clearEditorCodeBtn">Clear</button><button type="button" id="undoClearBtn" hidden>Bring it back</button></div>
    </section>
    <section class="card" aria-labelledby="step2">
      <div class="row"><h2 id="step2">2. What happened</h2><span id="gateBadge" class="badge away" role="status">Not tested yet</span></div>
      <div id="reportBox">Paste a plugin and press "Test it".</div>
      <div class="row">
        <button type="button" class="success" id="pushFdipHostBtn" disabled title="Saves it in the plugins folder. The app picks it up by itself">Add to @@PRODUCT_NAME@@</button>
        <button type="button" class="success" id="promoteSandboxBtn" hidden title="Saves it in the sandbox_plugins folder. This page loads it from now on">Add to this sandbox</button>
        <button type="button" id="forceSbOverrideBtn" hidden title="For an upgrade of this sandbox that the test refuses. You can take it out again under Sandbox upgrades">Add to this sandbox anyway</button>
      </div>
    </section>
    <section class="card" aria-labelledby="step3"><h2 id="step3">3. How it looks</h2><iframe id="mountStage" title="The plugin under test" sandbox="allow-scripts"></iframe></section>
  </main>
  <dialog id="panel" aria-labelledby="panelTitle"><div class="row"><h2 id="panelTitle"></h2><button type="button" class="away" id="panelClose">Close</button></div><div id="panelBody"></div></dialog>
<script id="apiPart">
/*__FDIP_API__*/
</script>
<script>
const TAU = 2 * Math.PI, PHI = (1 + Math.sqrt(5)) / 2;
const MOCK_UNITS = Array.from({ length: 36 }, (_, i) => ({
  x: Math.cos(i * 2.39996) * Math.sqrt(i) * 18,
  y: Math.sin(i * 2.39996) * Math.sqrt(i) * 18,
  r: 14, gen: i < 30 ? 0 : 1, step: i
}));

const MOCK_SESSIONS = Array.of(
  { id: 2, offset: 0.15, units: MOCK_UNITS, eta: 0.835, rEff: 138.0, status: "leader", rExpr: "r_step * sqrt(n + offset)", thetaExpr: "n * tau / (phi ** 2)" },
  { id: 1, offset: 0.00, units: MOCK_UNITS.slice(0, 28), eta: 0.742, rEff: 146.0, status: "overtaken", rExpr: "r_step * sqrt(n + offset)", thetaExpr: "n * tau / (phi ** 2)" }
);

function buildMockHostAPI(stageEl, onRuntimeErr) {
  // The record of a made-up run: the shape of a real one, with the few things in it that parts look at first.
  const mockRecord = () => Object.freeze({ schemaVersion: 1, kind: "fdip.blueprint", mock: true, config: { solveMode: { id: "manual" }, legacy: { mode: "tangent" } }, container: null, constraintStack: [], attempts: [], winner: null, finalUnits: [], unitMeta: [], hashes: { recipe: "0".repeat(64), result: "0".repeat(64) }, metrics: { core: {} } });
  const claims = [], claim = (kind, id) => { claims.push({ kind, id: String(id) }); };      // what the plugin adds under a name of its own
  stageEl.innerHTML = "";
  const api = {
    apiVersion: PLAYCED_API.VERSION, TAU, PHI: (1 + Math.sqrt(5)) / 2, PRESETS: {},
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
    registerFormula: (k, label) => { claim("formula", k); const d = document.createElement("div"); d.textContent = "A formula in the list: " + label; stageEl.appendChild(d); },
    addToolbarButton: (label, fn) => {
      claim("button", label);
      const b = document.createElement("button"); b.textContent = label; b.title = "A button on the bar or in a menu";
      b.onclick = () => { try { fn(); } catch (e) { onRuntimeErr(e); } };
      stageEl.appendChild(b);
    },
    registerToolbarGroup: (group) => { claim("toolbar group", group); },
    getToolbar: () => [], isPluginDisabled: () => false, getDisabledPlugins: () => [], setDisabledPlugins: async () => {},
    openResults: () => {}, openSweepSet: () => {}, fillPlaces: () => {},
    addCompletionAction: (label, fn) => {
      claim("result button", label);
      const b = document.createElement("button"); b.textContent = label; b.className = "success"; b.title = "A button that shows after a finished sweep";
      b.onclick = () => { try { fn(); } catch (e) { onRuntimeErr(e); } };
      stageEl.appendChild(b);
    },
    onSweepComplete: (fn) => { try { fn(MOCK_SESSIONS.at(0), MOCK_SESSIONS); } catch (e) { onRuntimeErr(e); } },
    onRunComplete: (fn) => { try { fn(mockRecord()); } catch (e) { onRuntimeErr(e); } },
    openPluginModal: (html) => {      // one window at a time, as in the app
      api.closePluginModal(); const box = document.createElement("div"); box.className = "sb-preview-modal";
      box.style.cssText = "margin-top:10px;padding:12px;background:var(--card);border:1px solid var(--sky);border-radius:8px;"; box.innerHTML = html; stageEl.appendChild(box);
    },
    closePluginModal: () => { const box = stageEl.querySelector(".sb-preview-modal"); if (box) box.remove(); },
    onCleanup: () => {},
    registerBorderMaker: (m) => { if (!m || !m.id || m.apiVersion !== 1 || typeof m.open !== "function") throw new Error("A border maker needs id, apiVersion 1, name and open(desk)."); },
    // Another way to audit is tried on two units that lie well and two that do not. It has to answer both times.
    registerAudit: (way) => {
      if (!way || typeof way.id !== "string" || way.apiVersion !== 1 || ["name", "says", "shares"].some(k => typeof way[k] !== "string" || !way[k].trim()) || typeof way.look !== "function") throw new Error("A way to audit needs id, apiVersion 1, name, says, shares and *look(layout, choice, record).");
      claim("way to audit", way.id); const ask = far => { const l = { dim: 2, units: [{ c: [0, 0], r: 10, small: false }, { c: [far, 0], r: 10, small: false }], border: { kind: "ball", R: 60 }, zones: [], pair: 0, filler: 0, margin: 0, share: 2 * 100 / 3600 }, c = { on: true, ways: [way.id], hair: 2e-5, points: 10000 }, not = way.fits ? way.fits(l, mockRecord()) : ""; if (not) return not; let it = way.look(l, c, mockRecord()), r = it; if (it && typeof it.next === "function") for (let n = 0; ; n++) { const s = it.next(); if (s.done) { r = s.value; break; } if (n > 1e6) throw new Error("A way to audit has to come to an end."); } if (!r || ![true, false, null].includes(r.ok)) throw new Error("A way to audit answers { ok: true, false or null, found: [], numbers: [] }."); return r.ok === null ? "it cannot tell" : r.ok ? "nothing wrong" : "found: " + (r.found || []).join(" "); };
      const d = document.createElement("div"); d.textContent = "A way to audit: " + way.name + ". Two units apart: " + ask(25) + ". Two that overlap: " + ask(12) + "."; stageEl.appendChild(d);
    },
    audit: { ways: () => [], read: () => ({ why: "" }), run: () => Promise.resolve(null), line: () => { const e = document.createElement("span"); e.textContent = "Audited. 2 ways came to the same: nothing is wrong."; return e; }, open: () => {}, history: () => {} },
    registerPart: (part) => {
      claim("screen part", part.id);
      const record = mockRecord();
      part.places.forEach(place => {
        const box = document.createElement("div"); box.style.cssText = "margin-top:8px;padding:8px;border:1px dashed var(--edge);border-radius:6px;"; stageEl.appendChild(box);
        try { part.mount(box, { place, size: place === "results.summary" ? "full" : "line", record, summary: () => api.kernel.summarizeRun(record), health: () => api.kernel.checkLayout(record), openResults: () => {} }); } catch (e) { onRuntimeErr(e); }
      });
    },
    getSettings: () => Object.assign(api.kernel.cleanSettings({}), _settings),
    setSettings: (changes) => { Object.assign(_settings, changes); return api.getSettings(); },
    registerStudioPart: (part) => {
      if (!part || !part.id || part.apiVersion !== 1 || !part.name || !["tools", "options", "side", "top"].includes(part.place) || typeof part.make !== "function") throw new Error("A studio part needs id, apiVersion 1, name, place (tools, options, side, top) and make(studio).");
      claim("studio part", part.id); const line = document.createElement("div"); line.textContent = "In the mini studio (" + part.place + "): " + part.name; stageEl.appendChild(line);
    },
    getStudioParts: () => [], arrangeStudio: () => {}, openLook: () => {}, openNews: () => {}, color: (name) => getComputedStyle(document.documentElement).getPropertyValue("--" + name).trim() || "#94a3b8",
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
    toReport: async () => "The sandbox has no Report.", saveRun: () => {}, saveFile: (name) => name, getUnit: () => null, runAgain: () => false, board: { problems: () => [], settle: (points) => ({ points, R: 1 }), asUnit: (points) => ({ points, R: 1, middle: [0, 0], moved: 0 }), roundCorners: (points) => points, STARTS: [] }, limits: { PLANE: { equal: 0.9069, withFillers: 0.9503 }, yardsticks: () => null, previews: () => null, leastCircle: () => 0 }, cut: { UNITS: { mm: { label: "mm", per: 1, digits: 4 } }, plan: () => ({ ok: false, problems: [], notes: [], cuts: [], border: null, figures: { units: 0, fillers: 0, cutLength: 0 }, tight: [] }), write: () => "" },
    getContainerOutline: () => ({ shape: "circle", R: 150, bounded: true, vertices: null, extent: 150, area: Math.PI * 150 * 150 }),
    fitCanvas: (cvs) => ({ w: cvs.width, h: cvs.height, dpr: 1 }),
    watchCanvas: (cvs, fn) => { cvs._fdipRedraw = fn; try { fn(); } catch (e) { onRuntimeErr(e); } },
    renderLayout: (cvs) => {
      const ctx = cvs.getContext("2d");
      ctx.fillStyle = api.color("paper"); ctx.fillRect(0, 0, cvs.width, cvs.height);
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

const $ = id => document.getElementById(id), make = (tag, text, cls) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (cls) e.className = cls; if (tag === "button") e.type = "button"; return e; };
const editor = $("codeArea"), report = $("reportBox"), APP = "window." + "FDIP";      // APP: what a plugin for the app speaks to
let passed = null;                                     // { target: "host" | "sandbox", name, code } after a test that went well

// What an upgrade of this sandbox may use. These names stay as they are.
window.SANDBOX = {
  DEPTH: 0,
  MAX_DEPTH: 1,
  getEditor: () => editor,
  getEditorWrap: () => $("editorWrap"),
  getReportBox: () => report,
  addSandboxToolbarButton: (label, fn) => { const b = make("button", label); b.onclick = fn; $("sandboxToolbar").appendChild(b); return b; },
  onTestRun: [],                                       // each is called with { name, version, ok } after a test
  // Names this plugin wants that an installed one has already. The app would refuse to start it, so say it here.
  hostNames: [],
  taken: (name, api) => {
    const hit = ((api && api._claims) || []).map(c => ({ c, by: window.SANDBOX.hostNames.find(h => h.kind === c.kind && h.id === c.id && h.plugin !== name) })).find(x => x.by);
    return hit ? "The " + hit.c.kind + " \"" + hit.c.id + "\" belongs to the installed plugin " + hit.by.plugin + ". Give yours another name, or save it as " + hit.by.plugin + " if it is a new version of that plugin." : "";
  },
  // What the plugin says about itself, or what is missing.
  describe: (mod) => {
    const m = (mod && mod.meta) || {};
    if (!m.title || !m.summary) return { problem: "Say what the plugin does: add title and summary to meta. People see them before they switch it on. For example: title: 'Edge glow', summary: 'Lights up units that touch the edge.', features: ['Adjustable color']" };
    return { text: m.title + ": " + m.summary + (Array.isArray(m.features) ? m.features.map(f => "\n- " + f).join("") : "") };
  },
  createReadOnlyMirror: () => {
    if (window.SANDBOX.DEPTH >= window.SANDBOX.MAX_DEPTH) throw new Error("Depth Guard: Cannot nest beyond Tier 1 Mirror.");
    return { DEPTH: 1, MAX_DEPTH: 1, MOCK_SESSIONS, buildMockHostAPI };
  }
};

// --- The editor: one number for each line, and what the plugin will be called.
function lines() { const n = editor.value.split("\n").length; if (lines.n !== n) { lines.n = n; $("sbLineGutter").textContent = Array.from({ length: n }, (_, i) => i + 1).join("\n"); } $("sbLineGutter").scrollTop = editor.scrollTop; }
const forSandbox = code => code.includes("window.SANDBOX") && !code.includes(APP);
function nameOf(code) {                                // { slug, title }: from the box, else from the code
  const said = $("customPluginNameInput").value.trim() || (code.match(/name\s*:\s*["']([^"']+)["']/) || code.match(/\/\/\s*(?:Plugin|Sandbox Upgrade)\s*:\s*([^\n\r(]+)/i) || [])[1] || (forSandbox(code) ? "sandbox_upgrade" : "custom_plugin"), plain = said.split(/\.js\b| [-\u2014] /i)[0].trim();
  return { slug: plain.toLowerCase().replace(/[^a-z0-9_-]+/g, "_").replace(/^_+|_+$/g, "") || "custom_plugin", title: plain.replace(/[._-]+/g, " ").trim().split(/\s+/).map(w => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase()).join(" ") };
}
function gate(text, kind) { $("gateBadge").textContent = text; $("gateBadge").className = "badge away" + (kind ? " " + kind : ""); }
function changed() {                                   // whatever was tested, this is something else now
  passed = null; $("pushFdipHostBtn").disabled = true; $("pushFdipHostBtn").hidden = false; $("promoteSandboxBtn").hidden = $("forceSbOverrideBtn").hidden = true; gate(editor.value.trim() ? "Changed, not tested yet" : "Not tested yet");
  const code = editor.value.trim(); $("metaReadout").textContent = code ? "Will be saved as " + nameOf(code).slug + ".js" : ""; lines();
}
editor.addEventListener("input", changed); editor.addEventListener("scroll", lines); $("customPluginNameInput").addEventListener("input", changed);
editor.addEventListener("keydown", e => { if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); test(); } });
function load(code, name) { editor.value = code; $("customPluginNameInput").value = name || ""; $("undoClearBtn").hidden = true; changed(); editor.focus(); editor.setSelectionRange(0, 0); editor.scrollTop = 0; lines(); }
let cleared = null;
$("clearEditorCodeBtn").addEventListener("click", () => { if (!editor.value.trim()) return; cleared = [editor.value, $("customPluginNameInput").value]; load("", ""); $("undoClearBtn").hidden = false; emptyStage(); say("The editor is empty."); });
$("undoClearBtn").addEventListener("click", () => { if (cleared) load(...cleared); });

// --- The sealed frame. Code under test runs in a page of its own that belongs to nobody: it cannot read this page, ask our server for
// anything (it once could have saved itself that way), or reach the internet. It only sends back what happened.
function stageRunner() {                               // runs in there. It gets one job, and says how it went
  const stage = document.getElementById("stage"), tell = m => parent.postMessage(Object.assign({ stage: true }, m), "*"); let over = false;
  const where = err => { const at = /<anonymous>:(\d+):(\d+)|Function:(\d+):(\d+)/.exec(err && err.stack || ""); return at ? Math.max(1, Number(at[1] || at[3]) - 2) : 0; };
  const fail = (err, name) => { over = true; tell({ ok: false, name, message: String(err && err.message ? err.message : err).slice(0, 2000), line: where(err) }); };
  // Some plugins keep a choice in the browser. In here it lasts as long as the test.
  const store = new Map(), kept = { getItem: k => store.has(String(k)) ? store.get(String(k)) : null, setItem: (k, v) => { store.set(String(k), String(v)); }, removeItem: k => { store.delete(String(k)); }, clear: () => store.clear(), key: i => Array.from(store.keys())[i] ?? null, get length() { return store.size; } };
  for (const n of ["localStorage", "sessionStorage"]) Object.defineProperty(window, n, { value: kept, configurable: true });
  for (const n of ["RTCPeerConnection", "webkitRTCPeerConnection"]) try { delete window[n]; } catch (e) {}
  window.addEventListener("error", ev => { ev.preventDefault(); fail(ev.error || ev.message || "An error without words"); });
  window.addEventListener("message", function job(ev) {
    if (ev.source !== parent || !ev.data || typeof ev.data.code !== "string") return; window.removeEventListener("message", job); const { code, name, upgrade, hostNames } = ev.data; window.SANDBOX.hostNames = hostNames;
    if (upgrade) {
      const box = document.createElement("div"), mirror = Object.assign({}, window.SANDBOX, { DEPTH: 1, MAX_DEPTH: 1, MOCK_SESSIONS, buildMockHostAPI, getEditor: () => document.createElement("textarea"), getEditorWrap: () => box, getReportBox: () => box, addSandboxToolbarButton: (label, fn) => { const b = document.createElement("button"); b.textContent = label; b.onclick = fn; stage.append(b, " "); return b; }, onTestRun: [], hostNames: [], taken: () => "" }); window.SANDBOX = mirror;
      try { new Function("SANDBOX", code)(mirror); } catch (e) { return fail(e, name); } if (!over) tell({ ok: true, name, version: "upgrade", words: "" }); return;
    }
    // A plugin for the app. It gets the stand-in both as FDIP and as the page's own, because plugins may ask for either.
    const api = buildMockHostAPI(stage, e => fail(e, name)); window.FDIP = api; let called = name;
    try {
      new Function("FDIP", code)(api); const mod = api._captured, meta = mod && mod.meta || {}, version = String(meta.version || "no version"); called = String(meta.name || name); let words = "";
      if (mod) {
        const d = window.SANDBOX.describe(mod); if (d.problem) return fail(new Error(d.problem), called); words = d.text + "\n\n";
        const wrong = PLAYCED_API.problem(meta, api); if (wrong) return fail(new Error(wrong), called); if (meta.api === undefined) words += "Add api: " + PLAYCED_API.VERSION + " to meta. A later PlayCED then knows which plugin API this was written for.\n\n"; { const l = PLAYCED_API.licenseSays(meta); if (l) words += l + "\n\n"; }
        if (typeof mod.validate === "function") { const v = mod.validate(api); if (!v.ok) return fail(new Error("The app does not offer: " + v.missing.join(", ")), called); }
        if (typeof mod.dryRun === "function") { const v = mod.dryRun(api); if (!v.ok) return fail(new Error("Its own trial run said no: " + v.reason), called); }
        if (typeof mod.mount === "function") mod.mount(api);
      }
      const taken = window.SANDBOX.taken(called, api); if (taken) return fail(new Error(taken), called); if (!over) tell({ ok: true, name: called, version, words });
    } catch (e) { fail(e, called); }
  });
  tell({ ready: true });
}
const LOOK = document.querySelector("style").textContent.split("/* ==== THIS PAGE ==== */")[0];
const STAGE_RULES = "default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval'; style-src 'unsafe-inline'; img-src data: blob:; media-src data: blob:; font-src data:; connect-src 'none'; frame-src 'none'; form-action 'none'; base-uri 'none'";
// The same page twice: handed to the browser as text, or built inside /stage. That one has an address of its own (stage.localhost), so the
// browser gives it a process of its own, and a loop that never ends there leaves this page alive to stop it.
const stagePage = () => "<!DOCTYPE html>" + WORN() + "<meta charset='utf-8'><meta http-equiv='Content-Security-Policy' content=\"" + STAGE_RULES + "\"><style>" + LOOK + " body { padding: 12px; }</style><div id='stage'></div><scr" + "ipt>Object.assign(document.documentElement.dataset, " + JSON.stringify(Object.assign({}, document.documentElement.dataset)) + ");\n" + $("apiPart").textContent + "\nconst TAU = 2 * Math.PI, PHI = (1 + Math.sqrt(5)) / 2, MOCK_UNITS = " + JSON.stringify(MOCK_UNITS) + ", MOCK_SESSIONS = " + JSON.stringify(MOCK_SESSIONS) + "; window.SANDBOX = { DEPTH: 1, MAX_DEPTH: 1, hostNames: [], describe: " + String(window.SANDBOX.describe) + ", taken: " + String(window.SANDBOX.taken) + " };\n" + String(buildMockHostAPI) + "\n(" + String(stageRunner) + ")();</scr" + "ipt>";
const stageBoot = () => { const t = stagePage(), at = t.indexOf("<scr" + "ipt>") + 8; return { css: LOOK + " body { padding: 12px; }", script: t.slice(at, t.lastIndexOf("</scr" + "ipt>")) }; };
const WORN = () => "<html " + Object.entries(document.documentElement.dataset).map(([k, v]) => "data-" + k + "='" + v + "'").join(" ") + ">";      // the look of this page
let stageEnd = () => {};
function freshStage() { stageEnd(); const old = $("mountStage"), f = make("iframe"); f.id = "mountStage"; f.title = old.title; f.setAttribute("sandbox", "allow-scripts"); old.replaceWith(f); return f; }      // a new one each time: nothing of the last test is left
function emptyStage() { freshStage().srcdoc = "<!DOCTYPE html>" + WORN() + "<style>" + LOOK + " body { padding: 12px; color: var(--soft); font-size: 13px; }</style>What the plugin adds to the screen shows up here, and you can press it."; }

// --- The test
function say(text, kind) { report.textContent = text; report.style.color = kind === "good" ? "var(--good-ink)" : kind === "bad" ? "var(--wrong-ink)" : ""; }
function whatWentWrong(err, code) {
  const line = err && err.line || 0, text = line && code.split("\n")[line - 1]; return (err && err.message ? err.message : String(err)) + (text ? "\nLine " + line + ": " + text.trim().slice(0, 300) : "");
}
function failed(err, code, name) {
  passed = null; $("pushFdipHostBtn").disabled = true; $("promoteSandboxBtn").hidden = true; $("forceSbOverrideBtn").hidden = !forSandbox(code); say("Not ready: " + whatWentWrong(err, code), "bad"); gate("Not ready", "bad"); note(name || nameOf(code).slug, "-", false);
}
// Where the browser stopped reading. It tells a page only when the code comes as a file, so it gets one. Code that cannot be read never runs.
function lineOf(code) {
  return new Promise(done => {
    const s = document.createElement("script"), url = URL.createObjectURL(new Blob(["(function () {\n" + code + "\n})"], { type: "text/javascript" })), end = n => { window.removeEventListener("error", hear, true); s.remove(); URL.revokeObjectURL(url); done(n); };
    const hear = ev => { ev.stopImmediatePropagation(); ev.preventDefault(); end(ev.lineno - 1); }; window.addEventListener("error", hear, true); s.onload = () => end(0); s.src = url; document.head.append(s);
  });
}
function note(name, version, ok) { window.SANDBOX.onTestRun.forEach(fn => { try { fn({ name, version, ok }); } catch (e) { console.error(e); } }); }
function test() {
  const code = editor.value.trim(); changed(); emptyStage(); if (!code) return say("Paste a plugin and press \"Test it\".");
  try { new Function("FDIP", "SANDBOX", code); } catch (e) {      // the browser's own reader decides, nothing else
    failed(new SyntaxError("The browser cannot read this code. " + e.message), code); const said = report.textContent;
    return lineOf(code).then(n => { const text = code.split("\n")[n - 1]; if (text !== undefined && report.textContent === said) say(said + "\nLine " + n + ": " + text.trim().slice(0, 300), "bad"); });
  }
  const upgrade = forSandbox(code), first = nameOf(code).slug, frame = freshStage(); let answered = false; gate("Testing"); say("Testing...");
  const slow = setTimeout(() => { stageEnd(); emptyStage(); failed(new Error("The plugin did not come to an end within 8 seconds, so it was stopped. Look for a loop that never stops."), code); }, 8000);
  const hear = ev => {
    if (ev.source !== frame.contentWindow || !ev.data || ev.data.stage !== true) return; const m = ev.data;
    if (m.hello) { clearTimeout(alone); frame.contentWindow.postMessage({ boot: stageBoot() }, "*"); return; }
    if (m.ready) { frame.contentWindow.postMessage({ code, name: first, upgrade, hostNames: window.SANDBOX.hostNames }, "*"); return; }
    clearTimeout(slow); if (editor.value.trim() !== code) return;                      // the text has changed meanwhile
    const name = String(m.name || first).slice(0, 80); if (!m.ok) { answered = true; return failed({ message: String(m.message), line: Number(m.line) || 0 }, code, name); }
    if (answered) return; answered = true; const file = nameOf(code).slug;
    if (upgrade) { passed = { target: "sandbox", name: file, code }; $("pushFdipHostBtn").hidden = true; $("promoteSandboxBtn").hidden = false; say("PASS: " + file + "\nThis is an upgrade for the sandbox itself. \"Add to this sandbox\" saves it as sandbox_plugins/" + file + ".js. From then on it runs in this page and may do what this page may.", "good"); }
    else { passed = { target: "host", name, code }; $("pushFdipHostBtn").disabled = false; say("PASS: " + name + " " + String(m.version).slice(0, 40) + "\n" + String(m.words).slice(0, 4000) + "\"Add to @@PRODUCT_NAME@@\" saves it as plugins/" + file + ".js.", "good"); }
    gate("Passed", "good"); note(name, String(m.version).slice(0, 40), true);
  };
  window.addEventListener("message", hear); stageEnd = () => { clearTimeout(slow); clearTimeout(alone); window.removeEventListener("message", hear); stageEnd = () => {}; };
  const alone = setTimeout(() => { frame.removeAttribute("src"); frame.srcdoc = stagePage(); }, 1500); frame.src = "http://stage.localhost:" + location.port + "/stage";      // a browser that does not know this address gets the page as text
}
$("testBtn").addEventListener("click", test);

// --- In the house: the home screen asks now and then whether this page still answers. An upgrade that never ends shows itself that way.
window.addEventListener("message", e => { if (e.source === window.parent && window.parent !== window && e.data && e.data.playced === "ping") window.parent.postMessage({ playced: "pong" }, e.origin); });
{ const seen = () => { try { return localStorage.getItem("playced_sandbox_risk_v1") === "seen"; } catch (e) { return false; } }; $("risk").hidden = seen(); $("riskSeen").addEventListener("click", () => { $("risk").hidden = true; try { localStorage.setItem("playced_sandbox_risk_v1", "seen"); } catch (e) {} }); }
{ const way = $("wayBack"); if (way && (window.parent !== window || location.hash === "#own")) way.hidden = true; }      // beside the other tools, and in a window of its own, "Close" is the way

// --- Saving
async function post(address, name, code) { const res = await fetch(address, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name, code }) }); return res.json(); }
async function keep(address, code, before) {           // the title goes in as a comment, where the bundler looks for it
  const n = nameOf(code), out = await post(address, n.slug, "// @visualTitle: " + n.title + "\n" + (before || "") + code.replace(/^\/\/\s*@(visualTitle|failedAutoDetect):.*\n?/gm, "")).catch(e => ({ error: e.message }));
  if (out.saved) say(report.textContent + "\n\nSaved as " + out.saved + ".", "good"); else say("It was not saved: " + (out.error || "no answer"), "bad"); return !!out.saved;
}
const again = () => setTimeout(() => location.reload(), 700);
$("pushFdipHostBtn").addEventListener("click", () => { if (passed && passed.target === "host") keep("/api/promote", passed.code); });
$("promoteSandboxBtn").addEventListener("click", async () => { if (passed && passed.target === "sandbox" && await keep("/api/install_sandbox_plugin", passed.code)) again(); });
$("forceSbOverrideBtn").addEventListener("click", async () => { if (await keep("/api/install_sandbox_plugin", editor.value.trim(), "// @failedAutoDetect: true\n")) again(); });      // the bundler leaves out what has this mark

// --- The three windows
const panel = $("panel");
function show(title, ...content) { $("panelTitle").textContent = title; $("panelBody").replaceChildren(...content); if (!panel.open) panel.showModal(); }
$("panelClose").addEventListener("click", () => panel.close()); panel.addEventListener("click", e => { if (e.target === panel) panel.close(); });

const TEMPLATES = [["A plugin for the app", @@SKELETON@@],
["An upgrade for this sandbox", ["// Sandbox Upgrade: my_tool.js - adds a button up here", "(function (SANDBOX) {", "  SANDBOX.addSandboxToolbarButton(\"My tool\", () => {", "    SANDBOX.getReportBox().textContent = SANDBOX.getEditor().value.length + \" signs of code\";", "  });", "})(window.SANDBOX);", ""].join("\n")]];
$("templateBtn").addEventListener("click", () => show("Start from a template", ...TEMPLATES.flatMap(([name, code], i) => {
  const row = make("div", undefined, "row"), use = make("button", "Use this", i ? "" : "primary"), copy = make("button", "Copy"); row.style.marginTop = "14px"; use.dataset.template = String(i); use.addEventListener("click", () => { panel.close(); load(code, ""); }); copy.addEventListener("click", () => navigator.clipboard.writeText(code).then(() => { copy.textContent = "Copied"; }));
  row.append(make("strong", name), use, copy); use.classList.add("away"); return [row, make("pre", code)];
})));

// The wish and everything an assistant has to know, as one text to copy. This page sends it nowhere.
async function copyText(text) { try { await navigator.clipboard.writeText(text); return true; } catch (e) { const t = make("textarea"); t.value = text; panel.append(t); t.select(); let done = false; try { done = document.execCommand("copy"); } catch (no) { /* then by hand */ } t.remove(); return done; } }
$("askAiBtn").addEventListener("click", async () => {
  const got = await fetch("/api/ask_ai").then(r => r.json()).catch(() => null); if (!got) return show("Write it with an AI", make("p", "The text could not be read. It is also in docs/PLUGIN_AUTHORING.md."));
  const wish = make("textarea"), copy = make("button", "Copy the text", "primary"), said = make("small", "", "soft"), see = make("details"), pre = make("pre"), label = make("label", "What should the plugin do?"), row = make("div", undefined, "row"), whole = () => got.text.replace("{WISH}", () => wish.value.trim() || "(Ask me first what it should do.)"), draw = () => { pre.textContent = whole(); said.textContent = ""; };
  wish.id = "aiWish"; wish.rows = 4; wish.style.cssText = "width:100%;box-sizing:border-box;"; label.htmlFor = "aiWish"; wish.placeholder = "For example: a button that says how long all the cuts are together."; copy.id = "aiCopy"; pre.id = "aiText"; said.id = "aiSaid"; said.setAttribute("role", "status"); see.append(make("summary", "See what is copied"), pre); wish.addEventListener("input", draw); draw();
  copy.addEventListener("click", async () => { const ok = await copyText(whole()); if (!ok) see.open = true; said.textContent = ok ? "Copied. Paste it into the assistant you like, then paste its answer into the editor here and press \"Test it\"." : "The browser did not let me copy. Take the text from below."; });
  row.append(copy, said); show("Write it with an AI", make("p", "This makes one text out of your wish, the rules, the skeleton, all functions and the guide. You copy it and choose who gets it. Nothing is sent from here."), label, wish, row, see, make("p", "Test what comes back, and read it before you add it. An assistant can be wrong, and in the app a plugin can do whatever the page can do.", "soft")); wish.focus();
});

let upgrades = [];
$("upgradesBtn").addEventListener("click", () => {
  const list = make("ul"); upgrades.forEach(p => {
    const li = make("li"), edit = make("button", "Open in the editor"), drop = make("button", "Take out"); edit.classList.add("away"); li.append(make("strong", p.name + ".js")); if (/@failedAutoDetect: true/.test(p.code)) li.append(make("span", "added although the test refused it", "badge bad"));
    edit.addEventListener("click", () => { panel.close(); load(p.code.replace(/^\/\/\s*@failedAutoDetect.*\n?/m, ""), p.name); }); drop.addEventListener("click", async () => { await post("/api/install_sandbox_plugin", p.name, "// Deleted loose plugin\n"); again(); }); li.append(edit, drop); list.append(li);
  });
  show("Sandbox upgrades", make("p", upgrades.length ? "These files in sandbox_plugins add something to this page. If one breaks it, take it out here." : "None yet. An upgrade adds something to this page, such as a button. There is a template for one.", "soft"), list);
});
const TESTS = "fdip_sandbox_revisions_v1", tests = () => { try { const t = JSON.parse(localStorage.getItem(TESTS)); return Array.isArray(t) ? t : []; } catch (e) { return []; } };
window.SANDBOX.onTestRun.push(t => { try { localStorage.setItem(TESTS, JSON.stringify([{ name: t.name, version: t.version, status: t.ok ? "PASS" : "FAIL", ts: new Date().toLocaleString() }].concat(tests()).slice(0, 40))); } catch (e) {} });
$("testsBtn").addEventListener("click", () => { const list = make("ul"); tests().forEach(t => { const li = make("li"); li.append(make("span", t.status === "PASS" ? "passed" : "not ready", "badge " + (t.status === "PASS" ? "good" : "bad")), make("strong", String(t.name)), make("small", t.version + ", " + t.ts)); list.append(li); }); show("Earlier tests", make("p", list.children.length ? "The last 40, kept in this browser." : "Nothing has been tested here yet.", "soft"), list); });

fetch("/api/host_names").then(r => r.json()).then(list => { window.SANDBOX.hostNames = list; }).catch(() => {});
async function loadSandboxPlugins() {
  const list = (await (await fetch("/api/sandbox_plugins")).json()).filter(p => p && p.code && !/^\s*\/\/ (Deleted|removed)/.test(p.code)); upgrades = list; $("sbCount").textContent = list.length;
  list.forEach(p => { try { new Function("SANDBOX", p.code)(window.SANDBOX); } catch (e) { console.error("Sandbox plugin error:", p.name, e); say("The upgrade " + p.name + " does not start: " + e.message + "\nTake it out under Sandbox upgrades.", "bad"); } });
}
changed(); emptyStage();
loadSandboxPlugins();
</script>
</body>
</html>
"""


def read_page_file(name):
    """A file that belongs in the page. bundle_fdip.py writes the text of each one into a standalone build."""
    with open(os.path.join(BASE_DIR, *name.split("/")), "r", encoding="utf-8") as f:
        return f.read()


def page_code(text, marker):
    """The part of a shared file that belongs in a page, after its header. The first line says which file it is, for whoever reads the page."""
    return "// file: core/fdip_%s.js\n" % marker.lower() + text.split("// ==== %s BEGIN ====" % marker, 1)[1]


HTML_PAGE = HTML_PAGE.replace("/*__FDIP_FACE_CSS__*/", read_page_file("faces/face.css"))      # the look that all screens share
HTML_PAGE = HTML_PAGE.replace("/*__FDIP_API__*/", page_code(read_page_file("core/fdip_api.js"), "API"))      # the same question the app asks before it starts a plugin
SKELETON = read_page_file("docs/plugin_skeleton_template.txt")
GUIDE, NAMES = read_page_file("docs/PLUGINS.md"), re.findall(r"^\| (FDIP\.[\w.]+) \|", read_page_file("API_SURFACE.md"), re.M)
# The text for an AI: the one in docs/PLUGIN_AUTHORING.md, with the skeleton, the names and the guide put in. The page adds the wish.
ASK_AI = read_page_file("docs/PLUGIN_AUTHORING.md").split("<!-- prompt:start", 1)[1].split("```text\n", 1)[1].split("\n```\n<!-- prompt:end -->", 1)[0]
for _word, _text in (("{SKELETON}", SKELETON), ("{NAMES}", ", ".join(NAMES)), ("{GUIDE}", re.sub(r"<!-- skeleton:start.*?skeleton:end -->\n", "It is above.\n", GUIDE, flags=re.S))):
    ASK_AI = ASK_AI.replace(_word, _text.strip())
HTML_PAGE = HTML_PAGE.replace("@@SKELETON@@", json.dumps(SKELETON).replace("</", "<\\/"))

# --- About dialog (license notice, source link, credits) --------------------------------------
# Shown from a small link in every FDIP web page. Deployers who run a modified version for others
# should point FDIP_SOURCE_URL at the repository that contains *their* modified source.
SOURCE_URL = os.environ.get("FDIP_SOURCE_URL", "https://github.com/Zeflrur/PlayCED")

REPORT_JS = page_code(read_page_file("core/fdip_report.js"), "REPORT")      # "Report a problem"
ABOUT_JS = page_code(read_page_file("core/fdip_about.js"), "ABOUT")
WEAR_JS = page_code(read_page_file("core/fdip_look.js"), "LOOK")      # which look the page wears; it runs before anything is drawn


def inject_about(page, app_name):
    page = page.replace("@@PRODUCT_FULL@@", PRODUCT_FULL).replace("@@PRODUCT_NAME@@", PRODUCT_NAME)
    cfg = json.dumps({"app": app_name, "product": PRODUCT_FULL, "version": VERSION, "source": SOURCE_URL, "file": "fdip_sandbox.py"}).replace("</", "<\\/")
    block = "<script>window.FDIP_ABOUT = " + cfg + ";</script>\n<script>" + REPORT_JS + "</script>\n<script>" + ABOUT_JS + "</script>\n"
    page = page.replace("</head>", "<script>" + WEAR_JS + "</script>\n</head>", 1)
    return page.replace("</body>", block + "</body>", 1)


NAME_CALLS = (("button", r"addToolbarButton\(\s*([\"'`])(.+?)\1"), ("result button", r"addCompletionAction\(\s*([\"'`])(.+?)\1"),
              ("formula", r"registerFormula\(\s*([\"'`])(.+?)\1"), ("toolbar group", r"registerToolbarGroup\(\s*([\"'`])(.+?)\1"),
              ("screen part", r"registerPart\(\s*\{[^{}]*?\bid:\s*([\"'`])(.+?)\1"), ("studio part", r"registerStudioPart\(\s*\{[^{}]*?\bid:\s*([\"'`])(.+?)\1"))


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


def home_url():
    """Where the app runs now, as the Control Center knows it. Only that page may show this one beside its other tools."""
    if not CONTROL_URL:
        return None
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(CONTROL_URL + "/api/status", timeout=2) as r:
            url = str(json.loads(r.read(MAX_BODY_BYTES).decode("utf-8"))["procs"]["host"]["url"]).rstrip("/")
        return url if re.fullmatch(r"http://127\.0\.0\.1:\d{1,5}", url) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


class SandboxHandler(http.server.BaseHTTPRequestHandler):
    timeout = 30                          # seconds without a word before a connection is closed
    changing = threading.Lock()           # requests that change something go one at a time

    def _send_bytes(self, status, body, ctype, inside=None):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if not inside:
            self.send_header("X-Frame-Options", "DENY")      # no other page may show this one inside itself, but the home screen
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", PAGE_RULES.replace("frame-ancestors 'none'", "frame-ancestors " + inside) if inside else PAGE_RULES)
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

    def _send_stage(self):
        body = STAGE_PAGE.encode("utf-8")
        self.send_response(200)
        for name, value in (("Content-Type", "text/html; charset=utf-8"), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"), ("Content-Security-Policy", STAGE_RULES)):
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if (self.headers.get("Host") or "").rsplit(":", 1)[0] == "stage.localhost" and urlparse(self.path).path == "/stage":
            return self._send_stage()         # the only thing this name is good for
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
                    # Files that were taken out hold one comment. The page leaves them out.
                    items.append({"name": fname[:-3], "code": code})
            return self._send_json(items)

        if path == "/api/ask_ai":
            return self._send_json({"text": ASK_AI})

        if path == "/api/host_names":
            return self._send_json(host_names(HOST_PLUGIN_DIR))

        if path.startswith("/api/"):
            return self._send_json({"ok": False, "error": "Unknown endpoint"}, 404)

        if path in ("/", "/index.html"):
            back = f'<a id="wayBack" href="{CONTROL_URL}/go/back" title="Back to where you were in {PRODUCT_NAME}">\u2190 Home</a>' if CONTROL_URL else ""
            return self._send_bytes(200, inject_about(HTML_PAGE.replace("<!--WAY_BACK-->", back), PRODUCT_NAME + " Sandbox").encode("utf-8"), "text/html; charset=utf-8", home_url())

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
        print(f"{PRODUCT_NAME} Sandbox v{VERSION} running at {url}")
        if not os.environ.get("FDIP_NO_BROWSER"):
            threading.Timer(0.4, lambda: webbrowser.open(url)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print(f"\nShutting down {PRODUCT_NAME} Sandbox.")

if __name__ == "__main__":
    main()


