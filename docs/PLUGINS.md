# Writing a PlayCED plugin

What a plugin can use, by topic. The way from an idea to a running plugin, what you can count on, and a text for an AI are in
[PLUGIN_AUTHORING.md](PLUGIN_AUTHORING.md).

## Skeleton

<!-- skeleton:start (written by tools/generate_api_surface.py) -->
```javascript
// Plugin: my_feature.js - says how full the winner is
FDIP.registerSkeleton({
  // People read title and summary before they switch it on. The app checks api and requires, and says what is missing.
  meta: {
    name: "my_feature", version: "1.0.0", api: 1,
    license: "AGPL-3.0-or-later", credits: [],      // whose work it uses, one line each: name, what, address
    title: "My feature", summary: "Shows how full the winner is, in a small window.", features: ["One button after a sweep"],
    requires: ["getLeader", "openPluginModal", "addCompletionAction"],
    news: { text: "The first version. It adds one button after a sweep." }
  },

  // A trial run on made-up results. Only the sandbox asks for it, and you can leave it out.
  dryRun(mock) {
    const w = mock.getLeader();
    return w && w.units.length ? { ok: true } : { ok: false, reason: "There is no winner to look at." };
  },

  // Starts it. What you add through api goes away by itself when the plugin is switched off or updated.
  mount(api) {
    api.addCompletionAction("My feature", () => {
      const w = api.getLeader();
      api.openPluginModal(`<h2>My feature</h2><p>${(w.eta * 100).toFixed(1)}% is covered.</p><button onclick="FDIP.closePluginModal()">Close</button>`);
    });
  }
});
```
<!-- skeleton:end -->

## Every function in one line
All of them stand on `FDIP`. "Contract" leads to the exact rules in [KERNEL_CONTRACTS.md](KERNEL_CONTRACTS.md).

**The run on screen**

| Function | What it gives or does |
|---|---|
| `getLeader()` | The winner, or `null` before the first sweep: `{ id, units, eta, rEff, offset, r0, rExpr, thetaExpr }`. `eta` is the covered share from 0 to 1, `rEff` how far the units reach from the middle. A unit is `{ x, y, r, step, gen }`; `gen` 0 is a full-size unit. One that is not a circle has `form: { corners, round }`, and its `r` reaches the farthest corner |
| `getSessions()` | All attempts in this form, the winner first |
| `getAttempts()`, `showAttempt(index)` | Every attempt as a row of numbers, and a way to show one in the results window. `null` shows the winner. Contract 29 |
| `getShown()`, `watchShown(fn)` | The attempt the results window shows, and a call when that changes |
| `attemptLayout(index)`, `layoutOf(record)` | An attempt, or a finished run, the way `renderLayout` wants it |
| `getCheckpoints()` | The rows of the log of attempts: `{ attempt, offset, placed, r_eff, efficiency_pct, outcome }` |
| `onRunComplete(fn, key)` | Calls `fn` after every sweep with the run's record, which cannot be changed |
| `onSweepComplete(fn, key)` | The same moment, for changing what is on screen |
| `saveRun()`, `runAgain(changes)` | Opens the window that saves the run, or starts it again with other settings |

**Settings and sizes**

| Function | What it gives or does |
|---|---|
| `getSettings()`, `setSettings(changes)` | What the next run will use. A change that is not allowed throws, and then none of them is made. Contract 20 |
| `getConfig()` | The settings of the run on screen, in a short form: `{ R, r0, targetN, bounded, shape, solveMode, rExpr, thetaExpr, customPolygon }` |
| `getUnit()` | `"mm"`, `"cm"` or `"in"` when sizes are real, else `null` |
| `registerFormula(key, label, r, theta)`, `PRESETS` | Adds a formula to the list, and the formulas that are in it |
| `registerExample(example)`, `getExamples()`, `tryExample(id)` | A question that is ready to run. Contract 27 |
| `registerExampleWindow(open)` | A window of your own that shows the examples |

**Drawing**

