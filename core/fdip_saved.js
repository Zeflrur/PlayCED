// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Saving, the same in every tool: what a "Save" button hands over goes to the person's downloads, and a copy into the folder "Saved" of this computer.
// Which of the two happens is a choice of the person. It also writes the logs. The folder itself is fdip_saved.py. Contract 64.
// Uses: PLAYCED_LOOK, and the addresses /api/saved of fdip_host.py. Used by: every page of the host.

// ==== SAVED BEGIN ====
const PLAYCED_SAVED = (() => {
  "use strict";
  const KEEP = "playced_saving_v1", QUIET = "playced_notrace_v1", WAYS = ["both", "here", "download"], { make } = PLAYCED_LOOK;
  const way = () => { try { const w = localStorage.getItem(KEEP); return WAYS.includes(w) ? w : "both"; } catch (e) { return "both"; } }, setWay = w => { if (WAYS.includes(w)) try { localStorage.setItem(KEEP, w); } catch (e) { /* until the page is left */ } };
  const noTrace = () => { try { return sessionStorage.getItem(QUIET) === "1"; } catch (e) { return false; } }, setNoTrace = on => { try { if (on) sessionStorage.setItem(QUIET, "1"); else sessionStorage.removeItem(QUIET); } catch (e) { /* until the page is left */ } };
  // Which shelf a file belongs on: by what it says it is, else by its ending. A name with a folder in it stays as it is.
  const KINDS = { "fdip.blueprint": "Runs", "playced.project": "Projects", "playced.sheet": "Sheets", "playced.engine": "Cards", "playced.look": "Looks", "playced.body": "Bodies", "playced.work": "Works", "playced.art": "Art", "fdip.thing": "Things", "playced.sweepset": "Runs", "playced.report": "Problem reports", "playced.backup": "Backups" }, ENDS = [[/\.(svg|dxf)$/i, "Cut files"], [/\.stl$/i, "Bodies"], [/\.(png|jpe?g|webp|webm|mp4|gif)$/i, "Pictures"], [/\.(csv|txt|md)$/i, "Texts"], [/\.zip$/i, "Packed"], [/\.html$/i, "Pages"], [/\.json$/i, "Runs"]];
  const plain = name => String(name).replace(/[\u0000-\u001f\u007f\\:*?"<>|]+/g, "-").split("/").map(p => p.replace(/^[. ]+|[. ]+$/g, "").slice(0, 110)).filter(Boolean).slice(-3).join("/") || "file";
  async function shelf(name, blob) { if (name.includes("/")) return name; let kind = ""; if (/\.json$/i.test(name) && blob.size < 3e7) { const m = /"kind"\s*:\s*"([\w.]+)"/.exec(await blob.slice(0, 4000).text()); kind = m && KINDS[m[1]] || ""; } return (kind || (ENDS.find(([re]) => re.test(name)) || [0, "Files"])[1]) + "/" + name; }
  async function ask(path, body, type) { let r; try { r = await fetch("/api/saved" + path, body === undefined ? undefined : { method: "POST", headers: { "Content-Type": type || "application/json" }, body: type ? body : JSON.stringify(body) }); } catch (e) { throw new Error("PlayCED does not answer. Is it still running?"); } if (!r.ok) throw new Error(((await r.json().catch(() => null)) || {}).error || "It was not saved."); return r; }
  const list = async () => (await ask("")).json(), blob = async name => (await ask("/file?name=" + encodeURIComponent(name))).blob(), text = async name => (await blob(name)).text(), act = async o => (await ask("/do", o)).json();
  // Puts something into the folder and gives back the name it got there. again: it takes the place of the old one, which goes to the bin.
  async function put(name, data, again) { const b = data instanceof Blob ? data : new Blob([data]), at = await shelf(plain(name), b); return (await (await ask("/put?name=" + encodeURIComponent(at) + (again ? "&again=1" : ""), b, "application/octet-stream")).json()).name; }
  const download = PLAYCED_LOOK.download;
  // One line at the edge of the page. It says what happened and leaves by itself.
  let gone = 0; function tell(words, label, go) { let e = document.getElementById("savedSays"); if (!e) { e = make("div"); e.id = "savedSays"; e.setAttribute("role", "status"); e.style.cssText = "position:fixed;left:50%;bottom:max(14px,env(safe-area-inset-bottom));transform:translateX(-50%);z-index:99990;max-width:calc(100vw - 32px);box-sizing:border-box;padding:8px 14px;border:1px solid var(--edge);border-radius:10px;background:var(--card);color:var(--ink);font:13.5px/1.4 system-ui,sans-serif;box-shadow:0 6px 24px var(--veil);display:flex;gap:10px;align-items:center;"; document.body.append(e); } e.replaceChildren(make("span", words)); if (go) { const b = make("button", label); b.addEventListener("click", () => { e.remove(); go(); }); e.append(b); } clearTimeout(gone); gone = setTimeout(() => e.remove(), go ? 7000 : 4500); }
  const home = () => { try { return window.PLAYCED_HOME || window.parent.PLAYCED_HOME || null; } catch (e) { return null; } }, show = () => { const h = home(); if (h && h.open) h.open("saved"); else window.open("/saved", "_blank", "noopener"); };
  // What every "Save" button calls. It never fails in silence: when the folder takes no copy, the file is downloaded all the same.
  function give(name, data, type) {
    const b = data instanceof Blob ? data : new Blob([data], { type: type || "text/plain;charset=utf-8" });
    if (noTrace()) { download(name, b); tell("Downloaded only. Leave no trace this time is on."); return Promise.resolve(null); }
    const w = way(); if (w !== "here") download(name, b); if (w === "download") return Promise.resolve(null);
    return put(name, b).then(at => { tell((w === "both" ? "Downloaded, and a copy is in Saved: " : "Kept in Saved: ") + at, "Show", show); return at; }, e => { if (w === "here") download(name, b); tell("Downloaded. Saved took no copy: " + e.message); return null; });
  }
  const month = (d = new Date()) => d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0"), log = (name, line) => noTrace() ? Promise.resolve(false) : act({ act: "log", name: name + "/" + month() + ".ndjson", line }).then(() => true, () => false);      // one line of plain data
  // The lines of a log, the newest first. Older parts are packed and only read when somebody asks for them: more() brings the next one, or null.
  async function readLog(name) { const parts = (await list()).files.map(f => f.name).filter(n => n.startsWith(name + "/") && n.endsWith(".ndjson")).sort((a, b) => key(b) < key(a) ? -1 : 1); let i = 0; return { parts: parts.length, async more() { if (i >= parts.length) return null; const t = await text(parts[i++]); return t.split("\n").filter(Boolean).map(l => { try { return JSON.parse(l); } catch (e) { return null; } }).filter(Boolean).reverse(); } }; }
  const key = n => { const m = /(\d{4}-\d\d)(?:-(\d+))?\.ndjson$/.exec(n); return m ? m[1] + (m[2] || "999999") : n; };      // the part without a number is the one still being written
  return { way, setWay, WAYS, noTrace, setNoTrace, list, blob, text, put, act, download, give, tell, show, log, readLog, plain };
})();
// ==== SAVED END ====
