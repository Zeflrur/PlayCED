// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// "What is this?" on every page: a right-click, or the link "What is what?", gives the short text for a word, and from there the whole chapter.
// The words stand once, in data/textbook.json, and are the same as in the Textbook. A label on a page that says one of them, or another name for it
// (also), is found by itself; an element can name its word with data-about. So no page has a help text of its own. Contract 61.
// Uses: PLAYCED_LOOK, PLAYCED_MENU. window.FDIP_WORDS: { words, chapters }. Used by: every page of the host.

// ==== HELP BEGIN ====
const PLAYCED_HELP = (() => {
  "use strict";
  const book = window.FDIP_WORDS || { words: [], chapters: {} }, SPOTS = "label, legend, h2, h3, h4, summary, button, option, th, dt, b, small, span, [data-about]", { make, sheet } = PLAYCED_LOOK;
  // What a label says without its unit, its number and what stands behind it: "Unit radius (r0), mm" is "unit radius".
  const plain = t => String(t).replace(/\s+/g, " ").replace(/\([^)]*\)/g, "").replace(/, ?(mm|cm|m|in)\b.*$/, "").replace(/[\s:?!.\u2026]+$/, "").trim().toLowerCase(), names = new Map(); book.words.forEach(w => [w.word, ...w.also || []].forEach(n => names.set(plain(n), w)));
  // The text of an element without the buttons and fields in it.
  const own = e => [...e.childNodes].map(n => n.nodeType === 3 ? n.textContent : n.nodeType === 1 && !n.matches("button, input, select, output, small, p, div, canvas, svg") ? n.textContent : "").join(" ");
  const say = e => e.dataset && e.dataset.about ? names.get(plain(e.dataset.about)) : e.matches(SPOTS) ? names.get(plain(own(e))) : undefined;
  // The word for a spot: its own, that of its label, or that of the box around it, up to five steps out.
  function find(target) { let e = target && target.nodeType === 1 ? target : (target && target.parentElement ? target.parentElement : null); for (let i = 0; e && e !== document.body && i < 5; i++, e = e.parentElement) { const w = say(e) || (e.labels && e.labels[0] && say(e.labels[0])) || (e.matches("p, li, div") && e.querySelectorAll("label").length === 1 ? say(e.querySelector("label")) : undefined); if (w) return w; if (e.matches("section, main, fieldset, dialog")) return undefined; } return undefined; }
  const here = () => [...new Set([...document.querySelectorAll(SPOTS)].filter(e => !e.closest("#playcedHelp") && e.getClientRects().length).map(say).filter(Boolean))].sort((a, b) => a.word.localeCompare(b.word));
  // The whole chapter opens beside the tool on the home screen, or in this window.
  function read(id) { let home = null; try { home = window.PLAYCED_HOME || window.parent.PLAYCED_HOME; } catch (e) { /* another address */ } if (home && home.chapter) home.chapter(id); else location.href = "/textbook#chapter=" + id; }
  function open(word) {
    const w = typeof word === "string" ? names.get(plain(word)) : word, all = here(), d = sheet("playcedHelp", w ? w.word : "What is what?", 460); d.querySelectorAll(".said").forEach(e => e.remove()); const add = (tag, text, css) => { const e = make(tag, text, css); e.classList.add("said"); d.append(e); return e; };
    add("p", w ? w.says : all.length ? "Choose a word that stands on this page. A right-click on it does the same." : "No word on this page stands in the Textbook.", "margin:10px 0;font-size:15px;line-height:1.45;"); const chapter = w && w.see && book.chapters[w.see], go = w && add("button", chapter ? "Read more: " + chapter : "All words in the Textbook", "margin-bottom:12px;"); if (go) { go.id = "helpMore"; go.addEventListener("click", () => { d.close(); read(chapter ? w.see : "words"); }); }
    const others = all.filter(x => x !== w); if (others.length) { if (w) add("div", "Also on this page", "color:var(--soft);font-size:12.5px;margin-bottom:6px;"); const row = add("div", undefined, "display:flex;flex-wrap:wrap;gap:6px;"); others.forEach(x => { const b = make("button", x.word, "padding:4px 10px;font-size:13px;"); b.dataset.word = x.word; b.addEventListener("click", () => { open(x); const f = document.getElementById("helpMore"); if (f) f.focus(); }); row.append(b); }); } return d;
  }
  function layerOf(el) {
    let e = el && el.nodeType === 1 ? el : (el && el.parentElement ? el.parentElement : null);
    while (e && e !== document.documentElement) {
      if (e.dataset && e.dataset.layer) return { id: e.dataset.layer, el: e };
      e = e.parentElement;
    }
    return null;
  }
  function inspectAt(target) {
    const w = find(target);
    const layer = layerOf(target);
    if (w) {
      const d = open(w);
      if (layer && d) {
        const tag = make("div", "Layer: " + layer.id, "color:var(--soft);font-size:12px;margin-top:8px;");
        tag.classList.add("said");
        d.append(tag);
      }
      return { word: w, layer: layer ? layer.id : null, dialog: d };
    }
    const meta = (typeof PLAYCED_BAR !== "undefined" && Array.isArray(PLAYCED_BAR.LAYERS) && layer)
      ? PLAYCED_BAR.LAYERS.find(l => l.id === layer.id)
      : null;
    const d = sheet("playcedHelp", meta ? (meta.name + " layer") : (layer ? ("Layer: " + layer.id) : "What is what?"), 460);
    d.querySelectorAll(".said").forEach(e => e.remove());
    const add = (tag, text, css) => { const e = make(tag, text, css); e.classList.add("said"); d.append(e); return e; };
    if (meta) {
      add("p", "Wide screen: " + meta.wide + ". Slim screen: " + meta.slim + ".", "margin:10px 0;font-size:15px;line-height:1.45;");
    } else if (layer) {
      add("p", "This part belongs to the \"" + layer.id + "\" layer on both wide and slim windows.", "margin:10px 0;font-size:15px;line-height:1.45;");
    } else {
      add("p", "No glossary word is directly here. Pick any word below or right-click a label.", "margin:10px 0;font-size:15px;line-height:1.45;");
    }
    const all = here();
    if (all.length) {
      const row = add("div", undefined, "display:flex;flex-wrap:wrap;gap:6px;margin-top:8px;");
      all.slice(0, 10).forEach(x => {
        const b = make("button", x.word, "padding:4px 10px;font-size:13px;");
        b.dataset.word = x.word;
        b.addEventListener("click", () => open(x));
        row.append(b);
      });
    }
    return { word: null, layer: layer ? layer.id : null, dialog: d };
  }
  if (typeof PLAYCED_MENU !== "undefined") PLAYCED_MENU.add({ id: "what", where: "body", items: ({ target }) => { const w = find(target); return w ? [{ label: "What is \"" + w.word + "\"?", run: () => open(w) }] : []; } });
  const door = document.getElementById("fdipAboutLink"); if (door && book.words.length && !["/textbook", "/home"].includes(location.pathname)) { const a = make("a", "What is what?", "margin-right:12px;"); a.id = "fdipHelpLink"; a.href = "#words"; a.title = "The words on this page, in short"; a.addEventListener("click", e => { e.preventDefault(); open(); }); door.before(a, " "); }
  return { find, here, open, read, layerOf, inspectAt };
})();
// ==== HELP END ====
