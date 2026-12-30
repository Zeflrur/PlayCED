# PlayCED - An FDIP Engine: Ideas Backlog

**Author & Maintainer:** Zeflrur. Brainstormed 2026-11-29 with Claude (Anthropic) as a development aid.

Nothing here is committed work; it is the reasoning behind the starred (✦) items in [ROADMAP.md](ROADMAP.md), which is the plan of record. Tags: **[S]** small, **[M]** medium, **[L]** large. License: AGPL-3.0-or-later.

**Credit:** brainstormed by Claude (Anthropic) on 2026-11-29 and adopted by the maintainer, Zeflrur. Where the maintainer changed an idea, the section says so; the trusted-plugin design in 2.1 is the maintainer's and replaces the first draft.

**Promoted 2026-12-17:** the approved ideas in Sections 11, 12 and 14 are scheduled in [ROADMAP.md](ROADMAP.md) (U.21 to U.26, 3.18 to 3.22, K5.7, K5.8, K10.5, and notes on K6.2 to K6.4). This file keeps the detailed reasoning. Section 13 is a workflow note, not a roadmap item. Section 16 (Gemini) was approved on 2026-12-19 and added to the roadmap as Tier G; Section 17 is Claude's brainstorm building on it (approved 2026-12-20, with notes in 17.9). Section 18 (a merged synthesis from Gemini and the strong-solver brainstorm, 2026-12-20) was approved the same day and is in Tier G. Credits: 16 Gemini, 17 Claude, 17.9 Grok (xAI).

**Principle check before promotion (added 2026-12-22).** An idea moves from this file to [ROADMAP.md](ROADMAP.md) only when the maintainer approves it *and* it passes the checks below, recorded in its roadmap entry. Run checks 1 to 5 at **every fidelity tier** of the idea (cheapest to fullest), and checks 6 to 8 against the **roadmap Tier** it would join. The principle itself is in ROADMAP.md, "Pure representation principle".

1. **Pure steps.** Written as explicit inputs, pure steps and outputs: no hidden state, clock or unseeded randomness.
2. **Act card fillable.** Units of measure, guarantees, validity range, canary cases and failure codes can all be stated.
3. **Tier honesty.** Each tier is declared and recorded, costed in operations, and never chosen from machine speed. A cheaper tier is a labelled approximation with an error bound or a one-sided guarantee, and anything that decides pass or fail uses a tier that has one.
4. **Efficient logic path.** The logic is defined the cheapest sound way. If the proposed method is not, keep the understanding and change the method.
5. **Honest limits.** It claims no more than its canary cases and checked references support.
6. **No forward dependency.** It passes its own tests without anything from a later Tier or an unbuilt feature; otherwise split it or move it later.
7. **No frozen contract broken.** It names the contract clauses it touches; changing a frozen one needs a written maintainer decision.
8. **Costed.** It states its size and the operation-count budget of its cheapest and fullest tiers.

## Status at a glance

Copied from the roadmap. The status of each section is in its own first lines.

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

---

## 1. Forces, tolerance and clumping (design note)

The three ideas people mix up are really three different jobs:

| Piece | Job | Today |
|---|---|---|
| **Signed tolerance** (+ overlap / 0 tangent / - gap) | The *rule*: how close two units are allowed to be | Slider in Tolerance & Clumping; honoured by placement and by clumping |
| **Clumping** | An *action*: pull everything toward the seed/centre | Rigid and overlap-free since 0.2.0: slides each unit in until it would break the tolerance rule |
| **Forces** (planned, `external_forces.js`) | *Actions* generalised: gravity in any direction, attraction/repulsion points, boundary push, anchor bias | Not built |

**Recommended model:** forces *propose* movement, one contact solver *enforces* the tolerance rule. Then clumping is simply the "inward gravity" force, the tolerance slider stays the single source of truth, and every new force is overlap-safe by construction. Nothing is lost by the hard version: the old springy behaviour was never a feature, it was the bug.

Possible extras once forces exist:

- **Soft contact** [M]: let units compress with a stiffness setting instead of a hard stop. Useful for squishy things (tree canopies, foam, cells, cushions) where "a little overlap costs a little" is the truth. Optional, off by default.
- **Anisotropic gravity** [S]: wind, slope, "stack toward this edge" for sheet nesting.
- **Shake / anneal** [M]: small random jostle with cooling to escape jammed layouts (the straight-inward slide cannot reach those). Fixed seeds keep it reproducible.
- **Force presets** [S]: "Settle like sand", "Pack toward a corner", "Spread evenly".

---

## 2. Community & ecosystem

### 2.1 Trusted plugin hub inside the launcher (maintainer's design)

Browse, search, install, update and uninstall community plugins without leaving the launcher, **with only verified plugins ever listed**. (First draft of this section proposed an "Unreviewed" tier; the maintainer rightly rejected it: the hub must never serve code a stranger posted just because it exists.)

- **Verified-only.** A plugin reaches the one-click list only after: automated contract tests and a static permission scan -> a run in a **throwaway virtual environment** (disposable CI machine, headless browser, network blocked, behaviour recorded) -> review by at least two security reviewers (never the author) -> pinned by **SHA-256 hash**. Any code change is a new version and starts over.
- **Previews before install, generated by the system, not written by the author:** what the plugin adds (buttons, popups, hooks, formulas), before/after screenshots or a short capture, permissions in plain language, a diff against the last verified version.
- **Badges:** Verified by Security Team (names, date, hash), Official, Popular (community votes; no tracking), community group tags (Education, RF, Maker, Agroforestry, Research...), Compatible / Needs update, Revoked.
- **Revocation list:** if a verified plugin is later found harmful the launcher disables it at the next start and explains why.
- **Manual installs** (drag-and-drop) stay available for developers but are outside the hub and always labelled unverified.
- **Catalog = one static `catalog.json`** in a GitHub repo (GitHub Pages / raw): id, name, author, version, `apiVersion`, description, tags, license, permissions, `url`, `sha256`, preview assets. No server to run or pay for.
- **Zero-dependency client:** Python `urllib` over HTTPS, size limit, the hash must match before anything is written.
- **Offline first:** ship a snapshot of the catalog so the hub works on a Steam Deck with no network.
- **Update + rollback:** keep the last 3 versions of each plugin; "Plugin Time Machine" restores one in a click.
- **Honest limits:** no review can prove a plugin harmless (harmful behaviour can be hidden or delayed), so the defences are layered: scan, disposable-VM behaviour, two reviewers, hash pinning, previews, revocation, Safe Mode, Plugin Bisect, rollback.

### 2.2 The forum (maintainer's preference)

A community-run, community-moderated forum, with a **separate Security Reviewer group** (forum moderators keep order; reviewers sign off plugins). Practical start: **GitHub Discussions**, which is free, searchable and sits next to the issues, with roles mapping to moderators and reviewers; the project can move to a dedicated forum later if the community outgrows it. Make it feel native:

- **"Report a problem" button** in launcher and host [S]: builds the post automatically (FDIP version, OS, Python, plugin list + versions, last error, optionally the recipe), shown to the user to review and redact before anything is sent. Saves the "what version are you on?" round trip.
- **"Share to Gallery"** [S]: opens a pre-filled post containing a recipe string (see 2.4).
- Categories: Show & Tell, Plugin Help, Plugin Submissions, Formula Lab, Ideas, Q&A.
- A published reviewer policy [S-M]: how reviewers are chosen, the checklist, conflict-of-interest rule, appeals.

### 2.3 Formula packs: the safest first thing to share **-> Roadmap**

Most contributors don't write plugins; they discover *formulas*. Make formulas **data, not code** [M]:

- A pack is JSON: name, author, `r(n)`, `theta(n)`, notes, and the best result they found (N, container, eta).
- Needs a **safe expression evaluator in the browser** (a small parser, no `eval` / `new Function`). Today formulas run through `new Function(...)`, which means a downloaded formula could run arbitrary JavaScript. The launcher already has the same idea in Python (an allow-list of operators, numbers, variables and math functions); the host needs its JavaScript twin.
- Bonus: a parsed expression can be compiled once and reused. Today `evalCustomFormula` builds a fresh function on every evaluation, which is wasted time in big sweeps.

### 2.4 Verifiable challenges **-> Roadmap**

- **Recipes** [S/M]: one short text string that fully describes a run (formula, container, N, r0, tolerance, offsets, engine version). Paste it anywhere (Discussion, chat, paper appendix); another install reproduces it.
- **"Verify" button** [S]: recomputes a pasted recipe locally and confirms the claimed efficiency. Trust by recomputation, no server.
- **Monthly challenges** [S]: "most units in a hexagon of R = 200", "smallest container for N = 100". Rank by verified recipes. Needs recipes + Solve Mode (roadmap 2.1).

### 2.5 Contribution on-ramps that need no coding

Translations (a JSON string table, [M] to enable) / formula packs / reference datasets / example presets / documentation fixes / screenshots and short captures. Label starter issues `good first issue`.

### 2.6 Repository hygiene that signals "real project" [S each]

- `CITATION.cff` so researchers can cite the software; connect the repo to **Zenodo** to mint a DOI per release (permanent, citable credit to you as author).
- `CODE_OF_CONDUCT.md` (Contributor Covenant is the common choice), issue templates (bug report asks for diagnostics), pull request template, `CODEOWNERS`.
- **Plugin API versioning** [S/M]: `FDIP.apiVersion = "1.0"`, plugins declare `meta.api`, semantic versioning with a written deprecation policy. **This must exist before a hub does**; otherwise one core change silently breaks every community plugin.
- GitHub Pages showcase site generated from recipes [M].

---

## 3. Host (the simulator)

1. **Recipes / permalinks** [S/M]: copy/paste a run as text (see 2.4); also store them in "Recent runs".
2. **Interactive HTML export** [M]: one self-contained `.html` file with the final layout and the slow-motion replay, no server needed. Anyone can open it; perfect for teaching, forums and papers.
3. **Solve Mode** (fill container / fit units) **-> Roadmap 2.1**.
4. **Auto-Discover formulas** [M/L]: a built-in optimiser (random search, then evolutionary / CMA-style) that tunes a formula's constants (angle, exponent, offset) to maximise efficiency for a given container and N. Run it headless overnight from the launcher. Possible genuinely new findings; a natural fit for the Formula Lab.
5. **Gap to best-known** [M]: compare against a reference table (e.g. best-known circle-in-circle packings). Ship a *sourced* data file, not numbers from memory; contributors can extend it. It makes the efficiency chart honest and credible.
6. **Keep-out zones and holes** [M]: draw regions units may not enter (bolt holes, knots in wood, defects in a sheet). Essential for real nesting.
7. **Real-world units + presets** [M]: millimetres/inches, product presets (coins, washers, bottle caps, pipes, rods), kerf/clearance. Answers "how many 25 mm washers fit on a 300 x 200 mm offcut?" directly.
8. **Export: SVG, CSV, DXF** [M]: DXF is plain text and is what laser cutters and CNC software read; high value for makers. **-> Roadmap (SVG/CSV)**
9. **Robustness score** [M]: jitter unit sizes and positions by +/-x % many times and report how efficiency degrades. Tells an engineer whether a layout survives real tolerances.
10. **Speed** [M]: (a) compile each formula once and reuse it; (b) a uniform grid for overlap checks (today each candidate is compared with every placed unit, which slows down with thousands of Gen-1 units; clumping already uses a grid); (c) run sweeps in **Web Workers** (zero-dependency, via a Blob) so the UI never freezes and "Concurrent" really uses several cores.
11. **A/B compare + diff** [M]: two runs side by side with differences highlighted.
12. **Session autosave, undo/redo** [S/M].
13. **Controller & accessibility** [M]: gamepad navigation for Steam Deck (d-pad focus, triggers scrub the replay), colour-blind-safe palettes, large-text mode, a shipped Steam Input profile.
14. **Teaching mode** [M]: guided tour, annotated "why does efficiency jump around (the sawtooth)?", classroom experiments with printable handouts.
15. **Reproducibility stamps** [S]: engine version + all parameters embedded in every export, so any file can be re-verified.

---

## 4. Sandbox

1. **Permission scanner** [M]: static scan listing which host APIs a plugin touches and flagging risky ones (`fetch`, `XMLHttpRequest`, `eval`, `new Function`, `import()`, `document.cookie`, `window.open`, `localStorage`). Feeds the hub's permission summary.
2. **Contract tests** [M]: automatic checks every plugin must pass: *mounting twice adds nothing twice* (exactly the duplicate-button bug we hit), *hot reload is safe*, *no leftover observers/timers*, *runs with empty and huge data*. Plugin authors can also ship their own `tests`.
3. **Real fixtures** [S/M]: load a stored blueprint into the sandbox, plus a gallery of nasty cases (empty, N = 5000, jammed, non-circular container) instead of one synthetic layout.
4. **Plugin wizard** [M]: answer "what should it do?" (toolbar button / popup / after-sweep hook / new formula) and get a working skeleton. Lowers the barrier for people who don't write code.
5. **AI-assisted authoring kit** [S]: a single `docs/PLUGIN_AUTHORING.md` containing the API reference, the skeleton, the sandbox rules (e.g. never write the literal `window.FDIP` in a sandbox upgrade) and a copy-paste prompt, so anyone can use *any* AI assistant to write a plugin that passes validation first time. This project was itself built that way; documenting it is a community feature.
6. **Profiler** [S]: time and memory of `mount`, warning about heavy `MutationObserver`s on the whole page.
7. **Dependency / order headers** [S]: `@requires` / `@order` instead of relying on alphabetical load order (the cause of the sandbox override bug).
8. **API version check** [S]: flag plugins written for a different `apiVersion` (see 2.6).

---

## 5. Bundler

1. **Build manifest with hashes** [S]: `MANIFEST.json` listing every bundled plugin with its SHA-256, plus a changelog auto-generated from plugin versions. Makes releases verifiable and feeds the hub.
2. **Custom build wizard** [M]: tick the plugins you want and get a lean personal build. Presets: *Classroom* (replay + results), *Maker* (export + nesting), *Researcher* (headless + benchmarks).
3. **Dependency-aware ordering** [S]: sort plugins by `@requires` / `@order`.
4. **Single double-clickable file** [S]: build a `.pyz` with Python's built-in `zipapp`, still zero dependencies.
5. **Size and health report** [S]: per-plugin size, API usage, warnings (observers, timers).
6. **Release helper** [S]: one command that bundles, tests, writes the manifest and prepares the GitHub Release notes.

---

## 6. Launcher

1. **Community Hub tab** (see 2.1) **-> Roadmap**.
2. **Report a problem / copy diagnostics** (see 2.2) **-> Roadmap**.
3. **Plugin Bisect** [M]: when the UI breaks, the launcher disables half the plugins, relaunches and asks "better?", repeating until it names the culprit. Safe Mode tells you *that* a plugin is the problem; Bisect tells you *which*.
4. **Profiles** [M]: named plugin sets ("Classroom", "Dev", "Minimal") switched in one click.
5. **Headless CLI & queue** [M]: `python3 fdip_launcher.py --headless recipe.json --out results/` for overnight batches, servers and CI; a queue with a progress view in the launcher.
6. **Update checker** [S]: opt-in, notify only (never auto-install), shows the changelog.
7. **Diagnostics bundle** [S]: one zip with versions, logs and plugin list for support.
8. **Workspace health** [S/M]: detect case-duplicate files, tombstones, syntax errors, missing folders, port conflicts; offer one-click fixes.
9. **Steam Deck polish** [S]: gamepad-friendly launcher, documented "add to Steam" steps.
10. **Language picker** [S, after translations exist].

---

## 7. Wilder ideas (research / long term)

- **Spheres and higher dimensions** [L]: the same growth-formula idea on a sphere (spherical spirals) and in 3D; a natural "dimension up" plugin family.
- **Learn the formula** [L]: given a target density map or a hand-drawn arrangement, search for the formula that reproduces it.
- **Packings as music / generative art** [S/M]: map the placement order or efficiency to sound or colour; a fun hook for outreach and education.
- **Physical test loop** [L]: export a layout to DXF/SVG, laser-cut or print it, photograph it, import the photo and compare to the prediction.
- **Domain packs** [M each]: RF array guard bands, solar-field spacing, orchard layouts, scrap-sheet nesting; each is a formula pack plus presets plus a short guide.

---

## 8. Suggested picks (biggest payoff for least effort)

1. **Recipes + Verify** (2.4): reproducibility is the currency of a community.
2. **Report a problem + GitHub Discussions** (2.2): a forum for free, with better bug reports.
3. **Plugin API version + contract tests** (2.6, 4.2): prerequisites for any hub.
4. **Formula packs with a safe parser** (2.3): the safest way for non-coders to contribute, and a speed-up.
5. **Community Hub tab** (2.1): built on 3 and 4.
6. **Speed work** (3.10): compile once, grid overlap checks, workers.
7. **DXF/SVG export + interactive HTML export** (3.2, 3.8).
8. **Repo hygiene pack** (2.6): `CITATION.cff` + Zenodo DOI, code of conduct, issue templates.

---

## 9. Shape studio (design note for U.15)

Brainstormed 2026-12-16: the maintainer's request, expanded by Claude (Anthropic).

One window for making a container, so shape work has one home. A drawing is a stack of **layers, each with a role**:
boundary, no-go, backdrop image, sketch. The role is what the engine reads, so later roles can be added without a new tool.

- **First version:** sketch with brush size, erase, import PNG, basic shapes with their own dimensions, select and lasso, layers, undo.
- **Soon after:** pick by colour from an imported image (auto-trace), snap and grid, mirror and radial symmetry, smoothing.
- **For makers:** set real scale by clicking two points and typing the distance; import SVG and DXF; a saved shape library.
- **Later roles:** density map (unit size varies by area), keyframes (one outline now, the next shape later), height or slope with its own gravity, extrusion to 3D.
- **Problems to design for:** outlines that cross themselves, gaps in a traced edge, very small slivers, large images, touch and mouse.

## 10. Run history (design note for U.14)

**Built in 0.7.10.0.** A whole sweep can also be paused while the page stays open.

Each entry is the recipe (settings, formula, shape, plugin versions) plus its outcome, in the same format as run files (U.5).
Sweeps repeat exactly on the same build, so "resume" can rerun the recipe instead of saving half a layout.
Keep entries through a reload, make "Clear" undoable, and star the ones to keep. If a plugin version has changed, say so before rerunning.

---

## 11. Design Studio: decisions and the approved idea pool (2026-12-17)

**Decided by the maintainer**

- PlayCED is a general, math-focused **design engine**: it calculates with variables and is built for people to add their own use cases. Packing is one use.
- **Creators come before classrooms.** Classroom features get fitted to what a given class needs.
- The **Design Studio is its own app**. The main app keeps a small canvas for quick tracing, with a way into the Studio.
- A design made in the Studio can be sent to the placer when that makes sense.
- The math and plugin **block builder** is available in the Studio too.
- Real dimensions in px, mm or inches, so it works somewhat like CAD without the price.

**Approved pool** ✦ (brainstormed by Claude, Anthropic; all approved; scheduled as each becomes concrete)

- **Canvas:** layer roles, exact entry, snapping, boolean shapes, offset, fillet and chamfer, pattern tools, text, measuring.
- **Objects:** custom and mixed units (mixed ones since 0.8.2.0, in Packing box), parametric and formula shapes, constraints, components, variants.
- **Solid and time:** extrude, revolve, stack, slice, unfold, keyframes and animation.
- **Packages:** Studio Core, Measure and Units, Maker Output, Layout Checker, Parts and Stock, Pattern and Tiling, Shape Math, Classroom, Solid, Motion, Forces, Library and Sharing, Tactile and Access.
- **Math that helps makers:** "why is there a gap", comparison with sourced best-known values, symmetry detection, size sensitivity, curve fitting, "one more unit", predict then run.
- **Workflow:** photograph, set scale, trace, run, check, export, keep the leftover as stock.
- **Later and wilder:** reverse design, projector overlay, pen plotter, sound, nature presets, print-and-play puzzles.
- **Guard against:** scope creep, broken outlines, wrong units, unsafe materials, false safety claims, small screens, old files, plugin trust.

**A future example that shows the platform:** a garden planner with variables for expected plant growth, good and bad neighbours, and watering. Not a priority.

---

## 12. Packing as a design partner, and packings that move through time

✦ Brainstormed 2026-12-17 by Claude (Anthropic), from two directions by the maintainer. Items marked **(maintainer)** are the
maintainer's seeds; everything else is ✦. Nothing here is scheduled or promised, and the roadmap is untouched.
Questions asked: rare features (12.4), editing (12.5), community and classroom (12.6), traps (12.7).

### 12.1 One rule for everything live: ceiling, preview, receipt

Live numbers beside a canvas are tempting and easy to get wrong. Show three kinds, clearly labelled:

- **Ceiling:** a provable limit, cheap to compute. For equal circles in the plane no layout beats about 90.7% coverage (π/√12), so area gives a count nobody can exceed. "Headroom" is the gap between ceiling and preview.
- **Preview:** a quick run with a fixed seed and a fixed step budget, labelled "estimate".
- **Receipt:** a full run with a verified Blueprint, labelled with its age ("3 edits ago").

Because runs are deterministic, previews can be cached by the hash of the sketch, so dragging a handle back to an earlier
spot is instant. Budgets are counted in **steps, never seconds**: a wall-clock limit would make results differ by machine.

### 12.2 Direction A: packing as a design partner

**Live yield strip (maintainer).** Beyond count, yield, waste and Fit:

- ceiling line and headroom (12.1);
- for makers: total cut length and pierce count, because a layout with the same count can cost less to cut;
- narrowest web (material left between neighbours) against a minimum the user sets;
- one-number mode for small screens: a single coloured figure that expands on tap.

**Ghost overlay (maintainer).** Several faint layers, each switchable:

- the formula's placements;
- *next unit*: where the rule puts one more, so a student sees the rule step by step;
- *void map*: shade each empty spot by the largest unit that would fit there, which answers "why is there a gap";
- anchored ghosts: drag one to pin it (see 12.5).

**Pinch points and nudge to fit (maintainer).** Packing counts jump in steps, so a single "suggestion" hides the truth.

- **Count landscape:** under any handle (a corner, a hole, a size), a small step graph of count against how far it moves. Flat stretches are room to spare; cliffs are danger.
- **Robustness margin:** how far a size can drift before the count drops. Good for materials that vary by half a millimetre.
- **Nudge:** the smallest move that gains a unit, shown as a ghost handle to accept or reject, undoable like any edit.
- Expect jumps. Formula layouts are not smooth, so the graph is shown instead of promised monotone.

**Offcut to stock (maintainer).** The empty space after a run becomes new containers.

- Split into separate islands, drop slivers below a size the user sets, and say how many were dropped.
- **Material genealogy:** each offcut records the hash of the run that made it, so a scrap's history (sheet, offcut, offcut of the offcut) can be verified.
- Optional: remaining stock list with sizes, for a workshop's real shelf.

**Pattern and perforation fill (maintainer).** Formulas inside any drawn shape for grilles, vents, inlays and pin arrays.

