# PlayCED - An FDIP Engine: Known issues

Open problems only. Each has a number that is never reused. When one is fixed, delete it here and write
`Fixes KI-n` in the [changelog](CHANGELOG.md). Wishes go in the [roadmap](ROADMAP.md).
Every entry needs **Steps:** and either a picture or a **No picture:** reason.

## Bugs

### KI-17 A changed custom geometry is not noticed
The geometry's `codeHash` covers its name, version, dimension and shapes, not its code. `verify` gives no `PLUGIN_HASH_MISMATCH`.
**Steps:** from code, register a geometry again under the same id with a different `measure`, then verify an older Blueprint.
**No picture:** code only.

## Limits

### KI-2 Fit is not optimal for a few circles
The radius is up to 11% above the best known for 2 to 19 equal circles, also with rows tried. Worst measured: 5 circles, R 48.02 against 43.22.
**Steps:** goal "Find the smallest container", unit radius 16, target 5, Start Sweep.

![Fit result for five circles](docs/images/fit-five.webp)

### KI-4 The backup engine does less
`?engine=v1` has Manual mode only and writes no engine Blueprint. It also clumps after the gap fill, which can leave gaps.
**Steps:** add `?engine=v1` to the app address. The goal is greyed out.

![Backup engine with the goal greyed out](docs/images/backup-engine.webp)

### KI-63 Packing box packs one layer, and the best layout is not proven
It looks at the things from above and puts nothing on top of anything else. The box is a rectangle without areas to keep free. When not all things fit, another layout may still hold them, unless the page says that it is proven impossible.
**Steps:** in Packing box, list 17 rectangles of 30 by 20 in a box of 102 by 100, no foam, all gaps and the room around them 0, "Pack the box". It places 15, although the area would be enough for 17.
**No picture:** only the number.

### KI-62 Space places balls of one size, and searching with poured balls is slow
It places at most 20,000 balls, and plugins cannot bring a way of their own yet. The smallest container for 1,000 poured balls takes about half a minute, because each size is poured anew; layers need seconds.
**Steps:** in Space, goal "Find the smallest container", 1000 balls of radius 1 in a box of 20 by 20, "Poured in", "Place the balls".
**No picture:** only the waiting time.

### KI-65 The wind in Bodies is ideal air
It has no friction and no swirls, so what it shows behind a body is wrong, and it gives no drag and no lift. On the skin it is about 3% too slow at the degree "Good" and 8% at "Rough", measured at the side of a ball. Things narrower than two cells of its grid are hardly felt.
**Steps:** in Bodies, start from "Ball in the wind", switch on "Wind". The back of the ball is colored like its front.
**No picture:** the skin of the ball in the picture of [Bodies](FEATURES.md#studio-bodies) looks the same way.

### KI-66 Bodies: thin walls, one size of ball, and nothing from plugins
A wall thinner than about one and a half faces has holes in the picture and in an STL file; a hint says so, and a finer degree helps. The finest is 150 faces along the longest side. Balls inside have one size and lie in neat layers, never poured in. Plugins cannot bring kinds of parts or layers yet.
**Steps:** in Bodies, start from "Vase to fill", set "Walls, how thick" to 2.
**No picture:** the hint under the picture names it.

### KI-18 Custom geometries are not checked for sound distances
Registration accepts a geometry whose distance depends on the order of the pair, or whose bounds are too small, and overlaps can
then be kept. No warning is given.
**Steps:** from code, register a disc geometry whose `bounds` returns a single point, then place two overlapping discs.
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

### KI-67 The graphics chip was never timed on a real one
The program for the graphics chip is right on the stand-in of the browser, which counts the same way. How much time it saves, and whether every
maker's chip takes it, was not seen yet. It is off until you switch it on, and the processor checks what it says.
**Steps:** open "Engine" on a computer with WebGPU, press "Measure it here" and look at "Graphics chip" under "Wind". "Note it down" keeps the times.
**No picture:** the numbers are what is missing.

## Cleanup

### KI-5 The old Python sweep is still in the launcher
Nothing in the launcher page uses it.
**Steps:** search `fdip_launcher.py` for `headless_sweep`.
**No picture:** code only.
