# Sessions: what each piece of work involves

Numbers match the **work queue** in [ROADMAP.md](../ROADMAP.md), which holds the status. This file holds the detail and the "done when" checks. Every session ends with tests passing and a CHANGELOG entry. A row can take more than one session.

The earlier UI backlog numbers map like this: old 1 and 2 are still 1 and 2; old 3 is 6; old 4 is 11; old 5 is 8; old 6 is 13; old 7 is 9 and 10; old 8 is 14.

## 1. Honest labels and quick fixes (done)

| Item | Where | Done when |
|---|---|---|
| Remove "Step 2A" from the results window title | `step2a_results.js` | No "Step 2A/2B/2C/3" is visible anywhere |
| Remove "Step 2C" from the replay box and replay window | `step2c_replay.js` | Same |
| Remove "Step 2B" / "Step 3" titles | `step2b_graph.js`, `step3_series.js` | Same |
| Remove "(Steps 2A + 2B + 2C + 3)" from the dashboard button | `core_ui_layout.js` | Same |
| Remove "(tau = 2pi)" from the sidebar subtitle and page title | `fdip_host.py` | Subtitle describes the product in plain words |
| Replay opens at the first step, not the last | `attachReplayController` | Opens at step 1; Play runs forward |
| "Median" line is a fixed formula, not a median of runs | `sawtoothMedianPct` | Real median of the runs, or removed |
| "FDIP Ideal (90.69%)" is the limit for equal circles only | `step2b_graph.js` | Labelled as that, or hidden when gap fillers are on |
| "Open Full Results Dashboard" does nothing before a sweep | `core_ui_layout.js` | Disabled with a short reason, or shows an empty state |
| "Radius" after a sweep is the farthest unit edge, not the container size | completion popup, results window | The two are labelled separately |
| Number arrows crowd the digits and glare on dark | `fdip_host.py` CSS | `color-scheme: dark`, space between digits and arrows, checked on the Deck |

## 2. A run keeps its own container (done)

Directive: changing the container shape must **not** rerun or repaint a finished sweep. The old result and its
container stay together until a new run starts or the user presses **Clear sweep results**. Then show an empty
container of the newly selected shape, as the pre-sweep stage.

- At sweep start, store a run record: shape, custom vertices, size, unit radius, N, solve mode, gap or overlap.
- Every view (main viewports, results window, replay, graphs, export) draws from that record, never from the live controls.
- Add a **Clear sweep results** button.
- While an old result is shown and the controls differ, say so: "Showing last run. Settings changed."
- Settle what a change to "Visible Viewports" does; today it wipes results.
- Emitting a Blueprint for every sweep moved to row 4.

Done when: change shape, size or unit radius after a sweep, and the old picture and numbers are pixel-for-pixel unchanged.

## 3. The engine in its own file (F.1) (done)

- Move the kernel block out of `fdip_host.py` into its own file. **No behaviour change.**
- The host serves it, `bundle_fdip.py` inlines it (standalone builds stay single files), tests load it directly.

Done when: all tests pass, the golden record is identical, a standalone build runs, and Node loads the file with no page.

## 4. One call, request in and record out (F.2, A.5) (done)

- `run(request)` returns one result record holding the Blueprint and what the views need.
- The page runs every sweep through it, so every sweep has a Blueprint.
- Clumping becomes a deterministic core stage, so the screen matches the record.
- The launcher's headless sweep uses the same core.
- Run the gap fill after clumping. Measured on a default run: the engine alone leaves 0.15% of the container where
  a filler still fits; with clumping on it is 3.17%, because clumping moves units after the fill and nothing refills.
- Decide first (maintainer): remove the old `?engine=v1` page loop, or keep it behind the flag for one release.

Decided: `?engine=v1` stays for the first release, and a stopped sweep leaves no record. (Changed in 0.7.26.0: it keeps the attempts that were complete.)

