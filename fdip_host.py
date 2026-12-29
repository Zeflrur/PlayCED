#!/usr/bin/env python3
# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
The app: a server on this computer alone, the main screen (its page is HTML_APP below), and the smaller screens from faces/. It loads the
plugins from plugins/, so new features can be added without rewriting this program. Needs nothing but Python 3.
"""

import hashlib
import html
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import webbrowser
from urllib.parse import parse_qs, quote, urlparse

from fdip_computer import Computer
from fdip_saved import SavedError, SavedFolder

PLUGIN_DIR = PLUGIN_DIR_HOME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plugins")
KERNEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "core", "fdip_kernel.js")
KERNEL_BEGIN = "// ==== KERNEL v0.4 BEGIN ===="
KERNEL_END = "// ==== KERNEL v0.4 END ===="


def read_kernel_js(path):
    """The engine text between its two markers (the file may have a header before the first one)."""
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    start = text.index(KERNEL_BEGIN)
    return text[start:text.index(KERNEL_END, start) + len(KERNEL_END)]
# Safe mode (set by the launcher): serve the core simulator with no plugins.
VERSION = "0.9.1.6"
PRODUCT_NAME = "PlayCED"                      # short form (logo, headers)
PRODUCT_DESCRIPTOR = "An FDIP Engine"           # full form is PRODUCT_NAME + " - " + PRODUCT_DESCRIPTOR
PRODUCT_FULL = PRODUCT_NAME + " - " + PRODUCT_DESCRIPTOR
SAFE_MODE = bool(os.environ.get("FDIP_SAFE_MODE"))
OTHER_BUILD = os.path.basename(os.environ.get("FDIP_OTHER_BUILD") or "")      # its file name, when the Control Center started a build that is not the current one
# The Control Center that started this server, if one did. The home screen asks for it, because only that one can start the sandbox.
CONTROL_URL = os.environ.get("FDIP_CONTROL_URL") if re.fullmatch(r"http://127\.0\.0\.1:\d{1,5}", os.environ.get("FDIP_CONTROL_URL") or "") else None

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


COMPUTER = Computer()                         # what this computer is doing, for a card on the home screen. Contract 69
SAVED = SavedFolder()                         # what people keep, in one folder of this computer. Contract 64


def disabled_file():
    """Where the list of switched-off plugins lives: beside the install, shared by every host on this machine."""
    return os.environ.get("FDIP_DISABLED_FILE") or os.path.join(os.path.dirname(os.path.abspath(__file__)), ".fdip_disabled.json")


def clean_disabled(names):
    # version_history holds the "Enable" button, so it can never be switched off.
    keep = {n for n in (names if isinstance(names, list) else []) if isinstance(n, str)
            and re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", n) and n != "version_history"}
    return sorted(keep)


def read_disabled():
    try:
        with open(disabled_file(), "r", encoding="utf-8") as f:
            return clean_disabled(json.load(f).get("disabled", []))
    except (OSError, ValueError, AttributeError):
        return []


def write_disabled(names):
    cleaned = clean_disabled(names)
    path = disabled_file()
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"disabled": cleaned}, f)
    os.replace(tmp, path)
    return cleaned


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
/*__FDIP_LOOK__*/
  :root { --panel: var(--card); --border: var(--edge-soft); --text: var(--ink); --muted: var(--soft); --accent: var(--sky); --green: var(--leaf); --purple: var(--filler); --red: var(--keep); --amber: var(--warn); }      /* older names, for plugins that use them */
  * { box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
  body { margin: 0; background: var(--bg); color: var(--text); display: flex; height: 100vh; overflow: hidden; }
  #sidebar {
    width: 365px; background: var(--panel); border-right: 1px solid var(--border);
    padding: 12px; overflow-y: auto; display: flex; flex-direction: column; gap: 8px;
  }
  h1 { font-size: 16px; margin: 0 0 2px 0; color: var(--accent); }
  .card { background: var(--deep); border: 1px solid var(--border); border-radius: 8px; padding: 9px; }
  .card-title { font-size: 12px; font-weight: 700; text-transform: uppercase; color: var(--muted); margin-bottom: 6px; letter-spacing: 0.04em; }
  .row { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 5px; }
  .module { border-top: 1px solid var(--edge-soft); padding: 7px 0 3px; } .card-title + .module { border-top: none; padding-top: 3px; } .module .hint:empty { display: none; } .module .hint { margin-bottom: 5px; }
  .module-head { display: flex; align-items: center; gap: 8px; margin-bottom: 5px; } .module-head h4 { margin: 0 auto 0 0; font-size: 13px; } .module-head button { padding: 4px 10px; } .mini { width: 24px; height: 24px; flex: none; }
  label { font-size: 12px; color: var(--text); }
  select, input[type="text"], input[type="number"], textarea {
    background: var(--bg); color: var(--text); border: 1px solid var(--border);
    border-radius: 5px; padding: 4px 7px; font-size: 12px;
  }
  input[type="number"] { width: 84px; text-align: right; color-scheme: dark; }
  input[type="number"]::-webkit-inner-spin-button { margin-left: 10px; }
  input[type="text"], textarea { width: 100%; font-family: monospace; }
  input[type="range"] { width: 100%; accent-color: var(--accent); cursor: pointer; }
  button {
    background: var(--button); color: var(--text); border: 1px solid var(--edge);
    border-radius: 6px; padding: 6px 10px; font-size: 12px; font-weight: 600; cursor: pointer;
  }
  button:hover { background: var(--button); }
  button:disabled { opacity: 0.5; cursor: default; }
  button.primary { background: var(--accent); color: var(--bg); border: none; }
  button.primary.running { background: var(--wrong-edge); color: var(--on-wrong); }
  button.success { background: var(--green); color: var(--on-leaf); border: none; }
  button.amber { background: var(--amber); color: var(--on-warn); border: none; }
  .btn-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
  #main { flex: 1; display: flex; flex-direction: column; position: relative; overflow: hidden; }
  #topbar {
    background: var(--panel); border-bottom: 1px solid var(--border);
    padding: 8px 14px; display: flex; justify-content: space-between; align-items: center; font-size: 12px; gap: 10px;
  }
  #statusBanner { font-weight: 600; color: var(--accent); }
  #metricsBanner { font-family: monospace; font-size: 12px; color: var(--ink); }
  #pluginToolbar { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
  #completionPrompt {
    display: none; background: var(--on-leaf); border-bottom: 2px solid var(--green);
    padding: 9px 14px; align-items: center; justify-content: space-between; gap: 10px;
  }
  #completionPrompt.show { display: flex; }
  #viewportGrid {
    flex: 1; padding: 12px; display: grid; gap: 10px; overflow-y: auto;
    grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); align-content: start;
  }
  .attempt-card {
    background: var(--bg); border: 2px solid var(--border); border-radius: 8px;
    display: flex; flex-direction: column; overflow: hidden;
  }
  .attempt-card.leader { border-color: var(--green); box-shadow: 0 0 14px var(--good-edge); }
  .attempt-card.overtaken { border-color: var(--red); box-shadow: 0 0 10px var(--wrong-edge); }
  .attempt-header {
    background: var(--card); padding: 5px 9px; font-size: 12px;
    display: flex; justify-content: space-between; align-items: center;
  }
  #completionPrompt.show ~ #runBar .to-results { display: none; }   /* the green button already goes there */
  .attempt-badge { padding: 1px 6px; border-radius: 4px; font-weight: 700; font-size: 12px; }
  .badge-leader { background: var(--good); color: var(--good-ink); }
  .badge-overtaken { background: var(--wrong); color: var(--wrong-ink); }
  .badge-testing { background: var(--chosen); color: var(--sky); }
  .attempt-canvas { width: 100%; height: 240px; display: block; cursor: crosshair; }   /* height is refined by script */
  .modal-backdrop {
    display: none; position: fixed; inset: 0; background: var(--veil);
    align-items: center; justify-content: center; z-index: 50;
  }
  .modal-backdrop.open { display: flex; }
  .modal {
    background: var(--panel); border: 1px solid var(--border); border-radius: 10px;
    width: 820px; max-width: 95vw; max-height: 88vh; display: flex; flex-direction: column; padding: 16px; gap: 10px; overflow-y: auto;
  }
  .modal.wide { width: 92vw; max-width: 1500px; height: 90vh; max-height: 90vh; padding: 0; }
  .modal pre {
    background: var(--bg); border: 1px solid var(--border); border-radius: 6px;
    padding: 10px; overflow: auto; max-height: 360px; font-size: 12px; color: var(--ink); margin: 0;
  }
  .hint { font-size: 12px; color: var(--muted); }
  /* What will run, and Start: always in sight, however far the controls are scrolled. */
  #startBar { position: sticky; bottom: -12px; z-index: 5; margin: 0 -12px; padding: 8px 12px 12px; background: var(--panel); border-top: 1px solid var(--border); }
  #startBar #toggleRunBtn { width: 100%; padding: 9px 10px; font-size: 14px; }
  #main > #startBar { position: static; margin: 0; display: flex; gap: 14px; align-items: center; } #main > #startBar #toggleRunBtn { width: auto; min-width: 160px; margin-left: auto; } #main > #startBar #askedFor { margin: 0; }
  #askedFor { display: flex; gap: 10px; align-items: center; font-size: 12px; line-height: 1.45; margin: 0 0 8px; }
  #askedPicture { width: 64px; height: 64px; flex: none; border-radius: 6px; background: var(--bg); }
  [hidden] { display: none !important; }
  .unit-tag { font-size: 12px; color: var(--muted); }
  /* A phone: the picture first, the controls under it, Start at the bottom edge. */
  @media (max-width: 760px) {
    body { flex-direction: column; height: auto; min-height: 100vh; overflow: auto; padding-bottom: 104px; }
    #main { overflow: visible; order: -1; flex: none; } #viewportGrid { overflow: visible; }
    #sidebar { width: auto; border-right: none; border-top: 1px solid var(--border); overflow: visible; }
    #topbar, #runBar { flex-wrap: wrap; } #fdipSidebarToggleHandle { display: none; }
    #sidebar #startBar, #main > #startBar { position: fixed; left: 0; right: 0; bottom: 0; margin: 0; z-index: 30; display: block; padding: 8px 12px; } #startBar #askedPicture { width: 32px; height: 32px; } #main > #startBar #toggleRunBtn { width: 100%; }
    #startBar #askedFor { margin-bottom: 6px; }
    button, select, input[type="text"], input[type="number"] { min-height: 36px; }
  }
  @media (pointer: coarse) { button, select, input[type="text"], input[type="number"] { min-height: 44px; } }      /* room for a finger */
</style>
</head>
<body>

<div id="sidebar">
  <div>
    <h1>@@PRODUCT_NAME@@</h1>
    <div class="hint">How many fit, and where</div>
    <div class="hint"><a style="color:var(--sky);text-decoration:none;" id="wayHome" href="/home#open=flat" hidden>Home</a><script>if (window.parent === window && !window.opener) document.getElementById("wayHome").hidden = false;</script></div>
    <div class="hint"><a id="fdipAboutLink" href="#about" style="color:var(--sky);text-decoration:none;">About</a></div>
  </div>

  <div class="card">
    <div class="card-title">1. Goal</div>
    <div class="row">
      <label for="solveModeSelect">Goal</label>
      <select id="solveModeSelect">
        <option value="manual">Place this many units</option>
        <option value="fill" selected>Fill the container</option>
        <option value="fit">Find the smallest container</option>
      </select>
    </div>
    <div class="row">
      <label for="maxAttemptsNum" title="Each attempt starts the formula a little further on. The best one wins">Attempts</label>
      <input type="number" id="maxAttemptsNum" value="6" min="1" max="100" step="1" />
    </div>
    <div class="row">
      <label for="offsetStepNum" title="How much further each attempt starts">Offset step</label>
      <input type="number" id="offsetStepNum" value="0.18" min="0.01" max="2.0" step="0.01" />
    </div>
    <div class="row">
      <label for="viewportCountNum" title="How many attempts you see at once">Attempts on screen</label>
      <input type="number" id="viewportCountNum" value="1" min="1" max="16" step="1" />
    </div>
    <div class="row">
      <label for="execModeSelect">Work on them</label>
      <select id="execModeSelect">
        <option value="sequential">One after another</option>
        <option value="parallel">All that are on screen at once</option>
      </select>
    </div>
  </div>

  <div class="card" id="shapesCard">
    <div class="card-title">2. Shapes</div>
    <section class="module" id="borderRow" aria-labelledby="containerHead">
      <div class="module-head"><canvas class="mini" id="containerMini" aria-hidden="true"></canvas><h4 id="containerHead">Container</h4><span id="borderMakers"></span></div>
      <div class="row">
        <label for="shapeSelect">Shape</label>
        <select id="shapeSelect" aria-label="Container shape">
          <option value="circle">Circle</option>
          <option value="square">Square</option>
          <option value="hexagon">Hexagon</option>
          <option value="rectangle">Rectangle</option>
          <option value="custom">Drawn border</option>
        </select>
      </div>
      <div id="borderSays" class="hint"></div>
      <div class="row">
        <label><input type="checkbox" id="enforceBoundaryCheck" checked /> Keep inside the container</label>
      </div>
    </section>
    <section class="module" id="unitDrawRow" aria-labelledby="unitHead">
      <div class="module-head"><canvas class="mini" id="unitMini" aria-hidden="true"></canvas><h4 id="unitHead">Unit</h4><button type="button" id="unitDrawBtn">Draw your own</button></div>
      <div class="row" id="anotherRow" hidden><button type="button" id="anotherBtn" title="Goes on with this unit and this container where different things share one box">+ Another kind of unit</button></div>
      <div class="row">
        <label for="unitShapeSelect">Shape</label>
        <select id="unitShapeSelect" aria-label="Unit shape">
          <option value="circle">Circle</option>
          <option value="square">Square</option>
          <option value="rectangle">Rectangle</option>
          <option value="hexagon">Hexagon</option>
          <option value="triangle">Triangle</option>
          <option value="pentagon">Pentagon</option>
          <option value="octagon">Octagon</option>
          <option value="capsule">Capsule (round ends)</option>
          <option value="custom">Drawn shape</option>
        </select>
      </div>
      <div id="unitDrawSays" class="hint"></div>
      <div id="turnRows" hidden>
        <div class="row"><label for="turnSelect">How units stand</label>
          <select id="turnSelect"><option value="free">Turned as it fits best</option><option value="same">All the same way</option><option value="outward">Away from the middle</option></select></div>
        <div class="row" id="turnByRow"><label for="turnByNum">Turned by (degrees)</label><input type="number" id="turnByNum" value="0" step="any" /></div>
      </div>
    </section>
    <section class="module" id="zonesRow" aria-labelledby="zonesHead">
      <div class="module-head"><canvas class="mini" id="zonesMini" aria-hidden="true"></canvas><h4 id="zonesHead" title="Bolt holes, knots, damage: units stay out of them">Areas to keep free</h4><button type="button" id="zonesBtn"></button></div>
      <div id="zonesSay" class="hint"></div>
    </section>
  </div>

  <div class="card">
    <div class="card-title">3. Size and units</div>
    <div class="row">
      <label for="unitSelect">Sizes in</label>
      <select id="unitSelect" title="Real sizes let you design in millimetres, centimetres or inches. Changing the unit never changes the layout, only how sizes are shown">
        <option value="none" selected>Plain numbers</option>
        <option value="mm">Millimetres (mm)</option>
        <option value="cm">Centimetres (cm)</option>
        <option value="in">Inches (in)</option>
      </select>
    </div>
    <div id="sheetRows" hidden>
      <div class="row"><label for="widthNum">Container width</label><span><input type="number" id="widthNum" value="320" min="0" step="any" /> <span class="unit-tag"></span></span></div>
      <div class="row"><label for="heightNum">Container height</label><span><input type="number" id="heightNum" value="200" min="0" step="any" /> <span class="unit-tag"></span></span></div>
    </div>
    <div class="row" id="outerRRow">
      <label for="outerRNum">Container radius (R)</label>
      <span><input type="number" id="outerRNum" value="160" step="1" /> <span class="unit-tag"></span></span>
    </div>
    <input type="range" id="outerRSlider" aria-label="Container radius" min="40" max="400" step="1" value="160" />
    <div id="unitSizeRows" hidden>
      <div class="row"><label for="unitWidthNum">Unit width</label><span><input type="number" id="unitWidthNum" value="40" min="0" step="any" /> <span class="unit-tag"></span></span></div>
      <div class="row"><label for="unitHeightNum">Unit height</label><span><input type="number" id="unitHeightNum" value="24" min="0" step="any" /> <span class="unit-tag"></span></span></div>
    </div>
    <div class="row" id="innerRRow">
      <label for="innerRNum" id="innerRLabel">Unit radius (r0)</label>
      <span><input type="number" id="innerRNum" value="16" step="0.5" /> <span class="unit-tag"></span></span>
    </div>
    <input type="range" id="innerRSlider" aria-label="Unit size" min="3" max="80" step="0.5" value="16" />
    <div class="row" id="unitRoundRow" hidden><label for="unitRoundNum">Corners rounded by</label><span><input type="number" id="unitRoundNum" value="0" min="0" step="any" /> <span class="unit-tag"></span></span></div>
    <div class="row">
      <label for="marginNum" title="Room to keep free between the units and the edge of the container">Edge margin</label>
      <span><input type="number" id="marginNum" value="0" min="0" step="any" /> <span class="unit-tag"></span></span>
    </div>
    <div id="sizeHint" class="hint"></div>

    <div class="row" style="margin-top:5px;">
      <label for="targetNNum">Units (N)</label>
      <input type="number" id="targetNNum" value="55" step="1" />
    </div>
    <div id="modeHint" class="hint"></div>
    <input type="range" id="targetNSlider" aria-label="Units" min="1" max="300" step="1" value="55" />
  </div>

  <div class="card">
    <div class="card-title">4. Placement</div>
    <div class="row">
      <label><input type="checkbox" id="strictOverlap" checked /> Just touching</label>
      <div>
        <select id="overlapMode" aria-label="Overlap or gap" title="Overlap (+) or gap (-) between two units" disabled>
          <option value="ratio">Part of the unit radius</option>
          <option value="units">Fixed length</option>
        </select>
        <input type="number" id="overlapNum" aria-label="Overlap (+) or gap (-)" value="0" step="0.05" disabled style="width:58px;" />
      </div>
    </div>
    <input type="range" id="overlapSlider" aria-label="Overlap (+) or gap (-), slider" min="-1" max="1" step="0.05" value="0" disabled />

    <div class="row" style="margin-top:6px;">
      <label for="placementMode">Placement</label>
      <select id="placementMode">
        <option value="tangent">Snap to touch</option>
        <option value="raw">Exactly where the formula says</option>
        <option value="rows">In rows, without a formula</option>
      </select>
    </div>
    <div id="rowsHint" class="hint" hidden>Units stand in staggered or straight rows, whichever holds more. Each attempt tries other places for the rows.</div>
    <div id="formulaRows">
    <div class="row">
      <label for="formulaPreset">Formula</label>
      <select id="formulaPreset">
      </select>
    </div>
    <label for="rExprInput">Distance from the middle, r(n)</label>
    <input type="text" id="rExprInput" value="r_step * sqrt(n + offset)" style="margin-bottom:4px;" />
    <label for="thetaExprInput">Angle, theta(n)</label>
    <input type="text" id="thetaExprInput" value="n * tau / (phi ** 2) + offset * tau" />
    <div class="row" id="rowsTooRow" style="margin-top:6px;"><label title="Some attempts place the units in rows instead of by the formula, and up to 61 circles in a round container as close together as they get. Whatever is best wins"><input type="checkbox" id="rowsTooCheck" checked /> Try rows as well</label></div>
    </div>
  </div>

  <div class="card">
    <div class="card-title">5. Speed and options</div>
    <div class="row">
      <label for="hardwarePreset" title="How much work is done between two pictures, and how many steps an attempt may take">This computer</label>
      <select id="hardwarePreset">
        <option value="mobile">Phone or slow computer</option>
        <option value="laptop" selected>Laptop or Steam Deck</option>
        <option value="workstation">Fast computer</option>
      </select>
    </div>
    <div class="row"><label><input type="checkbox" id="topSeedCheck" checked /> First unit at the top</label></div>
    <div class="row"><label><input type="checkbox" id="stepDownCheck" /> Fill the gaps with small units</label></div>
    <div class="row"><label title="The gaps are always filled again after the last force. This also fills them after each one, which takes longer and only matters with two or more forces."><input type="checkbox" id="fillEachCheck" /> Fill the gaps after every force</label></div>
    <div class="row"><label title="A gap you ask for counts for 15% beside a small filler. Tick this to give small fillers the whole gap, as a cut file needs"><input type="checkbox" id="fullGapCheck" /> Small units keep the whole gap</label></div>
  </div>

  <div id="startBar">
    <div id="askedFor">
      <canvas id="askedPicture" role="img" aria-label="The container and one unit, at the same scale"></canvas>
      <div id="askedWords"></div>
    </div>
    <button id="toggleRunBtn" class="primary">Start Sweep</button>
  </div>
  <div class="btn-grid">
    <button type="button" id="sweepSetBtn" title="Run many sweeps, changing one or two things, and compare them all">Sweep set</button>
    <button id="openLogBtn" title="Every sweep you did. See one again, bring its settings back, or compare two">Run history</button>
    <button type="button" id="openRunBtn">Open run</button>
    <button type="button" id="usualBtn" title="Give every setting its usual value. You can undo it">Usual settings</button>
    <button type="button" id="examplesBtn" title="Real questions with all their settings, ready to run" hidden>Examples</button>
    <input type="file" id="openRunFile" accept=".json,.zip" hidden aria-label="Saved run file" />
  </div>
</div>

<div id="main">
  <div id="topbar">
    <div>
      <div id="statusBanner">Ready.</div>
      <div id="metricsBanner"></div>
      <button type="button" id="techNoteBar" title="Open the technical notes" style="display:none; margin-top:4px; padding:2px 8px; font-size:11px; text-align:left; background:transparent; color:var(--warn); border:1px solid var(--warn-edge);"></button>
    </div>
    <div id="pluginToolbar">
      <button id="openUpdaterBtn" class="amber" data-group="system" title="Install a plugin, or load the ones in the plugins folder">Software Updater / Plugins (<span id="pluginCount">0</span>)</button>
    </div>
  </div>

  <div id="askBar" role="alert" style="display:none; gap:10px; align-items:center; flex-wrap:wrap; padding:10px 14px; background:var(--warn-ground); border-bottom:1px solid var(--warn); font-size:13px;">
    <span id="askText" style="flex:1 1 300px;"></span>
    <span id="askActions" style="display:flex; gap:8px; flex-wrap:wrap;"></span>
  </div>

  <div id="completionPrompt">
    <div>
      <strong id="promptHeadline" style="color:var(--good-ink);">Done.</strong>
      <span id="promptSummaryText" style="font-size:12px; margin-left:8px;"></span>
    </div>
    <div id="promptActions" style="display:flex; gap:8px;">
      <button id="dismissPromptBtn">Dismiss</button>
    </div>
  </div>

  <div id="runBar" style="display:none; gap:12px; align-items:center; justify-content:flex-end; padding:8px 12px 0;">
      <div data-place="main.summary" role="status" aria-label="The result" style="flex:1 1 320px;"></div>
      <span id="staleNote" style="font-size:13px;"></span>
      <button type="button" id="pauseBtn" hidden>Pause</button>
      <button type="button" id="showLastBtn" hidden>Show last run</button>
      <button type="button" id="firstExampleBtn" hidden>See examples</button>
      <button type="button" id="rerunCheckBtn" hidden>Rerun to check</button>
      <button type="button" id="useSettingsBtn" title="Put this run's settings in the sidebar" hidden>Use its settings</button>
      <button type="button" id="saveRunBtn">Save run</button>
      <button type="button" id="compareRunBtn">Compare</button>
      <button type="button" id="clearResultsBtn">Clear sweep results</button>
    </div>
    <div id="exampleBar" style="display:none; gap:8px 10px; align-items:center; flex-wrap:wrap; margin:8px 12px 0; padding:8px 12px; border:1px solid var(--info-edge); border-radius:8px; background:var(--info); font-size:13px;">
      <span id="exampleSays" style="flex:1 1 260px;"></span>
      <button type="button" id="exampleAbout">What to look at</button>
      <button type="button" id="exampleBack">Back to my settings</button>
      <button type="button" id="exampleKeep" title="Go on from here with the settings of the example">Keep these</button>
    </div>
    <div id="tookBar" role="status" hidden style="display:flex; gap:8px 10px; align-items:center; flex-wrap:wrap; margin:8px 12px 0; padding:8px 12px; border:1px solid var(--info-edge); border-radius:8px; background:var(--info); font-size:13px;">
      <span id="tookSays" style="flex:1 1 260px;"></span>
      <button type="button" id="tookUndo" title="Put the settings back that were there before">Undo</button>
    </div>
    <div id="viewportGrid"></div>
</div>

<!-- Run history (the ledger of earlier versions) -->
<div id="logModal" class="modal-backdrop">
  <div class="modal">
    <div class="row">
      <h2 style="margin:0; font-size:15px; color:var(--accent);">Run history</h2>
      <div>
        <button type="button" id="historyCompare" style="margin-right:6px;" title="Tick two runs first" disabled>Compare</button>
        <button type="button" id="clearLogBtn" style="margin-right:6px;" title="Takes away every run without a star. You can bring them back">Clear</button>
        <button id="closeLogBtn">Close</button>
      </div>
    </div>
    <div data-place="ledger.summary"></div>
    <div id="historySay" role="status" class="hint"></div>
    <div id="historyList"></div>
    <div class="row" style="margin-top:10px; font-size:12px;"><label title="Your runs stay on this computer, in this browser"><input type="checkbox" id="historyKeep" checked /> Keep my runs in this browser</label><span id="historySize" style="color:var(--soft);"></span></div>
    <div class="row" style="margin-top:10px;">
      <strong style="font-size:13px;">Technical notes (<span id="techNoteCount">0</span>)</strong>
      <span><label style="font-size:12px;"><input type="checkbox" id="expertNotesToggle" /> Expert mode: also show these on the main screen</label>
      <button type="button" id="clearNotesBtn" style="margin-left:8px; padding:3px 9px; font-size:12px;" hidden>Clear notes</button></span>
    </div>
    <pre id="techNoteList" style="max-height:180px; overflow:auto; white-space:pre-wrap;">Nothing to report.</pre>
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
      <label>Plugin Module Name (for example <code>my_feature</code>)</label>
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

<div id="setModal" class="modal-backdrop">
  <div class="modal" style="width:900px;">
    <div class="row">
      <h2 style="margin:0; font-size:15px; color:var(--accent);">Sweep set</h2>
      <button type="button" id="setClose">Close</button>
    </div>
    <div id="setPlanner" style="font-size:13px;">
      <p style="margin:4px 0 12px;">Runs many sweeps, changing one or two things each time. Everything else stays as it is in the sidebar now.</p>
      <div style="display:grid; grid-template-columns:minmax(0,1fr); gap:12px;">
        <div><label>Change <select id="setPick1" style="max-width:100%;"></select></label><div id="setAxis1" style="margin-top:6px;"></div></div>
        <div><label>and also <select id="setPick2" style="max-width:100%;"></select></label><div id="setAxis2" style="margin-top:6px;"></div></div>
        <label>Attempts per run <input type="number" id="setAttempts" min="1" step="1" style="width:84px;" /></label>
      </div>
      <div class="row" style="margin-top:14px;"><strong id="setCount"></strong><span><button type="button" id="setBack" hidden>Back to the last set</button> <button type="button" id="setStart" class="success">Start the set</button></span></div>
    </div>
    <div id="setResults" style="font-size:13px;" hidden>
      <progress id="setBar" style="width:100%;" aria-label="Runs done"></progress>
      <div id="setProgress" role="status"></div>
      <div class="row" style="justify-content:flex-start; gap:8px; flex-wrap:wrap; margin:8px 0;">
        <button type="button" id="setPlay" class="success">Pause</button>
        <button type="button" id="setSave">Save set</button>
        <button type="button" id="setNew">New set</button>
      </div>
      <div id="setSummary" style="font-size:14px; margin:4px 0;"></div>
      <label>Show <select id="setMeasure"><option value="eff">Efficiency</option><option value="full">Full-size units</option><option value="fillers">Small fillers</option><option value="size">Container size</option></select></label>
      <svg id="setChart" role="img" aria-label="The set's results; the table below holds the same numbers" style="width:100%; height:220px; margin-top:6px; background:var(--bg); border-radius:6px;"></svg>
      <div id="setLegend" style="display:flex; gap:4px 14px; flex-wrap:wrap; font-size:12px; margin-top:4px;"></div>
      <div class="row" style="justify-content:flex-start; margin:10px 0 4px;"><button type="button" id="setCompare" disabled>Tick two runs to compare them</button></div>
      <div id="setTable" style="overflow-x:auto;"></div>
    </div>
    <div id="setStatus" class="hint" role="status" style="font-size:12px;"></div>
  </div>
</div>

<div id="compareModal" class="modal-backdrop">
  <div class="modal">
    <div class="row">
      <h2 style="margin:0; font-size:15px; color:var(--accent);">Compare runs</h2>
      <button type="button" id="compareClose">Close</button>
    </div>
    <div class="row" id="compareWith" style="justify-content:flex-start; gap:8px; flex-wrap:wrap;">
      <span style="font-size:13px;">Compare the run on screen with</span>
      <button type="button" id="comparePrev">the run before it</button>
      <button type="button" id="compareFile">a saved run</button>
      <input type="file" id="compareFileInput" accept=".json,.zip" hidden aria-label="Saved run to compare" />
    </div>
    <div id="compareStatus" class="hint" role="status"></div>
    <div id="compareBody" style="font-size:13px;"></div>
  </div>
</div>

<div id="saveRunModal" class="modal-backdrop">
  <div class="modal" style="max-width:520px;">
    <div class="row">
      <h2 style="margin:0; font-size:15px; color:var(--accent);">Save this run</h2>
      <button type="button" id="saveRunClose">Close</button>
    </div>
    <div data-place="save.summary" style="margin-top:8px;"></div>
    <div id="saveRunChoices" style="font-size:13px; line-height:1.5;">
      <label style="display:block; margin-top:10px;"><input type="radio" name="saveRunWhich" value="all" checked /> <strong>Every attempt</strong> <span id="saveRunSizeAll"></span><br />All of them can be replayed.</label>
      <label style="display:block; margin-top:8px;"><input type="radio" name="saveRunWhich" value="winner" /> <strong>Winner only</strong> <span id="saveRunSizeWinner"></span><br />The winner can be replayed. The others keep only their results.</label>
    </div>
    <div id="saveRunHow" style="font-size:13px; margin-top:12px;"></div>
    <label id="saveRunPlainRow" style="display:block; font-size:13px; margin-top:8px;"><input type="checkbox" id="saveRunPlain" /> <span id="saveRunPlainText"></span></label>
    <div class="row" style="margin-top:14px;"><span id="saveRunStatus" class="hint" role="status"></span><button type="button" id="saveRunGo" class="success">Save</button></div>
  </div>
</div>

<script>
const TAU = 2 * Math.PI;
const PHI = (1 + Math.sqrt(5)) / 2;

const PRESETS = {}, presetNames = {};      // id -> [r(n), theta(n)] and id -> name: the engine's FORMULAS, then those of plugins

const HARDWARE = {
  mobile: { batchSize: 6, delayMs: 22, maxSteps: 1200 },
  laptop: { batchSize: 18, delayMs: 10, maxSteps: 3500 },
  workstation: { batchSize: 60, delayMs: 2, maxSteps: 12000 }
};

let customPolygon = [];
let unitDrawing = [];                         // corners of a unit of your own shape, around its middle
let keptFree = [];                            // areas that units stay out of, as the setting "zones" holds them
let sessions = [];
let checkpoints = [];
let running = false;
let timerId = null;
let leaderSessionId = null;
let nextAttemptIdx = 1;
let totalAttempts = 6;

// --- Public Plugin Extensibility API (window.FDIP) ---
const pluginHooks = { onSweepComplete: [], onRunComplete: [] };
// --- Settings (contract 20). Everything a run depends on is one plain object, and the engine's table says what may be in it.
// The controls on screen only show and change it. A setting whose control is not on the page keeps its last value.
const byId = id => document.getElementById(id);
const CONTROLS = { solveMode: "solveModeSelect", targetN: "targetNNum", r0: "innerRNum", R: "outerRNum", width: "widthNum", height: "heightNum", margin: "marginNum", length: "unitSelect", shape: "shapeSelect", bounded: "enforceBoundaryCheck", unit: "unitShapeSelect", unitWidth: "unitWidthNum", unitHeight: "unitHeightNum", unitRound: "unitRoundNum", turn: "turnSelect", turnBy: "turnByNum", "overlap.mode": "overlapMode", "overlap.value": "overlapNum",
  mode: "placementMode", rExpr: "rExprInput", tExpr: "thetaExprInput", rowsToo: "rowsTooCheck", topSeedCheck: "topSeedCheck", stepDown: "stepDownCheck", fillEach: "fillEachCheck", fullGap: "fullGapCheck", attempts: "maxAttemptsNum", jitter: "offsetStepNum", maxSteps: "hardwarePreset" };
let lastSettings = null;
// The engine's numbers are millimetres when real sizes are on. The controls show them in the person's own unit; a control keeps
// the exact number behind what it shows, so looking at a size in inches never rounds it.
const UNIT_KEY = "playced_unit_v1";
let unitShown = null;                        // "mm", "cm", "in", or null for plain numbers
const unitPref = () => unitShown || (() => { try { return localStorage.getItem(UNIT_KEY) || undefined; } catch (e) { return undefined; } })();
const perUnit = () => unitShown ? window.FDIP.kernel.LENGTH_UNITS[unitShown].per : 1;
const isLengthControl = d => !!d.length || d.key === "overlap.value" && !!byId("overlapMode") && byId("overlapMode").value === "units";
function showNumber(e, v, isLength) {
  e.value = isLength && perUnit() !== 1 ? String(+(v / perUnit()).toFixed(window.FDIP.kernel.LENGTH_UNITS[unitShown].digits)) : String(v);
  e._exact = isLength ? { shown: e.value, value: v } : null;
}
const sizeSays = (v, s) => window.FDIP.kernel.lengthText(v, (s || shown()).length, unitPref());      // a length of these settings, in words
function setUnit(unit, keep) {
  const K = window.FDIP.kernel, now = rawSettings(), lengths = K.SETTINGS.filter(d => d.kind === "number" && byId(CONTROLS[d.key]) && isLengthControl(d)).map(d => [d, K.getSetting(now, d.key)]);
  unitShown = Object.prototype.hasOwnProperty.call(K.LENGTH_UNITS, unit) ? unit : null;
  if (keep) try { localStorage.setItem(UNIT_KEY, unitShown || "none"); } catch (e) {}
  if (byId("unitSelect")) byId("unitSelect").value = unitShown || "none";
  lengths.forEach(([d, v]) => { const e = byId(CONTROLS[d.key]); if (typeof v === "number") showNumber(e, v, true); else e._exact = null; });
  // The sliders cover the same sizes as before, in steps that suit the unit.
  const fine = { mm: [1, 0.5], cm: [0.1, 0.05], in: [0.05, 0.02] }[unitShown || "mm"];
  [["outerRSlider", "outerRNum", 40, 400, fine[0]], ["innerRSlider", "innerRNum", 3, 80, fine[1]]].forEach(([id, num, low, high, step]) => {
    const s = byId(id), e = byId(num); if (!s || !e) return;
    const v = parseFloat(e.value), at = x => +(Math.max(1, Math.round(x / step)) * step).toFixed(4), lo = low / perUnit(), hi = high / perUnit();      // whole steps, so a slider gives round numbers
    s.step = step; s.min = at(v > 0 ? Math.min(lo, v * 0.5) : lo); s.max = at(v > 0 ? Math.max(hi, v * 1.5) : hi); s.value = v > 0 ? v : hi / 2; e.step = unitShown && unitShown !== "mm" ? "any" : step;
  });
  document.querySelectorAll(".unit-tag").forEach(t => { t.textContent = unitShown ? K.LENGTH_UNITS[unitShown].label : ""; });
  syncOverlapLimits(); sizeHint(); refreshRunBar();
}
const boxed = s => s.bounded || s.solveMode !== "manual";       // is there a container?
// --- The small picture beside Start: the container and one unit at the same scale, and the question in words.
let askedSoon = 0;
function refreshAsked() { if (!askedSoon) askedSoon = requestAnimationFrame(() => { askedSoon = 0; drawAsked(); }); }
function drawAsked() {
  const cvs = byId("askedPicture"), words = byId("askedWords"); if (!cvs || !words) return;
  const K = window.FDIP.kernel, s = readSettings(), missing = boxed(s) && s.shape === "custom" && s.polygon.length < 3;
  const c = !boxed(s) || missing ? null : K.containerOf(Object.assign({}, s, { bounded: true })), v = c && c.params.vertices, unit = K.unitOf(s), geo = unit ? "flat_shapes" : "default_circle_geometry", g = K.getGeometry(geo), at = Object.assign({ id: 0, coords: [0, 0], orientation: null }, unit || { shape: "disk", params: { r: s.r0 } });
  if (unit && s.turnBy && s.turn !== "free") at.orientation = [s.turnBy * Math.PI / 180];
  let spot = null;                             // the middle, or else the place nearest to it where one unit fits
  if (!c || g.isContained(at, c)) spot = [0, 0];
  else for (let i = 0, b = g.containers[c.kind].bounds(c); i < 1600; i++) { const q = [0, 1].map(k => b.min[k] + (b.max[k] - b.min[k]) * ((k ? Math.floor(i / 40) : i % 40) + 0.5) / 40); at.coords = q; if ((!spot || Math.hypot(...q) < Math.hypot(...spot)) && g.isContained(at, c)) spot = q; }
  const R = v ? v.reduce((m, p) => Math.max(m, Math.hypot(p[0], p[1])), 0) : c ? s.R : 3 * s.r0;
  PLAYCED_DRAW.layout(cvs, { units: [Object.assign(K.flatUnit(Object.assign({}, at, { coords: spot || [0, 0] }), geo) || { x: 0, y: 0, r: s.r0 }, { gen: 0 })], outline: { R: c ? s.R : 3 * s.r0, vertices: v, zones: c ? s.zones : [], bounded: !!c, extent: R } }, { extent: Math.max(R, spot ? 0 : s.r0), fill: 0.45, showOutline: !!c, unitStrokePx: 1, minRadiusPx: 1, palette: spot ? null : { gen0Fill: C("keep", 0.45), gen0Stroke: C("keep") } });
  // And each shape alone, beside its name.
  const alone = K.flatUnit(Object.assign({}, at, { coords: [0, 0] }), geo) || { x: 0, y: 0, r: s.r0 }, small = (id, units, outline, extent) => { if (byId(id)) PLAYCED_DRAW.layout(byId(id), { units, outline: Object.assign({ zones: [], extent }, outline) }, { extent, fill: 0.46, showOutline: outline.bounded, unitStrokePx: 1.5, minRadiusPx: 1 }); };
  small("containerMini", [], { R: s.R, vertices: v, bounded: !!c }, R); small("zonesMini", [], { R: s.R, vertices: v, zones: c ? s.zones : [], bounded: !!c }, R); small("unitMini", [Object.assign(alone, { gen: 0 })], { R: s.r0, vertices: null, bounded: false }, alone.r);
  words.textContent = missing ? "Draw your border first." : (s.solveMode === "fill" ? "As many as fit: " + K.describeSettings(s, [], unitPref()) : K.describeSettings(s, [], unitPref()).replace(/^./, t => t.toUpperCase())) + "." + (spot || s.solveMode === "fit" ? "" : " Not even one unit fits.");
  words.style.color = missing || !spot && s.solveMode !== "fit" ? C("mark") : "";
}
// Makers measure across, not from the middle, so real sizes are also said that way.
function sizeHint() {
  const sheet = !!byId("shapeSelect") && byId("shapeSelect").value === "rectangle", box = byId("sizeHint");
  if (byId("sheetRows")) byId("sheetRows").hidden = !sheet;
  const kind = (byId("unitShapeSelect") || {}).value || "circle", sized = ["rectangle", "capsule", "custom"].includes(kind), hide = (id, off) => { if (byId(id)) byId(id).hidden = off; };
  hide("unitSizeRows", !["rectangle", "capsule"].includes(kind)); hide("innerRRow", sized); hide("innerRSlider", sized); hide("unitRoundRow", !["square", "rectangle"].includes(kind)); hide("turnRows", kind === "circle"); hide("turnByRow", (byId("turnSelect") || {}).value === "free");
  if (byId("innerRLabel")) byId("innerRLabel").textContent = window.FDIP.kernel.settingLabel({ key: "r0", label: "Unit radius" }, { unit: kind }) + " (r0)";
  const rows = !!byId("placementMode") && byId("placementMode").value === "rows"; if (byId("rowsHint")) { byId("rowsHint").hidden = !rows; byId("formulaRows").hidden = rows; }
  // What the goal has no use for is out of the way. The engine's table says what that is.
  const K_ = window.FDIP.kernel, now_ = rawSettings();
  ["targetN", "attempts", "jitter", "bounded", "rowsToo", "fillEach", "fullGap"].forEach(key => { const e = byId(CONTROLS[key]), row = e && e.closest(".row"); if (row) row.hidden = !K_.settingMatters(K_.SETTINGS.find(d => d.key === key), now_); });
  if (byId("targetNSlider")) byId("targetNSlider").hidden = !!byId("targetNNum") && byId("targetNNum").closest(".row").hidden;
  const K = window.FDIP.kernel, s = readSettings(), drawn = s.shape === "custom" ? K.shapeVertices("custom", s.R, s.polygon) : null, wide = drawn && PLAYCED_BOARD.boxOf(drawn).size;
  ["outerRRow", "outerRSlider"].forEach(id => { if (byId(id)) byId(id).hidden = sheet || !!drawn; });      // these two bring their own size
  if (byId("borderSays")) { byId("borderSays").textContent = drawn ? sizeSays(wide[0], s) + " by " + sizeSays(wide[1], s) + ", " + drawn.length + " corners" : s.shape === "custom" ? "Nothing drawn yet." : ""; drawBorderMakers(s.shape === "custom", !!drawn); }
  if (byId("zonesRow")) { const m = Array.from(borderMakers.values()).find(x => x.zones); byId("zonesRow").hidden = !m && !s.zones.length || !boxed(s); byId("zonesSay").textContent = s.zones.length ? K.zonesText(s.zones) : "Nothing is kept free."; byId("zonesBtn").textContent = !m ? "Clear them" : s.zones.length ? "Change them" : "Add some"; }
  if (byId("unitDrawSays")) { const own = kind === "custom", m = unitMaker(), has = s.unitCorners.length > 2, size = has && PLAYCED_BOARD.boxOf(s.unitCorners).size; byId("unitDrawSays").textContent = own && has ? sizeSays(size[0], s) + " by " + sizeSays(size[1], s) + ", " + s.unitCorners.length + " corners" : own ? "Nothing drawn yet." : ""; byId("unitDrawBtn").hidden = !m; byId("unitDrawBtn").textContent = own && has ? "Change it" : "Draw your own"; byId("unitDrawBtn").className = own && !has ? "primary" : ""; }
  refreshAsked();
  if (!box) return;
  const across = v => K.lengthText(v, s.length, unitPref()), v = s.bounded || s.solveMode !== "manual" ? K.shapeVertices(s.shape, s.R, s.polygon, s) : null;
  const span = v && [0, 1].map(i => Math.max(...v.map(p => p[i])) - Math.min(...v.map(p => p[i])));
  const box_ = s.shape === "custom" && !v ? "" : span ? span.map(across).join(" by ") : s.bounded || s.solveMode !== "manual" ? across(2 * s.R) + " across" : "";
  const unit = K.unitOf(s), what = s.unit === "custom" && !unit ? "Your shape is not drawn yet" : unit ? K.unitWords(unit, s.length, unitPref()).replace(/^./, t => t.toUpperCase()) : "Units are " + across(2 * s.r0) + " across";
  box.textContent = s.length === "mm" || unit || s.unit === "custom" ? what + (box_ ? "; the container is " + box_ + (s.solveMode === "fit" ? " to start with" : "") : "") + "." + (/\d/.test(s.rExpr) && !K.FORMULAS.some(f => f.r === s.rExpr) && unitPref() !== "mm" ? " Numbers inside your own formula count in millimetres." : "") : "";      // with other shapes the words also say what the number above makes
}
function fromControl(d) {                    // undefined when its control is not here, null when it holds nothing usable
  const e = byId(CONTROLS[d.key]);
  if (!e) return undefined;
  if (d.key === "maxSteps") return HARDWARE[e.value].maxSteps;
  if (d.key === "length") return unitShown ? "mm" : "none";
  if (d.key === "overlap.mode" && byId("strictOverlap").checked) return "none";
  if (d.kind === "switch") return e.checked;
  if (d.kind !== "number" && d.kind !== "whole") return e.value;
  const v = parseFloat(e.value), length = isLengthControl(d);
  if (length && e._exact && e._exact.shown === e.value) return e._exact.value;
  return isFinite(v) ? length && perUnit() !== 1 ? +(v * perUnit()).toFixed(9) : v : null;
}
function rawSettings() {                     // as they are now, holes included, so that a missing one can be asked for
  const K = window.FDIP.kernel;
  lastSettings = lastSettings || K.cleanSettings({});
  K.SETTINGS.forEach(d => { const v = d.key === "polygon" ? customPolygon.map(p => p.slice()) : d.key === "unitCorners" ? unitDrawing.map(p => p.slice()) : d.key === "zones" ? JSON.parse(JSON.stringify(keptFree)) : CONTROLS[d.key] ? fromControl(d) : undefined; if (v !== undefined) K.putSetting(lastSettings, d.key, v); });
  if (K.getEngine() === "v1") { lastSettings.solveMode = "manual"; if (lastSettings.mode === "rows") lastSettings.mode = "tangent"; lastSettings.unit = "circle"; }       // the backup engine knows no other
  return lastSettings;
}
const readSettings = () => window.FDIP.kernel.cleanSettings(rawSettings());
function settingFor(key, value) {            // the value in its exact form, or an error in plain words
  const K = window.FDIP.kernel, d = K.SETTINGS.find(x => x.key === key), good = d && K.settingValue(d, value);
  if (!d) throw new Error("There is no setting called " + key);
  if (!good.ok) throw new Error(d.label + " cannot be " + JSON.stringify(value));
  if (key === "maxSteps" && byId("hardwarePreset") && !Object.values(HARDWARE).some(h => h.maxSteps === good.value)) throw new Error(d.label + " can be " + Object.values(HARDWARE).map(h => h.maxSteps).join(", ") + " here");
  return { d, good };
}
function setSetting(key, value) {
  const K = window.FDIP.kernel, { d, good } = settingFor(key, value);
  K.putSetting(rawSettings(), key, good.value);
  if (key === "polygon") { customPolygon = good.value; sizeHint(); renderAllViewports(); return; }
  if (key === "unitCorners") { unitDrawing = good.value; sizeHint(); renderAllViewports(); return; }
  if (key === "zones") { keptFree = good.value; sizeHint(); renderAllViewports(); return; }
  if (key === "length") { if ((value === "mm") !== !!unitShown) { const was = unitPref(); setUnit(value === "mm" ? (was && was !== "none" ? was : "mm") : null); } return; }
  let e = byId(CONTROLS[key]);
  if (!e) return refreshRunBar();
  if (key === "maxSteps") { const p = Object.keys(HARDWARE).find(k => HARDWARE[k].maxSteps === value); if (p) e.value = p; }
  else if (key === "overlap.mode") { const strict = byId("strictOverlap"); strict.checked = value === "none"; strict.dispatchEvent(new Event("change", { bubbles: true })); if (value === "none") return; e.value = value; }
  else if (d.kind === "switch") e.checked = value; else if (d.kind === "number") showNumber(e, good.value, isLengthControl(d)); else e.value = String(value);
  e.dispatchEvent(new Event("input", { bubbles: true })); e.dispatchEvent(new Event("change", { bubbles: true }));
}
// The run on screen keeps the settings it was started with, so changing a control never redraws or alters it.
let paused = false;                          // the running sweep waits for "Continue"
let runRecord = null;                        // { settings, asked, opened?, usable? }
const shown = () => runRecord ? runRecord.settings : readSettings();
const settingsNow = () => window.FDIP.kernel.canonicalJson(rawSettings());
function refreshRunBar() {
  const opened = runRecord && runRecord.opened, last = !runRecord && !running && lastKept(), first = !runRecord && !running && !last && !!exampleWindow && !byId("examplesBtn").hidden;
  document.getElementById("runBar").style.display = runRecord || last || first ? "flex" : "none"; document.getElementById("firstExampleBtn").hidden = !first;
  document.getElementById("pauseBtn").hidden = !running || !!fitHandle; document.getElementById("pauseBtn").textContent = paused ? "Continue" : "Pause";
  document.getElementById("clearResultsBtn").hidden = !runRecord; document.getElementById("showLastBtn").hidden = !last;
  document.getElementById("useSettingsBtn").hidden = !(runRecord && runRecord.usable);
  document.getElementById("rerunCheckBtn").hidden = !opened;
  document.getElementById("saveRunBtn").hidden = document.getElementById("compareRunBtn").hidden = !window.FDIP.kernel.getLastBlueprint();
  document.getElementById("staleNote").style.color = last || first ? "var(--soft)" : "var(--warn)";
  document.getElementById("staleNote").textContent = first ? "New here? Start with a real question." : last ? "Your last run is kept: " + runTime(last) + "." : opened ? opened : runRecord && runRecord.asked !== settingsNow() ? "Showing last run. Settings changed." : "";
}
function clearResults(message) {
  if (fileCheck) fileCheck.stop = true;
  running = false; if (timerId) clearTimeout(timerId);
  if (fitHandle) { fitHandle.cancel(); fitHandle = null; }
  historyEnd(nowRun, "stopped");
  runRecord = null; leaderSessionId = null;
  window.FDIP.kernel.clearLastBlueprint();
  const btn = document.getElementById("toggleRunBtn");
  btn.textContent = "Start Sweep"; btn.classList.remove("running");
  document.getElementById("completionPrompt").classList.remove("show");
  document.getElementById("statusBanner").textContent = message || "Results cleared. Ready.";
  document.getElementById("metricsBanner").textContent = "";
  buildIdleViewports(); refreshRunBar(); recordChanged();
}

// --- Technical notes: details most people do not need. Always kept in the run history window; shown on the main
// screen only in expert mode. A problem that stops someone's work belongs in the status banner instead.
const NOTE_TEXT = {
  SETTINGS_NOT_RECORDED: "This saved run does not hold every setting it used, so the recheck cannot tell whether it is right.",
  PLUGIN_HASH_MISMATCH: "A plugin has changed since this run was saved.",
  PLUGIN_MISSING: "This saved run needs a plugin that is not loaded.",
  NONREPRODUCIBLE_SOURCE: "This run came from a source that cannot be repeated exactly.",
  SEED_CODE_NOT_CONFIRMED: "The recheck needs permission to run the formula in this saved run.",
  UNSETTLED: "Some units still touch or cross the edge after settling.",
  HANDLER_ERROR: "A plugin step failed and was skipped.",
  BAD_STAGE_PARAMS: "A plugin's settings could not be read, so this run does not record them.",
  PATCH_REJECTED: "A plugin's changes broke a rule and were not used.",
  MISSING_EVENT_LOG: "This saved run holds no steps, so it cannot be replayed.",
  PARTIAL_EVENT_LOG: "This saved run holds the steps of some attempts only. The others keep their results but cannot be replayed.",
  CHECK_FAILED: "The check stopped on something it could not read.",
  TERM_DISABLED: "One of the energy rules gave no usable number, so it was switched off for that settle. The others carried on.",
  SPACING_NOT_APPLIED: "The spacing set in Tolerance & Clumping could not be made, so the units keep the spacing they were placed with.",
  WINNER_RULE_CHANGED: "This run was saved by an older version that chose its winner by another rule, so the winner was not checked again.",
  MONOTONE_VIOLATED: "Fit found that a larger size is not always easier, so it checked extra sizes."
};
const NOTES_KEY = "fdip_expert_notes_v1";
let techNotes = [], expertNotes = false;
try { expertNotes = localStorage.getItem(NOTES_KEY) === "1"; } catch (e) {}
function renderTechNotes() {
  const list = document.getElementById("techNoteList"), bar = document.getElementById("techNoteBar");
  document.getElementById("techNoteCount").textContent = String(techNotes.length); document.getElementById("clearNotesBtn").hidden = !techNotes.length;
  list.textContent = techNotes.length ? techNotes.map(n => n.time + "  " + n.text + (n.times > 1 ? " (x" + n.times + ")" : "") + "  [" + n.code + "]").join("\n") : "Nothing to report.";
  bar.style.display = expertNotes && techNotes.length ? "block" : "none";
  bar.textContent = techNotes.length ? "Note: " + techNotes[0].text + (techNotes.length > 1 ? " (+" + (techNotes.length - 1) + " more)" : "") : "";
}
// The browser stopped a page of ours from talking to somewhere else (PAGE_RULES in the server). Counted, noted, and shown under About.
window.fdipBlocked = [];
document.addEventListener("securitypolicyviolation", e => { const to = String(e.blockedURI || "somewhere").slice(0, 120); window.fdipBlocked.push(to); addTechNote("BLOCKED", "Something on this page tried to reach " + to + ". The browser stopped it."); });
function addTechNote(code, text) {
  const c = String(code), t = String(text || NOTE_TEXT[c] || c), i = techNotes.findIndex(n => n.code === c && n.text === t);
  const times = i >= 0 ? techNotes.splice(i, 1)[0].times + 1 : 1;
  techNotes.unshift({ code: c, text: t, times: times, time: new Date().toLocaleTimeString() });
  techNotes = techNotes.slice(0, 100);
  renderTechNotes();
}
function setExpertNotes(on) {
  expertNotes = !!on;
  document.getElementById("expertNotesToggle").checked = expertNotes;
  try { localStorage.setItem(NOTES_KEY, expertNotes ? "1" : "0"); } catch (e) {}
  renderTechNotes();
}
// --- Questions: something is undefined and it changes what the person gets, so everyone sees it, with ways forward.
function ask(text, choices) {
  document.getElementById("askText").textContent = text;
  const box = document.getElementById("askActions");
  box.replaceChildren(...choices.concat([["Dismiss", () => {}]]).map(([label, act]) => {
    const b = document.createElement("button");
    b.type = "button"; b.textContent = label;
    b.addEventListener("click", () => { closeAsk(); act(); });
    return b;
  }));
  document.getElementById("askBar").style.display = "flex";
}
function closeAsk() { document.getElementById("askBar").style.display = "none"; }

// --- Saved runs: the engine's Blueprint as a plain .json file, or as a .zip holding that same file.
const PLAIN_LIMIT = 5e6, ASK_SIZE = 100e6;        // bytes: zipped above the first; asks before opening above the second
class FileProblem extends Error {}
const sizeText = n => n >= 1e6 ? (n / 1e6).toFixed(1) + " MB" : Math.max(1, Math.round(n / 1e3)) + " KB";
const CRC_TABLE = Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ (n >>> 1) : n >>> 1; return n; });
function crc32(bytes) {
  let c = 0xFFFFFFFF;
  for (let i = 0; i < bytes.length; i++) c = CRC_TABLE[(c ^ bytes[i]) & 255] ^ (c >>> 8);
  return (c ^ 0xFFFFFFFF) >>> 0;
}
function littleEndian(fields) {                   // [size in bytes, value] pairs
  const out = new DataView(new ArrayBuffer(fields.reduce((n, f) => n + f[0], 0)));
  let at = 0;
  fields.forEach(([n, v]) => { if (n === 4) out.setUint32(at, v, true); else out.setUint16(at, v, true); at += n; });
  return out.buffer;
}
async function makeZip(files) {                   // [[name, text or a function that fetches it]]; stored without compression where the browser has none
  const parts = [], index = [], now = new Date();
  const time = now.getHours() << 11 | now.getMinutes() << 5 | now.getSeconds() >> 1, day = (now.getFullYear() - 1980) << 9 | (now.getMonth() + 1) << 5 | now.getDate();
  let at = 0;
  for (const [name, text] of files) {
    const plain = new Blob([typeof text === "function" ? await text() : text]), crc = crc32(new Uint8Array(await plain.arrayBuffer())), label = new TextEncoder().encode(name);
    const packed = typeof CompressionStream === "function" ? await new Response(plain.stream().pipeThrough(new CompressionStream("deflate-raw"))).blob() : plain;
    const same = [[2, 20], [2, 0x800], [2, packed === plain ? 0 : 8], [2, time], [2, day], [4, crc], [4, packed.size], [4, plain.size], [2, label.length], [2, 0]];
    parts.push(littleEndian([[4, 0x04034b50]].concat(same)), label, packed);
    index.push(littleEndian([[4, 0x02014b50], [2, 20]].concat(same, [[2, 0], [2, 0], [2, 0], [4, 0], [4, at]])), label);
    at += 30 + label.length + packed.size;
  }
  const size = new Blob(index).size;
  return new Blob(parts.concat(index, [littleEndian([[4, 0x06054b50], [2, 0], [2, 0], [2, files.length], [2, files.length], [4, size], [4, at], [2, 0]])]), { type: "application/zip" });
}
// Finds the run inside a zip: { size, read }. read() counts bytes as it unpacks and stops at the stated size.
async function openZip(file) {
  const runs = (await zipEntries(file)).filter(e => /\.json$/i.test(e.name));
  if (!runs.length) throw new FileProblem("This zip holds no saved run (no .json file inside).");
  return runs[0];
}
async function zipEntries(file) {
  const found = [], damaged = () => new FileProblem("This zip is damaged or incomplete.");
  const view = async (from, to) => { if (from < 0 || to > file.size) throw damaged(); return new DataView(await file.slice(from, to).arrayBuffer()); };
  const tail = await view(Math.max(0, file.size - 65557), file.size);
  let e = tail.byteLength - 22;
  while (e >= 0 && tail.getUint32(e, true) !== 0x06054b50) e--;
  if (e < 0) throw damaged();
  const start = tail.getUint32(e + 16, true), length = tail.getUint32(e + 12, true), dir = await view(start, start + length);
  for (let at = 0; at + 46 <= length && dir.getUint32(at, true) === 0x02014b50;) {
    const flags = dir.getUint16(at + 8, true), method = dir.getUint16(at + 10, true), crc = dir.getUint32(at + 16, true), packed = dir.getUint32(at + 20, true), size = dir.getUint32(at + 24, true);
    const nameLength = dir.getUint16(at + 28, true), from = dir.getUint32(at + 42, true), nameEnd = at + 46 + nameLength;
    if (nameEnd > length) throw damaged();
    const name = new TextDecoder().decode(new Uint8Array(dir.buffer, at + 46, nameLength));
    at = nameEnd + dir.getUint16(at + 30, true) + dir.getUint16(at + 32, true);
    if (/\/$|(^|\/)(\._|__MACOSX\/)/.test(name)) continue;       // folders, and the hidden copies Macs add
    found.push({ name, size, read: async () => {
      if (flags & 1) throw new FileProblem("This zip has a password. Unpack it first, then open the .json inside.");
      if (method !== 0 && method !== 8) throw new FileProblem("This zip uses a packing method PlayCED cannot read. Unpack it first, then open the .json inside.");
      if (method === 8 && typeof DecompressionStream !== "function") throw new FileProblem("This browser cannot unpack zips. Unpack it first, then open the .json inside.");
      const head = await view(from, from + 30);
      if (head.getUint32(0, true) !== 0x04034b50) throw damaged();
      const data = from + 30 + head.getUint16(26, true) + head.getUint16(28, true);
      if (data + packed > file.size) throw damaged();
      const raw = file.slice(data, data + packed).stream(), reader = (method === 8 ? raw.pipeThrough(new DecompressionStream("deflate-raw")) : raw).getReader();
      const parts = [];                                // room is taken as real data arrives, never on the zip's word
      let n = 0;
      try {
        for (;;) {
          const r = await reader.read();
          if (r.done) break;
          if (n + r.value.length > size) { reader.cancel().catch(() => {}); throw damaged(); }
          parts.push(r.value); n += r.value.length;
        }
      } catch (err) { throw err instanceof RangeError ? err : damaged(); }
      if (n !== size) throw damaged();
      const out = new Uint8Array(await new Blob(parts).arrayBuffer());
      if (crc32(out) !== crc) throw damaged();
      return out;
    } });
  }
  return found;
}

let saveTexts = null;                              // the dialog's texts by choice, while it is open
function openSaveRun() {
  const status = document.getElementById("statusBanner"), bp = window.FDIP.kernel.getLastBlueprint();
  if (!bp) { status.textContent = running ? "Let the sweep finish, then save it." : "There is no finished run to save. Run a sweep to the end first."; return; }
  const log = bp.eventLog, one = !log.embedded || bp.attempts.length < 2 || (log.attempts && log.attempts.length < 2);
  saveTexts = {};
  for (const which of one ? ["all"] : ["all", "winner"]) {
    try { const text = window.FDIP.kernel.exportBlueprint(bp, { attempts: which }); saveTexts[which] = { text, size: new Blob([text]).size }; }
    catch (e) { saveTexts[which] = { error: e.message }; }
  }
  document.getElementById("saveRunChoices").style.display = one ? "none" : "block";
  document.querySelectorAll('input[name="saveRunWhich"]').forEach(r => {
    const t = saveTexts[r.value]; r.checked = r.value === (saveTexts.all.error && !one ? "winner" : "all"); r.disabled = !!(t && t.error);
  });
  document.getElementById("saveRunSizeAll").textContent = saveTexts.all.error ? "(too long for this browser)" : "(" + sizeText(saveTexts.all.size) + ")";
  document.getElementById("saveRunSizeWinner").textContent = saveTexts.winner && !saveTexts.winner.error ? "(" + sizeText(saveTexts.winner.size) + ")" : "";
  document.getElementById("saveRunPlain").checked = false;
  document.getElementById("saveRunStatus").textContent = "";
  describeSave();
  document.getElementById("saveRunModal").classList.add("open");
}
function pickedSave() { return document.querySelector('input[name="saveRunWhich"]:checked').value; }
function describeSave() {
  const t = saveTexts && saveTexts[pickedSave()], big = !!t && t.size > PLAIN_LIMIT;
  document.getElementById("saveRunHow").textContent = !t || t.error ? (t ? t.error : "") : big ? "This will be a zip, because it is " + sizeText(t.size) + " unpacked. PlayCED opens the zip directly." : "This will be a plain .json file, " + sizeText(t.size) + ".";
  document.getElementById("saveRunPlainRow").style.display = big ? "block" : "none";
  document.getElementById("saveRunPlainText").textContent = big ? "Save the plain file instead (" + sizeText(t.size) + ")" : "";
  document.getElementById("saveRunGo").disabled = !t || !!t.error;
}
function closeSaveRun() { saveTexts = null; document.getElementById("saveRunModal").classList.remove("open"); }
// Writes a run's text to a file: plain when small or asked for, else a zip.
async function saveText(text, bp, plainAsked, suffix) {
  const size = new Blob([text]).size, plain = size <= PLAIN_LIMIT || !!plainAsked, name = "playced-run-" + bp.hashes.result.slice(0, 8) + (suffix || "");
  const blob = plain ? new Blob([text], { type: "application/json" }) : await makeZip([[name + ".json", text], ["README.txt",
    "A saved PlayCED run.\r\n\r\nTo open it, start PlayCED and press \"Open run\". Choose this zip or the .json file inside it.\r\n" +
    "Opening a run shows its layout and checks it. It does not run the formula stored in it.\r\n\r\nThe .json file is plain text: the settings, every position and the steps that led there.\r\n" +
    "Written by PlayCED " + bp.stamp.engineVersion + ", " + bp.stamp.createdAt + "\r\nhttps://github.com/Zeflrur/PlayCED\r\n"]]);
  saveFile(name + (plain ? ".json" : ".zip"), blob);
}
// Every export of this page and of its plugins uses this: a download, and a copy in Saved (contract 64).
const runName = bp => { const K = window.FDIP.kernel, s = K.summarizeRun(bp); return PLAYCED_SAVED.plain((s ? s.units.placed + " units, " + K.describeContainer(K.containerWords(s), s.container.final.size, unitPref()) : "Layout").replace(/\//g, "-")).slice(0, 80); };      // a name that says what it is
function saveFile(name, data, type) {
  const blob = data instanceof Blob ? data : new Blob([data], { type: type || "text/plain;charset=utf-8" }); PLAYCED_SAVED.give(name, blob);
  document.getElementById("statusBanner").textContent = "Saved " + name + " (" + sizeText(blob.size) + ").";
  return name;
}
async function saveRunNow() {
  const which = pickedSave(), t = saveTexts[which], bp = window.FDIP.kernel.getLastBlueprint(), go = document.getElementById("saveRunGo"), note = document.getElementById("saveRunStatus");
  const plain = document.getElementById("saveRunPlain").checked;
  go.disabled = true; note.textContent = plain || t.size <= PLAIN_LIMIT ? "Saving..." : "Packing...";
  try { await saveText(t.text, bp, plain, which === "winner" ? "-winner" : ""); closeSaveRun(); }
  catch (e) { note.textContent = "Not saved: " + e.message; go.disabled = false; }
}

let fileCheck = null;                              // { stop } while a file is being opened or checked
const busyWork = () => running || !!sizeSearch || !!fileCheck;
// Runs the engine's check in slices so the page keeps answering. Null when stopped.
async function checkRun(bp, opts, mine) {
  const status = document.getElementById("statusBanner"), it = window.FDIP.kernel.verifyBlueprintSteps(bp, opts);
  let last = performance.now();
  for (;;) {
    const r = it.next();
    if (r.done) { r.value.answer.warnings.forEach(c => addTechNote(c)); return mine.stop ? null : r.value; }
    if (performance.now() - last < 60) continue;
    const p = r.value;
    status.textContent = p.phase === "recompute" ? "Rerunning attempt " + (p.done + 1) + " of " + p.of + ": " + p.steps + " steps" : "Checking: " + Math.floor(100 * p.done / p.of) + "%";
    await new Promise(next => setTimeout(next, 0));
    if (mine.stop) return null;
    last = performance.now();
  }
}
async function withFileCheck(label, work) {        // one at a time; the main button stops it
  const btn = document.getElementById("toggleRunBtn"), status = document.getElementById("statusBanner"), mine = fileCheck = { stop: false };
  btn.textContent = "Stop Check"; btn.classList.add("running"); status.textContent = label;
  try { await new Promise(next => setTimeout(next, 20)); await work(mine); }
  catch (e) {
    status.textContent = "Not opened.";
    if (!(e instanceof FileProblem)) console.error(e);
    ask(e instanceof FileProblem ? e.message : "This file could not be opened: " + e.message, []);
  } finally { if (fileCheck === mine) fileCheck = null; btn.textContent = "Start Sweep"; btn.classList.remove("running"); }
}
const IMPORT_TEXT = {
  NOT_JSON: "This is not a saved run: the file is not readable JSON. It may be cut short.",
  SAVED_LAYOUT: "This is a layout file from the results window of an older version. It holds only the picture's numbers, not a run that can be checked, so it cannot be opened here.",
  NEWER_VERSION: "This run was saved by a newer version of PlayCED. Update PlayCED to open it.",
  INVALID_BLUEPRINT: "This is not a saved run, or part of it is missing or has the wrong type."
};
// Reads a saved run and hands its checked Blueprint to `use`. Asks first when it is very large.
async function readRunFile(file, use) {
  closeAsk();
  if (busyWork()) { document.getElementById("statusBanner").textContent = "Stop what is running first, then open the file."; return; }
  let source = null;
  await withFileCheck("Opening " + file.name + "...", async () => {
    const head = new Uint8Array(await file.slice(0, 2).arrayBuffer());
    source = head[0] === 0x50 && head[1] === 0x4B ? await openZip(file) : { size: file.size, read: async () => new Uint8Array(await file.arrayBuffer()) };
  });
  if (!source) return;
  const open = () => { if (!busyWork()) return withFileCheck("Opening " + file.name + "...", async mine => {
    let text;
    const bytes = await source.read();
    try { text = new TextDecoder("utf-8", { fatal: true }).decode(bytes); }
    catch (e) { throw new FileProblem(e instanceof TypeError ? "This is not a saved run: the file is not text." : "This file is too long for this browser to read."); }
    const res = window.FDIP.kernel.importBlueprint(text);
    if (!res.ok) throw new FileProblem((IMPORT_TEXT[res.error.reason] || "This file holds something a saved run cannot hold (" + res.error.reason + ").") + (res.error.path ? " Found at: " + res.error.path.slice(0, 80) : ""));
    if (res.blueprint.config.legacy && res.blueprint.config.legacy.box) throw new FileProblem("This run has different things in one box. Open it in Packing box, on the home screen.");
    if (res.blueprint.config.legacy && res.blueprint.config.legacy.body) throw new FileProblem("This run has balls in a body of your own. Open it in Bodies, in the Studio.");
    if (res.blueprint.space.dim !== 2) throw new FileProblem("This run is in " + (res.blueprint.space.dim === 3 ? "three dimensions. Open it in Space, on the home screen." : res.blueprint.space.dim + " dimensions, and this screen shows two."));
    const done = await checkRun(res.blueprint, { mode: "fold" }, mine);
    if (!done) { document.getElementById("statusBanner").textContent = "Opening stopped."; return; }
    use(res.blueprint, done);
  }); };
  if (source.size > ASK_SIZE) ask("This run is " + sizeText(source.size) + " unpacked. Opening it can take a while and a lot of memory.", [["Open it", open]]);
  else await open();
}
async function openRunFile(file) {
  let entries = [];
  if (!busyWork()) try { if (new Uint8Array(await file.slice(0, 1).arrayBuffer())[0] === 0x50) entries = await zipEntries(file); } catch (e) {}      // readRunFile says what is wrong
  const plan = entries.find(e => /(^|\/)sweep-set\.json$/.test(e.name));
  if (!plan) return readRunFile(file, (bp, done) => { showOpenedRun(bp, done, file.name); rememberRun(bp, file.name); });
  const root = plan.name.slice(0, -"sweep-set.json".length);         // repacked zips often add a folder
  closeAsk();
  try { return (await openSetFile(entries.filter(e => e.name.startsWith(root)).map(e => Object.assign({}, e, { name: e.name.slice(root.length) })), file.name))(); }
  catch (e) { document.getElementById("statusBanner").textContent = "Not opened."; ask(e instanceof FileProblem ? e.message : "This file could not be opened: " + e.message, []); }
}

// --- Comparing runs. The page keeps the run on screen and the one before it, with the winner's steps only.
let seenRuns = [];                                 // [{ bp, name }], newest first, two at most
function rememberRun(bp, name) {
  if (bp) seenRuns = [{ bp: window.FDIP.kernel.trimBlueprint(bp, { attempts: "winner" }), name }].concat(seenRuns).slice(0, 2);
}
function deepFreeze(root) {
  const todo = [root];
  while (todo.length) { const v = todo.pop(); if (v === null || typeof v !== "object" || Object.isFrozen(v) && v !== root) continue; Object.freeze(v); for (const k of Object.keys(v)) todo.push(v[k]); }
  return root;
}
function runFinished(bp, entry) {
  if (!bp) return historyEnd(entry, "failed", "It gave no result");
  historyEnd(entry, stoppedEarly(bp) ? "stopped" : "done", null, bp);
  rememberRun(bp, "This sweep");
  if (!pluginHooks.onRunComplete.length) return;
  const own = JSON.parse(window.FDIP.kernel.exportBlueprint(bp));       // a copy: freezing the page's own record would reach the units on screen
  deepFreeze(own);
  pluginHooks.onRunComplete.forEach(fn => { try { fn(own); } catch (e) { console.error(e); } });
}
// Settings in the words of the sidebar. Several paths can hold one setting; it is shown once.
const SETTING_NAMES = [[/^config\.legacy\.rowsWant$|^config\.fitTolerance$/, null], [/^container\.params\.R$/, "Container radius"], [/^container\.inset$/, "Edge margin"], [/^container\.holes/, "Areas kept free"], [/^container/, null], [/^config\.length$/, "Real sizes"],
  [/^config\.count$|^config\.targetN$/, "Target units"], [/^config\.legacy\.unit\.(how|by)$/, "How units stand"], [/^config\.legacy\.(unit|pattern|stages)\b|^config\.unitDefaults\.(shape|params\.(?!r$))|^geometry\./, "Unit shape"], [/(legacy\.r0|unitDefaults\.params\.r|vars\.r0)$/, "Unit radius"], [/^config\.tolerance$/, "Overlap (-) or gap (+)"], [/^config\.fillerTolerance$/, null],
  [/^config\.solveMode\.id$/, "Solve mode"], [/^config\.legacy\.rExpr$|terms\.0\.source$/, "Formula for r(n)"], [/^config\.legacy\.tExpr$|terms\.1\.source$/, "Formula for \u03b8(n)"], [/^config\.legacy\.mode$/, "Placement"],
  [/^config\.legacy\.stepDown$/, "Fill gaps"], [/^config\.legacy\.fillAfter$/, "Fill gaps after every force"], [/^config\.legacy\.fullGap$/, "Small fillers keep the whole gap"], [/^config\.legacy\.rowsToo\.rowsClose$/, "A few circles pushed together"], [/^config\.legacy\.rowsToo/, "Rows tried too"], [/^config\.legacy\.topSeedCheck$/, "Start at the top"], [/^config\.legacy\.bounded$/, "Keep inside the container"], [/^config\.maxSteps$/, "Step limit"], [/^config\.seed$/, "Seed"], [/^config\.jitter$/, "Offset step"], [/^config\.offsetStart$|^config\.offset$/, "First offset"], [/^config\.totalAttempts$/, "Attempts"], [/^config\.legacy\.settlePlugins$/, "Forces used"],
  [/^config\.legacy\.(R|rStep|breach|offset)$|^seedExpression\.|codeHash$|^config\.solveMode\./, null], [/^constraintStack\.adjust:legacy_interstitial#\d+$/, "Extra gap fill"], [/^constraintStack\.adjust:legacy_/, null], [/^constraintStack\.order$/, "Order of the steps"]];
function settingName(path) {
  const hit = SETTING_NAMES.find(([re]) => re.test(path));
  if (hit) return hit[1];
  const stage = /^constraintStack\.\w+:([^.]+)(?:\.params\.(.+)|$)/.exec(path);
  return stage ? "Plugin step " + stage[1] + (stage[2] ? ": " + stage[2] : "") : path;
}
const METRIC_NAMES = { density: "Efficiency", fullSizeUnits: "Full-size units", fillers: "Small fillers", reach: "Farthest unit edge from the center", freeMeasure: "Container area", attempts: "Attempts" };
function showValue(v) {
  if (v === undefined || v === null) return "none";
  if (typeof v === "number") return String(+v.toFixed(4));
  if (typeof v === "boolean") return v ? "on" : "off";
  const t = typeof v === "string" ? v : JSON.stringify(v);
  return t.length > 90 ? t.slice(0, 90) + "..." : t;
}
function el(tag, text, css) { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (css) e.style.cssText = css; return e; }
function compareTable(title, head, rows) {
  const box = el("div"), t = el("table", undefined, "width:100%; border-collapse:collapse; table-layout:fixed;");
  const line = (cells, tag) => { const tr = el("tr"); cells.forEach((c, i) => tr.appendChild(el(tag, c, "padding:4px 6px; border-bottom:1px solid var(--border); overflow-wrap:anywhere; text-align:" + (i ? "right" : "left") + ";"))); t.appendChild(tr); };
  line(head, "th"); rows.forEach(r => line(r, "td"));
  box.append(el("h3", title, "font-size:13px; margin:12px 0 4px; color:var(--accent);"), t);
  return box;
}
function showComparison(before, now) {
  const K = window.FDIP.kernel, d = K.diffBlueprints(before.bp, now.bp), u = d.units, body = document.getElementById("compareBody"), num = v => v === null ? "none" : String(+v.toFixed(2));
  // Two runs in real sizes show them; when only one is, both stay plain numbers and the list of settings says why.
  const real = before.bp.config.length === "mm" && now.bp.config.length === "mm" ? "mm" : null, figure = (m, v) => v === null || !real ? num(v) : m.key === "freeMeasure" ? K.areaText(v, real, unitPref(), undefined, Math.max(m.a || 0, m.b || 0)) : m.key === "reach" ? K.lengthText(v, real, unitPref()) : num(v);
  const showSize = (path, v) => real && typeof v === "number" && /^container\.(params\.R|inset)$|(legacy\.r0|unitDefaults\.params\.r|vars\.r0)$|^config\.tolerance$/.test(path) ? K.lengthText(v, real, unitPref()) : showValue(v);
  const settings = new Map();
  d.recipe.forEach(x => { const n = settingName(x.path); if (n && !settings.has(n)) settings.set(n, [n].concat([x.a, x.b].map(v => /^constraintStack\.\w+:[^.]+$/.test(x.path) ? (v ? "on" : "off") : showSize(x.path, v)))); });
  const shape = bp => { const c = bp.container, sides = K.rectangleOf(c); return !c ? "none" : c.kind === "disk" ? "circle" : sides ? K.describeContainer(Object.assign({ shape: "rectangle", length: bp.config.length }, sides), undefined, unitPref()) : K.zonesOf(c) && (c.params || {}).preset === "custom" ? K.describeContainer(K.containerWords(K.summarizeRun(bp)), c.params.R, unitPref()) : String((c.params && c.params.preset) || c.kind); }, was = shape(before.bp), is = shape(now.bp);
  if (was !== is) { settings.set("Container shape", ["Container shape", was, is]); if (/^rectangle of/.test(was) || /^rectangle of/.test(is)) settings.delete("Container radius"); }
  else if (d.recipe.some(x => /^container\.params\.vertices/.test(x.path)) && !settings.has("Container radius")) settings.set("Drawn border", ["Drawn border", "", "different"]);
  if (settings.has("Areas kept free")) { const [a, b] = [before.bp, now.bp].map(r => K.zonesOf(r.container) || []); settings.set("Areas kept free", ["Areas kept free", K.zonesText(a), K.zonesText(b) + (a.length === b.length && a.length ? ", but others" : "")]); }
  if (settings.has("Unit shape") || before.bp.config.legacy.unit || now.bp.config.legacy.unit) { const [a, b] = [before.bp, now.bp].map(r => { const u = (r.config.legacy || {}).unit; return u ? K.unitWords(u, real, unitPref()) : "circles"; }); settings.delete("Unit shape"); if (a !== b) { settings.set("Unit shape", ["Unit shape", a, b]); if (before.bp.config.legacy.unit && now.bp.config.legacy.unit) settings.delete("Unit radius"); } }
  const code = d.recipe.some(x => /codeHash$/.test(x.path) && !(/^config\.solveMode\./.test(x.path) && before.bp.config.solveMode.id !== now.bp.config.solveMode.id)), head = [before.name, now.name];
  let say;
  if (d.same.recipe && d.same.result) say = "The two runs are identical.";
  else if (d.same.result) say = "The layouts are identical, although some settings differ.";
  else {
    const eff = d.metrics.find(m => m.key === "density"), gain = eff && eff.delta !== null ? eff.delta * 100 : 0;
    say = Math.abs(gain) < 0.005 ? "Efficiency is the same. " : now.name + " is " + Math.abs(gain).toFixed(2) + " points " + (gain > 0 ? "more" : "less") + " efficient. ";
    if (d.firstStep) say += "The winners part ways at step " + d.firstStep.n + ".";
    else if (d.stepsCompared) say += "Both winners placed the same units step by step; only the finishing stages differ.";
  }
  body.replaceChildren(el("p", say, "margin:4px 0; font-size:14px;"));
  const early = [before, now].map(r => ({ name: r.name, cut: stoppedEarly(r.bp) })).filter(r => r.cut);
  early.forEach(r => body.appendChild(el("p", r.name + " was stopped after " + r.cut.done + " of " + r.cut.of + " attempts, so it had fewer to choose from.", "margin:4px 0;")));
  if (d.same.recipe && !d.same.result && !early.length) body.appendChild(el("p", "The settings match but the results do not. A plugin or formula may use its own random numbers, or one file was changed.", "margin:4px 0; color:var(--warn);"));
  const boxA = drawableRun(before.bp), boxB = drawableRun(now.bp);
  if (boxA && boxB && !d.same.result) {
    const cvs = el("canvas", undefined, "width:100%; height:300px; display:block; margin-top:8px;");
    cvs.setAttribute("role", "img"); cvs.setAttribute("aria-label", "Full-size units of both runs drawn over each other");
    const key = el("div", undefined, "display:flex; gap:16px; flex-wrap:wrap; font-size:12px;");
    key.append(el("span", "Filled blue: " + now.name), el("span", "Dashed orange: " + before.name), el("span", "Full-size units only", "color:var(--muted);"));
    body.append(cvs, key);
    const full = bp => { const role = new Map(bp.unitMeta.map(m => [m.id, m])); return bp.finalUnits.filter(x => (role.get(x.id) || {}).role !== "filler").map(x => Object.assign(K.flatUnit(x, bp.geometry.id), { n: (role.get(x.id) || {}).n })); };
    const A = full(before.bp), B = full(now.bp), corners = b => b.shape === "circle" ? null : window.FDIP.kernel.shapeVertices(b.shape, b.R, b.polygon, b), outline = b => ({ R: b.R, vertices: corners(b), zones: b.zones, bounded: b.bounded });
    const reach = (b, list) => Math.max(b.shape === "circle" ? (b.bounded ? b.R : 0) : Math.max(...corners(b).map(p => Math.hypot(p[0], p[1]))), list.reduce((m, x) => Math.max(m, Math.hypot(x.x, x.y) + x.r), 0));
    const draw = () => renderLayout(cvs, { units: B, outline: outline(boxB) }, { extent: Math.max(reach(boxA, A), reach(boxB, B)), background: C("paper"), palette: { gen0Fill: C("best", 0.35), gen0Stroke: C("best") },
      overlay: (ctx, scale) => {
        ctx.strokeStyle = C("mark"); ctx.lineWidth = 1.4 / scale; ctx.setLineDash([4 / scale, 3 / scale]);
        const o = outline(boxA); ctx.beginPath();
        if (o.vertices) { o.vertices.forEach((p, i) => i ? ctx.lineTo(p[0], -p[1]) : ctx.moveTo(p[0], -p[1])); ctx.closePath(); } else if (o.bounded) ctx.arc(0, 0, o.R, 0, TAU);
        ctx.stroke();
        A.forEach(x => { PLAYCED_DRAW.unitPath(ctx, x); ctx.stroke(); });
        ctx.setLineDash([]);
      } });
    requestAnimationFrame(draw);
    watchCanvas(cvs, draw);
  }
  body.appendChild(compareTable("Results", [""].concat(head, "Change"), d.metrics.filter(m => METRIC_NAMES[m.key]).map(m => m.key === "density"
    ? [METRIC_NAMES[m.key], m.a === null ? "none" : (m.a * 100).toFixed(2) + "%", m.b === null ? "none" : (m.b * 100).toFixed(2) + "%", m.delta === null ? "" : (m.delta > 0 ? "+" : "") + (m.delta * 100).toFixed(2)]
    : [METRIC_NAMES[m.key], figure(m, m.a), figure(m, m.b), m.delta === null ? "" : (m.delta > 0 ? "+" : "") + figure(m, m.delta)])));
  if (settings.size) body.appendChild(compareTable("Settings that differ", [""].concat(head), Array.from(settings.values())));
  else if (d.recipe.length && !code) body.appendChild(el("p", "Recorded details that differ: " + d.recipe.slice(0, 6).map(x => x.path).join(", ") + (d.recipe.length > 6 ? " and " + (d.recipe.length - 6) + " more" : ""), "margin:8px 0; overflow-wrap:anywhere;"));
  if (code) body.appendChild(el("p", "The code of a plugin or of the engine also changed between these runs.", "margin:8px 0;"));
  if (!d.same.result) {
    const far = u.moved.reduce((m, x) => Math.max(m, x.dist || 0), 0), rows = [["Same place and size", String(u.same)], ["Moved", u.moved.length ? u.moved.length + ", farthest " + (real ? K.lengthText(far, real, unitPref()) : num(far)) : "0"], ["Different size or shape", String(u.changed.length)],
      ["Only in " + before.name, String(u.onlyA.length)], ["Only in " + now.name, String(u.onlyB.length)], ["Small fillers in the same place", u.fillers.same + " of " + u.fillers.b]];
    body.appendChild(compareTable("Units, matched by formula step", ["", "Units"], rows));
  }
}
function openCompare() {
  document.getElementById("compareWith").style.display = "flex";
  document.getElementById("compareBody").replaceChildren();
  document.getElementById("comparePrev").disabled = seenRuns.length < 2;
  document.getElementById("compareStatus").textContent = seenRuns.length < 2 ? "There is no earlier run in this window yet. Run another sweep, or choose a saved run." : "";
  document.getElementById("compareModal").classList.add("open");
  if (seenRuns.length > 1) comparePrevious();
}
const comparePrevious = () => showComparison({ bp: seenRuns[1].bp, name: seenRuns[1].name === seenRuns[0].name ? "The run before" : seenRuns[1].name }, seenRuns[0]);
async function compareWithFile(file) {
  const note = document.getElementById("compareStatus"), was = document.getElementById("statusBanner").textContent;
  if (busyWork() || !seenRuns.length) { note.textContent = "Stop what is running first."; return; }
  note.textContent = "Reading " + file.name + "...";
  document.getElementById("compareBody").replaceChildren();
  let read = false;
  await readRunFile(file, (bp, done) => {
    read = true; closeAsk();
    note.textContent = done.answer.ok === false ? "Careful: " + file.name + " fails its own check (" + String(done.answer.firstMismatch.path || done.answer.firstMismatch.reason).slice(0, 60) + "), so its numbers may be wrong." : "";
    const w = done.answer.firstMismatch || {};
    if (w.reason === "BAD_UNIT" || w.reason === "BAD_CONTAINER") { note.textContent = file.name + " holds units or a container that make no sense, so it cannot be compared."; return; }
    showComparison({ bp, name: file.name }, seenRuns[0]);
  });
  if (read) document.getElementById("statusBanner").textContent = was;
  else if (document.getElementById("askBar").style.display !== "none") {      // the question or problem sits behind this window
    note.textContent = document.getElementById("askText").textContent;
    if (document.querySelectorAll("#askActions button").length > 1) document.getElementById("compareModal").classList.remove("open");
  }
}

// What this page can draw: flat circles in a disk, a polygon or no container. Null when it cannot.
// asked: the container the run started with, which in Fit is not the one it ended with.
function drawableRun(bp, asked) {
  const num = v => typeof v === "number" && isFinite(v), c = bp.winner && !asked ? bp.winner.container : bp.container, p = c && c.params;
  if (!bp.finalUnits.length || !bp.finalUnits.every(u => window.FDIP.kernel.flatUnit(u, bp.geometry.id))) return null;
  if (!c) return { shape: "circle", R: bp.config.legacy && num(bp.config.legacy.R) && bp.config.legacy.R > 0 ? bp.config.legacy.R : 160, polygon: [], bounded: false };
  const zones = window.FDIP.kernel.zonesOf(c); if (!num(p.R) || p.R <= 0 || !zones) return null;
  const margin = num(c.inset) && c.inset > 0 ? c.inset : 0;
  if (c.kind === "disk") return { shape: "circle", R: p.R, polygon: [], bounded: true, margin, zones };
  const v = p.vertices;
  if (c.kind !== "polygon" || !(Array.isArray(v) && v.length >= 3 && v.every(q => Array.isArray(q) && num(q[0]) && num(q[1])))) return null;
  const K = window.FDIP.kernel, ready = ["square", "hexagon"].find(k => k === p.preset && K.canonicalJson(K.shapeVertices(k, p.R, [])) === K.canonicalJson(v)); if (ready) return { shape: ready, R: p.R, polygon: [], bounded: true, margin, zones };
  const sides = K.rectangleOf(c); if (sides) return Object.assign({ shape: "rectangle", R: p.R, polygon: [], bounded: true, margin, zones }, sides);
  return { shape: "custom", R: p.R, polygon: v.map(q => [q[0], q[1]]), bounded: true, margin, zones };
}
function showOpenedRun(bp, done, fileName, fromHistory) {
  const K = window.FDIP.kernel, box = drawableRun(bp), start = drawableRun(bp, true) || box, a = done.answer, status = document.getElementById("statusBanner");
  const why = a.firstMismatch || {}, unreadable = why.reason === "BAD_UNIT" || why.reason === "BAD_CONTAINER";
  if (!box || unreadable) throw new FileProblem(unreadable ? "This run holds units or a container that make no sense, so it cannot be drawn." : "This is a saved run, but the main screen can only draw flat shapes, and this one uses " + bp.geometry.id + " or has no units.");
  clearResults();
  const legacy = bp.config.legacy || {}, tol = bp.config.tolerance, first = K.flatUnit(bp.finalUnits[0], bp.geometry.id).r, r0 = legacy.r0 > 0 ? legacy.r0 : first;
  // Plugins show formulas as HTML. A space after "<" means the same in a formula and can never start a tag.
  const plain = t => typeof t === "string" ? t.replace(/<(?=[a-z\/!?])/gi, "< ") : "";
  // Rows use no formula, so one that is code is not taken along from a file: it would run as soon as someone leaves the rows.
  const calm = t => { const p = K.parseExpr(t); return p.ok && p.sameAsJs; }, idle = legacy.mode === "rows" && !(calm(legacy.rExpr) && calm(legacy.tExpr));
  const rExpr = idle ? K.FORMULAS[0].r : plain(legacy.rExpr), thetaExpr = idle ? K.FORMULAS[0].t : plain(legacy.tExpr);
  const verdict = a.ok === true ? (a.checked.attempts < a.checked.of ? "replayed and checked: the winner only" : "replayed and checked") : a.ok === null ? "not fully checked" : "check failed";
  const own = { solveMode: bp.config.solveMode.id, targetN: bp.config.count || bp.finalUnits.length, r0, R: box.R, shape: box.shape, width: box.width, height: box.height, bounded: box.bounded, margin: box.margin || 0, zones: box.zones || [], length: bp.config.length === "mm" ? "mm" : "none", polygon: box.polygon, overlap: { mode: tol === 0 ? "none" : "units", value: -tol },
    mode: legacy.mode, rowsToo: !!legacy.rowsToo, topSeedCheck: legacy.topSeedCheck, stepDown: legacy.stepDown, fillEach: legacy.fillAfter === "each", fullGap: legacy.fullGap === true, ...(legacy.unit ? K.unitSettings(legacy.unit, r0) : null), attempts: bp.config.solveMode.id !== "fit" && bp.config.totalAttempts > 0 ? bp.config.totalAttempts : bp.attempts.length, offset: bp.config.offsetStart || 0, jitter: bp.config.jitter, maxSteps: bp.config.maxSteps };
  // A formula from a file is only offered to the sidebar when it is plain arithmetic: one that is code would run at the next sweep.
  runRecord = { settings: Object.assign(K.cleanSettings(own), { rExpr, tExpr: thetaExpr }), asked: null, opened: "Opened " + fileName + " (" + verdict + ")", usable: fromHistory ? fromHistory.settings : a.ok !== false && calm(rExpr) && calm(thetaExpr) ? Object.assign(K.cleanSettings(Object.assign({}, own, start)), { rExpr, tExpr: thetaExpr, params: paramsOf(bp) }) : null };      // its settings are the ones it started with
  const winner = bp.winner ? bp.winner.attemptIndex : null, here = K.canonicalJson(bp.winner ? bp.winner.container : bp.container);
  const make = (id, att, units, metas) => sessionOf(bp, att, units, metas, { id, r0, rExpr, thetaExpr, outcome: "Opened from a file" });
  sessions = [make(winner === null ? 1 : winner, bp.attempts.find(x => x.index === winner), bp.finalUnits, bp.unitMeta)];
  if (done.folded && a.ok === true) bp.attempts.forEach(att => {
    const f = done.folded.attempts.get(att.index);
    if (f && att.index !== winner && f.units.length && K.canonicalJson(att.spec.container) === here) sessions.push(make(att.index, att, f.units, f.metas));
  });
  // What the engine remarked while the run was made. Only codes this page knows: the file cannot add its own words.
  if (done.folded) new Set(done.folded.notes.map(n => n.code)).forEach(c => { if (Object.prototype.hasOwnProperty.call(NOTE_TEXT, c)) addTechNote(c); });
  leaderSessionId = sessions[0].id; sessions[0].status = "leader";
  K.setLastBlueprint(bp);
  rebuildViewportDOM(); refreshRunBar();
  const best = (sessions[0].eta * 100).toFixed(2);
  document.getElementById("metricsBanner").textContent = "Best: " + best + "% covered | Attempts in this file: " + bp.attempts.length;
  document.getElementById("promptHeadline").textContent = "Run opened";
  recordChanged();
  document.getElementById("promptSummaryText").textContent = sumPlaces().length ? wonText(sessions[0]) : "Attempt #" + sessions[0].id + (" | Efficiency: " + best + "% | Units: " + bp.finalUnits.length);
  document.getElementById("completionPrompt").classList.add("show");
  status.textContent = "Opened " + fileName + ": " + verdict + ".";
  const loose = why.reason === "OVERLAP" ? "overlap more than this run's overlap setting allows (units " + why.ids.join(" and ") + ")" : "cross the edge of the container (unit " + why.id + ")";
  if (why.reason === "OVERLAP" || why.reason === "OUTSIDE_CONTAINER") ask("Some units in this run " + loose + ". Clumping with its own tolerance, energy settling or another plugin can cause that. The steps were not replayed.", []);
  else if (a.ok === false) ask(/^hashes/.test(why.path) ? "This file does not match its own checksum, so it was changed or damaged after it was saved. The picture may not be what was saved."
    : "This file does not add up: what it claims differs from what its own steps give (" + String(why.path || why.reason).slice(0, 80) + "). Do not rely on it.", []);
  else if (a.ok === null) ask(why.reason === "MISSING_EVENT_LOG" ? "This file holds no steps, so only the final layout was checked: no overlaps, inside its container, and the stated efficiency is right. \"Rerun to check\" can check the rest."
    : why.reason === "PLUGIN_MISSING" ? "This run needs a plugin that is not loaded here (" + String(why.id).slice(0, 60) + "), so it was not checked." : "This run could not be fully checked here.", []);
}
function askRerun() {
  const bp = window.FDIP.kernel.getLastBlueprint();
  if (!bp || !runRecord || !runRecord.opened || busyWork()) return;
  const terms = (bp.seedExpression && bp.seedExpression.terms) || [], src = terms.map(t => t.name + " = " + t.source).join("   ");
  // Plain arithmetic is worked out without running anything as code, so there is nothing to ask (decided 2026-12-25).
  if (window.FDIP.kernel.rowsText(bp) || terms.every(t => { const p = window.FDIP.kernel.parseExpr(t.source); return p.ok && p.sameAsJs; })) return rerunCheck(bp);
  ask("This runs the file's own formula in your browser for " + bp.attempts.length + " attempts and compares every position. A formula is code: go on only if you trust where the file came from.   " + src,
    [["Run it", () => rerunCheck(bp)]]);
}
const rerunCheck = bp => withFileCheck("Rerunning...", async mine => {
  const done = await checkRun(bp, { mode: "recompute", allowSeedCode: true }, mine), status = document.getElementById("statusBanner");
  if (!done) { status.textContent = "Rerun stopped."; return; }
  const a = done.answer, why = a.firstMismatch || {};
  status.textContent = a.ok === true ? "Rerun matches: the same recipe gives the same run." : a.ok === false ? "Rerun differs from the file." : "The rerun could not settle it.";
  if (a.ok === false) ask("The rerun gave a different result (" + String(why.path || why.reason).slice(0, 80) + "). The file may be altered, or the engine or a plugin has changed since it was saved.", []);
  else if (a.ok === null) ask(why.reason === "PLUGIN_MISSING" ? "The rerun needs something that is not loaded here: " + String(why.id).slice(0, 60) + "." : NOTE_TEXT[a.warnings[a.warnings.length - 1]] || "The rerun could not be compared.", []);
});

// --- Sweep sets: many sweeps in a row, each with one or two things changed, then all of them compared.
// The set runs beside the page, one sweep at a time. Its plan and every finished run are kept in this browser, so it can be
// paused, closed and carried on later. A run cut short is simply run again: the same recipe always gives the same run.
const browserStore = (dbName) => ({                // IndexedDB, or memory when the browser has none or it is full
  mem: new Map(), db: undefined, full: false,
  open() {
    if (this.db === undefined) this.db = new Promise(done => {
      try {
        const r = indexedDB.open(dbName, 1);
        r.onupgradeneeded = () => r.result.createObjectStore("kv");
        r.onsuccess = () => done(r.result); r.onerror = r.onblocked = () => done(null);
      } catch (e) { done(null); }
    });
    return this.db;
  },
  async use(mode, work) {
    const db = await this.open();
    if (!db) throw new Error("no database");
    return new Promise((ok, fail) => { const t = db.transaction("kv", mode), r = work(t.objectStore("kv")); t.oncomplete = () => ok(r.result); t.onerror = t.onabort = () => fail(t.error || new Error("not stored")); });
  },
  async put(key, value) { try { await this.use("readwrite", s => s.put(value, key)); this.mem.delete(key); } catch (e) { this.full = true; this.mem.set(key, value); } },
  async get(key) { if (this.mem.has(key)) return this.mem.get(key); try { return await this.use("readonly", s => s.get(key)); } catch (e) { return undefined; } },
  async all(prefix) {                             // every value whose key starts like this
    let kept = []; try { kept = await this.use("readonly", s => s.getAll(IDBKeyRange.bound(prefix, prefix + "\uffff"))); } catch (e) {}
    return kept.concat(Array.from(this.mem.entries()).filter(([k]) => k.startsWith(prefix)).map(([, v]) => v));
  },
  async drop(keys) { keys.forEach(k => this.mem.delete(k)); try { await this.use("readwrite", s => { keys.forEach(k => s.delete(k)); return {}; }); } catch (e) {} },
  async clear() { this.mem.clear(); this.full = false; try { await this.use("readwrite", s => s.clear()); } catch (e) {} }
});
const setStore = browserStore("playced_sweep_sets");
let sweepSet = null, setWork = null, setPicked = [], setSort = null;      // the set, { stop, handle } while it runs, ticked runs, { by, down }

const forceParams = () => window.FDIP.kernel.createAttemptRunner({ stack: "legacy", container: null, config: { legacy: window.FDIP.kernel.requestFrom(Object.assign(readSettings(), { unit: "circle" })).config.legacy } }).stageParams;      // the same forces work on every shape

// Every set has its own name in the store, so two windows never write into each other's. Only the window that holds the
// lock may run a set, or put another one in its place.
const runKey = (set, i) => set.id ? "run/" + set.id + "/" + i : "run/" + i;       // sets from before 0.7.5.0 have no id
const newSetId = () => Array.from(crypto.getRandomValues(new Uint32Array(3)), v => v.toString(36)).join("");
async function withSetLock(work) {                // false when another window has it
  if (!navigator.locks) { await work(); return true; }
  return navigator.locks.request("playced-sweep-set", { ifAvailable: true }, async lock => { if (!lock) return false; await work(); return true; });
}
const SET_BUSY = "A sweep set is running in another window. Pause it there first; nothing was changed.";
// Puts `set` in the store in place of the last one, with its runs. False, and nothing touched, while another window runs one.
async function storeNewSet(set, runs) {
  pauseSet(); while (setWork) await new Promise(next => setTimeout(next, 20));
  return withSetLock(async () => { await setStore.clear(); for (const [i, t] of runs || []) await setStore.put(runKey(set, i), t); await setStore.put("set", set); });
}
// The stored set that a new one would wipe out, when it has finished runs that no file holds: { runs, elsewhere }, or null.
async function unsavedSet() {
  const kept = await setStore.get("set") || sweepSet, runs = kept ? (kept.rows || []).filter(Boolean).length : 0;
  return runs && !kept.saved ? { runs, elsewhere: !sweepSet || kept.id !== sweepSet.id } : null;
}
// What another window did to the stored set meanwhile: "same" (its finished runs are taken over), "gone", or that newer set.
async function meetStoredSet(set) {
  const kept = await setStore.get("set");
  if (!kept) return "gone";
  if (kept.id !== set.id || kept.made !== set.made) return kept;
  (kept.rows || []).forEach((r, i) => { if (r && !set.rows[i]) set.rows[i] = r; });
  Object.keys(kept.codes || {}).forEach(k => { if (set.codes[k] === undefined) set.codes[k] = kept.codes[k]; else if (set.codes[k] !== kept.codes[k]) set.mixed = true; });
  if (kept.mixed) set.mixed = true;
  return "same";
}

// What a set can vary. pick: a list to tick. range: from, to and how many values. Settings of installed plugins join by themselves.
const PARAM_NAMES = { "tc_clump_settle.clumpStrength": "Clumping strength", "tc_clump_settle.tolerance": "Clumping tolerance", "tc_clump_settle.pinSeed": "Clumping pins the first unit" };
const round = (v, digits) => +v.toFixed(digits === undefined ? 4 : digits);
function setAxes() {
  const now = readSettings(), params = forceParams(), forces = Object.keys(params), choices = key => window.FDIP.kernel.SETTINGS.find(d => d.key === key).choices;
  const range = (key, label, at, from, to, put, more) => Object.assign({ key, label, kind: "range", from: round(from), to: round(to), count: 5, now: at, put }, more), pick = (key, label, options, put) => ({ key, label, kind: "pick", options, put });
  const formulas = Object.keys(PRESETS).filter(k => Array.isArray(PRESETS[k])).map(k => ({ label: String(presetNames[k] || k).replace(/ \(.*/, ""), value: PRESETS[k].slice(0, 2) }));
  if (!formulas.some(f => now.mode === "rows" || f.value[0] === now.rExpr && f.value[1] === now.tExpr)) formulas.unshift({ label: "Formula in the sidebar", value: [now.rExpr, now.tExpr] });
  const list = [
    pick("formula", "Formula", formulas.concat({ label: "In rows", value: "rows" }), (s, v) => { s.rowsToo = false; if (v === "rows") { s.mode = "rows"; return; } s.rExpr = v[0]; s.tExpr = v[1]; if (s.mode === "rows") s.mode = "tangent"; }),
    range("targetN", "Target units", now.targetN, Math.max(1, now.targetN * 0.5), now.targetN * 1.5, (s, v) => { s.targetN = v; }, { whole: true, min: 1 }),
    pick("unit", "Unit shape", choices("unit").filter(o => o.value !== "custom" || now.unitCorners.length >= 3), (s, v) => { s.unit = v; }),
    ...(now.unit === "circle" ? [] : [pick("turn", "How units stand", choices("turn"), (s, v) => { s.turn = v; })]),
    range("r0", now.unit === "circle" ? "Unit radius" : "Unit size: " + window.FDIP.kernel.settingLabel({ key: "r0" }, now).toLowerCase(), now.r0, now.r0 * 0.75, now.r0 * 1.25, (s, v) => { const K = window.FDIP.kernel; Object.assign(s, K.withUnitSize(K.cleanSettings(s), v)); }, { min: 0.001, length: now.length }),
    ...(now.shape === "rectangle" ? [range("width", "Sheet width", now.width, now.width * 0.75, now.width * 1.25, (s, v) => { s.width = v; }, { min: 0.001, length: now.length }), range("height", "Sheet height", now.height, now.height * 0.75, now.height * 1.25, (s, v) => { s.height = v; }, { min: 0.001, length: now.length })] : []),
    ...(now.shape === "rectangle" ? [] : [range("R", "Container size", now.R, now.R * 0.75, now.R * 1.25, (s, v) => { if (s.shape === "custom") s.polygon = s.polygon.map(p => [p[0] * v / s.R, p[1] * v / s.R]); s.R = v; }, { min: 0.001, length: now.length })]),
    range("margin", "Edge margin", now.margin, now.margin, now.margin ? now.margin * 2 : now.r0 / 2, (s, v) => { s.margin = v; }, { min: 0, length: now.length }),
    range("offset", "First offset", 0, 0, 1, (s, v) => { s.offset = v; }),
    range("jitter", "Offset step", now.jitter, 0.05, 0.5, (s, v) => { s.jitter = v; }, { min: 0.001 }),
    range("overlap", (now.unit === "circle" ? "Overlap (+) or gap (-)" : "Gap (-)") + ", as a part of the unit " + (now.unit === "circle" ? "radius" : "size"), now.overlap.mode === "ratio" ? now.overlap.value : 0, -0.2, now.unit === "circle" ? 0.2 : 0, (s, v) => { s.overlap = v ? { mode: "ratio", value: v } : { mode: "none", value: 0 }; }, { min: -2, max: now.unit === "circle" ? 1 : 0 }),
    pick("shape", "Container shape", choices("shape").filter(o => o.value !== "custom" || now.polygon.length >= 3), (s, v) => { s.shape = v; }),
    pick("mode", "Placement", choices("mode"), (s, v) => { s.mode = v; s.rowsToo = false; }),
    pick("fill", "Gap filling", [{ label: "None", value: "none" }, { label: "Before and after the forces", value: "end" }, { label: "After every force", value: "each" }], (s, v) => { s.stepDown = v !== "none"; s.fillEach = v === "each"; })
  ];
  if (forces.length) list.push(pick("forces", "Settling", [{ label: "None", value: [] }].concat(forces.map(id => ({ label: id === "tc_clump_settle" ? "Clumping" : id, value: [id] })), forces.length > 1 ? [{ label: "All", value: forces }] : []), (s, v) => { s.forces = v; }));
  forces.forEach(id => Object.keys(params[id]).forEach(k => {
    const v = params[id][k], label = PARAM_NAMES[id + "." + k] || id + ": " + k, put = (s, x) => { s.params[id] = Object.assign({}, s.params[id], { [k]: x }); };
    if (typeof v === "number") list.push(range("param:" + id + "." + k, label, v, v > 0 && v <= 1 ? 0 : v ? v * 0.5 : 0, v > 0 && v <= 1 ? 1 : v ? v * 1.5 : 1, put));
    if (typeof v === "boolean") list.push(pick("param:" + id + "." + k, label, [{ label: "On", value: true }, { label: "Off", value: false }], put));
  }));
  return { now, params, list, lack: window.FDIP.kernel.checkSettings(rawSettings()) };
}
const SET_MOST = { values: 1000, runs: 10000, attempts: 100000 };       // a slip of the finger must not freeze the page
const axisUnit = axis => axis.length === "mm" ? window.FDIP.kernel.LENGTH_UNITS[unitShown || "mm"] : { label: "", per: 1 };
function rangeValues(axis, from, to, count) {
  const out = new Set();
  for (let i = 0; i < count; i++) { const v = count === 1 ? from : from + (to - from) * i / (count - 1); out.add(axis.whole ? Math.round(v) : round(v)); }
  const u = axisUnit(axis); return Array.from(out).map(v => ({ label: u.label ? window.FDIP.kernel.lengthText(v, "mm", unitPref()) : String(v), value: v }));
}
const setTotal = () => sweepSet.axes.reduce((n, a) => n * a.values.length, 1), setDone = () => sweepSet.rows.filter(Boolean).length;
const setChoice = i => sweepSet.axes.length > 1 ? [Math.floor(i / sweepSet.axes[1].values.length), i % sweepSet.axes[1].values.length] : [i];      // the first factor changes slowest
const setName = i => setChoice(i).map((k, a) => sweepSet.axes[a].short + " " + sweepSet.axes[a].values[k].label).join(", ");

// The figures of one finished run, always read from its Blueprint.
// A run that was stopped holds fewer attempts than were asked for. Everything that names or compares runs asks here.
const stoppedEarly = bp => { const s = window.FDIP.kernel.summarizeRun(bp), of = s && s.asked ? s.asked.attempts : null; return of !== null && bp.attempts.length < of ? { done: bp.attempts.length, of } : null; };
function setRow(bp, ms) {
  const win = bp.winner ? bp.attempts.find(a => a.index === bp.winner.attemptIndex) : null, c = bp.winner && bp.winner.container, num = v => typeof v === "number" && isFinite(v) ? v : null;
  const fillers = bp.unitMeta.filter(m => m.role === "filler").length, halted = bp.attempts.length > 0 && bp.attempts.every(a => a.status === "halted");
  const s = window.FDIP.kernel.summarizeRun(bp), lost = s && s.steps ? s.steps.unusable : 0, spacing = win && bp.eventLog.embedded && bp.eventLog.events.some(e => e.type === "note" && e.attempt === win.index && e.data.code === "SPACING_NOT_APPLIED");
  const error = halted ? "The formula failed" : bp.status === "infeasible" ? "No size fits" : lost && !s.steps.placed ? "The formula gave no usable position" : !bp.finalUnits.length ? "Not even one unit fits" : null;
  const remark = error ? null : lost ? "The formula gave no usable position for " + lost + " of " + (s.steps.placed + s.steps.skipped) + " steps" : spacing ? "The spacing set in Tolerance & Clumping could not be made" : null;
  return { error, remark, eff: num(bp.metrics.core.density), full: bp.finalUnits.length - fillers, fillers, size: c && c.params ? num(c.params.R) : null,
    offset: win ? num((win.spec.overrides || {}).offset) : null, attempts: bp.attempts.length, ms: num(ms), hash: bp.hashes.result };
}
async function playSet() {
  if (setWork || !sweepSet || sweepSet.viewOnly) return;
  const mine = setWork = { stop: false, handle: null }, set = sweepSet, K = window.FDIP.kernel;
  let instead = "";
  const go = async () => {
    const kept = await meetStoredSet(set);
    if (typeof kept === "object") { sweepSet = kept; sweepSet.at = null; setPicked = []; instead = "Another window put a newer set in its place, so that one is shown now."; return; }
    const axes = setAxes().list, total = setTotal(), app = (window.FDIP_ABOUT || {}).version || "";
    if (set.app !== app) set.mixed = true;
    for (let i = 0; i < total && !mine.stop; i++) {
      if (set.rows[i]) continue;
      set.at = i; showSet();
      await new Promise(next => setTimeout(next, 30));              // let the page answer between runs
      if (mine.stop) break;
      const s = JSON.parse(JSON.stringify(set.base)), t0 = performance.now();
      let row, text = null;
      try {
        setChoice(i).forEach((k, a) => { const axis = axes.find(x => x.key === set.axes[a].key); if (!axis) throw new Error(set.axes[a].label + " belongs to a plugin that is not loaded"); axis.put(s, set.axes[a].values[k].value); });
        mine.handle = K.runPipeline(Object.assign(K.requestFrom(s), { background: true }));
        const out = await mine.handle.result;
        if (mine.stop || out.status === "cancelled") break;
        if (!out.blueprint) throw new Error("no result");
        row = setRow(out.blueprint, performance.now() - t0);
        out.blueprint.constraintStack.forEach(e => { if (set.codes[e.id] === undefined) set.codes[e.id] = e.codeHash; else if (set.codes[e.id] !== e.codeHash) set.mixed = true; });
        text = K.exportBlueprint(out.blueprint, { attempts: "winner" });
      } catch (e) { if (mine.stop) break; row = { error: String(e && e.message || e).slice(0, 200), eff: null, full: 0, fillers: 0, size: null, offset: null, attempts: 0, ms: null, hash: null }; }
      if (sweepSet !== set) return;                                 // replaced while it ran
      if (text) await setStore.put(runKey(set, i), text);
      set.rows[i] = row;
      await setStore.put("set", set);
    }
  };
  try {
    if (!await withSetLock(go)) sayInSet("A sweep set is already running in another window.");
  } catch (e) { console.error("Sweep set stopped:", e); sayInSet("The set stopped: " + e.message); }
  finally { set.at = null; if (setWork === mine) setWork = null; showSet(); if (instead) sayInSet(instead); }
}
function pauseSet() { if (setWork) { setWork.stop = true; if (setWork.handle) setWork.handle.cancel(); } }
function sayInSet(text) { document.getElementById("setStatus").textContent = text; }

// --- The planner
function axisEditor(slot, plan) {
  const box = document.getElementById("setAxis" + slot), key = document.getElementById("setPick" + slot).value, axis = plan.list.find(a => a.key === key);
  box.replaceChildren(); box._axis = axis || null;
  if (!axis) return;
  if (axis.kind === "pick") {
    axis.options.forEach((o, i) => { const l = el("label", undefined, "display:inline-flex; gap:5px; align-items:center; margin:2px 12px 2px 0;"), c = el("input"); c.type = "checkbox"; c.checked = true; c.dataset.at = String(i); l.append(c, el("span", o.label)); box.appendChild(l); });
    return;
  }
  const u = axisUnit(axis), here = v => u.per === 1 ? v : round(v / u.per);
  [["from", "From", axis.whole ? Math.round(axis.from) : here(axis.from)], ["to", "to", axis.whole ? Math.round(axis.to) : here(axis.to)], ["count", "in", axis.count]].forEach(([id, label, v]) => {
    const l = el("label", undefined, "display:inline-flex; gap:6px; align-items:center; margin:2px 8px 2px 0;"), n = el("input", undefined, "width:84px;");
    n.type = "number"; n.step = id === "count" || axis.whole ? "1" : "any"; n.value = String(v); n.dataset.part = id; if (id === "count") n.min = "1";
    l.append(el("span", label), n); if (id === "count") l.append(el("span", "values"));
    box.appendChild(l);
  });
  box.appendChild(el("span", (u.label ? u.label + ". " : "") + "Now " + (u.label ? window.FDIP.kernel.lengthText(axis.now, "mm", unitPref()) : axis.now), "color:var(--muted); font-size:12px;"));
}
function readAxis(slot) {                         // { axis, values } or a sentence that says what is missing
  const box = document.getElementById("setAxis" + slot), axis = box._axis;
  if (!axis) return null;
  if (axis.kind === "pick") { const values = Array.from(box.querySelectorAll("input:checked")).map(c => axis.options[+c.dataset.at]); return values.length ? { axis, values } : "Tick at least one " + axis.label.toLowerCase() + "."; }
  const per = axisUnit(axis).per, part = id => parseFloat(box.querySelector('[data-part="' + id + '"]').value), from = part("from") * per, to = part("to") * per, count = Math.floor(part("count"));
  if (!isFinite(from) || !isFinite(to) || !(count >= 1)) return axis.label + " needs a first value, a last value and how many.";
  const low = Math.min(from, to), high = Math.max(from, to);
  if (axis.min !== undefined && low < axis.min || axis.max !== undefined && high > axis.max) return axis.label + " must be " + (axis.min !== undefined ? axis.min + " or more" : "") + (axis.max !== undefined ? " and at most " + axis.max : "") + ".";
  if (count > SET_MOST.values) return axis.label + " can have at most " + SET_MOST.values.toLocaleString("en-US") + " values in one set.";
  return { axis, values: rangeValues(axis, from, to, count) };
}
let setPlan = null;
function readPlan() {
  const attempts = Math.floor(parseFloat(document.getElementById("setAttempts").value)), parts = [readAxis(1), readAxis(2)].filter(Boolean), wrong = parts.find(p => typeof p === "string");
  if (wrong) return wrong;
  if (!parts.length) return "Choose what to change.";
  const varied = parts.flatMap(p => p.axis.key === "formula" ? ["rExpr", "tExpr", "mode"] : [p.axis.key]), lack = setPlan.lack.find(x => !varied.includes(x.key));
  if (lack) return lack.message + " Set it in the sidebar first" + (setPlan.list.some(a => a.key === lack.key || a.key === "formula" && /Expr$/.test(lack.key)) ? ", or change it in this set." : ".");
  if (!(attempts >= 1)) return "Attempts per run must be 1 or more.";
  if (attempts > SET_MOST.attempts) return "A run can have at most " + SET_MOST.attempts.toLocaleString("en-US") + " attempts.";
  const runs = parts.reduce((n, p) => n * p.values.length, 1);
  if (runs > SET_MOST.runs) return "That makes " + runs.toLocaleString("en-US") + " runs. One set holds up to " + SET_MOST.runs.toLocaleString("en-US") + ", so split it into several sets.";
  return { parts, attempts, runs };
}
function describePlan() {
  const p = readPlan(), fit = setPlan.now.solveMode === "fit";
  document.getElementById("setCount").textContent = typeof p === "string" ? p : p.runs + (p.runs === 1 ? " run" : " runs") + (fit ? ", each finding its smallest container." : " of " + p.attempts + (p.attempts === 1 ? " attempt." : " attempts each."));
  document.getElementById("setStart").disabled = typeof p === "string";
}
function openPlanner() {
  setPlan = setAxes();
  [1, 2].forEach(slot => {
    const pick = document.getElementById("setPick" + slot), was = pick.value;
    pick.replaceChildren(...(slot === 2 ? [["", "Nothing else"]] : []).concat(setPlan.list.map(a => [a.key, a.label])).map(([v, t]) => { const o = el("option", t); o.value = v; return o; }));
    if (Array.from(pick.options).some(o => o.value === was)) pick.value = was;
    axisEditor(slot, setPlan);
  });
  document.getElementById("setAttempts").value = String(setPlan.now.attempts);
  document.getElementById("setPlanner").hidden = false; document.getElementById("setResults").hidden = true;
  document.getElementById("setBack").hidden = !sweepSet;
  sayInSet(""); describePlan();
}
async function startSet() {
  const p = readPlan();
  if (typeof p === "string") return;
  if (p.parts.length === 2 && p.parts[0].axis.key === p.parts[1].axis.key) { sayInSet("Both factors are the same. Choose two different ones."); return; }
  if (window.FDIP.kernel.getEngine() !== "v2") { sayInSet("Sweep sets need the main engine."); return; }
  const start = async () => {
    const base = Object.assign({}, setPlan.now, { attempts: p.attempts, params: setPlan.params });
    const next = { v: 1, id: newSetId(), made: new Date().toISOString(), app: (window.FDIP_ABOUT || {}).version || "", base, axes: p.parts.map(x => ({ key: x.axis.key, label: x.axis.label, short: x.axis.kind === "pick" ? "" : x.axis.label.split(",")[0], kind: x.axis.kind, values: x.values })), rows: [], codes: {}, mixed: false, at: null };
    if (!await storeNewSet(next)) { sayInSet(SET_BUSY); return; }
    sweepSet = next; setPicked = []; setSort = null;
    showSet(); playSet();
  };
  const last = await unsavedSet();
  if (last) {
    const box = document.getElementById("setStatus"), yes = el("button", "Replace it"), no = el("button", "Keep it");
    yes.type = no.type = "button"; yes.style.marginLeft = no.style.marginLeft = "8px";
    yes.addEventListener("click", () => { box.textContent = ""; start(); }); no.addEventListener("click", () => { box.textContent = ""; showSet(); });
    box.replaceChildren(el("span", "This replaces the last set" + (last.elsewhere ? ", made in another window" : "") + " (" + last.runs + " finished runs). Save it first" + (last.elsewhere ? " in that window" : "") + " if you want to keep it."), yes, no);
    return;
  }
  await start();
}

// --- The results
const SET_COLUMNS = { eff: "Efficiency", full: "Full-size units", fillers: "Small fillers", size: "Container size", offset: "Best offset" };
const SET_COLORS = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"];
const setValue = (row, by) => by === "eff" ? (row.eff === null ? "none" : (row.eff * 100).toFixed(2) + "%") : row[by] === null ? "none" : by === "size" && sweepSet.base.length === "mm" ? sizeSays(row[by], sweepSet.base) : String(round(row[by], 2));
function spanText(ms) { const m = Math.round(ms / 60000); return ms < 90000 ? Math.max(1, Math.round(ms / 1000)) + " seconds" : m < 90 ? m + " minutes" : (ms / 3600000).toFixed(1) + " hours"; }
function setBest() { let best = -1; sweepSet.rows.forEach((r, i) => { if (r && !r.error && !r.unsure && r.eff !== null && (best < 0 || r.eff > sweepSet.rows[best].eff)) best = i; }); return best; }
function showSet() {
  const btn = document.getElementById("sweepSetBtn");
  btn.textContent = "Sweep set" + (sweepSet && !sweepSet.viewOnly && setDone() < setTotal() ? " (" + setDone() + "/" + setTotal() + (setWork ? "" : ", paused") + ")" : "");
  if (!sweepSet || !document.getElementById("setModal").classList.contains("open")) return;
  document.getElementById("setPlanner").hidden = true; document.getElementById("setResults").hidden = false;
  const total = setTotal(), done = setDone(), left = total - done, timed = sweepSet.rows.filter(r => r && r.ms), best = setBest(), play = document.getElementById("setPlay");
  play.hidden = !left || !!sweepSet.viewOnly; play.textContent = setWork ? "Pause" : done ? "Resume" : "Start";
  document.getElementById("setBar").max = total; document.getElementById("setBar").value = done;
  document.getElementById("setProgress").textContent = done + " of " + total + " runs done" + (setWork && sweepSet.at !== null ? ". Now: " + setName(sweepSet.at) : left && !sweepSet.viewOnly ? ". Paused" : "") +
    (left && timed.length && !sweepSet.viewOnly ? ". About " + spanText(timed.reduce((m, r) => m + r.ms, 0) / timed.length * left) + " left" : "") + ".";
  const say = [];
  if (best >= 0) say.push("Most efficient" + (left ? " so far" : "") + ": " + setName(best) + ", " + setValue(sweepSet.rows[best], "eff") + ".");
  const odd = sweepSet.rows.filter(r => r && r.remark).length;
  if (odd) say.push(odd + (odd === 1 ? " run is" : " runs are") + " marked ! because something was left out; hold the pointer over the mark to see what.");
  if (sweepSet.mixed) say.push("PlayCED or a plugin changed while this set was under way, so its runs may not compare fairly.");
  if (sweepSet.viewOnly) {
    const bad = sweepSet.rows.filter(r => r && r.error && !r.hash).length, unsure = sweepSet.rows.filter(r => r && r.unsure).length, runs = n => n + (n === 1 ? " run" : " runs");
    if (bad) say.push(runs(bad) + " could not be used; the table says why.");
    if (unsure) say.push(runs(unsure) + " could not be fully checked (marked ?), because the file leaves out the steps.");
  }
  if (setStore.full) say.push("This browser would not store every run. They stay only while this window is open, so save the set.");
  document.getElementById("setSummary").textContent = say.join(" ");
  document.getElementById("setSave").disabled = !done;
  drawSetChart(); drawSetTable();
}
function drawSetTable() {
  const box = document.getElementById("setTable"), t = el("table", undefined, "width:100%; border-collapse:collapse; font-size:12px;"), axes = sweepSet.axes, best = setBest(), css = "padding:4px 6px; border-bottom:1px solid var(--border); text-align:";
  const cols = Object.keys(SET_COLUMNS).filter(k => k !== "size" || sweepSet.base.solveMode === "fit"), head = el("tr"), by = setSort && setSort.by;
  head.appendChild(el("th", "", css + "left;"));
  axes.map((a, k) => ["axis" + k, a.label.split(",")[0]]).concat(cols.map(k => [k, SET_COLUMNS[k]])).forEach(([k, label]) => {
    const th = el("th", undefined, css + (k.startsWith("axis") ? "left;" : "right;")), b = el("button", label + (by === k ? (setSort.down ? " \u25bc" : " \u25b2") : ""), "background:none; border:none; padding:0; font-size:12px; color:inherit; cursor:pointer;");
    b.type = "button"; b.addEventListener("click", () => { setSort = by === k ? { by: k, down: !setSort.down } : { by: k, down: !k.startsWith("axis") }; drawSetTable(); });
    th.setAttribute("aria-sort", by === k ? (setSort.down ? "descending" : "ascending") : "none"); th.appendChild(b); head.appendChild(th);
  });
  head.appendChild(el("th", "", css + "right;")); t.appendChild(head);
  let rows = sweepSet.rows.map((r, i) => ({ r, i })).filter(x => x.r);
  const at = x => by.startsWith("axis") ? setChoice(x.i)[+by.slice(4)] : x.r[by] === null ? -Infinity : x.r[by];
  if (setSort) rows.sort((a, b) => (setSort.down ? -1 : 1) * (at(a) - at(b)) || a.i - b.i);
  rows.forEach(({ r, i }) => {
    const tr = el("tr"), tick = el("input"), first = el("td", undefined, css + "left;"), last = el("td", undefined, css + "right; white-space:nowrap;");
    if (i === best) tr.style.background = "var(--good-ground)";
    tick.type = "checkbox"; tick.checked = setPicked.includes(i); tick.disabled = !r.hash; tick.setAttribute("aria-label", "Pick " + setName(i));
    tick.addEventListener("change", () => { setPicked = tick.checked ? setPicked.concat(i).slice(-2) : setPicked.filter(x => x !== i); drawSetTable(); });
    first.appendChild(tick); tr.appendChild(first);
    setChoice(i).forEach((k, a) => tr.appendChild(el("td", axes[a].values[k].label, css + "left;")));
    if (r.error) { const td = el("td", r.error, css + "left; color:var(--warn);"); td.colSpan = cols.length; tr.appendChild(td); } else cols.forEach((k, c) => { const td = el("td", setValue(r, k) + (r.unsure && c === 0 ? " ?" : ""), css + "right;"); if (r.remark && c === 0) { const m = el("span", " !", "color:var(--warn); font-weight:700; cursor:help;"); m.title = r.remark; m.setAttribute("role", "img"); m.setAttribute("aria-label", r.remark); td.appendChild(m); } tr.appendChild(td); });
    if (r.hash) { const b = el("button", "Show", "padding:2px 8px; font-size:11px;"); b.type = "button"; b.setAttribute("aria-label", "Show " + setName(i)); b.addEventListener("click", () => showSetRun(i)); last.appendChild(b); }
    tr.appendChild(last); t.appendChild(tr);
  });
  box.replaceChildren(t);
  const c = document.getElementById("setCompare"); c.disabled = setPicked.length !== 2; c.textContent = setPicked.length === 2 ? "Compare the two ticked runs" : "Tick two runs to compare them";
}
// One line per value of the second factor. Numbers sit at their true distance; anything else is evenly spaced dots.
function drawSetChart() {
  const svg = document.getElementById("setChart"), key = document.getElementById("setLegend"), by = document.getElementById("setMeasure").value, NS = "http://www.w3.org/2000/svg", W = Math.max(280, svg.clientWidth || 700), H = 220;
  const [A, B] = sweepSet.axes, L = 52, R = 14, T = 12, Btm = 40, points = [];
  sweepSet.rows.forEach((r, i) => { if (r && !r.error && r[by] !== null) { const c = setChoice(i); points.push({ i, x: c[0], s: B ? c[1] : 0, y: by === "eff" ? r.eff * 100 : r[by] }); } });
  const add = (tag, at, text) => { const e = document.createElementNS(NS, tag); Object.keys(at).forEach(k => e.setAttribute(k, at[k])); if (text !== undefined) e.textContent = text; svg.appendChild(e); return e; };
  svg.replaceChildren(); key.replaceChildren(); svg.setAttribute("viewBox", "0 0 " + W + " " + H);
  svg.style.display = points.length > 1 ? "block" : "none";
  if (points.length < 2) return;
  const ys = points.map(p => p.y); let lo = Math.min(...ys), hi = Math.max(...ys); const pad = (hi - lo) * 0.12 || Math.max(1, Math.abs(hi) * 0.05); lo -= pad; hi += pad;
  const n = A.values.length, number = A.kind === "range", xs = A.values.map(v => v.value), x0 = number ? Math.min(...xs) : 0, x1 = number ? Math.max(...xs) : n;
  const px = k => number ? (x1 > x0 ? L + 8 + (xs[k] - x0) / (x1 - x0) * (W - L - R - 16) : (W + L) / 2) : L + (k + 0.5) / n * (W - L - R), py = v => T + (hi - v) / (hi - lo) * (H - T - Btm);
  const many = B && B.values.length > SET_COLORS.length, best = setBest() >= 0 && B ? setChoice(setBest())[1] : 0, color = s => many ? (s === best ? SET_COLORS[0] : "var(--soft)") : SET_COLORS[s];
  for (let g = 0; g <= 4; g++) { const v = lo + (hi - lo) * g / 4; add("line", { x1: L, x2: W - R, y1: py(v), y2: py(v), stroke: "var(--edge-soft)", "stroke-width": 1 }); add("text", { x: L - 6, y: py(v) + 4, "text-anchor": "end", fill: "var(--soft)", "font-size": 11 }, by === "eff" ? v.toFixed(hi - lo < 4 ? 1 : 0) + "%" : String(round(v, hi - lo < 4 ? 1 : 0))); }
  const every = Math.ceil(n / Math.max(1, Math.floor((W - L) / (number ? 60 : 96))));
  A.values.forEach((v, k) => { if (k % every === 0) add("text", { x: px(k), y: H - Btm + 16, "text-anchor": "middle", fill: "var(--soft)", "font-size": 11 }, v.label.length > 14 ? v.label.slice(0, 13) + "\u2026" : v.label); });
  add("text", { x: (W + L) / 2, y: H - 6, "text-anchor": "middle", fill: "var(--pale)", "font-size": 12 }, A.label);
  (B ? B.values : [null]).forEach((v, s) => {
    const mine = points.filter(p => p.s === s).sort((a, b) => px(a.x) - px(b.x));
    if (number && mine.length > 1) add("polyline", { points: mine.map(p => px(p.x) + "," + py(p.y)).join(" "), fill: "none", stroke: color(s), "stroke-width": 2 });
    mine.forEach(p => { const c = add("circle", { cx: px(p.x), cy: py(p.y), r: 5, fill: color(s), stroke: "var(--deep)", "stroke-width": 2 }); const t = document.createElementNS(NS, "title"); t.textContent = setName(p.i) + ": " + setValue(sweepSet.rows[p.i], by); c.appendChild(t); });
    if (B && (!many || s === best)) { const k = el("span", undefined, "display:inline-flex; align-items:center; gap:5px;"); k.append(el("span", "", "width:10px; height:10px; border-radius:50%; background:" + color(s) + ";"), el("span", (many ? "Best: " : "") + (B.kind === "range" ? B.label.split(",")[0] + " " : "") + v.label)); key.appendChild(k); }
  });
  if (many) key.appendChild(el("span", "The others are grey; the table names them.", "color:var(--muted);"));
}
async function setRun(i) {
  const text = await setStore.get(runKey(sweepSet, i)), res = text ? window.FDIP.kernel.importBlueprint(text) : null;
  if (!res || !res.ok) { sayInSet("That run is no longer stored in this browser."); return null; }
  return res.blueprint;
}
async function showSetRun(i) {
  if (busyWork()) { sayInSet("Stop the sweep on the main screen first."); return; }
  const bp = await setRun(i), name = setName(i);
  if (!bp) return;
  document.getElementById("setModal").classList.remove("open");
  await withFileCheck("Opening " + name + "...", async mine => { const done = await checkRun(bp, { mode: "fold" }, mine); if (done) { showOpenedRun(bp, done, name); rememberRun(bp, name); } else document.getElementById("statusBanner").textContent = "Opening stopped."; });
}
async function compareSetRuns() {
  const [a, b] = setPicked.slice().sort((x, y) => x - y), one = await setRun(a), two = one && await setRun(b);
  if (!two) return;
  document.getElementById("compareWith").style.display = "none"; document.getElementById("compareStatus").textContent = "";
  document.getElementById("compareModal").classList.add("open");
  showComparison({ bp: one, name: setName(a) }, { bp: two, name: setName(b) });
}
const csvCell = v => { let t = v === null || v === undefined ? "" : String(v); if (typeof v === "string" && /^[=+\-@\t]/.test(t)) t = "'" + t; return /[",\r\n]/.test(t) ? '"' + t.replace(/"/g, '""') + '"' : t; };
async function saveSet() {
  const btn = document.getElementById("setSave"), set = sweepSet, rows = set.rows.map((r, i) => ({ r, i })).filter(x => x.r), files = i => "runs/" + String(i + 1).padStart(String(setTotal()).length, "0") + ".json";
  btn.disabled = true; sayInSet("Packing " + rows.length + " runs...");
  try {
    const kept = [];
    for (const x of rows) if (x.r.hash && await setStore.get(runKey(set, x.i)) !== undefined) kept.push(x.i);
    const gone = rows.filter(x => x.r.hash).length - kept.length;
    const plan = { kind: "playced.sweepset", schemaVersion: 1, made: set.made, app: set.app, mixed: !!set.mixed, solveMode: set.base.solveMode, axes: set.axes.map(a => ({ key: a.key, label: a.label, short: a.short, kind: a.kind, values: a.values })), runs: rows.map(({ r, i }) => ({ index: i, file: kept.includes(i) ? files(i) : null, error: r.error || (r.hash && !kept.includes(i) ? "This run was no longer stored when the set was saved" : null), ms: r.ms })) };
    const csv = [["run"].concat(set.axes.map(a => a.label), ["efficiency", "full_size_units", "small_fillers", "container_size" + (set.base.length === "mm" ? "_mm" : ""), "best_offset", "attempts", "error", "remark"])].concat(rows.map(({ r, i }) => [i + 1].concat(setChoice(i).map((k, a) => set.axes[a].kind === "range" ? set.axes[a].values[k].value : set.axes[a].values[k].label), [r.eff, r.full, r.fillers, r.size, r.offset, r.attempts, r.error, r.remark || null])));
    const blob = await makeZip([["sweep-set.json", JSON.stringify(plan)], ["results.csv", "\ufeff" + csv.map(l => l.map(csvCell).join(",")).join("\r\n") + "\r\n"], ["README.txt", "A PlayCED sweep set.\r\n\r\nresults.csv opens in any spreadsheet. Each file in runs/ is one saved run:\r\nits settings, its layout, and the steps of its best attempt. The other attempts keep their results only.\r\nTo look at the whole set again, start PlayCED, press \"Open run\" and choose this zip. Opening runs no formula.\r\nhttps://github.com/Zeflrur/PlayCED\r\n"]]
      .concat(kept.map(i => [files(i), () => setStore.get(runKey(set, i))])));
    const name = saveFile("playced-sweep-set-" + set.made.slice(0, 10) + ".zip", blob);
    set.saved = !gone && set.rows.filter(Boolean).length === set.axes.reduce((n, x) => n * x.values.length, 1);
    if (!setWork && await meetStoredSet(set) === "same") await setStore.put("set", set);       // never over another window's set
    sayInSet("Saved " + name + " (" + sizeText(blob.size) + ")." + (gone ? " " + gone + (gone === 1 ? " run is" : " runs are") + " not in it: this browser no longer stores " + (gone === 1 ? "it" : "them") + ", because another window started a newer set or the storage was full. The figures are in results.csv." : ""));
  } catch (e) { sayInSet("Not saved: " + e.message); }
  btn.disabled = false;
}
// A saved set comes back for looking and comparing. It is not resumed: that would run formulas from the file.
async function openSetFile(entries, fileName) {
  const find = name => entries.find(e => e.name === name), planFile = find("sweep-set.json"), refuse = () => { throw new FileProblem("This sweep set is damaged or not one PlayCED can read."); };
  if (planFile.size > 5e6) refuse();
  let p; try { p = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(await planFile.read())); } catch (e) { refuse(); }
  const isText = v => typeof v === "string" && v.length <= 500, whole = v => Number.isInteger(v) && v >= 0;
  if (!p || p.kind !== "playced.sweepset" || p.schemaVersion !== 1 || !Array.isArray(p.axes) || p.axes.length < 1 || p.axes.length > 2 || !Array.isArray(p.runs)) refuse();
  const axes = p.axes.map(a => {
    if (!a || !isText(a.label) || !isText(a.key) || !["pick", "range"].includes(a.kind) || !Array.isArray(a.values) || !a.values.length || !a.values.every(v => v && isText(v.label) && (a.kind === "pick" || typeof v.value === "number" && isFinite(v.value)))) refuse();
    return { key: a.key, label: a.label, short: isText(a.short) ? a.short : "", kind: a.kind, values: a.values.map(v => ({ label: v.label, value: a.kind === "range" ? v.value : null })) };
  });
  if (new Set(p.runs.map(r => r && r.index)).size !== p.runs.length) refuse();        // two runs for one place
  const total = axes.reduce((n, a) => n * a.values.length, 1), rows = [], texts = new Map(), K = window.FDIP.kernel;
  const bytes = p.runs.reduce((n, r) => { const f = r && isText(r.file) ? find(r.file) : null; return n + (f ? f.size : 0); }, 0);
  const load = async mine => {
    for (const r of p.runs) {
      if (mine.stop) return false;
      if (!r || !whole(r.index) || r.index >= total) refuse();
      const f = isText(r.file) ? find(r.file) : null, blank = { error: isText(r.error) ? r.error : "This run is missing from the file", eff: null, full: 0, fillers: 0, size: null, offset: null, attempts: 0, ms: null, hash: null };
      if (!f) { rows[r.index] = blank; continue; }
      let text; try { text = new TextDecoder("utf-8", { fatal: true }).decode(await f.read()); } catch (e) { rows[r.index] = Object.assign(blank, { error: "This run's file is damaged" }); continue; }
      const res = K.importBlueprint(text);
      if (!res.ok) { rows[r.index] = Object.assign(blank, { error: "This run's file is damaged" }); continue; }
      const done = await checkRun(res.blueprint, { mode: "fold" }, mine);       // the same replay as for a single opened run
      if (!done) return false;
      if (done.answer.ok === false) { rows[r.index] = Object.assign(blank, { error: "This run does not match its own record, so its results are not shown" }); continue; }
      rows[r.index] = Object.assign(setRow(res.blueprint, r.ms), { unsure: done.answer.ok !== true }); texts.set(r.index, text);
      document.getElementById("statusBanner").textContent = "Opening " + fileName + ": run " + texts.size + " of " + p.runs.length;
      await new Promise(next => setTimeout(next, 0));
    }
    return true;
  };
  const put = () => withFileCheck("Opening " + fileName + "...", async mine => {
    if (!await load(mine)) { document.getElementById("statusBanner").textContent = "Opening stopped."; return; }
    const next = { v: 1, id: newSetId(), made: isText(p.made) ? p.made : "", app: isText(p.app) ? p.app : "", base: { solveMode: p.solveMode === "fit" ? "fit" : "manual" }, axes, rows, codes: {}, mixed: p.mixed === true, at: null, viewOnly: true, saved: true };
    if (!await storeNewSet(next, texts)) { document.getElementById("statusBanner").textContent = SET_BUSY; return; }
    sweepSet = next; setPicked = []; setSort = null;
    document.getElementById("statusBanner").textContent = "Opened " + fileName + ": a set of " + rows.filter(Boolean).length + " runs.";
    openSetWindow();
  });
  const warn = [];
  const last = await unsavedSet();
  if (last) warn.push("This replaces the sweep set in this browser (" + last.runs + " finished runs" + (last.elsewhere ? ", made in another window" : "") + "), which is not saved.");
  if (bytes > ASK_SIZE) warn.push("It is " + sizeText(bytes) + " unpacked, so opening it can take a while.");
  return warn.length ? () => ask(warn.join(" "), [["Open it", put]]) : put;
}
function openSetWindow() {
  document.getElementById("setModal").classList.add("open");
  if (sweepSet) { sayInSet(sweepSet.viewOnly ? "Opened from a file: look, compare and show its runs. It cannot be resumed." : ""); showSet(); } else openPlanner();
}

// --- Run history (roadmap U.14). Every sweep is kept in this browser: its settings, how it ended, and the finished run
// itself, packed. Each one has its own place in the store, so windows never write over each other. Nothing is ever thrown away
// by itself; what a person takes away can be brought back until the page has been closed for a day.
const historyStore = browserStore("playced_run_history"), WINDOW_ID = newSetId(), KEEP_KEY = "playced_keep_runs_v1", TRASH_MS = 24 * 3600 * 1000, ATTEMPTS_LISTED = 300;
const forceControls = new Map();           // stage id -> { params(), setParams?, plugin }
let history_ = [], nowRun = null, historyOn = true, historyPicked = [], historyOpen = null, historyShown = 40;      // history_: newest first
try { historyOn = localStorage.getItem(KEEP_KEY) !== "0"; } catch (e) {}
if (navigator.locks) navigator.locks.request("playced-window-" + WINDOW_ID, () => new Promise(() => {}));      // held while this window lives, so others can tell a running sweep from a cut-off one
const kept = () => history_.filter(e => !e.gone), lastKept = () => kept().find(e => e.packed) || null;
const jsonCopy = v => JSON.parse(JSON.stringify(v)), putRun = e => historyStore.put("e/" + e.id, e);
// A star, a name, or taking away. Another window may have finished this run meanwhile, so its newest form is read first.
async function changeRun(e, change) {
  const now = await historyStore.get("e/" + e.id);
  Object.assign(e, now ? marksOf(now, e) : {}, change); await putRun(e);
}
// What a stored entry can tell this window: everything about another window's run, only the marks people gave one of its own.
const marksOf = (now, e) => e.win === WINDOW_ID ? { star: now.star, name: now.name, gone: now.gone } : now;
const smallPicture = bp => { try { const pic = PLAYCED_DRAW.fromRun(bp), c = document.createElement("canvas"); if (!pic) return null; c.width = c.height = 96; PLAYCED_DRAW.layout(c, pic, { fill: 0.48, background: C("paper") }); return c.toDataURL("image/webp", 0.8); } catch (e) { return null; } };
const paramsOf = bp => { const out = {}, own = Object.values((bp.config.legacy || {}).stages || {}); (bp.constraintStack || []).forEach(s => { if (!own.includes(s.id) && s.paramsDeclared && s.params) out[s.id] = jsonCopy(s.params); }); return out; };
const packText = async text => typeof CompressionStream === "function" ? new Response(new Blob([text]).stream().pipeThrough(new CompressionStream("gzip"))).blob() : new Blob([text]);
async function unpackText(blob) {
  const head = new Uint8Array(await blob.slice(0, 2).arrayBuffer());
  return head[0] === 0x1f && head[1] === 0x8b ? new Response(blob.stream().pipeThrough(new DecompressionStream("gzip"))).text() : blob.text();
}
function historyBegin() {
  nowRun = null;
  if (!historyOn) return;
  const s = jsonCopy(runRecord.settings), forces = window.FDIP.kernel.listStages();
  if (!Object.keys(s.params).length) forceControls.forEach((c, id) => { try { s.params[id] = jsonCopy(c.params()); } catch (e) {} });
  nowRun = { v: 1, id: Date.now().toString(36) + "-" + newSetId(), at: Date.now(), end: "running", win: WINDOW_ID, app: (window.FDIP_ABOUT || {}).version || "", engine: window.FDIP.kernel.getEngine(), settings: s,
    forces: Object.values(forces).flat().filter(x => x.scope === "settle" && !x.builtin).map(x => x.id), again: runRecord.again || null, attempts: [], figures: null, star: false, name: "" };
  history_.unshift(nowRun); putRun(nowRun);
}
async function historyEnd(e, end, why, bp) {
  if (!e || e.end !== "running") return;
  if (nowRun === e) nowRun = null;
  e.end = end; e.why = why || null; e.ms = Date.now() - e.at;
  e.attempts = bp ? bp.attempts.map(a => ({ n: a.index, offset: (a.spec.overrides || {}).offset || 0, units: a.metrics ? a.metrics.count : null, eff: a.metrics ? a.metrics.eta : null, size: e.settings.solveMode === "fit" && a.spec.container ? a.spec.container.params.R : null, how: a.status }))
    : checkpoints.slice().reverse().map(c => ({ n: c.attempt, offset: c.offset, units: c.placed, eff: c.efficiency_pct / 100, size: null, how: c.outcome }));
  if (bp) { e.figures = setRow(bp, e.ms); e.recipe = bp.hashes.recipe; e.pic = smallPicture(bp); }
  else if (end === "done" && sessions[0]) { const u = sessions[0].units || [], full = u.filter(x => !x.gen).length; e.figures = { error: null, remark: null, eff: sessions[0].eta || 0, full, fillers: u.length - full, size: e.settings.bounded ? e.settings.R : null, attempts: e.attempts.length, hash: null }; }
  const now = await historyStore.get("e/" + e.id); if (now) Object.assign(e, marksOf(now, e));      // given while it ran, perhaps in another window
  // Thousands of attempts would make the list slow. They are all in the run itself; the entry then holds the first ones.
  e.tries = e.attempts.length; if (bp && e.tries > ATTEMPTS_LISTED) e.attempts = e.attempts.slice(0, ATTEMPTS_LISTED);
  await putRun(e);
  const before = e.again && history_.find(x => x.id === e.again);
  if (bp && before && before.figures && before.figures.hash) document.getElementById("statusBanner").textContent = before.figures.hash === e.figures.hash ? "Run again: the same result as " + runTime(before) + "." : "Run again: a different result than " + runTime(before) + ". " + (before.end === "stopped" || e.end === "stopped" ? "One of the two was stopped early, so it had fewer attempts to choose from." : before.recipe === e.recipe ? "The engine gave other positions for the same recipe." : "Its settings, PlayCED or a plugin have changed since.");
  if (bp) {
    let text = null; const K = window.FDIP.kernel;
    for (const which of ["all", "winner"]) if (text === null) try { text = K.exportBlueprint(bp, { attempts: which }); e.winnerOnly = which === "winner"; } catch (err) { console.error(err); }
    try { if (text !== null) { const blob = await packText(text); await historyStore.put("r/" + e.id, blob); e.packed = blob.size; await putRun(e); } } catch (err) { console.error("Run not kept:", err); }
  }
  refreshRunBar(); drawHistory();
}
const storedRuns = async () => Array.from(new Map((await historyStore.all("e/")).filter(e => e && e.v === 1).map(e => [e.id, e])).values());
async function loadHistory() {
  const old = await storedRuns(), drop = old.filter(e => e.gone && Date.now() - e.gone > TRASH_MS), mine = new Set(history_.map(e => e.id));
  if (drop.length) await historyStore.drop(drop.flatMap(e => ["e/" + e.id, "r/" + e.id]));
  // A sweep that was running in a window that is gone was cut off.
  let alive = null; try { alive = new Set((await navigator.locks.query()).held.map(l => l.name)); } catch (e) {}
  for (const e of old) if (e.end === "running" && !mine.has(e.id) && (alive ? !alive.has("playced-window-" + e.win) : Date.now() - e.at > TRASH_MS)) { e.end = "cut"; await putRun(e); }
  history_ = history_.concat(old.filter(e => !mine.has(e.id) && !drop.includes(e))).sort((a, b) => b.at - a.at);
  document.getElementById("historyKeep").checked = historyOn;
  refreshRunBar(); drawHistory();
}
function keepHistory(on) { historyOn = on; try { localStorage.setItem(KEEP_KEY, on ? "1" : "0"); } catch (e) {} sayInHistory(on ? "New runs will be kept." : "New runs will not be kept. The ones below stay until you clear them."); }
const sayInHistory = (text, choices) => { const box = document.getElementById("historySay"); box.replaceChildren(text ? el("span", text) : "", ...(choices || []).map(([label, fn]) => { const b = el("button", label, "margin-left:8px; padding:2px 8px;"); b.type = "button"; b.addEventListener("click", fn); return b; })); };
async function removeRuns(list) {
  const now = Date.now(); list = list.filter(e => e.end !== "running");
  if (!list.length) return sayInHistory("There is nothing to clear. Runs with a star stay.");
  for (const e of list) await changeRun(e, { gone: now });
  historyPicked = historyPicked.filter(id => !list.some(e => e.id === id)); sayInHistory(""); refreshRunBar(); drawHistory();
}
async function bringBack() { for (const e of history_.filter(x => x.gone)) await changeRun(e, { gone: 0 }); sayInHistory(""); refreshRunBar(); drawHistory(); }
async function forgetRemoved() { const out = history_.filter(e => e.gone); await historyStore.drop(out.flatMap(e => ["e/" + e.id, "r/" + e.id])); history_ = history_.filter(e => !e.gone); drawHistory(); }

const runTime = (e, exact) => e.name || runClock(e, exact);
function runClock(e, exact) {
  const d = new Date(e.at), now = new Date(), clock = d.toLocaleTimeString([], Object.assign({ hour: "2-digit", minute: "2-digit" }, exact ? { second: "2-digit" } : {})), days = Math.round((new Date(now.getFullYear(), now.getMonth(), now.getDate()) - new Date(d.getFullYear(), d.getMonth(), d.getDate())) / 864e5);
  return (days === 0 ? "today " : days === 1 ? "yesterday " : d.toLocaleDateString([], { day: "numeric", month: "short", year: d.getFullYear() === now.getFullYear() ? undefined : "numeric" }) + " ") + clock;
}
const pct2 = v => (v * 100).toFixed(2) + "%", unitsText = (n, one) => n.toLocaleString("en-US") + " " + (n === 1 ? one : one + "s");
function outcomeText(e) {
  const f = e.figures, n = e.tries || e.attempts.length, of = e.settings.solveMode === "fit" ? "" : " of " + e.settings.attempts, tries = n ? " after " + n + of + " attempts" : "";
  if (e.end === "running") return e.win === WINDOW_ID ? paused && e === nowRun ? "Paused" : "Running now" : "Running in another window";
  if (e.end === "cut") return "Cut off when the page closed";
  if (e.end === "stopped" && !f) return "Stopped" + tries;
  if (e.end === "failed" || !f) return e.why || "Failed";
  const early = e.end === "stopped" ? "Stopped" + tries + ": " : "";
  if (f.error) return early + f.error;
  return early + unitsText(f.full, "unit") + (f.fillers ? ", " + unitsText(f.fillers, "small filler") : "") + (f.eff === null ? "" : ", " + pct2(f.eff) + " covered") + (e.settings.solveMode === "fit" && f.size !== null ? ", " + window.FDIP.kernel.describeContainer(e.settings, f.size, unitPref()) : "");
}
// What a run did differently from the one before it. That is what people look for in a list.
function changeText(e, before) {
  const K = window.FDIP.kernel;
  if (!before) return K.describeSettings(e.settings, [], unitPref());
  const list = K.changedSettings(before.settings, e.settings, unitPref()), name = c => { const m = /^params\.([^.]+)\.(.+)$/.exec(c.key), hit = m && settingName("constraintStack.adjust:" + m[1] + ".params." + m[2]); return m ? hit : c.label; };
  if (!list.length) return "Same settings as the run before" + (e.end === "done" && before.end === "done" && e.figures && before.figures && e.figures.hash ? e.figures.hash === before.figures.hash ? ", same result" : ", other result" : "");
  const text = v => v.length > 40 ? v.slice(0, 38) + "..." : v;
  return list.slice(0, 3).map(c => name(c) + (c.from || c.to ? ": " + text(c.from || "none") + " \u2192 " + text(c.to || "none") : " changed")).join("; ") + (list.length > 3 ? "; and " + (list.length - 3) + " more" : "");
}

async function openHistory() {
  document.getElementById("logModal").classList.add("open"); sayInHistory(""); drawHistory();
  const seen = new Set(history_.map(e => e.id)), fresh = await storedRuns();      // what other windows did meanwhile
  fresh.forEach(e => { const mine = history_.find(x => x.id === e.id); if (mine) Object.assign(mine, marksOf(e, mine)); else if (!seen.has(e.id)) history_.push(e); });
  history_.sort((a, b) => b.at - a.at); drawHistory();
}
const historyButton = (text, title, fn, label) => { const b = el("button", text, "padding:3px 9px; font-size:12px;"); b.type = "button"; b.title = title || ""; if (label) b.setAttribute("aria-label", label); b.addEventListener("click", fn); return b; };
function drawHistory() {
  if (!document.getElementById("logModal").classList.contains("open")) return;
  const list = document.getElementById("historyList"), all = kept(), gone = history_.filter(e => e.gone), rows = [];
  const button = historyButton;
  all.slice(0, historyShown).forEach((e, i) => {
    const pic = el(e.pic ? "img" : "div"), row = el("div", undefined, "display:flex; flex-wrap:wrap; gap:6px 10px; align-items:center; padding:8px 4px; border-top:1px solid var(--border);"), words = el("div", undefined, "flex:1 1 200px; min-width:0;"), acts = el("div", undefined, "display:flex; gap:6px; margin-left:auto;"), when = runTime(e);
    const tick = el("input"), star = button(e.star ? "\u2605" : "\u2606", e.star ? "Has a star, so Clear leaves it" : "Give it a star, so Clear leaves it", async () => { await changeRun(e, { star: !e.star }); drawHistory(); }, "Star for the run of " + when);
    row.dataset.run = e.id; tick.type = "checkbox"; tick.disabled = !e.packed; tick.checked = historyPicked.includes(e.id); tick.setAttribute("aria-label", "Pick the run of " + when + " to compare"); tick.title = e.packed ? "Tick two runs to compare them" : "Only finished runs can be compared";
    tick.addEventListener("change", () => { historyPicked = historyPicked.filter(id => id !== e.id).concat(tick.checked ? [e.id] : []).slice(-2); drawHistory(); });
    star.style.cssText += "background:none; border:none; padding:0 4px; font-size:16px; color:" + (e.star ? "var(--mark)" : "var(--soft)") + ";"; star.setAttribute("aria-pressed", String(!!e.star));
    const bad = !e.figures || e.figures.error;
    words.append(el("div", (e.name ? e.name + ": " : "") + outcomeText(e), "font-size:13px; font-weight:600; overflow-wrap:anywhere;" + (bad ? "color:var(--warn);" : "")), el("div", runClock(e) + " \u00b7 " + changeText(e, all[i + 1]), "font-size:12px; color:var(--soft); overflow-wrap:anywhere;"));
    if (e.figures && e.figures.remark) words.appendChild(el("div", "! " + e.figures.remark, "font-size:12px; color:var(--warn);"));
    if (e.packed) acts.appendChild(button("Show", "See this run again on the main screen", () => showKeptRun(e), "Show the run of " + when));
    if (e.end !== "running") acts.appendChild(button("Use settings", "Put its settings back in the sidebar", () => { if (takeSettings(e.settings, e)) closeHistory(); }, "Use the settings of " + when));
    acts.appendChild(button(historyOpen === e.id ? "Less" : "More", "", () => { historyOpen = historyOpen === e.id ? null : e.id; drawHistory(); }, "More about the run of " + when)); acts.lastChild.setAttribute("aria-expanded", String(historyOpen === e.id));
    if (e.pic) { pic.src = e.pic; pic.alt = ""; pic.style.cssText = "width:46px; height:46px; border-radius:6px; cursor:pointer;"; pic.addEventListener("click", () => showKeptRun(e)); }
    else pic.style.width = "46px";
    row.append(tick, star, pic, words, acts); rows.push(row);
    if (historyOpen === e.id) rows.push(runDetails(e, button));
  });
  if (sweepSet && setDone()) { const row = el("div", undefined, "display:flex; justify-content:space-between; align-items:center; gap:10px; padding:8px 4px; border-top:1px solid var(--border); font-size:13px;"); row.append(el("span", (sweepSet.viewOnly ? "Sweep set from a file" : "Your sweep set") + ": " + sweepSet.axes.map(a => a.label).join(" and ") + ", " + setDone() + " of " + setTotal() + " runs"), button("Open", "", () => { closeHistory(); openSetWindow(); }, "Open the sweep set")); rows.unshift(row); }
  if (!rows.length) rows.push(el("p", historyOn ? "Nothing here yet. Every sweep you start is kept here, also when you stop it." : "Runs are not being kept.", "font-size:13px; color:var(--soft);"));
  if (all.length > historyShown) rows.push(button("Show older runs (" + (all.length - historyShown) + ")", "", () => { historyShown += 40; drawHistory(); }));
  if (gone.length) { const row = el("div", undefined, "display:flex; gap:8px; align-items:center; padding:8px 4px; border-top:1px solid var(--border); font-size:12px; color:var(--soft);"); row.append(el("span", unitsText(gone.length, "run") + " taken away."), button("Bring back", "", bringBack), button("Delete for good", "They cannot be brought back after this", forgetRemoved)); rows.push(row); }
  list.replaceChildren(...rows);
  document.getElementById("historyCompare").disabled = historyPicked.length !== 2;
  const bytes = history_.reduce((n, e) => n + (e.packed || 0), 0);
  document.getElementById("historySize").textContent = bytes ? unitsText(all.length, "run") + ", " + sizeText(bytes) + (historyStore.full ? ". This browser would not store every run: some stay only while this window is open, so save those to a file" : "") : "";
}
function runDetails(e, button) {
  const box = el("div", undefined, "background:var(--bg); border:1px solid var(--border); border-radius:8px; padding:10px; margin:0 4px 10px; font-size:12px; line-height:1.6;"), acts = el("div", undefined, "display:flex; gap:8px; flex-wrap:wrap; margin-top:8px; align-items:center;"), name = el("input"), label = el("label", "Name ");
  box.appendChild(el("div", window.FDIP.kernel.describeSettings(e.settings, [], unitPref()) + "."));
  if (e.attempts.length) {
    const wrap = el("div", undefined, "overflow:auto; max-height:200px; margin-top:6px;"), fit = e.attempts.some(a => a.size !== null && a.size !== undefined), listed = e.attempts.slice(0, ATTEMPTS_LISTED), all = e.tries || e.attempts.length;
    wrap.appendChild(compareTable("Attempts", ["Attempt", "Offset", "Units with fillers", "Covered"].concat(fit ? ["Size"] : [], ["Ended"]), listed.map(a => [String(a.n), String(+Number(a.offset).toFixed(4)), a.units === null ? "" : String(a.units), a.eff === null ? "" : pct2(a.eff)].concat(fit ? [a.size ? e.settings.length === "mm" ? sizeSays(a.size, e.settings) : a.size.toFixed(2) : ""] : [], [String(a.how)])))); box.appendChild(wrap);
    if (all > listed.length) box.appendChild(el("div", "The first " + listed.length + " of " + all.toLocaleString("en-US") + " attempts." + (e.packed ? " The others are in the run itself." : ""), "color:var(--soft);"));
  }
  if (e.winnerOnly) box.appendChild(el("div", "Too large to keep whole: it holds the steps of the best attempt, and the results of the others.", "color:var(--soft);"));
  name.type = "text"; name.maxLength = 80; name.value = e.name; name.placeholder = "Give it a name"; name.style.width = "180px"; name.addEventListener("change", async () => { await changeRun(e, { name: name.value.trim() }); refreshRunBar(); drawHistory(); }); label.appendChild(name);
  acts.appendChild(label);
  if (e.end !== "running") acts.appendChild(button(e.end === "done" ? "Run it again" : "Run it to the end", "Puts its settings back and starts. The same settings give the same run", () => runAgain(e)));
  if (e.packed) acts.appendChild(button("Save to a file", "", async () => { const bp = await keptBlueprint(e); if (bp) saveText(window.FDIP.kernel.exportBlueprint(bp), bp); }));
  if (e.end !== "running") acts.appendChild(button("Take away", "You can bring it back", () => removeRuns([e])));
  box.appendChild(acts); return box;
}
const closeHistory = () => document.getElementById("logModal").classList.remove("open");
async function keptBlueprint(e) {
  const blob = await historyStore.get("r/" + e.id), res = blob ? window.FDIP.kernel.importBlueprint(await unpackText(blob).catch(() => "")) : null;
  if (!res || !res.ok) { sayInHistory("This browser no longer has that run. Its settings are still here."); return null; }
  return res.blueprint;
}
async function showKeptRun(e) {
  if (busyWork()) return sayInHistory("Stop the sweep on the main screen first.");
  const name = "the run of " + runTime(e);
  await withFileCheck("Opening " + name + "...", async mine => {
    const bp = await keptBlueprint(e); if (!bp) { document.getElementById("statusBanner").textContent = "This browser no longer has that run."; return; }
    const done = await checkRun(bp, { mode: "fold" }, mine); if (!done) { document.getElementById("statusBanner").textContent = "Opening stopped."; return; }
    showOpenedRun(bp, done, name, e); rememberRun(bp, name); closeHistory();
  });
  refreshRunBar();
}
async function compareKeptRuns() {
  const two = history_.filter(e => historyPicked.includes(e.id)).sort((a, b) => a.at - b.at), a = two[0] && await keptBlueprint(two[0]), b = a && two[1] && await keptBlueprint(two[1]), cap = t => t.charAt(0).toUpperCase() + t.slice(1);
  if (!b) return;
  document.getElementById("compareWith").style.display = "none"; document.getElementById("compareStatus").textContent = "";
  document.getElementById("compareModal").classList.add("open"); showComparison({ bp: a, name: cap(runTime(two[0], true)) }, { bp: b, name: cap(runTime(two[1], true)) });
}
// Puts settings back in the sidebar. What could not be put back is said, never skipped in silence.
function takeSettings(settings, entry, then) {
  if (busyWork()) { sayInHistory("Stop the sweep on the main screen first."); return false; }
  const K = window.FDIP.kernel, want = K.cleanSettings(settings), notes = [], title = id => { const c = forceControls.get(id), i = c && pluginInfo.get(c.plugin); return i ? i.title : id; };
  const skip = d => d.kind === "map" || d.kind === "names" || d.key === "polygon" && want.shape !== "custom" || d.key === "unitCorners" && want.unit !== "custom";
  for (let pass = 0; pass < 2; pass++) K.SETTINGS.forEach(d => { if (!skip(d)) try { setSetting(d.key, K.getSetting(want, d.key)); } catch (e) {} });      // twice: some controls limit each other
  K.putSetting(rawSettings(), "params", {}); K.putSetting(rawSettings(), "forces", want.forces);
  const now = readSettings(), left = K.SETTINGS.filter(d => !skip(d) && K.settingMatters(d, want) && K.canonicalJson(K.getSetting(now, d.key)) !== K.canonicalJson(K.getSetting(want, d.key))).map(d => d.label);
  if (left.length) notes.push("These could not be put back: " + left.join(", ") + ".");
  Object.keys(want.params).forEach(id => {
    const c = forceControls.get(id); if (!c) return notes.push("It used " + id + ", which is not switched on now.");
    if (c.setParams) try { c.setParams(jsonCopy(want.params[id])); } catch (e) {}
    if (K.canonicalJson(c.params()) !== K.canonicalJson(want.params[id])) notes.push(title(id) + " could not take its old settings back.");
  });
  if (entry && entry.forces) forceControls.forEach((c, id) => { if (!entry.forces.includes(id)) notes.push(title(id) + " is on now, and was not then."); });
  arrangeToolbar(); refreshRunBar(); closeAsk();
  if (then && !notes.length) { then(); return true; }
  if (notes.length) { closeHistory(); ask(notes.join(" ") + (then ? " So the result can differ." : ""), then ? [["Run it anyway", then]] : []); }
  document.getElementById("statusBanner").textContent = entry ? "The settings of " + runTime(entry) + " are back. Press Start Sweep to run them." : "Its settings are in the sidebar. Press Start Sweep to run them.";
  return true;
}
function runAgain(e) {
  if (busyWork()) return sayInHistory("Stop the sweep on the main screen first.");
  takeSettings(e.settings, e, () => { closeHistory(); againFrom = e.id; document.getElementById("toggleRunBtn").click(); againFrom = null; });
}
// The run on screen once more, with some settings changed: runAgain({ margin: 2 }). false when it cannot start.
function runWith(changes) {
  if (busyWork()) return false;
  const K = window.FDIP.kernel, base = !runRecord ? readSettings() : runRecord.opened ? runRecord.usable : runRecord.settings;
  if (!base) { ask("The formula of this file is code, so its settings are not taken over. Type your own settings and start a sweep.", []); return false; }
  const s = K.cleanSettings(base); Object.keys(changes || {}).forEach(k => K.putSetting(s, k, settingFor(k, changes[k]).good.value));
  return takeSettings(s, null, () => document.getElementById("toggleRunBtn").click());
}
let againFrom = null;                      // the run that the next sweep repeats

// --- Ways to make a border of your own (contract 24). Each opens a window of its own and hands back corners; the page checks them.
const borderMakers = new Map();
let makersShown = "";
function drawBorderMakers(wanted, drawn) {
  const box = byId("borderMakers"), key = [wanted, drawn, ...borderMakers.keys()].join(); if (!box || key === makersShown) return; makersShown = key;
  box.replaceChildren(...Array.from(borderMakers.values()).map(m => { const b = document.createElement("button"); b.type = "button"; b.className = "border-maker" + (wanted && !drawn ? " primary" : ""); b.dataset.maker = m.id; b.textContent = drawn && m.again || m.name; b.style.marginLeft = "6px"; b.addEventListener("click", () => openBorder(m)); return b; }));
}
const unitMaker = () => Array.from(borderMakers.values()).find(m => m.units);
function openBorder(m, start) {
  const s = readSettings();
  // Without closing the window: open it for something else, or show sizes in another unit.
  const more = { kinds: ["border"].concat(m.zones ? "zones" : [], m.units ? "unit" : []), go: to => openBorder(m, to), setUnit: unit => { setUnit(unit, true); return { settings: readSettings(), unit: unitShown }; } };
  if (start === "unit") return m.open(Object.freeze({ ...more, border: s.unit === "custom" && s.unitCorners.length > 2 ? s.unitCorners.map(p => p.slice()) : null, zones: [], start, settings: s, unit: unitShown, use: useUnit }));
  m.open(Object.freeze({ ...more, border: s.shape === "custom" && s.polygon.length > 2 ? s.polygon.map(p => p.slice()) : null, zones: JSON.parse(JSON.stringify(s.zones)), start: start === "zones" ? "zones" : "border", settings: s, unit: unitShown, use: useBorder }));
}
// Corners in the engine's numbers, or null to keep the container there is; and the areas to keep free, measured the same way.
// Throws when they cannot be used.
function useBorder(points, zones) {
  const c = PLAYCED_BOARD.asContainer(points, zones, readSettings().zones); Object.keys(c).forEach(k => setSetting(k, c[k])); closeAsk();
  document.getElementById("statusBanner").textContent = (points ? "Your border is in place." : "Saved: " + window.FDIP.kernel.zonesText(c.zones).replace("none", "nothing is kept free") + ".") + " Start a sweep to fill it.";
}
// The corners of a unit of your own shape. It has room for 64, so a finer drawing is made simpler; returns how far a line moved.
function useUnit(points) {
  const u = PLAYCED_BOARD.asUnit(points), bad = window.FDIP.kernel.getGeometry("flat_shapes").validateUnit({ id: 0, coords: [0, 0], orientation: null, shape: "drawn", params: { corners: u.points } }); if (bad.length) throw new Error("This shape cannot be used as a unit.");
  setSetting("unitCorners", u.points); setSetting("unit", "custom"); closeAsk(); document.getElementById("statusBanner").textContent = "Your shape is in place. Start a sweep to place it."; return u.moved;
}

// --- Examples (contract 27): questions with all their settings, ready to run. Plugins bring them, and one plugin shows them.
const examples = new Map();
let exampleWindow = null, exampleNow = null, beforeExample = null;      // beforeExample: the person's own settings, which come back
function drawExample() {
  const old = window.FDIP.kernel.getEngine() !== "v2"; byId("examplesBtn").hidden = !exampleWindow || !examples.size || old;
  byId("exampleBar").style.display = exampleNow ? "flex" : "none"; if (exampleNow) byId("exampleSays").replaceChildren(Object.assign(document.createElement("strong"), { textContent: "Example: " + exampleNow.name + ". " }), exampleNow.about); byId("exampleAbout").hidden = !exampleWindow; refreshRunBar();
}
function tryExample(id) {
  const K = window.FDIP.kernel, e = examples.get(id); if (!e) throw new Error("There is no example called " + id + "."); if (busyWork() || K.getEngine() !== "v2") return false;
  const mine = exampleNow ? beforeExample : Object.assign(readSettings(), { params: jsonCopy(forceParams()) }), want = K.cleanSettings(jsonCopy(e.settings)); Object.keys(want.params).forEach(k => { if (!forceControls.has(k)) delete want.params[k]; });
  exampleNow = e; beforeExample = mine; if (!takeSettings(want, null, () => document.getElementById("toggleRunBtn").click())) { exampleNow = beforeExample = null; return false; } drawExample(); return true;
}
function leaveExample(back) { const mine = beforeExample; if (back && busyWork()) return ask("Stop the sweep first.", []); exampleNow = beforeExample = null;
  if (back && mine) { takeSettings(mine); ["polygon", "unitCorners"].forEach(k => setSetting(k, mine[k])); }      // a drawing waits for its owner even while a ready-made shape is chosen
  drawExample();
}
// --- Things from other screens (contract 30): a unit, a container or a whole question, dropped here, sent here or in the address.
// Only the settings change; nothing starts by itself.
let beforeThing = null;
function takeThing(raw) {
  const K = window.FDIP.kernel, t = PLAYCED_THINGS.read(K, raw); if (!t) { ask("This cannot be used here: it is not a unit, a container or a question from PlayCED, or its formula is code.", []); return false; }
  if (busyWork()) { ask("Stop the sweep first, then bring it again.", []); return false; }
  const mine = Object.assign(readSettings(), { params: jsonCopy(forceParams()) }), want = Object.assign(PLAYCED_THINGS.into(K, mine, t), { params: mine.params, forces: mine.forces });
  if (exampleNow) { exampleNow = beforeExample = null; drawExample(); }
  if (!takeSettings(want)) return false; ["polygon", "unitCorners"].forEach(k => setSetting(k, want[k]));
  beforeThing = mine; byId("tookSays").replaceChildren(Object.assign(document.createElement("strong"), { textContent: "In place: " }), (t.name ? t.name + ": " : "") + PLAYCED_THINGS.words(K, t, unitPref()) + "."); byId("tookBar").hidden = false; byId("statusBanner").textContent = "Press Start Sweep to run it."; return true;
}
// Several at once, and one step back for all of them.
function takeThings(list) { const mine = Object.assign(readSettings(), { params: jsonCopy(forceParams()) }), says = [], done = list.filter(t => { const ok = takeThing(t); if (ok) says.push(byId("tookSays").textContent.replace(/^In place: |\.$/g, "")); return ok; }).length; if (done > 1) { beforeThing = mine; byId("tookSays").replaceChildren(Object.assign(document.createElement("strong"), { textContent: "In place: " }), says.join("; ") + "."); } return done > 0; }
byId("tookUndo").addEventListener("click", () => { if (!beforeThing || busyWork()) return; const mine = beforeThing; beforeThing = null; byId("tookBar").hidden = true; putAll(mine); byId("statusBanner").textContent = "As it was before."; });
byId("toggleRunBtn").addEventListener("click", () => { byId("tookBar").hidden = true; beforeThing = null; });
function takeFromAddress() {                          // #take=...: from a tool that found no placer open
  const hit = /^#take=(.+)$/.exec(location.hash); if (!hit) return; history.replaceState(history.state, "", location.pathname + location.search);
  try { takeThing(decodeURIComponent(hit[1])); } catch (e) { takeThing(""); }
}
// --- The settings are there again after a reload. Only this browser knows them. "Usual settings" puts everything back, and can be undone.
const SETTINGS_KEY = "playced_settings_v1"; let openingSettings = null;
const settingsAndForces = () => Object.assign(readSettings(), { params: jsonCopy(forceParams()) });
function keepSettings() { if (!openingSettings) return; try { localStorage.setItem(SETTINGS_KEY, JSON.stringify(exampleNow ? beforeExample : settingsAndForces())); } catch (e) {} }
function putAll(s) { const K = window.FDIP.kernel, want = K.cleanSettings(jsonCopy(s)); Object.keys(want.params).forEach(k => { if (!forceControls.has(k)) delete want.params[k]; }); if (!takeSettings(want)) return false; ["polygon", "unitCorners"].forEach(k => setSetting(k, want[k])); return true; }
function bringSettingsBack() {
  const K = window.FDIP.kernel; openingSettings = settingsAndForces(); let s = null; try { s = JSON.parse(localStorage.getItem(SETTINGS_KEY)); } catch (e) {}
  if (s && typeof s === "object" && !Array.isArray(s) && !busyWork() && K.canonicalJson(K.cleanSettings(s)) !== K.canonicalJson(K.cleanSettings(openingSettings)) && putAll(s)) byId("statusBanner").textContent = "Ready, with your settings from last time.";
}
window.addEventListener("pagehide", keepSettings); document.addEventListener("visibilitychange", () => { if (document.hidden) keepSettings(); });
byId("usualBtn").addEventListener("click", () => { if (busyWork() || !openingSettings) return; const mine = settingsAndForces(); if (exampleNow) { exampleNow = beforeExample = null; drawExample(); } if (!putAll(openingSettings)) return; beforeThing = mine; byId("tookSays").textContent = "Every setting has its usual value again."; byId("tookBar").hidden = false; byId("statusBanner").textContent = "Ready."; });

function startThings() {
  bringSettingsBack();
  PLAYCED_THINGS.accept(document.body, takeThing, files => { const f = files[0]; if (/\.(json|zip)$/i.test(f.name)) openRunFile(f); else ask("Drop a saved run here (.json or .zip). A picture goes in \"Draw your own\".", []); }, on => { byId("main").style.boxShadow = on ? "inset 0 0 0 3px var(--sky)" : ""; });
  PLAYCED_THINGS.listen(takeThing);
  byId("askedFor").title = "Drag this into another PlayCED window or into the basket on the home screen";
  PLAYCED_THINGS.offer(byId("askedFor"), () => { const s = readSettings(); return s.shape === "custom" && s.polygon.length < 3 || s.unit === "custom" && s.unitCorners.length < 3 ? null : PLAYCED_THINGS.pack(window.FDIP.kernel, "question", s, ""); });
  window.addEventListener("hashchange", takeFromAddress); takeFromAddress();
}
const DEFAULT_UNIT_R = 16;     // until a unit maker supplies the size its grid was drawn at
// A sweep needs a container size, a count and a unit size. One that is missing is asked for, or solved from the others.
const roomIn = s => { const K = window.FDIP.kernel, c = K.containerOf(Object.assign({}, s, { bounded: true })); return K.getGeometry("default_circle_geometry").containers[c.kind].freeMeasure(c); };      // the area that is really free
function sweepReady() {
  const K = window.FDIP.kernel, now = rawSettings(), lack = K.checkSettings(now), miss = lack[0] || ((now.bounded || now.solveMode !== "manual") && now.shape === "custom" && PLAYCED_BOARD.problems(now.polygon).length ? { key: "polygon" } : boxed(now) && now.zones.length && !(roomIn(now) > 0) ? { key: "zones" } : null), mode = now.solveMode, n = Math.floor(now.targetN);
  if (!miss) return true;
  const start = () => document.getElementById("toggleRunBtn").click(), use = (key, v) => () => { setSetting(key, v); start(); }, have = key => K.settingValue(K.SETTINGS.find(d => d.key === key), K.getSetting(now, key)).ok;
  const canSolve = now.bounded && K.getEngine() === "v2", say = v => sizeSays(v, now), container = now.shape === "rectangle" ? "width" : "R";
  if (miss.key === "zones") ask("The areas to keep free cover the whole container, so there is no room for any unit.", [["Change the areas", () => byId("zonesBtn").click()], ["Keep nothing free", use("zones", [])]]);
  else if (miss.key === "polygon") {
    const crossing = (now.polygon || []).length > 2;
    ask(crossing ? "The sides of your border cross each other, so it has no clear inside." : "You chose your own border, but nothing is drawn yet.", Array.from(borderMakers.values()).map(m => [crossing && m.again || m.name, () => openBorder(m)]).concat([["Use a circle", use("shape", "circle")]]));
  } else if (miss.key === "R") {                         // Fit finds the container size itself
    const choices = [["Use radius " + say(160), use("R", 160)]];
    if (canSolve && have("targetN") && have("r0")) choices.unshift(["Find the smallest container for " + n + " units", use("solveMode", "fit")]);
    ask("The container has no usable size. The Outer Reference Radius must be more than 0.", choices);
  } else if (miss.key === "targetN") {            // Fill finds the count itself
    const choices = [["Use 55 units", use("targetN", 55)]];
    if (canSolve && have(container) && have("r0")) choices.unshift(["Place as many as fit", use("solveMode", "fill")]);
    ask("There is no usable number of units. Target Inner Units must be 1 or more.", choices);
  } else if (miss.key === "r0") {
    const choices = [["Use size " + say(DEFAULT_UNIT_R), use("r0", DEFAULT_UNIT_R)]];
    if (canSolve && have("targetN") && mode !== "fit") choices.unshift(["Find a size that fits " + n + " units", () => solveUnitSize(n, start)]);
    ask("The units have no usable size, so nothing can be placed yet. " + ((byId("innerRLabel") || {}).textContent || "The unit radius") + " must be more than 0.", choices);
  } else if (miss.key === "overlap.value") {
    ask("Only circles can overlap. Units of other shapes can touch or keep a gap.", [["Let them touch", use("overlap.mode", "none")], ["Use circles", use("unit", "circle")]]);
  } else if (miss.key === "unitCorners") {
    ask("The shape of your units is not drawn yet.", (unitMaker() ? [["Draw your own", () => openBorder(unitMaker(), "unit")]] : []).concat([["Use circles", use("unit", "circle")]]));
  } else if (miss.key === "unitWidth" || miss.key === "unitHeight") {
    const first = K.SETTINGS.find(d => d.key === miss.key).start;
    ask("The units have no usable " + (miss.key === "unitWidth" ? "width" : "height") + ". It must be more than 0.", [["Use " + say(first), use(miss.key, first)]]);
  } else if (miss.key === "width" || miss.key === "height") {
    const first = K.SETTINGS.find(d => d.key === miss.key).start;
    ask("The sheet has no usable " + miss.key + ". It must be more than 0.", [["Use " + say(first), use(miss.key, first)]]);
  } else {
    const first = K.SETTINGS.find(d => d.key === miss.key).start;
    ask("The formula for " + (miss.key === "rExpr" ? "r(n)" : "theta(n)") + " is empty, so there is nothing to place units with.", [["Use " + first, use(miss.key, first)]]);
  }
  return false;
}
let sizeSearch = null;             // { stop } while a search runs
async function solveUnitSize(n, done) {
  const K = window.FDIP.kernel, btn = document.getElementById("toggleRunBtn"), status = document.getElementById("statusBanner");
  const mine = sizeSearch = { stop: false };
  const locked = Array.from(document.querySelectorAll("#sidebar input, #sidebar select, #sidebar button")).filter(e => e !== btn && !e.disabled), now = readSettings();
  locked.forEach(e => { e.disabled = true; });      // the answer is only right for the settings it was searched with
  btn.textContent = "Stop Search"; btn.classList.add("running");
  let best = 0, failed = null;
  try {
    const it = K.unitSizeSteps(Object.assign({}, now, { targetN: n }));
    for (let r = it.next(); ; r = it.next()) {
      best = r.value.best;
      if (r.done) break;
      status.textContent = "Finding a unit size that fits " + n + " units: trying " + sizeSays(r.value.trying, now) + (best ? ", best so far " + sizeSays(best, now) : "");
      await new Promise(next => setTimeout(next, 0));
      if (mine.stop) break;
    }
  } catch (e) { failed = e; console.error("Size search failed:", e); }
  K.clearLastBlueprint();
  locked.forEach(e => { e.disabled = false; });
  btn.textContent = "Start Sweep"; btn.classList.remove("running");
  sizeSearch = null;
  const use = () => { const s = K.withUnitSize(K.cleanSettings(now), best); ["r0", "unitWidth", "unitHeight", "unitRound", "unitCorners"].forEach(k => { if (K.canonicalJson(s[k]) !== K.canonicalJson(now[k])) setSetting(k, s[k]); }); done(); };
  if (mine.stop) {
    status.textContent = "Size search stopped.";
    if (best) ask("The search was stopped. " + (now.unit === "circle" ? "A unit radius of " : "The size ") + sizeSays(best, now) + " fits " + n + " units; a larger one may exist.", [["Use " + sizeSays(best, now), use]]);
    return;
  }
  if (!best) {
    status.textContent = "No size found.";
    return ask("No size was found that fits " + n + " units with this formula. Try another formula or count." + (failed ? " (" + failed.message + ")" : ""), []);
  }
  use();
}
function askAboutRun(out) {
  const best = out.attempts.find(a => out.winner && a.index === out.winner.winnerId) || out.attempts[0];
  const lost = (best && best.skippedSteps || []).filter(s => s.code === "BAD_UNIT").length;
  const undef = (best && best.skippedSteps || []).filter(s => s.code === "DISTANCE_UNDEFINED").length;
  const spacing = (best && best.notes || []).find(n => n.code === "SPACING_NOT_APPLIED"), wanted = spacing && spacing.data;
  const K = window.FDIP.kernel, own = runRecord && runRecord.settings;
  // Small fillers can still find room where no unit does.
  if (best && own && own.bounded && !lost && !(out.blueprint ? (K.summarizeRun(out.blueprint) || { units: { placed: best.count } }).units.placed : best.count)) ask("Not even one unit fits: the units are " + (K.unitOf(own) ? K.unitWords(K.unitOf(own), own.length, unitPref()) : "circles of radius " + sizeSays(own.r0, own)) + " and the container is a " + K.describeContainer(own, own.R, unitPref()) + (own.zones.length ? ", with " + K.zonesText(own.zones) : "") + (own.margin ? ", with an edge margin of " + sizeSays(own.margin, own) : "") + ". Use smaller units or a larger container.",
    (K.getEngine() === "v2" && own.solveMode !== "fit" ? [["Find the smallest container for " + own.targetN + " units", () => { setSetting("solveMode", "fit"); document.getElementById("toggleRunBtn").click(); }]] : [])
      .concat(own.zones.length ? [["Change the areas", () => document.getElementById("zonesBtn").click()], ["Keep nothing free", () => { setSetting("zones", []); document.getElementById("toggleRunBtn").click(); }]] : []));
  else if (wanted && typeof wanted.value === "number") ask((wanted.value < 0 ? "The gap" : "The overlap") + " set in Tolerance & Clumping could not be made after placing, so the units keep their old spacing. A gap or overlap set before placing always holds, but the number of units that fit can change.",
    [["Place with this " + (wanted.value < 0 ? "gap" : "overlap"), () => { setSetting("overlap.mode", wanted.mode === "units" ? "units" : "ratio"); setSetting("overlap.value", wanted.value); document.getElementById("toggleRunBtn").click(); }]]);
  else if (lost) ask("The formula gave no usable position for " + lost + " of " + (best.placed + best.skipped) + " steps, so those units were not placed. Only " + best.placed + " were placed by the formula; anything else on screen is the first unit or gap filler.", []);
  else if (undef) ask(undef + " units were not placed because their shape has no defined distance to the units around them. The shape needs a rule that gives a number for every pair.", []);
}
function noteRunResult(out) {       // one note per kind of remark, however many units or attempts raised it
  const codes = new Set(out.blueprint ? out.blueprint.diagnostics.warnings : []);
  out.attempts.forEach(a => (a.notes || []).forEach(n => { if (NOTE_TEXT[n.code]) codes.add(n.code); }));
  codes.forEach(c => addTechNote(c));
}

// The smallest circle around some points (Welzl's method, in a fixed order that visits far points early).
function circleAround(pts) {
  const on2 = (a, b) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, r: Math.hypot(a.x - b.x, a.y - b.y) / 2 });
  const on3 = (a, b, c) => {
    const bx = b.x - a.x, by = b.y - a.y, cx = c.x - a.x, cy = c.y - a.y, d = 2 * (bx * cy - by * cx);
    if (Math.abs(d) < 1e-12) return [on2(a, b), on2(a, c), on2(b, c)].reduce((m, k) => k.r > m.r ? k : m);
    const x = (cy * (bx * bx + by * by) - by * (cx * cx + cy * cy)) / d, y = (bx * (cx * cx + cy * cy) - cx * (bx * bx + by * by)) / d;
    return { x: a.x + x, y: a.y + y, r: Math.hypot(x, y) };
  };
  const mx = pts.reduce((t, p) => t + p.x, 0) / pts.length, my = pts.reduce((t, p) => t + p.y, 0) / pts.length;
  const p = pts.slice().sort((a, b) => Math.hypot(b.x - mx, b.y - my) - Math.hypot(a.x - mx, a.y - my));
  const out = (k, q) => Math.hypot(q.x - k.x, q.y - k.y) > k.r * (1 + 1e-12) + 1e-12;
  let k = { x: p[0].x, y: p[0].y, r: 0 };
  for (let i = 1; i < p.length; i++) {
    if (!out(k, p[i])) continue;
    k = { x: p[i].x, y: p[i].y, r: 0 };
    for (let j = 0; j < i; j++) {
      if (!out(k, p[j])) continue;
      k = on2(p[i], p[j]);
      for (let m = 0; m < j; m++) if (out(k, p[m])) k = on3(p[i], p[j], p[m]);
    }
  }
  return k;
}

// --- Plugin lifetimes ---
// While a plugin's code runs, `pluginNow` is that plugin's list of undo steps. Whatever it adds through FDIP is
// noted there, so a newer version, or switching the plugin off, first takes the old one out completely.
let pluginNow = null;
let pluginRunning = null;                 // { name, api } of the plugin whose code is running
const pluginInfo = new Map();             // name -> what the plugin says about itself (its `meta`)
function onPluginUnload(undo) { if (pluginNow) pluginNow.push(undo); }
function dropFrom(list, x) { const i = list.indexOf(x); if (i >= 0) list.splice(i, 1); }

// One owner each. What a plugin adds is its own: another plugin can add something beside it, never take its place by accident.
const owners = new Map();                 // "button Efficiency Graph" -> the plugin's name, "" for the app itself
function own(kind, id) {
  const key = kind + " \"" + id + "\"", me = pluginRunning ? pluginRunning.name : "", has = owners.get(key);
  if (has !== undefined && has !== me) throw new Error("The " + key + " belongs to " + (has ? "the plugin " + has : "the app itself") + ". Give yours another name.");
  if (has === me) return;
  owners.set(key, me); onPluginUnload(() => { if (owners.get(key) === me) owners.delete(key); });
}

// --- The toolbar. A button may name its group. A plugin that offers a home for a group (a menu, a card) takes those buttons
// off the bar; without one they stay on the bar, so nothing is ever out of reach.
const groupHomes = new Map();             // group -> called when its buttons change
const barButtons = () => Array.from(document.getElementById("pluginToolbar").children);
function arrangeToolbar() {
  barButtons().forEach(b => { b.hidden = groupHomes.has(b.dataset.group); });
  groupHomes.forEach((changed, group) => { if (changed) try { changed(); } catch (e) { console.error("Toolbar group " + group + ":", e); } });
}
// --- One set of manners for every window over the page: Back and Esc close the one on top instead of leaving the app, the keyboard stays
// inside it, and afterwards the focus is where it was. Whoever adds a window adds it here.
const WINDOWS = { pluginModalBackdrop: () => window.FDIP.closePluginModal(), logModal: "closeLogBtn", saveRunModal: "saveRunClose", setModal: "setClose", compareModal: "compareClose", updaterModal: "closeUpdaterBtn" };
const openWindows = []; let backWaits = false, goingBack = 0, lastOutside = null;      // openWindows: the lowest first. backWaits: one step of the browser's history stands for them
const topWindow = () => openWindows.length ? openWindows[openWindows.length - 1] : null, focusable = box => Array.from(box.querySelectorAll("button, input, select, textarea, a[href], summary, [tabindex]:not([tabindex='-1'])")).filter(e => !e.disabled && e.getClientRects().length);
function closeTopWindow() { const w = topWindow(); if (!w) return; const how = WINDOWS[w.box.id]; if (typeof how === "string") byId(how).click(); else how(); }
function windowsChanged() {
  document.querySelectorAll(".modal-backdrop").forEach(box => {
    const at = openWindows.findIndex(w => w.box === box), on = box.classList.contains("open"), inner = box.querySelector(".modal");
    if (on && at < 0) {
      const title = inner.querySelector("h2, h3"); inner.setAttribute("role", "dialog"); inner.setAttribute("aria-modal", "true"); inner.setAttribute("aria-label", title ? title.textContent.trim() : "Window"); inner.tabIndex = -1; inner.style.outline = "none";
      openWindows.push({ box, from: lastOutside }); if (!inner.contains(document.activeElement)) inner.focus({ preventScroll: true });
    } else if (!on && at >= 0) { const [w] = openWindows.splice(at, 1); if (w.from && w.from.isConnected && (!document.activeElement || document.activeElement === document.body || box.contains(document.activeElement))) w.from.focus({ preventScroll: true }); }
  });
  if (openWindows.length && !backWaits) { history.pushState({ playced: "window" }, ""); backWaits = true; } else if (!openWindows.length && backWaits) { backWaits = false; goingBack++; history.back(); }
}
{ const watch = new MutationObserver(windowsChanged); document.querySelectorAll(".modal-backdrop").forEach(box => watch.observe(box, { attributes: true, attributeFilter: ["class"] })); }
window.addEventListener("popstate", () => { if (goingBack) { goingBack--; return; } if (!openWindows.length) return; backWaits = false; closeTopWindow(); if (openWindows.length > 1) windowsChanged(); });
document.addEventListener("focusin", e => { if (!e.target.closest(".modal-backdrop")) lastOutside = e.target; });
document.addEventListener("keydown", e => {
  const w = topWindow(); if (!w || e.defaultPrevented) return; if (e.key === "Escape") return closeTopWindow(); if (e.key !== "Tab") return;
  const list = focusable(w.box), first = list[0], last = list[list.length - 1], at = document.activeElement; if (!first) return e.preventDefault();
  if (!w.box.contains(at) || e.shiftKey && (at === first || at === w.box.querySelector(".modal"))) { e.preventDefault(); (e.shiftKey ? last : first).focus(); } else if (!e.shiftKey && at === last) { e.preventDefault(); first.focus(); }
});
const buttonStates = new WeakMap();       // button -> how things stand now, in a few words
const barOptions = o => typeof o === "string" ? (leaving("bar-class"), { className: o }) : o && typeof o === "object" ? o : {};      // it was a class name once
// Something a plugin uses goes with the next plugin API. It still works; a quiet note says what to use then. Contract 62
function leaving(id) { const l = PLAYCED_API.LEAVING[id]; addTechNote("PLUGIN_API_LEAVING", (pluginRunning ? "Plugin " + pluginRunning.name + ": " : "") + l.what + " goes with plugin API " + (PLAYCED_API.VERSION + 1) + ". Use " + l.use + " instead."); }

/*__FDIP_API__*/
/*__FDIP_CARD__*/
/*__FDIP_AUDIT__*/
// --- Screen parts (contract 19). A part is one piece of screen that shows a finished run. It gets a box to draw in and the
// run's record, nothing else. A place is a spot on the page that holds parts; the face says which parts go where.
const PLACES = { "main.summary": ["Main screen", "line"], "results.summary": ["Results window", "full"], "ledger.summary": ["Run history", "line"], "save.summary": ["Save window", "line"],
  "results.picture": ["Results, finished layout", "full"], "results.formula": ["Results, formula", "full"], "results.yardstick": ["Results, how good it is", "full"], "results.graph": ["Results, graph", "full"], "results.replay": ["Results, replay", "full"], "results.exports": ["Results, exports", "full"],
  "results.change": ["Results, change and run again", "full"], "results.cut": ["Results, can it be cut", "full"] };
const FACE_KEY = "playced_face_v1";
const parts = new Map(), mounted = new Map();      // id -> part; box -> [{ part, undo }]
let partRecord;                                    // the run on screen as parts see it: frozen, without its steps. undefined = not made yet
let face = {};                                     // place -> ids to leave out: { "main.summary": ["run-summary"] }
try { const f = JSON.parse(localStorage.getItem(FACE_KEY)); if (f && typeof f === "object") Object.keys(PLACES).forEach(p => { if (Array.isArray(f[p])) face[p] = f[p].filter(x => typeof x === "string"); }); } catch (e) {}
function recordForParts() {
  if (partRecord !== undefined) return partRecord;
  const K = window.FDIP.kernel, bp = K.getLastBlueprint();
  return partRecord = bp ? deepFreeze(JSON.parse(K.exportBlueprint(bp, { includeEvents: false }))) : null;
}
const partsAt = place => Array.from(parts.values()).filter(p => p.places.includes(place)).sort((a, b) => (Number(a.order) || 0) - (Number(b.order) || 0));      // order: a part with a higher one stands further down
const partsFor = place => partsAt(place).filter(p => !(face[place] || []).includes(p.id));
const sumPlaces = () => recordForParts() ? partsFor("main.summary").filter(p => !(Number(p.order) > 0)) : [];      // a part that stands further down adds to a summary, it is none
function emptyPlace(box) { (mounted.get(box) || []).forEach(m => runUndo(m.undo, "part " + m.part.id)); mounted.delete(box); box.replaceChildren(); }
function fillPlaces(only) {                          // only: the start of a place's name. Then parts that show the whole run stay as they are
  for (const box of Array.from(mounted.keys())) if (!box.isConnected) emptyPlace(box);
  document.querySelectorAll("[data-place]").forEach(box => {
    const place = box.dataset.place;
    if (!Object.prototype.hasOwnProperty.call(PLACES, place) || only && (!place.startsWith(only) || (mounted.get(box) || []).some(m => m.part.whole === true))) return;
    emptyPlace(box);
    const record = /^results\./.test(place) ? attemptView(shownAttempt) : recordForParts(), list = [];
    if (record || /^results\.(?!summary)/.test(place) && sessions.some(s => s.units && s.units.length)) for (const part of partsFor(place)) {      // the backup engine leaves no record: null
      const own = document.createElement("div"), undo = [], rec = part.whole === true ? recordForParts() : record;
      box.appendChild(own);
      try {
        const done = part.mount(own, Object.freeze({ place, size: PLACES[place][1], record: rec, attempt: rec === record && record !== recordForParts() ? shownAttempt : null, summary: () => rec && window.FDIP.kernel.summarizeRun(rec), health: () => window.FDIP.kernel.checkLayout(rec),
          openResults: place === "results.summary" ? null : openResults, unit: unitPref() || null }));
        if (typeof done === "function") undo.push(done);
        list.push({ part, undo });
      } catch (e) { own.remove(); console.error("Screen part " + part.id + " failed:", e); }      // the other parts carry on
    }
    mounted.set(box, list);
  });
}
function recordChanged() { partRecord = undefined; attemptViews.clear(); attemptRows = null; shownAttempt = null; fillPlaces(); }

// --- Looking at another attempt. The places of the results window can show any attempt of the run, not only the winner. The run
// itself stays what it is: saving and checking it always means the whole run and its real winner. Contract 29
let shownAttempt = null, attemptRows = null;            // null: the winner
const attemptViews = new Map(), shownWatchers = new Set();
const attemptsOfRun = () => attemptRows || (attemptRows = deepFreeze(window.FDIP.kernel.attemptTable(window.FDIP.kernel.getLastBlueprint())));
const winnerIndex = () => { const bp = window.FDIP.kernel.getLastBlueprint(); return bp && bp.winner ? bp.winner.attemptIndex : null; };
function attemptView(index) {                        // the record of the run with this attempt in the winner's place, or null
  if (index === null || index === winnerIndex()) return recordForParts();
  if (!attemptViews.has(index)) { const K = window.FDIP.kernel, bp = K.getLastBlueprint(), r = bp ? K.attemptRecord(bp, index) : null; attemptViews.set(index, r && deepFreeze(JSON.parse(K.exportBlueprint(r, { includeEvents: false })))); }
  return attemptViews.get(index);
}
function showAttempt(index) {
  const next = index === undefined || index === winnerIndex() ? null : index;
  if (next === shownAttempt) return true;
  if (next !== null && !attemptView(next)) return false;      // its steps are not in this record
  shownAttempt = next; fillPlaces("results.");
  shownWatchers.forEach(fn => { try { fn(shownAttempt); } catch (e) { console.error(e); } });
  return true;
}
// The attempt on show as the parts draw it: like an entry of getSessions(), with its own outline when it is not the winner.
function shownSession() {
  const lead = sessions[0] || null; if (shownAttempt === null || !lead) return lead;
  const K = window.FDIP.kernel, bp = attemptView(shownAttempt), att = bp.attempts.find(a => a.index === shownAttempt);
  return Object.assign(sessionOf(bp, att, bp.finalUnits, bp.unitMeta, { r0: lead.r0, rExpr: lead.rExpr, thetaExpr: lead.thetaExpr }), { outline: PLAYCED_DRAW.fromRun(bp).outline });
}
function sessionOf(bp, att, units, metas, more) {
  const K = window.FDIP.kernel, byId = new Map(metas.map(m => [m.id, m])), o = att && att.spec.overrides || {};
  const own = units.map(u => { const m = byId.get(u.id) || {}, x = Object.assign(K.flatUnit(u, bp.geometry.id) || { x: u.coords[0], y: u.coords[1], r: 0 }, { gen: Number(m.gen) || 0, step: Number(m.n) || 0 });
    if (m.formula && isFinite(m.formula.rad) && isFinite(m.formula.ang)) { x.rad = Number(m.formula.rad); x.ang = Number(m.formula.ang); } return x; });
  return Object.assign({ id: att ? att.index : 1, offset: Number(o.offset) || 0, placement: o.placement === "rows" ? "rows" : undefined, done: true, settled: true, status: "testing", outcome: "",
    stepK: att ? (Number(att.placed) || 0) + (Number(att.skipped) || 0) + 1 : own.length, eta: att && att.metrics ? Number(att.metrics.eta) || 0 : 0, rEff: own.reduce((m, u) => Math.max(m, PLAYCED_DRAW.reachOf(u)), 0),
    units: own, _runner: { units: () => units, metas: () => metas }, _static: true }, more);
}
function openResults(view) {                       // view: "finished", "replay" or "graph" to go straight to one picture
  ["logModal", "saveRunModal"].forEach(id => document.getElementById(id).classList.remove("open"));
  const b = document.querySelector('#promptActions [data-opens="results"]');
  if (b) { b.dataset.view = typeof view === "string" ? view : ""; b.click(); b.dataset.view = ""; } else document.getElementById("statusBanner").textContent = "The results window is switched off.";
}

// What a plugin says is new in its version: { text, help?, picture? }. A web address and a picture inside the text itself, or nothing.
function newsOf(n) {
  if (!n || typeof n !== "object" || typeof n.text !== "string" || !n.text.trim()) return null;
  return { text: n.text.replace(/\s+/g, " ").trim().slice(0, 600), help: typeof n.help === "string" && /^https:\/\/[^\s]{4,300}$/.test(n.help) ? n.help : null, picture: typeof n.picture === "string" && n.picture.length < 4e5 && /^data:image\/(png|webp|jpeg);base64,[A-Za-z0-9+/=]+$/.test(n.picture) ? n.picture : null };
}
// What a plugin says about itself. Its words are text from outside: always shown with textContent, and cut to a sane length.
function readMeta(m) {
  const text = (v, most) => typeof v === "string" ? v.replace(/\s+/g, " ").trim().slice(0, most) : "";
  m = m && typeof m === "object" ? m : {};
  return { title: text(m.title, 60), summary: text(m.summary, 160), version: text(m.version, 20), license: text(m.license, 60), credits: Array.isArray(m.credits) ? m.credits.map(c => text(c, 200)).filter(Boolean).slice(0, 12) : [], features: Array.isArray(m.features) ? m.features.map(f => text(f, 100)).filter(Boolean).slice(0, 12) : [], news: newsOf(m.news) };
}
// The same from a plugin that is not running, read from its text without running it.
function metaFromCode(code) {
  const one = key => { const hit = new RegExp("\\b" + key + '\\s*:\\s*("(?:[^"\\\\\\n]|\\\\.)*")').exec(code || ""); try { return hit ? JSON.parse(hit[1]) : ""; } catch (e) { return ""; } };
  return readMeta({ title: one("title"), summary: one("summary"), version: one("version"), license: one("license") });
}

window.FDIP = {
  apiVersion: PLAYCED_API.VERSION,                    // what a plugin can count on: contract 62
  // Plugins hand over their MODULE here. The app notes its `meta`, checks what it needs, and mounts it.
  registerSkeleton: (mod) => {
    const at = pluginRunning, api = at ? at.api : window.FDIP;
    if (at) pluginInfo.set(at.name, readMeta(mod.meta));
    PLAYCED_API.start(mod, api);
  },
  // Every plugin in the folder: { name, running, on, error, title, summary, version, features }.
  getPlugins: async () => (await (await fetch("/api/plugins?t=" + Date.now())).json()).filter(p => p && p.code).map(p =>
    Object.assign({ name: p.name, shipped: p.shipped === true, changed: p.changed === true, running: loadedPlugins.has(p.name), on: !isPluginDisabled(p.name), error: badPlugins.get(p.name) === p.code ? pluginErrors.get(p.name) || "It could not start" : null },
      loadedPlugins.has(p.name) && pluginInfo.get(p.name) || metaFromCode(p.code))),
  registerPart: (part) => {
    if (!part || typeof part.id !== "string" || !part.id || part.apiVersion !== 1 || typeof part.name !== "string" || typeof part.mount !== "function" || !Array.isArray(part.places) || !part.places.every(p => Object.prototype.hasOwnProperty.call(PLACES, p)))
      throw new Error("A part needs id, apiVersion 1, name, places (" + Object.keys(PLACES).join(", ") + ") and mount(box, api).");
    own("screen part", part.id);
    if (parts.has(part.id)) throw new Error("There is already a part called " + part.id + ". Give yours its own id; people can switch the other one off.");
    parts.set(part.id, part); fillPlaces();
    onPluginUnload(() => { if (parts.get(part.id) === part) { parts.delete(part.id); fillPlaces(); } });
  },
  // A question ready to run: { id, apiVersion: 1, name, about, settings, look: [text], sources: [[name, url]] }. Contract 27
  registerExample: (e) => {
    const texts = v => Array.isArray(v) && v.every(t => typeof t === "string"), K = window.FDIP.kernel;
    if (!e || typeof e.id !== "string" || !/^[\w-]{1,60}$/.test(e.id) || e.apiVersion !== 1 || typeof e.name !== "string" || typeof e.about !== "string" || !e.settings || typeof e.settings !== "object") throw new Error("An example needs id (letters, digits, - and _), apiVersion 1, name, about and settings.");
    if (e.look !== undefined && !texts(e.look) || e.sources !== undefined && !(Array.isArray(e.sources) && e.sources.every(s => texts(s) && s.length === 2 && /^https?:\/\//.test(s[1])))) throw new Error("look is a list of texts, and sources a list of [name, web address].");
    Object.keys(e.settings).forEach(k => { const d = K.SETTINGS.find(x => x.key === k || x.key.startsWith(k + ".")); if (!d) throw new Error("There is no setting called " + k); });
    own("example", e.id); if (examples.has(e.id)) throw new Error("There is already an example called " + e.id + ".");
    const kept = deepFreeze(JSON.parse(JSON.stringify({ id: e.id, name: e.name, about: e.about, settings: e.settings, look: e.look || [], sources: e.sources || [] }))); examples.set(e.id, kept); drawExample();
    onPluginUnload(() => { if (examples.get(e.id) === kept) { examples.delete(e.id); drawExample(); } });
  },
  getExamples: () => Array.from(examples.values()),
  tryExample: (id) => tryExample(id),                 // puts its settings in the sidebar and runs them; false when it cannot now
  // The window that shows them: open(id?) is called with the example to point at. The last one registered is used.
  registerExampleWindow: (open) => { if (typeof open !== "function") throw new Error("An example window is a function."); const before = exampleWindow; exampleWindow = open; drawExample(); onPluginUnload(() => { if (exampleWindow === open) { exampleWindow = before === open ? null : before; drawExample(); } }); },
  // A way to make a border: { id, apiVersion: 1, name, again (its name when there is a border to change), zones (true when it
  // also draws areas to keep free), units (true when it also draws a unit), open(desk) }. desk: { border, zones, start, settings, unit,
  // use(corners, zones), kinds, go(start), setUnit(unit) }. With start "unit" the border is that of one unit. Contract 24
  registerBorderMaker: (m) => {
    if (!m || typeof m.id !== "string" || !m.id || m.apiVersion !== 1 || typeof m.name !== "string" || typeof m.open !== "function") throw new Error("A border maker needs id, apiVersion 1, name and open(desk).");
    own("border maker", m.id);
    if (borderMakers.has(m.id)) throw new Error("There is already a border maker called " + m.id + ".");
    borderMakers.set(m.id, m); sizeHint();
    onPluginUnload(() => { if (borderMakers.get(m.id) === m) { borderMakers.delete(m.id); sizeHint(); } });
  },
  // A part of the mini studio: { id, apiVersion: 1, name, place: "tools" | "options" | "side" | "top", make(studio) -> what it does, and
  // order?, kinds?, of? (the tools whose setting it is), replaces? (the id of a part it stands in for), icon?, title? }. Contract 35
  registerStudioPart: (part) => studioBench.register(part),
  // All of them in order: { part, shown, stoodInBy }. arrangeStudio({ id, shown }), arrangeStudio({ id, by: -1 or 1 }) or arrangeStudio("usual").
  getStudioParts: () => studioBench.list(),
  arrangeStudio: (change) => studioBench.arrange(change),
  // Entries for the menu of a right-click: { id, where: a CSS selector, items({ target, at, event }) -> [{ label, run, note?, keys?, off?, on? } | "-"] }. Contract 33
  addMenu: (menu) => { own("menu", menu && menu.id); const undo = PLAYCED_MENU.add(menu); onPluginUnload(undo); return undo; },
  // Which parts are where. showPart(place, id, false) takes one out of one place; the choice is kept in this browser.
  getFace: () => Object.keys(PLACES).map(p => ({ place: p, name: PLACES[p][0], size: PLACES[p][1], parts: partsAt(p).map(x => ({ id: x.id, name: x.name, shown: !(face[p] || []).includes(x.id) })) })),
  showPart: (place, id, on) => {
    if (!Object.prototype.hasOwnProperty.call(PLACES, place)) throw new Error("There is no place called " + place);
    face[place] = (face[place] || []).filter(x => x !== id).concat(on === false ? [id] : []);
    try { localStorage.setItem(FACE_KEY, JSON.stringify(face)); } catch (e) {}
    fillPlaces();
  },
  fillPlaces: () => fillPlaces(),                      // after a window has added places (data-place) of its own
  // For what FDIP cannot see: timers, observers, listeners on the page, elements you added yourself.
  onCleanup: (fn) => { if (typeof fn === "function") onPluginUnload(fn); },
  syncPlugins: () => fetchAndLoadPlugins(),           // load new and changed plugins, take out removed ones; gives the number changed
  TAU, PHI, PRESETS,
  addNote: (code, text) => addTechNote(code, text),   // a technical detail: run history only, unless expert mode is on
  getUnit: () => shown().length === "mm" ? unitShown || "mm" : null,      // "mm", "cm" or "in" when sizes are real, else null; the numbers themselves are always millimetres then
  saveFile: (name, data, type) => saveFile(String(name), data, type),      // text or a Blob, to the person's downloads
  runAgain: (changes) => runWith(changes),            // the run on screen again with these settings changed; false when it cannot start
  openNews: () => { PLAYCED_NEWS.open(); },           // what is new in PlayCED, to look at again
  openLook: () => { PLAYCED_LOOK.open(); },           // the window for dark, light, high contrast and the size of the text
  color: (name, fade) => PLAYCED_LOOK.color(name, fade),      // a color of the look by its name, as a number, for canvases. Everything else writes var(--name). Contract 34
  get board() { return PLAYCED_BOARD; },              // drawn borders without a screen: checking, snapping, rounding, shapes in pictures. Contract 24
  get audit() { return PLAYCED_AUDIT; },              // line(record): what the audit says, as an element; run(record) and ways(). Contract 65
  // Another way to look at a result: { id, apiVersion: 1, name, says, shares, fits?, cost?, *look(layout, choice, record) -> { ok, found, numbers } }. Contract 65
  registerAudit: (way) => { own("way to audit", way && way.id); onPluginUnload(PLAYCED_AUDIT.add(way, pluginRunning ? pluginRunning.name : "plugin")); },
  get limits() { return LIMITS; },                    // yardsticks(record): plain rows, the best known layout and the proven limit. Contract 23
  get cut() { return PLAYCED_CUT; },                                 // cut files: plan(record, options) and write(plan, "svg" | "dxf", "mm" | "in"). Contract 22
  // Hands something to Report (contract 70): a part such as { what: "text", name, text }, or without one the run you look at. Gives "" or the reason why not.
  toReport: async part => {
    const home = (() => { try { return window.parent !== window && window.parent.PLAYCED_HOME || null; } catch (e) { return null; } })(), bp = part ? null : window.FDIP.kernel.getLastBlueprint(); if (!part && !bp) return "There is no finished run yet.";
    let item = { part }; if (bp) try { const text = window.FDIP.kernel.exportBlueprint(bp, { attempts: "winner" }), name = runName(bp); item = { run: text, name, file: await PLAYCED_SAVED.put("Runs/" + name + ".json", text) }; } catch (e) { return "It was not kept: " + e.message; }
    if (!home || !home.give) return bp ? "It is in Saved. Open Report from the home screen and choose \"From Saved\"." : "Report opens beside this tool on the home screen only."; return home.give("reports", item);
  },
  saveRun: () => openSaveRun(),                       // the dialog that writes the engine's Blueprint to a file
  getSessions: () => sessions,
  getLeader: () => sessions[0] || null,
  // Every attempt of the finished run as numbers, the one the results window shows, and a way to show another. Contract 29
  getAttempts: () => attemptsOfRun(),
  showAttempt: (index) => showAttempt(index === null || index === undefined ? null : Number(index)),      // null for the winner; false when the record holds no steps of it
  getShown: () => shownSession(),
  watchShown: (fn) => { shownWatchers.add(fn); const undo = () => shownWatchers.delete(fn); onPluginUnload(undo); return undo; },      // fn(index), null for the winner
  takeThing: (thing) => takeThing(thing),              // a unit, a container or a question from another screen; false when it cannot be used. Contract 30
  // For the home screen, when you turn from one side of Playcer to another: what this side can use, taking several at once, and what it has. Contract 42
  openFile: async (file) => { if (!/\.js$/i.test(file.name)) return openRunFile(file); byId("pluginNameInput").value = file.name.replace(/\.js$/i, "").replace(/\W+/g, "_").slice(0, 60); byId("pluginCodeInput").value = await file.text(); byId("updaterModal").classList.add("open"); },      // a plugin is only laid out to read; installing stays a press of yours
  // A project (contract 45): the whole question. An example starts by itself, as it does here; a new one has the usual values.
  getProject: () => { const s = Object.assign(readSettings(), { params: jsonCopy(forceParams()) }); return jsonCopy(s); },
  openProject: async (p) => { if (busyWork()) { ask("Stop the sweep first, then open the project.", []); return false; } if (p.example) { for (let i = 0; i < 100 && !examples.has(p.example); i++) await new Promise(r => setTimeout(r, 50)); return examples.has(p.example) && tryExample(p.example); }
    const mine = settingsAndForces(), want = p.question ? window.FDIP.kernel.cleanSettings(p.question) : openingSettings; if (exampleNow) { exampleNow = beforeExample = null; drawExample(); } if (!want || !putAll(want)) return false; if (JSON.stringify(mine) !== JSON.stringify(settingsAndForces())) { beforeThing = mine; byId("tookSays").textContent = (p.name ? "Project: " + p.name : "A new project") + "."; byId("tookBar").hidden = false; } byId("statusBanner").textContent = "Press Start Sweep to run it."; return true; },
  takes: (thing) => !!PLAYCED_THINGS.read(window.FDIP.kernel, thing), takeThings: (list) => takeThings(list), giveThings: () => { const s = readSettings(); return ["unit", "container"].filter(w => w === "unit" ? s.unit !== "custom" || s.unitCorners.length > 2 : s.bounded && (s.shape !== "custom" || s.polygon.length > 2)).map(w => PLAYCED_THINGS.pack(window.FDIP.kernel, w, s, "")); },
  get things() { return PLAYCED_THINGS; },             // pack(), offer(), send(): give things to other screens
  attemptLayout: (index) => { const r = attemptView(Number(index)); return r ? PLAYCED_DRAW.fromRun(r) : null; },      // for a small picture
  getCheckpoints: () => checkpoints,
  // Rendering helpers shared with plugins (see renderLayout above).
  getContainerOutline: () => getContainerOutline(),
  renderLayout: (cvs, layout, opts) => renderLayout(cvs, layout, opts),
  layoutOf: (record) => PLAYCED_DRAW.fromRun(record),      // a finished run as renderLayout wants it; null when it is not flat
  fitCanvas: (cvs) => fitCanvasToCss(cvs),
  unitPath: (ctx, unit, least) => PLAYCED_DRAW.unitPath(ctx, unit, least),      // the outline of one unit, whatever its shape
  watchCanvas: (cvs, fn) => watchCanvas(cvs, fn),
  layoutPrefs: { showRTheo: false },   // shared view preferences (e.g. the optional ring for the smallest possible circle)
  // The settings of the run on screen, or of the controls when there is none (older names; see getSettings).
  getConfig: () => {
    const s = shown();
    return { R: s.R, r0: s.r0, targetN: s.targetN, bounded: s.bounded, shape: s.shape, solveMode: s.solveMode, rExpr: s.rExpr, thetaExpr: s.tExpr, customPolygon: s.polygon };
  },
  getSettings: () => readSettings(),                  // what the next run will use: plain data, a copy (contract 20)
  setSettings: (changes) => { const keys = Object.keys(changes || {}); keys.forEach(k => settingFor(k, changes[k])); keys.forEach(k => setSetting(k, changes[k])); return readSettings(); },      // all of them or none
  openResults: (view) => openResults(view),
  openSweepSet: (factor) => {                         // the planner, with this factor chosen, unless a set is running
    openSetWindow(); if (setWork) return;
    openPlanner(); const pick = document.getElementById("setPick1"); if (Array.from(pick.options).some(o => o.value === factor)) { pick.value = factor; axisEditor(1, setPlan); describePlan(); }
  },
  registerFormula: (key, label, rExpr, thetaExpr) => {
    own("formula", key);
    PRESETS[key] = [rExpr, thetaExpr]; presetNames[key] = label;
    const sel = document.getElementById("formulaPreset");
    if (sel && ![...sel.options].some(o => o.value === key)) {
      const opt = document.createElement("option");
      opt.value = key; opt.textContent = label;
      sel.appendChild(opt);
    }
    onPluginUnload(() => { delete PRESETS[key]; delete presetNames[key]; if (sel) Array.from(sel.options).filter(o => o.value === key).forEach(o => o.remove()); });
  },
  // options: { group, state, className }. group: "results", "system", "sidebar" or your own word. state(): how things stand, in a few words.
  addToolbarButton: (label, onClick, options) => {
    const o = barOptions(options);
    own("button", label);
    const btn = document.createElement("button");
    btn.textContent = label;
    btn.dataset.fdipLabel = label;
    if (pluginRunning && (pluginInfo.get(pluginRunning.name) || {}).summary) btn.title = pluginInfo.get(pluginRunning.name).summary;
    if (o.className) btn.className = o.className;
    if (o.group) btn.dataset.group = String(o.group);
    if (typeof o.state === "function") buttonStates.set(btn, o.state);
    btn.addEventListener("click", onClick);
    const bar = document.getElementById("pluginToolbar");
    // Re-registering the same label (e.g. after a hot reload) replaces the old button.
    const old = Array.from(bar.children).find(b => b.dataset && b.dataset.fdipLabel === label);
    if (old) old.replaceWith(btn); else bar.appendChild(btn);
    onPluginUnload(() => { btn.remove(); arrangeToolbar(); });
    arrangeToolbar();
    return btn;
  },
  // Gives a group of buttons a home of your own. `changed` is called when they change; getToolbar lists them.
  registerToolbarGroup: (group, changed) => {
    own("toolbar group", group); groupHomes.set(group, changed || null); onPluginUnload(() => { groupHomes.delete(group); arrangeToolbar(); });
    arrangeToolbar();
  },
  // The buttons of one group, or all: { label, group, note, state, press }.
  getToolbar: (group) => barButtons().filter(b => group === undefined || b.dataset.group === group).map(b => ({ label: b.textContent.trim(), group: b.dataset.group || null, note: b.title || "",
    state: () => { try { return buttonStates.has(b) ? String(buttonStates.get(b)()) : ""; } catch (e) { return ""; } }, press: () => b.click() })),
  // options: { opens: "results", className }. The first one that opens the results is what every "See the results" button uses.
  addCompletionAction: (label, onClick, options) => {
    const o = barOptions(options);
    own("result button", label);
    const btn = document.createElement("button");
    btn.textContent = label;
    btn.className = o.className === undefined ? "success" : o.className;
    if (o.opens) btn.dataset.opens = String(o.opens);
    btn.dataset.fdipLabel = label;
    btn.addEventListener("click", onClick);
    const bar = document.getElementById("promptActions");
    const old = Array.from(bar.children).find(b => b.dataset && b.dataset.fdipLabel === label);
    if (old) old.replaceWith(btn); else bar.insertBefore(btn, document.getElementById("dismissPromptBtn"));
    onPluginUnload(() => btn.remove());
    return btn;
  },
  // `key` lets a plugin name its hook; by default the function's source is the key,
  // so a hot-reloaded plugin replaces its old hook instead of running twice.
  onSweepComplete: (fn, key) => {
    const k = (pluginRunning ? pluginRunning.name : "") + " " + (key || String(fn));
    const list = pluginHooks.onSweepComplete;
    const i = list.findIndex(h => h._fdipKey === k);
    fn._fdipKey = k;
    if (i >= 0) list[i] = fn; else list.push(fn);
    onPluginUnload(() => dropFrom(list, fn));
  },
  // Called with the finished run's Blueprint, frozen all the way down, after every sweep. Same `key` rule as above.
  onRunComplete: (fn, key) => {
    const k = (pluginRunning ? pluginRunning.name : "") + " " + (key || String(fn)), list = pluginHooks.onRunComplete, i = list.findIndex(h => h._fdipKey === k);
    fn._fdipKey = k;
    if (i >= 0) list[i] = fn; else list.push(fn);
    onPluginUnload(() => dropFrom(list, fn));
  },
  // options: { wide: true } takes most of the screen. Back and Esc close either kind.
  openPluginModal: (htmlContent, options) => {
    const body = document.getElementById("pluginModalBody"), wide = !!(options && options.wide);
    body.innerHTML = htmlContent;
    body.closest(".modal").classList.toggle("wide", wide);
    document.getElementById("pluginModalBackdrop").classList.add("open");
    fillPlaces();
  },
  closePluginModal: () => {
    document.getElementById("pluginModalBackdrop").classList.remove("open");
    document.getElementById("pluginModalBody").replaceChildren();
    fillPlaces();                                     // the parts that were in it stop their timers
    if (shownAttempt !== null) showAttempt(null);      // the next look starts at the winner
    arrangeToolbar();
  },
  containsCircle: (x, y, r) => containsCircle(x, y, r),          // current container, boundary rule included
  getAllowedOverlapUnits: (r0) => getAllowedOverlapUnits(r0),    // > 0 overlap allowed, < 0 gap required
  // No circle smaller than this can hold N equal circles of radius r0 whose centres are at least `spacing` apart
  // (2 r0 when they may only touch). Proven, not fitted: the best known results for small N, and for larger N
  // Oler's inequality (1961), N <= (2/sqrt 3) A + P/2 + 1, on the disc the centres lie in.
  theoreticalMinRadius: (N, r0, spacing = 2 * r0) => LIMITS.leastCircle(N, r0, spacing),
  // The same limit for a finished layout: its full-size units, at the closest spacing they really have. Small gap
  // fillers are left out, so the limit stays true whatever fills the gaps.
  theoreticalRadiusFor: (units) => FDIP.fullSizeCircle(units).limit,
  // The full-size units on their own: how many, the smallest circle around them as they lie now, and that limit.
  fullSizeCircle: (units) => {
    if ((units || []).some(u => u.form)) return { count: 0, limit: 0, x: 0, y: 0, radius: 0 };      // the limit is known for circles only
    const big = (units || []).reduce((m, u) => Math.max(m, u.r), 0);
    const full = (units || []).filter(u => u.r >= big * 0.999).sort((p, q) => p.x - q.x);
    if (!full.length) return { count: 0, limit: 0, x: 0, y: 0, radius: 0 };
    const r0 = full.reduce((m, u) => Math.min(m, u.r), big);
    let near = 2 * r0;
    for (let i = 0; i < full.length; i++) {
      for (let j = i + 1; j < full.length && full[j].x - full[i].x < near; j++) near = Math.min(near, Math.hypot(full[j].x - full[i].x, full[j].y - full[i].y));
    }
    const c = circleAround(full);
    return { count: full.length, limit: FDIP.theoreticalMinRadius(full.length, r0, near), x: c.x, y: c.y, radius: c.r + big };
  }
};

function bindAutoScale(numId, sliderId, isInt) {
  const numEl = document.getElementById(numId);
  const sldEl = document.getElementById(sliderId);
  numEl.addEventListener("input", () => {
    let v = parseFloat(numEl.value);
    if (isNaN(v) || v <= 0) return;
    const whole = isInt && (numId === "targetNNum" || perUnit() === 1);
    if (whole) v = Math.round(v);
    if (v > parseFloat(sldEl.max)) sldEl.max = whole ? Math.ceil(v * 1.5) : +(v * 1.5).toPrecision(3);
    if (v < parseFloat(sldEl.min)) sldEl.min = whole ? Math.max(1, Math.floor(v * 0.5)) : +(v * 0.5).toPrecision(2);
    sldEl.value = v;
    syncOverlapLimits();
    renderAllViewports();
  });
  sldEl.addEventListener("input", () => {
    let v = parseFloat(sldEl.value);
    numEl.value = isInt && (numId === "targetNNum" || perUnit() === 1) ? Math.round(v) : v;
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
  const r0 = Math.max(1e-6, parseFloat(document.getElementById("innerRNum").value) || 16 / perUnit());      // in the unit on screen, like the gap itself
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
  sldEl.max = maxBound; sldEl.step = modeEl.value === "ratio" ? 0.05 : +(r0 / 40).toPrecision(1);
  numEl.value = cur;
  sldEl.value = cur;
}

document.getElementById("unitSelect").addEventListener("change", e => setUnit(e.target.value, true));
["input", "change"].forEach(type => document.getElementById("sidebar").addEventListener(type, sizeHint));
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

document.getElementById("shapeSelect").addEventListener("change", () => { sizeHint(); renderAllViewports(); });
["unitShapeSelect", "unitWidthNum", "unitHeightNum", "unitRoundNum", "turnSelect", "innerRNum"].forEach(id => ["input", "change"].forEach(e => document.getElementById(id).addEventListener(e, () => sizeHint())));
["widthNum", "heightNum"].forEach(id => document.getElementById(id).addEventListener("input", renderAllViewports));
document.getElementById("enforceBoundaryCheck").addEventListener("change", () => { sizeHint(); renderAllViewports(); });
document.getElementById("examplesBtn").addEventListener("click", () => exampleWindow && exampleWindow()); document.getElementById("firstExampleBtn").addEventListener("click", () => exampleWindow && exampleWindow());
document.getElementById("exampleAbout").addEventListener("click", () => exampleWindow && exampleNow && exampleWindow(exampleNow.id)); document.getElementById("exampleBack").addEventListener("click", () => leaveExample(true)); document.getElementById("exampleKeep").addEventListener("click", () => leaveExample(false));
{ const home = (() => { try { return window.parent !== window && window.parent.PLAYCED_HOME || null; } catch (e) { return null; } })(); byId("anotherRow").hidden = !(home && home.another); byId("anotherBtn").addEventListener("click", () => home.another(window.FDIP.giveThings())); }      // different things in one box have a side of their own
document.getElementById("unitDrawBtn").addEventListener("click", () => { if (unitMaker()) openBorder(unitMaker(), "unit"); });
document.getElementById("zonesBtn").addEventListener("click", () => { const m = Array.from(borderMakers.values()).find(x => x.zones); if (m) openBorder(m, "zones"); else setSetting("zones", []); });
["input", "change"].forEach(e => document.getElementById("sidebar").addEventListener(e, refreshAsked));
document.getElementById("viewportCountNum").addEventListener("change", () => { if (!running) buildIdleViewports(); });

function getAllowedOverlapUnits(r0) { return window.FDIP.kernel.overlapLength({ overlap: shown().overlap, r0 }); }
function getContainerVertices(shape, R) { return window.FDIP.kernel.shapeVertices(shape, R, shown().polygon, shown()); }

function distToSegment(px, py, ax, ay, bx, by) {
  const vx = bx - ax, vy = by - ay, wx = px - ax, wy = py - ay;
  const c1 = vx * wx + vy * wy;
  if (c1 <= 0) return Math.hypot(px - ax, py - ay);
  const c2 = vx * vx + vy * vy;
  if (c2 <= c1) return Math.hypot(px - bx, py - by);
  const b = c1 / c2;
  return Math.hypot(px - (ax + b * vx), py - (ay + b * vy));
}

let zoneBox = { of: null, box: null };       // the container with its areas, made once for the settings it belongs to
function containsCircle(x, y, unitR) {
  const now = shown(), { bounded, shape, R, zones } = now;
  if (!bounded) return true;
  if (zones.length) { const K = window.FDIP.kernel; if (zoneBox.of !== now) zoneBox = { of: now, box: K.containerOf(Object.assign({}, now, { margin: 0 })) }; return K.getGeometry("default_circle_geometry").isContained({ coords: [x, y], params: { r: unitR } }, zoneBox.box); }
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
  const { shape, R, zones } = shown();
  if (zones.length) return roomIn(shown());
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
  const bounded = shown().bounded;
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
  const { bounded, R } = shown();
  if (!bounded) return [0, 0];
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

const legacyFormulaCache = new Map();
function evalCustomFormula(expr, n, rStep, r0, R, offset) {
  let fn = legacyFormulaCache.get(expr);
  if (!fn) {
    fn = new Function(
      "n", "k", "r_step", "r0", "R", "offset", "tau", "pi", "phi", "sin", "cos", "tan", "sqrt", "log", "exp", "abs", "floor", "ceil", "PI", "TAU", "PHI",
      "return (" + expr + ");"
    );
    if (legacyFormulaCache.size >= 64) legacyFormulaCache.delete(legacyFormulaCache.keys().next().value);
    legacyFormulaCache.set(expr, fn);
  }
  return fn(n, n, rStep, r0, R, offset, TAU, Math.PI, PHI, Math.sin, Math.cos, Math.tan, Math.sqrt, Math.log, Math.exp, Math.abs, Math.floor, Math.ceil, Math.PI, TAU, PHI);
}

// file: core/fdip_kernel.js
/*__FDIP_KERNEL__*/
/*__FDIP_SHAPES__*/

/*__FDIP_DRAW__*/
/*__FDIP_CUT__*/
/*__FDIP_LIMITS__*/
/*__FDIP_BOARD__*/
/*__FDIP_BENCH__*/
/*__FDIP_THINGS__*/
/*__FDIP_MENU__*/
const { fitCanvas: fitCanvasToCss, watchCanvas } = PLAYCED_DRAW, C = PLAYCED_LOOK.color;
// --- Parts of the mini studio (contract 35): every tool, every setting of a tool and every panel is one. The window itself only has
// the drawing. Which parts are left out, and their order, is the person's choice and stays in this browser.
const studioBench = PLAYCED_BENCH(own, onPluginUnload);      // core/fdip_bench.js

window.FDIP.kernel.FORMULAS.forEach(f => window.FDIP.registerFormula(f.id, f.label, f.r, f.t));

// --- Kernel v2 Page Adapter: steps the engine's own attempts, so they can be drawn while they grow --------
function syncKernelUnitsMirror(sess) {
  const kUnits = sess._runner.units();
  const kMetas = sess._runner.metas();
  const g = sess._runner.geometry;
  const out = new Array(kUnits.length);
  for (let i = 0; i < kUnits.length; i++) {
    const u = kUnits[i];
    const m = kMetas[i] || {};
    const old = sess.units && sess.units[i], same = old && old.of === u && old.x === u.coords[0] && old.y === u.coords[1];      // a unit that did not move looks as it did
    const item = same ? { x: old.x, y: old.y, r: old.r } : window.FDIP.kernel.flatUnit(u, g.id); if (same && old.form) item.form = old.form;
    item.gen = m.gen || 0; item.step = m.n != null ? m.n : 0; Object.defineProperty(item, "of", { value: u });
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

function createAttemptSessionKernel(attemptIdx, r0) {
  const K = window.FDIP.kernel, s = shown(), req = K.requestFrom(s), own = K.attemptSpec(attemptIdx, req.config).overrides, offsetVal = own.offset;      // the engine says what each attempt does
  const cfg = K.attemptConfig(Object.assign(req.config, { solveMode: req.solverMode, container: req.container }), own); if (!own.placement) delete cfg.overrides;
  const runner = K.createAttemptRunner({
    geometry: req.geometry || "default_circle_geometry",
    container: req.container,
    config: cfg,
    stack: "legacy",
    stageParams: sessions.length && sessions[0]._runner ? sessions[0]._runner.stageParams : Object.keys(s.params).length ? s.params : undefined,   // one sweep, one set of settings
    attemptIndex: attemptIdx,
    recordEvents: true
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
    placement: own.placement,
    _runner: runner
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
      runner.finish();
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
      runner.finish();                       // also an attempt that ended early gets its settling and fillers
      syncKernelUnitsMirror(sess);
      return { halted: false, completed: true };
    }
  }
  syncKernelUnitsMirror(sess);
  return { halted: false, completed: false };
}

// Settle every stepped attempt inside the engine, then write the Blueprint from those same attempts.
function recordSweep() {
  const ran = sessions.filter(s => s._runner && !s._static).sort((a, b) => a.id - b.id);
  if (!ran.length) return;
  ran.forEach(s => {
    s._runner.finish();
    syncKernelUnitsMirror(s);
    s.rEff = s.units.reduce((m, u) => Math.max(m, PLAYCED_DRAW.reachOf(u)), 0);
    s.settled = true;
  });
  updateLeaderPromotion();
  const cfg = ran[0]._runner.config, entry = nowRun;
  nowRun = null;                             // from here on it is a finished sweep, also when someone clears the screen before it is stored
  window.FDIP.kernel.runPipeline({ solverMode: cfg.solveMode, geometry: ran[0]._runner.geometry.id, stack: "legacy", config: cfg, container: ran[0]._runner.container,
    ran: ran.map(s => ({ runner: s._runner, index: s.id, offset: s.offset, placement: s.placement, outcome: s.outcome })) })
    .result.then(out => { noteRunResult(out); askAboutRun(out); refreshRunBar(); runFinished(out.blueprint, entry); }).catch(e => { historyEnd(entry, "failed", "It could not be recorded"); console.error("Blueprint not written:", e); });
}

function kernelFinalizeLeader() {
  if (sessions.length > 0 && sessions.at(0)._runner && !sessions.at(0)._static) {
    syncKernelUnitsMirror(sessions.at(0));
  }
}

function createAttemptSession(attemptIdx, offsetVal, r0) {
  let seed = [0, 0];
  const s = shown();
  if (s.bounded && s.topSeedCheck) {
    const top = findTopSeed(r0);
    if (top) seed = top;
  }
  const units = [{ x: seed[0], y: seed[1], r: r0, gen: 0, step: 0 }];
  return {
    id: attemptIdx, offset: offsetVal, units, stepK: 1, done: false,
    eta: computeSessionEfficiency(units), rEff: r0, status: "testing", outcome: "Running...",
    rExpr: s.rExpr,
    thetaExpr: s.tExpr
  };
}

function updateLeaderPromotion() {
  if (sessions.length === 0) return;
  // The same rule as the engine: Fill wants the most full-size units, then efficiency; the other modes want efficiency.
  const fill = shown().solveMode === "fill", full = s => fill ? s.units.reduce((n, u) => n + (u.gen ? 0 : 1), 0) : 0;
  let best = sessions[0], most = full(best);
  for (const s of sessions) { const n = full(s); if (n > most || (n === most && s.eta > best.eta)) { best = s; most = n; } }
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

// Describes the container so plugins can draw it. Vertices are in math coordinates (y up).
function getContainerOutline() {
  const { R, shape: shapeValue, bounded, zones } = shown();
  const verts = shapeValue === "circle" ? null : getContainerVertices(shapeValue, R);
  const polygon = !!(verts && verts.length >= 3);
  const extent = polygon ? verts.reduce((m, v) => Math.max(m, Math.hypot(v[0], v[1])), 0) : R;
  return {
    shape: polygon ? shapeValue : "circle",
    R: R,
    bounded,
    vertices: polygon ? verts.map(v => [v[0], v[1]]) : null,
    zones: bounded ? zones : [],
    extent: extent,
    area: containerArea()
  };
}

// Without an outline of its own a layout is drawn in the container on screen.
function renderLayout(cvs, layout, opts) {
  const real = shown().length === "mm" ? { ruler: window.FDIP.kernel.LENGTH_UNITS[(u => u && u !== "none" ? u : "mm")(unitPref())] } : null;
  return PLAYCED_DRAW.layout(cvs, layout.outline ? layout : Object.assign({}, layout, { outline: getContainerOutline() }), Object.assign({}, real, opts));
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

const viewCount = () => Math.max(1, parseInt((byId("viewportCountNum") || {}).value) || 1);
function rebuildViewportDOM() {
  const grid = document.getElementById("viewportGrid");
  const maxViews = viewCount();
  const visible = sessions.slice(0, maxViews);
  grid.innerHTML = "";
  visible.forEach((sess) => {
    const card = document.createElement("div");
    card.className = "attempt-card " + (sess.status === "leader" ? "leader" : sess.status === "overtaken" ? "overtaken" : "");
    const badgeClass = sess.status === "leader" ? "badge-leader" : sess.status === "overtaken" ? "badge-overtaken" : "badge-testing";
    const badgeText = sess.outcome === "Idle" ? "Ready" : sess.status === "leader" ? running ? "Best so far" : "Best" : sess.status === "overtaken" ? "Overtaken" : sess.done ? "Tried" : "Running";
    const header = document.createElement("div");
    header.className = "attempt-header";
    header.innerHTML = `<span><b>Attempt #${sess.id}</b>${sess.outcome === "Idle" ? "" : (sess.placement === "rows" ? rowWord(sess) : ", offset " + sess.offset.toFixed(2)) + ": " + (sess.eta * 100).toFixed(2) + "% covered"}</span><span class="attempt-badge ${badgeClass}">${badgeText}</span>`;
    const cvs = document.createElement("canvas");
    cvs.className = "attempt-canvas"; cvs._sess = sess; cvs.setAttribute("role", "img"); cvs.setAttribute("aria-label", sess.outcome === "Idle" ? "The empty container" : "Attempt " + sess.id + ": " + (sess.units || []).filter(u => !u.gen).length + " units, " + (sess.eta * 100).toFixed(2) + "% covered. The summary above says more");
    card.appendChild(header); card.appendChild(cvs); grid.appendChild(card);
  });
  // Cards only get their final width once ALL of them are in the grid, so size and draw in a second pass.
  refreshViewportCanvases(grid, true);
  watchViewportGrid(grid);
}

function drawSingleViewport(cvs, sess) {
  const outline = getContainerOutline();
  renderLayout(cvs, { units: sess && sess.units ? sess.units : [], outline: outline }, { extent: Math.max(outline.vertices ? 0 : outline.R, outline.extent, sess ? sess.rEff : 0) });
}

function renderAllViewports() { rebuildViewportDOM(); }
PLAYCED_LOOK.onChange(() => { refreshAsked(); renderAllViewports(); });      // pictures that nothing else draws again when the look changes

function buildIdleViewports() {
  if (runRecord) { rebuildViewportDOM(); return; }      // changing the view count keeps the results
  const nViews = viewCount();
  sessions = [];
  for (let i = 1; i <= nViews; i++) {
    sessions.push({ id: i, offset: 0, units: [], stepK: 0, done: true, eta: 0, rEff: 0, status: "testing", outcome: "Idle" });
  }
  rebuildViewportDOM();
}

function applyInterstitialStepDown(sess, r0, overlapUnits) {
  const { stepDown, bounded, R } = shown();
  if (!stepDown) return;
  const r1 = r0 * 0.154701;
  if (r1 < 1.5) return;
  const scanR = bounded ? R : computeEnclosingRadius(sess.units);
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

const closeOf = w => !!(w._runner && w._runner.metas) && w._runner.metas().some(m => Array.isArray(m.tags) && m.tags[0] === "close"), rowWord = w => closeOf(w) ? ", close together" : ", in rows";
const wonText = w => !w ? "" : w.placement === "rows" && closeOf(w) ? "Pushed close together they did better than by the formula (attempt #" + w.id + ")." : w.placement === "rows" ? "Rows did better than the formula (attempt #" + w.id + ")." : "Attempt #" + w.id + " won.";
function finishSweep(headline) {
  running = false;
  updateLeaderPromotion();
  kernelFinalizeLeader();
  recordSweep();
  renderAllViewports();
  const btn = document.getElementById("toggleRunBtn");
  btn.textContent = "Start Sweep"; btn.classList.remove("running");
  const winner = sessions[0];
  if (window.FDIP.kernel.getEngine() === "v1") historyEnd(nowRun, "done");
  if (!headline) document.getElementById("metricsBanner").textContent = "";      // the summary below says how it went
  document.getElementById("statusBanner").textContent = headline || ("Sweep complete.");
  document.getElementById("promptHeadline").textContent = "Done.";
  document.getElementById("completionPrompt").classList.add("show");
  pluginHooks.onSweepComplete.forEach(fn => { try { fn(winner, sessions); } catch (e) { console.error(e); } });
  renderAllViewports();    // plugins may move units (clumping): draw the layout they left
  recordChanged();
  if (sumPlaces().length) { document.getElementById("promptSummaryText").textContent = wonText(winner); return; }
  // Without a summary part, or with the backup engine: written last, from the units themselves, so it matches the picture.
  const reach = winner ? winner.units.reduce((m, u) => Math.max(m, PLAYCED_DRAW.reachOf(u)), 0) : 0;
  document.getElementById("promptSummaryText").textContent = "Leader: Attempt #" + (winner ? winner.id : 1) +
    " | Efficiency: " + (winner ? (winner.eta * 100).toFixed(2) : "0.00") + "% | Farthest unit edge: " + reach.toFixed(1);
}

// Fit mode (kernel v2): the kernel searches for the smallest container, then the page shows that answer.
let fitHandle = null;
function runFitSweep() {
  const s = shown(), req = window.FDIP.kernel.requestFrom(s);
  const status = document.getElementById("statusBanner"), entry = nowRun;
  const stop = (msg) => {
    historyEnd(entry, "failed", msg);
    running = false; fitHandle = null;
    const btn = document.getElementById("toggleRunBtn");
    btn.textContent = "Start Sweep"; btn.classList.remove("running");
    clearResults(msg);
  };
  if (!req.container) return stop("The smallest container needs \"Keep inside the container\".");
  status.textContent = "Fitting the smallest container...";
  const handle = window.FDIP.kernel.runPipeline(req);
  fitHandle = handle;
  handle.result.then(res => {
    if (fitHandle !== handle) return;                    // stopped or replaced
    fitHandle = null;
    noteRunResult(res); askAboutRun(res); refreshRunBar();
    const win = res.winner && res.attempts.find(a => a.index === res.winner.winnerId);
    if (!win || res.status !== "complete") return stop("Fit: no feasible size found (" + res.status + "). Raise the step cap or change the formula.");
    const c = win.spec.container;
    if (runRecord) runRecord.settings.R = +c.params.R.toFixed(3);   // the run keeps its fitted size
    const sides = window.FDIP.kernel.rectangleOf(c); if (runRecord && sides) Object.assign(runRecord.settings, sides, { R: c.params.R });
    if (runRecord && c.params.preset === "custom" && c.params.vertices) runRecord.settings.polygon = c.params.vertices.map(v => [v[0], v[1]]);
    const sess = { id: win.index, offset: win.spec.overrides.offset || 0, placement: win.spec.overrides.placement, r0: s.r0, done: true, status: "testing", outcome: "Fit Complete",
      rExpr: s.rExpr, thetaExpr: s.tExpr, stepK: win.placed + win.skipped + 1,
      eta: win.eta, rEff: win.rEff != null ? win.rEff : s.r0,
      units: win.units.map((u, i) => {
        const m = win.unitMeta[i], o = Object.assign(window.FDIP.kernel.flatUnit(u, res.blueprint.geometry.id), { gen: m.gen || 0, step: m.n != null ? m.n : 0 });
        if (m.formula) { o.rad = m.formula.rad; o.ang = m.formula.ang; }
        return o;
      }),
      _runner: { units: () => win.units, metas: () => win.unitMeta }, _static: true, settled: true };
    sess.rEff = sess.units.reduce((m, u) => Math.max(m, PLAYCED_DRAW.reachOf(u)), 0);
    sessions = [sess]; leaderSessionId = null;
    checkpoints.unshift({ attempt: sess.id, offset: sess.offset, placed: sess.units.length, r_eff: +sess.rEff.toFixed(2), efficiency_pct: +(sess.eta * 100).toFixed(2), outcome: "Fit R=" + c.params.R.toFixed(2) });
    document.getElementById("metricsBanner").textContent = "Smallest R: " + (s.length === "mm" ? sizeSays(c.params.R, s) : c.params.R.toFixed(2)) + " | Sizes tried: " + res.attempts.length +
      (res.winner && res.winner.monotone === "violated" ? " | Fit was not monotone: extra sizes checked" : "");
    runFinished(res.blueprint, entry);
    finishSweep("Fit Complete! Smallest container R = " + (s.length === "mm" ? sizeSays(c.params.R, s) : c.params.R.toFixed(2)));
  }).catch(e => { if (fitHandle === handle) stop("Fit failed: " + e.message); });
}

// A pause keeps the sweep where it is, for as long as the page is open. Nothing is computed meanwhile.
function pauseSweep() {
  if (!running || fitHandle) return;
  paused = !paused; if (timerId) clearTimeout(timerId);
  if (paused) document.getElementById("statusBanner").textContent = "Paused at attempt " + (nextAttemptIdx - 1) + " of " + totalAttempts + ". Continue picks up right there.";
  else stepSweep();
  refreshRunBar();
}
function haltSweep(why) {
  const btn = document.getElementById("toggleRunBtn");
  running = false; btn.textContent = "Start Sweep"; btn.classList.remove("running");
  document.getElementById("statusBanner").textContent = "Auto-Halted: Formula Error - " + why;
  historyEnd(nowRun, "failed", "The formula failed: " + why); refreshRunBar();
}
function stepSweep() {
  if (!running || paused) return;
  // How the page paces and shows the work may change while it runs. What is computed may not: that is the run's own settings.
  const hw = HARDWARE[(byId("hardwarePreset") || { value: "laptop" }).value];
  const execMode = (byId("execModeSelect") || { value: "sequential" }).value, nViews = viewCount();
  const { r0, R, targetN, mode, bounded, jitter, maxSteps, rExpr, tExpr } = runRecord.settings;
  const overlapUnits = getAllowedOverlapUnits(r0), rStep = Math.max(0.5, (2 * r0) - overlapUnits);

  const maxConcurrent = execMode === "parallel" ? nViews : 1;
  const activeCount = sessions.filter(s => !s.done).length;
  if (activeCount < maxConcurrent && nextAttemptIdx <= totalAttempts) {
    const toSpawn = Math.min(maxConcurrent - activeCount, totalAttempts - nextAttemptIdx + 1);
    const useV2 = window.FDIP.kernel.getEngine() === "v2";
    for (let i = 0; i < toSpawn; i++) {
      const idx = nextAttemptIdx++;
      sessions.push(useV2 ? createAttemptSessionKernel(idx, r0) : createAttemptSession(idx, runRecord.settings.offset + (idx - 1) * jitter, r0));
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
        return haltSweep(adv.message);
      }
      if (adv.completed) {
        checkpoints.unshift({
          attempt: sess.id, offset: Number(sess.offset.toFixed(4)), placed: sess.units.length,
          r_eff: Number(sess.rEff.toFixed(2)), efficiency_pct: Number((sess.eta * 100).toFixed(2)), outcome: sess.outcome
        });
      }
      continue;
    }
    for (let b = 0; b < hw.batchSize; b++) {
      if (sess.units.length >= targetN || sess.stepK > maxSteps) {
        sess.done = true;
        sess.outcome = sess.units.length >= targetN ? "Target Reached" : "Step Cap Reached";
        applyInterstitialStepDown(sess, r0, overlapUnits);
        checkpoints.unshift({
          attempt: sess.id, offset: Number(sess.offset.toFixed(4)), placed: sess.units.length,
          r_eff: Number(sess.rEff.toFixed(2)), efficiency_pct: Number((sess.eta * 100).toFixed(2)), outcome: sess.outcome
        });
        break;
      }
      let rad, ang;
      try {
        rad = evalCustomFormula(rExpr, sess.stepK, rStep, r0, R, sess.offset);
        ang = evalCustomFormula(tExpr, sess.stepK, rStep, r0, R, sess.offset);
      } catch (err) {
        return haltSweep(err.message);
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
  document.getElementById("statusBanner").textContent = "Running. Best so far: attempt #" + (sessions[0] ? sessions[0].id : 1);
  document.getElementById("metricsBanner").textContent = "Best so far: " + bestPct + "% covered | " + completedCount + " of " + totalAttempts + " attempts done";
  timerId = setTimeout(stepSweep, hw.delayMs);
}

document.getElementById("toggleRunBtn").addEventListener("click", () => {
  if (sizeSearch) { sizeSearch.stop = true; return; }
  if (fileCheck) { fileCheck.stop = true; return; }
  if (running) {
    running = false; if (timerId) clearTimeout(timerId);
    // Attempts that are done stay done: the best of them is the result. One that is half built is no attempt.
    const whole = window.FDIP.kernel.getEngine() === "v2" && !fitHandle ? sessions.filter(x => x.done && x._runner) : [];
    if (whole.length) {
      const n = whole.length, early = n < totalAttempts;      // stopped in the moment the last one was done: that is a complete run
      sessions = whole; paused = false; finishSweep(early ? "Stopped after " + n + " of " + totalAttempts + " attempts. The best of them is kept." : null);
      if (early) document.getElementById("promptHeadline").textContent = "Stopped early.";
      document.getElementById("metricsBanner").textContent = ""; return;
    }
    const fitted = !!fitHandle; if (fitHandle) { fitHandle.cancel(); fitHandle = null; }
    const btn = document.getElementById("toggleRunBtn");
    btn.textContent = "Start Sweep"; btn.classList.remove("running");
    document.getElementById("statusBanner").textContent = fitted ? "Stopped before the search was done, so there is nothing to keep." : "Stopped before the first attempt was done, so there is nothing to keep. \"Pause\" keeps your place.";
    historyEnd(nowRun, "stopped");
    sessions.forEach(x => { x.stopped = true; });
    if (!sessions.some(x => x.units && x.units.length)) clearResults("Stopped.");
    return;
  }
  closeAsk();
  if (!sweepReady()) return;
  document.getElementById("completionPrompt").classList.remove("show");
  runRecord = { settings: readSettings(), asked: settingsNow(), again: againFrom }; refreshRunBar();
  totalAttempts = runRecord.settings.attempts;
  window.FDIP.kernel.clearLastBlueprint(); recordChanged();
  sessions = []; checkpoints = []; leaderSessionId = null; nextAttemptIdx = 1; running = true; paused = false;
  historyBegin();
  const btn = document.getElementById("toggleRunBtn");
  btn.textContent = "Stop Sweep"; btn.classList.add("running");
  const now = runRecord, begin = () => { if (!running || runRecord !== now) return; if (window.FDIP.kernel.getEngine() === "v2" && now.settings.solveMode === "fit") runFitSweep(); else stepSweep(); };
  if (now.settings.unit === "circle" || now.settings.mode !== "rows") return begin();
  document.getElementById("statusBanner").textContent = "Working out how these units fit together...";      // up to a few seconds for some shapes, so the words come first
  timerId = setTimeout(begin, 40);
});

function showModeHint() {
  const say = { fit: "The size above is only where the search starts." };
  document.getElementById("modeHint").textContent = say[document.getElementById("solveModeSelect").value] || "";
}
document.getElementById("solveModeSelect").addEventListener("change", showModeHint); showModeHint();
document.getElementById("clearResultsBtn").className = document.getElementById("openLogBtn").className;
document.getElementById("saveRunBtn").addEventListener("click", openSaveRun);
document.getElementById("saveRunClose").addEventListener("click", closeSaveRun);
document.getElementById("saveRunGo").addEventListener("click", saveRunNow);
document.getElementById("saveRunChoices").addEventListener("change", describeSave);
document.getElementById("rerunCheckBtn").addEventListener("click", askRerun);
document.getElementById("compareRunBtn").addEventListener("click", openCompare);
document.getElementById("sweepSetBtn").addEventListener("click", openSetWindow);
document.getElementById("setClose").addEventListener("click", () => document.getElementById("setModal").classList.remove("open"));
document.getElementById("setPlanner").addEventListener("input", e => { if (/^setPick/.test(e.target.id)) axisEditor(+e.target.id.slice(-1), setPlan); describePlan(); });
document.getElementById("setStart").addEventListener("click", startSet);
document.getElementById("setBack").addEventListener("click", () => { sayInSet(""); showSet(); });
document.getElementById("setNew").addEventListener("click", openPlanner);
document.getElementById("setPlay").addEventListener("click", () => { if (setWork) pauseSet(); else playSet(); });
document.getElementById("setSave").addEventListener("click", saveSet);
document.getElementById("setCompare").addEventListener("click", compareSetRuns);
document.getElementById("setMeasure").addEventListener("change", drawSetChart);
document.getElementById("compareClose").addEventListener("click", () => document.getElementById("compareModal").classList.remove("open"));
document.getElementById("comparePrev").addEventListener("click", comparePrevious);
document.getElementById("compareFile").addEventListener("click", () => document.getElementById("compareFileInput").click());
document.getElementById("compareFileInput").addEventListener("change", e => { const f = e.target.files[0]; e.target.value = ""; if (f) compareWithFile(f); });
document.getElementById("openRunBtn").addEventListener("click", () => document.getElementById("openRunFile").click());
document.getElementById("openRunFile").addEventListener("change", e => { const f = e.target.files[0]; e.target.value = ""; if (f) openRunFile(f); });
document.getElementById("clearResultsBtn").addEventListener("click", () => clearResults());
["input", "change", "click"].forEach(type => document.addEventListener(type, refreshRunBar));

document.getElementById("dismissPromptBtn").addEventListener("click", () => document.getElementById("completionPrompt").classList.remove("show"));
document.getElementById("openLogBtn").addEventListener("click", openHistory);
document.getElementById("showLastBtn").addEventListener("click", () => { const e = lastKept(); if (e) showKeptRun(e); });
document.getElementById("useSettingsBtn").addEventListener("click", () => { if (runRecord && runRecord.usable && !busyWork()) takeSettings(runRecord.usable); });
document.getElementById("pauseBtn").addEventListener("click", pauseSweep);
// Leaving while a sweep runs would lose it. The browser asks first, in its own words.
window.addEventListener("beforeunload", e => { if (running) { e.preventDefault(); e.returnValue = ""; } });

// --- Right-click (contract 33). Every entry is a short way to something that also has a button; nothing is only here.
{
  const { add, press } = PLAYCED_MENU, sliders = { outerRSlider: "R", innerRSlider: "r0", targetNSlider: "targetN", overlapSlider: "overlap.value" };
  add({ id: "main screen", where: "#main", items: ({ target }) => {
    if (target.closest("button")) return []; const card = target.closest(".attempt-card"), cvs = card && card.querySelector("canvas"), done = !!runRecord && !running, results = done && !!document.querySelector('#promptActions [data-opens="results"]'), makers = Array.from(borderMakers.values()), free = !busyWork();
    const drawn = (label, m, start) => free && m && { label, run: () => openBorder(m, start) };
    return [press(byId("toggleRunBtn")) || { label: byId("toggleRunBtn").textContent.trim(), run: () => byId("toggleRunBtn").click() }, press(byId("pauseBtn")), results && { label: "See the results", run: () => openResults() }, results && { label: "Watch it being placed", run: () => openResults("replay") }, "-",
      cvs && cvs._sess && cvs._sess.units.length > 0 && { label: "Save this picture", run: () => cvs.toBlob(b => saveFile("playced-layout.png", b)) }, ...["saveRunBtn", "compareRunBtn", "showLastBtn", "useSettingsBtn", "clearResultsBtn"].map(id => press(byId(id))), "-",
      drawn("Draw the container", makers[0]), boxed(readSettings()) && drawn("Keep areas free", makers.find(m => m.zones), "zones"), drawn("Draw a unit", unitMaker(), "unit"), "-", { label: "Open another tool", run: () => { window.top.location.href = "/home#open=placer,doors"; } }];
  } });
  add({ id: "settings", where: "#sidebar .row, #sidebar input[type=range]", items: ({ at }) => {
    const K = window.FDIP.kernel, key = sliders[at.id] || Object.keys(CONTROLS).find(k => at.contains(byId(CONTROLS[k]))), d = K.SETTINGS.find(x => x.key === key); if (!d) return [];
    const now = readSettings(), usual = openingSettings && K.getSetting(openingSettings, key), choice = (d.choices || []).find(c => c.value === usual), says = d.kind === "switch" ? (usual ? "on" : "off") : choice ? choice.label : isLengthControl(d) && typeof usual === "number" ? sizeSays(usual) : d.kind === "formula" ? (K.FORMULAS.find(f => f.r === usual || f.t === usual) || { label: "" }).label : String(usual), name = K.settingLabel(d, now);
    return [{ title: name + (d.help ? ": " + d.help : "") }, usual !== undefined && usual !== null && { label: "Usual value" + (says ? " (" + says + ")" : ""), off: busyWork() || JSON.stringify(K.getSetting(now, key)) === JSON.stringify(usual), run: () => setSetting(key, usual) },
      !busyWork() && setAxes().list.some(a => a.key === key) && { label: "Try several values", note: "Plans a sweep set that changes this", run: () => window.FDIP.openSweepSet(key) }];
  } });
  add({ id: "run history", where: "#historyList [data-run]", items: ({ at }) => {
    const e = history_.find(x => x.id === at.dataset.run); if (!e) return []; const all = Array.from(at.querySelectorAll("button")).concat(...runDetails(e, historyButton).querySelectorAll("button"));
    return all.filter(b => !b.hasAttribute("aria-expanded")).map(b => ({ label: b.hasAttribute("aria-pressed") ? (e.star ? "Take the star away" : "Give it a star") : b.textContent, note: b.title, run: () => b.click() }));
  } });
}
document.getElementById("clearNotesBtn").addEventListener("click", () => { techNotes = []; renderTechNotes(); });
document.getElementById("historyCompare").addEventListener("click", compareKeptRuns);
document.getElementById("historyKeep").addEventListener("change", e => keepHistory(e.target.checked));
document.getElementById("closeLogBtn").addEventListener("click", () => document.getElementById("logModal").classList.remove("open"));
document.getElementById("expertNotesToggle").addEventListener("change", e => setExpertNotes(e.target.checked));
document.getElementById("techNoteBar").addEventListener("click", openHistory);
setExpertNotes(expertNotes);
if (window.FDIP.blueprint && window.FDIP.blueprint.verify) {
  const verify = window.FDIP.blueprint.verify;
  window.FDIP.blueprint.verify = (bp, opts) => { const r = verify(bp, opts); r.warnings.forEach(c => addTechNote(c)); return r; };
}
document.getElementById("clearLogBtn").addEventListener("click", () => removeRuns(kept().filter(e => !e.star)));

// --- Software Updater / Plugin Loader Logic ---
const loadedPluginNames = new Set();
const loadedPlugins = new Map();        // name -> { code, undo: [], builtIn }; a built-in one came with a one-file bundle

// Engine parts a plugin registers are its own, and are taken out with it. The built-in ones belong to the app.
Object.entries(window.FDIP.kernel.listStages()).forEach(([stage, list]) => list.forEach(s => owners.set('stage "' + stage + ":" + s.id + '"', "")));
[["registerStage", "stage", (a) => a[0] + ":" + ((a[2] || {}).id), (a) => window.FDIP.kernel.unregisterStage(a[0], a[2].id)],
 ["registerConstraintTerm", "energy term", (a) => (a[0] || {}).id, (a) => window.FDIP.kernel.unregisterConstraintTerm(a[0].id)]
].forEach(([name, kind, idOf, remove]) => {
  const add = window.FDIP.kernel[name];
  window.FDIP[name] = (...args) => {
    own(kind, idOf(args));
    const out = add(...args), o = kind === "stage" && args[2] || {};
    if (typeof o.params === "function") { forceControls.set(o.id, { params: o.params, setParams: typeof o.setParams === "function" ? o.setParams : null, plugin: pluginRunning ? pluginRunning.name : "" }); onPluginUnload(() => forceControls.delete(o.id)); }
    onPluginUnload(() => remove(args));
    return out;
  };
});

function unloadPlugin(name) {
  const p = loadedPlugins.get(name);
  if (!p) return;
  loadedPlugins.delete(name); loadedPluginNames.delete(name);
  runUndo(p.undo, name);
}
function runUndo(list, name) {
  for (const undo of list.splice(0).reverse()) { try { undo(); } catch (err) { console.error("Plugin cleanup error in " + name, err); } }
}
function startPlugin(name, code, builtIn) {
  const undo = [], within = (fn) => { const before = [pluginNow, pluginRunning]; pluginNow = undo; pluginRunning = { name, api: mine }; try { return fn(); } finally { [pluginNow, pluginRunning] = before; } };
  pluginInfo.set(name, metaFromCode(code));
  // The plugin's own view of FDIP: the same object, but what it adds later (from a click or a timer) is noted too.
  const wrapped = new Map();
  const mine = new Proxy(window.FDIP, { get(t, k) {
    const v = t[k];
    if (typeof v !== "function" || !/^(add|register|on[A-Z])/.test(String(k))) return v;
    if (!wrapped.has(v)) wrapped.set(v, function (...args) { return within(() => v.apply(t, args)); });
    return wrapped.get(v);
  } });
  try { within(() => new Function("FDIP", code)(mine)); }
  catch (err) { runUndo(undo, name); throw err; }
  loadedPlugins.set(name, { code, undo, builtIn: !!builtIn }); loadedPluginNames.add(name);
}
function loadPlugin(name, code) {       // true if it is now running this code
  const old = loadedPlugins.get(name);
  unloadPlugin(name);
  try { startPlugin(name, code); return true; }
  catch (err) {
    console.error("Plugin error in " + name, err); pluginErrors.set(name, String(err && err.message || err).slice(0, 200));
    if (old) { try { startPlugin(name, old.code); } catch (e) { console.error("Could not restore " + name, e); } }
    return false;
  }
}

// Plugins switched off in History & Health. The list is saved on the server, next to the install, so every
// host on this machine shares it. History & Health can never be switched off: it holds "Enable".
let disabledNames = new Set();
function isPluginDisabled(name) {
  return name !== "version_history" && disabledNames.has(name);
}
async function loadDisabledNames() {
  try {
    const data = await (await fetch("/api/disabled")).json();
    disabledNames = new Set(data.disabled || []);
    return;
  } catch (e) { /* no server (a standalone file): use this browser's copy */ }
  try { disabledNames = new Set(JSON.parse(localStorage.getItem("fdip_disabled_modules_v1") || "[]")); } catch (e) {}
}
function getDisabledPlugins() { return Array.from(disabledNames); }
async function setDisabledPlugins(names) {
  disabledNames = new Set(names.filter(n => n !== "version_history"));
  try { localStorage.setItem("fdip_disabled_modules_v1", JSON.stringify(Array.from(disabledNames))); } catch (e) {}
  try {
    await fetch("/api/disabled", { method: "POST", headers: { "Content-Type": "application/json" },
                                   body: JSON.stringify({ disabled: Array.from(disabledNames) }) });
  } catch (e) { /* offline copy only */ }
}

const pluginErrors = new Map();
const badPlugins = new Map();           // code that failed to start, so auto-sync does not retry it every few seconds
// A built-in part is not what was shipped: something, or someone, changed the file.
function sayChanged(names) { ask((names.length === 1 ? "One built-in part has" : names.length + " built-in parts have") + " changed on this computer: " + names.join(", ") + ". If that was not you, get a fresh copy of PlayCED.", []); }
// What is new, once: of the plugins that run, and of PlayCED itself when no home screen has said it. Never while a sweep runs; then it waits.
function sayNews() {
  if (running || typeof PLAYCED_NEWS === "undefined") return; const own = PLAYCED_NEWS.plugins(Array.from(loadedPlugins.keys()).map(name => Object.assign({ name }, pluginInfo.get(name))));
  if (window.parent === window && !window.opener) PLAYCED_NEWS.greet(own); else if (own.length) PLAYCED_NEWS.open({ plugins: own });
}
window.fdipSay = () => { try { const s = readSettings(); return "Settings: " + window.FDIP.kernel.describeSettings(s, [], unitPref()) + ". r(n) = " + s.rExpr + ", theta(n) = " + s.tExpr; } catch (e) { return ""; } };      // the question of this screen in words, for a report: never a half-finished layout
async function fetchAndLoadPlugins() {
  window.FDIP.isPluginDisabled = isPluginDisabled;
  window.FDIP.getDisabledPlugins = getDisabledPlugins;
  window.FDIP.setDisabledPlugins = setDisabledPlugins;
  await loadDisabledNames();
  let changed = 0;
  const failed = [];
  try {
    const res = await fetch("/api/plugins?t=" + Date.now());
    const list = await res.json(), other = list.filter(p => p && p.changed).map(p => (metaFromCode(p.code).title || p.name));
    if (other.length && !sayChanged.done) { sayChanged.done = true; sayChanged(other); }
    const wanted = list.filter(p => p && p.code && !isPluginDisabled(p.name));
    [...loadedPlugins.keys()].filter(n => !loadedPlugins.get(n).builtIn && !wanted.some(p => p.name === n)).forEach(n => { unloadPlugin(n); changed++; });
    wanted.forEach(p => {
      const now = loadedPlugins.get(p.name);
      if (now && (now.builtIn || now.code === p.code) || badPlugins.get(p.name) === p.code) return;
      if (loadPlugin(p.name, p.code)) { badPlugins.delete(p.name); changed++; }
      else { badPlugins.set(p.name, p.code); failed.push(p.name); }
    });
    document.getElementById("pluginCount").textContent = loadedPluginNames.size;
    document.getElementById("updaterStatus").textContent =
      (loadedPluginNames.size > 0 ? "Active plugins: " + [...loadedPluginNames].join(", ") : "Installed plugins: none") +
      (failed.length ? ". Could not start: " + failed.join(", ") + " (a version that worked before is kept)" : "");
  } catch (e) {
    console.error("Failed to fetch plugins:", e);
  }
  if (!fetchAndLoadPlugins.done) { fetchAndLoadPlugins.done = true; startThings(); }      // the first time: everything is there now
  sayNews();
  return { changed, failed };
}

document.getElementById("openUpdaterBtn").addEventListener("click", () => document.getElementById("updaterModal").classList.add("open"));
document.getElementById("closeUpdaterBtn").addEventListener("click", () => document.getElementById("updaterModal").classList.remove("open"));
document.getElementById("reloadPluginsBtn").addEventListener("click", () => { badPlugins.clear(); fetchAndLoadPlugins(); });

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
    badPlugins.clear();
    const { failed } = await fetchAndLoadPlugins();
    const file = String(out.saved || "").split(/[\\/]/).pop().replace(/\.js$/, ""), info = pluginInfo.get(file) || {};
    if (!failed.length) document.getElementById("updaterStatus").textContent = "Installed & applied: " + (info.title || out.saved) + ". " + (info.summary || "It does not say what it does.");
  } else {
    document.getElementById("updaterStatus").textContent = "Error: " + out.error;
  }
});

function updateEngineBadge() {
  const isV2 = window.FDIP.kernel.getEngine() === "v2";
  const baseTitle = document.title.replace(/( \[KERNEL v2\])+$/, "");
  const solveSel = document.getElementById("solveModeSelect");
  if (solveSel) { solveSel.disabled = !isV2; if (!isV2) solveSel.value = "manual"; }
  const unitSel = document.getElementById("unitShapeSelect"); if (unitSel) { unitSel.disabled = !isV2; if (!isV2) unitSel.value = "circle"; }
  document.title = isV2 ? baseTitle + " [KERNEL v2]" : baseTitle;
  const h1 = document.querySelector("#sidebar h1");
  if (h1) {
    let badge = document.getElementById("kernelEngineBadge");
    if (isV2 && !badge) {
      badge = document.createElement("span");
      badge.id = "kernelEngineBadge";
      badge.textContent = "KERNEL v2";
      badge.style.cssText = "margin-left:6px;padding:1px 5px;font-size:10px;border-radius:4px;background:var(--chosen);color:var(--ink);vertical-align:middle;";
      h1.appendChild(badge);
    } else if (!isV2 && badge) {
      badge.remove();
    }
    let back = document.getElementById("mainEngineLink"); if (back) back.remove();
    if (!isV2) {                              // the backup engine is asked for in the address; here is the way back from it
      back = document.createElement("a"); back.id = "mainEngineLink"; back.textContent = "Old engine 0.3.1: back to the current one"; const to = new URL(location.href); to.searchParams.delete("engine"); back.href = to.pathname + to.search;
      back.style.cssText = "display:block;margin:4px 0;padding:4px 8px;font-size:12px;font-weight:600;border-radius:6px;background:var(--warn-ground);color:var(--warn-ink);"; h1.after(back);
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
{ const u = unitPref(); if (u && u !== "none") setUnit(u); }      // the unit you used last time
loadHistory();
setStore.get("set").then(s => { if (s && s.v === 1 && !sweepSet) { sweepSet = s; sweepSet.at = null; showSet(); } });      // a set from an earlier visit, ready to resume
</script>
</body>
</html>
"""

