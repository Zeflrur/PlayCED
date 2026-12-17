# PlayCED - An FDIP Engine: Known issues

Open problems only. Each has a number that is never reused. When one is fixed, delete it here and write
`Fixes KI-n` in the [changelog](CHANGELOG.md). Wishes go in the [roadmap](ROADMAP.md).
Every entry needs **Steps:** and either a picture or a **No picture:** reason.

## Bugs

### KI-6 The gravity term changes default energies
The installed term alters default QUBO energies.
**Steps:** compare default energies with `tolerance_and_clumping` loaded and not loaded.
**No picture:** numbers only, nothing on screen.

### KI-8 Two different things are called Blueprint
The results window stores and exports its own file, separate from the engine's checked Blueprint.
**Steps:** finish a sweep, open the results window, scroll to "Store Blueprint" and "Export JSON".

![Store Blueprint and Export JSON buttons in the results window](docs/images/save-export.png)

### KI-11 The desktop shortcut may not open the app
Reported on Steam Deck. The cause is not known yet.
**Steps:** run `install_launcher.py`, then open the desktop shortcut.
**No picture:** nothing appears.

### KI-12 Turned-off plugins can come back
The off list is stored per browser address, and the host picks another port when its usual one is busy. Found by reading the code, not yet reproduced.
**Steps:** turn a plugin off, start a second host, open it.
**No picture:** not reproduced yet.

## Limits

### KI-2 Fit is not optimal for a few circles
The radius is up to 14% above the proven best for 2 to 9 equal circles. Worst measured: 5 circles, R 49.38 against 43.22.
**Steps:** Solve Mode "Fit", inner radius 16, target 5, Start Sweep.

![Fit result for five circles](docs/images/fit-five.png)

### KI-3 The theoretical-minimum ring is rough at small counts
**Steps:** sweep with target 5, open the results window, tick "show R_theo ring".

![Dashed theoretical ring for five units](docs/images/small-count.png)

### KI-4 The backup engine does less
`?engine=v1` has Manual mode only and writes no engine Blueprint. It also clumps after the gap fill, which can leave gaps.
**Steps:** add `?engine=v1` to the app address. Solve Mode is greyed out.

![Backup engine with Solve Mode greyed out](docs/images/backup-engine.png)

### KI-9 There is no proper space to trace a shape
Points are clicked onto a small viewport card. There is no drawing window, single-point undo or auto-trace; an imported image is only a backdrop.
**Steps:** tick "Click-to-Draw Polygon" and click on a viewport.

![Three traced points on a viewport](docs/images/trace-polygon.png)

### KI-10 The Attempt Ledger cannot take you back
It is a text list of finished attempts. It keeps no settings, leaves out a stopped attempt, and is empty after a reload.
**Steps:** run a sweep, then press "Attempt Ledger".

![Attempt Ledger as a text list](docs/images/ledger.png)

## Cleanup

### KI-5 The old Python sweep is still in the launcher
Nothing in the launcher page uses it.
**Steps:** search `fdip_launcher.py` for `headless_sweep`.
**No picture:** code only.
