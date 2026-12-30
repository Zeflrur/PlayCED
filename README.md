# PlayCED - An FDIP Engine

**A zero-dependency, offline-first N-dimensional spatial packing, geometric optimization, and visual math-building engine.**

**Runs on:** Linux / SteamOS · Windows · macOS (Python 3.8+ and a modern browser). Nothing to install.

Pick a growth formula `r(n)`, `θ(n)`, sweep it across several attempts, and watch the layouts compete on packing efficiency. Then replay how the winner was built.

**What works today:** circles, squares, hexagons and other shapes packed into a circle, sheet, hexagon or a shape you draw or trace, and balls packed into a box, a tube, a ball or a body you build yourself. The engine underneath checks geometry in up to 32 dimensions; placing units works in two and three so far. What you find goes into a report, a sheet, a presentation or a web of ideas, all from the same parts.

> **Status: pre-release (v0.9.4.0)**; see the [changelog](CHANGELOG.md). Feedback and issues are welcome.

**Author & Maintainer:** Zeflrur
**License:** GNU AGPL v3.0 or later, see [LICENSE](LICENSE); project names and Verified badges are governed by [TRADEMARK.md](TRADEMARK.md).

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

## Quick start

Requires **Python 3.8+**. Nothing to install.

```bash
git clone https://github.com/Zeflrur/PlayCED.git
cd PlayCED
python3 fdip_launcher.py        # opens PlayCED in your browser
```

or start a component directly:

```bash
python3 fdip_host.py            # the app alone on http://127.0.0.1:8765  (optional: pass a port)
python3 fdip_sandbox.py         # plugin test bench on a free port
python3 bundle_fdip.py          # build single-file standalone releases
python3 install_launcher.py     # create a desktop / app-menu shortcut (Linux/SteamOS, Windows, macOS)
```

`FDIP_SAFE_MODE=1 python3 fdip_host.py` starts the core simulator with all plugins disabled, which is useful if a plugin ever breaks the UI.

**Languages.** Python starts PlayCED and hands its pages to your browser. The engine and the tools are JavaScript, the pages are HTML, and `faces/face.css` is the look they share. Every browser reads these three by itself, so there is nothing else to download.

## Features

- Manual, Fill and Fit sweeps in circles, sheets, hexagons and shapes you draw or trace, with replay and comparison.
- Units of any flat shape: circles, squares, capsules, or a part you draw yourself.
- Real sizes, areas to keep free, and cut files for laser cutters and CNC machines.
- Six examples to start from: press "Examples".
- Editable growth formulas, gap or overlap control, clumping and gap filling.
- A studio to draw containers, solid units and fillers, paint, draw vector curves, edit tone curves and animate in layers (**Art Studio** with left tool rail, contextual Tool Options, and niche tools), compare example vs personal work (**Project Showcase**), build formulas out of blocks, and run **Bodies** in three dimensions.
- Bodies in three dimensions from parts, for a 3D printer or as a container to fill, with wind, rain and scenery around them.
- An engine for rules of your own, over thousands of millions of numbers, that uses all cores and shows what your hardware gains.
- Notes, projects and your own tools at hand beside whatever is open.
- A packing box for different things at once, with foam: squares to pull out, or a cut file.
- Three dimensions: balls in neat layers, poured in, or by a formula, with slices to look inside.
- Light, dark, high contrast, or colors of your own.
- A calculator that says why: every step with its reason, and how far each number can go. With sheets for formulas and rules of your own.
- **Report:** a web of linked texts, sheets, shapes, files and presentations, with multi-dimensional pattern analysis, Web Pattern lens, and sheet correlations.
- **Playground:** a game against the engine (bring coins into the smallest ring) and **Ideas** (interactive prime and lattice showcases with inspectable makeup).
- A textbook with figures that move, collapsible makeup drawers, and walks through each tool that show you where to press.
- A home screen that is yours: **Home** (minimize and resume) beside **Programs**, room pickers with geometric SVG symbols and optional **Radial** view, movable `?`, **Module circles** created from `+` or `Edit`, unified `Ctrl+K` card finder with 4-side inspector, and floating cards.
- Every result is audited by ways that share nothing with the engine (tagged `builtin` or `(from plugin: <name>)`), and you see who looked and what they found.
- Everything you save lies in one folder with one search, a bin, backups, and a session-only **Leave no trace this time** option. Finished runs can be opened again and replayed.
- Install check and safe zip updater (`fdip_launcher.py --check` / `--update`), prompt & attribution ledger (`tools/log_prompt.py` / `data/prompt_log.json`), plugin system, plugin test bench, single-file bundler, and Control Center.

