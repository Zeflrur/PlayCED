// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Pure layered artwork, provenance, palette audit, honest claim checking, and process-slide generation for Art Studio and Project Showcase (U.48, U.47, Contracts 74-75).

// ==== ART BEGIN ====
const PLAYCED_ART = (() => {
  "use strict";
  const SCHEMA_VERSION = 1;
  const KIND = "playced.art";
  const LIMITS = Object.freeze({
    layers: 16,
    items: 400,
    points: 800,
    steps: 60,
    photoBytes: 6000000,
    minDim: 64,
    maxDim: 2048,
  });
  const COLOR_TOKENS = Object.freeze([
    "sky", "unit", "filler", "mark", "rows", "keep",
    "ink", "paper", "card", "best", "leaf", "warn",
  ]);
  const LAYER_KINDS = Object.freeze(["paint", "shapes", "text", "photo", "ref", "gradient"]);
  const BLEND_MODES = Object.freeze(["source-over", "multiply", "screen", "overlay", "soft-light", "darken", "lighten"]);
  const TEXTURE_PRESETS = Object.freeze(["none", "splatter", "stipple", "hatch", "crosshatch", "dots", "honeycomb", "grain", "custom"]);
  const SHAPE_KINDS = Object.freeze(["circle", "hexagon", "rect", "star", "polygon", "band", "arc"]);
  const BRUSH_STYLES = Object.freeze(["solid", "soft", "wash"]);
  const NIB_KINDS = Object.freeze(["round", "tapered", "calligraphy", "flat"]);
  const WARP_KINDS = Object.freeze(["bulge", "pinch", "swirl"]);
  const FONT_STACKS = Object.freeze({
    sans: 'system-ui, -apple-system, "Segoe UI", sans-serif',
    serif: 'Georgia, "Times New Roman", serif',
    mono: 'ui-monospace, SFMono-Regular, Menlo, monospace',
    display: '"Trebuchet MS", "Segoe UI", system-ui, sans-serif',
    hand: '"Brush Script MT", "Segoe Print", "Bradley Hand", cursive',
    condensed: '"Arial Narrow", "Liberation Sans Narrow", "Helvetica Neue", sans-serif',
    slab: 'Rockwell, "Courier New", Georgia, serif',
  });
  const TEXT_WEIGHTS = Object.freeze({
    thin: "300",
    regular: "400",
    semibold: "600",
    bold: "700",
    black: "900",
  });
  const HEX_RE = /^#[0-9a-f]{6}$/i;
  const PHOTO_RE = /^data:image\/(png|webp|jpeg);base64,[A-Za-z0-9+/=]+$/;
  const ID_RE = /^[a-z][a-z0-9_-]{1,63}$/;
  const PAT_RE = /^(?:[01]{64}|[01]{256})$/;

  const DEFAULT_CURVE = Object.freeze([
    Object.freeze([0, 0]),
    Object.freeze([0.25, 0.25]),
    Object.freeze([0.5, 0.5]),
    Object.freeze([0.75, 0.75]),
    Object.freeze([1, 1]),
  ]);

  const DEFAULT_TONE = Object.freeze({
    exposure: 0,
    gamma: 1,
    contrast: 0,
    highlights: 0,
    shadows: 0,
    whites: 0,
    blacks: 0,
    clarity: 0,
    sharpness: 0,
    saturation: 0,
    red: 0,
    green: 0,
    blue: 0,
    monochrome: 0,
    vignette: 0,
    redeyeAuto: 0,
    curve: DEFAULT_CURVE,
  });

  const TONE_PRESETS = Object.freeze({
    neutral: Object.freeze({}),
    vivid: Object.freeze({ exposure: 0.15, contrast: 18, clarity: 22, saturation: 28, whites: 10, blacks: -8 }),
    warm_film: Object.freeze({ exposure: 0.1, gamma: 1.05, contrast: 10, highlights: -14, shadows: 18, red: 16, green: 6, blue: -14, vignette: 24, saturation: -8 }),
    monochrome_high: Object.freeze({ monochrome: 100, contrast: 36, clarity: 30, highlights: 12, shadows: -12, whites: 16, blacks: -18, vignette: 22 }),
    moody: Object.freeze({ exposure: -0.25, gamma: 0.92, contrast: 22, highlights: -24, shadows: -12, clarity: 20, saturation: -20, blue: 12, vignette: 42 }),
  });

  // Built-in 8x8 binary pattern templates (64 chars of 0/1) for custom pattern editing.
  const PATTERN_GRIDS = Object.freeze({
    splatter:  "0100001000010000000010001000010000100001000000100101000000001000",
    stipple:   "1000100000100000000001001000000100010000010000100000100000100001",
    hatch:     "1000100001000100001000100001000110001000010001000010001000010001",
    crosshatch:"1000100101001010001001000001100010010001010001000010010001001000",
    dots:      "0000000001100110011001100000000000000000011001100110011000000000",
    honeycomb: "0110011010011001100110010110011000110011110011001100110000110011",
    grain:     "1010010101001010100101010010100101010010101001000100101110010010",
    checker:   "1100110011001100001100110011001111001100110011000011001100110011",
  });

  const TOOL_CARDS = Object.freeze([
    Object.freeze({
      cardSchemaVersion: 1,
      id: "art.select",
      kind: "art_tool",
      title: "Select & Edit",
      origin: "builtin",
      asks: "click or drag an item, anchor node, Bezier handle, or lasso region",
      does: "selects, moves, scales, rotates, flips, or reshapes vector nodes, shapes, text, and selections",
      gives: "updated editable geometry without redrawing",
      needs: Object.freeze([]),
      touches: Object.freeze([]),
      shows: "art",
      check: Object.freeze({ input: Object.freeze({ tool: "select" }), expected: Object.freeze({ tool: "select", ok: true }) }),
    }),
    Object.freeze({
      cardSchemaVersion: 1,
      id: "art.brush",
      kind: "art_tool",
      title: "Brush",
      origin: "builtin",
      asks: "pointer or keyboard points, color, width, opacity, weight, pressure, nib, taper, texture",
      does: "adds a smooth, tapered, pressure-sensitive, or textured painted stroke to the active paint layer",
      gives: "a painted stroke recorded in the undo and slide history",
      needs: Object.freeze([]),
      touches: Object.freeze([]),
      shows: "art",
      check: Object.freeze({ input: Object.freeze({ tool: "brush" }), expected: Object.freeze({ tool: "brush", ok: true }) }),
    }),
    Object.freeze({
      cardSchemaVersion: 1,
      id: "art.pattern",
      kind: "art_tool",
      title: "Pattern & Stamp",
      origin: "builtin",
      asks: "preset or custom 8x8 pattern, position, size, rotation, opacity, color",
      does: "stamps or paints deterministic splatter, hatch, dot, honeycomb, or custom textures",
      gives: "a repeatable texture mark in Canvas and SVG exports",
      needs: Object.freeze([]),
      touches: Object.freeze([]),
      shows: "art",
      check: Object.freeze({ input: Object.freeze({ tool: "pattern" }), expected: Object.freeze({ tool: "pattern", ok: true }) }),
    }),
    Object.freeze({
      cardSchemaVersion: 1,
      id: "art.shape",
      kind: "art_tool",
      title: "Shape",
      origin: "builtin",
      asks: "shape kind, position, size, fill and stroke colors",
      does: "adds a clean geometric shape to the active shapes layer",
      gives: "a scalable shape that stays sharp in PNG and SVG exports",
      needs: Object.freeze([]),
      touches: Object.freeze([]),
      shows: "art",
      check: Object.freeze({ input: Object.freeze({ tool: "shape" }), expected: Object.freeze({ tool: "shape", ok: true }) }),
    }),
    Object.freeze({
      cardSchemaVersion: 1,
      id: "art.pen",
      kind: "art_tool",
      title: "Pen (Vector)",
      origin: "builtin",
      asks: "anchor nodes with optional bend handles, closed flag, fill and stroke",
      does: "builds an editable cubic Bezier vector path on the active shapes layer",
      gives: "a smooth bendable vector curve in Canvas and SVG exports",
      needs: Object.freeze([]),
      touches: Object.freeze([]),
      shows: "art",
      check: Object.freeze({ input: Object.freeze({ tool: "pen" }), expected: Object.freeze({ tool: "pen", ok: true }) }),
    }),
    Object.freeze({
      cardSchemaVersion: 1,
      id: "art.lasso",
      kind: "art_tool",
      title: "Lasso Select",
      origin: "builtin",
      asks: "freehand, rectangle, or ellipse region on the canvas",
      does: "selects an area to clip painting, fill, erase inside, invert, or convert to a shape",
      gives: "a non-destructive polygon clip region for canvas edits",
      needs: Object.freeze([]),
      touches: Object.freeze([]),
      shows: "art",
      check: Object.freeze({ input: Object.freeze({ tool: "lasso" }), expected: Object.freeze({ tool: "lasso", ok: true }) }),
    }),
    Object.freeze({
      cardSchemaVersion: 1,
      id: "art.gradient",
      kind: "art_tool",
      title: "Gradient",
      origin: "builtin",
      asks: "linear or radial direction, start/end colors, opacity, optional clip",
      does: "adds a smooth vector gradient layer or item with color stops",
      gives: "an editable linear or radial gradient in Canvas and SVG exports",
      needs: Object.freeze([]),
      touches: Object.freeze([]),
      shows: "art",
      check: Object.freeze({ input: Object.freeze({ tool: "gradient" }), expected: Object.freeze({ tool: "gradient", ok: true }) }),
    }),
    Object.freeze({
      cardSchemaVersion: 1,
      id: "art.eraser",
      kind: "art_tool",
      title: "Eraser",
      origin: "builtin",
      asks: "pointer path and width",
      does: "carves transparency out of only the active paint layer",
      gives: "a non-destructive eraser stroke recorded in history",
      needs: Object.freeze([]),
      touches: Object.freeze([]),
      shows: "art",
      check: Object.freeze({ input: Object.freeze({ tool: "eraser" }), expected: Object.freeze({ tool: "eraser", ok: true }) }),
    }),
    Object.freeze({
      cardSchemaVersion: 1,
      id: "art.photo",
      kind: "art_tool",
      title: "Photo layer",
      origin: "builtin",
      asks: "PNG, JPEG or WebP photo data URL and optional edit numbers",
      does: "stores a reference photo on its own layer without altering it",
      gives: "a trace-under or background photo layer (SVG rejected)",
      needs: Object.freeze([]),
      touches: Object.freeze([]),
      shows: "art",
      check: Object.freeze({ input: Object.freeze({ tool: "photo" }), expected: Object.freeze({ tool: "photo", ok: true }) }),
    }),
    Object.freeze({
      cardSchemaVersion: 1,
      id: "art.text",
      kind: "art_tool",
      title: "Text",
      origin: "builtin",
      asks: "words, position, size, bold or thin weight, and color",
      does: "stamps an editable vector text label onto the active shapes layer",
      gives: "crisp bold or thin typography in Canvas and SVG exports",
      needs: Object.freeze([]),
      touches: Object.freeze([]),
      shows: "art",
      check: Object.freeze({ input: Object.freeze({ tool: "text" }), expected: Object.freeze({ tool: "text", ok: true }) }),
    }),
    Object.freeze({
      cardSchemaVersion: 1,
      id: "art.symmetry",
      kind: "art_tool",
      title: "Symmetry",
      origin: "builtin",
      asks: "pointer path, mirror/radial fold count, color, width",
      does: "mirrors brush strokes live across X, Y, quad, or 6/8-way radial axes",
      gives: "balanced mandala or bilateral strokes on the active paint layer",
      needs: Object.freeze([]),
      touches: Object.freeze([]),
      shows: "art",
      check: Object.freeze({ input: Object.freeze({ tool: "symmetry" }), expected: Object.freeze({ tool: "symmetry", ok: true }) }),
    }),
    Object.freeze({
      cardSchemaVersion: 1,
      id: "art.morph",
      kind: "art_tool",
      title: "Photo Morph",
      origin: "builtin",
      asks: "bulge, pinch, or swirl mode, center, radius, strength",
      does: "applies a non-destructive local warp field to the active layer",
      gives: "a reversible warp recorded on the layer without altering source items",
      needs: Object.freeze([]),
      touches: Object.freeze([]),
      shows: "art",
      check: Object.freeze({ input: Object.freeze({ tool: "morph" }), expected: Object.freeze({ tool: "morph", ok: true }) }),
    }),
    Object.freeze({
      cardSchemaVersion: 1,
      id: "art.redeye",
      kind: "art_tool",
      title: "Red-Eye Fix",
      origin: "builtin",
      asks: "spot center, radius, strength on the active layer",
      does: "desaturates excessive red glare inside a chosen spot non-destructively",
      gives: "a reversible red-eye correction stored on the layer",
      needs: Object.freeze([]),
      touches: Object.freeze([]),
      shows: "art",
      check: Object.freeze({ input: Object.freeze({ tool: "redeye" }), expected: Object.freeze({ tool: "redeye", ok: true }) }),
    }),
    Object.freeze({
      cardSchemaVersion: 1,
      id: "art.eyedropper",
      kind: "art_tool",
      title: "Eyedropper",
      origin: "builtin",
      asks: "canvas coordinate",
      does: "samples the exact visible pixel color directly from the canvas",
      gives: "a hex color ready for brushes, shapes, gradients, or stamps",
      needs: Object.freeze([]),
      touches: Object.freeze([]),
      shows: "art",
      check: Object.freeze({ input: Object.freeze({ tool: "eyedropper" }), expected: Object.freeze({ tool: "eyedropper", ok: true }) }),
    }),
  ]);

  const plain = o => !!o && typeof o === "object" && !Array.isArray(o);
  const num = (v, lo, hi, fallback) => {
    const n = typeof v === "number" && Number.isFinite(v) ? v : fallback;
    return Math.max(lo, Math.min(hi, n));
  };
  const cleanLine = (v, max) => typeof v === "string"
    ? v.replace(/[\u0000-\u001f\u007f]+/g, " ").replace(/\s+/g, " ").trim().slice(0, max)
    : "";
  const cleanText = (v, max) => typeof v === "string"
    ? v.replace(/\r\n?/g, "\n").replace(/[\u0000-\u0008\u000b-\u001f\u007f]+/g, " ").slice(0, max)
    : "";
  const clone = v => JSON.parse(JSON.stringify(v));
  const round2 = v => Math.round(v * 100) / 100;

  function escXml(s) {
    return String(s === undefined || s === null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&apos;");
  }

  function isColorRef(val) {
    if (typeof val !== "string") return false;
    if (val === "transparent") return true;
    if (val.startsWith("token:")) return COLOR_TOKENS.includes(val.slice(6));
    return HEX_RE.test(val);
  }

  function cleanColor(val, fallback) {
    if (isColorRef(val)) return val.startsWith("token:") || val === "transparent" ? val : val.toLowerCase();
    return fallback || "token:sky";
  }

  function resolveColor(ref, colorFn) {
    const pick = name => (typeof colorFn === "function" ? String(colorFn(name) || "") : "");
    if (ref === "transparent") return "none";
    if (typeof ref === "string" && ref.startsWith("token:")) {
      const got = pick(ref.slice(6));
      if (got) return got;
    }
    if (typeof ref === "string" && HEX_RE.test(ref)) return ref.toLowerCase();
    return pick("sky") || "currentColor";
  }

  function cleanPoints(raw, allowPressure) {
    if (!Array.isArray(raw)) return [];
    const out = [];
    for (let i = 0; i < raw.length && out.length < LIMITS.points; i++) {
      const p = raw[i];
      if (Array.isArray(p) && p.length >= 2 && Number.isFinite(p[0]) && Number.isFinite(p[1])) {
        if (allowPressure && p.length >= 3 && Number.isFinite(p[2])) {
          out.push([round2(p[0]), round2(p[1]), round2(num(p[2], 0.05, 1.5, 1))]);
        } else {
          out.push([round2(p[0]), round2(p[1])]);
        }
      }
    }
    return out;
  }

  function mulberry32(seed) {
    let a = (Number(seed) >>> 0) || 1;
    return () => {
      a = (a + 0x6D2B79F5) >>> 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function cleanPattern(val) {
    return typeof val === "string" && PAT_RE.test(val) ? val : "";
  }

  function cleanCurve(raw) {
    if (!Array.isArray(raw) || raw.length < 2) {
      return DEFAULT_CURVE.map(p => [p[0], p[1]]);
    }
    const pts = [];
    for (let i = 0; i < raw.length && pts.length < 7; i++) {
      const p = raw[i];
      if (Array.isArray(p) && p.length >= 2 && Number.isFinite(p[0]) && Number.isFinite(p[1])) {
        pts.push([round2(num(p[0], 0, 1, 0)), round2(num(p[1], 0, 1, 0))]);
      }
    }
    if (pts.length < 2) return DEFAULT_CURVE.map(p => [p[0], p[1]]);
    pts.sort((a, b) => a[0] - b[0]);
    pts[0][0] = 0;
    pts[pts.length - 1][0] = 1;
    return pts;
  }

  function cleanTone(raw) {
    const r = plain(raw) ? raw : {};
    return {
      exposure: round2(num(r.exposure, -2, 2, 0)),
      gamma: round2(num(r.gamma, 0.2, 3, 1)),
      contrast: Math.round(num(r.contrast, -100, 100, 0)),
      highlights: Math.round(num(r.highlights, -100, 100, 0)),
      shadows: Math.round(num(r.shadows, -100, 100, 0)),
      whites: Math.round(num(r.whites, -100, 100, 0)),
      blacks: Math.round(num(r.blacks, -100, 100, 0)),
      clarity: Math.round(num(r.clarity, -100, 100, 0)),
      sharpness: Math.round(num(r.sharpness, 0, 100, 0)),
      saturation: Math.round(num(r.saturation, -100, 100, 0)),
      red: Math.round(num(r.red, -100, 100, 0)),
      green: Math.round(num(r.green, -100, 100, 0)),
      blue: Math.round(num(r.blue, -100, 100, 0)),
      monochrome: Math.round(num(r.monochrome, 0, 100, 0)),
      vignette: Math.round(num(r.vignette, -100, 100, 0)),
      redeyeAuto: Math.round(num(r.redeyeAuto, 0, 100, 0)),
      curve: cleanCurve(r.curve),
    };
  }

  function hasToneChanges(tone) {
    if (!plain(tone)) return false;
    const t = cleanTone(tone);
    if (
      t.exposure !== 0 || t.gamma !== 1 || t.contrast !== 0 ||
      t.highlights !== 0 || t.shadows !== 0 || t.whites !== 0 || t.blacks !== 0 ||
      t.clarity !== 0 || t.sharpness !== 0 || t.saturation !== 0 ||
      t.red !== 0 || t.green !== 0 || t.blue !== 0 ||
      t.monochrome !== 0 || t.vignette !== 0 || t.redeyeAuto !== 0
    ) return true;
    return t.curve.some(([x, y]) => Math.abs(x - y) > 0.005);
  }

  function cleanWarps(raw) {
    if (!Array.isArray(raw)) return [];
    const out = [];
    for (let i = 0; i < raw.length && out.length < 24; i++) {
      const w = raw[i];
      if (!plain(w) || !WARP_KINDS.includes(w.kind)) continue;
      out.push({
        kind: w.kind,
        cx: round2(num(w.cx, -4096, 4096, 320)),
        cy: round2(num(w.cy, -4096, 4096, 240)),
        r: round2(num(w.r, 8, 2048, 80)),
        strength: round2(num(w.strength, -1, 1, 0.45)),
      });
    }
    return out;
  }

  function cleanRedeyes(raw) {
    if (!Array.isArray(raw)) return [];
    const out = [];
    for (let i = 0; i < raw.length && out.length < 32; i++) {
      const re = raw[i];
      if (!plain(re) || !Number.isFinite(re.x) || !Number.isFinite(re.y)) continue;
      out.push({
        x: round2(num(re.x, -4096, 4096, 0)),
        y: round2(num(re.y, -4096, 4096, 0)),
        r: round2(num(re.r, 2, 240, 14)),
        strength: round2(num(re.strength, 0, 1, 0.85)),
      });
    }
    return out;
  }

  function hasLayerEffects(layer) {
    if (!plain(layer)) return false;
    return hasToneChanges(layer.tone)
      || (Array.isArray(layer.warps) && layer.warps.length > 0)
      || (Array.isArray(layer.redeyes) && layer.redeyes.length > 0)
      || (plain(layer.tone) && layer.tone.redeyeAuto > 0);
  }

  function cleanClip(raw) {
    if (!Array.isArray(raw) || raw.length < 3) return null;
    const pts = cleanPoints(raw);
    return pts.length >= 3 ? pts : null;
  }

  function cleanItem(raw, layerKind) {
    if (!plain(raw)) return null;
    if (raw.kind === "fill") {
      const tool = raw.tool === "eraser" ? "eraser" : "brush";
      const item = {
        kind: "fill",
        tool,
        color: tool === "eraser" ? "transparent" : cleanColor(raw.color, "token:sky"),
        opacity: round2(num(raw.opacity, 0.05, 1, 1)),
      };
      const clip = cleanClip(raw.clip);
      if (clip) {
        item.clip = clip;
        item.clipInvert = raw.clipInvert === true;
      }
      return item;
    }
    if (raw.kind === "stamp" || (layerKind === "paint" && raw.preset && !raw.points)) {
      const preset = TEXTURE_PRESETS.includes(raw.preset) && raw.preset !== "none" ? raw.preset : "splatter";
      if (!Number.isFinite(raw.x) || !Number.isFinite(raw.y)) return null;
      const item = {
        kind: "stamp",
        preset,
        x: round2(num(raw.x, -4096, 4096, 320)),
        y: round2(num(raw.y, -4096, 4096, 240)),
        size: round2(num(raw.size, 6, 400, 48)),
        rotation: round2(num(raw.rotation, -360, 360, 0)),
        opacity: round2(num(raw.opacity, 0.05, 1, 1)),
        color: cleanColor(raw.color, "token:sky"),
        customPattern: cleanPattern(raw.customPattern),
        seed: (Number(raw.seed) >>> 0) || 1,
      };
      const clip = cleanClip(raw.clip);
      if (clip) {
        item.clip = clip;
        item.clipInvert = raw.clipInvert === true;
      }
      return item;
    }
    if (raw.kind === "gradient" || layerKind === "gradient") {
      const mode = raw.mode === "radial" ? "radial" : "linear";
      const rawStops = Array.isArray(raw.stops) ? raw.stops : [];
      const stops = [];
      for (let i = 0; i < rawStops.length && stops.length < 6; i++) {
        const s = rawStops[i];
        if (!plain(s)) continue;
        stops.push({ at: round2(num(s.at, 0, 1, i / Math.max(1, rawStops.length - 1))), color: cleanColor(s.color, "token:sky") });
      }
      if (stops.length < 2) {
        stops.splice(0, stops.length, { at: 0, color: cleanColor(raw.startColor, "token:sky") }, { at: 1, color: cleanColor(raw.endColor, "token:mark") });
      }
      stops.sort((a, b) => a.at - b.at);
      const item = {
        kind: "gradient",
        mode,
        x0: round2(num(raw.x0, -4096, 4096, 0)),
        y0: round2(num(raw.y0, -4096, 4096, 0)),
        x1: round2(num(raw.x1, -4096, 4096, 640)),
        y1: round2(num(raw.y1, -4096, 4096, 480)),
        stops,
        opacity: round2(num(raw.opacity, 0.05, 1, 1)),
      };
      const clip = cleanClip(raw.clip);
      if (clip) {
        item.clip = clip;
        item.clipInvert = raw.clipInvert === true;
      }
      return item;
    }
    if (raw.kind === "bezier") {
      const rawNodes = Array.isArray(raw.nodes) ? raw.nodes : [];
      const nodes = [];
      for (let i = 0; i < rawNodes.length && nodes.length < LIMITS.points; i++) {
        const n = rawNodes[i];
        if (!plain(n) || !Number.isFinite(n.x) || !Number.isFinite(n.y)) continue;
        const x = round2(num(n.x, -4096, 4096, 0));
        const y = round2(num(n.y, -4096, 4096, 0));
        nodes.push({
          x,
          y,
          inX: Number.isFinite(n.inX) ? round2(num(n.inX, -4096, 4096, x)) : x,
          inY: Number.isFinite(n.inY) ? round2(num(n.inY, -4096, 4096, y)) : y,
          outX: Number.isFinite(n.outX) ? round2(num(n.outX, -4096, 4096, x)) : x,
          outY: Number.isFinite(n.outY) ? round2(num(n.outY, -4096, 4096, y)) : y,
        });
      }
      if (nodes.length < 2) return null;
      return {
        kind: "bezier",
        closed: raw.closed === true,
        nodes,
        fill: cleanColor(raw.fill, "transparent"),
        stroke: cleanColor(raw.stroke, "token:sky"),
        strokeWidth: num(raw.strokeWidth, 0, 40, 3),
      };
    }
    if (layerKind === "paint" || raw.tool === "brush" || raw.tool === "eraser") {
      const tool = raw.tool === "eraser" ? "eraser" : "brush";
      const pts = cleanPoints(raw.points, true);
      if (!pts.length) return null;
      const soft = num(raw.soft, 0, 1, 0);
      const style = tool === "eraser"
        ? "solid"
        : (BRUSH_STYLES.includes(raw.style) ? raw.style : (soft > 0.35 ? "soft" : "solid"));
      const item = {
        kind: "stroke",
        tool,
        style,
        color: tool === "eraser" ? "transparent" : cleanColor(raw.color, "token:sky"),
        width: num(raw.width, 1, 120, 8),
        soft,
        points: pts,
      };
      if (raw.opacity !== undefined) item.opacity = round2(num(raw.opacity, 0.05, 1, 1));
      if (raw.weight !== undefined) item.weight = round2(num(raw.weight, 0.2, 2, 1));
      if (tool !== "eraser" && raw.taperStart !== undefined && num(raw.taperStart, 0, 100, 0) > 0) {
        item.taperStart = round2(num(raw.taperStart, 0, 100, 0));
      }
      if (tool !== "eraser" && raw.taperEnd !== undefined && num(raw.taperEnd, 0, 100, 0) > 0) {
        item.taperEnd = round2(num(raw.taperEnd, 0, 100, 0));
      }
      if (tool !== "eraser" && raw.pressureSensitive === true) {
        item.pressureSensitive = true;
      }
      if (tool !== "eraser" && NIB_KINDS.includes(raw.nib) && raw.nib !== "round") {
        item.nib = raw.nib;
      }
      if (tool !== "eraser" && TEXTURE_PRESETS.includes(raw.texture) && raw.texture !== "none") {
        item.texture = raw.texture;
        item.seed = (Number(raw.seed) >>> 0) || 1;
        const pat = cleanPattern(raw.customPattern);
        if (pat) item.customPattern = pat;
      }
      const clip = cleanClip(raw.clip);
      if (clip) {
        item.clip = clip;
        item.clipInvert = raw.clipInvert === true;
      }
      return item;
    }
    if (layerKind === "ref" || raw.kind === "ref") {
      const corners = cleanPoints(raw.corners);
      if (corners.length < 3) return null;
      return {
        kind: "ref",
        name: cleanLine(raw.name, 80) || "Reference outline",
        source: cleanLine(raw.source, 60) || "shapes",
        corners,
        sourceHash: cleanLine(raw.sourceHash, 128),
        stroke: cleanColor(raw.stroke, "token:best"),
        strokeWidth: num(raw.strokeWidth, 1, 16, 2),
      };
    }
    if (layerKind === "photo" || raw.kind === "photo") {
      const src = typeof raw.src === "string" && raw.src.length <= LIMITS.photoBytes && PHOTO_RE.test(raw.src)
        ? raw.src
        : "";
      if (!src) return null;
      const edit = plain(raw.edit) ? {
        x: num(raw.edit.x, -4096, 4096, 0),
        y: num(raw.edit.y, -4096, 4096, 0),
        scale: num(raw.edit.scale, 0.05, 10, 1),
        opacity: num(raw.edit.opacity, 0, 1, 1),
      } : { x: 0, y: 0, scale: 1, opacity: 1 };
      return { kind: "photo", src, edit };
    }
    if (raw.kind === "text" || layerKind === "text") {
      const text = cleanText(raw.text, 400).replace(/\n+$/g, "");
      if (!text.trim()) return null;
      const weight = Object.prototype.hasOwnProperty.call(TEXT_WEIGHTS, raw.weight) ? raw.weight : "bold";
      const item = {
        kind: "text",
        text,
        x: round2(num(raw.x, -4096, 4096, 320)),
        y: round2(num(raw.y, -4096, 4096, 240)),
        size: round2(num(raw.size, 8, 180, 32)),
        weight,
        color: cleanColor(raw.color, "token:ink"),
      };
      if (raw.font && Object.prototype.hasOwnProperty.call(FONT_STACKS, raw.font) && raw.font !== "sans") {
        item.font = raw.font;
      }
      if (raw.italic === true) item.italic = true;
      const kerning = round2(num(raw.kerning, -4, 24, 0));
      if (kerning !== 0) item.kerning = kerning;
      const lineHeight = round2(num(raw.lineHeight, 0.9, 2.4, 1.25));
      if (lineHeight !== 1.25) item.lineHeight = lineHeight;
      if (raw.align === "center" || raw.align === "right") item.align = raw.align;
      const rotation = round2(num(raw.rotation, -360, 360, 0));
      if (rotation !== 0) item.rotation = rotation;
      const outline = cleanColor(raw.outline, "transparent");
      const outlineWidth = round2(num(raw.outlineWidth, 0, 12, 0));
      if (outline !== "transparent" && outlineWidth > 0) {
        item.outline = outline;
        item.outlineWidth = outlineWidth;
      }
      return item;
    }
    if (raw.shape && SHAPE_KINDS.includes(raw.shape)) {
      const fill = cleanColor(raw.fill, "transparent");
      const stroke = cleanColor(raw.stroke, "token:sky");
      const strokeWidth = num(raw.strokeWidth, 0, 40, 2);
      if (raw.shape === "rect" || raw.shape === "band") {
        return {
          kind: "shape",
          shape: raw.shape,
          x: round2(num(raw.x, -4096, 4096, 0)),
          y: round2(num(raw.y, -4096, 4096, 0)),
          w: round2(num(raw.w, 1, 4096, raw.shape === "band" ? 640 : 80)),
          h: round2(num(raw.h, 1, 4096, raw.shape === "band" ? 120 : 60)),
          fill, stroke, strokeWidth,
        };
      }
      if (raw.shape === "arc") {
        return {
          kind: "shape",
          shape: "arc",
          cx: round2(num(raw.cx, -4096, 4096, 320)),
          cy: round2(num(raw.cy, -4096, 4096, 240)),
          r: round2(num(raw.r, 1, 2048, 120)),
          startDeg: round2(num(raw.startDeg, -360, 360, 200)),
          endDeg: round2(num(raw.endDeg, -360, 360, 340)),
          fill: "transparent",
          stroke,
          strokeWidth: num(raw.strokeWidth, 1, 40, 6),
        };
      }
      if (raw.shape === "polygon") {
        const pts = cleanPoints(raw.points);
        if (pts.length < 3) return null;
        return { kind: "shape", shape: "polygon", points: pts, fill, stroke, strokeWidth };
      }
      return {
        kind: "shape",
        shape: raw.shape,
        cx: round2(num(raw.cx, -4096, 4096, 160)),
        cy: round2(num(raw.cy, -4096, 4096, 120)),
        r: round2(num(raw.r, 1, 2048, 36)),
        fill, stroke, strokeWidth,
      };
    }
    return null;
  }

  function cleanLayer(raw, fallbackIdx) {
    if (!plain(raw)) return null;
    const rawId = typeof raw.id === "string" ? raw.id.trim().toLowerCase().replace(/[^a-z0-9_-]+/g, "-") : "";
    const id = ID_RE.test(rawId) ? rawId : "layer-" + (fallbackIdx + 1);
    const kind = LAYER_KINDS.includes(raw.kind) ? raw.kind : "paint";
    const items = [];
    const list = Array.isArray(raw.items) ? raw.items : [];
    for (let i = 0; i < list.length && items.length < LIMITS.items; i++) {
      const it = cleanItem(list[i], kind);
      if (it) items.push(it);
    }
    const out = {
      id,
      name: cleanLine(raw.name, 80) || ("Layer " + (fallbackIdx + 1)),
      kind,
      visible: raw.visible !== false,
      opacity: num(raw.opacity, 0, 1, 1),
      note: cleanText(raw.note, 2000),
      items,
    };
    if (BLEND_MODES.includes(raw.blend) && raw.blend !== "source-over") out.blend = raw.blend;
    if (plain(raw.tone) && hasToneChanges(raw.tone)) out.tone = cleanTone(raw.tone);
    const warps = cleanWarps(raw.warps);
    if (warps.length) out.warps = warps;
    const redeyes = cleanRedeyes(raw.redeyes);
    if (redeyes.length) out.redeyes = redeyes;
    return out;
  }

  function cleanLayers(rawList) {
    const out = [];
    const seen = new Set();
    const list = Array.isArray(rawList) ? rawList : [];
    for (let i = 0; i < list.length && out.length < LIMITS.layers; i++) {
      const layer = cleanLayer(list[i], i);
      if (!layer) continue;
      let id = layer.id;
      let n = 2;
      while (seen.has(id)) id = (layer.id.slice(0, 58) + "-" + (n++));
      layer.id = id;
      seen.add(id);
      out.push(layer);
    }
    return out;
  }

  function cleanAnimation(raw) {
    if (!plain(raw)) return null;
    const rawFrames = Array.isArray(raw.frames) ? raw.frames : [];
    const frames = [];
    for (let i = 0; i < rawFrames.length && frames.length < 24; i++) {
      const f = rawFrames[i];
      if (!plain(f) || !Array.isArray(f.layers)) continue;
      const layers = cleanLayers(f.layers);
      if (!layers.length) continue;
      const rawId = typeof f.id === "string" ? f.id.trim().toLowerCase().replace(/[^a-z0-9_-]+/g, "-") : "";
      frames.push({
        id: ID_RE.test(rawId) ? rawId : ("frame-" + (i + 1)),
        label: cleanLine(f.label, 60) || ("Frame " + (i + 1)),
        layers,
      });
    }
    if (!frames.length) return null;
    const activeFrame = Math.max(0, Math.min(frames.length - 1, Math.floor(Number(raw.activeFrame) || 0)));
    return {
      fps: Math.round(num(raw.fps, 1, 24, 8)),
      onionPrev: round2(num(raw.onionPrev, 0, 0.8, 0.3)),
      onionNext: round2(num(raw.onionNext, 0, 0.8, 0.2)),
      activeFrame,
      frames,
    };
  }

  function read(raw) {
    let r = raw;
    if (typeof r === "string") {
      try { r = JSON.parse(r); } catch (e) { return null; }
    }
    if (!plain(r) || r.kind !== KIND || r.schemaVersion !== SCHEMA_VERSION) return null;
    const rawId = typeof r.id === "string" ? r.id.trim().toLowerCase().replace(/[^a-z0-9_-]+/g, "-") : "";
    const id = ID_RE.test(rawId) ? rawId : "art-untitled";
    const layers = cleanLayers(r.layers);
    if (!layers.length) {
      layers.push({ id: "paint-1", name: "Paint", kind: "paint", visible: true, opacity: 1, note: "", items: [] });
    }
    const metaRaw = plain(r.meta) ? r.meta : {};
    const meta = {
      author: cleanLine(metaRaw.author, 120),
      license: cleanLine(metaRaw.license, 80),
      placeholder: metaRaw.placeholder === true,
      note: cleanText(metaRaw.note, 2000),
      madeWith: cleanLine(metaRaw.madeWith, 80) || "PlayCED Art Studio",
    };
    const steps = [];
    const rawSteps = Array.isArray(r.steps) ? r.steps : [];
    for (let i = 0; i < rawSteps.length && steps.length < LIMITS.steps; i++) {
      const st = rawSteps[i];
      if (!plain(st) || !Array.isArray(st.layers)) continue;
      const snap = cleanLayers(st.layers);
      if (snap.length) steps.push({ label: cleanLine(st.label, 120) || ("Step " + (i + 1)), layers: snap });
    }
    if (!steps.length) {
      steps.push({ label: "Start", layers: clone(layers) });
    }
    const out = {
      kind: KIND,
      schemaVersion: SCHEMA_VERSION,
      id,
      title: cleanLine(r.title, 120) || "Untitled artwork",
      width: Math.round(num(r.width, LIMITS.minDim, LIMITS.maxDim, 640)),
      height: Math.round(num(r.height, LIMITS.minDim, LIMITS.maxDim, 480)),
      background: r.background === "transparent" ? "transparent" : cleanColor(r.background, "token:paper"),
      meta,
      layers,
      steps,
    };
    const anim = cleanAnimation(r.animation);
    if (anim) out.animation = anim;
    return out;
  }

  function withStep(doc, nextLayers, label, record) {
    const steps = doc.steps.slice();
    if (record !== false) {
      steps.push({ label: cleanLine(label, 120) || "Edit", layers: clone(nextLayers) });
      while (steps.length > LIMITS.steps) steps.shift();
    }
    return Object.assign({}, doc, { layers: nextLayers, steps });
  }

  function blank(opts) {
    const o = plain(opts) ? opts : {};
    const firstLayer = { id: "paint-1", name: "Paint", kind: "paint", visible: true, opacity: 1, note: "", items: [] };
    return read({
      kind: KIND,
      schemaVersion: SCHEMA_VERSION,
      id: o.id || "art-canvas",
      title: o.title || "Untitled artwork",
      width: o.width || 640,
      height: o.height || 480,
      background: o.background || "transparent",
      meta: {
        author: o.author || "",
        license: o.license || "",
        placeholder: o.placeholder === true,
        note: o.note || "",
        madeWith: "PlayCED Art Studio",
      },
      layers: [firstLayer],
      steps: [{ label: "Blank canvas", layers: [firstLayer] }],
    });
  }

  function nextLayerId(doc, kind) {
    const used = new Set(doc.layers.map(l => l.id));
    let n = 1;
    while (used.has(kind + "-" + n)) n++;
    return kind + "-" + n;
  }

  function addLayer(doc, opts, record) {
    if (!doc || doc.layers.length >= LIMITS.layers) return doc;
    const o = plain(opts) ? opts : {};
    const kind = LAYER_KINDS.includes(o.kind) ? o.kind : "paint";
    const wantedId = typeof o.id === "string" && ID_RE.test(o.id) ? o.id : "";
    const layerId = wantedId && !doc.layers.some(l => l.id === wantedId) ? wantedId : nextLayerId(doc, kind);
    const layer = cleanLayer({
      id: layerId,
      name: o.name || (kind === "shapes" ? "Shapes" : kind === "text" ? "Text" : kind === "photo" ? "Photo" : kind === "ref" ? "Reference" : kind === "gradient" ? "Gradient" : "Paint"),
      kind,
      visible: true,
      opacity: o.opacity !== undefined ? o.opacity : 1,
      blend: BLEND_MODES.includes(o.blend) ? o.blend : "source-over",
      note: o.note || "",
      items: [],
    }, doc.layers.length);
    const next = doc.layers.concat([layer]);
    return withStep(doc, next, "Add layer: " + layer.name, record);
  }

  function updateLayer(doc, layerId, patch, record) {
    if (!doc || !plain(patch)) return doc;
    let changed = null;
    const next = doc.layers.map(l => {
      if (l.id !== layerId) return l;
      const out = Object.assign({}, l, {
        name: patch.name !== undefined ? (cleanLine(patch.name, 80) || l.name) : l.name,
        visible: patch.visible !== undefined ? patch.visible === true : l.visible,
        opacity: patch.opacity !== undefined ? num(patch.opacity, 0, 1, l.opacity) : l.opacity,
        note: patch.note !== undefined ? cleanText(patch.note, 2000) : l.note,
      });
      if (patch.blend !== undefined) {
        if (BLEND_MODES.includes(patch.blend) && patch.blend !== "source-over") out.blend = patch.blend;
        else delete out.blend;
      }
      if (patch.tone !== undefined) {
        if (plain(patch.tone) && hasToneChanges(patch.tone)) out.tone = cleanTone(patch.tone);
        else delete out.tone;
      }
      if (patch.warps !== undefined) {
        const w = cleanWarps(patch.warps);
        if (w.length) out.warps = w;
        else delete out.warps;
      }
      if (patch.redeyes !== undefined) {
        const re = cleanRedeyes(patch.redeyes);
        if (re.length) out.redeyes = re;
        else delete out.redeyes;
      }
      changed = out;
      return changed;
    });
    if (!changed) return doc;
    return withStep(doc, next, "Update layer: " + changed.name, record === true);
  }

  function moveLayer(doc, layerId, delta, record) {
    if (!doc) return doc;
    const idx = doc.layers.findIndex(l => l.id === layerId);
    const to = idx + (delta > 0 ? 1 : -1);
    if (idx < 0 || to < 0 || to >= doc.layers.length) return doc;
    const next = doc.layers.slice();
    const [item] = next.splice(idx, 1);
    next.splice(to, 0, item);
    return withStep(doc, next, "Move layer: " + item.name, record);
  }

  function removeLayer(doc, layerId, record) {
    if (!doc || doc.layers.length <= 1) return doc;
    const gone = doc.layers.find(l => l.id === layerId);
    if (!gone) return doc;
    const next = doc.layers.filter(l => l.id !== layerId);
    return withStep(doc, next, "Remove layer: " + gone.name, record);
  }

  function addStroke(doc, layerId, stroke, record) {
    if (!doc) return doc;
    const cleaned = cleanItem(Object.assign({ kind: "stroke" }, stroke), "paint");
    if (!cleaned) return doc;
    let found = false;
    const next = doc.layers.map(l => {
      if (l.id !== layerId || l.kind !== "paint" || l.items.length >= LIMITS.items) return l;
      found = true;
      return Object.assign({}, l, { items: l.items.concat([cleaned]) });
    });
    if (!found) return doc;
    const label = cleaned.tool === "eraser" ? "Erase stroke" : "Brush stroke";
    return withStep(doc, next, stroke && stroke.label ? stroke.label : label, record);
  }

  function addFill(doc, layerId, fill, record) {
    if (!doc) return doc;
    const cleaned = cleanItem(Object.assign({ kind: "fill" }, fill), "paint");
    if (!cleaned) return doc;
    let found = false;
    const next = doc.layers.map(l => {
      if (l.id !== layerId || (l.kind !== "paint" && l.kind !== "shapes") || l.items.length >= LIMITS.items) return l;
      found = true;
      return Object.assign({}, l, { items: l.items.concat([cleaned]) });
    });
    if (!found) return doc;
    const label = cleaned.tool === "eraser" ? "Erase selection" : "Fill selection";
    return withStep(doc, next, fill && fill.label ? fill.label : label, record);
  }

  function addShape(doc, layerId, shape, record) {
    if (!doc) return doc;
    const cleaned = cleanItem(Object.assign({ kind: "shape" }, shape), "shapes");
    if (!cleaned) return doc;
    let found = false;
    const next = doc.layers.map(l => {
      if (l.id !== layerId || l.kind !== "shapes" || l.items.length >= LIMITS.items) return l;
      found = true;
      return Object.assign({}, l, { items: l.items.concat([cleaned]) });
    });
    if (!found) return doc;
    return withStep(doc, next, shape && shape.label ? shape.label : ("Add " + cleaned.shape), record);
  }

  function addText(doc, layerId, textItem, record) {
    if (!doc) return doc;
    const cleaned = cleanItem(Object.assign({ kind: "text" }, textItem), "shapes");
    if (!cleaned) return doc;
    let found = false;
    const next = doc.layers.map(l => {
      if (l.id !== layerId || (l.kind !== "shapes" && l.kind !== "text") || l.items.length >= LIMITS.items) return l;
      found = true;
      return Object.assign({}, l, { items: l.items.concat([cleaned]) });
    });
    if (!found) return doc;
    return withStep(doc, next, "Add text: " + cleaned.text.replace(/\n/g, " ").slice(0, 28), record);
  }

  function addStamp(doc, layerId, stamp, record) {
    if (!doc) return doc;
    const cleaned = cleanItem(Object.assign({ kind: "stamp" }, stamp), "paint");
    if (!cleaned) return doc;
    let found = false;
    const next = doc.layers.map(l => {
      if (l.id !== layerId || l.kind !== "paint" || l.items.length >= LIMITS.items) return l;
      found = true;
      return Object.assign({}, l, { items: l.items.concat([cleaned]) });
    });
    if (!found) return doc;
    return withStep(doc, next, "Stamp " + cleaned.preset, record);
  }

  function addBezier(doc, layerId, bezier, record) {
    if (!doc) return doc;
    const cleaned = cleanItem(Object.assign({ kind: "bezier" }, bezier), "shapes");
    if (!cleaned) return doc;
    let found = false;
    const next = doc.layers.map(l => {
      if (l.id !== layerId || l.kind !== "shapes" || l.items.length >= LIMITS.items) return l;
      found = true;
      return Object.assign({}, l, { items: l.items.concat([cleaned]) });
    });
    if (!found) return doc;
    return withStep(doc, next, "Add curve path", record);
  }

  function addGradient(doc, layerId, grad, record) {
    if (!doc) return doc;
    const cleaned = cleanItem(Object.assign({ kind: "gradient" }, grad), "gradient");
    if (!cleaned) return doc;
    let found = false;
    const next = doc.layers.map(l => {
      if (l.id !== layerId || (l.kind !== "gradient" && l.kind !== "shapes") || l.items.length >= LIMITS.items) return l;
      found = true;
      return Object.assign({}, l, { items: l.kind === "gradient" ? [cleaned] : l.items.concat([cleaned]) });
    });
    if (!found) return doc;
    return withStep(doc, next, "Add " + cleaned.mode + " gradient", record);
  }

  function setLayerTone(doc, layerId, tonePatch, record) {
    if (!doc || !plain(tonePatch)) return doc;
    const layer = doc.layers.find(l => l.id === layerId);
    if (!layer) return doc;
    const merged = cleanTone(Object.assign({}, layer.tone || DEFAULT_TONE, tonePatch));
    return updateLayer(doc, layerId, { tone: hasToneChanges(merged) ? merged : null }, record);
  }

  function addLayerWarp(doc, layerId, warp, record) {
    if (!doc || !plain(warp)) return doc;
    const layer = doc.layers.find(l => l.id === layerId);
    if (!layer || layer.kind === "ref") return doc;
    const nextWarps = cleanWarps((layer.warps || []).concat([warp]));
    return updateLayer(doc, layerId, { warps: nextWarps }, record);
  }

  function clearLayerWarps(doc, layerId, record) {
    if (!doc) return doc;
    return updateLayer(doc, layerId, { warps: [] }, record);
  }

  function addLayerRedeye(doc, layerId, spot, record) {
    if (!doc || !plain(spot)) return doc;
    const layer = doc.layers.find(l => l.id === layerId);
    if (!layer || layer.kind === "ref") return doc;
    const nextSpots = cleanRedeyes((layer.redeyes || []).concat([spot]));
    return updateLayer(doc, layerId, { redeyes: nextSpots }, record);
  }

  function clearLayerRedeyes(doc, layerId, record) {
    if (!doc) return doc;
    return updateLayer(doc, layerId, { redeyes: [] }, record);
  }

  function duplicateLayer(doc, layerId, record) {
    if (!doc || doc.layers.length >= LIMITS.layers) return doc;
    const idx = doc.layers.findIndex(l => l.id === layerId);
    if (idx < 0) return doc;
    const src = doc.layers[idx];
    const copy = clone(src);
    copy.id = nextLayerId(doc, src.kind);
    copy.name = cleanLine(src.name + " copy", 80);
    const next = doc.layers.slice();
    next.splice(idx + 1, 0, copy);
    return withStep(doc, next, "Duplicate layer: " + src.name, record);
  }

  function flipLayer(doc, layerId, axis, record) {
    if (!doc) return doc;
    const fx = x => axis === "x" ? round2(doc.width - x) : x;
    const fy = y => axis === "y" ? round2(doc.height - y) : y;
    let found = false;
    const next = doc.layers.map(l => {
      if (l.id !== layerId || l.kind === "ref") return l;
      found = true;
      const items = l.items.map(it => {
        if (it.kind === "stroke") return Object.assign({}, it, { points: it.points.map(p => p.length >= 3 ? [fx(p[0]), fy(p[1]), p[2]] : [fx(p[0]), fy(p[1])]) });
        if (it.kind === "fill") return it.clip ? Object.assign({}, it, { clip: it.clip.map(([x, y]) => [fx(x), fy(y)]) }) : it;
        if (it.kind === "stamp") return Object.assign({}, it, { x: fx(it.x), y: fy(it.y), rotation: axis === "x" ? -it.rotation : it.rotation });
        if (it.kind === "text") return Object.assign({}, it, { x: fx(it.x), y: fy(it.y) });
        if (it.kind === "gradient") return Object.assign({}, it, { x0: fx(it.x0), y0: fy(it.y0), x1: fx(it.x1), y1: fy(it.y1) });
        if (it.kind === "bezier") {
          return Object.assign({}, it, {
            nodes: it.nodes.map(n => ({ x: fx(n.x), y: fy(n.y), inX: fx(n.inX), inY: fy(n.inY), outX: fx(n.outX), outY: fy(n.outY) })),
          });
        }
        if (it.kind === "shape") {
          if (it.shape === "rect" || it.shape === "band") {
            return Object.assign({}, it, { x: axis === "x" ? round2(doc.width - it.x - it.w) : it.x, y: axis === "y" ? round2(doc.height - it.y - it.h) : it.y });
          }
          if (it.shape === "arc") {
            return Object.assign({}, it, { cx: fx(it.cx), cy: fy(it.cy) });
          }
          if (it.shape === "polygon") {
            return Object.assign({}, it, { points: it.points.map(([x, y]) => [fx(x), fy(y)]) });
          }
          return Object.assign({}, it, { cx: fx(it.cx), cy: fy(it.cy) });
        }
        return it;
      });
      return Object.assign({}, l, { items });
    });
    if (!found) return doc;
    return withStep(doc, next, "Flip layer " + (axis === "y" ? "vertically" : "horizontally"), record);
  }

  function itemBounds(it, doc) {
    const W = doc ? doc.width : 640;
    const H = doc ? doc.height : 480;
    if (!it) return { x: 0, y: 0, w: 0, h: 0, cx: 0, cy: 0 };
    if (it.kind === "shape") {
      if (it.shape === "rect" || it.shape === "band") {
        return { x: it.x, y: it.y, w: it.w, h: it.h, cx: round2(it.x + it.w / 2), cy: round2(it.y + it.h / 2) };
      }
      if (it.shape === "polygon" && Array.isArray(it.points) && it.points.length) {
        const xs = it.points.map(p => p[0]), ys = it.points.map(p => p[1]);
        const x = Math.min(...xs), y = Math.min(...ys), w = Math.max(4, Math.max(...xs) - x), h = Math.max(4, Math.max(...ys) - y);
        return { x, y, w, h, cx: round2(x + w / 2), cy: round2(y + h / 2) };
      }
      const r = num(it.r, 1, 2048, 24);
      return { x: round2(it.cx - r), y: round2(it.cy - r), w: round2(r * 2), h: round2(r * 2), cx: it.cx, cy: it.cy };
    }
    if (it.kind === "bezier" && Array.isArray(it.nodes) && it.nodes.length) {
      const xs = it.nodes.map(n => n.x), ys = it.nodes.map(n => n.y);
      const x = Math.min(...xs), y = Math.min(...ys), w = Math.max(8, Math.max(...xs) - x), h = Math.max(8, Math.max(...ys) - y);
      return { x, y, w, h, cx: round2(x + w / 2), cy: round2(y + h / 2) };
    }
    if (it.kind === "text") {
      const lines = String(it.text || "").split("\n");
      const longest = Math.max(1, ...lines.map(l => l.length));
      const sz = num(it.size, 8, 180, 32);
      const kern = num(it.kerning, -4, 24, 0);
      const lh = num(it.lineHeight, 0.9, 2.4, 1.25);
      const w = Math.max(sz, round2(longest * (sz * 0.56 + Math.max(0, kern))));
      const h = round2(lines.length * sz * lh);
      const x = it.align === "center" ? it.x - w / 2 : it.align === "right" ? it.x - w : it.x;
      const y = it.y - sz * 0.6;
      return { x: round2(x), y: round2(y), w, h, cx: round2(x + w / 2), cy: round2(y + h / 2) };
    }
    if (it.kind === "stamp") {
      const sz = num(it.size, 6, 400, 48);
      return { x: round2(it.x - sz / 2), y: round2(it.y - sz / 2), w: sz, h: sz, cx: it.x, cy: it.y };
    }
    if (it.kind === "stroke" && Array.isArray(it.points) && it.points.length) {
      const xs = it.points.map(p => p[0]), ys = it.points.map(p => p[1]);
      const pad = Math.max(4, num(it.width, 1, 120, 8) / 2);
      const x = Math.min(...xs) - pad, y = Math.min(...ys) - pad;
      const w = Math.max(8, Math.max(...xs) - Math.min(...xs) + pad * 2);
      const h = Math.max(8, Math.max(...ys) - Math.min(...ys) + pad * 2);
      return { x: round2(x), y: round2(y), w: round2(w), h: round2(h), cx: round2(x + w / 2), cy: round2(y + h / 2) };
    }
    if (it.kind === "fill" && Array.isArray(it.clip) && it.clip.length >= 3) {
      const xs = it.clip.map(p => p[0]), ys = it.clip.map(p => p[1]);
      const x = Math.min(...xs), y = Math.min(...ys), w = Math.max(4, Math.max(...xs) - x), h = Math.max(4, Math.max(...ys) - y);
      return { x, y, w, h, cx: round2(x + w / 2), cy: round2(y + h / 2) };
    }
    if (it.kind === "ref" && Array.isArray(it.corners) && it.corners.length >= 3) {
      const pts = refDisplayPoints(it.corners, W, H);
      const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
      const x = Math.min(...xs), y = Math.min(...ys), w = Math.max(4, Math.max(...xs) - x), h = Math.max(4, Math.max(...ys) - y);
      return { x, y, w, h, cx: round2(x + w / 2), cy: round2(y + h / 2) };
    }
    return { x: 0, y: 0, w: W, h: H, cx: round2(W / 2), cy: round2(H / 2) };
  }

  function pointInPoly(px, py, pts) {
    let inside = false;
    for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
      const xi = pts[i][0], yi = pts[i][1];
      const xj = pts[j][0], yj = pts[j][1];
      if (((yi > py) !== (yj > py)) && (px < ((xj - xi) * (py - yi)) / ((yj - yi) || 1e-9) + xi)) inside = !inside;
    }
    return inside;
  }

  function distToSegment(px, py, x1, y1, x2, y2) {
    const dx = x2 - x1, dy = y2 - y1;
    const lenSq = dx * dx + dy * dy;
    if (lenSq < 1e-6) return Math.hypot(px - x1, py - y1);
    const t = Math.max(0, Math.min(1, ((px - x1) * dx + (py - y1) * dy) / lenSq));
    return Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy));
  }

  function hitTestItem(doc, layerId, x, y, tol) {
    if (!doc || !Array.isArray(doc.layers)) return null;
    const hitTol = Number.isFinite(tol) ? tol : 12;
    const order = layerId
      ? doc.layers.filter(l => l.id === layerId && l.visible)
      : doc.layers.filter(l => l.visible && l.kind !== "ref").slice().reverse();
    for (const layer of order) {
      for (let idx = layer.items.length - 1; idx >= 0; idx--) {
        const it = layer.items[idx];
        if (it.kind === "bezier" && Array.isArray(it.nodes)) {
          for (let ni = 0; ni < it.nodes.length; ni++) {
            const n = it.nodes[ni];
            if (Math.hypot(n.inX - n.x, n.inY - n.y) > 2 && Math.hypot(x - n.inX, y - n.inY) <= hitTol) {
              return { layerId: layer.id, index: idx, item: it, bounds: itemBounds(it, doc), hitPart: "in", nodeIndex: ni };
            }
            if (Math.hypot(n.outX - n.x, n.outY - n.y) > 2 && Math.hypot(x - n.outX, y - n.outY) <= hitTol) {
              return { layerId: layer.id, index: idx, item: it, bounds: itemBounds(it, doc), hitPart: "out", nodeIndex: ni };
            }
          }
          for (let ni = 0; ni < it.nodes.length; ni++) {
            const n = it.nodes[ni];
            if (Math.hypot(x - n.x, y - n.y) <= hitTol) {
              return { layerId: layer.id, index: idx, item: it, bounds: itemBounds(it, doc), hitPart: "node", nodeIndex: ni };
            }
          }
          const b = itemBounds(it, doc);
          if (x >= b.x - hitTol && x <= b.x + b.w + hitTol && y >= b.y - hitTol && y <= b.y + b.h + hitTol) {
            return { layerId: layer.id, index: idx, item: it, bounds: b, hitPart: "body", nodeIndex: -1 };
          }
          continue;
        }
        if (it.kind === "stroke" && Array.isArray(it.points)) {
          const pad = Math.max(hitTol, num(it.width, 1, 120, 8) / 2 + 4);
          if (it.points.length === 1 && Math.hypot(x - it.points[0][0], y - it.points[0][1]) <= pad) {
            return { layerId: layer.id, index: idx, item: it, bounds: itemBounds(it, doc), hitPart: "body", nodeIndex: -1 };
          }
          for (let pi = 1; pi < it.points.length; pi++) {
            if (distToSegment(x, y, it.points[pi - 1][0], it.points[pi - 1][1], it.points[pi][0], it.points[pi][1]) <= pad) {
              return { layerId: layer.id, index: idx, item: it, bounds: itemBounds(it, doc), hitPart: "body", nodeIndex: -1 };
            }
          }
          continue;
        }
        if (it.kind === "fill" && Array.isArray(it.clip) && it.clip.length >= 3) {
          if (pointInPoly(x, y, it.clip)) {
            return { layerId: layer.id, index: idx, item: it, bounds: itemBounds(it, doc), hitPart: "body", nodeIndex: -1 };
          }
          continue;
        }
        const b = itemBounds(it, doc);
        if (it.kind === "shape" && it.shape === "polygon" && Array.isArray(it.points) && it.points.length >= 3) {
          if (pointInPoly(x, y, it.points)) {
            return { layerId: layer.id, index: idx, item: it, bounds: b, hitPart: "body", nodeIndex: -1 };
          }
          continue;
        }
        if (x >= b.x - 6 && x <= b.x + b.w + 6 && y >= b.y - 6 && y <= b.y + b.h + 6) {
          return { layerId: layer.id, index: idx, item: it, bounds: b, hitPart: "body", nodeIndex: -1 };
        }
      }
    }
    return null;
  }

  function updateItem(doc, layerId, index, patch, record) {
    if (!doc || !plain(patch)) return doc;
    let changed = false;
    const next = doc.layers.map(l => {
      if (l.id !== layerId || !l.items[index]) return l;
      const cur = l.items[index];
      const merged = cleanItem(Object.assign({}, cur, patch), l.kind);
      if (!merged) return l;
      changed = true;
      const items = l.items.slice();
      items[index] = merged;
      return Object.assign({}, l, { items });
    });
    if (!changed) return doc;
    return withStep(doc, next, patch.label || "Edit item", record);
  }

  function removeItem(doc, layerId, index, record) {
    if (!doc) return doc;
    let removed = "";
    const next = doc.layers.map(l => {
      if (l.id !== layerId || !l.items[index]) return l;
      removed = l.items[index].kind;
      const items = l.items.slice();
      items.splice(index, 1);
      return Object.assign({}, l, { items });
    });
    if (!removed) return doc;
    return withStep(doc, next, "Delete " + removed, record);
  }

  function transformItem(doc, layerId, index, tf, record) {
    if (!doc || !plain(tf)) return doc;
    const layer = doc.layers.find(l => l.id === layerId);
    if (!layer || !layer.items[index]) return doc;
    const it = layer.items[index];
    const b = itemBounds(it, doc);
    const cx = Number.isFinite(tf.cx) ? tf.cx : b.cx;
    const cy = Number.isFinite(tf.cy) ? tf.cy : b.cy;
    const dx = Number.isFinite(tf.dx) ? tf.dx : 0;
    const dy = Number.isFinite(tf.dy) ? tf.dy : 0;
    const scale = Number.isFinite(tf.scale) && tf.scale > 0.05 ? Math.min(10, tf.scale) : 1;
    const rotDeg = Number.isFinite(tf.rotate) ? tf.rotate : 0;
    const rad = (rotDeg * Math.PI) / 180;
    const cos = Math.cos(rad), sin = Math.sin(rad);
    const fx = tf.flipX ? -1 : 1;
    const fy = tf.flipY ? -1 : 1;
    const xfPt = (px, py) => {
      let lx = (px - cx) * scale * fx;
      let ly = (py - cy) * scale * fy;
      if (rotDeg !== 0) {
        const rx = lx * cos - ly * sin;
        const ry = lx * sin + ly * cos;
        lx = rx;
        ly = ry;
      }
      return [round2(cx + lx + dx), round2(cy + ly + dy)];
    };
    const next = clone(it);
    if (next.kind === "bezier") {
      next.nodes = next.nodes.map(n => {
        const p = xfPt(n.x, n.y), pin = xfPt(n.inX, n.inY), pout = xfPt(n.outX, n.outY);
        return { x: p[0], y: p[1], inX: pin[0], inY: pin[1], outX: pout[0], outY: pout[1] };
      });
    } else if (next.kind === "stroke") {
      next.points = next.points.map(p => {
        const q = xfPt(p[0], p[1]);
        return p.length >= 3 ? [q[0], q[1], p[2]] : q;
      });
      if (scale !== 1) next.width = round2(num(next.width * scale, 1, 120, next.width));
    } else if (next.kind === "fill") {
      if (Array.isArray(next.clip)) next.clip = next.clip.map(([x, y]) => xfPt(x, y));
    } else if (next.kind === "stamp") {
      const p = xfPt(next.x, next.y);
      next.x = p[0]; next.y = p[1];
      next.size = round2(num(next.size * scale, 6, 400, next.size));
      next.rotation = round2(((next.rotation || 0) + rotDeg) % 360);
    } else if (next.kind === "text") {
      const p = xfPt(next.x, next.y);
      next.x = p[0]; next.y = p[1];
      next.size = round2(num(next.size * scale, 8, 180, next.size));
      next.rotation = round2(((next.rotation || 0) + rotDeg) % 360);
    } else if (next.kind === "gradient") {
      const p0 = xfPt(next.x0, next.y0), p1 = xfPt(next.x1, next.y1);
      next.x0 = p0[0]; next.y0 = p0[1]; next.x1 = p1[0]; next.y1 = p1[1];
      if (Array.isArray(next.clip)) next.clip = next.clip.map(([x, y]) => xfPt(x, y));
    } else if (next.kind === "shape") {
      if (next.shape === "rect" || next.shape === "band") {
        if (rotDeg !== 0) {
          const pts = [
            xfPt(next.x, next.y),
            xfPt(next.x + next.w, next.y),
            xfPt(next.x + next.w, next.y + next.h),
            xfPt(next.x, next.y + next.h),
          ];
          return updateItem(doc, layerId, index, { shape: "polygon", points: pts, label: "Transform shape" }, record);
        }
        const p0 = xfPt(next.x, next.y);
        const p1 = xfPt(next.x + next.w, next.y + next.h);
        next.x = round2(Math.min(p0[0], p1[0]));
        next.y = round2(Math.min(p0[1], p1[1]));
        next.w = round2(Math.max(1, Math.abs(p1[0] - p0[0])));
        next.h = round2(Math.max(1, Math.abs(p1[1] - p0[1])));
      } else if (next.shape === "polygon") {
        next.points = next.points.map(([x, y]) => xfPt(x, y));
      } else {
        const p = xfPt(next.cx, next.cy);
        next.cx = p[0]; next.cy = p[1];
        next.r = round2(num(next.r * scale, 1, 2048, next.r));
        if (next.shape === "arc" && rotDeg !== 0) {
          next.startDeg = round2(next.startDeg + rotDeg);
          next.endDeg = round2(next.endDeg + rotDeg);
        }
      }
    }
    return updateItem(doc, layerId, index, Object.assign(next, { label: tf.label || "Transform item" }), record);
  }

  function resizeCanvas(doc, width, height, anchor, record) {
    if (!doc) return doc;
    const nextW = Math.round(num(width, LIMITS.minDim, LIMITS.maxDim, doc.width));
    const nextH = Math.round(num(height, LIMITS.minDim, LIMITS.maxDim, doc.height));
    if (nextW === doc.width && nextH === doc.height) return doc;
    const dx = anchor === "center" ? round2((nextW - doc.width) / 2) : 0;
    const dy = anchor === "center" ? round2((nextH - doc.height) / 2) : 0;
    const nextLayers = (dx || dy) ? doc.layers.map(l => ({
      ...l,
      items: l.items.map(it => {
        const c = clone(it);
        if (c.kind === "stroke") c.points = c.points.map(p => p.length >= 3 ? [round2(p[0] + dx), round2(p[1] + dy), p[2]] : [round2(p[0] + dx), round2(p[1] + dy)]);
        else if (c.kind === "stamp" || c.kind === "text") { c.x = round2(c.x + dx); c.y = round2(c.y + dy); }
        else if (c.kind === "bezier") c.nodes = c.nodes.map(n => ({ x: round2(n.x + dx), y: round2(n.y + dy), inX: round2(n.inX + dx), inY: round2(n.inY + dy), outX: round2(n.outX + dx), outY: round2(n.outY + dy) }));
        else if (c.kind === "gradient") { c.x0 = round2(c.x0 + dx); c.y0 = round2(c.y0 + dy); c.x1 = round2(c.x1 + dx); c.y1 = round2(c.y1 + dy); }
        else if (c.kind === "fill" && Array.isArray(c.clip)) c.clip = c.clip.map(([x, y]) => [round2(x + dx), round2(y + dy)]);
        else if (c.kind === "shape") {
          if (c.shape === "rect" || c.shape === "band") { c.x = round2(c.x + dx); c.y = round2(c.y + dy); }
          else if (c.shape === "polygon") c.points = c.points.map(([x, y]) => [round2(x + dx), round2(y + dy)]);
          else { c.cx = round2(c.cx + dx); c.cy = round2(c.cy + dy); }
        }
        if (Array.isArray(c.clip) && c.kind !== "fill") c.clip = c.clip.map(([x, y]) => [round2(x + dx), round2(y + dy)]);
        return c;
      }),
    })) : clone(doc.layers);
    return withStep(Object.assign({}, doc, { width: nextW, height: nextH }), nextLayers, "Resize canvas to " + nextW + "x" + nextH, record);
  }

  function ensureAnim(doc) {
    if (doc.animation && Array.isArray(doc.animation.frames) && doc.animation.frames.length) {
      return clone(doc.animation);
    }
    return {
      fps: 8,
      onionPrev: 0.3,
      onionNext: 0.2,
      activeFrame: 0,
      frames: [{ id: "frame-1", label: "Frame 1", layers: clone(doc.layers) }],
    };
  }

  function syncActiveFrame(anim, layers) {
    const idx = Math.max(0, Math.min(anim.frames.length - 1, anim.activeFrame));
    anim.frames[idx] = Object.assign({}, anim.frames[idx], { layers: clone(layers) });
    return anim;
  }

  function addFrame(doc, opts) {
    if (!doc) return doc;
    const anim = syncActiveFrame(ensureAnim(doc), doc.layers);
    if (anim.frames.length >= 24) return doc;
    const o = plain(opts) ? opts : {};
    const used = new Set(anim.frames.map(f => f.id));
    let n = anim.frames.length + 1;
    while (used.has("frame-" + n)) n++;
    const nextLayers = o.blank
      ? [{ id: "paint-1", name: "Paint", kind: "paint", visible: true, opacity: 1, note: "", items: [] }]
      : clone(doc.layers);
    anim.frames.push({ id: "frame-" + n, label: cleanLine(o.label, 60) || ("Frame " + n), layers: nextLayers });
    anim.activeFrame = anim.frames.length - 1;
    return Object.assign({}, doc, { layers: nextLayers, animation: anim });
  }

  function duplicateFrame(doc, idx) {
    if (!doc) return doc;
    const anim = syncActiveFrame(ensureAnim(doc), doc.layers);
    if (anim.frames.length >= 24) return doc;
    const from = idx === undefined ? anim.activeFrame : Math.max(0, Math.min(anim.frames.length - 1, Math.floor(idx)));
    const used = new Set(anim.frames.map(f => f.id));
    let n = anim.frames.length + 1;
    while (used.has("frame-" + n)) n++;
    const copyLayers = clone(anim.frames[from].layers);
    anim.frames.splice(from + 1, 0, { id: "frame-" + n, label: "Frame " + n, layers: copyLayers });
    anim.activeFrame = from + 1;
    return Object.assign({}, doc, { layers: copyLayers, animation: anim });
  }

  function removeFrame(doc, idx) {
    if (!doc || !doc.animation || doc.animation.frames.length <= 1) return doc;
    const anim = syncActiveFrame(ensureAnim(doc), doc.layers);
    const drop = idx === undefined ? anim.activeFrame : Math.max(0, Math.min(anim.frames.length - 1, Math.floor(idx)));
    anim.frames.splice(drop, 1);
    anim.activeFrame = Math.max(0, Math.min(anim.frames.length - 1, anim.activeFrame));
    return Object.assign({}, doc, { layers: clone(anim.frames[anim.activeFrame].layers), animation: anim });
  }

  function selectFrame(doc, idx) {
    if (!doc || !doc.animation || !doc.animation.frames.length) return doc;
    const anim = syncActiveFrame(ensureAnim(doc), doc.layers);
    const to = Math.max(0, Math.min(anim.frames.length - 1, Math.floor(Number(idx) || 0)));
    anim.activeFrame = to;
    return Object.assign({}, doc, { layers: clone(anim.frames[to].layers), animation: anim });
  }

  function setAnimation(doc, patch) {
    if (!doc || !plain(patch)) return doc;
    const anim = syncActiveFrame(ensureAnim(doc), doc.layers);
    if (patch.fps !== undefined) anim.fps = Math.round(num(patch.fps, 1, 24, anim.fps));
    if (patch.onionPrev !== undefined) anim.onionPrev = round2(num(patch.onionPrev, 0, 0.8, anim.onionPrev));
    if (patch.onionNext !== undefined) anim.onionNext = round2(num(patch.onionNext, 0, 0.8, anim.onionNext));
    return Object.assign({}, doc, { animation: anim });
  }

  function evalCurve(curve, x) {
    if (!Array.isArray(curve) || curve.length < 2) return x;
    if (x <= curve[0][0]) return curve[0][1];
    for (let i = 1; i < curve.length; i++) {
      if (x <= curve[i][0]) {
        const [x0, y0] = curve[i - 1];
        const [x1, y1] = curve[i];
        const t = x1 > x0 ? (x - x0) / (x1 - x0) : 0;
        return y0 + (y1 - y0) * t;
      }
    }
    return curve[curve.length - 1][1];
  }

  // Deterministic 256-entry tone lookup tables (exposure, gamma, whites/blacks, shadows/highlights, contrast, curve, RGB).
  function toneLut(rawTone) {
    const t = cleanTone(rawTone);
    const expMul = Math.pow(2, t.exposure);
    const invGamma = 1 / Math.max(0.2, t.gamma);
    const k = t.contrast >= 0 ? 1 + t.contrast / 50 : 1 + t.contrast / 125;
    const luma = new Uint8ClampedArray(256);
    const r = new Uint8ClampedArray(256);
    const g = new Uint8ClampedArray(256);
    const b = new Uint8ClampedArray(256);
    for (let i = 0; i < 256; i++) {
      let v = (i / 255) * expMul;
      v = Math.max(0, Math.min(1, v));
      v = Math.pow(v, invGamma);
      // Blacks & whites endpoint lift/pull
      if (t.blacks !== 0) v += (t.blacks / 400) * (1 - v) * (1 - v);
      if (t.whites !== 0) v += (t.whites / 400) * v * v;
      // Shadows & highlights bell adjustments
      if (t.shadows !== 0) {
        const w = Math.max(0, 1 - v * 2);
        v += (t.shadows / 260) * w * w;
      }
      if (t.highlights !== 0) {
        const w = Math.max(0, (v - 0.5) * 2);
        v += (t.highlights / 260) * w * w;
      }
      v = (v - 0.5) * k + 0.5;
      v = evalCurve(t.curve, Math.max(0, Math.min(1, v)));
      const base = Math.max(0, Math.min(255, Math.round(v * 255)));
      luma[i] = base;
      r[i] = Math.max(0, Math.min(255, base + Math.round(t.red * 1.1)));
      g[i] = Math.max(0, Math.min(255, base + Math.round(t.green * 1.1)));
      b[i] = Math.max(0, Math.min(255, base + Math.round(t.blue * 1.1)));
    }
    return { luma, r, g, b };
  }

  function applyToneToPixels(data, width, height, rawTone, redeyes, warps) {
    if (!data || !width || !height) return data;
    const t = cleanTone(rawTone);
    const hasTone = hasToneChanges(t);
    const cleanW = cleanWarps(warps);
    const cleanRe = cleanRedeyes(redeyes);
    const nPix = width * height;

    // 1. Non-destructive inverse-mapped local warps (bulge, pinch, swirl)
    if (cleanW.length) {
      const src = new Uint8ClampedArray(data);
      for (let y = 0; y < height; y++) {
        for (let x = 0; x < width; x++) {
          let sx = x;
          let sy = y;
          for (let wi = cleanW.length - 1; wi >= 0; wi--) {
            const wp = cleanW[wi];
            const dx = sx - wp.cx;
            const dy = sy - wp.cy;
            const dist = Math.hypot(dx, dy);
            if (dist >= wp.r || dist < 0.001) continue;
            const fall = 1 - dist / wp.r;
            const f2 = fall * fall;
            if (wp.kind === "swirl") {
              const ang = -wp.strength * 2.2 * f2;
              const ca = Math.cos(ang), sa = Math.sin(ang);
              sx = wp.cx + dx * ca - dy * sa;
              sy = wp.cy + dx * sa + dy * ca;
            } else {
              const s = wp.kind === "pinch" ? 1 + wp.strength * 0.65 * f2 : 1 - wp.strength * 0.65 * f2;
              sx = wp.cx + dx * s;
              sy = wp.cy + dy * s;
            }
          }
          const x0 = Math.max(0, Math.min(width - 1, Math.floor(sx)));
          const y0 = Math.max(0, Math.min(height - 1, Math.floor(sy)));
          const di = (y * width + x) * 4;
          const si = (y0 * width + x0) * 4;
          data[di] = src[si];
          data[di + 1] = src[si + 1];
          data[di + 2] = src[si + 2];
          data[di + 3] = src[si + 3];
        }
      }
    }

    // 2. Per-pixel tone LUT, saturation, monochrome, vignette, and red-eye reduction
    if (hasTone || cleanRe.length || t.redeyeAuto > 0) {
      const lut = toneLut(t);
      const satMul = 1 + t.saturation / 100;
      const monoAmt = t.monochrome / 100;
      const vigAmt = t.vignette / 100;
      const autoRe = t.redeyeAuto / 100;
      const hcx = width / 2;
      const hcy = height / 2;
      const maxD = Math.hypot(hcx, hcy) || 1;
      for (let i = 0; i < nPix; i++) {
        const idx = i * 4;
        if (data[idx + 3] === 0) continue;
        let rv = lut.r[data[idx]];
        let gv = lut.g[data[idx + 1]];
        let bv = lut.b[data[idx + 2]];
        if (satMul !== 1 || monoAmt > 0) {
          const gray = 0.2126 * rv + 0.7152 * gv + 0.0722 * bv;
          if (satMul !== 1) {
            rv = gray + (rv - gray) * satMul;
            gv = gray + (gv - gray) * satMul;
            bv = gray + (bv - gray) * satMul;
          }
          if (monoAmt > 0) {
            rv = rv + (gray - rv) * monoAmt;
            gv = gv + (gray - gv) * monoAmt;
            bv = bv + (gray - bv) * monoAmt;
          }
        }
        if (vigAmt !== 0) {
          const px = i % width;
          const py = (i / width) | 0;
          const nd = Math.hypot(px - hcx, py - hcy) / maxD;
          const factor = 1 - vigAmt * Math.max(0, nd - 0.35) * 1.15;
          rv *= factor;
          gv *= factor;
          bv *= factor;
        }
        if (autoRe > 0 || cleanRe.length) {
          const maxGB = Math.max(gv, bv);
          if (rv > maxGB * 1.35 && rv > 55) {
            let amt = autoRe;
            if (cleanRe.length) {
              const px = i % width;
              const py = (i / width) | 0;
              for (let ri = 0; ri < cleanRe.length; ri++) {
                const sp = cleanRe[ri];
                const d = Math.hypot(px - sp.x, py - sp.y);
                if (d < sp.r) amt = Math.max(amt, sp.strength * (1 - d / sp.r));
              }
            }
            if (amt > 0) {
              const calm = (gv + bv) * 0.52;
              rv = rv + (calm - rv) * Math.min(1, amt);
            }
          }
        }
        data[idx] = Math.max(0, Math.min(255, Math.round(rv)));
        data[idx + 1] = Math.max(0, Math.min(255, Math.round(gv)));
        data[idx + 2] = Math.max(0, Math.min(255, Math.round(bv)));
      }
    }

    // 3. 3x3 unsharp pass for sharpness and midtone clarity (only when active)
    if (t.sharpness > 0 || t.clarity !== 0) {
      const sharpAmt = t.sharpness / 100 * 1.25;
      const clarAmt = t.clarity / 100 * 0.9;
      const copy = new Uint8ClampedArray(data);
      const stride = width * 4;
      for (let y = 1; y < height - 1; y++) {
        for (let x = 1; x < width - 1; x++) {
          const idx = (y * width + x) * 4;
          if (copy[idx + 3] === 0) continue;
          for (let c = 0; c < 3; c++) {
            const center = copy[idx + c];
            const avg = (
              copy[idx - stride + c] + copy[idx + stride + c] +
              copy[idx - 4 + c] + copy[idx + 4 + c]
            ) * 0.25;
            const detail = center - avg;
            const mid = 1 - Math.abs(center / 127.5 - 1);
            const next = center + detail * (sharpAmt + clarAmt * mid);
            data[idx + c] = Math.max(0, Math.min(255, Math.round(next)));
          }
        }
      }
    }
    return data;
  }

  function computeHistogram(data, bins) {
    const B = Math.max(16, Math.min(256, Math.floor(Number(bins) || 64)));
    const r = new Uint32Array(B);
    const g = new Uint32Array(B);
    const b = new Uint32Array(B);
    const luma = new Uint32Array(B);
    let max = 1;
    if (data && data.length) {
      const step = data.length > 400000 ? 16 : 4;
      for (let i = 0; i < data.length; i += step) {
        if (data[i + 3] < 16) continue;
        const rv = data[i], gv = data[i + 1], bv = data[i + 2];
        const lv = Math.round(0.2126 * rv + 0.7152 * gv + 0.0722 * bv);
        const br = Math.min(B - 1, (rv * B) >> 8);
        const bg = Math.min(B - 1, (gv * B) >> 8);
        const bb = Math.min(B - 1, (bv * B) >> 8);
        const bl = Math.min(B - 1, (lv * B) >> 8);
        if (++r[br] > max) max = r[br];
        if (++g[bg] > max) max = g[bg];
        if (++b[bb] > max) max = b[bb];
        if (++luma[bl] > max) max = luma[bl];
      }
    }
    return { bins: B, r, g, b, luma, max };
  }

  function setReference(doc, opts, record) {
    if (!doc || !plain(opts)) return doc;
    const cleaned = cleanItem(Object.assign({ kind: "ref" }, opts), "ref");
    if (!cleaned) return doc;
    let targetId = ID_RE.test(String(opts.id || "")) ? String(opts.id) : "ref-shapes";
    const existsRef = doc.layers.some(l => l.id === targetId && l.kind === "ref");
    const collidesNonRef = doc.layers.some(l => l.id === targetId && l.kind !== "ref");
    if (collidesNonRef) targetId = nextLayerId(doc, "ref");
    const layerName = cleanLine(opts.layerName || opts.name, 80) || "Reference outline";
    const note = cleanText(opts.note || ("Read-only vector reference from " + cleaned.source + (cleaned.sourceHash ? " (hash " + cleaned.sourceHash.slice(0, 12) + ")" : "") + "."), 2000);
    if (existsRef) {
      const next = doc.layers.map(l => l.id === targetId ? Object.assign({}, l, { name: layerName, note, items: [cleaned] }) : l);
      return withStep(doc, next, "Update reference: " + cleaned.name, record);
    }
    if (doc.layers.length >= LIMITS.layers) return doc;
    const layer = cleanLayer({ id: targetId, name: layerName, kind: "ref", visible: true, opacity: 0.9, note, items: [cleaned] }, doc.layers.length);
    const next = doc.layers.concat([layer]);
    return withStep(doc, next, "Add reference: " + cleaned.name, record);
  }

  function referenceStale(doc, liveHashMap) {
    if (!doc || !Array.isArray(doc.layers)) return [];
    const stale = [];
    for (const layer of doc.layers) {
      if (layer.kind !== "ref") continue;
      for (const it of layer.items || []) {
        if (it.kind !== "ref") continue;
        const live = typeof liveHashMap === "string"
          ? liveHashMap
          : (liveHashMap && typeof liveHashMap === "object")
            ? (liveHashMap[it.name] || liveHashMap[layer.id] || liveHashMap[it.source] || "")
            : "";
        if (live && it.sourceHash && live !== it.sourceHash) {
          stale.push({ layerId: layer.id, layerName: layer.name, name: it.name, recordedHash: it.sourceHash, liveHash: live });
        }
      }
    }
    return stale;
  }

  function setPhoto(doc, layerId, dataUrl, edit, record) {
    if (!doc) return doc;
    const cleaned = cleanItem({ kind: "photo", src: dataUrl, edit }, "photo");
    if (!cleaned) return doc;
    let found = false;
    const next = doc.layers.map(l => {
      if (l.id !== layerId || l.kind !== "photo") return l;
      found = true;
      return Object.assign({}, l, { items: [cleaned] });
    });
    if (!found) return doc;
    return withStep(doc, next, "Set photo", record);
  }

  function recolorLayer(doc, layerId, newColor, record) {
    if (!doc || !isColorRef(newColor) || newColor === "transparent") return doc;
    const color = cleanColor(newColor, "token:sky");
    let label = "";
    const next = doc.layers.map(l => {
      if (l.id !== layerId || l.kind === "ref") return l;
      label = "Recolor " + l.name;
      const items = l.items.map(it => {
        if ((it.kind === "stroke" || it.kind === "fill") && it.tool === "brush") {
          return Object.assign({}, it, { color });
        }
        if (it.kind === "stamp" || it.kind === "text") {
          return Object.assign({}, it, { color });
        }
        if (it.kind === "bezier" || it.kind === "shape") {
          return Object.assign({}, it, {
            fill: it.fill === "transparent" ? "transparent" : color,
            stroke: it.stroke === "transparent" ? "transparent" : color,
          });
        }
        if (it.kind === "gradient" && Array.isArray(it.stops) && it.stops.length) {
          return Object.assign({}, it, {
            stops: it.stops.map((s, i) => i === 0 ? Object.assign({}, s, { color }) : s),
          });
        }
        return it;
      });
      return Object.assign({}, l, { items });
    });
    if (!label) return doc;
    return withStep(doc, next, label, record);
  }

  function setMeta(doc, patch) {
    if (!doc || !plain(patch)) return doc;
    const meta = Object.assign({}, doc.meta, {
      author: patch.author !== undefined ? cleanLine(patch.author, 120) : doc.meta.author,
      license: patch.license !== undefined ? cleanLine(patch.license, 80) : doc.meta.license,
      placeholder: patch.placeholder !== undefined ? patch.placeholder === true : doc.meta.placeholder,
      note: patch.note !== undefined ? cleanText(patch.note, 2000) : doc.meta.note,
    });
    return Object.assign({}, doc, {
      title: patch.title !== undefined ? (cleanLine(patch.title, 120) || doc.title) : doc.title,
      background: patch.background !== undefined
        ? (patch.background === "transparent" ? "transparent" : cleanColor(patch.background, "token:paper"))
        : doc.background,
      meta,
    });
  }

  function canonicalText(value) {
    if (value === null || typeof value !== "object") return JSON.stringify(value);
    if (Array.isArray(value)) return "[" + value.map(v => v === undefined ? "null" : canonicalText(v)).join(",") + "]";
    const keys = Object.keys(value).filter(k => value[k] !== undefined).sort();
    return "{" + keys.map(k => JSON.stringify(k) + ":" + canonicalText(value[k])).join(",") + "}";
  }

  const hashCache = new WeakMap();
  const visualCache = new WeakMap();

  function hashArt(doc, hashFn) {
    const fn = typeof hashFn === "function"
      ? hashFn
      : (typeof window !== "undefined" && window.FDIP && window.FDIP.kernel && typeof window.FDIP.kernel.hashCanonical === "function")
        ? window.FDIP.kernel.hashCanonical
        : null;
    if (doc && typeof doc === "object" && hashCache.has(doc)) {
      const hit = hashCache.get(doc);
      if (hit.fn === fn) return hit.out;
    }
    const payload = {
      id: doc.id,
      title: doc.title,
      width: doc.width,
      height: doc.height,
      background: doc.background,
      meta: doc.meta,
      layers: doc.layers,
    };
    const out = {
      hash: fn ? fn(payload) : canonicalText(payload),
      hashKind: fn ? "sha256" : "canonical",
    };
    if (doc && typeof doc === "object") hashCache.set(doc, { fn, out });
    return out;
  }

  function visualKey(doc, hashFn) {
    const fn = typeof hashFn === "function"
      ? hashFn
      : (typeof window !== "undefined" && window.FDIP && window.FDIP.kernel && typeof window.FDIP.kernel.hashCanonical === "function")
        ? window.FDIP.kernel.hashCanonical
        : null;
    if (doc && typeof doc === "object" && visualCache.has(doc)) {
      const hit = visualCache.get(doc);
      if (hit.fn === fn) return hit.out;
    }
    const payload = {
      width: doc.width,
      height: doc.height,
      background: doc.background,
      layers: (doc.layers || []).map(l => ({
        id: l.id,
        kind: l.kind,
        visible: l.visible,
        opacity: l.opacity,
        blend: l.blend || "source-over",
        tone: l.tone || null,
        warps: l.warps || null,
        redeyes: l.redeyes || null,
        items: l.items,
      })),
    };
    const out = {
      hash: fn ? fn(payload) : canonicalText(payload),
      hashKind: fn ? "sha256" : "canonical",
    };
    if (doc && typeof doc === "object") visualCache.set(doc, { fn, out });
    return out;
  }

  // In-house placeholder built solely from PlayCED Art Studio primitives across 5 process stages.
  function placeholderPiece() {
    const W = 640, H = 480, cx = 320, cy = 240, step = 62, unitR = 29;
    let doc = read({
      kind: KIND,
      schemaVersion: SCHEMA_VERSION,
      id: "playced-honeycomb-emblem",
      title: "Honeycomb Emblem",
      width: W,
      height: H,
      background: "transparent",
      meta: {
        author: "PlayCED (in-house placeholder)",
        license: "CC0-1.0 (placeholder)",
        placeholder: true,
        note: "Made in-house with PlayCED Art Studio primitives. Replace with your own artwork whenever ready.",
        madeWith: "PlayCED Art Studio",
      },
      layers: [
        {
          id: "guide-ring",
          name: "Container guide",
          kind: "shapes",
          visible: true,
          opacity: 1,
          note: "Outer circular frame and subtle hexagonal guide inspired by the 19-circle honeycomb packing.",
          items: [
            { kind: "shape", shape: "circle", cx, cy, r: 176, fill: "token:paper", stroke: "token:best", strokeWidth: 4 },
            { kind: "shape", shape: "hexagon", cx, cy, r: 162, fill: "transparent", stroke: "token:sky", strokeWidth: 2 },
          ],
        },
      ],
      steps: [],
    });
    doc = Object.assign({}, doc, {
      steps: [{ label: "1. Container & golden guide", layers: clone(doc.layers) }],
    });

    // Layer 2: 19-circle honeycomb core (1 center + 6 ring 1 + 12 ring 2).
    doc = addLayer(doc, {
      id: "honeycomb-core",
      name: "19-circle core",
      kind: "shapes",
      opacity: 0.92,
      note: "Hexagonal packing: 1 + 6 + 12 = 19 equal units around one center (Fodor 1999, SOURCES.md).",
    }, false);
    const coreItems = [];
    const seenHex = [];
    const addHex = (q, r) => {
      const px = cx + step * (q + r / 2);
      const py = cy + step * (r * Math.sqrt(3) / 2);
      seenHex.push([q, r, px, py]);
      coreItems.push({
        kind: "shape",
        shape: "circle",
        cx: round2(px),
        cy: round2(py),
        r: unitR,
        fill: q === 0 && r === 0 ? "token:mark" : "token:unit",
        stroke: "token:ink",
        strokeWidth: 2,
      });
    };
    for (let q = -2; q <= 2; q++) {
      for (let r = -2; r <= 2; r++) {
        if (Math.abs(q + r) <= 2) addHex(q, r);
      }
    }
    let layers = doc.layers.map(l => l.id === "honeycomb-core" ? Object.assign({}, l, { items: coreItems }) : l);
    doc = withStep(doc, layers, "2. 19-circle honeycomb core", true);

    // Layer 3: 18 small fillers seated in the equilateral hollows of the inner 19-circle lattice.
    doc = addLayer(doc, {
      id: "hollow-fillers",
      name: "Hollow fillers",
      kind: "shapes",
      opacity: 1,
      note: "Eighteen 1/10-width-inspired accent fillers placed in triangular gaps between the core circles.",
    }, false);
    const coordMap = new Map(seenHex.map(([q, r, px, py]) => [q + "," + r, [px, py]]));
    const fillerItems = [];
    const triList = [];
    for (const [q, r] of seenHex) {
      const a = coordMap.get(q + "," + r);
      const b = coordMap.get((q + 1) + "," + r);
      const c = coordMap.get(q + "," + (r + 1));
      if (a && b && c) triList.push([a, b, c]);
      const d = coordMap.get((q + 1) + "," + (r - 1));
      if (a && b && d) triList.push([a, b, d]);
    }
    for (const tri of triList.slice(0, 18)) {
      const fx = (tri[0][0] + tri[1][0] + tri[2][0]) / 3;
      const fy = (tri[0][1] + tri[1][1] + tri[2][1]) / 3;
      fillerItems.push({
        kind: "shape",
        shape: "circle",
        cx: round2(fx),
        cy: round2(fy),
        r: 6,
        fill: "token:filler",
        stroke: "token:ink",
        strokeWidth: 1,
      });
    }
    layers = doc.layers.map(l => l.id === "hollow-fillers" ? Object.assign({}, l, { items: fillerItems }) : l);
    doc = withStep(doc, layers, "3. Small 1/10 fillers in hollows", true);

    // Layer 4: Hand-painted accent strokes and framing highlight ring.
    doc = addLayer(doc, {
      id: "paint-highlights",
      name: "Paint highlights",
      kind: "paint",
      opacity: 0.9,
      note: "Freehand highlight strokes drawn with the Art Studio brush layer to show painted + geometric layers together.",
    }, false);
    const arcPts = (radius, startDeg, endDeg, count) => {
      const pts = [];
      for (let i = 0; i <= count; i++) {
        const a = ((startDeg + (endDeg - startDeg) * (i / count)) * Math.PI) / 180;
        pts.push([round2(cx + radius * Math.cos(a)), round2(cy + radius * Math.sin(a))]);
      }
      return pts;
    };
    const paintItems = [
      { kind: "stroke", tool: "brush", color: "token:sky", width: 8, soft: 0.2, points: arcPts(196, 200, 325, 22) },
      { kind: "stroke", tool: "brush", color: "token:rows", width: 6, soft: 0.1, points: arcPts(196, 25, 130, 18) },
      { kind: "stroke", tool: "brush", color: "token:mark", width: 5, soft: 0.2, points: arcPts(16, 210, 330, 8) },
    ];
    layers = doc.layers.map(l => l.id === "paint-highlights" ? Object.assign({}, l, { items: paintItems }) : l);
    doc = withStep(doc, layers, "4. Hand-painted highlight strokes", true);

    // Final stage: subtle outer framing ring on the guide layer.
    layers = doc.layers.map(l => {
      if (l.id !== "guide-ring") return l;
      return Object.assign({}, l, {
        items: l.items.concat([
          { kind: "shape", shape: "circle", cx, cy, r: 212, fill: "transparent", stroke: "token:rows", strokeWidth: 2 },
        ]),
      });
    });
    doc = withStep(doc, layers, "5. Outer framing ring", true);
    return doc;
  }

  function storySteps(doc, maxCount) {
    if (!doc || !Array.isArray(doc.steps) || !doc.steps.length) return [];
    const total = doc.steps.length;
    const want = Math.max(1, Math.min(total, Math.floor(Number(maxCount) || 5)));
    const picks = [];
    if (want === 1) {
      picks.push(total - 1);
    } else {
      for (let i = 0; i < want; i++) {
        const idx = Math.round((i * (total - 1)) / (want - 1));
        if (picks[picks.length - 1] !== idx) picks.push(idx);
      }
    }
    return picks.map(idx => ({
      index: idx,
      total,
      label: doc.steps[idx].label,
      doc: Object.assign({}, doc, { layers: clone(doc.steps[idx].layers) }),
    }));
  }

  function shapePathPoints(it) {
    const pts = [];
    if (it.shape === "hexagon") {
      for (let i = 0; i < 6; i++) {
        const a = (i * Math.PI) / 3 - Math.PI / 6;
        pts.push([round2(it.cx + it.r * Math.cos(a)), round2(it.cy + it.r * Math.sin(a))]);
      }
      return pts;
    }
    if (it.shape === "star") {
      for (let i = 0; i < 10; i++) {
        const rr = i % 2 === 0 ? it.r : it.r * 0.44;
        const a = (i * Math.PI) / 5 - Math.PI / 2;
        pts.push([round2(it.cx + rr * Math.cos(a)), round2(it.cy + rr * Math.sin(a))]);
      }
      return pts;
    }
    return it.points || [];
  }

  function refDisplayPoints(corners, w, h) {
    if (!Array.isArray(corners) || !corners.length) return [];
    const xs = corners.map(p => p[0]), ys = corners.map(p => p[1]);
    const minX = Math.min(...xs), maxX = Math.max(...xs);
    const minY = Math.min(...ys), maxY = Math.max(...ys);
    const inside = minX >= 0 && maxX <= w && minY >= 0 && maxY <= h && (maxX - minX) >= 32 && (maxY - minY) >= 32;
    if (inside) return corners;
    const bw = Math.max(1, maxX - minX), bh = Math.max(1, maxY - minY);
    const scale = Math.min((w * 0.72) / bw, (h * 0.72) / bh);
    const mx = (minX + maxX) / 2, my = (minY + maxY) / 2;
    return corners.map(p => [round2(w / 2 + (p[0] - mx) * scale), round2(h / 2 - (p[1] - my) * scale)]);
  }

  function applyClipOnCtx(targetCtx, it, width, height) {
    if (!it || !Array.isArray(it.clip) || it.clip.length < 3) return false;
    targetCtx.beginPath();
    if (it.clipInvert) {
      targetCtx.rect(0, 0, width, height);
    }
    it.clip.forEach((p, i) => (i ? targetCtx.lineTo(p[0], p[1]) : targetCtx.moveTo(p[0], p[1])));
    targetCtx.closePath();
    targetCtx.clip(it.clipInvert ? "evenodd" : "nonzero");
    return true;
  }

  function patternGridSize(preset, customPattern) {
    return (preset === "custom" && typeof customPattern === "string" && customPattern.length === 256) ? 16 : 8;
  }

  function patternCells(preset, customPattern) {
    const bits = (preset === "custom" && PAT_RE.test(customPattern || ""))
      ? customPattern
      : (PATTERN_GRIDS[preset] || PATTERN_GRIDS.splatter);
    const n = bits.length === 256 ? 16 : 8;
    const cells = [];
    for (let y = 0; y < n; y++) {
      for (let x = 0; x < n; x++) {
        if (bits[y * n + x] === "1") cells.push([x, y]);
      }
    }
    return cells;
  }

  function isVariableStroke(it) {
    if (!it || it.tool === "eraser") return false;
    return (it.taperStart > 0) || (it.taperEnd > 0) || it.pressureSensitive === true || (it.nib && it.nib !== "round");
  }

  function strokeRibbonPolygon(it) {
    if (!it || !Array.isArray(it.points) || it.points.length < 2) return null;
    const pts = it.points;
    const n = pts.length;
    const weight = Number.isFinite(it.weight) ? it.weight : 1;
    const baseW = (it.style === "wash" ? it.width * 1.8 : it.width) * weight;
    const nib = NIB_KINDS.includes(it.nib) ? it.nib : "round";
    let tStart = num(it.taperStart, 0, 100, 0) / 100;
    let tEnd = num(it.taperEnd, 0, 100, 0) / 100;
    if (nib === "tapered" && tStart === 0 && tEnd === 0) {
      tStart = 0.16;
      tEnd = 0.28;
    }
    const dists = [0];
    for (let i = 1; i < n; i++) {
      dists.push(dists[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    }
    const totalLen = dists[n - 1] || 1;
    const left = [];
    const right = [];
    const calX = Math.cos(-Math.PI / 5);
    const calY = Math.sin(-Math.PI / 5);
    for (let i = 0; i < n; i++) {
      const p = pts[i];
      const frac = dists[i] / totalLen;
      let mult = 1;
      if (it.pressureSensitive && p.length >= 3 && Number.isFinite(p[2])) {
        mult *= Math.max(0.12, Math.min(1.5, p[2]));
      }
      if (tStart > 0 && frac < tStart) {
        mult *= Math.max(0.08, Math.sin((frac / tStart) * (Math.PI / 2)));
      }
      if (tEnd > 0 && frac > 1 - tEnd) {
        mult *= Math.max(0.08, Math.sin(((1 - frac) / tEnd) * (Math.PI / 2)));
      }
      const hw = Math.max(0.5, (baseW * mult) / 2);
      let nx = 0, ny = 1;
      if (nib === "calligraphy") {
        nx = calX;
        ny = calY;
      } else if (nib === "flat") {
        nx = 0;
        ny = 1;
      } else {
        const prev = pts[Math.max(0, i - 1)];
        const next = pts[Math.min(n - 1, i + 1)];
        const tx = next[0] - prev[0];
        const ty = next[1] - prev[1];
        const len = Math.hypot(tx, ty) || 1;
        nx = -ty / len;
        ny = tx / len;
      }
      left.push([round2(p[0] + nx * hw), round2(p[1] + ny * hw)]);
      right.push([round2(p[0] - nx * hw), round2(p[1] - ny * hw)]);
    }
    return left.concat(right.reverse());
  }

  function fontCssOf(it) {
    const style = it.italic ? "italic " : "";
    const fw = TEXT_WEIGHTS[it.weight] || (it.weight === "thin" ? "300" : "700");
    const fam = FONT_STACKS[it.font] || FONT_STACKS.sans;
    return style + fw + " " + it.size + "px " + fam;
  }

  function drawTextOnCtx(targetCtx, it, colorFn) {
    if (!it || !it.text) return;
    targetCtx.save();
    targetCtx.font = fontCssOf(it);
    targetCtx.textBaseline = "middle";
    const lines = String(it.text).split("\n");
    const lh = num(it.lineHeight, 0.9, 2.4, 1.25) * it.size;
    const kern = num(it.kerning, -4, 24, 0);
    const align = it.align === "center" || it.align === "right" ? it.align : "left";
    const rot = num(it.rotation, -360, 360, 0);
    targetCtx.translate(it.x, it.y);
    if (rot !== 0) targetCtx.rotate((rot * Math.PI) / 180);
    const fillCol = resolveColor(it.color, colorFn);
    const hasOutline = it.outline && it.outline !== "transparent" && num(it.outlineWidth, 0, 12, 0) > 0;
    const outlineCol = hasOutline ? resolveColor(it.outline, colorFn) : "";
    const drawLineText = (lineStr, yPos) => {
      if (kern === 0) {
        targetCtx.textAlign = align;
        if (hasOutline) {
          targetCtx.strokeStyle = outlineCol;
          targetCtx.lineWidth = it.outlineWidth * 2;
          targetCtx.lineJoin = "round";
          targetCtx.strokeText(lineStr, 0, yPos);
        }
        targetCtx.fillStyle = fillCol;
        targetCtx.fillText(lineStr, 0, yPos);
        return;
      }
      targetCtx.textAlign = "left";
      const chars = Array.from(lineStr);
      const widths = chars.map(ch => targetCtx.measureText(ch).width);
      const totalW = widths.reduce((a, b) => a + b, 0) + Math.max(0, chars.length - 1) * kern;
      let cx = align === "center" ? -totalW / 2 : align === "right" ? -totalW : 0;
      for (let i = 0; i < chars.length; i++) {
        if (hasOutline) {
          targetCtx.strokeStyle = outlineCol;
          targetCtx.lineWidth = it.outlineWidth * 2;
          targetCtx.lineJoin = "round";
          targetCtx.strokeText(chars[i], cx, yPos);
        }
        targetCtx.fillStyle = fillCol;
        targetCtx.fillText(chars[i], cx, yPos);
        cx += widths[i] + kern;
      }
    };
    const startY = -((lines.length - 1) * lh) / 2;
    lines.forEach((ln, idx) => drawLineText(ln, startY + idx * lh));
    targetCtx.restore();
  }

  function drawFillOnCtx(targetCtx, it, colorFn, width, height) {
    if (!it) return;
    targetCtx.save();
    applyClipOnCtx(targetCtx, it, width || 640, height || 480);
    targetCtx.globalAlpha *= num(it.opacity, 0.05, 1, 1);
    if (it.tool === "eraser") {
      targetCtx.globalCompositeOperation = "destination-out";
      targetCtx.fillStyle = resolveColor("token:ink", colorFn);
    } else {
      targetCtx.globalCompositeOperation = "source-over";
      targetCtx.fillStyle = resolveColor(it.color, colorFn);
    }
    targetCtx.fillRect(0, 0, width || 640, height || 480);
    targetCtx.restore();
  }

  function drawStrokeOnCtx(targetCtx, it, colorFn, width, height) {
    if (!it || !it.points || !it.points.length) return;
    targetCtx.save();
    applyClipOnCtx(targetCtx, it, width || 640, height || 480);
    const weight = Number.isFinite(it.weight) ? it.weight : 1;
    const strokeOp = Number.isFinite(it.opacity) ? it.opacity : 1;
    const effW = (it.style === "wash" ? it.width * 1.8 : it.width) * weight;
    targetCtx.globalAlpha *= strokeOp;
    targetCtx.lineCap = "round";
    targetCtx.lineJoin = "round";
    targetCtx.lineWidth = Math.max(0.5, effW);
    if (it.tool === "eraser") {
      targetCtx.globalCompositeOperation = "destination-out";
      targetCtx.strokeStyle = resolveColor("token:ink", colorFn);
    } else {
      targetCtx.globalCompositeOperation = "source-over";
      const col = resolveColor(it.color, colorFn);
      targetCtx.strokeStyle = col;
      targetCtx.fillStyle = col;
      if (it.style === "wash") {
        targetCtx.globalAlpha *= 0.32;
      } else if (it.style === "soft") {
        targetCtx.globalAlpha *= 0.62;
        targetCtx.shadowBlur = Math.max(4, effW * 0.45);
        targetCtx.shadowColor = col;
      }
      if (it.texture && it.texture !== "none") {
        const rand = mulberry32(it.seed || 1);
        const cells = patternCells(it.texture, it.customPattern);
        const gridN = patternGridSize(it.texture, it.customPattern);
        const radius = Math.max(2, effW * 0.55);
        const step = Math.max(1, Math.floor(it.points.length / 180));
        for (let i = 0; i < it.points.length; i += step) {
          const [px, py] = it.points[i];
          if (it.texture === "splatter" || it.texture === "stipple" || it.texture === "grain") {
            const count = it.texture === "grain" ? 5 : 4;
            for (let k = 0; k < count; k++) {
              const ang = rand() * Math.PI * 2;
              const dist = Math.pow(rand(), 0.7) * radius * 1.8;
              const dr = Math.max(0.8, (0.6 + rand() * 1.4) * Math.sqrt(effW) * 0.55);
              targetCtx.beginPath();
              targetCtx.arc(px + Math.cos(ang) * dist, py + Math.sin(ang) * dist, dr, 0, Math.PI * 2);
              targetCtx.fill();
            }
          } else {
            const cellSize = Math.max(0.8, (radius * 2) / gridN);
            const ox = px - radius, oy = py - radius;
            for (let ci = 0; ci < cells.length; ci++) {
              const [cx, cy] = cells[ci];
              targetCtx.fillRect(ox + cx * cellSize, oy + cy * cellSize, cellSize * 0.92, cellSize * 0.92);
            }
          }
        }
        targetCtx.restore();
        return;
      }
      if (isVariableStroke(it) && it.points.length >= 2) {
        const poly = strokeRibbonPolygon(it);
        if (poly && poly.length >= 3) {
          targetCtx.beginPath();
          poly.forEach((p, i) => (i ? targetCtx.lineTo(p[0], p[1]) : targetCtx.moveTo(p[0], p[1])));
          targetCtx.closePath();
          targetCtx.fill();
          targetCtx.restore();
          return;
        }
      }
    }
    targetCtx.beginPath();
    if (it.points.length === 1) {
      targetCtx.moveTo(it.points[0][0], it.points[0][1]);
      targetCtx.lineTo(it.points[0][0] + 0.1, it.points[0][1]);
    } else {
      it.points.forEach((p, i) => (i ? targetCtx.lineTo(p[0], p[1]) : targetCtx.moveTo(p[0], p[1])));
    }
    targetCtx.stroke();
    targetCtx.restore();
  }

  function drawStampOnCtx(targetCtx, it, colorFn, width, height) {
    if (!it) return;
    targetCtx.save();
    applyClipOnCtx(targetCtx, it, width || 640, height || 480);
    targetCtx.globalAlpha *= num(it.opacity, 0.05, 1, 1);
    targetCtx.translate(it.x, it.y);
    targetCtx.rotate((num(it.rotation, -360, 360, 0) * Math.PI) / 180);
    const col = resolveColor(it.color, colorFn);
    targetCtx.fillStyle = col;
    targetCtx.strokeStyle = col;
    const sz = num(it.size, 6, 400, 48);
    if (it.preset === "splatter") {
      const rand = mulberry32(it.seed || 1);
      for (let i = 0; i < 18; i++) {
        const ang = rand() * Math.PI * 2;
        const dist = Math.pow(rand(), 0.75) * sz * 0.55;
        const dr = Math.max(1.2, (0.04 + rand() * 0.12) * sz);
        targetCtx.beginPath();
        targetCtx.arc(Math.cos(ang) * dist, Math.sin(ang) * dist, dr, 0, Math.PI * 2);
        targetCtx.fill();
      }
    } else {
      const cells = patternCells(it.preset, it.customPattern);
      const gridN = patternGridSize(it.preset, it.customPattern);
      const cell = sz / gridN;
      const half = sz / 2;
      for (let i = 0; i < cells.length; i++) {
        const [cx, cy] = cells[i];
        targetCtx.fillRect(-half + cx * cell, -half + cy * cell, cell * 0.92, cell * 0.92);
      }
    }
    targetCtx.restore();
  }

  function drawGradientOnCtx(targetCtx, it, colorFn, width, height) {
    if (!it || !Array.isArray(it.stops) || it.stops.length < 2) return;
    targetCtx.save();
    applyClipOnCtx(targetCtx, it, width, height);
    targetCtx.globalAlpha *= num(it.opacity, 0.05, 1, 1);
    let grad = null;
    if (it.mode === "radial") {
      const rad = Math.max(4, Math.hypot(it.x1 - it.x0, it.y1 - it.y0));
      grad = targetCtx.createRadialGradient(it.x0, it.y0, 0, it.x0, it.y0, rad);
    } else {
      grad = targetCtx.createLinearGradient(it.x0, it.y0, it.x1, it.y1);
    }
    it.stops.forEach(s => {
      grad.addColorStop(num(s.at, 0, 1, 0), resolveColor(s.color, colorFn));
    });
    targetCtx.fillStyle = grad;
    targetCtx.fillRect(0, 0, width, height);
    targetCtx.restore();
  }

  function drawBezierOnCtx(targetCtx, it, colorFn) {
    if (!it || !Array.isArray(it.nodes) || it.nodes.length < 2) return;
    targetCtx.save();
    targetCtx.beginPath();
    const first = it.nodes[0];
    targetCtx.moveTo(first.x, first.y);
    for (let i = 1; i < it.nodes.length; i++) {
      const prev = it.nodes[i - 1];
      const cur = it.nodes[i];
      targetCtx.bezierCurveTo(prev.outX, prev.outY, cur.inX, cur.inY, cur.x, cur.y);
    }
    if (it.closed && it.nodes.length > 2) {
      const last = it.nodes[it.nodes.length - 1];
      targetCtx.bezierCurveTo(last.outX, last.outY, first.inX, first.inY, first.x, first.y);
      targetCtx.closePath();
    }
    if (it.closed && it.fill !== "transparent") {
      targetCtx.fillStyle = resolveColor(it.fill, colorFn);
      targetCtx.fill();
    }
    if (it.stroke !== "transparent" && it.strokeWidth > 0) {
      targetCtx.lineWidth = it.strokeWidth;
      targetCtx.strokeStyle = resolveColor(it.stroke, colorFn);
      targetCtx.lineCap = "round";
      targetCtx.lineJoin = "round";
      targetCtx.stroke();
    }
    targetCtx.restore();
  }

  function renderLayerSet(g, layers, targetDoc, o) {
    const { colorFn, makeCanvas, ImageCtor, photoCache, onPhotoLoad, drawing, skipEffects } = o;
    const W = targetDoc.width;
    const H = targetDoc.height;
    layers.forEach(layer => {
      if (!layer.visible) return;
      const needsOffscreen = layer.kind === "paint" || (!skipEffects && hasLayerEffects(layer));
      const drawInto = needsOffscreen ? makeCanvas() : null;
      let cg = g;
      if (drawInto) {
        drawInto.width = W;
        drawInto.height = H;
        cg = drawInto.getContext("2d", { willReadFrequently: !skipEffects && hasLayerEffects(layer) });
      }
      if (!drawInto) {
        g.save();
        g.globalAlpha *= layer.opacity;
        if (layer.blend && layer.blend !== "source-over") g.globalCompositeOperation = layer.blend;
      }

      if (layer.kind === "paint") {
        layer.items.forEach(it => {
          if (it.kind === "stamp") drawStampOnCtx(cg, it, colorFn, W, H);
          else if (it.kind === "fill") drawFillOnCtx(cg, it, colorFn, W, H);
          else drawStrokeOnCtx(cg, it, colorFn, W, H);
        });
        if (drawing && drawing.layerId === layer.id) {
          if (drawing.kind === "stamp") drawStampOnCtx(cg, drawing, colorFn, W, H);
          else if (drawing.kind === "fill") drawFillOnCtx(cg, drawing, colorFn, W, H);
          else if (Array.isArray(drawing.strokes)) drawing.strokes.forEach(st => drawStrokeOnCtx(cg, st, colorFn, W, H));
          else drawStrokeOnCtx(cg, drawing, colorFn, W, H);
        }
      } else if (layer.kind === "gradient") {
        layer.items.forEach(it => drawGradientOnCtx(cg, it, colorFn, W, H));
      } else if (layer.kind === "ref") {
        layer.items.forEach(it => {
          if (it.kind !== "ref" || !it.corners || it.corners.length < 3) return;
          const pts = refDisplayPoints(it.corners, W, H);
          cg.save();
          if (typeof cg.setLineDash === "function") cg.setLineDash([8, 6]);
          cg.strokeStyle = resolveColor(it.stroke, colorFn);
          cg.lineWidth = it.strokeWidth || 2;
          cg.beginPath();
          pts.forEach((p, i) => (i ? cg.lineTo(p[0], p[1]) : cg.moveTo(p[0], p[1])));
          cg.closePath();
          cg.stroke();
          cg.restore();
        });
      } else if (layer.kind === "photo") {
        layer.items.forEach(it => {
          if (!ImageCtor) return;
          const e = it.edit || { x: 0, y: 0, scale: 1, opacity: 1 };
          let img = photoCache ? photoCache.get(it.src) : null;
          if (!img) {
            img = new ImageCtor();
            if (onPhotoLoad) img.onload = onPhotoLoad;
            img.src = it.src;
            if (photoCache) photoCache.set(it.src, img);
          }
          if (img.complete && img.naturalWidth > 0) {
            cg.save();
            cg.globalAlpha *= e.opacity;
            const dw = W * e.scale;
            const dh = H * e.scale;
            const ratio = Math.min(dw / img.naturalWidth, dh / img.naturalHeight);
            const rw = img.naturalWidth * ratio;
            const rh = img.naturalHeight * ratio;
            cg.drawImage(img, e.x + (dw - rw) / 2, e.y + (dh - rh) / 2, rw, rh);
            cg.restore();
          }
        });
      } else {
        layer.items.forEach(it => {
          if (it.kind === "fill") {
            drawFillOnCtx(cg, it, colorFn, W, H);
            return;
          }
          if (it.kind === "gradient") {
            drawGradientOnCtx(cg, it, colorFn, W, H);
            return;
          }
          if (it.kind === "bezier") {
            drawBezierOnCtx(cg, it, colorFn);
            return;
          }
          if (it.kind === "text") {
            drawTextOnCtx(cg, it, colorFn);
            return;
          }
          cg.beginPath();
          if (it.shape === "circle") {
            cg.arc(it.cx, it.cy, it.r, 0, Math.PI * 2);
          } else if (it.shape === "rect" || it.shape === "band") {
            cg.rect(it.x, it.y, it.w, it.h);
          } else if (it.shape === "arc") {
            cg.arc(it.cx, it.cy, it.r, (it.startDeg * Math.PI) / 180, (it.endDeg * Math.PI) / 180, it.endDeg < it.startDeg);
          } else {
            const pts = shapePathPoints(it);
            pts.forEach((p, i) => (i ? cg.lineTo(p[0], p[1]) : cg.moveTo(p[0], p[1])));
            cg.closePath();
          }
          if (it.shape !== "arc" && it.fill !== "transparent") {
            cg.fillStyle = resolveColor(it.fill, colorFn);
            cg.fill();
          }
          if (it.stroke !== "transparent" && it.strokeWidth > 0) {
            cg.lineWidth = it.strokeWidth;
            cg.strokeStyle = resolveColor(it.stroke, colorFn);
            cg.lineCap = "round";
            cg.lineJoin = "round";
            cg.stroke();
          }
        });
      }

      if (drawInto) {
        if (!skipEffects && hasLayerEffects(layer) && typeof cg.getImageData === "function") {
          try {
            const imgData = cg.getImageData(0, 0, W, H);
            applyToneToPixels(imgData.data, W, H, layer.tone, layer.redeyes, layer.warps);
            cg.putImageData(imgData, 0, 0);
          } catch (e) { /* tainted canvas guard */ }
        }
        g.save();
        g.globalAlpha *= layer.opacity;
        if (layer.blend && layer.blend !== "source-over") g.globalCompositeOperation = layer.blend;
        g.drawImage(drawInto, 0, 0);
        g.restore();
      } else {
        g.restore();
      }
    });
  }

  // Shared Canvas renderer for Art Studio and Project Showcase (Principle 17).
  // Pure with respect to globals: accepts makeCanvas, ImageCtor, photoCache, onPhotoLoad, skipEffects, and onion via opts.
  function renderCanvas(targetCanvas, targetDoc, opts) {
    if (!targetCanvas || !targetDoc) return;
    const o = plain(opts) ? opts : {};
    const colorFn = typeof o.colorFn === "function" ? o.colorFn : null;
    const makeCanvas = typeof o.makeCanvas === "function"
      ? o.makeCanvas
      : () => (targetCanvas.ownerDocument ? targetCanvas.ownerDocument.createElement("canvas") : null);
    const ImageCtor = o.ImageCtor || (typeof Image !== "undefined" ? Image : null);
    const photoCache = o.photoCache instanceof Map ? o.photoCache : null;
    const onPhotoLoad = typeof o.onPhotoLoad === "function" ? o.onPhotoLoad : null;
    const drawing = o.drawing || null;
    const skipEffects = o.skipEffects === true;

    if (targetCanvas.width !== targetDoc.width) targetCanvas.width = targetDoc.width;
    if (targetCanvas.height !== targetDoc.height) targetCanvas.height = targetDoc.height;
    const g = targetCanvas.getContext("2d");
    if (!g) return;
    g.clearRect(0, 0, targetDoc.width, targetDoc.height);
    if (targetDoc.background !== "transparent") {
      g.fillStyle = resolveColor(targetDoc.background, colorFn);
      g.fillRect(0, 0, targetDoc.width, targetDoc.height);
    }
    const ctxOpts = { colorFn, makeCanvas, ImageCtor, photoCache, onPhotoLoad, drawing, skipEffects };
    if (o.onion && targetDoc.animation && Array.isArray(targetDoc.animation.frames) && targetDoc.animation.frames.length > 1) {
      const idx = targetDoc.animation.activeFrame;
      const prev = targetDoc.animation.frames[idx - 1];
      const next = targetDoc.animation.frames[idx + 1];
      if (prev && targetDoc.animation.onionPrev > 0) {
        g.save();
        g.globalAlpha = targetDoc.animation.onionPrev;
        renderLayerSet(g, prev.layers, targetDoc, Object.assign({}, ctxOpts, { drawing: null }));
        g.restore();
      }
      if (next && targetDoc.animation.onionNext > 0) {
        g.save();
        g.globalAlpha = targetDoc.animation.onionNext;
        renderLayerSet(g, next.layers, targetDoc, Object.assign({}, ctxOpts, { drawing: null }));
        g.restore();
      }
    }
    renderLayerSet(g, targetDoc.layers, targetDoc, ctxOpts);
  }

  function svgStrokePath(points) {
    if (!points || !points.length) return "";
    if (points.length === 1) {
      return "M" + points[0][0] + " " + points[0][1] + " L" + (points[0][0] + 0.1) + " " + points[0][1];
    }
    return points.map((p, i) => (i ? "L" : "M") + p[0] + " " + p[1]).join(" ");
  }

  function toSvg(doc, colorFn) {
    const defs = [];
    const body = [];
    let clipIdx = 0;
    let gradIdx = 0;
    const makeClipAttr = it => {
      if (!it || !Array.isArray(it.clip) || it.clip.length < 3) return "";
      const cid = "artClip_" + (clipIdx++);
      const poly = it.clip.map(p => p[0] + "," + p[1]).join(" ");
      if (it.clipInvert) {
        const d = "M0,0 H" + doc.width + " V" + doc.height + " H0 Z M" + it.clip.map(p => p[0] + "," + p[1]).join(" L") + " Z";
        defs.push('<clipPath id="' + cid + '"><path d="' + d + '" clip-rule="evenodd"/></clipPath>');
      } else {
        defs.push('<clipPath id="' + cid + '"><polygon points="' + poly + '"/></clipPath>');
      }
      return ' clip-path="url(#' + cid + ')"';
    };
    const makeGradSvg = it => {
      const gid = "artGrad_" + (gradIdx++);
      const stops = (it.stops || []).map(s => '<stop offset="' + Math.round(num(s.at, 0, 1, 0) * 100) + '%" stop-color="' + escXml(resolveColor(s.color, colorFn)) + '"/>').join("");
      if (it.mode === "radial") {
        const rad = Math.max(4, Math.round(Math.hypot(it.x1 - it.x0, it.y1 - it.y0)));
        defs.push('<radialGradient id="' + gid + '" gradientUnits="userSpaceOnUse" cx="' + it.x0 + '" cy="' + it.y0 + '" r="' + rad + '">' + stops + "</radialGradient>");
      } else {
        defs.push('<linearGradient id="' + gid + '" gradientUnits="userSpaceOnUse" x1="' + it.x0 + '" y1="' + it.y0 + '" x2="' + it.x1 + '" y2="' + it.y1 + '">' + stops + "</linearGradient>");
      }
      return '<rect width="' + doc.width + '" height="' + doc.height + '" fill="url(#' + gid + ')" opacity="' + num(it.opacity, 0.05, 1, 1).toFixed(3) + '"' + makeClipAttr(it) + "/>";
    };
    const stampSvg = it => {
      const col = escXml(resolveColor(it.color, colorFn));
      const sz = num(it.size, 6, 400, 48);
      const tf = 'transform="translate(' + it.x + " " + it.y + ") rotate(" + num(it.rotation, -360, 360, 0) + ')"';
      const op = ' opacity="' + num(it.opacity, 0.05, 1, 1).toFixed(3) + '"';
      const marks = [];
      if (it.preset === "splatter") {
        const rand = mulberry32(it.seed || 1);
        for (let i = 0; i < 18; i++) {
          const ang = rand() * Math.PI * 2;
          const dist = Math.pow(rand(), 0.75) * sz * 0.55;
          const dr = round2(Math.max(1.2, (0.04 + rand() * 0.12) * sz));
          marks.push('<circle cx="' + round2(Math.cos(ang) * dist) + '" cy="' + round2(Math.sin(ang) * dist) + '" r="' + dr + '" fill="' + col + '"/>');
        }
      } else {
        const cells = patternCells(it.preset, it.customPattern);
        const gridN = patternGridSize(it.preset, it.customPattern);
        const cell = round2(sz / gridN);
        const half = sz / 2;
        cells.forEach(([cx, cy]) => {
          marks.push('<rect x="' + round2(-half + cx * cell) + '" y="' + round2(-half + cy * cell) + '" width="' + round2(cell * 0.92) + '" height="' + round2(cell * 0.92) + '" fill="' + col + '"/>');
        });
      }
      return "<g " + tf + op + makeClipAttr(it) + ">" + marks.join("") + "</g>";
    };
    const fillSvg = it => {
      const col = escXml(resolveColor(it.color, colorFn));
      const op = round2(num(it.opacity, 0.05, 1, 1));
      const opAttr = op < 1 ? ' opacity="' + op + '"' : "";
      return '<rect width="' + doc.width + '" height="' + doc.height + '" fill="' + col + '"' + opAttr + makeClipAttr(it) + "/>";
    };
    const textSvg = it => {
      const fill = escXml(resolveColor(it.color, colorFn));
      const fw = TEXT_WEIGHTS[it.weight] || (it.weight === "thin" ? "300" : "700");
      const fam = escXml(FONT_STACKS[it.font] || FONT_STACKS.sans);
      const anchor = it.align === "center" ? "middle" : it.align === "right" ? "end" : "start";
      const italic = it.italic ? ' font-style="italic"' : "";
      const ls = num(it.kerning, -4, 24, 0) !== 0 ? ' letter-spacing="' + it.kerning + 'px"' : "";
      const rot = num(it.rotation, -360, 360, 0);
      const tf = rot !== 0 ? ' transform="rotate(' + rot + " " + it.x + " " + it.y + ')"' : "";
      const hasOutline = it.outline && it.outline !== "transparent" && num(it.outlineWidth, 0, 12, 0) > 0;
      const strokeAttr = hasOutline ? ' stroke="' + escXml(resolveColor(it.outline, colorFn)) + '" stroke-width="' + (it.outlineWidth * 2) + '" stroke-linejoin="round" paint-order="stroke"' : "";
      const lines = String(it.text || "").split("\n");
      const lh = round2(num(it.lineHeight, 0.9, 2.4, 1.25) * it.size);
      const openTag = '<text x="' + it.x + '" y="' + it.y + '" fill="' + fill + '" text-anchor="' + anchor + '" dominant-baseline="central" font-family="' + fam + '" font-size="' + it.size + '" font-weight="' + fw + '"' + italic + ls + tf + strokeAttr + ">";
      if (lines.length === 1) return openTag + escXml(lines[0]) + "</text>";
      const startDy = round2(-((lines.length - 1) * lh) / 2);
      const bodySpans = lines.map((ln, idx) => '<tspan x="' + it.x + '" dy="' + (idx === 0 ? startDy : lh) + '">' + escXml(ln) + "</tspan>").join("");
      return openTag + bodySpans + "</text>";
    };
    if (doc.background !== "transparent") {
      body.push('<rect width="' + doc.width + '" height="' + doc.height + '" fill="' + escXml(resolveColor(doc.background, colorFn)) + '"/>');
    }
    doc.layers.forEach((layer, li) => {
      if (!layer.visible) return;
      const gAttrs = 'data-layer="' + escXml(layer.id) + '" opacity="' + num(layer.opacity, 0, 1, 1).toFixed(3) + '"';
      const inner = [];
      if (layer.kind === "paint") {
        // Chronological eraser masking: each run of eraser strokes/fills masks only prior items on this layer.
        let priorHtml = "";
        let maskIdx = 0;
        let pendingErasers = [];
        const flushErasers = () => {
          if (!pendingErasers.length) return;
          if (priorHtml) {
            const mid = "artMask_" + li + "_" + (maskIdx++);
            const mItems = ['<rect width="' + doc.width + '" height="' + doc.height + '" fill="white"/>'].concat(pendingErasers);
            defs.push('<mask id="' + mid + '">' + mItems.join("") + "</mask>");
            priorHtml = '<g mask="url(#' + mid + ')">' + priorHtml + "</g>";
          }
          pendingErasers = [];
        };
        layer.items.forEach(it => {
          if (it.kind === "fill") {
            if (it.tool === "eraser") {
              pendingErasers.push('<rect width="' + doc.width + '" height="' + doc.height + '" fill="black" opacity="' + round2(num(it.opacity, 0.05, 1, 1)) + '"' + makeClipAttr(it) + "/>");
              return;
            }
            flushErasers();
            priorHtml += fillSvg(it);
            return;
          }
          if (it.kind === "stamp") {
            flushErasers();
            priorHtml += stampSvg(it);
            return;
          }
          const d = svgStrokePath(it.points);
          if (!d) return;
          if (it.tool === "eraser") {
            pendingErasers.push('<path d="' + d + '" fill="none" stroke="black" stroke-width="' + it.width + '" stroke-linecap="round" stroke-linejoin="round"/>');
            return;
          }
          flushErasers();
          const weight = Number.isFinite(it.weight) ? it.weight : 1;
          const sw = round2((it.style === "wash" ? it.width * 1.8 : it.width) * weight);
          const col = escXml(resolveColor(it.color, colorFn));
          const styleOp = it.style === "wash" ? 0.32 : it.style === "soft" ? 0.62 : 1;
          const totalOp = round2(styleOp * num(it.opacity, 0.05, 1, 1));
          const clipAttr = makeClipAttr(it);
          if (it.texture && it.texture !== "none") {
            const rand = mulberry32(it.seed || 1);
            const cells = patternCells(it.texture, it.customPattern);
            const gridN = patternGridSize(it.texture, it.customPattern);
            const radius = Math.max(2, sw * 0.55);
            const step = Math.max(1, Math.floor(it.points.length / 180));
            const parts = [];
            for (let i = 0; i < it.points.length; i += step) {
              const [px, py] = it.points[i];
              if (it.texture === "splatter" || it.texture === "stipple" || it.texture === "grain") {
                const count = it.texture === "grain" ? 5 : 4;
                for (let k = 0; k < count; k++) {
                  const ang = rand() * Math.PI * 2;
                  const dist = Math.pow(rand(), 0.7) * radius * 1.8;
                  const dr = round2(Math.max(0.8, (0.6 + rand() * 1.4) * Math.sqrt(sw) * 0.55));
                  parts.push('<circle cx="' + round2(px + Math.cos(ang) * dist) + '" cy="' + round2(py + Math.sin(ang) * dist) + '" r="' + dr + '" fill="' + col + '"/>');
                }
              } else {
                const cellSize = round2(Math.max(0.8, (radius * 2) / gridN));
                const ox = px - radius, oy = py - radius;
                cells.forEach(([cx, cy]) => {
                  parts.push('<rect x="' + round2(ox + cx * cellSize) + '" y="' + round2(oy + cy * cellSize) + '" width="' + round2(cellSize * 0.92) + '" height="' + round2(cellSize * 0.92) + '" fill="' + col + '"/>');
                });
              }
            }
            priorHtml += '<g opacity="' + totalOp + '"' + clipAttr + ">" + parts.join("") + "</g>";
          } else if (isVariableStroke(it) && it.points.length >= 2) {
            const poly = strokeRibbonPolygon(it);
            if (poly && poly.length >= 3) {
              const opAttr = totalOp < 1 ? ' opacity="' + totalOp + '"' : "";
              priorHtml += '<polygon points="' + poly.map(p => p[0] + "," + p[1]).join(" ") + '" fill="' + col + '"' + opAttr + clipAttr + "/>";
            }
          } else {
            const opAttr = totalOp < 1 ? ' stroke-opacity="' + totalOp + '"' : "";
            priorHtml += '<path d="' + d + '" fill="none" stroke="' + col + '" stroke-width="' + sw + '"' + opAttr + clipAttr + ' stroke-linecap="round" stroke-linejoin="round"/>';
          }
        });
        flushErasers();
        if (priorHtml) inner.push(priorHtml);
      } else if (layer.kind === "gradient") {
        layer.items.forEach(it => inner.push(makeGradSvg(it)));
      } else if (layer.kind === "ref") {
        layer.items.forEach(it => {
          if (it.kind !== "ref") return;
          const pts = refDisplayPoints(it.corners, doc.width, doc.height).map(p => p[0] + "," + p[1]).join(" ");
          const stroke = escXml(resolveColor(it.stroke, colorFn));
          inner.push('<polygon points="' + pts + '" fill="none" stroke="' + stroke + '" stroke-width="' + num(it.strokeWidth, 1, 16, 2) + '" stroke-dasharray="8 6" stroke-linejoin="round"/>');
        });
      } else if (layer.kind === "photo") {
        layer.items.forEach(it => {
          const e = it.edit || { x: 0, y: 0, scale: 1, opacity: 1 };
          inner.push(
            '<image href="' + escXml(it.src) + '" x="' + e.x + '" y="' + e.y
            + '" width="' + round2(doc.width * e.scale) + '" height="' + round2(doc.height * e.scale)
            + '" opacity="' + num(e.opacity, 0, 1, 1).toFixed(3) + '" preserveAspectRatio="xMidYMid meet"/>'
          );
        });
      } else {
        layer.items.forEach(it => {
          if (it.kind === "fill") {
            if (it.tool !== "eraser") inner.push(fillSvg(it));
            return;
          }
          if (it.kind === "gradient") {
            inner.push(makeGradSvg(it));
            return;
          }
          if (it.kind === "bezier" && Array.isArray(it.nodes) && it.nodes.length >= 2) {
            const first = it.nodes[0];
            let d = "M " + first.x + " " + first.y;
            for (let i = 1; i < it.nodes.length; i++) {
              const prev = it.nodes[i - 1], cur = it.nodes[i];
              d += " C " + prev.outX + " " + prev.outY + " " + cur.inX + " " + cur.inY + " " + cur.x + " " + cur.y;
            }
            if (it.closed && it.nodes.length > 2) {
              const last = it.nodes[it.nodes.length - 1];
              d += " C " + last.outX + " " + last.outY + " " + first.inX + " " + first.inY + " " + first.x + " " + first.y + " Z";
            }
            const fill = it.closed ? escXml(resolveColor(it.fill, colorFn)) : "none";
            const stroke = escXml(resolveColor(it.stroke, colorFn));
            inner.push('<path d="' + d + '" fill="' + fill + '" stroke="' + stroke + '" stroke-width="' + num(it.strokeWidth, 0, 40, 3) + '" stroke-linecap="round" stroke-linejoin="round"/>');
            return;
          }
          if (it.kind === "text") {
            inner.push(textSvg(it));
            return;
          }
          const fill = escXml(resolveColor(it.fill, colorFn));
          const stroke = escXml(resolveColor(it.stroke, colorFn));
          const sw = num(it.strokeWidth, 0, 40, 2);
          if (it.shape === "circle") {
            inner.push('<circle cx="' + it.cx + '" cy="' + it.cy + '" r="' + it.r + '" fill="' + fill + '" stroke="' + stroke + '" stroke-width="' + sw + '"/>');
          } else if (it.shape === "rect" || it.shape === "band") {
            inner.push('<rect x="' + it.x + '" y="' + it.y + '" width="' + it.w + '" height="' + it.h + '" fill="' + fill + '" stroke="' + stroke + '" stroke-width="' + sw + '"/>');
          } else if (it.shape === "arc") {
            const span = Math.abs(it.endDeg - it.startDeg);
            if (span >= 359.99) {
              inner.push('<circle cx="' + it.cx + '" cy="' + it.cy + '" r="' + it.r + '" fill="none" stroke="' + stroke + '" stroke-width="' + sw + '"/>');
            } else {
              const a0 = (it.startDeg * Math.PI) / 180;
              const a1 = (it.endDeg * Math.PI) / 180;
              const x0 = round2(it.cx + it.r * Math.cos(a0)), y0 = round2(it.cy + it.r * Math.sin(a0));
              const x1 = round2(it.cx + it.r * Math.cos(a1)), y1 = round2(it.cy + it.r * Math.sin(a1));
              const large = span > 180 ? 1 : 0;
              const sweep = it.endDeg >= it.startDeg ? 1 : 0;
              inner.push('<path d="M ' + x0 + " " + y0 + " A " + it.r + " " + it.r + " 0 " + large + " " + sweep + " " + x1 + " " + y1 + '" fill="none" stroke="' + stroke + '" stroke-width="' + sw + '" stroke-linecap="round"/>');
            }
          } else {
            const pts = shapePathPoints(it).map(p => p[0] + "," + p[1]).join(" ");
            inner.push('<polygon points="' + pts + '" fill="' + fill + '" stroke="' + stroke + '" stroke-width="' + sw + '" stroke-linejoin="round"/>');
          }
        });
      }
      body.push("<g " + gAttrs + ">" + inner.join("") + "</g>");
    });
    const descParts = [];
    if (doc.meta.author) descParts.push("By " + doc.meta.author);
    if (doc.meta.license) descParts.push("License: " + doc.meta.license);
    if (doc.meta.placeholder) descParts.push("In-house placeholder");
    if (doc.meta.note) descParts.push(doc.meta.note);
    return [
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + doc.width + " " + doc.height + '" width="' + doc.width + '" height="' + doc.height + '">',
      "<title>" + escXml(doc.title) + "</title>",
      "<desc>" + escXml(descParts.join(" — ")) + "</desc>",
      defs.length ? "<defs>" + defs.join("") + "</defs>" : "",
      body.join(""),
      "</svg>",
    ].filter(Boolean).join("\n");
  }

  function collectHexColors(doc, colorFn) {
    const out = new Set();
    const push = ref => {
      if (!ref || ref === "transparent") return;
      const c = resolveColor(ref, colorFn);
      if (/^#[0-9a-f]{6}([0-9a-f]{2})?$/i.test(c)) out.add(c.slice(0, 7).toLowerCase());
    };
    doc.layers.forEach(l => {
      if (!l.visible) return;
      l.items.forEach(it => {
        if ((it.kind === "stroke" || it.kind === "fill") && it.tool === "brush") push(it.color);
        if (it.kind === "stamp" || it.kind === "text") {
          push(it.color);
          if (it.outline) push(it.outline);
        }
        if (it.kind === "gradient" && Array.isArray(it.stops)) it.stops.forEach(s => push(s.color));
        if (it.kind === "ref") push(it.stroke);
        if (it.kind === "shape" || it.kind === "bezier") {
          push(it.fill);
          push(it.stroke);
        }
      });
    });
    return [...out];
  }

  function auditPalette(doc, colorFn, paletteMod) {
    const colors = collectHexColors(doc, colorFn);
    const groundRaw = doc.background === "transparent"
      ? (typeof colorFn === "function" ? colorFn("paper") : "")
      : resolveColor(doc.background, colorFn);
    const ground = /^#[0-9a-f]{6}/i.test(String(groundRaw || "")) ? String(groundRaw).slice(0, 7).toLowerCase() : "";
    const lowContrast = [];
    const closePairs = [];
    if (paletteMod && typeof paletteMod.contrast === "function" && ground) {
      colors.forEach(c => {
        if (c === ground) return;
        const ratio = paletteMod.contrast(c, ground);
        if (ratio < 3.0) lowContrast.push({ color: c, ground, ratio: Math.round(ratio * 100) / 100 });
      });
    }
    if (paletteMod && typeof paletteMod.apart === "function") {
      const eyeNames = ["Usual", "Red looks dark", "Red and green alike"];
      for (let i = 0; i < colors.length; i++) {
        for (let j = i + 1; j < colors.length; j++) {
          for (let eye = 0; eye < 3; eye++) {
            const delta = paletteMod.apart(colors[i], colors[j], eye);
            if (delta < 20) {
              closePairs.push({ a: colors[i], b: colors[j], eye: eyeNames[eye], delta: Math.round(delta * 10) / 10 });
            }
          }
        }
      }
    }
    return {
      ok: lowContrast.length === 0 && closePairs.length === 0,
      colors,
      ground,
      lowContrast,
      closePairs: closePairs.slice(0, 12),
    };
  }

  function auditProvenance(doc) {
    const issues = [];
    if (!doc.meta.author) issues.push("No author name is recorded yet.");
    if (!doc.meta.license) issues.push("No license is recorded yet.");
    if (doc.meta.placeholder) issues.push("This is an in-house placeholder piece; replace it or update credit when you share your own art.");
    const noNotes = doc.layers.filter(l => !String(l.note || "").trim()).map(l => l.name);
    if (noNotes.length) issues.push("Layers without notes: " + noNotes.join(", ") + ".");
    return { ok: Boolean(doc.meta.author && doc.meta.license), issues };
  }

  function auditClaims(input, knownNumbers) {
    const rawList = Array.isArray(input)
      ? input
      : String(input || "").split(/\r?\n/).map(text => ({ text }));
    const known = knownNumbers instanceof Set
      ? knownNumbers
      : Array.isArray(knownNumbers)
        ? new Set(knownNumbers)
        : null;
    const items = [];
    const counts = { number: 0, source: 0, opinion: 0, unbacked: 0 };
    for (const entry of rawList) {
      const text = cleanLine(plain(entry) ? entry.text : String(entry || ""), 400);
      if (!text) continue;
      const forceKind = plain(entry) ? entry.kind : "";
      const tokens = [...text.matchAll(/\{([^{}\n]+)\}/g)].map(m => m[1].trim());
      const hasKnownToken = tokens.length > 0 && (!known || tokens.some(k => known.has(k)));
      const hasSource = /https:\/\/\S+|SOURCES\.md/i.test(text);
      const isOpinion = forceKind === "opinion" || /^\s*(?:\[opinion\]|opinion:)/i.test(text);
      let kind = "unbacked";
      let message = "Says who? Tie this claim to a {number}, cite a source (https:// or SOURCES.md), or mark it [Opinion].";
      if (hasKnownToken) {
        kind = "number";
        message = "Tied to a calculated number.";
      } else if (hasSource) {
        kind = "source";
        message = "Cites a source.";
      } else if (isOpinion) {
        kind = "opinion";
        message = "Marked openly as an opinion.";
      }
      counts[kind] += 1;
      items.push({ text, kind, message });
    }
    return { ok: counts.unbacked === 0, items, counts };
  }

  function describeItem(it) {
    if (it.kind === "fill") {
      const op = it.opacity !== undefined && it.opacity < 1 ? ", opacity " + Math.round(it.opacity * 100) + "%" : "";
      const clipDesc = Array.isArray(it.clip) ? (it.clipInvert ? " outside selection" : " inside selection") : "";
      return it.tool === "eraser"
        ? "eraser fill" + clipDesc + op
        : "solid fill" + clipDesc + ", color " + it.color + op;
    }
    if (it.kind === "stroke") {
      const tex = it.texture && it.texture !== "none" ? ", texture " + it.texture : "";
      const nib = it.nib && it.nib !== "round" ? ", nib " + it.nib : "";
      const tap = (it.taperStart > 0 || it.taperEnd > 0) ? ", taper " + (it.taperStart || 0) + "%/" + (it.taperEnd || 0) + "%" : "";
      const op = it.opacity !== undefined && it.opacity < 1 ? ", opacity " + Math.round(it.opacity * 100) + "%" : "";
      return it.tool === "eraser"
        ? "eraser stroke (" + it.points.length + " pts, width " + it.width + ")"
        : (it.style && it.style !== "solid" ? it.style + " " : "") + "brush stroke (" + it.points.length + " pts, width " + it.width + ", color " + it.color + nib + tap + tex + op + ")";
    }
    if (it.kind === "stamp") {
      return it.preset + " pattern stamp at (" + it.x + ", " + it.y + "), size " + it.size + ", color " + it.color;
    }
    if (it.kind === "gradient") {
      return it.mode + " gradient (" + (it.stops ? it.stops.map(s => s.color).join(" -> ") : "") + ", opacity " + Math.round(num(it.opacity, 0.05, 1, 1) * 100) + "%)";
    }
    if (it.kind === "bezier") {
      return (it.closed ? "closed " : "") + "bezier path (" + (it.nodes ? it.nodes.length : 0) + " nodes), stroke " + it.stroke + " (" + it.strokeWidth + " px)";
    }
    if (it.kind === "ref") {
      return "reference outline \"" + it.name + "\" (" + (it.corners ? it.corners.length : 0) + " corners, from " + it.source + (it.sourceHash ? ", hash " + it.sourceHash.slice(0, 12) : "") + ")";
    }
    if (it.kind === "text") {
      const f = it.font && it.font !== "sans" ? " " + it.font : "";
      const k = it.kerning ? ", kerning " + it.kerning + "px" : "";
      return it.weight + f + (it.italic ? " italic" : "") + " text \"" + it.text.replace(/\n/g, " / ") + "\" at (" + it.x + ", " + it.y + "), size " + it.size + k + ", color " + it.color;
    }
    if (it.kind === "photo") {
      const e = it.edit || { x: 0, y: 0, scale: 1, opacity: 1 };
      return "photo layer (scale " + e.scale + ", opacity " + Math.round(e.opacity * 100) + "%)";
    }
    if (it.shape === "rect" || it.shape === "band") {
      return it.shape + " at (" + it.x + ", " + it.y + ") " + it.w + " x " + it.h + ", fill " + it.fill + ", stroke " + it.stroke + " (" + it.strokeWidth + " px)";
    }
    if (it.shape === "arc") {
      return "arc at (" + it.cx + ", " + it.cy + "), r " + it.r + " (" + it.startDeg + "°.." + it.endDeg + "°), stroke " + it.stroke + " (" + it.strokeWidth + " px)";
    }
    if (it.shape === "polygon") {
      return "polygon (" + (it.points ? it.points.length : 0) + " pts), fill " + it.fill + ", stroke " + it.stroke + " (" + it.strokeWidth + " px)";
    }
    return it.shape + " at (" + it.cx + ", " + it.cy + "), r " + it.r + ", fill " + it.fill + ", stroke " + it.stroke + " (" + it.strokeWidth + " px)";
  }

  function describeMakeup(doc, colorFn) {
    const { hash, hashKind } = hashArt(doc);
    const tokenSet = new Set();
    const toolSet = new Set();
    const addColorRef = ref => {
      if (!ref || ref === "transparent") return;
      tokenSet.add(ref);
    };
    addColorRef(doc.background);
    const layers = doc.layers.map(layer => {
      if (layer.warps && layer.warps.length) toolSet.add("art.morph");
      if (layer.redeyes && layer.redeyes.length) toolSet.add("art.redeye");
      layer.items.forEach(it => {
        if (it.kind === "stroke") {
          toolSet.add(it.tool === "eraser" ? "art.eraser" : (it.texture && it.texture !== "none" ? "art.pattern" : "art.brush"));
          if (it.tool !== "eraser") addColorRef(it.color);
        } else if (it.kind === "fill") {
          toolSet.add(it.tool === "eraser" ? "art.eraser" : "art.lasso");
          if (it.tool !== "eraser") addColorRef(it.color);
        } else if (it.kind === "stamp") {
          toolSet.add("art.pattern");
          addColorRef(it.color);
        } else if (it.kind === "gradient") {
          toolSet.add("art.gradient");
          (it.stops || []).forEach(s => addColorRef(s.color));
        } else if (it.kind === "bezier") {
          toolSet.add("art.pen");
          addColorRef(it.fill);
          addColorRef(it.stroke);
        } else if (it.kind === "photo") {
          toolSet.add("art.photo");
        } else if (it.kind === "ref") {
          toolSet.add("shapes.ref");
          addColorRef(it.stroke);
        } else if (it.kind === "text") {
          toolSet.add("art.text");
          addColorRef(it.color);
        } else if (it.kind === "shape") {
          toolSet.add("art.shape");
          addColorRef(it.fill);
          addColorRef(it.stroke);
        }
      });
      return {
        id: layer.id,
        name: layer.name,
        kind: layer.kind,
        visible: layer.visible,
        opacity: layer.opacity,
        note: layer.note || "",
        itemCount: layer.items.length,
        items: layer.items.map(describeItem),
      };
    });
    const tokensUsed = [...tokenSet].map(ref => {
      const resolved = typeof colorFn === "function" ? resolveColor(ref, colorFn) : "";
      return { ref, resolved: resolved && resolved !== ref ? resolved : "" };
    });
    const picked = storySteps(doc, 5);
    let prevLayers = 0;
    let prevItems = 0;
    const steps = picked.map((st, i) => {
      const layerCount = st.doc.layers.length;
      const itemCount = st.doc.layers.reduce((acc, l) => acc + l.items.length, 0);
      const entry = {
        stage: i + 1,
        label: st.label,
        layerCount,
        itemCount,
        addedLayers: Math.max(0, layerCount - prevLayers),
        addedItems: Math.max(0, itemCount - prevItems),
      };
      prevLayers = layerCount;
      prevItems = itemCount;
      return entry;
    });
    return {
      id: doc.id,
      title: doc.title,
      width: doc.width,
      height: doc.height,
      background: doc.background,
      hash,
      hashKind,
      meta: clone(doc.meta),
      layerCount: layers.length,
      itemCount: layers.reduce((acc, l) => acc + l.itemCount, 0),
      stepCount: doc.steps.length,
      tokensUsed,
      toolsUsed: [...toolSet],
      layers,
      steps,
    };
  }

  function makeupNoteText(doc, colorFn) {
    const m = describeMakeup(doc, colorFn);
    const lines = [
      m.title + " — PlayCED Art Studio makeup",
      "Canvas: " + m.width + "x" + m.height + ", ground: " + m.background,
      "Author: " + (m.meta.author || "unnamed") + " | License: " + (m.meta.license || "none") + (m.meta.placeholder ? " | In-house placeholder" : ""),
      "Tools used: " + (m.toolsUsed.length ? m.toolsUsed.join(", ") : "none yet"),
      "Colors used: " + (m.tokensUsed.length ? m.tokensUsed.map(t => t.resolved ? t.ref + " (" + t.resolved + ")" : t.ref).join(", ") : "none"),
      "",
      "Layers (" + m.layerCount + " layers, " + m.itemCount + " items):",
    ];
    m.layers.forEach((l, i) => {
      lines.push((i + 1) + ". " + l.name + " [" + l.kind + ", " + (l.visible ? "visible" : "hidden") + ", " + Math.round(l.opacity * 100) + "% opacity, " + l.itemCount + " items]");
      if (l.note) lines.push("   Note: " + l.note);
      l.items.slice(0, 4).forEach(desc => lines.push("   - " + desc));
      if (l.items.length > 4) lines.push("   - ...and " + (l.items.length - 4) + " more");
    });
    lines.push("", "Build stages (" + m.steps.length + "):");
    m.steps.forEach(st => {
      const delta = st.stage === 1
        ? st.layerCount + " layer(s), " + st.itemCount + " item(s)"
        : "+" + st.addedLayers + " layer(s), +" + st.addedItems + " item(s)";
      lines.push("- " + st.label + " (" + delta + ")");
    });
    return lines.join("\n");
  }

  function toProcessWork(doc, opts) {
    const o = plain(opts) ? opts : {};
    const stages = storySteps(doc, 5);
    const { hash } = hashArt(doc, o.hashFn);
    const rows = doc.layers.map(l => ({
      c1: l.name,
      c2: l.kind,
      c3: l.items.length,
      c4: l.visible ? "Yes" : "Hidden",
    }));
    const parts = [
      {
        id: "p1",
        what: "picture",
        name: doc.title,
        image: typeof o.previewDataUrl === "string" && PHOTO_RE.test(o.previewDataUrl) ? o.previewDataUrl : "",
        by: doc.meta.author || "",
        license: doc.meta.license || "",
        artId: doc.id,
        artHash: hash,
        says: doc.meta.note || (doc.title + " made in PlayCED Art Studio."),
      },
      {
        id: "p2",
        what: "sheet",
        name: "Layer summary",
        says: "Counts of layers and drawn items in " + doc.title + ".",
        shows: "both",
        table: {
          columns: [
            { id: "c1", name: "Layer" },
            { id: "c2", name: "Kind" },
            { id: "c3", name: "Items", total: "sum" },
            { id: "c4", name: "Visible" },
          ],
          rows,
          chart: { kind: "bars", x: "c1", y: ["c3"] },
        },
      },
      {
        id: "p3",
        what: "text",
        name: "Example makeup",
        text: makeupNoteText(doc, o.colorFn),
      },
    ];
    const strings = [
      { a: "goal", b: "p1", says: "shows" },
      { a: "p1", b: "p2", says: "breaks down into" },
      { a: "p1", b: "p3", says: "is built from" },
    ];
    const order = ["p1", "p2", "p3"];
    const steps = [];
    stages.forEach((st, i) => {
      const pid = "p" + (i + 4);
      const count = st.doc.layers.reduce((acc, l) => acc + l.items.length, 0);
      parts.push({
        id: pid,
        what: "text",
        name: st.label,
        text: "Stage " + (i + 1) + " of " + stages.length + ": " + st.label + ". Layers at this point: " + st.doc.layers.length + ", items drawn: " + count + ".",
      });
      strings.push({ a: i === 0 ? "p1" : ("p" + (i + 3)), b: pid, says: i === 0 ? "begins with" : "grows into" });
      order.push(pid);
      steps.push({ at: i === stages.length - 1 ? ["p1", "p3", pid] : [pid], title: st.label, says: "Step " + (i + 1) + " from Art Studio history." });
    });
    const srcId = "p" + (stages.length + 4);
    parts.push({ id: srcId, what: "text", name: "Sources", by: "rule", rule: "sources" });
    strings.push({ a: "p1", b: srcId, says: "credits" });
    order.push(srcId);
    return {
      kind: "playced.work",
      schemaVersion: 1,
      name: doc.title + " — process slides",
      as: "show",
      way: "slides",
      goal: "How " + doc.title + " was built (" + stages.length + " steps)",
      by: doc.meta.author || "",
      parts,
      strings,
      order,
      steps,
    };
  }

  function installArtToolCards(cardReg) {
    if (!cardReg || typeof cardReg.register !== "function") return [];
    return TOOL_CARDS.map(card => cardReg.register(card, inp => ({
      tool: inp && inp.tool ? inp.tool : card.id.slice(4),
      ok: true,
    })));
  }

  return Object.freeze({
    SCHEMA_VERSION, KIND, LIMITS, COLOR_TOKENS, LAYER_KINDS, BLEND_MODES, TEXTURE_PRESETS,
    SHAPE_KINDS, BRUSH_STYLES, NIB_KINDS, WARP_KINDS, FONT_STACKS, TEXT_WEIGHTS, DEFAULT_TONE, TONE_PRESETS, PATTERN_GRIDS, TOOL_CARDS,
    isColorRef, resolveColor, read, blank,
    cleanTone, hasToneChanges, hasLayerEffects, cleanPattern, patternGridSize, strokeRibbonPolygon, toneLut, applyToneToPixels, computeHistogram,
    addLayer, updateLayer, moveLayer, removeLayer, duplicateLayer, flipLayer,
    addStroke, addFill, addStamp, addShape, addBezier, addGradient, addText,
    itemBounds, hitTestItem, updateItem, removeItem, transformItem, resizeCanvas,
    setLayerTone, addLayerWarp, clearLayerWarps, addLayerRedeye, clearLayerRedeyes,
    addFrame, duplicateFrame, removeFrame, selectFrame, setAnimation,
    setReference, referenceStale, refDisplayPoints, setPhoto, recolorLayer, setMeta,
    hashArt, visualKey, placeholderPiece, storySteps, renderCanvas, toSvg,
    auditPalette, auditProvenance, auditClaims,
    describeMakeup, makeupNoteText, toProcessWork,
    installArtToolCards,
  });
})();
// ==== ART END ====
