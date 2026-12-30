// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// The menu of a right-click, a long press or the menu key. A screen says which entries belong to which spot; this file shows them.
// The browser's own menu stays where it is the better one: in text boxes, on links and on marked text. Shift + right-click always
// brings it. Contract 33.

// ==== MENU BEGIN ====
const PLAYCED_MENU = (function () {
  const makers = []; let shown = null;                    // shown: { back, box, from } while a menu is open

  // { id, where: a CSS selector, items({ target, at, event }) -> list }. at is the element that fits the selector. An entry is
  // { label, run, note?, keys?, off?, on? }, { title } for a line of text, "-" for a division, or anything empty, which is left out.
  function add(menu) {
    if (!menu || typeof menu.id !== "string" || !menu.id || typeof menu.where !== "string" || typeof menu.items !== "function") throw new Error("A menu needs id, where and items().");
    if (makers.some(m => m.id === menu.id)) throw new Error("There is already a menu called " + menu.id + "."); document.querySelector(menu.where);      // a selector that cannot be read fails here, not at the first click
    makers.push(menu);
    const cardReg = typeof PLAYCED_CARD !== "undefined" ? PLAYCED_CARD.shared().register({ cardSchemaVersion: 1, id: "menu." + menu.id.toLowerCase().replace(/[^a-z0-9_.-]+/g, "-"), kind: "menu", title: "Menu: " + menu.id, origin: "builtin", gives: "Right-click menu for " + menu.where, touches: [], shows: menu.where, check: { input: null, expected: menu.id } }, () => menu.id) : null;
    return () => { if (cardReg && cardReg.unregister) cardReg.unregister(); const i = makers.indexOf(menu); if (i >= 0) makers.splice(i, 1); };
  }
  function browsersOwn(target, event) {
    if (event.shiftKey || target.closest("textarea, a[href], video, audio, [contenteditable=''], [contenteditable=true]")) return true;
    const box = target.closest("input"); if (box && !["checkbox", "radio", "range", "button", "color"].includes(box.type)) return true;
    const s = window.getSelection(); return !!s && !s.isCollapsed && s.containsNode(target, true);
  }
  function universalEntries(opts) {
    const o = opts && typeof opts === "object" ? opts : {};
    const home = (() => { try { return window.PLAYCED_HOME || (window.parent !== window && window.parent.PLAYCED_HOME) || null; } catch (e) { return null; } })();
    const out = [];
    if (o.onSelect) out.push({ label: o.selectLabel || "Select", run: o.onSelect });
    if (o.onCopy) out.push({ label: o.copyLabel || "Copy", run: o.onCopy });
    if (o.onPaste) out.push({ label: o.pasteLabel || "Paste", run: o.onPaste });
    if (o.onBasket) out.push({ label: o.basketLabel || "Move to Basket", run: o.onBasket });
    if (o.onSaveAs) out.push({ label: o.saveAsLabel || "Save As\u2026 (PlayCED / Files)", run: o.onSaveAs });
    else if (typeof PLAYCED_SAVED !== "undefined" && o.saveData) out.push({ label: "Save As\u2026 (PlayCED / Files)", run: () => PLAYCED_SAVED.saveAs(o.saveData()) });
    if (o.onReport) out.push({ label: o.reportLabel || "Open in Report", run: o.onReport });
    else if (home && home.open) out.push({ label: "Open Report", run: () => home.open("reports") });
    if (o.onHelp) out.push({ label: o.helpLabel || "What is this? (Help)", run: o.onHelp });
    else if (typeof PLAYCED_HELP !== "undefined" && PLAYCED_HELP.read) out.push({ label: "What is this? (Help)", run: () => PLAYCED_HELP.read() });
    return out;
  }
  // The spot that is nearest to the click speaks first; what lies around it follows below a line.
  // When no specific menu matched the target, show the project-wide universal menu fallback.
  function entries(target, event) {
    const out = []; let matched = false;
    makers.map(m => ({ m, at: target.closest(m.where) })).filter(x => x.at).sort((a, b) => a.at === b.at ? 0 : a.at.contains(b.at) ? 1 : -1).forEach(({ m, at }) => {
      matched = true;
      let list = []; try { list = m.items({ target, at, event }) || []; } catch (e) { console.error("Menu " + m.id + ":", e); }
      out.push("-", ...list.filter(Boolean));
    });
    if (!matched) {
      const sel = window.getSelection ? String(window.getSelection() || "").trim() : "";
      const home = (() => { try { return window.PLAYCED_HOME || (window.parent !== window && window.parent.PLAYCED_HOME) || null; } catch (e) { return null; } })();
      const nearAbout = target && target.closest ? target.closest("[data-about]") : null;
      const fallback = universalEntries({
        onCopy: sel ? () => { try { navigator.clipboard.writeText(sel); } catch (e) {} } : null,
        onBasket: home && home.note ? () => home.note({ text: sel || (target.textContent || "").trim().slice(0, 280), side: "menu" }) : null,
        basketLabel: sel ? "Save selection to Notes" : null,
        onHelp: nearAbout && typeof PLAYCED_HELP !== "undefined" && PLAYCED_HELP.say ? () => PLAYCED_HELP.say(nearAbout.dataset.about) : null,
        helpLabel: nearAbout ? "What is \"" + nearAbout.dataset.about + "\"?" : null,
      });
      if (fallback.length) out.push(...fallback);
    }
    const tidy = out.filter((x, i) => x !== "-" || i > 0 && out[i - 1] !== "-"); while (tidy[0] === "-") tidy.shift(); while (tidy[tidy.length - 1] === "-") tidy.pop(); return tidy;
  }
  function close(quiet) {
    if (!shown) return; const { back, from } = shown; shown = null; window.removeEventListener("blur", close); window.removeEventListener("resize", close); back.remove();
    if (quiet !== true && from && from.isConnected) from.focus({ preventScroll: true });
  }
  function open(list, x, y) {
    close(true); const back = document.createElement("div"), box = document.createElement("div"), from = document.activeElement; back.id = "playcedMenu"; back.style.cssText = "position:fixed;inset:0;z-index:100001;";
    box.setAttribute("role", "menu"); box.setAttribute("aria-label", "Menu"); box.style.cssText = "position:absolute;min-width:190px;max-width:min(340px,calc(100vw - 16px));max-height:calc(100vh - 16px);overflow:auto;padding:5px;background:var(--card);border:1px solid var(--edge);border-radius:9px;box-shadow:0 12px 32px #000a;color:var(--ink);font:13px/1.35 system-ui,sans-serif;";
    list.forEach(x => {
      if (x === "-") { const l = document.createElement("div"); l.setAttribute("role", "separator"); l.style.cssText = "height:1px;margin:5px 4px;background:var(--button);"; box.appendChild(l); return; }
      if (x.title !== undefined && !x.run) { const l = document.createElement("div"); l.textContent = x.title; l.style.cssText = "padding:4px 10px;color:var(--soft);font-size:12px;"; box.appendChild(l); return; }
      const b = document.createElement("button"), t = document.createElement("span"); b.type = "button"; b.tabIndex = -1; b.disabled = !!x.off; if (x.note) b.title = x.note; b.setAttribute("role", x.on === undefined ? "menuitem" : "menuitemcheckbox"); if (x.on !== undefined) b.setAttribute("aria-checked", String(!!x.on));
      b.style.cssText = "display:flex;gap:18px;justify-content:space-between;width:100%;min-height:30px;padding:6px 10px;border:0;border-radius:6px;background:none;color:inherit;font:inherit;text-align:left;cursor:" + (x.off ? "default" : "pointer") + ";opacity:" + (x.off ? 0.45 : 1) + ";";
      t.textContent = (x.on ? "\u2713 " : "") + x.label; b.setAttribute("aria-label", x.label); b.appendChild(t); if (x.keys) { const k = document.createElement("span"); k.textContent = x.keys; k.style.color = "var(--soft)"; b.appendChild(k); }
      const lit = on => () => { b.style.background = on && !x.off ? "var(--chosen)" : "none"; }; b.addEventListener("focus", lit(true)); b.addEventListener("blur", lit(false)); b.addEventListener("pointerenter", () => { if (!x.off) b.focus({ preventScroll: true }); }); b.style.outline = "none";
      b.addEventListener("click", () => { close(); x.run(); }); box.appendChild(b);
    });
    back.appendChild(box); document.body.appendChild(back); shown = { back, box, from };
    const w = box.offsetWidth, h = box.offsetHeight; box.style.left = Math.max(8, x + w + 8 > innerWidth ? Math.min(x - w, innerWidth - w - 8) : x) + "px"; box.style.top = Math.max(8, Math.min(y, innerHeight - h - 8)) + "px";
    // The click that closes a menu does nothing else. A right-click elsewhere opens the menu of that spot.
    back.addEventListener("pointerdown", e => { if (e.target === back && e.button !== 2) { e.preventDefault(); close(); } });
    back.addEventListener("contextmenu", e => { e.preventDefault(); if (e.target !== back) return; close(); const under = document.elementFromPoint(e.clientX, e.clientY); if (under) ask(under, e); });
    back.addEventListener("wheel", e => { if (e.target === back) close(); }, { passive: true });
    back.addEventListener("keydown", e => {
      const all = Array.from(box.querySelectorAll("button:not(:disabled)")), i = all.indexOf(document.activeElement), go = { ArrowDown: i + 1, ArrowUp: i < 0 ? all.length - 1 : i - 1, Home: 0, End: all.length - 1 }[e.key]; e.stopPropagation();
      if (go !== undefined) { e.preventDefault(); if (all.length) all[(go + all.length) % all.length].focus(); } else if (e.key === "Escape" || e.key === "Tab") { e.preventDefault(); close(); }
      else if (e.key.length === 1 && e.key !== " ") { const k = e.key.toLowerCase(), next = all.slice(i + 1).concat(all.slice(0, i + 1)).find(b => b.textContent.trim().toLowerCase().startsWith(k)); if (next) next.focus(); }
    });
    window.addEventListener("blur", close); window.addEventListener("resize", close); box.tabIndex = -1; box.style.outline = "none"; box.focus({ preventScroll: true });
  }
  function ask(target, event) {                            // true when there was something to show
    const list = entries(target, event); if (!list.some(x => x.run)) return false; let x = event.clientX, y = event.clientY;
    if (!(x > 0 || y > 0)) { const r = target.getBoundingClientRect(); x = r.left + Math.min(24, r.width / 2); y = r.top + Math.min(24, r.height / 2); }      // asked with a key
    open(list, x, y); return true;
  }
  if (typeof document !== "undefined") document.addEventListener("contextmenu", e => { const t = e.target; if (e.defaultPrevented || !t || !t.closest || t.closest("#playcedMenu") || browsersOwn(t, e)) return; if (ask(t, e)) e.preventDefault(); });
  // The entries of buttons that are on the screen already: a menu is a short way, never the only one.
  const press = (b, label) => b && !b.hidden && !b.disabled && b.getClientRects().length ? { label: label || b.textContent.trim(), note: b.title, run: () => b.click() } : null;
  return { add, close, press, universalEntries };
})();
// ==== MENU END ====
