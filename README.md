# PlayCED - An FDIP Engine

**A zero-dependency, offline-first N-dimensional spatial packing, geometric optimization, and visual math-building engine.**

**Runs on:** Linux / SteamOS · Windows · macOS (Python 3.8+ and a modern browser)

PlayCED launches straight into its flagship default preset, **2D circle packing**, powered by its shape-blind N-D microkernel (v0.5.0, active by default with `?engine=v1` available as fallback). Underneath, the same kernel handles arbitrary dimensions, pluggable geometries, solve modes, and verifiable mathematical blueprints, while upcoming phases add isolated plugin sandboxing, visual block building, and multi-machine scale-out (see [Where it is going](#where-it-is-going)).

Pick a growth formula `r(n)`, `θ(n)`, sweep an offset across many viewports at once, and watch the layouts compete on packing efficiency (η) against the 90.69 % ideal. Everything runs from the Python 3 standard library plus an HTML5 canvas in your browser: no pip, no npm, no build step. It is designed to run on a Steam Deck / SteamOS as well as ordinary desktops.

> **Status: pre-release (v0.5.0).** Phases K1, K2 (+ K4.5 stage 1), and K3 are live. Active development continues toward v1.0.0; see [Known issues](#known-issues) and [ROADMAP.md](ROADMAP.md). Feedback and issues are welcome.

**Author & Maintainer:** Zeflrur
**License:** GNU AGPL v3.0 or later, see [LICENSE](LICENSE); project names and Verified badges are governed by [TRADEMARK.md](TRADEMARK.md).

## Features

- **Multi-viewport sweeps:** sequential or concurrent, with live leader promotion (green border) and overtake tracking (red border).
- **Formula engine:** editable `r(n)` / `θ(n)` expressions with presets and built-in constants (`pi`, `tau` = 2π, `phi`); top-anchored tangent snapping or raw formula coordinates; bounded or unbounded mode; PNG/JPG silhouette tracing; Gen-1 interstitial step-down placement; hardware throttling presets.
- **Results & analysis:** enlarged winner geometry, efficiency vs. ideal/median chart, slow-motion formula replay, blueprint storage/export and a head-to-head series benchmark.
- **Shape-blind N-D microkernel (dim 1 to 32):** pluggable `default_circle_geometry` and `default_nd_sphere_geometry` with `hyperball`, `hyperbox`, `prism`, `simplex`, and `mesh`/`sdf` containers plus boolean CSG keep-out holes.
- **Solve Modes:** **Manual** (fixed R, r0, N), **Fill Container** (pack until saturated), and **Fit Units** (halving/doubling + bisection search for the smallest container this placement method can fill; it is a heuristic, not a proven optimum).
- **Distilled Solution Blueprint (`schemaVersion: 1`):** RFC 8785 canonical JSON, pure-JS SHA-256 hashing, deterministic event-log verification (`fold` and `recompute` modes), post-settlement effective-fit analysis, and unsigned `BuildIdentity` provenance. Emitted by kernel runs (`runPipeline`, including Fit); Manual and Fill sweeps in the page do not emit one yet.
- **Unified constraint energy & QUBO adapter:** register unit/pair energy terms with finite-difference gradient checks, energy-based settling, and `compileQUBO()` / `decodeQUBO()` adapters.
- **Signed tolerance & clumping:** overlap / tangent / clearance control plus an inward compaction pass.
- **Plugin system:** drop a `.js` file in `./plugins/` (or hot-reload it) to add toolbars, formulas and analyses without touching the core.
- **Lite Sandbox:** a test bench that validates a plugin against synthetic data before you promote it.
- **Bundler:** bakes plugins into a single-file standalone build.
- **Control Center launcher:** one window to start the host, sandbox, safe mode, the bundler and a headless sweep, with no terminal needed.

## Where it is going

The roadmap and frozen design contracts are public: see [ROADMAP.md](ROADMAP.md) and `docs/KERNEL_CONTRACTS.md`. **What comes next after v0.5.0**, in order:

- **Showcase presets (v0.5.5):** laser scrap nesting with keep-out holes, anisotropic turbine-wake arrays, 3D sintering Z-slices, 4D space-time drone corridors, and N-dimensional quasicrystal codebooks.
- **Safer plugins and builds (v0.6.0):** a capability-isolated plugin runtime, AST allow-list CI gate, signed reproducible builds, and a verified plugin hub.
- **Scale-out (v0.7.0 / v0.9.0):** a bridge protocol (`fdip-bridge@1`) for native-language servers and quantum or annealer back ends, a multi-machine scheduler, and a thin-client viewer for Steam Deck and phones.
- **Visual block builder and math atlas (v0.8.0):** snap rules together to define new geometries and algebras (split-complex numbers, Cayley-Dickson algebras, fibre bundles, fractional dimensions).
- **Classroom lessons (v0.8.0):** offline lesson files with automatic checking, kept separate from the community exchange.
- **Community exchange (v0.9.0):** signed static indexes for sharing discoveries, with safe view-only import.

## Screenshots

![Two viewports racing in a multi-viewport sweep; the leader is outlined in green](docs/images/host-sweep.png)

| Circle container | Hexagon container |
|---|---|
| ![Results and analysis for a circular container](docs/images/results-circle.png) | ![Results and analysis for a hexagonal container](docs/images/results-hexagon.png) |

<div align="center">

<table><thead><tr><th align="center">Slow-motion formula replay (with solved coordinates &amp; effective-fit deltas)</th></tr></thead><tbody><tr><td align="center"><img src="docs/images/replay.gif" alt="Slow-motion formula replay (with solved coordinates and effective-fit deltas)" /></td></tr></tbody></table>

</div>

| Control Center | Plugin Sandbox |
|---|---|
| ![The Control Center launcher](docs/images/launcher.png) | ![The Lite Sandbox validating a plugin](docs/images/sandbox.png) |

*Images are generated from the running apps by `tools/make_screenshots.py`.*

## Quick start

Requires **Python 3.8+**. Nothing to install.

```bash
git clone https://github.com/Zeflrur/PlayCED.git
cd PlayCED
python3 fdip_launcher.py        # opens the Control Center in your browser
```

or start a component directly:

```bash
python3 fdip_host.py            # simulator on http://127.0.0.1:8765  (optional: pass a port)
python3 fdip_sandbox.py         # plugin test bench on a free port
python3 bundle_fdip.py          # build single-file standalone releases
python3 install_launcher.py     # create a desktop / app-menu shortcut (Linux/SteamOS, Windows, macOS)
```

`FDIP_SAFE_MODE=1 python3 fdip_host.py` starts the core simulator with all plugins disabled, which is useful if a plugin ever breaks the UI.

## Project layout

| Path | Purpose |
|---|---|
| `fdip_host.py` | Simulator + plugin host |
| `fdip_sandbox.py` | Plugin validation sandbox |
| `fdip_launcher.py`, `install_launcher.py` | Control Center and desktop shortcut installer |
| `bundle_fdip.py` | Builds `fdip_standalone.py` / `fdip_host_V1.0N.py` (N = number of bundled plugins) and the sandbox equivalents |
| `plugins/` | Host plugins (see the skeleton below) |
| `sandbox_plugins/` | Upgrades for the sandbox itself |
| `tests/` | `python3 -m unittest discover -s tests -t "." -v` |
| `tools/` | Developer tools (regenerate the README images) |
| `docs/images/` | README screenshots and the replay animation |
| `ROADMAP.md`, `docs/KERNEL_CONTRACTS.md` | Plan of record and the frozen design contracts for the upcoming kernel |

## Writing a plugin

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

Host API highlights: `getLeader`, `getSessions`, `getConfig`, `registerFormula`, `addToolbarButton`, `addCompletionAction`, `onSweepComplete`, `openPluginModal` / `closePluginModal`, `theoreticalMinRadius` / `theoreticalRadiusFor`, and the shared drawing helpers `getContainerOutline`, `renderLayout`, `fitCanvas`, `watchCanvas` (draw through these and your plugin automatically handles every container shape, resizing and high-DPI screens). Re-registering a toolbar button with the same label replaces it, and `onSweepComplete(fn, key)` replaces a hook with the same key, so hot reloads never duplicate things.

Paste your plugin into the Sandbox to validate it, then use **Push to FDIP Host**. Never write the literal string `window.FDIP` inside a *sandbox* upgrade (split it as `"window." + "FDIP"`), or the router will treat it as a host plugin.

## Security notes

- The servers listen on `127.0.0.1` only and reject requests whose `Host` or `Origin` isn't local, so other websites open in your browser cannot install plugins or start processes.
- **Plugins are JavaScript that runs inside the app page with full access to it.** The sandbox is a *validation bench*, not a security boundary. Only install plugins you trust or have read. An isolated plugin runtime is planned (see the roadmap).
- See [SECURITY.md](SECURITY.md) for how to report problems.

## About dialog and source code

Every PlayCED page has an **About** link (license notice, no-warranty statement, link to the source code, credits, and a *Copy version info* button that copies only versions, browser and plugin names). If you run a modified copy for other people, the AGPL asks you to offer them your source: point the dialog at it with `FDIP_SOURCE_URL=https://example.org/your-fork python3 fdip_host.py`.

## Known issues

- Placement is a fast heuristic. For 2 to 9 equal circles, Fit's radius is up to about 14% above the proven optimum.
- With the clumping plugin installed, a Fit run's Blueprint records the layout before clumping.
- The `v2` engine reproduces 0.3.1 placement; the golden record detects changes and does not prove correctness.
- The R_theo reference is still a rough estimate, looser than best-known packings at small N (roadmap 2.2).
- Inward clumping slides units straight toward the centre only, so it will not rearrange a layout sideways to squeeze out more space.

## License

FDIP Engine is free software under the **GNU Affero General Public License v3.0 or later (AGPL-3.0-or-later)**. In plain terms (this is a summary, not legal advice; the LICENSE file is what counts):

- You may use, study, modify and share it, including commercially.
- If you distribute it, or offer a modified version to users over a network, you must make the corresponding source code available to them under the same license. It cannot be turned into closed-source software.
- Copyright notices and attribution must be kept.

Plugins: how the AGPL applies to separately written plugins that are loaded into the app is a question this project is still settling; see the plugin policy item in [ROADMAP.md](ROADMAP.md). Until then, plugins listed by this project must be released under an open-source license compatible with the AGPL.

Versions released before 0.2.2 (0.1.0 - 0.2.1) were published under the MIT License; copies obtained under that license remain available under it. Version 0.2.2 and later are AGPL-3.0-or-later.

**Names and badges.** *PlayCED* and *FDIP Engine* are project marks, and the "Verified" badges are reserved to official builds and the official plugin catalog. The AGPL covers the code, not the names. Descriptive attribution is welcome: a fork may call itself "*Your Name* — based on FDIP Engine", and a plugin may say "for PlayCED" or "FDIP-compatible". The full policy is in [TRADEMARK.md](TRADEMARK.md); this is a summary, not legal advice. Wherever PlayCED is not just the logo or the short form, the full name is **PlayCED - An FDIP Engine**.

## Acknowledgments & authorship

Core geometric framework (FDIP / τ = 2π), system architecture, and feature specifications designed by **Zeflrur**. Code scaffolding and iterative modular implementation assisted by **Gemini (Google AI)** (Session Ref. FDIP-SANDBOX-PIPELINE-TAU) and **Claude (Anthropic)**. Roadmap and feature brainstorming ([IDEAS.md](IDEAS.md), marked with a star in the roadmap) by **Claude (Anthropic)**. These AI systems were used as development tools; they are credited here for transparency and are not authors, owners or licensors of this project.
