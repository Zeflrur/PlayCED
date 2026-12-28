// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// A small tool for pictures: cut, turn, zoom, mirror, light and color. The picture itself is never changed. What was done to it is a short list of
// numbers, an edit, so it can be opened again and changed again. The background of the home screen and the pictures of a report use it. Contract 67.
// Uses: PLAYCED_LOOK for the window. Used by: core/fdip_house.js, faces/home.html, faces/reports.html.

// ==== PICTURE BEGIN ====
const PLAYCED_PICTURE = (() => {
  "use strict";
  // --- The edit. aspect: width by height of the frame, 0 for whatever the place asks for. x, y: the spot of the picture in the middle of the frame, in shares
  // of its width and height. zoom: 1 is the largest frame that still lies inside the picture. turn: degrees, clockwise. The others go from -100 to 100, soft from 0.
  const LIMITS = { aspect: [0, 10, 0], x: [0, 1, 0.5], y: [0, 1, 0.5], zoom: [0.3, 12, 1], turn: [-180, 180, 0], light: [-100, 100, 0], contrast: [-100, 100, 0], color: [-100, 100, 0], soft: [0, 100, 0] };
  function read(raw) {
    const r = raw && typeof raw === "object" ? raw : {}, out = {}; Object.entries(LIMITS).forEach(([k, [low, high, start]]) => { const v = r[k]; out[k] = typeof v === "number" && isFinite(v) ? Math.max(low, Math.min(high, v)) : start; });
    if (out.aspect && out.aspect < 0.1) out.aspect = 0.1; out.mirror = r.mirror === true; out.flip = r.flip === true; return out;
  }
  const same = (a, b) => JSON.stringify(read(a)) === JSON.stringify(read(b));

  // The frame in the picture: { cx, cy, w, h, turn }, in its points. want: the aspect the place asks for. As long as the zoom is 1 or more there is no empty corner.
  function frame(width, height, edit, want) {
    const e = read(edit), aspect = e.aspect || (want > 0 ? want : width / height), a = Math.abs(Math.cos(e.turn * Math.PI / 180)), b = Math.abs(Math.sin(e.turn * Math.PI / 180));
    const whole = Math.min(width / (a + b / aspect), height / (b + a / aspect)), w = whole / e.zoom, h = w / aspect, halfW = (w * a + h * b) / 2, halfH = (w * b + h * a) / 2;      // how far the turned frame reaches to each side
    const within = (v, half, all) => Math.max(Math.min(half, all - half), Math.min(Math.max(half, all - half), v)); return { cx: within(e.x * width, halfW, width), cy: within(e.y * height, halfH, height), w, h, turn: e.turn, aspect };
  }
  // The edit after the picture was pushed by (dx, dy), in points of the picture as they lie in the frame.
  function pushed(width, height, edit, want, dx, dy) {
    const e = read(edit), f = frame(width, height, e, want), t = e.turn * Math.PI / 180, x = dx * Math.cos(t) + dy * Math.sin(t), y = -dx * Math.sin(t) + dy * Math.cos(t);
    const next = Object.assign(e, { x: (f.cx - (e.mirror ? -x : x)) / width, y: (f.cy - (e.flip ? -y : y)) / height }), g = frame(width, height, next, want); return Object.assign(next, { x: g.cx / width, y: g.cy / height });
  }
  // Light, contrast and color of one point after another, the same in every browser.
  function tone(data, edit) {
    const e = read(edit); if (!e.light && !e.contrast && !e.color) return data; const k = e.contrast >= 0 ? 1 + e.contrast / 50 : 1 + e.contrast / 125, s = 1 + e.color / 100, table = new Uint8ClampedArray(256); for (let v = 0; v < 256; v++) table[v] = ((v / 255 - 0.5) * k + 0.5 + e.light / 200) * 255;
    for (let i = 0; i < data.length; i += 4) { let r = data[i], g = data[i + 1], b = data[i + 2]; if (s !== 1) { const gray = 0.2126 * r + 0.7152 * g + 0.0722 * b; r = Math.max(0, Math.min(255, gray + (r - gray) * s)); g = Math.max(0, Math.min(255, gray + (g - gray) * s)); b = Math.max(0, Math.min(255, gray + (b - gray) * s)); } data[i] = table[Math.round(r)]; data[i + 1] = table[Math.round(g)]; data[i + 2] = table[Math.round(b)]; } return data;
  }

  // --- Pictures and canvases.
  const canvas = (w, h) => { const c = document.createElement("canvas"); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return c; }, sizeOf = p => [p.naturalWidth || p.width, p.naturalHeight || p.height];
  // The picture in a file or a Blob, upright as its camera meant it. It fails with a sentence.
  function load(blob) { return new Promise((done, fail) => { const url = typeof blob === "string" ? blob : URL.createObjectURL(blob), i = new Image(), end = () => { if (url !== blob) setTimeout(() => URL.revokeObjectURL(url), 0); }; i.onload = () => { if (!i.naturalWidth) { i.width = 1200; i.height = 900; } (i.decode ? i.decode().catch(() => {}) : Promise.resolve()).then(() => { end(); done(i); }); }; i.onerror = () => { end(); fail(new Error("This picture cannot be read.")); }; i.src = url; }); }
  // A copy that is not larger than `most` points on its longer side, as a Blob to keep. small: the largest number of bytes it may have.
  async function shrink(picture, most = 2560, small = 6e6) {
    let [w, h] = sizeOf(picture), k = Math.min(1, most / Math.max(w, h)); for (let quality = 0.9; ; quality -= 0.15) { const c = canvas(w * k, h * k); c.getContext("2d").drawImage(picture, 0, 0, c.width, c.height); const b = await new Promise(done => c.toBlob(done, "image/webp", quality)); if (!b) throw new Error("This picture cannot be kept."); if (b.size <= small || k < 0.1) return b; k *= 0.75; quality = Math.max(quality, 0.6); }
  }
  const ending = blob => ({ "image/webp": ".webp", "image/png": ".png", "image/jpeg": ".jpg" })[blob.type] || ".png";
  function put(ctx, picture, f, edit, W) { const [w, h] = sizeOf(picture), k = W / f.w; ctx.scale(k, k); ctx.rotate(f.turn * Math.PI / 180); ctx.scale(edit.mirror ? -1 : 1, edit.flip ? -1 : 1); ctx.imageSmoothingQuality = "high"; ctx.drawImage(picture, -f.cx, -f.cy, w, h); }
  // Halved a few times and doubled again: every browser can do it, and the result is as soft as a lens.
  function soften(c, amount) { const steps = Math.ceil(amount / 20), by = 2 ** (amount / 20 / Math.max(1, steps)), sizes = [[c.width, c.height]]; let now = c; for (let i = 0; i < 2 * steps; i++) { const to = i < steps ? sizes[sizes.length - 1].map(v => Math.max(1, v / by)) : sizes.pop() && sizes[sizes.length - 1], d = canvas(...to); if (i < steps) sizes.push(to); d.getContext("2d").imageSmoothingQuality = "high"; d.getContext("2d").drawImage(now, 0, 0, d.width, d.height); now = d; } return now; }
  // The picture as it is meant to be seen, `width` points wide. want: the aspect the place asks for.
  function render(picture, edit, want, width) {
    const e = read(edit), [w, h] = sizeOf(picture), f = frame(w, h, e, want), W = Math.max(1, Math.round(Math.min(width || f.w, 4096))); let c = canvas(W, W / f.aspect); const ctx = c.getContext("2d", { willReadFrequently: true }); ctx.save(); ctx.translate(c.width / 2, c.height / 2); put(ctx, picture, f, e, c.width); ctx.restore();
    if (e.soft) c = soften(c, e.soft); if (e.light || e.contrast || e.color) { const g = c.getContext("2d"), d = g.getImageData(0, 0, c.width, c.height); tone(d.data, e); g.putImageData(d, 0, 0); } return c;
  }

  // --- The window. o: { picture, edit, want() -> aspect, place: "The window", title, use(edit), choose() for another picture }.
  const SHAPES = [["1", "Square"], ["1.3333", "4 by 3"], ["1.5", "3 by 2"], ["1.7778", "16 by 9"], ["0.75", "3 by 4, upright"], ["0.5625", "9 by 16, upright"]];
  function open(o) {
    const { make, color } = PLAYCED_LOOK, d = PLAYCED_LOOK.sheet("pictureSheet", o.title || "Picture", 980), [w, h] = sizeOf(o.picture), want = () => (o.want ? o.want() : 0) || w / h, first = read(o.edit); let edit = read(o.edit), past = [], holding = null, soon = 0;
    const body = make("div", undefined, "display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:16px;align-items:start;"), left = make("div", undefined, "min-width:0;"), side = make("div", undefined, "display:grid;gap:10px;align-content:start;"), stage = canvas(10, 10), says = make("p", "", "margin:6px 0 0;color:var(--soft);font-size:13px;min-height:1.5em;"); says.setAttribute("role", "status");
    stage.id = "pictureStage"; stage.tabIndex = 0; stage.setAttribute("role", "img"); stage.setAttribute("aria-label", "The picture in its frame. Arrow keys push it, plus and minus zoom, comma and period turn it"); stage.style.cssText = "display:block;width:100%;height:min(56vh,430px);border:1px solid var(--line);border-radius:10px;background:var(--bg);touch-action:none;cursor:grab;"; left.style.gridColumn = "span 1"; left.append(stage, says); body.append(left, side); d.append(body);
    const remember = () => { if (!past.length || !same(past[past.length - 1], edit)) past.push(edit); if (past.length > 60) past.shift(); }, change = (part, quiet) => { if (!quiet) remember(); edit = read(Object.assign({}, edit, part)); const f = frame(w, h, edit, want()); edit.x = f.cx / w; edit.y = f.cy / h; show(); };
    // Where the frame lies on the stage, in its points.
    const spot = () => { const W = stage.width, H = stage.height, a = frame(w, h, edit, want()).aspect, k = Math.min(W * 0.84 / a, H * 0.84); return { W, H, w: k * a, h: k, x: (W - k * a) / 2, y: (H - k) / 2 }; };
    function paint() {
      const box = stage.getBoundingClientRect(), dpr = Math.min(2, window.devicePixelRatio || 1); if (box.width < 2) return; stage.width = Math.round(box.width * dpr); stage.height = Math.round(box.height * dpr); const c = stage.getContext("2d"), s = spot(), f = frame(w, h, edit, want());
      c.save(); c.globalAlpha = 0.28; c.translate(s.W / 2, s.H / 2); put(c, o.picture, f, edit, s.w); c.restore(); c.fillStyle = color("bg"); c.fillRect(s.x, s.y, s.w, s.h); c.drawImage(render(o.picture, edit, want(), Math.min(1200, s.w)), s.x, s.y, s.w, s.h);
      c.strokeStyle = color("sky"); c.lineWidth = 2 * dpr; c.strokeRect(s.x, s.y, s.w, s.h); if (holding) { c.lineWidth = dpr; c.strokeStyle = color("sky", 0.5); c.beginPath(); for (const t of [1 / 3, 2 / 3]) { c.moveTo(s.x + s.w * t, s.y); c.lineTo(s.x + s.w * t, s.y + s.h); c.moveTo(s.x, s.y + s.h * t); c.lineTo(s.x + s.w, s.y + s.h * t); } c.stroke(); }
      c.fillStyle = color("sky"); [[s.x, s.y + s.h / 2, 5, 34], [s.x + s.w, s.y + s.h / 2, 5, 34], [s.x + s.w / 2, s.y, 34, 5], [s.x + s.w / 2, s.y + s.h, 34, 5]].forEach(([x, y, a, b]) => c.fillRect(x - a * dpr / 2, y - b * dpr / 2, a * dpr, b * dpr));
    }
    const rows = []; function show() { rows.forEach(r => r()); if (!soon) soon = requestAnimationFrame(() => { soon = 0; paint(); }); const f = frame(w, h, edit, want()); says.textContent = Math.round(f.w) + " by " + Math.round(f.h) + " points of " + w + " by " + h + (edit.zoom < 1 ? ". The frame is larger than the picture, so its edge stays empty." : ""); }
    function slider(id, name, low, high, step, get, set, tell) { const l = make("label", undefined, "display:grid;grid-template-columns:5.6em minmax(0,1fr) 3.6em;gap:8px;align-items:center;font-size:13.5px;"), i = make("input"), v = make("output", "", "text-align:end;color:var(--soft);font-variant-numeric:tabular-nums;"); i.type = "range"; i.id = id; i.min = low; i.max = high; i.step = step; i.style.cssText = "width:100%;padding:0;accent-color:var(--sky);"; i.title = "Twice in a row puts it back"; let had = false; i.addEventListener("input", () => { if (!had) { remember(); had = true; } change(set(+i.value), true); }); i.addEventListener("change", () => { had = false; }); i.addEventListener("dblclick", () => { const k = id.slice(7).toLowerCase(); change({ [k]: LIMITS[k][2] }); }); rows.push(() => { i.value = get(); v.textContent = tell(); }); l.append(make("span", name), i, v); side.append(l); }
    const signed = v => (v > 0 ? "+" : "") + Math.round(v), button = (box, id, text, title, fn) => { const b = make("button", text); b.id = id; if (title) b.title = title; b.addEventListener("click", fn); box.append(b); return b; }, line = () => { const r = make("div", undefined, "display:flex;flex-wrap:wrap;gap:6px;"); side.append(r); return r; };
    const shape = make("label", "Frame", "display:grid;grid-template-columns:5.6em minmax(0,1fr);gap:8px;align-items:center;font-size:13.5px;"), pick = make("select"); pick.id = "pictureFrame"; shape.append(pick); side.append(shape); const place = [["0", o.place || "As the picture"]].concat(o.place ? [[(w / h).toFixed(4), "As the picture"]] : [], SHAPES); place.forEach(([v, t]) => { const q = make("option", t); q.value = v; pick.append(q); }); const free = make("option", "Free: drag its edges"); free.value = "free"; pick.append(free); pick.addEventListener("change", () => { if (pick.value !== "free") change({ aspect: +pick.value }); }); rows.push(() => { const hit = place.find(([v]) => Math.abs(+v - edit.aspect) < 0.002); pick.value = hit ? hit[0] : "free"; });
    slider("pictureZoom", "Zoom", -1.7, 3.55, 0.01, () => Math.log2(edit.zoom), v => ({ zoom: Math.abs(v) < 0.025 ? 1 : 2 ** v }), () => Math.round(edit.zoom * 100) + "%"); slider("pictureTurn", "Turn", -180, 180, 0.5, () => edit.turn, v => ({ turn: Math.abs(v) < 1 ? 0 : v }), () => (Math.round(edit.turn * 10) / 10) + "\u00b0");
    const turns = line(), quarter = by => { let t = edit.turn + by; if (t > 180) t -= 360; if (t < -180) t += 360; change({ turn: t }); }; button(turns, "pictureLeft", "\u21ba 90\u00b0", "A quarter turn to the left", () => quarter(-90)); button(turns, "pictureRight", "\u21bb 90\u00b0", "A quarter turn to the right", () => quarter(90)); const mirror = button(turns, "pictureMirror", "Mirror", "Left becomes right", () => change({ mirror: !edit.mirror })), flip = button(turns, "pictureFlip", "Upside down", "Top becomes bottom", () => change({ flip: !edit.flip })); rows.push(() => { mirror.setAttribute("aria-pressed", String(edit.mirror)); flip.setAttribute("aria-pressed", String(edit.flip)); });
    [["Light", "light"], ["Contrast", "contrast"], ["Color", "color"]].forEach(([n, k]) => slider("picture" + n, n, -100, 100, 1, () => edit[k], v => ({ [k]: v }), () => signed(edit[k]))); slider("pictureSoft", "Soft", 0, 100, 1, () => edit.soft, v => ({ soft: v }), () => String(Math.round(edit.soft)));
    const acts = line(), back = button(acts, "pictureBack", "One step back", "", () => { if (past.length) { edit = past.pop(); show(); } }); button(acts, "pictureReset", "As it was", "All of it away. The picture itself was never changed", () => { remember(); edit = same(edit, first) ? read(null) : first; show(); }); if (o.choose) button(acts, "pictureOther", "Another picture", "", () => { d.close(); o.choose(); }); rows.push(() => { back.disabled = !past.length; });
    const use = button(line(), "pictureUse", "Use it", "", () => { d.close(); o.use(read(edit)); }); use.className = "primary"; use.style.cssText = "min-width:120px;margin-top:4px;";
    // The hand: drag the picture, drag an edge of the frame, two fingers or the wheel to zoom. The keys do the same.
    const hands = new Map(), at = e => { const b = stage.getBoundingClientRect(); return [(e.clientX - b.left) * stage.width / b.width, (e.clientY - b.top) * stage.height / b.height]; }, near = () => { const [a, b] = [...hands.values()]; return Math.hypot(a[0] - b[0], a[1] - b[1]); };
    const edgeAt = p => { const s = spot(), t = 14 * (window.devicePixelRatio || 1), inX = p[0] > s.x - t && p[0] < s.x + s.w + t, inY = p[1] > s.y - t && p[1] < s.y + s.h + t; return inY && Math.min(Math.abs(p[0] - s.x), Math.abs(p[0] - s.x - s.w)) < t ? "x" : inX && Math.min(Math.abs(p[1] - s.y), Math.abs(p[1] - s.y - s.h)) < t ? "y" : ""; };
    stage.addEventListener("pointerdown", e => { stage.setPointerCapture(e.pointerId); hands.set(e.pointerId, at(e)); remember(); const s = spot(); holding = hands.size > 1 ? { two: near(), zoom: edit.zoom } : { edge: edgeAt(at(e)), s, f: frame(w, h, edit, want()), from: at(e), edit }; show(); });
    stage.addEventListener("pointermove", e => {
      const p = at(e); if (!hands.has(e.pointerId)) { const g = edgeAt(p); stage.style.cursor = g === "x" ? "ew-resize" : g === "y" ? "ns-resize" : "grab"; return; } hands.set(e.pointerId, p); if (hands.size > 1) { if (holding.two) change({ zoom: holding.zoom * near() / holding.two }, true); return; } if (!holding.s) return; const { s, f, from } = holding;
      if (!holding.edge) { const k = f.w / s.w; edit = pushed(w, h, holding.edit, want(), (p[0] - from[0]) * k, (p[1] - from[1]) * k); return show(); }      // the frame stays, the picture moves under it
      const side_ = holding.edge === "x", half = Math.max(0.08, Math.abs(side_ ? (p[0] - s.W / 2) / (s.w / 2) : (p[1] - s.H / 2) / (s.h / 2))), fw = side_ ? f.w * half : f.w, fh = side_ ? f.h : f.h * half, aspect = Math.max(0.1, Math.min(10, fw / fh)), whole = frame(w, h, Object.assign({}, edit, { aspect, zoom: 1 }), want()).w; change({ aspect, zoom: whole / fw }, true);
    });
    ["pointerup", "pointercancel"].forEach(n => stage.addEventListener(n, e => { hands.delete(e.pointerId); holding = null; if (past.length && same(past[past.length - 1], edit)) past.pop(); show(); }));
    stage.addEventListener("wheel", e => { e.preventDefault(); change({ zoom: edit.zoom * Math.exp(-e.deltaY * 0.0015) }); }, { passive: false });
    stage.addEventListener("keydown", e => { const f = frame(w, h, edit, want()), step = f.w / 40, go = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] }[e.key]; if (go) { e.preventDefault(); remember(); edit = pushed(w, h, edit, want(), ...go); show(); } else if (e.key === "+" || e.key === "=") change({ zoom: edit.zoom * 1.08 }); else if (e.key === "-") change({ zoom: edit.zoom / 1.08 }); else if (e.key === "," || e.key === ".") change({ turn: Math.max(-180, Math.min(180, edit.turn + (e.key === "," ? -1 : 1))) }); });
    const watch = new ResizeObserver(() => paint()); watch.observe(stage); d.addEventListener("close", () => watch.disconnect()); show(); stage.focus({ preventScroll: true }); return { dialog: d, get edit() { return read(edit); } };
  }
  return { read, same, frame, pushed, tone, load, shrink, ending, render, open };
})();
// ==== PICTURE END ====
