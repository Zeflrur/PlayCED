# PlayCED - An FDIP Engine: Handoff (v0.3.1, contracts approved 2026-12-01)

Maintainer: Zeflrur. Code: AGPL-3.0-or-later (maintainer keeps `LICENSE`; release zips omit it - never overwrite it). Assistance credited: Gemini (Google AI, ref FDIP-SANDBOX-PIPELINE-TAU), Claude (Anthropic). Plan of record: `ROADMAP.md`. Frozen schemas and contracts: `docs/KERNEL_CONTRACTS.md` (K1.8). Reasoning/ideas: `IDEAS.md`.

## Commands
- **Tests:** `python3 -m unittest discover -s tests -t "." -v` (47 tests; browser tests skip without `playwright`+Chromium, JS checks skip without `node`)
- Run: `python3 fdip_launcher.py` (or `fdip_host.py [port]`, `fdip_sandbox.py`); build: `python3 bundle_fdip.py [--root DIR]`; README images: `python3 tools/make_screenshots.py` (needs playwright + pillow)
- Commit trailer: `Assisted-by: Claude (Anthropic)`. Generated builds are git-ignored (attach to Releases).

## Status
- **Code:** unchanged at 0.3.1. Done: 1.1 round canvases, 1.2 container outlines (0.3.0); 1.5 README images + replay GIF, 1.6 About dialog (0.3.1). Open: 1.3 replay from solved coordinates; **1.4 UI cleanup (NOT done)** (the earlier session request said "1.4 and 1.5"; the work delivered was 1.5 and 1.6).
- **Design (2026-12-01, four sessions, all approved):** N-dimensional kernel contracts, pipeline, solver driver, constraint energy, Blueprint/EffectiveFit/EventLog, scale-out interfaces (BatchExecutor, PackBuffer, compileQUBO), capability-isolated plugin runtime. Written up in `docs/KERNEL_CONTRACTS.md`; merged into `ROADMAP.md` as Phases K1-K6.
- **Approved deltas (integrated 2026-12-01):** D1 brand and build provenance (K4.5; contracts section 10.11) and D2 polyglot server and quantum bridge (K1.9 spec, Phase K6; contracts section 9.4). **Approved 2026-12-03:** `Primitive.tag`, Phases K7 (block builder, atlas, axiom sweep, lessons), K8 (scheduler, streaming), K9 (community exchange), K10 candidates and the v1.0.0 release gate (contracts sections 14 to 18; roadmap triage is a proposal awaiting your edits).
- **Facts (2026-12-05):** ten 0.3.1 facts recorded by read-only audits (section "Facts recorded" below); Sessions 1 and 1B are done. Four more read-only facts (11 to 14) are asked in Session 1C. **Approved 2026-12-05:** contract amendments A1 to A8, the v1.0.0 triage, the opt-in non-loopback exception, and `LICENSE` plus `TRADEMARK.md` in the signed manifest from 1.0.
- **Progress snapshot:** see the table in `ROADMAP.md`.
- **Done and committed (2026-12-06):** repo hygiene and docs sync; the golden record (`tools/golden_harness.py`, `tools/record_golden.py`, `tests/fixtures/golden_0_3_1.json`, `tests/test_kernel_golden.py`); the PlayCED rename as version 0.3.2. 56 tests pass.
- **Finding:** exact eta ties between attempts are structural in 0.3.1 (eta depends only on unit counts), so the winner rule matters in practice; the contracts now say how it is tested.
- **In progress, not in the repo yet:** the kernel (geometry, validators and `Overlay`, stage registry, attempt runner with the legacy stages, Manual driver, `runPipeline`, `InlineExecutor`, `PackBuffer`) exists as five JavaScript parts outside the repo history (see `SESSION_HANDOFF_2026-12-06.md`). Verified so far: the geometry predicates match 0.3.1 on 400,000 fuzz cases; the data layer works. Not yet verified: exact equality with the golden record (attempt 1 gives 1,218 fillers against the golden 1,220).
- **Next (superseded by the line above):** Session 1C, then the golden record (Session 2), then the rename (R1, R2), then Build 1 to Build 5.
- Plugins: core_ui_layout 1.0.6, hot_reload 1.0.0, step2a/2b/2c 1.1.0, step3 1.0.1, tolerance_and_clumping 1.1.1, ui_drawer_toggle 1.0.4, version_history (no meta). Sandbox upgrades: 8.