Done when: after any finished sweep in the page the Blueprint exists, passes `verify` (fold), and its units equal the units on screen.

## 5. Engine and test loose ends (A.3, 2.2) (done)

Done in 0.6.6.0: the gap fill after the last force, and one winner rule in Fill mode. Done in 0.6.5.0 to 0.6.9.0: the contract gaps (A.2).

See the Tier A table in the roadmap and the [audit record](audits/2026-12-13.md). The theoretical ring became a proven limit in 0.7.1.0, so nothing is left to calibrate.

Also W.3 (checked docs) and W.5 (engine cross-check).

Done when: each item has a test that failed before the fix, or a written decision to change the contract.

## 6. Part contract and solve-mode summaries (F.3, U.3) (done)

Done in 0.7.3.0: the contract for readouts, the summary on every screen, and the layout check (W.4). Done in 0.7.4.0: `meta` descriptions (W.1). Controls,
views and the shell get their contracts in row 7, together with the screens that need them.

Write the contract first: a part has an id, a socket (controls, readout, view or shell) and `mount(api)`, where `api`
offers only the request and the result record. A face is a list of parts and where each goes.

Directive: the solve modes must show units, border and material saved or achieved on the main screen, the results
window and the other data screens.

One summary, built from the run record, shown in all of these: viewport card, completion popup, results window,
run history and export.

| Line | Manual | Fill | Fit |
|---|---|---|---|
| Units asked / placed | yes | placed, and extra over N | yes |
| Gap fillers (counted separately) | yes | yes | yes |
| Container size: start and final | same | same | **both** |
| Material used and left over (area and %) | yes | yes | yes |
| Change in container area vs start | n/a | n/a | saved, or extra needed |

Also: hide or grey out inputs a mode ignores (Target N in Fill; the start size only seeds Fit).

The layout health line (W.4) is one checker with one result, used after a run, when a file or set is opened, before export and in a comparison.
It says what was checked and what was not (outside review, 2026-12-24).

Done when: the summary is a part that can be removed from the face list with no errors, and it reads no other part's elements.

Also W.1 (plugins describe themselves) and W.4 (layout health line). Design the `meta` fields with the part contract.

## 7. Current face on parts; calculator face proof (F.4, F.5)

Done in 0.7.5.0: settings as plain data with one table (contract 20), used by the page, sweep sets and the size search. Done in 0.7.6.0: the calculator face (`faces/calculator.html`), with the drawing code and the size search moved out of the main screen.

Done in 0.7.7.0: button groups with a home, one owner for each name (W.2), and `ui_drawer_toggle` merged into the layout.

The results, replay and graph became parts with row 8 (0.7.9.0).

Done when: the calculator face runs with none of the current face's code loaded, and the current face behaves as before.

## 8. Results window (U.4) (done)

Done in 0.7.9.0. Left for later: a replay export as a video (IDEAS), and other pictures for shapes above two dimensions once there is data.

Maintainer directives (2026-12-14):

- The finished layout is visible on opening, with no action needed. The replay is separate, on the same window.
- Finished layout **larger, on the left**, with its details merged under it. Right side, top to bottom: winning
  formula, efficiency graph, replay.
- The window is a bit larger, but enough of the main screen stays visible that nobody thinks they left the app.
- Export options sit at the bottom, under all the data. They may be off screen if a clear **Exports ↓** cue is
  always visible and scrolls to them.
- Neither picture needs to be big by default. Both have a **wide view** toggle. Wide view shows the picture large
  with only its own data beside it, and an easy way back to the results and to the main screen.
  - Finished: details, winning formula, graph, export options.
  - Replay: the formula step by step, speed per generation, more controls, replay export.
- The always-present **Results & Analysis** button works with or without a finished sweep.

```
[Back to main]        Results        [Exports ↓]
+--------------------+  +--------------------+
| Finished      [⤢]  |  | Winning formula    |
| layout             |  | Efficiency graph   |
| details            |  | Replay        [⤢]  |
+--------------------+  +--------------------+
 Exports (bottom)
```

