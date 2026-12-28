// Plugin: version_history.js — Compressed Change Ledger & Module Health Inspector
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
(function(FDIP) {
  const STORE_KEY = "fdip_compressed_history_v1";
  const STATE_KEY = "fdip_disabled_modules_v1";
  // This plugin wraps FDIP itself, so it works on the shared object and only hands over its description here.
  if (FDIP.registerSkeleton) FDIP.registerSkeleton({ meta: { name: "version_history", version: "1.1.2", api: 1,
      title: "History and health", summary: "Lists the plugins, shows their health and switches them on and off.",
      features: ["What each plugin does", "On and off without a reload", "A log of changes"], requires: [] } });
  FDIP.healthRegistry = FDIP.healthRegistry || {};
  const esc = t => String(t).replace(/[&<>"']/g, c => "&#" + c.charCodeAt(0) + ";");

  function getHistory() {
    try { return JSON.parse(localStorage.getItem(STORE_KEY) || "[]"); } catch { return []; }
  }
  function saveHistory(list) {
    localStorage.setItem(STORE_KEY, JSON.stringify(list.slice(0, 60)));
  }
  function getDisabled() {
    if (window.FDIP && window.FDIP.getDisabledPlugins) return new Set(window.FDIP.getDisabledPlugins());
    try { return new Set(JSON.parse(localStorage.getItem(STATE_KEY) || "[]")); } catch { return new Set(); }
  }
  function saveDisabled(set) {
    if (window.FDIP && window.FDIP.setDisabledPlugins) return window.FDIP.setDisabledPlugins([...set]);
    localStorage.setItem(STATE_KEY, JSON.stringify([...set]));
  }

  function compressSummary(code) {
    const clean = code.replace(/\/\/.*|\/\*[\s\S]*?\*\//g, "").replace(/\s+/g, " ").trim();
    const hooks = ["registerFormula", "addToolbarButton", "addCompletionAction", "onSweepComplete", "onRunComplete", "openPluginModal"]
      .filter(h => clean.includes(h));
    return (hooks.length ? "[" + hooks.join("+") + "] " : "[custom] ") + clean.slice(0, 88) + (clean.length > 88 ? "..." : "");
  }

  // Wrap FDIP hooks to monitor runtime health of future modules
  ["registerFormula", "addToolbarButton", "addCompletionAction", "onSweepComplete", "onRunComplete"].forEach(hook => {
    const orig = FDIP[hook];
    if (typeof orig !== "function" || orig._wrapped) return;
    FDIP[hook] = function(...args) {
      const modTag = (args[0] && typeof args[0] === "string") ? args[0] : hook;
      try {
        const res = orig.apply(this, args);
        FDIP.healthRegistry[modTag] = { status: "OK", hook, ts: new Date().toLocaleTimeString() };
        return res;
      } catch (err) {
        FDIP.healthRegistry[modTag] = { status: "ERROR", hook, error: err.message, ts: new Date().toLocaleTimeString() };
        throw err;
      }
    };
    FDIP[hook]._wrapped = true;
  });

  // Intercept Software Updater installs to log compressed history automatically
  const installBtn = document.getElementById("installPluginBtn");
  if (installBtn && !installBtn._histBound) {
    installBtn.addEventListener("click", () => {
      const name = (document.getElementById("pluginNameInput").value || "custom_update").trim();
      const code = document.getElementById("pluginCodeInput").value.trim();
      if (!code) return;
      const hist = getHistory();
      hist.unshift({
        id: "v" + (hist.length + 1),
        name,
        ts: new Date().toLocaleString(),
        summary: compressSummary(code),
        code
      });
      saveHistory(hist);
      FDIP.healthRegistry[name] = { status: "OK", hook: "install", ts: new Date().toLocaleTimeString() };
    }, true);
    installBtn._histBound = true;
  }

  async function renderHistoryModal() {
    const installed = await FDIP.getPlugins();
    const hist = getHistory();

    const modRows = installed.map(m => {
      const h = FDIP.healthRegistry[m.name] || { status: "OK" }, error = m.error || (h.status === "OK" ? null : h.error);
      const state = error ? `<span style="color:var(--wrong-ink);">Problem: ${esc(error)}</span>` : m.on ? `<span style="color:var(--good-ink);">On</span>` : `<span style="color:var(--soft);">Off</span>`;
      const more = m.features.length ? `<details style="margin-top:2px;"><summary style="cursor:pointer;color:var(--soft);">What it does</summary><ul style="margin:4px 0 4px 18px;padding:0;">${m.features.map(f => `<li>${esc(f)}</li>`).join("")}</ul></details>` : "";
      return `<div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;padding:8px 0;border-bottom:1px solid var(--edge);font-size:13px;">
        <div style="min-width:0;"><b>${esc(m.title || m.name)}</b> &nbsp;${state}
          <div>${m.summary ? esc(m.summary) : "This plugin does not say what it does."}</div>
          <div style="color:var(--soft);font-size:12px;">${esc(m.name)}${m.version ? " " + esc(m.version) : ""}${m.shipped ? ", built in" : ""}${m.changed ? `<b style="color:var(--warn);">, changed on this computer</b>` : ""}${m.shipped ? "" : m.license ? ", license " + esc(m.license) : ", no license said"}${(m.credits || []).length ? "<br>Uses: " + m.credits.map(esc).join("; ") : ""}</div>${more}</div>
        <div style="display:flex;gap:6px;flex:none;">
          ${m.name === "version_history" ? "" : `<button onclick="window._fdipToggleMod('${esc(m.name)}')">${m.on ? "Switch off" : "Switch on"}</button>`}
          ${m.shipped ? "" : `<button style="background:var(--wrong);" onclick="if (this.dataset.sure) window._fdipRemoveMod('${esc(m.name)}'); else { this.dataset.sure = 1; this.textContent = 'Really remove?'; this.title = 'This deletes the plugin from the folder. Switch off keeps it.'; }">Remove</button>`}
        </div>
      </div>`;
    }).join("") || "<div class='hint'>No external modules found.</div>";

    const logRows = hist.map(item =>
      `<div style="padding:4px 0;border-bottom:1px solid var(--card);font-size:11px;">
        <b style="color:var(--sky);">${esc(item.id)} &bull; ${esc(item.name)}</b> <span style="color:var(--soft);">(${esc(item.ts)})</span><br/>
        <code>${esc(item.summary)}</code>
      </div>`
    ).join("") || "<div class='hint'>No version changes recorded yet.</div>";

    FDIP.openPluginModal(`
      <div class="row">
        <h2 style="margin:0;font-size:15px;color:var(--sky);">Plugins</h2>
        <button onclick="FDIP.closePluginModal()">Close</button>
      </div>
      <div class="card"><div class="card-title">Installed plugins</div>${modRows}</div>
      <div class="card"><div class="card-title">Changes</div><div style="max-height:210px;overflow-y:auto;">${logRows}</div></div>
    `);
  }

  window._fdipToggleMod = async function(name) {
    const dis = getDisabled();
    if (dis.has(name)) dis.delete(name); else dis.add(name);
    await saveDisabled(dis);
    await FDIP.syncPlugins();              // takes effect at once: the plugin is taken out, or started
    const hist = getHistory();
    hist.unshift({ id: "v" + (hist.length + 1), name, ts: new Date().toLocaleString(), summary: dis.has(name) ? "[switched off]" : "[switched on]" });
    saveHistory(hist);
    renderHistoryModal();
  };

  window._fdipRemoveMod = async function(name) {
    await fetch("/api/install_plugin", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, code: "// removed" })
    });
    const hist = getHistory();
    hist.unshift({ id: "v" + (hist.length + 1), name, ts: new Date().toLocaleString(), summary: "[removed]" });
    saveHistory(hist);
    await FDIP.syncPlugins();
    renderHistoryModal();
  };

  FDIP.addToolbarButton("History & Health", renderHistoryModal, { group: "system" });
})(window.FDIP);