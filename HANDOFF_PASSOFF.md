# PlayCED - An FDIP Engine: Handoff (2026-12-26)

Maintainer: Zeflrur. Code: AGPL-3.0-or-later (maintainer keeps `LICENSE`; release zips omit it - never overwrite it). Assistance credited: Gemini (Google AI, ref FDIP-SANDBOX-PIPELINE-TAU), Claude (Anthropic), ChatGPT (OpenAI).

## Read in this order
1. [ROADMAP.md](ROADMAP.md): the work queue (what is next) and the item catalogue.
2. [docs/SESSIONS.md](docs/SESSIONS.md): what the next session involves.
3. [docs/KERNEL_CONTRACTS.md](docs/KERNEL_CONTRACTS.md): frozen contracts.

0.3.1 facts 1 to 14, the golden record notes and early session logs: [docs/history/handoff-0.3.1.md](docs/history/handoff-0.3.1.md).

## Commands
- **Tests:** `python3 -m unittest discover -s tests -t "." -v` (browser tests skip without `playwright` and Chromium, JavaScript checks skip without `node`)
- **API surface check:** `python3 tools/generate_api_surface.py --check`
- Run: `python3 fdip_launcher.py` (opens the home screen; `--control` opens the Control Center first). Build: `python3 bundle_fdip.py`. README images: `python3 tools/make_screenshots.py` (needs playwright and pillow)

