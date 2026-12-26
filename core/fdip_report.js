// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// "Report a problem", on every page of PlayCED: what happened, the steps that lead to it, a picture to mark, and which parts of the
// code work together there. Everything stays on this computer until the person copies it or opens the form. Contract 38.
// Uses: PLAYCED_LOOK (window and colors), FDIP_ABOUT (version), and where they exist FDIP.getSettings and loadedPlugins.
// Used by: core/fdip_about.js and the "System & Settings" menu, through fdipReport().

// ==== REPORT BEGIN ====
const PLAYCED_REPORT = (function () {
  const { make, sheet, color } = PLAYCED_LOOK, cfg = window.FDIP_ABOUT || {}, source = String(cfg.source || "").replace(/\/+$/, ""), MOST_STEPS = 60, LINK = 6500;
  // The report that is being written. It outlives the window, so you can go and try things in between.
  const now = { happened: "", expected: "", steps: [], shots: [], details: null }; let strip = null, recording = false, pointing = false;

  // --- What a thing on the screen is called: its label, the part it stands in, and the nearest name in the code.
  const words = e => e ? String(e.textContent || "").replace(/\s+/g, " ").trim().slice(0, 60) : "", HEADS = "h1, h2, h3, legend, summary";
  function heading(box) { const id = box.getAttribute("aria-labelledby"), by = id && document.getElementById(id); return words(by) || box.getAttribute("aria-label") || words(box.querySelector(HEADS)); }
  function nameOf(e) {
    const control = e.closest("button, a, select, input, textarea, summary, canvas, [role=button], [role=separator]") || e, label = control.labels && control.labels[0] && words([...control.labels[0].childNodes].find(n => n.nodeType === 3 && n.textContent.trim()) || control.labels[0]);
    const own = control.getAttribute("aria-label") || label || (control.matches("select, input, textarea") ? control.title : words(control) || control.title) || (control === e ? heading(e) : "") || control.tagName.toLowerCase();
    let near = ""; for (let b = control.parentElement; b && b !== document.body && !near; b = b.parentElement) if (b.matches("section, dialog, fieldset, details, aside, form, header, .modal, .card, .module, .pane")) { const h = heading(b); if (h && h !== own) near = h; }
    const named = control.closest("[id]"); return { name: own.slice(0, 60), near, id: named && named !== document.documentElement ? named.id : "", control };
  }
  const place = n => "\u201c" + n.name + "\u201d" + (n.near ? " in " + n.near : "");

  // --- Recording: one step for each click, choice and drag, and what it changed. Typed text is noted as it stands when you leave the box.
  const question = () => { try { return window.FDIP && typeof window.FDIP.getSettings === "function" ? JSON.parse(JSON.stringify(window.FDIP.getSettings())) : null; } catch (e) { return null; } }; let before = null, errorsSeen = 0;
  function step(text, n, note) {
    const s = { text, id: n ? n.id : "", note: note || "", changed: "", wrong: "" }, last = now.steps[now.steps.length - 1];
    if (last && last.text.split(" to ")[0] === text.split(" to ")[0] && / to /.test(text) && last.id === s.id && !last.note) now.steps.pop();      // a slider that moves on is one step
    now.steps.push(s); if (now.steps.length > MOST_STEPS) now.steps.shift(); tellStrip();
    setTimeout(() => { const after = question(); if (before && after) { const keys = Object.keys(after).filter(k => JSON.stringify(after[k]) !== JSON.stringify(before[k])); if (keys.length) s.changed = keys.slice(0, 6).map(k => { const v = JSON.stringify(after[k]); return k + " = " + (v === undefined ? "nothing" : v.length > 60 ? v.slice(0, 57) + "..." : v); }).join(", "); } before = after; const wrong = (window.fdipErrors || []).slice(errorsSeen); errorsSeen = (window.fdipErrors || []).length; if (wrong.length) s.wrong = wrong.join("; "); tellStrip(); }, 350);
  }
  const ours = e => !e || !e.closest || !!e.closest("#fdipReport, #fdipReportStrip");
  function heardClick(e) { if (ours(e.target)) return; const c = e.target.closest("button, a, summary, canvas, [role=button], label"); if (!c || c.matches("label") && c.control || c.control) return; const n = nameOf(c); step((c.matches("canvas") ? "Clicked on the picture " : "Pressed ") + place(n), n); }
  function heardChange(e) {
    const c = e.target; if (ours(c) || !c.matches("input, select, textarea") || c.type === "password" || c.type === "file") return; const n = nameOf(c);
    step(c.type === "checkbox" ? "Switched " + place(n) + (c.checked ? " on" : " off") : c.type === "radio" ? "Chose " + place(n) : "Set " + place(n) + " to " + (c.matches("select") ? words(c.selectedOptions[0]) : c.value.slice(0, 80)), n);
  }
  let from = null; function heardDown(e) { from = ours(e.target) || !e.target.matches("canvas") ? null : [e.clientX, e.clientY, e.target]; }
  function heardUp(e) { if (!from) return; const [x, y, c] = from, far = Math.hypot(e.clientX - x, e.clientY - y); from = null; if (far > 8) { const b = c.getBoundingClientRect(), n = nameOf(c), at = (u, v) => Math.round((u - b.left) / b.width * 100) + "%, " + Math.round((v - b.top) / b.height * 100) + "%"; step("Dragged on the picture " + place(n) + " from " + at(x, y) + " to " + at(e.clientX, e.clientY), n); } }
  const EARS = [["click", heardClick], ["change", heardChange], ["pointerdown", heardDown], ["pointerup", heardUp]];
  function record(on) { if (on === recording) return; recording = on; before = question(); errorsSeen = (window.fdipErrors || []).length; EARS.forEach(([t, f]) => document[on ? "addEventListener" : "removeEventListener"](t, f, true)); showStrip(on); }

  // --- Pointing: the next click picks a part instead of pressing it.
  const frame = make("div", undefined, "position:fixed;pointer-events:none;z-index:2147483000;border:3px solid var(--mark);border-radius:6px;box-shadow:0 0 0 9999px #00000044;"), tag = make("div", undefined, "position:absolute;left:-3px;top:100%;margin-top:4px;padding:3px 8px;border-radius:6px;background:var(--card);color:var(--ink);border:1px solid var(--mark);font:12.5px/1.4 system-ui,sans-serif;white-space:nowrap;max-width:70vw;overflow:hidden;text-overflow:ellipsis;"); frame.append(tag);
  const topmost = () => [...document.querySelectorAll("dialog[open]")].pop() || document.body, target = e => ours(e.target) || e.target === document.documentElement ? null : e.target.closest("button, a, select, input, textarea, summary, canvas, label") || e.target;
  function hover(e) { const t = target(e); if (!t) { frame.remove(); return; } const b = t.getBoundingClientRect(), n = nameOf(t); if (frame.parentElement !== topmost()) topmost().append(frame); Object.assign(frame.style, { left: b.left - 3 + "px", top: b.top - 3 + "px", width: b.width + 6 + "px", height: b.height + 6 + "px" }); tag.textContent = n.name + (n.near ? " \u00b7 " + n.near : "") + (n.id ? " \u00b7 #" + n.id : ""); tag.style.top = b.bottom > innerHeight - 40 ? "auto" : "100%"; tag.style.bottom = b.bottom > innerHeight - 40 ? "100%" : "auto"; }
  function swallow(e) { if (ours(e.target)) return; e.preventDefault(); e.stopImmediatePropagation(); if (e.type !== "click") return; const t = target(e); point(false); if (t) { const n = nameOf(t); now.steps.push({ text: "This part: " + place(n), id: n.id, note: "", changed: "", wrong: "" }); } if (!recording) open(); else tellStrip(); }
  function stopPointing(e) { if (e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); point(false); if (!recording) open(); } }
  function point(on) { if (on === pointing) return; pointing = on; const act = on ? "addEventListener" : "removeEventListener"; document[act]("pointermove", hover, true); ["pointerdown", "pointerup", "mousedown", "mouseup", "click", "contextmenu"].forEach(t => window[act](t, swallow, true)); window[act]("keydown", stopPointing, true); document.documentElement.style.cursor = on ? "crosshair" : ""; if (!on) frame.remove(); showStrip(on || recording); }

  // The strip that stays while the window is away.
  function showStrip(on) {
    if (strip) { strip.remove(); strip = null; } if (!on) return;
    strip = make("div", undefined, "position:fixed;z-index:2147483001;left:50%;bottom:14px;transform:translateX(-50%);display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:center;max-width:94vw;padding:8px 12px;border-radius:12px;border:2px solid var(--mark);background:var(--card);color:var(--ink);font:14px/1.4 system-ui,sans-serif;"); strip.id = "fdipReportStrip"; strip.setAttribute("role", "status");
    const says = make("span"), go = (text, fn, id) => { const b = make("button", text, "padding:5px 12px;"); b.id = id; b.addEventListener("click", fn); strip.append(b); }; says.id = "fdipReportSays"; strip.append(says);
    if (pointing) go("Stop pointing", () => { point(false); if (!recording) open(); }, "fdipPointStop"); else { go("Point at a part", () => point(true), "fdipPoint"); go("Take a picture", async () => { await shoot(); tellStrip(); }, "fdipShoot"); go("Done", () => { record(false); open(); }, "fdipRecordStop"); }
    topmost().append(strip); tellStrip();
  }
  function tellStrip() { if (!strip) return; if (strip.parentElement !== topmost()) topmost().append(strip); const last = now.steps[now.steps.length - 1]; document.getElementById("fdipReportSays").textContent = pointing ? "Click on the part it is about. Nothing is pressed." : "Noting your steps: " + now.steps.length + (last ? ". Last: " + last.text.slice(0, 70) : ". Do what leads to the problem."); }

  // --- The picture: this page draws itself, so no other window can get into it. Canvases and boxes are copied as they look now.
  async function draw() {
    const live = document.body, copy = live.cloneNode(true), W = innerWidth, H = innerHeight, NS = "http://www.w3.org/2000/svg";
    const a = live.querySelectorAll("*"), b = copy.querySelectorAll("*"); a.forEach((e, i) => {
      const c = b[i]; if (e.matches("canvas")) { const p = make("img"); try { p.src = e.toDataURL(); } catch (x) { /* a picture from elsewhere stays empty */ } p.setAttribute("style", (e.getAttribute("style") || "") + ";width:" + e.clientWidth + "px;height:" + e.clientHeight + "px;"); if (e.className) p.className = e.className; p.id = e.id; p._stands = c; c._by = p; }
      else if (e.matches("textarea")) c.textContent = e.value; else if (e.matches("select")) [...c.options].forEach((o, k) => o.toggleAttribute("selected", k === e.selectedIndex)); else if (e.matches("input")) { if (/^(checkbox|radio)$/.test(e.type)) c.toggleAttribute("checked", e.checked); else if (e.type !== "file") c.setAttribute("value", e.type === "password" ? "" : e.value); }
      if (e.scrollTop > 0 && c.firstElementChild) c.firstElementChild.style.marginTop = -e.scrollTop + "px"; if (e.matches("dialog[open]")) c.setAttribute("style", (e.getAttribute("style") || "") + ";position:fixed;inset:0;margin:auto;height:fit-content;");
    });
    copy.querySelectorAll("*").forEach(c => { if (c._by) c.replaceWith(c._by); }); copy.querySelectorAll("script, #fdipReport, #fdipReportStrip, link").forEach(e => e.remove()); copy.querySelectorAll("iframe").forEach(f => { const d = make("div", "(another tool)", "display:grid;place-items:center;height:100%;"); f.replaceWith(d); });
    const page = document.implementation.createHTMLDocument("").documentElement; page.replaceChildren(); const styles = make("style", [...document.querySelectorAll("head style, body > style")].map(s => s.textContent).join("\n")), svg = document.createElementNS(NS, "svg"), hole = document.createElementNS(NS, "foreignObject");
    for (const at of document.documentElement.attributes) { page.setAttribute(at.name, at.value); svg.setAttribute(at.name, at.value); } page.style.cssText += ";display:block;width:" + W + "px;height:" + H + "px;overflow:hidden;"; page.append(styles, copy); const flat = make("style", styles.textContent); svg.append(flat, hole); hole.append(page);
    svg.setAttribute("xmlns", NS); [["width", W], ["height", H]].forEach(([k, v]) => { svg.setAttribute(k, v); hole.setAttribute(k, v); }); copy.style.height = H + "px"; const img = new Image(); img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(new XMLSerializer().serializeToString(svg)); await img.decode();
    const out = make("canvas"), k = Math.min(2, window.devicePixelRatio || 1); out.width = W * k; out.height = H * k; const c = out.getContext("2d"); c.fillStyle = color("bg"); c.fillRect(0, 0, out.width, out.height); c.drawImage(img, 0, 0, out.width, out.height); out.toDataURL("image/png").length; return out;
  }
  async function shoot() { let pic = null; try { pic = await draw(); } catch (e) { console.error("Picture:", e); } if (pic) now.shots.push({ pic, marks: [], after: now.steps.length }); return !!pic; }

  // --- Marking. A mark is { tool, line: [[x, y]...], no }, in shares of the picture, so it stays where it belongs at every size.
  const TOOLS = [["pen", "Highlighter"], ["box", "Frame"], ["no", "Step number"], ["cover", "Cover"]];
  function paint(canvas, shot, open) {
    const c = canvas.getContext("2d"), W = canvas.width = shot.pic.width, H = canvas.height = shot.pic.height, u = W / 900; c.drawImage(shot.pic, 0, 0);
    shot.marks.concat(open || []).forEach(m => {
      const p = m.line.map(([x, y]) => [x * W, y * H]), a = p[0], z = p[p.length - 1]; c.save(); c.lineCap = c.lineJoin = "round";
      if (m.tool === "pen") { c.globalAlpha = 0.42; c.strokeStyle = "#ffe600"; c.lineWidth = 18 * u; c.beginPath(); p.forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y)); if (p.length === 1) c.lineTo(a[0] + 0.1, a[1]); c.stroke(); }
      else if (m.tool === "box") { c.strokeStyle = "#ff3b30"; c.lineWidth = 4 * u; c.strokeRect(a[0], a[1], z[0] - a[0], z[1] - a[1]); } else if (m.tool === "cover") { c.fillStyle = "#000000"; c.fillRect(a[0], a[1], z[0] - a[0], z[1] - a[1]); }
      else { c.fillStyle = "#ff3b30"; c.beginPath(); c.arc(a[0], a[1], 13 * u, 0, 7); c.fill(); c.fillStyle = "#ffffff"; c.font = "bold " + 15 * u + "px system-ui, sans-serif"; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText(m.no, a[0], a[1] + u); } c.restore();
    });
  }

  // --- Which code works together at a part. It is read from the code that runs in this page, plugins too, so it is never out of date and
  // nothing is hidden. It says what may be involved, not what is wrong.
  function blank(src) {                      // the same text with every string, comment and pattern emptied, so brackets and names can be trusted
    const out = src.split(""), hide = (a, b) => { for (let k = a; k < b && k < out.length; k++) if (out[k] !== "\n") out[k] = " "; }, nest = []; let i = 0, prev = "";
    const text = () => { while (i < src.length) { if (src[i] === "\\") { hide(i, i + 2); i += 2; } else if (src[i] === "`") { i++; return; } else if (src[i] === "$" && src[i + 1] === "{") { nest.push(0); i += 2; return; } else { hide(i, i + 1); i++; } } };
    while (i < src.length) {
      const c = src[i], d = src[i + 1]; if (c === "/" && d === "/") { const e = src.indexOf("\n", i), z = e < 0 ? src.length : e; hide(i, z); i = z; continue; } if (c === "/" && d === "*") { const e = src.indexOf("*/", i + 2), z = e < 0 ? src.length : e + 2; hide(i, z); i = z; continue; }
      if (c === "\"" || c === "'") { let k = i + 1; while (k < src.length && src[k] !== c && src[k] !== "\n") k += src[k] === "\\" ? 2 : 1; hide(i + 1, k); i = k + 1; prev = c; continue; } if (c === "`") { i++; text(); prev = "`"; continue; }
      if (c === "/" && (/[(,=:[!&|?{};+*%~^<>\n-]/.test(prev) || !prev || /\b(return|typeof|case|in|of)\s*$/.test(src.slice(Math.max(0, i - 9), i)))) { let k = i + 1, set = false; while (k < src.length && src[k] !== "\n" && (src[k] !== "/" || set)) { if (src[k] === "\\") k++; else if (src[k] === "[") set = true; else if (src[k] === "]") set = false; k++; } hide(i + 1, k); i = k + 1; prev = "/"; continue; }
      if (nest.length) { if (c === "{") nest[nest.length - 1]++; else if (c === "}") { if (nest[nest.length - 1] === 0) { nest.pop(); i++; text(); prev = "`"; continue; } nest[nest.length - 1]--; } } if (!/\s/.test(c)) prev = c; i++;
    } return out.join("");
  }
  // The pieces of code of this page: [{ file, text }]. The server writes "// file: NAME" before each shared file and the file ends with its END line.
  function pieces() {
    const out = [], home = cfg.file || "this page"; [...document.scripts].forEach(s => { if (s.src || /json/.test(s.type)) return; let rest = s.textContent; for (;;) { const m = /^\/\/ file: (\S+)$/m.exec(rest); if (!m) break; const e = /^\/\/ ==== [A-Z][\w .]* END ====$/m.exec(rest.slice(m.index)), z = e ? m.index + e.index + e[0].length : rest.length; if (m.index) out.push({ file: home, text: rest.slice(0, m.index) }); out.push({ file: m[1], text: rest.slice(m.index, z) }); rest = rest.slice(z); } if (rest.trim()) out.push({ file: home, text: rest }); });
    if (typeof loadedPlugins !== "undefined" && loadedPlugins.forEach) loadedPlugins.forEach((p, name) => out.push({ file: "plugins/" + name + ".js", text: String(p.code || "") })); return out;
  }
  let map = null; const BUILT_IN = [String.prototype, Array.prototype, Map.prototype, Set.prototype, Element.prototype];
  function readCode() {
    if (map) return map; const all = []; pieces().forEach(({ file, text }) => {
      const code = blank(text), re = /\bfunction\*?\s+(\w+)\s*\(|(?:\b(?:const|let|var)\s+|,\s*)(\w+)\s*=\s*(?:async\s*)?(?:\([^()]*\)|\w+)\s*=>/g; let m;
      while ((m = re.exec(code))) { let k = m.index + m[0].length, depth = m[1] ? 1 : 0, body = !m[1]; for (; k < code.length; k++) { const c = code[k]; if ("([{".includes(c)) { depth++; if (!depth) continue; } else if (")]}".includes(c)) { depth--; if (depth < 0) break; if (depth === 0) { if (m[1] && c === "}") { k++; break; } if (!m[1] && c === "}" && /^\s*\{/.test(code.slice(m.index + m[0].length))) { k++; break; } } } else if (body && depth === 0 && (c === ";" || c === ",")) break; } all.push({ name: m[1] || m[2], file, text, code, from: m.index, to: k }); }
      all.push({ name: "", file, text, code, from: 0, to: text.length });
    });
    return (map = { all });
  }
  // { used: [{ name, file }] what reads or changes it, leads: what those call in other files }. A call counts as one into another file only
  // when it goes through that file's own name (PLAYCED_BOARD.x, K.x, FDIP.x or a short name given to one of them), so "find" is no guess.
  function paths(id) {
    const { all } = readCode(), safe = id.replace(/[^\w-]/g, ""), used = [], leads = [], add = (list, name, file) => { if (!list.some(x => x.name === name && x.file === file)) list.push({ name, file }); }; if (!safe) return { used, leads };
    const re = new RegExp("[\"'`]" + safe + "[\"'`]|#" + safe + "(?![\\w-])", "g"), at = (whole, k) => all.filter(f => f.text === whole.text && f.name && f.from <= k && f.to > k).sort((a, b) => a.to - a.from - (b.to - b.from))[0], hits = [];
    all.filter(f => !f.name).forEach(whole => { let m; re.lastIndex = 0; while ((m = re.exec(whole.text))) {
      const f = at(whole, m.index); if (f) { hits.push(f); continue; }
      const table = tableAt(whole.code, m.index);      // a list of names at the top of a file: whoever uses the list uses this
      if (table) { const use = new RegExp("\\b" + table + "\\b", "g"); let u; while ((u = use.exec(whole.code))) { const g = at(whole, u.index); if (g) hits.push(g); } } else hits.push(whole);
    } });
    const seen = new Set(hits); seen.forEach(f => add(used, f.name, f.file));
    seen.forEach(f => { if (!f.name) return; const short = new Map([["K", "core/fdip_kernel.js"], ["kernel", "core/fdip_kernel.js"], ["FDIP", "fdip_host.py"], ["api", "fdip_host.py"], ["LIMITS", "core/fdip_limits.js"]]); for (const m of f.code.matchAll(/\b(\w+)\s*=\s*PLAYCED_([A-Z]+)\b/g)) short.set(m[1], "core/fdip_" + m[2].toLowerCase() + ".js");
      for (const m of f.code.slice(f.from, f.to).matchAll(/\b(\w+)\s*\.\s*(\w+)\s*\(/g)) { const own = /^PLAYCED_([A-Z]+)$/.exec(m[1]), file = own ? "core/fdip_" + own[1].toLowerCase() + ".js" : short.get(m[1]); if (file && file !== f.file && (own || !BUILT_IN.some(x => m[2] in x))) add(leads, m[2], file); } }); return { used: used.slice(0, 12), leads: leads.slice(0, 14) };
  }
  // The name of the list or table that place k of the code stands in, when it is not in a function.
  function tableAt(code, k) { let depth = 0; for (let i = k; i >= 0; i--) { const c = code[i]; if (")]}".includes(c)) depth++; else if ("([{".includes(c)) { if (depth) depth--; else { const m = /(?:\b(?:const|let|var)\s+|,\s*)(\w+)\s*=\s*$/.exec(code.slice(Math.max(0, i - 80), i)); if (m) return m[1]; } } else if (c === ";" && !depth) return null; } return null; }
  const listed = list => { const by = new Map(); list.forEach(f => by.set(f.file, (by.get(f.file) || []).concat(f.name ? f.name + "()" : "when the page starts"))); return [...by].map(([file, names]) => file + " " + names.join(", ")).join("; "); };
  const partsOf = () => [...new Set(now.steps.map(s => s.id).filter(Boolean))].slice(0, 12);

  // --- The text that goes out, put together from what the person wrote. Plain text that GitHub also reads as a list.
  const build = () => (document.title.match(/\((V1\.\d+)\)/) || [])[1];
  function versionInfo() {
    const lines = [cfg.app + " v" + cfg.version + (build() ? " (build " + build() + ")" : ""), "License: AGPL-3.0-or-later", "Source: " + cfg.source, "Browser: " + navigator.userAgent, "Screen: " + screen.width + "x" + screen.height + " @" + (window.devicePixelRatio || 1) + "x"];
    if (typeof loadedPluginNames !== "undefined" && loadedPluginNames.size !== undefined) lines.push("Plugins (" + loadedPluginNames.size + "): " + Array.from(loadedPluginNames).sort().join(", ")); return lines.join("\n");
  }
  const facts = () => { const said = typeof window.fdipSay === "function" ? window.fdipSay() : "", wrong = window.fdipErrors || []; return [versionInfo(), "Look: " + PLAYCED_LOOK.look, said, wrong.length ? "Last mistakes of this page:\n- " + wrong.join("\n- ") : "This page noticed no mistake."].filter(Boolean).join("\n"); };
  function compose() {
    const out = ["What happened:", now.happened.trim(), "", "What I expected:", now.expected.trim(), ""];
    if (now.steps.length) { out.push("Steps:"); now.steps.forEach((s, i) => { out.push((i + 1) + ". " + s.text + (s.changed ? ". Changed: " + s.changed : "")); if (s.note.trim()) out.push("   Then: " + s.note.trim()); if (s.wrong) out.push("   Mistake: " + s.wrong); }); out.push(""); }
    if (now.shots.length) out.push("Pictures: " + now.shots.length + ", added below.", ""); const ids = partsOf(); if (ids.length) { out.push("Code that works together there (read from the running page, it may or may not be the cause):"); ids.forEach(id => { const p = paths(id); out.push("- #" + id + ": " + (listed(p.used) || "nothing names it") + (p.leads.length ? " -> " + listed(p.leads) : "")); }); out.push(""); }
    return out.concat("---", now.details === null ? facts() : now.details).join("\n");
  }
  function forLink(text) { let cut = text; while (encodeURIComponent(cut).length > LINK) cut = cut.slice(0, Math.floor(cut.length * 0.9)); return cut === text ? text : cut + "\n(cut here; \"Copy the text\" in PlayCED has all of it)"; }
  // Everything as one file, for a person or a program that looks into it.
  function asFile() { return JSON.stringify({ kind: "fdip.report", schemaVersion: 1, app: cfg.app, version: cfg.version, happened: now.happened, expected: now.expected, steps: now.steps, parts: partsOf().map(id => Object.assign({ id }, paths(id))), settings: question(), mistakes: window.fdipErrors || [], details: now.details === null ? facts() : now.details, pictures: now.shots.map(s => { const c = make("canvas"); paint(c, s); return c.toDataURL("image/png"); }) }, null, 1); }
  function copy(button, text) {             // the button says whether it worked
    const was = button.textContent, done = () => { button.textContent = "Copied!"; setTimeout(() => { button.textContent = was; }, 1800); }, fallback = () => { const t = make("textarea", undefined, "position:fixed;opacity:0;"); button.parentElement.append(t); t.value = text; t.select(); try { document.execCommand("copy"); done(); } catch (e) { button.textContent = "Copy not available"; } t.remove(); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, fallback); else fallback();
  }
  const save = (blob, name) => { const a = make("a"); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); };

  // --- The window.
  function open() {
    record(false); point(false); map = null; const d = sheet("fdipReport", "Report a problem", 880), FIELD = "width:100%;font:14px/1.5 system-ui,sans-serif;color:var(--ink);background:var(--deep);border:1px solid var(--edge);border-radius:7px;padding:7px 9px;", H = "margin:16px 0 6px;font-size:14.5px;", add = (box, tag, text, css) => { const e = make(tag, text, css); box.append(e); return e; };
    const button = (box, text, fn, id) => { const b = add(box, "button", text, "padding:6px 12px;"); if (id) b.id = id; b.addEventListener("click", () => fn(b)); return b; }, row = box => add(box, "div", undefined, "display:flex;flex-wrap:wrap;gap:8px;align-items:center;");
    add(d, "p", "Nothing leaves this computer while you write. Take out whatever you do not want to share.", "margin:0 0 8px;color:var(--soft);font-size:13px;"); const two = add(d, "div", undefined, "display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:10px;");
    [["happened", "What happened?"], ["expected", "What did you expect?"]].forEach(([k, t]) => { const l = add(two, "label", t, "display:grid;gap:4px;font-weight:600;"), x = add(l, "textarea", undefined, FIELD + "height:76px;font-weight:400;"); x.id = "fdipReport-" + k; x.value = now[k]; x.addEventListener("input", () => { now[k] = x.value; refresh(); }); });

    add(d, "h3", "The steps that lead to it", H); const bar = row(d); button(bar, "Note what I do", () => { d.close(); record(true); }, "fdipRecord").className = "primary"; button(bar, "Point at a part", () => { d.close(); point(true); }, "fdipPointAt"); button(bar, "Add a line", () => { now.steps.push({ text: "", id: "", note: "", changed: "", wrong: "" }); steps(); const all = d.querySelectorAll("#fdipSteps input"); all[all.length - 2].focus(); });
    const list = add(d, "ol", undefined, "margin:10px 0 0;padding-left:24px;display:grid;gap:8px;"); list.id = "fdipSteps";
    function steps() {
      list.replaceChildren(...now.steps.map((s, i) => { const li = make("li"), line = add(li, "div", undefined, "display:flex;gap:6px;"), what = add(line, "input", undefined, FIELD + "flex:2;min-width:0;"), then = add(line, "input", undefined, FIELD + "flex:1;min-width:0;"), x = add(line, "button", "\u00d7", "padding:2px 10px;");
        what.type = then.type = "text"; what.value = s.text; then.value = s.note; what.placeholder = "What I did"; then.placeholder = "and then this happened"; what.setAttribute("aria-label", "Step " + (i + 1)); then.setAttribute("aria-label", "What happened after step " + (i + 1)); x.setAttribute("aria-label", "Take step " + (i + 1) + " out"); what.addEventListener("input", () => { s.text = what.value; refresh(); }); then.addEventListener("input", () => { s.note = then.value; refresh(); }); x.addEventListener("click", () => { now.steps.splice(i, 1); steps(); });
        if (s.changed) add(li, "div", "Changed: " + s.changed, "color:var(--soft);font-size:12.5px;overflow-wrap:anywhere;"); if (s.wrong) add(li, "div", "Mistake: " + s.wrong, "color:var(--wrong-ink);font-size:12.5px;overflow-wrap:anywhere;"); return li; })); refresh();
    }

    add(d, "h3", "A picture, to mark", H); const pics = add(d, "div"); pics.id = "fdipPictures"; let tool = "pen";
    function pictures() {
      const bar = make("div", undefined, "display:flex;flex-wrap:wrap;gap:8px;align-items:center;"); pics.replaceChildren(bar); const says = make("span", "", "color:var(--soft);font-size:13px;");
      button(bar, now.shots.length ? "Take another" : "Take a picture of this page", async b => { d.close(); b.disabled = true; await new Promise(r => setTimeout(r, 60)); const ok = await shoot(); open(); if (!ok) document.querySelector("#fdipPictures span").textContent = "This browser could not take it. Use the picture function of your computer."; document.getElementById("fdipPictures").scrollIntoView({ block: "center" }); }, "fdipTake");
      if (now.shots.length) TOOLS.forEach(([id, name]) => { const b = button(bar, name, () => { tool = id; bar.querySelectorAll("[data-tool]").forEach(q => q.setAttribute("aria-pressed", String(q.dataset.tool === tool))); bar.querySelectorAll("[data-tool]").forEach(q => { q.style.outline = q.dataset.tool === tool ? "2px solid var(--sky)" : ""; }); }); b.dataset.tool = id; b.setAttribute("aria-pressed", String(id === tool)); b.style.outline = id === tool ? "2px solid var(--sky)" : ""; }); bar.append(says);
      now.shots.forEach((s, i) => {
        const c = make("canvas", undefined, "display:block;width:100%;height:auto;margin-top:10px;border:1px solid var(--edge);border-radius:8px;cursor:crosshair;touch-action:none;"); c.className = "fdipShot"; c.setAttribute("role", "img"); c.setAttribute("aria-label", "Picture " + (i + 1) + " of this page, to mark"); let mark = null; const at = e => { const b = c.getBoundingClientRect(); return [(e.clientX - b.left) / b.width, (e.clientY - b.top) / b.height]; };
        c.addEventListener("pointerdown", e => { c.setPointerCapture(e.pointerId); mark = { tool, line: [at(e)] }; if (tool === "no") mark.no = 1 + Math.max(0, ...now.shots.flatMap(q => q.marks.map(m => m.no || 0))); paint(c, s, mark); }); c.addEventListener("pointermove", e => { if (!mark || mark.tool === "no") return; if (mark.tool === "pen") mark.line.push(at(e)); else mark.line[1] = at(e); paint(c, s, mark); }); c.addEventListener("pointerup", () => { if (mark && (mark.line.length > 1 || mark.tool === "no" || mark.tool === "pen")) s.marks.push(mark); mark = null; paint(c, s); });
        paint(c, s); pics.append(c); const acts = row(pics); acts.style.marginTop = "6px"; button(acts, "Undo", () => { s.marks.pop(); paint(c, s); }); button(acts, "Copy the picture", b => { c.toBlob(async blob => { try { await navigator.clipboard.write([new ClipboardItem({ "image/png": blob })]); b.textContent = "Copied!"; } catch (e) { b.textContent = "Save it instead"; } setTimeout(() => { b.textContent = "Copy the picture"; }, 1800); }); }); button(acts, "Save the picture", () => c.toBlob(blob => save(blob, "playced-problem-" + (i + 1) + ".png"))); button(acts, "Take it out", () => { now.shots.splice(i, 1); pictures(); refresh(); });
      });
    }

    const code = add(d, "details", undefined, "margin-top:16px;"), sum = add(code, "summary", "Which code works together there", "cursor:pointer;color:var(--sky);font-size:14.5px;"), chain = add(code, "div", undefined, "margin-top:8px;"); code.id = "fdipPaths"; sum.title = "For whoever looks for the cause"; code.addEventListener("toggle", refresh);
    function showPaths() {
      const ids = partsOf(); chain.replaceChildren(make("p", ids.length ? "Read from the code that runs in this page, your plugins too. It shows what may be involved, not what is wrong." : "Point at a part, or note what you do. Then this shows which code reads it and what that code calls.", "margin:0 0 8px;color:var(--soft);font-size:13px;"));
      ids.forEach(id => { const p = paths(id), line = add(chain, "div", undefined, "display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1.4fr) auto minmax(0,1.4fr);gap:4px 8px;align-items:center;padding:8px 0;border-top:1px solid var(--edge-soft);font-size:12.5px;"), chips = list => { const box = make("div", undefined, "display:flex;flex-wrap:wrap;gap:4px;"); if (!list.length) add(box, "span", "nothing more", "color:var(--soft);"); list.forEach(f => { const c = add(box, "span", f.name ? f.name + "()" : "at the start", "padding:1px 7px;border:1px solid var(--edge);border-radius:99px;overflow-wrap:anywhere;"); c.title = f.file; c.append(make("small", " " + f.file.split("/").pop(), "color:var(--soft);")); }); return box; }, s = now.steps.find(q => q.id === id);
        line.className = "fdipPath"; line.append(make("b", "#" + id), make("span", "\u2192"), chips(p.used), make("span", "\u2192"), chips(p.leads)); line.title = s ? s.text : ""; });
    }

    const more = add(d, "details", undefined, "margin-top:10px;"); add(more, "summary", "Version, settings and mistakes", "cursor:pointer;color:var(--sky);font-size:14.5px;"); const box = add(more, "textarea", undefined, FIELD + "height:180px;margin-top:8px;font:12.5px/1.5 ui-monospace,monospace;"); box.id = "fdipReportFacts"; box.setAttribute("aria-label", "Version, settings and mistakes"); box.value = now.details === null ? facts() : now.details; box.addEventListener("input", () => { now.details = box.value; refresh(); });
    const all = add(d, "details", undefined, "margin-top:10px;"); all.open = false; add(all, "summary", "Read all that goes out", "cursor:pointer;color:var(--sky);font-size:14.5px;"); const whole = add(all, "pre", undefined, "margin:8px 0 0;padding:8px 10px;max-height:280px;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;background:var(--deep);border:1px solid var(--edge-soft);border-radius:7px;font:12.5px/1.5 ui-monospace,monospace;"); whole.id = "fdipReportText"; whole.tabIndex = 0;
    function refresh() { whole.textContent = compose(); if (code.open) showPaths(); }

    const end = row(d); end.style.cssText += "margin-top:16px;gap:8px 14px;border-top:1px solid var(--edge-soft);padding-top:12px;"; button(end, "Copy the text", b => copy(b, compose())); button(end, "Save as one file", () => save(new Blob([asFile()], { type: "application/json" }), "playced-report.json")); const form = add(end, "a", "Open the form on GitHub", "color:var(--sky);"); form.id = "fdipReportGo"; form.target = "_blank"; form.rel = "noopener noreferrer"; form.href = source + "/issues/new?template=problem.yml"; form.addEventListener("click", () => { form.href = source + "/issues/new?template=problem.yml&details=" + encodeURIComponent(forLink(compose())); }); button(end, "Start again", () => { Object.assign(now, { happened: "", expected: "", steps: [], shots: [], details: null }); open(); });
    add(d, "p", "The form hands the text to GitHub and needs an account there. Everybody can read it once you press the button on that page. A picture has to be pasted or dropped into the form.", "margin:8px 0 0;color:var(--soft);font-size:12.5px;"); steps(); pictures(); refresh(); return d;
  }
  return { open, paths, compose, copy, versionInfo };
})();
window.fdipReport = PLAYCED_REPORT.open;
// ==== REPORT END ====