## Architecture
Stdlib Python servers (127.0.0.1 only; reject foreign Host/Origin) serve single-page apps: host (`window.FDIP`, plugins in `plugins/`), sandbox (`window.SANDBOX`, mock host API), launcher (starts/stops, bundler, headless sweep). Bundler bakes plugins into single-file builds (`V1.0N`, N = plugin count). Host plugin API: `getLeader/getSessions/getConfig`, `registerFormula`, `addToolbarButton`/`addCompletionAction` (replace by label), `onSweepComplete(fn,key)`, `openPluginModal`, `theoreticalMinRadius`/`theoreticalRadiusFor`, rendering: `getContainerOutline`, `renderLayout`, `fitCanvas`, `watchCanvas`, `layoutPrefs`. The sandbox mock in `fdip_sandbox.py` must mirror every API addition (a test validates each plugin there).

## NEXT: v0.4.0 - shape-blind microkernel (feature pause)
Implement **K1.1 `runPipeline`**, **K1.2 N-D geometry/container/projector contract**, **K1.3 `registerSolverMode`**, **K1.6 `BatchExecutor` (InlineExecutor only)** and **K1.7 `PackBuffer`** in `fdip_host.py`, plus the spec-only K1.8 JSON Schema export and K1.9 bridge conformance vectors, then K1.4-K1.5. Spec: `docs/KERNEL_CONTRACTS.md` (exact shapes) and ROADMAP.md Tier K (scope).

**Version map:** K1 = v0.4.0; K2 + K4.5 stage 1 (unsigned build identity) = v0.4.5; K3 = v0.5.0; K5 = v0.5.5; K4 + K4.5 stage 2 (signing) = v0.6.0; K6 = v0.7.0; K7 = v0.8.0; K8 + K9 = v0.9.0; release gate = v1.0.0 (K10 after 1.0).

### Facts recorded (2026-12-05, read-only audit of 0.3.1)
Source: `fdip_host.py`, `fdip_launcher.py`, `tests/test_repo.py`. These facts decide how the new kernel must reproduce the old behaviour.

1. **Attempts.** Numbered from 1 by `nextAttemptIdx++` up to `totalAttempts` (`maxAttemptsNum`, default 6). Offset grows as `(idx - 1) * jitter` (`offsetStepNum`, default 0.18). Each starts with `stepK: 1` and one seed unit (`step: 0`). Sequential mode runs one session; parallel mode runs up to `viewportCountNum`.
2. **Leader.** Strict `>` on raw `eta` (`if (s.eta > best.eta) best = s`). `updateLeaderPromotion` **mutates the `sessions` array in place** (`splice` then `unshift`), moving the leader to index 0, so on exact ties the incumbent wins. `findTopSeed(r0)` scans `y` from `R - r0` down to `-R + r0` in steps of 1.0, trying `x = 0`, then `-dx`, then `+dx` for `dx` = 1.0 up to `R`.
3. **Retries.** `applyInterstitialStepDown` has no retry counter: one deterministic grid scan over `[-scanR, scanR]` with `step = Math.max(r1 * 1.15, 2.5)` and `r1 = r0 * 0.154701`, aborting if `r1 < 1.5`. It places `{ x, y, r: r1, gen: 1, step: sess.stepK }` wherever `containsCircle` passes and `overlapsExisting` does not. Primary placement is bounded indirectly by `hw.maxSteps`.
4. **Epsilons and comparison form (linear `Math.hypot`, never squared).**
   - `overlapsExisting` rejects when `Math.hypot(x - u.x, y - u.y) < (r + u.r) - overlapUnits - 1e-5` (strict `<`, epsilon **1e-5**).
   - `containsCircle` (circle): accepts when `Math.hypot(x, y) + unitR <= R + 1e-6` (non-strict `<=`, epsilon **1e-6**). Square: `Math.abs(x) <= (R - unitR) + 1e-6` and the same for `y`. Polygon: `Math.hypot(x, y) + unitR <= R` fallback, and `distToSegment(...) < unitR - 1e-6` per edge.
   - `snapToTangent` scans up to the last 14 placed units in reverse; `touchDist = Math.max(0.5, (ref.r + r0) - overlapUnits)`; 48 alternating angular offsets `Math.floor((i + 1) / 2) * (TAU / 48) * sign` around `baseAng = Math.atan2(targetY - anchor.y, targetX - anchor.x)`; candidates are filtered by `containsCircle` and `!overlapsExisting`; the lowest `Math.hypot(cx - targetX, cy - targetY) - cy * 0.2` wins.