| Function | What it gives or does |
|---|---|
| `renderLayout(canvas, layout, options)` | Draws a layout with its container, whatever shape both have |
| `unitPath(ctx, unit)`, `getContainerOutline()` | The outline of one unit, and that of the container |
| `fitCanvas(canvas)`, `watchCanvas(canvas, draw)` | Sharp on every screen, and drawn again when its size changes |
| `color(name, fade)`, `openLook()` | A color of the look as a number for a canvas, and the window where people choose the look |
| `layoutPrefs` | What people chose for all pictures, such as `showRTheo`, the ring of the smallest possible circle |

**Numbers and checks**

| Function | What it gives or does |
|---|---|
| `containsCircle(x, y, r)` | Whether a circle lies in the container, by the same rule as the engine |
| `getAllowedOverlapUnits(r0)` | How far two units may overlap. Below 0 it is the gap they must keep |
| `theoreticalMinRadius(n, r0)`, `theoreticalRadiusFor(units)` | No smaller circle can hold them. Proven |
| `fullSizeCircle(units)` | The smallest circle around the full-size units: `{ count, limit, x, y, radius }` |
| `limits.yardsticks(record)` | How good a run is: beside rows, the best known layout and the proven limit. Contract 23 |
| `audit.line(record)`, `registerAudit(way)` | What the audit says about a run, as one line for your window, and another way to look at a result. Contract 65 |
| `cut.plan(record, options)`, `cut.write(plan, "svg", "mm")` | Whether a run can be cut, and the file for the machine. Contract 22 |
| `board.problems(corners)` | What is wrong with a drawn border, and more tools for borders. Contract 24 |
| `TAU`, `PHI`, `apiVersion` | 2 pi, the golden ratio, and the number of the plugin API |

**Places on the screen**

| Function | What it gives or does |
|---|---|
| `addToolbarButton(label, press, options)`, `addCompletionAction(label, press, options)` | A button on the bar or in a menu, and one after a sweep |
| `registerToolbarGroup(group, changed)`, `getToolbar(group)` | A home for a group of buttons, and what is in it |
| `openPluginModal(html, { wide })`, `closePluginModal()` | A window. Text from a run or a file goes in afterwards, with `textContent` |
| `registerPart(part)`, `getFace()`, `showPart(place, id, on)`, `fillPlaces()` | A piece of screen that shows a run, which parts are where, hiding one, and filling the places in a window of your own. Contract 19 |
| `registerStudioPart(part)`, `getStudioParts()`, `arrangeStudio(change)` | Tools and panels of the mini studio, and their order. Contract 35 |
| `registerBorderMaker(maker)` | A way to make a border |
| `addMenu(menu)` | Entries for the right-click. Contract 33 |
| `openResults(view)`, `openSweepSet(setting)`, `openNews()` | Opens the results (`"replay"` or `"graph"` goes straight there), the planner for a set of sweeps, and what is new |

**Things, files and plugins**

| Function | What it gives or does |
|---|---|
| `takeThing(thing)`, `things` | Puts a unit, a container or a question into the controls, and the tools that make and read such things. Contract 30 |
| `saveFile(name, data, type)` | Saves text or a `Blob` to the person's downloads |
| `toReport(part)` | Hands something to Report: `{ what: "text", name, text }` or another part of contract 70. Without one, the run you look at. Gives a promise of `""`, or of the reason why not |
| `addNote(code, text)` | A quiet note under the run history |
| `registerSkeleton(module)`, `onCleanup(fn)` | Hands over your plugin, and says how to undo what `FDIP` cannot see |
| `getPlugins()`, `syncPlugins()` | Every plugin with what it says about itself, and loading new ones from the folder |
| `isPluginDisabled(name)`, `getDisabledPlugins()`, `setDisabledPlugins(names)` | Which are switched off |

**The engine**

