#!/usr/bin/env python3
# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Starts PlayCED and opens its home screen. The Control Center itself (safe mode, sandbox, bundler,
headless sweeps, stopping) is one press away there, or opens first with --control.
"""

import hashlib
import http.server
import json
import os
import posixpath
import re
import shutil
import signal
import socketserver
import stat
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
import urllib.request
import zipfile
from urllib.parse import quote, urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PYTHON_EXE = sys.executable
VERSION = "0.9.4.0"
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


_seen_builds = {}


def look_at_build(name):
    """What a build says about itself: its version, and whether its home screen shows the way back to the current one."""
    try:
        path = os.path.join(BASE_DIR, name)
        stamp = (os.path.getmtime(path), os.path.getsize(path))
        if _seen_builds.get(name, (None,))[0] != stamp:
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read()
            found = re.search(r'^VERSION = "([\w.+-]+)"', text, re.M)
            _seen_builds[name] = (stamp, {"version": found.group(1) if found else None, "knows_way_back": "FDIP_OTHER_BUILD" in text})
        return _seen_builds[name][1]
    except OSError:
        return {"version": None, "knows_way_back": False}


def is_older(key="host"):
    """An older build runs whose pages know nothing of a way back. Then the Control Center shows it (/older)."""
    info = MANAGED_PROCS[key]
    script = info["started_as"][0] if info["proc"] and info["proc"].poll() is None and info["started_as"] else "fdip_%s.py" % key
    return script != "fdip_%s.py" % key and not look_at_build(script)["knows_way_back"]


MANAGED_PROCS = {
    "host": {"proc": None, "url": None, "logs": [], "started_as": None},
    "sandbox": {"proc": None, "url": None, "logs": [], "started_as": None},
}

# The one window: /go/NAME starts what is needed and sends the browser there. "back" is where you were.
WAYS = {"home": ("host", "/home"), "back": ("host", "/home#open=last"), "calculator": ("host", "/home#open=calculator"), "sheet": ("host", "/home#open=sheet"), "fits": ("host", "/home#open=fits"), "placer": ("host", "/home#open=placer"), "flat": ("host", "/home#open=flat"),
        "playground": ("host", "/home#open=playground"), "ideas": ("host", "/home#open=ideas"), "art": ("host", "/home#open=art"), "showcase": ("host", "/home#open=showcase"), "space": ("host", "/home#open=space"), "box": ("host", "/home#open=box"), "studio": ("host", "/home#open=studio"), "shapes": ("host", "/home#open=shapes"), "blocks": ("host", "/home#open=blocks"), "citations": ("host", "/home#open=citations"), "current": ("host", "/home#open=last"), "sandbox": ("sandbox", "/")}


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
    env.pop("FDIP_OTHER_BUILD", None)
    if script_name != "fdip_%s.py" % key:
        env["FDIP_OTHER_BUILD"] = script_name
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
            "script": MANAGED_PROCS[k]["started_as"][0] if running else None,
            "safe": bool(running and MANAGED_PROCS[k]["started_as"][1]),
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
        "build_versions": {name: look_at_build(name)["version"] for name in host_builds + sandbox_builds},
        "sandbox_builds": sandbox_builds,
        "install_check": check_install(BASE_DIR),
    }

LAUNCHER_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>@@PRODUCT_FULL@@: Control Center</title>
<style>
/*__FDIP_FACE_CSS__*/
  main { max-width: 1180px; margin: 0 auto; padding: 16px 20px 24px; display: grid; gap: 14px; } header .row { margin-left: auto; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr)); gap: 14px; }
  .card { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 14px 16px; display: flex; flex-direction: column; gap: 10px; } .card h2 { font-size: 15px; margin: 0; }
  .card-hdr { display: flex; justify-content: space-between; align-items: center; gap: 10px; } .desc { font-size: 13px; color: var(--soft); flex: 1; }
  .pill { font-size: 12.5px; padding: 2px 10px; border-radius: 99px; background: var(--button); white-space: nowrap; } .pill.live { background: var(--good); color: var(--good-ink); }
  .row { display: flex; gap: 8px 12px; flex-wrap: wrap; align-items: center; } .row label { font-size: 13px; color: var(--soft); } .row input[type=number] { width: 84px; padding: 5px 8px; } .row input[type=text] { flex: 1 1 200px; font: 13px ui-monospace, monospace; } .row input[type=checkbox] { vertical-align: -4px; }
  .console { background: var(--bg); border: 1px solid var(--line); border-radius: 8px; padding: 10px 12px; font: 12.5px/1.5 ui-monospace, monospace; color: var(--soft); min-height: 64px; max-height: 200px; overflow: auto; white-space: pre-wrap; } #gone { margin: 20vh auto; text-align: center; max-width: 46ch; }
</style>
</head>
<body>
  <header>
    <h1>@@PRODUCT_NAME@@ Control Center</h1>
    <p id="envMeta">Looking around...</p>
    <a id="fdipAboutLink" href="#about">About</a>
    <div class="row">
      <button id="refreshBtn">Look again</button>
      <button id="quitBtn" title="Stops everything that was started here. Your settings and runs stay in this browser">Quit @@PRODUCT_NAME@@</button>
    </div>
  </header>
  <main>
  <div class="grid">
    <div class="card">
      <div class="card-hdr"><h2>@@PRODUCT_NAME@@</h2><span id="hostPill" class="pill">not running</span></div>
      <div class="desc">All tools in this window: the main screen, the calculator and the playground.</div>
      <div class="row">
        <button class="success" id="launchHostBtn" title="As you left it">Open @@PRODUCT_NAME@@</button>
        <button id="launchCalcBtn" title="A small screen for quick answers. It uses the engine alone">Calculator only</button>
        <button id="launchSafeBtn" title="Starts the main screen without any plugin. The way back when a plugin breaks something">Safe Mode (no plugins)</button>
        <button id="stopHostBtn">Stop</button>
      </div>
    </div>

    <div class="card">
      <div class="card-hdr"><h2>Sandbox</h2><span id="sbPill" class="pill">not running</span></div>
      <div class="desc">Try a plugin before you use it.</div>
      <div class="row">
        <button class="primary" id="launchSbBtn">Open the sandbox</button>
        <button id="stopSbBtn">Stop</button>
      </div>
    </div>

    <div class="card">
      <div class="card-hdr"><h2>One-file build</h2></div>
      <div class="desc">Puts the app and your plugins into single files (<code>fdip_standalone.py</code>, <code>fdip_host_V1.0N.py</code>) to pass on or keep.</div>
      <div class="row">
        <button id="runBundleBtn">Build it</button>
      </div>
    </div>
  </div>

  <div class="card" id="launcherExtraStage">
    <div class="card-hdr"><h2>What the programs say</h2></div>
    <div class="console" id="logConsole">Nothing yet.</div>
  </div>
  </main>
<script>
const logConsole = document.getElementById("logConsole");

function setConsole(text, color) {
  logConsole.style.color = color || "";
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
    sel.title = "Which build to start"; sel.setAttribute("aria-label", "Which build to start");
    return sel;
  }

  const hostSel = createSelect("hostBuildSelect");
  const sbSel = createSelect("sbBuildSelect");

  if (hostLaunchBtn) hostLaunchBtn.parentElement.parentElement.insertBefore(hostSel, hostLaunchBtn.parentElement);
  if (sbLaunchBtn) sbLaunchBtn.parentElement.parentElement.insertBefore(sbSel, sbLaunchBtn.parentElement);

  // Everything opens in this window. Inside the home screen this page only says what it wants, and the home screen does it.
  const inside = window.parent !== window, tell = m => window.parent.postMessage(m, "*"), SAYS = { launchHostBtn: { playced: "again" }, launchCalcBtn: { playced: "open", room: "calculator" }, launchSafeBtn: { playced: "again" }, launchSbBtn: { playced: "open", room: "sandbox" } };
  if (inside) { document.getElementById("stopHostBtn").hidden = true; document.getElementById("launchHostBtn").hidden = true; }      // it is open already, and Quit stops all of it
  const launch = (id, key, sel, fallback, safe, path, words) => { document.getElementById(id).onclick = async () => {
    if (inside && id === "launchCalcBtn") return tell(SAYS[id]);
    const script = sel.value || fallback; setConsole(words + "...", safe ? "var(--warn-ink)" : "var(--good-ink)");
    const out = await apiPost("/api/start", { key, script, safe }); if (!out.ok) return setConsole("ERROR: " + out.error, "var(--wrong-ink)");
    if (out.older) return inside ? tell({ playced: "older" }) : location.assign("/older");      // its pages know nothing of a way back, so this one shows it
    if (inside) return tell(Object.assign({ at: out.url }, SAYS[id])); location.href = out.url.replace(/\/$/, "") + path;
  }; };
  launch("launchHostBtn", "host", hostSel, "fdip_host.py", false, "/home#open=last", "Opening @@PRODUCT_NAME@@");
  launch("launchCalcBtn", "host", hostSel, "fdip_host.py", false, "/home#open=calculator", "Opening the calculator");
  launch("launchSafeBtn", "host", hostSel, "fdip_host.py", true, "/home#open=flat", "Opening the main screen without plugins");
  launch("launchSbBtn", "sandbox", sbSel, "fdip_sandbox.py", false, "/", "Opening the sandbox");

  // Keep dropdown options synced with /api/status without overwriting active user selection
  function syncBuildDropdown(selEl, builds, fallback, versions) {
    const list = (builds && builds.length) ? builds : new Array(fallback);
    const prev = selEl.value;
    const key = list.join("|");
    if (selEl.dataset.buildKey === key) return;
    selEl.dataset.buildKey = key; selEl.hidden = list.length < 2;      // with one build there is nothing to choose
    selEl.replaceChildren(...list.map(f => { const o = document.createElement("option"), v = (versions || {})[f]; o.value = f; o.textContent = f === fallback ? "This version" + (v ? ", " + v : "") : f + (v ? ", " + v : ""); return o; }));
    if (prev && list.includes(prev)) selEl.value = prev;
  }

  const origFetch = window.fetch;
  window.fetch = async function(url, opts) {
    const res = await origFetch.apply(this, arguments);
    if (typeof url === "string" && url === "/api/status") {
      try {
        const clone = res.clone();
        const st = await clone.json();
        syncBuildDropdown(hostSel, st.host_builds, "fdip_host.py", st.build_versions);
        syncBuildDropdown(sbSel, st.sandbox_builds, "fdip_sandbox.py", st.build_versions);
        if (inside) {      // the main screen is open already: what can be changed is how it runs
          const b = document.getElementById("launchHostBtn"), now = st.procs.host, other = !!now.script && hostSel.value !== now.script;
          b.hidden = !now.safe && !other; b.textContent = !other ? "Leave Safe Mode" : hostSel.value === "fdip_host.py" ? "Back to the current version" : "Use this build"; document.getElementById("launchSafeBtn").hidden = now.safe;
        }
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
    <div class="card-hdr"><h2>Rank many starts without drawing them</h2></div>
    <div class="desc">Runs the engine once for each start of a formula and lists the five fullest layouts. The best one can be saved.</div>
    <div class="row">
      <label>Units <input id="hlN" type="number" value="42" min="2" max="5000" /></label>
      <label>Unit radius <input id="hlR0" type="number" value="12" step="0.5" /></label>
      <label>Container radius <input id="hlR" type="number" value="160" step="5" /></label>
      <label>Starts <input id="hlSteps" type="number" value="40" min="1" max="500" /></label>
      <label><input id="hlBounded" type="checkbox" checked /> Keep inside the container</label>
    </div>
    <div class="row">
      <input id="hlRExpr" type="text" value="r_step * sqrt(n + offset)" aria-label="Distance from the middle, r(n)" title="Distance from the middle, r(n)" />
      <input id="hlTExpr" type="text" value="n * tau / (phi ** 2)" aria-label="Angle, theta(n)" title="Angle, theta(n)" />
    </div>
    <div class="row">
      <button id="hlRunBtn" class="primary">Rank them</button>
      <button id="hlExportJsonBtn" disabled>Save the best as JSON</button>
      <button id="hlExportCsvBtn" disabled>Save its positions as CSV</button>
    </div>
    <div id="hlResultsBox" class="console">Nothing ranked yet.</div>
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
    resBox.style.color = "";
    resBox.textContent = "Working...";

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
      resBox.style.color = "var(--wrong-ink)";
      resBox.textContent = "Sweep failed or returned zero valid placements. Check formula syntax.";
      return;
    }

    lastWinner = out.winner.at(0);
    document.getElementById("hlExportJsonBtn").disabled = false;
    document.getElementById("hlExportCsvBtn").disabled = false;

    const lines = out.top5.map((row, idx) =>
      `#${idx + 1} | Offset: ${row.offset.toFixed(4)} | Placed: ${row.placed}/${payload.target_n} | R_eff: ${row.r_eff} | Efficiency: ${row.eta_pct}%`
    );
    resBox.style.color = "var(--good-ink)";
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
      `Python ${st.python}, ${st.host_plugins} plugins, in ${st.base_dir}`;

    const hPill = document.getElementById("hostPill");
    if (st.procs.host.running) {
      hPill.textContent = st.procs.host.url ? `running at ${st.procs.host.url.replace("http://", "")}` : "starting";
      hPill.className = "pill live";
    } else {
      hPill.textContent = st.has_host ? "not running" : "fdip_host.py is missing";
      hPill.className = "pill";
    }

    const sPill = document.getElementById("sbPill");
    if (st.procs.sandbox.running) {
      sPill.textContent = st.procs.sandbox.url ? `running at ${st.procs.sandbox.url.replace("http://", "")}` : "starting";
      sPill.className = "pill live";
    } else {
      sPill.textContent = st.has_sandbox ? "not running" : "fdip_sandbox.py is missing";
      sPill.className = "pill";
    }

    const combinedLogs = [];
    if (st.procs.host.logs.length) combinedLogs.push("The app:\n" + st.procs.host.logs.join("\n"));
    if (st.procs.sandbox.logs.length) combinedLogs.push("The sandbox:\n" + st.procs.sandbox.logs.join("\n"));
    if (combinedLogs.length) setConsole(combinedLogs.join("\n\n"));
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
  setConsole("Building...", "var(--warn-ink)");
  const out = await apiPost("/api/bundle", {});
  setConsole(out.output, out.ok ? "var(--good-ink)" : "var(--wrong-ink)");
  refreshStatus();
};

document.getElementById("quitBtn").onclick = async () => {
  await apiPost("/api/quit", {}).catch(() => {}); clearInterval(polling); if (window.parent !== window) return window.parent.postMessage({ playced: "stopped" }, "*");
  document.body.replaceChildren(Object.assign(document.createElement("p"), { id: "gone", textContent: "@@PRODUCT_NAME@@ has stopped. You can close this window. The icon, or python3 fdip_launcher.py, starts it again." }));
};

document.getElementById("refreshBtn").onclick = refreshStatus;
refreshStatus(); const polling = setInterval(refreshStatus, 2500);
const problem = new URLSearchParams(location.search).get("problem"); if (problem) { history.replaceState(null, "", "/"); setTimeout(() => setConsole("ERROR: " + problem, "var(--wrong-ink)"), 400); }
</script>
</body>
</html>
"""


