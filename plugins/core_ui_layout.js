// @visualTitle: Menus and Sidebar
// Plugin: core_ui_layout.js — The system menu, the sidebar's cards and folding, and the tab that hides it
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
(function(FDIP) {
  const MODULE = {
    meta: {
      name: "core_ui_layout", version: "2.2.0",
      title: "Menus and sidebar", summary: "Gathers the system buttons in a menu and folds or hides the sidebar.",
      features: ["The System & Settings menu", "Sidebar sections that fold", "Side tab, also on the H key", "A sidebar card for each plugin that asks for one"],
      requires: ["addToolbarButton", "registerToolbarGroup", "getToolbar", "openResults", "openPluginModal", "openLook", "openNews"]
    },
    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== "function");
      return { ok: missing.length === 0, missing };
    },
    dryRun() { return { ok: true, preview: "The system menu, sidebar cards that fold, and the side tab." }; },

    mount(api) {
      const undo = [], make = (tag, text, css) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (css) e.style.cssText = css; if (tag === "button") e.type = "button"; return e; };
      const sidebar = document.getElementById("sidebar");            // not there in the sandbox

      // --- The menu for the "system" buttons (see FDIP.addToolbarButton), whoever adds them.
      function openMenu(title, color) {
        api.openPluginModal('<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;"><h3 id="menuTitle" style="margin:0;font-size:15px;"></h3>' +
          '<button onclick="FDIP.closePluginModal()">Close</button></div><div id="menuBody"></div>');
        const head = document.getElementById("menuTitle"), body = document.getElementById("menuBody");
        head.textContent = title; head.style.color = color;
        return body;
      }
      api.registerToolbarGroup("system");
      api.addToolbarButton("Results", () => api.openResults());
      api.addToolbarButton("Look and text size", () => api.openLook(), { group: "system", state: () => "Dark, light, high contrast" });
      api.addToolbarButton("What's new", () => api.openNews(), { group: "system", state: () => "What the last versions brought" });
      api.addToolbarButton("System & Settings", () => {
        const body = openMenu("System, Plugins & Workspace Settings", "var(--sky)"), list = make("div", undefined, "max-height:300px;overflow-y:auto;"), buttons = api.getToolbar("system");
        buttons.forEach((b, i) => {
          const row = make("div", undefined, "display:flex;justify-content:space-between;align-items:center;gap:12px;padding:8px 0;border-bottom:1px solid var(--edge);"), words = make("div"), go = make("button", "Open / Toggle", "background:var(--sky);color:var(--on-sky);border:none;padding:5px 12px;");
          words.append(make("span", b.label, "font-size:13px;color:var(--ink);font-weight:600;"), make("div", b.note, "font-size:12px;color:var(--soft);"));
          go.setAttribute("aria-label", "Open or toggle " + b.label);
          go.addEventListener("click", () => { b.press(); const now = api.getToolbar("system")[i]; if (now && now.label !== b.label) go.textContent = now.label; });
          row.append(words, go); list.appendChild(row);
        });
        if (!buttons.length) list.appendChild(make("div", "No system tools are installed.", "font-size:12px;color:var(--soft);"));
        body.appendChild(list);
      });
      if (!sidebar) return;

      // --- One card in the sidebar for every button of the group "sidebar": what it is, how it stands now, and the button.
      const cards = make("div"); cards.id = "sidebarPluginCards"; sidebar.appendChild(cards);
      function drawCards() {
        cards.replaceChildren(...api.getToolbar("sidebar").map(b => {
          const card = make("div", undefined, "background:var(--bg);border:1px solid var(--edge);border-radius:8px;padding:10px;margin-top:8px;display:flex;flex-direction:column;gap:6px;"), open = make("button", "Change", "width:100%;"), now = b.state();
          card.dataset.card = b.label;
          card.append(make("div", b.label, "font-size:12px;font-weight:700;color:var(--sky);"), make("div", now || b.note, "font-size:12px;color:var(--pale);"));
          open.setAttribute("aria-label", "Change " + b.label); open.addEventListener("click", b.press); card.appendChild(open);
          return card;
        }));
      }
      api.registerToolbarGroup("sidebar", drawCards);

      // --- Sections that fold. On a low screen the later ones start folded.
      Array.from(sidebar.children).filter(e => e.classList.contains("card")).forEach((card, i) => {
        const head = card.querySelector(".card-title");
        if (!head) return;
        const arrow = make("span", "", "font-size:10px;color:var(--soft);margin-left:6px;"), was = head.style.cssText;
        let closed = window.innerHeight < 860 && i >= 3;
        const show = () => { Array.from(card.children).forEach(e => { if (e !== head) e.style.display = closed ? "none" : ""; }); arrow.textContent = closed ? "\u25B6" : "\u25BC"; head.setAttribute("aria-expanded", String(!closed)); };
        const flip = () => { closed = !closed; show(); }, key = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); flip(); } };
        head.style.cssText = was + ";cursor:pointer;user-select:none;display:flex;justify-content:space-between;align-items:center;";
        head.tabIndex = 0; head.setAttribute("role", "button"); head.appendChild(arrow); head.addEventListener("click", flip); head.addEventListener("keydown", key); show();
        undo.push(() => { closed = false; show(); head.removeEventListener("click", flip); head.removeEventListener("keydown", key); arrow.remove(); head.style.cssText = was; ["tabindex", "role", "aria-expanded"].forEach(a => head.removeAttribute(a)); });
      });

      // --- The tab on the sidebar's edge. It is centred, so it never covers a control.
      const page = sidebar.parentElement, tab = make("button", "\u25C0", "position:fixed;top:50%;transform:translateY(-50%);z-index:40;width:16px;height:72px;padding:0;background:var(--card);color:var(--sky);" +
        "border:1px solid var(--sky);border-left:none;border-radius:0 8px 8px 0;font-size:10px;line-height:1;box-shadow:0 4px 12px #00000073;");
      const bar = document.getElementById("startBar"), main = document.getElementById("main"); let hidden = false, columns = "", home = null;
      const place = () => { tab.style.left = (hidden ? 0 : Math.max(0, sidebar.getBoundingClientRect().right)) + "px"; };
      const setHidden = on => {
        if (on === hidden) return;
        hidden = on; sidebar.style.display = on ? "none" : "";
        if (bar && main) { if (on) { home = [bar.parentNode, bar.nextSibling]; main.appendChild(bar); } else if (home) home[0].insertBefore(bar, home[1]); }      // Start stays in sight without the controls
        if (on) { columns = page.style.gridTemplateColumns; page.style.gridTemplateColumns = "1fr"; } else page.style.gridTemplateColumns = columns;
        tab.textContent = on ? "\u25B6" : "\u25C0"; tab.setAttribute("aria-expanded", String(!on)); place(); window.dispatchEvent(new Event("resize"));
      };
      const onKey = e => { if (!/^(INPUT|TEXTAREA|SELECT)$/.test((e.target && e.target.tagName) || "") && !e.ctrlKey && !e.metaKey && !e.altKey && /^h$/i.test(e.key)) setHidden(!hidden); };
      tab.id = "fdipSidebarToggleHandle"; tab.title = "Hide or show the controls (H)"; tab.setAttribute("aria-label", "Hide or show the controls"); tab.setAttribute("aria-expanded", "true"); tab.addEventListener("click", () => setHidden(!hidden));
      document.addEventListener("keydown", onKey); window.addEventListener("resize", place);
      const sizes = window.ResizeObserver ? new ResizeObserver(place) : null;
      if (sizes) sizes.observe(sidebar);
      document.body.appendChild(tab); place();

      if (api.onCleanup) api.onCleanup(() => {
        document.removeEventListener("keydown", onKey); window.removeEventListener("resize", place); if (sizes) sizes.disconnect();
        setHidden(false); tab.remove(); cards.remove(); undo.forEach(fn => fn());
      });
    }
  };

  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);