5. **Efficiency.** Computed and compared raw, with area `0.5 * TAU * r * r`. `.toFixed(2)` is display only.
6. **Formulas and seeds.** `registerFormula` stores `PRESETS[key] = [rExpr, thetaExpr]` (two expression strings). The seed unit is `{ x, y, r: r0, gen: 0, step: 0 }` from `findTopSeed(r0)` when bounded and `topSeedCheck` is on, else `[0, 0]`. Gen-1 fillers are `{ x, y, r: r1, gen: 1, step: sess.stepK }` placed by a Cartesian grid scan, so they have no formula position (in the kernel their `UnitMeta.anchor` is null).
7. **Constants.** `fdip_host.py` lines 241-242 define `const TAU = 2 * Math.PI` and `const PHI = (1 + Math.sqrt(5)) / 2`. `evalCustomFormula` (lines 389-395) builds `new Function(...)` with the parameter names `n, k, r_step, r0, R, offset, tau, pi, phi, sin, cos, tan, sqrt, log, exp, abs, floor, ceil` and calls it as `fn(n, n, rStep, r0, R, offset, TAU, Math.PI, PHI, Math.sin, ...)`. Uppercase `PI`, `TAU`, `PHI` are not passed in 0.3.1 (contracts section 14.3 now says so, and adds aliases).
8. **Headless sweep.** `run_headless_sweep` (`fdip_launcher.py`, lines 396-446, route `POST /api/headless_sweep`) is a separate pure-Python `ast.parse` plus `eval` loop. It never runs the host JavaScript. It uses raw formula coordinates only (no `snapToTangent`, no `applyInterstitialStepDown`), circles only (`math.hypot(x, y) + r0 > R + 1e-6`), `r_step = 2.0 * r0`, and `eta = (len(placed) * r0**2) / ref_r**2`. Its allowed names are `n, offset, r0, R, r_step, tau, phi` (plus `math` functions). It is an approximation, not the engine.
9. **Doc invariants (`tests/test_repo.py`).** Six images in `docs/images/` must exist, each under 600 KB (2500 KB total). Relative links in `README.md`, `CONTRIBUTING.md`, `ROADMAP.md`, `IDEAS.md` and `HANDOFF_PASSOFF.md` must resolve (`LICENSE` and `#anchors` skipped). `VERSION` must agree across the three servers and the top `## X.Y.Z` heading of `CHANGELOG.md`. Any `README.md` line containing "MIT" must also contain "released before". The About element ids, six About strings and `FDIP_NO_BROWSER` first-line format are also asserted.
10. **Repo facts.** The `FDIP_SOURCE_URL` default `https://github.com/Zeflrur/FDIP-Engine` is in `fdip_host.py` (line 573) and `fdip_launcher.py` (line 452) and changes in the rename (R2); the live repo is `https://github.com/Zeflrur/PlayCED`. `SECURITY.md`, `CHANGELOG.md` and `IDEAS.md` exist; `TRADEMARK.md` does not; `bundle_fdip.py` has not been read yet (needed for K4.5 later). The 0.3.1 core functions read form elements directly from the page (for example `enforceBoundaryCheck`, `outerRNum`, `topSeedCheck`, `stepDownCheck`), so the kernel needs an explicit `config` object.

**Decisions approved 2026-12-05 (contract amendments A1 to A8, in `docs/KERNEL_CONTRACTS.md`):**
- The two epsilons live inside the default geometry's predicates (`isSeparated` 1e-5, `isContained` 1e-6) and are written as `!(d < threshold)` in the legacy arithmetic order. `clearance` stays continuous.
- The 0.3.1 tangent snap becomes the built-in stage `legacy_circle_snap`; `StateView.recent(k)` is added.
- `selectWinner` ties go to the lower attempt index; the UI's live leader display is unchanged.
- Uppercase `PI`, `TAU`, `PHI` aliases are added in 0.4.0 while lowercase stays; the headless sweep stays an approximation until the Node executor (K8.2).
- Section 13 values: 20,000 units, 8 retries, 256x scale, 50,000,000 pair checks, ops cap `min(200,000, max(1,000, 2N))`; batch signatures in section 3.6.

**Read-only facts still to collect (Session 1C):** 11. what `hw.maxSteps` is and its values; 12. every page element the core functions read; 13. how `computeEnclosingRadius` and `containerArea` are defined for each container shape; 14. where `applyInterstitialStepDown` is called, how a sweep finishes, and whether the core functions sit in global scope (so a test can wrap them).

