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
  const LAYER_KINDS = Object.freeze(["paint", "shapes", "photo", "ref"]);
  const SHAPE_KINDS = Object.freeze(["circle", "hexagon", "rect", "star", "polygon", "band", "arc"]);
  const BRUSH_STYLES = Object.freeze(["solid", "soft", "wash"]);
  const HEX_RE = /^#[0-9a-f]{6}$/i;
  const PHOTO_RE = /^data:image\/(png|webp|jpeg);base64,[A-Za-z0-9+/=]+$/;
  const ID_RE = /^[a-z][a-z0-9_-]{1,63}$/;

  const TOOL_CARDS = Object.freeze([
    Object.freeze({
      cardSchemaVersion: 1,
      id: "art.brush",
      kind: "art_tool",
      title: "Brush",
      origin: "builtin",
      asks: "pointer or keyboard points, color, width",
      does: "adds a smooth painted stroke to the active paint layer",
      gives: "a painted stroke recorded in the undo and slide history",
      needs: Object.freeze([]),
      touches: Object.freeze([]),
      shows: "art",
      check: Object.freeze({ input: Object.freeze({ tool: "brush" }), expected: Object.freeze({ tool: "brush", ok: true }) }),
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

  function cleanPoints(raw) {
    if (!Array.isArray(raw)) return [];
    const out = [];
    for (let i = 0; i < raw.length && out.length < LIMITS.points; i++) {
      const p = raw[i];
      if (Array.isArray(p) && p.length >= 2 && Number.isFinite(p[0]) && Number.isFinite(p[1])) {
        out.push([round2(p[0]), round2(p[1])]);
      }
    }
    return out;
  }

  function cleanItem(raw, layerKind) {
    if (!plain(raw)) return null;
    if (layerKind === "paint" || raw.tool === "brush" || raw.tool === "eraser") {
      const tool = raw.tool === "eraser" ? "eraser" : "brush";
      const pts = cleanPoints(raw.points);
      if (!pts.length) return null;
      const soft = num(raw.soft, 0, 1, 0);
      const style = tool === "eraser"
        ? "solid"
        : (BRUSH_STYLES.includes(raw.style) ? raw.style : (soft > 0.35 ? "soft" : "solid"));
      return {
        kind: "stroke",
        tool,
        style,
        color: tool === "eraser" ? "transparent" : cleanColor(raw.color, "token:sky"),
        width: num(raw.width, 1, 120, 8),
        soft,
        points: pts,
      };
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
    if (raw.kind === "text") {
      const text = cleanLine(raw.text, 140);
      if (!text) return null;
      return {
        kind: "text",
        text,
        x: round2(num(raw.x, -4096, 4096, 320)),
        y: round2(num(raw.y, -4096, 4096, 240)),
        size: round2(num(raw.size, 8, 180, 32)),
        weight: raw.weight === "thin" ? "thin" : "bold",
        color: cleanColor(raw.color, "token:ink"),
      };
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
    return {
      id,
      name: cleanLine(raw.name, 80) || ("Layer " + (fallbackIdx + 1)),
      kind,
      visible: raw.visible !== false,
      opacity: num(raw.opacity, 0, 1, 1),
      note: cleanText(raw.note, 2000),
      items,
    };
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
    return {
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
      name: o.name || (kind === "shapes" ? "Shapes" : kind === "photo" ? "Photo" : kind === "ref" ? "Reference" : "Paint"),
      kind,
      visible: true,
      opacity: o.opacity !== undefined ? o.opacity : 1,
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
      changed = Object.assign({}, l, {
        name: patch.name !== undefined ? (cleanLine(patch.name, 80) || l.name) : l.name,
        visible: patch.visible !== undefined ? patch.visible === true : l.visible,
        opacity: patch.opacity !== undefined ? num(patch.opacity, 0, 1, l.opacity) : l.opacity,
        note: patch.note !== undefined ? cleanText(patch.note, 2000) : l.note,
      });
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
      if (l.id !== layerId || l.kind !== "shapes" || l.items.length >= LIMITS.items) return l;
      found = true;
      return Object.assign({}, l, { items: l.items.concat([cleaned]) });
    });
    if (!found) return doc;
    return withStep(doc, next, "Add text: " + cleaned.text.slice(0, 28), record);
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
        if (it.kind === "stroke" && it.tool === "brush") {
          return Object.assign({}, it, { color });
        }
        if (it.kind === "text") {
          return Object.assign({}, it, { color });
        }
        if (it.kind === "shape") {
          return Object.assign({}, it, {
            fill: it.fill === "transparent" ? "transparent" : color,
            stroke: it.stroke === "transparent" ? "transparent" : color,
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

  function drawStrokeOnCtx(targetCtx, it, colorFn) {
    if (!it || !it.points || !it.points.length) return;
    targetCtx.save();
    targetCtx.lineCap = "round";
    targetCtx.lineJoin = "round";
    targetCtx.lineWidth = it.style === "wash" ? it.width * 1.8 : it.width;
    if (it.tool === "eraser") {
      targetCtx.globalCompositeOperation = "destination-out";
      targetCtx.strokeStyle = resolveColor("token:ink", colorFn);
    } else {
      targetCtx.globalCompositeOperation = "source-over";
      const col = resolveColor(it.color, colorFn);
      targetCtx.strokeStyle = col;
      if (it.style === "wash") {
        targetCtx.globalAlpha *= 0.32;
      } else if (it.style === "soft") {
        targetCtx.globalAlpha *= 0.62;
        targetCtx.shadowBlur = Math.max(4, it.width * 0.45);
        targetCtx.shadowColor = col;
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

  // Shared Canvas renderer for Art Studio and Project Showcase (Principle 17).
  // Pure with respect to globals: accepts makeCanvas, ImageCtor, photoCache, and onPhotoLoad via opts.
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

    if (targetCanvas.width !== targetDoc.width) targetCanvas.width = targetDoc.width;
    if (targetCanvas.height !== targetDoc.height) targetCanvas.height = targetDoc.height;
    const g = targetCanvas.getContext("2d");
    if (!g) return;
    g.clearRect(0, 0, targetDoc.width, targetDoc.height);
    if (targetDoc.background !== "transparent") {
      g.fillStyle = resolveColor(targetDoc.background, colorFn);
      g.fillRect(0, 0, targetDoc.width, targetDoc.height);
    }
    targetDoc.layers.forEach(layer => {
      if (!layer.visible) return;
      g.save();
      g.globalAlpha = layer.opacity;
      if (layer.kind === "paint") {
        // Composite paint layer through an offscreen canvas so eraser stays inside this layer only.
        const off = makeCanvas();
        if (off) {
          off.width = targetDoc.width;
          off.height = targetDoc.height;
          const og = off.getContext("2d");
          layer.items.forEach(it => drawStrokeOnCtx(og, it, colorFn));
          if (drawing && drawing.layerId === layer.id) drawStrokeOnCtx(og, drawing, colorFn);
          g.drawImage(off, 0, 0);
        } else {
          layer.items.forEach(it => drawStrokeOnCtx(g, it, colorFn));
          if (drawing && drawing.layerId === layer.id) drawStrokeOnCtx(g, drawing, colorFn);
        }
      } else if (layer.kind === "ref") {
        layer.items.forEach(it => {
          if (it.kind !== "ref" || !it.corners || it.corners.length < 3) return;
          const pts = refDisplayPoints(it.corners, targetDoc.width, targetDoc.height);
          g.save();
          if (typeof g.setLineDash === "function") g.setLineDash([8, 6]);
          g.strokeStyle = resolveColor(it.stroke, colorFn);
          g.lineWidth = it.strokeWidth || 2;
          g.beginPath();
          pts.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])));
          g.closePath();
          g.stroke();
          g.restore();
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
            g.save();
            g.globalAlpha *= e.opacity;
            const dw = targetDoc.width * e.scale;
            const dh = targetDoc.height * e.scale;
            const ratio = Math.min(dw / img.naturalWidth, dh / img.naturalHeight);
            const rw = img.naturalWidth * ratio;
            const rh = img.naturalHeight * ratio;
            g.drawImage(img, e.x + (dw - rw) / 2, e.y + (dh - rh) / 2, rw, rh);
            g.restore();
          }
        });
      } else {
        layer.items.forEach(it => {
          if (it.kind === "text") {
            g.save();
            g.fillStyle = resolveColor(it.color, colorFn);
            g.font = (it.weight === "thin" ? "300 " : "700 ") + it.size + "px system-ui, sans-serif";
            g.textBaseline = "middle";
            g.fillText(it.text, it.x, it.y);
            g.restore();
            return;
          }
          g.beginPath();
          if (it.shape === "circle") {
            g.arc(it.cx, it.cy, it.r, 0, Math.PI * 2);
          } else if (it.shape === "rect" || it.shape === "band") {
            g.rect(it.x, it.y, it.w, it.h);
          } else if (it.shape === "arc") {
            g.arc(it.cx, it.cy, it.r, (it.startDeg * Math.PI) / 180, (it.endDeg * Math.PI) / 180, it.endDeg < it.startDeg);
          } else {
            const pts = shapePathPoints(it);
            pts.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])));
            g.closePath();
          }
          if (it.shape !== "arc" && it.fill !== "transparent") {
            g.fillStyle = resolveColor(it.fill, colorFn);
            g.fill();
          }
          if (it.stroke !== "transparent" && it.strokeWidth > 0) {
            g.lineWidth = it.strokeWidth;
            g.strokeStyle = resolveColor(it.stroke, colorFn);
            g.lineCap = "round";
            g.lineJoin = "round";
            g.stroke();
          }
        });
      }
      g.restore();
    });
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
    if (doc.background !== "transparent") {
      body.push('<rect width="' + doc.width + '" height="' + doc.height + '" fill="' + escXml(resolveColor(doc.background, colorFn)) + '"/>');
    }
    doc.layers.forEach((layer, li) => {
      if (!layer.visible) return;
      const gAttrs = 'data-layer="' + escXml(layer.id) + '" opacity="' + num(layer.opacity, 0, 1, 1).toFixed(3) + '"';
      const inner = [];
      if (layer.kind === "paint") {
        // Chronological eraser masking: each run of eraser strokes masks only prior strokes on this layer.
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
          const d = svgStrokePath(it.points);
          if (!d) return;
          if (it.tool === "eraser") {
            pendingErasers.push('<path d="' + d + '" fill="none" stroke="black" stroke-width="' + it.width + '" stroke-linecap="round" stroke-linejoin="round"/>');
            return;
          }
          flushErasers();
          const op = it.style === "wash" ? ' stroke-opacity="0.32"' : it.style === "soft" ? ' stroke-opacity="0.62"' : "";
          const sw = it.style === "wash" ? round2(it.width * 1.8) : it.width;
          priorHtml += '<path d="' + d + '" fill="none" stroke="' + escXml(resolveColor(it.color, colorFn)) + '" stroke-width="' + sw + '"' + op + ' stroke-linecap="round" stroke-linejoin="round"/>';
        });
        flushErasers();
        if (priorHtml) inner.push(priorHtml);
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
          if (it.kind === "text") {
            const fill = escXml(resolveColor(it.color, colorFn));
            const fw = it.weight === "thin" ? "300" : "700";
            inner.push('<text x="' + it.x + '" y="' + it.y + '" fill="' + fill + '" dominant-baseline="central" font-family="system-ui, sans-serif" font-size="' + it.size + '" font-weight="' + fw + '">' + escXml(it.text) + "</text>");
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
        if (it.kind === "stroke" && it.tool === "brush") push(it.color);
        if (it.kind === "text") push(it.color);
        if (it.kind === "ref") push(it.stroke);
        if (it.kind === "shape") {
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
    if (it.kind === "stroke") {
      return it.tool === "eraser"
        ? "eraser stroke (" + it.points.length + " pts, width " + it.width + ")"
        : (it.style && it.style !== "solid" ? it.style + " " : "") + "brush stroke (" + it.points.length + " pts, width " + it.width + ", color " + it.color + ")";
    }
    if (it.kind === "ref") {
      return "reference outline \"" + it.name + "\" (" + (it.corners ? it.corners.length : 0) + " corners, from " + it.source + (it.sourceHash ? ", hash " + it.sourceHash.slice(0, 12) : "") + ")";
    }
    if (it.kind === "text") {
      return it.weight + " text \"" + it.text + "\" at (" + it.x + ", " + it.y + "), size " + it.size + ", color " + it.color;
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
      layer.items.forEach(it => {
        if (it.kind === "stroke") {
          toolSet.add(it.tool === "eraser" ? "art.eraser" : "art.brush");
          if (it.tool !== "eraser") addColorRef(it.color);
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
    SCHEMA_VERSION, KIND, LIMITS, COLOR_TOKENS, LAYER_KINDS, SHAPE_KINDS, BRUSH_STYLES, TOOL_CARDS,
    isColorRef, resolveColor, read, blank,
    addLayer, updateLayer, moveLayer, removeLayer,
    addStroke, addShape, addText, setReference, referenceStale, refDisplayPoints, setPhoto, recolorLayer, setMeta,
    hashArt, visualKey, placeholderPiece, storySteps, renderCanvas, toSvg,
    auditPalette, auditProvenance, auditClaims,
    describeMakeup, makeupNoteText, toProcessWork,
    installArtToolCards,
  });
})();
// ==== ART END ====
