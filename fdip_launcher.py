#!/usr/bin/env python3
# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
PlayCED - An FDIP Engine: Control Center Launcher (fdip_launcher.py)
-----------------------------------------------
Starts PlayCED and opens its home screen. The Control Center itself (safe mode, sandbox, bundler,
headless sweeps, stopping) is one press away there, or opens first with --control.
"""

import http.server
import json
import os
import re
import signal
import socketserver
import subprocess
import sys
import threading
import time
import webbrowser
import ast
import urllib.request
from urllib.parse import quote, urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PYTHON_EXE = sys.executable
VERSION = "0.7.29.0"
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


def safe_plugin_name(raw):
    name = re.sub(r"[^a-zA-Z0-9_-]", "_", str(raw or "")).strip("_")[:80]
    return name or "plugin"


def is_tombstone(code):
    """Files the UI 'deletes' by overwriting them with a marker comment."""
    head = (code or "").lstrip()[:40]
    return head.startswith("// Deleted") or head.startswith("// removed")


# Only these script names may be launched (plain filenames in this folder, never paths).
SCRIPT_NAME_RE = re.compile(r"^fdip_(host|sandbox)[A-Za-z0-9_.-]*\.py$")


def resolve_script(key, name):
    if key not in ("host", "sandbox"):
        return None
    if not isinstance(name, str) or name != os.path.basename(name):
        return None
    m = SCRIPT_NAME_RE.match(name)
    if not m or m.group(1) != key:
        return None
    return name if os.path.isfile(os.path.join(BASE_DIR, name)) else None

MANAGED_PROCS = {
    "host": {"proc": None, "url": None, "logs": [], "started_as": None},
    "sandbox": {"proc": None, "url": None, "logs": [], "started_as": None},
}

# The one window: /go/NAME starts what is needed and sends the browser there. "back" is where you were.
WAYS = {"home": ("host", "/home"), "back": ("host", "/home#open=last"), "calculator": ("host", "/home#open=calculator"), "placer": ("host", "/home#open=placer"),
        "playground": ("host", "/home#open=playground"), "sandbox": ("sandbox", "/")}


def click_is_ours(headers):
    """A link on some other website must not start anything here. The browser says where a click came from: from the
    person (none), from this page or from another page of this computer (127.0.0.1 with any port is one site)."""
    came = headers.get("Sec-Fetch-Site")
    if came is None:                      # an old browser: then the page before this one has to be ours
        return (headers.get("Referer") or "").startswith("http://127.0.0.1:")
    return came in ("none", "same-origin", "same-site")

def _stream_output(key, pipe):
    try:
        for line in iter(pipe.readline, ""):
            if not line:
                break
            clean = line.rstrip()
            MANAGED_PROCS[key]["logs"].append(clean)
            if len(MANAGED_PROCS[key]["logs"]) > 60:
                MANAGED_PROCS[key]["logs"].pop(0)
            m = re.search(r"(http://127\.0\.0\.1:\d+)", clean)
            if m:
                MANAGED_PROCS[key]["url"] = m.group(1)
    except Exception:
        pass
    finally:
        pipe.close()

def start_managed_app(key, script_name, extra_env=None, patience=2.5):
    script_name = resolve_script(key, script_name)
    if script_name is None:
        return {"ok": False, "error": "Refused: not a launchable FDIP script."}
    info = MANAGED_PROCS[key]
    started_as = [script_name, bool((extra_env or {}).get("FDIP_SAFE_MODE"))]
    if info["proc"] and info["proc"].poll() is None and info["url"]:
        if info["started_as"] == started_as:
            return {"ok": True, "status": "already_running", "url": info["url"]}
        stop_managed_app(key)             # another build, or safe mode on or off: that takes a new start

    target = os.path.join(BASE_DIR, script_name)
    if not os.path.exists(target):
        return {"ok": False, "error": f"File not found: {script_name}"}

    env = os.environ.copy()
    env["FDIP_NO_BROWSER"] = "1"  # Prevent auto-opening browser from child processes
    if extra_env:
        env.update(extra_env)

    info["logs"] = [f"Starting {script_name}..."]
    info["url"] = None
    proc = subprocess.Popen(
        [PYTHON_EXE, "-u", target],
        cwd=BASE_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        env=env,
    )
    info["proc"], info["started_as"] = proc, started_as
    threading.Thread(target=_stream_output, args=(key, proc.stdout), daemon=True).start()

    # Wait briefly for local port printout
    for _ in range(int(patience * 10)):
        if info["url"] or proc.poll() is not None:
            break
        time.sleep(0.1)

    if not info["url"]:
        if proc.poll() is not None:
            tail = "\n".join(info["logs"][-6:]) or "no output"
            return {"ok": False, "error": f"{script_name} exited during startup:\n{tail}"}
        return {"ok": False, "error": f"{script_name} is still starting; press Launch again in a moment."}
    return {"ok": True, "status": "started", "url": info["url"]}

def stop_managed_app(key):
    info = MANAGED_PROCS.get(key)
    if info and info["proc"] and info["proc"].poll() is None:
        info["proc"].terminate()
        try:
            info["proc"].wait(timeout=5)      # its address is free only then
        except subprocess.TimeoutExpired:
            info["proc"].kill()
        info["proc"] = None
        info["url"] = None
        info["logs"].append("Stopped by Control Center.")
    return {"ok": True}

def run_bundler_now():
    target = os.path.join(BASE_DIR, "bundle_fdip.py")
    if not os.path.exists(target):
        return {"ok": False, "output": "bundle_fdip.py not found in project folder."}
    res = subprocess.run([PYTHON_EXE, target], cwd=BASE_DIR, capture_output=True, text=True)
    out = (res.stdout or "") + (res.stderr or "")
    return {"ok": res.returncode == 0, "output": out.strip() or "Bundler finished."}

def get_workspace_status():
    def count_js(folder):
        p = os.path.join(BASE_DIR, folder)
        if not os.path.isdir(p):
            return 0
        return sum(1 for f in os.listdir(p) if f.endswith(".js"))

    status = {}
    for k in ("host", "sandbox"):
        p = MANAGED_PROCS[k]["proc"]
        running = p is not None and p.poll() is None
        status[k] = {
            "running": running,
            "url": MANAGED_PROCS[k]["url"] if running else None,
            "logs": MANAGED_PROCS[k]["logs"][-12:],
        }

    host_builds = sorted(
        f for f in os.listdir(BASE_DIR) if f.startswith(f"fdip_host") and f.endswith(".py")
    )
    sandbox_builds = sorted(
        f for f in os.listdir(BASE_DIR) if f.startswith(f"fdip_sandbox") and f.endswith(".py")
    )

    return {
        "python": sys.version.split()[0],
        "version": VERSION,
        "base_dir": BASE_DIR,
        "host_plugins": count_js("plugins"),
        "sandbox_plugins": count_js("sandbox_plugins"),
        "has_host": os.path.exists(os.path.join(BASE_DIR, "fdip_host.py")),
        "has_sandbox": os.path.exists(os.path.join(BASE_DIR, "fdip_sandbox.py")),
        "has_bundler": os.path.exists(os.path.join(BASE_DIR, "bundle_fdip.py")),
        "procs": status,
        "host_builds": host_builds,
        "sandbox_builds": sandbox_builds,

    
    }

LAUNCHER_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>@@PRODUCT_FULL@@: Control Center Launcher</title>
<style>
  * { box-sizing: border-box; }
  body { margin: 0; background: #090d16; color: #f8fafc; font-family: system-ui, sans-serif; padding: 18px; display: flex; flex-direction: column; gap: 14px; }
  .header { display: flex; justify-content: space-between; align-items: center; background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 14px 18px; }
  h1 { margin: 0; font-size: 18px; color: #38bdf8; }
  .sub { font-size: 12px; color: #94a3b8; margin-top: 3px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 14px; }
  .card { background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 14px; display: flex; flex-direction: column; gap: 10px; }
  .card-hdr { display: flex; justify-content: space-between; align-items: center; }
  .pill { font-size: 11px; padding: 3px 9px; border-radius: 999px; font-weight: 700; background: #334155; color: #cbd5e1; }
  .pill.live { background: #14532d; color: #86efac; }
  .desc { font-size: 12px; color: #cbd5e1; line-height: 1.45; }
  .row { display: flex; gap: 8px; flex-wrap: wrap; }
  button { background: #334155; color: #fff; border: 1px solid #475569; border-radius: 6px; padding: 8px 12px; font-size: 12px; font-weight: 600; cursor: pointer; }
  button.primary { background: #38bdf8; color: #0f172a; border: none; }
  button.success { background: #22c55e; color: #052e16; border: none; }
  button.amber { background: #f59e0b; color: #0f172a; border: none; }
  button.danger { background: #991b1b; color: #fecaca; border: 1px solid #b91c1c; }
  .console { background: #090d16; border: 1px solid #334155; border-radius: 8px; padding: 10px; font-family: monospace; font-size: 11px; color: #94a3b8; min-height: 100px; max-height: 160px; overflow-y: auto; white-space: pre-wrap; }
</style>
</head>
<body>
  <div class="header">
    <div>
      <h1>@@PRODUCT_NAME@@ Control Center</h1>
      <div class="sub" id="envMeta">Scanning workspace...</div>
      <div class="sub"><a id="fdipAboutLink" href="#about" style="color:#38bdf8;text-decoration:none;">About</a></div>
    </div>
    <div class="row">
      <button id="refreshBtn">Refresh Status</button>
      <button id="quitBtn" title="Stops everything that was started here. Your settings and runs stay in this browser">Quit @@PRODUCT_NAME@@</button>
    </div>
  </div>

  <div class="grid">
    <div class="card">
      <div class="card-hdr">
        <strong style="color:#22c55e;font-size:15px;">1. @@PRODUCT_NAME@@ Simulator Host</strong>
        <span id="hostPill" class="pill">OFFLINE</span>
      </div>
      <div class="desc">Full multi-viewport adaptive packing workspace with all active plugins, results graphs, and slow-motion replay.</div>
      <div class="row">
        <button class="success" id="launchHostBtn" title="All tools in this window, as you left them">Open @@PRODUCT_NAME@@</button>
        <button id="launchCalcBtn" title="A small screen for quick answers. It uses the engine alone">Calculator only</button>
        <button id="launchSafeBtn" title="Starts the main screen without any plugin. The way back when a plugin breaks something">Safe Mode (Core Only)</button>
        <button class="danger" id="stopHostBtn">Stop</button>
      </div>
    </div>

    <div class="card">
      <div class="card-hdr">
        <strong style="color:#38bdf8;font-size:15px;">2. Lite Module Sandbox</strong>
        <span id="sbPill" class="pill">OFFLINE</span>
      </div>
      <div class="desc">Isolated Tier-0 / Tier-1 validation bench for testing new formulas, custom forces, and UI modules before promoting.</div>
      <div class="row">
        <button class="primary" id="launchSbBtn">Launch Sandbox</button>
        <button class="danger" id="stopSbBtn">Stop</button>
      </div>
    </div>

    <div class="card">
      <div class="card-hdr">
        <strong style="color:#f59e0b;font-size:15px;">3. Standalone Release Bundler</strong>
        <span id="bundlePill" class="pill">READY</span>
      </div>
      <div class="desc">Packages your core host and active plugins into version-stamped standalone releases (<code>fdip_host_V1.0N.py</code>).</div>
      <div class="row">
        <button class="amber" id="runBundleBtn">Build Standalone V1.0N</button>
      </div>
    </div>
  </div>

  <div class="card" id="launcherExtraStage">
    <div class="card-hdr">
      <strong style="color:#e2e8f0;font-size:13px;">Live Process &amp; Build Output Console</strong>
      <span style="font-size:11px;color:#64748b;">Auto-polls every 2.5s</span>
    </div>
    <div class="console" id="logConsole">Ready. Click any launch button above to start.</div>
  </div>
<script>
const logConsole = document.getElementById("logConsole");

function setConsole(text, color) {
  logConsole.style.color = color || "#94a3b8";
  logConsole.textContent = text;
  logConsole.scrollTop = logConsole.scrollHeight;
}

async function apiPost(endpoint, payload) {
  const res = await fetch(endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload || {})
  });
  return await res.json();
}

// --- Control Center Step 2 UI: Build Target Selectors & Headless Batch Solver ---
(function initControlCenterStep2() {
  if (document.getElementById("headlessSolverCard")) return;

  // 1. Inject Build Target Selectors into Host & Sandbox cards
  const hostLaunchBtn = document.getElementById("launchHostBtn");
  const sbLaunchBtn = document.getElementById("launchSbBtn");

  function createSelect(id) {
    const sel = document.createElement("select");
    sel.id = id;
    sel.style.cssText = "background:#090d16;color:#f8fafc;border:1px solid #475569;border-radius:6px;padding:6px 8px;font-size:12px;width:100%;margin-bottom:4px;";
    return sel;
  }

  const hostSel = createSelect("hostBuildSelect");
  const sbSel = createSelect("sbBuildSelect");

  if (hostLaunchBtn) hostLaunchBtn.parentElement.parentElement.insertBefore(hostSel, hostLaunchBtn.parentElement);
  if (sbLaunchBtn) sbLaunchBtn.parentElement.parentElement.insertBefore(sbSel, sbLaunchBtn.parentElement);

  // Everything opens in this window. The way back is the Control Center's button on the home screen, or the browser's own Back.
  const launch = (id, key, sel, fallback, safe, path, words) => { document.getElementById(id).onclick = async () => {
    const script = sel.value || fallback; setConsole(words + "...", safe ? "#fde68a" : "#86efac");
    const out = await apiPost("/api/start", { key, script, safe }); if (!out.ok) return setConsole("ERROR: " + out.error, "#fca5a5");
    location.href = out.url.replace(/\/$/, "") + path;
  }; };
  launch("launchHostBtn", "host", hostSel, "fdip_host.py", false, "/home#open=last", "Opening @@PRODUCT_NAME@@");
  launch("launchCalcBtn", "host", hostSel, "fdip_host.py", false, "/calculator", "Opening the calculator");
  launch("launchSafeBtn", "host", hostSel, "fdip_host.py", true, "/", "Opening the main screen without plugins");
  launch("launchSbBtn", "sandbox", sbSel, "fdip_sandbox.py", false, "/", "Opening the sandbox");

  // Keep dropdown options synced with /api/status without overwriting active user selection
  function syncBuildDropdown(selEl, builds, fallback) {
    const list = (builds && builds.length) ? builds : new Array(fallback);
    const prev = selEl.value;
    const key = list.join("|");
    if (selEl.dataset.buildKey === key) return;
    selEl.dataset.buildKey = key;
    selEl.innerHTML = list.map(f => `<option value="${f}">${f}</option>`).join("");
    if (prev && list.includes(prev)) selEl.value = prev;
  }

  const origFetch = window.fetch;
  window.fetch = async function(url, opts) {
    const res = await origFetch.apply(this, arguments);
    if (typeof url === "string" && url === "/api/status") {
      try {
        const clone = res.clone();
        const st = await clone.json();
        syncBuildDropdown(hostSel, st.host_builds, "fdip_host.py");
        syncBuildDropdown(sbSel, st.sandbox_builds, "fdip_sandbox.py");
      } catch (e) {}
    }
    return res;
  };

  // 2. Build the Pure-CPU Headless Batch Sweep & Export Card
  const extraStage = document.getElementById("launcherExtraStage");
  if (!extraStage) return;

  const hlCard = document.createElement("div");
  hlCard.id = "headlessSolverCard";
  hlCard.className = "card";
  hlCard.innerHTML = `
    <div class="card-hdr">
      <strong style="color:#a855f7;font-size:15px;">4. Headless Batch Sweep &amp; Data Exporter (Zero-Browser CPU Mode)</strong>
      <span class="pill" style="background:#3b0764;color:#e9d5ff;">PURE MATH</span>
    </div>
    <div class="desc">Run rapid &tau; = 2&pi; offset sweeps on the app's engine without drawing them, rank the top offsets, and export coordinates.</div>
    <div class="row">
      <label style="font-size:11px;color:#94a3b8;">Target N: <input id="hlN" type="number" value="42" min="2" max="5000" style="width:68px;background:#090d16;color:#fff;border:1px solid #475569;border-radius:4px;padding:4px;" /></label>
      <label style="font-size:11px;color:#94a3b8;">Unit r0: <input id="hlR0" type="number" value="12" step="0.5" style="width:60px;background:#090d16;color:#fff;border:1px solid #475569;border-radius:4px;padding:4px;" /></label>
      <label style="font-size:11px;color:#94a3b8;">Bound R: <input id="hlR" type="number" value="160" step="5" style="width:68px;background:#090d16;color:#fff;border:1px solid #475569;border-radius:4px;padding:4px;" /></label>
      <label style="font-size:11px;color:#94a3b8;">Steps: <input id="hlSteps" type="number" value="40" min="1" max="500" style="width:64px;background:#090d16;color:#fff;border:1px solid #475569;border-radius:4px;padding:4px;" /></label>
      <label style="font-size:11px;color:#94a3b8;"><input id="hlBounded" type="checkbox" checked /> Bounded</label>
    </div>
    <div class="row">
      <input id="hlRExpr" value="r_step * sqrt(n + offset)" placeholder="r(n) formula" style="flex:1;min-width:180px;background:#090d16;color:#e2e8f0;border:1px solid #475569;border-radius:4px;padding:5px 8px;font-family:monospace;font-size:11px;" />
      <input id="hlTExpr" value="n * tau / (phi ** 2)" placeholder="theta(n) formula" style="flex:1;min-width:180px;background:#090d16;color:#e2e8f0;border:1px solid #475569;border-radius:4px;padding:5px 8px;font-family:monospace;font-size:11px;" />
    </div>
    <div class="row">
      <button id="hlRunBtn" style="background:#9333ea;color:#fff;border:none;">Run Headless Sweep</button>
      <button id="hlExportJsonBtn" disabled>Export Winner .JSON</button>
      <button id="hlExportCsvBtn" disabled>Export Coordinates .CSV</button>
    </div>
    <div id="hlResultsBox" class="console" style="min-height:64px;">Configure parameters above and click Run Headless Sweep.</div>
  `;
  extraStage.parentElement.insertBefore(hlCard, extraStage);

  let lastWinner = null;

  // The sweep runs on the same engine file as the app, one attempt per offset.
  const loadEngine = () => new Promise((ok, bad) => {
    if (window.FDIP && window.FDIP.kernel) return ok(window.FDIP.kernel);
    window.FDIP = window.FDIP || {};
    const s = document.createElement("script");
    s.src = "/core/fdip_kernel.js";
    s.onload = () => ok(window.FDIP.kernel);
    s.onerror = () => { s.remove(); bad(new Error("engine file did not load")); };
    document.head.appendChild(s);
  });
  async function engineSweep(p) {
    const K = await loadEngine();
    const n = Math.max(1, Math.min(500, p.target_n)), steps = Math.max(1, Math.min(400, p.steps));
    const container = p.bounded ? K.containerFor("circle", p.R, null) : null;
    // One engine run covers every offset: attempt k uses offset (k - 1) * jitter.
    const legacy = { R: p.R, r0: p.r0, mode: "raw", bounded: p.bounded, topSeedCheck: false, stepDown: false,
      rExpr: p.r_expr, tExpr: p.theta_expr, rStep: 2 * p.r0, offset: 0, breach: 1.45 };
    const rec = await K.run({ solverMode: "manual", stack: "legacy", container: container,
      config: { seed: 42, tolerance: 0, targetN: n, maxSteps: n * 4, totalAttempts: steps, jitter: p.step_size, container: container, legacy: legacy } });
    if (rec.status !== "complete" || rec.attempts.length !== steps) throw new Error("sweep " + rec.status + " after " + rec.attempts.length);
    const rows = [];
    for (const att of rec.attempts) {
      const offset = Math.round((att.index - 1) * p.step_size * 1e6) / 1e6;
      const units = att.units.map(u => ({ x: +u.coords[0].toFixed(4), y: +u.coords[1].toFixed(4), r: u.params.r }));
      const reach = units.reduce((m, u) => Math.max(m, Math.hypot(u.x, u.y) + u.r), 0);
      const ref = p.bounded ? p.R : Math.max(reach, p.r0);
      rows.push({ offset: offset, placed: units.length, r_eff: +reach.toFixed(3),
        eta_pct: +(100 * units.length * p.r0 * p.r0 / (ref * ref)).toFixed(2), units: units });
    }
    rows.sort((a, b) => b.eta_pct - a.eta_pct || b.placed - a.placed);
    return { ok: rows[0].placed > 0, top5: rows.slice(0, 5), winner: rows.slice(0, 1) };
  }

  document.getElementById("hlRunBtn").onclick = async () => {
    const resBox = document.getElementById("hlResultsBox");
    resBox.style.color = "#d8b4fe";
    resBox.textContent = "Computing sweep across offsets...";

    const payload = {
      target_n: parseInt(document.getElementById("hlN").value, 10) || 42,
      r0: parseFloat(document.getElementById("hlR0").value) || 12,
      R: parseFloat(document.getElementById("hlR").value) || 160,
      steps: parseInt(document.getElementById("hlSteps").value, 10) || 40,
      step_size: 1.0 / Math.max(1, parseInt(document.getElementById("hlSteps").value, 10) || 40),
      bounded: document.getElementById("hlBounded").checked,
      r_expr: document.getElementById("hlRExpr").value.trim(),
      theta_expr: document.getElementById("hlTExpr").value.trim()
    };

    const out = await engineSweep(payload).catch(e => ({ ok: false, error: e.message }));
    if (!out.ok || !out.top5 || !out.top5.length) {
      resBox.style.color = "#fca5a5";
      resBox.textContent = "Sweep failed or returned zero valid placements. Check formula syntax.";
      return;
    }

    lastWinner = out.winner.at(0);
    document.getElementById("hlExportJsonBtn").disabled = false;
    document.getElementById("hlExportCsvBtn").disabled = false;

    const lines = out.top5.map((row, idx) =>
      `#${idx + 1} | Offset: ${row.offset.toFixed(4)} | Placed: ${row.placed}/${payload.target_n} | R_eff: ${row.r_eff} | Efficiency: ${row.eta_pct}%`
    );
    resBox.style.color = "#86efac";
    resBox.textContent = "TOP 5 HEADLESS SWEEP RESULTS:\n" + lines.join("\n");
  };

  document.getElementById("hlExportJsonBtn").onclick = () => {
    if (!lastWinner) return;
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([JSON.stringify(lastWinner, null, 2)], { type: "application/json" }));
    a.download = `fdip_headless_off_${lastWinner.offset}.json`;
    a.click();
  };

  document.getElementById("hlExportCsvBtn").onclick = () => {
    if (!lastWinner || !lastWinner.units) return;
    const rows = new Array("index,x,y,r");
    lastWinner.units.forEach((u, i) => rows.push(`${i},${u.x},${u.y},${u.r}`));
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([rows.join("\n")], { type: "text/csv" }));
    a.download = `fdip_coords_off_${lastWinner.offset}.csv`;
    a.click();
  };
})();


async function refreshStatus() {
  try {
    const res = await fetch("/api/status");
    const st = await res.json();
    document.getElementById("envMeta").textContent =
      `@@PRODUCT_NAME@@ v${st.version} | Python ${st.python} | Host Plugins: ${st.host_plugins} | Sandbox Modules: ${st.sandbox_plugins} | Path: ${st.base_dir}`;

    const hPill = document.getElementById("hostPill");
    if (st.procs.host.running) {
      hPill.textContent = st.procs.host.url ? `LIVE (${st.procs.host.url.replace("http://", "")})` : "STARTING...";
      hPill.className = "pill live";
    } else {
      hPill.textContent = st.has_host ? "OFFLINE" : "MISSING fdip_host.py";
      hPill.className = "pill";
    }

    const sPill = document.getElementById("sbPill");
    if (st.procs.sandbox.running) {
      sPill.textContent = st.procs.sandbox.url ? `LIVE (${st.procs.sandbox.url.replace("http://", "")})` : "STARTING...";
      sPill.className = "pill live";
    } else {
      sPill.textContent = st.has_sandbox ? "OFFLINE" : "MISSING fdip_sandbox.py";
      sPill.className = "pill";
    }

    const combinedLogs = [];
    if (st.procs.host.logs.length) combinedLogs.push("[HOST]\n" + st.procs.host.logs.join("\n"));
    if (st.procs.sandbox.logs.length) combinedLogs.push("[SANDBOX]\n" + st.procs.sandbox.logs.join("\n"));
    if (combinedLogs.length) setConsole(combinedLogs.join("\n\n"), "#cbd5e1");
  } catch (e) {}
}

document.getElementById("stopHostBtn").onclick = async () => {
  await apiPost("/api/stop", { key: "host" });
  refreshStatus();
};

document.getElementById("stopSbBtn").onclick = async () => {
  await apiPost("/api/stop", { key: "sandbox" });
  refreshStatus();
};

document.getElementById("runBundleBtn").onclick = async () => {
  setConsole("Running versioned release bundler (bundle_fdip.py)...", "#fde68a");
  const out = await apiPost("/api/bundle", {});
  setConsole(out.output, out.ok ? "#86efac" : "#fca5a5");
  refreshStatus();
};

document.getElementById("quitBtn").onclick = async () => {
  await apiPost("/api/quit", {}).catch(() => {}); clearInterval(polling);
  document.body.replaceChildren(Object.assign(document.createElement("p"), { id: "gone", textContent: "@@PRODUCT_NAME@@ has stopped. You can close this window. The icon, or python3 fdip_launcher.py, starts it again." }));
};

document.getElementById("refreshBtn").onclick = refreshStatus;
refreshStatus(); const polling = setInterval(refreshStatus, 2500);
const problem = new URLSearchParams(location.search).get("problem"); if (problem) { history.replaceState(null, "", "/"); setTimeout(() => setConsole("ERROR: " + problem, "#fca5a5"), 400); }
</script>
</body>
</html>
"""
import math

