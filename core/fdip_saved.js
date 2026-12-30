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
  const SHELVES = ["Art", "Pictures", "Works", "Projects", "Cut files", "Sheets", "Runs", "Texts", "Files"];
  async function saveToComputer(filename, blob) {
    if (typeof window.showSaveFilePicker === "function") {
      try {
        const ext = filename.includes(".") ? filename.slice(filename.lastIndexOf(".")).toLowerCase() : "";
        const types = ext ? [{ description: ext.slice(1).toUpperCase() + " file", accept: { [blob.type || "application/octet-stream"]: [ext] } }] : [];
        const handle = await window.showSaveFilePicker({ suggestedName: filename, types });
        const writable = await handle.createWritable();
        await writable.write(blob);
        await writable.close();
        return "picker";
      } catch (e) {
        if (e && e.name === "AbortError") return "cancelled";
      }
    }
    download(filename, blob);
    return "download";
  }
  function saveAs(opts) {
    const o = opts && typeof opts === "object" ? opts : {};
    const formats = Array.isArray(o.formats) && o.formats.length ? o.formats : null;
    const defaultShelf = SHELVES.includes(o.shelf) ? o.shelf : "Files";
    return new Promise(resolve => {
      const d = PLAYCED_LOOK.sheet("saveAsSheet", "Save As", 500);
      const wrap = make("div");
      wrap.style.cssText = "display:grid;gap:10px;font-size:13.5px;";
      const row = (lbl, ctrl) => {
        const l = make("label");
        l.style.cssText = "display:grid;gap:4px;";
        l.append(make("span", lbl), ctrl);
        return l;
      };
      let fmtSel = null;
      const nameIn = make("input");
      nameIn.id = "saveAsName";
      nameIn.type = "text";
      nameIn.maxLength = 110;
      nameIn.value = plain(String(o.name || "playced-file")).split("/").pop() || "playced-file";
      const replaceExt = ext => {
        if (!ext) return;
        const clean = nameIn.value.trim().replace(/\.[a-z0-9]{1,8}$/i, "") || "playced-file";
        nameIn.value = clean + (ext.startsWith(".") ? ext : "." + ext);
      };
      if (formats) {
        fmtSel = make("select");
        fmtSel.id = "saveAsFormat";
        formats.forEach((f, i) => {
          const opt = make("option", f.label);
          opt.value = String(i);
          fmtSel.append(opt);
        });
        fmtSel.addEventListener("change", () => {
          const f = formats[Number(fmtSel.value)];
          if (f && f.ext) replaceExt(f.ext);
        });
        wrap.append(row("Format", fmtSel));
        if (formats[0] && formats[0].ext && !/\.[a-z0-9]{1,8}$/i.test(nameIn.value)) replaceExt(formats[0].ext);
      }
      wrap.append(row("File name", nameIn));
      const shelfSel = make("select");
      shelfSel.id = "saveAsShelf";
      SHELVES.forEach(s => {
        const opt = make("option", s);
        opt.value = s;
        if (s === defaultShelf) opt.selected = true;
        shelfSel.append(opt);
      });
      const folderIn = make("input");
      folderIn.id = "saveAsFolder";
      folderIn.type = "text";
      folderIn.maxLength = 60;
      folderIn.placeholder = "Optional subfolder (e.g. Drafts)";
      folderIn.value = (o.folder && String(o.folder).trim()) ? plain(String(o.folder).trim()).split("/").pop() : "";
      wrap.append(row("PlayCED Saved shelf", shelfSel), row("Subfolder (inside Saved)", folderIn));
      const destSel = make("select");
      destSel.id = "saveAsDest";
      [
        ["both", "PlayCED Saved + Computer file"],
        ["computer", "Computer file only (OS picker / download)"],
        ["saved", "PlayCED Saved only"],
      ].forEach(([v, label]) => {
        const opt = make("option", label);
        opt.value = v;
        if (v === (noTrace() ? "computer" : way() === "here" ? "saved" : way() === "download" ? "computer" : "both")) opt.selected = true;
        destSel.append(opt);
      });
      wrap.append(row("Save to", destSel));
      if (noTrace()) {
        const warn = make("p", "Leave no trace this time is on: file will only be sent to your computer.");
        warn.style.cssText = "margin:0;color:var(--warn-ink);font-size:12.5px;";
        destSel.disabled = true;
        wrap.append(warn);
      }
      const msg = make("p", "");
      msg.id = "saveAsStatus";
      msg.style.cssText = "margin:0;color:var(--soft);font-size:12.5px;";
      const acts = make("div");
      acts.style.cssText = "display:flex;gap:8px;justify-content:flex-end;margin-top:4px;";
      const cancelBtn = make("button", "Cancel");
      const goBtn = make("button", "Save");
      goBtn.id = "saveAsConfirm";
      goBtn.className = "primary";
      cancelBtn.addEventListener("click", () => { d.close(); resolve({ ok: false, cancelled: true }); });
      goBtn.addEventListener("click", async () => {
        const rawName = plain(nameIn.value.trim()).split("/").pop() || "playced-file";
        const shelfName = shelfSel.value;
        const sub = folderIn.value.trim() ? plain(folderIn.value.trim()).split("/").pop() : "";
        const savedPath = [shelfName, ...(sub ? [sub] : []), rawName].join("/");
        const dest = noTrace() ? "computer" : destSel.value;
        let outBlob = null;
        try {
          if (formats && fmtSel) {
            const f = formats[Number(fmtSel.value)];
            const made = await f.make();
            outBlob = made instanceof Blob ? made : new Blob([made], { type: f.type || "application/octet-stream" });
          } else {
            outBlob = o.data instanceof Blob ? o.data : new Blob([o.data || ""], { type: o.type || "text/plain;charset=utf-8" });
          }
        } catch (err) {
          msg.textContent = "Could not prepare file: " + (err && err.message || err);
          return;
        }
        let savedAt = null;
        let computerHow = null;
        if (dest === "both" || dest === "saved") {
          try { savedAt = await put(savedPath, outBlob, true); }
          catch (err) { msg.textContent = "Saved folder error: " + (err && err.message || err); if (dest === "saved") return; }
        }
        if (dest === "both" || dest === "computer") {
          computerHow = await saveToComputer(rawName, outBlob);
          if (computerHow === "cancelled" && !savedAt) return;
        }
        d.close();
        if (noTrace()) tell("Saved to computer only (Leave no trace is on): " + rawName);
        else if (savedAt && computerHow) tell("Saved to PlayCED (" + savedAt + ") and your computer.", "Show", show);
        else if (savedAt) tell("Saved to PlayCED: " + savedAt, "Show", show);
        else tell("Saved to your computer: " + rawName);
        resolve({ ok: true, name: rawName, savedAt, computerHow });
      });
      acts.append(cancelBtn, goBtn);
      wrap.append(msg, acts);
      d.append(wrap);
      nameIn.focus();
      nameIn.select();
    });
  }
  return { way, setWay, WAYS, noTrace, setNoTrace, list, blob, text, put, act, download, give, saveAs, SHELVES, tell, show, log, readLog, plain };
})();
// ==== SAVED END ====