### Facts 11 to 14 (answered 2026-12-06 by reading the code)
11. **`hw.maxSteps`** is a per-hardware-preset cap: mobile 1200, laptop 3500 (the default), workstation 12000. `stepSweep` compares it with `sess.stepK`, the formula index n, which increases on every attempt including failed ones; when `stepK > maxSteps` the attempt ends as "Step Cap Reached".
12. **Page values the core reads:** `enforceBoundaryCheck`, `shapeSelect`, `outerRNum`, `innerRNum` (the unit radius r0), `targetNNum`, `hardwarePreset`, `placementMode`, `execModeSelect`, `viewportCountNum`, `offsetStepNum`, `maxAttemptsNum`, `rExprInput`, `thetaExprInput`, `stepDownCheck`, `topSeedCheck`, `strictOverlap`, `overlapMode`, `overlapNum`, plus the global `customPolygon`. Defaults: circle, R 160, r0 16, **N 55** (the documented golden run sets N to 40), laptop, tangent placement, sequential, 1 viewport, jitter 0.18, 6 attempts, step-down and top-seed on, strict overlap on, ratio 0, boundary on, formulas `r_step * sqrt(n + offset)` and `n * tau / (phi ** 2) + offset * tau`.
13. **Container maths:** `containerArea`: circle `0.5*TAU*R*R`, square `4*R*R`, polygons the shoelace area, fallback circle. `computeEnclosingRadius` (unbounded runs) is the centroid of the centres, then the largest distance plus radius; it is not a minimal enclosing circle. Raw placement ends an attempt as "Outer Boundary Breach" when a point is outside and farther than `R * 1.45` from the centre.
14. **Call sites:** `applyInterstitialStepDown` runs once when an attempt finishes by reaching the target or the step cap (not on a boundary breach). A sweep ends when every attempt is done. The core functions are top-level functions in a classic script, so a test can wrap them from outside (the golden harness does). `tests/test_repo.py` drives the page with Playwright.