_SAFE_NAMES = {"n", "offset", "r0", "R", "r_step", "tau", "phi"}
_SAFE_FUNCS = {k for k in dir(math) if not k.startswith("_") and callable(getattr(math, k))}
_SAFE_BINOPS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow)


def validate_expression(expr, label):
    """Allow only arithmetic, numbers, known variables and math functions."""
    if not isinstance(expr, str) or not expr.strip() or len(expr) > 200:
        raise ValueError(f"{label}: expression missing or longer than 200 characters")
    tree = ast.parse(expr.strip(), mode="eval")
    for node in ast.walk(tree):
        if isinstance(node, ast.Expression):
            continue
        if isinstance(node, ast.BinOp) and isinstance(node.op, _SAFE_BINOPS):
            if isinstance(node.op, ast.Pow) and any(isinstance(x, ast.Pow) for x in ast.walk(node.right)):
                raise ValueError(f"{label}: nested exponents are not allowed")
            continue
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            continue
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and abs(node.value) <= 1e6:
            continue
        if isinstance(node, ast.Name) and (node.id in _SAFE_NAMES or node.id in _SAFE_FUNCS):
            continue
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _SAFE_FUNCS and not node.keywords:
            continue
        if isinstance(node, (ast.Load, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow, ast.USub, ast.UAdd)):
            continue
        raise ValueError(f"{label}: '{type(node).__name__}' is not allowed")
    return tree