- **Web width heat map** instead of only spacing, since the material between holes decides if a part holds together and cuts cleanly.
- **Graded edge:** holes shrink near the border so a minimum web remains.
- **Density field:** hole size follows a formula of position, for gradient grilles.
- **Open-area ratio** shown. Airflow or heat are not simulated: report spacing and open area, and at most textbook one-line formulas, labelled as such.

**Race my design (maintainer).**

- **Photo finish:** efficiency against step for each formula, and the step where the lead changes.
- **Shared seed:** someone else races the same shape and gets the same race.
- **Verified leaderboard:** entries are Blueprints, checked by replay, so a score cannot be faked.
- Synced slow-motion across viewports, with onion-skin trails.

**Other ideas for the studio.**

- **Variable sweep:** pick any variable (U.20), run ten values, and plot count against it. The sweep engine already does this for offsets.
- **Trade-off view:** yield against cut length against narrowest web, showing which layouts beat all others on all three.
- **Layout linter:** warnings such as "unit within 0.3 mm of the edge" or "this keep-out leaves an unreachable pocket".

### 12.3 Direction B: packings with memory

Three different things share the name, and it helps to keep them apart:

| Kind | State depends on | Example |
|---|---|---|
| Chain | the previous unit | wire, hose, rope |
| Space-time | the previous moment | drones, robots |
| Settled loose packing | everything nearby, over iterations | grains, flow around obstacles |

**Chains and paths.** A chain is units placed in order, with a *transition rule* between neighbours: step length, turn angle,
bend radius, and clearance from non-neighbours. In N dimensions the same idea reads: the next point must lie in the
*reachable set* of the last (a ball, a cone, a shell).

- **Why blocked:** when a path gets stuck, show the candidates it tried and what stopped each one (curvature ×7, clearance ×5).
- **What would it take:** for each limit, find by bisection the value at which the path would complete ("bend radius 7.1 mm or more works"). Deterministic, and it makes failure teachable.
- Search with a fixed candidate order and a step cap. Stuck is an answer, not a hang.
- The simplest teaching case is cutting a wire into pieces (1D cutting stock).

**Space-time and configuration space.**

- **Closest-approach map:** for two bodies moving in straight lines there is a closed form for when they are nearest (t = −Δp·Δv / |Δv|²). Show a table or heat map of the minimum separation for every pair, so crossing in a projection is not mistaken for a collision.
- **Twin view:** a two-joint arm on the left, its configuration space on the right. The space is a torus (each angle wraps), obstacles become blobs, and dragging either side moves the other. A classic, and very clear.
- **Wrap-around spaces** (torus, cylinder) as geometry plugins.
- **Minimum-move transitions:** when the container changes between keyframes, match old and new units so total distance moved is smallest. A **stickiness** dial trades best packing per frame against calm motion, and prevents popping. Matching is costly for thousands of units, so large cases need a cheaper approximate match.

**Overlays.**

- **Curvature comb:** the CAD-style spikes along a curve whose length follows curvature, with a limit line.
- **Strain margin:** for a round wire of diameter d bent to radius R, the outer-fibre strain is about (d/2)/R. Compare with a yield strain the user types in. Say plainly: elastic, small bend, no springback, a textbook estimate and not an approval.
- **Clearance halos:** a translucent ring of the required clearance around each unit; overlapping rings are violations.
- **Search-grid overlay:** show the cells the engine checks, a lovely lesson in how neighbours are found quickly.
- Never use colour alone: add pattern, line weight or a number on hover, and keep a palette that works in glare on a handheld.

**Flow settle (not "fluid"; we are not simulating fluids).**

