# UI backlog: maintainer directives (2026-12-13)

Status: **session 1 done**; the rest planned. Order: **2, 3, 5, 7, 4, 6, 8**. Each ends with tests passing and a CHANGELOG entry.
Every bug below was reproduced in a browser at 1280x800 on v0.5.0.

## Session 1: honest labels and quick fixes (done)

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

## Session 2: a run keeps its own container (foundation)

Directive: changing the container shape must **not** rerun or repaint a finished sweep. The old result and its
container stay together until a new run starts or the user presses **Clear sweep results**. Then show an empty
container of the newly selected shape, as the pre-sweep stage.

- At sweep start, store a run record: shape, custom vertices, size, unit radius, N, solve mode, gap or overlap.
- Every view (main viewports, results window, replay, graphs, export) draws from that record, never from the live controls.
- Add a **Clear sweep results** button.
- While an old result is shown and the controls differ, say so: "Showing last run. Settings changed."
- Settle what a change to "Visible Viewports" does; today it wipes results.
- Emit a Blueprint for every sweep from the same record (audit open item 1).

Done when: change shape, size or unit radius after a sweep, and the old picture and numbers are pixel-for-pixel unchanged.

## Session 3: show what each solve mode achieved

Directive: the solve modes must show units, border and material saved or achieved on the main screen, the results
window and the other data screens.

One summary, built from the run record, shown in all of these: viewport card, completion popup, results window,
Attempt Ledger and export.

| Line | Manual | Fill | Fit |
|---|---|---|---|
| Units asked / placed | yes | placed, and extra over N | yes |
| Gap fillers (counted separately) | yes | yes | yes |
| Container size: start and final | same | same | **both** |
| Material used and left over (area and %) | yes | yes | yes |
| Change in container area vs start | n/a | n/a | saved, or extra needed |

Also: hide or grey out inputs a mode ignores (Target N in Fill; the start size only seeds Fit).

## Session 4: symbols and custom borders

- A small drawing of the selected container and unit beside **Start Sweep**, updating as controls change.
- For a traced or drawn border: show its symbol and ask "Is this your border?" (Use it / Redo) before it is used.
- Custom **unit** shapes are a separate, large engine feature: placement only handles circles. It needs polygon
  collision, rotation and a new placer (see ROADMAP, K5 laser nesting). Do not show a custom unit symbol that the
  engine will silently replace with a circle.

## Session 5: results window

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
- Stack into one column on narrow screens. Use CSS variables from the start so session 6 is cheap.
- Build each panel separately, so a 3-D or N-D geometry can later supply its own picture, slice controls,
  replay axes and graphs. There is no N-D placement stage yet, so do not design those views before there is data.

## Session 6: themes

- Dark (default), light and high contrast, following the system setting and remembered per user.
- About 190 hard-coded colours across the host and plugins must become CSS variables, including canvas colours.
- Text and controls meet WCAG AA contrast.

## Session 7: exports and reload (needs session 2)

Today only Step 3's "Export .JSON" exists. Nothing loads it back, and it records the current control values,
not necessarily the ones the run used.

| Export | Use |
|---|---|
| Run file (.json Blueprint) | Formula, seed offset, settings, container and layout; **reloads after a restart** |
| Formula only (.txt) | Share or reuse the formula |
| SVG, then DXF | Laser cutting and CAD |
| CSV | Unit positions and sizes |
| PNG | Picture |
| Replay video (WebM first) | Built into the browser. GIF needs our own encoder to stay dependency-free |

Cut files need real units (mm) and a kerf setting before they are called cut-ready, and the layout should pass a
geometry check before it is written.

## Session 8: "What's new" window

Maintainer directive: when a plugin or update is applied, show what was added, where to get help or give
feedback, the version number and pictures; give plugin authors a standard base for it.

- The host draws the window. A plugin only declares version, summary, help link and optional embedded images.
- Show once per version, never during a sweep; reopen from System & Settings.
- Insert plugin text as text, not HTML. Images are embedded so it works offline.
- Add the fields to the plugin skeleton template.

## Suggested by the audit, not yet approved

- **Check this layout:** run an independent geometry check on the screen result and show "no overlaps, all inside".
- **Real units:** set 1 px = x mm, then report sizes, offcut area and material cost.
- **Cut-ready export:** SVG and DXF of the border and units.
- Compare two saved runs side by side.
- Keep the last run after a restart, or warn before closing the tab with unsaved results.
- Plain-language tooltips for R_out, r0 and jitter; touch targets of at least 44 px on the Deck.