def read_page_file(name):
    """A file that belongs in the page."""
    with open(os.path.join(BASE_DIR, *name.split("/")), "r", encoding="utf-8") as f:
        return f.read()


def page_code(text, marker):
    """The part of a shared file that belongs in a page, after its header. The first line says which file it is, for whoever reads the page."""
    return "// file: core/fdip_%s.js\n" % marker.lower() + text.split("// ==== %s BEGIN ====" % marker, 1)[1]


FACE_CSS = read_page_file("faces/face.css")      # the look that all screens share
LAUNCHER_HTML = LAUNCHER_HTML.replace("/*__FDIP_FACE_CSS__*/", FACE_CSS)

# An older build was made before the way back existed, and its pages cannot be changed. So it opens in a window of its own, and this
# page stays where PlayCED was.
OLDER_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>@@PRODUCT_NAME@@: an older build</title>
<style>
/*__FDIP_FACE_CSS__*/
  main { max-width: 62ch; margin: 12vh auto 0; padding: 0 20px; } h1 { font-size: 24px; } p { margin: 10px 0; } p a { color: var(--sky); } .row { display: flex; flex-wrap: wrap; gap: 10px; margin: 20px 0; }
  .row a { padding: 9px 16px; border: 1px solid var(--edge); border-radius: 8px; color: var(--ink); text-decoration: none; background: var(--button); } .row a.primary { background: var(--sky); color: var(--on-sky); border-color: transparent; font-weight: 700; }
