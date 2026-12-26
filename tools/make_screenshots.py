#!/usr/bin/env python3
# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Regenerates the README images in docs/images/ from the real running apps.

This is a DEVELOPER tool, not part of FDIP itself (FDIP stays zero-dependency). It needs:

    pip install playwright pillow
    python3 -m playwright install chromium

Usage:   python3 tools/make_screenshots.py                          (writes docs/images/*.png and replay.webp)
         python3 tools/make_screenshots.py ask-missing.png ...      (writes only the pictures named)

The sweeps are deterministic, so running it twice produces the same pictures. Re-run it
(and commit the images) whenever the interface changes noticeably.
"""
import io
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "images")
VIEWPORT = {"width": 1280, "height": 800}
ONLY = set(sys.argv[1:])


def need(module, hint):
    try:
        return __import__(module, fromlist=["*"])
    except ImportError:
        sys.exit(f"Missing '{module}'. {hint}")


def start_server(script, *args):
    env = dict(os.environ, FDIP_NO_BROWSER="1", FDIP_CONTROL_URL="http://127.0.0.1:9")      # as if the launcher had started it, so the doors to the workshop show
    proc = subprocess.Popen([sys.executable, "-u", os.path.join(ROOT, script), *args], cwd=ROOT, env=env,
                            stdout=subprocess.PIPE, text=True)
    deadline = time.time() + 15
    while time.time() < deadline:
        line = proc.stdout.readline()
        m = re.search(r"http://127\.0\.0\.1:\d+", line or "")
        if m:
            return proc, m.group(0)
    proc.kill()
    sys.exit(f"{script} did not start")


def stop(proc):
    proc.terminate()
    proc.wait(timeout=5)
    proc.stdout.close()


def save_png(Image, png_bytes, name):
    """Quantise to a small palette: the dark UI compresses very well and the repo stays light."""
    if ONLY and name not in ONLY:
        return
    im = Image.open(io.BytesIO(png_bytes)).convert("RGB")
    im = im.quantize(colors=160, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    path = os.path.join(OUT, name)
    im.save(path, optimize=True)
    print(f"  {name}: {os.path.getsize(path) // 1024} KB")


def save_run(pg):
    pg.click("#saveRunBtn")
    with pg.expect_download() as got:
        pg.click("#saveRunGo")
    with open(got.value.path(), "rb") as f:
        return {"name": got.value.suggested_filename, "mimeType": "application/octet-stream", "buffer": f.read()}


def open_run(pg, saved):
    pg.set_input_files("#openRunFile", saved)
    pg.wait_for_function("() => !fileCheck && runRecord && runRecord.opened")
    pg.wait_for_timeout(300)


def run_sweep(pg, shape="circle", units=40, viewports=2, size="16"):
    pg.select_option("#shapeSelect", shape)
    pg.fill("#viewportCountNum", str(viewports))
    if pg.is_visible("#targetNNum"):                    # Fill asks for no number
        pg.fill("#targetNNum", str(units))
    pg.fill("#innerRNum", size)
    pg.click("#toggleRunBtn")
    for _ in range(120):
        pg.wait_for_timeout(500)
        done = pg.evaluate("""() => { const w = FDIP.getLeader && FDIP.getLeader();
          return !!(w && w.units && w.units.length) && document.getElementById('toggleRunBtn').textContent.includes('Start'); }""")
        if done:
            pg.wait_for_timeout(400)
            return
    sys.exit("sweep did not finish")


def scrap_of_leather(Image):
    """A made-up photo: a brown shape with a wavy edge on a light table."""
    import math
    from PIL import ImageDraw, ImageFilter
    im = Image.new("RGB", (900, 600), (236, 232, 222))
    edge = [(i * math.tau / 200, 230 + 60 * math.sin(3 * i * math.tau / 200)) for i in range(200)]
    ImageDraw.Draw(im).polygon([(450 + 1.4 * r * math.cos(a), 290 + 0.88 * r * math.sin(a)) for a, r in edge], fill=(150, 96, 52))
    out = io.BytesIO()
    im.filter(ImageFilter.GaussianBlur(1.2)).save(out, "PNG")
    return out.getvalue()


def feature_and_issue_shots(browser, Image, host_url):
    """Pictures used by FEATURES.md and KNOWN_ISSUES.md. Each starts from a fresh page."""
    def fresh(query=""):
        pg = browser.new_page(viewport=VIEWPORT)
        pg.goto(host_url + "/" + query)
        pg.wait_for_timeout(1500)
        return pg

    def shot(pg, name):
        pg.wait_for_timeout(500)
        save_png(Image, pg.screenshot(), name)
        pg.close()

    pg = fresh()
    pg.select_option("#solveModeSelect", "fit")
    run_sweep(pg, "circle", 5, 1)
    shot(pg, "fit-five.png")

    pg = fresh()
    pg.select_option("#unitSelect", "mm")
    pg.fill("#innerRNum", "12.5")
    pg.click(".border-maker")
    pg.click("#boardTool-shapes")
    pg.click("#boardStart-l")
    for box, size in (("#boardWide", "300"), ("#boardHigh", "200"), ("#boardRound", "15")):
        pg.fill(box, size)
        pg.press(box, "Tab")
    pg.click("#boardRoundGo")
    pg.click("#boardFit")
    shot(pg, "drawing-board.png")

    pg = fresh()
    pg.evaluate("FDIP.setSettings({ length: 'mm', shape: 'rectangle', width: 300, height: 200, r0: 10 })")
    pg.click("#zonesBtn")
    pg.wait_for_timeout(300)
    box = pg.locator("#boardCanvas").bounding_box()
    middle = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    pg.click("#boardTool-brush")
    pg.fill("#boardBrushSize", "30")
    pg.press("#boardBrushSize", "Tab")
    for way in (((-170, -90), (-120, -40), (-60, -60), (-10, 10)), ((60, 90), (110, 50), (170, 80))):
        pg.mouse.move(middle[0] + way[0][0], middle[1] + way[0][1])
        pg.mouse.down()
        for x, y in way[1:]:
            pg.mouse.move(middle[0] + x, middle[1] + y, steps=8)
        if way[0][0] < 0:
            pg.mouse.up()
            pg.wait_for_timeout(300)
    if not ONLY or "studio-brush.png" in ONLY:
        save_png(Image, pg.screenshot(), "studio-brush.png")
    pg.mouse.up()
    pg.click("#boardArrange")
    if not ONLY or "studio-arrange.png" in ONLY:
        pg.wait_for_timeout(300)
        save_png(Image, pg.locator("#boardWindow").screenshot(), "studio-arrange.png")
    pg.close()

    pg = fresh()
    pg.select_option("#unitSelect", "mm")
    pg.fill("#innerRNum", "12.5")
    pg.click(".border-maker")
    pg.click("#boardTool-shapes")
    pg.click("#boardStart-l")
    for box, size in (("#boardWide", "300"), ("#boardHigh", "200")):
        pg.fill(box, size)
        pg.press(box, "Tab")
    pg.click("#boardKind-zones")
    box = pg.locator("#boardCanvas").bounding_box()
    middle = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    pg.mouse.move(middle[0] - 150, middle[1] + 90)
    pg.mouse.down()
    pg.mouse.move(middle[0] - 120, middle[1] + 90, steps=4)
    pg.mouse.up()
    pg.click("#boardKind-border")
    pg.click("#boardTool-whole")
    pg.fill("#boardTurnBy", "20")
    pg.click("#boardTurnGo")
    pg.eval_on_selector("#boardWindow", "e => { e.parentElement.scrollTop = 0; }")
    shot(pg, "drawing-turn.png")

    pg = fresh()
    pg.click(".border-maker")
    pg.click("#boardTool-shapes")
    pg.click("#boardStart-l")
    pg.wait_for_timeout(300)
    pg.click("#boardCanvas", button="right", position={"x": 260, "y": 330})
    pg.keyboard.press("ArrowDown")
    shot(pg, "right-click.png")

    pg = fresh()
    pg.click(".border-maker")
    pg.click("#boardTool-picture")
    pg.set_input_files("#boardFile", {"name": "scrap.png", "mimeType": "image/png", "buffer": scrap_of_leather(Image)})
    pg.wait_for_timeout(500)
    box = pg.locator("#boardCanvas").bounding_box()
    pg.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    shot(pg, "drawing-picture.png")

    pg = fresh()
    if not ONLY or "keep-free.png" in ONLY:
        pg.evaluate("""() => { document.getElementById('unitSelect').value = 'mm'; document.getElementById('unitSelect').dispatchEvent(new Event('change', { bubbles: true }));
          FDIP.setSettings({ shape: 'rectangle', width: 300, height: 200, r0: 12.5, mode: 'rows', solveMode: 'fill', attempts: 6, zones: [[-130, -80], [130, -80], [130, 80], [-130, 80]].map(at => ({ at, r: 5 })).concat([{ corners: [[-40, 20], [5, 35], [30, 5], [10, -25], [-20, -15]] }]) });
          document.getElementById('toggleRunBtn').click(); }""")
        pg.wait_for_function("() => history_.length && history_[0].packed", timeout=120000)
        pg.evaluate("() => document.getElementById('completionPrompt').classList.remove('show')")
    shot(pg, "keep-free.png")

    pg = fresh()
    if not ONLY or "unit-shapes.png" in ONLY:
        pg.evaluate("""() => { document.getElementById('unitSelect').value = 'mm'; document.getElementById('unitSelect').dispatchEvent(new Event('change', { bubbles: true }));
          FDIP.setSettings({ unit: 'pentagon', r0: 24, R: 150, mode: 'rows', solveMode: 'fill', attempts: 6, stepDown: false });
          document.getElementById('unitShapeSelect').scrollIntoView({ block: 'center' }); document.getElementById('toggleRunBtn').click(); }""")
        pg.wait_for_function("() => history_.length && history_[0].packed", timeout=120000)
        pg.evaluate("() => document.getElementById('completionPrompt').classList.remove('show')")
    shot(pg, "unit-shapes.png")

    pg = fresh()
    if not ONLY or "examples.png" in ONLY:
        pg.click("#examplesBtn")
        pg.wait_for_selector("#example-cables")
        pg.wait_for_timeout(5000)
    shot(pg, "examples.png")

    pg = fresh()
    if not ONLY or "drawing-unit.png" in ONLY:
        pg.evaluate("() => { document.getElementById('unitSelect').value = 'mm'; document.getElementById('unitSelect').dispatchEvent(new Event('change', { bubbles: true })); }")
        pg.select_option("#unitShapeSelect", "custom")
        pg.click("#unitDrawBtn")
        pg.wait_for_selector("#boardCanvas")
        pg.click("#boardTool-shapes")
        pg.click("#boardStart-l")
        for box, size in (("#boardWide", "50"), ("#boardHigh", "36"), ("#boardRound", "4")):
            pg.fill(box, size)
            pg.press(box, "Tab")
        pg.click("#boardRoundGo")
        pg.wait_for_timeout(1500)
    shot(pg, "drawing-unit.png")

    pg = fresh()
    pg.select_option("#solveModeSelect", "fit")
    run_sweep(pg, "circle", 5, 1)
    pg.click("#promptActions button:has-text('See the results')")
    pg.wait_for_timeout(900)
    pg.check("#showLimit")
    pg.eval_on_selector("#showLimit", "e => e.scrollIntoView({ block: 'end' })")
    shot(pg, "small-count.png")

    pg = fresh()
    run_sweep(pg, "circle", 40, 1)
    pg.click("#saveRunBtn")
    shot(pg, "save-export.png")

    pg = fresh()
    pg.fill("#innerRNum", "")
    pg.click("#toggleRunBtn")
    shot(pg, "ask-missing.png")

    pg = fresh()
    pg.select_option("#solveModeSelect", "fill")
    run_sweep(pg, "hexagon", 40, 1)
    shot(pg, "fill-mode.png")

    pg = fresh()
    pg.evaluate("""() => { for (const [id, v] of [["strictOverlap", false], ["overlapNum", -0.4]]) { const e = document.getElementById(id);
      if (e.type === "checkbox") e.checked = v; else { e.disabled = false; e.value = v; }
      e.dispatchEvent(new Event("input", { bubbles: true })); e.dispatchEvent(new Event("change", { bubbles: true })); } }""")
    run_sweep(pg, "circle", 40, 1)
    shot(pg, "spacing-gap.png")

    pg = fresh()
    pg.select_option("#unitSelect", "in")
    for box, value in (("#outerRNum", "6"), ("#marginNum", "0.25"), ("#maxAttemptsNum", "3")):
        pg.fill(box, value)
    run_sweep(pg, "circle", 12, 1, size="1")
    pg.evaluate("() => { document.getElementById('completionPrompt').classList.remove('show'); document.getElementById('unitSelect').scrollIntoView({ block: 'center' }); }")
    shot(pg, "real-sizes.png")

    pg = fresh()
    pg.select_option("#unitSelect", "mm")
    pg.select_option("#shapeSelect", "rectangle")
    for box, value in (("#widthNum", "300"), ("#heightNum", "200"), ("#marginNum", "4"), ("#maxAttemptsNum", "3")):
        pg.fill(box, value)
    pg.select_option("#solveModeSelect", "fill")
    run_sweep(pg, "rectangle", 20, 1, size="20")
    pg.evaluate("() => { document.getElementById('completionPrompt').classList.remove('show'); document.getElementById('unitSelect').scrollIntoView({ block: 'center' }); }")
    shot(pg, "sheet.png")

    pg = fresh()
    if not ONLY or "cut-file.png" in ONLY:
        pg.evaluate("() => { FDIP.setSettings({ length: 'mm', shape: 'rectangle', width: 300, height: 200, r0: 20, attempts: 3, solveMode: 'fill' }); document.getElementById('toggleRunBtn').click(); }")
        pg.wait_for_function("() => history_.length && history_[0].packed", timeout=120000)
        pg.evaluate("FDIP.openResults()")
        pg.click("#openCutFile")
        pg.fill("#cutKerf", "0.2")
        pg.wait_for_timeout(800)
    shot(pg, "cut-file.png")

    pg = fresh()
    if not ONLY or "rows.png" in ONLY:
        pg.evaluate("() => { FDIP.setSettings({ length: 'mm', shape: 'rectangle', width: 300, height: 200, r0: 12.5, attempts: 3, solveMode: 'fill', mode: 'rows' }); document.getElementById('toggleRunBtn').click(); }")
        pg.wait_for_function("() => history_.length && history_[0].packed", timeout=120000)
        pg.evaluate("() => { document.getElementById('completionPrompt').classList.remove('show'); document.getElementById('unitSelect').scrollIntoView({ block: 'center' }); }")
    shot(pg, "rows.png")

    pg = fresh()
    if not ONLY or "yardsticks.png" in ONLY:
        pg.evaluate("() => { FDIP.setSettings({ r0: 22, attempts: 3, solveMode: 'fill' }); document.getElementById('toggleRunBtn').click(); }")
        pg.wait_for_function("() => history_.length && history_[0].packed", timeout=120000)
        pg.evaluate("FDIP.openResults()")
        pg.wait_for_timeout(500)
    shot(pg, "yardsticks.png")

    pg = fresh()
    if not ONLY or "attempts-graph.png" in ONLY:
        pg.evaluate("() => { FDIP.setSettings({ r0: 13, attempts: 10, solveMode: 'fill' }); document.getElementById('toggleRunBtn').click(); }")
        pg.wait_for_function("() => !running && FDIP.kernel.getLastBlueprint()", timeout=120000)
        pg.evaluate("() => { FDIP.openResults('graph'); FDIP.showAttempt(3); }")
        pg.wait_for_timeout(300)
        box = pg.eval_on_selector('#attemptGraph [data-attempt="5"]', "e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")
        pg.mouse.move(*box)
    shot(pg, "attempts-graph.png")

    pg = fresh()
    if not ONLY or "change-again.png" in ONLY:
        ready = "n => !running && history_.length === n && history_[0].packed"
        pg.evaluate("() => { FDIP.setSettings({ length: 'mm', shape: 'rectangle', width: 300, height: 200, r0: 12.5, stepDown: false, solveMode: 'fill' }); document.getElementById('toggleRunBtn').click(); }")
        pg.wait_for_function(ready, arg=1, timeout=120000)
        pg.evaluate("() => FDIP.openResults()")
        pg.fill("#cutQuickKerf", "0.2")
        pg.fill("#change-gap", "1")
        pg.fill("#change-margin", "2")
        pg.click("#changeRun")
        pg.wait_for_function(ready, arg=2, timeout=120000)
        pg.wait_for_selector("#changeResult")
        pg.evaluate("() => document.querySelector('.rw-low').scrollIntoView({ block: 'center' })")
    shot(pg, "change-again.png")

    pg = fresh("home")
    pg.wait_for_selector("#workshop button")
    pg.wait_for_timeout(600)
    shot(pg, "home.png")

    pg = fresh("home")
    if not ONLY or "home-tools.png" in ONLY:
        pg.set_viewport_size({"width": 1440, "height": 860})
        for name in ("calculator", "placer"):
            pg.is_visible("#dock") and pg.click("#dock")
            pg.click('[data-room="%s"]' % name)
            pg.wait_for_timeout(1500)
        pg.click("#bag")
        placer = pg.frame_locator('[data-pane="placer"] iframe')
        for name in ("A4 sheet", "Label"):
            pg.locator(".thing", has_text=name).locator("button").click()
            pg.wait_for_timeout(600)
        placer.locator("#solveModeSelect").select_option("fill")
        placer.locator("#toggleRunBtn").click()
        placer.locator(".badge-leader").wait_for(timeout=60000)
        pg.wait_for_timeout(3000)
        placer.locator("#dismissPromptBtn").click()
        pg.wait_for_timeout(4500)
    shot(pg, "home-tools.png")

    pg = fresh("playground")
    pg.click("#keep")
    pg.evaluate("() => { document.activeElement.blur(); window.scrollTo(0, 0); }")
    shot(pg, "playground.png")

    pg = fresh()
    pg.evaluate("FDIP.setSettings({ length: 'mm', shape: 'hexagon', unit: 'capsule', unitWidth: 40, unitHeight: 18, zones: [{ at: [0, 0], r: 40 }, { at: [70, 60], r: 20 }] })")
    pg.wait_for_timeout(400)
    if not ONLY or "shapes.png" in ONLY:
        save_png(Image, pg.locator("#shapesCard").screenshot(), "shapes.png")
    pg.close()

    pg = fresh()
    pg.evaluate("document.getElementById('sidebar').scrollTop = 99999")
    pg.wait_for_timeout(300)
    save_png(Image, pg.screenshot(clip={"x": 0, "y": 500, "width": 380, "height": 300}), "sidebar-card.png")
    pg.close()

    pg = fresh("calculator")
    for n, (goal, units) in enumerate((("fill", None), ("fit", "19"), ("size", "30"))):
        pg.check('input[name="goal"][value="%s"]' % goal)
        if units:
            pg.fill("#s-targetN", units)
        pg.click("#go")
        pg.wait_for_function("n => document.querySelectorAll('#rows li').length > n && document.getElementById('go').textContent === 'Calculate'", arg=n, timeout=60000)
    pg.evaluate("() => { document.activeElement.blur(); window.scrollTo(0, 0); }")
    shot(pg, "calculator.png")

    # A run saved to a file, opened again, and the rerun question it asks first.
    pg = fresh()
    run_sweep(pg, "circle", 40, 1)
    saved = save_run(pg)
    pg.click("#clearResultsBtn")
    open_run(pg, saved)
    pg.click("#rerunCheckBtn")
    shot(pg, "open-run.png")

    pg = fresh()
    run_sweep(pg, "circle", 36, 1)
    pg.evaluate("() => FDIP.kernel.clearLastBlueprint()")
    run_sweep(pg, "hexagon", 36, 1)
    pg.wait_for_function("() => FDIP.kernel.getLastBlueprint() !== null")
    pg.click("#compareRunBtn")
    shot(pg, "compare-runs.png")

    pg = fresh()
    run_sweep(pg, "circle", 40, 3)
    pg.click("#dismissPromptBtn")
    if not ONLY or "summary-line.png" in ONLY:
        pg.wait_for_timeout(500)
        save_png(Image, pg.screenshot(), "summary-line.png")
    pg.click("#pluginToolbar button:has-text('System & Settings')")
    pg.click("#pluginModalBody div:has(> div > span:text-is('Screen Parts')) button")
    shot(pg, "screen-parts.png")

    pg = fresh()
    pg.click("#sweepSetBtn")
    pg.select_option("#setPick1", "targetN")
    pg.select_option("#setPick2", "formula")
    pg.fill("#setAttempts", "2")
    if not ONLY or "sweep-set-plan.png" in ONLY:
        pg.wait_for_timeout(300)
        save_png(Image, pg.screenshot(), "sweep-set-plan.png")
    if not ONLY or "sweep-set.png" in ONLY:
        pg.click("#setStart")
        pg.wait_for_function("() => sweepSet && !setWork && setDone() === setTotal()", timeout=300000)
    shot(pg, "sweep-set.png")

    pg = fresh()
    if not ONLY or "run-history.png" in ONLY:
        run_sweep(pg, "circle", 40, 2)
        run_sweep(pg, "hexagon", 40, 2)
        run_sweep(pg, "square", 60, 2)
        pg.evaluate("() => { FDIP.setSettings({ attempts: 500 }); document.getElementById('toggleRunBtn').click(); }")
        pg.wait_for_function("() => checkpoints.length > 1", timeout=300000)
        pg.evaluate("() => document.getElementById('toggleRunBtn').click()")
        pg.evaluate("() => { FDIP.setSettings({ solveMode: 'fill', attempts: 2 }); document.getElementById('toggleRunBtn').click(); }")
        pg.wait_for_function("() => history_.length === 5 && history_[0].packed", timeout=300000)
        pg.evaluate("async () => { await changeRun(history_[3], { star: true, name: 'Best hexagon' }); await openHistory(); }")
        pg.locator("#historyList input[type=checkbox]").nth(2).check()
        pg.locator("#historyList input[type=checkbox]").nth(0).check()
        pg.wait_for_timeout(300)
    shot(pg, "run-history.png")

    for label, name in (("History & Health", "history.png"),):
        pg = fresh()
        run_sweep(pg, "circle", 40, 1)
        pg.evaluate("() => document.getElementById('completionPrompt').classList.remove('show')")
        pg.eval_on_selector("button[data-fdip-label='%s']" % label, "b => b.click()")   # sits in a closed drawer
        shot(pg, name)

    pg = fresh()
    run_sweep(pg, "circle", 40, 1)
    pg.evaluate("FDIP.openResults('replay')")
    pg.evaluate("() => { const s = document.getElementById('replayScrub'); s.value = 24; s.dispatchEvent(new Event('input')); }")
    shot(pg, "results-replay.png")

    pg = fresh()
    run_sweep(pg, "circle", 40, 1)
    pg.evaluate("FDIP.openSweepSet('formula')")
    shot(pg, "series.png")

    pg = fresh("?engine=v1")
    pg.wait_for_timeout(500)
    save_png(Image, pg.locator("#sidebar").screenshot(), "backup-engine.png")
    pg.close()


def card_table_shot(browser, Image):
    """The developer tool's stacks page, with a card turned over and its bundle prepared."""
    proc, url = start_server("tools/card_table.py", "serve")
    try:
        pg = browser.new_page(viewport={"width": 1200, "height": 800})
        pg.goto(url)
        pg.wait_for_selector(".card")
        pg.click(".card[data-id='T-0001']")
        pg.click("#prep")
        pg.wait_for_selector("#pr")
        pg.wait_for_timeout(400)
        save_png(Image, pg.screenshot(), "card-table.png")
        pg.close()
    finally:
        stop(proc)


def main():
    pw = need("playwright.sync_api", "pip install playwright pillow && python3 -m playwright install chromium")
    pil = need("PIL.Image", "pip install pillow")
    Image = pil
    os.makedirs(OUT, exist_ok=True)

    host, host_url = start_server("fdip_host.py", "0")
    sandbox, sandbox_url = start_server("fdip_sandbox.py")
    launcher, launcher_url = start_server("fdip_launcher.py", "--control")
    try:
        with pw.sync_playwright() as p:
            browser = p.chromium.launch()
            print("Capturing:")

            # 1. The main app after a sweep (two viewports racing, leader highlighted)
            pg = browser.new_page(viewport=VIEWPORT)
            pg.goto(host_url)
            pg.wait_for_timeout(1500)
            run_sweep(pg, "circle", 40, 2)
            save_png(Image, pg.screenshot(), "host-sweep.png")

            # 2. Results + analysis + slow-motion replay, circle container
            pg.click("#promptActions button:has-text('See the results')")
            pg.wait_for_timeout(900)
            save_png(Image, pg.screenshot(), "results-circle.png")
            pg.close()

            # 3. Same for a hexagon container, plus the replay animation
            pg = browser.new_page(viewport=VIEWPORT)
            pg.goto(host_url)
            pg.wait_for_timeout(1500)
            run_sweep(pg, "hexagon", 30, 1)
            pg.click("#promptActions button:has-text('See the results')")
            pg.wait_for_timeout(900)
            save_png(Image, pg.screenshot(), "results-hexagon.png")

            primary = pg.evaluate("() => FDIP.getLeader().units.filter(u => (u.gen || 0) === 0).length")
            canvas = pg.query_selector("#replayPicture")
            frames, durations = [], []
            for count in range(1, primary + 2):                    # the last step is all fillers together
                pg.evaluate(f"""() => {{ const s = document.getElementById('replayScrub');
                  s.value = {count}; s.dispatchEvent(new Event('input')); }}""")
                pg.wait_for_timeout(40)
                im = Image.open(io.BytesIO(canvas.screenshot())).convert("RGB").resize((420, 420), Image.LANCZOS)
                frames.append(im)
                durations.append(130)
            durations[-1] = 2200                                  # hold the finished layout
            film = os.path.join(OUT, "replay.webp")
            if not ONLY or "replay.webp" in ONLY:
                frames[0].save(film, save_all=True, append_images=frames[1:], duration=durations, loop=0, quality=55, method=6)
                print(f"  replay.webp: {os.path.getsize(film) // 1024} KB ({len(frames)} frames)")
            pg.close()

            # 4. Control Center
            pg = browser.new_page(viewport=VIEWPORT)
            pg.goto(launcher_url)
            pg.wait_for_timeout(1800)
            save_png(Image, pg.screenshot(), "launcher.png")
            pg.close()

            # 5. Sandbox validating a plugin
            pg = browser.new_page(viewport=VIEWPORT)
            pg.goto(sandbox_url)
            pg.click("#riskSeen")
            pg.wait_for_timeout(1200)
            with open(os.path.join(ROOT, "plugins", "step3_series.js"), encoding="utf-8") as f:
                pg.fill("#codeArea", f.read())
            pg.click("#testBtn")
            pg.wait_for_timeout(700)
            save_png(Image, pg.screenshot(), "sandbox.png")
            pg.close()

            # 6. Pictures for the feature and known-issue lists
            feature_and_issue_shots(browser, Image, host_url)
            card_table_shot(browser, Image)

            browser.close()
    finally:
        for proc in (host, sandbox, launcher):
            stop(proc)
    print(f"Done. Images are in {os.path.relpath(OUT, ROOT)}/")


if __name__ == "__main__":
    main()