| Function | What it gives or does |
|---|---|
| `registerStage(name, fn, options)` | A step between placing and the gap fill. See "Settle stages" |
| `registerGeometry(geometry)` | Units of a new kind, or in more dimensions. Contract 3 |
| `registerSolverMode(mode)`, `registerConstraintTerm(term)` | A new way to search, and a new force. Contracts 6 and 7 |
| `runPipeline(request)`, `blueprint` | A run of your own, and reading, checking and comparing records. Contracts 5 and 8 |
| `kernel` | Everything else. Often used: `lengthText(v, "mm", unit)`, `areaText`, `summarizeRun(record)`, `checkLayout(record)`, `cleanSettings(settings)`, and `compileExpr(parseExpr(text))`, which makes a function of a formula without running it as code. Contract 21 |

## Say what it does
`title`, `summary` and `features` in `meta` are what people see: in "History & Health", when the plugin is installed, and when the pointer rests on its button.
Write plain sentences. The sandbox refuses a plugin without a title and a summary. The app still runs one, but says that it does not say what it does.
When you publish a new version, say in one or two sentences what it brings: `news: { text: "Kites can have tails now.", help: "https://example.com/kites" }` in `meta`. PlayCED shows it once, as text. A small picture can come along as `picture: "data:image/png;base64,..."`.

`FDIP.getPlugins()` lists every plugin with these words, whether it is on, and what went wrong if it could not start.

## Names and owners
Buttons, result buttons, stages, energy terms, formulas, screen parts and toolbar groups have one owner each. If a plugin wants a name that another one has, it does not start and the
person is told whose it is. So add yours beside the other one, under its own name. A new version of the same plugin takes its own places again. The sandbox checks this too.

## Buttons
```javascript
api.addToolbarButton("Edge glow", open, { group: "sidebar", state: () => glow ? "On, " + glow + "%" : "Off" });
```

| Group | Where people find it |
|---|---|
| `"results"` | "More tools" at the end of the results window |
| `"system"` | The "System & Settings" menu |
| `"sidebar"` | A card in the sidebar. `state()` says in a few words how things stand |
| none, or a word nobody has a home for | On the bar at the top |

To make a home for a group, such as a menu of your own, call `api.registerToolbarGroup("my-group", changed)` and draw what `api.getToolbar("my-group")` lists: `{ label, note, state(), press() }`.
A button after a sweep comes from `addCompletionAction`. Give it `{ opens: "results" }` if it opens a results window; `api.openResults()` then opens it from anywhere.

## Ways to make a border
A plugin can add a button beside "Container", for a border from a file, a formula or a machine. Hand over corners; the page checks them and centres them.

```javascript
FDIP.registerBorderMaker({ id: "my-kite", apiVersion: 1, name: "Kite",
  open(desk) { desk.use([[0, 0], [60, 90], [0, 140], [-60, 90]]); } });
```

`desk` holds `border` (the corners there are now, or `null`), `settings`, `unit` and `use(corners)`. `use(corners, zones)` also takes areas to keep free, and `use(null, zones)` leaves the container as it is; give your maker `zones: true` and it opens from "Areas to keep free" too. `use` throws when sides cross; `FDIP.board.problems(corners)` says so beforehand.

## Tools and panels of the mini studio
Every tool, every setting and every panel of the drawing window is a part. A plugin can add some, or bring a whole set. The built-in ones are such a set: [studio_tools.js](../plugins/studio_tools.js).

```javascript
// A tool: it measures from one place to another.
FDIP.registerStudioPart({ id: "measure", apiVersion: 1, name: "Measure", place: "tools", order: 90, icon: "M3 17L17 3l4 4L7 21z",
  make(s) {
    let a = null, b = null;
    return {
      hint: () => "Hold and drag from one place to another.",
      down(p) { a = b = s.snap(p).at; return { drag(q) { b = s.snap(q).at; s.paint(); }, drop() { s.tell("That is " + s.say(Math.hypot(b[0] - a[0], b[1] - a[1])) + "."); } }; },
      paint(ctx, pen) { if (a) { pen.path([a, b]); ctx.strokeStyle = "#fbbf24"; ctx.stroke(); } }
    };
  } });
// One more setting for a tool that is there already: a leaf on its branch.
FDIP.registerStudioPart({ id: "to-zero", apiVersion: 1, name: "Corner at 0, 0", place: "options", of: ["whole"],
  make(s) {
    const go = () => { const low = s.board.boxOf(s.ends(s.shape())).min; s.act(z => s.board.moveZone(z, -low[0], -low[1])); };
    return { shown: () => !!s.shape(), mount(box) { s.ui.button(box, "to-zero-go", "Put its corner at 0, 0", go); } };
  } });
```

