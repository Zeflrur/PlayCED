# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for Art Studio (U.48, Contract 74) and Studio Project Showcase (U.47, Contract 75)."""
import json
import subprocess
import unittest

import fdip_host
from tests import test_news
from tests._kernel_test_util import ROOT


def run_node(script):
    out = subprocess.check_output(["node", "-e", script], cwd=ROOT, text=True)
    return json.loads(out)


class ArtShowcaseEngineTest(unittest.TestCase):
    def test_art_engine_and_work_integration(self):
        script = r"""
const fs = require("fs"), vm = require("vm"), assert = require("assert");
global.window = global;
global.FDIP = {};
vm.runInThisContext(fs.readFileSync("core/fdip_kernel.js", "utf8"));
vm.runInThisContext(fs.readFileSync("core/fdip_card.js", "utf8"));
vm.runInThisContext(fs.readFileSync("core/fdip_palette.js", "utf8"));
vm.runInThisContext(fs.readFileSync("core/fdip_table.js", "utf8"));
vm.runInThisContext(fs.readFileSync("core/fdip_work.js", "utf8"));
vm.runInThisContext(fs.readFileSync("core/fdip_art.js", "utf8"));

const A = PLAYCED_ART;
const W = PLAYCED_WORK;
const C = PLAYCED_CARD;

// Invalid inputs and SVG photo rejection
assert.strictEqual(A.read(null), null);
assert.strictEqual(A.read({ kind: "other", schemaVersion: 1 }), null);
assert.strictEqual(A.read({ kind: "playced.art", schemaVersion: 9 }), null);

let b = A.blank({ id: "art-test", title: "<script>alert(1)</script>", author: "Tester", license: "CC0-1.0" });
b = A.addLayer(b, { id: "photo-bad", kind: "photo", name: "Photo" }, true);
const afterSvg = A.setPhoto(b, "photo-bad", "data:image/svg+xml;base64,PHN2Zz4=", {}, true);
assert.strictEqual(afterSvg.layers.find(l => l.id === "photo-bad").items.length, 0, "SVG data URL rejected");
const pngUrl = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=";
const afterPng = A.setPhoto(b, "photo-bad", pngUrl, { scale: 0.5, opacity: 0.8 }, true);
assert.strictEqual(afterPng.layers.find(l => l.id === "photo-bad").items.length, 1, "PNG accepted");

// Edits, eraser, recolor, layer move, step history
b = A.addStroke(b, "paint-1", { tool: "brush", color: "token:sky", width: 8, points: [[10, 10], [40, 40]] }, true);
b = A.addStroke(b, "paint-1", { tool: "eraser", width: 6, points: [[15, 15], [30, 30]] }, true);
b = A.addLayer(b, { id: "shapes-1", kind: "shapes", name: "Shapes" }, true);
b = A.addShape(b, "shapes-1", { shape: "hexagon", cx: 100, cy: 100, r: 30, fill: "token:unit", stroke: "token:ink", strokeWidth: 2 }, true);
b = A.recolorLayer(b, "shapes-1", "token:mark", true);
assert.strictEqual(b.layers.find(l => l.id === "shapes-1").items[0].fill, "token:mark");
const reordered = A.moveLayer(b, "shapes-1", -1, true);
assert.notDeepStrictEqual(reordered.layers.map(l => l.id), b.layers.map(l => l.id));

// SVG XSS escaping and per-layer eraser mask
const svg = A.toSvg(b, name => ({ sky: "#38bdf8", unit: "#22c55e", mark: "#fbbf24", ink: "#f1f5f9", paper: "#090d16" }[name] || "#000000"));
assert(!svg.includes("<script>"), "script tag escaped in SVG");
assert(svg.includes("&lt;script&gt;"), "escaped title present");
assert(svg.includes("<mask "), "eraser produces per-layer mask");

// In-house placeholder geometry & 5 stages
const ph = A.placeholderPiece();
const core = ph.layers.find(l => l.id === "honeycomb-core");
const fillers = ph.layers.find(l => l.id === "hollow-fillers");
const paint = ph.layers.find(l => l.id === "paint-highlights");
const steps5 = A.storySteps(ph, 5);

// Palette audit with PLAYCED_PALETTE + provenance + claims
const colorMap = name => ({
  sky: "#38bdf8", unit: "#22c55e", filler: "#a855f7", mark: "#fbbf24",
  rows: "#d95926", keep: "#f87171", ink: "#f1f5f9", paper: "#090d16", best: "#38bdf8",
}[name] || "#090d16");
const pal = A.auditPalette(ph, colorMap, PLAYCED_PALETTE);
const prov = A.auditProvenance(ph);
const provBlank = A.auditProvenance(A.blank({}));

// toProcessWork passes PLAYCED_WORK.read & checks
const workRaw = A.toProcessWork(ph, { previewDataUrl: pngUrl });
const w = W.settle(W.read(workRaw));
assert(w, "process work reads cleanly");
const wFixed = W.rewrite(w, { version: "0.9.1.6" });
const srcPart = wFixed.parts.find(p => p.rule === "sources");
assert.strictEqual(wFixed.parts[0].image, pngUrl, "p1 keeps preview in image field for Cut, turn, light");
assert(wFixed.parts.some(p => p.name === "Example makeup" && p.text.includes("19-circle core")), "process work includes Example makeup part");
assert(srcPart.text.includes("PlayCED (in-house placeholder)"), "sources writer includes picture author");
assert(srcPart.text.includes("CC0-1.0"), "sources writer includes picture license");

const mk = A.describeMakeup(ph, colorMap);
assert.strictEqual(mk.layerCount, 4);
assert.strictEqual(mk.itemCount, 43);
assert.strictEqual(mk.steps.length, 5);
assert(mk.toolsUsed.includes("art.shape") && mk.toolsUsed.includes("art.brush"));
assert(mk.tokensUsed.some(t => t.ref === "token:mark" && t.resolved === "#fbbf24"));
const mkText = A.makeupNoteText(ph, colorMap);
assert(mkText.includes("Honeycomb Emblem") && mkText.includes("Container guide") && mkText.includes("Build stages (5)"));
const staleChecks = W.checks(wFixed, { artHashes: { [ph.id]: "different-hash" } });
assert(staleChecks.some(c => c.id === "art_stale"), "stale artHash raises art_stale check");

const wNoCredit = W.read(Object.assign({}, workRaw, {
  parts: workRaw.parts.map(p => p.id === "p1" ? Object.assign({}, p, { by: "", license: "" }) : p),
}));
assert(W.checks(wNoCredit).some(c => c.id === "credit"), "missing credit raises credit check");

// Standalone claimAudit matches PLAYCED_ART.auditClaims
const sampleClaims = [
  "Honeycomb uses {Layer summary Items total} drawn items.",
  "Packed circles follow Fodor (SOURCES.md).",
  "[Opinion] Clean placeholders keep releases moving.",
  "This is the greatest app on earth with zero proof.",
].join("\n");
const caArt = A.auditClaims(sampleClaims, new Set(W.numbers(w).map(n => n.key)));
const caWork = W.claimAudit(sampleClaims, w);
assert.deepStrictEqual(caArt.counts, { number: 1, source: 1, opinion: 1, unbacked: 1 });
assert.deepStrictEqual(caWork.counts, caArt.counts);

// Tool cards register & pass swapTest("art_tool", ...)
const reg = C.registry();
const installed = A.installArtToolCards(reg);
assert.strictEqual(installed.length, 14);
assert(installed.every(r => r.ok), "all 14 art_tool cards register");
const swap = reg.swapTest("art_tool", { tool: "brush" }, out => out && out.ok === true);
assert(swap && swap.ok, "art_tool passes swapTest");

console.log(JSON.stringify({
  coreCount: core.items.length,
  fillerCount: fillers.items.length,
  paintCount: paint.items.length,
  stepsLen: steps5.length,
  placeholder: ph.meta.placeholder,
  palColors: pal.colors.length,
  provOk: prov.ok,
  provBlankOk: provBlank.ok,
  hashKind: A.hashArt(ph).hashKind,
  hashCached: A.hashArt(ph) === A.hashArt(ph),
  visualSame: (() => {
    const metaOnly = JSON.parse(JSON.stringify(ph));
    metaOnly.title = "Renamed Honeycomb";
    metaOnly.meta.author = "Another Author";
    metaOnly.meta.license = "MIT";
    metaOnly.layers[0].note = "Different note";
    return A.visualKey(metaOnly).hash === A.visualKey(ph).hash;
  })(),
  visualChanged: (() => {
    const changed = JSON.parse(JSON.stringify(ph));
    changed.layers[0].opacity = 0.4;
    return A.visualKey(changed).hash !== A.visualKey(ph).hash;
  })(),
  workParts: wFixed.parts.length,
  workSteps: wFixed.steps.length,
}));
"""
        d = run_node(script)
        self.assertEqual(d["coreCount"], 19)
        self.assertEqual(d["fillerCount"], 18)
        self.assertGreaterEqual(d["paintCount"], 3)
        self.assertEqual(d["stepsLen"], 5)
        self.assertTrue(d["placeholder"])
        self.assertGreaterEqual(d["palColors"], 4)
        self.assertTrue(d["provOk"])
        self.assertFalse(d["provBlankOk"])
        self.assertEqual(d["hashKind"], "sha256")
        self.assertTrue(d["hashCached"])
        self.assertTrue(d["visualSame"])
        self.assertTrue(d["visualChanged"])
        self.assertGreaterEqual(d["workParts"], 7)
        self.assertEqual(d["workSteps"], 5)

    def test_art_q10_tools_and_ref_layers(self):
        script = r"""
const fs = require("fs"), vm = require("vm"), assert = require("assert");
global.window = global;
global.FDIP = {};
vm.runInThisContext(fs.readFileSync("core/fdip_kernel.js", "utf8"));
vm.runInThisContext(fs.readFileSync("core/fdip_art.js", "utf8"));
const A = PLAYCED_ART;
assert.deepStrictEqual(A.BRUSH_STYLES, ["solid", "soft", "wash"]);
let d = A.blank({ id: "q10-art", title: "Atmosphere" });
d = A.addStroke(d, "paint-1", { tool: "brush", style: "wash", color: "token:sky", width: 10, points: [[10, 20], [100, 40]] }, true);
d = A.addStroke(d, "paint-1", { tool: "brush", style: "soft", color: "token:mark", width: 8, points: [[20, 30], [80, 60]] }, true);
d = A.addLayer(d, { id: "shapes-q10", kind: "shapes", name: "Layout" }, true);
d = A.addShape(d, "shapes-q10", { shape: "band", x: 0, y: 0, w: 640, h: 120, fill: "token:rows", stroke: "transparent", strokeWidth: 0 }, true);
d = A.addShape(d, "shapes-q10", { shape: "arc", cx: 320, cy: 240, r: 120, startDeg: 200, endDeg: 340, stroke: "token:sky", strokeWidth: 6 }, true);
d = A.addText(d, "shapes-q10", { text: "Bold & <New>", x: 100, y: 100, size: 36, weight: "bold", color: "token:ink" }, true);
d = A.addText(d, "shapes-q10", { text: "Thin caption", x: 100, y: 140, size: 18, weight: "thin", color: "token:ink" }, true);
const corners = [[-50, -50], [50, -50], [50, 50], [-50, 50]];
d = A.setReference(d, { name: "Frame", source: "shapes", corners, sourceHash: "abc123hash" }, true);
const refLayer = d.layers.find(l => l.kind === "ref");
assert(refLayer, "ref layer created");
const recolored = A.recolorLayer(d, refLayer.id, "token:keep", true);
assert.strictEqual(recolored.layers.find(l => l.id === refLayer.id).items[0].stroke, "token:best", "ref layer protected from recolor");
const stale = A.referenceStale(d, { Frame: "different-hash" });
const clean = A.referenceStale(d, { Frame: "abc123hash" });
const svg = A.toSvg(d, n => ({ sky: "#38bdf8", mark: "#fbbf24", rows: "#d95926", ink: "#f1f5f9", best: "#38bdf8" }[n] || "#000000"));
console.log(JSON.stringify({
  styles: d.layers.find(l => l.id === "paint-1").items.map(i => i.style),
  hasDash: svg.includes('stroke-dasharray="8 6"'),
  hasArc: svg.includes(" A "),
  hasWashOp: svg.includes('stroke-opacity="0.32"'),
  hasSoftOp: svg.includes('stroke-opacity="0.62"'),
  hasEscapedText: svg.includes("Bold &amp; &lt;New&gt;") && !svg.includes("<New>"),
  hasThinWeight: svg.includes('font-weight="300"'),
  staleLen: stale.length,
  cleanLen: clean.length,
}));
"""
        res = run_node(script)
        self.assertEqual(res["styles"], ["wash", "soft"])
        self.assertTrue(res["hasDash"])
        self.assertTrue(res["hasArc"])
        self.assertTrue(res["hasWashOp"])
        self.assertTrue(res["hasSoftOp"])
        self.assertTrue(res["hasEscapedText"])
        self.assertTrue(res["hasThinWeight"])
        self.assertEqual(res["staleLen"], 1)
        self.assertEqual(res["cleanLen"], 0)

    def test_art_id_dedup_and_svg_fixes(self):
        script = r"""
const fs = require("fs"), vm = require("vm"), assert = require("assert");
global.window = global;
global.FDIP = {};
vm.runInThisContext(fs.readFileSync("core/fdip_kernel.js", "utf8"));
vm.runInThisContext(fs.readFileSync("core/fdip_art.js", "utf8"));
const A = PLAYCED_ART;
let d = A.blank({ id: "dedup-svg", title: "Dedup & SVG" });
d = A.addLayer(d, { kind: "paint", name: "Layer A" }, true);
d = A.addLayer(d, { kind: "paint", name: "Layer B" }, true);
const firstId = d.layers[1].id;
d = A.removeLayer(d, firstId, true);
d = A.addLayer(d, { kind: "paint", name: "Layer C" }, true);
const ids = d.layers.map(l => l.id);
assert.strictEqual(new Set(ids).size, ids.length, "addLayer produces unique IDs after deletion");

// setReference collision against a non-ref layer with id "ref-shapes" allocates a unique id
const sq = [[-20, -20], [20, -20], [20, 20], [-20, 20]];
d = A.addLayer(d, { id: "ref-shapes", kind: "paint", name: "Colliding Paint" }, true);
d = A.setReference(d, { name: "Ref1", source: "shapes", corners: sq, sourceHash: "h1" }, true);
d = A.setReference(d, { id: "ref-2", name: "Ref2", source: "shapes", corners: sq, sourceHash: "h2" }, true);
const r1 = d.layers.find(l => l.kind === "ref" && l.name === "Ref1");
assert(r1 && r1.id !== "ref-shapes", "setReference avoids colliding with non-ref layer");
d = A.removeLayer(d, r1.id, true);
d = A.setReference(d, { name: "Ref3", source: "shapes", corners: sq, sourceHash: "h3" }, true);
const idsAfterRef = d.layers.map(l => l.id);
assert.strictEqual(new Set(idsAfterRef).size, idsAfterRef.length, "setReference produces unique IDs after deletion");

// SVG: dominant-baseline="central", <circle> for 0..360 arc, single-point stroke dot L segment, chronological eraser mask
let s = A.blank({ id: "svg-check", title: "SVG Check" });
s = A.addStroke(s, "paint-1", { tool: "brush", color: "token:ink", width: 6, points: [[100, 100]] }, true);
s = A.addStroke(s, "paint-1", { tool: "eraser", width: 20, points: [[80, 100], [120, 100]] }, true);
s = A.addStroke(s, "paint-1", { tool: "brush", color: "token:mark", width: 6, points: [[90, 100], [110, 100]] }, true);
s = A.addLayer(s, { id: "shapes-svg", kind: "shapes", name: "Shapes" }, true);
s = A.addShape(s, "shapes-svg", { shape: "arc", cx: 300, cy: 200, r: 50, startDeg: 0, endDeg: 360, stroke: "token:sky", strokeWidth: 4 }, true);
s = A.addText(s, "shapes-svg", { text: "Center", x: 300, y: 200, size: 20, weight: "bold", color: "token:ink" }, true);
const svg = A.toSvg(s, n => ({ ink: "#f1f5f9", mark: "#fbbf24", sky: "#38bdf8" }[n] || "#000000"));
const maskMatches = svg.match(/id="artMask_[^"]+"/g) || [];
const maskedStrokeIdx = svg.indexOf('mask="url(#artMask_');
const afterEraserIdx = svg.indexOf('#fbbf24');
console.log(JSON.stringify({
  hasCentral: svg.includes('dominant-baseline="central"'),
  hasCircleArc: /<circle[^>]*cx="300"[^>]*cy="200"[^>]*r="50"/.test(svg),
  hasDotL: /M100 100 L100\.1 100/.test(svg),
  maskCount: maskMatches.length,
  afterNotWrapped: maskedStrokeIdx !== -1 && afterEraserIdx > maskedStrokeIdx && svg.indexOf('mask="url(#artMask_', afterEraserIdx - 80) === -1,
}));
"""
        res = run_node(script)
        self.assertTrue(res["hasCentral"])
        self.assertTrue(res["hasCircleArc"])
        self.assertTrue(res["hasDotL"])
        self.assertGreaterEqual(res["maskCount"], 1)
        self.assertTrue(res["afterNotWrapped"])

    def test_art_093_engine_features(self):
        script = r"""
const fs = require("fs"), vm = require("vm"), assert = require("assert");
global.window = global;
global.FDIP = {};
vm.runInThisContext(fs.readFileSync("core/fdip_kernel.js", "utf8"));
vm.runInThisContext(fs.readFileSync("core/fdip_card.js", "utf8"));
vm.runInThisContext(fs.readFileSync("core/fdip_art.js", "utf8"));
const A = PLAYCED_ART;
const cmap = n => ({ sky: "#38bdf8", unit: "#22c55e", mark: "#fbbf24", ink: "#f1f5f9", paper: "#090d16" }[n] || "#123456");

// All 14 tool cards register cleanly and pass swapTest
const reg = PLAYCED_CARD.registry();
const cards = A.installArtToolCards(reg);
assert.strictEqual(cards.length, 14);
assert(cards.every(c => c.ok));
assert(reg.swapTest("art_tool", { tool: "select" }, out => out && out.ok === true).ok);
assert(reg.swapTest("art_tool", { tool: "pen" }, out => out && out.ok === true).ok);

// Vector bezier, gradient (linear & radial), deterministic splatter & custom 8x8 stamp, lasso clip
let d = A.blank({ id: "art-093", title: "0.9.3 Features" });
const clip = [[40, 40], [200, 40], [200, 200], [40, 200]];
d = A.addStroke(d, "paint-1", { tool: "brush", texture: "splatter", seed: 42, color: "token:sky", width: 10, opacity: 0.7, weight: 1.5, clip, clipInvert: true, points: [[50, 50], [150, 100]] }, true);
d = A.addStamp(d, "paint-1", { preset: "custom", customPattern: A.PATTERN_GRIDS.honeycomb, x: 120, y: 120, size: 48, rotation: 15, opacity: 0.8, color: "token:mark", clip }, true);
d = A.addLayer(d, { id: "grad-1", kind: "gradient", name: "Sky wash" }, true);
d = A.addGradient(d, "grad-1", { mode: "linear", x0: 0, y0: 0, x1: 640, y1: 480, opacity: 0.6, stops: [{ at: 0, color: "token:sky" }, { at: 1, color: "token:paper" }] }, true);
d = A.addLayer(d, { id: "shapes-vec", kind: "shapes", name: "Vectors" }, true);
d = A.addGradient(d, "shapes-vec", { mode: "radial", x0: 320, y0: 240, x1: 480, y1: 240, opacity: 0.5, stops: [{ at: 0, color: "token:mark" }, { at: 1, color: "token:paper" }] }, true);
d = A.addBezier(d, "shapes-vec", {
  closed: true, fill: "token:unit", stroke: "token:ink", strokeWidth: 3,
  nodes: [
    { x: 100, y: 100, inX: 80, inY: 120, outX: 120, outY: 60 },
    { x: 240, y: 100, inX: 220, inY: 60, outX: 260, outY: 120 },
    { x: 170, y: 220, inX: 200, inY: 220, outX: 140, outY: 220 },
  ],
}, true);

// Duplicate and flip layer
const dupDoc = A.duplicateLayer(d, "shapes-vec", true);
assert.strictEqual(dupDoc.layers.length, d.layers.length + 1);
const flipped = A.flipLayer(d, "shapes-vec", "x", true);
const origX = d.layers.find(l => l.id === "shapes-vec").items[1].nodes[0].x;
const flipX = flipped.layers.find(l => l.id === "shapes-vec").items[1].nodes[0].x;
assert.strictEqual(flipX, d.width - origX);

// SVG exports gradients, cubic bezier, clip paths, evenodd inverted clip
const svg = A.toSvg(d, cmap);
const svgAgain = A.toSvg(d, cmap);
assert.strictEqual(svg, svgAgain, "deterministic splatter/custom SVG output");

// Tone LUT + pixel processor + histogram
const lutBright = A.toneLut({ exposure: 1, gamma: 1.2, contrast: 15, red: 10 });
const lutNeutral = A.toneLut({});
assert(lutBright.luma[100] > lutNeutral.luma[100], "exposure lifts midtones");
assert(lutBright.r[100] > lutBright.g[100], "red shift lifts red channel");

const W = 12, H = 12;
const px = new Uint8ClampedArray(W * H * 4);
for (let i = 0; i < W * H; i++) {
  px[i * 4] = 220; px[i * 4 + 1] = 40; px[i * 4 + 2] = 40; px[i * 4 + 3] = 255;
}
A.applyToneToPixels(px, W, H, { monochrome: 100, vignette: 40, sharpness: 30 }, [{ x: 6, y: 6, r: 6, strength: 0.9 }], [{ kind: "bulge", cx: 6, cy: 6, r: 5, strength: 0.6 }]);
const centerGray = px[(6 * W + 6) * 4] === px[(6 * W + 6) * 4 + 1] && px[(6 * W + 6) * 4 + 1] === px[(6 * W + 6) * 4 + 2];
const hist = A.computeHistogram(px, 32);

// Animation frames
let animDoc = A.addFrame(d, { blank: true });
animDoc = A.duplicateFrame(animDoc);
animDoc = A.setAnimation(animDoc, { fps: 12, onionPrev: 0.4, onionNext: 0.25 });
animDoc = A.selectFrame(animDoc, 0);
const frameCountBefore = animDoc.animation.frames.length;
animDoc = A.removeFrame(animDoc, 2);

console.log(JSON.stringify({
  hasLinGrad: svg.includes("<linearGradient "),
  hasRadGrad: svg.includes("<radialGradient "),
  hasBezierC: /<path[^>]*d="M\s*100 100 C/.test(svg),
  hasClipPath: svg.includes("<clipPath "),
  hasEvenOdd: svg.includes('clip-rule="evenodd"'),
  centerGray,
  histBins: hist.bins,
  histMax: hist.max,
  frameCountBefore,
  frameCountAfter: animDoc.animation.frames.length,
  animFps: animDoc.animation.fps,
  layerDupOk: dupDoc.layers.length === d.layers.length + 1,
}));
"""
        r = run_node(script)
        self.assertTrue(r["hasLinGrad"])
        self.assertTrue(r["hasRadGrad"])
        self.assertTrue(r["hasBezierC"])
        self.assertTrue(r["hasClipPath"])
        self.assertTrue(r["hasEvenOdd"])
        self.assertTrue(r["centerGray"])
        self.assertEqual(r["histBins"], 32)
        self.assertGreater(r["histMax"], 1)
        self.assertEqual(r["frameCountBefore"], 3)
        self.assertEqual(r["frameCountAfter"], 2)
        self.assertEqual(r["animFps"], 12)
        self.assertTrue(r["layerDupOk"])

    def test_094_art_studio_features(self):
        script = r"""
const fs = require("fs"), vm = require("vm"), assert = require("assert");
global.window = { FDIP: {} };
vm.runInThisContext(fs.readFileSync("core/fdip_kernel.js", "utf8"));
vm.runInThisContext(fs.readFileSync("core/fdip_card.js", "utf8"));
vm.runInThisContext(fs.readFileSync("core/fdip_art.js", "utf8"));
const A = PLAYCED_ART;
const cmap = n => ({ sky: "#38bdf8", unit: "#22c55e", mark: "#fbbf24", ink: "#f1f5f9", paper: "#090d16" }[n] || "#123456");

let d = A.blank({ id: "art-094", title: "0.9.4 Features", width: 400, height: 300 });
// True clipped lasso fill (not clamped 120px stroke)
d = A.addFill(d, "paint-1", { color: "token:sky", opacity: 0.7, tool: "brush", clip: [[20, 20], [220, 20], [220, 180], [20, 180]] }, true);
const fillItem = d.layers.find(l => l.id === "paint-1").items[0];
assert.strictEqual(fillItem.kind, "fill");
const hit = A.hitTestItem(d, "paint-1", 100, 100);
assert(hit && hit.layerId === "paint-1" && hit.index === 0);

// Variable-width tapered pressure stroke ribbon
d = A.addStroke(d, "paint-1", {
  tool: "brush", nib: "tapered", taperStart: 40, taperEnd: 60, pressureSensitive: true,
  color: "token:mark", width: 12, opacity: 1,
  points: [[30, 30, 0.3], [120, 40, 1.0], [220, 50, 0.2]]
}, true);
const stItem = d.layers.find(l => l.id === "paint-1").items[1];
assert.strictEqual(stItem.nib, "tapered");
const ribbon = A.strokeRibbonPolygon(stItem);
assert(ribbon && ribbon.length >= 6);

// 16x16 custom pattern
const pat16 = "10".repeat(128);
assert.strictEqual(A.patternGridSize("custom", pat16), 16);
d = A.addStamp(d, "paint-1", { preset: "custom", customPattern: pat16, x: 200, y: 150, size: 32, color: "token:unit" }, true);

// First-class text layer with typography & kerning
d = A.addLayer(d, { id: "txt-1", kind: "text", name: "Title" }, true);
d = A.addText(d, "txt-1", { text: "Hello\nWorld", x: 50, y: 80, font: "serif", weight: "700", italic: true, size: 28, kerning: 2.5, lineHeight: 1.3, align: "center", rotation: 10, color: "token:ink", outline: "token:paper", outlineWidth: 2 }, true);
const txtItem = d.layers.find(l => l.id === "txt-1").items[0];
const b0 = A.itemBounds(txtItem);
assert(b0 && b0.w > 0 && b0.h > 0);

// SVG exports fill/ribbon polygons, multiline text tspan, and kerning
const svg = A.toSvg(d, cmap);
assert(svg.includes("<polygon "), "fill and ribbon export as polygons");
assert(svg.includes("<text "), "text exports as SVG text");
assert(svg.includes("<tspan "), "multiline text uses tspan");
assert(svg.includes('letter-spacing="2.5px"'), "kerning exports");

// Move & transform item via Select & Edit helpers
d = A.transformItem(d, "paint-1", 0, { dx: 25, dy: 15 }, true);
assert.strictEqual(d.layers.find(l => l.id === "paint-1").items[0].clip[0][0], 45);
d = A.updateItem(d, "txt-1", 0, { text: "Updated" }, true);
assert.strictEqual(d.layers.find(l => l.id === "txt-1").items[0].text, "Updated");

// Resize canvas
const resized = A.resizeCanvas(d, 800, 600, "top-left", true);
assert.strictEqual(resized.width, 800);
assert.strictEqual(resized.height, 600);
console.log(JSON.stringify({ ok: true, fillKind: fillItem.kind, ribbonLen: ribbon.length, patSize: A.patternGridSize("custom", pat16), textUpdated: true }));
"""
        r = run_node(script)
        self.assertTrue(r["ok"])
        self.assertEqual(r["fillKind"], "fill")
        self.assertEqual(r["patSize"], 16)


class ArtShowcasePagesTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))
    setUp, tearDown = test_news.NewsPageTest.setUp, test_news.NewsPageTest.tearDown

    def test_art_studio_and_showcase_interactive(self):
        page, asked = self.page, []
        page.on("request", lambda r: asked.append(r.url))

        # Static checks: no /api/ in served HTML templates
        self.assertNotIn("/api/", fdip_host.FACES["/art"][0])
        self.assertNotIn("/api/", fdip_host.FACES["/showcase"][0])

        # Open /art (canvas-first Studio layout: left vertical rail, Tool Options initially closed)
        page.goto(self.root + "/art")
        page.wait_for_function("() => window.FDIP && FDIP.ready && FDIP.art")
        self.assertFalse(page.is_hidden("#artPlaceholderBadge"))
        self.assertTrue(page.is_hidden("#toolOptionsPane"))
        self.assertTrue(page.is_hidden("#tool-symmetry"))
        initial_hash = page.evaluate("() => FDIP.art.hash()")

        # Switch to Shape tool -> opens contextual Tool Options pane
        page.click("#tool-shape")
        page.wait_for_selector("#toolOptionsPane:not([hidden])")
        page.select_option("#shapeKind", "hexagon")
        page.focus("#artCanvas")
        page.keyboard.press("Enter")
        after_hash = page.evaluate("() => FDIP.art.hash()")
        self.assertNotEqual(after_hash, initial_hash)

        # Pin, float, and keep open
        page.click("#toolOptPin")
        self.assertEqual(page.get_attribute("#toolOptPin", "aria-pressed"), "true")
        page.click("#toolOptFloat")
        self.assertTrue(page.evaluate("() => document.getElementById('toolOptionsPane').classList.contains('floating')"))
        page.click("#toolOptFloat")
        self.assertFalse(page.evaluate("() => document.getElementById('toolOptionsPane').classList.contains('floating')"))

        # More Tools dropdown adds niche Symmetry tool to left rail
        page.click("#menuMoreTools > summary")
        page.check('#moreToolsMenu input[data-niche="symmetry"]')
        self.assertFalse(page.is_hidden("#tool-symmetry"))

        # Recolor active layer, scrub step history, audit palette, inspect art_tool cards
        page.click('.swatch[data-token="mark"]')
        page.click("#recolorLayer")
        # Brush style (inside brush options), guide (inside View menu), band & arc shapes, text tool
        page.click("#tool-brush")
        page.select_option("#brushStyle", "wash")
        page.click("#menuView > summary")
        page.select_option("#guideKind", "room")
        page.click("#menuView > summary")
        page.click("#tool-shape")
        for shp in ("band", "arc"):
            page.select_option("#shapeKind", shp)
            page.focus("#artCanvas")
            page.keyboard.press("Enter")
        page.click("#tool-text")
        page.fill("#artTextInput", "Room Vibe")
        page.select_option("#artTextWeight", "bold")
        page.focus("#artCanvas")
        page.keyboard.press("Enter")

        # Pattern stamp, Gradient apply, Pen curve, and Tone & Color live 2D graph
        page.click("#tool-pattern")
        page.focus("#artCanvas")
        page.keyboard.press("Enter")
        page.click("#tool-gradient")
        page.click("#gradApplyBtn")
        page.click("#tool-pen")
        page.focus("#artCanvas")
        page.keyboard.press("Enter")
        page.keyboard.press("ArrowRight")
        page.keyboard.press("Enter")
        page.click("#penFinishBtn")

        page.click("#dockTone > summary")
        page.fill("#tone-contrast-num", "25")
        page.dispatch_event("#tone-contrast-num", "change")
        self.assertEqual(page.input_value("#tone-contrast"), "25")
        page.click("#graphTabHist")
        tone_colors = page.evaluate("""() => {
            const c = document.getElementById('toneGraphCanvas');
            const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
            const s = new Set();
            for (let i = 0; i < d.length; i += 40) s.add((d[i]>>4)+','+(d[i+1]>>4)+','+(d[i+2]>>4));
            return s.size;
        }""")
        self.assertGreater(tone_colors, 2)

        # Animation dock adds frame, then return to Frame 1
        page.click("#dockAnim > summary")
        page.click("#animAddFrame")
        self.assertGreaterEqual(page.locator("#animFrameStrip .frameChip").count(), 2)
        page.click("#animFrameStrip .frameChip >> nth=0")

        # FDIP.addItem accepts a playced.art.ref outline, marks it read-only, and disables recolor
        added_ref = page.evaluate("""() => FDIP.addItem({
            kind: 'playced.art.ref', name: 'TestFrame', source: 'shapes',
            corners: [[-40, -30], [40, -30], [40, 30], [-40, 30]], sourceHash: 'refhash1'
        })""")
        self.assertTrue(added_ref)
        self.assertIn("read-only ref", page.inner_text("#layerList"))
        self.assertTrue(page.is_disabled("#recolorLayer"))
        page.fill("#stepScrub", "0")
        page.dispatch_event("#stepScrub", "input")
        self.assertIn("History 1/", page.inner_text("#stepLabel"))
        page.click("#dockProvenance > summary")
        page.click("#checkPaletteBtn")
        page.wait_for_selector("#auditOut .auditItem")
        page.click("#menuView > summary")
        page.click("#inspectArtCards")
        page.wait_for_selector("#artCardsSheet[open]")
        sheet_text = page.inner_text("#artCardsSheet")
        for side in ("Read:", "Adjust:", "Audit:", "Feedback:"):
            self.assertIn(side, sheet_text)
        page.click("#artCardsSheet button:text-is('Close')")

        # /art See makeup sheet + Save recipe to Notes
        page.click("#seeMakeupBtn")
        page.wait_for_selector("#artMakeupSheet[open]")
        mk_text = page.inner_text("#artMakeupSheet")
        for expected in ("Container guide", "19-circle core", "Hollow fillers", "Build tutorial"):
            self.assertIn(expected, mk_text)
        page.click("#saveMakeupNoteBtn")
        page.click("#artMakeupSheet button:text-is('Close')")
        notes_art = page.evaluate("() => JSON.parse(localStorage.getItem('playced_notes_v1') || '[]')")
        self.assertTrue(any(n.get("side") == "art" and "makeup" in n.get("text", "").lower() for n in notes_art), notes_art)

        # Open /showcase and verify dual view, split slider, claims, planned rooms, and pin
        page.goto(self.root + "/showcase")
        page.wait_for_function("() => window.FDIP && FDIP.ready")
        self.assertEqual(page.locator("#slidesStrip .stepCard").count(), 5)
        self.assertTrue(page.is_hidden("#staleBanner"))
        page.click("#toggle-art-yours")
        self.assertEqual(page.get_attribute("#toggle-art-yours", "aria-pressed"), "true")
        page.fill("#splitSlider", "50")
        page.dispatch_event("#splitSlider", "input")
        self.assertIn("50% Example / 50% Yours", page.inner_text("#splitLabel"))

        # /showcase See makeup sheet + Save recipe to Notes
        page.click("#seeMakeupBtn")
        page.wait_for_selector("#showcaseMakeupSheet[open]")
        self.assertIn("Build tutorial", page.inner_text("#showcaseMakeupSheet"))
        page.click("#saveMakeupNoteBtn")
        page.click("#showcaseMakeupSheet button:text-is('Close')")
        notes_sc = page.evaluate("() => JSON.parse(localStorage.getItem('playced_notes_v1') || '[]')")
        self.assertTrue(any(n.get("side") == "showcase" and "makeup" in n.get("text", "").lower() for n in notes_sc), notes_sc)

        # Check claim audit badges
        page.fill("#claimInput", "\n".join([
            "Uses {Emblem facts Count total} circles.",
            "Backed by SOURCES.md.",
            "[Opinion] Placeholder is clear.",
            "Unproven hype.",
        ]))
        page.dispatch_event("#claimInput", "input")
        audit_text = page.inner_text("#claimAuditOut")
        for label in ("Number", "Source", "Opinion", "Says who?"):
            self.assertIn(label, audit_text)

        # Edit artwork in localStorage to trigger staleness banner, then click Update
        page.evaluate("""() => {
            const d = JSON.parse(localStorage.getItem('playced_art_v1'));
            d.title = 'Honeycomb Edited';
            localStorage.setItem('playced_art_v1', JSON.stringify(d));
            const live = JSON.parse(localStorage.getItem('playced_art_live_v1') || '{}');
            live[d.id] = Object.assign({}, live[d.id], { hash: 'new-live-hash-9999', title: 'Honeycomb Edited' });
            localStorage.setItem('playced_art_live_v1', JSON.stringify(live));
            window.dispatchEvent(new StorageEvent('storage', { key: 'playced_art_live_v1' }));
        }""")
        page.wait_for_selector("#staleBanner:not([hidden])")
        self.assertIn("Honeycomb Edited", page.inner_text("#staleBannerText"))
        page.click("#updateTiedArt")
        self.assertTrue(page.is_hidden("#staleBanner"))

        # Honest planned frames
        self.assertIn("not built yet", page.inner_text("#frame-planned-builder").lower())
        self.assertIn("not built yet", page.inner_text("#frame-planned-makers").lower())

        # /ideas See makeup sheet + Save recipe to Notes
        page.goto(self.root + "/ideas")
        page.wait_for_function("() => window.FDIP && FDIP.ready")
        page.click("#seeIdeasMakeupBtn")
        page.wait_for_selector("#ideasMakeupSheet[open]")
        self.assertIn("circles_in_circle.json", page.inner_text("#ideasMakeupSheet"))
        page.click("#saveIdeasNoteBtn")
        page.click("#ideasMakeupSheet button:text-is('Close')")
        notes_id = page.evaluate("() => JSON.parse(localStorage.getItem('playced_notes_v1') || '[]')")
        self.assertTrue(any(n.get("side") == "ideas" and "makeup" in n.get("text", "").lower() for n in notes_id), notes_id)

        # /textbook emblem figure makeup drawer + Save to Notes
        page.goto(self.root + "/textbook#chapter=art-emblem")
        page.wait_for_selector(".figureMakeup summary")
        page.click(".figureMakeup summary")
        self.assertIn("19-circle core", page.inner_text(".figureMakeup .makeupBody"))
        page.click(".figureMakeup .makeupNoteBtn")
        notes_tb = page.evaluate("() => JSON.parse(localStorage.getItem('playced_notes_v1') || '[]')")
        self.assertTrue(any(n.get("side") == "textbook" and "honeycomb emblem" in n.get("text", "").lower() for n in notes_tb), notes_tb)

        # Responsive 390x800 checks
        page.set_viewport_size({"width": 390, "height": 800})
        for path in ("/art", "/showcase"):
            page.goto(self.root + path)
            page.wait_for_function("() => window.FDIP && FDIP.ready")
            overflow = page.evaluate("() => document.documentElement.scrollWidth")
            self.assertLessEqual(overflow, 390, f"{path} overflowed horizontally: {overflow}")

        # Network hygiene on /art, /showcase, /ideas, /textbook before visiting /home (which fetches /api/house)
        self.assertTrue(all(u.startswith((self.root, "data:")) for u in asked), asked)
        self.assertFalse(any("/api/" in u for u in asked), asked)

        # Home + / Ctrl+K discoverability
        page.set_viewport_size({"width": 1280, "height": 720})
        page.goto(self.root + "/home")
        page.wait_for_selector("#flower.open")
        page.keyboard.press("Control+k")
        page.wait_for_selector("#tools[open]")
        page.wait_for_selector('#tools [data-tool="paint"]')
        page.wait_for_selector('#tools [data-tool="job"]')
        page.click("#toolsShut")

        self.assertTrue(all(u.startswith((self.root, "data:")) for u in asked), asked)
        self.assertEqual(self.errors, [])

    def test_q10_pixel_parity_and_open_fresh(self):
        page = self.page
        page.goto(self.root + "/art")
        page.wait_for_function("() => window.FDIP && FDIP.ready && FDIP.art")
        # Reset to a fresh canvas via FDIP.openProject({ fresh: true })
        fresh_ok = page.evaluate("() => FDIP.openProject({ fresh: true })")
        self.assertTrue(fresh_ok)
        # Seed a Q10 doc with band, arc, text, and ref (no honeycomb shapes)
        q10_seed = run_node(r"""
const fs = require("fs"), vm = require("vm");
global.window = global; global.FDIP = {};
vm.runInThisContext(fs.readFileSync("core/fdip_kernel.js", "utf8"));
vm.runInThisContext(fs.readFileSync("core/fdip_art.js", "utf8"));
const A = PLAYCED_ART;
let d = A.blank({ id: "q10-pixel", title: "Q10 Pixel Parity" });
d = A.addLayer(d, { id: "layout-q10", kind: "shapes", name: "Layout" }, true);
d = A.addShape(d, "layout-q10", { shape: "band", x: 0, y: 0, w: 640, h: 140, fill: "token:sky", stroke: "transparent", strokeWidth: 0 }, true);
d = A.addShape(d, "layout-q10", { shape: "arc", cx: 320, cy: 260, r: 100, startDeg: 0, endDeg: 360, stroke: "token:mark", strokeWidth: 10 }, true);
d = A.addText(d, "layout-q10", { text: "PlayCED Q10", x: 320, y: 260, size: 32, weight: "bold", color: "token:ink" }, true);
d = A.setReference(d, { name: "RefBox", source: "shapes", corners: [[-80, -60], [80, -60], [80, 60], [-80, 60]], sourceHash: "pxhash1" }, true);
d.meta = Object.assign({}, d.meta || {}, { placeholder: false });
console.log(JSON.stringify({ doc: d, hash: A.hashArt(d).hash }));
""")
        page.evaluate("""seed => {
            localStorage.setItem('playced_art_v1', JSON.stringify(seed.doc));
            localStorage.setItem('playced_art_live_v1', JSON.stringify({ [seed.doc.id]: { id: seed.doc.id, title: seed.doc.title, hash: seed.hash, updatedAt: Date.now() } }));
        }""", q10_seed)
        # Reload /art so it reads our Q10 doc and verify non-background pixels > 0
        page.goto(self.root + "/art")
        page.wait_for_function("() => window.FDIP && FDIP.ready && FDIP.art")
        count_var = """id => {
            const c = document.getElementById(id);
            const ctx = c.getContext('2d');
            const data = ctx.getImageData(0, 0, c.width, c.height).data;
            const samples = new Set();
            for (let i = 0; i < data.length; i += 64) {
                samples.add((data[i] >> 3) + ',' + (data[i+1] >> 3) + ',' + (data[i+2] >> 3));
            }
            return samples.size;
        }"""
        art_colors = page.evaluate(count_var, "artCanvas")
        self.assertGreater(art_colors, 2, f"/art canvas rendered flat color only: {art_colors}")

        # Open /showcase and verify both #adThumb and #compareCanvas render Q10 layers (not blank)
        page.goto(self.root + "/showcase")
        page.wait_for_function("() => window.FDIP && FDIP.ready")
        page.click("#toggle-art-yours")
        page.wait_for_timeout(150)
        thumb_colors = page.evaluate(count_var, "adThumb")
        cmp_colors = page.evaluate(count_var, "compareCanvas")
        self.assertGreater(thumb_colors, 2, f"/showcase #adThumb rendered flat color only: {thumb_colors}")
        self.assertGreater(cmp_colors, 2, f"/showcase #compareCanvas rendered flat color only: {cmp_colors}")
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