Recommendations:

- Back button pinned at the top; Esc closes; the browser's Back closes the window instead of leaving the page.
- Do not close on a click outside. Keep a dimmed rim of the main screen (window about 90% of the screen).
- Add "skip gap fillers" to the replay: in a default run about 800 of about 870 steps are fillers.
- Stack into one column on narrow screens. Use CSS variables from the start so queue row 13 is cheap.
- Build each panel separately, so a 3-D or N-D geometry can later supply its own picture, slice controls,
  replay axes and graphs. There is no N-D placement stage yet, so do not design those views before there is data.

## 9. Run files, reload, compare (U.5)

**Done:** run files, opening and comparing (0.6.5.0, 0.6.8.0), run history with pausing (U.14, 0.7.10.0), video, positions and formula (0.7.11.0).
History entries hold the same run file that "Save run" writes. A sweep set stays one line that opens the set; its runs are not listed one by one.
Left for later: GIF needs our own encoder to stay free of dependencies.

## 10. Trustworthy output and cut files (U.6)

**Done:** real sizes (0.7.12.0), rectangular sheets (0.7.13.0), cut files with a layout check of their own, kerf, offcut and cost (0.7.14.0), rows as a yardstick (0.7.15.0), and the best known layouts and proven limits with their sources (0.7.16.0).
The bars carry the labels of IDEAS 12.1: the proven limit is a ceiling, the layout a receipt. A preview comes with the live strip of U.21.
Left for later: published tables for squares and rectangles, and sourced sizes of things to pack (3.9).

## 11. Shapes and borders (U.7)

Also U.21 to U.26 and 3.20 (IDEAS 11 and 12). This row is large: take it as several slices, starting with the canvas, then the live strip and ghosts.

Also U.15 (shape studio): build the window first, then put tracing, zones and symbols in it.

- **Done in 0.7.17.0:** the drawing window (corners, sizes, by hand, from a picture), "Is this your border?", and the small picture beside Start Sweep.
- **Done in 0.7.18.0:** no-go zones (3.8) in the same window, in every goal, the layout check, the limits and the cut files.
- A design is `{ corners, zones }`. The Studio (U.15) adds roles to it, not a second model.
- **Done in 0.7.19.0:** units of other shapes (3.1): a geometry with turning, a placer that lays them against each other, patterns that repeat, clumping, limits by area, and every screen.
- **Done in 0.7.20.0:** units you draw yourself in the same window, and cut files for every shape.
- Never show a unit symbol that the engine will silently replace with a circle.

A shape sent from the studio to the placer keeps its scale, units, role and no-go zones, also when it is opened again.

## 12. Showcase examples (K5)

- **Done in 0.7.21.0:** K5.1 and K5.2 as examples, which are settings with a text and sources (contract 27).
- **Done in 0.8.0.0:** K5.3 as a room of its own, "Space" (contract 40), with three ways to place balls, slices and known densities.
- **Left:** K5.4 and K5.5. Each needs a way to place units in its dimensions; the engine checks them already. Space also waits for balls of several sizes and for ways that plugins bring (K4).

K5.4 may add a closest-approach table as a stretch. K5.6 to K5.8 are post-1.0.

Specified in the roadmap under Phase K5. Needs row 11.

## 13. Themes, accessibility, Deck ergonomics (U.8)

- Dark (default), light and high contrast, following the system setting and remembered per user.
- About 190 hard-coded colours across the host and plugins must become CSS variables, including canvas colours. (Done: since 0.7.34.0 every colour has a name in `faces/face.css`, canvas colours too.)
- Text and controls meet WCAG AA contrast.
- Colour-blind-safe palette and large-text option; a text description of the layout for screen readers (K10.2 stage 1).
- Plain-language tooltips for R_out, r0 and jitter; touch targets of at least 44 px on the Deck.

