# Contributing

Thanks for helping. The project is licensed under the **GNU AGPL v3.0 or later**; by submitting a contribution you confirm you have the right to submit it and agree that it is licensed under the same terms. **Code from outside is not taken in yet:** contributors will sign an agreement that keeps the source open whatever happens to the license ([what it has to say](docs/CLA_PLAN.md)). Reports, ideas and plugins of your own are welcome now. What PlayCED believes in is one list: [PRINCIPLES.md](docs/PRINCIPLES.md). Community expectations and how to report problems are in [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Project layout

| Path | Purpose |
|---|---|
| `fdip_host.py` | Simulator + plugin host |
| `fdip_sandbox.py` | Plugin validation sandbox |
| `fdip_launcher.py`, `install_launcher.py` | Control Center and desktop shortcut installer |
| `bundle_fdip.py` | Builds `fdip_standalone.py` / `fdip_host_V1.0N.py` (N = number of bundled plugins) and the sandbox equivalents |
| `core/fdip_kernel.js` | The engine: no page needed; the host inlines it |
| `plugins/` | Host plugins (see `docs/PLUGINS.md`) |
| `sandbox_plugins/` | Your own upgrades for the sandbox itself (empty at first) |
| `faces/` | The small screens as HTML, and `face.css`, the look of every screen |
| `tests/` | `python3 -m unittest discover -s tests -t "." -v` |
| `tools/` | Developer tools (regenerate the README images) |
| `docs/images/` | README screenshots and the replay animation |
| `ROADMAP.md`, `docs/SESSIONS.md`, `docs/KERNEL_CONTRACTS.md` | Plan of record, session detail and frozen contracts |
| `docs/history/` | Archived logs and facts |

## Ground rules
- Add the standard header to new source files: `# Copyright (c) <year> <you>` and `SPDX-License-Identifier: AGPL-3.0-or-later` (`//` in JavaScript). The tests check this.
- **Zero dependencies.** Python standard library and plain browser JavaScript only.
- **Colors have names.** They stand in `faces/face.css`, once. A screen or plugin writes `var(--sky)`, not the number (checked). Only drawing on a canvas needs numbers.
- **One feature per plugin**, as the [guide](docs/PLUGIN_AUTHORING.md) shows. Test it in the Lite Sandbox first.
- Run `python3 -m unittest discover -s tests -t "." -v` before opening a pull request. (Node.js is optional; checks that need it are skipped without it.)
- **While you work, `python3 tools/test_cards.py` is quicker.** Every test is a card. The first run watches what each one reads and keeps it in `.fdip_tests.json`; from then on only the cards run whose files have changed, the quick ones first. `--plan` says what would run and why, `--why NAME` what a test depends on, `--all` runs everything. What it cannot watch counts as changed, and a few kept cards run each time to see whether the choice was right. Before a release, run all.
- Keep filenames lowercase with underscores; never two files that differ only by case.
- **Say what a file is for, and what it works with.** The header of each file starts with that sentence. `tools/make_repo_map.py` collects them in [docs/REPO_MAP.md](docs/REPO_MAP.md) and finds in the code which files use which; a test refuses a file without one. In the app, "Report a problem" shows the same for one button or box. A plugin may be written as short as you like, but it is shown there too.
- Version-bump a plugin's `meta.version` when you change it, and add a line to `CHANGELOG.md`.

## Working with AI helpers

Jobs are small task cards in `tasks/`, one owner each, with the files it may change. See `tasks/README.md`.
Give a helper the card, `docs/REPO_MAP.md` and only the files named in the card. Check cards with
`python3 tools/check_tasks.py`; build a card bundle with `python3 tools/card_table.py bundle T-0001`; see the cards as stacks with `python3 tools/card_table.py serve`; write a session handoff with `python3 tools/card_table.py handoff --write`; build a review bundle with `python3 tools/make_audit_pack.py` when the audit meter (`card_table.py meter`) says so.

## Release numbers

`SUITE.TIER.FEATURE.FIX`, for example `0.7.2.1`. **Every change to the repository gets a number**: features, fixes,
tests, tools and docs alike. The biggest kind of change decides, and every place to its right goes back to 0.
`python3 tools/bump_version.py KIND --by WHO --label TEXT` does the bookkeeping. WHO is the AI model that wrote the change, or Zeflrur.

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
- **First the record of AI models has to be complete.** `python3 tools/find_models.py --status` says what is missing. The same tool reads chat exports on your computer and finds which model each chat used, or takes a note of what you know. Only Zeflrur says that it is complete (`--complete`).
- **`python3 tools/make_release.py` makes everything a Release needs** from the last commit: the single-file programs, their checksums and the text, in `dist/`. Then it says where to click. Add `--since VERSION` with the last Release, so the text tells only what came after it.
- **Before `1.0.0.0` every Release is marked "Pre-release"** (a checkbox on GitHub), so nobody takes it for the first full release. `1.0.0.0` is the first Release that is not, and the one GitHub shows as the latest.
- **Zenodo** keeps a copy of every published Release and gives it a DOI, pre-releases too (looked up 2026-12-26). It takes only what is published after the repository was switched on in Zenodo's settings, and a copy can never be deleted, so publish when the tests are green. Title, author, license and text come from `CITATION.cff`. After the first Release put the DOI for all versions into the project: `python3 tools/bump_version.py doi 10.5281/zenodo.NUMBER`, and make that a FIX release.

**Sections** (add a row when a new section is born; that is itself a TIER release):

| Section | Covers |
|---|---|
| Kernel | the engine, records, verification, solve modes |
| Input and output | files in and out, imports, exports, cut files |
| Displays | screens, results, replay, charts |
| Runs | saved runs, comparing, sweep sets |
| Studio | drawing and design |
| Three dimensions | placing and showing units in three dimensions and more |
| Report | works to show others: web, page, sheet, presentation |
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
| `data/news.json` | "What's new": the few things a person would notice, in one to three short sentences each | a FEATURE or TIER number brings something to see |
| `docs/SESSIONS.md` | What each queue row involves | a row's scope or status changes |
| `HANDOFF_PASSOFF.md` | Where things stand | end of every session |
| `docs/SCREENSHOTS.md` and `docs/images/` | Picture backlog and pictures | the screen changes, or a picture is missing |
| `docs/KERNEL_CONTRACTS.md`, `docs/PLUGINS.md`, `API_SURFACE.md` | Engine and plugin interfaces | an interface changes |
| `docs/KEPT_IDEAS.txt` | The size of each section of `IDEAS.md` (generated) | a section is added or grows: run `python3 tools/check_docs.py --write` |
| `docs/REPO_MAP.md`, `data/shipped_plugins.json` | Every function, one line each; the built-in plugins and their hashes (generated) | code changes: run `python3 tools/make_repo_map.py`. While you change a built-in plugin, start the app with `FDIP_DEV=1` |
| `SOURCES.md` | Whose work PlayCED uses: numbers, proofs, methods, formats, and where | a number, table or method from someone else is added, also when it was only studied |
| `data/citations.json` | The citation page: the same works as references, and who worked on which release | the same moment; `tools/check_docs.py` compares the two |
| `docs/PRINCIPLES.md` | What PlayCED believes in, and where two rules pull against each other | the maintainer adds, changes or drops a principle |
| `docs/CLA_PLAN.md` | What the agreement with contributors has to say | a decision about licenses falls |
| `CITATION.cff` | How to cite PlayCED | never by hand: `bump_version.py` sets its version and date |
| `SECURITY.md`, `CODE_OF_CONDUCT.md`, `TRADEMARK.md` | Policy | only when the policy changes |

### Every patch

- **Something added:** a section in `FEATURES.md` with what it is for, the steps and a picture. If a picture makes no sense, write `**No picture:**` and why; if it has to wait, add a row to `docs/SCREENSHOTS.md`. Then a changelog entry, and the item leaves the roadmap.
- **Promoting an idea to the roadmap (Rules 1 & 34, decided 2026-12-28):** an idea moves from `IDEAS.md` into `ROADMAP.md` only with one plain sentence saying who needs it and for what.
- **A bug found:** `KNOWN_ISSUES.md` with steps and a picture (or the reason there is none), even when the fix comes later. If a fix is planned, name the roadmap item.
- **The status block** in `ROADMAP.md` has four lists: recently added, what's next, not yet approved, and bugs you may notice. Update it there, then run `python3 tools/check_docs.py --write` to copy it to `README.md` and `IDEAS.md`.
- **A decision by the maintainer** goes into the roadmap item it settles, with its date, and leaves "not yet approved".

## Writing rules for the docs

`python3 tools/check_docs.py --check` tests the ones marked (checked), and so does the test suite.

- **Plain words, short sentences.** Say what a thing does before how it works.
- **Real Markdown.** Lists use `- ` or `1. `, never a pasted `•` (checked). Leave a blank line around headings in `ROADMAP.md` and `IDEAS.md` (checked). No spaces at the end of a line (checked). Maths is written with ordinary characters (η, ε, n²), not codes such as `\eta` (checked).
- **One look per kind of entry.** Roadmap items are table rows: ID, item, size, notes. Ideas are `- **Name** [S]: what it is. Trap: what to watch.` Every table row has as many cells as its header (checked).
- **Pasted text is edited first.** Text from an AI chat or another tool loses its chat phrases ("Here is...", "Let me know...", "yours") (common ones checked) and gets the same formatting as the rest. Keep the credit and the date. Its wording and its ideas stay.
- **Approved ideas are never quietly removed or shortened,** whoever disagrees with them. Only the maintainer removes one, and the changelog says so. `docs/KEPT_IDEAS.txt` records the size of every section of `IDEAS.md`, and a check fails if one disappears or shrinks (checked). This includes the neural-network work in 16.3, which is checked in the roadmap too.
- **Say it once.** Give details in one file and link to them.
- **Dates and numbers are real.** No promise of a date, and no number from memory.

## Commit conventions
Short imperative subject, then why. When an AI tool helped write the change, say so with a trailer:

```
Fix hot-reload duplicating toolbar buttons

addToolbarButton now replaces a button with the same label.

Assisted-by: Claude Opus 5.6 (Anthropic)
```

(`Assisted-by:` credits a tool without presenting it as a co-author or owner. Name the model, not only its maker.)

## Regenerating the README images
Developer-only (PlayCED itself stays zero-dependency): `pip install playwright pillow`, `python3 -m playwright install chromium`, then `python3 tools/make_screenshots.py`. Commit the updated `docs/images/` when the interface changes noticeably.
