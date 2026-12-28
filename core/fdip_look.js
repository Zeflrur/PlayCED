// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Which look a page wears: dark, light, high contrast or that of the computer, colors that stay apart for every eye, and the size of
// the text. The colors themselves stand in faces/face.css. One choice for all screens, kept in this browser. Contract 34.
// It runs before the page is drawn, so nothing flashes.

// ==== LOOK BEGIN ====
window.fdipErrors = []; [["error", e => e.message], ["unhandledrejection", e => String(e.reason && e.reason.message || e.reason)]].forEach(([name, say]) => window.addEventListener(name, e => { const t = say(e); if (t) window.fdipErrors = window.fdipErrors.concat([String(t).slice(0, 300)]).slice(-5); }));      // the last mistakes of this page, for "Report a problem". They stay here
const PLAYCED_LOOK = (function () {
  const KEEP = "playced_look_v1", MINE = "playced_own_looks_v1", MOST = 40, LOOKS = [["dark", "Dark"], ["light", "Light"], ["contrast", "High contrast"], ["auto", "Like this computer"]], SIZES = [[1, "Normal"], [1.15, "Large"], [1.3, "Larger"], [1.5, "Largest"]];
  const root = document.documentElement, framed = window.parent !== window, light = matchMedia("(prefers-color-scheme: light)"), more = matchMedia("(prefers-contrast: more)"), watchers = new Set(), seen = new Map(); let choice = clean(null), worn = "", painted = [];
  // A look of your own: { kind, schemaVersion, name, from: "dark" | "light" | "contrast", colors: { name: "#rrggbb" or "#rrggbbaa" } }. What it does
  // not name stays as in the look it came from. Anything else in it is left out, because it may come from a file or from another page.
  function ownLook(v) {
    if (!v || typeof v !== "object" || !v.colors || typeof v.colors !== "object" || typeof v.name !== "string" || !v.name.trim()) return null; const colors = {}; Object.keys(v.colors).slice(0, 200).forEach(n => { const c = v.colors[n]; if (/^[a-z][a-z-]{1,24}$/.test(n) && typeof c === "string" && /^#[0-9a-f]{6}([0-9a-f]{2})?$/i.test(c)) colors[n] = c.toLowerCase(); });
    return { kind: "playced.look", schemaVersion: 1, name: v.name.trim().slice(0, 40), from: ["dark", "light", "contrast"].includes(v.from) ? v.from : "dark", colors };
  }
  const saved = () => { try { const l = JSON.parse(localStorage.getItem(MINE)); return Array.isArray(l) ? l.map(ownLook).filter(Boolean).slice(0, MOST) : []; } catch (e) { return []; } }, write = l => { try { localStorage.setItem(MINE, JSON.stringify(l.slice(0, MOST))); return true; } catch (e) { return false; } };
  // Keeps a look of your own under its name; one with the same name is replaced.
  const own = { list: saved, read: ownLook, save: v => { const l = ownLook(v); return !!l && write([l].concat(saved().filter(x => x.name !== l.name))); }, drop: name => write(saved().filter(x => x.name !== name)) };
  function clean(v) { v = v && typeof v === "object" ? v : {}; const mine = v.look === "own" ? ownLook(v.mine) : null; return { look: mine ? "own" : LOOKS.some(l => l[0] === v.look) ? v.look : "dark", mine, safe: v.safe === true, text: SIZES.some(s => s[0] === v.text) ? v.text : 1 }; }
  const read = () => { try { choice = clean(JSON.parse(localStorage.getItem(KEEP))); } catch (e) {} }, keep = () => { try { localStorage.setItem(KEEP, JSON.stringify(choice)); } catch (e) {} };
  const look = () => choice.look === "own" ? choice.mine.from : choice.look !== "auto" ? choice.look : more.matches ? "contrast" : light.matches ? "light" : "dark";
  function wear() {
    root.dataset.look = look(); root.toggleAttribute("data-safe", choice.safe && !choice.mine); painted.forEach(n => root.style.removeProperty("--" + n)); painted = choice.mine ? Object.keys(choice.mine.colors) : []; painted.forEach(n => root.style.setProperty("--" + n, choice.mine.colors[n])); root.style.setProperty("--text", framed ? 1 : choice.text); seen.clear();
    const now = JSON.stringify([look(), choice]); if (now === worn) return; const first = !worn; worn = now; if (first) return;
    watchers.forEach(fn => { try { fn(); } catch (e) { console.error("Look:", e); } }); document.querySelectorAll("canvas").forEach(c => { if (c._fdipRedraw) try { c._fdipRedraw(); } catch (e) { console.error("Look:", e); } });
  }
  function set(change) { choice = clean(Object.assign({}, choice, change)); keep(); wear(); }
  // The number of a color, for canvases. fade: from 0, not there, to 1.
  function color(name, fade) {
    if (!seen.has(name)) seen.set(name, getComputedStyle(root).getPropertyValue("--" + name).trim() || "#94a3b8"); const c = seen.get(name); if (fade === undefined) return c;
    return c.slice(0, 7) + Math.round(Math.max(0, Math.min(1, fade)) * (c.length === 9 ? parseInt(c.slice(7), 16) : 255)).toString(16).padStart(2, "0");
  }
  const make = (tag, text, css) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (css) e.style.cssText = css; if (tag === "button") e.type = "button"; return e; };
  // Hands a file to the browser, which puts it where the person's downloads go. Pages with the folder "Saved" use PLAYCED_SAVED.give, which calls this.
  function download(name, data, type) { const b = data instanceof Blob ? data : new Blob([data], { type: type || "text/plain;charset=utf-8" }), a = make("a"), url = URL.createObjectURL(b); a.href = url; a.download = String(name).split("/").pop(); a.click(); setTimeout(() => URL.revokeObjectURL(url), 60000); return b; }
  // A small window over any page: for this choice, for "About" and for what is new. The browser keeps the keyboard inside and Esc closes it.
  function sheet(id, title, wide) {
    const old = document.getElementById(id); if (old) old.remove(); const d = make("dialog", undefined, "width:" + (wide || 560) + "px;max-width:calc(100vw - 24px);max-height:90vh;overflow:auto;padding:18px;border:1px solid var(--edge);border-radius:10px;background:var(--card);color:var(--ink);font:14px/1.5 system-ui,sans-serif;"), head = make("div", undefined, "display:flex;justify-content:space-between;align-items:flex-start;gap:10px;margin-bottom:8px;"), h = make("h2", title, "margin:0;font-size:17px;"), x = make("button", "Close");
    d.id = id; h.id = id + "Title"; d.setAttribute("aria-labelledby", h.id); head.append(h, x); d.append(make("style", "#" + id + "::backdrop { background: var(--veil); }"), head); x.addEventListener("click", () => d.close()); d.addEventListener("click", e => { if (e.target === d) d.close(); }); d.addEventListener("close", () => d.remove()); d.addEventListener("keydown", e => e.stopPropagation());
    document.body.append(d); d.showModal(); return d;
  }
  function open() {
    const d = sheet("playcedLook", "Look and text size"), group = (name, list, is, act1, face) => {
      const f = make("fieldset", undefined, "border:0;padding:0;margin:0 0 14px;"), row = make("div", undefined, "display:flex;flex-wrap:wrap;gap:8px;"); f.append(make("legend", name, "font-weight:700;padding:0;margin-bottom:6px;"), row);
      list.forEach(([value, label, act2]) => { const act = act2 || act1; const b = make("button", undefined, "display:flex;align-items:center;gap:8px;padding:7px 12px;"); if (face) b.append(face(value)); b.append(label); b.dataset.value = String(value); const say = () => { const on = is(value); b.setAttribute("aria-pressed", String(on)); b.style.outline = on ? "2px solid var(--sky)" : ""; }; b.addEventListener("click", () => { act(value); d.querySelectorAll("button[data-value]").forEach(q => q._say()); }); b._say = say; say(); row.append(b); }); d.append(f);
    };
    // Each choice wears its own colors.
    const sample = (v, safe) => { const mine = own.list().find(l => "own " + l.name === v); const s = make("span", undefined, "display:inline-flex;gap:3px;padding:5px;border-radius:6px;border:1px solid var(--edge);background:var(--paper);"); s.dataset.look = mine ? mine.from : v === "auto" ? (more.matches ? "contrast" : light.matches ? "light" : "dark") : v; if (mine) Object.keys(mine.colors).forEach(n => s.style.setProperty("--" + n, mine.colors[n])); if (safe) s.dataset.safe = ""; ["best", "unit", "keep"].forEach(n => s.append(make("i", undefined, "width:11px;height:11px;border-radius:50%;background:var(--" + n + ");"))); return s; };
    group("Look", LOOKS.concat(own.list().map(l => ["own " + l.name, l.name, () => set({ look: "own", mine: l })])), v => choice.mine ? v === "own " + choice.mine.name : choice.look === v, v => set({ look: v }), v => sample(v, choice.safe && !v.startsWith("own ")));
    if (typeof PLAYCED_PALETTE !== "undefined") { const b = make("button", choice.mine ? "Change your own colors" : "Make your own colors", "margin:-4px 0 14px;padding:7px 12px;"); b.id = "ownColorsGo"; b.addEventListener("click", () => { d.close(); PLAYCED_PALETTE.open(); }); d.append(b); }
    if (!choice.mine) group("Colors", [[false, "Usual"], [true, "Easy to tell apart"]], v => choice.safe === v, v => set({ safe: v }), v => sample(look(), v));
    group("Text size", SIZES, v => choice.text === v, v => set({ text: v }));
    d.append(make("p", "\u201cEasy to tell apart\u201d uses blue-green and orange in place of green and red. The text size is for the tools on the home screen; in a window of its own, Ctrl and + do the same.", "margin:0;color:var(--soft);font-size:13px;")); return d;
  }

  read(); wear(); [light, more].forEach(q => q.addEventListener("change", wear));
  window.addEventListener("storage", e => { if (e.key === KEEP) { read(); wear(); } });
  // The sandbox and the Control Center have another address, so the home screen that shows them tells them.
  if (framed) { window.addEventListener("message", e => { if (e.source === window.parent && e.data && e.data.playced === "look") { choice = clean(e.data.choice); keep(); wear(); } }); window.parent.postMessage({ playced: "look?" }, "*"); }
  return { color, set, open, sheet, make, download, own, onChange: fn => { watchers.add(fn); return () => watchers.delete(fn); }, get choice() { return Object.assign({}, choice); }, get look() { return look(); }, get scale() { return framed ? choice.text : 1; } };
})();
// ==== LOOK END ====
