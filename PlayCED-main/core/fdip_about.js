// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// The "About" window of every page: license, source and credits. window.FDIP_ABOUT says which program and version this is.
// Uses: PLAYCED_LOOK (window), PLAYCED_REPORT (copying, version). Used by: the link "About" of each page.

// ==== ABOUT BEGIN ====
(function () {
  const cfg = window.FDIP_ABOUT || {}, { make, sheet } = PLAYCED_LOOK, source = String(cfg.source || "").replace(/\/+$/, ""), add = (box, tag, text, css) => { const e = make(tag, text, css); box.append(e); return e; };
  const { copy, versionInfo } = PLAYCED_REPORT, build = () => (document.title.match(/\((V1\.\d+)\)/) || [])[1], link = (box, text, href) => { const a = add(box, "a", text, "color:var(--sky);"); a.href = href; a.target = "_blank"; a.rel = "noopener noreferrer"; return a; };
  function open() {
    const d = sheet("fdipAboutModal", "About " + (cfg.product || "PlayCED - An FDIP Engine"), 580), box = (title) => { const b = add(d, "div", undefined, "background:var(--deep);border:1px solid var(--edge-soft);border-radius:8px;padding:10px;margin-top:10px;display:flex;flex-direction:column;gap:5px;"); add(b, "h3", title, "margin:0;font-size:13px;color:var(--soft);"); return b; };
    add(d, "div", cfg.app + " \u00b7 version " + cfg.version + (build() ? " \u00b7 build " + build() : ""), "color:var(--soft);"); add(d, "div", "A zero-dependency, plugin-based engine for formula-driven layouts and packing (\u03c4 = 2\u03c0).");
    const lic = box("License"); add(lic, "div", "Copyright \u00a9 2026 Zeflrur. Free software under the GNU Affero General Public License, version 3 or (at your option) any later version.");
    add(lic, "div", "This program comes with ABSOLUTELY NO WARRANTY. You may redistribute and modify it under the terms of that license. If you run a modified version for other people over a network, the license requires you to offer them the corresponding source code.", "color:var(--warn-ink);");
    const links = add(lic, "div", undefined, "display:flex;gap:14px;flex-wrap:wrap;"); link(links, "Source code", cfg.source); const tell = add(links, "a", "Report a problem", "color:var(--sky);"); tell.href = "#report"; tell.addEventListener("click", e => { e.preventDefault(); d.close(); PLAYCED_REPORT.open(); }); link(links, "License text", "https://www.gnu.org/licenses/agpl-3.0.html"); const cite = link(links, "Citations", cfg.citations || source + "/blob/main/SOURCES.md"); cite.title = "How to cite PlayCED, which AI systems helped, and the works it builds on";
    cite.addEventListener("click", e => { let home = window.PLAYCED_HOME; try { home = home || window.parent.PLAYCED_HOME; } catch (x) { /* another address: the link opens by itself */ } if (home && cfg.citations === "/citations") { e.preventDefault(); d.close(); home.open("citations"); } });
    const cr = box("Credits"); add(cr, "div", "Author & maintainer: Zeflrur"); add(cr, "div", "Development assistance: Gemini (Google AI), session ref. FDIP-SANDBOX-PIPELINE-TAU; Claude (Anthropic); ChatGPT (OpenAI). Which model worked on which release is on the citation page."); add(cr, "div", "Roadmap and feature brainstorming: Claude (Anthropic)"); add(cr, "div", "The AI systems were used as development tools. They are credited here for transparency and are not authors, owners or licensors of this project.", "color:var(--soft);font-size:12.5px;");
    const row = add(d, "div", undefined, "display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:12px;"), go = add(row, "button", "Copy version info"); go.addEventListener("click", () => copy(go, versionInfo())); add(row, "span", "Versions, browser and plugin list only. Nothing is sent anywhere.", "color:var(--soft);font-size:12.5px;");
    const kept = window.fdipBlocked || []; add(d, "div", "This page may only talk to the program on this computer. " + (kept.length ? "The browser stopped " + kept.length + (kept.length === 1 ? " try" : " tries") + " to reach somewhere else." : "Nothing tried to reach anywhere else."), "color:var(--soft);font-size:12.5px;margin-top:6px;"); return d;
  }
  const doorTo = door => { door.textContent = "v" + cfg.version + " \u00b7 AGPL-3.0+ \u00b7 About"; door.href = "#about"; door.title = "License, source code and credits"; door.onclick = (e) => { e.preventDefault(); open(); }; }, there = document.getElementById("fdipAboutLink"); if (there) doorTo(there);
  window.fdipDoor = doorTo;                               // for a link that is made later
  window.fdipShowAbout = open;
})();
// ==== ABOUT END ====
