# UI backlog: maintainer directives (2026-12-13)

Status: **planned, not started.** Work through the sessions in order. Each ends with tests passing and a CHANGELOG entry.
Every bug below was reproduced in a browser at 1280x800 on v0.5.0.

## Session 1: honest labels and quick fixes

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

## Session 5: results window and large replay

- The always-present **Results & Analysis** button works with or without a finished sweep.
- It offers a large replay on click, sized to the window (the current box needs scrolling at 1280x800).

## Session 6: themes

- Dark (default), light and high contrast, following the system setting and remembered per user.
- About 190 hard-coded colours across the host and plugins must become CSS variables, including canvas colours.
- Text and controls meet WCAG AA contrast.

## Suggested by the audit, not yet approved

- **Check this layout:** run an independent geometry check on the screen result and show "no overlaps, all inside".
- **Real units:** set 1 px = x mm, then report sizes, offcut area and material cost.
- **Cut-ready export:** SVG and DXF of the border and units.
- **Save and reopen a run** as a Blueprint file, and compare two runs side by side.
- Plain-language tooltips for R_out, r0 and jitter; touch targets of at least 44 px on the Deck.
