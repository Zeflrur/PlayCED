// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// The "About" window of every page: license, source and credits. window.FDIP_ABOUT says which program and version this is.

// ==== ABOUT BEGIN ====
(function () {
  const cfg = window.FDIP_ABOUT || {}, { make, sheet } = PLAYCED_LOOK, source = String(cfg.source || "").replace(/\/+$/, ""), add = (box, tag, text, css) => { const e = make(tag, text, css); box.append(e); return e; };
  const build = () => (document.title.match(/\((V1\.\d+)\)/) || [])[1], link = (box, text, href) => { const a = add(box, "a", text, "color:var(--sky);"); a.href = href; a.target = "_blank"; a.rel = "noopener noreferrer"; return a; };
  function versionInfo() {
    const lines = [cfg.app + " v" + cfg.version + (build() ? " (build " + build() + ")" : ""), "License: AGPL-3.0-or-later", "Source: " + cfg.source, "Browser: " + navigator.userAgent, "Screen: " + screen.width + "x" + screen.height + " @" + (window.devicePixelRatio || 1) + "x"];
    if (typeof loadedPluginNames !== "undefined" && loadedPluginNames.size !== undefined) lines.push("Plugins (" + loadedPluginNames.size + "): " + Array.from(loadedPluginNames).sort().join(", ")); return lines.join("\n");
  }
  // A text to the clipboard. The button says whether it worked.
  function copy(button, text) {
    const was = button.textContent, done = () => { button.textContent = "Copied!"; setTimeout(() => { button.textContent = was; }, 1800); }, fallback = () => { const t = add(button.parentElement, "textarea", undefined, "position:fixed;opacity:0;"); t.value = text; t.select(); try { document.execCommand("copy"); done(); } catch (e) { button.textContent = "Copy not available"; } t.remove(); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, fallback); else fallback();
  }
  // Everything that helps to find a mistake, for the person to read, change and send, or not. Nothing leaves before that.
  function report() {
    const d = sheet("fdipReport", "Report a problem", 640), said = typeof window.fdipSay === "function" ? window.fdipSay() : "", wrong = window.fdipErrors || [], label = add(d, "label", "Read it first. Take out what you do not want to share, and say on top what happened and what you expected.", "display:block;margin-bottom:6px;"), box = add(d, "textarea", undefined, "width:100%;height:260px;font:12.5px/1.5 ui-monospace,monospace;color:var(--ink);background:var(--deep);border:1px solid var(--edge);border-radius:7px;padding:8px;");
    label.htmlFor = box.id = "fdipReportText"; box.value = ["What happened:", "", "What I expected:", "", "---", versionInfo(), "Look: " + PLAYCED_LOOK.look, said, wrong.length ? "Last mistakes of this page:\n- " + wrong.join("\n- ") : "This page noticed no mistake."].filter((t, i) => t || i < 5).join("\n");
    const row = add(d, "div", undefined, "display:flex;gap:8px 14px;align-items:center;flex-wrap:wrap;margin-top:10px;"), go = add(row, "button", "Copy the text"); go.addEventListener("click", () => copy(go, box.value));
    const form = link(row, "Open the form on GitHub", source + "/issues/new?template=problem.yml"); form.id = "fdipReportGo"; form.addEventListener("click", () => { form.href = source + "/issues/new?template=problem.yml&details=" + encodeURIComponent(box.value.slice(0, 5000)); });
    add(d, "div", "Nothing has left this computer yet. The form hands this text to GitHub and needs an account there. Everybody can read it once you press the button on that page.", "color:var(--soft);font-size:12.5px;margin-top:8px;"); return d;
  }
  function open() {
    const d = sheet("fdipAboutModal", "About " + (cfg.product || "PlayCED - An FDIP Engine"), 580), box = (title) => { const b = add(d, "div", undefined, "background:var(--deep);border:1px solid var(--edge-soft);border-radius:8px;padding:10px;margin-top:10px;display:flex;flex-direction:column;gap:5px;"); add(b, "h3", title, "margin:0;font-size:13px;color:var(--soft);"); return b; };
    add(d, "div", cfg.app + " \u00b7 version " + cfg.version + (build() ? " \u00b7 build " + build() : ""), "color:var(--soft);"); add(d, "div", "A zero-dependency, plugin-based engine for formula-driven layouts and packing (\u03c4 = 2\u03c0).");
    const lic = box("License"); add(lic, "div", "Copyright \u00a9 2026 Zeflrur. Free software under the GNU Affero General Public License, version 3 or (at your option) any later version.");
    add(lic, "div", "This program comes with ABSOLUTELY NO WARRANTY. You may redistribute and modify it under the terms of that license. If you run a modified version for other people over a network, the license requires you to offer them the corresponding source code.", "color:var(--warn-ink);");
    const links = add(lic, "div", undefined, "display:flex;gap:14px;flex-wrap:wrap;"); link(links, "Source code", cfg.source); const tell = add(links, "a", "Report a problem", "color:var(--sky);"); tell.href = "#report"; tell.addEventListener("click", e => { e.preventDefault(); d.close(); report(); }); link(links, "License text", "https://www.gnu.org/licenses/agpl-3.0.html"); const cite = link(links, "Citations", cfg.citations || source + "/blob/main/SOURCES.md"); cite.title = "How to cite PlayCED, which AI systems helped, and the works it builds on";
    cite.addEventListener("click", e => { let home = window.PLAYCED_HOME; try { home = home || window.parent.PLAYCED_HOME; } catch (x) { /* another address: the link opens by itself */ } if (home && cfg.citations === "/citations") { e.preventDefault(); d.close(); home.open("citations"); } });
    const cr = box("Credits"); add(cr, "div", "Author & maintainer: Zeflrur"); add(cr, "div", "Development assistance: Gemini (Google AI), session ref. FDIP-SANDBOX-PIPELINE-TAU; Claude (Anthropic); ChatGPT (OpenAI). Which model worked on which release is on the citation page."); add(cr, "div", "Roadmap and feature brainstorming: Claude (Anthropic)"); add(cr, "div", "The AI systems were used as development tools. They are credited here for transparency and are not authors, owners or licensors of this project.", "color:var(--soft);font-size:12.5px;");
    const row = add(d, "div", undefined, "display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:12px;"), go = add(row, "button", "Copy version info"); go.addEventListener("click", () => copy(go, versionInfo())); add(row, "span", "Versions, browser and plugin list only. Nothing is sent anywhere.", "color:var(--soft);font-size:12.5px;");
    const kept = window.fdipBlocked || []; add(d, "div", "This page may only talk to the program on this computer. " + (kept.length ? "The browser stopped " + kept.length + (kept.length === 1 ? " try" : " tries") + " to reach somewhere else." : "Nothing tried to reach anywhere else."), "color:var(--soft);font-size:12.5px;margin-top:6px;"); return d;
  }
  const door = document.getElementById("fdipAboutLink"); if (door) { door.textContent = "v" + cfg.version + " \u00b7 AGPL-3.0+ \u00b7 About"; door.href = "#about"; door.title = "License, source code and credits"; door.onclick = (e) => { e.preventDefault(); open(); }; }
  window.fdipShowAbout = open; window.fdipReport = report;
})();
// ==== ABOUT END ====