def run_headless_sweep(params):
    target_n = max(1, min(500, int(params.get("target_n", 42))))
    r0 = float(params.get("r0", 12.0))
    R = float(params.get("R", 160.0))
    bounded = bool(params.get("bounded", True))
    steps = max(1, min(400, int(params.get("steps", 40))))
    step_size = float(params.get("step_size", 0.025))
    r_expr = params.get("r_expr", "r_step * sqrt(n + offset)")
    t_expr = params.get("theta_expr", "n * tau / (phi ** 2)")

    tau = math.tau
    phi = (1.0 + math.sqrt(5.0)) / 2.0
    r_step = 2.0 * r0
    safe_math = {k: getattr(math, k) for k in dir(math) if not k.startswith("_")}
    safe_math.update({"tau": tau, "phi": phi, "r0": r0, "R": R, "r_step": r_step})

    r_code = compile(validate_expression(r_expr, "r(n)"), "<r_expr>", "eval")
    t_code = compile(validate_expression(t_expr, "theta(n)"), "<theta_expr>", "eval")

    leaderboard = []
    for s in range(steps):
        offset = round(s * step_size, 6)
        safe_math["offset"] = offset
        placed = []
        max_r = 0.0
        for n in range(target_n * 4):
            if len(placed) >= target_n:
                break
            safe_math["n"] = n
            try:
                rad = float(eval(r_code, {"__builtins__": {}}, safe_math))
                ang = float(eval(t_code, {"__builtins__": {}}, safe_math))
            except Exception:
                break
            x = rad * math.cos(ang)
            y = rad * math.sin(ang)
            if bounded and math.hypot(x, y) + r0 > R + 1e-6:
                continue
            if any(math.hypot(x - ux, y - uy) < (2.0 * r0) - 1e-5 for ux, uy, _ in placed):
                continue
            placed.append((x, y, r0))
            max_r = max(max_r, math.hypot(x, y) + r0)

        ref_r = R if bounded else max(max_r, r0)
        eta = (len(placed) * (r0 ** 2)) / (ref_r ** 2) if ref_r > 0 else 0.0
        leaderboard.append({
            "offset": offset,
            "placed": len(placed),
            "r_eff": round(max_r, 3),
            "eta_pct": round(eta * 100.0, 2),
            "units": [{"x": round(x, 4), "y": round(y, 4), "r": r} for x, y, r in placed],
        })

    # Best layouts first: highest efficiency, then most units placed.
    leaderboard.sort(key=lambda row: (row["eta_pct"], row["placed"]), reverse=True)
    top5 = [{k: v for k, v in row.items() if k != "units"} for row in leaderboard[:5]]
    ok = bool(leaderboard) and leaderboard[0]["placed"] > 0
    return {"ok": ok, "top5": top5, "winner": leaderboard[:1], "sweeps": len(leaderboard)}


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


