# PlayCED - An FDIP Engine: Roadmap

**Author & Maintainer:** Zeflrur. Updated 2026-12-30. License: AGPL-3.0-or-later.

**Vision:** a general, formula-driven layout engine: any unit shape, any container, any growth algorithm, extensible by small plugins, running anywhere with nothing to install, with a community that can share work safely.

**The shape we are building toward:** a *core* that does the math with no screen attached (a request goes in, a result record comes out), and a *face* made of small swappable parts (controls, readouts, views) on top of it. The current face is one for packing, visual simulation and the classroom; a calculator face or an N-dimensional face should be able to use the same core. See [Tier F](#tier-f---core-and-face).

## Status at a glance

<!-- status:start (written in ROADMAP.md, copied by tools/check_docs.py --write) -->
**Recently added**

- 0.9.4.0: Art Studio **Select & Edit** (14th `art_tool` card: transform, Bezier node/handle drag, inline Text), lasso fill band fix, tapered pressure strokes & `16×16` patterns, first-class **Text** layers, drag-to-reorder left rail & resize handles; **Report** typography & full cell sheet (formula bar, `A1` letters, sort, `$`/`%`, row ops, fill down, filter, TSV copy); unified **Save As…**; project-wide right-click menus; cross-studio copy/paste & labeled drop; 4-edge dockable taskbar with balanced window tab tags; and **Film Studio** spec (`IDEAS.md` 26, planned).
- 0.9.3.0: canvas-first [Art Studio](FEATURES.md#studio-art) (left vertical tool rail, slim top dropdown menus with `More Tools` niche toggles, contextual Tool Options open/pin/float, 13 `art_tool` cards including Pen Bezier, Lasso clip, Gradient, editable 8×8 Pattern/Stamp, Symmetry, Morph, Red-Eye, Eyedropper), **Tone & Color** dock (16 paired sliders, presets, Hold to Compare, live 2D Curve/Histogram/RGB graphs), **Animation** dock with onion skinning, **History** snapshots, and the [prompt & attribution ledger](FEATURES.md#prompt-and-attribution-ledger) (`tools/log_prompt.py`, `data/prompt_log.json`).
- 0.9.2.0: Studio picker SVG symbols and **Radial** view rename, user-created [Module circles](FEATURES.md#module-circles), **Home** (minimize/Resume) above **Programs**, [Art Studio](FEATURES.md#studio-art), [Project Showcase](FEATURES.md#studio-project-showcase), [Playground: Ideas](FEATURES.md#playground-ideas), [Unified cards & Ctrl+K finder](FEATURES.md#unified-cards-and-finder), Report Pattern lens, [Install check & updater](FEATURES.md#install-check-and-safe-updater), and Audit Hardening.
- 0.9.1.0: a web of 100 bubbles can be read from far away, a bubble can be another presentation, and Report prints without its buttons.
- 0.9.0.0: Report, for everything you want to show others. Tie texts, sheets, shapes and files to your main idea, and read the same work as a page, a sheet or a presentation ([picture](FEATURES.md#report)).
- 0.8.16.0: a picture of your own behind the home screen, a small tool that cuts and turns it, and cards that float: a note, a clock, what the computer is doing ([picture](FEATURES.md#a-picture-and-cards)).
- 0.8.15.0: the home screen shows what happens. Circles keep their size, a new one goes to the outer ring, and you can put each where you like ([picture](FEATURES.md#your-home-screen)).
- 0.8.14.0: Playcer begins with "Fill the container", so the first press answers a real question.
- 0.8.13.0: every result is audited by ways that share nothing with the engine ([picture](FEATURES.md#audit)), and "Saved" keeps all your files in one place ([picture](FEATURES.md#saved)).

**What's next**

- Migrate plugins and the sweep onto the unified card list (U.39 finish), and drop `?engine=v1` once parity matches bit-for-bit (Q9, [KI-4](KNOWN_ISSUES.md)).
- The home screen as a space with n dimensions (U.43) with a weight you can see (U.46), sounds (U.37), and final prompt pass after user-art review (U.44).
- Replace the `"Honeycomb Emblem"` placeholder with Zeflrur's personal artwork whenever ready (Q10, [KI-71](KNOWN_ISSUES.md)).
- A real Steam Deck try (U.27), tours for each tool (U.34, [IDEAS 23](IDEAS.md#23-report-tutorials-and-the-sheet-2026-12-27-first-step-built)), and cleaning sweeps (W.7, W.8).
- The showcases in four dimensions and more: drones in space and time, and patterns in 5 to 12 dimensions (queue row 12).
- Bodies: parts and layers that plugins bring, and balls that pour in (U.28).

**Not yet approved** (waiting for the maintainer)

- The roadmap review: which of its seven proposals go in, and does 1.0 become smaller ([IDEAS 21](IDEAS.md#21-the-roadmap-review-of-2026-12-25-proposals-not-approved))?
- Bodies: which of the next steps come first ([IDEAS 22](IDEAS.md#22-a-workshop-in-three-dimensions-2026-12-27-first-step-built))?
- The home screen: what should move in next ([IDEAS 20](IDEAS.md#20-one-house-for-all-tools-2026-12-25-first-step-built))?
- Whether the long section 16 keeps its full text in one file only, with a link from the other.
- All questions with their choices, and what each one holds up: [Waiting for Zeflrur](ROADMAP.md#waiting-for-zeflrur).

**Bugs you may notice**

- Fit is up to 3% above the best known size for more than 31 circles ([KI-2](KNOWN_ISSUES.md)).
- Nobody has timed the graphics chip on a real one yet ([KI-67](KNOWN_ISSUES.md)).
- The backup engine does less than the main one ([KI-4](KNOWN_ISSUES.md)); planned for removal before `1.0.0.0` (Q9).
<!-- status:end -->

## Waiting for Zeflrur

Questions that only the maintainer can settle. What Claude would choose stands first, as a suggestion. None of this is legal advice. The first six questions of 2026-12-27 are answered and stand in the table below this one.

| # | Question | Choices | What waits for it |
|---|---|---|---|
| 7 | **A lawyer's look** at `TRADEMARK.md` and the contributor agreement (L.2, L.3) | Before contributions come and before the hub opens. It has to say whether the agreement needs your legal name ([plan](docs/CLA_PLAN.md)) (skipped for now on 2026-12-28; Zeflrur will answer when time allows) | The hub (4.9) |

Things only you can try: the home screen on a real Steam Deck (U.27), "Measure it here" with a real graphics chip ([KI-67](KNOWN_ISSUES.md)), and a second reader for the cards in `experiments/systems` (G.12).

**Decided by Zeflrur on 2026-12-28:**

| Question | Decision |
|---|---|
| Principles that pull against each other (Q1) | Current defaults accepted in [PRINCIPLES.md](docs/PRINCIPLES.md), with efficiency and gap upgrades applied: global reduced motion, session-only `"Leave no trace this time"`, plugin audit origin tagging, `reuse: true` and cached layouts/offscreens/thumbnails/primes/legacy formulas |
| Plugin API deprecation window (Q2, 4.1) | One year from the day `FDIP.apiVersion` becomes 2, with `"Leaving"` notices in `API_SURFACE.md` |
| Code of conduct contact (Q3, 4.12) | Project email `PlayCED-Engine@gmail.com` ([CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) and [SECURITY.md](SECURITY.md)) |
| AI models record (Q4, 4.12) | Recorded in `data/citations.json`: Claude Sonnet 5.5 (pre-2026-12-24 work & marked brainstorming), Claude Opus 5.6 (from 2026-12-24), Claude Sonnet 5.6 (reviews), Claude Opus 5.5 (`0.9.1.6`), Gemini (browser / `"auto"`, `V1.06`–`V1.08`, brainstorming, patch analysis, reviews), ChatGPT, and Grok. Waiting only for Zeflrur's `--complete` confirmation before the first GitHub Release |
| Report ideas (Q5, U.33) | Keep all seven built ideas. Organize high data volume with multi-dimensional pattern analysis, layering (`Trust`, `Structure`, `Craft`), clustering, graph depth/hubs/cycles/unsupported texts, sheet correlations, and a Web `Layers` lens without dropping data |
| Core UI polish, Studio/Art unity, and switchable room views (Q6, U.27/U.33/U.48) | Polish core UI before more implementation examples. Make Art Studio another Studio mode sharing consistent tool utilities and placement with Shapes. Default room choosers to Playcer/Report style, make Studio's circle/bubble branch view an optional mode for all rooms, keep distilled types directly selectable, and show Recent Works below them inside the user's chosen Home container shape |
| Section 25 card system approved with changes (Q8, U.39–U.49) | Approved sections `25`–`25.3` (including all ✦ items not modified) and all six principle-review resolutions plus all 13 new ✦ brainstorm items in [IDEAS 25.4](IDEAS.md#254-maintainer-approvals-desired-changes-principle-review-and-uiworkflow-brainstorm-2026-12-28) |
| Backup engine `?engine=v1` (Q9, U.39) | Drop `?engine=v1` before 1.0 once the unified card path produces identical bits |
| Personal artwork direction (Q10, U.47/U.48) | Atmospheric painting showing many tool types creating vibe and room/depth from a flat sheet, paired with an ad using large color sections, poppy bold titles with thin text, and abstract eye-attractors/movers/journeys |
| Ideas default unit (Q11, U.49) | Keep both circle=1 and container=1 (plus radius=1) on the three-way switch; open with circle=1 across and remember the user's chosen option |

**Decided by Zeflrur on 2026-12-27:**

| Question | Decision |
|---|---|
| Licenses of plugins (L.1) | AGPL, or a license he has approved because it asks for the same: the whole source stays open, also when it is run for others, and whose work is used is cited |
| Contributors (L.2) | An agreement (CLA). PlayCED stays under the AGPL until it moves to a license that keeps the source at least as open |
| Opened runs (4.3) | Nothing is taken to be right without an audit. An opened run is audited at once, by ways that run nothing from the file. It can be switched off, with a warning |
| Audits (contract 65) | For every calculation a person asks for, with a choice of ways, all of them visible, adaptable and logged. When two disagree, nobody is right by default |
| What 1.0 is | Only that which gives people the things they need, with the tools that are there. What is greyed out and gets in the way is finished first; what is only one more example can wait |
| Before 1.0 | Saved with its folder (U.29, done), the report maker (U.33), tutorials (U.34). If possible, also the home screen that shows what happens (U.36), sounds (U.37) and one bar for all tools (U.38) |
| After 1.0 | The engine in every tool (U.30), weather to be trusted (U.32), the Classroom and other greyed-out circles that keep nobody from working |
| The name | PlayCER is called Playcer |
| What Playcer shows first | "Fill the container", without small fillers (0.8.14.0) |
| Which kinds of project first (U.33) | Report, sheet and presentation, and a **web**: strings tie documents, sheets, shapes, files and a presentation to the main idea in the middle. The presentation is one of its bubbles, or it walks through the web itself, in the steps a person sets |
| When a circle is added (U.36) | The others keep their size, and it goes to an outer ring. Whoever wants it sets how many stand on a ring, and the sizes follow. The home screen also takes a picture of your own as its background, cut and turned in a small picture tool, and floating cards: a note, a clock with hands, what the computer is doing |
| The rights in the agreement (L.2) | Zeflrur, by name, until PlayCED is an organization with a head of its own |
| Licenses for plugins (L.1) | GPL-3.0-or-later is welcome from the start, beside the AGPL. Both wishes can be had: section 13 of the GPL says that the network rule of the AGPL holds for the two together |
| The order of what is left before 1.0 | The one that rewrites least. It need not be exact |

## How to read this roadmap

1. **The work queue** says what happens next, in order, and its status. Status of open work is recorded only there. Finished items leave the catalogue and are listed in [FEATURES.md](FEATURES.md); open bugs are in [KNOWN_ISSUES.md](KNOWN_ISSUES.md).
2. **The item catalogue** below it describes every item by ID (tiers F, U, A, W, K, 1 to 6, L and G). Every item table has the same columns: ID, item, size, notes.
3. **The release gate** says what must be true for v1.0.0.

Session-level detail and "done when" checks are in [docs/SESSIONS.md](docs/SESSIONS.md). Release history is in [CHANGELOG.md](CHANGELOG.md). Earlier logs and finished phase tables are in [docs/history/roadmap-history.md](docs/history/roadmap-history.md).

**Idea credits.** Every item without a mark comes from Zeflrur's own goals, requests and design decisions. Items marked **✦** were brainstormed by **Claude (Anthropic)** on 2026-11-29, 2026-12-16 and 2026-12-17 (full list with reasoning in [IDEAS.md](IDEAS.md)) and adopted by the maintainer. Where the maintainer shaped a brainstormed idea, the notes say so. The **kernel and security architecture plan (Tier K)** was supplied by the maintainer on 2026-11-30 and merged here from `KERNEL_ROADMAP.md`; its notes and risks are marked *(note)*. The N-dimensional geometry contract, blueprint schema, scale-out interfaces, isolation contracts, build provenance, the polyglot bridge and the Phase K5 showcase were specified in a maintainer-led design series on 2026-12-01, with Claude (Anthropic) assisting. The maintainer approved every schema decision; the frozen schemas live in `docs/KERNEL_CONTRACTS.md`. The core-and-face direction and the interface items in Tiers F and U came from the maintainer's testing and design notes of 2026-12-13 and 14, with Claude (Anthropic) assisting.

Size key: **S** = one small patch, **M** = a few hundred lines, **L** = touches the core, delivered in phases. Every item ships with a test or a browser check where possible.

## Work queue

A row can take more than one chat session. Items marked "after 1.0" belong to the row but do not hold up v1.0.0; the [release gate](#release-gate-v100) decides which those are.

A row marked "next" takes its number when it ships ([rule](CONTRIBUTING.md#release-numbers)).

**Direction (2026-12-17).** A general, math-focused design engine that people extend with their own use cases; packing is one use. Creator features come before classroom features.

| # | Work | Items | Release | Status |
|---|---|---|---|---|
| 0 | Audit fixes ([record](docs/audits/2026-12-13.md)) | A.1 | 0.6.0 | Done |
| 1 | Honest labels and quick fixes | U.1 | 0.6.0 | Done |
| 2 | A run keeps its own container | U.2 | 0.6.0 | Done |
| 3 | The engine in its own file | F.1 | 0.6.0 | Done |
| 4 | One call, request in and record out | F.2, A.5 | 0.6.0 | Done |
| 5 | Engine and test loose ends | A.3, 2.2, W.3, W.5 | 0.6.0 to 0.7.1 | Done |
| 6 | Part contract, with solve-mode summaries as the first part | F.3, U.3, W.1, W.4 (after 1.0: U.12) | 0.7.3, 0.7.4 | Done |
| 7 | Current face moved onto parts; calculator face as proof | F.4, F.5, W.2 (after 1.0: U.16 to U.19) | 0.7.5 to 0.7.7 | Done |
| 8 | Results window, and the picture views as parts (rest of F.4) | U.4, F.4 | 0.7.9 | Done |
| 9 | Run files, reload, compare | U.5, U.14 | 0.6.5 to 0.7.11 | Done |
| 10 | Trustworthy output and cut files | U.6, 3.9 (after 1.0: U.20) | 0.7.12 to 0.7.16 | Done |
| 11 | Shapes and borders | U.7 (after 1.0: U.15, U.21 to U.26, 3.20) | 0.7.17 to 0.7.20 | Done |
| 12 | Showcase examples | K5 | 0.7.21, 0.8.0, next | K5.1 to K5.3 and Packing box (0.8.2.0) done. **Next:** K5.4 and K5.5 |
| 13 | Themes, accessibility, Deck ergonomics, home screen | U.8, U.27, U.50 | 0.7.24 to 0.9.2 | U.8, your own colors, Home/Programs, Studio picker symbols, Radial rename, and Module circles (U.50) done. Left: a try on a real Deck |
| 14 | "What's new" window and plugin guide | U.9, 3.16, 4.1 | 0.7.35, 0.8.12 | Done |
| 15 | Community basics and licensing decisions | 4.2, 4.5, 4.6, 4.12, 5.2, L.1 to L.4 | 0.7.36, 0.9.2, next | 4.5 done; 4.12 (`CODE_OF_CONDUCT.md`, AI helper record awaiting `--complete`) and 5.2 begun. L.2/L.3 wait for legal review (Q7) |
| 16 | Isolated runtime, verified plugins and hub | K4, 4.3, 4.4, 4.7 to 4.9 | next | Planned |
| 17 | Server and quantum bridge | K6 | next | Planned |
| 18 | Block builder, math atlas, classroom | K7 | next | Planned |
| 19 | Scheduler, thin client, community exchange | K8, K9 (may ship as Beta) | next | Planned |
| 20 | Cleaning sweep, then the release gate | W.7; see [Release gate](#release-gate-v100) | 1.0.0 | Planned |

Released so far: 0.1.0 to 0.3.2 (foundation, rename, golden record), 0.4.0 (kernel, K1), 0.4.5 (Blueprint, K2), 0.5.0 (N-D containers, Fill and Fit, K3 core), 0.6.0 (rows 0 to 4), then small releases listed in the [changelog](CHANGELOG.md).

---

## Tier F - Core and face

**Goal:** "a computer without makeup", plus a face that can be stripped, swapped and replaced part by part.

**Rules**

1. The core never touches the page. It takes a plain-data request and returns a plain-data result record.
2. A part sees only the request and the record. Parts never read each other's elements.
3. A face is a list of parts and where each goes. A "suite" is a face, not one large hook.
4. New screen work is built as parts, so it is not written twice.
5. **Every part can be replaced (maintainer, 2026-12-24).** Think of a skeleton: any bone can be swapped for a stronger or a different one, or taken out, as long as the joints fit. The joints are the contracts. The core is the nervous system: always there, and it only grows by adding.
   - Anyone can add a part of a different kind beside an existing one, and switch the existing one off.
   - Adding or switching off a part never disables or changes another by accident. A part that needs another says so, and the app warns first (U.18).
   - No part may be the only way to do something, except the core. A built-in part gets no private route that an added part could not have.
6. **One purpose, one place (maintainer, 2026-12-24).** What belongs together is shown together, in one full view, not spread over windows. A short version may appear elsewhere if it comes from the same source and leads straight to the full one. This holds for everything, not only results.

```
Controls --- request ---> CORE
Views    <-- record  ---- CORE
Readouts <-- record  ---- CORE
Face = which parts go where
```

| # | Item | Size | Notes |
|---|---|---|---|
| F.2 | **One `run(request)` returning a result record** | L | The page runs everything through it, so every sweep has a Blueprint and the screen matches the record. Clumping becomes a deterministic core stage. The launcher's separate headless approximation uses the same core (absorbs 2.6) |
| F.3 | **Part contract:** controls, readouts, views, shell | L | A proposal until built, then added to `docs/KERNEL_CONTRACTS.md` as an additive section. It reuses the projector and declarative-controls ideas of section 4, and is the in-page base for the isolated UI protocol (K4.0)  Readouts done in 0.7.3.0 (contract 19); controls, views and shell are still to come. The mini studio is a shell with parts since 0.7.33.0 (contract 35), a pattern for them |
| F.4 | **Current face moved onto parts** | L | Absorbs K3.3 (plugin migration), 1.4 (UI cleanup) and 2.4 (core versus community modules). Done: settings (0.7.5.0), summary (0.7.3.0), buttons and menus (0.7.7.0), results and replay (0.7.9.0). The live viewports stay part of the main screen: they show a sweep while it runs, which no other face does yet |
| F.5 | **Calculator face proof** | S-M | A second small face built only on the core. If it needs anything from the old screen, the split is not finished. **Done in 0.7.6.0:** it needed only the engine, the drawing code (now `core/fdip_draw.js`) and the run summary part |

## Tier U - Interface (from tester feedback)

| # | Item | Size | Notes |
|---|---|---|---|
| U.3 | Units, size and material achieved for each solve mode | M | Done in 0.7.3.0 |
| U.4 | Results window: finished layout left, replay right, wide views, exports cue; works without a sweep | L | Absorbs the rest of 1.3 (speed per generation, skip fillers). Done in 0.7.9.0 |
| U.5 | Run files, the last run after a restart, picture, video, positions as CSV, formula as text | L | Absorbs most of 3.11. Done in 0.6.5.0 to 0.7.11.0 |
| U.6 | Real units and kerf, "check this layout", SVG and DXF cut files, sourced reference lines (best-known, proven limit, filler ceiling) | L | Done in 0.7.12.0 to 0.7.16.0. Absorbs 3.5, 3.6, the core of 3.9, and 3.13. Its reference lines carry the ceiling, preview and receipt labels of IDEAS 12.1 |
| U.7 | Container and unit symbols beside Run, "is this your border?", no-go zone drawing (3.8), custom unit shapes | L | The symbol beside Start and "is this your border?" are done in 0.7.17.0. No-go zones (3.8) are done in 0.7.18.0, and units of other shapes (3.1) in 0.7.19.0 and 0.7.20.0. Done |
| U.8 | Light, dark and high-contrast themes; colour-blind-safe and large-text options; tooltips; touch targets | M | Takes the palettes and large-text part of 3.15, plus K10.2 stage 1. Since 0.7.30.0 every screen takes its colors from one list (`faces/face.css`), so a theme is a second list; the drawings on a canvas still need theirs. **Done in 0.7.34.0** for looks, colors, text size, pictures and touch targets. Left: trying it on a real Deck |
| U.9 | "What's new" window: version, highlights, pictures, where to get help | M | The host draws it; plugins supply text and embedded images. **Done in 0.7.35.0** (contract 36) |
| U.12 | ✦ **Stop after this attempt:** keep a result without waiting for every attempt | S | The saved attempts are whole ones |
| U.14 | Run history you can return to, with pausing | M | Done in 0.7.10.0 |
| U.15 | **Design Studio, its own app:** layers with roles, brush, erase, image import, shapes with sizes, select and lasso, undo | L | Started from the launcher. Real dimensions (px, mm, in) use the one units system of 3.9 and U.6. Sends a design to the placer. No-go zones (3.8) and the drawing part of U.7 live here. Will host the block builder (K7.4). First version 2D. **Scale from the drawing:** the grid has a unit (px, mm, cm, in or custom), so the first dot after the origin gives a real distance. Units made here carry that size, and it replaces the fixed default of 16 when a sweep has no size. Design: IDEAS sections 9 and 11. **First step in 0.8.8.0:** "Shapes" in the Studio (contract 49) has every tool of the mini studio at full size, outlines from a formula, a height for solid units, and fillers for the packing box. Units that are not one outline with one height are made in Bodies since 0.8.9.0 (U.28). Left: layers |
| U.16 | ✦ **One plugin panel** shared by the host, sandbox and launcher: same list, health, on/off and reload notice; on/off is saved with the install, not in one browser (KI-12) | M | The bundler honours it too |
| U.17 | ✦ **Safe start:** open the app with all plugins off, from the launcher or the address | S | The way back when a plugin breaks the screen, including History & Health. Extends `FDIP_SAFE_MODE=1`, which already starts the host with plugins off from the command line; this adds the launcher button and an address option |
| U.18 | ✦ **Removing a plugin can be undone**, and turning one off warns if another needs it | S-M | Builds on 2.7 |
| U.19 | **Small canvas in the main app** for quick tracing and simple shapes, with "Open in Design Studio" | M | Done in 0.7.17.0 without the link, which waits for the Studio. Since 0.7.27.0 it turns, mirrors, stretches and copies whole shapes, and draws container, areas and unit in one window; layers, brush and lasso stay with the Studio (U.15). Asked for by Zeflrur on 2026-12-26, brush, lasso and "Reverse" came here in 0.7.33.0, and every tool and panel is a part (contract 35); layers stay with the Studio, which can take the same parts. The Studio builds on its drawing module (`core/fdip_board.js`), so nothing is built twice |
| U.20 | **Variables:** name values in a design and calculate sizes and counts from them | M | The base for people's own use cases, long before the full block builder |
| U.21 | ✦ **Live yield strip:** count, yield, waste, Fit, ceiling and headroom, cut length, narrowest web; a one-number mode | M | Every figure is labelled ceiling, preview or receipt (IDEAS 12.1). Needs the layout checker (W.4) and units (U.6); also shown in the small canvas (U.19) once both exist |
| U.22 | ✦ **Ghost-packing overlay:** formula ghosts, next-unit ghost, void map, anchored ghosts | M | Switchable layers over the sketch; previews are cached by sketch hash |
| U.23 | ✦ **Count landscape, robustness margin and nudge to fit** | M | Builds on 3.10. Shows count against handle position, so jumps are visible instead of hidden |
| U.24 | ✦ **Offcut to stock with material genealogy** | M | Each offcut records the hash of the run that made it. The shelf list of real stock waits for K10.1 |
| U.25 | ✦ **Formula pattern and perforation fill:** web-width heat map, graded edge, density field, open-area ratio | M | Spacing and open area only; no airflow or heat claims until the physics packs (K10.5) |
| U.26 | ✦ **Race My Design:** multi-viewport formula race on a Studio shape, synced replay, photo finish, shared seed, verified leaderboard | M | The leaderboard needs K9.1; entries are Blueprints checked by replay |
| U.27 | **Home screen:** one point that opens into all tools, side by side or on two screens, with things carried between them | M | First step done in 0.7.24.0. PlayCED opens with it since 0.7.29.0, in one window (decided 2026-12-26). Since 0.8.3.0 Playcer holds placing, packing and space, a small "+" adds files, plugins and pages of your own, and a bar at the bottom holds what you set (decided 2026-12-26). The Studio opened in 0.8.4.0 with formulas from blocks; the Classroom has its circle and waits to be built. Since 0.8.10.0 the basket also holds notes, projects and your own tools (contract 55). **Built in 0.9.2.0:** primary blue `Home` minimize + `Resume` above renamed `Programs` pill, geometric SVG symbols in all multi-mode room pickers, and `"Circles"` view renamed to `"Radial"`. Left: a try on a real Steam Deck. The plan is [IDEAS 20](IDEAS.md#20-one-house-for-all-tools-2026-12-25-first-step-built) |
| U.28 | **Bodies, a workshop in three dimensions:** build from parts, with layers such as wind around it, on an engine of cylinders and cards | L | Zeflrur's idea of 2026-12-27 ([IDEAS 22](IDEAS.md#22-a-workshop-in-three-dimensions-2026-12-27-first-step-built)). **First step in 0.8.9.0** (contracts 50 to 54): seven kinds of parts, walls, scenery, wind, falling things, balls inside, STL. **Second step in 0.8.11.0** (contracts 56 to 58): the engine as a tool of its own, with cards of your own and help from the hardware. Left: parts and layers from plugins, after K4; balls that pour in and of several sizes; a body as a unit that is placed many times; rounding of single edges |

| U.29 | **Saved, a circle of its own:** everything you kept, made or added in one place, like News and the "+" | M | Asked for by Zeflrur on 2026-12-27. Projects, notes, runs, shapes, cards, own pages and plugins, with one search. The basket stays the quick way to what belongs to the thing in front of you, and both read the same lists (rule 6). A page cannot look into folders by itself, so files need one folder that the host offers. **Before 1.0 (Zeflrur, 2026-12-27). Done in 0.8.13.0** (contract 64): the folder, the page, its circle, the part in the basket, backups. Left: folders of your own by drag, and opening a file in the tool that is open |
| U.30 | **The engine within reach of every tool** | L | Asked for by Zeflrur on 2026-12-27. The engine is a frame for doing calculations, not one more calculator. A calculation in any tool can be opened as a card, adjusted or refined there, and the result goes back with its name and date. First the Calculator and Formula sheet, then the tools with a sweep, which wait for K4. After 1.0 unless promoted |
| U.31 | **Explained where you are** | M | Asked for by Zeflrur on 2026-12-27. A right-click offers "What is this?" beside the usual entries: a short summary from the Textbook, and from there the whole chapter. The text stands once, in `data/textbook.json`, and the summary is the `says` of its chapter (rule 6), so nothing is written twice. Also a button, because a menu may not be the only way. The first chapter to add: the engine, its cards and its degrees. **Done in 0.8.12.0** (contract 61), with two chapters on the engine. Left: words for what the Classroom and the drawing tools bring |
| U.32 | **Weather that can be trusted** | L | Zeflrur, 2026-12-27: the wind stays as an example of what the engine can carry, and as physics to experiment with. After 1.0: swirls and friction behind a body, checked against published measurements, with the range where it holds. Until then each layer says what is not in it. Heavy cases go to a stronger computer (K8.1, K10.5) |
| U.33 | **Report,** a circle of its own | L | Zeflrur, 2026-12-27: a maker for everything people want to present their work with. You choose a kind of project, and kinds are data that plugins can add. Every part can be written by you, or is filled in by plain rules from what is in Saved. Thoughts and problems: [IDEAS 23](IDEAS.md#23-report-tutorials-and-the-sheet-2026-12-27-first-step-built). Before 1.0, after the brainstorm. **First step in 0.9.0.0** (contract 70): web, report, sheet and presentation, all from the same parts. A kind is a file of data (`data/works.json`). **Decided 2026-12-28 (Q5):** keep all seven built Report ideas and organize dense output rather than dropping it. **Decided 2026-12-28 (Q6):** polish core UI consistency (switchable picker/radial room views, Recent Works) before adding more project examples. **Built in 0.9.2.0:** added multi-dimensional pattern analysis (`PLAYCED_WORK.analyze`, `work.analyze` card), layer filter pills and noise clustering in Check, Web Pattern lens, Sheet column correlations, and Save analysis to Notes. Next: a kind from a file or plugin ([IDEAS 25.4](IDEAS.md#254-maintainer-approvals-desired-changes-principle-review-and-uiworkflow-brainstorm-2026-12-28)) |
| U.34 | **Tutorials** | M | Zeflrur, 2026-12-27: each tool begins with a small window that offers a tour and what is new. The tour begins with a simple piece, unlocks more with each step, and can be left at any time. Its text is a chapter of the Textbook. Before 1.0, after the brainstorm |
| U.35 | **Sheet** | L | Zeflrur, 2026-12-27: cells that calculate, also as a part of a report. Solved from the problem, not copied from another program (IDEAS 23). **First step in 0.9.0.0** (contract 71): one formula for a column, a reason for every row that differs, a second way for every number, charts. Next: a sheet that takes a number from another one, and dates |
| U.36 | **A home screen that shows what happens** | M | Zeflrur, 2026-12-27: when a tool is added, its circle appears and finds its place in front of your eyes. Drag a circle anywhere around the middle, or from the outer ring. A new one makes the others smaller, or they keep their size and it goes outside: you choose. The shapes of the circles can be changed: hexagon, square, triangle, or one you designed. What the pointer is over glows or grows a little, like the middle. All of it is set on the home screen's own page. Thoughts: [IDEAS 24](IDEAS.md#24-show-it-do-not-hide-it-2026-12-27-home-screen-sounds-and-one-menu). Before 1.0 if possible. **Done in 0.8.15.0** (contract 66) for rings, places, shapes and the glow. Asked for on the same evening and **done in 0.8.16.0** (contracts 67 to 69): a picture of one's own with a small tool to cut and turn it, and cards that float. Left: a shape for one circle alone, and sound (U.37) |
| U.37 | **Sounds** | M | Zeflrur, 2026-12-27: for messages, mistakes, opening, closing, typing and calculating, and for people who see little or nothing. Each kind is set in one volume menu. Thoughts: [IDEAS 24](IDEAS.md#24-show-it-do-not-hide-it-2026-12-27-home-screen-sounds-and-one-menu); K10.2 has the part for screen readers. Before 1.0 if possible |
| U.38 | **One bar for what all tools share** | M-L | Zeflrur, 2026-12-27: File, View, Help, export, the engine and what is open or connected open from one bar, each as a small list, at whichever side you like. It also holds the basket and the tools, which may get another name. So there are never many bars. Hidden, it leaves small dots at the edge instead of nothing, so the basket stays in reach. Standing upright, the clock stays readable. Thoughts: [IDEAS 24](IDEAS.md#24-show-it-do-not-hide-it-2026-12-27-home-screen-sounds-and-one-menu). Before 1.0 if possible. **Since 2026-12-28** the one list belongs to U.39, and what the bar was to hold goes to the middle, the question mark and the sheet of a phone (U.40 to U.42) |
| U.39 | **One card for everything** | L | Zeflrur, 2026-12-28: every module is a card of the same make, and there is one way to run it. Several at once are set in the engine and nowhere else. Today 18 lists take something in and four ways run work. The list of what can be done (U.38) is this list. The old functions for plugins stay as thin doors. A sweep moves over only when every golden record comes out equal in every bit. ✦ A test counts the lists and ways, and the number may only fall. ✦ A new card is compared with those that are there: "We have this already". ✦ It is rehearsed on your own question before it goes in. ✦ It says what it may touch. Thoughts: [IDEAS 25](IDEAS.md#25-one-system-of-cards-2026-12-28-to-be-brainstormed-on). Before 1.0. **Added on 2026-12-28:** one make of card must not cost modularity. Every card opens to the same four sides: Read, Adjust, Audit, Feedback. Every kind comes with examples. ✦ The swap test: each kind has two examples, and one can take the place of the other ([IDEAS 25.1](IDEAS.md#251-open-cards-a-weight-you-can-see-and-one-job-through-all-tools-2026-12-28-later-that-night)). **Approved 2026-12-28 (Q8, Q9):** variants, doors, and act-cards form a traceable tree resolving to one base card, Two-Tier Card Audit Stack, `playced.handoff@1` zero-trust combiner, prompt freshness audit, and drop `?engine=v1` before 1.0 once bits match ([IDEAS 25.4](IDEAS.md#254-maintainer-approvals-desired-changes-principle-review-and-uiworkflow-brainstorm-2026-12-28)). **First step built in 0.9.2.0 (Contract 72):** `core/fdip_card.js` (`cardSchemaVersion: 1`, 8 examples, `extends`/`overrides` lineage, Two-Tier audit stack, `combineHandoffChunks`), `tools/count_paths.py` (18/4 ratchet), thin doors in bar/floats/menu/audit, and Home `Ctrl+K` finder + 4-side inspector. Left: remove old lists with U.40–U.42, migrate plugins and sweep |
| U.40 | **The middle is the main stay** | M | Zeflrur, 2026-12-28: the blue middle spreads out into the engine, the settings, a finder for pages, tools and actions, and one button that puts all screens away. Settings hold about, time, looks and the edit page of the home screen. ✦ One more press brings every screen back as it was. ✦ Settings can show only what you changed. Needs U.39. Before 1.0. **Added on 2026-12-28:** the same core stands small at the left edge of every tool, or where you put it, with engine settings, settings, about, help, basket and finder. One card in two places. What is added with "+" looks like the rest; in three dimensions it stands a little in front, and nothing else moves. **First pass built in 0.9.2.0:** `#topCorners` (`About`, `Citations`, `Help`), default `#roomPick` with geometric SVG symbols and Recent Works in chosen Home shape, optional **Radial** view, and primary blue `Home` minimize + `Resume` above `Programs` (`#dock`) |
| U.41 | **A question mark at the left** | S-M | Zeflrur, 2026-12-28: one round "?" for About and Help, so the bar at the bottom gets shorter. ✦ Drag it onto anything and it says what that is. The help itself is there (contract 61). Before 1.0. **First pass built in 0.9.2.0:** movable `#helpPin` (`edge-top`/`edge-bottom`/`corner`/`bar` with `#barHelpPin`) beside `Home`, `Programs`, and Basket; click to inspect (including same-origin iframes), click again for Help, or drag onto any control |
| U.42 | **A calm phone** | M | Zeflrur, 2026-12-28: the bar at the bottom of a phone is far too obtrusive. It becomes a handle that can be seen; pulled up, it shows the basket, quick looks, about and help, bugs, and what is new, made small. What it holds is set on the edit page. The top only says PlayCED, and pressing it opens About. ✦ The handle is a button too and says when something waits. Before 1.0. **First pass built in 0.9.2.0:** shared Wide/Slim `LAYERS` manifest (`core/fdip_bar.js`), tap-toggle `#barCue` handle (no iOS swipe-up conflict), and mobile quick bar (`#bar-quick`) |
| U.43 | **The home screen as a space with n dimensions** | L | Zeflrur, 2026-12-28: a setting in which the circles lie by their values, the first four being time, weight, energy and surrounding energy. ✦ Energy is counted in steps, not in watts. ✦ You choose which value is distance, size or glow, and circles never move by themselves. ✦ The home screen is a run of PlayCED's own engine that can be opened in Playcer. Needs U.39, which gives every card its values. Before 1.0. **Approved 2026-12-28 (Q8):** `PLAYCED_RINGS.projectFace()` built in `0.9.2.0` to project the optimal flat 2D face facing the user while keeping VR/AR `"spatial"` bones ([IDEAS 25.4](IDEAS.md#254-maintainer-approvals-desired-changes-principle-review-and-uiworkflow-brainstorm-2026-12-28)) |
| U.44 | **A prompt that carries the values, not the data** | M | Zeflrur, 2026-12-28: the text for an AI helper says what PlayCED believes in. Names, shapes and examples come from the engine when it is copied, so it does not get old. Whether a card fits is checked by the engine, whoever wrote it. Goes on from "Write it with an AI" (3.16). ✦ A card that is turned down says which principle it touches. Needs U.39. Before 1.0. **Core built in 0.9.2.0 (Contract 72):** `buildPrompt()` (`PROMPT_VERSION = 2`), `registryHash()`, and `auditPromptFreshness()` in `core/fdip_card.js` pull live kinds, touches, catalog and examples from the registry |
| U.45 | ✦ **Which PlayCED is this?** | S | After an update that was unpacked one folder too deep on 2026-12-28. `--check` says the version, whether every file belongs to it, and whether a second PlayCED lies inside. `--update FILE.zip` puts one in place, however it was packed, with a backup. **Built and hardened in 0.9.2.0:** `fdip_launcher.py --check`, `--update FILE.zip`, `--dry-run`, `--json`, startup notice, nested-copy tip, symlink/duplicate/bounded-read guards, and `tests/test_install_check.py` |
| U.46 | **Weight you can see** | M | Zeflrur, 2026-12-28: shapes press their flat faces against the screen like glass, and each new one cracks its way in; or they rest on the ground, or float. The front is flat, and the shapes also have a form for three dimensions and more, as the type of screen changes. ✦ How much the glass carries is the free memory, so a crack means something, and it heals. It starts as a plain number, because broken glass looks like a mistake. Thoughts: [IDEAS 25.1](IDEAS.md#251-open-cards-a-weight-you-can-see-and-one-job-through-all-tools-2026-12-28-later-that-night). Needs U.43. Before 1.0. **Added on 2026-12-28, 02:36:** all grounds are seen from above and heal: sand under shallow water, a field whose earth turns back to grass, a cell in a dish in three dimensions. Energy has its own marks: burning, frozen, a shock. Messages and pins leave a mark as well. Places stay, and what is touched moves as if alive. ✦ One map for all of them, and a preset is a file. ✦ A trace that has not healed is the way back. ✦ The cell divides when work runs in copies. ✦ At rest nothing is drawn ([IDEAS 25.2](IDEAS.md#252-grounds-that-heal-a-living-dish-and-frames-for-examples-2026-12-28-0236)). **Approved 2026-12-28 (Q8):** always present the optimal 2D face facing the user while keeping VR/AR bones ([IDEAS 25.4](IDEAS.md#254-maintainer-approvals-desired-changes-principle-review-and-uiworkflow-brainstorm-2026-12-28)) |
| U.47 | **One job through all tools** | L | Zeflrur, 2026-12-28: a real piece of art that he gives goes through Studio, Notes and Report: art tools, slides from a preset, a template for an advertisement, and all of it on one project page in the Studio. It proves the framework and does not have to cover every use. Before 1.0 come only the art tools this piece needs; the rest of U.15 stays after it. ✦ Pictures are tied and not copied. ✦ Whose it is goes along. ✦ Every claim of an advertisement has a number, a source, or the word opinion. Thoughts: [IDEAS 25.1](IDEAS.md#251-open-cards-a-weight-you-can-see-and-one-job-through-all-tools-2026-12-28-later-that-night). Needs U.39. Before 1.0. **First version built in 0.9.2.0 (Contract 75):** `faces/showcase.html` (`/showcase`), provenance/`claimAudit` in `core/fdip_work.js`, and `art-showcase-ad`/`art-showcase-slides` in `data/works.json`, using the in-house `"Honeycomb Emblem"` placeholder ([KI-71](KNOWN_ISSUES.md)) until personal art is added (`tests/test_art_showcase.py`) |
| U.48 | **Art tools, first step** | L | Out of U.15, moved before 1.0 on 2026-12-28 because Zeflrur makes the piece of U.47 with them: layers, a brush with color, shapes with color, rub out, a photo below, and a file that keeps all of it. Shapes, lasso, freehand, tracing and the picture tool are there already. What he misses while he works decides what comes next. Each tool is a card (U.39). Thoughts: [IDEAS 25.2](IDEAS.md#252-grounds-that-heal-a-living-dish-and-frames-for-examples-2026-12-28-0236). **First version built in 0.9.2.0, expanded in 0.9.3.0 (Contract 74):** canvas-first Studio layout matching Shapes (`faces/art.html`, left vertical tool rail, slim top dropdown menus with `More Tools` niche toggles, contextual Tool Options open/pin/float/close with paired slider+number inputs and editable 8×8 custom pattern grid), **13 `art_tool` cards** (`Brush`, `Pattern & Stamp`, `Shape`, `Pen` cubic Bezier, `Lasso` clip/fill/erase/invert/to-shape, `Gradient` linear/radial, `Text`, `Eraser`, `Photo`, plus `Symmetry`, `Morph`, `Red-Eye`, `Eyedropper`), **Tone & Color** dock (16 paired sliders, presets, Hold-to-Compare, live 2D Curve/Histogram/RGB graphs), **Animation** dock with onion skinning, **History** snapshots, and `"Honeycomb Emblem"` placeholder (`tests/test_art_showcase.py`) |
| U.49 | **The Playground gets a second side: Ideas** | M | Zeflrur, 2026-12-28: experiments and showcases, kept apart from the games. A page asks one question, has something to move, and says what is known, measured or open. The first one is his question: does the smallest container grow like the prime numbers? Everything is counted in one circle, which is 1 across, with a switch for a radius of 1. **Decided 2026-12-28 (Q11):** keep circle=1, radius=1, and container=1 on the switch, opening on circle=1 and remembering the user's choice. **First version built in 0.9.2.0 (Contract 73):** `core/fdip_ideas.js` and `faces/ideas.html` (`/ideas`), second mode of `playground` (`games` stays default), 5 theorem citations in `SOURCES.md`/`data/citations.json`, persisted `playced_ideas_unit_v1`, `tests/test_ideas.py` |
| U.50 | **Module circles** | S-M | User-creatable branching circles (`mod-*`), absent and empty at startup, built from `+` or `Edit` to hold any mix of complete faces, modes, saved files, projects, or card adjusters with `playced.module` JSON export/import and `Ctrl+K` discovery. Promoted under Rule 1 (one pure data shape in `core/fdip_house.js`) and Rule 34 (zero startup clutter until a user creates one). **Built in 0.9.2.0** ([IDEAS 25.5](IDEAS.md#255-module-circles-studio-project-symbols-and-home-vs-programs-2026-12-29)) |
| U.51 | **Prompt and attribution ledger** | S | Zero-dependency stdlib CLI (`tools/log_prompt.py`) + append-only JSON ledger (`data/prompt_log.json`) + tests (`tests/test_prompt_log.py`) logging prompts, ideas, credited AI models, outputs, and `built_on` provenance chains (`add`, `list`, `lineage`, `check`, `sync-citations --write` without touching `record.complete`). **Built in 0.9.3.0** ([IDEAS 25.6](IDEAS.md#256-canvas-first-art-studio-tone-curves-niche-tool-rail-and-prompt-ledger-2026-12-30)) |
| U.52 | **Film Studio (planned)** | XL | Multi-track timeline editor for animations, video footage, and audio: clip cut/splice/speed/pitch/EQ, quiet-section noise-profile capture & spectral buzz reduction, Art Studio tool reuse per frame, 2D motion tracking, and transitions using pure JS/Web Audio/Canvas/`MediaRecorder` (zero external deps, `playced.film`). **Spec only in `0.9.4.0`** — no implementation code yet ([IDEAS 26](IDEAS.md#26-film-studio-planned-2026-12-30)) |
| U.53 | **Art Studio Select/Taper/Typography, Full Report Sheets, Save As, Project-Wide Right-Click & Dockable Tab Tags** | L | Lasso fill band fix, `art.select` (14th `art_tool` card) for item transform + Bezier node/handle editing, drag-to-reorder left tool rail + on-screen resize handles + `resizeCanvas()`, tapered/pressure variable-width brush ribbons, `8×8`/`16×16` pattern editor, first-class Text layers, unified `PLAYCED_SAVED.saveAs()`, project-wide `PLAYCED_MENU.universalEntries()`, cross-studio copy/paste & labeled drop (Shapes ↔ Art ↔ Report), Report typography & full cell sheet (formula bar, `A1` letters, sort, `Plain`/`$`/`%`, row ops, fill down, filter, TSV copy, arrow/Tab/Enter nav), and 4-edge dockable taskbar with balanced window tab tags (`#edgeTabsTop`/`#edgeTabsBottom`, close, mute, right-click menus). **Built in 0.9.4.0** ([IDEAS 25.7](IDEAS.md#257-select--edit-tapered-strokes-typography-full-sheets-save-as-context-menus--dockable-tab-tags-2026-12-30)) |

## Tier A - Audit follow-ups

| # | Item | Size | Notes |
|---|---|---|---|
| A.3 | K3 remainder: custom stop rule in the alien suite, hot-reload leak guard (K3.2) | S-M | Done in 0.7.1.0 |

## Tier W - Wishes: one source for each thing

Items marked ✦ were brainstormed by Claude (Anthropic) on 2026-12-16 and 2026-12-17.

| # | Item | Size | Notes |
|---|---|---|---|
| W.1 | **Plugins describe themselves:** a title, a one-line summary and a feature list in `meta` | M | That one entry feeds the popup shown when a plugin is added, the hover text, the sandbox test panel and a generated plugin list in `FEATURES.md`. A plugin with no summary fails the sandbox check. Done in 0.7.4.0 |
| W.2 | **One thing, one instance:** each button, stage, hook and setting has one owner | M | Done in 0.7.7.0: the app refuses a name that is taken and the sandbox flags it. The backup engine is the agreed exception for the first release, guarded by a test |
| W.3 | **Docs that cannot go stale** | S-M | A generator with a `--check` mode, like the API surface one, so the tests fail when the lists are out of date. Done: `tools/check_docs.py` and the generators, run by the tests |
| W.4 | ✦ **Layout health line** after each sweep: overlaps, units outside, record verified | S | One checker shared by the app, the sandbox and the tests. Done in 0.7.3.0 |
| W.5 | ✦ **Engine cross-check:** run one job on the main and backup engines and show the differences | S | Lasts as long as the backup engine does. Done as a test (`test_backup_engine_stays_usable`) that runs both and compares the layouts |
| W.7 | **Cleaning sweep before 1.0:** go through the whole repository for leftovers | M | One pass, listed first and approved by the maintainer before anything is removed. Covers: text pasted from chats, unused files and functions, repeated documentation (IDEAS 16 is also copied in Tier G), old names such as "Step 2A", stale pictures, and files no test or page uses. Ideas are never dropped by it: approved text, including IDEAS 16.3, moves whole or stays. The writing rules and checks that prevent new leftovers are already in place ([rules](CONTRIBUTING.md#writing-rules-for-the-docs)) |
| W.8 | **Audit for repeated systems** | M | Asked for by Zeflrur on 2026-12-27: look for systems that exist twice and could be one, and for explanations that could point to one text. `python3 tools/find_repeats.py` makes the first list. On that day it found 56 pieces in more than one file, about 9,700 signs. The largest groups: what the three servers share (each can run alone, so it needs a file they all read), the checks of fields in Packing box and Space, and the small helper `make` in twenty files. Done already: the check that each plugin made by itself, three copies of the plugin skeleton, three of the wind's inner loop, and eleven pieces that saved a file (0.8.13.0). Before 1.0, with W.7 |

## Tier K - Microkernel & security architecture

**Goal:** a frozen, assumption-free core that accepts any geometry, solver strategy or physical constraint without core rewrites, runs untrusted community code inside strict capability boundaries, and emits one complete mathematical solution record. Tiers 2-4 below are then built as plugins on these contracts: Solve Mode (2.1) = a solver mode (K1.3), Interior Shapes (3.1) = a geometry provider (K1.2), Forces and clumping (3.2) = Adjust-stage plugins (K1.1). The hub (Tier 4) opens only after Phase K4.

**Frozen contract principles** *(note)*

1. The kernel knows only dimension `d`, opaque units and providers; all metric questions go to the active geometry.
2. Public data is plain JSON (no functions, `NaN`, `Infinity`, `-0`). The only typed-array exception is `PackBuffer` (K1.7), a derived snapshot that is never a source of truth.
3. Sign convention: positive means free slack. A pair is valid iff `clearance >= tolerance`.
4. Providers and stages are pure and deterministic: no clock, no `Math.random`; randomness only from a kernel-supplied seeded stream per plugin.
5. Plugins return patches and never mutate live state; patches are atomic.
6. Every schema carries `schemaVersion`; changes are additive, and a breaking change needs a new version plus a `migrate`.
7. Hashes are byte-exact only within one engine build; cross-engine trust comes from recompute-and-compare within epsilon.
8. Never trust a remote number the host can recompute.
9. Provenance is derived by the host from signed hashes. Badges, build names and trust labels are never claimed by plugins or blueprints.
10. Native, remote and quantum back ends are untrusted: the host revalidates every returned result in f64 and recomputes every number it can.
11. Imported documents (blocks, lessons, posts, bundles) are data: schema-validated, size-capped, hash-checked and never auto-executed.

**Pure representation principle** *(note, 2026-12-21; extends principle 4 from kernel stages to every act)*
Every act PlayCED performs is defined by a pure representation: a plain-data description of what is done, with its units, guarantees and approximations, kept apart from the code that computes it. An act is written as a short program of pure steps (explicit inputs and outputs, no hidden state, no clock, no unseeded randomness). Its cost can then be counted per step as a function of the data, and a wrong or skewed result shows at the first step that differs, as the event-log fold does.

1. **Scope.** The principle binds how PlayCED itself is developed. It cannot be imposed on community plugins, which are handled by verification (sandbox validation, host recompute, canary cases, the provenance card of IDEAS 14.1) and never by trust in their purity.
2. **Act card.** Each act has one: name and purpose; inputs and outputs with units of measure; the rule in plain text; its steps; guarantees (a bound, a conserved quantity, a determinism class of exact, seeded or analogue); assumptions and validity range; tiers ("degrees") from cheapest to fullest, with cost in operations and never in seconds; canary cases; failure codes; checked references (nothing from memory, as in 3.13). One screen at most, and only the fields that apply.
3. **Tiers.** The default is the cheapest tier that answers the question asked. The tier is declared and recorded, never chosen from machine speed. A cheaper tier is a labelled approximation with an error bound where one exists, and a device that cannot finish a tier says so with an operation estimate.
4. **Where first.** New work (the shielding model, the event log, the QUBO adapter); existing acts get a card when next touched, with no rewrite.
5. **Limits.** Pure means no hidden state. It does not mean bit-identical across engine builds (principle 7) and it does not mean true: canary cases and references keep a model honest.

### Phases K1 and K2 (done: v0.4.0 and v0.4.5)

The N-dimensional microkernel, then the Blueprint, effective-fit analyzer, event log and QUBO terms. Full tables are in [docs/history/roadmap-history.md](docs/history/roadmap-history.md); the contracts are in `docs/KERNEL_CONTRACTS.md`.

### Phase K3 - Alien-plugin stress tests and contract probes (v0.5.0)

| # | Item | Size | Deliverable and guarantee |
|---|---|---|---|
| K3.1 | **Alien-plugin regression suite** (`tests/test_kernel_alien.py`) | M | The K1 acceptance set (1D, 2D non-circular, 3D, custom stop rule, patch-returning Adjust), run on every commit; fails if a circle or 2D assumption returns |
| K3.2 | **Hot-reload leak and idempotency guard** | S | Mount, hot-reload 5 times, unmount; zero duplicate DOM nodes, orphaned timers or leaked `MutationObserver`s (also 4.2's contract test) |
| K3.3 | **One-time legacy plugin migration** | M | Move step2a/2b/2c, `tolerance_and_clumping` and `core_ui_layout` onto K1/K2, then lock `fdip_host.py` to additive, versioned API changes |
| K3.4 | **Canonicalization test vectors** | S | `tests/fixtures/` vectors that the JavaScript and Python canonicalizers must both reproduce byte for byte |
| K3.5 | **Float-parity golden** | S | Records per-pair accept/reject decisions and efficiency for the default geometry; any new epsilon or comparison form must reproduce them |

As of 2026-12-24: K3.1, K3.2, K3.4 and K3.5 are done; K3.3 is now F.4.

### Phase K4 - Zero-trust runtime and anti-evasion verification (v0.6.0)

Make bypassing static checks structurally useless at runtime. The same runner artifact and policy are used in production, CI and the sandbox, so there is no "test mode" for a plugin to detect.

| # | Item | Size | Deliverable and guarantee |
|---|---|---|---|
| K4.0 | **Declarative UI protocol** *(prerequisite)* | M | Isolated plugins send JSON UI trees (group, text, button, toggle, number, slider, select, table, chart data, progress, modal) into slots (`toolbar`, `sidebar`, `modal`, `completion-action`, with an explicit `group`). The host renders with `textContent` only, inside a host-owned frame showing the plugin name, tier badge and trust label (drawn only by host chrome, K4.5). Limits: 500 nodes, 2 KB strings, no URLs, HTML or styles (tokens only). Events return as `ui.event`. The recorded trees double as the hub's automatic "what it adds" preview |
| K4.1 | **Capability-isolated runner** | L | Host page, then a relay `<iframe sandbox="allow-scripts">` (opaque origin), then a dedicated Worker from a blob URL. A meta CSP in the relay (`default-src 'none'; script-src 'sha256-<relay>'; worker-src blob:; connect-src 'none'; img-src 'none'; style-src 'none'; frame-src 'none'; form-action 'none'; base-uri 'none'`) is inherited by the Worker, so network, string-eval and imports are blocked by the browser, not by a scan. A `MessageChannel` port is transferred at init; no other channel exists. The shim removes clock, timer, randomness, `navigator`, `screen`, storage and network globals. Fails closed: if the runner cannot be built, untrusted plugins do not load and never fall back to in-page |
| K4.2 | **AST static allow-lister (CI gate)** | M | Vendored, hash-pinned parser used only in CI. Hard rejects: `eval`, `Function`, any `.constructor` or `__proto__` access, `import`/`import()`/`importScripts`, network and storage globals, top-level `window`/`self`/`globalThis`/`this`, `with`, dynamic computed keys that are not provably numeric. Review flags (not auto-reject): long or base64-like string literals, `atob`, `String.fromCharCode` chains, opaque minification, and use of a reserved mark or badge word outside the allowed attribution phrases (`RESERVED_TERM`, K4.5). Output is a hashed `StaticReport`. Defence in depth: the runner's CSP already blocks string-eval at runtime |
| K4.3 | **Determinism and fingerprint-resistance probe** | M | Each compute plugin runs repeatedly on identical recipes while viewport, locale, timezone, user agent, device scale, CPU throttle, message-delivery jitter and wall-clock date are varied. Passes iff `hashes.result` and the outbound message transcript are byte-identical within one engine, and within epsilon across Chromium and Firefox. A shim-integrity check compares the Worker's reachable global names against a pinned allow-list |
| K4.4 | **Fuzzing, counter-bomb and clock-warp harness; `VerificationReport`** | M | Seeded, reproducible corpora: extreme inputs (`N` in 0, 1, 5000, 50000; tolerances at the extremes; dimensions 1, 2, 3, 8, 32; coincident units; degenerate containers; scales 1e-12 to 1e12; zero quaternions), mutated messages against the host validator (wrong types, oversize, deep nesting, `__proto__` keys), 200+ fresh and long-lived runs to catch count-triggered bombs, adversarial `storage.plugin` contents, and virtual time-warp of host timers. Merges K4.2-K4.4 and observed-vs-declared capabilities into a hashed `VerificationReport` that the hub pipeline (4.8) attaches to each catalog entry |
| K4.5 | **Build provenance and trust labels** | M | Brand and build identity derived by the host from signed hashes: `brand.json`, optional `branding.json`, a signed `MANIFEST.json`, a host-computed `BuildIdentity`, badge states `verified-playced` / `custom-build` / `developer-build` / `unverified-build`, tier-versus-label separation, `stamp.build`, host-drawn badges and a `RESERVED_TERM` review flag. Stage 1 (v0.4.5, unsigned) and stage 2 (v0.6.0, signing and tier gating) |

**K4.1 contract details**

- **Tiers** (assigned by the host from the bundled `MANIFEST` or hub catalog hash, never from the plugin's own claim): `official` (in-page, and only when its hash is listed in a manifest signed by an official key, see K4.5), `verified` (hub, hash-pinned, isolated), `unverified` (manual install, isolated, labelled), and `executor` (a separate user-installed class for WebGPU, WASM, server and annealer back ends; in-page or in the launcher, explicit warning, never one-click from the hub until it has its own review policy).
- **Envelope:** `{v, kind: hello/init/call/result/error/event/cancel/bye, channel, id, seq, method, params, result, error}`. Every inbound message is re-validated as plain JSON (depth, size, key denylist, no prototypes) after the browser's structured clone.
- **Handshake:** the host sends `init` (api version, instance id, code hash, granted capabilities, limits); the plugin answers `hello` with its manifest and all registrations. Registrations are accepted only inside `hello`; late registration is denied. The runner reports the hash of the bytes it executes; a mismatch kills it.
- **Capabilities** (deny by default, requested in `meta.caps`, granted by tier policy and user consent): `reg.stage`, `reg.geometry`, `reg.solver`, `reg.term`, `reg.projector`, `reg.discretizer`, `ui.declare`, `state.read.units` (neighbourhood slices or a `PackBuffer`), `state.read.meta`, `config.read`, `log.write` (rate-limited), `storage.plugin` (host-held, 64 KB quota), `compute.packbuffer`. Never grantable to isolated plugins: network, filesystem, DOM, clipboard, timers, clock, randomness, plugin-to-plugin channels, `reg.executor`.
- **Limits:** 1 MiB per message, depth 16, 64 calls in flight, 2 s default call timeout (stage-configurable up to 30 s), flood threshold 2000 messages per second. Timeout or flood terminates the runner; three strikes disable the plugin for the session. Hot reload is terminate plus respawn, so nothing can leak.
- **Hot-path rule:** isolated geometry and term providers are called only through batch methods (`clearanceBatch`, `pairEnergyBatch`). Official in-page providers keep single-pair calls.
- **Spike K4.1-S0 (before building):** prove in Chromium, Firefox, `file://` single-file builds and the Steam Deck browser that a blob Worker inside a sandboxed `srcdoc` iframe inherits the CSP, that `eval` and `fetch` are blocked, that port transfer and transferable buffers work, and that termination is immediate.
- **Residual risks (honest limits):** DNS prefetch and similar browser leaks are only partly covered by CSP; side channels such as spin-loop timing are out of scope; dormant input-keyed triggers can evade fuzzing; and no review proves harmlessness. The design layers defences rather than trusting any single check. The only data an isolated plugin can ever exfiltrate is what the host chooses to send it.

**K4.5 contract details**

- **Marks.** *PlayCED* and *FDIP Engine* are both reserved project marks, and the "Verified" family of badges is reserved to the official catalog. The code itself stays AGPL-3.0-or-later. Descriptive attribution is explicitly permitted: compliant forks may say `[Fork Name] — based on FDIP Engine`, and plugins may say `for PlayCED` or `FDIP-compatible`. The legal wording belongs in `TRADEMARK.md` (L.3; the maintainer and ideally a lawyer, since this roadmap is not legal advice). **Name forms:** the short form (logo, badge, window-title icon) is `PlayCED`. Wherever PlayCED is not just the logo or the short form, the full slogan `PlayCED - An FDIP Engine` is used. Product strings must come from one constant (`PRODUCT_NAME` plus `PRODUCT_DESCRIPTOR`).
- **Honest limits.** Software cannot stop a fork from lying; the AGPL allows modification. The design makes the honest path automatic, lets users verify a build outside the app, and ties privileges to signed hashes. Remedies for misuse of the marks are legal, not technical.
- **Files.**
  - `brand.json`: reserved marks, reserved badge words, allowed attribution phrases, display templates, official key ids.
  - `branding.json` (optional): a fork's own `name` (it must not contain a reserved mark after NFKC and confusable folding) and its source URL for L.4. This is the sanctioned fork path, so complying is the easy route.
  - `MANIFEST.json`: `{schemaVersion, product, engineVersion, kernelApi, pluginApi, build{source, commit, reproducible, bundler}, files[{path, sha256, size, role}], plugins[{id, version, sha256}], catalog{id, keyIds[]}, signature{keyId, alg:'ed25519', sig}}`, signed over its canonical JSON minus `signature`. `LICENSE` is excluded. Builds are reproducible (sorted files, LF line endings, no timestamps in hashed content) so third parties can rebuild and compare `manifestHash`.
- **`BuildIdentity`** is computed by the host and cannot be set by a plugin or a blueprint: `{schemaVersion: 1, origin{kind, source, commit}, manifestHash, catalog{id, trust}, modified, badgeState}`.
- **Tier is not label.** The tier (K4.1) controls how a plugin runs; the label is a branding claim. A locally edited bundled plugin drops from `official` to `unverified`, which means isolation (a banner-marked developer override exists). A custom catalog the user chose to trust (adding one needs a confirmation dialog showing the key fingerprint) gives its plugins the `verified` tier mechanically but the label "Custom catalog". "Verified by Security Team" is reserved to the official catalog key.
- **Blueprint.** `stamp.build` is unhashed and informational. An imported stamp is shown as a claim, because only `verify` (recompute) proves anything. `hashes.engine` is unchanged.
- **UI.** Build badges and plugin trust labels are drawn only by host chrome, from `BuildIdentity` and catalog data. Plugin-supplied strings are normalized and matched against `brand.json`; a match outside the allowed phrases raises a `RESERVED_TERM` review flag (also applied to hub listings) and is fenced inside the plugin's frame. The About dialog (1.6) shows the badge, the source link (L.4) and a `TRADEMARK.md` link.
- **Outside the app.** A pure-JS, verify-only Ed25519 runs in the host; `tools/verify_build.py` is a vendored pure-Python verifier so a user can check a download before running it. The in-app check is a UX guard that the code attests about itself, not a security boundary.
- **Phasing.** Stage 1 (v0.4.5, with K2.1): compute `manifestHash`, show `developer-build` or `unverified-build`, fill `stamp.build`. Stage 2 (v0.6.0, with K4): signing, `verified-playced`, tier gating, signed catalog. **Spike K-P0** picks the signature format (minisign, OpenSSH signatures or raw Ed25519) before stage 2.
- **Edge cases.** A bundle embeds each source in a marked region and re-hashes it at start; the manifest cannot hash itself, so its hash travels in the signature. Offline and Steam Deck use work because every check is local, and the revocation list shows "last checked". There is no phone-home.

| `badgeState` | Condition | Shown as |
|---|---|---|
| `verified-playced` | Manifest signed by an official key, every file hash matches, official catalog | `PlayCED - An FDIP Engine` plus "Verified build" |
| `custom-build` | Official manifest but a file differs, or a valid `branding.json` without an official signature | `[Fork Name] — based on FDIP Engine`, or `Custom build — based on FDIP Engine` when no name is set |
| `developer-build` | No manifest (git checkout) | `Developer build — based on FDIP Engine` |
| `unverified-build` | Manifest unsigned, signature missing or key unknown | `Unverified build — based on FDIP Engine` |

*Precedence (note):* verified first; then an official-key manifest with differences gives `custom-build`; then a valid `branding.json` gives `custom-build`; then no manifest gives `developer-build`; otherwise `unverified-build`. The reserved marks appear as a build's own name only in the verified state.

### Phase K5 - Showcase examples (`plugins/examples/`, v0.5.5)

*K5.3 has its placement stage since 0.8.0.0; K5.4 and K5.5 need one of their own. K5.6 to K5.8 are post-1.0 examples.*

Prepackaged presets that prove the contracts with real-world-shaped problems. Each example is a folder `plugins/examples/<name>/` with its plugin file(s), a `preset.json` recipe, a short `README.md` guide, and a test, and it uses the **public API only**. They can ship once K3.3 freezes the kernel; once K4 exists they also run through the K4 verification as dogfood. Engineering numbers (spacings, densities, tolerances) are **preset parameters that cite a source**, never claims from memory (see 3.13). These are layout demonstrations, not engineering sign-off tools.

| # | Item | Size | Deliverable |
|---|---|---|---|
| K5.1 | **Laser scrap nesting with keep-out holes** | M | 2D polygon geometry (convex shapes, a discrete rotation set) and a sheet container with `holes` (defects, bolt holes) and `inset` (edge margin); kerf as a positive tolerance; Fill mode; metrics: sheet utilisation and units placed; DXF export (3.6) as a stretch goal. Test: no overlaps, no unit touches a hole or margin, golden blueprint hash. Absorbs 3.8 and the scrap-sheet part of 3.16. **Done in 0.7.21.0** as the example "Brackets from a scrap sheet": it needs no code of its own, only settings, so it is an entry in `plugins/examples.js` and not a folder. The test checks the layout, the replay and the cut in place of a hash. **Since 0.8.2.0** different parts go into one box together ("Packing box", contract 41). Left: several layers, boxes that are not rectangles, areas to keep free, a notch for a finger beside each hole |
| K5.2 | **Anisotropic turbine wake arrays** | M | 2D wake-ellipse geometry: required spacing is larger along the wind axis than across it, with wind direction taken from `orientation`; asymmetric physics resolved conservatively (`min` of both directions); lease polygon with exclusion holes; Fill mode; metric: turbines placed and spacing efficiency. No yield or wake-deficit model, and spacing multiples are cited preset parameters. **Done in 0.7.21.0** as the example "A wind farm at sea": the room of one turbine is a drawn ellipse, half as long and wide as the spacing asks on each side, so no new geometry is needed |
| K5.3 | **3D sintering Z-slices** | M | 3D geometry (balls, optionally ellipsoids) in a cylinder or box build volume with a floor and a directional settle (gravity-style Adjust plugin until 3.2 lands); a `z-slice` `ViewProjector` with a slider using `geometry.section`, a top-down `shadow` view, and a declarative chart of density per slice. Compare against sourced reference densities. **Done in 0.8.0.0** as the room "Space" (contract 40): box, tube and ball, poured in with a floor, a cut at any height, the view from above and the share of each height. Balls of one size only; ellipsoids stay optional |
| K5.4 | **4D space-time drone corridors** | M | 4D geometry `[x, y, z, t]`; units are reservation bubbles with spatial and temporal separation, the temporal axis weighted to length-equivalents; corridor container with space-time `holes` (no-fly zones with time windows); `time-slice` and `x-t` projectors; Fill mode counts conflict-free reservations. A slot-allocation demo, not flight dynamics Stretch, not required: a closest-approach table for pairs of movers (IDEAS 12.3). |
| K5.5 | **N-D quasicrystal codebooks** | M | Dimensions 5 to 12 (cap 32), ball-in-box or torus container, a quasi-periodic Weyl-style seed formula versus random and lattice baselines; `logMeasure` for density at high `d`; metrics: minimum distance, density, neighbour counts. Showcases `PackBuffer` and `BatchExecutor` for the O(N squared) checks. Reference values from a sourced data file; makes no claim of beating known codes |
| K5.6 | **Garden planner** (a later example, not part of row 12) | M | Variables for expected growth, good and bad plant neighbours, and watering, to show the engine as a calculator and design platform Shade-hours map from solar geometry (IDEAS 14). |
| K5.7 | ✦ **Two-joint arm: workspace and configuration-space twin view** (post-1.0) | M | A torus geometry plugin; obstacles become blobs; dragging either side moves the other |
| K5.8 | ✦ **Wire and hose planner** (post-1.0) | M | Chain packing (3.18) in real units, with bend-radius and clearance limits |

*Shared acceptance:* each example loads in the Lite Sandbox mock, produces a Blueprint whose recipe hash is stable, passes `verify` in both modes, and ships a headless run recipe for the launcher.

### Phase K6 - Polyglot server and quantum bridge (v0.7.0)

Lets high-performance servers and quantum hardware run plugins in their native languages (Python, Rust, C++, CUDA, Qiskit or OpenQASM wrappers) over the `fdip-bridge@1` protocol (spec: K1.9), consuming `PackBuffer`, `BatchJob` JSON or `QUBOProblem` and returning results that the host validates in f64. In-browser accelerators (inline, Worker, WebGPU) stay in the K4.1 `executor` class and do not use the bridge. Roles S and Q ship first because they are far cheaper to build than a full native executor.

| # | Item | Size | Deliverable and guarantee |
|---|---|---|---|
| K6.1 | **Launcher broker and `bridge.json`** | L | The launcher is the broker, because a browser cannot spawn processes. Routes under `/bridge/v1/`, a per-session bearer token for the browser-to-launcher hop, argv-only launch (no shell) with an allow-listed environment, timeouts and kill on cancel, `fallback: 'inline'` or `'fail'`. Endpoints exist only in a user-edited local `bridge.json`, never from the hub, each with consent bound to a hash of its config entry; nothing auto-starts. Loopback by default; a remote endpoint needs an allowlist plus per-run consent ("your layout leaves this machine"). Unavailable to standalone `file://` builds, because the servers reject foreign origins |
| K6.2 | **Reference Role S endpoint** (pure stdlib Python) | M | `settle.run` over a `PackBuffer` (returns a delta or `Patch`) and batch clearance. Serves as the template for Rust and C++ authors The template's `hello` includes the provenance card (contracts 9.4), so authors of physics endpoints start from the right shape. |
| K6.3 | **Reference Role Q endpoint** | M | `qubo.solve` with an exact brute-force solver for small problems and simulated annealing. Qiskit and OpenQASM adapters are documented as optional dev-only dependencies, and cloud or API keys stay in the endpoint's environment, never in the browser or a Blueprint Its reference use includes the surrogate-then-truth workflow (IDEAS 14.3): the endpoint solves, the host recomputes energies in f64. |
| K6.4 | **Conformance suite** (`tests/conformance/` runner) | M | Runs the K1.9 vectors against any endpoint and writes a hashed `ConformanceReport`. A pass earns the self-run label `conformant`, never "Verified" Includes a provenance-shape vector: an endpoint declaring `domain: 'physics'` without a valid card is rejected. |
| K6.5 | **Role E native executor** *(stretch)* | L | A native port of the default geometry and stack: `supports.stack` declares which JS `codeHash`es it ports, and an unsupported entry returns `UNSUPPORTED_STACK` so the host can fall back to `InlineExecutor`. Must pass the conformance vectors first |

**K6 contract details**

- **Roles.** S receives a `PackBuffer` plus terms and returns a delta or `Patch`. E receives a `BatchJob` and streams `AttemptResult`s. Q receives a `QUBOProblem` plus `{shots, timeLimitMs, seed?}` and returns `QuboSamples` (bitstrings, energies, occurrences, solver kind and backend).
- **Host validation.** S: `unpack` to an atomic Patch, fixed rows untouched, a displacement cap, Validate in f64. E: revalidate units, recompute metrics and `unitsHash`. Q: recompute each sample's energy from `Q` in f64 (annealer coefficient precision then affects quality, never correctness), `decodeQUBO` with optional repair, Validate.
- **Provenance.** `AttemptResult.executor` gains `transport`, `language`, `hardware?` and `deterministic`; the recipe records `config.executor`. A non-deterministic source makes `verify(recompute)` return `NONREPRODUCIBLE_SOURCE`; fold-verify and revalidation still apply.
- **Physics provenance (additive, 2026-12-17).** An endpoint that declares `domain: 'physics'` in `hello` carries a provenance card: equations, assumptions, validity ranges, method, cited references, `deterministic` and canary cases. The host shows the fixed label *analysis model, not engineering certification*, recomputes the canary cases and cheap invariants in f64, and rejects an endpoint without a valid card. The six domain packs are K10.5, after 1.0. Contract: section 9.4.
- **Trust.** Endpoints are native code outside any sandbox, so this is the highest-privilege feature. No OS sandbox is promised; containers or `bwrap` are documented as the user's choice.
- *Acceptance:* reference endpoints pass conformance; the host rejects an endpoint that returns inflated metrics, overlapping units, `NaN`, an oversized frame or a wrong protocol version; QUBO energies are always host-recomputed; a non-deterministic run blocks recompute-verify.

### Phase K7 - Visual block builder, math atlas, axiom sweep and classroom (v0.8.0)

A visual builder for geometry, solver and projector rules that compiles an auditable JSON IR (`fdip.blocks`) into ordinary isolated plugins. Blocks are a small pure language with no I/O ops, so strangers can share IR instead of JavaScript. It depends on K1, K2 and K4 because it compiles to them. Contracts: `docs/KERNEL_CONTRACTS.md` sections 14 and 15. **Spike K7-S0** measures a 400 to 500 node SVG graph on the Steam Deck browser before the editor is built.

| # | Item | Size | Deliverable and guarantee |
|---|---|---|---|
| K7.1 | **`fdip.blocks` IR: schema, validator, hashing** | M | SSA node list, typed ports, content-addressed macros (a cycle is unrepresentable, so recursion is impossible), `portability` tier derived from the ops used, canonical form and hash, structural caps, read-only text view. Reserves a dimension annotation on `num` for K10.4 |
| K7.2 | **Op table, type checker, cost model** | M | One table `{name, in, out, tier, js, deriv, cost, domain}` drives the palette, checker, compiler, AD and docs. Op tiers Exact / Portable / Native; no `while` (literal-bounded `iter` and `fold` only); domain-guard blocks; `PI`, `TAU` and `PHI` as exact literals (the 0.3.1 formula engine's lowercase `pi`, `tau`, `phi` stay valid in `js-legacy` formulas); `algebra.mul` over structure-constants tables |
| K7.3 | **Compiler and forward-mode AD** | L | Host-side deterministic template emitter (macro calls become functions, specialized to `dim` and static params). Emits the batch forms isolated plugins need and derives `clearanceGradient`, `containerGradient` and `pairGradient`. Output passes the K4.2 gate by construction; the compiler version is part of `hashes.engine` |
| K7.4 | **Tap-first SVG editor** | L | An `official` plugin in `openPluginModal`: vanilla SVG regenerated from the IR, automatic layout, tap-to-wire, "Make block" with inferred typed ports, macro drill-down with a breadcrumb, undo snapshots. No external library. **First step in 0.8.4.0:** formulas as blocks in the Studio (contract 44), on the engine's own formula tree. The graph editor for whole rules comes with K7.1 to K7.3 |
| K7.5 | **Live probes** | S-M | The kernel's registration probes (symmetry, finiteness, gradient check, bounds soundness, scale law) re-run while you edit, with a light per root |
| K7.6 | **Auto-projector** | M | Generates a `ViewProjector` from `section` and `shadow` roots with a slider per hidden axis above 3D. Parity and branch-cut views use the approved optional `Primitive.tag` |
| K7.7 | **Math and real-world atlas (`fdip.atlas@1`)** | M | Data-only presets (IR, sliders and an analogy note with citations) for split-complex `j*j = +1`, Cayley-Dickson algebras, nested fibre bundles, fractional (Hausdorff-style) dimension, multifractals and branch-cut parity. Each has a golden check against a hand-written reference rule |
| K7.8 | **Axiom-sweep solver mode** | M-L | A `SolverMode` that sweeps structure-constants entries or metric signatures; each sweep point is one `AttemptSpec`, so it rides `BatchExecutor` and stays reproducible. Invariant probes report which classical laws break (commutativity, associativity, triangle inequality, parity), plus heuristic structure estimates |
| K7.9 | **Lesson builder and player (`fdip.lesson@1`)** | L | Offline authoring and course-player plugin, **separate from the community forum**. Teachers record milestones (Blueprint, blocks, locked or guided projector controls, markdown) into portable `.playced-lesson.json` bundles. Auto-grading uses `Blueprint.verify` and host-recomputed metrics. Absorbs the authoring side of 3.14 |
| K7.10 | **Game builder** | M | Asked for by Zeflrur on 2026-12-26, details in a later brainstorm. Lay out a level, set the goal and give it to a friend: a file with numbers and formulas, no code. Stands beside the block coder in the Studio, and its games are played in the Playground. **First step in 0.8.6.0:** the Playground with "Make room", its levels in `data/games.json` (contract 47) |
| K7.11 | **Studio for tools and faces** | L | Zeflrur's idea of 2026-12-26, much later: build code, modules and the look of tools and faces in the Studio, not only formulas. Waits for K7.1 to K7.4, the parts of a face (F.3) and the isolated runtime (K4) |

**Decided by the maintainer, 2026-12-24,** on the condition that no block restricts another: anyone can add a block of a different kind and switch the first one off (Tier F, rule 5).

- The rule checker reports what it found, how it checked and an example, not only true or false. It reports; it does not stop anyone from adding a different checker.
- The built-in blocks refuse unit-of-measure labels until those are really checked (K10.4), so nobody relies on them by mistake. An added block that does check them may accept them.
- An operation's name never changes meaning. A better version gets a new name and stands beside the old one, so blocks already made keep working.

**K7 contract details**

- **Safety principle.** The op set has no I/O, so IR from anyone is data. It is validated, compiled locally and run in the isolated runner. Recompute-verify of an IR-only recipe may run without the `js-legacy` confirmation.
- **Static guards.** Cycles, size bombs, unknown ops, non-finite literals and unbounded loops are rejected before any execution. No reassociation or algebraic rewriting. Constant folding is limited to Exact ops. `sqrt`, `div` and `log` need domain guards. Output ports are finiteness-checked at run time.
- **Atlas rules.** Presets are data only. Real-world analogies are labelled as analogies, with a caveat, and any numeric claim needs a cited source (the 3.13 rule).
- **Sweep rules.** Probe samples come from the seeded stream for `(seed, pointIndex)`; `lawTolerance` is relative to operand scale so float noise is not reported as a broken law; structure results are "candidates", never claimed as quasicrystals.
- **Lesson rules.** A lesson is data: no network fetch, no upload, restricted markdown rendered as text, no SVG assets. A signature reads "signed by key `<fingerprint>`", never "Verified". Grading order: fold-verify always; recompute only for IR-only recipes and official hash-matched plugins; metrics recomputed from submitted units.
- **Classroom versus forum.** Different document kinds, importers and trust roots. The forum never grades; the classroom never uses the network. LAN classroom sync would listen beyond loopback, so it is an exception to the 127.0.0.1-only rule and was **approved 2026-12-05** as an opt-in exception (off by default); its design is still to be written.
- *Acceptance:* the K5 wake geometry rebuilt from blocks gives the same `resultHash` as the hand-written plugin; a hostile-IR corpus is rejected statically; the same IR gives the same bytes and `codeHash` across runs (and across engines for exact and portable IR); AD passes the gradient check on every atlas entry; all atlas golden checks pass; a tampered Blueprint fails lesson fold-verify and forged metrics are ignored; the editor handles 400 nodes within a frame-time budget measured on the Steam Deck (the number is recorded, not assumed).

### Phase K8 - Distributed scheduler and thin-client display (v0.9.0)

Contracts: `docs/KERNEL_CONTRACTS.md` section 16. Depends on K1.6, K2.4 and K6.

| # | Item | Size | Deliverable and guarantee |
|---|---|---|---|
| K8.1 | **Hardware-aware priority and preemption scheduler** | L | Extends `BatchExecutor` and `fdip-bridge@1`: `NodeCapabilities` in `hello` (self-reported hints) plus coordinator-measured latency and throughput, `ScheduledJob`, priority classes with aging, and checkpoint preempt and resume from event-log checkpoints with epoch fencing. Results never depend on routing. Optional cross-check on k extra nodes. A small version inside one browser works since 0.8.9.0 (contract 51): cards, wheels, and a counter wheel that has to agree. Since 0.8.11.0 it shares work out to helpers, machine code and the graphics chip, and measures what helps on this computer (contract 56). Since 0.8.11.1 a card declares its cost and a long one asks (contract 59). **Direction from Zeflrur (2026-12-27):** a small device can be the screen for results of work that is put into, or scheduled on, a stronger one, up to groups of graphics chips and quantum computers. Whatever changes in the engine keeps to that: a question is plain data, its cost is declared, and the result is checked here |
| K8.2 | **Headless compute and thin-client display** | L | `--headless-stream`: heavy computation and the projector run on a remote host; the viewer receives authenticated, bandwidth-adaptive `fdip-stream@1` frames (key and delta `Scene` data, frames at most 256 KB) over NDJSON-over-HTTP. Viewer-only by default. The same frames can be produced from an `EventLog`, so `seek` works on recorded runs |

**K8 contract details**

- **Routing independence.** Attempt rng derives from `(baseSeed, index)` and handlers are stateless, so a resumed or re-routed attempt ends with the same `unitsHash` as an uninterrupted one. This is a conformance vector. Plugins that keep state declare `meta.stateful` and make their jobs non-preemptible.
- **Capabilities are hints.** A node's self-reported profile is never trusted; the coordinator calibrates it, and a node that fails host revalidation is dropped for the session.
- **Bandwidth is the real limit.** 256 KB at 60 fps is about 15 MB/s (roughly 123 Mbit/s), so the frame cap is a ceiling. The server adapts fps, delta frames, quantized coordinates and level of detail to the viewer's bitrate, and any reduced-detail frame is marked.
- **Runtime.** The kernel is JavaScript, so a headless host needs Node or a headless Chromium. It is an optional dependency of server nodes only; the core app stays zero-dependency.
- **Security.** Non-loopback listening is an exception to the 127.0.0.1-only rule: opt-in (`--listen`), random scoped tokens (`view` and `control`), Host and Origin checks, rate limits, and an SSH tunnel or TLS proxy recommended beyond a trusted LAN. The viewer validates every frame as untrusted data. Controls are limited to the projector's declared controls plus pause and seek.
- *Acceptance:* interrupted-then-resumed equals uninterrupted; a stale-epoch result is discarded; a lying node is rejected by revalidation; the viewer survives malformed, oversized and out-of-order frames; the stream cannot change a Blueprint.

### Phase K9 - Community exchange (v0.9.0)

Contracts: `docs/KERNEL_CONTRACTS.md` section 17. **Separate from the classroom (K7.9).**

| # | Item | Size | Deliverable and guarantee |
|---|---|---|---|
| K9.1 | **Community exchange (`fdip.post@1`, `fdip.index`)** | M | Git-backed or static signed JSON indexes plus links to GitHub Discussions (4.6) for sharing Blueprints, `fdip.blocks` IR, lessons and atlas entries. Read-mostly: no accounts and no uploads in the app. One-click import is `mode: 'view'`, hash-checked against the index, and runs no JavaScript. IR runs only after an explicit "Run" using the local compiler. Labelled `Community` and "signed by key", never "Verified". Subscribing to an index is a user action with a fingerprint confirmation |

### Phase K10 - Builder for the world (v1.1.0 and later, candidates)

Six additions that extend existing rows. Only the accessibility baseline is proposed for the v1.0.0 gate.

| # | Item | Size | Deliverable and guarantee |
|---|---|---|---|
| K10.1 | **Material and stock library (`fdip.materials@1`)** | M | Extends 3.9. Data files of stock sheet and bar sizes, kerf per process, edge margins, grain-direction rules (an allowed `orientation` set) and unit systems (mm and inches). Every value cites a source (3.13 rule). Output: cut list, utilisation report and scrap map; DXF and SVG export (3.5, 3.6). Builds on K5.1 |
| K10.2 | **Accessibility and sonification** | M | Stage 1 (proposed for the v1.0.0 gate): a text description of any `Scene` for screen readers (`aria-live`) and keyboard-navigable unit inspection. Stage 2: `fdip.sonify@1`, a declarative `Scene`-to-audio-score mapping played by the host's Web Audio, so higher-dimensional slices can be swept as pitch or time. Needs no new capability because the host does the playing. Promotes the Tier 6 "sound or art" idea |
| K10.3 | **Reproducible research bundle (`fdip.bundle@1`)** | M | A canonical-order bundle of Blueprint(s), `fdip.blocks` IR, plugin hashes, the `MANIFEST` hash, event log, `CITATION.cff`, license and verify instructions, ready for a repository such as Zenodo to mint a DOI (the repository mints it, not us). Extends 4.12 from the project to individual results |
| K10.4 | **Units-of-measure analysis** | M | Stage 2 of the reserved `num` dimension annotation in K7.1: static dimensional checking catches mixing metres and seconds, which matters for space-time axes (`Axis.unit` already exists) and for teaching |
| K10.5 | ✦ **Local physics domain packs** | L | Six packs from IDEAS 14: acoustic and RF arrays, thermal hotspots, granular settling, solar and optical shading, magnetic and electrostatic fields, structural lightening holes. Staged: a built-in analytic tier first (no bridge, pure maths, with canary cases), then bridge solvers over `fdip-bridge@1` on 127.0.0.1 with fallback to the built-in tier. Each pack ships a provenance card, canaries, presets and a failure playground. Extends the Tier 6 domain packs. A first act of this kind is the wind in Bodies (0.8.9.0, contract 52): ideal air, held against the known answer for a ball |
| K10.6 | ✦ **Shielding and line of sight** (promoted by the maintainer 2026-12-24) | L | A seventh domain beside K10.5, from [IDEAS](IDEAS.md) 19: exact open angles, the worst straight-line gap and baffle picking, as a built-in tool with a provenance card and canary cases. First versions of the exact calculators are in `experiments/shielding/`. A wave simulation matched the exact answer for solid discs within 10% in a trial on 2026-12-24 (not independently reviewed); the wave picture ships with those checks as permanent tests. Fixed label: *toy geometric model, not a shielding prediction* |

## Tier 1 - Rendering foundation

Everything later (Solve Mode, non-circle units, README screenshots) is drawn by this code, so it comes first.

| # | Item | Size | Notes |
|---|---|---|---|
| 1.3 | **Replay from the final solved coordinates.** Read post-snap, post-clumping `(x, y, r)`; show measured distance/angle next to the formula; Gen 1+ speed slider and "Jump to Gen 1+" | M | Today the readout labels measured values with the formula text |
| 1.4 | **UI cleanup.** Merge `ui_drawer_toggle` into `core_ui_layout`; explicit button groups (`addToolbarButton(label, fn, {group})`) instead of label matching; dock Spacing & Compaction in the sidebar; remove "Step 2A/2B/2C/3" wording from user text | M | Done in 0.7.7.0. The file names `step2a_results.js` and so on stay, because other things refer to them |

Scheduled: the rest of 1.3 is in U.4; 1.4 is in F.4.

## Tier 2 - Solve Mode, calibration, structure

### 2.1 Solve Mode: what do you want the engine to solve for? (L, four phases)

Today `R` (container size), `r0` (unit size) and `N` (unit count) are typed in independently. Solve Mode lets you fix some and have the engine answer the third, using whichever growth algorithm(s) you select:

| Mode | You set | The engine finds |
|---|---|---|
| **Manual** (today's behaviour, stays the default) | `R`, `r0`, `N` | The layout, and how well it packs |
| **Fill container** | container shape + `R`, `r0` | The **most units** that fit |
| **Fit units** | `N`, `r0`, container shape | The **smallest container** that holds them |

| Phase | Deliverable | Notes |
|---|---|---|
| A | Mode selector; `solveMode` in `getConfig()`; **Fill container** for any container: place until saturated (stop after a run of consecutive rejected placements, not at a fixed N); report "N achieved" in results and ledger | Smallest useful slice |
| B | **Fit units, circle container.** Place N units without a boundary, report the smallest enclosing circle (first about the seed, later the true minimum enclosing circle) | The host already computes `R_eff` in unbounded mode |
| C | **Fit units, hexagon / square / custom polygon.** Closed-form minimal scale for the formula's layout, then iterative refinement that re-places units against the boundary and binary-searches the size | Old "Shrink-Wrap" item |
| D | **Compare algorithms in the chosen mode** ✦: run every selected growth pattern and rank them ("smallest container for N = 60", "most units in R = 160") | Done in 0.7.0.0 as [sweep sets](FEATURES.md#sweep-sets), in every solve mode |

Both modes respect signed tolerance and clumping; the ledger records mode, free variable and result. *After v0.4.0 each mode is a `registerSolverMode` plugin, not core code.* Fit requires the container kind's `scale` (and `enclose` for enclose mode); holes keep their absolute size when a container is scaled.

### Other Tier 2 items

| # | Item | Size | Notes |
|---|---|---|---|
| 2.2 | `r_theo_calibrator.js`: N- and radius-scaled boundary offset + tuner slider (see note below) | M | Done in 0.7.1.0 as a proven limit in the host, without a slider |
| 2.3 | `attempt_inspector.js`: clickable viewport cards and log rows, Quick-Inspect popup, expandable diagnostics | M-L | |
| 2.4 | `core_modules/` (built into the host) vs `plugins/` (community only) split | M | |
| 2.5 | `plugin_dropzone.js`: drag-and-drop `.js` importer that runs the validate/dry-run contract first; retire the copy/paste "Software Updater". Manual installs stay available but are always labelled **unverified** | S-M | |
| 2.6 | Launcher: headless sweep polish (progress, CSV/JSON export) sharing one solver with the tests | M | It runs on the engine and exports JSON. The second solver in Python is gone since 0.8.12.0 (KI-5). Left: progress and CSV |
| 2.7 | Sandbox: explicit `@requires` / `@order` headers instead of alphabetical load order ✦ | S | |

### R_theo note

`R_theo = r0 * (sqrt(N / eta_ideal) + 0.5)`. Against best-known circle-in-circle packings from memory (**verify at packomania.com**):

| N | Formula (c = 0.5) | Best known R/r | Implied offset |
|---|---|---|---|
| 7 | 3.278 | 3.000 | 0.22 |
| 19 | 5.077 | 4.864 | 0.29 |
| 37 | 6.887 | 6.759 | 0.37 |

(Update 0.3.0: a second, bigger cause of an exaggerated ring was found and fixed: the formula was given every unit including tiny Gen-1 fillers; it now uses the area-equivalent count of full-size units.) The fixed +0.5 overshoots at small N, so the ring is not a true minimum, and the right offset grows slowly with N. Solve Mode Fit (2.1 B) will give an actual measured minimum to calibrate against.

(Update 0.7.1.0: settled another way. The ring is now a proven limit, so there is no offset to calibrate and no slider. For counts up to 14 and for 19 it uses the packings proven best; above that, Oler's inequality (1961). It uses the spacing the layout really has, so it also holds with overlap or a gap. The table above is history.)

Scheduled: 2.1 phases A to C work since 0.5.0 (C by scaling the outline); D is done (0.7.0.0). 2.2 is done (0.7.1.0). 2.4 is in F.4. 2.6 is in F.2.

## Tier 3 - Geometry, forces, export, host features

| # | Item | Size | Notes |
|---|---|---|---|
| 3.1 | `interior_shapes.js`: hexagons, squares, capsules, ellipses via SAT / Minkowski clearance | L | Done in 0.7.19.0 and 0.7.20.0 as `core/fdip_shapes.js`, a `registerGeometry` provider (K1.2), with shapes you draw. Ellipses can be drawn, but have no size fields of their own; K5.1 is the first example |
| 3.2 | **Forces & contact model** (`external_forces.js`) ✦ as Adjust-stage plugins (K1.1) and K2.3 constraint terms: forces *propose* movement, one contact solver *enforces* the signed-tolerance rule, so clumping becomes the "inward gravity" force and every force is overlap-safe. Includes directional gravity, attraction/repulsion points, boundary push, anchor bias, force presets ("settle like sand", "pack toward a corner") | M-L | Design note in IDEAS.md section 1. Clumping pulls only inward today; other directions belong here. The gap fill already runs after the last force, or after every one (0.6.6.0) |
| 3.3 | **Soft contact option** ✦: units may compress with a stiffness setting instead of a hard stop (canopies, foam, cells); off by default | M | After 3.2 |
| 3.4 | **Shake / anneal** ✦: small seeded jostle with cooling to escape jammed layouts; reproducible | M | After 3.2 |
| 3.7 | **Interactive HTML export** ✦: one self-contained file with the final layout and slow-motion replay, no server needed | M | Teaching, forum posts, papers |
| 3.9 | **Product presets** ✦: coins, washers, bottle caps, pipes, rods | M | Real sizes, the edge margin and the kerf are done. Extended by K10.1 (sourced material and stock library) |
| 3.10 | **Robustness score** ✦: jitter sizes/positions by +/- x % many times and report how efficiency degrades | M | Tells engineers if a layout survives real tolerances |
| 3.11 | **Undo and redo** ✦ | S | Compare (0.6.8.0) and keeping runs through a reload (0.7.10.0) are done; "Use settings" in the run history is the large step back |
| 3.12 | **Auto-Discover formulas** ✦: built-in optimiser (random search, then evolutionary) tunes a formula's constants for a given container and N; runs headless from the launcher | M-L | Possible genuinely new results |
| 3.14 | **Teaching mode** ✦: guided tour, annotated "why does efficiency jump around (sawtooth)?", classroom experiments, printable handouts | M | Authoring and playback delivered by K7.9; the guided-tour content ships as built-in lessons. **First step in 0.8.7.0:** the Textbook (contract 48) has walks with "Show me", the sawtooth as a figure that moves, and questions with answers. Handouts and assignments stay with K7.9 |
| 3.15 | `workstation_mode.js`: Steam Deck vs ultrawide defaults; hotkeys (Space run/pause, Esc close, 1-9 inspect attempt) plus **gamepad navigation, colour-blind-safe palettes, large-text mode, shipped Steam Input profile** ✦ | M | |
| 3.16 | **`docs/PLUGIN_AUTHORING.md`** ✦: API reference + skeleton + sandbox rules + copy-paste prompt so anyone can use any AI assistant to write a valid plugin | S | The examples part is **absorbed by Phase K5**; the RF guard-band preset stays a Tier 6 domain pack. **Done in 0.8.12.0**, with one line about every function and "Write it with an AI" in the sandbox |
| 3.17 | **ABSORBED by K2.1** - `schemaVersion` in stored/exported blueprints; reproducibility stamp (engine version + all parameters) in every export ✦ | S | Delivered through the Blueprint `recipe` and `stamp` |
| 3.18 | ✦ **Chain and path packing:** transition rules (step length, turn, bend radius, clearance), a why-blocked breakdown, "what would it take" thresholds | L | IDEAS 12.3. Budgets count steps, never seconds; stuck is an answer, not a hang |
| 3.19 | ✦ **Overlays:** curvature comb, strain margin (a labelled textbook estimate), clearance halos, search-grid view | M | Uses `Primitive.tag` (contracts 18.4) with a pattern as well as colour |
| 3.20 | ✦ **Hand edits as recorded events:** firmness switch per rule, pin and push, keep as a rule, branches | M | Row 11. Edits stay verifiable; stale pins are flagged (IDEAS 12.5); branches are the run history of U.14 |
| 3.21 | ✦ **Minimum-move transitions and stickiness** between keyframes, a closest-approach table for straight-line movers, wrap-around geometries as plugins | M-L | IDEAS 12.3 |
| 3.22 | ✦ **Flow settle set:** editable vector-field settle, tilt and friction, slide round obstacles, even-out relax | M | Adjust stages under 3.2, recorded as patches so replay is exact |

Scheduled: 3.20 is in row 11. 3.2 to 3.4 and 3.18 to 3.22 are approved and ordered (3.2 and 3.22, then 3.18 and 3.19, then 3.21) but not time-boxed, and are After 1.0. 3.1 is in U.7 (3.8 is done); 3.5, 3.6, 3.9 (units and kerf) and 3.13 are in U.6; 3.11 is in U.5; palettes and large text from 3.15 are in U.8.

## Tier 4 - Trusted community platform (maintainer's design)

**Prerequisite: Phase K4 (isolated runtime, AST gate, fuzzing) before the hub opens.** 4.1-4.2 below overlap K1.5, K3.2 and K4.2 and are implemented through them.

**Principle: the hub never serves unverified code.** Nothing a stranger posts reaches the one-click download list until it has been reviewed and tested away from users' machines. Manual installs (drag-and-drop, 2.5) remain possible but sit outside the hub and are always labelled **unverified, install at your own risk**.

### How a plugin gets into the hub

1. **Submit.** The author posts the plugin in the community forum (or opens a pull request) with a description, tags and screenshots.
2. **Automated checks.** The Lite Sandbox contract tests run (mounting twice adds nothing twice, hot-reload safe, no leaked timers/observers, handles empty and huge data), plus a static permission scan (`fetch`, `XMLHttpRequest`, `eval`, `new Function`, `import()`, cookies, `window.open`, storage use).
3. **Throwaway virtual environment.** The plugin runs in a disposable machine (for example a CI runner) in a headless browser **with the network blocked**, driving the host through its API while recording what it does: buttons and popups it adds, hooks it registers, storage it touches, network attempts, errors, time and memory. The environment is destroyed afterwards.
4. **Human review.** Security reviewers read the code and the recorded report. At least two sign off; nobody reviews their own plugin.
5. **Pin and publish.** The approved version is pinned by **SHA-256 hash** and added to the catalog. **Any change to the code is a new version and starts again at step 2**; a badge belongs to one exact hash.
6. **Revocation.** If something harmful is found later, the version goes on a revocation list; the launcher checks it and disables the plugin on the user's next start, with an explanation.

### What users see before installing

- **Preview of what it adds** (generated automatically in step 3, not written by the author): list of toolbar buttons / popups / hooks / formulas, "before and after" screenshots or a short capture, the permissions it uses in plain language, and a diff against the previous verified version.
- The author's description, license, tags and compatibility (plugin API version).

### Badges and tags

| Badge | Meaning |
|---|---|
| **Verified by Security Team** | Passed steps 2-4 for this exact hash; shows reviewers and date |
| **Official** | Maintained in the main repository |
| **Custom catalog** | Listed by a catalog the user chose to trust; never shown as Verified by Security Team |
| **Popular** | Community votes / stars; no tracking (an opt-in anonymous install counter may come later) |
| **Community group tags** | Education, RF/Antenna, Maker/Nesting, Agroforestry, Research, Accessibility... |
| **Compatible / Needs update** | Matches the current plugin API version or not |
| **Revoked** | Withdrawn; will be disabled |

### Foundations (small, protect everything after)

| # | Item | Size | Notes |
|---|---|---|---|
| 4.1 | **Plugin API versioning** ✦: `FDIP.apiVersion`, `meta.api`, written deprecation policy | S-M | Otherwise one core change silently breaks every community plugin. **Done in 0.8.12.0** (contract 62). The number is 1. **Decided 2026-12-28 (Q2):** 1-year deprecation window from the day `FDIP.apiVersion` becomes 2, with `"Leaving"` notices in `API_SURFACE.md` |
| 4.2 | **Sandbox contract tests + permission scanner** ✦ | M | The duplicate-button bugs fixed in 0.2.0 are what this catches |
| 4.3 | **Safe expression evaluator in the browser** ✦ (no `new Function`), compile once and reuse | M | Required before sharing formulas. The language is `fdip-expr@1`, the only seed language that may auto-run from an imported blueprint. Evaluator done in 0.7.8.0 and used for every formula that JavaScript reads the same way. **Decided 2026-12-27:** an opened run is audited at once, by ways that run nothing from the file (contract 65); working it out again still asks when its formula is code |
| 4.4 | **Recipes + Verify** ✦: one text string describes a run; a button recomputes and confirms the claimed efficiency | S-M | Trust by recomputation; the recipe is the Blueprint `recipe` hash and Verify uses `recompute` mode |
| 4.5 | **Report a problem / copy diagnostics** ✦ (launcher + host) pre-filling a forum post or issue with version, OS, plugin list and last error, reviewed by the user first; "Share to Gallery". Also for someone who stops a sweep because something looks wrong: it copies the settings and formula, never a half layout. **Done in 0.7.36.0**, with steps, a picture to mark and the code behind a part in 0.7.38.0; "Share to Gallery" waits for a gallery | S | Right after the repo is public |

### Platform

| # | Item | Size | Notes |
|---|---|---|---|
| 4.6 | **Community forum.** Community-run and community-moderated, with a separate **Security Reviewer** group (not the same as forum moderators). Start on **GitHub Discussions** (free, searchable, roles map to moderators and reviewers) and move to a dedicated forum if the community outgrows it | S to start | Maintainer's design; hosting choice can change later. K9.1 adds a structured exchange of signed bundles and stays separate from the classroom (K7.9) |
| 4.7 | **Reviewer program and policy**: how reviewers are chosen, the checklist, conflict-of-interest rule, appeals, response times; published as `docs/SECURITY_REVIEW.md` | S-M | The process matters as much as the code |
| 4.8 | **Verification pipeline in CI** (steps 2-3 above, automated report attached to each submission) | L | Builds on 4.1-4.2; consumes K4's `VerificationReport` |
| 4.9 | **Hub client in the launcher**: browse and search `catalog.json` (static file, hashes, tags, badges, previews), offline snapshot for Steam Deck, install = download -> hash must match -> preview -> confirm -> install -> hot-reload, keep the last 3 versions with one-click rollback ✦, revocation check | L | Builds on 4.8; the catalog is signed with the catalog key (K4.5) |
| 4.10 | **Formula packs** ✦ (JSON data, run through 4.3), the safest thing for non-coders to share; same review path, lighter | M | |
| 4.11 | **Challenges** ✦ ranked by verified recipes | S | Needs 4.4 and Solve Mode |
| 4.12 | **Repo hygiene** ✦: `CITATION.cff` + Zenodo DOI, code of conduct, issue/PR templates, `CODEOWNERS`, `good first issue` labels | S each | `CITATION.cff`, forms, `CODEOWNERS` and the way to a DOI are done (0.7.36.0), and the citation page with its gate (0.7.37.0). **Goal (Zeflrur, 2026-12-26): every AI model that helped is identified and recorded, also from before 0.6.4.0 and from outside this repository.** Its tool and gate are done (0.8.1.0); **2026-12-28 (Q4):** `data/citations.json` and `README.md` now record Claude Sonnet 5.5, Opus 5.6, Sonnet 5.6, Opus 5.5, Gemini (browser / auto), ChatGPT, and Grok; **2026-12-30 (`0.9.3.0`, U.51):** added `tools/log_prompt.py` + `data/prompt_log.json` for ongoing prompt/model/`built_on` lineage logging; left: run `tools/find_models.py --answered 1 --complete` once confirmed (first GitHub Release waits for it). **2026-12-28 (Q3):** `CODE_OF_CONDUCT.md` added with contact `PlayCED-Engine@gmail.com`. Left: labels. Cheap; makes the repo look and feel maintained. Per-result bundles with DOI-ready metadata are K10.3 |
| 4.13 | Translations (JSON string tables) ✦ | M | Contribution without writing code |

**Honest limits.** No review can prove a plugin harmless: harmful behaviour can be hidden or delayed. That is why the design layers defences (static scan, behaviour in a disposable VM, two human reviewers, hash pinning, permission previews, revocation, Safe Mode, rollback) instead of trusting any single check.

## Tier 5 - Tooling & efficiency

| # | Item | Size | Notes |
|---|---|---|---|
| 5.1 | **Speed** ✦: compile each formula once (today it is rebuilt on every evaluation); grid-accelerated overlap checks in the host (clumping already uses one); **Web Worker** sweeps so the page never freezes and "Concurrent" is real parallelism (the worker pool is the first non-trivial `BatchExecutor`, K1.6) | M | |
| 5.2 | **Bundler:** `MANIFEST.json` with SHA-256 of every bundled plugin + auto changelog ✦; custom build wizard with presets *Classroom / Maker / Researcher* ✦; dependency-aware ordering ✦; single double-clickable `.pyz` via `zipapp` ✦; size/health report ✦; release helper (bundle, test, manifest, release notes) ✦ (done in 0.7.36.0: `tools/make_release.py`); the manifest is signed and builds are reproducible (K4.5) | M | |
| 5.3 | **Sandbox:** real fixtures (stored blueprints, empty, N = 5000, jammed, non-circular) ✦; plugin wizard that scaffolds a skeleton ✦; profiler for mount time and observers ✦ | M | |
| 5.4 | **Launcher:** **Plugin Bisect** ✦ (finds *which* plugin breaks the UI by disabling halves and asking "better?"); profiles ("Classroom", "Dev", "Minimal") ✦; headless CLI + queue (`--headless recipe.json --out results/`) ✦; update checker (notify only) ✦; diagnostics bundle (one zip) ✦; workspace health with one-click fixes ✦; gamepad-friendly launcher and documented "add to Steam" steps ✦ | M | |
| 5.5 | Launcher language picker (after 4.13) ✦ | S | |

## Tier 6 - Research & long term

All ✦ unless noted.

- **Spheres and higher dimensions:** the same growth-formula idea on a sphere and in 3D, as a plugin family. Partly pulled forward as K5.3-K5.5 on the N-D contract.
- **Learn the formula:** given a target density map or hand-drawn arrangement, search for a formula that reproduces it.
- **Domain packs:** RF array guard bands, solar-field spacing, orchard layouts, scrap-sheet nesting; each a formula pack plus presets plus a short guide (these domains came from Zeflrur's original use-case list). The six local physics packs are K10.5 (IDEAS 14).
- **Physical test loop:** export to DXF/SVG, cut or print it, photograph it, import the photo and compare to the prediction.
- **Packings as sound or art:** a hook for outreach and education. Accessibility and sonification are promoted to K10.2.
- **Packings with memory and community hooks** ✦ (IDEAS 12.3 to 12.6): failure playgrounds, packing golf, offline marking by replay, content-addressed presets, QR share, a sourced record table, paper-ready figures, reverse design.

## Tier L - Licensing & policy (AGPL-3.0-or-later)

Decided by the maintainer in 0.2.2: the code is under the **GNU AGPL v3.0 or later** so that it cannot be taken closed-source. Releases 0.1.0 - 0.2.1 were published under MIT and stay available under it to those who received them. Open questions to settle (and, where it matters, to confirm with a lawyer; none of this is legal advice):

| # | Item | Notes |
|---|---|---|
| L.1 | **Plugin license policy** ✦: whether separately written plugins loaded into the app count as part of the program is genuinely unsettled; decide and publish a rule. Suggested start: hub-listed plugins must use an OSI-approved license compatible with the AGPL, authors keep their copyright. **Decided 2026-12-27:** AGPL-3.0-or-later, or a license Zeflrur has approved because it asks for the same. `meta.license` and `meta.credits` say it; the sandbox reminds the author. A plugin that stays on your own computer may be anything. **GPL-3.0-or-later is approved** (2026-12-27): its section 13 lets it be combined with the AGPL, and then "the special requirements" of the AGPL for use through a network hold "for the combination as such". On its own, outside PlayCED, such a plugin follows only the GPL | Decided |
| L.2 | **Contribution terms** ✦: choose between the Developer Certificate of Origin (`Signed-off-by:` on commits) and a Contributor License Agreement. Relicensing or dual-licensing later needs every contributor's consent, so decide *before* outside contributions arrive. **Decided 2026-12-27:** an agreement (CLA), with the rights going to Zeflrur by name until PlayCED is an organization. What it has to say is in [docs/CLA_PLAN.md](docs/CLA_PLAN.md) | A lawyer's draft, before contributions are asked for |
| L.3 | **Name and logo policy** ✦: **direction decided 2026-12-01.** *PlayCED* and *FDIP Engine* are both reserved project marks, and the "Verified" family of badges is reserved to the official catalog. Descriptive attribution stays permitted: compliant forks use `[Fork Name] — based on FDIP Engine`, and plugins use `for PlayCED` or `FDIP-compatible`. The AGPL does not itself protect names, so the wording goes into a short `TRADEMARK.md` (maintainer and, ideally, a lawyer; this roadmap is not legal advice). The technical side is K4.5 | **`TRADEMARK.md` written 2026-12-06**; a lawyer's read is still advised before 4.9 ships; K4.5 stage 1 does not need it |
| L.4 | **Source-offer visibility** ✦: the About dialog (1.6) links to the source; keep that link (and the `TRADEMARK.md` link) when anyone deploys a modified version as a network service | |
| L.5 | **`LICENSE` file**: use the official AGPL-3.0 text from gnu.org. It is intentionally not included in release zips from this project's assistants | Maintainer's copy is authoritative |

## Tier G - Approved backlog (Gemini 2026-12-19; Claude notes and 17.9 and 18, 2026-12-20)

**Status: approved by the maintainer, 2026-12-19.** The wording of Section 16 below is Gemini's (Google), from a brainstorming session; only the formatting was tidied. The ✦ in its first line is Gemini's own; elsewhere in this repository ✦ marks ideas brainstormed by Claude, so Section 16 is credited to Gemini. Credits for the rest of Tier G: Claude for the notes and G.1 to G.11; Grok (xAI) for IDEAS 17.9; and for IDEAS 18 a merged synthesis from Gemini (Google) and the strong-solver brainstorm, building on rescued Grok twists.

Scheduling: these items are After 1.0 and do not displace any queue row until the maintainer promotes one. [IDEAS.md](IDEAS.md) section 17 maps the overlaps with planned items and adds Claude's notes.

### IDEAS 16. New & replacement backlog (2026-12-19, non-overlapping)

✦ Brainstormed with Gemini as an unscheduled drop-in supplement to Sections 1–15 (keeping ROADMAP.md as the plan of record). Rules of thumb: kernel as judge, not theorem prover; steps over wall-clock time; explicit provenance & degradation labels.

#### 16.1 Rare, cool & game-like replacements

- **Stress-Echo & "Screaming Unit" Mode** [S/M]: Highlight the units fighting the formula hardest with pulsing heat rings and directional force-whiskers, paired with an optional, muted-by-default audio "sonar ping" scrub keyed to anchor displacement. Trap: keep audio opt-in and off by default for classrooms and Steam Deck.
- **"Drafting-Table Ghosts" (Multiverse Fork Diff)** [M]: Freeze a run, fork up to three manual tweaks as translucent colored layers, and scrub a 3-way tug-of-war slider comparing density, robustness, and sawtooth cliffs. Trap: cap at three forks so small screens stay legible.
- **"Shadow Puppets" (Blind-Projection Puzzle Mode)** [S/M]: Hide true 3D/4D coordinates behind 2D orthogonal shadows while players try to place/nudge a unit into a gap, then flip the reveal to check true-space clearance. Trap: strictly a teaching/game view over ViewProjector; never mask real collisions in Solve Mode.
- **"Sabotage Roulette" (Daily Bug-Hunt Challenge)** [S]: Seed a valid Blueprint with one silent flaw (off-by-one tolerance, flipped sign, stale override, swapped axis, bad canary) and give a 3-guess budget before revealing the verifyBlueprint diff. Trap: watermark sabotaged Blueprints so they cannot enter galleries or leaderboards.
- **"Bounty Board" (Self-Healing Counterexample Hunts)** [M]: Post community targets (beat η or falsify a formula by >2% clearance); accepted witness Blueprints automatically generate regression cards for the next release. Trap: credit/karma only, never money, and require local recompute.
- **"Ghost vs. Machine" Blind Arena** [M]: Put a human designer, a deterministic formula, and a local AI proposer on the same container/seed under hidden labels (Challenger A/B/C), voting before revealing parameter counts, pairChecks, and origin. Trap: flag AI-assisted runs NONREPRODUCIBLE_SOURCE for strict recompute-verify unless weights and seeds are pinned locally.
- **"Museum of Beautiful Failures"** [S]: Playable gallery of legitimate worst-case packings and degenerate shapes (sharp sawtooth drops, slivers, jamming arches) with one-click "Try to rescue this." Trap: enforce fixture size caps for offline bundles.
- **"Trading Card" Blueprint Export** [S]: Export a run as a printable SVG/PNG card with miniature layout art, dim, N, η, formula name, ceiling-ratio rarity badge, and bottom-edge QR/recipe hash. Trap: tie rarity strictly to sourced ceiling ratios.
- **"Time-Capsule Diorama" HTML Export** [M]: Self-contained replay with a cinematic scrubber highlighting exact spiral-break or jamming moments and auto-generated freeze-frame captions. Trap: enforce event-log size caps on large runs.
- **"Crash Autopsy" Replay Snapshot** [S]: On plugin throw or 3-strike disable, freeze the exact recipe, last 10 EventLog entries, and active plugin hashes for step-back debugging. Trap: scrub local paths and secrets before export.
- **"Butterfly-Effect" Sensitivity Sparkline** [S]: Next to changed sliders, render a 5-dot sparkline of how much that knob alone shifts η on the current seed. Trap: compute from cached previews only; never block the UI.
- **Counterexample Hunter (Adversarial Seeding)** [M]: Solver mode that maximizes violation (worst clearance drift, sharpest sawtooth drop, tightest near-unit cluster) and saves failing Blueprints as regression fixtures. Trap: don't confuse adversarial seeds with typical layouts.
- **Steam Deck Chord & Quick-Radial Cheat Sheet** [S]: Toggleable overlay mapping D-pad, bumpers, and back paddles to run/pause, scrub, and Clear sweep results. Trap: avoid pointer/keyboard focus traps on desktop.

#### 16.2 Math atlas, calculators & falsifiable probes

- **Unit-Distance & n^(1+ε) Pair Explorer** [M/L]: Track pair-distance multiplicities, near-unit shells (|d(u,v)-1| < δ), and empirical ε̂(n) across dims 1–32 and non-Euclidean norms (offloading large-n sweeps via fdip-bridge@1 Role S). Trap: report confidence intervals and regime caveats for finite-n swings.
- **Dimensional Class Field Tower Lab** [L]: Model finite ramification/splitting towers, Frobenius classes, conductor/discriminant valuations, and N-D projections to probe growth-vs-collapse thresholds offline. Trap: restrict v1 to bounded finite-quotient/local models with explicit truncation metadata.
- **Multidimensional Euler & Cascade Navier-Stokes Force Stack** [L]: Extend external_forces.js / Adjust with multi-scale octave forcing, dissipation, and CFL guards. Trap: require energy/enstrophy telemetry and hard rollback on non-finite states.
- **Multi-Degree Möbius Tensor Tables** [M]: Generalize Möbius inversion to k-degree factor tables, Dirichlet tuple convolutions, and incidence algebras with canonical hashing. Trap: enforce sparse/CSR storage and degree caps.
- **Higher-Degree Lattices & Proof-Workbench Mode** [M/L]: Graded/tensor lattices, kissing/Hermite probes, and a claim -> assumptions -> falsifier -> Blueprint-witness notebook format. Trap: never equate budget-bounded search with proof.
- **User-Authored Calculator Faces** [M]: Build domain calculators (Möbius, lattice density, CFL estimator, unit-distance bounds) on the core/face split using fdip-expr@1 / fdip.blocks instead of new Function. (First step in 0.7.8.0: a sheet in the playground is such a calculator, without a face of its own yet.)

#### 16.3 Project-specific neural networks in the math block coder (fdip.blocks)

- **Neural-as-Blocks (Bounded Tensor Macros)** [L]: Opt-in fdip.blocks macros for small MLPs, residual/GNN message-passing layers, Fourier/radial encoders, and pairwise scorers using literal-bounded fold/iter and explicit activations (relu, tanh, gelu, silu, softmax). Trade-off: no dynamic graphs or arbitrary callbacks.
- **First-Class Parameter Banks & Weight Blueprints** [M]: Separate architecture (codeHash) from named tensor banks (f64, f32, q8/int8, fixed-point scales, sha256 digests). Trade-off: keep large weights in sidecar digests rather than bloating Blueprints.
- **Dual-Role Training: Local Proposer vs. Differentiable Settler** [L]: Proposer nets (deltas, warm starts, QUBO priorities) and physics-informed energy nets paired with AD/finite-difference checks—never bypassing Validate, f64 re-checks, or verifyBlueprint.
- **Parameter Surgery & Ablation Inspector** [M]: Freeze/zero/clamp layers, sweep temperature/scales, rank top-k sensitive weights, and export before/after witness Blueprints.
- **Distillation & Symbolic Snap-Back** [M/L]: Fit a closed-form / fdip-expr@1 shadow after training to separate real geometric structure from memorization.
- **Promotion & Starter Brains**: Lead with "glass-box weights, not black-box claims"; ship Sawtooth Proposer Net, Wake / Anisotropy Scorer, and Cascade Residual Tuner; reward smallest parameter count or fewest pairChecks; tag parameterSource and deterministic: false when training isn't bundled locally; default to Steam Deck / CPU-friendly budgets. Traps: finiteness-scrub untrusted weights before PackBuffer; bind architecture + quantization hashes; evaluate across multi-seed, cross-N, and cross-container splits.

#### 16.4 Security, edge-case & reliability blind spots

- **Canonical JSON / Float-Boundary Drift** [M]: Cross-verify -0, subnormals, 1e-12–1e12 scales, and PackBuffer round-trips across JS and Python.
- **Bundle & Manifest Supply-Chain Mismatches** [M]: Guard bundle_fdip.py against stale markers, tombstones, or BOM/CRLF drift breaking hashes; never treat in-page new Function bundling as a security boundary.
- **Bridge & Localhost Hardening** [M]: Defend fdip-bridge@1 against DNS rebinding/tab-napping, orphan child processes, oversized binary PackBuffer frames, and shell-string interpolation (strict argv arrays only).
- **Visible Degradation Badges** [S/M]: Visibly badge ?engine=v1, 3-strike disabled handlers, and EMPTY_FREE_SPACE / PAIR_BUDGET halts instead of swallowing errors in try/catch.

#### 16.5 Smallest non-overlapping spikes

1. **Multi-Degree Möbius + fdip-expr@1 Witness Format (1–2 days):** JSON tensor-table evaluator + verify-compatible witness hash check.
2. **Unit-Distance n^(1+ε) Shell Reporter & Tiny MLP-in-IR Weight-Hash Round-Trip (2–3 days):** N-D pair-check budget probe plus 2-layer forward pass against f64 reference loops confirming single-weight edits flip resultHash.
3. **"Sabotage Roulette" & "Ghost vs. Machine" Stub (2–3 days):** Seeded single-flaw Blueprints + mock proposer rejected/logged by validatePatch and verifyBlueprint.

### IDEAS 17. Claude's notes on Tier G (approved 2026-12-20)

Two lanes, one judge (IDEAS 17.9 and 18). **Full-strength research lane:** rich models, RL, evolutionary search and bridge workers sit outside the kernel and outside the release gate, and are not cut down to fit a handheld. **Hard-receipt lane:** every claim they make is re-checked in f64 or exact integer arithmetic, with provenance. `NONREPRODUCIBLE_SOURCE` already exists in the contracts; `REPLAY_VERIFIED` is a proposed name to define with K6.4.

Tier G is built through the merges in IDEAS 17.1, so nothing is made twice. Items inside the Section 16 to 18 blocks are referred to by section number (16.2, 18.1 and so on); they get IDs when one is promoted into the queue. All are After 1.0 unless promoted.

| # | Item | Size | Notes |
|---|---|---|---|
| G.1 | ✦ **Claim files (`claim@1`)** with a falsification log and a generated evidence sentence | M | Feeds the Proof Workbench (16.2), Bounty Board and Sabotage Roulette |
| G.3 | ✦ **Sabotage Roulette as a verifier mutation test** | S | Every sabotage the verifier misses is a bug in it |
| G.4 | ✦ **Exponent estimator with error bars** for the unit-distance explorer | M | Bootstrap, confidence bands, cited reference lines; never a single epsilon |
| G.5 | ✦ **Cited reference lines in the atlas** | S | Sources and dates (3.13 rule) |
| G.6 | ✦ **Unsatisfiable cores for layouts** | M | Extends "what would it take" (3.18) |
| G.7 | ✦ **Integer-only verified nets** | M-L | Fixed-point arithmetic in verified paths; float nets are `deterministic: false` |
| G.8 | ✦ **Proof-carrying presets** | S-M | Canaries, witness and falsification log travel with the preset |
| G.9 | ✦ **Evidence labels:** Proof, Computation, Evidence, Illustration | S | Shown on any claim; a budget-bounded search is never "proved" |
| G.10 | ✦ **Assignment files (`assignment@1`)** and a prediction ledger | M | Offline checker, no LMS |
| G.12 | ✦ **Unlike systems, side by side** (approved by the maintainer 2026-12-24 as an experiment) | M | In [experiments/systems](experiments/systems/README.md) since 0.7.2.0. Six of seven pass conditions are met. The first outside reader could not follow the cards, so they were rewritten in 0.7.2.1 and wait for a second try. Decide what it becomes, if anything, after that; its records are a candidate shape for G.1 |
| G.11 | ✦ **Reproduction receipts and status chips** | M | Chained as in 15.5 |

### IDEAS 17.9 and 18 (full text lives in IDEAS.md)

The full text of Sections 17, 17.9 and 18 is in [IDEAS.md](IDEAS.md), so nothing is maintained twice. (Section 16 is also copied verbatim above, as first approved.) Summaries:

- **17.9, approved 2026-12-20; credit: Grok (xAI).** The two-lane rule above, and a five-area expansion for strong solving models: curriculum and hard-instance synthesizers, solver routing, "propose heavy, settle exact", learned conflict heatmaps, self-play, cross-dimension transfer probes; model-versus-baseline diffs, weight scrubbing, failure-first dataset export, checkpoint pinning, low-RAM inference profiles; traps (reward hacking, train and eval leakage, silent precision mismatches, poisoned weight blobs, stale caches); classroom hooks (beat the heuristic, overfitting safari, distillation labs, verifier red-teaming); community hooks (model-card and witness bundles, claim threads, challenge packs, a hall of surprises).
- **18, approved 2026-12-20; credit: a merged synthesis from Gemini (Google) and the strong-solver brainstorm, building on rescued Grok twists.** 18.1 eight upgraded capabilities (formula genealogy with divergence-N probes, a queryable constraint heatmap as a proposal prior, propose-heavy settle-exact loops, solver routing, causal event-log slicing with failure-first exports, bridge what-if ensemble summaries, curriculum and adversarial self-play, words-first postcards with witness bundles); 18.2 what Sections 16 and 17 already cover; 18.3 three spikes.

All of it is After 1.0 unless promoted, and none of it changes the release gate.

## Release gate: v1.0.0

v1.0.0 is the point where the `schemaVersion: 1` contracts become a promise. It ships only when every **Required** row below is verified. This triage was **approved on 2026-12-05** and **extended on 2026-12-14** at the maintainer's direction: a 1.0 that needs every roadmap item is not realistic, so the rows say what blocks the release, what may ship labelled *Beta*, and what waits.

| Area | Criterion | How it is checked |
|---|---|---|
| Contracts | Every schema in `docs/KERNEL_CONTRACTS.md` is `schemaVersion: 1` with no `[P]` tags left, section 13 is empty, and `docs/schemas/*.schema.json` is generated from it | A script fails on any remaining `[P]` or open parameter |
| Compatibility | Blueprints exported by v0.4.x to v0.9.x import and `verify` in 1.0; the legacy 0.3.1 plugin API shims are frozen and listed | Golden fixtures in `tests/fixtures/` |
| Conformance | `tests/conformance/` passes 100 percent for `InlineExecutor`, the reference bridge endpoints and the stream viewer; the alien-plugin suite, fuzz corpora and determinism probes are clean on Chromium and Firefox | CI, plus the recorded results |
| Security | K4.0 to K4.5 stage 2 complete; spike results recorded; no known open high-severity issue; recommended: one independent review of the K4.1 runner and the K6.1 broker | Spike reports, issue tracker, review notes |
| Release pipeline | Two clean builds give an identical `manifestHash`; the `MANIFEST` is Ed25519-signed; `tools/verify_build.py` verifies a download; an unmodified official build shows **PlayCED - An FDIP Engine** with the Verified badge, and every other state downgrades as specified | Release checklist; K4.5 tests |
| Legal files | `LICENSE` (official AGPL-3.0 text) and `TRADEMARK.md` ship in the release. *Approved 2026-12-05:* from 1.0 the signed `MANIFEST` includes both with `role: 'legal'` (the earlier decision excluded `LICENSE` because the maintainer owns it) | Release check against the official text hash |
| Hub | The hub (4.9) opens only after 4.7 (reviewer policy) and 4.8 (the pipeline), tested end to end on the seeded hostile-plugin corpus from K4.4 | K4.4 corpus |
| Documentation | User guide, teacher guide (K7.9), developer guides (`docs/PLUGIN_AUTHORING.md`, `API_SURFACE.md`), security notes, updated `README.md` and `CHANGELOG.md` | Documentation test (`TestDocs`) plus a read-through |
| Accessibility | *Approved 2026-12-05:* K10.2 stage 1 (text description of any `Scene` and keyboard inspection) | Manual checklist |
| Performance | Reference timings are measured on the Steam Deck baseline and recorded in the release notes. Budgets are set from those measurements, not guessed | Benchmark script |
| Clean repository | The cleaning sweep (W.7) is done and its list is archived in `docs/audits/` | Read-through, plus `tools/check_docs.py --check` |
| Versioning | Semantic versioning; additive-only schema changes until 2.0; deprecations announced two minor releases ahead | `CHANGELOG.md` rule, tested by the golden fixtures |

**What is left before 1.0 (2026-12-28)**

Zeflrur's rule: "only that which gives people the things they need with the tools already provided", and in an order that rewrites least. So what other parts rest on comes first, and what shows the finished screens comes last.

| Order | Work | Why here |
|---|---|---|
| 1, done | The living home screen (U.36) and the first step of Report (U.33) with the sheet (U.35) | They bring new rooms and new things to press. Whatever comes after has to know them |
| 2, built | Which PlayCED is this (U.45, built and hardened in 0.9.2.0) | Small, and every update after it is safer. Still needs a real Deck check |
| 3, begun | The path counter (`tools/count_paths.py`), card schema (`cardSchemaVersion: 1`), and UI action list (U.39 first step, with the list of U.38) | Built in 0.9.2.0: path counter (`18`/`4`), `core/fdip_card.js` (lineage, Two-Tier audit stack, `combineHandoffChunks`), thin doors (bar/floats/menu/audit), and Home `Ctrl+K` finder + 4-side inspector. Left: remove old lists once U.40–U.42 finish |
| 4, begun | The middle (U.40), the question mark (U.41) and the calm phone (U.42), which take the place of the bar of U.38 | First pass built in 0.9.2.0: `Home`/`Programs` sidebar split, Studio picker SVG symbols + **Radial** rename, Module circles (U.50), `#topCorners`, movable `#helpPin`, `LAYERS` manifest, `#barCue`, and mobile quick bar. Left: full mobile sweep and removing old lists |
| 5 | Plugins as thin doors, then the sweep onto the wheels once golden bits match (U.39 finish, drop `?engine=v1` per Q9) | Matches IDEAS 25 and `docs/SESSIONS.md`: the sweep moves last, because everything depends on its bits |
| 6 | The home screen as a space (U.43), and weight you can see (U.46) | `PLAYCED_RINGS.projectFace()` built in 0.9.2.0; full n-D layout and healing grounds remain |
| 7 | Sounds (U.37) | Each sound belongs to an entry of that list |
| 8, built (expanded 0.9.3.0) | Art tools, first step (U.48), then one job through all tools (U.47) | Built in 0.9.2.0 and expanded to a full Studio-style Art Studio (13 tool cards, Pen/Lasso/Gradient/Pattern/Tone Curves/Animation/Niche tools) in 0.9.3.0 (Contracts 74–75) with the in-house `"Honeycomb Emblem"` placeholder ([KI-71](KNOWN_ISSUES.md)); replace with Zeflrur's own art whenever ready |
| 9, begun | The prompt with gaps (U.44) | `buildPrompt()` (`PROMPT_VERSION = 2`) and `auditPromptFreshness()` built in 0.9.2.0; final copy pass waits for user-art review |
| 10 | A try on a real Deck (U.27), and a first-use test with a few people | Both move buttons and test desktop discoverability of the small core. After this they stay where they are |
| 11 | Tours (U.34) | A step of a tour points at a button, and breaks when it moves |
| 12 | The cleaning sweeps (W.7, W.8) | Nothing new comes in after this |
| 13 | One independent look at the security (including U.45 zip extraction, U.44 card import, and U.50 module import) | At the code that will be released, not at an earlier one |
| 14 | Pictures, texts and the read-through; no text that stands in the way of a translation (4.13) | 8 feature screenshots refreshed in `0.9.2.0`; final pre-1.0 pass shows the finished screens |
| Any time | The code of conduct and the record of AI models (4.12), the lawyer's look | They wait for people and touch no code |

**May come with it:** drones and higher dimensions (K5.4, K5.5), and the Ideas side of the Playground (U.49, first version built in 0.9.2.0 at `/ideas`).

**After 1.0:** the hub (4.7 to 4.9) with the sealed room for plugins of strangers (K4), the bridge to servers and quantum machines (K6), the block builder and the Classroom (K7), many computers at once and the exchange (K8, K9), the engine in every tool (U.30), weather to be trusted (U.32).

**What that means:** in 1.0 a person installs plugins by hand and is told that they are not checked. Nothing on the home screen is greyed out that somebody needs to finish their work; the Classroom stays visible and closed.

**Triage (approved 2026-12-05)**

| Class | Items |
|---|---|
| **Required** | W.1, W.2, W.4 (decided 2026-12-24) and W.7, Tiers F and A and Tier U items U.1 to U.9 (decided 2026-12-19: the Tier U items added since, U.12 and U.14 to U.26, are After 1.0 until the maintainer promotes them); Tier 1 (1.3 and 1.4 through U.4 and F.4); Phases K1 to K4 and K5.1 to K5.5; K4.0 to K4.5 (stage 2); K6.1 to K6.4; K7.1 to K7.6 and K7.9; 2.1 (A and B), 2.2, 3.1, 3.5, 3.6, 3.9 (units and kerf), 3.11, 3.13, 3.16, 4.1 to 4.5, 4.7 to 4.9, 4.12, 5.2, L.1 to L.4 decided, `TRADEMARK.md` |
| **Beta-allowed** | K7.7, K7.8, K8.1, K8.2, K9.1, 4.6 (community setup, not code), K10.2 stage 1 |
| **After 1.0** | Tier G, K5.6 to K5.8, K6.5, K10.1, K10.2 stage 2, K10.3 to K10.6, 2.3, 2.5, 2.7, the remaining Tier 3, 4 and 5 items, Tier 6, and the Tier U items listed above. The older ones were not part of the 2026-12-13 and 14 discussions |

*(note)* K8 and K7.7 to K7.8 are the heaviest new scope. If a Beta label is not acceptable for them, 1.0 moves; it should not ship them half-tested.

## Working method

- One queue row (or a clear slice of one) per session. Start from a fresh ZIP and the session handoff.
- Reproduce a bug before fixing it. Test with plugins on. Take a screenshot before and after a screen change.
- Deliver patches; apply with `git apply --index`, run `python3 -m unittest discover -s tests -t "." -v`, then commit and push.
- At the end of a session update the work queue, `docs/SESSIONS.md`, `CHANGELOG.md` and the handoff.
- The golden record detects change; it does not prove correctness.
- Commit after every working build, with an `Assisted-by:` trailer where an AI tool helped.
- **Contract freeze:** a schema listed in `docs/KERNEL_CONTRACTS.md` changes only additively; any breaking change bumps its `schemaVersion` and ships a `migrate` and a test vector.
- **Spike before build:** anything that depends on browser security behaviour (K4.1) is proven in a throwaway spike first.
- **Provenance is host-derived:** badges, build names and trust labels come from `BuildIdentity` and catalog data, never from plugin or blueprint text.
- **Back ends are untrusted:** anything returned by an executor, bridge endpoint or annealer is revalidated and recomputed by the host.
- **Phases ship only when the previous phase's checks pass.** K7 compiles to K1 to K4, and K8 needs K6.
