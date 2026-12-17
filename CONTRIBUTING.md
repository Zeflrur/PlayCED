# Contributing

Thanks for helping. The project is licensed under the **GNU AGPL v3.0 or later**; by submitting a contribution you confirm you have the right to submit it and agree that it is licensed under the same terms.

## Project layout

| Path | Purpose |
|---|---|
| `fdip_host.py` | Simulator + plugin host |
| `fdip_sandbox.py` | Plugin validation sandbox |
| `fdip_launcher.py`, `install_launcher.py` | Control Center and desktop shortcut installer |
| `bundle_fdip.py` | Builds `fdip_standalone.py` / `fdip_host_V1.0N.py` (N = number of bundled plugins) and the sandbox equivalents |
| `core/fdip_kernel.js` | The engine: no page needed; the host inlines it |
| `plugins/` | Host plugins (see `docs/PLUGINS.md`) |
| `sandbox_plugins/` | Upgrades for the sandbox itself |
| `tests/` | `python3 -m unittest discover -s tests -t "." -v` |
| `tools/` | Developer tools (regenerate the README images) |
| `docs/images/` | README screenshots and the replay animation |
| `ROADMAP.md`, `docs/SESSIONS.md`, `docs/KERNEL_CONTRACTS.md` | Plan of record, session detail and frozen contracts |
| `docs/history/` | Archived logs and facts |

## Ground rules
- Add the standard header to new source files: `# Copyright (c) <year> <you>` and `SPDX-License-Identifier: AGPL-3.0-or-later` (`//` in JavaScript). The tests check this.
- **Zero dependencies.** Python standard library and plain browser JavaScript only.
- **One feature per plugin**, following the skeleton in [docs/PLUGINS.md](docs/PLUGINS.md). Test it in the Lite Sandbox first.
- Run `python3 -m unittest discover -s tests -t "." -v` before opening a pull request. (Node.js is optional; checks that need it are skipped without it.)
- Keep filenames lowercase with underscores; never two files that differ only by case.
- Version-bump a plugin's `meta.version` when you change it, and add a line to `CHANGELOG.md`.

## Keep the docs current

Do this in the same commit as the change.

| When you | Update |
|---|---|
| change behaviour | `CHANGELOG.md`, under Unreleased |
| find a bug or limit | `KNOWN_ISSUES.md`, with the next free KI number |
| fix one | delete it there, write `Fixes KI-n` in the changelog, add a test |
| ship a feature | `FEATURES.md` (merge it into an existing line where you can); remove its roadmap item |
| have a wish or idea | `ROADMAP.md`, in a tier |
| release | group the changelog under the version; check the README summary |

## Commit conventions
Short imperative subject, then why. When an AI tool helped write the change, say so with a trailer:

```
Fix hot-reload duplicating toolbar buttons

addToolbarButton now replaces a button with the same label.

Assisted-by: Claude (Anthropic)
```

(`Assisted-by:` credits a tool without presenting it as a co-author or owner.)

## Regenerating the README images
Developer-only (PlayCED itself stays zero-dependency): `pip install playwright pillow`, `python3 -m playwright install chromium`, then `python3 tools/make_screenshots.py`. Commit the updated `docs/images/` when the interface changes noticeably.
