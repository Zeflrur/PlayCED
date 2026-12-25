# PlayCED - An FDIP Engine: Known issues

Open problems only. Each has a number that is never reused. When one is fixed, delete it here and write
`Fixes KI-n` in the [changelog](CHANGELOG.md). Wishes go in the [roadmap](ROADMAP.md).
Every entry needs **Steps:** and either a picture or a **No picture:** reason.

## Bugs

### KI-15 One broken energy term cancels the whole energy settle
A term that returns `NaN` should be switched off for the run (contract 7.2). Instead every move of that settle is rejected.
**Steps:** from code, run energy settle with one good term and one whose gradient returns `NaN`. Nothing moves.
**No picture:** code only; no app control turns energy settle on.

### KI-17 A changed custom geometry is not noticed
The geometry's `codeHash` covers its name, version, dimension and shapes, not its code. `verify` gives no `PLUGIN_HASH_MISMATCH`.
**Steps:** from code, register a geometry again under the same id with a different `measure`, then verify an older Blueprint.
**No picture:** code only.

### KI-23 In Fill mode the screen and the saved run can name different winners
The screen picks the highest efficiency. The engine picks the most units and counts gap fillers, so a layout with fewer full-size units can win.
**Steps:** Solve Mode "Fill", inner radius 20, 4 attempts, Start Sweep, Save run, then open the file. The leader changes from attempt 1 to 2.
**Planned:** A.8.

![The same Fill sweep: leader on screen, then leader after opening its saved file](docs/images/fill-two-winners.png)

### KI-24 Clumping runs after the gap fill
The changelog and the plugin's `order` (70, against 90 for the fill) say clumping runs first. The built-in stack ignores `order`, so it runs last
and gaps it opens stay empty. Correcting it changes every layout that uses both.
**Steps:** run a sweep, then in the browser console run
`FDIP.blueprint.get().eventLog.events.filter(e => e.type === "settle.patch").map(e => e.data.id)`. Or look for the cracks in the picture.
**Planned:** A.7, which fills again after clumping.

![Cracks between the small fillers that clumping opened and nothing refilled](docs/images/clump-gaps.png)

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

### KI-18 Custom geometries are not checked for sound distances
Registration accepts a geometry whose distance depends on the order of the pair, or whose bounds are too small, and overlaps can
then be kept. No warning is given.
**Steps:** from code, register a disc geometry whose `bounds` returns a single point, then place two overlapping discs.
**No picture:** code only.

### KI-19 The QUBO export can prefer overlapping units
This happens when the requested count cannot fit, or when the caller sets a small `penaltyWeight`. Decoding drops the overlapping units.
**Steps:** from code, call `compileQUBO` with `enforceCount` and a target of 2 for two overlapping candidates.
**No picture:** code only.

### KI-20 The run-record store is not safe with several writers
Two programs saving to one folder can get an error although the file was written. No app uses the store yet.
**Steps:** from code, save from four `RunLogStore` objects on one folder at the same time.
**No picture:** code only.

### KI-21 Rough edges in the experiments
`qubo_ref.py` stops with a raw error on huge integers, returns `inf` when a sum overflows, and its annealing is weak when penalties are very large.
`exposure.js` reads a missing coordinate (`null`) as 0.
**Steps:** from code, solve a one-variable problem with the linear value `10**400`.
**No picture:** code only.

### KI-22 Some things that shape a run cannot be saved
A recheck can still differ if a formula or plugin uses its own random numbers, a plugin's code changed, a plugin keeps settings
it does not declare, or a custom energy term has settings of its own.
**Steps:** add `+ 0.01 * Math.random()` to the radius formula, run a sweep, then in the browser console run
`FDIP.blueprint.verify(FDIP.blueprint.get(), {mode: "recompute", allowSeedCode: true})`.
**No picture:** console output only.

## Cleanup

### KI-5 The old Python sweep is still in the launcher
Nothing in the launcher page uses it.
**Steps:** search `fdip_launcher.py` for `headless_sweep`.
**No picture:** code only.
