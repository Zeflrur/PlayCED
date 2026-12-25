# Writing a PlayCED plugin

## Skeleton

```javascript
// @visualTitle: Example Feature
// Plugin: example_feature.js - short description
(function(FDIP) {
  const MODULE = {
    meta: { name: "example_feature", version: "1.0.0", requires: ["getLeader", "openPluginModal", "addCompletionAction"] },
    validate(api) {
      const missing = this.meta.requires.filter(fn => typeof api[fn] !== "function");
      return { ok: missing.length === 0, missing };
    },
    dryRun(mock) {
      const w = mock.getLeader();
      return (w && w.units && w.units.length) ? { ok: true } : { ok: false, reason: "No leader units" };
    },
    mount(api) {
      api.addCompletionAction("Run My Feature", () => {
        const w = api.getLeader();
        api.openPluginModal(`<h3>Winner</h3><p>η = ${(w.eta * 100).toFixed(2)}%</p>
          <button onclick="FDIP.closePluginModal()">Close</button>`);
      });
    }
  };
  const api = FDIP || window.FDIP;
  if (!api) return;
  if (api.registerSkeleton) api.registerSkeleton(MODULE);
  else if (MODULE.validate(api).ok) MODULE.mount(api);
})(typeof FDIP !== "undefined" ? FDIP : window.FDIP);
```

Host API highlights: `getLeader`, `getSessions`, `getConfig`, `registerFormula`, `addToolbarButton`, `addCompletionAction`, `onSweepComplete`, `openPluginModal` / `closePluginModal`, `theoreticalMinRadius` / `theoreticalRadiusFor`, and the shared drawing helpers `containsCircle`, `getAllowedOverlapUnits`, `getContainerOutline`, `renderLayout`, `fitCanvas`, `watchCanvas` (draw through these and your plugin automatically handles every container shape, resizing and high-DPI screens). Re-registering a toolbar button with the same label replaces it, and `onSweepComplete(fn, key)` replaces a hook with the same key, so hot reloads never duplicate things.

Paste your plugin into the Sandbox to validate it, then use **Push to FDIP Host**. Never write the literal string `window.FDIP` inside a *sandbox* upgrade (split it as `"window." + "FDIP"`), or the router will treat it as a host plugin.

A plugin is one `.js` file in `./plugins/`; hot reload picks it up. A longer copyable skeleton is in
[plugin_skeleton_template.txt](plugin_skeleton_template.txt), and every host function is listed in
[API_SURFACE.md](../API_SURFACE.md).

**Coming change:** screen parts will get their own contract (queue row 6 in the [roadmap](../ROADMAP.md)), where a
part sees only the request and the result record.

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

## Distances in custom geometries
`clearance` must return a number for every pair. `NaN` means undefined, and the engine refuses the placement. Return `Infinity` if two
units can never touch.

## Quiet notes
`FDIP.addNote(code, text)` records a technical detail in the Attempt Ledger. It appears on the main screen only in expert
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

## Switching plugins off
History & Health saves the list of switched-off plugins on the server (`.fdip_disabled.json`, or the file named by
`FDIP_DISABLED_FILE`). A plugin can read or change it with `FDIP.getDisabledPlugins()` and
`FDIP.setDisabledPlugins(names)`. `version_history` can never be switched off. Changes apply after a reload.