class LocalServer(socketserver.ThreadingTCPServer):
    """A connection that says nothing (browsers open them ahead of time) must not hold up the others."""
    daemon_threads = True
    allow_reuse_address = os.name != "nt"      # after a restart the old address is free again at once. Windows means something else by it


class LauncherHandler(http.server.BaseHTTPRequestHandler):
    timeout = 30                          # seconds without a word before a connection is closed
    changing = threading.Lock()           # requests that change something go one at a time

    def _send_bytes(self, status, body, ctype):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")      # no other page may show this one inside itself
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval' blob:; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self' data: blob:; "
                         "worker-src 'self' blob:; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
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
        if path == "/api/status":
            return self._send_json(get_workspace_status())
        if path.startswith("/go/") and path[4:] in WAYS:
            return self._go(path[4:])
        if path == "/core/fdip_kernel.js":
            with open(os.path.join(BASE_DIR, "core", "fdip_kernel.js"), "rb") as f:
                return self._send_bytes(200, f.read(), "application/javascript; charset=utf-8")
        if path in ("/", "/index.html"):
            return self._send_bytes(200, inject_about(LAUNCHER_HTML, PRODUCT_NAME + " Control Center").encode("utf-8"), "text/html; charset=utf-8")
        self._send_json({"ok": False, "error": "Not found"}, 404)

    def own_url(self):
        return "http://127.0.0.1:%d" % self.server.server_address[1]

    def _go(self, name):
        key, where = WAYS[name]
        with self.changing:
            info = MANAGED_PROCS[key]
            if info["url"] and info["proc"] and info["proc"].poll() is None:
                out = {"ok": True, "url": info["url"]}
            elif click_is_ours(self.headers):
                out = start_managed_app(key, "fdip_%s.py" % key, {"FDIP_CONTROL_URL": self.own_url()}, patience=20)
            else:
                return self._send_json({"ok": False, "error": "Forbidden"}, 403)
        self.send_response(302)
        self.send_header("Location", out["url"] + where if out["ok"] else "/?problem=" + quote(out["error"]))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        with self.changing:
            self._post()

    def _post(self):
        if not request_is_local(self.headers):
            return self._send_json({"ok": False, "error": "Forbidden"}, 403)
        path = urlparse(self.path).path
        try:
            data = self._read_json() if int(self.headers.get("Content-Length", 0) or 0) else {}
            if path == "/api/start":
                extra = dict({"FDIP_CONTROL_URL": self.own_url()}, **({"FDIP_SAFE_MODE": "1"} if data.get("safe") else {}))
                return self._send_json(start_managed_app(data.get("key", "host"), data.get("script", "fdip_host.py"), extra))
            if path == "/api/stop":
                return self._send_json(stop_managed_app(data.get("key", "host")))
            if path == "/api/quit":
                for key in MANAGED_PROCS:
                    stop_managed_app(key)
                self._send_json({"ok": True})
                return threading.Thread(target=self.server.shutdown, daemon=True).start()
            if path == "/api/bundle":
                return self._send_json(run_bundler_now())
            if path == "/api/headless_sweep":
                return self._send_json(run_headless_sweep(data))
            self._send_json({"ok": False, "error": "Unknown endpoint"}, 404)
        except Exception as exc:
            self._send_json({"ok": False, "error": str(exc)}, 400)