- **Vector-field settle:** the user writes a flow as formulas or blocks (inward, spiral inward along the formula's own arms, along the edge, away from a hole). Units follow it until they touch. This removes straight spokes, and is editable maths.
- **Tilt and friction:** gravity as a direction and a friction number. A unit slides only if the slope is steep enough, like a block on a ramp. Real heaps are messier, so say so.
- **Slide round obstacles:** follow the distance field's gradient along the obstacle edge. Distance grids grow too large above about three dimensions, so use exact distances to balls, boxes and holes there.
- **Even-out relax:** move each unit toward the middle of its own neighbourhood. Good for spacing, different from compressing. Practical in 2D and 3D.
- **Determinism recipe:** fixed iteration count, fixed unit order, integer-hash jitter (never random), and the settle **recorded as patches** in the event log, which already works this way. Replay copies the record, so it is exact, and an optional "deep verify" reruns the physics and accepts a small tolerance.
- A **variation seed** dial: same by default, different but repeatable on request.

### 12.4 Rare features: a short list

Uncommon, as far as I know, in nesting, CAD and maths tools (not a claim that none exist):

1. Ceiling, preview and receipt side by side, each labelled (12.1).
2. Count landscape and robustness margin under any handle.
3. Material genealogy: offcuts that carry a verifiable history.
4. "What would it take": the exact value of each limit at which a path starts to work.
5. Why-blocked breakdown for stuck paths.
6. Closest-approach map, so projections never fake a collision.
7. Workspace and configuration-space twin view.
8. Editable vector-field settling.
9. Minimum-move transitions with a stickiness dial.
10. Hand edits recorded as events, so verification survives manual tweaks (12.5).
11. Wrap-around spaces as plugins.
12. A verified leaderboard where entries are checked by replay.

### 12.5 Editing without fighting the maths

- **Firmness switch per rule:** hard (never broken), soft (a cost, using the existing term weights), or advisory (a warning). Over-constrained paths become soft ones instead of dead ends.
- **Pin and push:** drag a unit or waypoint; neighbours give way within a radius, like a rubber band.
- **Hand edits are events.** A drag is saved as an explicit move in the record, so replay and verification still work. Edited units are tinted, and a "diff" shows the formula result against your changes. "Reset unit" and "keep as a rule" (anything within 5 mm of here stays pinned) are one tap.
- **Stale overrides:** if the formula changes, unit numbers shift and an old pin may land on the wrong unit. Anchor by position and surroundings, and mark mismatches as stale for the user to confirm.
- **Branches:** scrub back to any step and fork with a different setting. Because runs are recipes, a fork costs almost nothing, and the branches are the run history of U.14.
- **Bend with handles:** a path as control points, with the curvature comb live under the cursor.
- **Equation drawer:** the maths behind the current selection, beside the picture, updating as it is dragged.
- Hit areas large enough for thumbs and a trackpad, and every handle reachable from the keyboard.

### 12.6 Community and classroom

- **Failure playground:** curated designs that break, with a task: find the three pinch points, name the limit that stops the wire, fix it with one change. Answers are checked by replay.
- **Packing golf:** a par for each puzzle; strokes are the number of hand edits. Quick to learn and fun to share. *First step in 0.8.6.0: "Make room" counts your moves and has two pars, the engine and the best known.*
- **Offline marking:** a student hands in a Blueprint file, and the teacher's copy verifies it by replay, with no accounts and no network. An edited file fails verification.
- **Predict, then reveal:** "which bend will glow first?" before the overlay shows.
- **Content-addressed presets:** a preset's identity is the hash of its contents, so a name cannot quietly point at different data. Each shows "remixed from", plus a licence field.
- **Share by QR:** a small preset (up to about 3 KB) as a QR code a phone can scan, so a classroom with no network can still swap designs. A small encoder can be written without any library.
- **Record table:** best-known layouts for named cases, accepted only with a verifying Blueprint and a cited source.
- **Paper-ready:** a figure with its hash in the caption and one command that verifies it offline.
- **Makers:** a wire, hose and cable planner, the same chain maths with real units and bend limits.

### 12.7 Traps and how to stay honest

| Trap | Why it bites | Plan |
|---|---|---|
| Over-constrained path never finishes | Every candidate is blocked | Fixed search order, step cap, why-blocked, what-would-it-take, soft rules |
| Wall-clock limits | Different machines give different records | Count steps; a stopped run keeps only whole attempts, never half of one |
| Settle breaks determinism | Order, floating point, randomness | Recipe in 12.3; the record is the truth, re-simulation is a tolerance check |
| Maths functions differ by browser | sin, cos, exp and pow may differ in the last digit between engines; + − × ÷ and sqrt do not | **Untested:** does a Blueprint made in one browser verify in another? Try this before relying on hashes across machines. Hash rounded coordinates if needed |
| Neighbour search in N dimensions | Grids stop helping beyond about 4 or 5 dimensions | Respect the pair-check limit, show a budget, fall back to sampling with a fixed seed |
| N-D picture turns to soup | Too many axes at once | One unusual view at a time; always show "you are looking at x–y at z = 3, t = 12"; a reset-view button; small multiples instead of a rotating blob |
| Projection is not collision | Crossing tubes in 2D may never meet at the same time | Time slider plus closest-approach numbers |
| Overlays read as approval | Strain colours look official | A permanent "model, not approval" label with the assumptions listed; no built-in material values unless sourced and dated |
| Estimates mislead | A preview can differ from the real run | Always labelled, always show the receipt's age |
| Stale overrides | Formula edits move unit numbers | See 12.5 |
| Matching units between frames is slow | Exact matching grows steeply with count | Approximate matching above a size, and say so |
| Scope creep into a physics engine | Fluids, robots and heat each swallow a team | Teaching-grade, honest models only; call it "settling", never simulation |
| Large keyframe records | N-D paths over time get big | Store changes between frames, with a size cap and a warning |

### 12.8 Smallest experiments before any commitment

Each can be tried cheaply and thrown away.

1. **Ceiling line only:** area bound beside today's count, no engine changes.
2. **Count landscape for one handle** on a polygon, to see how jagged real curves are.
3. **Cross-browser test:** make a Blueprint in Chromium and verify it in Firefox (needs a Firefox test run).
4. **Closest-approach table** for a handful of straight-line movers.
5. **Vector-field settle** with three presets on the current clumping, to see if spokes disappear.
6. **Curvature comb and strain margin** on a hand-drawn wire, for the feel of it.
7. **Hand edit as a recorded event** in a tiny run, to confirm verification survives.

Likely homes if any are chosen later: the layout checker (W.4), variables (U.20), the Studio (U.15, U.19), run history
(U.14), no-go zones (3.8), the force items (3.2 to 3.4) and the block builder (K7).

---

## 13. Working with several AI helpers at once

✦ Brainstormed 2026-12-17 by Claude (Anthropic), from the maintainer's wish to stop waiting on one assistant before
starting another. A workflow note, not a feature; nothing here is scheduled.

**Idea:** split the work so each helper has its own stream, and let the tests decide, not the helper.

| Helper | Good at | Safe zone |
|---|---|---|
| Claude | design, the engine, hard bugs, audits | anything, including `core/` |
| A very-large-context model (such as Gemini) | long documents, reviewing many files at once, screenshots and docs | `docs/`, `README.md`, review notes |
| Local model (later; slow, free, patient) | small isolated jobs run overnight | `plugins/`, `tools/`, added tests, presets, tables, docstrings |
| Maintainer | referee and merger: runs the tests and applies patches | everything |

**Mechanics**

- **Task cards:** one small file per job with goal, files it may touch, tests that must pass, and done-when. `docs/SESSIONS.md` rows are already close to this.
- **One branch per helper,** merged one at a time with the full test run after each.
- **Ownership map:** two helpers never hold the same file at once, which avoids most conflicts.
- **Context packs for the local model:** under about 6,000 tokens: the task card, one function or file slice, the exact test or failing output, signatures of neighbours (not whole files), a short style sheet and the output format. A generated "repo map" (file, then one line per function) replaces reading whole files. On a slow processor the time to *read* the prompt matters as much as the time to answer.
- **Micro-steps:** one function per step. Tests come first, written by a stronger helper; the local model implements; a small loop runs generate, test, feed back failures, up to a set number of tries.
- **Deep reasoning:** keep thinking on, take several candidates, keep the one that passes the tests, then ask the same model to review its own diff against a checklist.
- **Overnight queue:** a standard-library script reads the cards, builds each pack, calls the local server over its OpenAI-style web address, runs the tests, and files results under done or failed with logs.
- **Audit:** every so often Claude gets only the changes since the last audited tag, the cards and the test output, and returns findings as new cards. Tag each audit.
- **Credit:** each commit names the helper in its `Assisted-by:` trailer.

**Traps:** weak tests that pass for the wrong reason (so a stronger helper writes or reviews them); style drift (a short style sheet in every pack); merge conflicts; the local model quietly changing the engine (keep `core/` out of its zone until audited); cards that grow too big for its context (split them).

**Status 2026-12-17:** Claude and Gemini first; the local model comes later. The card template, repo map, card checker and audit pack exist (`tasks/`, `tools/`). Still to build for the local model: the pack builder and overnight runner.

**Smallest experiment:** one card template, a script that builds a pack for a single small task, and one overnight run on something harmless, such as adding docstrings to a plugin.

---

## 14. Local physics bridge: fields and solvers behind a placement

✦ Brainstormed 2026-12-17 by Claude (Anthropic) from the maintainer's six domains. Everything stays offline: solvers run
on 127.0.0.1 through `fdip-bridge@1` (KERNEL_CONTRACTS 9.4), and with no solver connected PlayCED falls back to its
built-in geometric kernel or to built-in analytic models. Approved 2026-12-17 and scheduled as K10.5, with a small
provenance requirement in K6.2 to K6.4.

### 14.1 The provenance card (the main guardrail)

Every adapter declares, in `hello`: its domain; the governing equations in plain text; its assumptions; validity ranges
with units; the numerical method and grid; cited references (nothing from memory, as in 3.13); whether it is
`deterministic`; and a few **canary cases** with known answers. The host then:

- shows the card, with the label *analysis model, not engineering certification* taken from the host, never from the plugin;
- recomputes the canary cases and cheap invariants in f64, and revalidates placements as before;
- marks material values the user typed as "user-supplied";
- never claims it recomputed the whole solution, because it did not.

### 14.2 The six domains

| Domain | Governing maths (plain text) | Built-in first version (no bridge) | Bridge tier | Honest limit |
|---|---|---|---|---|
| Acoustic and RF arrays | Helmholtz: laplacian(p) + k^2 p = 0. Free-space sum: p(x) = sum of a_i exp(i k r_i) / (4 pi r_i) in 3D | Beam pattern, sidelobe level and grating lobes by superposition (lobes appear once spacing grows past about half a wavelength for a broadside array) | Full-wave and boundary-element solvers | Superposition ignores scattering, baffles and coupling between elements |
| Thermal hotspots | div(k grad T) + q = rho c_p dT/dt | Superposition of point-source responses (linear case); a small fixed finite-difference grid | Transient, 3D and convection solvers | Superposition holds only for linear problems; radiation and convection are not |
| Shake and settle | Contact springs or impulses, Coulomb friction (mu), restitution (e) | Nothing honest and cheap | Bridge only | Chaotic: results depend on step size and order; not a prediction of a real hopper |
| Solar and optical | Sun elevation and azimuth from date, time and latitude; shadow length = height / tan(elevation); view factors | Sun path, direct-beam shade-hours map, row spacing | Ray tracing, radiosity | Direct beam only: no weather, diffuse light or terrain |
| Magnetic and electrostatic | Biot-Savart; a magnet's far field as a dipole; Coulomb potential = sum of q / (4 pi eps r) | Dipole and point-charge sums, uniformity inside a target region, stray field at a distance | Finite-element solvers | Dipoles fail near the magnet; iron saturates (nonlinear). Strong magnets pinch and affect medical implants, so say so |
| Lightening holes | Linear-elastic plane stress; von Mises stress = sqrt(sx^2 - sx sy + sy^2 + 3 txy^2) | Web width and a stress-concentration estimate only | Finite-element solver | The most safety-sensitive: a mesh-convergence flag; sharp corners give stress that grows with refinement; no fatigue; loads and supports always visible; never "safe" |

Canary cases, one per domain: two equal in-phase sources give lobes where path differences are whole wavelengths; a
slab with fixed face temperatures gives a straight-line profile; a single disc dropped under gravity falls s = g t^2 / 2;
the sun is at the zenith at noon on the equator at an equinox; a dipole's on-axis field matches its formula; a circular
hole in a large plate under tension shows a peak stress of three times the applied stress (the classic Kirsch result).

### 14.3 Rare, high-payoff features

- **Surrogate, then truth.** A linear model gives pair couplings between sites, so the objective becomes quadratic and can go to the existing QUBO adapter (Q role). The host recomputes energies in f64 as it does today, then the real field solve gives the honest number, shown beside the surrogate score. People see what the shortcut misses. (A sum over pairs is not a peak temperature, and the display says so.)
- **Formula as the source layout.** `r(n)` and `θ(n)` place the sources; the field answers; formulas are ranked by sidelobe level, peak temperature or shade-hours, and the "Race my design" photo finish (12.2) works with a physics metric.
- **Scrub a physics knob.** Frequency, hour of day, tilt or time: precompute a batch (24 hours, say), so scrubbing is a lookup. Deterministic, cheap, and each frame has a receipt.
- **Fields as overlays.** `Primitive.tag` is a category, not a continuous colour, so bin a field into at most 16 levels (`field:00` to `field:15`, which fits the tag grammar), drawn as contour polygons with a hatch pattern as well as colour. Always a legend and a value probe on hover or tap. Never per cell: the Scene cap is 20,000 primitives.
- **Influence map.** Click a unit to see what it adds to the target or the peak; exact for linear models.
- **Jam gauge.** For granular settling, show the average number of contacts per unit against the "just held" threshold (4 for frictionless discs in 2D), with force-chain lines: jammed or loose, at a glance.
- **Shade-hours map.** A ground map of direct-sun hours across a day, which also serves the garden planner (K5.6) and panel row spacing.
- **Null hunter.** Find where waves cancel; a favourite for a classroom.

### 14.4 Editing and community

- Physics knobs sit beside the layout as sliders. The ghost uses the built-in analytic tier while dragging; the bridge solve runs on release.
- **Physics preset** = geometry, parameters, provenance card and canary cases, identified by hash (12.6), with "remixed from" and a licence field.
- **Failure playgrounds:** two speakers cancelling at the listener; chips cooking each other along one edge; a hopper that arches when its opening is only a few particle diameters wide; mirrors shading each other at low sun; a magnet array with a large stray field; a bracket with a hole too near the edge. Checked by replay and canary.
- **Predict, then reveal:** "where will it be hottest?"
- **Reproducible bundle** (K10.3) records the solver's code hash, its provenance card and the canary results.
- Community solvers pass the conformance suite (K6.4), including the provenance shape, and earn `conformant`, never "Verified".

### 14.5 Traps and guardrails

| Trap | Plan |
|---|---|
| A slow solve stalls dragging | Three tiers: instant analytic preview, a coarse fixed-budget solve, a full solve on release. Cancel on the next drag, mark stale results "stale", never solve on the screen thread, and count iterations, not seconds |
| Non-deterministic solvers (threads, GPU, adaptive meshes) | Prefer fixed meshes, fixed iteration counts and fixed reduction order. `deterministic: false` blocks recompute-verify (already in 9.4); the recorded output and hash still allow replay |
| No bridge available | Fall back to the built-in analytic tier, and always show which model produced a number: "built-in" or the endpoint's name |
| Field overlays become clutter | One field at a time, at most 16 levels, contours not cells, off by default in the ghost, legend and probe always present |
| Overclaiming | Permanent label, visible assumptions, hard warnings outside the validity range, no bundled material values without a citation, no "safe" wording anywhere |
| Unit mistakes | Require units in the card; K10.4 dimension checking later |
| Big fields in records | Store parameters and the solver hash, not the field; recompute on demand |
| Endpoints are native code | Only through the user's `bridge.json` with per-endpoint consent; nothing starts on its own (as in 9.4) |
| Six packs is a lot | Stage them: built-in analytic tier first (pure maths, zero dependencies), reference endpoints in standard-library Python next, native speed later |

### 14.6 Suggested staging

1. The provenance shape in `hello`, with one conformance vector (small, part of K6.2 to K6.4).
2. Built-in analytic tier with canaries: solar geometry, dipole and charge sums, acoustic superposition, thermal superposition.
3. Bridge tier: thermal grid, granular settling, finite-element, with slow but honest reference endpoints.
4. The surrogate-then-truth workflow with the QUBO adapter.

---

## 15. Card Table: a visual task-card app for the dev team

✦ Brainstormed 2026-12-17 by Claude (Anthropic), from the maintainer's concept; the maintainer's seeds are marked
**(maintainer)**. Nothing here is scheduled. Working name **Card Table** (the table where decks sit), because "Deck" collides
with Steam Deck in every sentence.

### 15.1 The maintainer's concept

1. Several stacks of cards, one per goal. Order in a stack is priority, top first.
2. Click a card's name and it flips out to the side with details: what to do, the files it will be given, the kind of model that suits it.
3. Start: the app builds a bundle (files and prompt), names the model, and ideally opens a new session and fills it in.
4. If it cannot fill the session itself, a window shows the bundle folder beside the prompt, like a drag-to-install window.
5. The model's reply file is dropped into a check console that approves it or names exactly what failed, including a code review.
6. Approved work is pushed after a confirm (later, to the maintainer for approval), and the card moves to the played pile.
7. Progress for the project, each stack and each person; a reward token to paste on the forum; a forum changelog; names so bad code can be traced.
8. A ticker counts items added since the last review and recommends an audit on the progress page (the left bar).

### 15.2 Suggested design rules

- **Files are truth; the app is a face.** Cards stay Markdown in `tasks/` (already checked by `tools/check_tasks.py`), everything works from the command line without the app, and statistics are derived from git and those files, never from a hidden database.
- **Stack order is priority; dependencies are written down.** A `Needs:` line per card, with cycle checks. A card whose need is unfinished slides under its stack with a lock and says what it waits for. Order alone is fragile: re-sorting a stack would silently change its meaning.
- **Roles, not model names.** Cards say "long-context", "strong-reasoning" or "small-local"; one plain file maps roles to today's model names, since names, limits and prices go stale quickly.
- **Small cards.** A roadmap row is sliced into cards, each with a file list and a context-size estimate. A card too big for its role is flagged "slice me".
- **Branches only.** The app pushes to a personal branch. The real gate is the server's branch protection (no direct pushes to main, signed commits required), not the app.
- **The checker cannot be edited by what it checks.** Protected paths (the checks, rule-guarding tests, workflows, licence) always need the maintainer.
- **Offline first.** Work queues locally and pushes later; a `git bundle` can carry it between machines on a USB stick.
- **Keyboard and gamepad first.** Drag is never the only way to do anything.

### 15.3 Handing a card to a model: four honest levels

| Level | What happens | Reality check |
|---|---|---|
| 1 Bundle | A folder with the files and prompt, a copy-prompt button, "open folder" beside the browser | Always works. A web page cannot reliably drag a file out to another window, so the app opens the folder in the file manager and shows a "drag from here" arrow |
| 2 Prefill | Open the chosen chat site with the prompt text in the address, where the site allows it | Unofficial, changes without notice, text only and never files. Check each site; never automate logins or clicks |
| 3 Own API key | The app calls the model with files attached | Needs the developer's own key (kept out of the repo, read from the environment) and a network, so it is optional and breaks offline-first |
| 4 Agent in a worktree | A command-line agent runs the card in a throw-away copy | The most automatic and the riskiest; needs the check console below |

Start at level 1. It already removes most of the friction.

### 15.4 The check console

A streaming panel, not a full terminal (safer and simpler), where the reply file is dropped. Each step is green or red and
names the exact place:

1. **Shape:** only files the card lists, no binaries, sensible sizes, no edits to protected paths.
2. **Philosophy lint:** no new dependency (imports outside the standard library), no network calls, no clock or randomness in deterministic code, SPDX header present, no running of text as code, nothing written outside the project.
3. **Fail before, pass after:** new tests run on the old code and must fail, then pass on the new. This automates "reproduce first".
4. **Targeted tests,** then the full suite (about three minutes today, so show progress).
5. **Done means docs:** the files named in the card's `Docs:` line must have changed, and the repo map must be current.
6. **Review:** the sandbox's code review plus a diff ordered by risk, always showing the full diff.
7. **On a fail:** build a repair bundle automatically (failing output, the previous patch and the card) to send to the same or a stronger model.
8. **On a pass:** sign, commit with `Card:`, `Dev:` and `Assisted-by:` trailers, and push to the branch after a confirm.

Run it in a throw-away copy with no network, a timeout and a cleaned environment, because model-written code is untrusted
code. Never run install or setup scripts from a reply.

### 15.5 Receipts, points and credits

- **Receipt:** for each finished card a small canonical-JSON file with the card id, bundle hash, reply hash, check results, developer name, model label (self-reported) and the previous receipt's hash, so receipts form a chain. Python's standard library has no public-key signatures, so identity comes from git's signed commits (SSH signing works), not from the receipt.
- **The token is a convenience; the repo is the proof.** A short code from the receipt hash plus card id and name. Anyone can run a verify script on a clone to see whether it matches a merged commit. Points are granted at merge, not at submission, and each card can be claimed once.
- **Reward good habits:** credit reviews, tests, docs and bug reports; diminishing returns for tiny cards; no points for line counts.
- **Traceability:** git blame, the trailers and signed commits answer "who wrote this?". Names are pseudonyms the person chooses. Prompts stay local and only hashes are pushed, because prompts can hold private details.
- A script can produce the credits and acknowledgments page and the forum changelog from receipts, with consent.
- Points are not money. If prizes ever appear there are legal and tax questions, and contribution terms (L.2) must be settled before a team pushes.

### 15.6 The progress page and the audit ticker

The left bar, all derived: project progress weighted by card size; each stack; each person; cards left per stack; open
bugs over time (from `KNOWN_ISSUES.md`); test count; missing pictures (from `docs/SCREENSHOTS.md`); unreleased entries
(the existing reminder); cycle time; how often each model role passes the checks first time.

**Audit meter:** each merged card adds risk points by what it touched (docs 1, tools 2, plugins 3, core 5, protected
paths 8, scaled by size). The meter fills toward a threshold, then says "audit recommended", builds the audit pack, and
resets at the next `audited-DATE` tag. A plain count of cards would treat a typo fix and an engine change alike.

### 15.7 New ideas

- **Needs-the-device batches** (a "where am I" filter): cards tagged steam-deck, windows, mac or firefox. At the device, show only the cards that need it, so every trip counts. Results return as receipts with screenshots.
- **Session packer:** fit cards into a model's context window and its refresh window, respecting order. A knapsack with ordering rules is small enough to solve exactly, and a showcase for PlayCED's own QUBO tools.
- **Escalation ladder:** try the cheapest suitable model first, send the repair bundle to the next on a fail, and let the card remember which rung worked.
- **Cross-model review:** for core changes the reviewer must be a different helper than the author.
- **Claim by push:** starting a card pushes a claim file; if two people start the same card the first push wins and the other is told. Git is the lock server.
- **Before and after screenshots** attached automatically to UI cards for the maintainer.
- **Card tests stay:** each finished card keeps its acceptance test in the suite, so "done" cannot quietly rot.
- **Starter deck for new developers:** fix a typo, add a test, add a preset, write a known-issue report. Each teaches one project rule and is auto-checked.

### 15.8 Cool and educational

- **Play it like cards:** a hand limit is the work-in-progress limit, rarity is difficulty, a combo is two cards that unlock a third, the release gate is the boss card. Keep it light and never reward volume over quality.
- **A teaching tool in itself:** test-first, code review, small changes and reading a diff, as a course deck for a class.
- **Time scrubber:** see which cards were done by any date, and a "release replay" that animates the repo map growing.
- **Learn first:** a side of each card listing three files to read and a short glossary before starting.
- **Dogfooding:** draw the progress charts with PlayCED's own chart code.

### 15.9 Rare ideas

- **Hash-chained project history:** a tamper-evident chain of receipts, checkable offline. (Not a blockchain: no network, no consensus.)
- **Philosophy linter** with a plugin point: the project's rules (zero dependency, offline, deterministic) enforced by code, and others can add rules.
- **Empirical model routing:** after enough cards, show from your own data which role first-passes which kind of card, instead of trusting reputation.
- **Break-it cards:** each feature card spawns an adversarial card; a failing test that exposes a real bug earns points.
- **Reproducible cards:** re-run any past card's checks on today's code to see if it still passes.
- **One source for "what's new":** cards finished since the last tag feed the changelog, the "What's new" window (U.9) and the credits page, so no one retypes the same sentence.
- **Offline exchange** of work as a `git bundle`.

### 15.10 Bugs, issues and traps

| Trap | Plan |
|---|---|
| Stack order read as dependency | Explicit `Needs:`, cycle checks, blocked cards shown as locked |
| Stale cards (files renamed) | Verify the file list at start; the bundle builder fails loudly |
| Prompt too big for the model | Show estimated tokens, give repo-map slices, warn "slice me" |
| Tests pass but the code is still wrong | Audit meter, cross-model review, fail-before check; "passed" is never called "correct" |
| The checker is weakened by the patch it checks | Protected paths, and the checker runs from the maintainer's copy |
| Model-written code is untrusted | Throw-away copy, no network, timeout, no setup scripts, flag new imports and subprocess calls |
| Prompt injection through files or replies | Show the plain diff, flag odd strings, never auto-merge |
| Self-reported model names | Statistics only, never used to decide rewards |
| Gaming points | Points at merge, review credit, caps, one claim per card |
| Keys and credentials | Never stored by the app; use the user's own git setup and environment |
| Two people on the same files | File ownership check plus claim by push |
| Privacy | Prompts stay local, pseudonymous names, consent for credits |
| Chat sites change | Level 1 always works; levels 2 to 4 are optional extras |
| Long test runs on a handheld | Targeted tests first, a progress bar, the full suite last |
| The app becomes the project | A dev tool in the Tools section, outside release bundles, same zero-dependency rule, and everything still works from the command line |
| Copyright of AI-written code | Contribution terms (L.2) and the `Assisted-by` trailer; ask a lawyer before relying on any view |

### 15.11 Smallest experiments, and a staging

1. A script that builds the bundle for one card (files, prompt, size estimate) and opens its folder.
2. A fail-before, pass-after checker for one patch.
3. The audit meter as one number printed from git.
4. A read-only page that shows the stacks from `tasks/`.
5. Receipts and the verify script. Only after these: buttons, pushing and points.

**Questions for you:** who sits on the first dev team, and what is the minimum obligation? Should points ever be more than credit? Is level 1 (bundle and drag window) enough for a first version?

### 15.12 Decisions and answers (2026-12-17, maintainer)

- **Team:** the maintainer, and perhaps one more person, for a long time. **Points:** game or "internet" points only, like forum karma. **First style:** level 1 (bundle and drag), which is enough. No forum is needed: scores come from the repo's own commit trailers, and a forum stays optional for later.
- **Priority (✦ advice):** a thin slice is worth doing now because it attacks the real bottleneck, handoffs and preparing files and prompts for helpers. Stage 1, the command line (`tools/card_table.py`), is built. Stage 2 would be a read-only stacks page with the audit meter. Then stop and use it for a couple of weeks before building more; time-box the tool so it does not become the project. Checks, receipts, points, the starter deck and class lessons come after that.
- **Fairness of points when the maintainer does most of the work (✦):**
  - Keep two separate things: **credit** (a factual page of who did what; never scored, never reset) and **points** (the game; may have seasons).
  - Keep a separate **keeper track** for maintainer work (reviews, merges, releases), left off contributor boards by default, so the maintainer neither dominates nor is excluded.
  - While there is one developer, there is no board: only personal progress and the audit meter. Decide the board and seasons when a second person joins.
  - Write the scoring rules in a public `POINTS.md`. Rules change only between seasons, announced ahead; lifetime totals are never deleted. That way no rule change can be used against anyone, including the maintainer.
- **Stage 2 built (0.6.1.0):** `python3 tools/card_table.py serve`, a local, read-only stacks page. Use it for about two weeks before building more.
- **Decided 2026-12-19 ("whatever you think best"):** stage 2 is scheduled as W.6, time-boxed, and the release-gate default stands: Tier U items added since 2026-12-14 are After 1.0 unless the maintainer promotes them.

---

## 16. New & replacement backlog (2026-12-19, non-overlapping)

**Status: approved by the maintainer, 2026-12-19.** The wording below is Gemini's (Google), from a brainstorming session; only the formatting was tidied. The ✦ in its first line is Gemini's own; elsewhere in this repository ✦ marks ideas brainstormed by Claude, so Section 16 is credited to Gemini.

✦ Brainstormed with Gemini as an unscheduled drop-in supplement to Sections 1–15 (keeping ROADMAP.md as the plan of record). Rules of thumb: kernel as judge, not theorem prover; steps over wall-clock time; explicit provenance & degradation labels.

### 16.1 Rare, cool & game-like replacements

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

### 16.2 Math atlas, calculators & falsifiable probes

- **Unit-Distance & n^(1+ε) Pair Explorer** [M/L]: Track pair-distance multiplicities, near-unit shells (|d(u,v)-1| < δ), and empirical ε̂(n) across dims 1–32 and non-Euclidean norms (offloading large-n sweeps via fdip-bridge@1 Role S). Trap: report confidence intervals and regime caveats for finite-n swings.
- **Dimensional Class Field Tower Lab** [L]: Model finite ramification/splitting towers, Frobenius classes, conductor/discriminant valuations, and N-D projections to probe growth-vs-collapse thresholds offline. Trap: restrict v1 to bounded finite-quotient/local models with explicit truncation metadata.
- **Multidimensional Euler & Cascade Navier-Stokes Force Stack** [L]: Extend external_forces.js / Adjust with multi-scale octave forcing, dissipation, and CFL guards. Trap: require energy/enstrophy telemetry and hard rollback on non-finite states.
- **Multi-Degree Möbius Tensor Tables** [M]: Generalize Möbius inversion to k-degree factor tables, Dirichlet tuple convolutions, and incidence algebras with canonical hashing. Trap: enforce sparse/CSR storage and degree caps.
- **Higher-Degree Lattices & Proof-Workbench Mode** [M/L]: Graded/tensor lattices, kissing/Hermite probes, and a claim -> assumptions -> falsifier -> Blueprint-witness notebook format. Trap: never equate budget-bounded search with proof.
- **User-Authored Calculator Faces** [M]: Build domain calculators (Möbius, lattice density, CFL estimator, unit-distance bounds) on the core/face split using fdip-expr@1 / fdip.blocks instead of new Function.

### 16.3 Project-specific neural networks in the math block coder (fdip.blocks)

- **Neural-as-Blocks (Bounded Tensor Macros)** [L]: Opt-in fdip.blocks macros for small MLPs, residual/GNN message-passing layers, Fourier/radial encoders, and pairwise scorers using literal-bounded fold/iter and explicit activations (relu, tanh, gelu, silu, softmax). Trade-off: no dynamic graphs or arbitrary callbacks.
- **First-Class Parameter Banks & Weight Blueprints** [M]: Separate architecture (codeHash) from named tensor banks (f64, f32, q8/int8, fixed-point scales, sha256 digests). Trade-off: keep large weights in sidecar digests rather than bloating Blueprints.
- **Dual-Role Training: Local Proposer vs. Differentiable Settler** [L]: Proposer nets (deltas, warm starts, QUBO priorities) and physics-informed energy nets paired with AD/finite-difference checks—never bypassing Validate, f64 re-checks, or verifyBlueprint.
- **Parameter Surgery & Ablation Inspector** [M]: Freeze/zero/clamp layers, sweep temperature/scales, rank top-k sensitive weights, and export before/after witness Blueprints.
- **Distillation & Symbolic Snap-Back** [M/L]: Fit a closed-form / fdip-expr@1 shadow after training to separate real geometric structure from memorization.
- **Promotion & Starter Brains**: Lead with "glass-box weights, not black-box claims"; ship Sawtooth Proposer Net, Wake / Anisotropy Scorer, and Cascade Residual Tuner; reward smallest parameter count or fewest pairChecks; tag parameterSource and deterministic: false when training isn't bundled locally; default to Steam Deck / CPU-friendly budgets. Traps: finiteness-scrub untrusted weights before PackBuffer; bind architecture + quantization hashes; evaluate across multi-seed, cross-N, and cross-container splits.

### 16.4 Security, edge-case & reliability blind spots

- **Canonical JSON / Float-Boundary Drift** [M]: Cross-verify -0, subnormals, 1e-12–1e12 scales, and PackBuffer round-trips across JS and Python.
- **Bundle & Manifest Supply-Chain Mismatches** [M]: Guard bundle_fdip.py against stale markers, tombstones, or BOM/CRLF drift breaking hashes; never treat in-page new Function bundling as a security boundary.
- **Bridge & Localhost Hardening** [M]: Defend fdip-bridge@1 against DNS rebinding/tab-napping, orphan child processes, oversized binary PackBuffer frames, and shell-string interpolation (strict argv arrays only).
- **Visible Degradation Badges** [S/M]: Visibly badge ?engine=v1, 3-strike disabled handlers, and EMPTY_FREE_SPACE / PAIR_BUDGET halts instead of swallowing errors in try/catch.

### 16.5 Smallest non-overlapping spikes

1. **Multi-Degree Möbius + fdip-expr@1 Witness Format (1–2 days):** JSON tensor-table evaluator + verify-compatible witness hash check.
2. **Unit-Distance n^(1+ε) Shell Reporter & Tiny MLP-in-IR Weight-Hash Round-Trip (2–3 days):** N-D pair-check budget probe plus 2-layer forward pass against f64 reference loops confirming single-weight edits flip resultHash.
3. **"Sabotage Roulette" & "Ghost vs. Machine" Stub (2–3 days):** Seeded single-flaw Blueprints + mock proposer rejected/logged by validatePatch and verifyBlueprint.

---

## 17. Building on Section 16: overlaps, sharper picks and new ideas

✦ Brainstormed 2026-12-19 by Claude (Anthropic), reading Section 16 (Gemini, approved) against Sections 1 to 15. Nothing here is
scheduled. Section 16's roadmap block (Tier G) stays After 1.0 unless the maintainer promotes items.

**Status: approved by the maintainer, 2026-12-20,** together with the notes in 17.9 and Section 18, which follow.

### 17.1 One thing, once: where Section 16 overlaps what is already planned

Section 16 keeps its wording, and is built through these merges so nothing is made twice.

| Section 16 item | Already planned | Suggestion |
|---|---|---|
| Crash Autopsy | Report a problem (4.5) | One "problem bundle" (recipe, last events, plugin hashes, scrubbed paths); the Autopsy is its automatic trigger |
| Visible Degradation Badges | Layout health line (W.4), KI-4 | One status strip; badges are items on it |
| Drafting-Table Ghosts | Ghost overlay (U.22), branches (3.20, 12.5) | The three-way compare is a view on branches |
| Stress-Echo | Overlays (3.19), count landscape (U.23) | Same colour scale and heat language |
| Butterfly sparkline | Count landscape (U.23), variable sweep (12.2) | Same cached previews |
| Trading Card | QR share (12.6) | One exporter with templates |
| Museum, Sabotage Roulette, Counterexample Hunter, Bounty Board | Failure playgrounds, break-it cards (15.9), record table (12.6) | One challenge file format; the four are ways of using it |
| Time-Capsule Diorama | Release replay (15.8), replay (U.4) | One replay exporter |
| Steam Deck chord sheet | Ergonomics (U.8) | Part of it |
| Calculator faces | Calculator face (F.5), variables (U.20) | The same faces |
| Neural blocks | Block builder (K7), `fdip-expr@1` | Extend the same block set; no second runtime |
| Canonical drift | Python canonical vectors (done), cross-browser test (12.8) | Add PackBuffer round trips to the vectors |
| Bridge hardening | K6, 14.5 | The checklist for the K6.4 conformance suite |

### 17.2 Cool and rarely seen (new, combining the above)

- **Claim files (`claim@1`).** A statement, its assumptions and parameter ranges, witness Blueprint hashes, and a **falsification log**: the counterexample hunts that failed, with their step budgets. The app writes the sentence: "No counterexample in N seeds by M steps. This is evidence, not proof." Reproducible negative results are rarer than reproducible positive ones, and this one file feeds the Proof Workbench, the Bounty Board and Sabotage Roulette.
- **Blueprint diff, "git bisect for packings".** Compare two Blueprints (two engine versions, two browsers, a plugin on and off) and point at the first event where they diverge, with the numbers on both sides. The verifier already reports a first mismatch; this makes it a tool, and it answers the cross-browser and float-drift worries directly.
- **Sabotage Roulette as a mutation test of the verifier.** Every sabotage that `verifyBlueprint` fails to catch is a bug in the verifier. Run the generator in the test suite with step budgets, and the game becomes quality assurance.
- **Exponent estimator with error bars.** For the unit-distance explorer, fit the exponent by bootstrap, draw confidence bands, show the published bounds as cited reference lines, and warn when a "trend" is finite-size drift. Never print a single epsilon.
- **Cited reference lines in the atlas.** For example, kissing numbers in the few dimensions where they are known exactly (1, 2, 3, 4, 8 and 24), and the unit ball's volume peaking at dimension 5. Each with a source and date (the 3.13 rule).
- **Unsatisfiable cores for layouts.** When a layout is impossible, show the smallest set of rules that cannot all hold ("these three conflict"), extending "what would it take" (12.3).
- **Integer-only verified nets.** A neural block inside a verified path uses fixed-point integer arithmetic, so it is bit-identical on every machine; float nets are marked `deterministic: false`. Verifiable machine learning is genuinely rare.
- **Proof-carrying presets.** A preset ships its canary cases, witness and falsification log; one that no longer re-verifies greys itself out.

### 17.3 Practical day-to-day utility

- Named snapshots, and undo that works by removing events from the log.
- A "pin this seed" switch, with the seed shown wherever a result is shown.
- A recipe diff in plain words: "radius 14 to 15, gap 0.5 to 0.4".
- Preview budgets that adapt to the device (Steam Deck or desktop), counted in steps: same answers, fewer previews.
- Offline help: search the repository's own docs inside the app, from an index built at bundle time.
- Autosave the recipe at the end of each run, with a recovery prompt after a crash (the Autopsy's other half).
- Settings that explain themselves: hover shows the rule and its source (W.1).
- Number entry that accepts decimal commas and units ("4.5 cm", "2 in") with dimension checks (K10.4).
- Controller mode: large targets, a radial menu, the active chord shown, and "hold to confirm" for destructive actions such as clearing results.

### 17.4 Bugs, edge cases and security (beyond 16.4)

| Trap | Plan |
|---|---|
| Preview cache poisoning | The key includes the engine build hash, plugin versions and seed; a version change clears it |
| Imported SVG or images | Draw SVG as an image, never inline (script risk); cap pixel size and file size (decompression bombs) |
| Preset and pack names | The same safe-name checks as plugins; no `..`, no absolute paths |
| Data URLs and QR payloads | Size caps; data only, never executable schemes |
| Quantised weights | Hash the bytes, not the values; fix little-endian |
| Float32 mixed with float64 | A verified net declares one type; every conversion is listed in the record |
| Plugin hot reload | A reloaded plugin can register its stage twice: the leak guard (A.3) |
| Pulsing visuals | Respect a reduced-motion setting; never flash more than three times a second (the accessibility guideline) |
| Audio | Off by default, volume capped, never autoplays, and a visual equivalent always exists |
| Localised numbers | Decimal commas break comma-separated inputs; parse robustly and echo what was understood |
| Clock or locale text near hashes | Nothing time-based or locale-formatted goes inside anything hashed |
| Shared neural weights | Refuse NaN and infinity, cap size, run the forward pass under a step budget |
| Leaderboards | Local recompute, step budgets, no wall-clock; sabotage-marked entries excluded |
| Bridge | A per-session handshake token, bind to 127.0.0.1 only, check the `Host` header, and per-endpoint consent |

### 17.5 Classroom hooks

- **Assignment files (`assignment@1`).** Data only: a starting design, the allowed tools, a goal metric and a hidden witness. The student returns a Blueprint; the checker verifies it offline and writes a result file. No LMS, no accounts.
- **Prediction ledger.** Students log a guess before each run, and the app charts their calibration over the term ("when you were 80% sure, you were right 55% of the time").
- **Counterexample clinic.** A false claim ("hexagonal rows always beat square rows") and the Hunter: students learn what falsifying means.
- **Dimension journey.** One question across dimensions 1 to N. The unit ball's volume peaks at dimension 5, the share of a cube inside its inscribed ball collapses, and distances concentrate.
- **Sound as a second channel.** Pitch follows efficiency during a sweep, for low-vision students; opt-in.
- **Failure playgrounds from the Museum,** each with a goal ("rescue this") and a ladder of hints.
- **Paper models:** nets printed from Studio solids.

### 17.6 Community and ecosystem

- **Reproduction receipts.** A tiny file anyone writes after re-running a Blueprint: hash, engine build, date, pass or fail, tool version. Attach them to a claim; chain them (15.5). The number of independent receipts is counted locally from files you hold.
- **Status chips on everything shared:** verified by replay, unverified, experimental, sabotage, non-reproducible source.
- **Remix lineage browser** built from "remixed from" hashes, working offline on a folder.
- **Words-first diffs** for non-coders (the recipe diff).
- **Translation packs:** data-only strings and glossaries, so translators need no code.
- **Adopt a failure:** Museum items maintained by a named adopter, with credit.
- **Lab shelf:** the heavy research items (class field towers, cascade forcing, neural proposers) ship as optional labs, each with its own version numbers and provenance card (14.1), outside the 1.0 gate.
- **Evidence labels everywhere:** Proof, Computation, Evidence or Illustration, shown on any claim. A budget-bounded search is never "proved".

### 17.7 A critical read of Section 16 itself

- **Scope.** The class-field-tower lab, cascaded forcing and neural training are each a project. Keep them as labs and spikes, outside the release gate.
- **Navier-Stokes.** Any "cascade forcing" view is a toy analysis model and says so on screen; it makes no statement about the open regularity problem.
- **Unit distances.** An exponent fitted to finite n says nothing about the asymptotic conjecture; present it as exploration.
- **Neural nets.** Float results can differ between devices (threads, SIMD), which breaks verification unless the arithmetic is integer-only. Training on a handheld is impractical, so ship small pre-trained nets with witness Blueprints.
- **Ghost vs Machine.** Blind judging is fun, but labels can leak through style and timing: a game, not evidence about AI.
- **Leaderboards and bounties.** Reputation gaming is the risk; keep karma only (decided) and recompute locally.
- **The three spikes in 16.5.** I would start with the weight-hash round trip, and the new Blueprint diff, because both strengthen verification and neither is speculative.

### 17.8 If the maintainer promotes anything

The cheapest, highest-value five: Degradation Badges merged with W.4; Crash Autopsy merged with Report a problem; Blueprint diff;
Sabotage Roulette as a verifier mutation test; evidence labels. All small, and none touches the release gate.

### 17.9 Strong-solver lanes and a five-area expansion (verbatim, approved 2026-12-20)

**Status: approved by the maintainer, 2026-12-20.** The wording below is the original; only the formatting was tidied.

**Credit:** Grok (xAI).

**Note:** `NONREPRODUCIBLE_SOURCE` already exists in the contracts and the engine; `REPLAY_VERIFIED` is a proposed label, to be defined with K6.4.

- **Full-strength research lane (outside the kernel & outside the release gate)**: Rich architectures, multi-scale priors, learned warm starts, RL/evolutionary/differentiable policies, continuous weights, and local fdip-bridge@1 training/offload workers—none of those get "dumbed down" to fit a handheld or a toy block set.
- **Hard-receipt lane (inside the kernel)**: Every claim a model makes—density, clearance, repair, runtime/step savings—is independently re-checked in f64 or exact fixed-point/integer arithmetic with explicit provenance (NONREPRODUCIBLE_SOURCE vs. REPLAY_VERIFIED).

#### 17.9.1 Cool & Rarely-Seen Features (Strong Models + N-D Geometry + Bridge)

- **Curriculum & Hard-Instance Synthesizers**: Use N-D containers, non-convex cutouts, and sawtooth-cliff seeds to automatically generate escalating training distributions (easy → jammed → adversarial) so solvers can't coast on uniform disks.
- **Portfolio / Mixture-of-Solvers Routing**: Let a learned router pick which solver family gets the next budget slice (exact/constructive formula, local search, GNN/MLP proposer, bridge heuristic) based on live feature sketches—while logging every handoff in the event log.
- **Dual-Scale "Propose Heavy, Settle Exact"**: A bridge-hosted or local model proposes batches of candidate placements or move-orders; PlayCED's f64 settler resolves overlaps, projects onto constraints, and records which proposals survived intact.
- **Learned Conflict & Bottleneck Heatmaps**: Train a scorer to predict which pairs or regions will jam next during a sweep, then overlay those predictions next to actual pairChecks so you can spot blind spots in the model.
- **Counterexample-Driven RL / Self-Play Loops**: Pair a Proposer (maximizes packing/coverage) against a Saboteur (picks worst shapes, tightest clearances, or nasty N-D projections) with every winning round exported as a regression Blueprint.
- **Cross-Dimension Transfer Probes**: Train or tune a solver on 2D/3D regimes, then test zero-shot and few-shot transfer up to higher core/fdip_kernel.js dimensions (e.g., 4D/8D/16D) to measure real geometric generalization vs. coordinate overfitting.

#### 17.9.2 Practical Day-to-Day Utility & Editability (Maker, Engineer & Steam Deck)

- **Model-vs-Baseline Telemetry Diffs**: Side-by-side cards comparing a neural proposer against a dead-simple heuristic on the exact same step budget—showing net gain, pairChecks saved, and wall-clock overhead separately.
- **Surgical Weight & Layer "What-If" Scrubbing**: Freeze, mask, quantize, or scale individual heads/layers and immediately re-run a fixed validation suite to see which parameters actually carry the solving power.
- **Failure-First Dataset Export**: One-click export of rejected proposals (overlaps, out-of-bounds, stall states) alongside winners—because supervised/contrastive solvers usually starve on near-misses.
- **Checkpoint & Manifest Pinning**: Store model weights as content-addressed artifacts with training-regime metadata (optimizer, seed, container family, quantization mode) so you never confuse two "v2" checkpoints.
- **Steam Deck / Low-RAM Inference Profiles**: Keep training off the Deck, while letting the Deck run compact quantized/distilled policies for interactive sketching, live nudges, and offline verification.

#### 17.9.3 Bugs, Edge Cases & Security Blind Spots (Before v1.0.0)

- **Reward Hacking via Solver Bugs**: A strong model will find any loophole in tolerance, boundary rounding, or PAIR_BUDGET early-exits—treat surprising model "wins" as automatic verifier audit triggers.
- **Train/Eval Leakage Across Seeds & Transforms**: Isometries (rotations, reflections, scale shifts, index permutations) can leak memorization; enforce canonicalized or randomized transform suites before calling a model "strong."
- **Silent Precision Mismatches**: Mixed f16/bf16/f32 bridge outputs silently drifting past collision tolerances—require explicit dtype tags and host-side f64 re-verification.
- **Poisoned / Oversized Weight Blobs**: Malicious or corrupted tensor packs causing OOMs, NaN propagation, or parser hangs—enforce strict header caps, finite-value checks, and sandboxed bridge framing.
- **Stale Cache Masquerading as Model Progress**: Cache keys that omit model hash, quantization mode, or kernel version can make an un-retrained checkpoint look like a breakthrough.

#### 17.9.4 Classroom & Learning Hooks (Offline, No Bloated LMS)

- **"Beat the Heuristic" Benchmarks**: Students inspect a clean greedy/formula baseline, then test whether a learned proposer actually beats it under identical step budgets.
- **Overfitting Safari**: Intentional tasks where a model crushes the training shapes and face-plants on rotated or higher-N holdouts—teaching generalization viscerally.
- **Distillation Labs**: Compare a raw learned policy, a pruned/quantized version, and a symbolic/fdip-expr@1 approximation on accuracy vs. determinism.
- **Verifier Red-Teaming**: Let students try to trick verifyBlueprint using adversarial model outputs—turning bugs into concrete lessons on invariants.

#### 17.9.5 Community & Ecosystem Ideas (Share, Remix, Verify)

- **Model-Card + Witness Bundles**: Share a compact bundle containing the recipe, benchmark suite, verifier receipt, and honest failure cases—not just a cherry-picked screenshot.
- **Reproducible "Claim" Threads**: Separate unverified model claims from locally re-checked runs with automatic status chips so non-coders can tell what held up.
- **Challenge Packs for External Trainers**: Publish hard N-D/maker problem suites that PyTorch/JAX/Rust researchers can attack offline and submit back as Blueprints + receipts.
- **Hall of Surprises (Not Just High Scores)**: Highlight models that found weird valid strategies (e.g., unusual ordering or low-check escapes) even if their raw score wasn't #1.

---

## 18. Merged synthesis: strong solvers + rescued Grok twists (2026-12-20, unscheduled)

**Status: approved by the maintainer, 2026-12-20.** The wording below is the original; only the formatting was tidied.

**Credit:** a merged synthesis from Gemini (Google) and the strong-solver brainstorm (Section 17.9), building on rescued Grok twists. Section 18 itself is not credited to Grok. The ✦ in its first line is the source's own; elsewhere in this repository ✦ marks ideas brainstormed by Claude.

✦ Merged brainstorm building on Sections 16–17 (Tier G) and the un-watered-down solving-model directions, without changing ROADMAP.md or touching the v1.0.0 release gate. Core rule: two lanes, one judge—external/bridge models stay full-strength (continuous weights, RL, evolutionary search, multi-scale priors), while every claimed result still carries provenance, step budgets, and f64/fixed-point re-checks.

### 18.1 Upgraded capabilities (fusing Grok + strong solver research)

- **Formula Genealogy + Divergence-N Probes** [M/L]: Track explicit remix/mutation edges (never numeric-similarity guesses) and record the first N where efficiency diverged, paired with cross-dimension transfer curves (2D → 4D → 8D → 16D) to separate real geometric priors from seed overfitting.
- **Queryable Constraint Heatmap as a Proposal Prior** [M]: Render a coarse, memory-capped scalar field of proximity-to-violation that neural/heuristic movers can query as a prior while the f64 kernel remains the final arbiter of overlaps and clearances.
- **"Propose Heavy, Settle Exact" Hybrid Loops** [L]: Let bridge-hosted or local models propose batches of placements, deltas, or move orders, then pass them through PlayCED's settler/verifier with explicit survival and repair telemetry.
- **Portfolio / Mixture-of-Solvers Routing** [L]: Route step budgets across formulas, local search, GNN/MLP proposers, and bridge heuristics using live feature sketches, logging every handoff in the event log.
- **Causal Event-Log Slicing + Failure-First Exports** [M]: Pre-compute forward/backward slices of units and constraints affected by event t (never recomputing on every scrub frame), and export rejected/near-miss proposals alongside winners for training stronger solvers.
- **Bridge "What-If Ensemble" Summaries** [M]: Return compact, hashable outcome distributions (η, first-failure step, jam zones) from fdip-bridge@1 Role-S without shipping full unit lists or trusting unverified summaries locally.
- **Curriculum & Adversarial Self-Play Synthesizers** [L]: Escalate training distributions from easy containers to sawtooth cliffs and N-D cutouts, pairing Proposers against Saboteurs that export winning attacks as regression Blueprints.
- **Words-First "Postcard" + Witness Bundles** [S/M]: Share a 3-line human note plus recipe hash and local lookup (zero executable payload), linked to provenance cards and honest failure notes.

### 18.2 Consolidated into existing backlog (no separate bullets needed)

- **Already covered by Sections 16–17 / roadmap hooks**: Plain-English Recipe Diff, Pin Seed, Maker Pack (SVG/DXF/CSV/HTML replay), Receipt Chain, Remix Lineage Browser, Lab Shelf, spatialized audio, -0/subnormal/NaN canonicalization, hot-reload stage leak guards, bridge frame/type checks, locale-invariant hashing, and ?engine=v1 badges.

### 18.3 Non-dumbed-down spikes (after 1.0 unless promoted)

1. **Constraint-Field Prior + f64 Settler Spike:** Coarse queryable field + mock neural proposer → host f64 re-check + resultHash diff.
2. **Causal Slice + Rejection-Dataset Export:** Event-log slice + rejected-candidate dump for external solver training.
3. **Divergence-N Genealogy + Postcard Verify:** Hash-only lineage graph + offline receipt check (preserving AGPL-3.0 source-offer links on any networked deployment).

---

## 19. Shielding, line of sight and wave analogues (2026-12-21, unscheduled)

✦ Brainstormed 2026-12-21 by Claude (Anthropic) from the maintainer's synopsis of cosmic-ray shielding and four draft task cards. The maintainer promoted it on 2026-12-24 as roadmap item K10.6, after 1.0; the ideas stay here. Everything stays offline and inside the 14.1 guardrails: a provenance card and the fixed label *analysis model, not engineering certification*.

### 19.1 One thing, once: where this fits

- **A seventh domain for IDEAS 14 and K10.5, not a new subsystem.** "Solar and optical shading" already means shadows and visibility; shielding and line of sight is the same geometry with a different source. Same staging as 14.6: a built-in analytic tier in plain JavaScript first (pure maths, canary cases, provenance card), then a reference endpoint in standard-library Python through `fdip-bridge@1`.
- **Reused, not rebuilt:** the provenance card (14.1), field overlays binned to at most 16 levels (14.3), the 20,000-primitive Scene cap, the formula race (12.2), `verifyBlueprint` and the reproducible bundle (K10.3).
- **Two different questions share one geometry and must not be mixed.** (A) *A particle track crosses the shield*: a straight line through the layout, scored by what it hits or how much material it crosses. (B) *A burst inside the chip radiates outward*: rays or waves from a point or a line. Task cards 1 and 3 are B, card 4 is B with a line source, and the shadowgram in 19.4 answers A and the straight-track part of B exactly.

### 19.2 What the physics notes get right, and what to call a hypothesis

The references were looked up on 2026-12-21 (the 3.13 rule), not written from memory; they are listed at the end of this section.

- **Well supported.** A particle that deposits energy in the substrate makes a burst of phonons, and those phonons break Cooper pairs far from the impact and poison many qubits at once (Wilen 2021: correlated over millimetres; McEwen 2021: high-energy phonons throughout the device; Martinis 2021: a re-design can channel the phonon energy away from the qubits). A muon-coincidence experiment now shows it directly (Li 2024).
- **What the literature actually does about it.** Underground sites and heavy lead and copper shields for gamma rays; smaller qubit islands; better acoustic anchoring of the chip (all Wilen); thick normal-metal reservoirs on the *back* of the chip, which cut the flux of pair-breaking phonons by more than a factor of 20 (Iaia 2022); gap engineering and phonon-downconverting films (listed in Yelton 2025). These work on energy and the chip's third dimension, not on a plan-view layout.
- **A caution inside the same papers.** Muons can scatter in surrounding material and make secondary rays (McEwen), so "more material" is not automatically better. A score that rewards only blocked area would reward the wrong thing.
- **Hypothesis, not established (no source found in this search):** a 2D lattice of curved baffles that scatters and *cancels* shock waves by destructive interference. Three reasons to be careful, each a number PlayCED can show:
  1. *Through-thickness.* Phonons travel in three dimensions through a chip a fraction of a millimetre thick and bounce between its top and bottom faces (Iaia: boundary-limited diffusion). A plan-view lattice sees only the in-plane part.
  2. *Wavelength.* Aluminium's gap is about 0.18 meV (textbook value), so pair-breaking phonons start near 85 GHz, a wavelength of roughly 70 to 100 nm in silicon (my estimate from usual sound speeds; check it before using it). Etched baffles of micrometres are far larger, so the geometric regime applies, and interference band gaps, which want a period of about half a wavelength, are not what such baffles would give.
  3. *Mirror or scatterer.* A "reflect like a mirror" ray is only right for smooth walls. Ziman's specularity p = exp(-16 pi^2 eta^2 / lambda^2) at normal incidence gives p = 0.94 for 2 nm roughness at 100 nm wavelength and p = 0.002 for 20 nm (my arithmetic); glancing incidence is more specular, and measured values can differ from Ziman's formula (Jiang 2018). Roughness and specularity must be visible knobs, never hidden constants.
- **Out of PlayCED's remit:** micro black holes and external-field shielding. PlayCED computes geometry (exposure, chord lengths, bounce statistics under a stated model). It cannot say a shield works. Permanent label: *toy geometric model, not a shielding prediction*.

### 19.3 The four task cards, reviewed

| Card | Keep | Change | Where it lives |
|---|---|---|---|
| 1. Ray-cast evaluator | The metrics (leak percentage, mean bounces, surviving energy) and reading a verified record | Plugins here are JavaScript, and Python is a bridge endpoint (K6.2), so not a "Python plugin". Build the exact first-order tier in JavaScript (angular shadows, 19.4) and put seeded multi-bounce Monte Carlo in a standard-library Python reference endpoint. Every parameter is explicit with units: per-bounce absorption, specularity p, bounce cap, seed. No "surviving energy" without them | Built-in analytic tier, then a K6.2-style endpoint, with a provenance card |
| 2. Curved baffles | Crescent and arc shapes with exact reflection | A crescent is an outer disc minus an inner disc, so ray hits are closed-form. Start as an *analysis-only obstacle list* in the config, not as a packable unit: packing non-convex units is a different and much larger problem (Row 11: U.7, U.21 to U.26). Validate r_inner < r_outer and the inner disc's offset | Analysis obstacles now; unit shapes with Row 11 |
| 3. Wavefront heat map | Quiet zones and hot spots drawn on the replay | Call it a *ripple-tank analogue*: a scalar wave on a fixed grid is not elastic phonons (no mode conversion). A picture cannot prove interference, so add a coherent-versus-incoherent toggle: quiet zones that survive randomised phases are shadow, those that vanish are interference. Contours in 16 levels, never cells; absorbing edge, stability limit and canaries (19.5) | Last, optional, after the spike in 19.6 |
| 4. Horizontal versus vertical stress test | Batch run, ranking formulas, grazing tracks | Do not test two directions. A scratch run (below) found 0.09 percent transmission horizontally and 4.90 percent at 42.25 degrees, a 55-fold spread. Sweep every angle exactly, rank by the *worst* angle, report the widest open corridor. Rides `BatchExecutor` and stays deterministic | Batch mode of the analytic tier |

**Scratch measurement (not a test; 2026-12-21; the 0.6.1.5 kernel).** A Fill layout of 184 discs of radius 6 in a disc of radius 100. From 40 free points, the median open fraction of directions was 0 percent and the largest 52.8 percent. 360 rays differed from the exact angular-shadow union by at most 0.10 percentage points, so for a plain leak fraction sampling is fine; exactness buys leak *intervals*, no resolution setting, and speed. For parallel tracks, 720 directions took 57 ms: mean transmission 2.00 percent, no direction fully blocked, and at the leakiest direction the widest open corridor was 6.76 against a unit radius of 6.

### 19.4 Ideas by area

**Cool and rarely seen**

- ✦ **Shadowgram.** Angle on one axis, offset across the layout on the other, colour for covered or open: the layout's CT-style sinogram. Exact and deterministic (project every disc onto the track's normal and merge the intervals). One picture answers "which directions leak?" for muons, gamma beams and grazing tracks alike. [M]
- ✦ **Openness map.** For every free point, the exact fraction of directions with an unobstructed line to the edge (the union of angular shadows, half-angle asin(r/d) per disc). Binned to 16 contour levels it shows where an impact would radiate unhindered. [M] Trap: first-order only, no bounces, and the legend says so.
- ✦ **Finite-horizon check.** The longest free straight run and the widest open corridor, with its direction. "Finite horizon" is the Lorentz-gas name for "no endless straight corridor", which is what the notes call no straight line-of-sight gaps. Canary: a square lattice with gaps has open corridors along both axes. [S]
- ✦ **Slab view.** Because the kernel is N-D, a slab (the disc layout times a thickness) lets the through-thickness path be counted, the part a plan-view lattice cannot see (19.2). Waits for 3D placement (K5.3); until then, analyse z-slices. [L]
- ✦ **Material along a track.** A disc's chord at offset s is 2 sqrt(r^2 - s^2); summing along a track gives the material path, and with a user-supplied attenuation coefficient (units required, none bundled without a citation, 14.5) the beam exposure exp(-mu L). [M] Trap: secondary rays (19.2); show the path length, never "safe".
- ✦ **Specularity slider** from mirror to scatterer, with the Ziman estimate shown beside it when the user types a roughness and a wavelength. [S]
- ✦ **Worst-angle race.** The "Race my design" photo finish (12.2), ranked by worst-angle transmission instead of packing density. The interesting question is whether the two rankings disagree. [S]

**Practical day-to-day utility**

- ✦ **Sight-line checks for makers.** Privacy screens, vent louvres and stray-light baffles all ask "can I see through this from that angle?". One analysis serves them, beside the open-area ratio of U.25. [S]
- ✦ **Drag the source.** Tap or drag the impact point; the analytic preview is instant, with the three tiers of 14.5. [S]
- ✦ **Compare two layouts.** A difference image and one line such as "worst angle moved from 42 to 17 degrees"; the companion of Blueprint diff. [S]
- ✦ **Export with a receipt.** Shadowgram as SVG or CSV, with the seed, engine build and Blueprint hash. [S]
- **Deck ergonomics.** Budget by count, not seconds (14.5): the scratch run did 720 angles over 184 discs in 57 ms, so cap angles times units.

**Bugs, edge cases and security blind spots**

- **Tangent and grazing.** Discs in tangent mode leave zero-width corridors, and a ray that only touches a disc is a hit or a miss by convention. Pick one rule (closed discs), use it everywhere, and test at tolerance 0 and slightly either side.
- **Angle maths.** asin(r/d) needs d >= r (a source inside a unit is an error, not a clamp), angle intervals wrap at 2 pi and must be split, and atan2 has a branch cut. Canaries: one disc's shadow is exactly asin(r/d) wide each side; two touching discs merge.
- **Chaotic bounces.** Bounces off circles amplify tiny differences (a dispersing billiard), so one path will not reproduce across engines, and hashes are byte-exact only within one build. Report statistics from a seeded stream with error bars, never single paths, and recompute within epsilon instead of comparing hashes.
- **Trapped rays.** A ray can bounce forever in a concave pocket: a bounce cap and a "trapped" counter, not a hang.
- **Crescent shapes.** An inner disc not inside the outer one, or r_inner >= r_outer, gives an empty or two-horned shape: validate and reject with a code, as the QUBO limits do.
- **Wave-solver artefacts.** Reflecting grid edges fake interference, a time step above the 2D stability limit (c dt / dx <= 1 / sqrt 2) blows up, and grid anisotropy bends wavefronts. Canaries: a point source in empty space gives a circular front, and a double slit gives fringes spaced about lambda L / d. A solver that fails a canary may not draw.
- **Overclaiming and badges.** "Verified" is a reserved badge family (L.3). Shared results say *recomputed* or *replicated*, never "Verified".
- **Units.** Layout units mean nothing until the user gives a scale; a wavelength compared with a roughness in other units makes Ziman's formula nonsense. Require units on the card (14.5).
- **Untrusted input.** An analysis that loads a record loads untrusted data: take only a verified Blueprint, with size and depth caps like the import rules in 8.4 (import itself is not built yet, so a first version reads only what the app just produced). A Python endpoint is native code: only through `bridge.json` with per-endpoint consent.
- **The primitive cap.** A 200 by 200 heat map is 40,000 primitives, over the 20,000 Scene cap. Contours only.

**Classroom and learning hooks**

- ✦ **Find the leak.** Fixed baffles and one movable disc: close the leak. The score is the exact open fraction, and Blueprint verify is the grader (2.4). [S]
- ✦ **Straight versus staggered.** The same discs, aligned rows against offset rows; turn the beam one degree and a corridor reopens in the aligned one. Angle matters. [S]
- ✦ **Shadow or interference?** The coherent-versus-incoherent toggle of card 3 as a prediction game. [M]
- ✦ **Double slit by receipt.** Students predict the fringe spacing lambda L / d, run the ripple tank, and check it within a stated tolerance; the receipt carries seed and grid. [M]
- ✦ **Hear the leaks.** Map transmission against angle to pitch with the browser's built-in audio, offline; it also serves students who cannot read a colour plot. [S]
- ✦ **Fewest discs.** "Keep the worst-angle leak under X percent with as few discs as you can": a verifiable assignment with many right answers, and the file is the assignment, so no LMS (K7.9 later). [S]

**Community and ecosystem**

- ✦ **Shielding preset.** Layout, parameters, provenance card and canary results, identified by hash, with "remixed from" (12.6). [S]
- ✦ **Exposure receipt.** A small text record (angles, leak intervals, seed, build) that anyone with the app can recompute, so a forum post can carry a checkable claim. [S]
- ✦ **Negative results welcome.** A claim card (`claim@1`, 17.2) such as "staggered beats aligned at every angle", with its witness layouts and falsification log; a failure is labelled "no counterexample found", never "proved". [S]
- ✦ **Reading list on the card.** Each model lists the papers it rests on and the limit of each, starting with those below. [S]
- ✦ **"What this cannot tell you"** panel on every preset, in plain language, for non-coders. [S]

### 19.5 Traps that need a decision

| Trap | Plan |
|---|---|
| Sounding like an engineering result | The fixed host label, units, a visible specularity and absorption, and no "safe" or "shield works" wording anywhere |
| Two physical questions blurred (19.1) | Separate views and names: *track exposure* (A) and *burst spread* (B) |
| A wave picture used as proof | Coherent-versus-incoherent toggle; canaries first; the card says "analogue" |
| A big new subsystem | Stay inside K10.5 staging; stop after each spike if its canaries fail |

### 19.6 Three small experiments to run first

1. **Exact exposure kernel (S).** One pure-JavaScript file of about 60 lines: angular-shadow union and track projection. Canaries: a single disc, two touching discs, a square lattice with gaps. Pass: canaries agree to 1e-12, and 720 angles over a few hundred discs take well under 100 ms (the scratch run took 57 ms). It also settles card 1.
2. **Worst-angle ranking of formulas (S to M).** Run it over stored Fill layouts from several `r(n)` formulas and compare the worst-angle ranking with the packing-density ranking. Whether they agree is a cheap, classroom-worthy finding either way, and it is card 4 done honestly.
3. **Coherent-versus-incoherent ripple-tank spike (M).** A 2D scalar wave, about 200 by 200, with a sponge edge. It stops if any canary fails: stable step, circular front, double-slit fringe spacing within a few percent, edge reflection under about 1 percent. This is the only way to know whether card 3 can be honest.

Suggested order: experiment 1, then 2, then card 2 with Row 11, then experiment 3.

### 19.7 References (looked up 2026-12-21)

- C. D. Wilen et al., "Correlated charge noise and relaxation errors in superconducting qubits", *Nature* (2021), arXiv:2012.06029.
- M. McEwen et al., "Resolving catastrophic error bursts from cosmic rays in large arrays of superconducting qubits", arXiv:2104.05219.
- J. M. Martinis, "Saving superconducting quantum processors from qubit decay and correlated errors generated by gamma and cosmic rays", arXiv:2012.06137.
- V. Iaia et al., "Phonon downconversion to suppress correlated errors in superconducting qubits", *Nature Communications* 13, 6425 (2022), doi:10.1038/s41467-022-33997-0.
- X.-G. Li et al., "Direct evidence for cosmic-ray-induced correlated errors in superconducting qubit array", arXiv:2402.04245.
- E. Yelton et al., "Correlated quasiparticle poisoning from phonon-only events in superconducting qubits", arXiv:2503.09554.
- J. M. Ziman, *Electrons and Phonons* (Clarendon Press, 1960); P. Jiang et al., "Interfacial phonon scattering and transmission loss in >1 um thick silicon-on-insulator thin films", *Phys. Rev. B* 97, 195308 (2018).

## 20. One house for all tools (2026-12-25, first step built)

Zeflrur's idea: PlayCED starts as an empty house. One point in the middle or at a side opens into everything: calculator, playground, placer, block coder, studio, and branches such as the classroom. With two screens, one tool stands on each, and you drag a unit, a container or a model into the placer. In time it takes in the launcher, the bundler, the main screen and the sandbox, like the home screen of an operating system.

**Built in 0.7.24.0:** the point, three rooms, two panes or windows of their own, the basket, and things that are carried ([contracts 30 and 31](docs/KERNEL_CONTRACTS.md#30-things-that-are-carried)).

**Taken from the new-user sweep of the same day:** the door has words on it, a press opens it and not hovering, the empty house is for the first visit only, and tools open beside each other before they move out.

| Next step | Size | Waits for |
|---|---|---|
| PlayCED opens with the home screen | S | A decision |
| Rooms for the block coder and the studio (U.15) | L each | First step in 0.8.4.0: formulas from blocks. The drawing part has its own side since 0.8.8.0. Left: layers |
| The classroom as a branch: its own rooms, ready-made things and rules, from a file a teacher gives | M | What a first class needs |
| More examples in Projects with each step of the roadmap: drones in time (K5.4), patterns in many dimensions (K5.5), balls of several sizes | S each | Those steps |
| Drawings and formulas as things too: a border from the drawing board, a formula from the playground (now the formula sheet) | S | |
| Start, stop and update from here, so the Control Center becomes a room | M | A decision on what a page may start |
| Plugins that bring a room of their own | M | The isolated runtime (K4) |

**Branches (Zeflrur, 2026-12-26, for later):** when there are more tools than doors, a door may open into branches of its own: choose "Placer", and its kinds stand around it. The same layers as everywhere: one level at a time, and the point leads back. Not to be used much, so that the first screen stays calm. The news already sits there as a small circle between two doors, as a small filler sits between units.

**Decided by Zeflrur on 2026-12-26, built in 0.8.3.0:** placing, packing and space are one object, Playcer, from a flat container to many things and dimensions. Around the point stand Playcer, Calculator, Studio (with the block coder and whatever makes things), Playground and Classroom, and two small circles: the news, and a "+" for a plugin, an import, a problem to report or whatever a plus can mean. The sides of Playcer are the first branches; they stand at the top of the tool and not around the door, so the first screen stays calm. What you set stands in a bar at the bottom, very small until the pointer comes near, in groups that can be switched off, replaced and added, and all of it is known to "Report a problem". Not built: a volume control, until something makes a sound.

**Decided by Zeflrur on 2026-12-26, in the evening:**

- Playcer begins like "make a new project" and shows examples of every kind: packing, a solution in three dimensions, cost and material, a corridor for drones or windmills. More are added as the roadmap is built. *Built in 0.8.5.0.*
- The calculator becomes a much more traditional one with a PlayCED twist: what it could do before, together with what the playground had, such as ready-made block math, the reasons behind a formula, and its limits. *Built in 0.8.6.0.*
- The Playground becomes the place for games. *First game in 0.8.6.0; the game builder is K7.10.*
- A sixth circle for tutorials: help facts, walks through the features, and how to set up a problem. It is the textbook to read when the lesson was not clear enough, or outside class. The Classroom is for assignments. *Built in 0.8.7.0 under the name Textbook.*
- Pressing Studio opens its own circles, its kin. In the middle, designing intricate containers, 3D units and fillers with everything the mini studio has, but expanded. On one side the block coder, on the other the game builder. *Built in 0.8.8.0, with the game builder still planned.*
- Later, the Studio is also the place for code, modules and the looks of tools and faces (K7.11).

All of it follows the same rules: easy to see, made of parts, safe, clear, and surprisingly neat and useful.

**What stays outside:** the sandbox keeps its own window, because it runs code that nobody has checked yet. A door to it is fine.

**Decided by Zeflrur on 2026-12-26, built in 0.7.29.0:** PlayCED opens with the home screen, its doors are open without a press, and an opening screen of your own is a choice. Everything stays on one path in one window. The sandbox and the Control Center have their doors there; they take the whole window, so code that nobody has checked never runs beside your work.

**Decided by Zeflrur on 2026-12-26, built in 0.7.31.0:** the sandbox and the Control Center stand beside the other tools and close like them. The sandbox tells you the risk, and three things keep it apart: another address, a page without files, network or storage for the code under test, and a limit of 8 seconds ([contract 31](docs/KERNEL_CONTRACTS.md#31-the-home-screen)). This replaces "What stays outside" above.

## 21. The roadmap review of 2026-12-25 (proposals, not approved)

Claude Sonnet 5.6 read the whole plan and tested 0.7.21.0. Its main point: PlayCED is careful about being correct and almost silent about being usable. Its promise for every screen: *you can tell what it did, whether it is right, and how close you are to it going wrong.* Each number below is from that review.

**Built already, in 0.7.22.0 to 0.7.25.0:** rows tried beside the formula, one set of words, Start always in sight, the layout read back, nothing lost by a reload or by closing, and the browser rule.

| Proposal | What it is | Size | Remark |
|---|---|---|---|
| ✦ First-use test | Five people who never saw PlayCED each do three jobs without help. No job ends in a wrong answer that the person believed. A row in the release gate | S | Needs Zeflrur to find five people |
| ✦ Tight-fit warning | "If your discs are 0.1 mm bigger than you said, you lose 5." It speaks up by itself, only near an edge. On a sheet of 300 by 200 mm, discs of 25.3 mm instead of 25 cost 13 of 104 | S to M | Extends U.23 |
| ✦ Why not one more? | "105 or more with discs of 24.47 mm or less." Rounded down, then run once more before it is shown | S | Extends U.23 |
| ✦ Separate checker | One small file that shares no code with the engine and checks a saved run: count, inside, gap, areas kept free. It proves that a layout is valid, not that it is the best | S to M | The cut files are measured by separate code already |
| ✦ Test coupon | A small file with squares of known size. You cut and measure them, and PlayCED works out the width of your cut and remembers it under a name | S | Belongs to the cut file window |
| ✦ Paper templates | The layout in true size on ordinary pages, with a ruler and marks to join them | S to M | For everyone without a laser |
| ✦ Which sheet should I buy? | The same part on each sheet a shop sells, with the cost of one part | S | A sweep set with prices |

**A smaller 1.0.** The review would release today's 2D tool, once it can be trusted, as 1.0, and move the plugin hub, the bridge, the block builder and three dimensions behind it. The hub needs two reviewers besides the author, and nobody is named yet. The price: community and classroom come later. This is Zeflrur's decision.

**A one-page manual for every screen,** also from the review. Worth keeping as rules: one thing has one name; one color has one meaning; what you asked for is the brightest thing in the picture; never a tick beside a false statement; say "best found", not "best", unless a limit is met; do not offer what will not work; no fake waiting.

**Other tools on the same engine:** spread things out as far as possible, a cut list for boards, a check of cut files from other programs, a quote. Each ends with the same three blocks: what you asked, what you got, how close to the edge. Covering an area with circles that may overlap needs new math, and must never be used for smoke detectors, sprinklers or exit lights.

## 22. A workshop in three dimensions (2026-12-27, first step built)

Zeflrur's idea: a much broader studio with a visual engine. The mini studio grows into a maker of bodies in three dimensions, with every tool to build a model from the start, and it gets quicker as tools for the work are added. Around the body run spaces with many directions and factors, such as wind that meets it and scenery.

**The engine is like one with many cylinders.** It fires in whatever pattern and speed you like, with copies in series or running counter to it, set by an equation, so that you have a say in how PlayCED does its most central calculation. Each cylinder has a card, and works on one layer only when what you entered needs it. For a picture, cards go to a wheel of their own with a power supply of its own, from the first degree to the finest. The next card joins the chain it depends on, because too many wheels slow the whole down.

**And what you need lies at hand.** Saved documents, plugins you made, notes and reports are found in one place and belong to the homework or work they were made for. PlayCED gives hints nobody asked for, there for the moment they are needed.

**Built in 0.8.9.0:** Bodies, with layers as cards, wheels with a thread each, firing orders by pattern, list or formula, wheels in series, and the counter wheel, which became a check: everything once more in the opposite order, with the same result.

**Built in 0.8.10.0:** the basket has notes that belong to the tool or project that is open, your projects, and the plugins and pages you added, with one search. A mark on it says when there is a note for what you just opened.

**Built in 0.8.11.0:** Zeflrur asked for the engine itself behind the "+", and for the advantages of the hardware it can use, so that certain cards run as they were designed. The engine is a side of the Studio now, with cards of your own. Each card says what can help it: other cores, machine code, the graphics chip. The rule: hardware decides how fast, never quietly what comes out.

**After an outside review, 0.8.11.1:** another AI model tested the engine and doubted its scope. Zeflrur decided on 2026-12-27: the wind stays and becomes accurate after 1.0 (U.32), the engine is a frame for calculations that every tool should reach (U.30), what was saved gets a circle of its own (U.29), and what confuses is explained on the spot from the Textbook (U.31). Hard calculations are not capped in silence; they ask first. None of this is to be rushed before the next steps to the release.

How the words were taken, by Claude, to be corrected by Zeflrur:

| Word | What it became |
|---|---|
| Firing pattern | The order of the cylinders. It decides what is ready first and never what comes out, as the roadmap asks of every scheduler (K8.1) |
| Speed | How long to wait between two firings, and how much work one firing does |
| Series | One wheel after another, calm for a small computer |
| Counter | One more wheel that runs the other way round and has to agree |
| From 1 to n degrees | Each layer has degrees from quick to finest. A person chooses; a slow computer changes nothing |
| A separate power supply | A thread of its own for each wheel |
| Hardware specific advantages | Lanes: a card names the kinds of help that suit it, and the page measures them on your computer |
| Modular | A card is one rule with one result, and the next card can build on it |

On the same evening Zeflrur asked for more, and it became:

| Words | What it became (0.8.12.0) |
|---|---|
| "just the string to it" | An explanation stands once in the Textbook, and every screen finds its words there (contract 61). The same for the check of a plugin and for its skeleton |
| "if this results in an unreadable code to be executed than the steps to get there should be visible and itself adaptable" | No bytes in the source. The page makes the machine code from formulas and shows every step (contract 60) |
| "the compression method" | The same step is stored once and pointed to, as a compressed text does with a word that comes again |
| "see what test cards are best fit" | `tools/test_cards.py`: a test runs when something it reads has changed |

Next steps, not yet approved:

- ✦ **Close together in any container** [M]: what now works for a few circles in a round container (contract 63), for sheets, drawn borders and other units. Trap: the edge has to push back in the right direction, also in corners and around areas to keep free.
- ✦ **Which way up** [S], from the review: width, depth and height of a body for each side it can lie on, and one is chosen for the packing box. Trap: a side it should not lie on, so it never chooses by itself.
- ✦ **Say what came out** [S], from the review: one sentence for a screen reader when the engine is done, and the new place after an arrow key. Trap: too much talk. It carries K10.2 to these pages.
- ✦ **Try one k** [S], from the review: a small table of a rule at the first few k, at the last, and where it has no value.
- ✦ **A foam cradle from a body** [M], from the review: layers of foam to cut, with room to spare. Trap: it must not promise protection. Such tools exist already.
- ✦ **A packing plan you can feel** [M], from the review: a printed tray with raised outlines and numbers, for people who do not see the picture. Trap: it is not accessible before a blind person has tried it.
- ✦ **Parts and layers from plugins** [M]: a plugin brings a kind of part, or a card such as rain that runs off or light and shadow. Trap: it runs inside the wheels, so it waits for the isolated runtime (K4).
- ✦ **Balls that pour in** [M]: they fall into the body and roll until they lie still, as in Space. Trap: slow in narrow bodies.
- ✦ **The body as a unit** [L]: place many copies of a body into a box. Trap: the engine has no geometry for turning bodies in three dimensions yet.
- ✦ **Stand the cards in the seats yourself** [S]: drag a layer to a cylinder. The engine can do it (`seat`), the page does not offer it.
- ✦ **Cards from the main screen** [M]: put a sweep on the engine as a card, so that its attempts run on all cores. Trap: plugins would have to run in the helpers, so it waits for K4.
- ✦ **The surface on the graphics chip** [M]: asking a body in thousands of places at once. Trap: every kind of part needs its rule a second time, in the language of the chip.
- ✦ **Fewer turns for the wind** [M]: solve it coarse and fine at once (multigrid). Trap: small gaps between cells need care, or it never ends.
- ✦ **Real air behind a body** [L]: friction and swirls. Trap: hours instead of seconds in a browser, so it belongs to the bridge (K10.5).
- ✦ **Files at hand** [M]: saved runs and reports in the same list, not only what this browser keeps. Trap: a page cannot look into your folders by itself, so the app would have to offer one folder of its own.
- ✦ **A body over time** [M]: a wheel that turns, a lid that opens, as one more dimension (K5.4).

## 23. Report, tutorials and the sheet (2026-12-27, first step built)

Zeflrur, on what 1.0 needs: "a report maker, something that's creatable or handed at the end, in the middle or at the beginning of any work on the platform". Not to be built at once: first the problems, then the solutions. Everything marked ✦ is Claude's and not yet approved; what of it stands in 0.9.0.0 is said below.

**His words, as they were taken:**

| Word | What it becomes |
|---|---|
| A report module, another circle | "Report", a room like Studio and Textbook |
| Open to project types | The first question is what you want to make: report, presentation, page with text and pictures, sheet, brochure, web page, sales page, shopping list, drawing for a 3D printer or a CNC machine, a plan to cut by hand, an advertisement, a logo, a film |
| The selector is modular | A kind is a small file of data: its parts, their order, its paper. A plugin or a file adds one, as `data/projects.json` does for Playcer |
| Any part can be written by the person, or else by itself | Every part (summary, problem, experiment, issues, sources) has a writer made of plain rules, without a network of neurons. It uses what is in Saved: runs, notes, pictures, audits |
| Pictures from the mini studio | A picture in a report is a thing that can be opened again, not a dead image |
| Later | A small engine of neurons of its own for words, experiments and plugins, and a part that goes online, kept apart from the offline program (IDEAS 16.3 has the first thoughts) |

**The problems first.** What goes wrong when people write up their work, and what could solve it:

- ✦ **Numbers go stale** [M]: a number is copied into a text, the calculation changes, the text does not. Here a number in a report is a string to the calculation. When that changes, the number turns amber and shows both values; it never changes behind your back. Trap: a printed page cannot change, so each number keeps the date and the short name of its run.
- ✦ **What was left out** [S], rarely done: PlayCED has a log of every run and audit. So a report can say at its end: "You worked out 14 runs. This report shows 1. The others gave between 71% and 83%." Whoever reads it sees that nobody picked the best one in silence. Trap: it must be offered, not forced, and say so when it is switched off.
- ✦ **Who wrote this sentence?** [S]: what was filled in by itself has a quiet mark at the edge until you confirm or change it. A report says how much of it a person wrote. Trap: too many marks; they show while you write and once at the end.
- ✦ **What would change my mind** [S], rarely done: beside a claim you can write which result would prove it wrong. The audit can then look for exactly that. Trap: only useful for claims with a number.
- ✦ **One work, many faces** [M]: text, pictures and numbers are blocks that exist once. Report, presentation and brochure are only ways to lay them out, so a correction is made once. Trap: a slide wants fewer words than a page, so a block has a short and a long form, as in the Textbook.
- ✦ **The reader answers** [M]: a report saved as one web page works without the internet. The reader can mark "I do not understand this" and send a small file back, and the marks stand beside your text. Trap: nothing may be sent by itself.
- ✦ **A recipe at the end** [S]: every report carries what is needed to do it again, as a file that Playcer opens.

**The sheet.** Audits of real spreadsheets find mistakes in most of them: 49 of 54 in one collection by Raymond R. Panko, as told by [Computerworld](https://www.computerworld.com/article/1704893/sidebar-oops.html). Formulas are hidden behind the numbers, they are copied from cell to cell and one of them is different, and a range forgets its last row.

- ✦ **One formula for a column** [M]: it stands at the top in words, `price * count`, and cannot be different in row 17 unless that row says why. Trap: people know A1 and B2 from elsewhere; opening such a file has to work.
- ✦ **Every cell says why** [S]: the Calculator has the reasons and the second way already. A sheet shows both for the cell you point at.
- ✦ **A row that does not fit in** [S]: the sheet points at the one number that is a hundred times the others and asks.

**Tutorials.** At the first start of a tool a small window asks: do you want to be shown around, or see what is new? Zeflrur: "a simplified piece that unlocks more as you execute the steps, all of which is easily escapable".

- ✦ **Your own question, not a made-up one** [M], rarely done: the tour asks what you want to find out and uses that. When it ends, you have your answer and not an example to throw away. Trap: some questions are too hard for a first tour, so it says so and offers a near one.
- ✦ **The tool grows with you** [M]: the first step shows three controls. Each step adds one and says why it was hidden. "Show me everything" is always there. Trap: whoever comes back must not lose what they know, so it only happens in the tour.
- ✦ **What you never touched** [S]: PlayCED knows on this computer which parts you have not used. When one would have helped just now, the Textbook mentions it, once. Trap: never a pop-up.
- ✦ **Make a tour by doing** [M]: "Report a problem" can write down steps already. The same recorder makes a tour for somebody else: a teacher does it once, and the steps become "Show me" steps.
- A tour is a chapter of the Textbook with "Show me" steps, so its text stands once.

**Other tools, looked at before and not copied.** For each addition write down what people praise in such tools, what they curse, which problem lies under both, and how PlayCED solves that problem with what it has. That note belongs in this file before the first line of code.

**The note for Report, web, sheet and presentation (2026-12-27):**

| Kind of tool | Praised | Cursed | The problem under both | What PlayCED does |
|---|---|---|---|---|
| Mind maps (reviews on G2 and Capterra) | Thoughts are down at once, and you see all of them | Large maps get slow and hard to read, notes and exports cost extra, and the map ends as a picture nobody can use | The map is a dead end: whatever comes after has to be written again | The web is the work. Report, sheet and presentation are other ways to look at the same parts |
| Concept maps ([Novak and Cañas](http://cmap.ihmc.us/Publications/ResearchPapers/TheoryUnderlyingConceptMaps.pdf)) | The words on the lines make you say how two things belong together | They take longer | A line without a word hides that you do not know | A string takes words, and a rule makes a sentence of each. A string without words is allowed, "Check" only counts them |
| Presentations that fly through a map ([study of 2017](https://doi.org/10.1371/journal.pone.0178774), paid for by the maker of such a program) | The audience found them better organized and more persuasive | Some people get dizzy, and there was no sign that anybody remembered more | Movement shows where a thing belongs, and hurts as soon as it is only there to impress | The walk goes straight to its bubbles, slowly, with nothing that turns. "Less movement" lets it jump. Plain slides are one press away |
| Spreadsheets (Panko, above) | Everybody can begin, and it calculates at once | One cell in a column is different and nobody sees it | The formula hides behind the number | One formula for a column, in words, at its top. A row that differs has to say why |
| Word processors, and papers with numbers | It looks as it will be printed | Numbers copied by hand. A program that [works out the numbers of papers again](https://doi.org/10.3758/s13428-015-0664-2) found one that does not agree in half of the papers in psychology, and in one of eight it may change what was found | The number is a copy and does not know where it came from | A number in a text is a string to its calculation. When that changes, the text shows both |

**Built in 0.9.0.0** (contracts 70 and 71), all marked ✦ above and on trial until Zeflrur has looked: numbers that go stale, what was left out, who wrote this sentence, one work with many faces, one formula for a column, every cell says why, and a row that does not fit in. Not built: what would change my mind, the reader answers, a short and a long form of each text. "A recipe at the end" is there in its first form, as the list of files with their fingerprints.

**What came up while building it:**

- ✦ **Strings that carry a number** [M]: a string from one sheet to another could hand its total over, so "Costs" feeds "Can we pay it?". Trap: a ring of strings has no beginning, so it has to be found and shown, not worked out.
- ✦ **A web of webs** [S]: a bubble may be another work. The core of that one becomes a bubble here. Trap: two works that hold each other.
- ✦ **Ask the web** [S]: "Which bubbles say something and rest on nothing?" A bubble with a claim and no string to a sheet, a run or a source gets a quiet mark. Trap: an opinion needs no source, so it asks once.
- ✦ **The core is a packing too** [S]: "Put in order" could let PlayCED's own engine place the bubbles, with strings that pull. Today a rule puts branches around the middle, because it always gives the same picture and nobody has to wait.

## 24. Show it, do not hide it (2026-12-27, home screen, sounds and one menu)

Zeflrur: "Don't hide the actual addition of the module you clicked, and don't hide the thing you're hovering over or interacted with. Show it through harmless minimal animations, sounds and feedback." Wanted before 1.0 if possible (U.36 to U.38). Everything marked ✦ is Claude's and not yet approved.

**His words, as they were taken:**

| Word | What it becomes |
|---|---|
| The home screen shows what was added | The new circle appears, moves to its place and stays lit for a moment |
| It packs its way into the core, or moves on the outside | Two ways: the others get smaller, or keep their size and the new one goes to an outer ring |
| Drag it anywhere around the middle | Each circle can be taken and put down, also from the outer ring; the others move aside |
| Basic shapes, or a shape somebody designed | Hexagon, square, triangle, or any container or unit from Shapes |
| A glow like the middle | What the pointer or the keyboard is on grows a little or lights up |
| Set on the home screen's own page | One page with order, sizes, shapes, movement and sound |
| A sound system in the volume menu | Messages, mistakes, opening, closing, typing, calculating, and a way to hear the screen. Each has its own loudness |
| What all programs share | File, View, Help, export, the engine, what is open or connected: small lists that open from one bar, up or down, at the top, the bottom or a side |
| "PlayCED Module Faces, or anything" | The part called "Tools" can be renamed |
| Never quite gone | A hidden bar leaves small dots at the edge of the screen, for the basket and the tools |
| A clock that can be read | On an upright bar the time stands in short lines, not on its side |

**Built in 0.8.15.0 and 0.8.16.0:** the first seven lines, without the sound. The circles are a small packing of their own (`core/fdip_rings.js`), as the first thought below says.

**His words of the evening of 2026-12-27, as they were taken:**

| Word | What it became |
|---|---|
| "It should remain the same size" | Six around the middle, then the outer ring. At 1280 by 800, 16 circles have room before any gets smaller |
| "Size adjust to a given number per ring" | "So many on a ring", 3 to 12 |
| "Change background to be upload of picture", with a basic image processor | "Choose a picture", and a tool of its own for cutting and turning. The mini studio draws outlines and has no points to light or soften, so the tool is separate, and Report uses it as well |
| "Floating modules (note card, an analog clock, system running specs), whatever" | Cards. Each kind is a part, so "whatever" can be a file in `faces/own` |

**Thoughts on them:**

- ✦ **The home screen is a packing** [M], rarely done: the circles are placed by PlayCED's own engine. Drop one between two others and they are pushed close together again, by the way that already does it for a few circles (contract 63). So the first thing a person sees is what the program is about. Trap: nothing may jump far, or people lose their places.
- ✦ **Two ways that agree sound like one** [S], rarely done: an audit plays one note for each way. When they agree, the notes are the same. When they disagree, the two notes lie close beside each other and beat, which everybody hears, also without looking. Trap: never the only sign.
- ✦ **Sounds from formulas** [S]: every sound is a short formula the browser works out, not a file. Nothing is downloaded, the Calculator can show it, and a person can change it. Trap: phones allow sound only after the first touch.
- ✦ **Heard where it is** [S]: what lies on the left is heard on the left. For people who do not see the screen, the ring of circles becomes a ring of places. Trap: many devices have one speaker, so words come first.
- ✦ **Every sign has a twin** [S]: what is heard can also be seen, and what moves is also said. On a Deck or phone a short buzz can be the third.
- ✦ **One list of what can be done** [M]: each tool writes down once what it can do: its name, its key, where it belongs. The bar, the right-click menu, the search for commands, the keys and the Help all read that list (rule 17). Trap: a list that lies there and is not used by the tool itself grows old, so buttons read it too.
- ✦ **What just happened** [S]: press the glow, and it says in one sentence what changed and how to take it back.

**Limits that hold for all of it:** movement takes a third of a second at most and nobody has to wait for it. "Less movement" in the system switches it off. Sound is off until somebody turns it on, and never the only sign. A slow computer shows the end at once.

## 25. One system of cards (2026-12-28, to be brainstormed on)

Zeflrur: "All modules implemented in PlayCED should be based on one system of cards, no multiple paths just to execute one instance of desired work." And: "PlayCED should be a more unifying system. Little unnecessary repeats and expandable easily by recognizable, easy to understand and add to." Wanted before 1.0 (U.39 to U.45). Everything marked ✦ is Claude's and not yet approved.

**Approval status (2026-12-28):** Zeflrur reviewed Q8 and approved all items across sections `25`, `25.1`, `25.2`, and `25.3` (including every ✦ item not modified below) as written, with the desired changes and additions recorded in [25.4](#254-maintainer-approvals-desired-changes-principle-review-and-uiworkflow-brainstorm-2026-12-28). New ✦ brainstorm items and principle-review tradeoffs added in 25.4 were subsequently approved by Zeflrur later on 2026-12-28 (all six principle-review resolutions and all 13 new ✦ brainstorm items), along with follow-up decisions Q9–Q11.

**His words, as they were taken.** Whatever is wrong here, he corrects:

| Word | What it becomes |
|---|---|
| One system of cards | Every module is a card of the same make: a tool, a setting, a sound, a way to audit, a floating clock, a sweep. One list knows them all |
| No multiple paths | One way to run a card. Whoever wants the same work several times at once says so in the engine, and nowhere else |
| The blue middle is the main stay | It opens and spreads out: Engine, Settings, Find, and one button that puts all screens away. Settings hold about, time, looks and "Edit" of the home screen. All of these are cards too |
| The home screen with n dimensions | Its circles lie in a container with as many dimensions as you like. The first four are time, weight, energy and surrounding energy. A setting, not a must |
| Values in a container, made of editable, distinguishable and consistent makeup | A card carries its values with it. They can be read, changed and compared, and every place that shows a card reads the same ones |
| A question mark at the left | One round "?" at the left side holds About and Help, so the bar at the bottom gets shorter |
| The bottom bar of a phone is far too obtrusive | A handle that can be seen. Pull it up and it shows the basket, quick looks, about and help, bugs, and what is new, made small. What it holds is set in the settings of the home screen |
| The top bar only says PlayCED | One word. Pressing it opens About |
| A prompt that promotes the values but does not hold everything itself | The text for an AI helper says what PlayCED believes in. Names, shapes and examples are not written into it: the engine fills them in from its list at that moment. So the prompt does not get old, and a new feature does not need a new prompt |
| It does not decide whether a thing fits | Whether a card fits is checked by the engine, whoever wrote it and with whatever prompt |

**Where it stands today, counted on 2026-12-28.** At least 18 functions take something in: parts, plugins, menus, stages, shapes, solver modes, examples, energy terms, buttons, what is offered after a run, formulas, borders, ways to audit, ways to fill a space, parts of the Studio, windows, entries of the bar, floating cards. Each has a list of its own. There are four ways to run work: the loop of the main screen, `runPipeline`, the wheels (contract 51) and the backup engine. The word "card" means three things: a card on a wheel, a floating card, and a test card. The idea itself is old and approved: the Act card of 2026-12-21 (roadmap, "Pure representation principle") is this card, and it was only never made the one door.

**The card, as a proposal.** One page at most. Only what applies is filled in:

| Field | Says | Already there as |
|---|---|---|
| Who | A name that stays, a kind, a version, who made it, its license | `meta` of a plugin |
| Asks and gives | What goes in and comes out, with units | `reads` of a wheel card, settings as data (contract 20) |
| Does | Its steps, as formulas or as code | Steps (contract 60) |
| Needs | Other cards, by name | `needs`, `maybe` |
| May touch | Files, this computer, the internet, other cards. Nothing is handed over that does not stand here | New |
| Shows | Where it can be seen: a circle, a line in Settings, a sound, a window | `places`, rooms, the bar |
| Values | Time, weight, energy and what is around it, measured | Partly: `ops`, `print`, `used` |
| Checks | An example with its right answer, and a way back | Canary cases, test cards |

**The note on other tools, before the first line of code:**

| Kind of tool | Praised | Cursed | The problem under both | What PlayCED does |
|---|---|---|---|---|
| Programs that live from plugins, such as note tools | Everybody can add what is missing | A plugin may do everything the program may. One maker [says so openly](https://obsidian.md/help/plugin-security): rights cannot be limited reliably | Nobody can see what a part wants before it has it | The card says it first. Until the sealed room (K4) exists, the screen says "asked for, not enforced" |
| Menus that sort themselves by use | What you need is near | In a [study](https://www.cs.ubc.ca/labs/edapt/papers/findlater2004.pdf) a fixed menu was faster than one that changed by itself, and most people preferred the one they could change themselves | The hand remembers places | Circles never move by themselves. Values glow or change size, "Arrange now" moves them, and one press takes it back |
| Hidden menus | The screen is calm | In a [test with 179 people](https://www.nngroup.com/articles/hamburger-menus/) hidden navigation was used in 57% of cases on phones, and in 86% when a part of it stayed in sight | What cannot be seen is not there | The handle has a word on it and shows what waits behind it, such as one new thing |
| Sheets that are pulled up | They stay close to the thumb | The pull is mistaken for a gesture of the phone, and the handle is [easy to overlook](https://www.nngroup.com/articles/bottom-sheet/) | A gesture has no name | The handle is a button as well, stands above the edge of the phone, and the sheet has a "Close" and obeys Back |

**One card, one way (U.39):**

- ✦ **The number that may only fall** [S], rarely done: a test counts the lists that take something in and the ways to run work, today 18 and 4. A change may lower the number, never raise it. So the program becomes one system step by step, and nobody has to rewrite it in one night. Trap: a list must not be hidden to please the test, so it counts by reading the code.
- ✦ **We have this already** [M], rarely done: every rule is broken into plain steps, and the same step never stands twice (contract 60). So two cards can be compared by what they do and not by their names. Add one and PlayCED says: "This does the same as Count, except for the last step. Use that one, or keep both?" Trap: the same numbers can have another purpose, so it asks and never forbids.
- ✦ **Old doors stay open** [M]: `registerPart` and the others become thin doors into the one list, so no plugin breaks (principle 19). They leave with the next plugin API, not before.
- ✦ **The same bits, or it does not go in** [M]: the sweep of the main screen moves onto the wheels only when every golden record comes out equal in every bit. Until then the old loop is the reference and the new way is the second opinion, as in an audit. Trap: the slow part of a sweep is drawing, so the picture must not become a step of the work.
- ✦ **Rehearse it first** [M], rarely done: before a card goes in, it runs once on your own last question, beside the others. You see before and after: what changed, what it cost, what it asked for. "Keep it" or "Leave it". Trap: only a card without rights can be rehearsed safely, and even one that claims no rights can hang the tab without a step cap, so rehearsal needs a time and step limit and real isolation waits for K4.
- ✦ **What it asks for, as strings** [M]: a card hangs on strings to what it may touch, as in a web of Report. Cut a string and it no longer gets it; it says what it cannot do now. Trap: today a plugin runs in the page and could reach further. A string is a promise until K4 holds it, and the screen has to say so.

**The middle (U.40):**

- ✦ **Four around the point** [M]: press the middle, and the circles step back while Engine, Settings, Find and "Put all away" take their place. Press it again and everything is as before. Nothing opens a second bar.
- ✦ **Put all away, and all back** [S]: one press leaves the empty home screen, the next brings every pane back where it was, with what was typed. It puts away and never closes. It clears the screen visually; it is not a lock and does not wipe memory.
- ✦ **Find by what it does** [M]: type "half", "rows" or "how loud" and find tools, settings, texts and actions, because a card says in words what it gives. The answer can be used right there: a setting shows its switch in the list.
- ✦ **What differs from how it came** [S], rarely done: Settings can show only what you changed, with the old value beside it, the day, and one press back. The same list is a file: hand it over and another PlayCED looks like yours. Trap: names of places and files stay out of that file.
- ✦ **How many times** [S]: copies of a piece of work are set at one place, in the engine: how many wheels, how many at once, in which order. A tool only says what it wants.

**The home screen as a space (U.43):**

What the four values are. Each is measured, and what cannot be measured is not shown:

| Dimension | Measured as | Not to be confused with |
|---|---|---|
| Time | When you last used it, or how many steps it takes. You choose which | Seconds, which depend on the computer |
| Weight | How much hangs on it: files it made, cards that need it | Importance. Something light can matter |
| Energy | Steps it has worked, counted (contract 51) | Watts. A page in a browser cannot measure them |
| Surrounding energy | Steps of everything tied to it, and how busy the computer is (contract 69) | Its own share |

- ✦ **You choose what each value looks like** [M], rarely done: distance from the middle, size, glow, height. Three are seen at once. Any further dimension gets a slider, and pulling it walks through the space, as in Space when a box is cut open. Trap: more than three at once cannot be read, so it starts with one.
- ✦ **The home screen is a run** [L], rarely done: the circles become units, the window is the container, and their values are coordinates. So the home screen can be opened in Playcer, audited, saved, and laid out by a formula you built in the Studio. PlayCED then stands on what it does. Trap: a formula can put things where nobody finds them, so "Back to how it came" stays.
- ✦ **What belongs together comes together** [S]: tools you use one after the other get a string. After a while you see your own way of working as a web. "Arrange now" puts them side by side. Trap: that is a record of a person. It stays on this computer, can be erased, and is off until you switch it on.
- ✦ **Where did the work go?** [S], rarely done: the glow of all circles together is all PlayCED worked today. What the computer did besides is shown as the dark around them. Nobody has to guess whether PlayCED or something else is slow.
- ✦ **Any list can be this space** [M]: runs, files in Saved and plugins carry the same values. So the same view shows which run was costly and which file nothing hangs on any more. Trap: nothing is deleted because it is light.

**The question mark, the title and the sheet of a phone (U.41, U.42):**

- ✦ **Drag the "?" onto it** [S], rarely done: pull the question mark from the side onto anything, and it says what that is (contract 61). A phone has no right-click, so this is the first good way there. With the keyboard: "?" and then the thing. Trap: pressing it has to work as well.
- ✦ **One card, several doors** [S]: About can be reached from the title, from the "?" and from Settings. It stands once, and each door opens the same card. The door you came through is where you go back.
- ✦ **The handle says what waits** [S]: it stays calm when there is nothing, and carries one word when there is: "New", "Note", "Working". One pull shows the first row: basket, looks, help, bug, new. A second pull shows the rest.
- ✦ **You fill it yourself** [S]: the sheet is a small ring of cards, so "Edit" sets what it holds, as with the circles. Whatever is taken out is still found with Find.
- ✦ **Left hand, right hand** [S]: "?" and handle can change sides, for a thumb or for a Deck.

**A prompt with gaps (U.44):**

- ✦ **Values in words, everything else from the engine** [M], rarely done: the prompt has the principles and gaps such as "the cards that are most like it". When it is copied, the engine fills the gaps with names, fields, units and two real examples from the list. A test copies it and looks whether every name in it exists.
- ✦ **The answer comes back as a card** [M]: paste what the AI wrote, and PlayCED does not read the promises but the card: are the fields right, do the names exist, does the example give its right answer, do we have it already, what does it ask for? Each point gets a yes or a plain sentence that can be handed back to the AI.
- ✦ **It must work without a prompt** [S]: whoever writes a card by hand, or with no idea of the values, goes through the same gate. The values are kept by the gate. The prompt only makes it likelier to pass at the first try.
- ✦ **Which principle it touches** [S]: when a card is turned down, it says which principle and why, with the number from the list. So people learn the values from what happens, not from reading them.

**A small one that this day taught (U.45):** an update was unpacked one folder too deep, the old version started, and nothing said so.

- ✦ **Which PlayCED is this?** [S]: `python3 fdip_launcher.py --check` says the version, whether every file belongs to it, and whether a second PlayCED lies inside or beside this one. The launcher looks for the same at the start and offers the newer one. Trap: it never moves or deletes anything by itself.
- ✦ **One line to update** [S]: `python3 fdip_launcher.py --update FILE.zip` looks into the file first, finds the right folder however it was packed, rejects unsafe entries (`../`, absolute paths, symlinks, and oversized archives), updates only files from the release list, keeps `LICENSE` and everything of yours, and puts the old files into a backup so a failed update rolls back cleanly.

**Fought out.** The hardest thing somebody could say against each large idea, and what is left of it:

| Idea | The objection | What survives |
|---|---|---|
| One card for everything | A card that fits a sound, a sweep and a setting is so loose that it says nothing. Many programs broke on such a frame | Few fields that every card must have (`cardSchemaVersion: 1`, who, what it gives, what it may touch, one check). The rest belongs to its kind. When a kind needs a field that no other has, that field stays with the kind |
| One way to run work | The wheels were made for work of many steps. A click on a switch must not wait for a wheel | One door, not one speed. A card with a single step runs at once, through the same door, with the same record |
| The home screen has n dimensions | It looks clever and helps nobody find the Calculator | It starts switched off. It earns its place as a view of runs, files and plugins, where nobody knows the places by heart. The circles are only the example everybody sees |
| Energy as a dimension | Only cards on wheels count their steps today. The sweep of the main screen does not | The sweep learns to count when it moves over (U.39). Until then its circle has no value, and it says so instead of showing 0 |
| The card says what it may touch | Whoever lies about the rule also lies about the rights | The card asks, PlayCED hands out. What was not handed out is not there. That is true only in the sealed room, so for plugins of strangers it waits for K4 |
| We have this already | It will point out matches that mean nothing, and people will stop reading it | It speaks only when every step but one is equal, and once for each card |
| A prompt with gaps | AI helpers change, and a prompt that is good today is bad next year | The gate decides, not the prompt. That protects safety only for formula cards (`fdip-expr@1`); cards with JavaScript code still need review or K4 |

**One card, written out,** to see whether it can be read. Nothing here is built, and the names of the fields are open:

```
name     Half full
kind     look at a result
asks     covered (%), from the layout in front of you
does     covered < 50
gives    yes or no
needs    nothing
touches  nothing
shows    a line under the result
check    covered = 40 gives yes
```

That is a whole module. It can be made in Block-Math, by hand or by an AI, and it goes through the same gate each time.

**Safe because of its make, not because of trust:**

- ✦ **Values are measured, never claimed** [S]: a card cannot say how light, quick or often used it is. PlayCED fills in the values. So nobody can push a card to the front. Trap: before K4, a plugin runs in the page and could alter those numbers in memory; real enforcement waits for K4.
- ✦ **An update may not ask for more in silence** [S]: a new version that wants to touch something new waits, and the one line that differs is shown. Everything else goes in as usual.
- ✦ **No false names** [S]: a card from outside carries where it came from beside its name (namespace isolation, such as `plugin/<origin>/`), and one that looks like a name of PlayCED ("Playcer", "PIaycer") is stopped as a second warning. Trap: a name in another alphabet can look the same, so letter-shape checks help but are not the main defense.
- ✦ **Settings from somebody else cannot open a door** [S]: a file with looks and places changes looks and places. Rights are never in it, and what it left out is listed.
- ✦ **What would stop working?** [S], rarely done: before a card goes, PlayCED follows the strings and names what hangs on it. "Take it out" then says: "The report of the bees uses it. Its number stays, and can no longer be worked out again."

**What I would build first, and what I would drop.** Claude's suggestion:

1. First "Which PlayCED is this?", the number that may only fall, and the middle with "Put all away". They are small and can be seen the same day.
2. Then the card and the one door, kind by kind: settings and the bar, floating cards, menus, ways to audit, plugins, and the sweep last, because everything depends on its bits.
3. Drop, if something has to go: sides for the left hand, and the glow that adds up to all the work of a day. They are pleasant and nobody waits for them.

**Where these pull against each other:**

- One system and "nobody has to wait": the largest item stands first, so 1.0 comes later. That is the price for not writing sounds, tours and the middle twice (principle 38).
- One list of everything and security: whoever changes the list changes everything. So the list is guarded with a SHA-256 hash (`hashCanonical` in `core/fdip_kernel.js`, not `PLAYCED_WHEEL.print()`, which is only for comparing), and a changed built-in card is reported as today.
- Fewer things in sight and "show it, do not hide it" (principle 37): something may go behind a handle only when the handle says that it is there.

### 25.1 Open cards, a weight you can see, and one job through all tools (2026-12-28, later that night)

**His words, as they were taken.** He corrects what is wrong:

| Word | What it becomes |
|---|---|
| The one card system must not lose its modularity | Read as "must not rid itself of it". One make of card does not mean one block. Every kind has at least two examples, and one can take the place of the other |
| Other engines and compilers have the data at hand, to read, adjust, audit and see feedback | Every card can be opened, and has the same four sides: Read, Adjust, Audit, Feedback |
| Weight against the screen, like cracked glass | A way to show weight. The front is flat: shapes press their flat face against the glass, and each new one cracks its way in. Or they rest on the ground, or float |
| Shapes for three dimensions or more, as the type of screen changes | A shape is described once and has a form for each type of screen: flat, behind glass, in space, and a slice of something with more dimensions |
| Examples for each kind | The table of examples below. An example is part of a kind: without one it does not go in |
| The core can be clicked at the left side or wherever | The same blue core stands small at the edge of every tool. It opens the same engine settings, settings, about, help, basket and finder as the middle at home. It is one card shown in two places |
| A module added with "+" looks like the rest | It takes the shape, the material and the colors of those around it. In three dimensions the new one stands a little in front until it is used, and the others do not move because of it |
| Studio, Notes and Report, with a real piece of art | One example project that goes through all of them. He gives the piece when the tools are there |
| Preset slides and templates for an advertisement | Two new kinds in Report, made from that example |
| The framework, not all the uses | What has to be finished is the way to get anywhere with these values. An example proves the way, and does not have to cover every use |

**The note on other tools, before the first line of code:**

| Kind of tool | Praised | Cursed | The problem under both | What PlayCED does |
|---|---|---|---|---|
| The panel of a game engine | Change a number while it runs and see it at once | In one of them, what was changed while playing is [normally not kept](https://docs.unity3d.com/Packages/com.unity.cinemachine@2.6/manual/CinemachineSavingDuringPlay.html) | Trying out and working are two worlds | One world. A change while it runs is a step like any other: it stays, stands in the list, and can be taken back |
| [Compiler Explorer](https://godbolt.org) | What you write stands beside what the machine makes of it, matched by color | Only for code, and with everything at once | People want to see the way from one to the other | "Read" shows a rule and its steps side by side. Point at one and the other lights up. The steps are there (contract 60) |

**The four sides of an open card (U.39):**

| Side | Shows | Example with the card "Half full" |
|---|---|---|
| Read | What goes in, the rule, its steps, what comes out | covered 40, covered < 50, yes |
| Adjust | Every value that may change, with its limits and how it came | 50 becomes 60 |
| Audit | Its example, the second way, who made it, what it may touch | 40 gives yes, worked out in two ways |
| Feedback | What the last change did: before, after, cost | Before: 3 of 14 runs. Now: 5 of 14. 14 steps |

- ✦ **The swap test** [S], rarely done: a test takes one example of a kind out, puts the other in, and everything around has to go on. A kind with only one example fails. So modularity is not a promise but something that is measured with every change.
- ✦ **Feedback comes before "Keep"** [M]: while a value is dragged, the last result stands behind it as a shadow. You see what it was, not only what it is. Trap: with heavy work it says how long it takes and waits for a press (contract 59).
- ✦ **Cards are made of cards, down to a step** [M]: open a tool and see its cards, open a card and see its steps. The same four sides at every depth, and at the bottom a single operation. Trap: nobody wants to start at the bottom, so it opens where you pointed. For speed, step-level cards are an inspection view over `PLAYCED_STEPS`, never runtime wrapper objects inside hot loops.
- ✦ **The question goes backwards** [M], rarely done: press a result and ask "Which value would change this?". Each value is moved a little, as "What matters most" in the formula sheet does already, and the ones that matter light up. Everywhere, not only there.

**An example for each kind,** so that nobody has to guess what a kind is:

| Kind | First example | A second one that can take its place |
|---|---|---|
| Tool | Calculator | Formula sheet |
| Setting | Text size | Less movement |
| Look | Dark | High contrast |
| Sign | A short sound when a run is done | A glow for the same moment |
| Floating card | Clock with hands | Clock with numbers |
| Way to audit | Count points | Whole numbers only |
| Container | Circle | Sheet |
| Unit | Hexagon | One you drew |
| Rule that grows | Golden angle | Rows |
| How weight is shown | Glass | Ground |
| Type of screen | Flat | Space |
| Art tool | Brush | Lasso |
| Rule that writes | Summary | Sources |
| Project | Web | Advertisement |

**Weight you can see (U.46):**

| Shown as | What it looks like | When a card is heavier | Good for |
|---|---|---|---|
| Glass | Shapes press flat faces against the screen | Longer and more cracks around it | Few things, a strong picture |
| Ground | They lie on a floor that gives way | It sinks deeper | Comparing: the deepest is the heaviest |
| Floating | They hang free, the heavy ones draw the others nearer | Its neighbors come closer | What belongs together |
| Plain | A number beside the name | The number | Reading, and for people who see no picture |

- ✦ **The glass is the computer** [M], rarely done: how much the glass can carry is the memory that is free (contract 69). So a crack is not decoration: it says how much of what this computer can carry is in use, and by which card. Trap: a browser tells the memory of PlayCED only roughly, so the crack is as rough as the number, and says so.
- ✦ **It heals** [S]: put a card away and its cracks close. So "Put all away" shows a whole pane again, and anybody sees what it did.
- ✦ **The same weight, the same crack** [S]: a crack is drawn by a formula with a seed, so it looks the same after every start and can be built in Block-Math. Cracks follow the rule of the sweep: they never lie over a name.
- ✦ **The back of the glass** [M]: the front is flat. Turn the screen a little and see what lies behind it, how deep, and where a further dimension points. Flat, behind glass and in space are then one scene seen from three places, and not three programs.
- ✦ **One shape, one description** [M]: an outline with a depth is flat from the front and a body from the side. Bodies has it as the part "drawn" (contract 50). A shape that has no depth gets a thin one, as glass does.
- ✦ **Trap for all of them:** broken glass means "broken" to most people, and heavy is not wrong. So the cracks have no warning color, the first look says what they mean, and it starts as Plain.

**One job through all tools (U.47):**

The way, with a real piece of art that Zeflrur gives. Nobody makes one up for him:

| Step | Tool | What is made | What it proves |
|---|---|---|---|
| 1 | Studio | The piece, taken apart into layers: outline, colors, light | The art tools are cards like any other |
| 2 | Notes | Why this color, what it has to say, who made it | A note hangs on a layer and goes along |
| 3 | Report | Slides from a preset, and an advertisement from a template | A template is a file of data, and another picture fits in as well |
| 4 | Project page in the Studio | All of it on one page: layers, notes, slides, advertisement | One project, seen whole. Change the color once and look where it turns up |

- ✦ **A picture is a string, too** [M]: the advertisement does not copy the drawing, it is tied to it. When the drawing changes, the advertisement says "There is a newer one" and shows both, as with numbers. Nothing that was printed changes in silence.
- ✦ **Whose it is goes along** [S], rarely done: name and license hang on a piece, from the first layer to the last slide. The part "Sources" of a report fills itself from them, and a piece without a name is pointed at before it goes out.
- ✦ **An honest advertisement** [M], rarely done: every claim in a template is either tied to a number, tied to a source, or marked as an opinion. "Holds 104" knows its run. "The best" asks: says who? Trap: it asks and never forbids. An advertisement may be loud.
- ✦ **How it was made, by itself** [M]: the steps of the drawing are there, since each can be taken back. Choose five of them, and they are slides: from an empty page to the piece. People love to see that, and it costs nothing.
- ✦ **Leave the tools in** [M]: whoever gets the page can open a layer, change the color and see what happens, without the internet. So the infomercial explains by letting people do it.
- **The piece stays his.** It goes into the repository only when he says so, with his name and the license he chooses for it. The code is AGPL, and a picture does not have to be.

**What each of his values means in the framework.** A value without anything to hold it is only a word:

| Value | What holds it | Is it there? |
|---|---|---|
| Secure | A card gets only what it asked for and was given | Asked for in U.39, enforced with K4 |
| Transparent | Read: the rule and its steps | Steps are there (contract 60), not for every card |
| Respectful | Nothing leaves by itself, movement and sound can be switched off, no trick to make people press | Mostly there |
| Citing | Whose it is goes along with every piece | Numbers and methods, yes. Pictures, no |
| Analyzing | "Which value would change this?" | Only in the formula sheet |
| Reporting | Report, and "What was left out" | First step in 0.9.0.0 |
| Customizing | Adjust, and "What differs from how it came" | In pieces |
| Implementing | The gate for new cards, the swap test | Planned |
| Calculating | Two ways that share nothing | There (contract 65) |
| Creative | Art tools as cards, any shape | Shapes, yes. Art, begun |
| Fun | The Playground, glass that cracks, making things | Begun |
| Informing, as an infomercial does | An advertisement whose claims can be opened | Planned |

**Fought out:**

- "Glass that cracks is a toy." As decoration, yes. Tied to what the computer can carry it is an instrument that a child can read. If the number is too rough, it stays a look and nothing more is claimed.
- "Twelve values are too many to build." Right: so none of them is a feature of its own. Each is a side of the card or a question the gate asks. What cannot be put there is left out for now.
- "An art studio before 1.0 is far too much." It is. Only the art tools that the one piece needs come before 1.0; the rest of U.15 stays after it.
- "Slightly in front" and "nothing moves": the new card stands in front of the others, and none of them gives way. When it is used for the first time it steps back into the row.

### 25.2 Grounds that heal, a living dish, and frames for examples (2026-12-28, 02:36)

**His words, as they were taken.** He corrects what is wrong:

| Word | What it becomes |
|---|---|
| The ground would be like the glass, with a different kind of impact, viewed from above | All grounds are seen from above, as the glass is seen from the front. A card presses into the material it lies on. This takes the place of the floor seen from the side in 25.1 |
| Impacts make a divot in wet, shallow water or material | Sand under shallow water: a hollow with a rim, and a ring that runs outwards |
| A self-healing map | Read so: one map of heights over the whole window, which goes back to rest by itself when nothing presses on it |
| It washes away after it is removed | The hollow stays for a while when a card is put away, then the water smooths it |
| In a field, dirt turns back to grass | Bare earth under a card, and grass that grows in from the edge afterwards |
| Other kinds of energy freeze, burn or shock | Energy has its own marks, apart from weight |
| Settings have impacts, with added circle modules, notifications, descriptions, pinned things | Whatever lies on the home screen leaves a mark in the same material: circles, cards, messages, pins. Each takes only its own amount |
| A cell in a petri dish, in three dimensions | One more preset. The core is the nucleus, the circles lie in the cell |
| The layout does not adjust by itself, but there are alive motions when you interact | Places stay. What is touched bends, sways or leans, and comes to rest. All presets have this and follow the same design |
| "I will need access to the tools in PlayCED to develop the artwork" | He makes the piece in PlayCED. So the art tools come before the piece, and the piece tests them |
| The main project type symbol, and placeholders of tool functions | The project page begins with the sign of its kind. Below it every tool has a frame |
| A slide that changes the visual examples to user examples, when selected, highlighted or hovered over | Each frame holds two pictures: the example that came with PlayCED, and one of a person. Pointing at it, choosing it or going there by keyboard changes from one to the other. His art is the first, and others can add theirs |

**One map under all of them.** ✦ The presets are not five programs. They are one map of small squares with three numbers in each, and a preset only says how these behave:

| Number | What changes it | Rest |
|---|---|---|
| Height | Weight presses it down, and what is pressed out makes the rim | It flows back |
| Growth | A card covers it, and it fades | It grows in from the edge |
| Energy | Work warms it, sleep cools it | It spreads and fades |

| Preset | Seen from | Weight shows as | After it is put away | When you touch it |
|---|---|---|---|---|
| Glass | The front | Cracks | They close | The pane rings, once |
| Sand under water | Above | A hollow with a rim | The water smooths it | A ring runs out |
| Field | Above | Bare, trodden earth | Grass grows in from the edge | The blades lean away |
| Cell in a dish | Above and a little from the side | It sinks into the cell, and the skin around it bulges | The cell closes round | It leans to the finger and sways back |
| Plain | Nowhere | A number | Nothing | Nothing |

- ✦ **What is pressed out is not lost** [S], rarely done: the sand of a hollow lies in its rim, grain for grain. So the map can be audited: added up, it is always the same. A look that keeps a law can be checked, as a layout can.
- ✦ **The trace is the way back** [M], rarely done: a hollow that has not healed shows what lay there a moment ago. Press it and the card comes back to its place. So healing is the time in which something can be taken back, and everybody sees how much of it is left. Trap: the list of steps still holds longer, and says so.
- ✦ **Yesterday can be seen** [S]: where much work was done, the grass is thinner in the evening. Trap: that tells other people what somebody did. It is off at first, stays on this computer, and one press lets the grass grow.
- ✦ **A material is a file** [S]: name, how deep for which weight, how fast it heals, color by name, what a touch does. Each of these is a formula that Block-Math opens. So people can make snow, clay or felt without a program.

**Energy has marks of its own.** Each stands for something that is measured, or it is not shown:

| Mark | Means | Beside it, for people who do not see it |
|---|---|---|
| Burning, a warm glow | Works hard at this moment | "Working", with the steps |
| Frozen, a pale rim | Asleep: paused, or put off | "Asleep since 02:10" |
| A shock, one spark | Something wants you: done, or failed | The message itself |

- ✦ **Weight and energy never share a sign** [S]: a heavy card can sleep and a light one can burn. Height is weight, color is energy, so both can be read at once.
- ✦ **A spark comes once** [S]: it does not blink. Flashing can bring on seizures, and [the rule for web pages](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html) sets a limit of three in a second. PlayCED stays at one, and then the pin stands still.
- ✦ **No fire for a fault** [S]: burning says "busy" and not "broken". A fault is a spark with words. Trap: people read red as danger, so the glow is a warm yellow.

**The cell, thought further:**

- ✦ **It divides when you want copies** [M], rarely done: how many times a piece of work runs is set in the engine (U.39). In the dish you see it: the cell divides into three, they work, and they join again with one result. The hardest idea of the engine becomes something a child has seen before.
- ✦ **The microscope is the open card** [M]: come nearer and a circle shows its parts, nearer still its steps. The four sides of 25.1 are the same path, once as words and once as a picture.
- ✦ **The dish is the computer** [S]: its size is the free memory, as the strength of the glass is. When the cell fills the dish, it is full.

**Alive, but still:**

- ✦ **Nothing moves until it is touched** [S]: then it moves for a second at most and comes to rest. At rest the page draws nothing at all, and a test counts that. So a living home screen costs a Deck no battery. Trap: a dish that never moves looks dead, so "always a little alive" is a switch, off at first.
- ✦ **The picture bends, the button does not** [S], rarely done: the place that can be pressed stays exactly where it was. Whoever aims at a swaying circle hits it.
- ✦ **Eight questions for every preset** [S]: what is it made of, from where is it seen, how does weight look, how does energy look, how does it heal, what does a touch do, how does it sound, and how does it look with "Less movement"? A preset that leaves one open does not go in. That is how all of them follow one design.

**Frames for examples (U.47):**

- ✦ **An example is a file, not a picture** [S], rarely done: press it and it opens in its tool, so it can be taken apart. It goes through the same gate as a card.
- ✦ **Whose it is stands on it** [S]: "Example by PlayCED" or "By Zeflrur". Nothing of a person gets into a frame unless they put it there.
- ✦ **It changes when you ask, never by itself** [S]: no show that runs on. A phone has no pointer that hovers, so there a press or a swipe changes it, and two dots say that there are two.
- ✦ **An empty frame is honest** [S]: a tool that does not exist yet has a dashed frame, like the Classroom, with one sentence on what it will do. No picture pretends that it works.
- ✦ **Yours, beside mine** [M]: a slider between the two pictures shows the same tool in two hands. That teaches more than any text.

**What his piece can use today, and what is missing (U.48):**

| Art tool | Today | Missing |
|---|---|---|
| Outlines, freehand, ready-made shapes, by a formula | Studio, Shapes | Several outlines in one picture, each with a color |
| Brush | Paints areas to keep free | Paint with a color, a width and an edge |
| Lasso and select | For corners and areas | For what was painted |
| A photo below, to draw over | Traces one shape | Stays there as a layer |
| Cut, turn, light, color, softness | The picture tool | As a layer that can be changed later |
| Layers | None | Order, names, hide, how strong |
| Rub out, one step back | In each window by itself | One way for all of them |
| Giving it away | SVG and DXF for cutting | A picture with a clear ground, and the piece itself with its layers |

The first step is the smallest set that can make a picture: layers, a brush with color, shapes with color, rub out, a photo below, and a file that keeps all of it. With that he can begin, and what he misses while he works decides what comes next.

**Fought out:**

- "Five moving grounds for a program about packing?" They are one map with five small files. If they cannot be made that way, only glass and sand stay.
- "Sand in rows of squares looks like squares." The map is worked out coarsely and drawn smoothly. If it still costs more than a few thousandths of a second at a touch, it gets coarser, and never slower.
- "He cannot make art with six tools." Perhaps not the piece he has in mind. That is the point of the test: the list of what is missing then comes from work and not from guessing.

### 25.3 The other side of the Playground (2026-12-28, 03:03)

Zeflrur asked how the smallest container grows with every circle, and whether that is like the way prime numbers change. The answer became an idea, and he wants it "kept separate to the games but more experiment/idea showcase side of playground".

| Word | What it becomes |
|---|---|
| Separate from the games | The Playground has two sides: "Games" and "Ideas". Ideas has no stars, no opponent and nothing to win |
| Experiment, idea showcase | A page asks one question, has something to move, and says what is known, what was only measured, and what nobody knows |

**The first page: "Do circles grow like primes?"** Worked out on 2026-12-28 from the best known sizes in `data/circles_in_circle.json`, 1 to 100 circles:

| | Circles in a container | Prime numbers |
|---|---|---|
| Trend | The diameter is about 1.11 times the root of the count, near 100 | The n-th prime is about n times ln(n) |
| One step | 0.31 on average up to 10 circles, 0.06 from 60 to 100: it shrinks | It grows slowly |
| Smallest step | 0, from 6 to 7 and from 18 to 19 | Never 0 |
| Why it is uneven | Geometry | What divides what |

**The unit is 1** (Zeflrur, 2026-12-28, 03:06). One circle is 1 across, and everything else is counted in it; prime numbers are counted in ones as well. So the table above holds for a circle of any size: a coin of 24 mm makes every length 24 times as long. The page has a switch for a radius of 1 instead:

| Circles | Container across, circle 1 across | Container across, circle with radius 1 |
|---|---|---|
| 1 | 1 | 2 |
| 7 | 3 | 6 |
| 19 | 4.864 | 9.727 |
| 37 | 6.759 | 13.518 |
| 100 | 11.082 | 22.164 |

With a radius of 1 every length doubles, the steps too, and the radius of the container is the middle column. The trend, the places where a step is 0 and the correlation stay as they are.

**The container as 1** (wished by Zeflrur a few minutes later): the container is 1 across, and every size is a share of it.

| Circles | One circle is | They cover |
|---|---|---|
| 1 | 1.0000 | 100% |
| 2 | 0.5000 | 50.0% |
| 7 | 0.3333 | 77.8% |
| 19 | 0.2056 | 80.3% |
| 37 | 0.1480 | 81.0% |
| 100 | 0.0902 | 81.4% |

One circle is then about 0.90 divided by the root of the count, near 100. From 6 to 7 and from 18 to 19 it does not get smaller at all. (As n grows without limit, the diameter approaches 1.050 times √n and the share approaches 0.952 divided by √n.)

Two readings of his words were written down that night: one circle as 1 (the table before this one) and the container as 1 (this table). They are one number and its inverse, so the ranking is reversed and nonlinear changes slightly shift Pearson correlations (0.04 vs 0.06 below). The page has one switch with three places: circle 1 across, circle of radius 1, container 1 across. Which one it opens with is his choice.

What is left of both after taking away a short moving-average trend has a correlation near 0 (about 0.04 with circle = 1, 0.06 with container = 1), so nothing to speak of. (In `fake_primes_hunt.py`, moving-average windows of 3 and 6 give 0.048 and 0.007 for `R` vs `p_n`, whereas a quadratic fit in ln n leaves 0.900 because it does not remove the smooth curve difference.) The answer is "alike to look at, not related". There is a true link one door further: in a honeycomb the squared distances are the numbers a² + ab + b², and a prime is among them only when it is 3 or leaves 1 when divided by 3 (Eisenstein integers, SOURCES.md).

- ✦ **Alike, or related?** [M], rarely done: every page of this kind ends with the same test. Two rows of numbers lie over each other, a switch takes the trend away, and what remains says whether there is anything. So people learn to doubt a likeness, their own as well. Trap: a correlation near 0 does not prove that there is no link, and the page says that.
- ✦ **Fake primes** [S], rarely done: Zeflrur asked to try every function until the likeness grows. Done on 2026-12-28: 4,158 ways (11 rows of circles, 9 of primes, a shift of up to 3, two kinds of correlation, the trend taken away in three ways). The strongest (`|r|`) gave 0.91. Then the same hunt ran 200 times with made-up primes, where each number is "prime" with the chance 1/ln n: they reached 0.87 in the middle, and 7 in 100 beat the real ones. The strongest (`|r|`) way found on circles 1 to 50 gave -0.83 there and -0.26 on 51 to 100. So searching finds a high number every time, and only a test like this shows whether it means anything. The page gets a button that does it. Without taking the trend away it is worse: any two rows that grow match perfectly, real primes and fake ones alike.
- ✦ **Guess before you look** [S]: draw the next steps by hand, then uncover them. The gap at 7 surprises everybody.
- ✦ **What nobody knows** [S]: each page names one open question and says it is open. Here: how far the count of honeycomb points in a circle can be from its trend.
- ✦ **Your question becomes a page** [M]: two rows, from a sheet or a formula, are enough. A page is a card and a file, so it can be handed on, and it begins with whose question it was.
- ✦ **Into a report** [S]: the page goes along with its numbers, as a run does.

**Three more questions of 03:19, worked out the same night.** Every theorem row below now has a line in `SOURCES.md` and `data/citations.json` (principle 13).

*The line, with fillers as a unit.* Zeflrur: a small filler is a unit too, say 1/10 of a unit across, so 1/100 of its area, and the straight line that the cover draws towards the ideal should be recognized.

| Measured on the best known layouts, 10 to 100 circles | Result |
|---|---|
| A straight line in 1/√n | cover = 0.858 - 0.458/√n, fits with R² 0.875 |
| The same line, made to end at the honeycomb, 90.69% | Fits worse, uncentered R² 0.493 (0.532 if residuals are centered, removing bias). Up to 100 circles the edge still bends it |
| Above the line, in whole circles | 85: 1.5 more than the line expects, 55: 1.3, 37: 1.2, 19: 1.2, 61: 1.0 |
| Below it | 22, 41, 42, 92: half a circle fewer |
| Fillers of 1/10 across in the honeycomb | Three fit into every hollow, 0.103 apart where 0.1 is needed (circle diameter 1; 0.206 vs 0.2 if radius 1). The cover rises from 90.69% to at least 96.13% |

- ✦ **The line is a yardstick** [S]: a result is shown against the line for its number, as "1.2 circles more than the line" or "half a circle fewer". With fillers it counts n + fillers/100, in whole units. The line is measured and says so; it is no law.
- ✦ **The counts above the line are honeycomb counts** [S]: 19, 37 and 61 are hexagons around one circle. The page lets you find that before it says so.
- ✦ **A line for every filler size** [M]: the engine fills the hollows at 1/10, 1/5 and more, and each size gets its own line and its own end. Where three fit and where two fit is a step, not a slope.

*Primes in space.* Which primes appear as squared distances between the middles in each packing, worked out up to 200. The rules behind them are classical theorems (listed in `SOURCES.md`):

| Packing | Primes that appear | Missing |
|---|---|---|
| Square grid, flat | 2, and those that leave 1 divided by 4 (SOURCES.md: Fermat) | 3, 7, 11, 19, 23... |
| Honeycomb, flat | 3, and those that leave 1 divided by 3 (SOURCES.md: Eisenstein) | 2, 5, 11, 17, 23... |
| Cubes, in space | All but those that leave 7 divided by 8 (SOURCES.md: Legendre) | 7, 23, 31, 47... |
| Balls in an orange stack (FCC), distance of neighbors 1 | Every prime up to 200 | None. Its gaps are 14, 30, 46, 56... and no prime is among them |
| Four dimensions, a square grid | Every whole number (SOURCES.md: Lagrange) | None |

- A report on all of this, with the theorems and their sources, was written on 2026-12-28 and copied into the repository: [Primes and packings: what the numbers show](docs/primes_and_packings_report.md). The result in short: every row of the table is a known theorem (Fermat, the Eisenstein integers, Legendre, Lagrange), so the link is real but not new. What PlayCED adds is seeing them side by side, in packings people build.
- ✦ **The sieve of dimensions** [M], rarely done: a page shows the primes as dots, and a switch goes from the square grid to the honeycomb, the cube, FCC and four dimensions. Each step lets more primes through, and the FCC ball packing of space lets all of them through. (HCP also fills 74.05% of space, but has non-integer squared distances such as 8/3.) That is the true link between packing and primes that the hunt above did not find.

*From lines to planes to space.* Each best packing is the one below it, stacked into its own hollows. Worked out from the spacing of the layers:

| Dimension | Made of | Layers apart | Filled | Proven? |
|---|---|---|---|---|
| 1 | A row | 1 | 100% | Yes |
| 2 | Rows in the gaps of the row below | 0.866 | 90.69% | Yes (SOURCES.md: Thue, Fejes Tóth) |
| 3 | Honeycomb layers in the hollows | 0.816 | 74.05% | Yes (SOURCES.md: Hales) |
| 4 | Layers of 3 in the shallow hollows | 0.791 | 55.17% | The rule breaks here |
| 4 | Layers of 3 in the deep hollows (D4) | 0.707 | 61.69% | Best known; best of the regular ones (SOURCES.md: Korkine and Zolotarev) |

- ✦ **Where the rule breaks** [M], rarely done: up to three dimensions "put the next layer into the hollows" gives the best. In four it does not: the deep hollows win, by 61.69% against 55.17%. A page can let people stack layer by layer and feel it break at four. Trap: a page about four dimensions cannot show them, so it shows the numbers and one slice at a time, as Space does with a cut.
- ✦ **Rods are not balls** [S]: parallel rods in space fill as much as circles in the plane, 90.69%, because every cut is the flat packing. Lines in space pack better than balls. So "made of lines" and "made of balls" are two different questions, and the page asks both.

### 25.4 Maintainer approvals, desired changes, principle review, and UI/workflow brainstorm (2026-12-28)

**Approved as written (Sections 25 to 25.3):** On 2026-12-28, Zeflrur answered Q6 and Q8 (skipping Q7 for now) and confirmed that every item not modified below across `25` (U.39 to U.45), `25.1` (open four-side cards, swap test, visible weight, one job through all tools), `25.2` (healing grounds, living dish, example frames, Art Studio first step), and `25.3` (Ideas side of Playground) — including all items marked ✦ — is approved as described.

**Maintainer changes and additions (Q6 and Q8):**

| Area | Decision (2026-12-28) | Affects |
|---|---|---|
| Core UI before examples (Q6) | Polish core UI consistency before building additional Report or Studio project examples | U.33, U.47, U.48 |
| Art Studio merged into Studio (Q6) | Treat Art Studio as another Studio mode and unify shared tool utilities, placement, layers, palette, and undo/steps with PlayCED Shapes for one consistent Studio experience | U.15, U.48, `faces/home.json` |
| Switchable room views and Recent Works (Q6) | Default room choosers to the Playcer/Report project-picker layout. Make Studio's circle/bubble branch view (`branches`) an optional display mode for any room's subsets or project types. Show Recent Works just below the distilled project types inside the user's chosen Home container shape (editable through system-wide modularity). Keep distilled project/module types directly selectable (as in Playground and Studio) as well as inside the project view | U.27, U.33, U.36, U.40 |
| Movable `?` anchor (Q8) | Users may place `?` wherever they prefer; default position is top-left of the sidebar alongside Basket and Home | U.40, U.41 |
| Card variant tree to one base card (Q8) | One card system must not eliminate multiple pathways linking to the same card. Variants, doors, and act-cards form a traceable tree that resolves to one canonical base card to cut redundancy while preserving reachability | U.39 |
| Optimal 2D face for N-D Home containers (Q8) | Home shapes and variables may be 2D and higher (keeping VR/AR architectural bones), while 2D screens always project and present the optimal flat face/plane facing the user for maximum readability | U.43, U.46 |
| Top bar and unified Wide/Slim layer system (Q8) | Wide-screen top bar (`PlayCED`) and corners hold About, Citations, and Help. Everything else in bottom/side bars lives in a slightly visible consistent bottom bar or tap-toggle bottom-side handle (avoiding iOS swipe-up conflicts) with full desktop capability parity. Wide and slim windows share the same named layer hierarchy so Help steps stay unified across PC and mobile | U.40, U.41, U.42 |
| AI prompt audit, multi-session handoff, combiner, and proof (Q8) | Periodically audit the implementation prompt so it stays effective without drifting stale. Encourage multi-session chunked outputs ("say continue") with standardized auto-handoff packets, an in-house standardized step combiner, and Sandbox preview plus independent test proof so users with limited AI models can verify correctness | U.44, K4 |
| Modular card auditors (Q8) | Because cards and modules are changeable, users may author custom card auditors rather than treating the built-in auditor as the sole judge | U.39, U.44, Contract 65 |

**Principle review and tradeoffs (checked against [docs/PRINCIPLES.md](docs/PRINCIPLES.md)):**

| Decision | Principles checked | Honest tension | Resolution (approved 2026-12-28) |
|---|---|---|---|
| Merge Art Studio with Shapes | 17 (one place), 7 (audit), 12 (how close to wrong), 13 (real numbers) | Combining exact CAD/cut geometry (`fdip_board.js`, `fdip_cut.js`) with illustrative paint/photo layers (`fdip_art.js`) into one data model risks blurring kerf-accurate contours with freehand pixels | Unify the Studio shell, layers panel, token swatches, step strip, and file chrome; keep CAD/cut vectors and illustrative paint as distinct typed layer kinds linked via hash-tracked reference layers |
| Movable `?` beside Basket and Home | 30 (accessibility), 31 (button twin) | Free dragging of `?` can collide with drag-the-`?`-to-inspect on touch devices and small screens | Normal drag (or click `?` then click target) always inspects any control. Repositioning `?` happens only inside Edit layout mode so the two gestures never conflict |
| Card variant tree to one base card | 39 (one card, one way), 8 (nothing in secret), 14 (readable code) | Deep variant chains hide what actually executes when someone opens a card | Cap effective indirection visually: Read and Adjust always flatten any door/variant to `(baseCard, explicitOverrides)`. Distinct behavior becomes a sibling card checked by the swap test, never a hidden override chain |
| Full mobile parity via shared layers | 18 (short first), 30 (touch and readability) | Showing every desktop control expanded at once overwhelms a `390×844` phone screen | Keep identical named layers and full capabilities on wide and slim windows, but default secondary controls inside collapsed layer summaries with 44 px coarse-pointer targets enforced by mobile overflow tests |
| Multi-session AI combiner and prompt freshness | 29 (sealed room), 17 (one source), 35 (periodic audit) | Splitting an AI change across chunks lets malicious or buggy payloads slip past per-chunk checks ("split-payload smuggling"), and hand-written prompts rot quickly | Treat assembled multi-chunk output as zero-trust from scratch: scan, verify, and run only the final assembled artifact inside Sandbox/K4. Split the prompt into a short, periodically audited Values and Handoff Protocol header plus live engine-injected facts from `PLAYCED_CARD.buildPrompt()` |
| Modular card auditors | 16 (swappable parts), 29 (sealed room), 7 (nobody right by default), 27 (human last word) | If every check is swappable, a broken or hostile plugin auditor could waive XSS, undeclared `touches`, or broken SHA-256 hashes | Use a **Two-Tier Card Audit Stack**: (1) a non-bypassable Core Safety Floor (schema, namespace isolation, XSS escaping, declared `touches`, SHA-256 integrity — analogous to `core/` in Tier F rule 5), plus (2) swappable, stackable Domain/Policy Card Auditors tagged by origin (`builtin` or `plugin:<name>`). Disagreements follow rule 7; non-security overrides record a rule 27 reason |

**Brainstorm to round out standalone pieces (✦ proposals, approved by Zeflrur on 2026-12-28):**

*Unified Studio and switchable room views:*

- ✦ **One Room Spec, Two Views** [M]: define every room's distilled project types, modes, and recent items once in data (`faces/home.json` plus Saved index). A single view switch flips between the default Playcer/Report picker list and Studio's radial circle/bubble branch map for any room — never two separate registries. Trap: users can lose track of where items sit when flipping views, so the selected type stays highlighted across both views.
- ✦ **Recent Works in Your Chosen Shape** [S], rarely done: directly beneath the distilled project types inside the user's chosen Home container shape (circle, hexagon, square, triangle, or custom outline), show recent works from that room. Dragging a recent work onto a project type offers "Start a new work from this" (cloning structure without overwriting the original). Trap: an empty room must stay calm with a one-line prompt rather than blank placeholder cards.
- ✦ **Shared Studio Spine and Live Reference Layer** [M]: extract the common Studio shell (left tool rail, layers drawer, token swatch bar, step scrubber, provenance strip, export/Report handoff) shared by Shapes, Art Studio, and later Bodies/Blocks. Add a read-only, hash-tracked CAD reference layer so Art Studio can paint over an exact Shapes outline and flag when the outline changes without silently mutating cut paths.

*Card variant tree and traceability:*

- ✦ **Card Lineage Breadcrumb and Diff Pill** [S], rarely done: every open variant or door shows `Base -> Variant -> Here` at the top of Read, with a compact pill listing only the fields that differ from its base card (for example, `adjusted: defaultRadius, label`). Press any ancestor to jump straight up to the shared source.
- ✦ **Dead-Door and Duplicate-Logic Detector** [S]: extend `tools/count_paths.py` and `PLAYCED_CARD` checks to flag orphan variants with zero callers, cycles in base-card links, and two sibling variants that carry identical overrides so redundancy surfaces automatically during audits.

*Optimal 2D face projection (N-D with VR/AR bones):*

- ✦ **Face-First Projector Contract** [M], rarely done: separate a Home container's N-D state (`coords`, `orientation`, `shape`) from its view projector. Today's default projector selects the flat 2D face/plane with the highest readability score (largest projected area, fewest label collisions, upright text) facing the viewer — while keeping a clean `projector` interface so future VR/AR scenes swap in a 3D/spatial projector without changing card or container data.
- ✦ **Dimension Slice Indicator and "Why Is It Here?"** [S]: whenever a 2D face projects higher-dimensional variables, show which two axes lie flat and put sliders on the remaining axes; clicking a container's edge explains in one line why that face was chosen (for example, "Face XY shown: 0 overlaps, largest width").

*Wide/Slim responsive chrome layers:*

- ✦ **Named UI Layers Manifest** [M]: define one canonical ordered list of UI layer names (for example: `Identity`, `Help & Context`, `Navigation & Basket`, `Active Tool`, `Adjust & Audit`, `System & Status`) in data. Wide screens map layers onto the top corners, left sidebar anchor, and tool frame; slim screens map the exact same layer names into the calm top bar and tap-toggle bottom-side handle (no swipe-up gesture fighting iOS). Trap: custom layer rearrangements stay inside Edit mode and keep a one-press "Reset chrome".
- ✦ **Viewport-Agnostic Help and Walkthroughs** [S], rarely done: Textbook "Show me" steps and `PLAYCED_HELP` target semantic layer and card IDs (for example, `layer:identity/citations`, `card:home.basket`) instead of pixel positions or desktop-only phrases, so one help chapter works accurately on both Steam Deck/PC and `390×844` mobile screens.

*Multi-session AI handoff, combiner, and prompt freshness:*

- ✦ **Standardized Chunk and Handoff Envelope (`playced.handoff@1`)** [M], rarely done: when a task is too big for one AI reply, the prompt asks the model to emit numbered chunks plus a tiny structured handoff block (done, remaining, touched files, expected hashes, test assertion, "say continue"). An in-house combiner stores chunks in Saved, verifies sequence order and hashes, previews the merged diff, and refuses missing/out-of-order chunks.
- ✦ **Zero-Trust Final Assembly and Dual-Mode Proof** [M]: before activating any combined card or patch, run static scan + Core Safety Floor + independent test card inside Sandbox/K4 on the fully assembled output only — never trusting per-chunk claims. Show a side-by-side "Preview / What changed / Independent test result" sheet so users with smaller AI models can verify correctness without reading every line of code.
- ✦ **Prompt Freshness Audit** [S]: record `promptVersion`, `promptAuditedAt`, and live registry hash in `PLAYCED_CARD.buildPrompt()`. Have a test assert that every symbol, field, and example mentioned in the prompt still exists in the repo, and flag when the static Values header has gone past its audit cadence so prompt drift becomes visible and scheduled.

*Two-tier card auditing:*

- ✦ **Card Audit Stack** [M]: mirror `PLAYCED_AUDIT` (Contract 65) at the card level. Tier 1 (Core Safety Floor) runs unconditionally and cannot be disabled by a plugin; Tier 2 accepts pluggable Domain/Policy Card Auditors (style, accessibility, math bounds, project conventions, license tags), each tagged `builtin` or `plugin:<name>` with its own 4-side card, logged in Saved, and supporting Rule 7 disagreement warnings plus Rule 27 reasoned overrides for non-safety policies.

**Follow-up decisions (Q9–Q11, 2026-12-28):**

- **Q9 (`?engine=v1`):** Drop `?engine=v1` before 1.0 once the unified card path produces identical bits.
- **Q10 (U.47/U.48 personal artwork direction):** Atmospheric painting showing many tool types creating vibe and room/depth from a flat sheet, paired with an ad using large color sections, poppy bold titles with thin text, and abstract eye-attractors/movers/journeys. Guides Art Studio's soft/wash brushes, perspective room guides, color bands, sweeping arcs, and bold/thin type tools; personal art stays Zeflrur's until added.
- **Q11 (U.49 Ideas default unit):** Keep both circle=1 and container=1 (plus radius=1) on the three-way switch; open with circle=1 across and remember the chosen option.

### 25.5. Module circles, studio project symbols, and Home vs Programs (2026-12-29)

Clarifications and usability upgrades shipped in `0.9.2.0` after testing `v0.9.1.6-audit-hardening`:

- **Studio and multi-mode room symbols:** Every card inside the room picker (`Studio`, `Playcer`, `Calculator`, `Playground`) displays a crisp inline geometric SVG symbol matching Report's `#kinds` icons (`core/fdip_desk.js`), plus short label and description, so modes are scannable at a glance without hunting through text.
- **"Circles" view renamed to "Radial":** The optional room view toggle previously labeled `"Circles"` is now `"Radial"` (preserving the internal `"bubbles"` value and `#roomView-bubbles` ID for saved preferences). This avoids confusing the room cluster layout with the Home screen's own circles or with user-created Module Circles.
- **Module circles (U.50):** User-creatable branching circles (`mod-*`), absent and empty at startup so new installs stay calm. Created from `+` or `Edit`, each Module Circle holds up to 12 items mixing complete faces/rooms, modes, saved files, saved projects, or card adjusters, launches into satellite circles around the hub, registers as a `local/module.<id>` card in `Ctrl+K`, and exports/imports cleanly as `playced.module` JSON with strict path-traversal and control-character rejection.
- **Home (minimize) vs Programs (overlay):** A primary blue `Home` circle (`#homeMin`) sits directly above `Programs` (renamed from `#dock`'s old `"Home"` label) in the sidebar. `Home` minimizes open panes cleanly back to the Home screen while keeping iframes alive and showing a `#minBar` with `Resume`; `Programs` opens the tool overlay over active panes so a second tool can be launched side by side.

### 25.6. Canvas-first Art Studio, tone curves, niche tool rail, and prompt ledger (2026-12-30)

Built in `0.9.3.0` after testing `v0.9.2.0` on the Steam Deck:

- **Studio-style workspace:** Art Studio adopts Shapes Studio's left vertical tool rail so the canvas stays primary. Exports, guides, zoom, layout toggles, and niche tools live in a slim top dropdown bar (`File`, `Edit`, `View`, `More Tools`, `Window`).
- **Contextual Tool Options (not a collapsed dock):** selecting a tool opens its own options pane on the right with **Pin**, **Float** (draggable), and **Close**, paired slider + number inputs, and an editable 8×8 custom pattern grid.
- **Full creator toolkit (13 `art_tool` cards):** adds **Pen** (cubic Bezier vector curves), **Lasso** (freehand/rect/ellipse clip, fill, erase inside, invert, to-shape), **Gradient** (linear/radial layers), **Pattern & Stamp** (8 deterministic presets + custom 8×8 editor), and on-demand **More Tools** niche additions (`Symmetry`, `Photo Morph`, `Red-Eye Fix`, `Eyedropper`) toggled onto the left rail.
- **Non-destructive Tone & Color + Animation:** collapsed right docks house **Tone & Color** (16 paired sliders, presets, Hold-to-Compare, and live 2D Tone Curve / Before-vs-After Histogram / RGB Channel graphs) and **Animation** (multi-frame strip, FPS, onion skinning, and frames-to-Report slides), plus **History** snapshots and **Provenance & Audit**.
- **Prompt & attribution ledger (U.51):** `tools/log_prompt.py` and `data/prompt_log.json` record prompts, ideas, credited models, outputs, and `built_on` provenance chains (validated for dangling references and cycles), keeping `data/citations.json`'s `record.complete` strictly under Zeflrur's control.
- **Standing maintainer checklist:** captured in `HANDOFF_PASSOFF.md` so recurring PlayCED principles, full doc updates, screenshot refreshes, versioning, attribution logging, and Steam Deck apply/push commands stay automatic across sessions.

### 25.7. Select & Edit, tapered strokes, typography, full sheets, Save As, context menus & dockable tab tags (2026-12-30)

Built in `0.9.4.0` after hands-on testing of `v0.9.3.0`:

- **Lasso fill band fix:** `addFill()` stores `kind: "fill"` clipped polygons/ellipses/rects filled cleanly or masked out on erase, replacing the old clamped 120 px stroke workaround.
- **Select & Edit tool (`art.select`, 14th `art_tool` card):** hit-tests and selects strokes, shapes, stamps, Bezier paths, fills, and text layers; drags to move, scales, rotates, flips H/V, edits numeric X/Y, drags Pen Bezier nodes and `in`/`out` handles (symmetric toggle, sharp-corner reset, delete node), and edits Text content/style inline.
- **Drag-to-reorder tool rail & workspace sizing:** `Select`, `Brush`, and `Pen` sit at the top of the left rail by default; drag buttons to reorder or dock the rail Left/Right/Top via `Edit workspace…`. Added on-screen splitters (`#railSplitter`, `#dockSplitter`), resizable floating `#toolOptionsPane`, and `#canvasResizeHandle` at the bottom-right corner of the canvas committing `resizeCanvas()`.
- **Pressure & tapered-tail brush strokes + 16×16 patterns:** `NIB_KINDS` (`round`, `tapered`, `calligraphy`, `flat`) with per-point `[x, y, pressure]`, `taperStart`/`taperEnd` %, `pressureSensitive`, mouse speed fallback, variable-width ribbon polygons on Canvas and SVG, and an `8×8` / `16×16` custom pattern editor toggle.
- **Typography & first-class Text layers:** `"text"` added to `LAYER_KINDS` with 7 offline `FONT_STACKS`, 5 `TEXT_WEIGHTS`, italic, kerning (`-4..24 px`), line height, alignment, rotation, and outline stroke in both Canvas and SVG export.
- **Unified `Save As…` (`core/fdip_saved.js:saveAs()`):** chooses filename, PlayCED shelf/subfolder, or OS computer download/picker while honoring `noTrace()`.
- **Project-wide right-click context menus (`core/fdip_menu.js`):** `universalEntries()` adds shared Select/Copy/Paste/Basket/Save As/Report/Help entries without altering existing menu arrays tested by `tests/test_menu.py`.
- **Cross-studio copy/paste & labeled drag-drop (`core/fdip_things.js`):** copy/paste Shapes ↔ Art Studio ↔ Report with honest placement labels (editable vector shape in Art, background trace overlay in Shapes not cut geometry, linked picture or shape part in Report).
- **Report typography & full cell sheet (`core/fdip_work.js`, `core/fdip_table.js`, `core/fdip_desk.js`):** report-level font/size selects plus per-text-part font & kerning (`-2..8 px`); `#sheetFormulaBar` with `A1` address badge, formula/value editor, `+ Row above`, `Dup row`, `↑/↓ Row`, `Fill down`, `Copy TSV`, `#sheetFilter`, `A`/`B`/`C` column letters, Sort `↑`/`↓`, format cycle (`Plain`/`$`/`%`), and full `Tab`/`Shift+Tab`/`Arrow`/`Enter` navigation.
- **Dockable taskbar & balanced window tab tags (`faces/home.html`, `core/fdip_house.js`):** `#edge` docks Left/Right/Top/Bottom (`#flip` cycles edges, `#houseEdgeAt` in Edit). `openTabs` splits newest-first tags across `#edgeTabsTop` and `#edgeTabsBottom` (`Math.ceil(n/2)` / `Math.floor(n/2)` around `#edgeCore`) with narrower-than-sidebar tab tags, `×` close, mute badge, and right-click menus (`edgeTab`, `edgeBar`).

## 26. Film Studio (planned, 2026-12-30)

**Status:** Specification and research note only — **not implemented in `0.9.4.0`**. Next planned Studio mode (`U.52`) to follow once `0.9.4.0` lands and settles.

### Goals requested by Zeflrur

- Move animations and video footage from **Art Studio** (and imported local files) into a dedicated **Film Studio** room/mode alongside **Shapes**, **Art**, and **Bodies**.
- Multi-track timeline supporting video/animation tracks, image/overlay tracks, and audio tracks with clip drag/move, trim, cut, splice, split, and layered effects.
- Audio editing: pitch shift, speed/tempo change, multi-band equalizer (EQ), gain/fade envelopes, and **background noise / buzz reduction** trained by selecting a quiet section to sample its noise floor profile.
- Reuse Art Studio tools per frame or across clips: selection/lasso, brush/paint, pen vector, shapes, text/titles, gradients, and tone/color grading curves.
- Motion tracking (2D feature/point tracking to pin callouts, text, masks, or shapes to moving regions) and transitions (crossfade, dip, wipe, slide).

### Offline zero-dependency architecture notes

- **Timeline data model (`core/fdip_film.js`, planned):** pure immutable JSON document (`kind: "playced.film"`, `schemaVersion: 1`) referencing `tracks[]`, `clips[]` (`in`, `out`, `start`, `speed`, `pitch`, `effects[]`, `keyframes[]`), `transitions[]`, `audioProfile` (noise-floor FFT bins captured from a user-selected quiet time range), and `trackPoints[]` (per-frame `[x, y, confidence]` motion track coordinates). Pure helpers remain headless-testable in `node`.
- **Audio DSP (Web Audio API, no external deps):** `AudioContext` / `OfflineAudioContext` for playback and mixdown; `BiquadFilterNode` chain for parametric EQ; playback rate + granular/phase-vocoder pitch shift keeping speed and pitch independent; pure-JS radix-2 FFT spectral gating/subtraction using the captured quiet-section magnitude profile for buzz/hum reduction (with dry/wet audition and visual spectrum plot reusing Art Studio's 2D graph pattern).
- **Video & frame compositing (HTML5 Canvas + `MediaRecorder`):** compositing timeline frames offscreen on Canvas lets every existing `PLAYCED_ART` layer, blend mode, tone LUT, warp, lasso mask, and text layer run directly on any keyframe or freeze-frame. Local video decode stays inside the browser (`<video>` seek / `VideoFrame` when available); export produces WebM via `MediaRecorder`, animated frame strips, or Report storyboard slides.
- **Motion tracking:** pure-JS patch matching (SSD/NCC over downsampled luminance blocks in a bounded search window, zero external ML weights) with manual correction keyframes and honest confidence badges so users can see when a track drifts.
- **Principles & safety:** strictly local/offline (`noTrace()` respected, zero `/api/` upload, zero external codecs/CDNs), every effect/transition/tracker registered as a replaceable card (`film_effect`, `film_transition`, `film_tool`) under Contract 72 without growing execution paths, and keyboard-accessible timeline scrubbing with reduced-motion preview option.
