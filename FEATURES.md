# PlayCED - An FDIP Engine: Features

What works today, listed once each. Planned work is in the [roadmap](ROADMAP.md), problems in
[known issues](KNOWN_ISSUES.md), and the history of changes in the [changelog](CHANGELOG.md).

## Sweeps and solve modes
- **Sweeps:** several attempts, one after another or side by side, with the leader highlighted.
- **Manual, Fill, Fit:** you set size and count; place until full; or find the smallest container this method can fill.
- **Launcher sweep:** ranks many offsets without drawing them, on the same engine as the app.

## Containers and formulas
- **Containers:** circle, square, hexagon, click-to-draw polygon, or a traced PNG/JPG silhouette.
- **Kept results:** a finished run keeps its container and settings until you clear it.
- **Formulas:** editable `r(n)` and `θ(n)` with presets and `pi`, `tau`, `phi`.

## Spacing
- Allow overlap or require a gap.
- Clump units inward, then fill leftover space with small units.

## Results
- Winning layout and formula, efficiency by attempt, step-by-step replay, formula comparison.
- Container-shaped drawing that stays undistorted when resized.
- About window with version, licence, source link and credits.

## Records and verification
- Only finished sweeps can be saved; stopping one leaves no record.
- Every Manual, Fill and Fit sweep on the main engine that runs to the end writes a Blueprint.
- Blueprints use canonical JSON and SHA-256, and can be replayed to check them.

## For programmers
- One engine file with no page needed (`core/fdip_kernel.js`), including `run(request)`.
- Pluggable geometries and solve modes, checked in up to 32 dimensions (units are placed in 2D only).
- Energy and QUBO adapters. See the [contracts](docs/KERNEL_CONTRACTS.md).

## Tools
- Plugin system with hot reload, plugin test bench (Lite Sandbox), single-file bundler, Control Center, shortcut installer.
- **Backup engine:** add `?engine=v1` to the app address. Manual mode only, no Blueprint.
