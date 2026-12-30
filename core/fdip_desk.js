// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// The desk of Report: opens, changes, keeps and shows a work. Every change makes a new work, so one step back is only the one before. The four faces
// (web, report, sheet, presentation) are drawn here from the same parts; what a part says comes from core/fdip_work.js as a tree. Contract 70.
// Uses: PLAYCED_WORK, PLAYCED_TABLE, PLAYCED_PICTURE, PLAYCED_SAVED, PLAYCED_THINGS, PLAYCED_DRAW, PLAYCED_AUDIT, PLAYCED_MENU. Used by: faces/reports.html.

// ==== DESK BEGIN ====
(function () {
  "use strict";
  const W = PLAYCED_WORK, T = PLAYCED_TABLE, S = PLAYCED_SAVED, K = window.FDIP.kernel, GIVEN = "@@WORKS@@", GOAL = W.GOAL, U = 150, SHELF = "Works";      // U: how many points one bubble is wide
  const $ = id => document.getElementById(id), home = (() => { try { return window.parent !== window && window.parent.PLAYCED_HOME || null; } catch (e) { return null; } })(), still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
  const el = (tag, cls, text, more) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined && text !== null) e.textContent = text; if (tag === "button") e.type = "button"; Object.entries(more || {}).forEach(([k, v]) => { if (k === "on") Object.entries(v).forEach(([n, f]) => e.addEventListener(n, f)); else if (v === true || v === false) e[k] = v; else e.setAttribute(k, v); }); return e; };
  const button = (id, text, fn, title, cls) => { const b = el("button", cls, text, { on: { click: fn } }); if (id) b.id = id; if (title) { b.title = title; if (text.length < 2) b.setAttribute("aria-label", title); } return b; };
  const NS = "http://www.w3.org/2000/svg", ICONS = { web: "M12 9a3 3 0 1 0 .01 0M4 3.500a1.500 1.500 0 1 0 .01 0M20 4a1.500 1.500 0 1 0 .01 0M5 18.500a1.500 1.500 0 1 0 .01 0M19 18a1.500 1.500 0 1 0 .01 0M5.300 6.200l4.500 4M14.300 10.300l4.500-4M6.200 19l3.900-5M17.800 18.500l-3.900-4.500", report: "M6 3h9l4 4v14H6zM15 3v4h4M9 12h7M9 15.500h7M9 8.500h3", sheet: "M3 5h18v14H3zM3 10h18M9 5v14M15 5v14M3 14.500h18", show: "M3 4h18v12H3zM12 16v4M8 20h8M10.500 7.500v5l4-2.500z", text: "M5 6h14M5 10h14M5 14h14M5 18h8", picture: "M3 5h18v14H3zM3 16l5-5 4 4 3-3 6 6M15.500 8.500a1.200 1.200 0 1 0 .01 0", shape: "M12 3l8 4.500v9L12 21l-8-4.500v-9z", run: "M12 3a9 9 0 1 0 .01 0M9 6.500a2.500 2.500 0 1 0 .01 0M15.500 8.500a2.500 2.500 0 1 0 .01 0M9.500 13a2.500 2.500 0 1 0 .01 0", file: "M4 6h6l2 2h8v11H4z", goal: "M12 3a9 9 0 1 0 .01 0", tie: "M5 5a2 2 0 1 0 .01 0M19 15a2 2 0 1 0 .01 0M6.500 8.500c1 6 7 2 10.500 7.500" };
  const icon = name => { const s = document.createElementNS(NS, "svg"), p = document.createElementNS(NS, "path"); s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("class", "icon"); s.setAttribute("aria-hidden", "true"); p.setAttribute("d", ICONS[name] || ICONS.text); s.append(p); return s; };
  // A tree of core/fdip_work.js as elements. Links only lead to the internet, and what somebody wrote stays text.
  const SVG = ["svg", "path", "rect", "line", "circle", "polyline", "polygon", "text", "g"];
  function dom(tree) { if (typeof tree === "string") return document.createTextNode(tree); const [tag, attrs, ...kids] = tree, e = SVG.includes(tag) ? document.createElementNS(NS, tag) : document.createElement(tag); Object.entries(attrs || {}).forEach(([k, v]) => { if (v !== undefined && !(k === "href" && !/^https?:/.test(v))) e.setAttribute(k, v); }); e.append(...kids.map(dom)); return e; }
  let quiet = 0; function say(text, label, act) { $("say").textContent = text; if (act) $("say").append(button("sayGo", label, () => { $("say").textContent = ""; act(); })); clearTimeout(quiet); quiet = setTimeout(() => { $("say").textContent = ""; }, act ? 15000 : 5000); if ($("work").hidden) $("startSay").textContent = text; }
  const tried = fn => async (...a) => { try { return await fn(...a); } catch (e) { console.error("Report:", e); say(e.message); } };

  // --- The work, and one step back. audits: what the second way says about each sheet.
  let work = null, file = "", past = [], next = [], kept = "", picked = "", tag = "", tagAt = 0, runs = null, stepAt = 0, sheetId = "", cellAt = null, guest = false; const audits = {}, view = { x: 0, y: 0, k: 1, set: false };
  const ctx = () => ({ version: (window.FDIP_ABOUT || {}).version || "", log: runs === null ? null : { runs }, audits });
  // how: a name for changes that belong together, such as typing in one box: they are one step back. draw: false when the page shows it already.
  function change(to, how, draw = true) {
    if (!to || to === work) return; const now = performance.now(); if (!(how && how === tag && now - tagAt < 1500)) { past.push(work); if (past.length > 120) past.shift(); } tag = how || ""; tagAt = now; next = []; work = W.rewrite(to, ctx()); after(draw);
  }
  function after(draw) { if (picked && picked !== GOAL && !W.part(work, picked)) picked = ""; stepAt = Math.min(stepAt, Math.max(0, work.steps.length - 1)); head(); if (draw) paint(); soon(); }
  function back(from, to) { if (!from.length) return; to.push(work); work = from.pop(); tag = ""; after(true); }
  const changed = () => work && JSON.stringify(Object.assign({}, work, { at: 0 })) !== kept;

  // --- What is on the desk stays in this browser until you go on. Pictures are too large for the place where settings live, so it has one of its own.
  const store = (mode, act) => new Promise(done => { try { const r = indexedDB.open("playced-desk", 1); r.onupgradeneeded = () => r.result.createObjectStore("desk"); r.onerror = () => done(null); r.onsuccess = () => { try { const t = r.result.transaction("desk", mode), q = act(t.objectStore("desk")); t.oncomplete = () => { r.result.close(); done(q.result === undefined ? null : q.result); }; t.onerror = () => { r.result.close(); done(null); }; } catch (e) { done(null); } }; } catch (e) { done(null); } });
  let later = 0; const soon = () => { clearTimeout(later); later = setTimeout(hold, 700); }, hold = () => { clearTimeout(later); if (work && !guest) return store("readwrite", s => s.put({ work, file, kept }, "now")); };
  window.addEventListener("pagehide", hold); document.addEventListener("visibilitychange", () => { if (document.hidden) hold(); });

  // --- Opening, keeping, giving away.
  function show(w, o = {}) {
    work = W.rewrite(W.settle(w), ctx()); file = o.file || ""; past = []; next = []; picked = o.picked || ""; stepAt = 0; sheetId = ""; cellAt = null; view.set = false; kept = o.kept !== undefined ? o.kept : o.file ? JSON.stringify(Object.assign({}, work, { at: 0 })) : ""; Object.keys(audits).forEach(k => delete audits[k]);
    $("start").hidden = true; $("work").hidden = false; head(); paint(); soon(); count();
  }
  async function begin(o) {      // when something else lies on the desk it is not lost: one press brings it back
    const was = work, wasFile = file, wasKept = kept, open = was && changed(); show(o.work, o); if (open && !o.quiet) say("\"" + was.name + "\" was not kept yet.", "Back to it", () => show(was, { file: wasFile, kept: wasKept })); return true;
  }
  const count = tried(async () => { const log = await S.readLog(PLAYCED_AUDIT.SHELF); let n = 0; for (;;) { const l = await log.more(); if (!l) break; const mine = l.filter(x => Date.parse(x.at) >= work.since && !x.taken); n += new Set(mine.map(x => x.run)).size; if (mine.length < l.length) break; } runs = n; const w = W.rewrite(work, ctx()); if (w !== work) { work = w; paint(); } });      // for "What was left out": the results that were audited since this work began
  const fileName = () => SHELF + "/" + (S.plain(work.name.replace(/\//g, "-")) || "Work").slice(0, 80) + ".playced-work.json";
  const keep = tried(async () => { work = Object.assign({}, work, { at: Date.now() }); const same = file && file === fileName(), at = await S.put(same ? file : fileName(), W.save(work), same); file = at; kept = JSON.stringify(Object.assign({}, work, { at: 0 })); head(); hold(); say(same ? "Kept. The version before lies in the bin of Saved." : "Kept in Saved as " + at + "."); });
  const COLORS = ["bg", "card", "ink", "soft", "line", "edge", "sky", "on-sky", "info", "formula", "rows", "filler", "warn-ground", "warn-ink"];
  function lightColors() { const e = el("div"); e.dataset.look = "light"; if (document.documentElement.hasAttribute("data-safe")) e.dataset.safe = ""; e.hidden = true; document.body.append(e); const s = getComputedStyle(e), out = Object.fromEntries(COLORS.map(n => [n, s.getPropertyValue("--" + n).trim()])); e.remove(); return out; }      // what leaves PlayCED is for paper and other screens, so it is light
  const plainName = s => S.plain((work.name + (s ? ", " + s : "")).replace(/\//g, "-")), o = () => ({ colors: lightColors(), version: ctx().version });
  function print() { const f = el("iframe"); f.style.cssText = "position:fixed;left:-9999px;width:800px;height:1100px;border:0;"; f.srcdoc = work.as === "show" ? W.slidesPage(work, o()) : work.as === "web" ? W.webPage(work, o()) : W.reportPage(work, o()); f.addEventListener("load", () => { f.contentWindow.focus(); f.contentWindow.print(); setTimeout(() => f.remove(), 60000); }); document.body.append(f); }
  function give() {
    const d = PLAYCED_LOOK.sheet("giveSheet", "Save as", 520), l = el("ul", "picks"), line = (id, name, says, fn) => { const li = el("li"), b = button(id, "", () => { d.close(); fn(); }); b.append(el("b", "", name), el("small", "", says)); li.append(b); l.append(li); }, old = W.stale(work).length;
    if (old) d.append(el("p", "", old + (old === 1 ? " number in the text is" : " numbers in the text are") + " older than the calculation. The page will show both."));
    const allFormats = [
      { label: "Report web page (.html)", ext: ".html", type: "text/html;charset=utf-8", make: async () => W.reportPage(work, o()) },
      { label: "Web diagram page (.html)", ext: ".html", type: "text/html;charset=utf-8", make: async () => W.webPage(work, o()) },
      ...(work.steps.length ? [{ label: "Slides web page (.html)", ext: ".html", type: "text/html;charset=utf-8", make: async () => W.slidesPage(work, o()) }] : []),
      ...work.parts.filter(p => p.what === "sheet").map(p => ({ label: "Sheet \"" + p.name + "\" (.csv)", ext: ".csv", type: "text/csv;charset=utf-8", make: async () => T.toCsv(p.table, W.sheetOf(p)) })),
      { label: "PlayCED work (.playced-work.json)", ext: ".playced-work.json", type: "application/json", make: async () => W.save(work) },
    ];
    if (typeof S.saveAs === "function") line("giveSaveAs", "Save As\u2026 (PlayCED folder or this computer)", "Pick a name, PlayCED shelf/folder, or save to your device", () => S.saveAs({ name: plainName(), shelf: SHELF, formats: allFormats }));
    line("giveReport", "The report as a web page", "One file that needs nothing else and works without the internet", () => S.give(plainName() + ".html", W.reportPage(work, o()), "text/html;charset=utf-8")); line("giveWeb", "The web as a web page", "The drawing with its strings, and every part below it", () => S.give(plainName("web") + ".html", W.webPage(work, o()), "text/html;charset=utf-8")); if (work.steps.length) line("giveSlides", "The slides as a web page", "One step on each screen, or on each sheet of paper", () => S.give(plainName("slides") + ".html", W.slidesPage(work, o()), "text/html;charset=utf-8"));
    line("givePrint", "Print, or a PDF", "What you look at now. The window of your browser has \"Save as PDF\"", print); work.parts.filter(p => p.what === "sheet").forEach(p => line("giveCsv-" + p.id, "\"" + p.name + "\" as a table", "A CSV file for any other program", () => S.give(plainName(p.name) + ".csv", T.toCsv(p.table, W.sheetOf(p)), "text/csv;charset=utf-8"))); line("giveWork", "The work itself", "With all its parts, to go on later or on another computer", () => S.give(plainName() + ".playced-work.json", W.save(work), "application/json")); d.append(l);
  }

  // --- The line above.
  const FACES = [["web", "Web"], ["report", "Report"], ["sheet", "Sheet"], ["show", "Presentation"]];
  const FONT_LABELS = { serif: "Serif", sans: "Sans", mono: "Mono", display: "Display", slab: "Slab" };
  const SIZE_LABELS = { small: "Small", normal: "Normal", large: "Large" };
  const rFont = $("reportFont"), rSize = $("reportSize");
  if (rFont) { Object.keys(W.FONTS).forEach(k => { const q = el("option", "", FONT_LABELS[k] || k); q.value = k; rFont.append(q); }); rFont.addEventListener("change", () => change(Object.assign({}, work, { font: rFont.value }), "font")); }
  if (rSize) { Object.keys(W.SIZES).forEach(k => { const q = el("option", "", SIZE_LABELS[k] || k); q.value = k; rSize.append(q); }); rSize.addEventListener("change", () => change(Object.assign({}, work, { textSize: rSize.value }), "textSize")); }
  document.querySelector(".tabs").append(...FACES.map(([id, name]) => { const b = button("tab-" + id, name, () => turn(id)); b.setAttribute("role", "tab"); b.setAttribute("aria-controls", id); return b; }));
  function turn(face) { if (work.as === face) return; work = Object.assign({}, work, { as: face }); if (face === "web") view.set = false; head(); paint(); soon(); }
  function head() { if (document.activeElement !== $("workName")) $("workName").value = work.name; FACES.forEach(([id]) => $("tab-" + id).setAttribute("aria-selected", String(work.as === id))); if (rFont) { rFont.hidden = work.as !== "report"; rFont.value = work.font && W.FONTS[work.font] ? work.font : "serif"; } if (rSize) { rSize.hidden = work.as !== "report"; rSize.value = work.textSize && W.SIZES[work.textSize] ? work.textSize : "normal"; } $("undo").disabled = !past.length; $("redo").disabled = !next.length; $("keep").textContent = file && !changed() ? "Kept" : "Keep"; const n = W.checks(work, ctx()).length; $("checkGo").replaceChildren("Check", ...(n ? [" ", el("b", "", n)] : [])); $("checkGo").classList.toggle("some", n > 0); document.title = work.name; }
  function paint() { FACES.forEach(([id]) => { $(id).hidden = work.as !== id; }); ({ web: paintWeb, report: paintReport, sheet: paintSheet, show: paintShow })[work.as](); }
  $("workName").addEventListener("input", () => change(Object.assign({}, work, { name: $("workName").value.trim().slice(0, 100) || "Work" }), "name", false)); $("workName").addEventListener("keydown", e => { if (e.key === "Enter") $("workName").blur(); });
  $("undo").addEventListener("click", () => back(past, next)); $("redo").addEventListener("click", () => back(next, past)); $("keep").addEventListener("click", keep); $("give").addEventListener("click", give); $("checkGo").addEventListener("click", check); $("allWorks").addEventListener("click", () => { hold(); $("work").hidden = true; $("start").hidden = false; $("say").textContent = ""; beginPage(); });
  document.addEventListener("keydown", e => { const k = e.key.toLowerCase(); if ($("work").hidden || document.querySelector("dialog[open]") || !(e.ctrlKey || e.metaKey)) return; if (k === "p" && !e.shiftKey) { e.preventDefault(); print(); return; } if (/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) return; if (k === "z" && !e.shiftKey) { e.preventDefault(); back(past, next); } else if (k === "y" || k === "z") { e.preventDefault(); back(next, past); } else if (k === "s") { e.preventDefault(); keep(); } else if (k === "v" && work.as !== "sheet") { const env = PLAYCED_THINGS.copied(); if (env && env.data && (env.data.kind === "playced.art" || env.data.kind === "fdip.thing")) { e.preventDefault(); pasteFromStudio(); } } });
  function check() {
    const d = PLAYCED_LOOK.sheet("checkSheet", "Before anybody else sees it", 640), analysis = W.analyze(work, ctx()), allItems = analysis.checksAll, h = W.hands(work), noteWrap = el("div");
    let activeLayer = "all";
    d.append(el("p", "soft", allItems.length ? "These deserve a look. None of them stands in your way." : "Nothing that PlayCED can see. It cannot see whether it is true."));
    const pills = el("div", "layerPills");
    const listWrap = el("div");
    const makeRow = (c, idStr) => { const li = el("li"), b = button(idStr, "", () => { d.close(); goTo(c.part, c.id); }); b.append(el("span", "", c.says), el("small", "", c.part ? "Show it" : "")); li.append(b); return li; };
    const renderFindings = () => {
      const counts = Object.fromEntries(analysis.layers.map(x => [x.id, x.count]));
      const defs = [["all", "All (" + allItems.length + ")"]].concat(analysis.layers.map(x => [x.id, x.name + " (" + counts[x.id] + ")"]));
      pills.replaceChildren(...defs.map(([id, label]) => {
        const b = button("layerPill-" + id, label, () => { activeLayer = id; renderFindings(); });
        b.setAttribute("aria-pressed", String(activeLayer === id));
        return b;
      }));
      const shownItems = activeLayer === "all" ? allItems : allItems.filter(c => c.layer === activeLayer);
      const out = [];
      let nextIdx = 0;
      if (shownItems.length >= 5) {
        const grouped = new Map();
        shownItems.forEach(c => { const k = c.layer + ":" + c.id; if (!grouped.has(k)) grouped.set(k, []); grouped.get(k).push(c); });
        const flat = el("ul", "picks");
        for (const [k, items] of grouped) {
          if (items.length >= 3) {
            const cl = analysis.clusters.find(x => x.key === k), det = el("details", "cluster"), ul = el("ul", "picks");
            det.dataset.cluster = k;
            det.append(el("summary", "", items.length + "\u00d7 " + (cl ? cl.title : items[0].id)));
            items.forEach(c => ul.append(makeRow(c, "check" + (nextIdx++))));
            det.append(ul);
            out.push(det);
          } else {
            items.forEach(c => flat.append(makeRow(c, "check" + (nextIdx++))));
          }
        }
        if (flat.children.length) out.unshift(flat);
      } else {
        const box = el("ul", "picks");
        shownItems.forEach(c => box.append(makeRow(c, "check" + (nextIdx++))));
        out.push(box);
      }
      if (!shownItems.length) out.splice(0, out.length, el("p", "soft", "Nothing in this layer."));
      listWrap.replaceChildren(...out);
    };
    renderFindings();
    d.append(pills, listWrap);
    const pat = el("details"), pg = analysis.patterns.graph, pc = analysis.patterns.claims, corrs = analysis.patterns.sheets.flatMap(sp => sp.correlations);
    pat.id = "checkPatterns";
    pat.append(el("summary", "", "Patterns & multi-dimensional summary"));
    pat.append(el("p", "soft", "Graph: " + pg.partCount + " parts, " + pg.stringCount + " strings, max depth " + pg.maxDepth + ", loops " + pg.cycleCount + ", hubs " + pg.hubs.length + ", unsupported texts " + pg.unsupportedTexts.length + "."));
    if (pg.hubs.length) pat.append(el("p", "soft", "Hubs: " + pg.hubs.slice(0, 5).map(x => x.name + " (" + x.degree + " strings)").join(", ") + "."));
    if (pg.unsupportedTexts.length) {
      const uRow = el("div", "row");
      uRow.append(el("span", "soft", "Unsupported text: "));
      pg.unsupportedTexts.slice(0, 5).forEach(u => uRow.append(button("", u.name, () => { d.close(); goTo(u.id, "unsupported"); })));
      pat.append(uRow);
    }
    if (corrs.length) pat.append(el("p", "soft", "Sheet correlations: " + corrs.slice(0, 6).map(c => c.partName + " \u2014 " + c.a + " & " + c.b + " " + c.direction + " (r = " + c.r + ", n = " + c.pairs + ")").join("; ") + "."));
    else pat.append(el("p", "soft", "Sheet correlations: none with |r| >= 0.75 across 3+ rows."));
    pat.append(el("p", "soft", "Claims across texts: " + pc.number + " number, " + pc.source + " source, " + pc.opinion + " opinion, " + pc.unbacked + " unbacked."));
    d.append(pat);
    if (h.you + h.rule) d.append(el("p", "soft", h.you + " words in the report are yours, " + h.rule + " were written by rules."));
    const saveBtn = button("saveAnalysisNote", "Save analysis to Notes", () => {
      const ok = home && home.note ? home.note({ text: analysis.summary, side: "reports" }) : (typeof PLAYCED_HANDY !== "undefined" && PLAYCED_HANDY.save({ text: analysis.summary, side: "reports" }));
      saveBtn.textContent = ok ? "Saved to Notes" : (typeof PLAYCED_HANDY !== "undefined" && PLAYCED_HANDY.refusal ? PLAYCED_HANDY.refusal() : "Could not save");
    });
    noteWrap.className = "row"; noteWrap.style.marginTop = "10px"; noteWrap.append(saveBtn); d.append(noteWrap);
  }
  function goTo(id, why) { const p = W.part(work, id); if (p && p.what === "sheet" && why !== "loose" && why !== "string") { sheetId = id; if (work.as === "sheet") return paint(); return turn("sheet"); } if (work.as === "report" && p && work.order.includes(id) && !["loose", "string"].includes(why)) { const e = document.querySelector('.block[data-part="' + id + '"]'); light(id); if (e) e.scrollIntoView({ block: "center" }); return; } picked = id || GOAL; if (work.as === "web") { paint(); lookAt([picked]); } else turn("web"); }
  function light(id) { document.querySelectorAll('[data-part="' + id + '"]').forEach(e => { e.classList.add("found"); setTimeout(() => e.classList.remove("found"), 2600); }); }

  // --- New parts. They are tied to the bubble you chose, or to the main idea.
  function put(raw, o = {}) { const to = o.to || (picked && work.as === "web" ? picked : GOAL), r = W.add(work, raw, { to, says: o.says || "", report: o.report }); if (r.message) { say(r.message); return ""; } picked = r.id; change(r.work); requestAnimationFrame(() => { const e = document.querySelector('.bubble[data-id="' + r.id + '"]'); if (e) { e.classList.add("arrived"); setTimeout(() => e.classList.remove("arrived"), 2200); if (!inSight(r.id)) lookAt(); } light(r.id); }); return r.id; }
  const ADDS = [["text", "Text", "Words of your own", () => { put({ what: "text", name: "Text", text: "" }); focusText(); }], ["sheet", "Sheet", "Rows and columns that calculate", () => put({ what: "sheet", name: "Sheet", table: T.blank() })], ["picture", "Picture", "From this computer. It can be cut and turned", () => ask("image/*")], ["shape", "Shape", "A container or a unit, from the basket or ready-made", shapes], ["saved", "From Saved", "A layout, a picture, a table, a text, or any file you kept", () => fromSaved()], ["show", "Presentation", "A bubble that starts the presentation of this work", () => { if (!work.steps.length) change(Object.assign({}, work, { steps: W.propose(work) })); put({ what: "show", name: "Presentation" }); }]];
  const focusText = () => requestAnimationFrame(() => { const t = $("sideText") || document.querySelector(".block textarea"); if (t) t.focus(); });
  let taking = null; function ask(accept, then) { taking = then || null; $("partFile").accept = accept; $("partFile").value = ""; $("partFile").click(); } $("partFile").addEventListener("change", () => { const l = Array.from($("partFile").files), then = taking; taking = null; if (l.length) then ? then(l[0]) : takeFiles(l); });
  const takeFiles = tried(async (list, o) => { for (const f of list) await takeFile(f, o); }), bare = n => n.split("/").pop().replace(/\.(playced-\w+\.json|\w{1,5})$/i, "").slice(0, 80);
  // One file becomes the part it is good for. saved: its name in the folder Saved, when it lies there already.
  async function takeFile(f, o = {}) {
    const n = f.name.toLowerCase(), saved = o.saved || ""; if (/\.(png|jpe?g|webp|gif|svg|avif|bmp)$/.test(n) || /^image\//.test(f.type)) { const p = await PLAYCED_PICTURE.load(f), b = await PLAYCED_PICTURE.shrink(p, 1800, 1.5e6); return put({ what: "picture", name: bare(f.name), image: await dataUrl(b) }, o); }
    if (/\.(csv|tsv)$/.test(n)) { const r = T.fromText(await f.text()); if (!r.ok) throw new Error(r.message); return put({ what: "sheet", name: bare(f.name), table: r.table }, o); } if (/\.(txt|md)$/.test(n)) return put({ what: "text", name: bare(f.name), text: (await f.text()).slice(0, W.MOST.text) }, o);
    if (/\.json$/.test(n) && f.size < 6e7) { const text = await f.text(); let d = null; try { d = JSON.parse(text); } catch (e) { /* a file like any other */ } if (d && d.kind === "playced.work") { if (!saved || !work) return openText(text, saved); const w = W.read(d); return w ? put({ what: "file", name: w.name, file: saved, says: w.goal }, o) : say("This is no work of PlayCED, or a newer one made it."); } if (d && d.kind === "fdip.thing") return addThing(d, o); if (d && (d.finalUnits || d.recipe && d.result)) return addRun(text, bare(f.name), saved || await S.put(f.name, f), o); }
    const at = saved || await S.put(f.name, f); return put({ what: "file", name: bare(f.name), file: at }, o);
  }
  const dataUrl = b => new Promise((done, fail) => { const r = new FileReader(); r.onload = () => done(r.result); r.onerror = () => fail(new Error("This cannot be read.")); r.readAsDataURL(b); });
  function drawn(layout, opts, w = 720, h = 720) { const c = el("canvas"); c.width = w; c.height = h; PLAYCED_DRAW.layout(c, layout, Object.assign({ fill: 0.47, minRadiusPx: 1 }, opts)); return c.toDataURL("image/webp", 0.9); }      // without a ground, so it stands on a dark screen and on white paper
  function addThing(raw, o) {
    let obj = raw;
    if (typeof raw === "string") { try { obj = JSON.parse(raw); } catch (e) { obj = null; } }
    if (obj && obj.kind === "playced.art" && typeof obj.preview === "string" && /^data:image\/(png|jpeg|webp|gif|svg\+xml);base64,/.test(obj.preview)) {
      const id = put({ what: "picture", name: (obj.title || "Artwork").slice(0, 80), image: obj.preview, artId: obj.artId || "", by: obj.artist || "", license: obj.license || "", says: obj.says || "Placed from Art Studio as a linked picture part." }, o);
      if (id) say("Placed Art Studio artwork as a linked picture part.");
      return id;
    }
    const t = PLAYCED_THINGS.read(K, raw); if (!t) return say("This cannot be used here.");
    const p = PLAYCED_THINGS.picture(K, t);
    const id = put({ what: "shape", name: t.name || PLAYCED_THINGS.NAMES[t.what], thing: t, made: drawn(p, { extent: p.outline.extent, fill: 0.44, showOutline: !p.alone, unitStrokePx: 3 }, 480, 480), says: PLAYCED_THINGS.words(K, t).replace(/^./, c => c.toUpperCase()) }, o);
    if (id) say("Placed shape as a shape part.");
    return id;
  }
  function pasteFromStudio() {
    const env = PLAYCED_THINGS.copied(), d = env && env.data;
    if (!d) return say("Nothing copied yet. Copy a shape or artwork in Studio first.");
    if (d.kind === "playced.art" || d.kind === "fdip.thing") return addThing(d);
    say("Copied item cannot be placed here.");
  }
  // A saved run: what the engine says about it, a picture, and what the audit says. Nothing from the file is run as code.
  async function addRun(text, name, at, o) {
    const r = K.importBlueprint(text); if (!r.ok) return put({ what: "file", name, file: at, says: "A saved run that this version cannot read." }, o); const bp = r.blueprint, s = K.summarizeRun(bp), pic = PLAYCED_DRAW.fromRun(bp), flat = s && s.container && bp.finalUnits.length && bp.finalUnits[0].coords.length === 2, legacy = bp.config.legacy || {}, terms = (bp.seedExpression && bp.seedExpression.terms || []).map(t => t.name + " = " + t.source).join(", ");
    const facts = { units: s ? s.units.placed : bp.finalUnits.length, fillers: s ? s.units.fillers : null, covered: s && s.material.share !== null ? s.material.share * 100 : null, container: flat ? K.describeContainer(K.containerWords(s), s.container.final.size) : "", way: K.rowsText(bp) || (terms ? "By the formula " + terms : ""), print: bp.hashes.result, at: bp.stamp.createdAt };
    const id = put({ what: "run", name, file: at, made: pic && !legacy.space && !legacy.body ? drawn(pic, {}) : "", facts }, o); if (!id) return ""; const a = await PLAYCED_AUDIT.run(bp, { reuse: true }); if (a && W.part(work, id)) change(W.set(work, id, { facts: Object.assign({}, W.part(work, id).facts, { audit: a.says }) }), tag); return id;
  }
  const fromSaved = tried(async () => {
    const all = (await S.list()).files.filter(f => !/^(Audits|Backups)\//.test(f.name) && f.name !== file).sort((a, b) => b.at - a.at), d = PLAYCED_LOOK.sheet("savedPick", "From Saved", 560), find = el("input", "", null, { type: "search", id: "savedFind", placeholder: "Find", "aria-label": "Find in Saved" }), l = el("ul", "picks"), own = button("pickFile", "From this computer instead", () => { d.close(); ask(""); });
    const draw = () => { const words = find.value.toLowerCase().split(/\s+/).filter(Boolean), hit = all.filter(f => words.every(w => f.name.toLowerCase().includes(w))); l.replaceChildren(...hit.slice(0, 60).map((f, i) => { const li = el("li"), b = button("pick" + i, "", tried(async () => { d.close(); await takeFile(new File([await S.blob(f.name)], f.name.split("/").pop()), { saved: f.name }); })); b.append(el("b", "", f.name.split("/").pop()), el("small", "", (f.name.includes("/") ? f.name.split("/")[0] + ", " : "") + new Date(f.at).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }))); li.append(b); return li; })); if (hit.length > 60) l.append(el("li", "soft", (hit.length - 60) + " more. Search finds them.")); if (!hit.length) l.append(el("li", "soft", all.length ? "Nothing has these words." : "Nothing is kept yet. Whatever you save in a tool gets a copy there.")); }; find.addEventListener("input", draw); d.append(find, l, own); draw(); find.focus();
  });
  function shapes() {
    const d = PLAYCED_LOOK.sheet("shapePick", "Shape", 560), box = el("div", "shapes"); let mine = []; try { mine = (JSON.parse(localStorage.getItem("playced_home_v1")) || {}).basket || []; } catch (e) { /* no basket */ } const plain = [["Circle", { unit: "circle", r0: 10 }], ["Square", { unit: "square", r0: 10 }], ["Hexagon", { unit: "hexagon", r0: 10 }], ["Triangle", { unit: "triangle", r0: 10 }]].map(([name, settings]) => ({ kind: "fdip.thing", schemaVersion: 1, what: "unit", name, settings }));
    mine.concat(plain).map(t => PLAYCED_THINGS.read(K, t)).filter(t => t && t.what !== "question").slice(0, 40).forEach((t, i) => { const c = el("canvas"), p = PLAYCED_THINGS.picture(K, t), b = button("shape" + i, "", () => { d.close(); addThing(t); }); c.width = c.height = 128; PLAYCED_DRAW.layout(c, p, { extent: p.outline.extent, fill: 0.44, background: C("paper"), showOutline: !p.alone, unitStrokePx: 1.5, minRadiusPx: 1 }); b.append(c, el("span", "", t.name || PLAYCED_THINGS.NAMES[t.what])); box.append(b); }); d.append(el("p", "soft", "From your basket, and a few ready-made ones. Draw your own in Studio, Shapes, and keep it in the basket."), box);
  }

  // === The web =====================================================================================================================
  const bubbles = new Map(); let at = {}, wordOpen = "", dragging = null;
  const px = p => [p[0] * U, p[1] * U], field = $("field"), layer = $("layer"), strings = $("strings"), path = (cls, d) => { const p = document.createElementNS(NS, "path"); if (cls) p.setAttribute("class", cls); p.setAttribute("d", d); return p; }, scaled = d => d.replace(/-?[\d.]+/g, v => (+v * U).toFixed(1));
  function bubble(id) {      // the inside of a bubble; its place is set by place()
    const p = W.part(work, id), main = id === GOAL, pic = p && (p.made || p.image) || "", b = el("button", "bubble" + (main ? " core" : "") + (pic ? " pic" : ""), null, { "data-id": id }); if (pic) { const i = el("img", "", null, { alt: "", draggable: "false" }); i.src = pic; b.append(i); } if (!main) b.append(icon(p.what)); b.append(el("b", "", main ? work.goal || "What is it about?" : p.name)); if (p) { const t = W.brief(work, p); if (t) b.append(el("small", "", t)); }
    b.setAttribute("aria-label", main ? "Main idea: " + (work.goal || "no words yet") : W.KINDS[p.what] + ": " + p.name); return b;
  }
  let layerLens = { open: false, mode: "all", kinds: new Set() };
  function applyWebLayers() {
    if (!work || !bubbles.size) return;
    const activeLens = layerLens.mode !== "all" || layerLens.kinds.size > 0;
    if (!activeLens) {
      bubbles.forEach(b => { b.classList.remove("dimmed", "flagged"); });
      return;
    }
    const analysis = W.analyze(work, ctx()), nodeById = new Map(analysis.nodes.map(n => [n.id, n]));
    const showKind = n => n.kind === "goal" || !layerLens.kinds.size || layerLens.kinds.has(n.kind);
    bubbles.forEach((b, id) => {
      const n = nodeById.get(id); if (!n) return;
      let match = showKind(n), flag = false;
      if (layerLens.mode === "attention") { match = match && (n.kind === "goal" || n.checks > 0); flag = n.checks > 0; }
      else if (layerLens.mode === "report") { match = match && n.inReport; }
      else if (layerLens.mode === "depth") { match = match && n.depth !== null; b.title = n.depth === null ? "Unreachable from main idea" : "Depth " + n.depth + " from main idea"; }
      else if (layerLens.mode === "evidence") {
        const isEv = ["sheet", "run", "picture", "shape", "file"].includes(n.kind);
        match = match && (n.kind === "goal" || isEv || n.unsupported);
        flag = n.unsupported;
      }
      b.classList.toggle("dimmed", !match);
      b.classList.toggle("flagged", flag);
    });
  }
  function paintWeb() {
    at = W.arrange(work); const ids = [GOAL].concat(work.parts.map(p => p.id)), focus = document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.id : ""; bubbles.clear(); layer.querySelectorAll(".bubble, .word, #tieHand").forEach(e => e.remove());
    ids.forEach(id => { const b = bubble(id); b.classList.toggle("on", id === picked); bubbles.set(id, b); layer.append(b); place(id); b.addEventListener("pointerdown", e => grab(e, id)); b.addEventListener("click", () => { if (dragging) return; choose(id); }); b.addEventListener("keydown", e => nudge(e, id)); }); drawStrings(); hand(); applyWebLayers(); if (layerLens.open && $("webLayerBar")) drawWebLayerBar(); if (focus && bubbles.has(focus)) bubbles.get(focus).focus({ preventScroll: true });
    if (!view.set) { layer.classList.remove("glides"); lookAt(); view.set = true; } $("hint").textContent = work.parts.length ? work.parts.length < 3 ? "Choose a bubble, and what you add is tied to it. Pull the green hand to another bubble to tie the two." : "" : "Add something above. It is tied to the main idea."; paintSide();
  }
  function place(id) { const b = bubbles.get(id), [x, y] = px(at[id]), w = W.wide(id) * U; b.style.left = x + "px"; b.style.top = y + "px"; b.style.width = b.style.height = w + "px"; }
  function drawStrings() {
    layer.querySelectorAll("button.word").forEach(e => e.remove()); strings.replaceChildren(...work.strings.map(s => { const t = W.string(at, s.a, s.b), key = s.a + " " + s.b, mine = picked === s.a || picked === s.b; const w = button("", s.says || "?", () => words(s), s.says ? W.sentence(work, s) : "Say how they belong together", "word" + (s.says ? "" : " none")); w.dataset.string = key; w.setAttribute("aria-label", "String from " + W.nameOf(work, s.a) + " to " + W.nameOf(work, s.b) + ": " + (s.says || "no words yet")); const [x, y] = px(t.mid); w.style.left = x + "px"; w.style.top = y + "px"; if (wordOpen !== key) layer.append(w); return path(mine ? "on" : "", scaled(t.d)); }));
  }
  function words(s) { const t = W.string(at, s.a, s.b), key = s.a + " " + s.b, i = el("input", "word", null, { id: "wordEdit", maxlength: 80, "aria-label": "How they belong together", placeholder: "needs, shows, leads to..." }), [x, y] = px(t.mid); wordOpen = key; drawStrings(); i.value = s.says; i.style.left = x + "px"; i.style.top = y + "px"; layer.append(i); i.focus({ preventScroll: true }); i.select(); let done = false; const end = ok => { if (done) return; done = true; wordOpen = ""; i.remove(); if (ok && i.value.trim() !== s.says) change(W.tie(work, s.a, s.b, i.value)); else drawStrings(); }; i.addEventListener("keydown", e => { e.stopPropagation(); if (e.key === "Enter") end(true); if (e.key === "Escape") end(false); }); i.addEventListener("blur", () => end(true)); }
  const choose = id => { picked = id; bubbles.forEach((b, k) => b.classList.toggle("on", k === id)); drawStrings(); hand(); paintSide(); };
  // The hand on the chosen bubble: pull it to another one to tie them.
  function hand() { const old = $("tieHand"); if (old) old.remove(); if (!picked || !at[picked]) return; const h = button("tieHand", "", () => { const s = $("tieTo"); if (s) s.focus(); }, "Pull it to another bubble to tie them"), r = W.wide(picked) / 2 * 0.76, [x, y] = px([at[picked][0] + r, at[picked][1] + r]); h.setAttribute("aria-label", h.title); h.append(icon("tie")); h.style.left = x + "px"; h.style.top = y + "px"; layer.append(h); h.addEventListener("pointerdown", e => { e.stopPropagation(); e.preventDefault(); dragging = { tie: picked, id: e.pointerId }; h.setPointerCapture(e.pointerId); }); h.addEventListener("pointermove", pull); ["pointerup", "pointercancel"].forEach(n => h.addEventListener(n, e => drop(e, n === "pointerup"))); }
  const spot = e => { const b = field.getBoundingClientRect(); return [((e.clientX - b.left) - view.x) / view.k / U, ((e.clientY - b.top) - view.y) / view.k / U]; }, under = (p, but) => Object.keys(at).find(id => id !== but && Math.hypot(at[id][0] - p[0], at[id][1] - p[1]) < W.wide(id) / 2 + 0.08);
  function pull(e) { if (!dragging || !dragging.tie) return; const p = spot(e), to = under(p, dragging.tie), from = at[dragging.tie]; dragging.to = to || ""; bubbles.forEach((b, id) => b.classList.toggle("aim", id === to)); const old = strings.querySelector(".new"); if (old) old.remove(); strings.append(path("new", scaled("M" + from[0] + " " + from[1] + "L" + p[0] + " " + p[1]))); }
  function drop(e, ok) { const d = dragging; if (!d || !d.tie) return; dragging = null; const old = strings.querySelector(".new"); if (old) old.remove(); bubbles.forEach(b => b.classList.remove("aim")); if (ok && d.to) { change(W.tie(work, d.tie, d.to, (W.tied(work, d.tie, d.to) || { says: "" }).says)); words(W.tied(work, d.tie, d.to)); } }
  function grab(e, id) {
    if (e.button) return; e.stopPropagation(); if (id === GOAL) return; const b = bubbles.get(id), from = spot(e), start = at[id].slice(), pid = e.pointerId; let moves = false; const move = ev => { if (ev.pointerId !== pid) return; const p = spot(ev); if (!moves && Math.hypot(p[0] - from[0], p[1] - from[1]) * U * view.k < 6) return; if (!moves) { moves = true; dragging = { bubble: id }; b.setPointerCapture(pid); b.classList.add("held"); } at[id] = [start[0] + p[0] - from[0], start[1] + p[1] - from[1]]; place(id); drawStrings(); if (picked === id) hand(); };
    const end = ev => { if (ev.pointerId !== pid) return; window.removeEventListener("pointermove", move); window.removeEventListener("pointerup", end); window.removeEventListener("pointercancel", end); b.classList.remove("held"); if (!moves) return; setTimeout(() => { dragging = null; }, 0); if (ev.type === "pointerup") change(Object.assign({}, work, { places: everyPlace() })); else paintWeb(); }; window.addEventListener("pointermove", move); window.addEventListener("pointerup", end); window.addEventListener("pointercancel", end);
  }
  const everyPlace = () => Object.fromEntries(Object.entries(at).filter(([id]) => id !== GOAL).map(([id, p]) => [id, p.map(v => +v.toFixed(4))]));      // once one was moved by hand all of them stay, so nothing jumps
  function nudge(e, id) { const go = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]; if (go && id !== GOAL) { e.preventDefault(); at[id] = [at[id][0] + go[0] * 0.12, at[id][1] + go[1] * 0.12]; change(Object.assign({}, work, { places: everyPlace() }), "move:" + id); } else if ((e.key === "Delete" || e.key === "Backspace") && id !== GOAL) { e.preventDefault(); remove(id); } }
  function remove(id) { const p = W.part(work, id), was = work; picked = ""; change(W.drop(work, id)); say("\"" + p.name + "\" is out.", "Bring it back", () => { change(was); }); }
  // The view: push the ground, wheel or two fingers for near and far, and one button for all of it.
  const near = (e, k) => { const big = Math.max(1, Math.min(2.2, Math.round(7 / k) / 10)); e.style.setProperty("--big", big); e.dataset.far = big > 1 ? k < 0.36 ? "dots" : "names" : ""; };      // from far away only the names stay, and they get larger
  const settle = glide => { near(layer, view.k); layer.classList.toggle("glides", !!glide && !still()); layer.style.transform = "translate(" + view.x.toFixed(1) + "px," + view.y.toFixed(1) + "px) scale(" + view.k.toFixed(4) + ")"; };
  function lookAt(ids) { const b = W.boxOf(at, ids), w = field.clientWidth, h = field.clientHeight, top = 52; if (!w || !h) return; view.k = Math.max(0.05, Math.min(ids ? 1.15 : 1.25, w / ((b.w + 0.5) * U), (h - top) / ((b.h + 0.5) * U))); view.x = w / 2 - (b.x + b.w / 2) * U * view.k; view.y = top + (h - top) / 2 - (b.y + b.h / 2) * U * view.k; settle(view.set); }
  function inSight(id) { const [x, y] = px(at[id] || [0, 0]), r = U / 2, a = x * view.k + view.x, b = y * view.k + view.y; return a - r > 0 && a + r < field.clientWidth && b - r > 40 && b + r < field.clientHeight; }
  function zoom(by, x = field.clientWidth / 2, y = field.clientHeight / 2, glide = false) { const k = Math.max(Math.min(0.15, view.k), Math.min(3, view.k * by)); view.x = x - (x - view.x) * k / view.k; view.y = y - (y - view.y) * k / view.k; view.k = k; settle(glide); }
  field.addEventListener("wheel", e => { e.preventDefault(); const b = field.getBoundingClientRect(); zoom(Math.exp(-e.deltaY * 0.0014), e.clientX - b.left, e.clientY - b.top); }, { passive: false }); const fingers = new Map();
  field.addEventListener("pointerdown", e => { if (e.target.closest("button, input")) return; field.setPointerCapture(e.pointerId); fingers.set(e.pointerId, [e.clientX, e.clientY]); field.style.cursor = "grabbing"; field.dataset.pushed = ""; });
  field.addEventListener("pointermove", e => { const was = fingers.get(e.pointerId); if (!was) return; const other = [...fingers.entries()].find(([id]) => id !== e.pointerId), b = field.getBoundingClientRect(); if (other) { const q = other[1], a = Math.hypot(was[0] - q[0], was[1] - q[1]), c = Math.hypot(e.clientX - q[0], e.clientY - q[1]); if (a > 1) zoom(c / a, (e.clientX + q[0]) / 2 - b.left, (e.clientY + q[1]) / 2 - b.top); } else { view.x += e.clientX - was[0]; view.y += e.clientY - was[1]; if (Math.hypot(e.clientX - was[0], e.clientY - was[1]) > 1) field.dataset.pushed = "yes"; settle(); } fingers.set(e.pointerId, [e.clientX, e.clientY]); });
  ["pointerup", "pointercancel"].forEach(n => field.addEventListener(n, e => { if (!fingers.delete(e.pointerId)) return; field.style.cursor = ""; if (n === "pointerup" && !field.dataset.pushed && picked) choose(""); }));
  const webLayersBtn = button("webLayers", "Layers", () => { layerLens.open = !layerLens.open; webLayersBtn.setAttribute("aria-pressed", String(layerLens.open)); webLayerBar.hidden = !layerLens.open; if (layerLens.open) drawWebLayerBar(); }, "Filter the web by layer, evidence, depth, or kind");
  webLayersBtn.setAttribute("aria-pressed", "false");
  webLayersBtn.setAttribute("data-about", "Pattern lens");
  const webLayerBar = el("div", "", null, { id: "webLayerBar", role: "region", "aria-label": "Web pattern layers", hidden: true });
  function drawWebLayerBar() {
    if (!work) return;
    const modes = [["all", "All"], ["attention", "Attention"], ["report", "In report"], ["depth", "Depth"], ["evidence", "Evidence"]];
    const modeRow = el("div", "row");
    modeRow.append(...modes.map(([id, label]) => {
      const b = button("layerMode-" + id, label, () => {
        layerLens.mode = id;
        if (id !== "depth") bubbles.forEach(x => x.removeAttribute("title"));
        applyWebLayers();
        drawWebLayerBar();
      });
      b.setAttribute("aria-pressed", String(layerLens.mode === id));
      return b;
    }));
    const presentKinds = [...new Set(work.parts.map(p => p.what))];
    const kindRow = el("div", "row");
    kindRow.append(...presentKinds.map(k => {
      const b = button("layerKind-" + k, W.KINDS[k] || k, () => {
        if (layerLens.kinds.has(k)) layerLens.kinds.delete(k);
        else layerLens.kinds.add(k);
        applyWebLayers();
        drawWebLayerBar();
      });
      b.setAttribute("aria-pressed", String(layerLens.kinds.has(k)));
      return b;
    }));
    const headRow = el("div", "row");
    headRow.append(el("strong", "", "Pattern lens"));
    if (layerLens.mode !== "all" || layerLens.kinds.size) headRow.append(button("layerReset", "Clear", () => { layerLens.mode = "all"; layerLens.kinds.clear(); bubbles.forEach(x => x.removeAttribute("title")); applyWebLayers(); drawWebLayerBar(); }));
    webLayerBar.replaceChildren(headRow, modeRow, ...(presentKinds.length ? [kindRow] : []));
  }
  field.append(webLayerBar);
  $("webAdd").append(...ADDS.map(([id, name, says, fn]) => button("add-" + id, "+ " + name, fn, says)), button("pasteStudioBtn", "Paste from Studio", pasteFromStudio, "Paste copied Art Studio artwork or Shapes item")); $("webView").append(webLayersBtn, button("webFar", "\u2212", () => zoom(1 / 1.25, undefined, undefined, true), "Further away"), button("webNear", "+", () => zoom(1.25, undefined, undefined, true), "Closer"), button("webAll", "See all", () => lookAt()), button("webOrder", "Put in order", () => { const was = work; change(Object.assign({}, work, { places: {} })); lookAt(); say("In order again.", "Back to how it was", () => change(was)); }, "Finds a place for every bubble anew"));
  PLAYCED_THINGS.accept(field, raw => addThing(raw), l => takeFiles(Array.from(l)), on => field.classList.toggle("drop", on)); new ResizeObserver(() => { if (work && work.as === "web" && !$("work").hidden && !view.held) lookAt(); }).observe(field);

  // The part you chose, with everything that can be set. The strings are here too, so the web can be built without a mouse.
  function paintSide() {
    const s = $("side"), p = W.part(work, picked), main = picked === GOAL; s.classList.toggle("nothing", !p && !main); if (!p && !main) { s.replaceChildren(el("h2", "", "Web"), el("p", "soft", "Choose a bubble to read and change it. Drag one to move it. A string says how two of them belong together: press its words.")); return; } const keepScroll = s.dataset.id === picked ? s.scrollTop : 0; s.dataset.id = picked;
    const box = [el("h2", "", main ? "Main idea" : W.KINDS[p.what])]; if (main) { const t = el("textarea", "", null, { id: "sideGoal", maxlength: 400, "aria-label": "Main idea" }); t.value = work.goal; t.style.minHeight = "90px"; t.addEventListener("input", () => { change(Object.assign({}, work, { goal: t.value.replace(/\s+/g, " ").slice(0, 400) }), "goal", false); const b = bubbles.get(GOAL).querySelector("b"); b.textContent = t.value || "What is it about?"; }); box.push(t); } else box.push(...editor(p, false));
    const l = el("ul", "strings"), mine = work.strings.filter(x => x.a === picked || x.b === picked); mine.forEach((x, k) => { const li = el("li"), i = el("input", "", null, { id: "string" + k, maxlength: 80, placeholder: "how?", "aria-label": "Words of the string between " + W.nameOf(work, x.a) + " and " + W.nameOf(work, x.b) }); i.value = x.says; i.addEventListener("change", () => change(W.tie(work, x.a, x.b, i.value))); li.append(el("span", "", x.a === picked ? "to " + W.nameOf(work, x.b) : "from " + W.nameOf(work, x.a)), i, button("untie" + k, "\u00d7", () => change(W.untie(work, x.a, x.b)), "Cut this string")); l.append(li); });
    const to = el("select", "", null, { id: "tieTo", "aria-label": "Tie it to" }); to.append(el("option", "", "Tie it to...")); [GOAL].concat(work.parts.map(x => x.id)).filter(id => id !== picked && !W.tied(work, picked, id)).forEach(id => { const q = el("option", "", W.nameOf(work, id).slice(0, 60)); q.value = id; to.append(q); }); to.addEventListener("change", () => { if (to.selectedIndex) { change(W.tie(work, picked, to.value, "")); const f = $("string" + (work.strings.filter(x => x.a === picked || x.b === picked).length - 1)); if (f) f.focus(); } }); box.push(el("h3", "", "Strings"), l, to);
    if (p) { const row = el("div", "row"); row.style.marginTop = "18px"; row.append(button("partOut", "Take it out", () => remove(p.id))); if (p.what !== "show") { const inside = work.order.includes(p.id); row.append(button("partReport", inside ? "Leave it out of the report" : "Put it into the report", () => change(Object.assign({}, work, { order: inside ? work.order.filter(x => x !== p.id) : work.order.concat(p.id) })))); } box.push(row); } s.replaceChildren(...box); s.scrollTop = keepScroll;
  }
  // The controls of one part, for the side of the web and for the report. wide: in the report.
  function editor(p, wide) {
    const box = [], set = (c, how, draw) => change(W.set(work, p.id, c), how, draw), name = el("input", "", null, { id: wide ? "blockName" : "sideName", maxlength: 100, "aria-label": "Name" }); name.value = p.name; name.addEventListener("change", () => set({ name: name.value })); box.push(name);
    const sayIt = label => { const i = el("input", "", null, { id: wide ? "blockSays" : "sideSays", maxlength: 600, placeholder: label, "aria-label": label }); i.value = p.says; i.style.marginTop = "8px"; i.addEventListener("change", () => set({ says: i.value })); return i; };
    if (p.what === "text") {
      const t = el("textarea", "", null, { id: wide ? "blockText" : "sideText", maxlength: W.MOST.text, "aria-label": "Text", placeholder: "Write. An empty line begins a new paragraph, - makes a list, **stars** make it strong." }), row = el("div", "row"), nums = W.numbers(work); t.value = p.text; t.style.marginTop = "8px"; t.addEventListener("input", () => set({ text: t.value, by: "you" }, "text:" + p.id, false)); if (!wide) t.addEventListener("change", () => { const b = bubbles.get(p.id), q = W.part(work, p.id); if (b && q) { const s = b.querySelector("small"); if (s) s.textContent = W.brief(work, q); } });
      if (p.by === "rule") box.push(el("p", "soft", "A rule writes this from the parts, and writes it anew when they change. As soon as you change a word it is yours.")); box.push(t); if (nums.length) { const s = el("select", "", null, { id: wide ? "blockNumber" : "sideNumber", "aria-label": "Put a number in" }); s.append(el("option", "", "Put a number in...")); nums.forEach(n => { const q = el("option", "", n.key + ": " + W.shown(n.value, n)); q.value = n.key; s.append(q); }); s.title = "The number stays tied to its calculation"; s.addEventListener("change", () => { if (!s.selectedIndex) return; const a = t.selectionStart, k = "{" + s.value + "}"; t.setRangeText(k, a, t.selectionEnd, "end"); s.selectedIndex = 0; t.focus(); set({ text: t.value, by: "you" }, "text:" + p.id, false); }); row.append(s); } if (p.rule && p.by !== "rule") row.append(button(wide ? "blockRule" : "sideRule", "Let the rule write it again", () => { const was = work; set({ by: "rule" }); say("The rule wrote it.", "Take mine back", () => change(was)); }));
      const fontSel = el("select", "", null, { id: wide ? "blockFont" : "sideFont", "aria-label": "Font for this text part" }); fontSel.append(el("option", "", "Report default font")); fontSel.firstChild.value = ""; Object.keys(W.FONTS).forEach(k => { const q = el("option", "", FONT_LABELS[k] || k); q.value = k; fontSel.append(q); }); fontSel.value = p.font || ""; fontSel.addEventListener("change", () => set({ font: fontSel.value }));
      const kernLbl = el("label", "soft", "Kerning "), kernIn = el("input", "", null, { id: wide ? "blockKerning" : "sideKerning", type: "number", min: "-2", max: "8", step: "0.5", "aria-label": "Kerning in pixels" }); kernIn.style.width = "68px"; kernIn.value = String(typeof p.kerning === "number" ? p.kerning : 0); kernIn.addEventListener("change", () => { const v = Math.max(-2, Math.min(8, Number(kernIn.value) || 0)); kernIn.value = String(v); set({ kerning: v }); }); kernLbl.append(kernIn, " px");
      row.append(fontSel, kernLbl);
      row.style.marginTop = "6px"; box.push(row);
    } else if (p.what === "sheet") { box.push(el("p", "soft", W.brief(work, p)), sayIt("A sentence above it")); const s = el("select", "", null, { id: wide ? "blockShows" : "sideShows", "aria-label": "What is shown" }); [["both", "Chart and table"], ["chart", "Only the chart"], ["table", "Only the table"]].forEach(([v, n]) => { const q = el("option", "", n); q.value = v; s.append(q); }); s.value = p.shows; s.addEventListener("change", () => set({ shows: s.value })); const r = el("div", "row"); r.style.marginTop = "8px"; r.append(button(wide ? "blockSheet" : "sideSheet", "Open the sheet", () => { sheetId = p.id; turn("sheet"); }, "", "primary"), s); box.push(r);
    } else if (p.what === "picture") { const i = el("img", "", null, { alt: p.says }), r = el("div", "row"); i.src = p.made || p.image; r.append(button(wide ? "blockCut" : "sideCut", "Cut, turn, light", tried(async () => { const q = await PLAYCED_PICTURE.load(p.image); PLAYCED_PICTURE.open({ picture: q, edit: p.edit, title: p.name, use: async edit => { const c = PLAYCED_PICTURE.render(q, edit, 0, 1600); set({ edit, made: PLAYCED_PICTURE.same(edit, null) ? "" : c.toDataURL("image/webp", 0.88) }); } }); }), "The picture itself is never changed")); if (p.artId) r.append(button(wide ? "blockArt" : "sideArt", "Open in Art Studio", () => { if (home && home.open) home.open("art"); else location.href = "/art"; }, "Inspect or edit every layer of this artwork")); const credit = [p.by && "By " + p.by, p.license && "License: " + p.license, p.artId && "Art ID: " + p.artId].filter(Boolean).join(" · "); if (credit && home && home.note) r.append(button(wide ? "blockNote" : "sideNote", "Save credit to Notes", () => { home.note({ text: p.name + " — " + credit, side: "reports" }); say("Saved credit to Notes."); })); box.push(i, r, ...(credit ? [el("p", "soft", credit)] : []), sayIt("What does it show? Also for people who do not see it"));
    } else if (p.what === "shape") { const i = el("img", "", null, { alt: p.says }); if (p.made) i.src = p.made; const sLine = p.thing && p.thing.settings ? "Settings: " + (p.thing.what || "shape") + " — " + Object.entries(p.thing.settings).map(([k, v]) => k + "=" + (Array.isArray(v) ? v.length + " pts" : v)).join(", ") : ""; box.push(i, ...(sLine ? [el("p", "soft", sLine)] : []), sayIt("What does it show? Also for people who do not see it"));
    } else if (p.what === "run" || p.what === "file") { if (p.made) { const i = el("img", "", null, { alt: p.says || p.name }); i.src = p.made; box.push(i); } if (p.what === "run") box.push(el("p", "", [p.facts.units === null ? "" : p.facts.units + " units", p.facts.container, p.facts.covered === null ? "" : p.facts.covered.toFixed(2) + "% covered"].filter(Boolean).join(", ")), ...(p.facts.audit ? [el("p", "soft", p.facts.audit)] : [])); box.push(el("p", "soft", p.file), sayIt("What about it?")); const r = el("div", "row"); r.style.marginTop = "8px"; if (isWork(p.file)) r.append(button(wide ? "blockPresent" : "sidePresent", "Present it", () => presentWork(p.file), "", "primary")); r.append(button(wide ? "blockOpen" : "sideOpen", "Open it", () => openFile(p.file))); box.push(r);
    } else if (p.what === "show") { const r = el("div", "row"); r.style.marginTop = "8px"; r.append(button("sideShow", "Present", () => present(0), "", "primary"), button("sideSteps", "Set the steps", () => turn("show"))); box.push(el("p", "soft", work.steps.length + (work.steps.length === 1 ? " step" : " steps") + (work.way === "web" ? ", a walk through this web" : ", one slide after another")), r); } return box;
  }
  // Another work as a bubble of this one: its presentation is shown right here, and afterwards everything is as before.
  const isWork = name => name.startsWith(SHELF + "/"), presentWork = tried(async name => { const w = W.read(await S.text(name)); if (!w) return say("This is no work of PlayCED, or a newer one made it."); await hold(); const mine = work; guest = true; work = w.steps.length ? w : Object.assign({}, w, { steps: W.propose(w) }); present(0, () => { work = mine; guest = false; paint(); if ($("sidePresent")) $("sidePresent").focus(); }); });
  const openFile = tried(async name => { if (isWork(name)) { const w = W.read(await S.text(name)), here = { picked, kept, file }, mine = work; if (!w) return say("This is no work of PlayCED, or a newer one made it."); await begin({ work: w, file: name, quiet: true }); return say("\"" + w.name + "\" is open.", "Back to \"" + mine.name + "\"", () => show(mine, here)); } const b = await S.blob(name), f = name.split("/").pop(); if (/\.(json|js)$/i.test(f) && home) return home.bring(new File([b], f)); if (home) return home.open("saved"); S.download(f, b); });

  // === The report ==================================================================================================================
  let writing = "";
  function shown(p) { const box = el("div", "shown"), t = W.content(work, p, { rows: 200 }); if (p.what === "text" && !p.text.trim()) { box.classList.add("empty"); box.textContent = "Nothing written yet."; } else box.append(...t.map(dom)); box.querySelectorAll(".num.old").forEach(n => { n.tabIndex = 0; n.setAttribute("role", "button"); const take = () => { const k = n.dataset.key; if (W.numbers(work).some(x => x.key === k)) { change(W.accept(work, k)); say("It says the new number now."); } else say("Its calculation is gone. Change the text."); }; n.addEventListener("click", e => { e.stopPropagation(); take(); }); n.addEventListener("keydown", e => { if (e.key === "Enter") take(); }); n.title += ". Press to take it"; }); return box; }
  function paintReport() {
    const paper = $("paper"), scroll = $("report").scrollTop, h1 = el("h1", "", work.name), by = el("input", "by", null, { id: "reportBy", maxlength: 120, placeholder: "Who made it?", "aria-label": "Who made it" }), box = [h1, el("p", "lead", work.goal || "The main idea has no words yet."), by]; by.value = work.by; by.addEventListener("change", () => change(Object.assign({}, work, { by: by.value }), "by", false));
    paper.style.fontFamily = W.FONTS[work.font] || W.FONTS.serif;
    paper.style.fontSize = W.SIZES[work.textSize] || W.SIZES.normal;
    work.order.map(id => W.part(work, id)).filter(Boolean).forEach((p, i) => {
      const b = el("section", "block" + (p.what === "text" && p.by === "rule" ? " rule" : ""), null, { "data-part": p.id }), acts = el("div", "acts"), move = by_ => () => { change(Object.assign({}, W.move(work, "order", p.id, by_))); const n = $("blockUp-" + p.id); if (n) n.focus(); }, up = button("blockUp-" + p.id, "\u2191", move(-1), p.name + ": further up"), down = button("blockDown-" + p.id, "\u2193", move(1), p.name + ": further down"); up.disabled = !i; down.disabled = i === work.order.length - 1;
      if (writing === p.id) { b.append(...editor(p, true)); const r = el("div", "row"); r.style.marginTop = "8px"; r.append(button("blockDone", "Done", () => { writing = ""; paintReport(); const e = $("blockEdit-" + p.id); if (e) e.focus({ preventScroll: true }); }, "", "primary")); b.append(r); } else { acts.append(button("blockEdit-" + p.id, "Change", () => write(p.id), "Change \"" + p.name + "\""), up, down, button("blockOut-" + p.id, "Leave out", () => { change(Object.assign({}, work, { order: work.order.filter(x => x !== p.id) })); })); b.append(el("h2", "", p.name), acts, ...(p.what === "text" && p.by === "rule" ? [ruleMark(p)] : []), shown(p)); b.addEventListener("dblclick", e => { if (!e.target.closest("a, button, .num.old")) write(p.id); }); } box.push(b);
    });
    const add = el("div", "tools"), rules = el("select", "", null, { id: "letWrite", "aria-label": "Let a rule write" }); add.id = "reportAdd"; rules.append(el("option", "", "Let it write...")); Object.entries(W.WRITERS).forEach(([id, r]) => { const q = el("option", "", r.name + ": " + r.says); q.value = id; rules.append(q); }); rules.addEventListener("change", () => { if (!rules.selectedIndex) return; put({ what: "text", name: W.WRITERS[rules.value].name, by: "rule", rule: rules.value, text: "" }, { to: GOAL }); }); add.append(...ADDS.filter(a => a[0] !== "show").map(([id, name, says, fn]) => button("page-" + id, "+ " + name, () => { fn(); if (id === "text") { writing = picked; paintReport(); focusText(); } }, says)), button("reportPasteStudioBtn", "Paste from Studio", pasteFromStudio, "Paste copied Art Studio artwork or Shapes item"), rules); box.push(add);
    const out = work.parts.filter(p => p.what !== "show" && !work.order.includes(p.id)); if (out.length) { const d = el("div", ""); d.id = "outside"; d.append("Left out: ", ...out.map(p => button("putIn-" + p.id, p.name, () => change(Object.assign({}, work, { order: work.order.concat(p.id) })), "Put it into the report"))); box.push(d); } const h = W.hands(work); if (h.rule) box.push(el("p", "", h.you + " words are yours, " + h.rule + " were written by rules. A yellow edge marks those until you have read them.", { id: "hands" })); paper.replaceChildren(...box); $("report").scrollTop = scroll;
  }
  const write = id => { writing = id; picked = id; paintReport(); const t = $("blockText") || $("blockName"); if (t) t.focus({ preventScroll: true }); };
  function ruleMark(p) { const m = el("p", "mark", "Written by a rule. "); m.append(button("blockRead-" + p.id, "I have read it", () => { change(W.set(work, p.id, { by: "you" })); say("It counts as yours now, and stays as it is."); }, "It stays as it is from now on and counts as yours")); return m; }

  // === The sheet ===================================================================================================================
  let most = 100, odd = [], auditing = 0, sheetFilter = "", sortState = { col: -1, dir: "asc" }; const sheets = () => work.parts.filter(p => p.what === "sheet");
  const setTable = (p, t, how, draw) => change(W.set(work, p.id, { table: t }), how, draw), copy = t => JSON.parse(JSON.stringify(t));
  const FMT_LABELS = { "": "Plain", currency: "$", percent: "%" };
  function activeSheetPart() { const all = sheets(); return all.find(x => x.id === sheetId) || all[0] || null; }
  function cellRefText(r, i) { return T.colLetter(i) + (r + 1); }
  function updateFormulaBar(p, t, w) {
    const refEl = $("cellRef"), inEl = $("formulaInput"); if (!refEl || !inEl) return;
    if (!cellAt || !t.columns[cellAt[1]] || !t.rows[cellAt[0]]) { refEl.textContent = "\u2014"; inEl.value = ""; inEl.placeholder = "Select a cell"; inEl.disabled = true; return; }
    const [r, i] = cellAt, c = t.columns[i];
    refEl.textContent = cellRefText(r, i);
    inEl.disabled = false;
    if (c.formula) { inEl.value = "= " + c.formula; inEl.placeholder = "= formula for column"; }
    else { const v = t.rows[r][c.id]; inEl.value = v === undefined || v === null ? "" : String(v); inEl.placeholder = "Value for " + cellRefText(r, i); }
  }
  function copyTsv(p, t, w) {
    const tsv = T.toTsv(t, w);
    try { if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(tsv).catch(() => {}); } catch (e) {}
    say("Copied sheet \"" + p.name + "\" as TSV.");
  }
  function rowMatchesFilter(t, w, r, q) {
    if (!q) return true;
    const ql = q.toLowerCase();
    return t.columns.some((c, i) => String(w.values[r][i] === null || w.values[r][i] === undefined ? "" : w.values[r][i]).toLowerCase().includes(ql) || String(t.rows[r][c.id] === undefined ? "" : t.rows[r][c.id]).toLowerCase().includes(ql));
  }
  function paintSheet() {
    const all = sheets(), box = $("sheet"), p = all.find(x => x.id === sheetId) || all[0]; if (!p) { sheetId = ""; box.replaceChildren(el("p", "", "This work has no sheet yet."), button("firstSheet", "Make one", () => { put({ what: "sheet", name: "Sheet", table: T.blank() }, { to: GOAL }); }, "", "primary")); return; } sheetId = p.id;
    const t = p.table, w = W.sheetOf(p), scroll = [($("gridBox") || {}).scrollLeft || 0, ($("gridBox") || {}).scrollTop || 0, box.scrollTop], tools = el("div", "tools"); tools.id = "sheetTools"; odd = T.odd(t, w); if (all.length > 1) { const s = el("select", "", null, { id: "whichSheet", "aria-label": "Which sheet" }); all.forEach(x => { const q = el("option", "", x.name); q.value = x.id; s.append(q); }); s.value = p.id; s.addEventListener("change", () => { sheetId = s.value; cellAt = null; paintSheet(); }); tools.append(s); }
    const name = el("input", "", null, { id: "sheetName", maxlength: 100, "aria-label": "Name of the sheet" }); name.value = p.name; name.addEventListener("change", () => change(W.set(work, p.id, { name: name.value }))); tools.append(name, button("rowNew", "+ Row", () => { const n = copy(t); if (n.rows.length >= T.MOST.rows) return say("A sheet holds " + T.MOST.rows + " rows."); n.rows.push({}); cellAt = [n.rows.length - 1, Math.max(0, n.columns.findIndex(c => !c.formula))]; most = Math.max(most, n.rows.length); setTable(p, n); focusCell(); }), button("colNew", "+ Column", () => { const n = copy(t); if (n.columns.length >= T.MOST.columns) return say("A sheet holds " + T.MOST.columns + " columns."); const id = T.freshId(t); n.columns.push({ id, name: "Column " + (n.columns.length + 1), unit: "", formula: "", places: null, total: "" }); setTable(p, n); requestAnimationFrame(() => { const e = $("head-" + id); if (e) { e.focus(); e.select(); } }); }), button("sheetFile", "Open a table", () => ask(".csv,.tsv,.txt", tried(async f => { const r = T.fromText(await f.text()); if (!r.ok) throw new Error(r.message); put({ what: "sheet", name: bare(f.name), table: r.table }, { to: GOAL }); sheetId = picked; paintSheet(); })), "A CSV file. You can also paste cells from another program"), button("sheetMore", "+ Sheet", () => { put({ what: "sheet", name: "Sheet", table: T.blank() }, { to: GOAL }); sheetId = picked; cellAt = null; paintSheet(); }));
    const fbar = el("div", "", null, { id: "sheetFormulaBar", role: "region", "aria-label": "Sheet formula bar" });
    const refBadge = el("span", "", "\u2014", { id: "cellRef", title: "Active cell address" });
    const fIn = el("input", "", null, { id: "formulaInput", maxlength: 500, placeholder: "Select a cell", spellcheck: "false", "aria-label": "Formula or value of active cell" });
    const commitFormula = () => {
      if (!cellAt || !t.columns[cellAt[1]] || !t.rows[cellAt[0]]) return;
      const [r, i] = cellAt, c = t.columns[i], raw = fIn.value;
      if (c.formula || raw.trim().startsWith("=")) {
        const next = copy(t); next.columns[i].formula = raw.trim().replace(/^=\s*/, "");
        if (next.columns[i].formula) next.rows.forEach(rw => { delete rw[c.id]; });
        setTable(p, next); focusCell();
      } else {
        const x = T.cellOf(raw), next = copy(t);
        if (x === undefined) delete next.rows[r][c.id]; else next.rows[r][c.id] = x;
        setTable(p, next); focusCell();
      }
    };
    fIn.addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); commitFormula(); } else if (e.key === "Escape") { updateFormulaBar(p, t, w); fIn.blur(); } });
    const needRow = fn => () => { if (!cellAt || !t.rows[cellAt[0]]) return say("Select a cell first."); fn(cellAt[0], cellAt[1]); };
    const filterIn = el("input", "", null, { id: "sheetFilter", type: "search", placeholder: "Filter rows\u2026", "aria-label": "Filter sheet rows" });
    filterIn.value = sheetFilter;
    filterIn.addEventListener("input", () => { sheetFilter = filterIn.value; const gb = $("gridBox"); if (gb) { const sl = gb.scrollLeft, st = gb.scrollTop; gb.replaceChildren(grid(p, t, w)); gb.scrollLeft = sl; gb.scrollTop = st; } });
    fbar.append(
      refBadge, fIn,
      button("rowAboveBtn", "+ Row above", needRow(r => { const n = T.insertRow(t, r); cellAt = [r, cellAt[1]]; most = Math.max(most, n.rows.length); setTable(p, n); focusCell(); }), "Insert a blank row above the selected row"),
      button("rowDupBtn", "Dup row", needRow(r => { const n = T.duplicateRow(t, r); cellAt = [Math.min(n.rows.length - 1, r + 1), cellAt[1]]; most = Math.max(most, n.rows.length); setTable(p, n); focusCell(); }), "Duplicate the selected row"),
      button("rowUpBtn", "\u2191 Row", needRow(r => { if (r <= 0) return; const n = T.moveRow(t, r, -1); cellAt = [r - 1, cellAt[1]]; setTable(p, n); focusCell(); }), "Move selected row up"),
      button("rowDownBtn", "\u2193 Row", needRow(r => { if (r >= t.rows.length - 1) return; const n = T.moveRow(t, r, 1); cellAt = [r + 1, cellAt[1]]; setTable(p, n); focusCell(); }), "Move selected row down"),
      button("fillDownBtn", "Fill down", needRow((r, i) => { if (t.columns[i].formula) return say("Formula columns already fill down automatically."); setTable(p, T.fillDown(t, i, r)); say("Filled down from " + cellRefText(r, i) + "."); }), "Copy active cell value into rows below"),
      button("copyTsvBtn", "Copy TSV", () => copyTsv(p, t, w), "Copy sheet as tab-separated values"),
      filterIn
    );
    const cols = el("div", "cols"), left = el("div"), right = el("div"), gridBox = el("div"); gridBox.id = "gridBox"; gridBox.append(grid(p, t, w)); left.append(gridBox); if (t.rows.length > most && !sheetFilter) left.append(button("moreRows", "Show more rows (" + (t.rows.length - most) + ")", () => { most += 200; paintSheet(); })); const c = T.chart(t, w, 720); if (c) { const b = el("div", "box"); b.id = "chartBox"; b.style.marginTop = "12px"; b.append(dom(c)); left.append(b); tips(b); } right.append(...sideOfSheet(p, t, w)); cols.append(left, right); box.replaceChildren(tools, fbar, cols); gridBox.scrollLeft = scroll[0]; gridBox.scrollTop = scroll[1]; box.scrollTop = scroll[2]; updateFormulaBar(p, t, w); again(p, t, w);
  }
  function grid(p, t, w) {
    const g = el("table", "", null, { "aria-label": p.name }), head = el("tr"), ownAt = new Set(w.own.map(([r, i]) => r + ":" + i)), badAt = new Map(w.problems.map(x => [x.row + ":" + x.column, x.message])), oddAt = new Set(odd.map(x => x.row + ":" + x.column)); g.id = "grid"; head.append(el("th", "no", "", { scope: "col" }));
    t.columns.forEach((c, i) => {
      const th = el("th", badAt.has("-1:" + i) ? "bad" : "", null, { scope: "col" }), colTop = el("div", "colTop"), letter = el("span", "", T.colLetter(i)), sortBtn = button("sort-" + c.id, sortState.col === i ? (sortState.dir === "asc" ? "\u2191" : "\u2193") : "\u2195", () => { const dir = sortState.col === i && sortState.dir === "asc" ? "desc" : "asc"; sortState = { col: i, dir }; setTable(p, T.sortRows(t, w, i, dir)); say("Sorted by " + c.name + " (" + dir + ")."); }, "Sort rows by " + c.name), n = el("input", "", null, { id: "head-" + c.id, maxlength: 80, "aria-label": "Heading of column " + (i + 1) }), f = el("input", "f", null, { id: "formula-" + c.id, maxlength: 500, placeholder: "typed, or = price * count", spellcheck: "false", "aria-label": "Formula of " + c.name, title: badAt.get("-1:" + i) || "Its name in a formula is " + w.keys[i] }), row = el("div", "row"); n.value = c.name + (c.unit ? " (" + c.unit + ")" : ""); f.value = c.formula ? "= " + c.formula : "";
      colTop.append(letter, sortBtn);
      n.addEventListener("change", () => { const m = /^(.*?)\s*\(([^()]{1,20})\)\s*$/.exec(n.value), next = T.rename(t, c.id, (m ? m[1] : n.value).trim() || "Column " + (i + 1)); next.columns[i].unit = m ? m[2] : ""; setTable(p, next); }); f.addEventListener("change", () => { const v = f.value.trim().replace(/^=\s*/, ""), next = copy(t), had = c.formula; next.columns[i].formula = v; if (v && !had) { const typed = t.rows.filter(r => r[c.id] !== undefined).length; next.rows.forEach(r => { delete r[c.id]; }); if (typed) { const was = work; setTable(p, next); return say(typed + (typed === 1 ? " typed value made" : " typed values made") + " room for the formula.", "Bring them back", () => change(was)); } } setTable(p, next); }); f.addEventListener("keydown", e => { if (e.key === "Enter") f.blur(); });
      const fmtBtn = button("fmt-" + c.id, FMT_LABELS[c.format || ""] || "Plain", () => { const order = T.FORMATS, next = copy(t), cur = c.format || ""; next.columns[i].format = order[(order.indexOf(cur) + 1) % order.length]; setTable(p, next); }, c.name + ": cycle format (Plain / $ / %)");
      row.style.gap = "0"; row.append(button("left-" + c.id, "\u2190", () => shift(i, -1), c.name + ": one place to the left"), button("right-" + c.id, "\u2192", () => shift(i, 1), c.name + ": one place to the right"), places(p, t, i), fmtBtn, button("colOut-" + c.id, "\u00d7", () => { const was = work, next = copy(t); next.columns.splice(i, 1); next.rows.forEach(r => { delete r[c.id]; }); cellAt = null; setTable(p, next); say("\"" + c.name + "\" is out.", "Bring it back", () => change(was)); }, "Take out column " + c.name)); th.append(colTop, n, f, row); head.append(th);
    }); const shift = (i, by) => { const j = i + by; if (j < 0 || j >= t.columns.length) return; const next = copy(t); next.columns.splice(j, 0, next.columns.splice(i, 1)[0]); setTable(p, next); }; const th = el("thead"), body = el("tbody"); th.append(head); g.append(th, body);
    const visible = []; t.rows.forEach((row, r) => { if (rowMatchesFilter(t, w, r, sheetFilter)) visible.push([row, r]); });
    (sheetFilter ? visible : visible.slice(0, most)).forEach(([row, r]) => { const tr = el("tr"), no = el("td", "no"); no.append(button("row-" + r, String(r + 1), () => { const was = work, next = copy(t); next.rows.splice(r, 1); cellAt = null; setTable(p, next); say("Row " + (r + 1) + " is out.", "Bring it back", () => change(was)); }, "Take out row " + (r + 1))); no.firstChild.style.cssText = "min-height:0;padding:0 4px;border:0;background:none;color:inherit;font-size:12.5px;"; tr.append(no); t.columns.forEach((c, i) => { const td = el("td", oddAt.has(r + ":" + i) ? "odd" : ""); td.dataset.row = String(r); td.dataset.col = String(i); td.append(cell(p, t, w, r, i, ownAt.has(r + ":" + i), badAt.get(r + ":" + i))); tr.append(td); }); body.append(tr); });
    const foot = el("tr"), tf = el("tfoot"); foot.append(el("td", "no", "")); t.columns.forEach((c, i) => { const td = el("td"), s = el("select", "", null, { id: "total-" + c.id, "aria-label": "Total of " + c.name }); s.append(el("option", "", "\u2013")); s.firstChild.value = ""; Object.entries(T.TOTALS).forEach(([k, v]) => { const q = el("option", "", v); q.value = k; s.append(q); }); s.value = c.total; s.addEventListener("change", () => { const next = copy(t); next.columns[i].total = s.value; setTable(p, next); }); const v = c.total && w.totals[i] ? w.totals[i][c.total] : null; if (w.totals[i] && w.totals[i].count) td.append(s, " ", v === null ? "" : T.show(v, c.total === "count" ? null : c)); foot.append(td); }); tf.append(foot); g.append(tf); g.addEventListener("paste", e => paste(e, p, t)); return g;
  }
  function places(p, t, i) { const c = t.columns[i], b = button("places-" + c.id, c.places === null ? "0.0?" : "0" + (c.places ? "." + "0".repeat(Math.min(4, c.places)) : ""), () => { const next = copy(t), order = [null, 0, 1, 2, 3, 4]; next.columns[i].places = order[(order.indexOf(c.places) + 1) % order.length]; setTable(p, next); }, c.name + ": " + (c.places === null ? "all places" : c.places + " places") + " shown. Press for more or fewer"); return b; }
  function cell(p, t, w, r, i, own, bad) {
    const c = t.columns[i], v = w.values[r][i], at_ = r + "," + i; if (c.formula) { const b = button("", bad ? "!" : v === null ? "" : typeof v === "number" ? T.show(v, c) : T.short(v), () => { cellAt = [r, i]; paintSheet(); focusCell(); }, "", "cell" + (own ? " own" : "") + (bad ? " bad" : "")); b.dataset.cell = at_; b.title = bad || "How did it come about?"; b.setAttribute("aria-label", c.name + ", row " + (r + 1) + ": " + (bad || (v === null ? "empty" : b.textContent)) + (own ? ", a number of its own" : "")); b.addEventListener("focus", () => { cellAt = [r, i]; updateFormulaBar(p, t, w); }); b.addEventListener("keydown", e => walk(e, t, r, i)); return b; }
    const e = el("input", typeof v === "number" ? "n" : "", null, { "data-cell": at_, "aria-label": c.name + ", row " + (r + 1) }); e.value = v === null ? "" : typeof v === "number" ? T.short(v) : v; if (c.align) e.style.textAlign = c.align; e.addEventListener("focus", () => { cellAt = [r, i]; updateFormulaBar(p, t, w); }); e.addEventListener("change", () => { const x = T.cellOf(e.value), next = copy(t); if (x === undefined) delete next.rows[r][c.id]; else next.rows[r][c.id] = x; setTable(p, next); focusCell(); }); e.addEventListener("keydown", x => walk(x, t, r, i)); return e;
  }
  const focusCell = () => { if (!cellAt) return; const e = document.querySelector('[data-cell="' + cellAt.join() + '"]'); if (e && document.activeElement !== e) e.focus({ preventScroll: false }); };
  function walk(e, t, r, i) {
    if (e.key === "Tab") {
      e.preventDefault();
      const total = t.rows.length * t.columns.length, idx = r * t.columns.length + i + (e.shiftKey ? -1 : 1);
      if (idx < 0 || idx >= total) return;
      cellAt = [Math.floor(idx / t.columns.length), idx % t.columns.length];
      e.target.blur(); return focusCell();
    }
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      const inp = e.target.tagName === "INPUT";
      const atEdge = !inp || (e.key === "ArrowLeft" ? e.target.selectionStart === 0 && e.target.selectionEnd === 0 : e.target.selectionStart === e.target.value.length && e.target.selectionEnd === e.target.value.length);
      if (!atEdge) return;
      const ni = i + (e.key === "ArrowRight" ? 1 : -1);
      if (ni < 0 || ni >= t.columns.length) return;
      e.preventDefault(); cellAt = [r, ni]; e.target.blur(); return focusCell();
    }
    const go = { Enter: e.shiftKey ? -1 : 1, ArrowDown: 1, ArrowUp: -1 }[e.key]; if (!go || e.target.tagName === "BUTTON" && e.key === "Enter") return; e.preventDefault(); if (e.key === "Enter" && r + go === t.rows.length) { cellAt = [r, i]; e.target.blur(); const p = W.part(work, sheetId), n = copy(p.table); n.rows.push({}); cellAt = [r + 1, i]; most = Math.max(most, n.rows.length); setTable(p, n); return focusCell(); } if (r + go < 0 || r + go >= t.rows.length) return; cellAt = [r + go, i]; const to = cellAt; e.target.blur(); cellAt = to; focusCell();
  }
  // Cells that were copied in another program: they fall in place from the cell where you are, and more rows are made when they are needed.
  function paste(e, p, t) { const text = e.clipboardData && e.clipboardData.getData("text/plain") || "", m = e.target.dataset && e.target.dataset.cell; if (!m || !/[\t\n]/.test(text.replace(/\n$/, ""))) return; e.preventDefault(); const g = T.cells(text), [r0, i0] = m.split(",").map(Number), next = copy(t); let lost = 0; g.forEach((row, r) => row.forEach((v, k) => { const c = next.columns[i0 + k], at_ = r0 + r; if (!c || c.formula || at_ >= T.MOST.rows) { if (v !== undefined) lost++; return; } while (next.rows.length <= at_) next.rows.push({}); if (v === undefined) delete next.rows[at_][c.id]; else next.rows[at_][c.id] = v; })); most = Math.max(most, r0 + g.length); setTable(p, next); say(g.length + (g.length === 1 ? " row" : " rows") + " put in." + (lost ? " " + lost + " cells had no column for them, or their column has a formula." : "")); }
  function sideOfSheet(p, t, w) {
    const out = [], box = (id, title, ...kids) => { const b = el("div", "box"); b.id = id; b.append(el("h3", "", title), ...kids); out.push(b); return b; }, line = (text, cls) => el("p", cls || "", text);
    const col = w.problems.filter(x => x.row < 0), cells_ = w.problems.filter(x => x.row >= 0); if (col.length || cells_.length) box("sheetWrong", "What does not work", ...col.map(x => line(t.columns[x.column].name + ": " + x.message)), ...cells_.slice(0, 4).map(x => line(t.columns[x.column].name + ", row " + (x.row + 1) + ": " + x.message)), ...(cells_.length > 4 ? [line((cells_.length - 4) + " more like these.", "soft")] : []));
    if (cellAt && t.columns[cellAt[1]] && t.rows[cellAt[0]] && t.columns[cellAt[1]].formula) {
      const [r, i] = cellAt, y = T.why(t, w, r, i), c = t.columns[i]; if (y) { const b = box("sheetWhy", c.name + ", row " + (r + 1)); if (y.own) { const i2 = el("input", "", null, { id: "ownWhy", maxlength: 300, placeholder: "Why is it different here?", "aria-label": "Why this row has a number of its own" }); i2.value = y.why; i2.addEventListener("change", () => { const n = copy(t); n.rows[r][c.id].why = i2.value; setTable(p, n); }); b.append(line("This row has a number of its own: " + T.show(y.value, c) + "."), i2, button("ownOut", "Use the formula again", () => { const n = copy(t); delete n.rows[r][c.id]; setTable(p, n); focusCell(); })); b.lastChild.style.marginTop = "7px"; }
      else { const code = s => { const q = el("p"); q.append(el("code", "", s)); return q; }; b.append(code(c.name + " = " + y.text), code("= " + y.filled), ...(y.value === null ? [line("A cell it needs is empty, so this one stays empty.", "soft")] : [code("= " + T.short(y.value))]), button("ownIn", "Give this row a number of its own", () => { const n = copy(t); n.rows[r][c.id] = { own: typeof y.value === "number" ? y.value : 0, why: "" }; setTable(p, n); const e = $("ownValue") || $("ownWhy"); if (e) e.focus(); })); } if (y.own) { const v = el("input", "", null, { id: "ownValue", inputmode: "decimal", "aria-label": "The number of this row" }); v.value = T.short(y.value); v.style.margin = "6px 0"; v.addEventListener("change", () => { const x = T.cellOf(v.value), n = copy(t); if (typeof x !== "number") return say("This is no number."); n.rows[r][c.id].own = x; setTable(p, n); }); b.insertBefore(v, b.children[2]); } }
    }
    if (odd.length) box("sheetOdd", "Does this fit in?", ...odd.slice(0, 5).map((x, k) => { const d = el("div", k ? "ask" : ""), c = t.columns[x.column]; d.append(line(c.name + ", row " + (x.row + 1) + ": " + x.message), button("sure" + k, "Yes, it is right", () => { const n = copy(t); n.sure.push(c.id + ":" + x.value); setTable(p, n); }), " ", button("seeOdd" + k, "Show it", () => { cellAt = [x.row, x.column]; most = Math.max(most, x.row + 1); paintSheet(); focusCell(); })); return d; }));
    const a = audits[p.id], au = box("sheetAudit", "Second way", line(a && a.table === t ? (a.wrong.length ? "! " : "\u2713 ") + a.says : "Working...")); au.dataset.state = a && a.table === t ? a.wrong.length ? "wrong" : "same" : "works"; if (a && a.table === t) a.wrong.slice(0, 3).forEach(x => au.append(line(t.columns[x.column].name + (x.row >= 0 ? ", row " + (x.row + 1) : ", total") + ": " + x.text)));
    const chart = t.chart, setChart = c => { const n = copy(t); Object.assign(n.chart, c); setTable(p, n); }, kinds = el("select", "", null, { id: "chartKind", "aria-label": "Chart" }); Object.entries(T.CHARTS).forEach(([k, v]) => { const q = el("option", "", v); q.value = k; kinds.append(q); }); kinds.value = chart.kind; kinds.addEventListener("change", () => setChart({ kind: kinds.value })); const cb = box("sheetChart", "Chart", kinds); if (chart.kind !== "none") { const pickOf = T.pick(t, w), x = el("select", "", null, { id: "chartX", "aria-label": "Along" }); t.columns.forEach(c => { const q = el("option", "", c.name); q.value = c.id; x.append(q); }); x.value = pickOf.x; x.addEventListener("change", () => setChart({ x: x.value })); const lx = el("label", "row", "Along "); lx.style.marginTop = "8px"; lx.append(x); cb.append(lx, ...pickOf.nums.filter(id => id !== pickOf.x || chart.kind === "bars").map(id => { const l = el("label", "row"), k = el("input", "", null, { type: "checkbox", id: "chartY-" + id }); k.checked = pickOf.y.includes(id); k.addEventListener("change", () => { const y = k.checked ? pickOf.y.concat(id) : pickOf.y.filter(v => v !== id); if (y.length > T.MOST.series) { k.checked = false; return say("A chart shows at most " + T.MOST.series + " columns, so that they can be told apart."); } setChart({ y }); }); l.style.margin = "4px 0"; l.append(k, t.columns.find(c => c.id === id).name); return l; })); }
    const others = w.keys.filter((k, i) => w.totals[i] && w.totals[i].count); box("sheetNames", "Names for a formula", line("Same row: " + (w.keys.join(", ") || "none yet")), line("Whole column: sum_, mean_, min_, max_ or count_ before a name" + (others.length ? ", such as sum_" + others[others.length - 1] : "") + ".", "soft"), line("The row above: before_, such as before_" + (others[others.length - 1] || "cost") + ". Also row and rows.", "soft"));
    const sp = W.analyze(work, ctx()).patterns.sheets.find(x => x.partId === p.id);
    if (sp && (sp.correlations.length || sp.columns.some(c => c.count >= 3))) {
      const det = el("details", "box"); det.id = "sheetPatterns"; det.append(el("summary", "", "Patterns in this sheet"));
      sp.correlations.slice(0, 6).forEach(c => det.append(line(c.a + " & " + c.b + " " + c.direction + " (r = " + c.r + ", n = " + c.pairs + ").")));
      sp.columns.filter(c => c.count >= 3).forEach(c => det.append(line(c.columnName + ": min " + T.show(c.min) + ", median " + T.show(c.median) + ", max " + T.show(c.max) + " (" + Math.round(c.fillRate * 100) + "% filled" + (c.outliers ? ", " + c.outliers + " odd" : "") + ").", "soft")));
      out.push(det);
    }
    return out;
  }
  // The second way works beside the page, in small pieces, and only for the sheet as it stands.
  function again(p, t, w) { if (audits[p.id] && audits[p.id].table === t) return; const no = ++auditing, it = T.audit(t, w, PLAYCED_AUDIT.sum), go = () => { if (no !== auditing) return; const until = performance.now() + 12; let s; do s = it.next(); while (!s.done && performance.now() < until); if (!s.done) return void setTimeout(go, 0); audits[p.id] = Object.assign({ table: t }, s.value); head(); const b = $("sheetAudit"); if (b && work.as === "sheet" && sheetId === p.id) { const n = sideOfSheet(p, t, w).find(x => x.id === "sheetAudit"); if (n) b.replaceWith(n); } }; setTimeout(go, 30); }
  // What a mark of a chart says when the pointer is on it. The table beside it says the same for everybody else.
  function tips(box) { const hide = () => { const e = $("tip"); if (e) e.remove(); }; box.addEventListener("pointermove", e => { const m = e.target.closest("[data-tip]"); if (!m) return hide(); let d = $("tip"); if (!d) { d = el("div", ""); d.id = "tip"; document.body.append(d); } d.textContent = m.dataset.tip; const w = d.offsetWidth; d.style.left = Math.max(6, Math.min(innerWidth - w - 6, e.clientX + 14)) + "px"; d.style.top = Math.max(6, e.clientY - d.offsetHeight - 12) + "px"; }); box.addEventListener("pointerleave", hide); }

  // === The presentation ============================================================================================================
  const setStep = (i, c, how, draw) => change(Object.assign({}, work, { steps: work.steps.map((s, k) => k === i ? Object.assign({}, s, c) : s) }), how, draw);
  function paintShow() {
    const list = $("stepList"), form = $("stepForm"), s = work.steps[stepAt]; list.replaceChildren(...work.steps.map((x, i) => { const li = el("li"), b = button("step" + i, "", () => { stepAt = i; paintShow(); $("step" + i).focus(); }, "", "step"); if (i === stepAt) b.setAttribute("aria-current", "step"); b.append(el("span", "", (i + 1) + ". " + (x.title || "Without a title")), el("small", "", x.at.length ? x.at.map(id => W.nameOf(work, id)).join(", ") : "The whole web")); li.append(b); return li; }));
    const row = el("div", "row"), way = el("div"); row.append(button("present", "Present", () => present(stepAt), "On the whole screen. Arrow keys go on and back, Esc ends it", "primary"), button("stepNew", "+ Step", () => { const l = work.steps.slice(); l.splice(stepAt + 1, 0, { at: [], title: "", says: "" }); stepAt = Math.min(l.length - 1, work.steps.length ? stepAt + 1 : 0); change(Object.assign({}, work, { steps: l })); $("stepTitle").focus(); }), button("stepRule", work.steps.length ? "Propose steps anew" : "Propose steps", () => { const was = work; stepAt = 0; change(Object.assign({}, work, { steps: W.propose(work) })); say("Proposed from the web: the whole, then each branch.", "Back to how it was", () => change(was)); }, "The whole first, then each branch of the web")); [["slides", "One slide after another"], ["web", "A walk through the web"]].forEach(([v, n]) => { const l = el("label", "pick"), r = el("input", "", null, { type: "radio", name: "way", id: "way-" + v }); r.checked = work.way === v; r.addEventListener("change", () => change(Object.assign({}, work, { way: v }))); l.append(r, n); way.append(l); });
    const box = [row, el("h3", "", "How it goes"), way]; if (s) {
      const title = el("input", "", null, { id: "stepTitle", maxlength: 200, "aria-label": "Title of this step" }), notes = el("textarea", "", null, { id: "stepNotes", maxlength: 4000, "aria-label": "Notes for whoever speaks", placeholder: "Only you see this, with the key N" }), parts = el("div"); title.value = s.title; title.addEventListener("input", () => { setStep(stepAt, { title: title.value }, "title" + stepAt, false); preview(); }); title.addEventListener("change", () => paintShow()); notes.value = s.says; notes.addEventListener("input", () => setStep(stepAt, { says: notes.value }, "notes" + stepAt, false));
      work.parts.filter(p => p.what !== "show").forEach(p => { const l = el("label", "pick"), c = el("input", "", null, { type: "checkbox", id: "stepPart-" + p.id }); c.checked = s.at.includes(p.id); c.addEventListener("change", () => { setStep(stepAt, { at: c.checked ? s.at.concat(p.id) : s.at.filter(x => x !== p.id) }); const e = $("stepPart-" + p.id); if (e) e.focus(); }); l.append(c, p.name); parts.append(l); });
      const acts = el("div", "row"), shift = by => () => { const l = work.steps.slice(), j = stepAt + by; if (j < 0 || j >= l.length) return; l.splice(j, 0, l.splice(stepAt, 1)[0]); stepAt = j; change(Object.assign({}, work, { steps: l })); }, up = button("stepUp", "\u2191", shift(-1), "Earlier"), down = button("stepDown", "\u2193", shift(1), "Later"); up.disabled = !stepAt; down.disabled = stepAt === work.steps.length - 1; acts.append(up, down, button("stepOut", "Take this step out", () => { const was = work, i = stepAt; change(Object.assign({}, work, { steps: work.steps.filter((_, k) => k !== i) })); say("The step is out.", "Bring it back", () => { stepAt = i; change(was); }); })); box.push(el("h3", "", "Step " + (stepAt + 1)), title, el("h3", "", "What it shows (nothing chosen: the whole web)"), parts, el("h3", "", "Notes"), notes, acts); acts.style.marginTop = "10px";
    } else box.push(el("p", "soft", "No steps yet. Let PlayCED propose some from the web, or begin with one of your own.")); form.replaceChildren(...box); preview();
  }
  const preview = () => { const s = work.steps[stepAt]; $("preview").replaceChildren(...(s ? [scene(s)] : [])); aim($("preview"), s); };
  // What one step looks like: a slide, or the web with the chosen bubbles near and their contents beside them.
  function scene(s) {
    const inside = ids => ids.map(id => W.part(work, id)).filter(p => p && p.what !== "show"), wrap = tree => { const d = el("div", "shown"); d.append(...tree.map(dom)); return d; }; if (work.way === "slides") { const d = el("div", "slide"), t = W.slide(work, s); d.append(...t.map(x => { const e = dom(x); e.querySelectorAll && e.querySelectorAll(".on > div").forEach(q => q.classList.add("shown")); return e; })); return d; }
    const d = el("div", "walk"), far = el("div", "far"), svg = document.createElementNS(NS, "svg"), now = W.arrange(work); d._at = now; svg.setAttribute("style", "position:absolute;left:0;top:0;width:1px;height:1px;overflow:visible;fill:none;stroke:" + C("edge") + ";stroke-width:2"); work.strings.forEach(x => svg.append(path("", scaled(W.string(now, x.a, x.b).d)))); far.append(svg); [GOAL].concat(work.parts.map(p => p.id)).forEach(id => { const b = bubble(id), [x, y] = px(now[id]), w = W.wide(id) * U, e = el("div", b.className); e.append(...b.childNodes); e.dataset.id = id; e.style.cssText = "left:" + x + "px;top:" + y + "px;width:" + w + "px;height:" + w + "px;"; far.append(e); }); d.append(far);
    const ps = inside(s.at); if (ps.length) { const paper = el("div", "paper"); paper.append(el("h2", "", s.title || ps[0].name), ...ps.flatMap(p => (ps.length > 1 ? [el("h3", "", p.name)] : []).concat(wrap(W.content(work, p.what === "sheet" && p.shows === "both" && p.table.chart.kind !== "none" ? Object.assign({}, p, { shows: "chart" }) : p, { rows: 10 }))))); d.append(paper); } else if (s.title) d.append(el("div", "under", s.title)); return d;
  }
  // Moves the walk to the bubbles of a step. It only pushes and brings nearer, it never turns: turning pictures make people ill.
  function aim(box, s, from) { const walk = box.querySelector(".walk"); if (!walk || !s) return; const far = walk.querySelector(".far"), all = !s.at.length, free = walk.clientWidth * (all ? 1 : 0.54), H = walk.clientHeight * (all && s.title ? 0.8 : 1), b = W.boxOf(walk._at, s.at), k = Math.min(free / ((b.w + (all ? 0.4 : 0.7)) * U), H / ((b.h + (all ? 0.3 : 0.7)) * U), all ? 2.4 : 1.8 * Math.max(0.5, walk.clientHeight / 800)), to = "translate(" + (free / 2 - (b.x + b.w / 2) * U * k).toFixed(1) + "px," + (H / 2 - (b.y + b.h / 2) * U * k).toFixed(1) + "px) scale(" + k.toFixed(4) + ")"; if (from && !still()) { far.style.transition = "none"; far.style.transform = from; void far.offsetWidth; far.style.transition = ""; } far.style.transform = to; near(far, k); walk._now = to; walk.querySelectorAll(".bubble").forEach(e => e.classList.toggle("dim", !all && !s.at.includes(e.dataset.id))); }
  function present(i, after) {      // after: what to do when it ends, else the steps are shown again
    if (!work.steps.length) { change(Object.assign({}, work, { steps: W.propose(work) })); i = 0; } const st = el("div", "", null, { id: "stage", role: "dialog", "aria-modal": "true", "aria-label": work.name, tabindex: "-1" }), view_ = el("div"), bar = el("div", "bar"), no = el("span"), focus = document.activeElement; let n = Math.min(i, work.steps.length - 1), notes = false, was = ""; no.id = "stageNo"; no.setAttribute("role", "status"); view_.style.cssText = "position:absolute;inset:0;";
    const go = by => { const j = Math.max(0, Math.min(work.steps.length - 1, n + by)); if (j === n && by) return; const w = view_.querySelector(".walk"); was = w ? w._now : ""; n = j; draw(); }, end = () => { window.removeEventListener("keydown", key, true); window.removeEventListener("resize", fit); st.remove(); if (document.fullscreenElement) document.exitFullscreen().catch(() => {}); if (after) return after(); stepAt = n; if (work.as === "show") paintShow(); if (focus && focus.isConnected) focus.focus(); else if ($("present")) $("present").focus(); }, fit = () => aim(view_, work.steps[n]);
    function draw() { const s = work.steps[n]; view_.replaceChildren(scene(s)); aim(view_, s, was); no.textContent = (n + 1) + " of " + work.steps.length; const old = $("notes"); if (old) old.remove(); if (notes) { const e = el("div", "", s.says || "No notes for this step."); e.id = "notes"; st.append(e); } } const key = e => { const by = { ArrowRight: 1, ArrowDown: 1, PageDown: 1, " ": 1, Enter: 1, ArrowLeft: -1, ArrowUp: -1, PageUp: -1, Backspace: -1, Home: -999, End: 999 }[e.key]; if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); return end(); } if (e.key.toLowerCase() === "n") { notes = !notes; return draw(); } if (e.key === "Tab" || (e.key === "Enter" || e.key === " ") && e.target.closest && e.target.closest(".bar button, a")) return; if (by) { e.preventDefault(); e.stopPropagation(); go(by); } };
    bar.append(button("stageBack", "\u2190", () => go(-1), "Back"), no, button("stageOn", "\u2192", () => go(1), "On"), button("stageNotes", "Notes", () => { notes = !notes; draw(); }, "The key N does it too"), button("stageEnd", "End", end, "Esc")); st.append(view_, bar); view_.addEventListener("click", e => { if (!e.target.closest("a")) go(e.clientX < innerWidth * 0.25 ? -1 : 1); }); document.body.append(st); window.addEventListener("keydown", key, true); window.addEventListener("resize", fit); draw(); st.focus(); if (document.documentElement.requestFullscreen) st.requestFullscreen().catch(() => {});
  }

  // === The first page ==============================================================================================================
  const card = (id, ic, name, says, fn, tag_) => { const b = button(id, "", fn, "", "card"), t = el("span"); if (tag_) t.append(el("i", "", tag_)); t.append(el("b", "", name), el("small", "", says)); b.append(icon(ic), t); return b; }; let kind = null;
  const exampleWork = x => { const from = x.of ? GIVEN.examples.find(y => y.id === x.of) : x, w = Object.assign({ kind: "playced.work", schemaVersion: 1 }, from.work, x.as ? { as: x.as } : {}); let r = W.read(w); r = Object.assign({}, r, { since: Date.now() }); r.parts.filter(p => p.what === "shape" && p.thing && !p.made).forEach(p => { const t = PLAYCED_THINGS.read(K, p.thing), q = t && PLAYCED_THINGS.picture(K, t); if (q) r = W.set(r, p.id, { made: drawn(q, { extent: q.outline.extent, fill: 0.44, showOutline: !q.alone, unitStrokePx: 3 }, 480, 480) }); }); return r; };
  $("kinds").append(...GIVEN.kinds.map(k => card("kind-" + k.id, k.id, k.name, k.says, () => { kind = k; document.querySelectorAll("#kinds .card").forEach(b => b.setAttribute("aria-pressed", String(b.id === "kind-" + k.id))); $("askWords").textContent = k.asks; $("ask").hidden = false; $("askGoal").focus(); })));
  $("ask").addEventListener("submit", e => { e.preventDefault(); const goal = $("askGoal").value.trim(), w = W.read(Object.assign({ kind: "playced.work", schemaVersion: 1, name: goal.replace(/[?!.]+$/, "").slice(0, 60) || kind.name, goal }, kind.work)); $("askGoal").value = ""; begin({ work: w, picked: kind.id === "web" ? GOAL : "" }); });
  $("examples").append(...GIVEN.examples.map(x => card("example-" + x.id, { Web: "web", Report: "report", Sheet: "sheet", Presentation: "show" }[x.tag], x.name, x.says, () => begin({ work: exampleWork(x) }), x.tag)));
  function openText(text, at_) { const w = W.read(text); if (!w) { say("This is no work of PlayCED, or a newer one made it."); return false; } return begin({ work: w, file: at_ || "" }); }
  $("openWork").addEventListener("click", () => $("workFile").click()); $("workFile").addEventListener("change", tried(async () => { const f = $("workFile").files[0]; $("workFile").value = ""; if (f) openText(await f.text()); }));
  const beginPage = tried(async () => {
    const held = work ? { work, file, kept } : await store("readonly", s => s.get("now")), w = held && held.work && W.read(held.work); $("onBox").hidden = !w; if (w) $("goOn").replaceChildren(card("goOnGo", w.as, w.name, (held.file ? "Kept in Saved" : "Not kept yet") + ", " + w.parts.length + (w.parts.length === 1 ? " part" : " parts"), () => { if (work) { $("start").hidden = true; $("work").hidden = false; paint(); } else show(w, { file: held.file, kept: held.kept }); }));
    let l = []; try { l = (await S.list()).files.filter(f => f.name.startsWith(SHELF + "/") && /\.json$/.test(f.name)).sort((a, b) => b.at - a.at); } catch (e) { /* the folder does not answer: the rest works */ } $("mineBox").hidden = !l.length; $("mine").replaceChildren(...l.slice(0, 24).map((f, i) => card("work" + i, "web", bare(f.name), new Date(f.at).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }), tried(async () => openText(await S.text(f.name), f.name)))));
  });

  PLAYCED_MENU.add({ id: "bubble", where: ".bubble[data-id]", items: ({ at: b }) => { const id = b.dataset.id; if (b.tagName !== "BUTTON") return []; const p = W.part(work, id); return [{ label: "Change it", run: () => { choose(id); const t = $("sideGoal") || $("sideName"); if (t) t.focus(); } }, ...ADDS.slice(0, 5).map(([, n, s, fn]) => ({ label: "Tie on: " + n, note: s, run: () => { picked = id; fn(); } })), p && "-", p && { label: "Take it out", run: () => remove(id) }]; } }); PLAYCED_MENU.add({ id: "part", where: ".block[data-part]", items: ({ at: b }) => Array.from(b.querySelectorAll(".acts button")).map(x => PLAYCED_MENU.press(x, x.textContent.length < 2 ? x.title : x.textContent)) });
  PLAYCED_MENU.add({ id: "fieldMenu", where: "#field", items: ({ target }) => target && target.closest && target.closest(".bubble[data-id]") ? [] : [...ADDS.slice(0, 4).map(([, n, s, fn]) => ({ label: "+ " + n, note: s, run: fn })), "-", { label: "Paste from Studio", run: pasteFromStudio }, { label: "See all", run: () => lookAt() }, "-", ...PLAYCED_MENU.universalEntries({ onPaste: pasteFromStudio, onSaveAs: () => give() })] });
  PLAYCED_MENU.add({ id: "paperMenu", where: "#paper", items: ({ target }) => target && target.closest && target.closest(".block[data-part]") ? [] : [{ label: "Paste from Studio", run: pasteFromStudio }, { label: "Print / PDF", run: print }, "-", ...PLAYCED_MENU.universalEntries({ onPaste: pasteFromStudio, onSaveAs: () => give() })] });
  PLAYCED_MENU.add({ id: "gridCellMenu", where: "#grid td", items: ({ at: td }) => {
    const p = activeSheetPart(); if (!p) return [];
    const t = p.table, w = W.sheetOf(p);
    const r = td.dataset && td.dataset.row !== undefined ? Number(td.dataset.row) : (cellAt ? cellAt[0] : -1);
    const i = td.dataset && td.dataset.col !== undefined ? Number(td.dataset.col) : (cellAt ? cellAt[1] : -1);
    const hasRow = r >= 0 && r < t.rows.length, hasCol = i >= 0 && i < t.columns.length;
    return [
      hasRow && { label: "Insert row above", run: () => { const n = T.insertRow(t, r); cellAt = [r, Math.max(0, i)]; setTable(p, n); focusCell(); } },
      hasRow && { label: "Duplicate row", run: () => { const n = T.duplicateRow(t, r); cellAt = [Math.min(n.rows.length - 1, r + 1), Math.max(0, i)]; setTable(p, n); focusCell(); } },
      hasRow && { label: "Delete row", run: () => { const was = work, n = copy(t); n.rows.splice(r, 1); cellAt = null; setTable(p, n); say("Row " + (r + 1) + " is out.", "Bring it back", () => change(was)); } },
      hasRow && hasCol && !t.columns[i].formula && { label: "Fill down", run: () => { setTable(p, T.fillDown(t, i, r)); say("Filled down from " + cellRefText(r, i) + "."); } },
      hasCol && "-",
      hasCol && { label: "Sort column A\u2192Z / low\u2192high", run: () => { sortState = { col: i, dir: "asc" }; setTable(p, T.sortRows(t, w, i, "asc")); } },
      hasCol && { label: "Sort column Z\u2192A / high\u2192low", run: () => { sortState = { col: i, dir: "desc" }; setTable(p, T.sortRows(t, w, i, "desc")); } },
      "-",
      { label: "Copy TSV", run: () => copyTsv(p, t, w) },
      ...PLAYCED_MENU.universalEntries({ onSaveAs: () => give() }),
    ].filter(Boolean);
  } });
  PLAYCED_LOOK.onChange(() => { if (work && !$("work").hidden) paint(); });
  // What others may ask of this page: open a file, or take one thing in. A run comes as { run: text, name, file }, a part as { part }, a thing as { thing }.
  Object.assign(window.FDIP, { openFile: async f => openText(await f.text(), ""), openProject: async ({ question: q }) => { const x = q && GIVEN.examples.find(e => e.id === q.example); if (!x) return false; await begin({ work: exampleWork(x) }); return true; }, addItem: async x => { if (!work) { const held = await store("readonly", s => s.get("now")), w = held && held.work && W.read(held.work); if (w) show(w, { file: held.file, kept: held.kept }); else show(W.read(Object.assign({ kind: "playced.work", schemaVersion: 1, name: "New work" }, GIVEN.kinds[0].work))); } else { $("start").hidden = true; $("work").hidden = false; } if (x.run) return !!await addRun(x.run, x.name || "Layout", x.file || "", {}); if (x.thing) return !!addThing(x.thing); return !!put(x.part); }, desk: { get work() { return work; }, open: openText, ready: true } });
  beginPage();
})();
// ==== DESK END ====