# The engine lives in core/fdip_kernel.js and is inlined here, so the page is the same as when it was written
# in place. bundle_fdip.py replaces the next line with the file's text, keeping standalone builds single files.
KERNEL_JS = read_kernel_js(KERNEL_PATH)  # __FDIP_KERNEL_SOURCE__


def read_page_file(name, required=True):
    """A file that belongs in a page. bundle_fdip.py writes the text of each one into a standalone build."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), *name.split("/")), "r", encoding="utf-8") as f:
            return f.read()
    except OSError:
        if required:
            raise
        return ""


def page_code(text, marker):
    """The part of a shared file that belongs in a page, after its header. The first line says which file it is, for whoever reads the page."""
    return "// file: core/fdip_%s.js\n" % marker.lower() + text.split("// ==== %s BEGIN ====" % marker, 1)[1]


DRAW_JS = page_code(read_page_file("core/fdip_draw.js"), "DRAW")      # draws a layout, for every face
LIMITS_JS = (page_code(read_page_file("core/fdip_limits.js"), "LIMITS")              # yardsticks, with the published table they use
             + "\nconst LIMITS = PLAYCED_LIMITS(window.FDIP.kernel, " + read_page_file("data/circles_in_circle.json").replace("</", "<\\/") + ");\n")
AUDIT_JS = page_code(read_page_file("core/fdip_audit.js"), "AUDIT")      # other ways to look at a result than the engine's own
API_JS = page_code(read_page_file("core/fdip_api.js"), "API")      # what a plugin can count on
CARD_JS = page_code(read_page_file("core/fdip_card.js"), "CARD")      # one card shape, gate and shared list
BOARD_JS = page_code(read_page_file("core/fdip_board.js"), "BOARD")      # the drawing board without a screen
CUT_JS = page_code(read_page_file("core/fdip_cut.js"), "CUT")      # measures a layout and writes cut files
THINGS_JS = page_code(read_page_file("core/fdip_things.js"), "THINGS")      # units, containers and questions carried between screens
MENU_JS = page_code(read_page_file("core/fdip_menu.js"), "MENU")      # the menu of a right-click
FACE_CSS = read_page_file("faces/face.css")                                                # the look of every screen
LOOK_CSS = FACE_CSS[FACE_CSS.index("/* --- names --- */"):FACE_CSS.index("/* --- end of names --- */")]      # its colors alone, for the main screen
FITS_PARTS = (read_page_file("plugins/run_summary.js", False), read_page_file("plugins/yardsticks.js", False), read_page_file("plugins/audit.js", False))      # the same parts as on the main screen
SHAPES_JS = page_code(read_page_file("core/fdip_shapes.js"), "SHAPES") + "\nPLAYCED_SHAPES(window.FDIP.kernel).register();\n"      # units that are not circles
SPACE_JS = page_code(read_page_file("core/fdip_space.js"), "SPACE")      # balls in three dimensions
BOX_JS = page_code(read_page_file("core/fdip_box.js"), "BOX")      # different things in one box
PROJECTS_JS = page_code(read_page_file("core/fdip_projects.js"), "PROJECTS").replace('"@@PROJECTS@@"', read_page_file("data/projects.json").strip().replace("</", "<\\/"))      # what a question can start from
BLOCKS_JS = page_code(read_page_file("core/fdip_blocks.js"), "BLOCKS")      # formulas as blocks, for the studio
CALC_JS = page_code(read_page_file("core/fdip_calc.js"), "CALC")      # the calculator without a screen
COINS_JS = page_code(read_page_file("core/fdip_coins.js"), "COINS")      # the game "Make room" without a screen
FIGURES_JS = page_code(read_page_file("core/fdip_figures.js"), "FIGURES")      # figures that move, for the textbook
BENCH_JS = page_code(read_page_file("core/fdip_bench.js"), "BENCH")      # which tools the drawing window has, and their order
WHEEL_JS = page_code(read_page_file("core/fdip_wheel.js"), "WHEEL")      # wheels of cylinders that work through cards
STEPS_JS = page_code(read_page_file("core/fdip_steps.js"), "STEPS")      # a calculation as steps: in words, plain, as machine code
SOLID_JS = page_code(read_page_file("core/fdip_solid.js"), "SOLID")      # bodies in three dimensions
AIR_JS = page_code(read_page_file("core/fdip_air.js"), "AIR")      # wind around a body, and things that fall on it
LANES_JS = page_code(read_page_file("core/fdip_lanes.js"), "LANES")      # machine code and the graphics chip, for the cards that gain by it
SCENE_JS = page_code(read_page_file("core/fdip_scene.js"), "SCENE")      # the cards that make up a scene around a body
SUMS_JS = page_code(read_page_file("core/fdip_sums.js"), "SUMS")      # cards of your own for the engine
GAUGE_JS = page_code(read_page_file("core/fdip_gauge.js"), "GAUGE")      # what a page shows of the engine, and what hardware may help it
STAGE_JS = page_code(read_page_file("core/fdip_stage.js"), "STAGE")      # draws three dimensions
TABLE_JS = page_code(read_page_file("core/fdip_table.js"), "TABLE")      # rows and columns that calculate
WORK_JS = page_code(read_page_file("core/fdip_work.js"), "WORK")      # a work: parts, strings, and four ways to look at them
DESK_JS = page_code(read_page_file("core/fdip_desk.js"), "DESK").replace('"@@WORKS@@"', read_page_file("data/works.json").strip().replace("</", "<\\/"))      # what a person does with it
RINGS_JS = page_code(read_page_file("core/fdip_rings.js"), "RINGS")      # where the circles of the home screen stand
PICTURE_JS = page_code(read_page_file("core/fdip_picture.js"), "PICTURE")      # cut, turn and light a picture
FLOATS_JS = page_code(read_page_file("core/fdip_floats.js"), "FLOATS")      # cards that float on the home screen
HOUSE_JS = page_code(read_page_file("core/fdip_house.js"), "HOUSE")      # the page where the home screen is set
HANDY_JS = page_code(read_page_file("core/fdip_handy.js"), "HANDY")      # notes, projects and your own tools, in the basket
BAR_JS = page_code(read_page_file("core/fdip_bar.js"), "BAR")      # the bar at the bottom of the home screen
SHEET_JS = page_code(read_page_file("core/fdip_sheet.js"), "SHEET")      # formulas and rules, for the formula sheet
IDEAS_JS = page_code(read_page_file("core/fdip_ideas.js"), "IDEAS")      # pure math for the Ideas side of the Playground
ART_JS = page_code(read_page_file("core/fdip_art.js"), "ART")      # pure layered artwork, palette audit, and slides
# A page writes one of these names where it wants the part. It works for the pages below and for your own in faces/own alike.
PAGE_PARTS = {"FACE_CSS": FACE_CSS, "LOOK": LOOK_CSS, "KERNEL": KERNEL_JS, "SHAPES": SHAPES_JS, "DRAW": DRAW_JS, "CUT": CUT_JS, "BOARD": BOARD_JS, "API": API_JS, "CARD": CARD_JS, "AUDIT": AUDIT_JS, "BENCH": BENCH_JS, "THINGS": THINGS_JS, "MENU": MENU_JS, "LIMITS": LIMITS_JS, "SPACE": SPACE_JS, "BOX": BOX_JS, "SHEET": SHEET_JS, "IDEAS": IDEAS_JS, "ART": ART_JS, "BAR": BAR_JS, "BLOCKS": BLOCKS_JS, "CALC": CALC_JS, "COINS": COINS_JS, "FIGURES": FIGURES_JS, "PROJECTS": PROJECTS_JS, "WHEEL": WHEEL_JS, "STEPS": STEPS_JS, "SOLID": SOLID_JS, "AIR": AIR_JS, "LANES": LANES_JS, "SCENE": SCENE_JS, "SUMS": SUMS_JS, "GAUGE": GAUGE_JS, "STAGE": STAGE_JS, "HANDY": HANDY_JS, "RINGS": RINGS_JS, "HOUSE": HOUSE_JS, "PICTURE": PICTURE_JS, "FLOATS": FLOATS_JS, "TABLE": TABLE_JS, "WORK": WORK_JS, "DESK": DESK_JS,
              "PARTS": "\n".join("<script>\n// file: plugins/" + re.search(r"name: ['\"](\w+)", p).group(1) + ".js\n" + re.sub("</(?=script)", r"<\\/", p, flags=re.I) + "\n</script>" for p in FITS_PARTS)}


def with_parts(page):
    return re.sub(r"/\*__FDIP_([A-Z_]+?)__\*/", lambda m: PAGE_PARTS.get(m.group(1), m.group(0)), page)


HTML_APP = with_parts(HTML_APP)
HOME_HTML = with_parts(read_page_file("faces/home.html")).replace('"@@HOME@@"', read_page_file("faces/home.json").replace("</", "<\\/"))
CITATIONS_HTML = with_parts(read_page_file("faces/citations.html")).replace('"@@CITATIONS@@"', read_page_file("data/citations.json").replace("</", "<\\/"))
# The drawing tools are plugins. A single-file build has no folder for them, so it carries these two for the page "Shapes".
ALONE = not os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "core", "fdip_board.js"))
DRAWING = {"drawing_board": read_page_file("plugins/drawing_board.js", False), "studio_tools": read_page_file("plugins/studio_tools.js", False)} if ALONE else {}
FACES = {"/home": (HOME_HTML, " Home"), "/citations": (CITATIONS_HTML, " Citations"), "/calculator": (with_parts(read_page_file("faces/calculator.html")), " Calculator"), "/sheet": (with_parts(read_page_file("faces/sheet.html")), " Formula sheet"), "/fits": (with_parts(read_page_file("faces/fits.html")), " How many fit"), "/space": (with_parts(read_page_file("faces/space.html")), " Space"),
         "/box": (with_parts(read_page_file("faces/box.html")), " Packing box"), "/blocks": (with_parts(read_page_file("faces/blocks.html")), " Blocks"), "/shapes": (with_parts(read_page_file("faces/shapes.html")).replace('"@@DRAWING@@"', json.dumps(DRAWING).replace("</", "<\\/")), " Shapes"), "/projects": (with_parts(read_page_file("faces/projects.html")), " Projects"), "/bodies": (with_parts(read_page_file("faces/bodies.html")), " Bodies"), "/engine": (with_parts(read_page_file("faces/engine.html")), " Engine"),
         "/playground": (with_parts(read_page_file("faces/playground.html")).replace('"@@GAMES@@"', read_page_file("data/games.json").strip().replace("</", "<\\/")), " Playground"),
         "/ideas": (with_parts(read_page_file("faces/ideas.html")).replace('"@@CIRCLES@@"', read_page_file("data/circles_in_circle.json").strip().replace("</", "<\\/")), " Ideas"),
         "/art": (with_parts(read_page_file("faces/art.html")), " Art Studio"),
         "/showcase": (with_parts(read_page_file("faces/showcase.html")), " Project Showcase"),
         "/reports": (with_parts(read_page_file("faces/reports.html")), " Report"),
         "/saved": (with_parts(read_page_file("faces/saved.html")), " Saved"),
         "/textbook": (with_parts(read_page_file("faces/textbook.html")).replace('"@@TEXTBOOK@@"', read_page_file("data/textbook.json").strip().replace("</", "<\\/")), " Textbook")}

# Pages of your own: every faces/own/NAME.html is a tool behind the "+" of the home screen, at /own/NAME. Its <title> is its name and its
# <meta name="description"> says what it is for. A NAME.js there runs in the home screen itself, to add a part to its bar. Like plugins they
# run with everything this server allows, and safe mode leaves them out.
OWN_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "faces", "own")
OWN_NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")


def own_page(name, kind=".html"):
    """The text of one file of your own, or None."""
    try:
        if SAFE_MODE or not OWN_NAME.fullmatch(name):
            return None
        with open(os.path.join(OWN_DIR, name + kind), "r", encoding="utf-8") as f:
            return f.read(MAX_BODY_BYTES)
    except (OSError, ValueError):
        return None


def own_pages():
    """What the home screen has to know of them."""
    found = []
    for fname in sorted(os.listdir(OWN_DIR)) if os.path.isdir(OWN_DIR) else ():
        text = own_page(fname[:-5]) if fname.endswith(".html") else None
        if text is not None:
            title, says = re.search(r"<title>([^<]*)</title>", text, re.I), re.search(r'<meta\s+name="description"\s+content="([^"]*)"', text, re.I)
            words = lambda m: " ".join(html.unescape(m.group(1).replace("@@PRODUCT_NAME@@", PRODUCT_NAME)).split())[:80] if m else ""
            found.append({"id": "own-" + fname[:-5], "name": words(title) or fname[:-5], "says": words(says) or "A page of your own", "path": "/own/" + fname[:-5]})
    return found



# --- About dialog (license notice, source link, credits) --------------------------------------
# Shown from a small link in every FDIP web page. Deployers who run a modified version for others
# should point FDIP_SOURCE_URL at the repository that contains *their* modified source.
SOURCE_URL = os.environ.get("FDIP_SOURCE_URL", "https://github.com/Zeflrur/PlayCED")

PALETTE_JS = page_code(read_page_file("core/fdip_palette.js"), "PALETTE")      # "Your own colors"
REPORT_JS = page_code(read_page_file("core/fdip_report.js"), "REPORT")      # "Report a problem"
SAVED_JS = page_code(read_page_file("core/fdip_saved.js"), "SAVED")      # one way to save for every tool
HELP_JS = page_code(read_page_file("core/fdip_help.js"), "HELP")      # "What is this?", from the words of the Textbook
BOOK = json.loads(read_page_file("data/textbook.json"))
WORDS = json.dumps({"words": BOOK["words"], "chapters": {c["id"]: c["name"] for c in BOOK["chapters"]}}, ensure_ascii=False).replace("</", "<\\/")
ABOUT_JS = page_code(read_page_file("core/fdip_about.js"), "ABOUT")
WEAR_JS = page_code(read_page_file("core/fdip_look.js"), "LOOK")      # which look the page wears; it runs before anything is drawn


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


NEWS_JS = page_code(read_page_file("core/fdip_news.js"), "NEWS")      # what is new, for the home screen and the main screen
NEWS = json.loads(read_page_file("data/news.json"))
NEWS_PICTURES = {e["picture"] for e in NEWS["entries"] if e.get("picture")}


def inject_about(page, app_name, news=False, file="fdip_host.py"):
    page = page.replace("@@PRODUCT_FULL@@", PRODUCT_FULL).replace("@@PRODUCT_NAME@@", PRODUCT_NAME)
    cfg = json.dumps({"app": app_name, "product": PRODUCT_FULL, "version": VERSION, "source": SOURCE_URL, "citations": "/citations", "file": file}).replace("</", "<\\/")
    manifest_obj = _load_optional_json("MANIFEST.json")
    branding_obj = _load_optional_json("branding.json")
    extra_globals = ""
    if manifest_obj is not None:
        extra_globals += "window.FDIP_MANIFEST = " + json.dumps(manifest_obj).replace("</", "<\\/") + ";"
    if branding_obj is not None:
        extra_globals += "window.FDIP_BRANDING = " + json.dumps(branding_obj).replace("</", "<\\/") + ";"
    block = "<script>window.FDIP_ABOUT = " + cfg + ";" + extra_globals + "</script>\n<script>" + PALETTE_JS + "</script>\n<script>" + REPORT_JS + "</script>\n<script>" + ABOUT_JS + "</script>\n<script>window.FDIP_WORDS = " + WORDS + ";</script>\n<script>" + HELP_JS + "</script>\n"
    if news:
        block = "<script>window.FDIP_ABOUT = " + cfg + "; window.FDIP_NEWS = " + json.dumps(NEWS).replace("</", "<\\/") + ";</script>\n<script>" + NEWS_JS + "</script>\n" + block
    page = page.replace("</head>", "<script>" + WEAR_JS + "</script>\n<script>" + SAVED_JS + "</script>\n</head>", 1)
    return page.replace("</body>", block + "</body>", 1)


# What a page of this server may talk to: this server, and nothing else. The browser enforces it. It is a seatbelt, not a wall: code that
# runs in the page can still send the whole tab somewhere else, which everyone can see. Isolated plugins come with Tier K4.
PAGE_RULES = "; ".join(("default-src 'self'", "script-src 'self' 'unsafe-inline' 'unsafe-eval' blob:", "style-src 'self' 'unsafe-inline'", "img-src 'self' data: blob:", "media-src 'self' data: blob:",
                        "connect-src 'self' data: blob:", "font-src 'self' data:", "worker-src 'self' blob:", "frame-src 'self'", "object-src 'none'", "base-uri 'none'", "form-action 'none'", "frame-ancestors 'self'"))


# The home screen may also show the Control Center that started this server, and the sandbox, which lives under the name localhost: another
# address than this one, so the browser keeps the two apart.
HOME_RULES = PAGE_RULES.replace("frame-src 'self'", "frame-src 'self' " + CONTROL_URL + " http://localhost:*") if CONTROL_URL else PAGE_RULES


# The parts that belong to PlayCED, with the SHA-256 of each (written by tools/make_repo_map.py).
SHIPPED_PLUGINS = json.loads(read_page_file("data/shipped_plugins.json", False) or "{}")


def plugin_hash(code):
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def may_write_plugin(name, code, folder):
    """Whether a page may save this plugin. A built-in part can only be written back as it was shipped: whoever changes one does it with
    an editor, or starts the server with FDIP_DEV=1."""
    if os.environ.get("FDIP_DEV") == "1" or os.path.abspath(folder) != os.path.abspath(PLUGIN_DIR_HOME):
        return True
    want = {k.lower(): v for k, v in SHIPPED_PLUGINS.items()}.get(name.lower())      # some file systems see no difference between A and a
    return want is None or plugin_hash(code) == want


class LocalServer(socketserver.ThreadingTCPServer):
    """A connection that says nothing (browsers open them ahead of time) must not hold up the others."""
    daemon_threads = True
    allow_reuse_address = os.name != "nt"      # after a restart the old address is free again at once. Windows means something else by it


class ModularHandler(http.server.BaseHTTPRequestHandler):
    timeout = 30                          # seconds without a word before a connection is closed
    changing = threading.Lock()           # requests that change something go one at a time

    def _send_bytes(self, status, body, ctype, name=None):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if name:                          # a file somebody saved: never shown as a page of ours, whatever is in it
            self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(name))
        self.send_header("X-Frame-Options", "SAMEORIGIN")      # no other site may show this one inside itself; the home screen of this very server does
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", HOME_RULES if urlparse(self.path).path == "/home" else PAGE_RULES)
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
                            known = SHIPPED_PLUGINS.get(fname[:-3])
                            plugins.append({"name": fname[:-3], "code": code, "shipped": known is not None,
                                            "changed": known is not None and os.environ.get("FDIP_DEV") != "1" and plugin_hash(code) != known})
            return self._send_json(plugins)

        if path == "/api/disabled":
            return self._send_json({"disabled": read_disabled()})

        if path == "/api/computer":
            return self._send_json(COMPUTER.now(SAVED.base))

        if path == "/api/saved":
            return self._send_json(SAVED.list())

        if path in ("/api/saved/file", "/api/saved/zip"):
            ask = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
            try:
                if path.endswith("zip"):
                    return self._send_bytes(200, SAVED.zip(ask.get("folder", "")), "application/zip", (ask.get("folder") or "PlayCED saved").split("/")[-1] + ".zip")
                return self._send_bytes(200, SAVED.read(ask.get("name", "")), "application/octet-stream", ask.get("name", "").split("/")[-1])
            except (SavedError, OSError) as exc:
                return self._send_json({"ok": False, "error": str(exc)}, 404)

        if path == "/api/house":
            return self._send_json({"app": PRODUCT_NAME, "version": VERSION, "base": os.path.dirname(os.path.abspath(__file__)), "control": CONTROL_URL})

        if path.startswith("/api/"):
            return self._send_json({"ok": False, "error": "Unknown endpoint"}, 404)

        if path in ("/", "/index.html"):
            page = HTML_APP
            if SAFE_MODE:
                banner = ("<script>window.FDIP_SAFE_MODE=true;document.addEventListener('DOMContentLoaded',function(){"
                          "var b=document.createElement('div');b.textContent='SAFE MODE - plugins disabled';"
                          "b.style.cssText='position:fixed;top:0;left:50%;transform:translateX(-50%);z-index:99999;"
                          "background:var(--warn-ground);color:var(--warn-ink);padding:2px 12px;font:700 11px system-ui;border-radius:0 0 6px 6px;';"
                          "document.body.appendChild(b);});</script>")
                page = page.replace("</head>", banner + "</head>", 1)
            page = inject_about(page, PRODUCT_NAME + " Modular Host", news=True)
            return self._send_bytes(200, page.encode("utf-8"), "text/html; charset=utf-8")

        if path in FACES:
            page, name = FACES[path]
            if path == "/home" and CONTROL_URL and (OTHER_BUILD or SAFE_MODE):      # a strip over everything, so the way back is never far
                words = "This is another build: %s, version %s." % (OTHER_BUILD, VERSION) if OTHER_BUILD else "Safe mode: no plugin runs."
                page = page.replace("<body>", '<body class="strip"><div id="strip" role="status"><span>%s</span><a href="%s/go/current">%s</a></div>' % (html.escape(words), CONTROL_URL, "Back to the current version" if OTHER_BUILD else "Leave safe mode"), 1)
            if path == "/home":
                mine = [(f[:-3], own_page(f[:-3], ".js")) for f in sorted(os.listdir(OWN_DIR)) if f.endswith(".js")] if os.path.isdir(OWN_DIR) else []      # they stand in the page as text, so "Report a problem" reads them like every other part
                page = page.replace("</body>", "".join("<script>\n// file: faces/own/%s.js\n%s\n</script>\n" % (n, re.sub("</(?=script)", r"<\\/", t, flags=re.I)) for n, t in mine if t is not None) + "</body>", 1)
                page = page.replace('"@@OWN@@"', json.dumps(own_pages()).replace("<", "\\u003c"), 1).replace("@@SAFE_MODE@@", "yes" if SAFE_MODE else "", 1)
            return self._send_bytes(200, inject_about(page, PRODUCT_NAME + name, news=path == "/home", file="faces%s.html" % path).encode("utf-8"), "text/html; charset=utf-8")

        page = own_page(path[5:]) if path.startswith("/own/") else None
        if page is not None:
            return self._send_bytes(200, inject_about(with_parts(page), PRODUCT_NAME + " " + path[5:], file="faces%s.html" % path).encode("utf-8"), "text/html; charset=utf-8")

        if path.startswith("/news/") and path.endswith(".webp") and path[6:-5] in NEWS_PICTURES:      # the pictures of "What's new" and nothing else
            picture = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "images", path[6:])
            if os.path.isfile(picture):
                with open(picture, "rb") as f:
                    return self._send_bytes(200, f.read(), "image/webp")

        self._send_json({"ok": False, "error": "Not found"}, 404)

    def do_POST(self):
        with self.changing:
            self._post()

    def _post(self):
        if not request_is_local(self.headers):
            return self._send_json({"ok": False, "error": "Forbidden"}, 403)
        path = urlparse(self.path).path
        if path == "/api/disabled":
            try:
                data = self._read_json()
                return self._send_json({"ok": True, "disabled": write_disabled(data.get("disabled"))})
            except Exception as exc:
                return self._send_json({"ok": False, "error": str(exc)}, 400)
        if path in ("/api/saved/put", "/api/saved/do"):
            return self._saved(path)
        if path != "/api/install_plugin":
            return self._send_json({"ok": False, "error": "Unknown endpoint"}, 404)
        try:
            data = self._read_json()
            safe_name = safe_plugin_name(data.get("name"))
            code = data.get("code", "")
            if not isinstance(code, str):
                raise ValueError("'code' must be a string")
            if not may_write_plugin(safe_name, code, PLUGIN_DIR):
                return self._send_json({"ok": False, "error": f"{safe_name} is a built-in part and stays as it is. You can switch it off, or give yours a name of its own."}, 403)
            os.makedirs(PLUGIN_DIR, exist_ok=True)
            target = os.path.join(PLUGIN_DIR, f"{safe_name}.js")
            with open(target + ".part", "w", encoding="utf-8", newline="\n") as f:
                f.write(code)
            os.replace(target + ".part", target)          # nobody ever reads half a plugin
            self._send_json({"ok": True, "saved": f"{safe_name}.js"})
        except Exception as exc:
            self._send_json({"ok": False, "error": str(exc)}, 400)


    def _saved(self, path):
        """put: the bytes of a file, its name in the address. do: { act: move, drop, back, empty or log, ... }."""
        try:
            if path.endswith("put"):
                if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/octet-stream":      # a page of another site would have to ask first
                    raise ValueError("Content-Type must be application/octet-stream")
                length = int(self.headers.get("Content-Length") or -1)
                if not 0 <= length <= SAVED.LARGE:
                    raise SavedError("This file is larger than %d MB." % (SAVED.LARGE >> 20))
                ask = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
                return self._send_json({"ok": True, "name": SAVED.write(ask.get("name", ""), self.rfile.read(length), again=ask.get("again") == "1")})
            data = self._read_json()
            act, name = data.get("act"), data.get("name", "")
            if act == "move":
                return self._send_json({"ok": True, "name": SAVED.move(name, data.get("to", ""))})
            if act == "drop":
                return self._send_json({"ok": True, "token": SAVED.drop(name)})
            if act == "back":
                return self._send_json({"ok": True, "name": SAVED.back(data.get("token"))})
            if act == "empty":
                SAVED.empty_bin()
                return self._send_json({"ok": True})
            if act == "log":
                SAVED.log(name, json.dumps(data.get("line"), ensure_ascii=False))
                return self._send_json({"ok": True})
            raise ValueError("Unknown act")
        except (ValueError, OSError) as exc:
            self._send_json({"ok": False, "error": str(exc)}, 400)


def main():
    os.makedirs(PLUGIN_DIR, exist_ok=True)
    port, explicit = 8765, False
    if len(sys.argv) > 1 and sys.argv[1].isdigit():
        port, explicit = int(sys.argv[1]), True

    try:
        httpd = LocalServer(("127.0.0.1", port), ModularHandler)
    except OSError:
        if explicit:
            raise
        # Default port is busy (e.g. another host is already running): use any free port.
        httpd = LocalServer(("127.0.0.1", 0), ModularHandler)

    with httpd:
        port = httpd.server_address[1]
        url = f"http://127.0.0.1:{port}"
        print(f"{PRODUCT_NAME} Modular Host v{VERSION} running at {url}")
        print(f"Plugin directory: {PLUGIN_DIR}")
        if SAFE_MODE:
            print("SAFE MODE: plugins are disabled.")
        if not os.environ.get("FDIP_NO_BROWSER"):
            threading.Timer(0.6, lambda: webbrowser.open(url + ("/" if SAFE_MODE else "/home"))).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print(f"\nShutting down {PRODUCT_NAME} Modular Host.")


if __name__ == "__main__":
    main()
