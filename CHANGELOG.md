# Changelog

## Unreleased

## 0.9.4.0 - 2026-12-30 - Art Studio Select/Taper/Typography/Lasso Fix, Full Report Sheets, Save As, Project-Wide Right-Click & Dockable Tab Tags

### Added
- **Art Studio `Select & Edit` cursor tool (14th `art_tool` card):** Select, move, scale, rotate, and flip strokes, shapes, stamps, Bezier paths, fills, and text layers; edit numeric X/Y; drag Pen Bezier nodes and `in`/`out` handles (symmetric toggle, sharp-corner reset, delete node); edit Text content inline (`core/fdip_art.js`, `faces/art.html`, U.53).
- **Pressure & tapered-tail brushes + 16×16 patterns:** Added `NIB_KINDS` (`round`, `tapered`, `calligraphy`, `flat`), per-point `[x, y, pressure]`, `taperStart`/`taperEnd` %, `pressureSensitive`, mouse speed fallback, variable-width ribbon polygons on Canvas & SVG, and an `8×8`/`16×16` custom pattern editor toggle.
- **Typography & first-class Text layers:** Added `"text"` to `LAYER_KINDS` with 7 offline `FONT_STACKS`, 5 `TEXT_WEIGHTS`, italic, kerning (`-4..24 px`), line height, align, rotation, and outline stroke in both Canvas and SVG export.
- **Workspace customization & on-screen resize handles:** Drag-to-reorder left tool rail (`Select`, `Brush`, `Pen` at top by default), Left/Right/Top rail docking, `Edit workspace…` sheet, `#railSplitter`, `#dockSplitter`, resizable floating `#toolOptionsPane`, and `#canvasResizeHandle` committing `resizeCanvas()`.
- **Unified `Save As…` (`core/fdip_saved.js:saveAs()`):** Picks filename, PlayCED shelf/subfolder, or OS computer download/picker while honoring `noTrace()`, wired into Art Studio, Shapes, and Report.
- **Project-wide right-click context menus (`core/fdip_menu.js`):** Added `universalEntries()` fallback and context menus on Art Studio canvas/layers, Shapes cards/bench, Report field/paper/sheet cells, and Home taskbar/tab tags without altering existing strict menu arrays.
- **Cross-studio copy/paste & labeled drag-drop (`core/fdip_things.js`):** Added `copy()`, `copied()`, and `clearCopied()`. Shapes → Art Studio pastes as editable vector shape; Art Studio → Shapes pastes as a labeled background trace overlay (not cut geometry) with Scale/Rotate/Opacity/Flip controls; Studio → Report pastes as a linked picture or shape part.
- **Report typography & full cell sheet (`core/fdip_work.js`, `core/fdip_table.js`, `core/fdip_desk.js`, `faces/reports.html`):** Added report font/size selectors (`#reportFont`, `#reportSize`), per-text-part font & kerning (`-2..8 px`), `#sheetFormulaBar` (`A1` cell address, formula/value editor, `+ Row above`, `Dup row`, `↑/↓ Row`, `Fill down`, `Copy TSV`, `#sheetFilter`), `A`/`B`/`C` column letters, Sort `↑`/`↓`, format cycle (`Plain`/`$`/`%`), and full `Tab`/`Shift+Tab`/`Arrow`/`Enter` navigation.
- **Dockable taskbar & balanced window tab tags (`faces/home.html`, `core/fdip_house.js`):** `#edge` docks Left/Right/Top/Bottom (`#flip` cycles edges, `#houseEdgeAt` in Edit). `openTabs` splits newest-first narrower-than-sidebar tab tags across `#edgeTabsTop` and `#edgeTabsBottom` (`Math.ceil(n/2)` / `Math.floor(n/2)`) with `×` close, mute indicator, and `edgeTab`/`edgeBar` right-click menus.
- **Film Studio specification (U.52, planned only — no code in `0.9.4.0`):** Added `IDEAS.md` Section 26 outlining the offline multi-track animation/video/audio editor, quiet-section noise reduction, Art Studio tool reuse, motion tracking, and transitions.

### Fixed
- **Art Studio lasso fill band bug:** Replaced the clamped 120 px stroke fill workaround with true clipped `kind: "fill"` polygons/ellipses/rects (and clean masked erase inside lasso).
- **Context-menu ancestor duplication:** Guarded `#field`, `#paper`, `#bench`, and `#edge` menus so right-clicking a nested bubble, report block, drawing canvas, or tab tag shows only its focused menu.

### Changed
- Updated `FEATURES.md`, `IDEAS.md` (`25.7`, `26`), `ROADMAP.md` (`U.52`, `U.53`), `README.md`, `data/news.json`, `data/citations.json`, `docs/SCREENSHOTS.md`, `docs/SESSIONS.md`, `docs/KERNEL_CONTRACTS.md`, and `HANDOFF_PASSOFF.md`.

## 0.9.3.0 - 2026-12-30 - Studio-style Art Studio, Vector/Pattern/Gradient/Lasso Tools, Layer Tone Curves & Prompt Ledger

### Added
- **Art Studio vector, lasso, gradient, pattern, and niche tools (U.48, Contract 74):** Expanded `core/fdip_art.js` and `faces/art.html` with **Pen (Vector)** cubic Bezier paths with drag handles, **Lasso Select** (freehand, rectangle, ellipse non-destructive clipping, fill, erase inside, invert, convert to polygon shape), **Gradient** linear/radial layers, **Pattern & Stamp** with 8 deterministic presets (`splatter`, `stipple`, `hatch`, `crosshatch`, `dots`, `honeycomb`, `grain`, `checker`) and an editable 8×8 custom pattern grid, layer **blend modes**, **duplicate**, and **flip H/V**, plus niche tools toggled onto the left rail from **More Tools** (`Symmetry` mirror/quad/radial-6/radial-8, `Photo Morph` bulge/pinch/swirl warps, `Red-Eye Fix` spots, and `Eyedropper`). Built-in `art_tool` cards grew from 5 to **13**, all passing `swapTest`.
- **Non-destructive Tone & Color dock and live 2D graphs:** Added `toneLut()`, `applyToneToPixels()`, and `computeHistogram()` in `core/fdip_art.js` and a collapsed **Tone & Color** dock in `faces/art.html` with 16 paired slider + number inputs (exposure, gamma, contrast, highlights, shadows, highs/whites, lows/blacks, clarity, sharpness, saturation, monochrome, vignette, auto red-eye, R/G/B tones), presets, **Hold to Compare**, and a live 2D **Curve / Histogram / RGB** `#toneGraphCanvas`.
- **Animation and History docks:** Added multi-frame animation (`addFrame`, `duplicateFrame`, `removeFrame`, `selectFrame`, `setAnimation`), FPS, onion-skin prev/next overlays, play/pause, frames-to-Report slides export, and a clickable **History** snapshot dock.
- **Prompt and attribution ledger (U.51):** Added zero-dependency `tools/log_prompt.py` (`add`, `list`, `lineage`, `check`, `sync-citations [--write]`), seeded `data/prompt_log.json` (`PL-0001`..`PL-0008` covering Gemini V1.06 through Gemini `0.9.3.0`), and added `tests/test_prompt_log.py`. `sync-citations --write` summarizes entries into `data/citations.json` without changing `record.complete`.
- **Maintainer Standing Checklist:** Added a concise recurring checklist and Steam Deck install/commit/tag/push template to `HANDOFF_PASSOFF.md`.

### Changed
- **Canvas-first Studio-style Art Studio layout:** Moved core drawing tools onto a left vertical tool rail matching Shapes Studio, moved exports/guides/zoom/window toggles and niche tools into a slim top dropdown bar (`File`, `Edit`, `View`, `More Tools`, `Window`), and made **Tool Options** a contextual window on the right (not a collapsed dock) with **Pin**, **Float** (draggable), and **Close**. Refreshed `docs/images/studio-art.webp` and added `docs/images/studio-art-tone.webp`.
- Updated `FEATURES.md`, `IDEAS.md` (`25.6`), `ROADMAP.md`, `README.md`, `data/news.json`, `data/citations.json`, `docs/SCREENSHOTS.md`, `docs/SESSIONS.md`, `docs/KERNEL_CONTRACTS.md`, and `HANDOFF_PASSOFF.md`.

## 0.9.2.0 - 2026-12-29 - Core UI unity, Art Studio, Ideas, Module Circles, Home/Programs and Audit Hardening