| `place` | What it is |
|---|---|
| `"tools"` | A tool at the left. With `mount(box)` it gets room at the side while it is chosen |
| `"options"` | A setting of one or several tools, named in `of` |
| `"side"` | A panel that folds. `says()` is what it shows when folded |
| `"top"` | A group above the drawing |

`replaces: "corners"` puts your part in the place of the pen while your plugin is on. People arrange, leave out and bring back every part with "Arrange". Everything a part may read and do is in [contract 35](KERNEL_CONTRACTS.md#35-parts-of-the-mini-studio).

## Screen parts
A part is a piece of screen that shows a finished run. It gets an empty box and the run's record, and nothing else, so parts never break each other.

```javascript
FDIP.registerPart({ id: "my-density", apiVersion: 1, name: "My density", places: ["main.summary"],
  mount(box, part) {
    box.textContent = (part.summary().material.share * 100).toFixed(1) + "%";
    return () => {};                       // optional: undo timers and listeners
  } });
```

| `part` has | What it is |
|---|---|
| `place`, `size` | Where it is, and `"line"` or `"full"` |
| `record` | The run's Blueprint, frozen, without its steps |
| `summary()` | Plain numbers: units, container, material. The same for every screen |
| `health()` | The layout check: what is wrong, what was checked and what was not |
| `openResults` | Opens the full results. `null` when the part is already there |

Places: `main.summary`, `results.summary`, `ledger.summary` and `save.summary` for summaries, and `results.picture`, `results.formula`, `results.yardstick`, `results.graph`, `results.replay` and `results.exports` in the results window. In those five `record` can be `null`, after a sweep on the backup engine. A window of your own can hold them too: put `<div data-place="results.summary"></div>` in it.
Give every part its own id. People choose with "Screen Parts" which ones they see. A part that fails is left out, and the others carry on.

**One purpose, one place:** show the short version where it helps and send people to the one full view. Do not start a second full view.

## Updates and switching off
A plugin can be updated or taken out while the app runs. The app then removes the buttons, completion actions, hooks, stages and
energy terms you added through `FDIP`, also those added later from a click or timer. Tell it how to undo anything else: timers, observers, listeners on the
page, elements you added.

```javascript
const watcher = new MutationObserver(look);
watcher.observe(document.body, { childList: true });
if (api.onCleanup) api.onCleanup(() => watcher.disconnect());
```

Call `onCleanup` on the `FDIP` your plugin was given, not on `window.FDIP`. Formulas and geometries stay until the page reloads, because
runs on screen may use them. If your new version throws while starting, the old one is started again. `tests/test_plugin_reload.py` checks every built-in plugin this way.


Paste your plugin into the Sandbox to validate it, then press **Add to PlayCED**. Never write the literal string `window.FDIP` inside a *sandbox* upgrade (split it as `"window." + "FDIP"`), or the router will treat it as a host plugin.

A plugin is one `.js` file in `./plugins/`; hot reload picks it up. The skeleton is also a file of its own,
[plugin_skeleton_template.txt](plugin_skeleton_template.txt), and every host function is listed in
[API_SURFACE.md](../API_SURFACE.md).

## Colors
Take them by name, so your plugin follows the look of the app: `var(--ink)` for text, `var(--soft)` for quiet text, `var(--sky)` for what can be
pressed or is chosen, `var(--leaf)` for good, `var(--warn)` for a warning, `var(--card)` and `var(--bg)` for grounds, `var(--edge)` for lines.
All of them are in [face.css](../faces/face.css). A canvas cannot read names, so ask when you draw: `ctx.fillStyle = FDIP.color("unit", 0.5)`. Never write the number: it would stay dark when somebody chooses the light look.

## Real sizes
Every number a plugin gets or gives is in the engine's own count, which is millimetres when `FDIP.getUnit()` is not null. To show one, use
`FDIP.kernel.lengthText(v, "mm", FDIP.getUnit())`, or `areaText`. Never convert before handing a number back.

## Settle stages
A stage with scope `settle` runs in the app's sweeps after placement and before the gap fill, and sees what earlier settle
stages changed. Check boundaries with `view.contains(unit)`, because an attempt's container can differ from the one on screen.

If the stage has settings, declare them and read them from `ctx.params`:

```javascript
api.registerStage("adjust", (view, ctx) => { /* use ctx.params.strength */ },
  { id: "my_stage", scope: "settle", params: () => ({ strength: state.strength }) });
```

The engine reads them once when a sweep starts and saves them in the Blueprint, so the run can be repeated later. Without
`params`, a recheck that differs answers "cannot tell" (`SETTINGS_NOT_RECORDED`). Do not use `Math.random`; use `ctx.rng()`.

Add `setParams: (p) => { ... }` and the run history can put those settings back when someone returns to an earlier run. Check each value and
leave out what you do not know. Without it, people are told that your settings were not put back.

If the stage presses units into each other on purpose, say how far, or the finished run counts as damaged:

```js
{ id: "my_stage", scope: "settle", params: () => ({ press: state.press }), allows: (p) => ({ pair: p.press, filler: p.press }) }
```

If it could not do what the person asked for, say so with `ctx.log("MY_CODE", { ... })`. The remark is saved with the run.

## Another way to audit
Every finished run is looked at by ways that work differently from the engine. Add one, and people can tick it.

```javascript
FDIP.registerAudit({ id: "heaviest-side", apiVersion: 1, name: "Is it in balance?",
  says: "Adds up where the units lie, by their area.", shares: "Nothing with the engine.",
  *look(layout) {
    let m = 0, x = 0, y = 0;
    for (const u of layout.units) { const a = u.r * u.r; m += a; x += a * u.c[0]; y += a * u.c[1]; }
    yield;                                       // now and then, so that the page stays quick
    const off = Math.hypot(x / m, y / m);
    return { ok: off < 1, found: off < 1 ? [] : ["It is heavier on one side."], numbers: [["Middle of the weight", off.toFixed(3) + " from the middle"]] };
  } });
```

Say honestly what your way has in common with the engine. When you cannot judge a layout, return `ok: null`. Your answer is one among others: it is never right by default either.

## Distances in custom geometries
`clearance` must return a number for every pair. `NaN` means undefined, and the engine refuses the placement. Return `Infinity` if two
units can never touch.

## Quiet notes
`FDIP.addNote(code, text)` records a technical detail under the run history. It appears on the main screen only in expert
mode, which is off by default. Use it for anything most people can ignore. Keep the main screen for things that stop or change what the person is doing.

## Sweep sets
Every number or on/off setting your settle stage declares in `params` can be varied in a sweep set, without extra work. Read it from
`ctx.params`, not from your own screen state, or the set will compare identical runs.

## Finished runs
`FDIP.onRunComplete(fn, key)` calls `fn` after every sweep with the run's Blueprint, frozen all the way down. Use it to read results;
`onSweepComplete` is for changing what is on screen. `FDIP.blueprint.diff(a, b)` says what differs between two Blueprints.

## Opened runs
`FDIP.getLeader()` may be a run from someone else's file. Treat its text as untrusted: put formulas on the page with `textContent`, and never
evaluate them. `FDIP.saveRun()` opens the save dialog.
`FDIP.runAgain({ margin: 2 })` starts the run on screen again with those settings changed, and says so first when something cannot be put back.
`FDIP.saveFile(name, data, type)` saves text or a `Blob` of your own to the person's downloads.

## Switching plugins off
History & Health saves the list of switched-off plugins on the server (`.fdip_disabled.json`, or the file named by
`FDIP_DISABLED_FILE`). A plugin can read or change it with `FDIP.getDisabledPlugins()` and
`FDIP.setDisabledPlugins(names)`. `version_history` can never be switched off. Changes apply after a reload.
