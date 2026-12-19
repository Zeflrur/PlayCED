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

## Switching plugins off
History & Health saves the list of switched-off plugins on the server (`.fdip_disabled.json`, or the file named by
`FDIP_DISABLED_FILE`). A plugin can read or change it with `FDIP.getDisabledPlugins()` and
`FDIP.setDisabledPlugins(names)`. `version_history` can never be switched off. Changes apply after a reload.