The full list is in [FEATURES.md](FEATURES.md).

A backup of the older engine is at `?engine=v1` (scheduled to be dropped before `1.0.0.0` once unified card parity matches bit-for-bit, Q9).

## Screenshots

![Balls in a box in three dimensions, cut open to look inside](docs/images/space.webp)

![A question in the middle, tied with strings to a text, a sheet, a shape and a presentation](docs/images/report-web.webp)

| Art Studio (Honeycomb Emblem placeholder) | Studio Picker with symbols | Module Circle |
|---|---|---|
| ![Art Studio with layered Honeycomb Emblem placeholder](docs/images/studio-art.webp) | ![Studio picker showing geometric SVG symbols](docs/images/studio-picker.webp) | ![User-created branching Module Circle](docs/images/module-circle.webp) |

![Two viewports racing in a multi-viewport sweep; the leader is outlined in green](docs/images/host-sweep.webp)

| Circle container | Hexagon container |
|---|---|
| ![Results and analysis for a circular container](docs/images/results-circle.webp) | ![Results and analysis for a hexagonal container](docs/images/results-hexagon.webp) |

<div align="center">

<table><thead><tr><th align="center">Slow-motion formula replay (with solved coordinates &amp; effective-fit deltas)</th></tr></thead><tbody><tr><td align="center"><img src="docs/images/replay.webp" alt="Slow-motion formula replay (with solved coordinates and effective-fit deltas)" /></td></tr></tbody></table>

</div>

| Control Center | Plugin Sandbox |
|---|---|
| ![The Control Center launcher](docs/images/launcher.webp) | ![The Lite Sandbox validating a plugin](docs/images/sandbox.webp) |

*Images are generated from the running apps by `tools/make_screenshots.py`.*

## Where it is going

In order (details in the [roadmap](ROADMAP.md)):

1. **Before 1.0:** finish migrating plugins and the sweep onto the unified card list, drop `?engine=v1` after bit parity, add n-D home space and visible weight, sounds, a tour of each tool, a real Steam Deck test, and cleaning sweeps.
2. **More dimensions:** drones that share a corridor in space and time, and patterns in 5 to 12 dimensions.
3. **After it:** isolated plugins and a verified hub, native and quantum back ends, a visual block builder and classroom lessons.

## Documentation

| Read | For |
|---|---|
| [FEATURES.md](FEATURES.md) | What works today |
| [SOURCES.md](SOURCES.md) | Whose work PlayCED builds on: numbers, proofs, methods |
| [CITATION.cff](CITATION.cff) | How to cite PlayCED; GitHub shows it under "Cite this repository". The whole citation page is in PlayCED: Home, "Citations" |
| [KNOWN_ISSUES.md](KNOWN_ISSUES.md) | Open bugs and limits, with steps and pictures |
| [docs/PRINCIPLES.md](docs/PRINCIPLES.md) | What PlayCED believes in, and where two rules pull against each other |
| [IDEAS.md](IDEAS.md) | Design notes and brainstorming behind roadmap items; nothing there is promised |
| [ROADMAP.md](ROADMAP.md) | The work queue, planned items and wishes |
| [docs/SESSIONS.md](docs/SESSIONS.md) | What each upcoming piece of work involves |
| [docs/PLUGIN_AUTHORING.md](docs/PLUGIN_AUTHORING.md) | Making a plugin, alone or with an AI |
| [docs/PLUGINS.md](docs/PLUGINS.md) | What a plugin can use, function by function |
| [docs/KERNEL_CONTRACTS.md](docs/KERNEL_CONTRACTS.md) | Frozen data contracts |
| [CHANGELOG.md](CHANGELOG.md) | What changed |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Project layout, tests, commit rules |
| [SECURITY.md](SECURITY.md) | Reporting problems |
| [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) | Community expectations and reporting (`PlayCED-Engine@gmail.com`) |