</style>
</head>
<body>
<main>
  <h1>An older build is running</h1>
  <p><b>@@SCRIPT@@</b>, version @@OLD@@. The current version is @@NOW@@.</p>
  <p>The older one opens in a window of its own, because its pages have no way back to here. Close that window when you are done.</p>
  <div class="row"><a class="primary" id="toCurrent" href="/go/current">Back to the current version</a><a id="showOlder" href="@@URL@@/" target="_blank" rel="noopener">Open the older one</a><a href="/">Control Center</a></div>
  <p>Both keep your settings and saved runs in this browser. A run saved by a newer version may not open in the older one.</p>
  <p><a id="fdipAboutLink" href="#about">About</a></p>
</main>
</body>
</html>
"""
# --- About dialog (license notice, source link, credits) --------------------------------------
# Shown from a small link in every FDIP web page. Deployers who run a modified version for others
# should point FDIP_SOURCE_URL at the repository that contains *their* modified source.
SOURCE_URL = os.environ.get("FDIP_SOURCE_URL", "https://github.com/Zeflrur/PlayCED")

REPORT_JS = page_code(read_page_file("core/fdip_report.js"), "REPORT")      # "Report a problem"
ABOUT_JS = page_code(read_page_file("core/fdip_about.js"), "ABOUT")
WEAR_JS = page_code(read_page_file("core/fdip_look.js"), "LOOK")      # which look the page wears; it runs before anything is drawn


def inject_about(page, app_name):
    page = page.replace("@@PRODUCT_FULL@@", PRODUCT_FULL).replace("@@PRODUCT_NAME@@", PRODUCT_NAME)
    cfg = json.dumps({"app": app_name, "product": PRODUCT_FULL, "version": VERSION, "source": SOURCE_URL, "file": "fdip_launcher.py", "citations": "/go/citations"}).replace("</", "<\\/")
    block = "<script>window.FDIP_ABOUT = " + cfg + ";</script>\n<script>" + REPORT_JS + "</script>\n<script>" + ABOUT_JS + "</script>\n"
    page = page.replace("</head>", "<script>" + WEAR_JS + "</script>\n</head>", 1)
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
        home = MANAGED_PROCS["host"]["url"] if ctype.startswith("text/html") else None
        if not home:
            self.send_header("X-Frame-Options", "DENY")      # no other page may show this one inside itself, but the home screen of the app that was started here
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval' blob:; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self' data: blob:; "
                         "worker-src 'self' blob:; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors " + (home or "'none'"))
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
        if path == "/older":
            info = MANAGED_PROCS["host"]
            if not (info["url"] and is_older()):
                return self._go("home")
            page = OLDER_HTML.replace("/*__FDIP_FACE_CSS__*/", FACE_CSS).replace("@@SCRIPT@@", info["started_as"][0]).replace("@@OLD@@", look_at_build(info["started_as"][0])["version"] or "unknown").replace("@@NOW@@", VERSION).replace("@@URL@@", info["url"])
            return self._send_bytes(200, inject_about(page, PRODUCT_NAME + " Control Center").encode("utf-8"), "text/html; charset=utf-8")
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
            if name == "current" and click_is_ours(self.headers):      # out of another build, or out of safe mode
                out = start_managed_app(key, "fdip_%s.py" % key, {"FDIP_CONTROL_URL": self.own_url()}, patience=20)
            elif info["url"] and info["proc"] and info["proc"].poll() is None:
                out = {"ok": True, "url": info["url"]}
                if key == "host" and is_older():
                    out, where = {"ok": True, "url": self.own_url()}, "/older"
            elif click_is_ours(self.headers):
                out = start_managed_app(key, "fdip_%s.py" % key, {"FDIP_CONTROL_URL": self.own_url()}, patience=20)
            else:                             # a click from elsewhere starts nothing; the Control Center shows how to do it by hand
                out = {"ok": False, "error": "It is not running. Start it here."}
        if key == "sandbox" and out["ok"]:    # under another name than the app: the browser then keeps the two apart and gives each a process
            out["url"] = out["url"].replace("//127.0.0.1:", "//localhost:")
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
                out = start_managed_app(data.get("key", "host"), data.get("script", "fdip_host.py"), extra)
                return self._send_json(dict(out, older=True) if out["ok"] and data.get("key", "host") == "host" and is_older() else out)
            if path == "/api/stop":
                return self._send_json(stop_managed_app(data.get("key", "host")))
            if path == "/api/quit":
                for key in MANAGED_PROCS:
                    stop_managed_app(key)
                self._send_json({"ok": True})
                return threading.Thread(target=self.server.shutdown, daemon=True).start()
            if path == "/api/bundle":
                return self._send_json(run_bundler_now())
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


# --- U.45: Which PlayCED is this? (--check, --update FILE.zip) -----------------
CORE_INSTALL_FILES = ("fdip_host.py", "fdip_launcher.py", "fdip_sandbox.py")
VERSION_FILES = ("fdip_host.py", "fdip_launcher.py", "fdip_sandbox.py", "CITATION.cff")
MAX_ZIP_ENTRIES = 5000
MAX_ZIP_SINGLE_BYTES = 50 * 1024 * 1024
MAX_ZIP_TOTAL_BYTES = 250 * 1024 * 1024
MAX_ZIP_RATIO = 200
_PRESERVED_NAMES = ("license", ".fdip_tests.json")
_PRESERVED_DIRS = (".git", ".playced_backups", "sandbox_plugins", "saved")


def _read_version_from_file(path):
    """Read VERSION = "..." from Python or version: ... from CITATION.cff."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read(65536)
    except OSError:
        return None
    if os.path.basename(path) == "CITATION.cff":
        m = re.search(r'^version:\s*["\']?([\w.+-]+)["\']?\s*$', text, re.M)
    else:
        m = re.search(r'^VERSION\s*=\s*["\']([\w.+-]+)["\']', text, re.M)
    return m.group(1) if m else None