### Added
- **Install check and safe updater (U.45):** `fdip_launcher.py --check`, `--update FILE.zip`, `--dry-run`, and `--json`, plus a read-only startup notice and `get_workspace_status()["install_check"]`. Rejects path traversal, symlinks, case clashes, and oversized archives; backs up before replacing; preserves `LICENSE`, `.fdip_tests.json`, `.git`, `.playced_backups`, `sandbox_plugins`, and `saved` (`tests/test_install_check.py`).
- **Path-count ratchet:** `tools/count_paths.py`, `tools/path_counts_baseline.json`, and `tests/test_count_paths.py` lock extension doors at 18 and execution paths at 4 so neither can silently rise.
- **Card schema, registry, finder, and prompt builder (U.39, U.44, Contract 72):** `core/fdip_card.js` (`cardSchemaVersion: 1`, 16 kinds, 4 sides, origin namespacing, confusable warning, single execution door with measured `values`, safe `rehearse()`, `findSimilar()` via `PLAYCED_STEPS.plan`, `swapTest()` with 8 built-in examples, SHA-256 `hashCanonical` integrity check, and live `buildPrompt()`). Wired thin-door registrations in `core/fdip_bar.js`, `core/fdip_floats.js`, `core/fdip_menu.js`, and `core/fdip_audit.js`, plus `#cardFind` (`Ctrl+K`/`Cmd+K`) and a 4-side `textContent`-only inspector in `faces/home.html` (`tests/test_card_schema.py`).
- **Ideas side of the Playground (U.49, Contract 73):** `core/fdip_ideas.js` and responsive 4-tab `faces/ideas.html` served at `/ideas` as the second mode of `playground` (`games` stays default at `/playground`; `WAYS["ideas"]` added to `fdip_launcher.py`). Covers circles vs primes (3-way unit switch, detrending, average-rank Spearman, mulberry32 fake-primes test, open question), the `1/sqrt(n)` cover line with filler clearance slider, the 5-lattice prime sieve up to 200, and 1D to 4D stacking plus rods vs balls. Added 5 verified theorem citations to `SOURCES.md` and `data/citations.json` (`tests/test_ideas.py`).
- **Art Studio (U.48, Contract 74):** `core/fdip_art.js` and responsive `faces/art.html` served at `/art` (`WAYS["art"]`, `Art` shelf in `core/fdip_saved.js`, dropped `playced.art` routing in `faces/home.html`). Layered paint/shapes/photo canvas with brush, shape, per-layer eraser isolation (offscreen canvas + SVG `<mask>`), SVG-rejected photo imports, theme-token swatches, keyboard stamping, layer notes/opacity/reorder/recolor, process-step scrubber, `PLAYCED_PALETTE` contrast & CVD audit, provenance fields, 4 registered `art_tool` cards with 4-side inspector, PNG/SVG/JSON export, Report process-slide handoff, and the in-house `"Honeycomb Emblem"` placeholder (19 core circles, 18 hollow fillers, 5 stages).
- **Studio Project Showcase (U.47, Contract 75):** `faces/showcase.html` served at `/showcase` (`WAYS["showcase"]`, `paint`/`job` shortcuts in `faces/home.json`, button links in `faces/shapes.html`), provenance fields (`by`, `license`, `artId`, `artHash`), `art_stale`/`credit` checks, picture credits in `WRITERS.sources`, and standalone `claimAudit()` in `core/fdip_work.js`, plus `art-showcase-ad` and `art-showcase-slides` in `data/works.json`. Shows dual Example vs Yours comparison with split-wipe slider, 5-step process strip, honest claim audit badges, staleness banner tracking Art Studio edits, and dashed frames for planned Studio rooms (`tests/test_art_showcase.py`).
- **Inspectable example makeup & cross-tool tutorials (Textbook, Help, Report, Notes):** Added `describeMakeup()` / `makeupNoteText()` and an `"Example makeup"` part in `toProcessWork()` (`core/fdip_art.js`), live collapsible `"See makeup (formulas & layers)"` drawers + `"Save to Notes"` on all 9 figures in `core/fdip_figures.js` (including the new 5-stage `emblem` figure), `"See makeup"` sheets in `faces/art.html`, `faces/showcase.html`, and `faces/ideas.html` (`PLAYCED_HANDY` Notes saving + Textbook links), enriched `art-showcase-ad` makeup & hexagon shape parts in `data/works.json` and provenance/shape-settings lines in `core/fdip_desk.js`, 3 new Textbook walkthrough chapters (`art-emblem`, `showcase-path`, `ideas-lab`) with verified `"Show me"` steps, and 10 new `PLAYCED_HELP` glossary words in `data/textbook.json` (`tests/test_textbook.py`, `tests/test_help.py`, `tests/test_art_showcase.py`).
- **Governance, policy, and AI helper record (Q1–Q4, 4.1, 4.12):** Added `CODE_OF_CONDUCT.md` (`PlayCED-Engine@gmail.com`) and added the email to `SECURITY.md`, `CONTRIBUTING.md`, and `README.md`; accepted the 1-year plugin API deprecation window in `docs/PLUGIN_AUTHORING.md`; recorded the Rules 1 & 34 promotion rule in `CONTRIBUTING.md`; accepted the `docs/PRINCIPLES.md` tension defaults; and updated `data/citations.json` and `README.md` with Claude Sonnet 5.5, Claude Opus 5.6, Claude Sonnet 5.6, Claude Opus 5.5, Gemini (browser / `"auto"`), ChatGPT, and Grok (waiting only for Zeflrur's `--complete` confirmation).
- **Session `"Leave no trace this time"` & plugin audit provenance (Q1, Contracts 64–65):** Added `sessionStorage`-backed `noTrace()`/`setNoTrace()` in `core/fdip_saved.js` and `#noTrace` in `faces/saved.html` (skips audit log writes and Saved copies while downloading only); tagged built-in vs plugin audit ways (`originOf()`, `from` in results/logs, card namespacing, `(from plugin: <name>)` in `#auditWindow`, verdict notice, and `noTrace` notices) in `core/fdip_audit.js` and `fdip_host.py`; added global `@media (prefers-reduced-motion: reduce)` to `faces/face.css`.
- **Multi-dimensional Report pattern analysis & layering (Q5, U.33, Contract 70):** Kept all 7 built Report ideas and added pure `PLAYCED_WORK.analyze(w, ctx)` (untruncated `trust`/`structure`/`craft` layers, clustering, BFS depths/hubs/cycles/unsupported texts, numeric sheet Pearson correlations `|r| >= 0.75`, `claimAudit` totals, Notes `summary`, unified `work.analyze` card), layered filter pills + noise clustering + `#checkPatterns` + `#saveAnalysisNote` in `#checkSheet`, toggleable Web `#webLayers` / `#webLayerBar` pattern lens (`All`/`Attention`/`In report`/`Depth`/`Evidence` + kind filters), collapsible `#sheetPatterns` in the Sheet sidebar, `PLAYCED_HANDY` on standalone `/reports`, and 2 new glossary words (`Leave no trace`, `Pattern lens`) in `data/textbook.json`.
- **Q6/Q8 approvals, principle review, and UI/workflow brainstorm (`IDEAS 25.4`):** Marked Sections `25`–`25.3` approved with Zeflrur's 2026-12-28 changes (Q7 skipped for now) across `IDEAS.md`, `ROADMAP.md`, `HANDOFF_PASSOFF.md`, and `docs/SESSIONS.md`, including Studio/Art unity, switchable picker/bubble room views with Recent Works, movable `?` beside Basket/Home, traceable variant-to-base card tree, optimal 2D face projection for N-D containers, unified Wide/Slim layer system with tap-toggle bottom-side handle, multi-session AI handoff/combiner/proof + prompt audit, and modular card auditors.
- **Core UI Unity & Card Architecture Pass (`Q6`, `Q8`, `Q9`–`Q11`, Contracts 49, 66, 72, 74):**
  - `IDEAS.md` & `ROADMAP.md`: recorded follow-up decisions Q9 (drop `?engine=v1` before 1.0), Q10 (atmospheric painting + bold/thin section-and-arc ad direction), and Q11 (keep 3-way switch in Ideas, open on `circle1` and persist choice); cleared rows 9–11 from *Waiting for Zeflrur* (only Q7 remains).
  - `core/fdip_card.js` (Contract 72): added optional `extends` / `overrides` with circular-chain rejection, `lineage()`, `effectiveCard()`, `auditGraph()`, Two-Tier Card Audit Stack (`attachAuditor()` / `auditCard()`, non-bypassable Tier 1 core safety floor + pluggable Tier 2 policy auditors with Rule 7 disagreements and Rule 27 reasoned overrides), `PROMPT_VERSION = 2` / `PROMPT_AUDITED_AT = "2026-12-28"`, `registryHash()`, `auditPromptFreshness()`, and zero-trust `combineHandoffChunks()` for `playced.handoff@1` chunks.
  - `core/fdip_rings.js` (Contract 66): added pure `projectFace(items, opts)` selecting optimal 2D axis pair minimizing overlaps and maximizing span/area, with `viewMode: "spatial"` VR/AR pass-through seam.
  - `faces/home.json`, `core/fdip_art.js`, `faces/art.html`, `faces/shapes.html` (Contracts 49 & 74): moved `art` into `studio.modes` right after `shapes`; added read-only hash-tracked `ref` layers (`setReference()`, `referenceStale()`, `refDisplayPoints()`), `solid`/`soft`/`wash` brush styles, `band`/`arc` shapes, bold/thin `text` tool, non-destructive `room`/`thirds` composition guides, `FDIP.takes`/`takeThings`/`addItem`/`getProject`/`openProject` + `playced_art_ref_next_v1` handoff + basket drag-drop, and `"Send outline to Art"` buttons on Shapes cards.
  - `core/fdip_bar.js`, `core/fdip_help.js`, `core/fdip_house.js`, `faces/home.html`: exported `LAYERS` manifest (`identity`, `help`, `nav`, `tool`, `adjust`, `system`), tagged bar parts with `data-layer`, added mobile `#barCue` tap-toggle handle and mobile-only quick nav part (`#bar-quick`), added `layerOf()`/`inspectAt()`, added `roomView` (`picker`/`bubbles`) and `helpAt` (`edge-top`/`edge-bottom`/`corner`/`bar`) Edit controls, added `#topCorners` (`About`/`Citations`/`Help`), movable `#helpPin` (`?` click-to-inspect / second-click Help / drag-to-inspect-without-moving), default `#roomPick` with distilled mode cards + Recent Works in the user's chosen Home container shape (drag-onto-mode cloning), optional Circles view for all multi-mode rooms, `Lineage`/`Adjusted`/`auditCard()` display in `openCardInspector()`, and `layer:<id>` targets in `PLAYCED_HOME.point()`.
  - `faces/ideas.html`: persisted `unitSwitch` selection (`circle1`/`radius1`/`container1`) to `localStorage["playced_ideas_unit_v1"]`, defaulting to `circle1`.
- **Studio picker symbols, `"Radial"` rename, Module Circles (U.50), and `Home` vs `Programs` (`0.9.2.0`, tag `v0.9.2.0`):**
  - `faces/home.html`: added inline geometric SVG symbols (`MODE_ICONS`/`modeIcon()`, matching Report's `#kinds` icons in `core/fdip_desk.js`) to every card in multi-mode room pickers (`Studio`, `Playcer`, `Calculator`, `Playground`).
  - `core/fdip_house.js`, `faces/home.html`: renamed the redundant `"Circles"` room-view tab, radio, and context-menu label (`"Open as circles"` -> `"Open radial view"`) to `"Radial"` (preserving `#roomView-bubbles` and persisted `"bubbles"` values for compatibility). Renamed the `"Circles"` Edit heading to `"Home circles"`.
  - `core/fdip_house.js`, `faces/home.html`: added user-creatable **Module circles** (`mod-*`, empty/hidden at startup, created via `+` or `Edit`, capped at 12 modules × 12 items). Zero-DOM validation helpers (`MODULE_KINDS`, `slugModId()`, `cleanText()`, `readModule()`, `readModules()`, `exportModule()`) reject path traversal, control chars, and invalid kinds. Each Module Circle branches into satellite circles holding rooms, modes, saved files, saved projects, or card adjusters, registers as a `local/module.<id>` card in `Ctrl+K`, and exports/imports as `playced.module` JSON.
  - `faces/home.html`: added a primary blue `Home` circle (`#homeMin`) above `Programs` (renamed from `#dock`'s old `"Home"` label, styled as a single-line pill so it never wraps). `Home` minimizes open panes cleanly back to the Home screen while keeping iframes alive behind `#minBar` / `Resume`; `Programs` opens the tool overlay over open panes.
  - Docs, citations, news, and screenshots: refreshed 8 `.webp` screenshots in `docs/images/` via `tools/make_screenshots.py`, updated `FEATURES.md`, `KNOWN_ISSUES.md` (`KI-4`, `KI-71`), `IDEAS.md` (`25.5`), `ROADMAP.md` (`U.50`, queue, status block, 1.0 order table), `README.md`, `SOURCES.md`, `data/citations.json`, `data/news.json`, `docs/SCREENSHOTS.md`, `docs/SESSIONS.md`, `docs/KERNEL_CONTRACTS.md`, and `HANDOFF_PASSOFF.md`.

### Fixed
- **Self-Audit & Audit Hardening Pass (`v0.9.1.6-audit-hardening`, version stays `0.9.1.6`):**
  - `fdip_launcher.py`: case-insensitive `_is_preserved_rel()`, exact+case duplicate zip entry rejection, `applyEntryMap` for `./` prefixes, chunked `_read_zip_member_bounded()` defending against header-spoofed bombs, and unconditional `realpath`/`commonpath` + symlink checks blocking symlink-parent escapes (`tests/test_install_check.py`).
  - `core/fdip_card.js`: dot-preserving `idSlug()` in `namespaceId()`/`resolve()`, JSON-matching `canonicalText()` for `undefined`, `register()` refusing `builtin` overwrites without `allowBuiltinReplace`, `auditCard()` blocking transitive `overrides.origin: "builtin"` and invalid/undeclared `overrides.touches`, checking `context.prevTouches` against effective touches, evaluating `kind: "audit", role: "card_auditor"` cards alongside `attachAuditor()` (kept compatible; `count_paths` remains `18`/`4`), failing closed on malformed Tier 2 returns, preserving blank lines in `buildPrompt()`, and tightening `combineHandoffChunks()` so `requireSha256: true` requires digests on all chunks plus `sha256Fn` and returns accurate `digestsVerified`/`unverifiedDigests` (`tests/test_card_schema.py`).
  - `core/fdip_art.js`, `faces/art.html`, `faces/showcase.html`, `faces/shapes.html`: extracted shared `PLAYCED_ART.renderCanvas()` so Q10 `band`/`arc`/`text`/`ref` layers render in `/showcase` as well as `/art`, added 5th `art.text` tool card, deduplicated layer IDs in `addLayer()`/`setReference()`, fixed SVG export (chronological eraser masks, single-point stroke dot `L`, `dominant-baseline="central"`, `<circle>` for full 360° arcs), wired `shapes.html` `playced_shapes_hashes_v1` + `art.html` `checkRefStale()`, added `.canvasWrap.drop` CSS, split `persist()` quota warning, fixed keyboard `photo`/`soft` handling and `ref` layer selection, and expanded `FDIP.openProject()` for `{ fresh: true }` and `{ artId, clone }` (`tests/test_art_showcase.py`).
  - `faces/home.html`, `core/fdip_help.js`, `core/fdip_house.js`, `core/fdip_projects.js`: moved `Escape` `stopInspect()` before pane/dialog guard, added `#barHelpPin` inside `#barRow` when `helpAt === "bar"`, added `inspectAtPoint()` same-origin iframe drill-down, fixed `project()` async race and `art` Recent/drop routing, validated `layer:<id>` in `point()`, registered non-start `r.modes` as `tool.<modeId>`, handled Text nodes in `PLAYCED_HELP.find()`, honored `noTrace()` in `PLAYCED_HOUSE.take()`, and reported `> 400 KB` refusal clearly in `PLAYCED_PROJECTS` (`tests/test_home.py`, `tests/test_rings.py`).
- **Ignore launcher backups in git:** Added `.playced_backups/` to `.gitignore` so backups written by `fdip_launcher.py --update` are not tracked.
- **Efficiency upgrades from accepted Principles defaults (Q1, Principle 24):** Added `reuse: true` and job-scoped `layout` caching in `core/fdip_audit.js` (used by `core/fdip_desk.js:addRun()`), bounded `legacyFormulaCache` in `fdip_host.py:evalCustomFormula()`, `WeakMap` `hashArt()` cache + pixel-only `visualKey()` in `core/fdip_art.js`, `thumbCache` in `faces/art.html`, `savedCache`/`compareCache`/slides/ad render caches in `faces/showcase.html`, `WeakMap` `numbers(w)` cache in `core/fdip_work.js`, and memoized prime sieve slices in `core/fdip_ideas.js`.
- **Install check nested-copy tip (U.45):** `fdip_launcher.py:format_install_check()` now prints a plain, non-destructive tip when an older nested PlayCED folder is detected.
- Corrected math, citation, and roadmap accuracy findings from the post-0.9.1.0 review across `IDEAS.md`, `ROADMAP.md`, `docs/PRINCIPLES.md`, `docs/primes_and_packings_report.md`, `CHANGELOG.md`, and `data/citations.json` (removed duplicate root `primes_and_packings_report.md`).
- Rewrote `packing_numbers.py` and `fake_primes_hunt.py` in zero-dependency Python stdlib with SPDX headers, binary-search filler clearance, uncentered `R²`, and average-rank tie handling.
- Scrolled drag source into view in `tests/test_home.py` (`HomeTest.drag`) so `Label` stays clickable inside a 1280×720 Linux viewport.

## 0.9.1.6 - 2026-12-28 - Pages for the Ideas side

### Changed
- More for the Ideas side of the Playground (U.49): the line that the cover draws, with fillers as 1/100 of a unit's area (1/10 across); which primes each packing lets through; and how lines stack into planes and planes into space.
- The idea page on circles and primes can also count in shares of a container that is 1 across. One switch has three places: circle 1 across, radius 1, container 1 ([IDEAS 25.3](IDEAS.md#253-the-other-side-of-the-playground-2026-12-28-0303)).

## 0.9.1.5 - 2026-12-28 - One circle is the unit

### Changed
- The first Ideas page counts everything in one circle that is 1 across, with a switch for a radius of 1 (wished by Zeflrur, U.49).

## 0.9.1.4 - 2026-12-28 - Ideas beside the games

### Changed
- **A second side of the Playground** in the plan (wished by Zeflrur): Ideas, for experiments and showcases, apart from the games. The first page is his question whether circles grow like primes (U.49, [IDEAS 25.3](IDEAS.md#253-the-other-side-of-the-playground-2026-12-28-0303)).

## 0.9.1.3 - 2026-12-28 - Grounds that heal, and art tools before 1.0

### Changed
- **Grounds that heal** in the plan (wished by Zeflrur): sand under water, a field, a cell in a dish, and marks for energy that burns, freezes or shocks, all on one map (U.46). Art tools come before 1.0, because he makes his piece with them (U.48), and every tool on the project page gets a frame for an example and for one of your own (U.47, [IDEAS 25.2](IDEAS.md#252-grounds-that-heal-a-living-dish-and-frames-for-examples-2026-12-28-0236)).

## 0.9.1.2 - 2026-12-28 - Open cards, and one job through all tools

### Changed
- **More for the plan** (wished by Zeflrur): cards that open to read, adjust, audit and see what a change did, with examples for each kind; a weight you can see, on glass, on the ground or floating (U.46); and one real piece of art that goes through Studio, Notes, Report and a project page (U.47, [IDEAS 25.1](IDEAS.md#251-open-cards-a-weight-you-can-see-and-one-job-through-all-tools-2026-12-28-later-that-night)). Principle 40: the means, not every use.

## 0.9.1.1 - 2026-12-28 - The plan for one system of cards

### Changed
- **The plan for one system of cards** (wished by Zeflrur): every module is a card of the same make with one way to run it, the blue middle as the main stay, a question mark for help, a calm phone, a home screen with n dimensions, and a prompt that carries the values (U.39 to U.45, [IDEAS 25](IDEAS.md#25-one-system-of-cards-2026-12-28-to-be-brainstormed-on)). The order before 1.0 follows from it, and there is a new principle, number 39.

## 0.9.1.0 - 2026-12-27 - A web you can read from far away

### Added
- **A bubble can be another presentation.** "From Saved" lists your other works too. "Present it" shows one right there and brings you back, "Open it" goes to it, with a way back.

### Fixed
- **A large web can be seen and read.** "See all" showed only a part of a web with many bubbles, and its names were too small. From far away only the names stay now, and they get larger.
- Ctrl+P in Report printed the screen with its buttons. It prints the report, the web or the slides now, whichever you look at.
- Slides came out of the printer with two pages too many, and the web as a page had no margin.

## 0.9.0.0 - 2026-12-27 - Tier: Report

### Added
- **Report, a circle of its own** (U.33, first step). You choose what you want to make: a web, a report, a sheet or a presentation. All four are faces of one work, so every text, number and picture exists once ([picture](FEATURES.md#report)).
- **The web** (wished by Zeflrur): your main idea in the middle, and texts, sheets, pictures, shapes, layouts, files and a presentation tied to it with strings. A string takes words. Pull them with the mouse or a finger, or do all of it with the keyboard.
- **Numbers that know where they come from.** A number in a text is tied to the sheet or the run it is from. When that changes, the text shows both values until you press it. It never changes behind your back.
- **Sheets** (U.35, first step): one formula for a whole column, in words. A row that differs has to say why. A cell you press says how it came about, every number is worked out a second time with fractions, and a number far from all others is asked about ([picture](FEATURES.md#the-sheet)).
- **Parts that write themselves,** by six plain rules and marked as such until you have read them. One of them says what was left out, with how many runs you made in all.
- **Presenting:** a walk through the web or one slide after another, in steps that are proposed from the web and that you can change ([picture](FEATURES.md#presenting)).
- **"Save as"** makes one file that needs nothing else: a page to read or print, the web, or the slides.
- **"Into a report"** in the results hands over the run you look at (new plugin `to_report`). Plugins can do the same with `FDIP.toReport()`.
- Four examples: why bees build hexagons, the same as five steps, which towel takes up more water, and what a garden shed costs.

### Fixed
- Four tests of the main screen still began as before 0.8.14.0, and one read the results before the audit had written its line.

## 0.8.16.0 - 2026-12-27 - Your own picture, and cards that float

### Added
- **A picture of your own behind the circles:** choose one, or drop it on the home screen. A copy goes into Saved, and "How strong" says how much of it shines through ([picture](FEATURES.md#a-picture-and-cards)).
- **A small picture tool:** cut, turn, zoom, mirror, light, contrast, color and softness, by hand, with sliders or with keys. The picture itself is never changed, so it can be opened and changed again at any time.
- **Cards that float:** a note, a clock with hands (also for another place), what this computer is doing, and the projects you kept last. Take one by its top edge or move it with the arrow keys. A note is in the basket too.
- **"This computer"** shows processor, graphics, memory, disk, warmth and battery, as far as the system tells them. Nothing is guessed and nothing leaves the computer.
- A file in `faces/own` can add a card of its own with `PLAYCED_FLOATS.add` ([README](faces/own/README.md)).

## 0.8.15.0 - 2026-12-27 - A home screen that shows what happens

### Added
- **A home screen that shows what happens** (U.36, decided by Zeflrur). A new circle travels from the "+" to its place and stays lit for a moment. The list of tools stands beside the circles, not over them ([picture](FEATURES.md#your-home-screen)).
- **The circles keep their size.** Six stand around the middle and the next one goes to the outer ring, first where the window has room. Up to 18 have a place, and at 1280 by 800 not one of the first 16 gets smaller. If you like, you say how many stand on a ring, from 3 to 12, and their size follows.
- **Take a circle and put it anywhere:** the others move aside while you hold it. On the "+" it is put away, and Esc puts it back.
- **"Edit"** at the top right: order, rings, shape and movement on one page, with buttons for everything that the hand can do. Circles can be hexagons, squares, triangles, or a shape you drew.
- What the pointer or the keyboard is on grows a little and glows. No movement takes longer than a third of a second. "Less movement" of your system is obeyed, and there is a switch of its own.

### Changed
- On a phone one circle stands on top, which makes all of them a little larger.

### Fixed
- A message with a button at the bottom of the home screen was covered by the bar when the pointer came near. It stands above the bar now.

## 0.8.14.0 - 2026-12-27 - A first answer, and six decisions

### Changed
- **Playcer begins with "Fill the container"** (decided by Zeflrur): one press on Start says how many fit. The small picture above the button says it in words, "As many as fit". Small fillers wait until you switch them on. Runs, projects and links from before keep what they say.
- **Plugins may be under GPL-3.0-or-later** beside the AGPL (L.1, decided by Zeflrur). Together with PlayCED the network rule of the AGPL holds for them too ([which license](docs/PLUGIN_AUTHORING.md#which-license)).
- Decided by Zeflrur: who holds the rights in the contributor agreement, the first kinds of project, how circles are added to the home screen, and a new principle, "Build in the order that rewrites least". What is left before 1.0 is sorted by it ([release gate](ROADMAP.md#release-gate-v100)).

## 0.8.13.0 - 2026-12-27 - Audits, and a place for what you keep

### Added
- **Audits.** Every result is looked at by ways that share nothing with the engine: one measures with a ruler, one counts points, one works with whole numbers only. "How" shows who looked, how, and what they found; you choose the ways, and plugins can add some. When two disagree, nobody is right by default. Switched off, every result says "Not audited" ([picture](FEATURES.md#audit)).
- **A second way in the Calculator:** each line again with fractions or with 40 digits. In Engine and Bodies "Audit it" switches the counter wheel on.
- **Saved,** a circle on the home screen and a folder on your computer for everything you keep, with one search, a bin, a zip of all, and a backup of what the browser holds (U.29, [picture](FEATURES.md#saved)).
- **A log of every audit** that grows for ever: older parts are packed and only read when you ask.
- A plugin can say its license and whose work it uses (`license`, `credits`), and the sandbox reminds the author. `FDIP.registerAudit` adds a way to audit, and a part of the screen can have an `order`.
- [PRINCIPLES.md](docs/PRINCIPLES.md): everything PlayCED believes in, in one list, and where two rules pull against each other.

### Changed
- **PlayCER is called Playcer.**
- Every "Save" goes the same way now, in all tools: a download as before, and a copy in Saved. "What Save does" on that page changes it. Eleven pieces of code became one.
- Decided by Zeflrur: licenses of plugins, an agreement for contributors, audits for opened runs, and what belongs into 1.0 ([roadmap](ROADMAP.md#waiting-for-zeflrur)).

### Fixed
- The Calculator wrote "0.3 = 0.3 = no" for `0.1 + 0.2 == 0.3`. Where two numbers look the same and are not, it shows the digits that differ.
- A message at the bottom of the home screen caught clicks that were meant for the button under it.

## 0.8.12.0 - 2026-12-27 - What is what, and closer circles

### Added
- **"What is ...?"** on every right-click, and "What is what?" at the top of every tool: a word in a sentence or two, and from there its whole chapter beside your tool ([picture](FEATURES.md#what-is-what)). The text stands once, in the Textbook. 18 new words, and two chapters on the engine (U.31).
- **A few circles lie close together now.** For up to 61 circles in a round container, Fill and Fit push them together again and again and keep the best try. Five circles needed 11% more room than the best known way; up to 31 circles it is at most 0.4% now. A container that held 24 circles holds 27.
- **"How it is worked out"** under every card of your own: the steps in plain words, each one once, and the instructions made from them. "The formulas behind it" shows the same for the wind.
- **A guide for plugins** ([PLUGIN_AUTHORING.md](docs/PLUGIN_AUTHORING.md)), one line about every function, and "Write it with an AI" in the sandbox, which puts your wish, the rules and all of that into one text to copy (3.16).
- **The plugin API has a number** (4.1): `FDIP.apiVersion` is 1, and a plugin says `api: 1`. A plugin for a newer PlayCED is refused in a clear sentence. A test makes sure that nothing on the list goes while the number stays.
- **Test cards:** `python3 tools/test_cards.py` runs only the tests that a change can touch, says why, and takes the quick ones first.
- `python3 tools/find_repeats.py` lists code that stands in more than one file.

### Changed
- No machine code stands in the source any more. The page makes it from formulas you can read, with the same result in every bit and the same speed. `tools/wat` is gone.
- The app and the sandbox check a plugin's `requires` themselves. The built-in plugins no longer do it one by one, and a new one needs about half the lines. Older ones still run.
- The list of functions for plugins is read from the page itself. 10 were missing from it, 7 of them recommended in the guide.

### Fixed
- Fixes KI-17: a run that used a geometry from outside knows its code, so a change of it is noticed.
- Fixes KI-18: such a geometry is tried out while it is used. When its distances depend on the order, or its bounds are too small, the run ends and says so.
- Fixes KI-20: several programs can save run records into one folder at the same time.
- Fixes KI-21: the offline solver refuses numbers that are too large in plain words and finds good answers beside very large penalties, 65 times of 100 where it was never. A missing coordinate is no longer read as 0.
- Fixes KI-5: the old Python sweep is gone, and with it the last place where a server worked out a formula as code. "Rank many starts" in the Control Center runs on the engine, as before.

## 0.8.11.1 - 2026-12-27 - Long work asks first

### Added
- **A long calculation asks first**, in Bodies and Engine: how many steps, about how long, and that it runs at full power. "Work it out" begins it, "One degree lower" makes it smaller. Nothing is cut short in silence.
- **Stop**, for whatever has worked for more than a second. "Go on" takes it up again.
- "Back to what was here" after opening a file of cards or taking a card out.
- Bodies says so when more than 5,000 balls would fit, which is the most that it places.

### Fixed
- A small file with very small balls could lock up Bodies, even after a reload. The search for places can be left at any time now, and ends when it has all it may give.
- "Note it down" and "Into the packing box" could use the result from before a change. They take only what belongs to the question as it stands.
- A very wrong answer of the graphics chip could pass as finished. The processor works out afresh whether it holds, and does it again without the chip when it does not.
- A body with very many corners and copies held up the page. It is worked out beside the page now, without the quick surface.
- With 300 notes or 100 projects kept, saving one more dropped the oldest without a word. It says that the list is full.
- A rule with `n` in it, such as `1 / (n - k)`, was explained wrongly when it has no value.
- Files that are too large to be a body or cards are refused before they are read.
- A stray file with the output of a git command, `et --hard`, is gone.

## 0.8.11.0 - 2026-12-27 - The engine behind the plus

### Added
- **Engine**, a fourth side of the Studio, and "Run the engine" behind the "+" ([picture](FEATURES.md#studio-the-engine-and-cards-of-your-own)). Give it a circle at home if you use it often.
- **Cards of your own** on the engine: a rule for every whole number k, up to ten thousand million of them, of which it keeps the sum, the mean, the least, the most, or how often it is true. Cards use each other's results by name. Four examples to start from.
- **Hardware helps where it pays.** Other cores do pieces of a card at the same time, and the inner loops of the wind and of your own cards run as machine code. Both give the same result in every bit, so they are on from the start.
- **The graphics chip** can work out the wind, where the browser offers it (WebGPU). It rounds differently, so the processor checks its answer and finishes it, and it is only used when you switch it on.
- "This computer" says what there is, "Measure it here" shows for each card what helps how much, and "Use the quickest" keeps that choice for Bodies too.
- The engine says what helped, the saved record lists it, and "Helpers" can be set or switched off.

### Changed
- The wind at its finest is about three to four times as quick as before (measured with two cores), and the cells next to a very small gap are right too.
- The counter wheel works without any help from hardware, so it checks that as well.

### Fixed
- A formula with a name such as `constructor` in it was refused with a garbled message. It says now that it does not know the name.

## 0.8.10.0 - 2026-12-27 - At hand

### Added
- **At hand in the basket** ([picture](FEATURES.md#at-hand)): notes that belong to the tool or project you have open, your projects, and the plugins and pages you added, with one search for all of it.
- A mark on the basket, and one word about it, when there is a note for what you just opened.
- "Note it down" in Bodies writes what was measured and found into such a note. All notes can be saved as a text.

### Changed
- When a tool cannot take what another one hands it, the message names that tool, and no longer always the packing box.

## 0.8.9.0 - 2026-12-27 - Bodies

### Added
- **Bodies**, a third side of the Studio ([picture](FEATURES.md#studio-bodies)): build in three dimensions from boxes, cylinders, cones, balls, rings, ramps and your own outlines, with a height or turned round. Parts are added, cut away, melted together, copied in a circle or a row, and moved by hand in the picture.
- Walls make a body hollow, a container of your own shape. "Balls inside" finds how many fit, and the engine checks every one.
- **Layers** around it: scenery, wind with its lines, and things that fall and bounce off. Each has degrees from quick to fine.
- **An engine with cylinders** ([picture](FEATURES.md#the-engine-behind-the-layers)): choose how many there are, their firing order, also by a formula, their speed, and how many wheels run beside each other or one after another. Only what a change touches fires. A counter wheel does it all in the opposite order and has to come to the same result.
- Hints nobody asked for: separate pieces, a body that would tip over or hang in the air, walls too thin to show, each with a way to mend it.
- STL files for 3D printers, the picture, a run with balls, and the body into the packing box.
- "A body in three dimensions" among the new projects, and three examples: a car in the wind, a vase full of marbles, a house in the snow.
- "Into a body" on what you draw in Shapes. "Keep" makes a project of what is in Shapes and Bodies.

## 0.8.8.0 - 2026-12-26 - The Studio opens up

### Added
- **The Studio opens into circles of its own** ([picture](FEATURES.md#studio-shapes)): "Shapes" in the middle, "Blocks" beside it, and dashed circles for the game builder and for tools and faces.
- **Shapes:** every tool of the mini studio at full size. What you made waits below as a container or a unit, with a name.
- "Formula", a new drawing tool, also in the mini studio: an outline from a rule, with eight to start from.
- "A shape of your own" among the new projects.
- A height makes a unit solid, and "As a filler" lets it fill what other things leave over, both in the packing box.

### Changed
- The block page moved from `/studio` to `/blocks`. "Draw a shape" behind the "+" opens the Studio.

### Fixed
- Fixes KI-64: since 0.8.4.0 the Studio and the "Arrange" of the mini studio kept their choices under the same name, so each could wipe out the other's. A formula you had there is found again.

## 0.8.7.0 - 2026-12-26 - Textbook

### Added
- **Textbook** ([picture](FEATURES.md#textbook)), the sixth circle: 17 short chapters and a list of words. Walks through each tool with "Show me", ideas with eight figures that move, how to set up a problem, and questions that check your answer.
- A new circle of PlayCED appears once in a home screen you have changed yourself. Take it away, and it stays away.

## 0.8.6.0 - 2026-12-26 - Calculator and Playground

### Added
- **A real calculator** ([picture](FEATURES.md#calculator)): keys, a tape, a memory, angles in degrees or radians, and lines as people write them, such as `2pi`, `√16` and `200 + 10%`. Every step has its reason, every number can be moved, and it says from where to where there is an answer.
- Formulas to take, the ready-made blocks and your formula from the Studio, straight into the calculator. The tape can become a formula sheet.
- **A first game** in the Playground ([picture](FEATURES.md#playground)): "Make room". Bring 3 to 37 coins into the smallest ring, against the engine and against the best anyone has published.
- "Just a calculation" among the new projects.

### Changed
- The calculator has three sides: "Calculate", "Formula sheet" (the playground of before) and "How many fit" (the calculator of before). Their pages are `/calculator`, `/sheet` and `/fits`, and what this browser kept in them is still there.
- Pictures for the guide may take 3.4 MB together instead of 3.

## 0.8.5.0 - 2026-12-26 - Projects

### Added
- **Projects** ([picture](FEATURES.md#projects)): PlayCER begins with "Make a new project". You say what you want to solve, and the right tool opens with it.
- Sixteen examples across all tools, new ones among them: a camera case with foam, the smallest gift box, oranges in a crate, drones in a corridor, and cost and material.
- "Keep" makes a project of the question you have open. Your projects stay in this browser and can be saved as files and opened again.
- "+ Another kind of unit" on the main screen goes on in the packing box with your unit and container.
- Metres, for corridors and wind farms.

### Changed
- The three tabs of PlayCER are gone. "Projects" at its top leads from one to the other, and what is open goes on.
- The starting pages of the playground are among the examples.

## 0.8.4.0 - 2026-12-26 - Studio

### Added
- **Studio**, with a first block coder ([picture](FEATURES.md#studio-formulas-from-blocks)): build the formula that places units by pressing or dragging blocks. Each block can show what it gives for one unit, and the picture shows the formula alone or what the engine makes of it.
- Text and blocks are two views of the same formula. "Place it in PlayCER" hands it on and changes nothing else there.
- "Draw a shape" behind the "+" opens the drawing window.

## 0.8.3.0 - 2026-12-26 - PlayCER, a plus and a bar

### Added
- **PlayCER**: placing, packing and space are one tool with three sides, "Flat", "Packing box" and "Space" ([picture](FEATURES.md#the-home-screen)). Each side keeps its work, and your unit and container can come along.
- **A small "+" circle** beside the news: open a file, add a plugin or a page, report a problem, and choose which tools have a circle.
- **Open a file on the home screen**, or drop it there. A run, a look, a sheet, a unit or a plugin goes to the tool that reads it.
- **A bar at the bottom** ([picture](FEATURES.md#the-bar-at-the-bottom)): a thin line that rises when the pointer comes near, with the opening screen, looks, text size, full screen, a clock with a month, and "About". Every part can be switched off.
- **Pages and bar parts of your own** in `faces/own`. The README there has one of each to start from.

### Changed
- The home screen has five circles in place of seven: PlayCER, Calculator, Studio, Playground and Classroom. Studio and Classroom are planned.
- "Look", "Citations" and the opening screen moved from the foot of the home screen into the bar, the workshop behind the "+". Old links go on working.
- "Place" in the basket goes to the side of PlayCER you see.

## 0.8.2.0 - 2026-12-26 - Packing box

### Added
- **Packing box**, a new room at home ([picture](FEATURES.md#packing-box)): two boxes, three circles and a shape of your own, each with its own clearance, in one box. Fit them into the box you have, or find the smallest one.
- **Foam:** squares to pull out, shown and counted, or holes to cut, saved as SVG or DXF.
- **Fillers:** a thing without a number goes in last, as many as fit.
- A drawing at true size to lay on the foam, positions for a spreadsheet, and runs that are checked again when they are opened.

### Changed
- The home flower has room for more than six doors.
- Shapes with corners can have room added all around (contracts 26 and 41). Saved runs stay as they are.

## 0.8.1.0 - 2026-12-26 - Honest acknowledgements

No GitHub Release was made of 0.8.0.0. The first one waits until the record below is complete.

### Added
- **The citation page says what is still missing** in the record of AI models: help from before 0.6.4.0 and from outside this repository, and models whose exact name was not written down.
- `tools/find_models.py` reads chat exports on your computer and finds which model each chat used. It writes only model, maker, dates and the number of chats, and only when you say so. `--note` takes what you know yourself.

### Changed
- `tools/make_release.py` makes nothing before Zeflrur has said that this record is complete.

## 0.8.0.0 - 2026-12-26 - Tier: Three dimensions

### Added
- **Space**, a new room at home ([picture](FEATURES.md#three-dimensions)): balls in a box, a tube or a ball. Place a number of them, fill the container, or find the smallest one, also when only its height may change.
- **Three ways to place them.** In neat layers, tried in every direction, and in a box pulled apart until they reach the walls. Poured in, where each ball falls and rolls until it lies still. By a formula of yours, which says from where each ball comes on its way to the middle. "Try the other ways too" puts all three beside each other.
- **Look inside:** a picture you can turn, a cut at any height seen from above, and how full each height is. Press a ball to see where it lies and which ones it touches.
- **How good it is:** beside what poured and shaken balls reach, the densest there is, and how many balls can never fit. All with their sources.
- Positions for a spreadsheet, the picture, and the whole run as a file that is checked again when it is opened. The main screen says where such a run belongs.
- The engine needed no change for this: it checks every ball by the same rules as every unit on the plane.

## 0.7.39.0 - 2026-12-26 - Your own colors

### Added
- **Your own colors** ([picture](FEATURES.md#your-own-colors)), in "Look": every color of PlayCED by its name, in layers from the grounds to what is drawn. An example shows what it touches on a part, on a module and on the whole system, and "Show it on this page" lets it blink wherever it is used.
- **Tips while you choose:** what is hard to read and by how much, with "Mend it" for the nearest shade that can be read, and what eyes see that see red and green alike.
- A look is saved in this browser under its name, or as a file to pass on. It is worn by every screen, the sandbox and the Control Center too.

## 0.7.38.0 - 2026-12-26 - Show what went wrong

### Added
- **"Report a problem" shows what went wrong** ([picture](FEATURES.md#report-a-problem)). "Note what I do" writes down each click and choice as a step, with the settings it changed and the mistakes that followed. "Point at a part" picks a button, box or picture without pressing it. Beside each step is room for what happened then.
- **A picture to mark**, made by the page itself: highlighter, frame, step numbers, and a cover for what nobody should see. Copy it, save it or take it out again.
- **Which code works together there**: for each part, the functions that read it and what those call in other files. It is read from the code that runs in the page, your plugins too, so it is never out of date and hides nothing.
- "Save as one file" keeps steps, parts, settings and pictures for a person or a program that looks for the cause.
- `docs/REPO_MAP.md` says for every file what it is for, which files it uses and which use it. A test refuses a file that does not say what it is for.

## 0.7.37.0 - 2026-12-26 - Citations, and the way back

### Added
- **The citation page** ([picture](FEATURES.md#citations)), from the home screen and from every "About": how to cite PlayCED with buttons that copy it, which AI systems helped, and every work PlayCED builds on. Its design is by Zeflrur and Claude.
- **Every release says which model worked on it.** `tools/bump_version.py` asks for it (`--by "Claude Opus 5.6"`), and the citation page shows it.
- A gate: `tools/check_docs.py` and `tools/make_release.py` refuse when the citation page and `SOURCES.md` do not name the same works, or when nobody is named for the last release.
- **News on the home screen**: the newest lies open beside the doors at the first start and after an update. "Make it small", or going on to a tool, turns it into the small circle between two doors.

### Fixed
- **There is a way back from another build, from safe mode and from the old engine.** A strip at the top says which one runs and leads back. An older build cannot show that, so the Control Center stays open beside it and does. Starting PlayCED again no longer leads into the old build. The list of builds names their versions.
- In 0.7.35.0 and 0.7.36.0 a first visit that opened a tool at once was taken for an update, and the news window stood in the way.

## 0.7.36.0 - 2026-12-26 - Report a problem, and a release helper

### Added
- **Report a problem** ([picture](FEATURES.md#report-a-problem)), in the About window: version, browser, plugins, settings and the last mistakes of the page in one text. You read and change it, then copy it or open the form on GitHub with it. Nothing is sent by itself.
- **`tools/make_release.py`** makes everything a GitHub Release needs from the last commit: the single-file programs, checksums and the text. It publishes nothing.
- `tools/bump_version.py doi` puts the DOI from Zenodo into `CITATION.cff` and the README.
- Forms for problems, ideas and changes on GitHub.

## 0.7.35.0 - 2026-12-26 - What's new

### Added
- **What's new** ([picture](FEATURES.md#whats-new)): after an update PlayCED shows once what it can do now, with pictures, and where to ask. The home screen and "System & Settings" bring it back.
- A plugin can say what is new in its version, with a picture and a link to its help: `meta.news` ([contract 36](docs/KERNEL_CONTRACTS.md#36-what-is-new)). It is shown as text, once, and never while a sweep runs.

## 0.7.34.0 - 2026-12-26 - Light, dark and high contrast

### Added
- **Light, dark and high contrast** ([picture](FEATURES.md#look-and-text-size)), for every screen and every picture. "Like this computer" follows the setting of your system. Dark stays the usual look.
- **Colors that are easy to tell apart** for eyes that see red and green alike. Tests work out what such eyes see and compare the colors.
- **Larger text:** three sizes for everything on the home screen.
- For plugins: `FDIP.color(name)` gives a color for a drawing, and `FDIP.openLook()` opens the choice ([contract 34](docs/KERNEL_CONTRACTS.md#34-the-look-of-the-screens)).
- On touch screens buttons and boxes are at least 44 points high, and the pictures of the main screen have a text for screen readers.

### Changed
- Every color has a name now, also in pictures. In each look, text stands out from its ground by 4.5 to 1 or more (checked).
- "About" is one window for all three programs, in one file.
- The pictures in the documents are WebP files, a quarter smaller.

## 0.7.33.0 - 2026-12-26 - The mini studio in parts

### Added
- **A brush** ([picture](FEATURES.md#the-mini-studio)): paint the areas to keep free, or rub them out. On a border or a unit it adds to the shape or cuts from it. Its size and tip are at the side. Asked for by Zeflrur.
- **Reverse:** what was kept free becomes the room, and everything else is kept free.
- **A lasso:** draw a loop round some corners and areas, then move or remove them, or choose all the others.
- **Tools and panels are parts** ([contract 35](docs/KERNEL_CONTRACTS.md#35-parts-of-the-mini-studio)). "Arrange" leaves parts out, changes their order and brings the usual one back. A plugin can add a tool, a panel or one more setting for a tool, replace a built-in one, or bring a whole set: [how](docs/PLUGINS.md#tools-and-panels-of-the-mini-studio).
- "Expand" uses the whole window. Each tool has a key of its own.

### Changed
- **The drawing window is now the mini studio,** laid out anew ([picture](FEATURES.md#the-mini-studio)). The tools stand at the left. What the chosen one can do unfolds at the right and folds away when you take another. Above are three groups: what you design, steps, and how you look at it. "Use" is always in sight.
- Ready-made shapes are in one tool with small pictures, with your last drawing and the container you have.
- Millimetres or inches moved from the top to "Size and units".
- Panels that are folded say what they hold.
- An empty board shows the container you have as a dashed line.

## 0.7.32.0 - 2026-12-26 - Shapes in one section

### Changed
- **One section "Shapes" on the main screen** ([picture](FEATURES.md#shapes)): the container, the unit and the areas to keep free. Each has its own part with a small picture of what it is now and its own way into the drawing window. Before, that way was found only under the container. Asked for by Zeflrur.
- **"Sizes" is now "Size and units".** It holds every number: millimetres or inches, the container, the unit, the edge margin and how many units.
- "Draw your own" is beside the unit at all times. Before, "Drawn shape" had to be chosen first.

## 0.7.31.0 - 2026-12-26 - The sandbox at home

### Changed
- **The sandbox and the Control Center open and close like every other tool** ([picture](FEATURES.md#the-home-screen)): in this window, with "Own window" and "Close" at the top. Decided by Zeflrur on 2026-12-26. The sandbox says once that it runs code nobody has checked. If it stops answering, the home screen says so and can start it anew.
- **"Tools" at the side is now "Home",** and the home screen has its name on it. When tools are open, the point in its middle says "Back" and where that leads. "Close" is only on what it closes.
- **One place for the ways:** the links "Home", "Calculator", "Playground" and "Main screen" inside the tools are gone. A page that stands alone has one link, "Home".
- Leaving Safe Mode is a button in the Control Center.

### Fixed
- **A plugin that was only being tested could install itself,** and could reach what the sandbox page reaches. It now runs in a page of its own without files, network or storage. If you tested a plugin you do not trust with an earlier version, look through `plugins/`.
- A plugin that never comes to an end froze the sandbox. It is stopped after 8 seconds, and the sandbox says why.

## 0.7.30.0 - 2026-12-26 - One look for every screen, and a new sandbox

### Changed
- **One look for every screen.** The main screen, the sandbox, the Control Center and the built-in parts now take their colors from `faces/face.css`, as the home screen, the calculator and the playground did. A color is changed in one place. Asked for by Zeflrur.
- **The sandbox has a new layout** ([picture](FEATURES.md#plugins)): the plugin on the left, what happened and how it looks on the right, and plain words on the buttons. "Push to FDIP Host" is now "Add to PlayCED". It was one page with eight patches on top of each other; those files are gone, and what they did is part of the page. `sandbox_plugins/` stays for upgrades of your own.
- The Control Center uses plain words too.

### Fixed
- The sandbox's own template failed its own test, and so did every plugin that ends in `(window.FDIP)`.
- The sandbox said "PASS" although something the plugin had added failed.
- Testing an upgrade for the sandbox changed the page that tested it.
- A mistake in the code is shown with its line.

## 0.7.29.0 - 2026-12-26 - PlayCED opens with itself, in one window

### Added
- **You choose the opening screen** ([picture](FEATURES.md#the-home-screen)): what you had open, all tools, or one tool. It is at the bottom of the home screen.
- **The sandbox and the Control Center have a door on the home screen,** and both lead back to where you were.
- **Quit** in the Control Center stops everything that was started.

### Changed
- **PlayCED opens with itself, in one window.** The icon and `python3 fdip_launcher.py` go straight to the home screen, and its doors are open already: nothing has to be pressed first. Decided by Zeflrur on 2026-12-26. `python3 fdip_launcher.py --control` opens the Control Center first.
- "Home", "Calculator" and "Playground" on the main screen open beside it in the same window. The main screen stays as it is meanwhile, also while a sweep runs.
- Starting PlayCED a second time brings back the one that is running.
- Closing or leaving the page while a sweep runs asks first, because the sweep would be lost.

### Fixed
- **PlayCED moved to another address when it was started again within a minute (KI-61).** The browser keeps settings, basket and run history for each address, so they seemed to be gone.
- "Safe Mode" did nothing while the main screen was running already. Now it starts anew without plugins.
- "Playground" in the calculator's pane put the playground into a pane that still said "Calculator".

## 0.7.28.0 - 2026-12-26 - A menu on right-click

### Added
- **A menu on right-click** ([picture](FEATURES.md#right-click)). It offers what belongs to the spot: save the picture, remove a corner, turn a shape, put a setting back, run a kept run again. A long press on a touch screen and the menu key do the same. Asked for by Zeflrur.
- For plugins: `FDIP.addMenu({ id, where, items })` adds entries ([contract 33](docs/KERNEL_CONTRACTS.md#33-the-menu-of-a-right-click)). The engine is untouched; the menu is one small file, `core/fdip_menu.js`.

## 0.7.27.0 - 2026-12-26 - Turn, mirror and stretch in the drawing window

### Added
- **Turn, mirror, move and stretch what you draw** ([picture](FEATURES.md#turn-mirror-and-stretch)): a border, an area to keep free or a unit. Press "Whole shape" and use the handles, or type the degrees. "Lay it flat" straightens a shape from a tilted photo. Asked for by Zeflrur.
- **One drawing window for everything.** Choose "Container", "Areas to keep free" or "Unit" at the top. What you drew for one stays while you draw the other, and one press uses both.
- **Millimetres, centimetres or inches can be chosen in the drawing window,** and so can the unit that fills the border.
- **Copy and paste** (Ctrl + C, Ctrl + V), also from one kind to another: a border becomes a unit, a unit becomes an area.
- More shapes to start from: circle or oval, hexagon, T, plus, star, and the container you have.

### Changed
- "Copy" beside an area is now called "One more", because "Copy" keeps the shape for pasting.

### Fixed
- The sandbox refused a sound plugin when a bracket stood inside one of its texts, such as `"["`. Now the browser's own reader decides, and the bracket count is only a hint.

## 0.7.26.1 - 2026-12-26 - How to cite PlayCED

### Added
- `CITATION.cff`: GitHub shows "Cite this repository" with a ready reference to PlayCED. Its version and date move with every release.

### Fixed
- The README still said that a stopped sweep keeps only its settings. Since 0.7.26.0 it keeps the attempts that were done.

## 0.7.26.0 - 2026-12-25 - Stop keeps what is done

### Changed
- **Stop keeps what is done (KI-57).** The best attempt that was finished is the result, with everything that belongs to one: cut file, saved run, run history. The summary, the run history and the comparison say that the run was stopped, and after how many attempts. An attempt that is half built is not one, and a size search that is stopped keeps nothing. This replaces the decision of 2026-12-16 that a stopped sweep leaves no record. Its reason, the record of an older run left standing, stays covered by a test.

## 0.7.25.0 - 2026-12-25 - Nothing claimed that is not so, nothing lost

A deep playtest of 0.7.21.0 by Claude Sonnet 5.6, and its review of the roadmap, led to this release. Its findings were reproduced here first. It is a model of the same family as the author.

### Added
- **The result is read back from the layout.** "Closest units" in the summary is measured on what was placed, beside the gap you asked for. If the two differ, it is red.
- **Your settings are there again after a reload.** "Usual settings" puts everything back, and "Undo" brings yours back.
- **A drawing you closed without using it waits for you** in the drawing window.
- **Every window has the same manners:** Back and Esc close it, the keyboard stays inside it, and screen readers know it as a window.
- **The browser holds the app to its word.** A page of PlayCED may talk only to the program on your computer. Tries to reach anything else are stopped, noted, and counted under "About". This is a seatbelt, not a wall: see [contract 32](docs/KERNEL_CONTRACTS.md#32-what-a-page-may-do).

### Changed
- **One gap, one place (KI-55).** "Tolerance & Clumping" now shows and changes the gap under "Placement". It used to make a second gap after placing, which often failed. Saved runs with such a gap still open and check as before.
- Small fillers are drawn quieter than the units you asked for.
- Pressing "Stop" now says that "Pause" keeps your place. A stopped sweep still keeps no result, as decided on 2026-12-16 (KI-57, open).

### Fixed
- **A gap set in "Tolerance & Clumping" was often not made,** and the sidebar still said it was there **(KI-55)**.
- **"No overlaps" stood beside a layout with overlaps you had asked for (KI-56).** Now it says how far units overlap, and no longer calls more than 100% "covered".
- **Closing the drawing window threw the drawing away (KI-58).**
- **Back left the app** while the run history, a sweep set or a small window was open **(KI-59)**.
- **Built-in parts are protected (KI-60).** They can be switched off, but no longer replaced or removed from the page. If one has changed on your computer, PlayCED says so.

## 0.7.24.0 - 2026-12-25 - A home screen, and things you can carry

### Added
- **A home screen** ([picture](FEATURES.md#the-home-screen)): one point that opens into the tools. Two of them can stand beside each other, or in windows of their own for a second screen. It comes back as you left it. Open `/home`, or press "Home Screen" in the Control Center.
- **Carry things between tools.** Drag a unit, a container or a whole question onto the main screen, from the calculator, from the basket on the home screen or from another PlayCED window. Every drag also has a button. Nothing starts by itself, and "Undo" puts back what was there.
- **A basket** keeps the things you drop into it. Six ready-made ones are there from the start, such as an A4 sheet.
- Drop a saved run on the main screen to open it.
- For whoever adds a tool: the rooms and the ready-made things are a list in `faces/home.json` ([contract 31](docs/KERNEL_CONTRACTS.md#31-the-home-screen)), and `core/fdip_things.js` packs and checks what is carried ([contract 30](docs/KERNEL_CONTRACTS.md#30-things-that-are-carried)).

### Changed
- PlayCED's own pages may show each other inside themselves. Other sites still may not.

### Fixed
- **Labels and cards with rounded corners were placed askew, and fewer than a plain grid holds (KI-54).** On an endless floor they fit tighter askew, and only that was tried. Now a plain grid is tried as well: 24 rounded squares of 50 on a sheet of 300 by 200 instead of 17, and 31 labels on an A4 sheet instead of 27.

## 0.7.23.0 - 2026-12-25 - Results you can work with

### Added
- **The graph in the results can be used** ([picture](FEATURES.md#look-at-every-attempt)). Point at an attempt to see its layout and its numbers. Click it, and the whole window shows that attempt: picture, summary, replay, cut file. "Back to the winner" leads back.
- **Choose what each axis shows:** units, fillers, share covered, container size, offset and more. In Fit the graph starts with the sizes that were tried and how many units each one held.
- "Wide view" shows the graph large, with the layout beside it. Arrow keys go from point to point, and "As a table" gives the same numbers in rows.
- **Change it and run again, without leaving the results** ([picture](FEATURES.md#change-it-and-run-again)). Beside the summary you can set the smallest gap, the room along the edge and more. The answer stands beside the numbers from before, and one press goes back.
- **Can it be cut?** The results say so at once: type the width of your cut there. It is the same check as in the cut file window, which is one press away. That button moved here from "Exports".
- For plugins: `FDIP.getAttempts()`, `showAttempt`, `getShown`, `watchShown` and `attemptLayout`, and for the engine `attemptTable` and `attemptRecord` ([contract 29](docs/KERNEL_CONTRACTS.md#29-looking-at-every-attempt)).

### Changed
- Attempts in rows and attempts by the formula have their own color and shape in the graph.
- The cut file window and the results give the share left over of the same area, so they no longer say 32.8% and 33.7% for one sheet with areas kept free.

## 0.7.22.0 - 2026-12-25 - A better first answer

A sweep of 0.7.21.0 with the eyes of someone who sees it for the first time led to this release. Its findings were reproduced here first.

### Added
- **Fill and Fit try rows as well as your formula,** and the better one wins ([picture](FEATURES.md#choose-the-goal)). On a sheet of 300 by 200 with units of radius 12.5 that is 104 units instead of 79. In Fill, half of the attempts are in rows; their number stays what you asked for. "Try rows as well" switches it off.
- **Fit is quicker and finds smaller containers.** Rows search first, then the formula has to beat them. Five of six questions that took 12 to 48 seconds here now take 1 to 5, and all six containers came out smaller.
- **Start is always in sight,** with the small picture of what will run. It stays when you scroll the controls or hide them.
- **PlayCED fits on a phone:** the picture first, the controls under it, Start at the bottom.

### Changed
- **One set of words.** The sidebar now says everything as the calculator does: "Container radius" for "Outer Reference Radius", "Goal" for "Solve Mode", "Placement" for "Overlap & Formula". The letters that formulas use stand behind them.
- What your goal has no use for is hidden, such as the number of units when you fill a container.
- Every way to the results is called "Results" or "See the results". The share that is covered is no longer said four times.
- "Try it" stands under the name of each example, so it can be seen without scrolling.
- When all attempts come out equally good, the summary says so. Print is 12 px or larger, and every box and slider has a name for screen readers.

### Fixed
- **Fill said that units "did not fit" or were "more than" a number (KI-52)** that Fill does not use.
- **On a phone the picture was 25 px wide (KI-53),** and without the controls there was no Start.

## 0.7.21.1 - 2026-12-25 - Fixes from a third review

Claude Sonnet 5.6 reviewed 0.7.21.0 by running it, with geometry code of its own. It found no overlap and nothing outside a container in about 1,800 layouts. Each of its findings was reproduced here before it was fixed. It is a model of the same family as the author, so this is a useful second look, not an independent audit.

### Fixed
- **A cut line could cross itself and cut into the part (KI-48).** It took a drawn shape with a notch whose mouth is a little narrower than the cut. The whole line is checked now, not only its corners, and such a shape is refused. Compared with another geometry library on 28,000 awkward shapes, no line is wrong and none is refused without need.
- **Trying an example threw away a border or unit you had drawn (KI-49)** when a ready-made shape was chosen at that moment. "Back to my settings" brings your drawings back too.
- **"Use its settings" did not bring back everything from a saved run (KI-50).** "First offset" was missing. A Fit run came back with the size it ended with, not the one it started with, and a hexagon came back as a drawn shape. All three could give another layout without a word.
- **In Fit, the proven limit could lie a hair above a size that works (KI-51),** by about 0.005% for units that are not circles. It is now the last size that surely fails.
- **Rows missed perfect fits for some shapes with dents.** Such shapes lock into each other corner to corner, and the search now looks at those places directly. Of the 473 shapes made of four to eight squares that can fill a plane with one or two in the pattern, it misses 2, where it missed 13 before. When all stand the same way it misses none of 200, where it missed 32. A saved run is still worked out the way it was.

### Changed
- The texts say that rows look for the tightest pattern, and no longer promise that they find it. The graph says "Best pattern found".
- [Contract 23](docs/KERNEL_CONTRACTS.md#23-yardsticks-corefdip_limitsjs) says that other shapes are compared too.
- Tests: three deliberate breaks that no test noticed are caught now, and one test sends every setting through a saved file and back.

## 0.7.21.0 - 2026-12-25 - Examples

### Added
- **Examples** (roadmap K5.1, K5.2, [features](FEATURES.md#try-an-example)) Six real questions with all their settings, ready to run: brackets from a scrap sheet, quarters on a tray, the head of a sunflower, a wind farm at sea, the pentagon puzzle and 37 cables in one pipe. Each says what to look at, and names the source of every number that is not ours.
- Your own settings wait while you try one, and come back with one press. Whoever opens PlayCED for the first time is shown the way there.
- **Rows fill up what is left.** With units of other shapes, "In Rows" now looks for room that the pattern leaves at a slanted border or beside an area kept free, and puts more units there, each touching two others or one and the border. In the bracket example that gives 29 in place of 26.
- For developers: plugins can bring examples with `registerExample` ([contract 27](docs/KERNEL_CONTRACTS.md#27-examples)).

### Changed
- Placing shapes with many corners takes about a third of the time.

## 0.7.20.0 - 2026-12-25 - Your own units

### Added
- **Draw your own unit** (roadmap 3.1, [features](FEATURES.md#draw-your-own-unit)) The drawing window also draws the thing you want to place: click its corners, draw it by hand, type its size, round its corners or take it from a picture. While you draw, it shows how the shape fits together with others like it and how many your container would hold.
- A drawing with more than 64 corners is made simpler, and the window says by how much.
- **Cut files for every shape** ([features](FEATURES.md#make-a-cut-file)) Squares, capsules, hexagons and shapes you drew go into SVG and DXF too. The line for the tool runs round an outer corner in a true arc and keeps the same distance everywhere; a slot too narrow for the cut is refused. Gaps are measured by code that shares nothing with the engine, and every file is read back and measured, arcs included.
- For developers: a border maker with `units: true` can draw units ([contract 24](docs/KERNEL_CONTRACTS.md#24-drawn-borders-corefdip_boardjs)), and cut plans may hold lines with arcs ([contract 22](docs/KERNEL_CONTRACTS.md#22-cut-files-corefdip_cutjs)).

### Changed
- Tests: room for the pictures in `docs/images` is 3 MB now, up from 2.5 MB.

## 0.7.19.0 - 2026-12-25 - Units of other shapes

### Added
- **Units of other shapes** (roadmap 3.1, [features](FEATURES.md#units-of-other-shapes)) Squares, rectangles, hexagons, triangles, pentagons, octagons and capsules, with square or rounded corners, beside today's circles. Choose one under "Unit Shape".
- They work with every goal, container, margin, gap and area kept free, and with run history, compare, sweep sets, saved runs, the calculator and the drawing window.
- **How they stand:** turned as it fits best, all the same way, or away from the middle, turned by any angle.
- **In rows** PlayCED finds the pattern that repeats with the least room between units, where every second one may stand upside down. Triangles, squares, rectangles and hexagons cover everything; pentagons, octagons and capsules reach the densities known from the books.
- Small fillers are small copies of the same shape, in that same pattern.
- **How good is it?** compares them with rows and with a limit by area, which is proven but not as sharp as the one for circles.
- The graph shows how much the best repeating pattern of the chosen shape covers. The table of positions says how every unit is turned.
- For developers: the geometry `flat_shapes` in `core/fdip_shapes.js`, a module that stands beside the circle and uses only what the kernel offers to everyone, and [contract 26](docs/KERNEL_CONTRACTS.md#26-units-of-other-shapes).

### Changed
- "Clumping" pulls shapes straight together as far as they can go. Its own overlap or gap is for circles; with other shapes you are asked to set the gap before placing.

### Notes
- Circles are placed as before: every layout with circles is the same, to the last digit.
- Other shapes never overlap. When an overlap is set, you are asked first.
- Not yet: shapes you draw yourself, and cut files for them. Both come next.

## 0.7.18.1 - 2026-12-25 - Docs, tests

### Added
- **[SOURCES.md](SOURCES.md)** names everyone whose work PlayCED uses: the tables and proofs behind the numbers, the methods, and the file formats, each with a link and where it is used. The About window links to it. Until now the sources stood in code comments, a data file and this changelog only.
- A test keeps it complete: a link in `core/`, `data/` or `experiments/` that is not in it fails.

### Changed
- "Where it is going" in the README says what is next today.

## 0.7.18.0 - 2026-12-25 - Keep areas free

### Added
- **Keep areas free** (roadmap 3.8, [features](FEATURES.md#keep-areas-free)) Bolt holes, knots, stains: mark them, and no unit goes there. Draw them round or in any shape, in every container, by hand, by size or from a picture. Copy one, put one in each corner, or repeat it round the middle.
- Every goal and placement keeps out of them, and so do small fillers, clumping, the replay and the backup engine. The edge margin counts around them too.
- A shape found in a picture can bring its openings along as areas to keep free.
- **Cut files know about them:** the check measures the strip beside every area, and the areas can go in the file on a layer of their own, to look at only.
- "Covered" and "left over" leave the areas out. Their size is measured exactly, also when they overlap or stick out of the border.
- The proven limit now also uses the free area, which makes it sharper for shapes with a bay and for containers with areas kept free.
- For developers: the setting `zones` and [contract 25](docs/KERNEL_CONTRACTS.md#25-areas-kept-free).

### Changed
- When not even one unit fits, the question names the container and the areas, and offers to change them.

### Fixed
- **KI-47** When not even one unit fitted but small fillers did, nothing was said and the picture showed fillers only. Now you are asked, as when the container stays empty.

## 0.7.17.0 - 2026-12-25 - Draw your own border

### Added
- **Draw your own border** (roadmap U.19 and part of U.7, [features](FEATURES.md#draw-your-own-border)) A window with a grid: click corners, draw by hand, start from a shape, or type every length. It snaps to the grid and to level, upright and slanted lines, rounds corners, and has undo and redo. While you draw it shows how rows would fill the shape and how many units can never fit. It ends with "Is this your border?".
- **From a picture:** open a photo or drawing, click on the shape, and its edge is found. Two points with a known distance give it its real size. The picture stays on your device.
- **The question beside Start Sweep:** a small picture of the container with one unit at the same scale, and the settings in words. It says so when not even one unit fits.
- Your last drawing is kept, also when the page is closed.
- For plugins: `FDIP.registerBorderMaker` adds another way to make a border, `FDIP.board` holds the drawing work without a screen ([contract 24](docs/KERNEL_CONTRACTS.md#24-drawn-borders-corefdip_boardjs)), and `FDIP.limits.previews` says what a container could hold.

### Changed
- "Click-to-Draw Polygon", "Clear Trace" and the picture behind the viewports moved into the new window. Fixes KI-9.
- A drawn border is described by its width and height, not by a radius.
- Pictures of squares, hexagons, sheets and drawn borders fill their space, so they are up to half as large again.

### Fixed
- **KI-46** A sweep with "Custom" chosen and nothing drawn quietly used a circle. Now you are asked to draw it, or to take the circle. A border whose sides cross is refused too.

## 0.7.16.0 - 2026-12-25 - How good is it?

### Added
- **How good is it?** (roadmap 3.13 and U.6, [features](FEATURES.md#how-good-is-it)) The results and the calculator show your layout beside plain rows, the best known layout and a proven limit that no layout can pass. If rows hold more, one button tries them.
- The best known layouts for up to 100 circles in a circle come from Eckard Specht's [Packomania](https://www.packomania.com/cci/cci.html), in a data file that names its source. Every number was checked against the densities the same source lists apart.
- The proven limit uses the bound of Oler (1961) and holds for every container, drawn shapes included, together with the proven best layouts of up to 19 circles.
- For plugins: `FDIP.limits` ([contract 23](docs/KERNEL_CONTRACTS.md#23-yardsticks-corefdip_limitsjs)), the place `results.yardstick`, and `kernel.rowArrangement`.

### Changed
- **The line at 90.69% in the graph is no longer called a limit** when there are small fillers, because a layout with fillers can pass it (KI-45). It says what it is: the density of equal circles on an endless plane. Beside it stands 95.03%, the most with small fillers of this size.

## 0.7.15.0 - 2026-12-25 - Placement in rows

### Added
- **Placement in rows** ([features](FEATURES.md#place-in-rows)): "In Rows, No Formula" under "Placement Mode" puts units in staggered or straight rows and picks the arrangement that holds the most. It is a plain yardstick for the formulas, and often the best way to fill a sheet: 104 discs of 25 mm on a sheet of 300 by 200 mm, where the Swirl formula places 79.
- "Compare with other formulas" and sweep sets can put rows beside the formulas.
- Small fillers sit right in the middle between the units of a row.
- For code: `mode: "rows"`, `rowsText`, and a propose stage may answer `{ done: true, message }` when it has no more places ([contract 5](docs/KERNEL_CONTRACTS.md)).

### Changed
- **The calculator starts with rows,** because they give the best quick answer. A formula is one choice away under "More settings", and your last question is kept as before.
- An attempt that ends early shows its fillers and its efficiency at once, not only after the sweep.

## 0.7.14.0 - 2026-12-25 - Cut files

### Added
- **Cut files for laser cutters and CNC machines** (roadmap U.6, 3.5 and 3.6, [features](FEATURES.md#make-a-cut-file)): SVG or DXF at real size, in millimetres or inches. Cut out the circles, or cut them as holes, with the lines moved for the width of your cut.
- **A layout that cannot be cut is not written.** The file code measures every gap itself, apart from the engine, marks what is too tight, and offers to place the units again with the room your cut needs. Every file is read back and compared with the plan before you get it.
- What is left of the sheet, how long the cut is, and what each piece costs.
- "Small Fillers Keep the Whole Gap": a gap you ask for then holds beside small fillers too. Off by default, so layouts stay as they are.
- For plugins: `FDIP.cut` ([contract 22](docs/KERNEL_CONTRACTS.md#22-cut-files-corefdip_cutjs)), `FDIP.runAgain(changes)`, and `ctx.fillerTolerance` for a stage.

## 0.7.13.0 - 2026-12-25 - Rectangular sheets

### Added
- **Rectangular sheets** ([features](FEATURES.md#shape-the-container)): choose "Rectangle" as the container and type its width and height. Every goal works with it, in the main screen, the calculator and sweep sets. "Fit" keeps the proportion and finds the smallest sheet.
- For code: the settings `width` and `height`, `rectangleOf` and `containerWords`.

### Changed
- Areas that stand together use one unit, so they can be compared at a glance.

## 0.7.12.0 - 2026-12-25 - Real sizes

### Added
- **Real sizes** (roadmap 3.9 and U.6, [features](FEATURES.md#work-in-real-sizes)): work in millimetres, centimetres or inches. Every screen shows real lengths and areas, pictures get a small ruler, and tables name their unit. Changing the unit never changes a layout, and a saved run records that its numbers are millimetres.
- **Edge margin:** a strip along the edge of the container that stays free, for every goal and shape.
- For code: the settings `length` and `margin`, `LENGTH_UNITS`, `lengthText`, `areaText`, `fineness` and `FDIP.getUnit` ([contract 20.3](docs/KERNEL_CONTRACTS.md#203-real-sizes)).

### Changed
- **"Rerun to check" no longer asks** when the formula of an opened run is plain arithmetic, as decided by the maintainer. It still asks when the formula is code.
- The summary says what a size means: "Circle of radius 160" and "Square with sides of 320" instead of "Circle 160" and "Square 160".
- Small layouts fill the picture; before, anything under a radius of 80 was drawn small.
- The replay animation in these pages is larger, sharper and a third of the size.

### Fixed
- **Units with a radius under 0.5 were placed too far apart (KI-44),** because some steps of the engine had a fixed length. Units with a radius under 3 now get those steps in proportion, so a design in small numbers comes out like the same design in large ones. Layouts with larger units are unchanged. No picture: the gaps look like any other gap.

## 0.7.11.0 - 2026-12-25 - Take a run with you

### Added
- **Save the replay as a video** (roadmap U.5, [features](FEATURES.md#take-a-run-with-you)). It films the replay from the start, at the speed you chose, and ends on the finished layout.
- **Save positions as a table:** every unit with its place and size, for a spreadsheet or another program.
- **Save formula as text:** the formula, what each name in it stands for, and what it gave.
- For plugins: `FDIP.saveFile(name, data, type)` hands a file to the browser; every export uses it now. For code: `positionsTable` and `formulaText`.

### Changed
- The run history stays quick for sweeps with thousands of attempts: it lists the first 300, and the run itself holds them all.
- `FDIP.fitCanvas` leaves a canvas that is not on the page at the size it was given.

### Fixed
- Clearing the screen in the moment a sweep ended could list it as stopped in the run history (KI-43). No picture: a race of a split second.

## 0.7.10.0 - 2026-12-25 - Run history

### Added
- **Run history** (roadmap U.14, [features](FEATURES.md#run-history)). Fixes KI-10. The Attempt Ledger has grown into it. Every sweep you start is kept in this browser, also one you stop, one that fails and one that is cut off when the page closes. Each line has a small picture, the result, and what you changed since the run before. From there you can see the run again, bring its settings back, run it again, compare two, name it, star it or save it to a file.
- **"Show last run"** after a restart or a reload, so a finished run is never lost by closing the page.
- **Pause and Continue** while a sweep runs. The result is the same as without the pause.
- **"Use its settings"** for a run you opened. For a file from somewhere else it appears only when the formula is plain arithmetic.
- "Run it again" says whether the result is the same as the first time.
- For plugins: a settle stage can take its settings back with `setParams` ([guide](docs/PLUGINS.md#settle-stages)). For code: `describeSettings`, `describeContainer` and `changedSettings` put settings and their differences in words.

### Changed
- Nothing in the history is ever removed by itself. "Clear" leaves the runs with a star and can be undone for a day. The window shows how much space the runs take, and a switch turns keeping them off.
- Technical notes have their own "Clear notes".
- `FDIP.getCheckpoints()` gives the attempts of the current sweep; it used to pile up all sweeps since the page was opened.

### Fixed
- **Saved runs named the wrong version (KI-40).** Every run said it was written by PlayCED 0.4.0. New runs carry the real version. The layouts and the checks were not affected. No picture: one line in a file.
- **Compare could say that code had changed when only the goal had (KI-41),** for example "Place this many" against "Fill the container". No picture: one sentence too many.
- **After a formula error the button still said "Stop Sweep" (KI-42).** No picture: one word on a button.

## 0.7.9.0 - 2026-12-25 - Results window

### Added
- **A new results window** (roadmap U.4, [features](FEATURES.md#read-the-results)), as planned by the maintainer: the finished layout large on the left with its details under it; the formula, the graph and a replay of its own on the right; exports at the bottom with a button that is always in sight. The layout and the replay each have a wide view. "Main screen", Esc and the browser's Back button all lead back. "Results & Analysis" opens it directly, also before the first sweep.
- **The replay skips the hundreds of small fillers** unless you want them faster or one by one, and has a step back. It no longer borrows the finished picture.
- "Save picture" for the finished layout.
- Everything in the window is a screen part (contract 19), so each piece can be hidden, or stand beside one from a plugin.
- Four growth patterns that only the old comparison knew are now in the list for every sweep: Tight Phyllotaxis, Branching Tree, Harmonic Wave and Logarithmic Vortex.

### Changed
- **"Compare with other formulas" opens a sweep set,** with your settings and every formula ready to tick.

### Fixed
- **The old formula comparison did not use the engine (KI-38).** It had a small copy of its own that ignored placement, gaps and clumping, so its ranking could be wrong. It is gone. No picture: the numbers looked fine.
- **"Keep layout" kept layouts that nothing could show again (KI-39).** The button is gone; "Save run" keeps the whole run, and it can be opened. Layouts kept earlier stay in the browser untouched. No picture: there was nothing to see.

## 0.7.8.0 - 2026-12-25 - Playground, formulas as data

### Added
- **The Playground** ([features](FEATURES.md#playground)), a first version of the maintainer's idea: a formula, a rule and an example go in, and a report comes out. It says whether the rule holds and with how much to spare, which number matters most, and how far each number can go before the rule breaks. Examples can be kept and are worked out again when the formula changes. A sheet can be saved and shared as a small file of text and numbers.
- **Formulas as data** (roadmap 4.3, `fdip-expr@1`): arithmetic, comparisons and choices, worked out without running them as code. Mistakes are named with their place and in plain words. For code: `parseExpr`, `compileExpr`, `explainExpr`, and `core/fdip_sheet.js` for whole sheets.

### Changed
- **The growth formulas of the main screen no longer run as code** when they are plain arithmetic, which every built-in one is. The results are the same to the last bit; a test compares thousands of formulas. A formula that uses something else of JavaScript still runs as before.
- The calculator and the playground share one look and link to each other.

## 0.7.7.0 - 2026-12-25 - One owner each

### Added
- **One owner for every button, stage, formula and part** (roadmap W.2, [guide](docs/PLUGINS.md#names-and-owners)). A plugin that wants a name another one has does not start and says whose it is, instead of quietly replacing it. The sandbox warns before you install it. The engine's built-in stages belong to the app.
- **Buttons say which group they belong to,** and a menu or card is the home of a group. Without a home they stay on the bar, so nothing is out of reach when the menus are switched off. Before, the menus looked for known words in every button on the page.
- A plugin can have a card in the sidebar that says how things stand. Tolerance & Clumping uses it: "Clumping 65%, no gap or overlap" ([picture](FEATURES.md#control-growth-and-spacing)).
- For plugins: `addToolbarButton(label, press, { group, state })`, `registerToolbarGroup`, `getToolbar`, `openResults`, `addCompletionAction(label, press, { opens: "results" })`.

### Changed
- The Focus Mode plugin (`ui_drawer_toggle`) is now part of "Menus and sidebar". The side tab and the H key hide the controls, as before; the third way, a button in a menu, is gone. Folding sections can be opened with the keyboard.
- H together with Ctrl, Alt or Cmd is left to the browser.

### Fixed
- Two plugins that listened for a finished sweep with the same text took each other's place. Both are called now. No picture: code only.
- A formula added by a plugin stayed in the list after the plugin was taken out. No picture: one entry in a list.

## 0.7.6.0 - 2026-12-25 - Calculator

### Added
- **A calculator** ([features](FEATURES.md#calculator)): one small page for quick answers. How many fit? How small can the container be? How large can a unit be? Every answer has a picture, the same summary and layout check as the main screen, and stays in a list you can copy into a spreadsheet, change or save as a run. Open it from the main screen or the Control Center, or add `/calculator` to the address.
- It is built on the engine alone, without any code of the main screen. That is the proof roadmap item F.5 asked for: a new screen needs the engine, the drawing code and the parts it wants to show, nothing else.
- From code: `unitSizeSteps` (the search for a unit size, moved out of the main screen) and `settingMatters`.

### Changed
- The code that draws a layout has its own file, `core/fdip_draw.js`, and every screen uses that one.
- The run summary says how many steps got no usable position from the formula, on every screen that shows it.

### Fixed
- Building standalone files no longer makes the "repo map is current" test fail afterwards. No picture: a developer check.

## 0.7.5.0 - 2026-12-25 - Settings as data, fixes from a second review

Claude Sonnet 5.6 reviewed 0.7.0.0 by running it, with scripts for every claim. Each finding was reproduced here before it was fixed. Most of this code was written by a model of the same family, so this is a useful second look, not an independent audit.

### Fixed
- **Changing placement, gap filling or the angle formula during a sweep mixed two settings in one run (KI-29).** A run now keeps the settings it was started with, whatever you touch. No picture: nothing looked wrong, which was the problem.
- **Two windows could wipe out each other's sweep set (KI-30).** Every set has its own name now, only the window that holds the lock can start or replace one, and you are told when another window has a set or put a newer one in its place. No picture: one line of text.
- **"Exactly where the formula says" placed fewer units in a set than by hand (KI-31).** An attempt that left the container skipped its last step, the gap filling, everywhere but on the main screen. Now every way of running it is the same. "Rerun to check" can report a difference for such runs saved from sets by 0.7.0.0 to 0.7.4.0. No picture: a different number in a table.
- **A set could show a result that was none (KI-32).** A row whose formula gave no position now says so instead of looking like a run, and a row where part of the formula failed is marked "!". No picture: it needs a broken formula.
- **A set quietly filled in a size you left empty (KI-33).** The planner now asks for it, as the main screen does. No picture: one line of text.
- **Overlap set in Tolerance & Clumping was reported as damage (KI-34).** A force now says how much overlap it may leave, the run records it, and every check goes by it. No picture: a wrong word in a check.
- **A gap set in Tolerance & Clumping could be dropped without a word (KI-35).** PlayCED now says so and offers to place the units with that gap instead ([picture](FEATURES.md#control-growth-and-spacing)).
- **The first unit was placed even where it did not fit (KI-36),** sticking out of a container that was too small. Now nothing is placed, and you are offered the smallest container that works. Fit with one unit gives a real answer. No picture: an empty container.
- **Opening a run did not check every number in the file (KI-37).** The unit count, radius, free area and the choice of the winner are now worked out again. No picture: it needs a forged file.
- "Compare" looks at the runs themselves instead of their own checksums, and notices a different size or shape in a step.
- A formula that gives `true`, an empty text or a list no longer counts as 0 or 1.
- One silent browser connection can no longer hold up the page.

### Added
- **Settings are plain data with one table** of what exists, what it may be and what it starts as ([contract 20](docs/KERNEL_CONTRACTS.md)). The page, sweep sets and the size search build a run from it in one way, so they cannot drift apart. It is the base for other screens.
- `FDIP.getSettings` and `FDIP.setSettings` for code.

### Security
- PlayCED's pages can no longer be shown inside another website's page.

### Tests
- Every deliberate break that the review's tests let through is now caught.

## 0.7.4.0 - 2026-12-24 - Plugins say what they do

### Added
- **Every plugin says what it does** ([features](FEATURES.md#plugins)): a title, one sentence and a list. You see it in "History & Health", in the "System & Settings" menu, when a plugin is installed, and when the pointer rests on its button. The list in the features page is made from the same words.
- `FDIP.getPlugins` for code, and `title`, `summary` and `features` in a plugin's `meta` ([guide](docs/PLUGINS.md#say-what-it-does)).

### Changed
- **Switching a plugin off or on, or removing it, takes effect at once,** without a page reload. Results stay on screen.
- "Remove" asks once more, because it deletes the plugin.
- The sandbox refuses a plugin that does not say what it does. The app still runs one, and says so.

### Fixed
- A plugin that could not start was listed as fine. "History & Health" now shows the reason. No picture: it needs a broken plugin.

## 0.7.3.0 - 2026-12-24 - One summary, screen parts

### Added
- **One summary of a run on every screen** ([features](FEATURES.md#one-summary-everywhere)): a line above the layout, in the Attempt Ledger and in the Save window, and the full version in the results. All read the same numbers. It shows area used and left over, and in Fit how much container was saved.
- **A layout check after every sweep:** overlaps, units outside the container and bad sizes are counted, and it says what it did not check.
- **Screen parts** ([guide](docs/PLUGINS.md#screen-parts)): the summary is a part. "Screen Parts" switches parts on and off for each place, and plugins can add their own.
- A hint under the settings says what Fill and Fit ignore.
- From code: `summarizeRun`, `checkLayout`, `FDIP.registerPart`, `FDIP.getFace`, `FDIP.showPart`.

### Changed
- The sweep-complete bar only says who won; the rest is in the summary line right below it.

### Fixed
- **"Farthest unit edge" in the Compare window was measured from the wrong point (KI-28),** the middle of the units, so it could be larger than the container. It is now measured from the center. No picture: one number in a table.

### Docs
- Roadmap Tier F, rule 6: one purpose, one place. W.1, W.2 and W.4 are required for 1.0.

## 0.7.2.1 - 2026-12-24 - Fixes from an outside review

An outside review of 0.7.0.0 by a GPT model (reading only) found the first three items. Each was reproduced before it was fixed.

### Fixed
- **A changed run inside an opened sweep set was shown as if it were real (KI-26).** A single opened run was always replayed first; runs in a set were not, so an edited efficiency appeared in the table and in comparisons. Now each one is replayed, and one that does not match its own record is listed without results. Runs saved without their steps are marked "?" and never called the best. No picture: it is one line in the table.
- **An enormous plan froze the page (KI-27).** Typing a huge number of values made the page build them all at once. A factor now takes up to 1,000 values, a run up to 100,000 attempts and a set up to 10,000 runs, and the planner says so at once.
- Opening a zip takes memory as data really arrives, not as much as the zip claims.
- A set file with two runs for the same place is refused.

### Changed
- The systems experiment shows a short list first and explains each system in plain words, because its first outside reader could not follow it. New: a token system chosen by the reviewer, and discs on a surface that wraps around, from a question by the maintainer. The record format did not change.

### Docs
- The work queue marks items that wait until after 1.0, so rows and release gate agree. Acceptance checks for the shared layout check, run history and shape handover were added to the session notes.

## 0.7.2.0 - 2026-12-24 - Systems experiment

### Added
- **An experiment on very different mathematical systems** ([details](experiments/systems/README.md)): rock-paper-scissors as an operation, numbers where two non-zeros multiply to zero, three logics, a rewriting puzzle, and discs under two distances. Each is studied by its own rules, then the relations between them, and every answer says how it is known. Not part of the app; the engine is unchanged.

### Tests
- The expected answers and five of the seven pass conditions, all written down before the experiment was built. The other two need a second person and are listed as open.

## 0.7.1.0 - 2026-12-24 - Plugin updates and a proven limit

### Added
- **The dashed ring in the results is a proven limit** ([features](FEATURES.md#read-the-results)): no arrangement of the same full-size units at the same spacing fits in a smaller circle. Before, it was an estimate that was too large for small counts. Fixes KI-3 and finishes roadmap 2.2. Sources: Oler 1961 for the general rule; Graham, Pirl, Melissen, Fodor, and Ekanayake and LaFountain for the small counts.
- `FDIP.onCleanup`, `FDIP.syncPlugins` and `FDIP.fullSizeCircle` for plugins ([guide](docs/PLUGINS.md#updates-and-switching-off)), and `unregisterConstraintTerm` in the engine.

### Changed
- `FDIP.theoreticalMinRadius(N, r0)` gives the proven limit, so its values are smaller than before. An optional third value sets the spacing.

### Fixed
- **Updating a plugin applies at once (KI-25).** An update installed over a running plugin did nothing until the page was reloaded, although it said "Installed & applied". After "Sync New Plugins", the old version kept running too: its end-of-sweep step ran beside the new one, and menus still pressed its button. No picture: nothing on screen showed it.
- Each hot reload left an old page observer or key handler behind in four built-in plugins. All nine now reload and leave without a trace.
- If a new plugin version fails to start, the version that worked is kept. Before, the failure was only in the browser's console.

### Tests
- Every built-in plugin is reloaded five times and taken out, while timers, observers, listeners, elements, hooks and stages are counted (roadmap K3.2).
- A solver mode with its own stop rule runs on a 3D geometry (roadmap K3.1). Roadmap A.3 is complete.

## 0.7.0.0 - 2026-12-24 - Tier: Runs

This release rounds off saved runs: keep a run, open it, check it, compare it, and now try many at once.

### Added
- **Sweep sets** ([features](FEATURES.md#sweep-sets)): run many sweeps in a row with one or two things changed, such as every formula against a range of unit counts. Pause and resume, also after closing the page. A chart and a table compare all runs; any two can be compared in detail, and any one shown on the main screen.
- "Save set" writes a zip with every run and a spreadsheet file. "Open run" opens it again.
- Number and on/off settings of installed plugins can be varied without changes to the plugin.
- From code: `runPipeline({ background: true })`, `config.offsetStart`, and a list of forces in `legacy.settlePlugins`.

### Docs
- Roadmap Tier F, rule 5: every part can be replaced or switched off, and adding one never breaks another by accident. Three decisions about blocks follow from it (Phase K7).

## 0.6.9.0 - 2026-12-24 - QUBO export

### Changed
- **Breaking, from code only: `compileQUBO` follows contract 9.3** and takes one request object. Entries are sorted as numbers, so other solvers accept them; before, 10 came before 2. The old two-argument call is refused with a message. No app uses it yet.
- A target count means "at most" unless you ask for "exact". An exact count that does not fit is reported, never met with overlapping units. Fixes KI-19.
- Above 500 candidates it stops with the size and lets you go on with `confirmLarge: true`. Only a limit you set yourself is final.
- Fixed units, one-per-group choices, your own penalties (with a warning flag when they are too weak) and clear refusals: `NOT_QUADRATIC`, `MISSING_RANGE`, `NON_FINITE`, `TOO_LARGE`, `BAD_QUBO`.
- `decodeQUBO` returns an ordinary patch and the conflicts it found, and can repair them. `scoreQuboSamples` recomputes every energy and says when a solver's number is wrong.

### Tests
- 40 random problems: the reference solver's best answer is the same layout as trying every choice against the real rules.

## 0.6.8.0 - 2026-12-24 - Compare runs

### Added
- **Compare two runs** ([features](FEATURES.md#compare-two-runs)): the last two sweeps, or the run on screen with a saved file. One line says what matters, a picture shows both layouts over each other, and tables list results, settings and units.
- From code: `FDIP.blueprint.diff`, `FDIP.blueprint.fold`, `FDIP.blueprint.effectiveFit`, and the hook `FDIP.onRunComplete`. Contract 8.4 is complete.
- `diff` names the first step where two winners part ways (roadmap G.2).

## 0.6.7.0 - 2026-12-24 - Event log

### Added
- **The event log tells the whole run:** how it began and ended, which attempt won and its key, each attempt's results, and every remark the engine or a plugin made ([features](FEATURES.md#save-open-and-check-a-run)). At the most detailed level it also shows an energy settle's progress.
- The replay check compares that with the result: a log that names another winner, ending or attempt result fails. Files from earlier versions still pass.
- Opening a run shows its remarks in the technical notes.

### Changed
- Nothing is ever cut from a log, whatever its size (contracts 8.3 and 13.1). A 43.5 MB run with 30 attempts saves, opens and replays in full.

### Fixed
- One broken energy term no longer cancels the whole energy settle. It is switched off with a note, and the others carry on as if it were not there. Fixes KI-15.

## 0.6.6.0 - 2026-12-24 - Denser packing

### Changed
- **The gaps are filled again after clumping,** so default layouts change and get denser ([features](FEATURES.md#control-growth-and-spacing)). Average efficiency in trials: 71.8% to 76.5% over 24 setups, 67.4% to 69.9% with a gap and 72.5% to 82.7% with an overlap over 16 setups each, for about 8 to 18% more time per attempt. The gain is small fillers; the number of full-size units is the same. Fixes KI-24.
- New switch "Fill Gaps After Every Force", off by default, for several forces in a row.
- **Fill mode has one winner rule,** on screen and in the saved run: the most full-size units, then efficiency. Small fillers no longer count. Fixes KI-23.
- The line above the results says "Leader" instead of "Best", because in Fill mode the leader need not be the most efficient.
- Runs saved by earlier versions keep their own order and still pass the rerun check.

### Docs
- All app pictures retaken.

## 0.6.5.1 - 2026-12-24 - Docs, tools

### Docs
- **Status at a glance** in the README, roadmap and ideas: recently added, what's next, not yet approved, and bugs you may notice. It is written once and copied.
- The roadmap and ideas are formatted alike throughout. Sections 16, 17.9 and 18 were pasted chat text with bullets and maths codes GitHub does not show properly; they are now real lists. No idea was removed. One leftover chat sentence and notes such as "(yours)" are gone.
- Roadmap: tiers in one order and with the same columns; A.7 (fill again after clumping) and A.8 (one winner rule in Fill mode), both decided 2026-12-24; W.7, a cleaning sweep required before 1.0.
- Writing rules and a checklist for every patch in [CONTRIBUTING.md](CONTRIBUTING.md#writing-rules-for-the-docs).
- New pictures: a missing size, Fill mode, a required gap, an opened run ([features](FEATURES.md)), and KI-23 and KI-24 ([known issues](KNOWN_ISSUES.md)).

### Tools
- `check_docs.py` also checks formatting, the status blocks, that every feature has a picture or a reason, and that no section of the ideas disappears or shrinks. The neural-network section, 16.3, is checked in the roadmap as well.
- `make_screenshots.py` can retake only the pictures named.

## 0.6.5.0 - 2026-12-24 - Save and open runs

### Added
- **Save a run and open it again.** "Save run" writes the engine's Blueprint as a plain file, or as a zip above 5 MB (with a choice of the plain file at any size). Keep every attempt or only the winner's steps. "Open run" takes either, shows the run and replays its steps to check it. No size limit; it asks before opening more than 100 MB.
- Opening never runs a formula from the file. "Rerun to check" does: it shows the formula, asks first, shows progress and can be stopped.
- From code: `FDIP.blueprint.export`, `FDIP.blueprint.import`, `FDIP.saveRun`.

### Changed
- `verify` always answers and never throws, whatever a file holds. A missing plugin or a file without steps is now "could not be checked" (`ok: null`), not a mismatch.
- The replay check also compares each attempt's efficiency. A false number on a losing attempt used to pass.
- The check of a large run is several times faster: hashing makes no temporary objects, and overlaps use the neighbour grid.
- The results window's own save is now "Keep layout" (this browser only). Its "Export JSON" gave way to the engine's file. Fixes KI-8.

### Fixed
- A very steep formula without a container could freeze the page for good, for example `exp(3 * n)`.
- With an overlap or gap set, clumping gave gap fillers the full amount instead of their 15%, so an honest run failed its own check. Layouts that use both change; without an overlap or gap nothing changes.

### Docs
- New known issues KI-23 (Fill can name two winners) and KI-24 (clumping runs after the gap fill).

## 0.6.4.1 - 2026-12-24 - Size search and missing settings

### Fixed
- **"Find a size that fits" could miss badly at large counts:** 0.07 instead of about 2.9 for 2,000 units. It now searches from the largest size down. After an earlier sweep it also used that sweep's settings; it now uses the ones on screen.
- The search locks the settings while it runs, shows its progress and can be stopped.
- A negative Outer Reference Radius no longer leaves a sweep that never ends.
- Unknown settings in a saved run no longer spread to later runs (Tolerance & Clumping).

### Changed
- **A missing container size or unit count is asked for,** like the unit size. Before, blank and zero silently became 160 and 55. The app offers to find the smallest container, or to place as many as fit.

### Docs
- Roadmap: shielding is item K10.6, after 1.0.

## 0.6.4.0 - 2026-12-24 - Undefined sizes and distances

### Added
- **Nothing is assumed when the unit size is missing.** A blank, zero or negative Inner Unit Radius now asks first: find a size that fits the target count in every attempt, or use 16. Before, blank and zero silently became 16 and a negative size never finished.
- A message after a sweep whose formula gave no usable position for some steps. Before, it only said "Sweep Complete".
- **Undefined distances are always refused**, with the code `DISTANCE_UNDEFINED`, whichever way a custom geometry writes its test (contract 3.2). `Infinity` states that two units never touch.

### Fixed
- The Blueprint's `skipped[]` lists the winner's skipped steps with a reason. Fixes KI-14.

## 0.6.3.0 - 2026-12-24 - Saved settings and quiet notes

### Added
- **Saved runs keep their settings.** The Blueprint now holds plugin stage settings, energy settle options and terms, and the first step number, and a recompute uses the saved ones. Fixes KI-13. Every attempt in a sweep now uses the clumping settings the sweep started with.
- `verify` in `recompute` mode answers `ok: null` with `SETTINGS_NOT_RECORDED` when a rerun differs and the record lacks settings, as in runs saved before this version.
- Plugins declare settings with `params` in `registerStage` and read them from `ctx.params` (contracts 5.2, 5.3, 8.1 and 8.5; additions only).
- **Units on the same spot follow a stated rule.** Energy settle takes `sameSpot: { direction, spread }`: a direction, and how many degrees a seeded random turn may stray from it. The default is the first axis with no turn, so existing results do not change. Fixes KI-16.
- Energy settle limits the length of each step instead of each axis, so a large push keeps its direction. This can change energy settle results. No app control uses it.
- **Technical notes and expert mode.** Details most people do not need go to the Attempt Ledger. An "Expert mode" switch there, off by default, also shows them on the main screen. Plugins can add one with `FDIP.addNote(code, text)`.

## 0.6.2.1 - 2026-12-24 - Docs

### Docs
- Known issues KI-13 to KI-21, from the December 2026 audit. No code or contract changes.

## 0.6.2.0 - 2026-12-24 - Experiments and support tools

### Added (experiments, not used by any app)
- `experiments/shielding/exposure.js` and `rank_formulas.js`: exact open angle from a point and exact worst straight-line gap through discs. The exact calculation warns above 180 million estimated operations and refuses above 1.8 billion.
- `experiments/shielding/qubo_shadow.js`: chooses k discs that block the most angle, as a QUBO, compared with greedy and exact answers.
- `experiments/qubo_ref/qubo_ref.py`: a small offline QUBO reference solver.
- `experiments/README.md`. The shielding files are a toy geometric model, not a shielding prediction.

### Added (support, not connected yet)
- `fdip_runlog.py`: a store for run records. No app calls it.
- `bundle_fdip.py` can embed support modules. The list is empty, so the standalone files are unchanged.

### Tools
- `tools/check_docs.py` checks links in the docs.
- `tools/make_repo_map.py` no longer writes trailing spaces.

## 0.6.1.9 - 2026-12-22 - Docs

### Docs
- IDEAS.md header: a principle check for promoting ideas, run at every fidelity tier and against the roadmap Tier. No code or contract changes.

## 0.6.1.8 - 2026-12-22 - Docs

### Docs
- Recorded the pure representation principle (Act cards, declared tiers, scope limited to PlayCED's own development) in HANDOFF_PASSOFF.md and ROADMAP.md. No code or contract changes.

## 0.6.1.7 - 2026-12-22 - Docs

### Docs
- IDEAS.md section 19: a brainstorm on shielding, line of sight and wave analogues, with a literature check and a review of four draft task cards. ROADMAP.md is unchanged.

## 0.6.1.6 - 2026-12-22 - Docs

### Docs
- Roadmap item A.2 no longer lists the Fit coarse scan (6.3), the Adjust-handler rollback (5.9) or `MEASURE_OVERFLOW`, which have shipped. A.2 stays open for the remaining contract gaps.

## 0.6.1.5 - 2026-12-21 - Fix

### Fixed (Row 5)
- Corrected Fit-mode monotonicity detection from 0.6.1.4: ordinary bisection rechecks no longer trigger a false violation, and genuinely smaller feasible pockets are checked with a bounded downward scan.

## 0.6.1.4 - 2026-12-20 - Fix

### Fixed (Row 5)
- Fit mode now runs a bounded logarithmic coarse scan when its post-bisection recheck finds a smaller feasible scale, rather than stopping at the monotonicity warning.

## 0.6.1.3 - 2026-12-20 - Docs

### Docs
- The About dialogs, README and handoff now credit ChatGPT (OpenAI) alongside Gemini and Claude for development assistance.

## 0.6.1.2 - 2026-12-20 - Fix

### Fixed (Row 5)
- A non-finite unit measure or container `freeMeasure` now produces null density with a `MEASURE_OVERFLOW` note, rather than propagating `NaN` or `Infinity`.

## 0.6.1.1 - 2026-12-20 - Fix

### Fixed (Row 5)
- A non-strict Adjust(step) handler error now aborts and rolls back the whole step instead of allowing the candidate and earlier adjustment patches to commit. Added a regression test for kernel contract 5.9.

## 0.6.1.0 - 2026-12-20 - Tools: Card Table stage 2

### Developer tools
- Card Table stage 2 (`python3 tools/card_table.py serve`): a local page that shows the task cards as stacks, turns a card over to show its files, tests and the helper that suits it, prepares its bundle with a Copy prompt button and an Open folder button, and shows progress, open known issues and the audit meter. It listens on this machine only, refuses requests from other sites, and cannot edit a card (W.6).

## 0.6.0.7 - 2026-12-20 - Docs

### Docs
- Credits corrected: IDEAS 17.9 stays credited to Grok (xAI); IDEAS 18 is credited as a merged synthesis from Gemini (Google) and the strong-solver brainstorm, building on rescued Grok twists, not to Grok itself. The `NONREPRODUCIBLE_SOURCE` and proposed `REPLAY_VERIFIED` (K6.4) note is kept.
- ROADMAP Tier G no longer repeats the full text of 17.9 and 18: it points to IDEAS.md, which is their only home. G.1 to G.11 and the two-lane and After-1.0 rule are unchanged. (The 0.6.0.6 entry above was the first to add them.)

## 0.6.0.6 - 2026-12-20 - Docs

### Docs
- IDEAS section 17 approved; sections 17.9 and 18 (verbatim) added to IDEAS and ROADMAP Tier G, with the two-lane rule and items G.1 to G.11.

## 0.6.0.5 - 2026-12-20 - Docs

### Docs
- IDEAS section 16 (Gemini, approved, verbatim) added to IDEAS and ROADMAP (Tier G, After 1.0 by default); IDEAS section 17 (Claude) maps overlaps, adds ideas and a critical read.

## 0.6.0.4 - 2026-12-19 - Tools, tests, docs

### Developer tools
- Every change to the repository now gets a release number, including tools, tests and docs (CONTRIBUTING, "Release numbers"). `tools/bump_version.py` sets the version everywhere and files the changelog entry. Tags are for every number; GitHub Releases are for milestones and are marked Pre-release until 1.0.0.0.
- Card Table stage 1 (`tools/card_table.py`): card bundles with a ready prompt, a status view, a session handoff built from the repo, and an audit meter.
- A Python canonical-JSON writer (`tools/canonical.py`) that produces the same bytes and SHA-256 as the engine, pinned by 58 shared vectors tested in both languages (A.3, part). The Card Table receipts will use it.
- Tests now close the files they open, so the test run prints no `ResourceWarning` lines (A.6).
- Task cards (`tasks/`), a generated repo map, a card checker and an audit pack for working with several AI helpers.

## 0.6.0.3 - 2026-12-19

### Fixed
- Plugins switched off in History & Health now stay off in every host on the machine. The list is saved in `.fdip_disabled.json` beside the app, not in one browser address. Fixes KI-12.

## 0.6.0.2 - 2026-12-17

### Fixed
- The desktop shortcut now starts the app with the system Python when there is one, because the Homebrew Python it used before never started from the Steam Deck icon. Fixes KI-11.

## 0.6.0.1 - 2026-12-17

### Fixed
- Loading the clumping plugin no longer changes default energy and QUBO results; name `tc_inward_gravity` to include it. Fixes KI-6.

## 0.6.0 - 2026-12-17

### Added
- History & Health says when a reload is needed, with a "Reload now" button.
- A release numbering rule (see `CONTRIBUTING.md`).

### Fixed (row 5)
- "Disable" in History & Health now stops that plugin loading, after a page reload. Fixes KI-7.
- The sandbox no longer reports that a Blueprint passed verification when nothing was checked.

### Docs
- Steps and pictures for features and known issues (new KI-9, KI-10), a screenshot backlog, run history (U.14) and shape studio (U.15) on the roadmap, and a docs checklist covering every file.

### Fixed (row 4, last part)
- A stopped sweep leaves no Blueprint and cannot be saved, so anything exported comes from a finished run. Fixes KI-1.

### Docs and tests
- New `FEATURES.md` and `KNOWN_ISSUES.md`; finished items left the roadmap; wishes added as Tier W; a doc-update checklist in `CONTRIBUTING.md`.
- Tests now check the backup engine’s layouts, and that no issue marked fixed is still listed as open.

### Changed (row 4, part 4)
- The launcher's headless sweep now runs on the engine in your browser, so it follows the same placement rules as the app. Results can differ from the old Python sweep.

### Fixed (engine)
- Each final stage now sees what the one before it changed. Before, the gap fill could place circles on top of ones that clumping had moved.

### Added (row 4, part 3)
- Manual and Fill sweeps now write a Blueprint from the attempts on screen. Clumping runs before the gap fill there too, so layouts can differ from earlier builds.

### Fixed (row 4, part 2)
- Fit mode: clumping now runs inside the engine, before the gap fill, so the screen matches the Blueprint. Fit sizes can differ from earlier builds when the clumping plugin is on.

### Added (row 4, part 1)
- The engine has `run(request)`: one call that returns the winning layout and its Blueprint in a single record. The page does not use it yet.

### Changed (core and face, row 3)
- The engine moved out of `fdip_host.py` into `core/fdip_kernel.js`. No behaviour change: the page the server sends is byte for byte the same as before, the golden record is identical, and standalone builds still need only one file.

### Docs
- Planned sourced reference lines for the efficiency graph, and gap filling after clumping; corrected the README's description of clumping.
- The roadmap now has one work queue linked to one item catalogue, with new tiers for the core and face split (F), the interface (U) and audit follow-ups (A). History moved to `docs/history/`.
- `docs/UI_BACKLOG.md` became `docs/SESSIONS.md`, numbered to match the queue.
- Shorter README; the plugin guide moved to `docs/PLUGINS.md`, the project layout to `CONTRIBUTING.md`, the skeleton template into `docs/`.

### Changed (UI backlog, session 2)
- A finished sweep keeps its own container, border and settings. Changing controls no longer redraws it, and the page says the settings changed.
- New **Clear sweep results** button shows the empty container you have selected. Changing the viewport count keeps results.
- Fit no longer overwrites the radius you typed.
- The main picture is redrawn after clumping; it used to show the layout from before clumping until something else redrew it.

### Changed (UI backlog, session 1)
- Removed the old step labels and "tau = 2pi"; headings now say what each panel is.
- Replay starts at the first step, and the results picture keeps showing the finished layout until you use the replay.
- The graph's "Median" is now the median of your attempts (it was a fixed formula), and the 90.69% line is named as the equal-circle limit.
- "Open full results" is disabled, with the reason, until a sweep has run.
- The achieved radius is labelled as the farthest unit edge. Number fields use dark arrows with more space.
- Planned the results window, exports and reload, and a "What's new" window in the session guide.
- Added `tests/test_ui_layouts.py`: checks on-screen layouts with plugins on, by plain geometry.

### Fixed
- **Clumping plugin:** it now keeps the host's gap or overlap setting, never pushes a unit out of the container, and leaves container efficiency alone (it used to replace it with an enclosing-circle figure). Present since before 0.4.0.
- **Fit mode:** the page's Run button now really resizes the container; gap fillers no longer count toward N; infeasible, `N = 0`, grown-container and empty-size cases no longer crash or mis-seed.
- **Energy settle** pushed overlapping units together instead of apart.
- **Blueprint verification:** false failures for Fit, gap and non-default settings; `recompute` no longer runs an imported formula without consent; lone surrogates are rejected.
- **Containers:** N-D hole `center` is honoured, malformed regions reject instead of accepting, circle free area is net of holes.
- `?engine=v1` disables the solve-mode selector; the engine badge no longer repeats; a stray test file was removed again.

### Added
- `FDIP.containsCircle`, `FDIP.getAllowedOverlapUnits`; `tests/test_kernel_audit.py` (judged by independent geometry) and the missing `tests/_kernel_test_util.py`.

## 0.5.0 - 2026-12-13

### Added
- **N-D Sphere Geometry & Container Primitives** (`K3.1`, `makeDefaultNdSphereGeometry` for `dim` 1..32, `default_nd_sphere_geometry`) supporting `hyperball`, `hyperbox`, `prism`, `simplex`, `mesh` / `sdf`, boolean CSG `holes` subtraction, and overflow-safe `logMeasure`.
- **Fill & Fit Solver Modes** (`K3.2`) with container saturation stopping (`fill`) and two-phase halving/doubling + bisection container scaling (`fit`) including `EMPTY_FREE_SPACE` detection.
- **Solve Mode UI & Replay Effective-Fit Readout** (`K3.4`, Roadmap 1.3) adding `#solveModeSelect` (`Manual`, `Fill Container`, `Fit Units`) and solved-coordinate / `analyzeEffectiveFit` deltas in slow-motion replay.

### Changed
- **Default Engine Promoted to `v2`** (`K3.3`) with `?engine=v1` preserved as an explicit legacy fallback, and `plugins/tolerance_and_clumping.js` migrated to register `tc_inward_gravity` and `tc_clump_settle` on the kernel.

## 0.4.5 - 2026-12-13

### Added
- **Distilled Solution Blueprint (`schemaVersion: 1`)** (`K2.1`) with RFC 8785 JSON Canonicalization (`canonicalJson`), bundled pure-JS SHA-256 (`sha256`, `hashCanonical`), flat recipe/result keys, and unhashed `stamp`.
- **Unsigned `BuildIdentity` & `manifestHash`** (`K4.5 stage 1`) with automatic `developer-build` / `unverified-build` / `custom-build` detection.
- **Post-settlement effective-fit analyzer** (`K2.2`, `analyzeEffectiveFit` / `FDIP.blueprint.analyzeFit`) across `polar2`, `spherical3`, `hyper`, `cartesian`, and `custom` forms with wrapped angular deltas and per-stage `UnitMeta.moved` tracking.
- **Deterministic event log & Blueprint verification** (`K2.4`, `foldEventLog` / `verifyBlueprint` / `FDIP.blueprint.verify`) supporting both `fold` and `recompute` verification modes.
- **Unified constraint energy & QUBO adapter** (`K2.3` / `K2.5`, `registerConstraintTerm`, `energy_settle`, `compileQUBO`, `decodeQUBO`, `scoreQuboSamples`) with finite-difference gradient verification.

## 0.4.0 - 2026-12-13

### Added
- **Shape-blind v0.4 microkernel** embedded in `fdip_host.py` (`window.FDIP.kernel` and top-level `registerGeometry`, `registerStage`, `registerSolverMode`, `runPipeline`), with `?engine=v2` opt-in switch and `KERNEL v2` badge (`v1` remains the default).
- **Default 2D circle geometry provider** (`default_circle_geometry`) with bit-for-bit parity against the 0.3.1 predicates across 400,000 boundary, `NaN`, `Infinity`, circle, square, hexagon, and custom polygon cases.
- **Transactional copy-on-write state (`RunState`, `Overlay`)**, broadphase `GridIndex`, deterministic per-stage PRNG (`makeRng`), `InlineExecutor`, `verifyAttemptResult`, and structure-of-arrays `PackBuffer` (`pack` / `unpack`).
- **Sandbox mock mirror** in `fdip_sandbox.py` exposing the full `window.FDIP.kernel` and top-level kernel hooks so plugins targeting v0.4 APIs validate cleanly in the Sandbox.
- **API surface documentation & generator** (`API_SURFACE.md`, `tools/generate_api_surface.py`), **JSON Schemas** (`docs/schemas/*.schema.json`), and **conformance vectors** (`tests/conformance/*.json`).

## 0.3.2 - 2026-12-06

### Changed
- **Product name: the apps now present as PlayCED.** Page titles, headers, the About dialog (now "About PlayCED - An FDIP Engine"), the terminal start-up line and the desktop shortcut use the new name. The full form is **PlayCED - An FDIP Engine** (`PRODUCT_NAME` and `PRODUCT_DESCRIPTOR`, defined once in each of the three servers and checked by a test). Technical names are unchanged: the `FDIP` object plugins receive, `FDIP_*` environment variables, `fdip_*.py` file names and the `#fdip...` element ids.
- The default source link in the About dialog is now `https://github.com/Zeflrur/PlayCED` (override with `FDIP_SOURCE_URL` as before).

### Added
- **Golden record of the 0.3.1 engine** for the upcoming kernel rewrite: `tools/golden_harness.py` (runs a whole sweep deterministically in headless Chromium), `tools/record_golden.py`, `tests/fixtures/golden_0_3_1.json` (310 KB) and `tests/test_kernel_golden.py`. These need the developer tools `playwright` and Chromium and are skipped without them.
- Test that `PRODUCT_NAME` and `PRODUCT_DESCRIPTOR` agree in the host, sandbox and launcher.

### Removed
- A stray test file with a broken name (`tests/test#U2044__init__.py`) and a duplicate copy of the contracts at the repository root (the document lives in `docs/KERNEL_CONTRACTS.md`).

## 0.3.1 - 2026-11-30

### Added
- **About dialog (roadmap 1.6)** in the host, the sandbox and the launcher: license notice, no-warranty statement, link to the source code and issue tracker, credits, and a *Copy version info* button (versions, browser and plugin names only; nothing is sent anywhere). Closes with Escape. `FDIP_SOURCE_URL` points the links at a fork's own repository.
- **README screenshots and replay animation (roadmap 1.5)** in `docs/images/` (880 KB total), generated from the real running apps by `tools/make_screenshots.py` (developer tool; needs `playwright` and `pillow`, the apps themselves stay zero-dependency).
- `tests/__init__.py`, so `python3 -m unittest discover -s tests -t "." -v` works.
- Tests (now 47): About dialog in all three apps, fork source URL, README image references and size budget, local Markdown links, and "code version equals newest changelog entry".

### Fixed
- **With several viewports, the first viewport(s) could be drawn stretched.** A card is first sized while it is the only card in the grid and shrinks when the next one arrives, but nothing redrew it. Viewports are now sized and drawn in a second pass after all cards exist, and any change to a canvas's on-screen size redraws it. A test fails without the fix.

## 0.3.0 - 2026-11-30

Rendering foundation (roadmap 1.1 + 1.2). Verified by measuring real pixels in a headless browser.

### Fixed
- **Circles were drawn as ovals.** Each viewport canvas had a fixed 340x240 pixel buffer that CSS stretched to the card width (about 2.6x too wide at 1280x800). The buffer now matches the on-screen size, so circles, squares and hexagons keep their true proportions (measured: circle 1.00, square 1.00, hexagon 1.153 vs. the true 1.155) at any window size. Output is also sharp on high-DPI screens.
- **R_theo was wildly overestimated** (668 vs. an achieved radius of 160 in one run) because the formula was fed every unit, including the thousands of tiny Gen-1 interstitial fillers, as if each were full-size. It now uses the area-equivalent number of full-size units (same run: 145, ratio 1.1x). New `theoreticalRadiusFor(units)`; the dashed R_theo ring, replay and blueprint export all use it.
- **Click-to-draw polygon points landed in the wrong place** whenever the canvas was stretched or the view scale differed from the click maths; clicks now map exactly, and the view no longer jumps while a custom polygon is being clicked out.
- **Square containers had their corners clipped** in the viewports; the view now fits the container's true extent.
- **Results, Replay and the efficiency graph were distorted** inside popups (fixed-size canvases squeezed by CSS); all now size to their box.
- Results no longer wipes the replay frame when the window is resized or the R_theo toggle is used (the replay owns the shared canvas).

### Added
- **Container-aware results and replay.** Hexagon, square and custom containers are drawn with their real outline everywhere. For non-circular containers the circle-only rings and the R_theo metrics are replaced by the container's shape and area.
- **"Show R_theo ring" toggle** (off by default). The view zooms to the container and the achieved layout; the R_theo ring only widens it when switched on.
- Viewport canvases are now square when the card is wide enough (never taller than 60 % of the window).
- **New host API for plugins:** `getContainerOutline()`, `renderLayout(canvas, layout, options)`, `fitCanvas(canvas)`, `watchCanvas(canvas, redraw)`, `theoreticalRadiusFor(units)`, `layoutPrefs`. The Sandbox's mock host provides the same functions.
- Tests (now 38): pixel-measured proportions for every container shape, HiDPI buffer size, the outline API, the R_theo fix, hexagon results + replay, ring toggle, click-to-draw accuracy, and **every host plugin validating inside the Sandbox**.

### Changed
- Plugin versions: step2a_results 1.1.0, step2b_graph 1.1.0, step2c_replay 1.1.0, step3_series 1.0.1.

## 0.2.2 - 2026-11-29

### Changed
- **License: MIT -> GNU AGPL v3.0 or later.** All source headers now read `SPDX-License-Identifier: AGPL-3.0-or-later`; README and CONTRIBUTING updated; tests check every source file. Releases 0.1.0 - 0.2.1 were published under MIT and remain available under it to those who received them.
- The `LICENSE` file is not shipped inside the release zip; use the official AGPL-3.0 text from gnu.org.
- Bundler: a license line is never used as a plugin's one-line summary.

### Docs
- `ROADMAP.md` rewritten: Claude's brainstormed ideas merged in (marked with a star), a **trusted community platform** designed around verified-only plugins (hash-pinned reviews, review in a throwaway virtual environment, previews, badges, revocation), licensing and plugin-policy items.

## 0.2.1 - 2026-11-29

### Fixed
- The sidebar edge tab (`core_ui_layout` 1.0.6) was drawn on top of open popups such as Results & Analysis. It now sits behind them. A browser regression test confirms it fails without the fix.

### Docs
- `ROADMAP.md` rewritten from tester feedback: new rendering foundation (square canvases and container-aware replay) and a phased **Solve Mode** ("fill this container" / "fit these units") feature.

## 0.2.0 - 2026-11-29

First release tested end-to-end in a real (headless Chromium) browser at Steam Deck size (1280x800).

### Added (roadmap Tier 1.2)
- **`tolerance_and_clumping` 1.1.1: overlap-free clumping.** A rigid Gauss-Seidel projection first makes the layout valid for the chosen tolerance, then every unit slides inward toward the seed (or centroid) and stops the instant it would touch a neighbour, so a valid layout can never become invalid. The result is verified; if it cannot be made valid the original layout is restored and the reason is recorded in `session.compaction`. Works on jammed layouts with thousands of mixed-size Gen-1 units (27-72 ms per session in a real sweep) and uses a grid so large N stays fast. New **Pin seed anchor** option.
- Version number printed at startup by every server (and shown in the Control Center) so you can tell exactly which files are running.
- Browser regression tests (run automatically when `playwright` + Chromium are installed, skipped otherwise).

### Fixed
- **Control Center buttons crashed** (`focusOrOpenTab is not defined`): the helper was never written, and a stale second set of launch handlers overwrote the dropdown-aware ones. Added the helper; stale handlers removed; launching again after a Stop now reloads the tab.
- **Launcher is silent when a server cannot start** (e.g. port 8765 already in use): the host now falls back to a free port, and the launcher reports startup failures with the server's last output.
- **"Results & Analysis" menu grew every time it was opened** (its own buttons were re-collected as plugin buttons). Same fix for "System & Settings"; menus now list each button once.
- **The floating "Hide Controls" button covered "Start Sweep"** on 1280x800. It is now a slim tab on the sidebar's edge.
- **Hide Controls / `H` hid the wrong panel** (the top bar) because the sidebar was guessed from the page layout. Both plugins now use the real `#sidebar` element.
- **Sandbox was missing "Force Sandbox Override" and "Manage Loose Plugins"**: that upgrade loaded before the buttons it needs existed and silently gave up. It now waits for them.
- **Collapsible sections** (`ui_drawer_toggle` 1.0.4) now number only top-level sections, so the first three stay open on short screens.

### Changed
- Plugin versions: core_ui_layout 1.0.5, tolerance_and_clumping 1.1.1, ui_drawer_toggle 1.0.4.

## 0.1.0 - 2026-11-28 (first public release)

First public commit of the FDIP Engine: host, sandbox, bundler, launcher, 9 host plugins and 8 sandbox upgrades (previously developed privately; bundle milestones V1.06-V1.08).

### Fixed in preparation for release
- **Launcher security:** `/api/start` could be told to run any script path, and the headless sweep `eval`'d request text. Scripts are now restricted to `fdip_host*.py` / `fdip_sandbox*.py` in the project folder, and expressions go through an AST whitelist with size limits.
- **All three servers** now reject requests whose `Host`/`Origin` is not local, require `application/json` for writes, cap request bodies at 2 MB, return proper 403/404 responses and sanitise plugin names.
- **Launcher status crash:** `sandbox_builds` was used before assignment, so the Control Center status call failed.
- **Headless sweep never returned a result** (function ended without `return`); it now returns `top5` and `winner`.
- **Safe mode did nothing:** `FDIP_SAFE_MODE` is now honoured by the host (no plugins served, no bundled plugins run, visible banner).
- **"Sync New Plugins" / Auto-Sync failed** because `/api/plugins?t=...` (with a query string) was not recognised.
- **Corrupted `line_numbers_and_history.js`** (another file had been pasted into the middle of a string) repaired; case-duplicate `Line_Numbers_and_History.js` removed; `static_code_lines.js` recovered from the project log; `smart_bracket_scanner...js` renamed `smart_bracket_scanner.js`.
- **Hotkey conflict:** `ui_drawer_toggle` (1.0.2) no longer handles `H` when `core_ui_layout` is loaded (both toggling cancelled each other out).
- **Hot reload no longer duplicates** toolbar buttons, completion actions or sweep hooks.
- **Bundler:** `--root` option; skips tombstones, case-duplicates, `@failedAutoDetect` files and (when Node is present) files with syntax errors; no longer rewrites every `V1.x` string in the source; HTML-escapes the manifest modal.

### Added
- `LICENSE` (MIT), `README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `ROADMAP.md`, `HANDOFF_PASSOFF.md`.
- `tests/` with 23 checks, including an expected-failure test that reproduces the zero-tolerance clumping overlap bug.

### Known issues
See README.