Beside this row, asked for by Zeflrur on 2026-12-27: Bodies (U.28, 0.8.9.0) and what lies at hand in the basket (0.8.10.0); and the engine behind the "+" with help from the hardware (0.8.11.0); and what an outside review found (0.8.11.1); and "What is what?", readable machine code and a few circles close together (0.8.12.0). Also the first answer (0.8.14.0), the living home screen (U.36, 0.8.15.0 and 0.8.16.0) and the first step of Report with the sheet (U.33, U.35, 0.9.0.0). Of these two, open are: more kinds of project, a kind that comes as a file or from a plugin, a sheet that takes a number from another one, and dates in a sheet. What is left of U.28 is listed in IDEAS 22.

Planned by Zeflrur on 2026-12-28: one system of cards (U.39 to U.48, [IDEAS 25](../IDEAS.md#25-one-system-of-cards-2026-12-28-to-be-brainstormed-on)). It is done in steps, and each can be released alone:

| Step | Done when |
|---|---|
| Which PlayCED is this (U.45) | **Built in 0.9.2.0:** `fdip_launcher.py --check` finds nested/sibling copies and changed files; `--update FILE.zip` handles flat/wrapped zips with backup, rollback and preserved `LICENSE`/Saved (`tests/test_install_check.py`) |
| The number that may only fall | **Built in 0.9.2.0:** `tools/count_paths.py --check` checks `tools/path_counts_baseline.json` (18 extension doors, 4 execution paths; `tests/test_count_paths.py`) |
| The shape of a card | **Built in 0.9.2.0 (Contract 72):** `core/fdip_card.js` (`cardSchemaVersion: 1`), one-sentence gate with principle number, 8 example cards across 4 kinds, `tests/test_card_schema.py` |
| Settings and the bar, floating cards, menus, audits | **First step built in 0.9.2.0:** thin-door registrations into `PLAYCED_CARD.shared()` plus Home `Ctrl+K` finder and 4-side inspector. Old lists stay until U.40 to U.42 remove them |
| The middle, the question mark, the sheet of a phone (U.40 to U.42) | **First pass built in 0.9.2.0:** `#topCorners`, movable `#helpPin`, unified `LAYERS` manifest + `#barCue` + mobile quick bar, and `#homeMin` above `#dock` (`Programs`). Left: full mobile sweep and removing old lists |
| Plugins | Every built-in plugin runs through the old functions and stands in the one list |
| The sweep | Every golden record is equal in every bit, and its steps are counted. Then the old loop goes (and `?engine=v1` drops per Q9) |
| An open card | Every kind opens to Read, Adjust, Audit and Feedback, and has two examples that can be swapped while everything around goes on |
| Art tools, first step (U.48) | **Built in 0.9.2.0, expanded in 0.9.3.0 (Contract 74):** `core/fdip_art.js` and canvas-first `faces/art.html` (`/art`) with left tool rail, slim top dropdown menus (`More Tools` niche rail toggles), contextual Tool Options (Pin/Float/Close), 13 `art_tool` cards (Pen Bezier, Lasso clip, Gradient, 8×8 Pattern/Stamp, Symmetry, Morph, Red-Eye, Eyedropper), Tone & Color dock (live 2D Curve/Histogram/RGB + 16 paired sliders + Compare), Animation dock (frames/FPS/onion skinning), History snapshots, and `"Honeycomb Emblem"` placeholder (`tests/test_art_showcase.py`) |
| Weight and grounds (U.46) | Two presets run on the same map. What is pressed out lies in the rim, added up exactly. At rest no picture is drawn, and the place that can be pressed never moves |
| One job (U.47) | **First version built in 0.9.2.0 (Contract 75):** `faces/showcase.html` (`/showcase`), `core/fdip_work.js` picture provenance/`claimAudit`, and `data/works.json` showcase examples using `"Honeycomb Emblem"` until personal art is added |
| The space (U.43) and the prompt (U.44) | **Prompt built in 0.9.2.0:** `buildPrompt()` in `core/fdip_card.js` reads the live registry. **Left:** U.43 n-D Home space and final prompt pass after user-art review |
| Playground Ideas (U.49) | **First version built in 0.9.2.0 (Contract 73):** `core/fdip_ideas.js`, `faces/ideas.html` (`/ideas`, second mode of Playground), 5 theorems cited in `SOURCES.md`/`data/citations.json`, `tests/test_ideas.py` |
| Q1–Q5 decisions, efficiency, Report layers | **Built in 0.9.2.0:** `CODE_OF_CONDUCT.md` (`PlayCED-Engine@gmail.com`), 1-year API v2 window (`docs/PLUGIN_AUTHORING.md`), accepted `docs/PRINCIPLES.md` defaults, `data/citations.json` AI helper record, session `"Leave no trace"` (`core/fdip_saved.js`), plugin audit origin tagging + `reuse: true` (`core/fdip_audit.js`), render/hash/prime/formula caches, global reduced motion (`faces/face.css`), `PLAYCED_WORK.analyze()` + layered `#checkSheet` + `#webLayers` lens + `#sheetPatterns` (`core/fdip_work.js`, `core/fdip_desk.js`, `faces/reports.html`), and U.45 older-nested-copy tip |
| Q6 & Q8 approvals, review, and `.gitignore` | **Recorded in 0.9.2.0:** Sections `25`–`25.3` approved with changes (Q7 skipped for now); all 6 principle-review resolutions and 13 `✦` brainstorm items approved in `IDEAS.md` 25.4 along with Q9–Q11; `.playced_backups/` added to `.gitignore` |
| Core UI Unity & Card Architecture Pass | **Built in 0.9.2.0 (Contracts 49, 66, 72, 74):** `core/fdip_card.js` (`extends`/`overrides` lineage, `effectiveCard()`, `auditGraph()`, Two-Tier Card Audit Stack via `attachAuditor()`/`auditCard()`, `PROMPT_VERSION = 2`, `auditPromptFreshness()`, zero-trust `combineHandoffChunks()`); `core/fdip_rings.js` (`projectFace()` optimal 2D plane + `"spatial"` seam); `faces/home.json`, `core/fdip_art.js`, `faces/art.html`, `faces/shapes.html` (`art` in `studio.modes`, read-only hash-tracked `ref` layers, `solid`/`soft`/`wash` brushes, `band`/`arc` shapes, bold/thin `text`, `room`/`thirds` guides, `"Send outline to Art"` handoff); `core/fdip_bar.js`, `core/fdip_help.js`, `core/fdip_house.js`, `faces/home.html` (`LAYERS` manifest, `#barCue`, mobile `#bar-quick`, `layerOf()`/`inspectAt()`, `#topCorners`, movable `#helpPin`, default `#roomPick` with Recent Works in Home shape + optional Radial view for all multi-mode rooms, card inspector lineage/overrides/audit, `layer:<id>` point targets); and `faces/ideas.html` (`playced_ideas_unit_v1` persistence defaulting to `circle1`) |
| Self-Audit & Audit Hardening Pass | **Built in 0.9.2.0 (`v0.9.1.6-audit-hardening`):** Hardened `fdip_launcher.py` zip extraction (symlink-parent, exact+case duplicate, bounded chunk read, `./` prefix, case-insensitive preserved dirs); tightened `core/fdip_card.js` (builtin overwrite, transitive `overrides.origin`/`overrides.touches`, fail-closed Tier 2, `card_auditor` cards, dotted `idSlug`, strict handoff digest verification, `buildPrompt` blank lines, `canonicalText` `undefined`); unified `PLAYCED_ART.renderCanvas()` across `/art` and `/showcase`, added 5th `art.text` tool card, deduped layer IDs, fixed SVG export & `shapes.html` hash staleness & `art.html` quota/`openProject({ fresh })`; fixed `home.html` `Escape` inspect exit, `#barHelpPin`, iframe drill-down, `project()` race, `layer:<id>` regex, `tool.<modeId>` discovery, `fdip_help.js` Text-node handling, `fdip_house.js` `noTrace()`, and `fdip_projects.js` `> 400 KB` refusal; synced doc drift in `HANDOFF_PASSOFF.md`, `ROADMAP.md`, `README.md`, `docs/KERNEL_CONTRACTS.md`, `IDEAS.md` EOF |
| Studio symbols, Module circles, Home vs Programs (U.50) | **Built in 0.9.2.0:** geometric SVG symbols on all multi-mode room picker cards; renamed `"Circles"` room view toggle/context label to `"Radial"`; user-creatable Module Circles (`mod-*`, empty at startup, `playced.module` JSON import/export, `local/module.<id>` cards in `Ctrl+K`); `#homeMin` primary blue minimize button + `#minBar` `Resume` above renamed `#dock` (`Programs`) pill; full doc/citation/news/screenshot refresh and tag `v0.9.2.0` |
| Studio-style Art Studio, Tone Curves & Prompt Ledger (U.48, U.51) | **Built in 0.9.3.0:** left vertical tool rail + slim top dropdown menus (`More Tools` niche toggles) + contextual Tool Options (Pin/Float/Close, paired slider+number controls, 8×8 custom pattern grid); Pen Bezier, Lasso clip, Gradient layers, Symmetry/Morph/Red-Eye/Eyedropper; collapsed Tone & Color dock with live 2D Curve/Histogram/RGB graphs + Hold-to-Compare + 16 paired sliders; Animation dock with onion skinning & Report slides export; History snapshots; `tools/log_prompt.py` + `data/prompt_log.json` + `tests/test_prompt_log.py`; Maintainer Standing Checklist in `HANDOFF_PASSOFF.md`; refreshed `studio-art.webp` and added `studio-art-tone.webp`; tag `v0.9.3.0` |

## 14. "What's new" window and plugin guide (U.9, 3.16, 4.1)

Done: U.9 in 0.7.35.0, the guide with a prompt for AI helpers (3.16) and a version for the plugin interface (4.1) in 0.8.12.0.

Maintainer directive: when a plugin or update is applied, show what was added, where to get help or give
feedback, the version number and pictures; give plugin authors a standard base for it.

- The host draws the window. A plugin only declares version, summary, help link and optional embedded images.
- Show once per version, never during a sweep; reopen from System & Settings.
- Insert plugin text as text, not HTML. Images are embedded so it works offline.
- Add the fields to the plugin skeleton template.

## 15 to 20

Row 17: K6.2 to K6.4 also carry the physics provenance card and its conformance vector (contracts 9.4, IDEAS 14). The physics packs are K10.5, after 1.0.

Community basics and licensing decisions, then the isolated runtime and hub, the bridge, the block builder and
classroom, the scheduler and community exchange, and the release gate. These are specified in the roadmap.

## 0.9.4.0 (done, 2026-12-30)

Shipped U.53 (lasso fill band fix, `art.select` 14th `art_tool` card, tapered/pressure brush ribbons, `8×8`/`16×16` patterns, first-class Text layers, drag-to-reorder left rail & resize handles, unified `PLAYCED_SAVED.saveAs()`, project-wide `PLAYCED_MENU.universalEntries()` with ancestor guards, cross-studio copy/paste & labeled drop, Report typography & full cell sheet, and 4-edge dockable taskbar with balanced window tab tags) and recorded the **Film Studio** spec only (`IDEAS.md` 26, `ROADMAP.md` U.52).

Next Studio mode: **U.52 Film Studio** (start with pure `core/fdip_film.js` document model + unit tests before UI).