def _version_tuple(ver):
    if not ver:
        return ()
    parts = []
    for piece in ver.split("."):
        m = re.match(r"(\d+)", piece)
        parts.append(int(m.group(1)) if m else 0)
    return tuple(parts)


def _sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _is_playced_dir(path):
    return os.path.isfile(os.path.join(path, "fdip_host.py")) and os.path.isfile(os.path.join(path, "fdip_launcher.py"))


def _find_other_copies(root, max_depth=3):
    """Find any nested PlayCED copies inside root and sibling copies beside root (read-only)."""
    abs_root = os.path.abspath(root)
    nested, siblings = [], []
    skip_dirs = {".git", "__pycache__", ".playced_backups", "node_modules", "dist"}
    for cur_dir, dirs, _files in os.walk(abs_root):
        rel = os.path.relpath(cur_dir, abs_root)
        depth = 0 if rel == "." else rel.count(os.sep) + 1
        dirs[:] = sorted(d for d in dirs if d not in skip_dirs and depth < max_depth)
        if cur_dir != abs_root and _is_playced_dir(cur_dir):
            nested.append({
                "path": rel,
                "version": _read_version_from_file(os.path.join(cur_dir, "fdip_host.py")),
            })
    parent = os.path.dirname(abs_root)
    if parent and parent != abs_root and os.path.isdir(parent):
        try:
            entries = sorted(os.listdir(parent))
        except OSError:
            entries = []
        for entry in entries:
            cand = os.path.join(parent, entry)
            if cand == abs_root or not os.path.isdir(cand):
                continue
            if _is_playced_dir(cand):
                siblings.append({
                    "path": cand,
                    "version": _read_version_from_file(os.path.join(cand, "fdip_host.py")),
                })
    return nested, siblings