## Known issues

Open bugs and limits are in [KNOWN_ISSUES.md](KNOWN_ISSUES.md). Most noticeable today: Fit is up to 3% above the best known size for more than 31 circles. A sweep you stop keeps the attempts that were done; the size search ("Fit") keeps nothing when you stop it halfway.

## Safety and your source

- The servers listen on `127.0.0.1` only and reject requests whose `Host` or `Origin` isn't local.
- **Plugins are JavaScript with full access to the app page.** The sandbox checks them but is not a security boundary. Only install plugins you trust or have read.
- If you run a modified copy for other people, the AGPL asks you to offer them your source: `FDIP_SOURCE_URL=https://example.org/your-fork python3 fdip_host.py`.

## License

FDIP Engine is free software under the **GNU Affero General Public License v3.0 or later (AGPL-3.0-or-later)**. In plain terms (this is a summary, not legal advice; the LICENSE file is what counts):

- You may use, study, modify and share it, including commercially.
- If you distribute it, or offer a modified version to users over a network, you must make the corresponding source code available to them under the same license. It cannot be turned into closed-source software.
- Copyright notices and attribution must be kept.

Plugins: how the AGPL applies to separately written plugins that are loaded into the app is a question this project is still settling; see the plugin policy item in [ROADMAP.md](ROADMAP.md). Until then, plugins listed by this project must be released under an open-source license compatible with the AGPL.

Versions released before 0.2.2 (0.1.0 - 0.2.1) were published under the MIT License; copies obtained under that license remain available under it. Version 0.2.2 and later are AGPL-3.0-or-later.

**Names and badges.** *PlayCED* and *FDIP Engine* are project marks, and the "Verified" badges are reserved to official builds and the official plugin catalog. The AGPL covers the code, not the names. Descriptive attribution is welcome: a fork may call itself "*Your Name* — based on FDIP Engine", and a plugin may say "for PlayCED" or "FDIP-compatible". The full policy is in [TRADEMARK.md](TRADEMARK.md); this is a summary, not legal advice. Wherever PlayCED is not just the logo or the short form, the full name is **PlayCED - An FDIP Engine**.

## Acknowledgments & authorship

Core geometric framework (FDIP / τ = 2π), system architecture, and feature specifications designed by **Zeflrur**.

AI models recorded so far (full list and citation details live on the in-app Citations page and `data/citations.json`, waiting only for Zeflrur's final `--complete` confirmation before the first GitHub Release):

- **Claude (Anthropic):** **Claude Sonnet 5.5** for most Claude implementation and marked (✦) brainstorming prior to 2026-12-24; **Claude Opus 5.6** from 2026-12-24 onward (`0.6.4.0` to `0.9.1.5`); **Claude Sonnet 5.6** for runtime reviews of `0.7.0.0` and `0.7.21.0`; **Claude Opus 5.5** for `0.9.1.6`.
- **Gemini (Google):** **Gemini (browser and "auto" mode)** for pre-Claude milestones (`V1.06` to `V1.08`) and initial scaffolding (Session Ref. FDIP-SANDBOX-PIPELINE-TAU), plus later brainstorming (`IDEAS.md` section 16 and part of section 18), patch analysis, review questions, and post-`0.9.1.6` implementation, audit hardening, documentation, screenshots, and release `0.9.2.0`.
- **ChatGPT (OpenAI):** assisted ten releases (`0.6.1.1` to `0.6.1.9` and `0.6.4.0`) and reviewed `0.7.0.0` by reading.
- **Grok (xAI):** brainstormed `IDEAS.md` section 17.9 (which section 18 also builds on).

These AI systems were used as development tools; they are credited here for transparency and are not authors, owners or licensors of this project.
