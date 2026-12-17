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

## Release numbers

`MAJOR.FEATURE.SMALL.FIX`. Every delivered change that alters behaviour gets one; the biggest kind of change decides,
and the parts to its right go back to 0.

| Change | Part that goes up | Example |
|---|---|---|
| fixes only | FIX | 0.7.0.0 to 0.7.0.1 |
| a small feature or an improvement to one | SMALL | 0.7.0.1 to 0.7.1.0 |
| a major feature | FEATURE | 0.7.1.0 to 0.8.0.0 |
| docs or tests only | none | |
| the release gate | 1.0.0.0 | only when the roadmap's gate passes |
| after 1.0.0.0, a suite-wide rework or breaking change | MAJOR | 1.4.2.0 to 2.0.0.0 |

Any part may run to two, three or more digits: parts are compared as numbers, so 0.10.0.0 comes after 0.9.0.0.
Before 1.0.0.0 a rework or breaking change raises FEATURE, with "Breaking:" in the changelog. 0.6.0 counts as 0.6.0.0.

**Release sooner rather than later.** A long list of unreleased changes, or a part reaching 100, means releases are
waiting too long. The tests print a reminder at 10 unreleased entries or a part of 100.

To release: set `VERSION` in the three `fdip_*.py` apps, date the changelog entry, update the README status line, then
tag it (`git tag v0.7.0.0`). Plugins keep their own version numbers.

## Keep the docs current

Before finishing any change or session, go down the **whole** list, not only the file nearest the change.

| File | Holds | Update when |
|---|---|---|
| `README.md` | The short introduction | something a new person would notice changes |
| `FEATURES.md` | What works today, with use, steps and picture | a feature ships or behaves differently; merge repeats |
| `KNOWN_ISSUES.md` | Open bugs and limits, with steps and picture | found: add the next KI number. Fixed: delete, write `Fixes KI-n`, add a test |
| `ROADMAP.md` | What will be built, in order | a wish arrives, plans move, or an item ships (remove it) |
| `IDEAS.md` | Thinking behind roadmap items | there is brainstorming worth keeping |
| `CHANGELOG.md` | What changed | every change in behaviour |
| `docs/SESSIONS.md` | What each queue row involves | a row's scope or status changes |
| `HANDOFF_PASSOFF.md` | Where things stand | end of every session |
| `docs/SCREENSHOTS.md` and `docs/images/` | Picture backlog and pictures | the screen changes, or a picture is missing |
| `docs/KERNEL_CONTRACTS.md`, `docs/PLUGINS.md`, `API_SURFACE.md` | Engine and plugin interfaces | an interface changes |
| `SECURITY.md`, `TRADEMARK.md` | Policy | only when the policy changes |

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