def check_install(root=None):
    """Inspect a PlayCED folder without moving or deleting anything (U.45)."""
    abs_root = os.path.abspath(root or BASE_DIR)
    versions = {}
    missing = []
    for name in VERSION_FILES:
        path = os.path.join(abs_root, name)
        if os.path.isfile(path):
            versions[name] = _read_version_from_file(path)
        elif name in CORE_INSTALL_FILES:
            missing.append(name)

    known_versions = {v for v in versions.values() if v}
    mismatch = len(known_versions) > 1
    primary = versions.get("fdip_host.py") or versions.get("fdip_launcher.py") or (next(iter(known_versions)) if known_versions else None)
    nested, siblings = _find_other_copies(abs_root)

    checksum_mismatches = []
    checksum_missing = []
    sums_path = os.path.join(abs_root, "SHA256SUMS.txt")
    if os.path.isfile(sums_path):
        try:
            with open(sums_path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    parts = line.split(None, 1)
                    if len(parts) != 2:
                        continue
                    want, rel = parts[0].lower(), parts[1].lstrip("*").replace("\\", "/")
                    if not re.fullmatch(r"[0-9a-f]{64}", want) or rel.startswith("/") or ".." in rel.split("/"):
                        continue
                    target = os.path.join(abs_root, *rel.split("/"))
                    if not os.path.isfile(target):
                        checksum_missing.append(rel)
                    elif _sha256_file(target) != want:
                        checksum_mismatches.append(rel)
        except OSError:
            pass

    newer_other = [
        c for c in (nested + siblings)
        if c.get("version") and primary and _version_tuple(c["version"]) > _version_tuple(primary)
    ]
    ok = (not missing) and (not mismatch) and (not nested) and (not checksum_mismatches)
    return {
        "ok": ok,
        "root": abs_root,
        "version": primary,
        "versions": versions,
        "versionMismatch": mismatch,
        "missingCoreFiles": missing,
        "nestedCopies": nested,
        "siblingCopies": siblings,
        "newerCopies": newer_other,
        "checksumMismatches": checksum_mismatches,
        "checksumMissing": checksum_missing,
    }


def format_install_check(report):
    lines = [f"PlayCED folder: {report['root']}", f"Version: {report['version'] or 'unknown'}"]
    if report["missingCoreFiles"]:
        lines.append("Missing core files: " + ", ".join(report["missingCoreFiles"]))
    if report["versionMismatch"]:
        pairs = ", ".join(f"{k}={v}" for k, v in sorted(report["versions"].items()))
        lines.append("Version mismatch: " + pairs)
    if report["nestedCopies"]:
        desc = ", ".join(f"{c['path']} (v{c['version'] or 'unknown'})" for c in report["nestedCopies"])
        lines.append("Second PlayCED inside this folder: " + desc)
        cur_v = tuple(int(p) for p in re.findall(r"\d+", report["version"] or ""))
        older = [c["path"] for c in report["nestedCopies"] if c.get("version") and tuple(int(p) for p in re.findall(r"\d+", c["version"])) < cur_v]
        if older:
            lines.append("Tip: check if you kept personal files inside " + ", ".join(older) + ", then remove the older folder to clear this notice.")
    if report["siblingCopies"]:
        desc = ", ".join(f"{os.path.basename(c['path'])} (v{c['version'] or 'unknown'})" for c in report["siblingCopies"])
        lines.append("Other PlayCED beside this folder: " + desc)
    if report["newerCopies"]:
        desc = ", ".join(f"{c['path']} (v{c['version']})" for c in report["newerCopies"])
        lines.append("Newer copy found: " + desc)
    if report["checksumMismatches"]:
        lines.append("Changed files vs SHA256SUMS.txt: " + ", ".join(report["checksumMismatches"]))
    if report["checksumMissing"]:
        lines.append("Missing files vs SHA256SUMS.txt: " + ", ".join(report["checksumMissing"]))
    if report["ok"]:
        lines.append("Status: OK (no version mismatch, missing core files, or nested copy).")
    else:
        lines.append("Status: NEEDS ATTENTION (nothing was moved or deleted).")
    return "\n".join(lines)


def _normalize_zip_path(raw_name):
    if "\x00" in raw_name or "\\" in raw_name:
        raise ValueError(f"Unsafe zip path: {raw_name!r}")
    if raw_name.startswith("/") or re.match(r"^[A-Za-z]:", raw_name):
        raise ValueError(f"Absolute path in zip rejected: {raw_name!r}")
    cleaned = posixpath.normpath(raw_name)
    if cleaned in ("", "."):
        return ""
    parts = cleaned.split("/")
    if any(p in ("..", "") for p in parts):
        raise ValueError(f"Path traversal in zip rejected: {raw_name!r}")
    return cleaned


def _is_preserved_rel(rel_posix):
    parts = rel_posix.split("/")
    first = parts[0].lower()
    if first in _PRESERVED_NAMES:
        return True
    if first in _PRESERVED_DIRS:
        return True
    return False


def _is_symlink_info(info):
    mode = (info.external_attr >> 16) & 0xFFFF
    return stat.S_ISLNK(mode)


def _read_zip_member_bounded(zf, info_or_name, max_bytes):
    """Read a zip member in chunks and abort immediately if it exceeds max_bytes."""
    buf = bytearray()
    with zf.open(info_or_name, "r") as src:
        while True:
            chunk = src.read(65536)
            if not chunk:
                break
            buf.extend(chunk)
            if len(buf) > max_bytes:
                raise ValueError(f"Zip member exceeded {max_bytes} bytes during extraction: {info_or_name!r}")
    return bytes(buf)


def inspect_update_zip(zip_path):
    """Validate an update zip and locate its PlayCED root folder (flat or wrapped)."""
    if not os.path.isfile(zip_path):
        raise ValueError(f"Update archive not found: {zip_path}")
    safe_files = []
    total_bytes = 0
    with zipfile.ZipFile(zip_path, "r") as zf:
        infos = zf.infolist()
        if len(infos) > MAX_ZIP_ENTRIES:
            raise ValueError(f"Zip has too many entries ({len(infos)} > {MAX_ZIP_ENTRIES}).")
        for info in infos:
            if _is_symlink_info(info):
                raise ValueError(f"Symlink in zip rejected: {info.filename!r}")
            norm = _normalize_zip_path(info.filename)
            if not norm or info.is_dir():
                continue
            if info.file_size > MAX_ZIP_SINGLE_BYTES:
                raise ValueError(f"File too large in zip: {info.filename!r} ({info.file_size} bytes).")
            total_bytes += info.file_size
            if total_bytes > MAX_ZIP_TOTAL_BYTES:
                raise ValueError(f"Zip unpacks to more than {MAX_ZIP_TOTAL_BYTES} bytes.")
            if info.compress_size > 0 and info.file_size > 1024 * 1024:
                if info.file_size / info.compress_size > MAX_ZIP_RATIO:
                    raise ValueError(f"Suspicious compression ratio in zip: {info.filename!r}")
            safe_files.append((info, norm))

        # Locate the shallowest directory containing both fdip_host.py and fdip_launcher.py.
        by_dir = {}
        for _info, norm in safe_files:
            parent = posixpath.dirname(norm)
            base = posixpath.basename(norm)
            by_dir.setdefault(parent, set()).add(base)
        candidates = sorted(
            (d for d, names in by_dir.items() if "fdip_host.py" in names and "fdip_launcher.py" in names),
            key=lambda d: (0 if d == "" else d.count("/") + 1, d),
        )
        if not candidates:
            raise ValueError("Zip does not contain a PlayCED folder (missing fdip_host.py and fdip_launcher.py).")
        prefix = candidates[0]
        prefix_slash = prefix + "/" if prefix else ""

        to_apply, preserved = [], []
        seen_lower = {}
        for info, norm in safe_files:
            if prefix_slash:
                if not norm.startswith(prefix_slash):
                    continue
                rel = norm[len(prefix_slash):]
            else:
                rel = norm
            if not rel:
                continue
            if _is_preserved_rel(rel):
                preserved.append(rel)
                continue
            low = rel.lower()
            if low in seen_lower:
                raise ValueError(f"Duplicate or case-colliding paths in zip: {seen_lower[low]!r} and {rel!r}")
            seen_lower[low] = rel
            to_apply.append((info, rel))

        apply_entry_map = {rel: info.filename for info, rel in to_apply}
        new_version = None
        for info, rel in to_apply:
            if rel == "fdip_host.py":
                data = _read_zip_member_bounded(zf, info, MAX_ZIP_SINGLE_BYTES).decode("utf-8", errors="replace")
                m = re.search(r'^VERSION\s*=\s*["\']([\w.+-]+)["\']', data, re.M)
                if m:
                    new_version = m.group(1)
                break

    return {
        "zipPath": os.path.abspath(zip_path),
        "zipRoot": prefix or ".",
        "newVersion": new_version,
        "applyFiles": [rel for _info, rel in to_apply],
        "applyEntryMap": apply_entry_map,
        "preservedFiles": sorted(set(preserved)),
        "totalBytes": total_bytes,
    }


def update_from_zip(root, zip_path, dry_run=False, backup_root=None):
    """Safely apply a PlayCED release zip with backup and automatic rollback on failure (U.45)."""
    abs_root = os.path.abspath(root)
    plan = inspect_update_zip(zip_path)
    old_version = _read_version_from_file(os.path.join(abs_root, "fdip_host.py")) or "unknown"
    result = {
        "ok": True,
        "dryRun": bool(dry_run),
        "root": abs_root,
        "oldVersion": old_version,
        "newVersion": plan["newVersion"],
        "zipRoot": plan["zipRoot"],
        "updatedCount": len(plan["applyFiles"]),
        "preservedFiles": plan["preservedFiles"],
        "backupDir": None,
    }
    if dry_run:
        return result

    stamp = time.strftime("%Y%m%d_%H%M%S", time.gmtime())
    safe_old = re.sub(r"[^A-Za-z0-9._-]", "_", old_version)
    backups_base = backup_root or os.path.join(abs_root, ".playced_backups")
    backup_dir = os.path.join(backups_base, f"backup_{stamp}_{safe_old}")
    suffix = 1
    while os.path.exists(backup_dir):
        suffix += 1
        backup_dir = os.path.join(backups_base, f"backup_{stamp}_{safe_old}_{suffix}")

    os.makedirs(backup_dir, exist_ok=True)
    result["backupDir"] = backup_dir

    # Compute exact archive entries matching the inspected prefix.
    prefix_slash = "" if plan["zipRoot"] == "." else plan["zipRoot"] + "/"
    entry_map = plan.get("applyEntryMap", {})
    real_root = os.path.realpath(abs_root)
    extracted_total = 0
    backed_up = []
    created = []
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            for rel in plan["applyFiles"]:
                entry_name = entry_map.get(rel, prefix_slash + rel)
                target = os.path.join(abs_root, *rel.split("/"))
                # Final safety check: target and its resolved parent must stay inside abs_root even before subdirs exist.
                parent_dir = os.path.dirname(target)
                if os.path.commonpath([real_root, os.path.realpath(parent_dir)]) != real_root:
                    raise ValueError(f"Refusing to write outside PlayCED folder: {rel}")
                if os.path.islink(target):
                    raise ValueError(f"Refusing to overwrite symlink: {rel}")
                if os.path.exists(target) and os.path.commonpath([real_root, os.path.realpath(target)]) != real_root:
                    raise ValueError(f"Refusing to write outside PlayCED folder: {rel}")

                existed = os.path.isfile(target)
                if existed:
                    bpath = os.path.join(backup_dir, *rel.split("/"))
                    os.makedirs(os.path.dirname(bpath), exist_ok=True)
                    shutil.copy2(target, bpath)
                    backed_up.append((rel, target, bpath))
                else:
                    created.append(target)

                os.makedirs(parent_dir, exist_ok=True)
                if os.path.commonpath([real_root, os.path.realpath(parent_dir)]) != real_root:
                    raise ValueError(f"Refusing to write outside PlayCED folder: {rel}")
                data = _read_zip_member_bounded(zf, entry_name, MAX_ZIP_SINGLE_BYTES)
                extracted_total += len(data)
                if extracted_total > MAX_ZIP_TOTAL_BYTES:
                    raise ValueError(f"Zip unpacks to more than {MAX_ZIP_TOTAL_BYTES} bytes.")
                fd, tmp_path = tempfile.mkstemp(dir=parent_dir, prefix=".playced_tmp_")
                try:
                    with os.fdopen(fd, "wb") as out_f:
                        out_f.write(data)
                    os.replace(tmp_path, target)
                except Exception:
                    if os.path.exists(tmp_path):
                        os.unlink(tmp_path)
                    raise
    except Exception:
        # Roll back all modified and newly created files.
        for _rel, target, bpath in reversed(backed_up):
            try:
                shutil.copy2(bpath, target)
            except OSError:
                pass
        for target in reversed(created):
            try:
                if os.path.isfile(target):
                    os.unlink(target)
            except OSError:
                pass
        raise

    result["afterCheck"] = check_install(abs_root)
    return result


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if "--check" in args:
        report = check_install(BASE_DIR)
        if "--json" in args:
            print(json.dumps(report, indent=2))
        else:
            print(format_install_check(report))
        return 0 if report["ok"] else 1
    if "--update" in args:
        idx = args.index("--update")
        if idx + 1 >= len(args):
            print("Usage: python3 fdip_launcher.py --update FILE.zip [--dry-run]", file=sys.stderr)
            return 2
        zip_path = args[idx + 1]
        dry_run = "--dry-run" in args
        try:
            res = update_from_zip(BASE_DIR, zip_path, dry_run=dry_run)
        except Exception as exc:
            print(f"Update stopped (no files changed): {exc}", file=sys.stderr)
            return 1
        if "--json" in args:
            print(json.dumps(res, indent=2))
        elif dry_run:
            print(f"Dry run: would update {res['oldVersion']} -> {res['newVersion'] or 'unknown'} ({res['updatedCount']} files from {res['zipRoot']}).")
            if res["preservedFiles"]:
                print("Preserved: " + ", ".join(res["preservedFiles"]))
        else:
            print(f"Updated {res['oldVersion']} -> {res['newVersion'] or 'unknown'} ({res['updatedCount']} files). Backup: {res['backupDir']}")
            if res["preservedFiles"]:
                print("Preserved: " + ", ".join(res["preservedFiles"]))
            print(format_install_check(res["afterCheck"]))
        return 0

    startup_check = check_install(BASE_DIR)
    if not startup_check["ok"] or startup_check["newerCopies"]:
        print("Notice: PlayCED install check found an issue or newer copy — run 'python3 fdip_launcher.py --check' (nothing was moved or deleted).", flush=True)

    show = (lambda url: None) if os.environ.get("FDIP_NO_BROWSER") else webbrowser.open
    before = running_control()
    if before and before[1] == VERSION:
        print(f"{PRODUCT_NAME} is running already at {before[0]}")
        return show(before[0] + ("/" if "--control" in args else "/go/back"))
    if before:                            # an older version is still running: this one takes its place
        ask_local(before[0] + "/api/quit", {})
        time.sleep(0.5)
    with LocalServer(("127.0.0.1", 0), LauncherHandler) as httpd:
        url = f"http://127.0.0.1:{httpd.server_address[1]}"
        print(f"{PRODUCT_NAME} Control Center v{VERSION} running at {url}", flush=True)

        def open_app():
            """Straight into the app. The Control Center only shows itself when it was asked for, or when something went wrong."""
            if "--control" in args:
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
    raise SystemExit(main())