def ask_local(url, payload=None):
    """JSON from another PlayCED server on this computer, or None."""
    try:
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=2) as r:
            data = json.loads(r.read(MAX_BODY_BYTES).decode("utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def running_control(house_url="http://127.0.0.1:8765"):
    """The Control Center of this folder that is running already, as (address, version), or None. Two at once would give the second
    one another address, and there the browser knows nothing of your settings and runs."""
    house = ask_local(house_url + "/api/house")
    control = (house or {}).get("control")
    if not house or house.get("app") != PRODUCT_NAME or house.get("base") != BASE_DIR or not re.fullmatch(r"http://127\.0\.0\.1:\d{1,5}", str(control)):
        return None
    status = ask_local(control + "/api/status")
    return (control, status.get("version")) if status else None


def main():
    show = (lambda url: None) if os.environ.get("FDIP_NO_BROWSER") else webbrowser.open
    before = running_control()
    if before and before[1] == VERSION:
        print(f"{PRODUCT_NAME} is running already at {before[0]}")
        return show(before[0] + ("/" if "--control" in sys.argv else "/go/back"))
    if before:                            # an older version is still running: this one takes its place
        ask_local(before[0] + "/api/quit", {})
        time.sleep(0.5)
    with LocalServer(("127.0.0.1", 0), LauncherHandler) as httpd:
        url = f"http://127.0.0.1:{httpd.server_address[1]}"
        print(f"{PRODUCT_NAME} Control Center v{VERSION} running at {url}", flush=True)

        def open_app():
            """Straight into the app. The Control Center only shows itself when it was asked for, or when something went wrong."""
            if "--control" in sys.argv:
                return show(url)
            with LauncherHandler.changing:
                out = start_managed_app("host", "fdip_host.py", {"FDIP_CONTROL_URL": url}, patience=20)
            print(f"{PRODUCT_NAME} opens at {out['url']}/home" if out["ok"] else out["error"], flush=True)
            show(out["url"] + "/home" if out["ok"] else url + "/?problem=" + quote(out["error"]))

        def stop(*_):
            raise KeyboardInterrupt

        for name in ("SIGTERM", "SIGHUP"):      # stopped from outside: what was started here stops too
            if hasattr(signal, name):
                signal.signal(getattr(signal, name), stop)
        threading.Thread(target=open_app, daemon=True).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print(f"\nShutting down {PRODUCT_NAME} Control Center.")
        for k in ("host", "sandbox"):
            stop_managed_app(k)

if __name__ == "__main__":
    main()

