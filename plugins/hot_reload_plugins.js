// @visualTitle: Hot Reload Plugins
// Plugin: hot_reload_plugins.js — Live Hot-Reload for Newly Pushed Plugins
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
(function(FDIP) {
  const MODULE = {
    meta: {
      name: "hot_reload_plugins", version: "1.0.5",
      title: "Plugin sync", summary: "Loads new and changed plugins without reloading the page.",
      features: ["Sync New Plugins button", "Auto-Sync checks every few seconds", "Keeps the version that worked if a new one cannot start"],
      requires: new Array("addToolbarButton", "syncPlugins")
    },

    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== "function");
      return { ok: missing.length === 0, missing };
    },

    dryRun() {
      return { ok: true, preview: "Live plugin hot-reloader & code-hash tracker ready." };
    },

    mount(api) {
      let autoSyncTimer = null;
      if (api.onCleanup) api.onCleanup(() => clearInterval(autoSyncTimer));

      async function syncPluginsFromDisk(quiet) {
        try {
          const { changed, failed } = await api.syncPlugins();
          if (!quiet) {
            const toast = document.createElement("div");
            toast.style.cssText = "position:fixed;bottom:16px;right:16px;background:var(--good);color:var(--good-ink);border:1px solid var(--leaf);padding:8px 14px;border-radius:8px;font-size:12px;z-index:9999;box-shadow:0 4px 12px #00000066;";
            toast.textContent = failed.length ? `Could not start: ${failed.join(", ")}. A version that worked before is kept.`
              : changed > 0 ? `Hot-loaded ${changed} new/updated plugin(s)!` : "Plugins up to date.";
            document.body.appendChild(toast);
            setTimeout(() => toast.remove(), 2600);
          }
        } catch (err) {
          if (!quiet) console.error("Plugin sync failed:", err);
        }
      }

      api.addToolbarButton("Sync New Plugins", () => syncPluginsFromDisk(false), { group: "system" });

      api.addToolbarButton("Auto-Sync: OFF", (ev) => {
        const btn = ev && ev.target;
        if (autoSyncTimer) {
          clearInterval(autoSyncTimer);
          autoSyncTimer = null;
          if (btn) {
            btn.textContent = "Auto-Sync: OFF";
            btn.style.background = "";
          }
        } else {
          autoSyncTimer = setInterval(() => syncPluginsFromDisk(true), 2500);
          if (btn) {
            btn.textContent = "Auto-Sync: ON";
            btn.style.background = "var(--sky)";
          }
          syncPluginsFromDisk(false);
        }
      }, { group: "system" });
    }
  };

  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);