## State
- Version 0.8.8.0. Release numbers follow the rule in CONTRIBUTING.md.
- Row 5 is done. A GPT model reviewed 0.7.0.0 by reading; its three code findings are fixed in 0.7.2.1. Sonnet reviewed it by running it; its findings are fixed in 0.7.5.0 (KI-29 to KI-37). Sonnet reviewed 0.7.21.0 as well; its findings are fixed in 0.7.21.1 (KI-48 to KI-51). None of these is an independent audit. Row 6 is done: readout parts, the shared summary, the layout check (contract 19) and plugins that describe themselves (`meta.title`, `summary`, `features`). Row 7 has begun: settings are data (contract 20) and the calculator face is done (0.7.6.0). Buttons, groups and owners are done (0.7.7.0, contract 19.2). `fdip-expr@1` (4.3) works out formulas without running code (0.7.8.0); the playground is its first use and waits for the maintainer's view. Row 8 is done (0.7.9.0): the results window is built from parts. Row 9 is done: run history and pausing (0.7.10.0), video, positions and formula (0.7.11.0). Row 10 is done: real sizes, sheets, cut files, rows and yardsticks (0.7.12.0 to 0.7.16.0). The maintainer likes the playground. Next: row 11; its drawing window (0.7.17.0) and no-go zones (0.7.18.0) are done, custom unit shapes (3.1) are next. Tier F rules 5 and 6 apply: every part can be replaced; one purpose, one place. The systems experiment (G.12) waits for a reader to try the new cards.
- Row 11: the drawing window (0.7.17.0), areas kept free (0.7.18.0) and units of other shapes (0.7.19.0, contract 26) are done, and so are units you draw yourself and cut files for every shape (0.7.20.0). Row 12: examples (contract 27) with K5.1 and K5.2 are done (0.7.21.0). K5.3 followed in 0.8.0.0. Next: K5.4 and K5.5.
- Four releases of 2026-12-26, asked for by the maintainer: whole shapes turn, mirror and stretch in the drawing window, which now draws container, areas and unit in one visit (0.7.27.0); a menu on right-click (0.7.28.0, contract 33); PlayCED opens with the home screen and stays in one window (0.7.29.0, contract 31); one look for every screen from `faces/face.css`, and a new sandbox page (0.7.30.0, contract 34). This is part of row 13. The full Design Studio (U.15) is still a tool of its own to be built.
- Then, on the same day: the sandbox and the Control Center became panes like every other tool, and the code under test got a page of its own (0.7.31.0, contracts 31 and 32). The sidebar has one section for shapes and one for size and units (0.7.32.0). The drawing window became the mini studio: a shell (`plugins/drawing_board.js`) and a pack of parts (`plugins/studio_tools.js`), with a brush, a lasso and "Reverse" (0.7.33.0, contract 35). The full Design Studio (U.15) can use the same parts.
- Then: looks, colors for every eye and text size (0.7.34.0, contract 34). `core/fdip_look.js` and `core/fdip_about.js` are in every page. "What's new" after an update (0.7.35.0, contract 36, `data/news.json`). A report to read before it goes out, forms on GitHub, and `tools/make_release.py` (0.7.36.0). The citation page and its gate, news as a circle at home, the way back from other builds (0.7.37.0, contract 37). The report notes steps, takes a picture to mark and shows the code behind a part (0.7.38.0, contract 38, `core/fdip_report.js`). Your own colors (0.7.39.0, contract 39, `core/fdip_palette.js`). Row 12: Space, balls in three dimensions (0.8.0.0, contract 40, `core/fdip_space.js`, `faces/space.html`). Packing box, different things in one box with foam (0.8.2.0, contract 41, `core/fdip_box.js`, `faces/box.html`). PlayCER holds the main screen, the packing box and space as sides of one room, a small "+" adds files, plugins and the pages in `faces/own`, and a bar at the bottom holds what you set (0.8.3.0, contracts 42 and 43, `core/fdip_bar.js`). The Studio builds formulas out of blocks (0.8.4.0, contract 44, `core/fdip_blocks.js`, `faces/studio.html`). PlayCER begins with projects (0.8.5.0, contract 45, `data/projects.json`, `core/fdip_projects.js`, `faces/projects.html`). **No GitHub Release yet:** Zeflrur wants every AI model that helped on record first (0.8.1.0, `tools/find_models.py --status`). The calculator says why (0.8.6.0, contract 46, `core/fdip_calc.js`); the calculator and the playground of before are its sides `fits` and `sheet` (`faces/fits.html`, `faces/sheet.html`). The Playground is for games (contract 47, `core/fdip_coins.js`, `data/games.json`). The Textbook (0.8.7.0, contract 48, `data/textbook.json`, `core/fdip_figures.js`) walks through tools with "Show me"; when a control is renamed, its test says which step to change. The Studio opens into circles of its own (0.8.8.0, contract 49): `faces/shapes.html` gives the drawing plugins a page, `core/fdip_bench.js` holds their order for both screens, `faces/blocks.html` is the block page.
- Row 4 is done. `?engine=v1` stays for the first release.
- Open problems: [KNOWN_ISSUES.md](KNOWN_ISSUES.md). Shipped features: [FEATURES.md](FEATURES.md). Doc rules: [CONTRIBUTING.md](CONTRIBUTING.md).

- At the end of a session, go through every file in the "Keep the docs current" table in [CONTRIBUTING.md](CONTRIBUTING.md), not only the one for the change.

- Direction: a math-focused design engine, creators before classrooms. The Design Studio is a separate app (U.15) with a small canvas in the main app (U.19).

- Ideas approved 2026-12-17 (IDEAS 11, 12, 14) are scheduled in the roadmap. Decided 2026-12-19: Tier U items added since 2026-12-14 are After 1.0 in the release-gate triage.

- Writing rules for the docs are in CONTRIBUTING.md and checked by `python3 tools/check_docs.py --check`. Approved ideas are never removed or shortened; IDEAS 16.3 (neural networks in blocks) is approved work.

- Card Table stage 1 exists: `python3 tools/card_table.py status|bundle|handoff|meter|serve`. Generate the session handoff with `handoff --write`.

- IDEAS 16 (Gemini, approved verbatim 2026-12-19) is ROADMAP Tier G, After 1.0 by default. IDEAS 17 is Claude's brainstorm on top of it, approved 2026-12-20. Tier G extensions: 17.9 (Grok, xAI) and 18 (a merged synthesis from Gemini and the strong-solver brainstorm, building on rescued Grok twists). Rule: two lanes, one judge; `NONREPRODUCIBLE_SOURCE` exists, `REPLAY_VERIFIED` is proposed for K6.4. Full text lives in IDEAS.md only. The holiday-tree planner plugin is parked (outside the repo).