### Decisions
- **Approved 2026-12-05:** the v1.0.0 triage; the opt-in non-loopback exception for LAN classroom sync and remote streaming (off by default); `LICENSE` and `TRADEMARK.md` in the signed `MANIFEST` from 1.0.
- **Still yours:** review `TRADEMARK.md` (it now exists; ROADMAP L.3 suggests a lawyer's read); choose L.1 (plugin license rule) and L.2 (DCO or CLA); confirm "AGPL-3.0-or-later" versus "only".

### Golden record (capture from 0.3.1, before refactoring)
- Default sweep: circle, R=160, r0=16, N=40, defaults: leader **Attempt #2**, eta **69.53%**.
- Also record, for that run: the final unit list, per-attempt efficiencies, and the **per-pair accept/reject decisions** (not just the final eta).
- Add 2-3 more golden runs (different container, custom formula, different tolerance) so a regression cannot hide in one configuration.

### Plan: Session 1C, Session 2, rename, then Build 1 to Build 5 (details and prompts in `IMPLEMENTATION_GUIDE.md`)
1. **Session 1C (read-only):** facts 11 to 14 above.
2. **Session 2:** the golden harness and fixture. The 0.3.1 functions read the page and are global, so the harness uses Playwright if installed, otherwise Node with a small stand-in for the page values. The fixture stores configs, exact per-attempt eta, leader, final units, and for the pair decisions a call count, a hash of the call stream and the first 500 calls. Old-versus-new comparisons run live in the same process.
3. **Rename R1/R2** (version 0.3.2).
4. **Build 1:** `default_circle_geometry` with exact predicates and the parity fuzz. **Build 2:** `Patch`, `Verdict`, `Progress`, `AttemptSpec` validators and the `Overlay`. **Build 3 (3a, 3b, 3c):** the one-attempt pipeline with the `legacy_*` stages, the Manual driver, and the `kernel='v2'` flag (default off). **Review 1.** **Build 4:** `InlineExecutor` and `PackBuffer`. **Build 5 (5a, 5b, 5c):** alien tests (`tests/test_kernel_alien.py`), sandbox mirror, state freeze, `API_SURFACE.md`, JSON Schemas, conformance vectors, version 0.4.0. **Review 2.**
5. Run spike K4.1-S0 in parallel; it can reshape K4.

**Local-model note:** the launcher loads Qwen with a context of 8192 tokens, which cannot hold `fdip_host.py`. Feed local models function extracts (`fn.sh`) and contract sections (`sec.sh`), keep each prompt under about 20,000 characters, and use a cloud model for Session 2 and Build 3.

### Acceptance
- A default sweep gives the same leader and efficiency as 0.3.1 (golden above), and the same per-pair decisions.
- `InlineExecutor` output equals a direct run (same recipe and result hashes). A `pack`/`unpack` round trip changes nothing.
- All 47 existing tests stay green. The sandbox mock mirrors every new API. A test enforces `VERSION` agreement across the three servers + `CHANGELOG.md`.

### Rules
Additive, versioned API; plugins return patches and never mutate live state; do not deep-freeze thousands of units per hook (freeze once at Finalize); bump `VERSION` in all three servers + `CHANGELOG.md` together. Hashes are byte-exact only within one engine build.

## Where the circle/loop assumptions live (host functions)
`stepSweep` (fixed-N placement loop), `snapToTangent`, `overlapsExisting`, `containsCircle`, `applyInterstitialStepDown`, `findTopSeed`, `computeEnclosingRadius`, `computeSessionEfficiency`, `createAttemptSession`, `updateLeaderPromotion`, `evalCustomFormula`. Clumping is the `onSweepComplete` plugin `tolerance_and_clumping`. See `docs/KERNEL_CONTRACTS.md` section 11 for where each one goes.

## Known issues
1. Replay readout labels measured positions with the seed formula text (1.3 / K2.2). 2. `core_ui_layout` finds buttons by label text and overlaps `ui_drawer_toggle` (1.4; K4.0 slots with explicit `group` remove label matching). 3. R_theo offset +0.5 is too large at small N (2.2). 4. Clumping only slides straight inward. 5. MutationObservers in step2b/2c/3 are never disconnected on hot reload (K3.2 guards this).

## Decisions to keep
- Zero-dependency runtime (dev tools may use playwright/pillow); no telemetry; the community hub lists only verified, hash-pinned plugins and opens only after Phase K4.
- Hashes are byte-exact per engine build only; cross-engine trust comes from recompute within epsilon.
- Untrusted code never falls back to in-page execution (fail closed).
- Remote executors need per-use consent and are never part of any telemetry. Bridge endpoints come only from the user's local `bridge.json`, never from the hub.
- **Name forms:** the short form (logo, badge) is `PlayCED`; wherever PlayCED is not just the logo or short form, use the full slogan **PlayCED - An FDIP Engine**.
- **License:** AGPL-3.0-or-later (README and file headers). If you intended AGPL-3.0-only, say so and the headers, README and `SECURITY.md` wording change together.
- **Marks:** *PlayCED* and *FDIP Engine* are both reserved project marks, and the "Verified" family of badges is reserved to the official catalog. Descriptive attribution is permitted: forks `[Fork Name] — based on FDIP Engine`, plugins `for PlayCED` or `FDIP-compatible`. The legal wording goes in `TRADEMARK.md` (L.3). Provenance is derived by the host from signed hashes, never claimed by plugins or blueprints.
- Open licensing items (plugin license rule L.1, DCO vs CLA L.2, name policy L.3, source-offer L.4) are in ROADMAP "Licensing & policy".

## Files to place in the repo
Work from a fresh `git clone https://github.com/Zeflrur/PlayCED.git` (see `IMPLEMENTATION_GUIDE.md`, Part A). Copy in: `README.md`, `ROADMAP.md`, `HANDOFF_PASSOFF.md` (repo root) and `KERNEL_CONTRACTS.md` (to `docs/`). Do not copy `ROADMAP_ADDITIONS.md` (obsolete). `TRADEMARK.md` (L.3) now exists in the repo.

## Session logs

### Session 1 (2026-12-05, Gemini, read-only)
Inspected `fdip_host.py` for facts 1 to 6. Confirmed `let best = sessions[0]` with strict `>` and the in-place `splice`/`unshift`; no retry counter in `applyInterstitialStepDown`; linear `Math.hypot` with epsilons 1e-5 and 1e-6; `eta` compared raw; formulas stored as `[rExpr, thetaExpr]`.

### Session 1B (2026-12-05, Gemini, read-only)
Answered facts 7 to 10 across `fdip_host.py`, `fdip_launcher.py`, `tests/test_repo.py`. Found the formula parameter list, that the headless sweep is pure Python with its own simplified eta, and the exact `TestDocs` link, image and version rules. `bundle_fdip.py` was not attached.
