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

Decided: `?engine=v1` stays for the first release, and a stopped sweep leaves no record.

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

**Done in 0.7.10.0:** run history (U.14), keeping the last run, pausing. Left: formula only, CSV, replay video.

Also U.14 (run history). Use one format for history entries and run files. A sweep set is one entry that holds its runs, so a run
is found the same way wherever it came from; a set from a file still cannot be resumed. Any two runs can be compared from one place.

Needs row 4. Today only the series tool's "Export .JSON" exists; nothing loads it back.

| Export | Use |
|---|---|
| Run file (.json Blueprint) | Formula, seed offset, settings, container and layout; **reloads after a restart** |
| Formula only (.txt) | Share or reuse the formula |
| CSV | Unit positions and sizes |
| PNG | Picture |
| Replay video (WebM first) | Built into the browser. GIF needs our own encoder to stay dependency-free |

Also: compare two saved runs side by side; keep the last run after a restart, or warn before closing the tab.
Writers are core functions of the record; the buttons are parts.

Done when: a run file saved before a restart reloads to the same units and passes `verify`.

## 10. Trustworthy output and cut files (U.6)

U.6 also carries the ceiling, preview and receipt labels (IDEAS 12.1).

- **Check this layout:** an independent geometry check on the result, shown as "no overlaps, all inside".
- **Real units:** set 1 px = x mm and a kerf; report sizes, offcut area and material cost.
- SVG, then DXF, of the border and units. A layout that fails the check is not written as a cut file.
- **Reference lines for the efficiency graph.** Replace the single "equal-circle limit" line with sourced pieces:
  the best-known layout for this count in this container (source named) and the proven limit above it where one
  exists; and the ceiling for the filler rounds in use (equal circles 90.69%; one round of fillers in a hexagonal
  layout about 95.0%; each further round higher, toward 100%). Show the gap between the result and the best-known.
  Best-known tables exist for circles in a circle; other containers show only the filler ceiling. The data is an
  offline file with its source named, never typed from memory. The best density also rises and falls with the
  number of units (it peaks at certain counts), which is the honest version of the old "median" curve.

Done when: an exported SVG and DXF have the stated sizes in mm, and a deliberately broken layout is refused.

## 11. Shapes and borders (U.7)

Also U.21 to U.26 and 3.20 (IDEAS 11 and 12). This row is large: take it as several slices, starting with the canvas, then the live strip and ghosts.

Also U.15 (shape studio): build the window first, then put tracing, zones and symbols in it.

- A small drawing of the selected container and unit beside **Start Sweep**, updating as controls change.
- For a traced or drawn border: show its symbol and ask "Is this your border?" (Use it / Redo) before it is used.
- Custom **unit** shapes are a separate, large engine feature: placement only handles circles. It needs polygon
  collision, rotation and a new placer (see ROADMAP, K5 laser nesting). Do not show a custom unit symbol that the
  engine will silently replace with a circle.

A shape sent from the studio to the placer keeps its scale, units, role and no-go zones, also when it is opened again.

No-go zones (3.8) are built here and nowhere earlier; see item 3.8 for the rules. The layout check and cut files from row 10 must accept zones.

Also: and custom unit shapes (3.1), which may take several sessions.

## 12. Showcase examples (K5)

K5.4 may add a closest-approach table as a stretch. K5.6 to K5.8 are post-1.0.

Specified in the roadmap under Phase K5. Needs row 11, and an N-D placement stage for K5.3 to K5.5.

## 13. Themes, accessibility, Deck ergonomics (U.8)

- Dark (default), light and high contrast, following the system setting and remembered per user.
- About 190 hard-coded colours across the host and plugins must become CSS variables, including canvas colours.
- Text and controls meet WCAG AA contrast.
- Colour-blind-safe palette and large-text option; a text description of the layout for screen readers (K10.2 stage 1).
- Plain-language tooltips for R_out, r0 and jitter; touch targets of at least 44 px on the Deck.

## 14. "What's new" window and plugin guide (U.9, 3.16, 4.1)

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
