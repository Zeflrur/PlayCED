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

## Working with AI helpers

Jobs are small task cards in `tasks/`, one owner each, with the files it may change. See `tasks/README.md`.
Give a helper the card, `docs/REPO_MAP.md` and only the files named in the card. Check cards with
`python3 tools/check_tasks.py`; build a card bundle with `python3 tools/card_table.py bundle T-0001`; see the cards as stacks with `python3 tools/card_table.py serve`; write a session handoff with `python3 tools/card_table.py handoff --write`; build a review bundle with `python3 tools/make_audit_pack.py` when the audit meter (`card_table.py meter`) says so.

## Release numbers

`SUITE.TIER.FEATURE.FIX`, for example `0.7.2.1`. **Every change to the repository gets a number**: features, fixes,
tests, tools and docs alike. The biggest kind of change decides, and every place to its right goes back to 0.
`python3 tools/bump_version.py KIND --label TEXT` does the bookkeeping.

| Place | Goes up for | Example |
|---|---|---|
| **SUITE** | a full release of the suite or its packages. `1.0.0.0` is the planned release gate; later, a suite-wide rework | 0.9.4.2 to 1.0.0.0 |
| **TIER** | a tier-level update: a new section of the product, or a major step in one (see the sections below) | 0.6.3.0 to 0.7.0.0 |
| **FEATURE** | things added, big or small, and larger changes made for efficiency | 0.7.0.0 to 0.7.1.0 |
| **FIX** | everything else that changes the repository: bug fixes, tests, tools, docs and small corrections | 0.7.1.0 to 0.7.1.1 |

The changelog heading says which kind: `## 0.7.1.4 - 2026-12-20 - Tests`, or `Fix`, `Tools`, `Docs`, or several
(`Tools, tests`). A TIER heading names its section: `## 0.7.0.0 - 2026-12-20 - Tier: Studio`.

### Tags and GitHub Releases

- **Every number gets a git tag** (`git tag v0.7.1.4`). A tag is a marker, not a release.
- **A GitHub Release is a milestone,** not every number. Publish one for each TIER or SUITE number, and for any other number worth announcing, with the standalone bundles from `bundle_fdip.py` attached.
- **Before `1.0.0.0` every Release is marked "Pre-release"** (a checkbox on GitHub), so nobody takes it for the first full release. `1.0.0.0` is the first Release that is not, and the one GitHub shows as the latest.
- Archiving services such as Zenodo can make a DOI for each published Release, so a Release for every number would make a great many.

**Sections** (add a row when a new section is born; that is itself a TIER release):

| Section | Covers |
|---|---|
| Kernel | the engine, records, verification, solve modes |
| Input and output | files in and out, imports, exports, cut files |
| Displays | screens, results, replay, charts |
| Studio | drawing and design |
| Examples | implementation examples such as gardening, drones, robot arms and wire |
| Tools | plugins, sandbox, launcher, bundler |

Any place may reach two, three or more digits: parts are compared as numbers, so 0.10.0.0 comes after 0.9.0.0.
Before `1.0.0.0` a rework or breaking change raises TIER, with "Breaking:" in the changelog. Earlier numbers keep
their numbers (0.6.0.1 stays 0.6.0.1) and are not renumbered.

**Publish a Release sooner rather than later.** The tests print a reminder after 12 numbered changes since the last
TIER number, or when a place reaches 100.

To number a change: write its changelog entry under "Unreleased", run `bump_version.py`, run the tests, commit, tag.
Plugins keep their own version numbers.

## Keep the docs current

Before finishing any change or session, go down the **whole** list, not only the file nearest the change.

| File | Holds | Update when |
|---|---|---|
| `README.md` | The short introduction | something a new person would notice changes |
| `FEATURES.md` | What works today, with use, steps and picture | a feature ships or behaves differently; merge repeats |
| `KNOWN_ISSUES.md` | Open bugs and limits, with steps and picture | found: add the next KI number. Fixed: delete, write `Fixes KI-n`, add a test |
| `ROADMAP.md` | What will be built, in order | a wish arrives, plans move, or an item ships (remove it) |
| `IDEAS.md` | Thinking behind roadmap items | there is brainstorming worth keeping |
| `CHANGELOG.md` | What changed | every change, under its number |
| `docs/SESSIONS.md` | What each queue row involves | a row's scope or status changes |
| `HANDOFF_PASSOFF.md` | Where things stand | end of every session |
| `docs/SCREENSHOTS.md` and `docs/images/` | Picture backlog and pictures | the screen changes, or a picture is missing |
| `docs/KERNEL_CONTRACTS.md`, `docs/PLUGINS.md`, `API_SURFACE.md` | Engine and plugin interfaces | an interface changes |
| `docs/REPO_MAP.md` | Every function, one line each (generated) | code changes: run `python3 tools/make_repo_map.py` |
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
