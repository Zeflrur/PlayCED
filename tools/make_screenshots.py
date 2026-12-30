#!/usr/bin/env python3
# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Regenerates the README images in docs/images/ from the real running apps.

This is a DEVELOPER tool, not part of FDIP itself (FDIP stays zero-dependency). It needs:

    pip install playwright pillow
    python3 -m playwright install chromium

Usage:   python3 tools/make_screenshots.py                          (writes docs/images/*.webp)
         python3 tools/make_screenshots.py ask-missing.webp ...      (writes only the pictures named)

The sweeps are deterministic, so running it twice produces the same pictures. Re-run it
(and commit the images) whenever the interface changes noticeably.
"""
import io
import json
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


def save_picture(Image, png_bytes, name, true_colors=False):
    """Quantise to a small palette: the dark UI compresses very well and the repo stays light. Where the colors are the point they stay."""
    if ONLY and name not in ONLY:
        return
    im = Image.open(io.BytesIO(png_bytes)).convert("RGB")
    if true_colors:
        im.save(os.path.join(OUT, name), "WEBP", quality=88, method=6)
        return print(f"  {name}: {os.path.getsize(os.path.join(OUT, name)) // 1024} KB")
    im = im.quantize(colors=160, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    path = os.path.join(OUT, name)
    im.convert("RGB").save(path, "WEBP", lossless=True, quality=100, method=6)      # a quarter smaller than PNG, and every point the same
    print(f"  {name}: {os.path.getsize(path) // 1024} KB")


def landscape(Image, width=1600, height=1000):
    """Hills under an evening sky, worked out here, so that no picture of anybody else is needed."""
    import math
    from PIL import ImageDraw
    big = Image.new("RGB", (width * 2, height * 2))
    d = ImageDraw.Draw(big)
    for y in range(height * 2):
        t = y / (height * 2)
        d.line([(0, y), (width * 2, y)], fill=(int(30 + 200 * t), int(60 + 110 * t), int(120 + 40 * t)))
    d.ellipse((2200, 520, 2520, 840), fill=(255, 226, 150))
    for k, (top, color) in enumerate(((1120, (70, 80, 120)), (1360, (45, 60, 95)), (1600, (22, 34, 60)))):
        d.polygon([(0, height * 2)] + [(x, top + 120 * math.sin(x / (280 + 120 * k) + k) + 60 * math.sin(x / 114 + k * 2)) for x in range(0, width * 2 + 40, 20)] + [(width * 2, height * 2)], fill=color)
    out = io.BytesIO()
    big.resize((width, height), Image.LANCZOS).save(out, "PNG")
    return out.getvalue()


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
        save_picture(Image, pg.screenshot(), name)
        pg.close()

    pg = fresh()
    pg.select_option("#solveModeSelect", "fit")
    run_sweep(pg, "circle", 5, 1)
    shot(pg, "fit-five.webp")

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
    shot(pg, "drawing-board.webp")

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
    if not ONLY or "studio-brush.webp" in ONLY:
        save_picture(Image, pg.screenshot(), "studio-brush.webp")
    pg.mouse.up()
    pg.click("#boardArrange")
    if not ONLY or "studio-arrange.webp" in ONLY:
        pg.wait_for_timeout(300)
        save_picture(Image, pg.locator("#boardWindow").screenshot(), "studio-arrange.webp")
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
    shot(pg, "drawing-turn.webp")

    pg = fresh()
    pg.click(".border-maker")
    pg.click("#boardTool-shapes")
    pg.click("#boardStart-l")
    pg.wait_for_timeout(300)
    pg.click("#boardCanvas", button="right", position={"x": 260, "y": 330})
    pg.keyboard.press("ArrowDown")
    shot(pg, "right-click.webp")

    pg = fresh()
    pg.click(".border-maker")
    pg.click("#boardTool-picture")
    pg.set_input_files("#boardFile", {"name": "scrap.png", "mimeType": "image/png", "buffer": scrap_of_leather(Image)})
    pg.wait_for_timeout(500)
    box = pg.locator("#boardCanvas").bounding_box()
    pg.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    shot(pg, "drawing-picture.webp")

    pg = fresh()
    if not ONLY or "keep-free.webp" in ONLY:
        pg.evaluate("""() => { document.getElementById('unitSelect').value = 'mm'; document.getElementById('unitSelect').dispatchEvent(new Event('change', { bubbles: true }));
          FDIP.setSettings({ shape: 'rectangle', width: 300, height: 200, r0: 12.5, mode: 'rows', solveMode: 'fill', attempts: 6, zones: [[-130, -80], [130, -80], [130, 80], [-130, 80]].map(at => ({ at, r: 5 })).concat([{ corners: [[-40, 20], [5, 35], [30, 5], [10, -25], [-20, -15]] }]) });
          document.getElementById('toggleRunBtn').click(); }""")
        pg.wait_for_function("() => history_.length && history_[0].packed", timeout=120000)
        pg.evaluate("() => document.getElementById('completionPrompt').classList.remove('show')")
    shot(pg, "keep-free.webp")

    pg = fresh()
    if not ONLY or "unit-shapes.webp" in ONLY:
        pg.evaluate("""() => { document.getElementById('unitSelect').value = 'mm'; document.getElementById('unitSelect').dispatchEvent(new Event('change', { bubbles: true }));
          FDIP.setSettings({ unit: 'pentagon', r0: 24, R: 150, mode: 'rows', solveMode: 'fill', attempts: 6, stepDown: false });
          document.getElementById('unitShapeSelect').scrollIntoView({ block: 'center' }); document.getElementById('toggleRunBtn').click(); }""")
        pg.wait_for_function("() => history_.length && history_[0].packed", timeout=120000)
        pg.evaluate("() => document.getElementById('completionPrompt').classList.remove('show')")
    shot(pg, "unit-shapes.webp")

    pg = fresh()
    if not ONLY or "examples.webp" in ONLY:
        pg.click("#examplesBtn")
        pg.wait_for_selector("#example-cables")
        pg.wait_for_timeout(5000)
    shot(pg, "examples.webp")

    pg = fresh()
    if not ONLY or "drawing-unit.webp" in ONLY:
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
    shot(pg, "drawing-unit.webp")

    pg = fresh()
    pg.select_option("#solveModeSelect", "fit")
    run_sweep(pg, "circle", 5, 1)
    pg.click("#promptActions button:has-text('See the results')")
    pg.wait_for_timeout(900)
    pg.check("#showLimit")
    pg.eval_on_selector("#showLimit", "e => e.scrollIntoView({ block: 'end' })")
    shot(pg, "small-count.webp")

    pg = fresh()
    run_sweep(pg, "circle", 40, 1)
    pg.click("#saveRunBtn")
    shot(pg, "save-export.webp")

    pg = fresh()
    pg.fill("#innerRNum", "")
    pg.click("#toggleRunBtn")
    shot(pg, "ask-missing.webp")

    pg = fresh()
    pg.select_option("#solveModeSelect", "fill")
    run_sweep(pg, "hexagon", 40, 1)
    shot(pg, "fill-mode.webp")

    pg = fresh()
    pg.evaluate("""() => { for (const [id, v] of [["strictOverlap", false], ["overlapNum", -0.4]]) { const e = document.getElementById(id);
      if (e.type === "checkbox") e.checked = v; else { e.disabled = false; e.value = v; }
      e.dispatchEvent(new Event("input", { bubbles: true })); e.dispatchEvent(new Event("change", { bubbles: true })); } }""")
    run_sweep(pg, "circle", 40, 1)
    shot(pg, "spacing-gap.webp")

    pg = fresh()
    pg.select_option("#unitSelect", "in")
    for box, value in (("#outerRNum", "6"), ("#marginNum", "0.25"), ("#maxAttemptsNum", "3")):
        pg.fill(box, value)
    run_sweep(pg, "circle", 12, 1, size="1")
    pg.evaluate("() => { document.getElementById('completionPrompt').classList.remove('show'); document.getElementById('unitSelect').scrollIntoView({ block: 'center' }); }")
    shot(pg, "real-sizes.webp")

    pg = fresh()
    pg.select_option("#unitSelect", "mm")
    pg.select_option("#shapeSelect", "rectangle")
    for box, value in (("#widthNum", "300"), ("#heightNum", "200"), ("#marginNum", "4"), ("#maxAttemptsNum", "3")):
        pg.fill(box, value)
    pg.select_option("#solveModeSelect", "fill")
    run_sweep(pg, "rectangle", 20, 1, size="20")
    pg.evaluate("() => { document.getElementById('completionPrompt').classList.remove('show'); document.getElementById('unitSelect').scrollIntoView({ block: 'center' }); }")
    shot(pg, "sheet.webp")

    pg = fresh()
    if not ONLY or "cut-file.webp" in ONLY:
        pg.evaluate("() => { FDIP.setSettings({ length: 'mm', shape: 'rectangle', width: 300, height: 200, r0: 20, attempts: 3, solveMode: 'fill' }); document.getElementById('toggleRunBtn').click(); }")
        pg.wait_for_function("() => history_.length && history_[0].packed", timeout=120000)
        pg.evaluate("FDIP.openResults()")
        pg.click("#openCutFile")
        pg.fill("#cutKerf", "0.2")
        pg.wait_for_timeout(800)
    shot(pg, "cut-file.webp")

    pg = fresh()
    if not ONLY or "rows.webp" in ONLY:
        pg.evaluate("() => { FDIP.setSettings({ length: 'mm', shape: 'rectangle', width: 300, height: 200, r0: 12.5, attempts: 3, solveMode: 'fill', mode: 'rows' }); document.getElementById('toggleRunBtn').click(); }")
        pg.wait_for_function("() => history_.length && history_[0].packed", timeout=120000)
        pg.evaluate("() => { document.getElementById('completionPrompt').classList.remove('show'); document.getElementById('unitSelect').scrollIntoView({ block: 'center' }); }")
    shot(pg, "rows.webp")

    pg = fresh()
    if not ONLY or "yardsticks.webp" in ONLY:
        pg.evaluate("() => { FDIP.setSettings({ r0: 22, attempts: 3, solveMode: 'fill' }); document.getElementById('toggleRunBtn').click(); }")
        pg.wait_for_function("() => history_.length && history_[0].packed", timeout=120000)
        pg.evaluate("FDIP.openResults()")
        pg.wait_for_timeout(500)
    shot(pg, "yardsticks.webp")

    pg = fresh()
    if not ONLY or "attempts-graph.webp" in ONLY:
        pg.evaluate("() => { FDIP.setSettings({ r0: 13, attempts: 10, solveMode: 'fill' }); document.getElementById('toggleRunBtn').click(); }")
        pg.wait_for_function("() => !running && FDIP.kernel.getLastBlueprint()", timeout=120000)
        pg.evaluate("() => { FDIP.openResults('graph'); FDIP.showAttempt(3); }")
        pg.wait_for_timeout(300)
        box = pg.eval_on_selector('#attemptGraph [data-attempt="5"]', "e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")
        pg.mouse.move(*box)
    shot(pg, "attempts-graph.webp")

    pg = fresh()
    if not ONLY or "change-again.webp" in ONLY:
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
    shot(pg, "change-again.webp")

    pg = fresh("home")
    pg.wait_for_timeout(600)
    save_picture(Image, pg.screenshot(), "home.webp")
    pg.click("#moreGo")
    pg.wait_for_timeout(600)
    pg.click("[data-tool=draw] .put")
    pg.wait_for_timeout(700)
    shot(pg, "tools.webp")

    if not ONLY or ONLY & {"home-edit.webp", "home-mine.webp", "picture-tool.webp"}:
        pg = fresh("home")
        pg.wait_for_timeout(500)
        pg.click("#newsCard button:has-text('Make it small')")
        for tool in ("draw", "body", "card", "plugins"):
            pg.evaluate("t => { const k = JSON.parse(localStorage.getItem('playced_home_v1')); k.doors.push(t); localStorage.setItem('playced_home_v1', JSON.stringify(k)); }", tool)
        pg.reload()
        pg.wait_for_selector("#flower.open")
        pg.click("#houseGo")
        pg.click("#houseForm-hexagon")
        pg.wait_for_timeout(600)
        save_picture(Image, pg.screenshot(), "home-edit.webp")
        pg.click("#houseReset")
        for card in ("clock", "note", "computer"):
            pg.click("#houseCard-" + card)
        pg.fill(".float textarea", "Ask about the oak board, 300 by 200 mm. It has a knot at the left.")
        pg.click("#houseShut")
        pg.set_input_files("#bring", files=[{"name": "hills.png", "mimeType": "image/png", "buffer": landscape(Image)}])
        pg.wait_for_selector("#pictureStage")
        pg.evaluate("() => [['pictureZoom', 0.4], ['pictureTurn', -6]].forEach(([i, v]) => { const e = document.getElementById(i); e.value = v; e.dispatchEvent(new Event('input')); e.dispatchEvent(new Event('change')); })")
        pg.wait_for_timeout(3000)
        save_picture(Image, pg.screenshot(), "picture-tool.webp")
        pg.click("#pictureUse")
        pg.wait_for_timeout(9000)
        shot(pg, "home-mine.webp")

    if not ONLY or ONLY & {"report-web.webp", "report-sheet.webp", "report-page.webp", "report-show.webp"}:
        def example(name, face=None):
            pg = fresh("reports")
            pg.wait_for_function("() => window.FDIP && FDIP.desk && FDIP.desk.ready")
            pg.click("#example-" + name)
            pg.wait_for_timeout(700)
            if face:
                pg.click("#tab-" + face)
                pg.wait_for_timeout(500)
            return pg
        pg = example("bees")
        pg.click('.bubble[data-id="p3"]')
        pg.wait_for_timeout(500)
        shot(pg, "report-web.webp")
        pg = example("shed")
        pg.click('[data-cell="1,3"]')
        pg.wait_for_timeout(300)
        shot(pg, "report-sheet.webp")
        pg = example("shed")
        pg.fill('[data-cell="0,1"]', "15")
        pg.press('[data-cell="0,1"]', "Enter")
        pg.click("#tab-report")
        pg.wait_for_timeout(300)
        shot(pg, "report-page.webp")
        pg = example("bees")
        pg.click("#tab-show")
        pg.click("#present")
        pg.keyboard.press("ArrowRight")
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(1200)
        shot(pg, "report-show.webp")

    pg = fresh("home#open=box")
    pg.frame_locator("[data-pane=placer] iframe").locator("#result:not([hidden])").wait_for(timeout=60000)
    pg.click("#barGrip")
    pg.wait_for_timeout(300)
    pg.click("#barKeep")
    pg.click("#barClock")
    shot(pg, "bar.webp")

    pg = fresh()
    pg.evaluate("fdipReport()")
    pg.fill("#fdipReport-happened", "Half of the circle stays empty.")
    pg.fill("#fdipReport-expected", "Hexagons everywhere.")
    pg.click("#fdipRecord")
    pg.select_option("#unitShapeSelect", "hexagon")
    pg.wait_for_timeout(500)
    pg.click("#toggleRunBtn")
    pg.wait_for_function("document.body.innerText.includes('Done.')", timeout=60000)
    pg.click("#fdipShoot")
    pg.wait_for_timeout(1200)
    pg.click("#fdipRecordStop")
    pg.locator("#fdipSteps li").nth(1).locator("input").nth(1).fill("the lower half stays empty")
    pg.locator("#fdipPictures").evaluate("e => { const d = e.closest('dialog'); d.scrollTop = e.offsetTop - 250; }")
    box = pg.locator(".fdipShot").bounding_box()
    at = lambda x, y: (box["x"] + box["width"] * x, box["y"] + box["height"] * y)
    for tool, line in (("pen", ((0.52, 0.72), (0.65, 0.78), (0.78, 0.72))), ("box", ((0.012, 0.5), (0.262, 0.62))), ("no", ((0.29, 0.56),)), ("no", ((0.5, 0.72),))):
        pg.click("[data-tool=%s]" % tool)
        pg.mouse.move(*at(*line[0]))
        pg.mouse.down()
        for p in line[1:]:
            pg.mouse.move(*at(*p), steps=6)
        pg.mouse.up()
    shot(pg, "report.webp")

    pg = fresh()
    pg.evaluate("PLAYCED_PALETTE.open()")
    pg.select_option("#ownFrom", "light")
    pg.fill("#ownName", "Sand")
    for name, value in (("bg", "#f3ead7"), ("card", "#fffaf0"), ("deep", "#e9dcc3"), ("paper", "#fffaf0"), ("chosen", "#ead2ae"), ("button", "#efe2c8"), ("sky", "#7a3e12"), ("best", "#2f6f73"), ("unit", "#c96f2b")):
        pg.click("[data-color=%s]" % name)
        pg.fill("#ownHex", value)
        pg.keyboard.press("Tab")
    pg.wait_for_timeout(1500)
    save_picture(Image, pg.screenshot(), "colors.webp", true_colors=True)
    pg.close()

    pg = fresh("space")
    pg.set_viewport_size({"width": 1280, "height": 860})
    pg.wait_for_function("document.getElementById('result').hidden === false")
    pg.click("input[value=fill]")
    pg.fill("#s-r0", "10")
    pg.fill("#s-gap", "0")
    pg.click("#go")
    pg.wait_for_function("/^\\d{3} balls fit/.test(document.getElementById('headline').textContent)", timeout=60000)
    pg.evaluate("const c = document.getElementById('cut'); c.value = 640; c.dispatchEvent(new Event('input'))")
    shot(pg, "space.webp")

    pg = fresh("projects")
    shot(pg, "projects.webp")

    pg = fresh("blocks")
    pg.check("#values")
    pg.click('#tree-r [data-path="1"]', position={"x": 4, "y": 10})
    shot(pg, "studio.webp")

    pg = fresh("box")
    pg.wait_for_function("document.getElementById('headline').textContent === 'All 6 fit'")
    pg.click("[data-item='1'] summary")
    pg.mouse.move(900, 400)
    shot(pg, "box.webp")

    pg = fresh("citations")
    shot(pg, "citations.webp")

    pg = fresh("home")
    pg.click("#newsGo")
    shot(pg, "news.webp")

    if not ONLY or "looks.webp" in ONLY:                       # two looks beside each other, each half of the picture
        half = []
        for look in ("light", "contrast"):
            pg = fresh()
            pg.evaluate("l => { PLAYCED_LOOK.set({ look: l }); FDIP.setSettings({ length: 'mm', shape: 'rectangle', width: 300, height: 200, r0: 12.5, solveMode: 'fill', attempts: 2, zones: [{ at: [0, 0], r: 30 }] }); document.getElementById('toggleRunBtn').click(); }", look)
            pg.wait_for_function("() => history_.length && history_[0].packed", timeout=120000)
            pg.evaluate("() => { document.getElementById('completionPrompt').classList.remove('show'); if (PLAYCED_LOOK.look === 'light') PLAYCED_LOOK.open(); }")
            pg.wait_for_timeout(500)
            half.append(Image.open(io.BytesIO(pg.screenshot())).convert("RGB"))
            pg.close()
        both = Image.new("RGB", (half[0].width, half[0].height + half[1].height + 12), (128, 128, 128))
        both.paste(half[0], (0, 0))
        both.paste(half[1], (0, half[0].height + 12))
        out = io.BytesIO()
        both.resize((both.width * 3 // 4, both.height * 3 // 4), Image.LANCZOS).save(out, "PNG")
        save_picture(Image, out.getvalue(), "looks.webp", true_colors=True)

    pg = fresh("home")
    if not ONLY or "home-tools.webp" in ONLY:
        pg.set_viewport_size({"width": 1440, "height": 860})
        for name in ("calculator", "placer"):
            pg.is_visible("#dock") and pg.click("#dock")
            if pg.locator('.petal[data-room="%s"]' % name).count():
                pg.click('.petal[data-room="%s"]' % name)
            else:
                pg.click("#moreGo")
                pg.click('[data-tool="%s"] .go' % name)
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
    shot(pg, "home-tools.webp")

    pg = fresh("sheet")
    pg.click("#keep")
    pg.evaluate("() => { document.activeElement.blur(); window.scrollTo(0, 0); }")
    shot(pg, "formula-sheet.webp")

    pg = fresh()
    pg.evaluate("FDIP.setSettings({ length: 'mm', shape: 'hexagon', unit: 'capsule', unitWidth: 40, unitHeight: 18, zones: [{ at: [0, 0], r: 40 }, { at: [70, 60], r: 20 }] })")
    pg.wait_for_timeout(400)
    if not ONLY or "shapes.webp" in ONLY:
        save_picture(Image, pg.locator("#shapesCard").screenshot(), "shapes.webp")
    pg.close()

    pg = fresh()
    pg.evaluate("document.getElementById('sidebar').scrollTop = 99999")
    pg.wait_for_timeout(300)
    save_picture(Image, pg.screenshot(clip={"x": 0, "y": 500, "width": 380, "height": 300}), "sidebar-card.webp")
    pg.close()

    if not ONLY or "calculator.webp" in ONLY:
        pg = fresh("calculator")
        pg.set_viewport_size({"width": 1240, "height": 720})
        for line in ("rows = floor(210 / 24)", "200 + 10%"):
            pg.fill("#line", line)
            pg.press("#line", "Enter")
        pg.fill("#line", "3 * sqrt(9 - 4) + 2pi")
        pg.locator("#chips button").nth(2).click()
        shot(pg, "calculator.webp")

    if not ONLY or "playground.webp" in ONLY:
        pg = fresh("playground")
        pg.set_viewport_size({"width": 1100, "height": 700})
        pg.locator("#levels button[aria-label^='10 coins']").click()
        pg.wait_for_function("() => FDIP.game.engine()", timeout=30000)
        pg.click("#press")
        pg.wait_for_function("() => document.getElementById('press').textContent === 'Press together' && FDIP.game.stars()[10]", timeout=30000)
        shot(pg, "playground.webp")

    if not ONLY or "textbook.webp" in ONLY or "textbook-figure.webp" in ONLY:
        pg = fresh("home#open=textbook")
        pg.set_viewport_size({"width": 1360, "height": 760})
        book = pg.frame_locator('[data-pane="textbook"] iframe')
        book.locator(".open button").first.click()
        pg.wait_for_timeout(4000)
        book.locator("ol.walk button").nth(3).click()
        pg.wait_for_timeout(1200)
        shot(pg, "textbook.webp")
        pg = fresh("textbook#chapter=jump")
        pg.set_viewport_size({"width": 1040, "height": 640})
        shot(pg, "textbook-figure.webp")

    if not ONLY or "studio-circles.webp" in ONLY or "studio-shapes.webp" in ONLY:
        pg = fresh("home")
        pg.set_viewport_size({"width": 1000, "height": 640})
        pg.click('.petal[data-room="studio"]')
        pg.wait_for_timeout(900)
        if not ONLY or "studio-circles.webp" in ONLY:
            save_picture(Image, pg.locator("#flower").screenshot(), "studio-circles.webp")
        pg.close()
        pg = fresh("shapes")
        pg.set_viewport_size({"width": 1280, "height": 780})
        for kind, rule, use in (("border", "flower", True), ("unit", "gear", True)):
            pg.click("#boardKind-" + kind)
            pg.click("#boardTool-formula")
            pg.click("#boardRule-" + rule)
            pg.wait_for_timeout(300)
            pg.click("#boardUse")
            pg.wait_for_timeout(400)
        pg.fill("#high", "12")
        pg.click("#boardTool-formula")
        shot(pg, "studio-shapes.webp")

    if not ONLY or "engine.webp" in ONLY:
        pg = fresh("engine")
        pg.set_viewport_size({"width": 1180, "height": 1340})
        pg.wait_for_function("() => window.FDIP && FDIP.ready && FDIP.engine.motor.state().rests", timeout=60000)
        pg.click("#measure")
        pg.wait_for_function("() => !FDIP.engine.measuring()", timeout=120000)
        pg.evaluate("scrollTo(0, 0)")
        shot(pg, "engine.webp")

    if not ONLY or "audit.webp" in ONLY:
        pg = browser.new_page(viewport={"width": 1100, "height": 720})
        pg.goto(host_url + "/")
        pg.wait_for_timeout(1500)
        pg.evaluate("FDIP.setSettings({ solveMode: 'fill', r0: 16, R: 130, stepDown: false })")
        pg.click("#toggleRunBtn")
        pg.wait_for_selector(".audit [data-audit=holds]", timeout=60000)
        pg.click(".audit [data-audit]")
        shot(pg, "audit.webp")

    if not ONLY or "saved.webp" in ONLY:
        pg = browser.new_page(viewport={"width": 1100, "height": 620})
        pg.goto(host_url + "/home#open=saved")
        pg.wait_for_timeout(1200)
        pg.evaluate("""async () => { const S = PLAYCED_SAVED; for (const [n, t] of [["Cut files/coaster.svg", "<svg/>"], ["Runs/coins on a tray.json", '{"kind":"fdip.blueprint"}'], ["Pictures/honeycomb.png", "x"], ["Texts/Notes.txt", "Ask for the 3 mm sheet"], ["Projects/shelf brackets.playced-project.json", '{"kind":"playced.project"}']]) await S.put(n, t); }""")
        pg.reload()
        pg.goto(host_url + "/home#open=saved")
        pg.wait_for_timeout(1200)
        shot(pg, "saved.webp")

    if not ONLY or "what-is-what.webp" in ONLY:
        pg = browser.new_page(viewport={"width": 1000, "height": 560})
        pg.goto(host_url + "/fits")
        pg.wait_for_timeout(1200)
        pg.click("label:has-text('Unit radius')", button="right")
        pg.click("[role=menuitem]:has-text('What is')")
        shot(pg, "what-is-what.webp")

    if not ONLY or "asks-first.webp" in ONLY:
        pg = fresh("engine")
        pg.set_viewport_size({"width": 1000, "height": 560})
        pg.wait_for_function("() => window.FDIP && FDIP.ready && FDIP.engine.motor.state().rests", timeout=60000)
        pg.evaluate("""() => FDIP.openProject({ question: { cards: [{ name: "waves", rule: "sin(k)^2 / k", from: "1", to: "10000000000", take: "sum" }, { name: "half", rule: "waves / 2", take: "once" }] } })""")
        pg.wait_for_selector("#yes-own1")
        pg.wait_for_timeout(300)
        shot(pg, "asks-first.webp")

    if not ONLY or ONLY & {"bodies.webp", "bodies-fill.webp", "handy.webp"}:
        rests = "() => { const f = document.querySelector('[data-pane=studio] iframe:not(.asleep)'), w = f ? f.contentWindow : window; return w.FDIP && w.FDIP.ready && w.FDIP.body.motor.state().rests; }"
        example = "id => PLAYCED_PROJECTS.examples.find(x => x.id === id)"
        with open(os.path.join(ROOT, "data", "projects.json"), encoding="utf-8") as f:
            given = {x["id"]: x for x in json.load(f)["examples"]}
        if not ONLY or "bodies.webp" in ONLY:
            pg = fresh("bodies")
            pg.set_viewport_size({"width": 1360, "height": 800})
            pg.wait_for_function(rests, timeout=60000)
            pg.evaluate("q => { FDIP.openProject({ question: q }); document.getElementById('part-1').click(); }", given["car-in-wind"]["question"])
            pg.wait_for_timeout(500)
            pg.wait_for_function(rests, timeout=120000)
            pg.wait_for_timeout(1200)
            shot(pg, "bodies.webp")
        if not ONLY or "bodies-fill.webp" in ONLY:
            pg = fresh("bodies")
            pg.set_viewport_size({"width": 1360, "height": 800})
            pg.wait_for_function(rests, timeout=60000)
            pg.evaluate("q => { q.engine = { cylinders: 6, pattern: 'four', counter: true }; FDIP.openProject({ question: q }); const c = document.getElementById('cut'); c.value = 700; c.dispatchEvent(new Event('input')); }", given["vase-of-balls"]["question"])
            pg.wait_for_function("document.getElementById('says-balls') && document.getElementById('says-balls').textContent.includes('Checked')", timeout=120000)
            pg.evaluate("document.getElementById('wheels').closest('.card').scrollIntoView()")
            shot(pg, "bodies-fill.webp")
        if not ONLY or "handy.webp" in ONLY:
            pg = fresh("home")
            pg.set_viewport_size({"width": 1360, "height": 800})
            pg.evaluate("""() => { const p = PLAYCED_PROJECTS.save({ name: 'A house in the snow', side: 'bodies', question: (%s)('house-in-snow').question }); PLAYCED_PROJECTS.save({ name: 'Marbles for Sam', side: 'bodies', question: { body: { parts: [] } } });
              PLAYCED_HANDY.save({ text: 'Two sheets of plywood are left in the cellar.', side: 'flat' }); PLAYCED_HANDY.save({ text: 'Ask about the chimney. Try a stronger wind from the north.', side: 'bodies', project: { id: p.id, name: p.name } }); PLAYCED_HOME.project(p); }""" % example)
            pg.wait_for_function(rests, timeout=120000)
            pg.wait_for_timeout(1500)
            pg.click("#bag")
            pg.wait_for_timeout(5000)
            shot(pg, "handy.webp")

    pg = fresh("fits")
    for n, (goal, units) in enumerate((("fill", None), ("fit", "19"), ("size", "30"))):
        pg.check('input[name="goal"][value="%s"]' % goal)
        if units:
            pg.fill("#s-targetN", units)
        pg.click("#go")
        pg.wait_for_function("n => document.querySelectorAll('#rows li').length > n && document.getElementById('go').textContent === 'Calculate'", arg=n, timeout=60000)
    pg.evaluate("() => { document.activeElement.blur(); window.scrollTo(0, 0); }")
    shot(pg, "fits.webp")

    # A run saved to a file, opened again, and the rerun question it asks first.
    pg = fresh()
    run_sweep(pg, "circle", 40, 1)
    saved = save_run(pg)
    pg.click("#clearResultsBtn")
    open_run(pg, saved)
    pg.click("#rerunCheckBtn")
    shot(pg, "open-run.webp")

    pg = fresh()
    run_sweep(pg, "circle", 36, 1)
    pg.evaluate("() => FDIP.kernel.clearLastBlueprint()")
    run_sweep(pg, "hexagon", 36, 1)
    pg.wait_for_function("() => FDIP.kernel.getLastBlueprint() !== null")
    pg.click("#compareRunBtn")
    shot(pg, "compare-runs.webp")

    pg = fresh()
    run_sweep(pg, "circle", 40, 3)
    pg.click("#dismissPromptBtn")
    if not ONLY or "summary-line.webp" in ONLY:
        pg.wait_for_timeout(500)
        save_picture(Image, pg.screenshot(), "summary-line.webp")
    pg.click("#pluginToolbar button:has-text('System & Settings')")
    pg.click("#pluginModalBody div:has(> div > span:text-is('Screen Parts')) button")
    shot(pg, "screen-parts.webp")

    pg = fresh()
    pg.click("#sweepSetBtn")
    pg.select_option("#setPick1", "targetN")
    pg.select_option("#setPick2", "formula")
    pg.fill("#setAttempts", "2")
    if not ONLY or "sweep-set-plan.webp" in ONLY:
        pg.wait_for_timeout(300)
        save_picture(Image, pg.screenshot(), "sweep-set-plan.webp")
    if not ONLY or "sweep-set.webp" in ONLY:
        pg.click("#setStart")
        pg.wait_for_function("() => sweepSet && !setWork && setDone() === setTotal()", timeout=300000)
    shot(pg, "sweep-set.webp")

    pg = fresh()
    if not ONLY or "run-history.webp" in ONLY:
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
    shot(pg, "run-history.webp")

    for label, name in (("History & Health", "history.webp"),):
        pg = fresh()
        run_sweep(pg, "circle", 40, 1)
        pg.evaluate("() => document.getElementById('completionPrompt').classList.remove('show')")
        pg.eval_on_selector("button[data-fdip-label='%s']" % label, "b => b.click()")   # sits in a closed drawer
        shot(pg, name)

    pg = fresh()
    run_sweep(pg, "circle", 40, 1)
    pg.evaluate("FDIP.openResults('replay')")
    pg.evaluate("() => { const s = document.getElementById('replayScrub'); s.value = 24; s.dispatchEvent(new Event('input')); }")
    shot(pg, "results-replay.webp")

    pg = fresh()
    run_sweep(pg, "circle", 40, 1)
    pg.evaluate("FDIP.openSweepSet('formula')")
    shot(pg, "series.webp")

    pg = fresh("?engine=v1")
    pg.wait_for_timeout(500)
    save_picture(Image, pg.locator("#sidebar").screenshot(), "backup-engine.webp")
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
        save_picture(Image, pg.screenshot(), "card-table.webp")
        pg.close()
    finally:
        stop(proc)


def v092_shots(browser, Image, host_url):
    """Screenshots added for 0.9.2.0: Studio Picker symbols, Art Studio, Project Showcase, Ideas, Module Circles, Card Finder, Report Pattern Lens."""
    def wanted(name):
        return not ONLY or name in ONLY

    # 1. Studio Picker with geometric SVG symbols and Recent Works
    if wanted("studio-picker.webp"):
        pg = browser.new_page(viewport=VIEWPORT)
        pg.goto(host_url + "/home")
        pg.wait_for_selector("#flower.open")
        pg.click('.petal[data-room="studio"]')
        pg.wait_for_selector("#roomPick:not([hidden])")
        pg.wait_for_timeout(450)
        save_picture(Image, pg.screenshot(), "studio-picker.webp")
        pg.close()

    # 2. Art Studio with Honeycomb Emblem placeholder (left tool rail + Tool Options)
    if wanted("studio-art.webp"):
        pg = browser.new_page(viewport=VIEWPORT)
        pg.goto(host_url + "/art")
        pg.wait_for_function("() => window.FDIP && FDIP.ready && FDIP.art")
        pg.click("#tool-brush")
        pg.wait_for_selector("#toolOptionsPane:not([hidden])")
        pg.wait_for_timeout(450)
        save_picture(Image, pg.screenshot(), "studio-art.webp", true_colors=True)
        pg.close()

    # 2b. Art Studio Tone & Color dock with live 2D curve graph + paired sliders
    if wanted("studio-art-tone.webp"):
        pg = browser.new_page(viewport=VIEWPORT)
        pg.goto(host_url + "/art")
        pg.wait_for_function("() => window.FDIP && FDIP.ready && FDIP.art")
        pg.click("#dockLayers > summary")
        pg.click("#dockTone > summary")
        pg.select_option("#tonePreset", "vivid")
        pg.wait_for_timeout(500)
        save_picture(Image, pg.screenshot(), "studio-art-tone.webp", true_colors=True)
        pg.close()

    # 3. Studio Project Showcase (dual comparison + process strip + claim audit)
    if wanted("project-showcase.webp"):
        pg = browser.new_page(viewport=VIEWPORT)
        pg.goto(host_url + "/showcase")
        pg.wait_for_function("() => window.FDIP && FDIP.ready")
        pg.wait_for_timeout(450)
        save_picture(Image, pg.screenshot(), "project-showcase.webp", true_colors=True)
        pg.close()

    # 4. Playground Ideas interactive chart
    if wanted("playground-ideas.webp"):
        pg = browser.new_page(viewport=VIEWPORT)
        pg.goto(host_url + "/ideas")
        pg.wait_for_function("() => window.FDIP && FDIP.ready")
        pg.wait_for_timeout(450)
        save_picture(Image, pg.screenshot(), "playground-ideas.webp")
        pg.close()

    # 5. Branched user Module Circle on Home
    if wanted("module-circle.webp"):
        pg = browser.new_page(viewport=VIEWPORT)
        pg.goto(host_url + "/home")
        pg.wait_for_selector("#flower.open")
        pg.evaluate("""() => {
            const raw = JSON.parse(localStorage.getItem('playced_home_v1') || '{}');
            const mod = {
                id: 'mod-studio-kit',
                name: 'My Studio Kit',
                says: 'Faces, tools & Look',
                items: [
                    { kind: 'room', target: 'studio', label: 'Studio', note: 'Complete face' },
                    { kind: 'mode', target: 'art', label: 'Art', note: 'Paint & layers' },
                    { kind: 'mode', target: 'shapes', label: 'Shapes', note: 'Vector outlines' },
                    { kind: 'adjuster', target: 'builtin/bar.look', label: 'Look', note: 'Theme adjuster' },
                ],
            };
            raw.modules = [mod];
            raw.doors = (raw.doors || ['placer', 'calculator', 'studio', 'reports', 'playground', 'textbook', 'classroom']).concat(['mod-studio-kit']);
            localStorage.setItem('playced_home_v1', JSON.stringify(raw));
        }""")
        pg.reload()
        pg.wait_for_selector('.petal[data-room="mod-studio-kit"]')
        pg.click('.petal[data-room="mod-studio-kit"]')
        pg.wait_for_selector("#branchMeta:not([hidden])")
        pg.wait_for_timeout(550)
        save_picture(Image, pg.screenshot(), "module-circle.webp")
        pg.close()

    # 6. Ctrl+K Card Finder & 4-side Card Inspector
    if wanted("card-finder.webp"):
        pg = browser.new_page(viewport=VIEWPORT)
        pg.goto(host_url + "/home")
        pg.wait_for_selector("#flower.open")
        pg.keyboard.press("Control+k")
        pg.wait_for_selector("#tools[open]")
        pg.fill("#cardFind", "art")
        pg.wait_for_selector("#cardFindResults:not([hidden])")
        pg.wait_for_timeout(300)
        if pg.locator("#cardFindResults button:text-is('Inspect')").count():
            pg.locator("#cardFindResults button:text-is('Inspect')").first.click()
            pg.wait_for_selector("#cardInspect[open]")
            pg.wait_for_timeout(300)
        save_picture(Image, pg.screenshot(), "card-finder.webp")
        pg.close()

    # 7. Report Web with Pattern Lens open on the bees/honeycomb example
    if wanted("report-patterns.webp"):
        pg = browser.new_page(viewport=VIEWPORT)
        pg.goto(host_url + "/reports")
        pg.wait_for_selector("#examples button")
        pg.locator("#examples button").first.click()
        pg.wait_for_selector("#web")
        pg.wait_for_timeout(500)
        if pg.locator("#webLayers").count():
            pg.click("#webLayers")
            pg.wait_for_selector("#layerMode-depth", timeout=5000)
            pg.click("#layerMode-depth")
            pg.wait_for_timeout(350)
        save_picture(Image, pg.screenshot(), "report-patterns.webp")
        pg.close()

    # 8. Home with Calculator + Placer open side by side and new Home/Programs sidebar buttons
    if wanted("home-tools.webp"):
        pg = browser.new_page(viewport={"width": 1440, "height": 860})
        pg.goto(host_url + "/home")
        pg.wait_for_selector("#flower.open")
        for name in ("calculator", "placer"):
            if pg.is_visible("#dock"):
                pg.click("#dock")
            if pg.locator('.petal[data-room="%s"]' % name).count():
                pg.click('.petal[data-room="%s"]' % name)
            else:
                pg.click("#moreGo")
                pg.click('[data-tool="%s"] .go' % name)
            pg.wait_for_timeout(1200)
        pg.wait_for_timeout(500)
        save_picture(Image, pg.screenshot(), "home-tools.webp")
        pg.close()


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

            def want(name):
                return not ONLY or name in ONLY

            # 1. The main app after a sweep (two viewports racing, leader highlighted)
            if want("host-sweep.webp") or want("results-circle.webp"):
                pg = browser.new_page(viewport=VIEWPORT)
                pg.goto(host_url)
                pg.wait_for_timeout(1500)
                run_sweep(pg, "circle", 40, 2)
                save_picture(Image, pg.screenshot(), "host-sweep.webp")

                # 2. Results + analysis + slow-motion replay, circle container
                if want("results-circle.webp"):
                    pg.click("#promptActions button:has-text('See the results')")
                    pg.wait_for_timeout(900)
                    save_picture(Image, pg.screenshot(), "results-circle.webp")
                pg.close()

            # 3. Same for a hexagon container, plus the replay animation
            if want("results-hexagon.webp") or want("replay.webp"):
                pg = browser.new_page(viewport=VIEWPORT)
                pg.goto(host_url)
                pg.wait_for_timeout(1500)
                run_sweep(pg, "hexagon", 30, 1)
                pg.click("#promptActions button:has-text('See the results')")
                pg.wait_for_timeout(900)
                save_picture(Image, pg.screenshot(), "results-hexagon.webp")

                if want("replay.webp"):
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
                    frames[0].save(film, save_all=True, append_images=frames[1:], duration=durations, loop=0, quality=55, method=6)
                    print(f"  replay.webp: {os.path.getsize(film) // 1024} KB ({len(frames)} frames)")
                pg.close()

            # 4. Control Center
            if want("launcher.webp"):
                pg = browser.new_page(viewport=VIEWPORT)
                pg.goto(launcher_url)
                pg.wait_for_timeout(1800)
                save_picture(Image, pg.screenshot(), "launcher.webp")
                pg.close()

            # 5. Sandbox validating a plugin
            if want("sandbox.webp"):
                pg = browser.new_page(viewport=VIEWPORT)
                pg.goto(sandbox_url)
                pg.click("#riskSeen")
                pg.wait_for_timeout(1200)
                with open(os.path.join(ROOT, "plugins", "step3_series.js"), encoding="utf-8") as f:
                    pg.fill("#codeArea", f.read())
                pg.click("#testBtn")
                pg.wait_for_timeout(700)
                save_picture(Image, pg.screenshot(), "sandbox.webp")
                pg.close()
            if want("ask-an-ai.webp"):
                pg = browser.new_page(viewport={"width": 1000, "height": 600})
                pg.goto(sandbox_url)
                pg.click("#riskSeen")
                pg.click("#askAiBtn")
                pg.fill("#aiWish", "A button that says how long all the cuts are together.")
                pg.click("summary:has-text('See what is copied')")
                save_picture(Image, pg.screenshot(), "ask-an-ai.webp")
                pg.close()

            # 6. Pictures for the feature and known-issue lists
            if not ONLY or any(n not in {"studio-picker.webp", "studio-art.webp", "studio-art-tone.webp", "project-showcase.webp", "playground-ideas.webp", "module-circle.webp", "card-finder.webp", "report-patterns.webp", "home-tools.webp", "card-table.webp"} for n in ONLY):
                feature_and_issue_shots(browser, Image, host_url)
            if want("card-table.webp"):
                card_table_shot(browser, Image)
            v092_shots(browser, Image, host_url)

            browser.close()
    finally:
        for proc in (host, sandbox, launcher):
            stop(proc)
    print(f"Done. Images are in {os.path.relpath(OUT, ROOT)}/")


if __name__ == "__main__":
    main()