## Architecture
Stdlib Python servers (127.0.0.1 only) serve single-page apps: host (`window.FDIP`, plugins in `plugins/`), sandbox (mock host API) and launcher. The kernel is `core/fdip_kernel.js` (between its `KERNEL v0.4 BEGIN/END` markers). It runs without a page; `fdip_host.py` inlines it into the served pages and `bundle_fdip.py` embeds it in standalone builds. `core/fdip_draw.js` draws layouts for every face, `core/fdip_menu.js` shows the menu of a right-click, and `faces/face.css` holds the colors of every screen. Two small faces, `faces/calculator.html` and `faces/playground.html`, are served at `/calculator` and `/playground`. `core/fdip_sheet.js` is the playground's engine: formula, rule and example in, report out (contract 21). The page animates its own loop over the engine’s attempt runners; the backup loop and its geometry remain behind `?engine=v1`. The sandbox mock mirrors every API addition (`test_api_surface.py`). The launcher starts the host and the sandbox and tells both its address (`FDIP_CONTROL_URL`), which is how the home screen finds the way to the sandbox and back.

## Rules
Additive, versioned API; plugins return patches and never mutate live state, and undo on unload what they add outside `FDIP` (`onCleanup`); bump `VERSION` in all three servers and `CHANGELOG.md` together. Hashes are byte-exact only within one engine build.

## Where the circle/loop assumptions live (host functions)
`stepSweep` (fixed-N placement loop), `snapToTangent`, `overlapsExisting`, `containsCircle`, `applyInterstitialStepDown`, `findTopSeed`, `computeEnclosingRadius`, `computeSessionEfficiency`, `createAttemptSession`, `updateLeaderPromotion`, `evalCustomFormula`. Clumping is the `onSweepComplete` plugin `tolerance_and_clumping`. See `docs/KERNEL_CONTRACTS.md` section 11 for where each one goes.

## Decisions to keep
- Zero-dependency runtime (dev tools may use playwright/pillow); no telemetry; the community hub lists only verified, hash-pinned plugins and opens only after Phase K4.
- Hashes are byte-exact per engine build only; cross-engine trust comes from recompute within epsilon.
- Untrusted code never falls back to in-page execution (fail closed).
- **Pure representation principle (2026-12-21):** every act PlayCED itself performs is a short program of pure steps described by an *Act card* (inputs and outputs with units of measure, rule, guarantees, tiers costed in operations, canary cases, failure codes, checked references). Tiers are declared and recorded, never picked from machine speed. It binds our own development, not community plugins, which are verified rather than trusted. Full text: ROADMAP.md, Tier K, "Pure representation principle".
- Remote executors need per-use consent and are never part of any telemetry. Bridge endpoints come only from the user's local `bridge.json`, never from the hub.
- **Name forms:** the short form (logo, badge) is `PlayCED`; wherever PlayCED is not just the logo or short form, use the full slogan **PlayCED - An FDIP Engine**.
- **License:** AGPL-3.0-or-later (README and file headers). Changing it to AGPL-3.0-only would change the headers, README and `SECURITY.md` together.
- **Marks:** *PlayCED* and *FDIP Engine* are both reserved project marks, and the "Verified" family of badges is reserved to the official catalog. Descriptive attribution is permitted: forks `[Fork Name] — based on FDIP Engine`, plugins `for PlayCED` or `FDIP-compatible`. The legal wording goes in `TRADEMARK.md` (L.3). Provenance is derived by the host from signed hashes, never claimed by plugins or blueprints.
- Open licensing items (plugin license rule L.1, DCO vs CLA L.2, name policy L.3, source-offer L.4) are in ROADMAP "Licensing & policy".
