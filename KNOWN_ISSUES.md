# PlayCED - An FDIP Engine: Known issues

Open problems only. Each has a number that is never reused. When one is fixed, delete it here and write
`Fixes KI-n` in the [changelog](CHANGELOG.md). Wishes go in the [roadmap](ROADMAP.md).
Every entry needs **Steps:** and either a picture or a **No picture:** reason.

## Bugs

None is known.

## Limits

### KI-2 Fit is not the best known for many circles, and in other containers
For 32 to 61 equal circles in a round container the radius is up to 2.7% above the best known, for 62 to 100 up to 3.3%. Up to 31 it is at most 0.4%. In a
container of another shape only rows and your formula are tried, and nobody has measured how much is missing there.
**Steps:** goal "Find the smallest container", unit radius 16, target 61, Start Sweep. "How good is it?" shows the best known beside it.
**No picture:** the difference is too small to see.

### KI-4 The backup engine does less
`?engine=v1` has Manual mode only and writes no engine Blueprint. It also clumps after the gap fill, which can leave gaps. Per maintainer decision Q9 (2026-12-28), `?engine=v1` will be dropped before `1.0.0.0` once the unified card path produces identical bits.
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

### KI-22 Some things that shape a run cannot be saved
A recheck can still differ if a formula or plugin uses its own random numbers, a plugin's code changed, a plugin keeps settings
it does not declare, or a custom energy term has settings of its own.
**Steps:** add `+ 0.01 * Math.random()` to the radius formula, run a sweep, then in the browser console run
`FDIP.blueprint.verify(FDIP.blueprint.get(), {mode: "recompute", allowSeedCode: true})`.
**No picture:** console output only.

### KI-68 Not every result has a second way yet
"Counted with points" needs a flat layout, and "Whole numbers only" needs circles or balls. In Bodies and Engine only the wind and the layers are worked out twice, by the counter wheel. The big formula sheet and Block-Math are not audited; the Calculator is. Where fewer than two ways can look, the line says how many did.
**Steps:** in Space, place balls in a tube and press "How" beside the audit.
**No picture:** the line says it.

### KI-69 "This computer" was only seen on Linux
The card with the processor, the memory and the warmth was tried on Linux without a battery and without a graphics chip. What Windows, macOS and a real Steam Deck tell is written after their documents, and nobody has looked yet. What does not answer is left out.
**Steps:** on the home screen press "Edit", then "+ This computer", and compare with what your system says.
**No picture:** the numbers of other systems are what is missing.

### KI-70 A web keeps its files in Saved, not inside itself
A work holds texts, sheets, shapes and pictures itself, but a layout and a file only by their place in Saved. Give the work itself to somebody else, and these two open only when the same files lie in that folder. "The report as a web page" has everything a reader needs.
**Steps:** in Report, add a layout "From Saved", take "The work itself" under "Save as", and open it on another computer.
**No picture:** the page says that the file is not there.

### KI-67 The graphics chip was never timed on a real one
The program for the graphics chip is right on the stand-in of the browser, which counts the same way. How much time it saves, and whether every
maker's chip takes it, was not seen yet. It is off until you switch it on, and the processor checks what it says.
**Steps:** open "Engine" on a computer with WebGPU, press "Measure it here" and look at "Graphics chip" under "Wind". "Note it down" keeps the times.
**No picture:** the numbers are what is missing.

### KI-71 Art Studio and Showcase ship with the in-house Honeycomb Emblem placeholder
Per maintainer decision Q10 (2026-12-28), the personal artwork (an atmospheric painting showing tool types creating depth from a flat sheet, paired with a bold/thin section-and-arc ad) has not been supplied yet. Release `0.9.2.0` ships the in-house `"Honeycomb Emblem"` placeholder so personal art never blocks a release.
**Steps:** open Studio, then "Art" (or "Project Showcase"). The placeholder banner marks the artwork as `CC0-1.0 (placeholder)` until you replace it with your own piece.

![Honeycomb Emblem placeholder in Art Studio](docs/images/studio-art.webp)
