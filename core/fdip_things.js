// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
// Things that can be carried from one PlayCED screen to another: a unit, a container, or a whole question. Contract 30.
// ==== THINGS BEGIN ====
const PLAYCED_THINGS = (() => {
  "use strict";
  const TYPE = "application/x-playced+json", MOST = 400000;      // characters
  const OWN = {
    unit: ["unit", "r0", "unitWidth", "unitHeight", "unitRound", "unitCorners", "turn", "turnBy"],
    container: ["shape", "R", "width", "height", "polygon", "zones", "margin"],
    question: null                                               // everything but what plugins add
  };
  const NAMES = { unit: "unit", container: "container", question: "whole question" }, NEVER = ["forces", "params"];
  const plain = (o) => !!o && typeof o === "object" && !Array.isArray(o);
  const keysOf = (K, what) => K.SETTINGS.map(d => d.key).filter(k => k === "length" || !NEVER.includes(k) && (!OWN[what] || OWN[what].includes(k)));

  // A thing made from settings: only the ones that belong to it, and only those that matter for it.
  function pack(K, what, settings, name) {
    if (!Object.prototype.hasOwnProperty.call(OWN, what)) throw new Error("A thing is a unit, a container or a question.");
    const own = {}, s = K.cleanSettings(settings);
    keysOf(K, what).forEach(k => { const d = K.SETTINGS.find(x => x.key === k); if (k === "unitCorners" && s.unit !== "custom" || k === "polygon" && s.shape !== "custom" || what !== "container" && !K.settingMatters(d, s)) return; put(own, k, K.getSetting(s, k)); });
    return { kind: "fdip.thing", schemaVersion: 1, what, name: String(name || "").slice(0, 120), settings: JSON.parse(JSON.stringify(own)) };
  }
  function put(o, key, v) { const path = key.split("."), last = path.pop(); path.reduce((x, k) => x[k] || (x[k] = {}), o)[last] = v; }

  // Whatever arrives (a drop, a link, another window) goes through here. The result holds checked values only, or it is null.
  // A formula has to be plain arithmetic: one that is code would run at the next sweep.
  function read(K, raw) {
    let t = raw; if (typeof raw === "string") { if (raw.length > MOST) return null; try { t = JSON.parse(raw); } catch (e) { return null; } }
    if (!plain(t) || t.kind !== "fdip.thing" || t.schemaVersion !== 1 || !Object.prototype.hasOwnProperty.call(OWN, t.what) || !plain(t.settings)) return null;
    const own = {}; let count = 0;
    for (const k of keysOf(K, t.what)) {
      const v = K.getSetting(t.settings, k); if (v === undefined) continue;
      const d = K.SETTINGS.find(x => x.key === k), good = K.settingValue(d, v); if (!good.ok) return null;
      if (d.kind === "formula") { const p = K.parseExpr(good.value); if (!p.ok || !p.sameAsJs) return null; }
      put(own, k, good.value); if (k !== "length") count++;
    }
    return count ? { kind: t.kind, schemaVersion: 1, what: t.what, name: typeof t.name === "string" ? t.name.replace(/\s+/g, " ").trim().slice(0, 120) : "", settings: own } : null;
  }
  // These settings with the thing in them.
  function into(K, settings, thing) {
    const s = K.cleanSettings(settings); keysOf(K, thing.what).forEach(k => { const v = K.getSetting(thing.settings, k); if (v !== undefined && (k !== "length" || v === "mm")) K.putSetting(s, k, v); });
    return K.cleanSettings(s);
  }
  // A thing in words, by the engine's own ones.
  function words(K, thing, shown) {
    const s = into(K, {}, thing); s.length = thing.settings.length || "none";
    if (thing.what === "unit") { const u = K.unitOf(s); return u ? K.unitWords(u, s.length, shown) : "circle of radius " + K.lengthText(s.r0, s.length, shown); }
    if (thing.what === "container") return K.describeContainer(s, s.R, shown) + (s.zones.length ? ", " + K.zonesText(s.zones) : "") + (s.margin ? ", edge margin " + K.lengthText(s.margin, s.length, shown) : "");
    return K.describeSettings(s, [], shown);
  }
  // What to draw for it: a container alone, one unit, or both at the same scale.
  function picture(K, thing) {
    const s = into(K, {}, thing), unit = K.unitOf(s), geo = unit ? "flat_shapes" : "default_circle_geometry", at = Object.assign({ id: 0, coords: [0, 0], orientation: null }, unit || { shape: "disk", params: { r: s.r0 } }), flat = K.flatUnit(at, geo);
    if (thing.what === "unit") return { units: [Object.assign(flat, { gen: 0 })], outline: { shape: "circle", R: flat.r, vertices: null, zones: [], bounded: false, extent: flat.r }, alone: true };
    const c = K.containerOf(Object.assign({}, s, { bounded: true })), v = c.params.vertices, R = v ? v.reduce((m, p) => Math.max(m, Math.hypot(p[0], p[1])), 0) : c.params.R;
    return { units: thing.what === "question" ? [Object.assign(flat, { gen: 0 })] : [], outline: { shape: s.shape, R: c.params.R, vertices: v || null, zones: s.zones, bounded: true, extent: R } };
  }

  // Dragging. get() is asked when the drag starts, so it always gives what is there at that moment.
  function offer(e, get) {
    e.draggable = true; e.style.cursor = "grab";
    e.addEventListener("dragstart", ev => { const t = get(); if (!t) return ev.preventDefault(); ev.dataTransfer.setData(TYPE, JSON.stringify(t)); ev.dataTransfer.setData("text/plain", t.name || NAMES[t.what]); ev.dataTransfer.effectAllowed = "copy"; });
  }
  const carries = (ev) => !!ev.dataTransfer && Array.from(ev.dataTransfer.types).includes(TYPE);
  // take(text) for a thing, files(list) for files from the computer, if there is something to do with them. mark(on) shows that it can be dropped here.
  function accept(e, take, files, mark) {
    let depth = 0; const fits = ev => carries(ev) || !!files && !!ev.dataTransfer && Array.from(ev.dataTransfer.types).includes("Files"), off = () => { depth = 0; if (mark) mark(false); };
    const on = { dragenter: ev => { if (!fits(ev)) return; ev.preventDefault(); if (!depth++ && mark) mark(true, carries(ev)); }, dragover: ev => { if (fits(ev)) { ev.preventDefault(); ev.dataTransfer.dropEffect = "copy"; } }, dragleave: ev => { if (fits(ev) && --depth <= 0) off(); },
      drop: ev => { if (!fits(ev)) return; ev.preventDefault(); off(); if (carries(ev)) take(ev.dataTransfer.getData(TYPE)); else if (ev.dataTransfer.files.length) files(ev.dataTransfer.files); } };
    Object.entries(on).forEach(([k, f]) => e.addEventListener(k, f)); return () => Object.entries(on).forEach(([k, f]) => e.removeEventListener(k, f));
  }

  // Without dragging: the home screen around this page takes it; or a placer that is open in another window; or a new one opens.
  // Several placers can be open. The sender asks who is there and gives the thing to the first that answers.
  const line = () => typeof BroadcastChannel === "function" ? new BroadcastChannel("playced-things") : null, some = () => Math.random().toString(36).slice(2);
  function knock(thing, patience) {                       // -> true when an open placer took it
    return new Promise(done => {
      const c = line(), id = some(); if (!c) return done(false); let to = null; const end = ok => { clearTimeout(wait); c.close(); done(ok); }, wait = setTimeout(() => end(false), patience || 400);
      c.onmessage = ev => { const m = ev.data || {}; if (m.here === id && to === null) { to = m.me; c.postMessage({ to, id, thing: JSON.stringify(thing) }); } else if (m.done === id) end(m.ok === true); };
      c.postMessage({ ask: id });
    });
  }
  async function send(thing) {
    const home = (() => { try { return window.parent !== window && window.parent.PLAYCED_HOME || null; } catch (e) { return null; } })();
    if (home) { await home.place(thing); return "home"; }
    if (await knock(thing)) return "open";
    window.open("/#take=" + encodeURIComponent(JSON.stringify(thing)), "_blank"); return "new";
  }
  // For a placer: take(text) -> true when it is taken. Returns an undo.
  function listen(take) {
    const c = line(), me = some(); if (!c) return () => {};
    c.onmessage = ev => { const m = ev.data || {}; if (typeof m.ask === "string") c.postMessage({ here: m.ask, me }); else if (m.to === me && typeof m.thing === "string") c.postMessage({ done: m.id, ok: take(m.thing) === true }); };
    return () => c.close();
  }
  const CLIP_KEY = "playced_clipboard_v1";
  function copy(payload, label) {
    if (!payload || typeof payload !== "object") return false;
    let raw = "";
    try { raw = JSON.stringify(payload); } catch (e) { return false; }
    if (raw.length > MOST) return false;
    const env = {
      kind: typeof payload.kind === "string" ? payload.kind : "playced.item",
      label: typeof label === "string" ? label.slice(0, 100) : (payload.title || payload.name || "Item"),
      copiedAt: Date.now(),
      data: payload,
    };
    try { localStorage.setItem(CLIP_KEY, JSON.stringify(env)); } catch (e) { return false; }
    try {
      if (typeof navigator !== "undefined" && navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
        navigator.clipboard.writeText(raw).catch(() => {});
      }
    } catch (e) {}
    return true;
  }
  function copied() {
    try {
      const s = localStorage.getItem(CLIP_KEY);
      if (!s || s.length > MOST + 1024) return null;
      const env = JSON.parse(s);
      return env && typeof env === "object" && env.data ? env : null;
    } catch (e) { return null; }
  }
  function clearCopied() {
    try { localStorage.removeItem(CLIP_KEY); } catch (e) {}
  }
  return { TYPE, NAMES, pack, read, into, words, picture, offer, accept, knock, send, listen, copy, copied, clearCopied };
})();
// ==== THINGS END ====
