// @visualTitle: Examples
// Plugin: examples.js — Real questions with all their settings, ready to run, and the window that shows them
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
(function(FDIP) {
  const MODULE = {
    meta: {
      name: "examples", version: "1.0.1",
      title: "Examples", summary: "Real questions, ready to run: brackets from a scrap sheet, coins on a tray, a wind farm and more.",
      features: ["Try one with a single press", "Your own settings wait, and come back with one press", "Every number from someone else names its source", "Other plugins can add their own"],
      requires: ["registerExample", "getExamples", "tryExample", "registerExampleWindow", "openPluginModal", "closePluginModal", "renderLayout", "layoutOf", "board", "color"]
    },
    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== (fn === "board" ? "object" : "function"));
      return { ok: missing.length === 0, missing };
    },
    dryRun() { return { ok: true, preview: "Six questions with their settings, and a window to choose one." }; },

    mount(api) {
      const C = api.color;                                // a color by its name, for pictures
      const K = api.kernel, B = api.board, make = (tag, text, css) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (css) e.style.cssText = css; if (tag === "button") e.type = "button"; return e; };
      const still = { tc_clump_settle: { mode: "ratio", tolerance: 0, clumpStrength: 0, pinSeed: true } };      // nothing is moved afterwards, so what you see is what the rule gave

      // --- The questions. Sizes that belong to somebody else's product or study name where they come from.
      const bracket = B.asUnit(B.roundCorners([[0, 0], [50, 0], [50, 18], [25, 18], [25, 36], [0, 36]], 4)).points;
      api.registerExample({ id: "brackets", apiVersion: 1, name: "Brackets from a scrap sheet",
        about: "How many rounded brackets come out of a sheet that has four bolt holes and a damaged spot?",
        settings: { length: "mm", unit: "custom", unitCorners: bracket, shape: "rectangle", width: 300, height: 200, margin: 3, overlap: { mode: "units", value: -0.4 }, fullGap: true, mode: "rows", solveMode: "fill", attempts: 6, stepDown: false, params: still,
          zones: [[-138, -88], [138, -88], [138, 88], [-138, 88]].map(at => ({ at, r: 4 })).concat([{ corners: [[40, 25], [62, 52], [86, 44], [92, 18], [70, 8]] }]) },
        look: ["Most brackets stand in pairs, one of them upside down. A few more fill the room beside the damaged spot.", "Between two brackets there is 0.4 mm: 0.2 mm for the cut and as much again to spare. Your own cut is different, so measure it on a test piece.", "Then open the full results and press \"Cut file for a laser or CNC\"."] });
      api.registerExample({ id: "coins", apiVersion: 1, name: "Quarters on a round tray",
        about: "How many US quarters lie flat on a tray 20 cm across?",
        settings: { length: "mm", r0: 12.13, R: 100, mode: "rows", solveMode: "fill", attempts: 12, stepDown: false, params: still },
        look: ["Plain rows already hold as many as the best layout anyone has published.", "\"How good is it?\" in the results shows that, and how many could never fit.", "Now choose a formula such as Swirl under \"Placement\" and see how many it gets."],
        sources: [["A quarter is 24.26 mm across: United States Mint", "https://www.usmint.gov/learn/coins-and-medals/circulating-coins/quarter"]] });
      api.registerExample({ id: "sunflower", apiVersion: 1, name: "The head of a sunflower",
        about: "One short rule places every seed: turn by the golden angle, then go a little farther out.",
        settings: { r0: 4, R: 105, targetN: 400, bounded: false, mode: "raw", rExpr: "0.62 * r_step * sqrt(n + 0.5)", tExpr: "n * tau / (phi ** 2)", solveMode: "manual", attempts: 1, topSeedCheck: false, stepDown: false, params: still },
        look: ["Count the spirals to the left and to the right near the edge. They are neighbours in the row 1, 1, 2, 3, 5, 8, 13, 21, 34, 55.", "Write 1.5 in place of phi in the angle formula, and the seeds line up in nine rays.", "The replay in the results plants the seeds one by one."],
        sources: [["H. Vogel, \"A better way to construct the sunflower head\" (1979)", "https://doi.org/10.1016/0025-5564(79)90080-4"]] });
      const zone = Array.from({ length: 64 }, (_, i) => { const a = (i + 0.5) / 64 * 2 * Math.PI, k = 1 / Math.cos(Math.PI / 64); return [+(35 * k * Math.cos(a)).toFixed(4), +(20 * k * Math.sin(a)).toFixed(4)]; });      // an ellipse, a hair larger rather than smaller
      const sea = B.settle([[-295, -180], [125, -210], [305, -60], [245, 200], [-115, 210], [-305, 60]]);
      api.registerExample({ id: "wind", apiVersion: 1, name: "A wind farm at sea",
        about: "Where can turbines stand when each one needs far more room along the wind than across it?",
        settings: { unit: "custom", unitCorners: zone, turn: "same", turnBy: 30, shape: "custom", R: sea.R, polygon: sea.points, zones: [{ at: [-55, 20], r: 45 }, { corners: [[125, -215], [170, -180], [95, 210], [50, 210]] }], mode: "rows", solveMode: "fill", attempts: 6, stepDown: false, params: still },
        look: ["Each ellipse is the room of one turbine, which stands in its middle: 7 rotor widths along the wind and 4 across. Here 1 is 10 metres and a rotor is 100 metres wide.", "The red areas are kept free: a wreck and a shipping lane.", "Set \"Turned by\" to another number and the wind comes from somewhere else.", "It shows where they fit, not how much power they give. Real projects also need wake studies."],
        sources: [["5 to 9 rotor widths along the wind and 3 to 5 across are usual: University of Strathclyde", "https://www.esru.strath.ac.uk/EandE/Web_sites/05-06/wind_resource/wind/wind04.html"], ["Real wind farms differ, for example 10.3 and 5.8 at Nysted: R. Stevens (2016)", "https://arxiv.org/abs/1707.01808"]] });
      api.registerExample({ id: "pentagons", apiVersion: 1, name: "The pentagon puzzle",
        about: "Triangles, squares and hexagons cover a floor without gaps. Pentagons cannot. How close do they get?",
        settings: { unit: "pentagon", r0: 14, R: 160, mode: "rows", solveMode: "fill", attempts: 6, stepDown: false, params: still },
        look: ["They stand in columns, one column pointing up and the next one down.", "The graph in the results has a line at 92.13%. On an endless floor nobody can cover more with regular pentagons.", "Tick \"Gen-1 Interstitial Step-Down Fill\" to put small pentagons in what is left."],
        sources: [["T. Hales and W. Kusner, \"Packings of Regular Pentagons in the Plane\" (2016)", "https://arxiv.org/abs/1602.07220"]] });
      api.registerExample({ id: "cables", apiVersion: 1, name: "37 cables in one pipe",
        about: "What is the narrowest pipe that holds 37 cables, each 6 mm thick?",
        settings: { length: "mm", r0: 3, targetN: 37, R: 30, mode: "rows", solveMode: "fit", attempts: 4, stepDown: false, params: still },
        look: ["37 makes a perfect hexagon: one cable, then rings of 6, 12 and 18.", "It looks ideal, but \"How good is it?\" in the results knows a published layout that needs a narrower pipe.", "Try 38 cables: the hexagon is broken and the pipe grows at once."] });

      // --- The window
      const pictures = new Map(); let turn = 0;                     // id -> a finished layout, kept while the page is open
      async function draw(cvs, e) {
        if (!pictures.has(e.id)) {
          const out = await K.runPipeline(Object.assign(K.requestFrom(Object.assign(K.cleanSettings(e.settings), { attempts: 1, forces: [], params: {} })), { background: true })).result; pictures.set(e.id, out.blueprint && api.layoutOf(out.blueprint));
        }
        const pic = pictures.get(e.id); if (pic && cvs.isConnected) api.renderLayout(cvs, pic, { fill: 0.46, background: C("paper") });
      }
      function open(id) {
        const mine = ++turn; api.openPluginModal('<div id="examplesWindow"></div>', { wide: true });
        const root = document.getElementById("examplesWindow"), head = make("div", undefined, "display:flex;align-items:center;gap:10px;margin-bottom:4px;"), shut = make("button", "Close"), cards = make("div", undefined, "display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,290px),1fr));gap:14px;"); root.style.cssText = "padding:14px 16px;font-size:13px;line-height:1.5;";
        shut.addEventListener("click", () => api.closePluginModal()); head.append(make("h2", "Examples", "margin:0 auto 0 0;font-size:16px;"), shut); root.append(head, make("p", "Real questions with all their settings. Your own settings wait, and come back with one press.", "margin:0 0 12px;color:var(--soft);"), cards);
        const wait = [];
        api.getExamples().forEach(e => {
          const card = make("section", undefined, "display:flex;flex-direction:column;gap:8px;background:var(--bg);border:1px solid " + (e.id === id ? "var(--sky)" : "var(--edge-soft)") + ";border-radius:10px;padding:12px;min-width:0;"), cvs = make("canvas", undefined, "display:block;width:100%;aspect-ratio:1.7;border-radius:6px;background:var(--bg);"), list = make("ul", undefined, "margin:0;padding-left:18px;color:var(--pale);"), go = make("button", "Try it", "background:var(--leaf);color:var(--on-leaf);border:none;padding:8px 14px;font-weight:700;align-self:flex-start;");
          card.id = "example-" + e.id; cvs.setAttribute("role", "img"); cvs.setAttribute("aria-label", "What " + e.name + " looks like"); go.dataset.example = e.id; go.setAttribute("aria-label", "Try " + e.name); go.addEventListener("click", () => { api.closePluginModal(); api.tryExample(e.id); });
          e.look.forEach(t => list.appendChild(make("li", t, "margin:2px 0;"))); card.append(cvs, make("h3", e.name, "margin:0;font-size:15px;"), make("div", e.about), go, list);
          if (e.sources.length) { const s = make("div", "Sources: ", "font-size:12px;color:var(--soft);"); e.sources.forEach(([name, url], i) => { const a = make("a", name); a.href = url; a.target = "_blank"; a.rel = "noopener noreferrer"; a.style.color = "var(--sky)"; if (i) s.append("; "); s.appendChild(a); }); card.appendChild(s); }
          cards.appendChild(card); wait.push([cvs, e]);
        });
        const chosen = id && document.getElementById("example-" + id); if (chosen) chosen.scrollIntoView({ block: "nearest" }); (chosen ? chosen.querySelector("button") : shut).focus({ preventScroll: true });
        (async () => { for (const [cvs, e] of wait) { await new Promise(next => setTimeout(next, 30)); if (mine !== turn || !root.isConnected) return; try { await draw(cvs, e); } catch (x) { console.error("Example picture " + e.id + " failed:", x); } } })();
      }
      api.registerExampleWindow(open);
    }
  };

  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);
