# PlayCED - An FDIP Engine

**A zero-dependency, offline-first N-dimensional spatial packing, geometric optimization, and visual math-building engine.**

**Runs on:** Linux / SteamOS · Windows · macOS (Python 3.8+ and a modern browser). Nothing to install.

Pick a growth formula `r(n)`, `θ(n)`, sweep it across several attempts, and watch the layouts compete on packing efficiency. Then replay how the winner was built.

**What works today:** circles packed into a circle, square, hexagon or a shape you draw or trace. The engine underneath can check geometry in up to 32 dimensions, but it cannot yet place units in three or more.

> **Status: pre-release (v0.5.0)**, with newer fixes listed under "Unreleased" in the [changelog](CHANGELOG.md). Feedback and issues are welcome.

**Author & Maintainer:** Zeflrur
**License:** GNU AGPL v3.0 or later, see [LICENSE](LICENSE); project names and Verified badges are governed by [TRADEMARK.md](TRADEMARK.md).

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

## Features

- **Sweeps:** several attempts, one after another or side by side, with the leader highlighted.
- **Solve modes:** **Manual** (you set size and count), **Fill** (place until full) and **Fit** (find the smallest container this placement method can fill).
- **Containers:** circle, square, hexagon, click-to-draw polygon, or a traced PNG/JPG silhouette. A finished run keeps its own container until you clear it.
- **Formulas:** editable `r(n)` and `θ(n)` with presets and the constants `pi`, `tau` and `phi`.
- **Spacing:** allow overlap or require a gap, fill leftover space with small units, and clump inward.
- **Results:** winning layout and formula, efficiency by attempt, step-by-step replay and a formula comparison.
- **For programmers:** a shape-blind kernel with pluggable geometries and solve modes, verifiable Blueprints (canonical JSON and SHA-256; produced by Fit runs and `runPipeline`, not yet by every sweep), and energy/QUBO adapters. See the [contracts](docs/KERNEL_CONTRACTS.md).
- **Tools:** a plugin system, a plugin test bench (Lite Sandbox), a single-file bundler and a Control Center launcher.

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

## Where it is going

In order (details in the [roadmap](ROADMAP.md)):

1. **Separate core and face:** the math runs on its own, and the screen is built from small parts you can swap.
2. **Better results:** solve-mode summaries, a larger results window, reloadable run files, and SVG/DXF cut files in real units.
3. **Shapes and showcases:** custom borders and unit shapes, then laser nesting, turbine arrays, 3D slices and more.
4. **Toward 1.0:** themes and accessibility, isolated plugins and a verified hub, native and quantum back ends, a visual block builder and classroom lessons.

## Documentation

| Read | For |
|---|---|
| [ROADMAP.md](ROADMAP.md) | The work queue and what each item is |
| [docs/SESSIONS.md](docs/SESSIONS.md) | What each upcoming piece of work involves |
| [docs/PLUGINS.md](docs/PLUGINS.md) | Writing a plugin |
| [docs/KERNEL_CONTRACTS.md](docs/KERNEL_CONTRACTS.md) | Frozen data contracts |
| [CHANGELOG.md](CHANGELOG.md) | What changed |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Project layout, tests, commit rules |
| [SECURITY.md](SECURITY.md) | Reporting problems |

## Known issues

- Placement is a fast heuristic. For 2 to 9 equal circles, Fit's radius is up to about 14% above the proven optimum.
- Manual and Fill sweeps do not produce a Blueprint yet.
- With the clumping plugin on, a Fit run's Blueprint records the layout from before clumping.
- The theoretical-minimum ring is a rough estimate at small counts.
- Clumping slides units toward the seed (or the centre of mass if the seed pin is off) after gap filling, so it can open gaps that nothing refills.

## Safety and your source

- The servers listen on `127.0.0.1` only and reject requests whose `Host` or `Origin` isn't local.
- **Plugins are JavaScript with full access to the app page.** The sandbox checks them but is not a security boundary. Only install plugins you trust or have read.
- If you run a modified copy for other people, the AGPL asks you to offer them your source: `FDIP_SOURCE_URL=https://example.org/your-fork python3 fdip_host.py`.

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
