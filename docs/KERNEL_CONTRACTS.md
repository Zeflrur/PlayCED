# FDIP Kernel Contracts (K1.8)

**Status:** design-approved 2026-12-01 (design Sessions 1-4). Nothing in this document was implemented in 0.3.1; much of it has been since 0.4.0, and open gaps are item A.2 in `ROADMAP.md`. Targets: K1 plus K1.6/K1.7 in v0.4.0, K2 in v0.4.5, K3 in v0.5.0, K5 in v0.5.5, K4 in v0.6.0.
**Maintainer:** Zeflrur. **Assistance:** Claude (Anthropic). **Plan of record:** `ROADMAP.md`.

This is a schema and contract reference. It contains data shapes and rules only, no implementation code. Schemas are written in TypeScript-flavoured pseudo-types for readability.

**Tags used below**
- **[F] Frozen:** approved as written in the design sessions.
- **[P] Proposed detail:** derived from approved text to make a contract complete. Confirm it when implementing; changing a [P] item before its first release needs no `schemaVersion` bump.

**Includes** the approved deltas D1 (build and brand provenance, section 10.11) and D2 (polyglot server and quantum bridge, section 9.4), approved 2026-12-01, and the v0.8.0 to v1.0.0 additions (sections 14 to 18), approved 2026-12-03.

## Contents
0. Conventions · 1. Data model · 2. Containers · 3. Geometry · 4. Projectors and scenes · 5. Pipeline · 6. Solver driver · 7. Constraint energy · 8. Blueprint, effective fit, event log · 9. Scale-out interfaces · 10. Plugin runtime and verification · 11. Legacy mapping · 12. Codes · 13. Open parameters · 14. Block IR · 15. Lessons · 16. Scheduling and streaming · 17. Community exchange · 18. Compatibility and extension points · 19. Screen parts · 20. Settings · 21. Formulas as data, sheets · Integrated deltas · Change log

---

## 0. Conventions

### 0.1 Versioning [F]
- Every schema carries `schemaVersion` (integer). Providers and handlers carry `apiVersion`.
- Changes are additive. New fields are optional, and consumers ignore unknown fields.
- A breaking change bumps `schemaVersion` and ships a `migrate` step and a test vector.
- A `schemaVersion` greater than the engine's is rejected with a clear message.
- An addition that older readers can ignore needs no version bump. It is written down with its date, in its section or under "Additions since the freeze" (made explicit 2026-12-25).

### 0.2 Data rules [F]
- All public data is plain JSON: no functions, typed arrays, `NaN`, `Infinity` or `-0`. `-0` is canonicalized to `0`.
- Integers must be at most 2^53.
- `PackBuffer` (section 9.2) is the only typed-array exception. It is a derived snapshot and never a source of truth.
- Coordinates are finite with `|c| <= 1e9`. `params` is plain JSON of depth at most 4.
- Dimension is an integer from 1 to 32.
- Kernel storage may be structure-of-arrays internally. Hooks see logical `Unit` objects built lazily.

### 0.3 Sign convention [F]
Positive means free slack, everywhere.
- Unit pair: `clearance(a, b)` is positive for a gap, zero when touching, negative for penetration depth.
- Unit in container: `containerClearance` is positive for margin inside, negative for protrusion.
- A pair is valid iff the geometry's `isSeparated(a, b, tol)` says so, when it provides one; otherwise iff `clearance >= tolerance - epsilon.pair`. Containment works the same way with `isContained` and `epsilon.container`. A negative tolerance allows overlap. Epsilons belong to the geometry, never to the kernel. [A1, approved 2026-12-05]

### 0.4 Determinism and purity [F]
- Providers and handlers are pure: no `Date`, no `Math.random`, no globals.
- Randomness comes only from the kernel-supplied seeded stream `ctx.rng`. Each handler gets its own stream derived from `(seed, attemptIndex, step, pluginId)`, so adding a plugin never shifts another plugin's numbers.
- Pairs are always queried in canonical order (lower `id` first). Sums run in creation order. Nothing may depend on `Map` iteration order.
- Providers must be symmetric: `clearance(a, b)` equals `clearance(b, a)` within 1e-12 relative.

### 0.5 Patches, never mutation [F]
Plugins return patches and never mutate live state. Patches are atomic. State is frozen once at Finalize, never deep-frozen per hook call.

### 0.6 Hashing [F]
- Canonical form: RFC 8785 JSON Canonicalization. `NaN` and `Infinity` are forbidden; a metric that would be non-finite becomes `null` with a warning code.
- Hash: SHA-256, hex, using a small bundled pure-JS implementation (so `file://` builds do not depend on `crypto.subtle`).
- Hashes are byte-exact only within one engine build. Cross-engine trust comes from recompute-and-compare within epsilon (default 1e-9), because transcendental `Math` functions are not guaranteed bit-identical across engines.
- The Python launcher and CI must implement the same canonicalization, pinned by shared vectors in `tests/fixtures/`.

### 0.7 Defined limits [F]

| Limit | Value |
|---|---|
| Dimension | 1 to 32 |
| Coordinate magnitude | 1e9 |
| `params` depth | 4 |
| Scene primitives | 20000 |
| Blueprint import size (default) | 50 MB |
| Event-log checkpoint | every 500 commits |
| `settle.iter` events | sampled, at most 200 per attempt |
| Plugin message size | 1 MiB; depth 16 |
| Calls in flight per plugin | 64 |
| Call timeout | 2 s default, stage-configurable up to 30 s |
| Message flood threshold | 2000 messages per second |
| UI tree | 500 nodes, 2 KB per string |
| `storage.plugin` quota | 64 KB |

Values still to be chosen at implementation are listed in section 13.

---

## 1. Data model

### 1.1 Space and Axis [F]
```text
Space { dim: int (1..32), axes: Axis[dim] }
Axis  { name: string,
        kind: 'spatial' | 'temporal' | 'abstract',
        weight: number > 0 = 1,
        unit: string | null }
```
The default metric is weighted Euclidean: axis `i` is scaled by `weight`. A temporal axis is an ordinary coordinate; its `weight` converts time into length-equivalents. Causality is not modelled. Per-unit anisotropy lives in shape params and `orientation`, not in the space.

### 1.2 Unit [F]
```text
Unit {
  id: int >= 0,                      // kernel-assigned, monotonic, never reused
  coords: number[dim],               // finite, |c| <= 1e9
  orientation: number[] | null,      // encoding set by geometry.orientation; null = canonical, identity or irrelevant
  shape: string,                     // key into geometry.shapes
  params: object                     // shape-owned plain JSON
}
ProposedUnit = Unit with id: null    // what plugin patches contain; the kernel assigns the id
```
Rules:
- A unit whose `coords.length` differs from `dim`, or that has a non-finite value, is rejected, and the whole patch with it.
- `shape` is immutable. A shape change is `remove` plus `add`.
- `canonicalize(unit)` is geometry-provided and normalizes: `-0` to `0`, shape-param defaults, and orientation. `null` equals the identity orientation. A quaternion is normalized and sign-fixed (`w >= 0`), and a zero norm is rejected. An isotropic shape with a non-null orientation is canonicalized to `null`. Canonical units are what get hashed.
- The legacy `(x, y, r)` triple maps to `coords: [x, y]`, `shape: 'disk'`, `params: { r }`, `orientation: null`.

### 1.3 UnitMeta (sidecar, keyed by id) [F]
```text
UnitMeta {
  id: int,
  index: int,                        // creation index
  gen: int,
  role: 'seed' | 'filler' | 'fixed' | 'proposed',
  tags?: string[],
  anchor: number[] | null,           // formula target position; null for units with no formula position
  n: int | null,                     // [additive, 2026-12-06] the step (formula index) at which the unit was placed
  formula: { rad, ang } | null,      // [additive] the formula's polar result for primary units, kept for plugin compatibility
  moved: { [stageId]: number }       // kernel-owned and read-only: cumulative displacement per stage
}
```
Provenance lives here, not in `Unit`, so `Unit` stays canonical and hashable. `fixed` units can never be updated or removed by a patch.

---

## 2. Containers

### 2.1 Container and Region [F]
```text
Region    { kind: string, params: object, margin: number = 0 }
Container { kind: string, dim: int, params: object,
            holes: Region[] = [],        // keep-out regions: units must lie outside, plus margin
            inset: number = 0 }          // wall margin or kerf from the outer boundary
```
Rules:
- Holes must be disjoint and inside the container. This is validated at the container level. A hole entirely outside is ignored with a warning.
- `freeMeasure <= 0` fails the run with `EMPTY_FREE_SPACE`.
- Holes keep their absolute size when a container is scaled; only the outer region scales.
- The kernel assumes no connectivity of free space. Metrics report `reachableFraction`, and a solver may leave a pocket empty.
- Periodicity belongs to the container kind (for example `params.periodic`), not to the axes.

### 2.2 ContainerKind (provided by a geometry) [F]
```text
ContainerKind {
  paramsSchema,
  bounds(c) -> AABB,
  freeMeasure(c) -> number,            // n-volume net of holes
  scale(c, s) -> Container,            // powers Fit mode
  enclose?(units) -> Container,        // smallest container of this kind enclosing the units
  periods?(c) -> (number | null)[]     // gives the broadphase its wrap
}
```
Container kinds ship inside geometries. There is no separate registration API for now.

### 2.3 Default container kinds [F]
`default_circle_geometry` provides `'disk' {R}` and `'polygon' {vertices, preset?}`. Today's circle maps to `disk`; square, hexagon and custom map to `polygon`, with the preset name kept in `params.preset`. `getContainerOutline()` stays as a shim over this mapping.

---

## 3. Geometry

### 3.1 Contract [F]
```text
Geometry {
  id, apiVersion, dim, axes,
  orientation: { kind: 'none' | 'angle' | 'quaternion' | 'matrix' | 'custom', length: int },
  shapes:     { [name]: { paramsSchema, pairsWith: string[] | '*' } },
  containers: { [kind]: ContainerKind },

  // required, all pure
  validateUnit(u) -> string[]                    // error codes; [] means ok
  canonicalize(u) -> Unit
  bounds(u, margin) -> { min: number[], max: number[] }
  clearance(a, b, ctx) -> number                 // signed; ctx = { container }
  containerClearance(u, container) -> number     // includes inset, holes and hole margins
  measure(u) -> number                           // n-volume

  // optional
  logMeasure(u) -> number                        // preferred by the kernel when dim > 8
  isSeparated(a, b, tol, ctx) -> boolean         // exact predicate; authoritative when present (section 3.2)
  isContained(u, container, ctx) -> boolean      // exact containment predicate; authoritative when present
  epsilon: { pair: number, container: number }   // declared tolerances for the fallback test; default 0
  clearanceGradient(a, b, ctx) -> { a: number[], b: number[] }
  containerGradient(u, container) -> number[]    // kernel falls back to finite differences
  snapToContact(candidate, neighbors, direction, ctx) -> number[]   // generic geometries only; the default circle geometry uses the built-in stage legacy_circle_snap instead
  section(u, plane) / shadow(u, axes) / sectionContainer(c, plane) -> Primitive[]
  clearanceBatch / containerClearanceBatch       // required for isolated geometries (section 10.5)
  packSchema: { paramNames: string[] }           // numeric params exposed to PackBuffer
  exact: boolean, clearanceError: number         // declared accuracy
}
```

### 3.2 Method semantics [F]
- **`bounds(u, margin)`** is the AABB of the unit's whole keep-apart envelope, inflated by `margin`. It must cover everything that could make a pair conflict (for example a wake ellipse, not just the body). The broadphase relies on it.
- **`clearance`** is not required to be a metric. The kernel never assumes the triangle inequality. Asymmetric physics must be resolved conservatively inside the geometry (the `min` of both directions). True directed constraints wait for constraint terms (section 7).
- **`isSeparated`** and **`isContained`**, when present, are the authoritative accept/reject tests and give bit parity with legacy predicates. Without them the kernel tests `clearance >= tolerance - epsilon.pair` and `containerClearance >= -epsilon.container`. `clearance` and `containerClearance` stay continuous: they feed gradients, energy, reports and probes, and never decide accept or reject when a predicate exists.
- **Predicate form [F, A1]:** write rejection as `d < threshold` and acceptance as `!(d < threshold)`, never `d >= threshold`, so the predicate itself treats a NaN exactly as in 0.3.1. Keep the arithmetic order of the legacy expression.
- **Undefined distance (changed 2026-12-24):** if `clearance` or `containerClearance` is not a number, the kernel rejects the placement with `DISTANCE_UNDEFINED`, even when a predicate accepts it. The geometry defines the missing rule by returning a number; `Infinity` states that two units never touch. The two built-in geometries always give a number for valid units and skip this check.
- **Tolerance mapping [F, A1]:** the contract tolerance is `tol = -overlapUnits` of 0.3.1. `((ra + rb) + tol) - eps` equals the legacy `((r + u.r) - overlapUnits) - 1e-5` exactly in IEEE arithmetic (checked over 2 million random cases), and swapping the two points of a pair does not change `Math.hypot`, so the kernel's lower-id-first ordering is safe.
- **Broadphase margin [F, A1]:** call `bounds(u, margin)` with `margin = max(0, tol) + epsilon.pair`, so the neighbour search never misses a conflict the legacy full scan would find.
- **`snapToContact`** is optional and for generic geometries: without it the kernel falls back to ray bisection on `clearance`, which is not bit-identical. The default circle geometry does not implement it. The 0.3.1 snap policy (last 14 units, 48 alternating angles, a 0.5 distance floor, a score biased toward higher y) is the built-in stage `legacy_circle_snap` [A4].
- **Orientation** encodings are geometry-defined. The kernel treats an orientation as an opaque array of finite numbers.
- **Mixed shapes:** every declared shape pair must be defined. Completeness is probe-checked at registration, and a gap fails registration.
- **Periodic wrap:** `clearance` receives `ctx.container` so the geometry can use the minimum image. `validateUnit` rejects a unit whose extent is at least half a period.
- **Measure overflow:** a non-finite `measure` or `freeMeasure` makes density `null` with `MEASURE_OVERFLOW`.

### 3.3 Registration and activation [F]
- `registerGeometry(provider)`; the active geometry is chosen by `config.geometry: { id, params }`. The default is `default_circle_geometry`.
- **Its code is part of the record (0.8.12.0).** The `codeHash` of a geometry that did not come with the engine covers all its functions, also those of its containers. When they have changed, `verify` warns with `PLUGIN_HASH_MISMATCH`. Records from before hold its name only, so for them this cannot be told.
- **It is probed (0.8.12.0).** Every new unit is asked against the first 64 others both ways round and without the neighbour search. A distance that depends on the order, or `bounds` that are too small, end the run with `GEOMETRY_UNSOUND` and a sentence. `checkLayout` asks every pair for up to 1,500 units. A geometry with `alwaysNumber: true` vouches for itself and is not probed.
- Dimension cannot change within a session. A hot reload with the same `id` and `dim` is allowed, and the run's Blueprint records the geometry `codeHash`. A different `dim` forces a new session.
- Plugins declare `meta.dim` (default 2). The host refuses to mount a plugin whose `meta.dim` does not match the active geometry, with a clear message.

### 3.4 Broadphase [F]
A uniform grid is used only for `dim <= 3`. Higher dimensions use a kd-tree or brute force under `limits.maxPairChecks`.

### 3.5 Default geometry and parity [F]
`default_circle_geometry` has `dim: 2`, shape `'disk' {r}`, and no orientation. It is a bit-for-bit port of the 0.3.1 predicates (`overlapsExisting`, `containsCircle`; `snapToTangent` becomes the stage `legacy_circle_snap`). Its `isSeparated` reproduces the legacy comparison form and epsilon exactly. A golden test pins per-pair accept/reject decisions, not just final efficiency.

### 3.5a Default geometry parity details [F, approved 2026-12-05]
- `epsilon = { pair: 1e-5, container: 1e-6 }`.
- `measure(u)` is written exactly as `0.5 * TAU * u.r * u.r` (equal to `Math.PI * r * r`; checked). Sums run in creation order, as in 0.3.1.
- **Parity fuzz:** the old and new predicates are compared on 200,000 pairs, including pairs exactly at the threshold and one representable step either side, plus containment for circle, square and hexagon containers and NaN inputs. All must match. The golden fixture also stores each attempt's eta as an exact double, compared with `===`.
- The 0.3.1 core functions read element values from the page (`document.getElementById`). The kernel never does: an adapter collects those values into the plain-JSON `config` once per run.

### 3.6 Batch methods [F, approved 2026-12-05]
```text
clearanceBatch({ units: Unit[] | pack: PackBuffer, pairs: int[], ctx: { container } }) -> number[]
containerClearanceBatch({ units: Unit[] | pack: PackBuffer, container }) -> number[]
pairEnergyBatch({ units: Unit[] | pack: PackBuffer, pairs: int[], params }) -> number[]
```
- `pairs` is a flat list `[i0, j0, i1, j1, ...]` of indices into `units` (or rows of `pack`), lower unit id first. One value per pair.
- `units` is a de-duplicated list for step-level calls. Use `pack` for settle-level calls, because the 1 MiB message cap cannot carry thousands of units as JSON.
- At most 10,000 pairs per call [P]. A length mismatch or a non-finite value is a plugin error.

---

## 4. Projectors and scenes

### 4.1 ViewProjector [F]
```text
ViewProjector {
  id, apiVersion,
  accepts: { dimMin: int, dimMax: int },
  controls: Control[],                           // declarative; the host renders them
  project(frozenState, controlValues, geometry) -> Scene   // pure
}
Control: axis-pair | slider | toggle | select     // kind-specific fields [P]: slider {axis?, min, max, step}; select {options}
```
- `accepts` is checked at registration and activation, never at draw time. A mismatch falls back to `default_2d_projector` (axes `[0, 1]`) with a banner.
- The default projector draws `geometry.section` or the outline for each unit.

### 4.2 Scene and Primitive [F]
```text
Scene { schemaVersion: 1, axes: [string, string], bounds, primitives: Primitive[] }   // at most 20000
Primitive {
  kind: 'circle' | 'ellipse' | 'polygon' | 'polyline' | 'point' | 'text',
  ...coordinates in scene space,
  role: 'unit' | 'unit-ghost' | 'container' | 'hole' | 'violation' | 'guide' | 'label',
  unitId: int | null,
  tag?: string                      // optional, kernel-opaque; see section 18.4
}
```
- Roles, not colours: the host themes them. The optional `tag` (section 18.4) lets a projector mark parity or branch cuts, and the host maps tags to a palette plus patterns.
- Every unit primitive carries `unitId`, so picking works in any projection. Units outside a slice are not pickable. Inspect works from the id, regardless of projection.
- Projectors are pure data-to-data, so they run headless and inside isolated runners.

---

## 5. Pipeline

### 5.1 Stage order [F]
`Seed` once per attempt, then per step `Propose`, `Adjust(step)`, `Validate`, then `Adjust(settle)`, a final `Validate`, and `Finalize` once.

### 5.2 Registration [F]
`registerStage(stage, handler, { id, order = 100, scope?, apiVersion, meta, params? })`
- Handlers are ordered by `(order, id)`. Re-registering an `id` replaces it.
- `runPipeline` takes a registry snapshot at start. Hot reloads and toggles affect only the next run.
- `Adjust` has two scopes: `step` and `settle`.
- `params` (added 2026-12-24) is a function that returns the stage's settings as a plain JSON object. The kernel calls it once when a run starts, gives the handler a copy as `ctx.params`, saves it in the Blueprint, and reuses the saved copy on recompute. If it throws or returns anything else, the stage gets `{}`, the attempt notes `BAD_STAGE_PARAMS`, and the Blueprint does not mark the settings as declared. A handler with settings must read them from `ctx.params`, never from a control on the page.

### 5.3 Handler inputs (read-only) [F]
```text
StateView { dim, container, config, step, attemptIndex, count,
            unit(id) -> frozen copy of one unit,
            neighbors(unitOrProposed, margin) -> ids,       // kernel broadphase
            recent(k) -> ids,                               // the newest k units, newest first, fillers included [A5]
            meta(id), geometry handle }
ctx       { rng, tolerance, limits, params, log(code, data) }
```
- `config` is an explicit plain-JSON object. The kernel never reads the page: the 0.3.1 functions that read form elements directly are adapted by collecting those values into `config` once per run.

### 5.4 Stage contracts [F]

| Stage | Returns | Notes |
|---|---|---|
| Seed | `Patch` (fixed units) plus `seedExpression` | Once per attempt. Pre-placed or fixed units get `role: 'fixed'`. |
| Propose | `{ unit: ProposedUnit, anchor?: number[] }` or `null` (skip) | Optional `onReject(ctx, rejection) -> ProposedUnit or null`, capped at `limits.maxRetriesPerStep`. Replaces `applyInterstitialStepDown`. |
| Adjust | `Patch` | The first Adjust handler sees the candidate in the Overlay. Handlers may move the candidate and existing units. |
| Validate | `Verdict` | The kernel always runs unit-unit and unit-container validators via the geometry. Plugin validators add to them. |
| Finalize | Metrics plus frozen snapshot | The one place the full state is frozen. |

**Built-in stages for the default stack [P, confirm after Session 1C]:** `legacy_seed` (the `findTopSeed` scan), `legacy_propose` (formula evaluation), `legacy_circle_snap` (Adjust, step scope), `legacy_interstitial` (the generation-1 grid scan of `applyInterstitialStepDown`) and the kernel's own `kernel_validate`. Each is stateless and uses only the public API.

### 5.5 Patch [F]
```text
Patch { schemaVersion: 1, ops: Op[] }
Op = add { unit: ProposedUnit, anchor?: number[] | null }      // anchor and role placement [P]
   | update { id, set: { coords?, orientation?, params? } }
   | remove { id }
   | note { code, data }
   | metric { key, value }
```
- Atomic: one bad op rejects the whole patch. It is logged as `PATCH_REJECTED` and the run continues.
- `shape` is immutable. `fixed` units cannot be updated or removed. An unknown id or a duplicate `add` rejects the patch.
- Two plugins updating the same unit are applied in stage order, last writer wins, and a `CONFLICT` note is recorded.
- Ops per patch are capped relative to N (value in section 13).

### 5.6 Verdict, Progress, AttemptSpec [F]
```text
Verdict     { ok: boolean, violations: [{ code, unitIds, shortfall, severity: 'hard' | 'soft' }] }   // soft affects scoring only
Progress    { step, placed, skipped, rejectedStreak, lastOutcome, attemptIndex }
AttemptSpec { label, container: Container | null, countLimit: int | null, overrides }               // container null = unbounded
```

### 5.7 Transactions [F]
Each step uses a copy-on-write Overlay (state plus pending patches). If Validate passes, the step commits; otherwise it rolls back and `onReject` runs. After the retry cap the step is recorded as `skipped`. The step index `n` advances on a skip, because formula positions are fixed per `n`. Every committed patch emits an event for the event log.

### 5.8 Running [F]
`runPipeline(request) -> RunHandle { cancel(), progress, result: Promise<RunResult> }`. `RunResult` carries `blueprint`. The run yields to the UI between chunks. Cancel is cooperative at step boundaries.

### 5.9 Failure rules [F]
- A handler that throws rolls back its step. After 3 consecutive errors the plugin is disabled for the run. A strict mode (`onError: 'throw'`) is used by CI and fuzzing.
- A re-entrant `runPipeline` from a handler is refused with `NESTED_RUN`.
- In-page time budgets are advisory: the kernel flags `SLOW_HANDLER` after the fact. Hard preemption needs the isolated runner (section 10).
- Reads return frozen per-unit copies; a dev-mode proxy in tests flags mutation attempts.

---

## 6. Solver driver

### 6.1 SolverMode [F]
```text
SolverMode {
  id, apiVersion, name,
  controls: Control[],
  free: 'none' | 'units' | 'containerScale',
  parallelism: 'independent' | 'sequential',
  capabilities: string[],                              // for example needs ContainerKind.scale or .enclose
  begin(config, ctx) -> AttemptSpec,
  shouldContinue(progress, ctx) -> { continue: boolean, reason },
  adjustTarget(attemptResult, history, ctx) -> AttemptSpec | AttemptSpec[] | null,   // array = speculative batch; null = done
  selectWinner(attempts, ctx) -> { winnerId, ranking: [{ attemptId, key: number[] }] },
  describeResult(winner) -> { headline, free }
}
```

### 6.2 Modes [F]

| Mode | `shouldContinue` | `adjustTarget` | `selectWinner` |
|---|---|---|---|
| **Manual** (built in for v0.4.0) | `step < N` | Replays what today's sweep enumerates | Exactly today's leader rule |
| **Fill** (plugin) | Stop when `rejectedStreak >= patience` or `placed >= limits.maxUnits` | `null` after one attempt per spec | Most placed (gap fillers not counted, 2026-12-24), then density, then lower `attemptIndex` |
| **Fit** (plugin) | Stop at `placed = N` or on failure | `enclose`: one unbounded pass, then `ContainerKind.enclose`. `bisect`: bracket by doubling, then bisect `ContainerKind.scale` | Smallest feasible measure |

### 6.3 Rules [F]
- A Fit attempt is feasible iff all N units were placed and the post-settle Validate passes.
- A container kind lacking `scale` (bisect) or `enclose` (enclose) cannot be used with Fit. The mode refuses at activation, not mid-run.
- Fill that never saturates stops at `limits.maxUnits` with `capped: true`; the winner is still valid.
- A Fit bracket that never finds a feasible size stops at `limits.maxScaleFactor` with `INFEASIBLE`.
- Fit assumes feasibility is monotone in size. After convergence the solver rechecks `s*` and `s*(1-eps)`. If the assumption is violated it falls back to a coarse scan and sets `monotone: 'violated'`.
- `N = 0` completes with an empty result and `density: null`.
- Winner keys compare lexicographically, with `attemptIndex` as the last tie-break. `selectWinner` always receives attempts sorted by `attemptIndex`, regardless of completion order. A `NaN` key ranks last and emits an event. **Manual driver tie rule [F, A6]:** the key is eta descending, then `attemptIndex` ascending. 0.3.1 instead reorders its sessions array in place (the incumbent leader wins exact ties), which depends on history and on the hardware preset's batch size; the new rule differs only for bit-identical eta ties. **In 0.3.1 exact ties are structural, not rare:** eta depends only on how many units were placed, so two attempts with the same unit count tie bit for bit (attempts 2 and 3 do in the documented default run, and attempts 1 and 2 in the step-cap run). The golden tests therefore assert that the legacy winner equals the lower-index rule in every recorded sequential run, and a synthetic tie test documents the rule. The UI's live leader display (green and red borders) keeps the legacy `updateLeaderPromotion` and is not part of the kernel.
- Each attempt has its own state and rng, so concurrency cannot change the outcome.

---

## 7. Constraint energy

### 7.1 ConstraintTerm [F]
```text
ConstraintTerm {
  id, apiVersion, kind: 'hard' | 'soft', weight: number >= 0 = 1,
  dofs: 'positions' | 'positions+orientation',
  range?: number | null,                  // interaction range; null means all pairs (warns)
  unitEnergy?(u, ctx) -> number,
  pairEnergy?(a, b, ctx) -> number,
  globalEnergy?(view, ctx) -> number,
  unitGradient?(u, ctx) -> number[],
  pairGradient?(a, b, ctx) -> { a: number[], b: number[] },
  pairEnergyBatch?                         // required for isolated terms (section 10.5)
}
```
The kernel does the neighbour iteration. Terms never see the whole state unless they declare `globalEnergy`. A term that declares `globalEnergy` cannot be compiled to QUBO.

### 7.2 Energy mode [F]
- It runs as a built-in Adjust(settle) handler selected by `settle.mode: 'sequential' | 'energy'`. The default is `sequential`, which keeps the golden check. With no terms registered, energy mode is a no-op.
- Built-in terms: `overlap` and `boundary` are C1 penalties of the form `0.5 * k * max(0, tol - clearance)^2`, with gradients from the geometry. `anchor` is a spring toward `UnitMeta.anchor`. `fixed` units are excluded from the free degrees of freedom.
- The optimizer is kernel-owned and deterministic: a damped-dynamics relaxer first, L-BFGS reserved, with a penalty-weight continuation schedule. Plugins supply terms, never optimizers.
- Every registered gradient is finite-difference checked at registration (relative error under 1e-4). A failing term is rejected.
- Energy mode never replaces Validate. The final Validate is authoritative. An attempt that fails it is marked `unsettled` or `INFEASIBLE`, never silently accepted.
- Coincident units have no direction between them, so the direction is a declared rule: `settle.sameSpot: { direction = first axis, spread = 0 }`. The push follows `direction` (one number per axis, any non-zero length), turned by a seeded angle drawn evenly from 0 to `spread` degrees (0 to 180). The stream is keyed by seed, attempt, step and the pair's ids. The rule is saved in the Blueprint. (Changed 2026-12-24: before, the text asked for seeded jitter while the code used the first axis.)
- A `NaN` energy or gradient disables that term for that settle, with a `TERM_DISABLED` note naming it. The other terms carry on as if it were absent (built 2026-12-24).

---

## 8. Blueprint, effective fit, event log

### 8.1 Blueprint [F]
```text
Blueprint {
  schemaVersion: 1, kind: 'fdip.blueprint',
  stamp: { engineVersion, kernelApi, createdAt, tool: 'host' | 'cli' | 'sandbox',
           build?: { badgeState, manifestHash, originKind, catalogId, commit } },       // not hashed; informational, never proof

  // ---- recipe keys ----
  space, geometry: { id, apiVersion, codeHash, params },
  container: Container,                                   // as requested
  config: { seed: int, tolerance, count: int | null,
            unitDefaults: { shape, params },
            solveMode: { id, apiVersion, codeHash, params },
            settle: { mode, termIds?, stiffness?, stepSize?, maxIter?, sameSpot? }, limits, firstN?,   // settle options: energy mode only
            executor?: { id, apiVersion, codeHash, precision, deterministic } },   // present when a non-inline executor ran attempts
  seedExpression: { formulaId, language: 'js-legacy' | 'fdip-expr@1',
                    form: 'polar2' | 'spherical3' | 'hyper' | 'cartesian' | 'custom',
                    terms: [{ name, source }], vars: { [name]: number } },
  constraintStack: [{ role: 'seed' | 'propose' | 'adjust' | 'validate' | 'term' | 'driver',
                      id, version, apiVersion, codeHash, order, scope | null, params,
                      paramsDeclared? }],             // true when the stage declared `params` (5.2)

  // ---- result keys ----
  status: 'complete' | 'capped' | 'infeasible' | 'cancelled' | 'error',
  attempts: [{ index, label, spec: AttemptSpec, status, placed, skipped, metrics, unitsHash }],
  winner: { attemptIndex, key: number[], container: Container, free: object | null },
  finalUnits: Unit[],  unitMeta: UnitMeta[],
  skipped: [{ n, code }],
  effectiveFit: EffectiveFit,
  metrics: { core: { density, placed, requested, freeMeasure, ... }, plugins: { [pluginId]: json } },

  // ---- bookkeeping ----
  hashes: { engine, recipe, result, eventLog | null },
  eventLog: { embedded, count, level, complete },
  diagnostics: { timingMs, warnings[] },                  // not hashed
  ext: {}                                                 // annotations, notes, thumbnails: not hashed, preserved on round-trip
}
```
Rules:
- The recipe and result key groups stay flat at the top level; the three hashes separate them.
- `hashes.engine` covers the engine version, kernel API and the code hashes of the geometry, solver and every stack entry ("same code?"). `hashes.recipe` and `hashes.result` cover their key groups.
- `stamp`, `diagnostics` and `ext` are never hashed. An imported `stamp.build` is displayed as a claim, never as verification. Unknown top-level keys go to `ext`. Import then export gives byte-identical hashed keys.
- Stack entries hold resolved JSON params only, never UI state. Energy terms are `role: 'term'` entries whose params are `{ weight, range }`.
- Non-winning attempts keep metrics and `unitsHash` only. Their full units live in the event log (`attempts: 'winner' | 'all'` on export).
- `winner.container` and `winner.free` are the answer in Fit mode. The ledger reads `winner.free` and `describeResult`.
- `UnitMeta.moved` accumulates at run time in the Overlay, so per-stage displacement exists even at log level `minimal`.
- The winner's skipped steps are listed in `skipped[]`, with a code such as `REJECTED`, `NO_CANDIDATE`, `BAD_UNIT` or `DISTANCE_UNDEFINED`. `n` is never renumbered, and ids are never renumbered (gaps allowed).
- A cancelled or errored run keeps the last committed state, is flagged non-final, and still gets its hash.
- This design absorbs ROADMAP item 3.17 (schema version and reproducibility stamp).

### 8.2 EffectiveFit [F]
```text
EffectiveFit {
  schemaVersion: 1, form, frame: { origin: number[], basis: number[][] | null },
  samples: [{ n, id, seed: number[], actual: number[], delta: number[],
              displacement: number, moved: { [stageId]: number } }],
  summary: { count, rms: number[], max: number[], meanDisplacement, maxDisplacement,
             fractionMoved, byStage: { [stageId]: { totalDisplacement, unitsAffected } } },
  fit: null            // reserved for parametric refit (roadmap 3.12); no v1 behaviour
}
```

| Form | Terms | Angular terms wrap to |
|---|---|---|
| `polar2` | r, theta | (-pi, pi] |
| `spherical3` | r, theta, phi | theta in [0, pi], phi in (-pi, pi] |
| `hyper` | r, a1 ... a(d-1) | per-angle convention |
| `cartesian` | c1 ... cd | none |
| `custom` | deltas only | none |

- `seed = toForm(anchor)`, `actual = toForm(coords)`. `delta` wraps angular terms.
- The unwrapped formula value (for example theta = 2400 rad) appears only in the UI, from `seedExpression`. Undefined angles (r = 0) are `null`.
- Samples exist only for units with a non-null `anchor`. Fillers are counted, not sampled.
- Coordinate forms are kernel-shipped; there is no registration API yet.

### 8.3 EventLog [F]
```text
EventLog { schemaVersion: 1, recipeHash, level: 'minimal' | 'standard' | 'verbose', complete: boolean, events: Event[],
           attempts?: int[] }      // only when some attempts' events were left out: the indexes that are held (added 2026-12-24)
Event    { seq, attempt | null, step | null, type, data }
```

| Type | Data | Levels |
|---|---|---|
| `run.start` / `run.end` | status (attempt and step are `null`) | all |
| `attempt.start` / `attempt.end` | spec / status, unitsHash, metrics | all |
| `seed.patch` | accepted patch | all |
| `step.commit` | n, final unit, anchor, accepted patches `[{stage, id, patch}]` | all |
| `step.skip` | n, code | all |
| `step.reject` | n, stage, code | standard and up |
| `settle.patch` | stage, id, patch, iter | all |
| `settle.iter` | iter, energy, maxGrad: every 10th iteration and the last, measured before that iteration moves anything | verbose |
| `checkpoint` | seq, unitsHash (every 500 commits) | all |
| `select.winner` | attemptIndex, key | all |
| `note` | code, data: the stage and any message or details. Details that are not plain JSON become `unreadable: true` | all |

- **Fold invariant:** folding events up to `attempt.end` reproduces that attempt's `finalUnits` (hash-equal) at every level. A test enforces it.
- **There is no size cap** (decided 2026-12-24). Nothing is ever dropped from a log. A smaller file is the person's choice, through `export`: the winner only, a lower level, or no events. `complete` is `false` only for a run that was cancelled.
- The level never changes the run: the result hash is the same at every level.
- **Fold-verify holds the log to the record** (2026-12-24): `select.winner` must name the Blueprint's winner and key, `run.end` its status, and `attempt.end` each attempt's status and units. Logs from before 0.6.7.0 have no run or winner events; those checks are skipped for them.
- In energy mode only sampled iterations plus the exact final `settle.patch` are logged.

### 8.4 API [F]
- `FDIP.blueprint`: `get(runRef?)`, `export({ attempts, includeEvents, level })`, `import(text, { mode: 'view' })`, `verify(bp, { mode: 'fold' | 'recompute', epsilon = 1e-9 })`, `diff(a, b)`, `effectiveFit(bp)`, `fold(log, seq)`, `canonicalize(obj)`, `hash(obj)`.
- Hook `onRunComplete(fn, key)` receives the frozen Blueprint (a copy, so the page's own record stays as it is; built 2026-12-24). `fold` also takes a Blueprint that holds its log. `onSweepComplete` and the legacy getters are unchanged.
- `verify` returns `{ ok, mode, hashMatches, maxDelta, firstMismatch, warnings[], checked? }` and never throws. `ok` is `true` (checked), `false` (shown wrong) or `null` (could not be checked here). `checked: { attempts, of }` counts the attempts replayed or rerun (added 2026-12-24).
- `export` returns text. `attempts: 'all'` (default) keeps every attempt's events; `'winner'` keeps the winner's and lists it in `eventLog.attempts`. `includeEvents: false` leaves the log out and sets `hashes.eventLog` to `null`. `hashes.eventLog` covers the log as exported, `attempts` included; the recipe and result hashes never change (added 2026-12-24).
- `import` returns `{ ok, blueprint, error: { path, reason, message } }`. `'view'` is the only mode (added 2026-12-24).
- Fold-verify checks every attempt the log holds, its units and its efficiency. A partial log passes with the warning `PARTIAL_EVENT_LOG`. A file with no log gives `ok: null` with `MISSING_EVENT_LOG` after the layout itself has passed (added 2026-12-24).
- `diff` returns `{ recipe: [{path, a, b}], metrics: [{key, a, b, delta}], units: { moved: [{index, dist}], onlyA, onlyB }, effectiveFit }`. Units match by `UnitMeta.n`, the formula step that placed them, and by `UnitMeta.index` when there is no step; never by array position. (Changed 2026-12-24: before, by `index` alone, so one skipped step made every later unit look moved.)
- `diff` also returns `same: { recipe, result }`, `units.changed` (size or shape), `units.same`, `units.fillers: { a, b, same }`, `stepsCompared`, and `firstStep: { n, a, b } | null`, the first formula step where the two winners part ways. Stages are matched by name and turn. Gap fillers are counted and compared by place, never listed. A file that fails validation throws `INVALID_BLUEPRINT` (added 2026-12-24).

### 8.5 Trust rules [F]
- **Replay** and fold-verify execute no code. **Recompute** reruns the recipe with local plugins whose hashes match, and compares within epsilon.
- A hash mismatch alone never means "tampered", only "not byte-identical" (cross-engine drift).
- An imported `js-legacy` seed source is never auto-executed. Recompute needs confirmation. `fdip-expr@1` (roadmap 4.3) may auto-run later.
- `verify(recompute)` returns `ok: null` with `NONREPRODUCIBLE_SOURCE` when `config.executor.deterministic` is `false`. Fold-verify and revalidation still apply.
- `verify(recompute)` returns `ok: null` with `SETTINGS_NOT_RECORDED` when the rerun differs and the Blueprint does not hold every setting: a plugin stage without `paramsDeclared`, or energy settle without `termIds`. A rerun that matches is still `ok: true`.
- A missing or different plugin gives `PLUGIN_MISSING` or `PLUGIN_HASH_MISMATCH` as a warning. A missing one is `ok: null` with its id, not a mismatch (2026-12-24). Code is never fetched from a blueprint.
- Importing a blueprint is loading untrusted data: schema-validated, depth-limited (64), string-limited (1,048,576 characters), and no key may be `__proto__`. There is no size cap (approved 2026-12-24): the page shows the unpacked size and asks before opening more than 100 MB, and unpacking a zip stops at its stated size. Labels render as text only. A lossy export (display precision) is flagged `lossy: true` and claims no hashes.
- The stamp carries no user-agent or OS data by default.

---

## 9. Scale-out interfaces

These are specified now so back ends can plug in later without core changes. Only the serial `InlineExecutor`, the `PackBuffer` view and the QUBO compiler ship with the kernel.

### 9.1 BatchExecutor (K1.6) [F]
```text
BatchExecutor { id, apiVersion,
  capabilities { maxConcurrency, precision: 'f64' | 'f32' | 'mixed', cancel, streaming,
                 transport: 'inline' | 'worker' | 'process' | 'remote' | 'bridge' },
  run(job, ctx) -> BatchHandle }
BatchJob    { schemaVersion: 1, jobId, recipe (pure JSON), attempts: AttemptSpec[], baseSeed, level, want }
BatchHandle { cancel(), onProgress(fn), results: AsyncIterable<AttemptResult>, done: Promise<Summary> }
AttemptResult { index, status, finalUnits, unitMeta, skipped, metrics, unitsHash, events | null,
                executor: { id, version, precision, ms,
                            transport?, language?, hardware?, deterministic? } }
```
- Executors receive pure-JSON recipes, never live state or closures.
- Each attempt's rng derives from `(baseSeed, index)`, never from scheduling. The host re-sorts results by `index` before `selectWinner`.
- The host revalidates returned units in f64, recomputes metrics and `unitsHash`, and rejects a mismatch as `rejected_result`. An f32 result that fails by tolerance may get an optional repair settle, flagged `repaired`.
- A failed attempt never fails the batch.
- Remote executors need per-use consent. Layout data leaving the machine is user-initiated egress, which keeps the no-telemetry decision intact.
- The Web Worker pool (roadmap 5.1) is the first non-trivial executor.

### 9.2 PackBuffer (K1.7) [F]
```text
PackBuffer { schemaVersion: 1,
             header: { dim, count, capacity (multiple of 4), geometryId, layout: 'soa', planes },
             data: Float64Array }
planes (in order): ids, shapeIndex, active, coords[d], orientation[len], params[names], anchor[d] + hasAnchor, fixed
element(plane p, row i) = data[p * capacity + i]
```
- `pack(view, { planes })` is a snapshot copy, never an alias, and may be moved as a Transferable.
- `unpack(buf, { planes })` diffs against state and returns a normal `Patch` of `update` ops in ascending id order. Only the `coords`, `orientation` and `params` planes are writable.
- A changed `fixed` row, a changed padded row or a non-finite value rejects the whole patch.
- Unused params are `0`, never `NaN`. Padding rows have `active = 0` and kernels must honour the mask.
- Never hashed. Neighbour lists (CSR) are reserved for a later version.
- **Wire form [F]:** over the bridge (9.4) the buffer is sent as little-endian float64 plus its JSON header, whatever the host platform.

### 9.3 QUBO adapter (K2.5) [F]
```text
compileQUBO({ discretizer | candidates, termIds, cardinality: { mode: 'max' | 'exact' = 'max', target } | null,
              penalty: { auto: true, factor = 1.5 } | { values: { hard, count } }, limits: { maxQuboVars?, maxEntries? },
              geometry?, container, tolerance, fixed?: Unit[], reward?: 'measure' | number, confirmLarge? }) -> QUBOProblem
QUBOProblem { schemaVersion: 1,
              variables: [{ index, candidateIndex, group | null }],
              linear: number[],
              quadratic: { rows: int[], cols: int[], values: number[] },     // upper-triangular COO, sorted
              offset, penalties: { hard, count, auto, enough }, stats: { n, nnz, density, maxDegree, slack, removed },
              hashes: { candidates, problem }, context }              // context is for decodeQUBO; a solver ignores it
decodeQUBO(problem, bits, { repair }) -> { patch, feasible, conflicts[], repaired, candidates, count, energy, eta }
scoreQuboSamples(QuboSamples | sample[], problem, { repair }) -> { best, samples[], problemMatches }
```
- A `Discretizer` supplies candidate placements. Variable `x_c = 1` means candidate `c` is selected.
- Unit energies become the diagonal, pair energies become off-diagonal entries, and hard terms plus the cardinality and one-per-group constraints become penalties. Candidates violating a hard container clearance are removed before compiling. Fixed neighbours fold into linear terms.
- Energy is `offset + sum(linear x) + sum(quadratic x x)`, lower is better. `reward` is what a selected unit earns: its measure, or one number for all. A candidate may carry a `group`; at most one per group is selected. A pair term counts while the clearance between the two units is at most its `range`.
- **Count (2026-12-24).** "At most" is the default. It adds a few helper variables after the candidates, in group `slack`, with `candidateIndex` past the last candidate. "Exact" outranks the objective, and overlaps outrank the count: a count that does not fit is missed, never met with overlapping units, and `decodeQUBO` says so in `count.reached` and with a `COUNT` conflict.
- **Penalties.** The automatic ones are always large enough that breaking a rule never pays. With values of your own, `penalties.enough` says whether they are.
- Rejected at compile time: global terms (`NOT_QUADRATIC`), pair terms without a finite `range` (`MISSING_RANGE`), non-finite coefficients (`NON_FINITE`), and wrong input (`BAD_QUBO`).
- **Size (2026-12-24).** Above 500 variables the compiler stops with `TOO_LARGE` and the number of variables, entries and bytes. The caller can go on with `confirmLarge: true`. A limit the caller sets in `limits` is final; `data.canConfirm` tells the two apart. There is no other cap.
- Decoding yields a normal `Patch` that passes the normal Validate stage, so a poor sample is rejected rather than trusted. Optional repair is deterministic: it keeps the largest units first and drops what clashes or exceeds the count.
- The continuous polish afterwards is an ordinary settle. The solver itself stays outside the core.
- Solver output returns as `QuboSamples` (section 9.4). The host recomputes every sample's energy in f64 before believing it.

### 9.4 Bridge protocol `fdip-bridge@1` (D2, K1.9 spec, Phase K6) [F]
Lets out-of-process back ends in any language (Python, Rust, C++, CUDA, Qiskit or OpenQASM wrappers) run plugin roles. In-browser accelerators (inline, Worker, WebGPU) stay in the `executor` tier (10.1) and do not use the bridge.

- **Broker.** A browser cannot spawn processes, so the launcher is the broker. Standalone `file://` builds have no bridge, because the servers reject foreign Origins.
- **Envelope.** The K4.1 `Envelope` (section 10.3) is reused unchanged.
- **Transports.** stdio (NDJSON), IPC (unix socket or named pipe, same framing) and loopback HTTP (`POST /v1/<method>` with NDJSON streaming responses).
- **Binary frames.** A control line `{"binary":{"id","bytes":N}}` followed by N raw bytes. `PackBuffer` is little-endian float64 plus its JSON header.
- **`hello`.**
```text
hello { protocol: 'fdip-bridge@1', role: 'S' | 'E' | 'Q', languages,
        engine: { name, version, precision, hardware? },
        supports: { geometries, stack, dimMax },
        limits: { maxFrame, maxConcurrency, maxQuboVars, coefficientBits },
        deterministic: boolean, codeHash }
```
A protocol-version mismatch is refused. `hello` may also carry `NodeCapabilities` (section 16.1).

| Role | Receives | Returns | Host validation |
|---|---|---|---|
| **S** (settle or provider batch) | `PackBuffer` plus terms and params | `PackBuffer` delta or `Patch` | `unpack` to an atomic Patch, fixed rows untouched, a displacement cap, then Validate in f64 |
| **E** (native executor) | `BatchJob` JSON | `AttemptResult` stream | Revalidate units in f64, recompute metrics and `unitsHash` (9.1 rules) |
| **Q** (QUBO or quantum) | `QUBOProblem` plus `{shots, timeLimitMs, seed?}` | `QuboSamples` | Recompute each sample's energy in f64, `decodeQUBO` with optional repair, then Validate |

```text
QuboSamples { schemaVersion: 1, problemHash,
              samples: [{ bits: string, energy: number, occurrences: int }],       // bits as "0101..."
              solver: { name, kind: 'exact' | 'simulated-annealing' | 'quantum-annealer' | 'gate-model',
                        backend, shots, seed | null },
              timing }
```
- **Precision.** Annealer coefficient precision affects how good a sample is, never whether it is correct, because the host recomputes energies in f64.
- **Role E equivalence.** A native executor declares `supports.stack` as ports of specific JS `codeHash`es. It must pass the conformance vectors before it is labelled `conformant`. An unsupported entry returns `UNSUPPORTED_STACK`, and the host may fall back to `InlineExecutor`. Roles S and Q are far cheaper to build and ship first.
- **Provenance.** `AttemptResult.executor` gains `transport`, `language`, `hardware?` and `deterministic`; the recipe records `config.executor`. A non-deterministic source blocks recompute-verify (8.5).
- **Trust.** Endpoints are native code outside any sandbox: the highest-privilege feature.
  - They live only in a user-edited local `bridge.json`, never from the hub. Each needs per-endpoint consent bound to a hash of its config entry, and nothing auto-starts.
  - Commands are argv arrays with no shell, with an allow-listed environment.
  - Loopback is the default. A remote endpoint needs an allowlist plus per-run consent ("your layout leaves this machine").
  - The browser-to-launcher hop uses a per-session bearer token.
  - Cloud or quantum API keys stay in the endpoint's environment, never in the browser or a Blueprint.
  - No OS sandbox is promised. Containers or `bwrap` are the user's choice.
  - `conformant` is a self-run label, never "Verified".
- **Failure handling.** A crash or hang means timeout, kill and an `error` attempt, with optional `fallback: 'inline'`. `NaN`, an oversized frame or a binary desync is rejected or closes the transport. Concurrency is bounded by `maxConcurrency`, and results are re-sorted by index.
- **Physics provenance [F, approved 2026-12-17] (additive).** An endpoint that declares `domain: 'physics'` in `hello` must also carry:
```text
provenance { domain: 'physics',
             model: { name, equations: string[], assumptions: string[], validity: [{ param, min, max, unit }],
                      method, discretisation? },
             references: [{ citation, locator? }],       // sources cited; none quoted from memory
             deterministic: boolean,
             canary: [{ id, description }] }              // analytic cases with known answers
```
  The host shows the card with the fixed label *analysis model, not engineering certification*, taken from the host and never from the endpoint. It recomputes the canary cases and cheap invariants in f64 and revalidates placements as above; it does not claim to recompute the full solution. An endpoint declaring `domain: 'physics'` without a valid card is rejected (`PROVENANCE_MISSING`). Material values typed by the user are marked "user-supplied". Scalar fields reach the screen as `Scene` primitives binned into at most 16 `Primitive.tag` levels (section 18.4), as contours and not per cell.
- **Machine-readable form.** K1.8 exports JSON Schemas, and `tests/conformance/` holds golden vectors (default-geometry per-pair decisions, `PackBuffer` round trip, QUBO energy parity).

---

## 10. Plugin runtime and verification

### 10.1 Trust tiers [F]
The host assigns the tier from the bundled `MANIFEST` or the hub catalog hash, never from the plugin's own claim.

| Tier | Meaning | Runs |
|---|---|---|
| `official` | Maintained in the main repository | In-page |
| `verified` | Hub-listed, hash-pinned | Isolated |
| `unverified` | Manual install, always labelled | Isolated |
| `executor` | User-installed back end (WebGPU, WASM, server, annealer) | In-page or in the launcher, with an explicit warning; never one-click from the hub until it has its own review policy |

### 10.2 Runner topology [F]
Host page, then a relay `<iframe sandbox="allow-scripts">` (opaque origin), then a dedicated Worker from a blob URL. The relay carries a meta CSP that the Worker inherits:
```text
default-src 'none'; script-src 'sha256-<relay>'; worker-src blob:; connect-src 'none';
img-src 'none'; style-src 'none'; frame-src 'none'; form-action 'none'; base-uri 'none'
```
- The browser blocks network, string-eval and imports. No scan is involved.
- A `MessageChannel` port is transferred at init. No other channel exists.
- The shim removes clock, timers, randomness, `navigator`, `screen`, storage and network globals.
- Same runner artifact and policy in production, CI and the sandbox, so a plugin has no "test mode" to detect.
- **Fail closed:** if the runner cannot be built, untrusted plugins do not load and never fall back to in-page execution.
- **Spike K4.1-S0 (before building):** prove, in Chromium, Firefox, `file://` single-file builds and the Steam Deck browser, that a blob Worker inside a sandboxed `srcdoc` iframe inherits the CSP, that `eval` and `fetch` are blocked, that port transfer and transferable buffers work, and that termination is immediate. Everything in this section that depends on browser behaviour is provisional until the spike passes.

### 10.3 Envelope and handshake [F]
```text
Envelope { v: 1, kind: 'hello' | 'init' | 'call' | 'result' | 'error' | 'event' | 'cancel' | 'bye',
           channel, id, seq, method, params, result, error }
```
- Every inbound message is re-validated as plain JSON after the browser's structured clone: depth, size, key denylist (`__proto__`, `constructor`), no prototypes.
- The host sends `init` (api version, instance id, code hash, granted capabilities, limits). The plugin answers `hello` with its manifest and all registrations. Registrations are accepted only inside `hello`; late registration is denied.
- The runner reports the hash of the bytes it executes. A mismatch kills it.
- Plugin `meta` gains `caps`, `reads` and `dim`.

### 10.4 Capabilities [F]
Deny by default. Requested in `meta.caps`, granted by tier policy and user consent.

| Grantable | Never grantable to isolated plugins |
|---|---|
| `reg.stage`, `reg.geometry`, `reg.solver`, `reg.term`, `reg.projector`, `reg.discretizer`, `ui.declare`, `state.read.units` (neighbourhood slices or a `PackBuffer`), `state.read.meta`, `config.read`, `log.write` (rate-limited), `storage.plugin` (host-held, 64 KB), `compute.packbuffer` | network, filesystem, DOM, clipboard, timers, clock, randomness, plugin-to-plugin channels, `reg.executor` |

### 10.5 Limits, lifecycle, hot path [F]
- Limits are in section 0.7. A timeout or flood terminates the runner. Three strikes disable the plugin for the session. Hot reload is terminate plus respawn, so nothing can leak.
- **Hot-path rule:** isolated geometry and term providers are called only through batch methods (`clearanceBatch`, `containerClearanceBatch`, `pairEnergyBatch`). Official in-page providers keep single-pair calls.
- Isolated plugins get neighbourhood slices (`meta.reads`) or a `PackBuffer`, not live state.

### 10.6 K4.0 Declarative UI [F]
- Isolated plugins send JSON UI trees. Node kinds: group, text, button, toggle, number, slider, select, table, chart data, progress, modal.
- Slots: `toolbar`, `sidebar`, `modal`, `completion-action` (with an explicit `group`, which also removes label-text matching).
- The host renders with `textContent` only, inside a host-owned frame showing the plugin name and tier badge. Plugins get style tokens only, no URLs, HTML or styles. Events return as `ui.event { nodeId, value }`.
- The recorded registrations and trees double as the hub's automatic "what it adds" preview.

### 10.7 K4.2 AST gate (CI only) [F]
- A vendored, hash-pinned parser used only in CI.
- Hard rejects: `eval`, `Function`, any `.constructor` or `__proto__` access, `import`, `import()`, `importScripts`, network and storage globals, top-level `window` / `self` / `globalThis` / `this`, `with`, and dynamic computed keys that are not provably numeric.
- Review flags (not auto-reject): long or base64-like string literals, `atob`, `String.fromCharCode` chains, opaque minification.
- Output is a hashed `StaticReport`. The runner's CSP already blocks string-eval at runtime, so the gate is defence in depth.

### 10.8 K4.3 Determinism and fingerprint probe [F]
Each compute plugin runs repeatedly on identical recipes while viewport, locale, timezone, user agent, device scale, CPU throttle, message-delivery jitter and wall-clock date are varied. It passes iff `hashes.result` and the outbound message transcript are byte-identical within one engine, and within epsilon across Chromium and Firefox. A shim-integrity check compares the Worker's reachable global names against a pinned allow-list.

### 10.9 K4.4 Fuzzing and VerificationReport [F]
- Seeded, reproducible corpora: `N` in 0, 1, 5000, 50000; extreme tolerances; dimensions 1, 2, 3, 8, 32; coincident units; degenerate containers; scales 1e-12 to 1e12; zero quaternions; mutated messages against the host validator (wrong types, oversize, deep nesting, `__proto__` keys); 200 or more fresh and long-lived runs to catch count-triggered bombs; adversarial `storage.plugin` contents; virtual time-warp of host timers.
- Merges K4.2 to K4.4 plus observed-versus-declared capabilities into a hashed `VerificationReport` that the hub pipeline (roadmap 4.8) attaches to each catalog entry.
- **Proposed shape [P]:**
```text
VerificationReport { schemaVersion: 1, pluginId, codeHash, runnerHash,
                     static: StaticReport, determinism, fuzz,
                     caps: { declared, observed }, registrations[], uiPreview[],
                     verdict: 'pass' | 'review' | 'fail', reasons[] }
```

### 10.10 Residual risks [F]
DNS prefetch and similar browser leaks are only partly covered by CSP. Side channels such as spin-loop timing are out of scope. Dormant input-keyed triggers can evade fuzzing. No review proves harmlessness. The design layers defences and relies on none alone. The only data an isolated plugin can ever exfiltrate is what the host chooses to send it.

### 10.11 Build provenance and trust labels (D1, K4.5) [F unless tagged]
Principle: software cannot stop a fork from lying, because the AGPL allows modification. The design makes the honest path automatic, lets users verify a build outside the app, and ties privileges to signed hashes. Remedies for misuse of the marks are legal, not technical.

**Marks and attribution**
- *PlayCED* and *FDIP Engine* are both reserved project marks, and the "Verified" family of badges is reserved to the official catalog. The code remains AGPL-3.0-or-later.
- Descriptive attribution is explicitly permitted: compliant forks use `[Fork Name] — based on FDIP Engine`; plugins use `for PlayCED` or `FDIP-compatible`.
- The legal wording belongs in `TRADEMARK.md` (ROADMAP L.3), drafted by the maintainer and ideally a lawyer. This document is not legal advice.
- **Name forms:** the short form (logo, badge, window-title icon) is `PlayCED`. Wherever PlayCED is not just the logo or the short form, the full slogan `PlayCED - An FDIP Engine` is used. Product strings must come from one constant (`PRODUCT_NAME` plus `PRODUCT_DESCRIPTOR`).

**Files**
```text
brand.json    [P] { schemaVersion: 1, reservedMarks: ['PlayCED', 'FDIP Engine'],
                    reservedBadgeWords: ['Verified', 'Verified by Security Team', 'Official', 'Security Team'],
                    allowedPhrases: ['based on FDIP Engine', 'for PlayCED', 'FDIP-compatible'],
                    displayTemplates: { short: 'PlayCED', full: 'PlayCED - An FDIP Engine' }, officialKeyIds }
branding.json [P] { schemaVersion: 1, name, sourceUrl }
                    // name must not contain a reserved mark after NFKC and confusable folding;
                    // an invalid file is ignored with a warning
MANIFEST.json     { schemaVersion: 1, product, engineVersion, kernelApi, pluginApi,
                    build: { source, commit, reproducible, bundler },
                    files: [{ path, sha256, size, role }],
                    plugins: [{ id, version, sha256 }],
                    catalog: { id, keyIds[] },
                    signature: { keyId, alg: 'ed25519', sig } }
                    // signed over canonical JSON minus `signature`; manifestHash = SHA-256 of that form;
                    // LICENSE is excluded; builds are reproducible (sorted files, LF endings,
                    // no timestamps in hashed content)
BuildIdentity     { schemaVersion: 1, origin: { kind: 'official-release' | 'official-dev' | 'custom' | 'unknown', source, commit },
                    manifestHash, catalog: { id, trust: 'official' | 'custom' | 'none' },
                    modified: boolean,
                    badgeState: 'verified-playced' | 'custom-build' | 'developer-build' | 'unverified-build' }
                    // computed by the host; never settable by a plugin or a blueprint
```

**Badge derivation**

| `badgeState` | Condition | Shown as |
|---|---|---|
| `verified-playced` | Manifest signed by an official key, every file hash matches, official catalog | `PlayCED - An FDIP Engine` plus "Verified build" |
| `custom-build` | Official manifest but a file differs, or a valid `branding.json` without an official signature | `[Fork Name] — based on FDIP Engine`, or `Custom build — based on FDIP Engine` when no name is set |
| `developer-build` | No manifest (git checkout) | `Developer build — based on FDIP Engine` |
| `unverified-build` | Manifest unsigned, signature missing or key unknown | `Unverified build — based on FDIP Engine` |

- **Precedence [P]:** verified first; then an official-key manifest with differences gives `custom-build`; then a valid `branding.json` gives `custom-build`; then no manifest gives `developer-build`; otherwise `unverified-build`.
- The reserved marks appear as a build's own name only in the verified state.

**Tier is not label**
- The tier (10.1) controls how a plugin runs; the label is a branding claim.
- A locally edited bundled plugin drops from `official` to `unverified` (isolation). A banner-marked developer override exists.
- A custom catalog the user chose to trust (adding one needs a confirmation dialog showing the key fingerprint) gives its plugins the `verified` tier mechanically but the label "Custom catalog".
- "Verified by Security Team" is reserved to the official catalog key.

**UI and listings**
- Build badges and plugin trust labels are drawn only by host chrome, from `BuildIdentity` and catalog data.
- Plugin-supplied strings are normalized (NFKC, case-fold) and matched against `brand.json`. A match outside the allowed phrases raises a `RESERVED_TERM` review flag in the AST gate (10.7), and the same rule applies to hub listings. The text is also fenced inside the plugin's frame.
- The About dialog (ROADMAP 1.6) shows the badge, the source link (L.4) and a `TRADEMARK.md` link.

**Verification and phasing**
- The host contains a pure-JS, verify-only Ed25519. `tools/verify_build.py` is a vendored pure-Python verifier so a user can check a download before running it. The in-app check is a UX guard that the code attests about itself, not a security boundary.
- Stage 1 (v0.4.5, with K2.1): compute `manifestHash`, show `developer-build` or `unverified-build`, fill `stamp.build`. Stage 2 (v0.6.0, with K4): signing, `verified-playced`, tier gating and a signed catalog.
- **Spike K-P0** picks the signature format (minisign, OpenSSH signatures or raw Ed25519) before stage 2.
- A bundle embeds each source in a marked region and re-hashes it at start. The manifest cannot hash itself, so its hash travels in the signature.
- Offline and Steam Deck use work because every check is local. The revocation list shows "last checked". There is no phone-home.

---

## 11. Legacy mapping

| Today (0.3.1) | New home |
|---|---|
| `(x, y, r)` unit | `Unit` with `coords: [x, y]`, `shape: 'disk'`, `params: { r }` |
| Container circle / square / hexagon / custom | `Container` kind `disk` or `polygon` |
| `getContainerOutline()` | Shim over `Container` |
| `stepSweep` | `runPipeline` plus the Manual driver |
| `evalCustomFormula`, seed placement | Propose plugin |
| `snapToTangent` | Built-in Adjust(step) stage `legacy_circle_snap` |
| `overlapsExisting`, `containsCircle` | Built-in Validate via `isSeparated` / `containerClearance` |
| `applyInterstitialStepDown` | Default proposer's `onReject` (circle-aware, but a plugin, not kernel) |
| `computeEnclosingRadius`, `findTopSeed` | `ContainerKind.enclose` for `disk`, and the default Seed handler |
| `computeSessionEfficiency` | Kernel density from `measure` and `freeMeasure` |
| `createAttemptSession`, `updateLeaderPromotion` | Driver `adjustTarget` and `selectWinner` |
| `tolerance_and_clumping` | Adjust(settle) plugin |
| Legacy getters on N-D runs | xy shadow with `legacy: true`; 2D-only plugins are blocked by `meta.dim` |

---

## 12. Codes named in the design sessions

`PATCH_REJECTED`, `CONFLICT`, `NESTED_RUN`, `SLOW_HANDLER`, `EMPTY_FREE_SPACE`, `MEASURE_OVERFLOW`, `INFEASIBLE`, `PLUGIN_MISSING`, `PLUGIN_HASH_MISMATCH`, `GEOMETRY_UNSOUND`, `NOT_QUADRATIC`, `MISSING_RANGE`, `TOO_LARGE`, `NON_FINITE`, `RESERVED_TERM`, `UNSUPPORTED_STACK`, `NONREPRODUCIBLE_SOURCE`, `CROSSCHECK_MISMATCH`, `PAIR_BUDGET`, `MONOTONE_VIOLATED`. Statuses and flags: `rejected_result`, `repaired`, `unsettled`, `capped`, `monotone: 'violated'`, `complete: false`, `lossy: true`, `legacy: true`.
Further codes will be added here as they are implemented.

---

## 13. Open parameters (choose at implementation, then record here)

| Parameter | Used by |
|---|---|
| Bridge limits: default `maxFrame`, timeouts, Role S displacement cap | Section 9.4 |
| Signature format (spike K-P0) and official key ids | Section 10.11 |
| `brand.json` and `branding.json` final field set | Section 10.11 |
| IR limits (nodes per macro, depth, instantiations, bytes, `iter` bound) and the cost budget | Section 14.4 |
| Algebra `dim` cap, `maxPoints` for sweeps, parity-probe definition | Section 14.8 |
| Lesson size limits; LAN classroom sync decision (loopback exception) | Sections 15.2 and 16.4 |
| Scheduler: checkpoint blob size cap, calibration job, default policy values | Section 16.1 |
| Streaming: JSON versus binary quantized frames, optional built-in TLS | Section 16.3 |
| Post and attachment size limits | Section 17.2 |
| 0.3.1 facts 11 to 14 (`hw.maxSteps`, page reads, container definitions, call sites) | Session 1C, see `HANDOFF_PASSOFF.md` |

---

### 13.1 Decided values [F, approved 2026-12-05]
| Parameter | Value | Why |
|---|---|---|
| `limits.maxUnits` | 20,000 default; hard ceiling 100,000 | Equals the Scene primitive cap. Check against the `hw.maxSteps` presets (fact 11) |
| `limits.maxRetriesPerStep` | 8; ceiling 64; the default stack uses 0 | 0.9^8 is about 0.43, so eight shrink-by-10% retries are plenty. 0.3.1 has no retry ladder |
| `limits.maxScaleFactor` | 256 (8 doublings); ceiling 4,096 | The theoretical-radius guess is usually within 2x, and each bracket step costs a full run |
| `limits.maxPairChecks` | 50,000,000 per run | A brute-force pass at N = 10,000 is 49,995,000 pairs. Measure on the Steam Deck and tune to 2 to 5 seconds. Exceeding it raises `PAIR_BUDGET` |
| Ops per patch | `min(200,000, max(limits.maxUnits, 2 x unit count))` | A settle patch may update every unit once, and the 0.3.1 interstitial fill adds about 1,200 units in one patch, which the earlier floor of 1,000 would have rejected (found while building the pipeline, 2026-12-06) |
| `limits.maxQuboVars` | None by default; asks above 500 variables (2026-12-24) | A warning people can go past, not a hard stop (9.3) |
| Event-log size | No cap (2026-12-24) | A person who wants the log gets all of it; files above 5 MB are zipped, and the app shows the size before saving |

---

## 14. Block IR `fdip.blocks` (K7.1-K7.8)

Blocks are a small pure language with no I/O ops. A trusted host-side compiler turns the IR into an ordinary plugin, so strangers can share IR instead of JavaScript. Approved 2026-12-03. Numeric limits are [P].

### 14.1 Schema [F]
```text
BlocksDoc { schemaVersion: 1, kind: 'fdip.blocks',
            portability: 'exact' | 'portable' | 'engine',      // derived: the lowest op tier used; validated
            geometry?:  { id, dim, shapes: { [name]: { params: string[] } },
                          roots: { [rootName]: macroId | 'unbounded' } },
            solver?:    { id, roots: { [rootName]: macroId } },
            projector?: { id, accepts, controls, roots: { [rootName]: macroId } },
            algebras?:  { [algebraId]: Algebra },
            macros: { [macroId]: Macro },
            meta: { names, layout, notes } }                   // never hashed

Macro { in: Type[], params: string[], out: Type[], nodes: Node[], ret: Ref[] }
Node  = [ op, ...Arg ]
Arg   = number | Ref | { p: paramName }
Ref   = "i<k>"  (macro input k)  |  "n<k>"  (earlier node k)
Type  = 'num' | 'bool' | 'vec<N>' | 'unit' | 'orient' | 'patch' | 'prim' | 'elem<algebraId>'
        // [P] reserved: an optional dimension annotation on 'num' (for example 'num:L1.T-1'); ignored by the v1 validator, enforced from K10.4
Algebra { id, dim: int (<= 16) [P], basis: string[dim], table: number[dim][dim][dim] }
        // e_i * e_j = sum over k of table[i][j][k] * e_k
```
- Nodes are SSA and reference earlier nodes by position, so renaming never changes a hash.
- **Macros are content-addressed.** A macro's id is the SHA-256 of its canonical body, and the body contains its callees' ids, so a cycle would need a hash fixed point: **recursion is unrepresentable.** While editing, macros are referenced by name. Sealing resolves names to hashes bottom-up and fails on a name cycle.
- Editing a macro makes a new hash. Callers keep the old version until the user upgrades them.
- `meta` (names, layout, notes) is never hashed.
- The IR is stored as plain JSON in the Blueprint (`geometry.params.irHash` in the recipe, the IR itself in `ext`). `PackBuffer` carries unit data to compiled kernels, not the IR.

### 14.2 Roots (frozen names) [F]
Roots are per-unit or per-pair kernels. The kernel does all the looping, so users never write unbounded loops.

| Root | Maps to | Signature |
|---|---|---|
| `containerClearance` | `Geometry.containerClearance` | unit, container to num (0 or more means inside) |
| `clearance` | `Geometry.clearance` | unit, unit to num (the kernel tests it against tolerance) |
| `snapToContact` | `Geometry.snapToContact` | candidate, neighbours to coords |
| `bounds` | `Geometry.bounds` | unit, margin to min and max vectors |
| `measure`, `logMeasure` | `Geometry.measure` | unit to num |
| `section`, `shadow` | `Geometry.section` / `shadow` | unit, plane or axes to primitives |
| `project` | `ViewProjector.project` | per-unit kernel to primitives |
| `adjust`, `shouldContinue` | Adjust stage, solver stop rule | read-only view to `Patch`, or to bool |
| `pairEnergy`, `unitEnergy` | `ConstraintTerm` | num |
| `metric` | optional distance for probes | vec, vec to num |

Editor labels from earlier drafts map as: contains to `containerClearance`, intersects to `clearance`, projectToBoundary to `snapToContact`, measureBounds to `bounds`, to2D to `project`.
- A `patch` value is write-only: blocks add ops (`emit.update` and so on) but cannot read them back.
- The compiler emits the **batch** forms (`clearanceBatch`, `pairEnergyBatch`) that isolated plugins require.
- `"unbounded"` for `bounds` makes the kernel use brute-force broadphase. This is honest for indefinite metrics, where the interaction region can be unbounded.

### 14.3 Determinism: op tiers [F]
| Tier | Ops | Guarantee |
|---|---|---|
| Exact | add, sub, mul, div, sqrt, neg, abs, min, max, floor, ceil, comparisons | IEEE-754 correctly rounded: bit-identical on every engine |
| Portable | sin, cos, tan, atan2, exp, log, pow | Kernel-shipped, built only from Exact ops with a fixed algorithm: identical bits on every engine |
| Native | the engine's own `Math.*` | `portability: 'engine'`; compared within epsilon |

- ECMAScript does not contract `a*b+c` into a fused multiply-add. A cross-engine test (K7.1 acceptance) verifies the Exact and Portable claims.
- No reassociation or algebraic rewriting. `x+0` can change `-0`, `x*0` is not 0 for NaN or Infinity, and `x-x` is not 0 for Infinity. Constant folding runs only on Exact ops.
- `algebra.mul` sums in fixed order (`i` outer, `j` inner). Fold and iteration order are canonical.
- **Constants (facts verified against 0.3.1 by audit; alias rule approved 2026-12-05 as A7):** the 0.3.1 formula engine defines `TAU = 2 * Math.PI` and `PHI = (1 + Math.sqrt(5)) / 2` and passes **lowercase** `pi`, `tau` and `phi` into `js-legacy` formulas, together with `n`, `k`, `r_step`, `r0`, `R`, `offset` and the functions `sin`, `cos`, `tan`, `sqrt`, `log`, `exp`, `abs`, `floor`, `ceil` (the same names must exist in `fdip-expr@1`); uppercase names are not passed. v0.4.0 keeps the lowercase names unchanged and adds uppercase aliases `PI`, `TAU`, `PHI` with the same values. `fdip.blocks` and `fdip-expr@1` use only the uppercase names, emitted as literals, never computed at run time: `PI` = 3.141592653589793, `TAU` = 6.283185307179586 (exactly `2*PI`), `PHI` = 1.618033988749895. These literals equal the 0.3.1 computed values (checked numerically).
- Control flow: no `while`. Only `iter(n, body)` with a literal bound, and `fold` over kernel-provided finite lists (neighbours, vertices). `if` exists only as `select(cond, a, b)`, so domain-guard blocks are required for `sqrt`, `div` and `log`.
- Output ports are checked for finiteness at run time. A failure is a plugin error, never silent data.

### 14.4 Static validation (before any execution) [F]
Schema and type check; `hash(body) == id`; macro depth and expansion caps; instantiation cap; cost model (every loop has a literal bound, total cost is the sum of calls times body cost, compared with a budget); numeric lint; op allowlist; finite literals only; strings only in `meta` and never evaluated.
Limits [P]: nodes per macro at most 512; macro depth at most 16; instantiations at most 256; IR at most 256 KB; `iter` bound at most 1024; cost budget value set after benchmarking.

### 14.5 Compiler and AD [F]
- **Compiler (K7.3):** host-side and deterministic (stable ordering, no timestamps). Macro calls become functions, not inline copies, so code size stays linear. Static params give one instantiation per `(macro hash, params hash)`. Vectors with literal length compile to scalar locals. The output uses only constructs the K4.2 gate accepts. `codeHash = sha256(compiler version, IR hash, specialization)`, and the compiler version is part of `hashes.engine`.
- **Forward-mode AD:** a source-to-source transform driven by the `deriv` column of the op table derives `clearanceGradient`, `containerGradient` and `pairGradient`. Non-differentiable ops (`abs`, `min`, `max`, `floor`) use declared subgradient rules and are flagged `piecewise`. The existing registration gradient check (relative error under 1e-4) validates the result.
- **Run location:** compiled output is an ordinary plugin. For IR from outside the project it runs in the isolated runner (tier `unverified`, or `verified` if hub-listed). Because IR has no I/O, recompute-verify of an IR-only recipe may run without the `js-legacy` confirmation.

### 14.6 Probes, projector, editor [F]
- **Probes (K7.5):** the kernel's registration probes (symmetry, finiteness, gradient check, bounds soundness, scale law) re-run while editing.
- **Auto-projector (K7.6):** from `section` and `shadow` roots, with a slider per hidden axis above 3D. Parity and branch-cut views use `Primitive.tag` (section 4.2).
- **Editor (K7.4):** the canvas is a view of the IR: plain SVG regenerated from it, one `<g>` per node, one `<path>` per edge, event delegation on the root. Layout is automatic (left to right by dependency depth), and positions are optional `meta`. Interaction is tap-first: tap a palette entry to add, tap an output port then an input port to wire, long-press for a menu, pinch to zoom via `viewBox`. "Make block" infers typed ports from a selected subgraph. Macros drill in with a breadcrumb; undo is IR snapshots; a read-only text view shows the IR. A per-macro node cap keeps SVG fast. It is an `official`-tier in-page plugin in `openPluginModal`, and a single op table drives palette, checker, compiler, AD and docs. Spike K7-S0 measures a 400 to 500 node graph on the Steam Deck browser.

### 14.7 Atlas `fdip.atlas@1` (K7.7) [F]
```text
AtlasIndex { schemaVersion: 1, kind: 'fdip.atlas', entries: AtlasEntry[] }
AtlasEntry { id, title, topic, difficulty: 1..3,
             blocks: BlocksDoc | { ref, sha256 },
             controls: [{ param, label, min, max, step, default }],
             analogy: { text, caveat, refs: [{ title, url, doi, note }] },
             golden: { reference: { kind: 'hand-written' | 'closed-form', id },
                       points: [paramBinding], tolerance } }
```
- Presets are data only. Planned topics: split-complex numbers (`j*j = +1`), Cayley-Dickson algebras (complex, quaternion non-commutative, octonion non-associative, sedenion with zero divisors), nested fibre bundles (the fibre metric depends on base coordinates), fractional (Hausdorff-style) dimension (`measure` scales like `r^D`), multifractal measures, and branch-cut parity.
- Real-world analogies are labelled as analogies with a caveat. Any numeric real-world claim needs a cited source (the roadmap 3.13 rule).
- **Golden check:** each entry at each golden point must equal its hand-written reference rule: byte-equal for `exact` and `portable`, within epsilon for `engine`.

### 14.8 Axiom sweep (K7.8) [F]
```text
SweepSpec { schemaVersion: 1,
            target: { kind: 'algebra' | 'metric' | 'param', ref },
            axes: [{ path, values?: number[], range?: { from, to, steps } }],
            mode: 'grid' | 'random' | 'oat', maxPoints, seed,
            probes: ('commutativity' | 'associativity' | 'triangle' | 'parity' | 'identity' | 'zero-divisors')[],
            probeSamples: int, lawTolerance: number }          // relative tolerance
AxiomReport { pointIndex, binding,
              laws: { [law]: { holds: boolean, worst: number, scale: number, violations: int, examples: tuple[] } },
              structure: { density, minDist, neighbourHist, symmetryEstimate: { order, confidence } | null },
              nonFinite: int }
```
- **Mapping:** `SolverMode 'axiom_sweep'` has `free: 'none'` and `parallelism: 'independent'`. Each sweep point is one `AttemptSpec` whose `overrides: { irParams: binding }` is recorded in the recipe, so sweeps ride `BatchExecutor` and stay reproducible. The report table lands in `metrics.plugins.axiom_sweep`. `selectWinner` ranks by a user-chosen key.
- **Probes:** operand tuples come from the seeded `ctx.rng` stream for `(seed, pointIndex)`. `lawTolerance` is relative to operand scale, so float noise is not reported as a broken law; `worst` is still reported raw. The triangle probe needs a `metric` root and is skipped without one. The parity probe [P] samples closed loops and reports the net orientation flip.
- **Honesty:** `symmetryEstimate` is a heuristic and the UI says "candidate". The report never claims "quasicrystal" as fact.
- `maxPoints` caps the grid (value set at implementation).

### 14.9 Edge cases and guards [F]
| Case | Guard |
|---|---|
| Hostile IR (cycles, size bombs, unknown ops, `NaN` literals, huge `iter`) | Rejected by the validator before any execution |
| Exponential expansion | Functions not inlining; expansion and instantiation caps |
| Indefinite metrics (`dx*dx - dy*dy`) | `sqrt` needs a domain guard or a safe variant; `bounds` may be `unbounded` |
| Contract violations | `clearance` is auto-symmetrized (`min` of both orders); bounds soundness probe |
| Transcendental drift | Op tiers (section 14.3) |
| Compiler drift | Compiler version in `hashes.engine`; golden compile test |

---

## 15. Lessons `fdip.lesson@1` (K7.9)

The classroom is a separate system from the community exchange (section 17): its own document kind, importer, trust root and UI.

### 15.1 Schema [F]
```text
Lesson { schemaVersion: 1, kind: 'fdip.lesson', id, title, language,
         authors: [{ name, keyId? }], license,
         requires: { engine, features: string[] },
         steps: Step[],
         assets: { [name]: { mime: 'image/png' | 'image/jpeg' | 'image/webp', bytes, dataBase64 } },   // no SVG
         signature?: { keyId, alg: 'ed25519', sig } }             // the teacher's own key; over canonical JSON minus signature
Step   { id, title, markdown: string,                              // restricted subset, see below
         setup: { blueprint?: Blueprint | { hash }, blocks?: BlocksDoc | { hash }, atlasEntry?: id,
                  projector: { id, controls: [{ id, value, locked: boolean, min?, max? }] } },
         task?: { prompt, checks: Check[], hints: string[], attempts?: int },
         milestone?: { label } }
Check  = { kind: 'verify', mode: 'fold' | 'recompute', epsilon? }
       | { kind: 'metric', key, op: '>=' | '<=' | '==', value, tolerance? }
       | { kind: 'recipe-match', fields: string[] }
       | { kind: 'invariant', law, holds: boolean }                // via the K7.8 probes on the submitted IR
GradeReport { lessonId, stepId, checks: [{ kind, pass, detail }], engine, blueprintHash }   // local only
```
Correction to an earlier brief: `Blueprint.verify` belongs to the Blueprint API (K2.1 and K2.4, section 8.4), not K2.2.

### 15.2 Rules [F]
- **Recording:** teacher mode captures the current Blueprint, blocks and projector control values into a Step. Export is canonical, so the same lesson gives the same bytes.
- **Grading order:** a submitted Blueprint is imported with `mode: 'view'`; `verify` with `fold` always runs (no code); `recompute` runs only for IR-only recipes and official hash-matched plugins, never `js-legacy`.
- **Metric checks** recompute the metric from the submitted `finalUnits` via the geometry's `measure` and `freeMeasure`, never from the submitted `metrics`.
- A check needing a missing plugin reports `PLUGIN_MISSING` and the step is ungradable, not failed.
- **Markdown subset:** headings, paragraphs, emphasis, lists, code. No raw HTML. URLs are plain text, not clickable. Images only from `assets`. Rendering builds DOM nodes with `textContent`.
- A locked slider is a UX constraint, not a security boundary.
- **Trust:** a lesson is data. A signature means "signed by key `<fingerprint>`", never "Verified". The app never fetches lessons from the network and never uploads anything from the classroom.
- Posts from the community exchange may attach a lesson, but import goes through the classroom importer with its own confirmation.
- **Limits [P]:** lesson at most 20 MB, at most 200 steps, at most 50 assets.
- **LAN sync (optional, later, decision pending):** serving lessons to a classroom over a local network means listening beyond loopback, an exception to the 127.0.0.1-only rule (see section 16.4). The default is file-based distribution (zip, USB, download).

---

## 16. Distributed scheduling and streaming (K8.1-K8.2)

### 16.1 Scheduler schemas (K8.1) [F]
```text
hello gains an optional field (additive, K1.9):
NodeCapabilities { cores, memoryMB, simd: string[],
                   gpu: { api: 'cuda' | 'wgpu' | 'metal' | 'other', tier: 0..3, memoryMB } | null,
                   precision: ('f64' | 'f32')[], roles: ('S' | 'E' | 'Q')[],
                   deterministic: boolean, power?: 'mains' | 'battery' }       // self-reported hints only
Measured { latencyMs, throughputScore, calibrationHash }    // measured by the coordinator with a calibration job; never self-reported

ScheduledJob { schemaVersion: 1, jobId, batch: BatchJob,
               class: 'interactive' | 'normal' | 'background', priority: 0..9,
               requires: { roles?, precisionMin?, dimMax?, deterministic?, gpu? },
               preemptible: boolean, crossCheck?: 0 | 1 | 2, resume?: CheckpointBlob }
CheckpointBlob { schemaVersion: 1, jobId, attemptIndex, epoch, seq, step, unitsHash,
                 units: PackBuffer (wire form) | Unit[], unitMeta, skipped }   // taken only at step boundaries
SchedulerPolicy { aging: { afterMs, boost }, maxConcurrentPerNode,
                  preemption: 'checkpoint' | 'none', routing: 'fastest' | 'balanced' | 'locality' }
Bridge methods: sched.offer, sched.preempt { attempt, graceMs }, sched.checkpoint { blob }, sched.resume, sched.done, sched.cancel, sched.ping
```

### 16.2 Rules [F]
1. **Results are independent of routing.** Each attempt's rng derives from `(baseSeed, index)` and handlers are stateless, so the same recipe gives the same attempt result on any deterministic executor of the same precision class. Cross-precision results are flagged, never silently mixed, and the winner is chosen from host-recomputed metrics.
2. **Resumable means stateless.** A step boundary's whole state is units, meta and the step counter, because per-handler rng streams derive from the step. A plugin that keeps state across calls declares `meta.stateful`, which forces `preemptible: false` for any job whose stack contains it.
3. **Resume correctness:** an interrupted-then-resumed run must end with the same `unitsHash` as an uninterrupted run (byte-equal within one engine). This is a conformance vector. The host verifies a blob's `unitsHash` before accepting it.
4. **Checkpoints** occur every 500 commits (the event-log cadence) and at any step boundary after a `sched.preempt`.
5. **At-least-once with fencing.** Execution is idempotent by `(recipeHash, attemptIndex)`. Every assignment carries an `epoch` that increments on reassignment, and results with a stale epoch are discarded.
6. **Node loss:** a timeout reassigns the attempt from its last checkpoint with `epoch + 1`.
7. **Capabilities are untrusted hints.** The coordinator calibrates with a deterministic micro-job. A node whose results fail host revalidation earns strikes and is dropped for the session.
8. **Cross-check:** `crossCheck: k` runs an attempt on k extra nodes. A `unitsHash` mismatch within one engine and precision class raises `CROSSCHECK_MISMATCH`. Host revalidation still decides.
9. **Priority:** classes plus aging prevent starvation. Only `background` jobs are preempted by `interactive` ones. Scheduling order never affects results.
10. **Endpoints** are only those in the user's `bridge.json`, with the K6 per-run consent. There is no network discovery.
11. **Quantum endpoints** serve role Q jobs only, are non-preemptible, and are `deterministic: false`.
12. **Persistence:** the queue and checkpoint blobs are stored locally, so a coordinator restart resumes. Blob size is capped.
13. **Privacy:** layouts leave the machine only to consented endpoints. No telemetry.

### 16.3 Streaming schemas (K8.2) [F, wire details P]
```text
StreamProfile { schemaVersion: 1, maxFrameBytes: 262144, targetFps: 1..60, maxBitrateKbps: int,
                coordQuant: 'f64' | 'q16' | 'q32', lod: 'full' | 'auto' }
StreamHello   { protocol: 'fdip-stream@1', token, scope: 'view' | 'control', profile, client: { width, height, dpr } }
StreamFrame   { schemaVersion: 1, seq, t, kind: 'key' | 'delta',
                scene?: Scene,                                        // key frames
                delta?: { upsert: Primitive[], remove: int[], bounds? },   // keyed by (unitId, role)
                q?: { min: number[], max: number[] },                 // quantization frame for q16 or q32
                stats: { bytes, droppedFrames, lod: boolean } }
StreamControl { seq, kind: 'set-control' | 'pause' | 'resume' | 'seek' | 'request-key', id?, value? }
```
- The projector runs on the server. The thin client only draws primitives, and `Scene` is the contract boundary.
- **Bandwidth is the real limit.** 256 KB at 60 fps is about 15.4 MB/s, roughly 123 Mbit/s. So `maxFrameBytes` is a ceiling, not a target. The server picks fps and detail from `maxBitrateKbps` (frame budget = bitrate / 8 / fps): delta frames, then quantized coordinates, then `lod: 'auto'`. Any reduced-detail frame sets `stats.lod: true` and the viewer shows it.
- **Delta keying:** delta frames cover unit primitives only. A streamed projector must emit at most one primitive per `(unitId, role)`, otherwise the server sends key frames only. Container, hole, guide and label primitives change rarely and travel in key frames.
- **Transport:** NDJSON over HTTP streaming (`fetch` plus `ReadableStream`), which Python's standard library can serve. Controls go by `POST`. WebSocket is optional later, because the standard library has no server for it.
- **Replay:** the same frames can be produced from an `EventLog` fold (section 8.3), so `seek` works on recorded runs.
- Frames are never hashed, and `t` is stream-local. A stream cannot affect a Blueprint.

### 16.4 Security rules for remote streaming [F]
- **Non-loopback listening is an exception to the 127.0.0.1-only rule.** It is off by default and enabled only by an explicit `--listen ADDR`. It requires a random token of at least 128 bits shown in the launcher, a `Host` header allowlist (against DNS rebinding), an `Origin` check, a connection cap, idle timeouts and rate limits, with an optional client IP allowlist.
- Tokens are scoped. `view` is the default; `control` is a separate token that may only set the projector's declared controls and pause or seek, never install plugins or run code.
- Anything beyond a trusted LAN should use an SSH tunnel or a TLS reverse proxy. Built-in TLS [P] works only if the user supplies a certificate (standard-library `ssl`).
- **The viewer treats every frame as untrusted data.** It enforces the byte cap before parsing, JSON depth, the primitive cap (20000), finite numbers, kind and role allowlists, text via `textContent` with a length cap, and no images, URLs or HTML. Unknown fields are ignored, tags map to the host palette, a non-monotonic `seq` triggers a rate-limited `request-key`.
- **Runtime requirement:** the kernel is JavaScript, so a streaming host needs a JS runtime: Node (already optional for the tests) or a headless Chromium. This is an optional dependency of server nodes only, and the core app stays zero-dependency. The launcher must detect it and report clearly. How the 0.3.1 headless sweep runs JavaScript is still to be confirmed (`HANDOFF_PASSOFF.md`).

---

## 17. Community exchange `fdip.post@1` (K9.1)

Separate from the classroom (section 15): different document kind, importer and trust root. The forum never grades and the classroom never uses the network.

### 17.1 Schemas [F]
```text
Post  { schemaVersion: 1, kind: 'fdip.post', id, title, author: { name, keyId? }, license (SPDX), tags: string[],
        body: markdown subset,
        attachments: [{ kind: 'blueprint' | 'blocks' | 'lesson' | 'atlas-entry' | 'bundle', name, sha256, bytes, data? }],
        signature?: { keyId, alg: 'ed25519', sig } }
Index { schemaVersion: 1, kind: 'fdip.index', publisher: { name, keyId },
        posts: [{ id, title, tags, sha256, bytes, path }], signature }
```

### 17.2 Rules [F]
- The exchange is read-mostly: signed static JSON indexes (Git-backed repositories or any static host) plus links to GitHub Discussions (ROADMAP 4.6). The app has no accounts and no uploads. A user posts through their browser, or opens a pull request with an exported bundle.
- **Import is `mode: 'view'`:** schema validation, size caps, and a hash check against the index. No JavaScript is auto-run.
- An IR attachment may be compiled and run only after an explicit "Run", using the local compiler. A `js-legacy` attachment is shown as text with its hash and runs only through the normal plugin install flow.
- **Labels:** `Community`, and "Signed by key `<fingerprint>`". Never "Verified".
- Subscribing to an index is a user action with a fingerprint confirmation, like adding a custom catalog (section 10.11). Fetching is user-initiated: no phone-home and no auto-update. Local copies work offline.
- Moderation is delegated to the hosting platform and to ROADMAP 4.6. Reporting uses ROADMAP 4.5.
- Attachments are de-duplicated by `sha256`.
- **Limits [P]:** post at most 5 MB, attachments at most 20 MB in total.

---

## 18. v1.0.0 compatibility guarantees and extension points

### 18.1 Document kinds
| `kind` | `schemaVersion` | Section |
|---|---|---|
| `fdip.blueprint` | 1 | 8 |
| `fdip.blocks` | 1 | 14 |
| `fdip.atlas` | 1 | 14.7 |
| `fdip.lesson` | 1 | 15 |
| `fdip.post`, `fdip.index` | 1 | 17 |
| `fdip.bundle` (K10.3) | reserved | ROADMAP K10.3 |
| `playced.sweepset`, `playced.sheet` | 1 | the zip of a sweep set; 21.2 |
| MANIFEST, `bridge.json`, `brand.json`, `branding.json` | 1 | 10.11, 9.4 |

Every JSON document starts with `{ schemaVersion, kind }`, so any importer can route and reject by those two fields before reading anything else.

### 18.2 Guarantees from v1.0.0 [F]
- Every `schemaVersion: 1` document remains importable by all 1.x releases. Changes are additive only until 2.0.
- Deprecations need at least two minor releases of notice, listed in `CHANGELOG.md`. The legacy 0.3.1 plugin API shims are frozen and listed. A `migrate` plus a test vector accompanies any schema version bump.
- Blueprints exported by v0.4.x to v0.9.x are kept as golden fixtures, and 1.0 must import and `verify` them.

### 18.3 Extension points v0.4.0 must leave open [F]
| Point | Why |
|---|---|
| `Primitive.tag?` accepted by the Scene validator, unknown tags tolerated | Parity and branch-cut views (K7.6) |
| `AttemptSpec.overrides` free-form JSON, recorded in the recipe | Axiom sweeps (K7.8) |
| `hello.capabilities` open object | `NodeCapabilities` (K8.1) |
| Handlers stateless by contract; `meta.stateful` flag reserved | Checkpoint and resume (K8.1) |
| Event-log checkpoints at step boundaries carry `unitsHash` | `CheckpointBlob` (K8.1) |
| Scenes with at most one primitive per `(unitId, role)` possible | Delta streaming (K8.2) |
| Type grammar reserving a `num` dimension annotation | Units of measure (K10.4) |
| `{ schemaVersion, kind }` header on every document | Routing (18.1) |

### 18.4 `Primitive.tag` [F, approved 2026-12-03]
```text
Primitive.tag?: string       // optional, kernel-opaque
  grammar: /^[a-z][a-z0-9._:-]{0,31}$/
  conventional values: 'parity:+', 'parity:-', 'branch:<k>', 'cut', 'null'
  the host maps tags to a fixed colour-blind-safe palette AND a pattern (hatch, dash or marker);
  an unknown tag gets a palette slot from hash(tag); plugins cannot supply colours;
  at most 16 distinct tags per Scene, extras collapse to 'other'
```

## 19. Screen parts (F.3), summary and layout check

Added 2026-12-24, additive. Readouts are built. Controls, views and the shell are still to come and will use the same part shape.

- `FDIP.registerPart({ id, apiVersion: 1, name, places[], mount(box, api) -> undo? })`. A second part with the same id is refused, so none is replaced by accident.
- `api` is frozen: `{ place, size: 'line' | 'full', record, summary(), health(), openResults | null }`. `record` is the Blueprint without its events, frozen all the way down.
- A part draws only in its box and reads no other part. A `mount` that throws leaves that part out and nothing else.
- Parts are mounted again when the record changes and undone when the box or their plugin goes.
- `FDIP.getFace()` lists places and parts. `FDIP.showPart(place, id, on)` switches one part in one place. A switched-off part stays registered.
- `summarizeRun(bp)` returns `{ schemaVersion: 1, mode, status, attempts, winner, equal, offset, units: { asked, placed, fillers, missing, extra }, container: { kind, shape, start: { size, area }, final: { size, area }, change } | null, material: { used, fillers, left, share }, reach, overlapAllowed }`, or `null` for something that is not a Blueprint. Unknown numbers are `null`.
- `checkLayout(bp)` returns `{ ok, units, invalid, outside, overlaps, first, checked[], notChecked[] }`. `ok` is `null` when it cannot judge. It counts every problem; `verifyBlueprint` uses the same code and stops at the first.
- `diff` also lists `reach`, the farthest unit edge from the container's middle. `metrics.core.rEff` keeps its 0.3.1 meaning: the radius around the middle of the units.

Added in 0.7.23.0: places `results.change` (change the run and run it again) and `results.cut` (can it be cut).

Added 2026-12-25: places `results.picture`, `results.formula`, `results.graph`, `results.replay` and `results.exports` in the results window. `record` is `null` there after a sweep on the backup engine, which keeps none. `FDIP.fillPlaces()` fills the places of a window that added them after it opened. `openPluginModal(html, { wide: true })` takes most of the screen and closes on Back. `FDIP.openResults(view?)` takes `"finished"`, `"replay"` or `"graph"`. `FDIP.openSweepSet(factor)` opens the planner of a sweep set.

### 19.1 What a plugin says about itself

Added 2026-12-24. `meta` may hold `title`, `summary` and `features[]` beside `name`, `version` and `requires`. The host reads them through `FDIP.registerSkeleton(MODULE)`,
which also runs `validate` and `mount`. They are text from outside: cut to 60, 160 and 100 characters and never shown as HTML. For a plugin that is off, title and summary are
read from its source without running it. `FDIP.getPlugins()` returns `{ name, running, on, error, title, summary, version, features }` for each.

### 19.2 Names, buttons and groups (W.2, F.4)

Added 2026-12-25, additive.

- A name has one owner: `button`, `result button`, `stage`, `energy term`, `formula`, `screen part` and `toolbar group`. Registering a name of another running plugin, or of the app, throws. Unloading a plugin frees its names.
- `FDIP.addToolbarButton(label, press, options)`: `options` is `{ group?, state?, className? }` or, as before, a class name. `FDIP.addCompletionAction` takes `{ opens?, className? }`.
- `FDIP.registerToolbarGroup(group, changed?)` makes the caller the home of a group; its buttons leave the bar while the home exists. `FDIP.getToolbar(group?)` returns `{ label, group, note, state(), press() }`.
- `FDIP.openResults(view?)` presses the first result button with `opens: "results"`.
- `onSweepComplete` and `onRunComplete` keep one hook for each plugin and key.

## 20. Settings (F.4)

Added 2026-12-25, additive. Everything a run depends on is one plain JSON object.

- `kernel.SETTINGS` is the list of settings: `{ key, label, kind, start, min?, above?, max?, choices?, main?, ask?, unusedIn?, when?, help? }`. `kind` is `number`, `whole`, `choice`, `switch`, `formula`, `points`, `names` or `map`. A key may have a dot (`overlap.mode`). `main` marks what a small screen shows first, `ask` what a person has to give, `unusedIn` the solve modes that ignore it. `when: { key, is }` or `{ key, not }` names another setting it depends on, and `settingMatters(definition, raw)` answers both. A choice with `needs` only makes sense where that other setting can be given.
- `cleanSettings(raw)` returns a complete copy: a value that is missing or not allowed becomes its `start`. `checkSettings(raw)` lists `{ key, label, message }` for what must be asked for. A screen asks first and never lets `cleanSettings` decide in silence.
- `requestFrom(settings)` makes the request for `runPipeline`. Every screen uses it, so equal settings give equal runs.
- `getSetting`, `putSetting`, `settingValue(definition, value) -> { ok, value }`, `shapeVertices` and `overlapLength` are the small steps. `kernel.FORMULAS` holds the built-in formulas.
- `FDIP.getSettings()` returns what the next run will use. `FDIP.setSettings({ key: value })` changes the controls: all of the values, or none and an error.
- A run keeps the settings it was started with. Changing a control changes the next run only.

- `unitSizeSteps(settings)` searches for a unit size that holds every unit in every attempt. It yields `{ trying, best }` before each attempt and ends with `{ best }`, 0 for none. The answer fits; it is not proven to be the largest.

### 20.1 What a face needs (F.5)

A face is a page. It carries the engine, `core/fdip_draw.js` if it shows layouts, and the parts it wants. It offers `registerPart`, mounts each part in a place with the `api` of section 19, asks for what `checkSettings` lists, and runs `runPipeline(requestFrom(settings))`. The calculator (`faces/calculator.html`) is the smallest example. A place name means the same on every face: `results.summary` is the full version, `ledger.summary` one line.

`PLAYCED_DRAW` has `layout(canvas, { units, outline }, options)`, `fromRun(blueprint)`, `fitCanvas` and `watchCanvas`.

- `describeSettings(settings, leave?)` says settings in one line, `describeContainer(settings, R?)` the container, and `changedSettings(before, after) -> [{ key, label, from, to }]` what differs. What neither run uses is left out. Every screen uses these, so settings read the same everywhere. (Added in 0.7.10.0.)
- `positionsTable(bp)` is the winner's units as CSV text at full precision; `formulaText(bp)` is the formula with its names explained. Both read the record only and throw `BAD_BLUEPRINT` for anything else. (Added in 0.7.11.0.)

### 20.2 What a settle stage may leave

- `registerStage(..., { allows(params, legacy) -> { pair?, filler? } | null })`: the overlap, as lengths, that a stage may leave on purpose with these settings. The answer is stored as `allows` in its `constraintStack` entry, so it is part of the recipe hash. `checkLayout`, `verifyBlueprint` and `summarizeRun` widen the run's own tolerance by the largest one.
- `registerStage(..., { params, setParams(params) })`: `setParams` takes earlier settings back, so the run history can restore them. It must ignore what it does not know or cannot use. Without it the history says that the plugin's settings were not put back. The kernel does not call it. (Added in 0.7.10.0.)
- A runner always finishes a complete attempt, also one that ended at the outer boundary.
- `summarizeRun(bp).steps` is `{ placed, skipped, unusable }` for the winner, or `null`. `unusable` counts steps where the formula gave no position.
- `verifyBlueprint` also compares `metrics.core.placed`, `requested`, `freeMeasure` and `rEff`, and picks the winner again with the run's solve mode. `WINNER_RULE_CHANGED` means the file is from a version with another rule.
- `diff` works out both hashes itself, and a step differs when its unit's size, shape or orientation does.

### 20.3 Real sizes

Added in 0.7.12.0, additive.

- `config.length: "mm"` says that every length in the record, container, positions and radii included, is in millimetres. It is part of the recipe, so the checksum covers it. Without it the numbers are plain. No other value has a meaning yet; a reader treats one as plain numbers.
- The setting `length` is `"none"` or `"mm"`. Centimetres and inches exist on screens only: `LENGTH_UNITS[id] = { label, name, per, digits }`, where `per` is the number of millimetres in one. `lengthText(v, length, shown?, digits?)` and `areaText` write a number with its unit. `describeSettings`, `describeContainer`, `changedSettings` and `positionsTable` take `shown` too.
- The setting `margin` becomes `container.inset` (contract 3), which `contains` already honours. The container's area does not shrink with it.
- The shape `rectangle` has the settings `width` and `height`. Its container is a polygon with `preset: "rectangle"` and `R` half the longer side, which is also what `R` means in a formula. `cleanSettings` sets `R` from the two sides. `rectangleOf(container)` gives `{ width, height }`, or null when the corners are not an upright rectangle around the middle. (0.7.13.0)
- `mode: "rows"` places units without a formula (0.7.15.0). The first step works out several grids of points with the run's spacing (staggered and straight, along x and along y, from the corner, around the middle, and 24 shifts that follow the attempt's offset) and keeps the one with the most places inside the container, or the first that holds `legacy.rowsWant`. The first unit's `tags` are `["rows", "staggered" | "straight", "across" | "upright"]`; `rowsText(bp)` says them in words. With more than four million grid cells it offers no places.
- A propose stage may answer `{ done: true, message }`. The attempt then ends as complete, with the code `NO_MORE_PLACES`, and the step does not count as skipped. (0.7.15.0)
- `fineness(r0)` is `min(1, r0 / 3)`. The fixed steps of the 0.3.1 stages (the seed scan of 1, the least spacing of 0.5) are multiplied by it, so layouts with a unit radius of 3 or more are as before.
- `FDIP.getUnit()` is `"mm"`, `"cm"`, `"in"` or null. A screen part gets the same as `api.unit`. All numbers in the api stay in the engine's own count.

## 21. Formulas as data `fdip-expr@1`, and sheets

Added 2026-12-25, additive.

### 21.1 The language
- Numbers, names, `+ - * / %`, `**` or `^` for a power, brackets, `< <= > >= = == != `, `and or not` (or `&& || !`), `test ? a : b`, and the functions in `kernel.EXPR_FUNCS`. `0 < x < 5` means both. `-x ^ 2` is `-(x ^ 2)`.
- Every value is a number or a yes or no, and the two are never mixed. The constants are `pi`, `tau` and `phi`, also in capitals. Any other name is an input.
- At most 2,000 signs and 120 levels. No loops, no text, no access to anything outside. The names of 14.3 are all there.
- `parseExpr(text)` returns `{ ok: true, type: 'num' | 'bool', names[], tree, sameAsJs }` or `{ ok: false, at, message }`. `compileExpr(tree)` returns a function of `{ name: number }`. `explainExpr(tree, values)` returns `{ from, to, message }` for the first place that has no value, or `null`.
- `sameAsJs` is true when JavaScript reads the same text the same way, to the last bit. A `js-legacy` formula for which it is true is worked out by this evaluator; its recipe, hashes and result do not change. One with `^`, which JavaScript reads as something else, still runs as JavaScript. The confirmation of section 8 is unchanged.
- The functions are the browser's own, so this is the native tier of 14.3. Exact and portable tiers come with blocks.

### 21.2 Sheets (`core/fdip_sheet.js`)
- `playced.sheet`, version 1: `{ kind, schemaVersion, title, formula, rule, example: { name: number }, kept: [{ name: number }] }`. `formula` has one `name = expression` on each line, `rule` one comparison on each line, and `#` starts a note.
- `read(sheet)`, `run(sheet, example)`, `impact(sheet, example, share)`, `reach(sheet, example, name)` and `curve(...)` are pure. `report(sheet, share)` puts them together as `playced.report`: outcome, method and example, as plain data.
- `reach` searches from 0 to a thousand times the present value in steps, so it can miss a change that comes and goes between two steps. A report says that it is about one example and not a proof.

## 22. Cut files (`core/fdip_cut.js`)

Added in 0.7.14.0, additive. `PLAYCED_CUT` (on the main screen `FDIP.cut`) reads a run's record and nothing else. It shares no code with the engine, so its measuring is a second opinion.

- `plan(record, { keep, kerf, between, moved, fillers, border, scale })` returns `{ ok, problems: [{ code, ... }], notes, cuts: [{ x, y, r, small, own }], border, figures, tight }`. Every number is in millimetres. `keep` is `units` (the circles are the parts), `sheet` (they are holes) or `lines` (nothing is moved and only overlaps are refused). `moved` leaves the lines at true size but still checks the room. `scale` is the number of millimetres in 1, for a record without `config.length`.
- Two circles must be `kerf + between` apart when they are parts, and `between`, but more than nothing, when they are holes. Holes keep the same strip to the border. One micrometre is forgiven.
- Codes: `NOT_CIRCLES`, `NO_SCALE`, `NO_CHOICE`, `NO_KERF`, `BAD_BORDER`, `BORDER_TOO_FINE`, `EMPTY`, `OVERLAP`, `NO_ROOM_FOR_CUT`, `HOLES_TOO_CLOSE`, `OUTSIDE`, `HOLES_AT_EDGE`, `HOLE_SMALLER_THAN_CUT`. The note `CUT_OVER_EDGE` does not refuse.
- `write(plan, "svg" | "dxf", "mm" | "in", words?)` gives the text of a file, or throws. It writes, reads its own text back and measures it against the plan (`proof`). SVG has its size in the unit and one step in the drawing is one unit. DXF is release 12 (`AC1009`): `CIRCLE` and closed `POLYLINE` on the layers `FILLERS`, `UNITS` and `BORDER`. It has no field for the unit; a comment at the top names it.
- Since 0.7.20.0 units of other shapes (section 26) are cut too. Such a cut has `corners`, and `bulge` for the line from each corner to the next: 0 is straight, otherwise the tangent of a quarter of the arc's angle, positive to the left, as in DXF. No arc is longer than a quarter turn. `movedOutline(outline, d)` gives a line that is everywhere `d` from an outline `{ corners, round }`, or null when a part is too narrow; the code is then `SHAPE_TOO_FINE` or `HOLE_SMALLER_THAN_CUT`. `plan.other` is true when a unit is no circle.
- The setting `fullGap` sets `config.fillerTolerance` to the whole gap and `legacy.fullGap` to true, for a gap only. A stage reads it as `ctx.fillerTolerance`.

## 23. Yardsticks (`core/fdip_limits.js`)

Added in 0.7.16.0, additive. `PLAYCED_LIMITS(kernel, table)` (on the main screen `FDIP.limits`) says how a finished run compares.

- `yardsticks(record)` returns `{ asks, mine, asked, rows, known, limit, table: { source, url } }`, or null when nothing can be compared: no container, or units of different sizes (other shapes than circles are compared since 0.7.19.0, see section 26). `asks` is `count` (more is better) or, for Fit, `size` (the container's `R`, smaller is better). Fillers are not counted.
- `rows` is what `kernel.rowArrangement` finds. `known` comes from `data/circles_in_circle.json` and is null for other containers and beyond 100 circles. `limit` is proven: the inequality of Oler for the hull of the container moved inward by a radius and the margin, and in a circle the proven best layouts too. It uses the closest distance the run's own check would accept.
- A limit is never rounded in favour of a layout. In Fit it is the last size that surely fails, not the first one that might do. Whoever adds a table adds its source to the file, and a test that checks the copy.
- `leastCircle(n, r, spacing)` is what `FDIP.theoreticalMinRadius` returns. `PLANE` holds the two densities of endless patterns.

## 24. Drawn borders (`core/fdip_board.js`)

Added in 0.7.17.0, additive. `PLAYCED_BOARD` (on the main screen `FDIP.board`) is the drawing work without a screen.

- A border is a list of corners `[x, y]`, y up, in the engine's numbers, millimetres when sizes are real. The last corner joins the first.
- `problems(corners)` returns `[{ code, sides? }]`: `NOT_POINTS`, `TOO_FEW`, `CROSSING` or `FLAT`. An empty list means the border can be used. Sides that only touch count as crossing.
- `settle(corners)` returns `{ points, R }`: idle corners removed, counter-clockwise, the middle of its width and height at 0, 0, and the farthest corner. It throws with the code of the first problem.
- `roundCorners` draws a round as short straight sides that never take in more room than the true round, so what fits the drawing fits the real thing.
- `shapeAt(picture, x, y, tolerance)` finds the edge of the shape at a dot of a picture. `simplify(corners, slack)` keeps every corner it was given within `slack` of the result.

A plugin adds a way to make a border with `FDIP.registerBorderMaker({ id, apiVersion: 1, name, again, open(desk) })`. `again` is its name when there is a border to change. `desk` has `border` (corners or null), `settings`, `unit` (`mm`, `cm`, `in` or null) and `use(corners)`, which checks the border again and throws when it is not sound. Since 0.7.18.0 it also has `zones` and `start` (`border` or `zones`), and `use(corners, zones)` takes areas in the same coordinates; `use(null, zones)` keeps the container there is. A maker with `zones: true` opens from "Keep areas free" too.

Since 0.7.20.0 a maker with `units: true` can also draw a unit. It is then opened with `start: "unit"`: `border` holds the corners of the unit there is, or null, `zones` is empty, and `use(corners)` puts the drawing in place as the settings `unit: "custom"` and `unitCorners`. `asUnit(corners, most?)` in `PLAYCED_BOARD` gives `{ points, R, middle, moved }` with at most 64 corners; `moved` is how far a line may have moved.

Added in 0.7.27.0, additive:

- In `PLAYCED_BOARD`, for a border as `{ corners }` or an area in either form of section 25: `turnZone(z, degrees, middle?)`, counter-clockwise and exact for quarter turns; `mirrorZone(z, k, at?)`, `k` 0 for left to right and 1 for top to bottom; `stretchZone(z, [across, up], from)`, which keeps a round area round; `balance(z)`, the middle of the material, which stays in place while a shape turns; `levelBy(corners)`, the degrees until the longest side is level.
- A `desk` also has `kinds` (what this maker can draw here, of `border`, `zones` and `unit`), `go(start)`, which opens the maker again for another kind without closing the window, and `setUnit(unit)`, which changes how sizes are shown on every screen and returns `{ settings, unit }`. A maker may ignore them. One that lets a person draw several kinds in one visit calls the `use` of each desk when the person says so, and none before.

`LIMITS.previews(container, r, tolerance)` returns `{ rows, limit }` for a container with nothing in it: what plain rows give, and the proven limit. `rows` is null when there would be too many to try.

## 25. Areas kept free

Added in 0.7.18.0, additive. The setting `zones` lists areas that no unit may enter: `{ at: [x, y], r }` or `{ corners: [[x, y], ...] }`, measured from the middle of the container.

- In a request they are `container.holes`: `{ kind: "disk", params: { center, R }, margin }` or `{ kind: "polygon", params: { vertices }, margin }`. `default_circle_geometry` accepted disks only before. The edge margin is also the margin of every hole. `kernel.zonesOf(container)` reads them back, or gives null for a kind that settings cannot say.
- Holes may touch, overlap and stick out. `freeMeasure` is the exact area that is left, found by adding up its edge. Round holes that lie inside and apart are subtracted one by one, to the same bits as before.
- `Fit` scales the container and leaves the holes as they are. When they cover the start size whole, the run fails with `EMPTY_FREE_SPACE` as section 3 says, and the page asks about it beforehand.
- The first unit starts at the nearest free place when the middle is kept free and it was asked to start there.
- `summarizeRun(record).container.zones` is their number. Without holes every request, layout and hash is what it was.
- Screens draw them with `outline.zones` (`PLAYCED_DRAW.zonesIn(container)`), and `FDIP.getContainerOutline().zones` gives the ones on screen.
- `PLAYCED_CUT.plan` measures the strip beside each area on its own: `IN_KEPT_FREE` for a circle that lies partly in one. `zones: true` adds them on the layer `KEEP_FREE_ONLY_FOR_REFERENCE`. `figures.closed` is their share of the sheet.
- `yardsticks` and `previews` stay proven: the limit is the smaller one of Oler's for the whole container and the free area divided by the area of a unit. The table of best known layouts is for empty circles, so `known` is null.

## 26. Units of other shapes

Added in 0.7.19.0, additive. `core/fdip_shapes.js` registers the geometry `flat_shapes` and four stages through the same functions a plugin uses. Without it, circles work as before. Requests with circles do not mention it.

- **Units.** `{ coords: [x, y], orientation: [angle] | null, shape, params }`, angle in radians, counter-clockwise. Shapes: `disk { r }`; `ngon { n, r }`, `r` from the middle to a corner, standing on a flat side; `box { w, h, round? }`, a capsule when `round` is half the shorter side; `drawn { corners }`, at most 64 corners, no crossing sides, turned around 0, 0.
- **Distances.** A shape is one or more convex pieces with a common rounding. `clearance` is exact when units are apart. When two convex units overlap it is the shortest way out, negative; for bent ones it is the deepest pair of pieces. `isSeparated` and `isContained` decide, with the same epsilons as for circles.
- **More than contract 3 asks for:** `alwaysNumber: true` (a distance is defined for every pair, so nobody has to ask), `farthest(unit)`, `outline(unit)` gives `{ corners, round }` in place, `pattern(shape, params, need, sameWay, plain?)` gives `{ a, b, units: [{ at, turn }], cover }` (since 0.7.21.1 it also searches from corner to corner; `plain` leaves that out, for runs whose `config.legacy.patternBy` is not 2), `arrange({ container, shape, params, need, how, by, pattern, want, offset, maxUnits, quick })` gives `{ places: [{ x, y, turn }], tags, cover }`, and `pullIn(...)` moves units straight towards a point.
- **Stages** `shape_seed`, `shape_propose`, `shape_snap`, `shape_fill` run only when a request names them in `config.legacy.stages`. They read `config.legacy.unit`: `{ shape, params, how: "free" | "same" | "outward", by }`, and for rows `config.legacy.pattern`, which is saved so that nobody has to search for it again. `registerStage` takes `optIn: true` for such a stage.
- **Settings:** `unit`, `unitWidth`, `unitHeight`, `unitRound`, `unitCorners`, `turn`, `turnBy` (degrees). A setting may have `when: { key, in: [...] }` or `notIn`. For a rectangle or a capsule `r0` is half the longer side, worked out from the two sizes. `settingLabel(definition, settings)` is what a screen calls a setting.
- **Helpers:** `unitOf(settings)` (null for circles), `unitSettings(unit, r0)` back again, `withUnitSize(settings, r)`, `unitWords(unit, length, shown)`, `containerOf(settings)`, and `flatUnit(unit, geometryId)`, which gives any screen `{ x, y, r, form? }`; `form` is `{ corners, round }` around `x, y`. `FDIP.unitPath(ctx, unit)` draws it.
- An overlap is refused by `checkSettings` (`overlap.value`), because these units never overlap. A gap is `config.tolerance`, as with circles.
- `positionsTable` adds the columns `shape` and `turned_degrees` when a run has other shapes; `radius` then reaches the farthest corner. `summarizeRun(record).unit` is null for circles.
- `yardsticks` and `previews(container, r, tolerance, unit)` use the free area divided by the area of a unit as the limit, and `arrange` for the rows. `known` is null.

`arrange` takes `grid: true` since 0.7.24.0: a plain grid of the boxes around the units is tried too, and `tags` then has `"grid"` in second place. New runs say so in `config.legacy.rowsGrid`; a saved run without it is worked out as before.

## 27. Examples

Added in 0.7.21.0, additive. An example is data: `FDIP.registerExample({ id, apiVersion: 1, name, about, settings, look, sources })`. `settings` holds any of the settings of contract 20; the others get their start value. `look` is a list of texts, `sources` a list of `[name, web address]`. A number that belongs to somebody else's product or study must have one. `FDIP.getExamples()` lists them, `FDIP.tryExample(id)` puts one in place and runs it, or gives false while something else runs. The page keeps the person's own settings until they ask for them back or keep the example's.

`FDIP.registerExampleWindow(open)` brings the window that shows them; `open(id?)` may be asked to point at one. The last one registered is used.

Rows with other shapes (section 26) have `config.legacy.rowsMore: true` since this version: `arrange` is asked for `more`, and `tags` then ends in `"more"` when it added units beside the pattern. A saved run without it is worked out as before. `FDIP.layoutOf(record)` gives a finished run as `renderLayout` wants it.

## 28. Rows beside the formula

Added in 0.7.22.0, additive. The setting `rowsToo` (start value `false`; the main screen opens with it on) makes Fill and Fit try rows as well as the formula. It does nothing in Manual, without a container, or when the placement is rows already.

- `config.legacy.rowsToo` holds what rows need: `{ rowsWant, rowsMore?, pattern? }`. An attempt in rows says `spec.overrides.placement: "rows"`. Runs without it are what they were.
- Fill: of `n` attempts the first `ceil(n / 2)` use the formula, exactly as they would without rows. The others use rows, with the offsets of the first ones.
- Fit: rows search first, to 0.2%. The formula starts at the smallest size they reached. If it fails there it gets two more tries, 3% and 6% lower; if it fits, its own search goes on from there. These attempts have `spec.overrides.patience` and stop after so many steps in a row without a place, as Fill does.
- `attemptSpec(index, config)` is what an attempt does, `attemptConfig(config, overrides)` the settings it runs with. `runPipeline({ ran })` takes `placement` for attempts a caller stepped.
- `summarizeRun(bp)` has `equal`: how many attempts came out as good as the winner, itself included. `units.asked`, `missing` and `extra` are `null` in Fill, which asks for no number.

## 29. Looking at every attempt

Added in 0.7.23.0, additive. A run is its winner; these are for looking at the other attempts and change nothing.

- `attemptTable(bp)` lists every attempt: `{ index, status, placement, offset, scale, size, area, units, fillers, count, covered, reach, skipped, winner, whole }`. `units` are the full-size ones, counted from the steps, and `null` when the record does not hold the steps; `whole` says whether it does.
- `attemptRecord(bp, index)` rebuilds the record with that attempt in the winner's place, so everything that reads a record can show it. `ext.attemptView: { attempt, winner }` marks it: it is no result, and `verifyBlueprint` rightly refuses it. `null` when the steps are missing or do not lead to the recorded `unitsHash`.
- `FDIP.getAttempts()` is the table of the run on screen. `FDIP.showAttempt(index | null)` puts an attempt in the places `results.*`, `null` the winner; it returns `false` when it cannot. `FDIP.getShown()` is that attempt in the form of `getSessions()`, with its own `outline`. `FDIP.watchShown(fn) -> undo` tells when it changes. `FDIP.attemptLayout(index)` is what `renderLayout` wants.
- A part gets `attempt`: the index of an attempt that did not win, or `null`. A part with `whole: true` shows the whole run: it always gets the run's record and is not mounted again when another attempt is shown.
- A new run, or closing the window, goes back to the winner.

## 30. Things that are carried

Added in 0.7.24.0, additive. `core/fdip_things.js` (`PLAYCED_THINGS`, on the main screen `FDIP.things`) lets a unit, a container or a whole question go from one screen to another.

- A thing is `{ kind: "fdip.thing", schemaVersion: 1, what: "unit" | "container" | "question", name, settings }`. `settings` holds the settings of contract 20 that belong to it, and no other. Settings of plugins never travel. As a drag it is JSON of the type `application/x-playced+json`.
- `read(kernel, raw)` is the only way in. It returns checked values or `null`: one value that is not allowed, or a formula that is not plain arithmetic (contract 21), refuses the whole thing. Settings it does not know are left out.
- `pack(kernel, what, settings, name)` makes one. `into(kernel, settings, thing)` gives settings with the thing in them; `length` only ever changes to `"mm"`. `words` and `picture` say and draw it.
- `offer(element, get)` makes something draggable, `accept(element, take, files?, mark?)` lets things be dropped. `send(thing)` works without dragging: to the home screen around the page, else to a placer that is open in another window, else to a new one through `/#take=`. It answers `"home"`, `"open"` or `"new"`. `knock` and `listen` are the two ends of the middle way.
- `FDIP.takeThing(thing)` puts one in the controls and returns `false` when it cannot. A placer never starts a sweep because something arrived.

## 31. The home screen

Added in 0.7.24.0, additive. `/home` shows other faces in panes or opens them in windows. It knows them only from `faces/home.json`.

- `rooms` is a list of `{ id, name, says, path, takes? }`. `path` is a page of this server. The one with `takes: true` gets the things that are carried. Whoever adds a tool adds a face and one line here. `planned` holds names of rooms that do not exist yet; they cannot be opened.
- `things` holds the ready-made things of section 30. A size that belongs to a standard or a product has its line in SOURCES.md.
- A page inside a pane finds `parent.PLAYCED_HOME`: `place(thing)` and `keep(thing)`, for the basket. The same page works alone, without it.
- The home screen keeps no results and runs nothing. Plugins, the sandbox and the bundler stay in windows of their own: the sandbox runs code of plugins that are being tested.

Added in 0.7.29.0, additive:

- PlayCED opens at `/home`. `/home#open=placer,calculator` opens these rooms, `last` in the list brings back what was open, and `doors` shows the doors on top. A page links to another tool this way with `target="_top"`, so the same link works alone and inside a pane, where nothing is loaded anew. Unknown names are passed over.
- `workshop` in `faces/home.json` is a list of `{ id, name, says, go }`: pages of the Control Center's own servers. `go` is a path there. They now open in the same window, but still as pages of their own and never inside the home screen, for the reason above.
- `GET /api/house` of the app answers `{ app, version, base, control }`. `control` is the address of the Control Center that started it, or null.
- `GET /go/NAME` of the Control Center starts what is needed and answers with a redirect: `home`, `back` (what was open), `placer`, `calculator`, `playground` or `sandbox`. Nothing else can be started, and only by a click of the person or from a page of this computer (`Sec-Fetch-Site`). `POST /api/quit` stops everything that was started.
- `PLAYCED_HOME.open(id)` opens a room, or the doors for `"doors"`.

Changed in 0.7.31.0, decided by Zeflrur on 2026-12-26: the pages in `workshop` open in panes too. What was said above about their own windows no longer holds. In its place:

- `/go/sandbox` leads to `http://localhost:PORT/`. The app is `127.0.0.1`, so to the browser they are two sites: neither can look into the other, and on a computer each has a process of its own. The pane has the `sandbox` attribute without a right to lead the window elsewhere.
- Only the home screen of the app that is running may show the Control Center and the sandbox inside itself (`frame-ancestors`). Only `/home` may show other addresses, and only these (`HOME_RULES`).
- Messages between them: the home sends `{ playced: "ping" }` to the sandbox, which answers `"pong"`; seven seconds of silence after a first answer means that it hangs. The Control Center may send `"open"` with a `room`, `"again"` with the new address `at`, and `"stopped"`. The home listens to nothing else and checks who speaks.
- Rooms of the workshop are not remembered as "what I had open" and cannot be the opening screen.

Changed in 0.8.3.0, decided by Zeflrur on 2026-12-26 (section 42): a room may have sides, the home screen shows only the circles you choose, and the workshop is behind the "+".

## 32. What a page may do

Added in 0.7.25.0.

- Every page is sent with a Content-Security-Policy that lets it talk to its own server and to nothing else (`PAGE_RULES`). The browser enforces it. Code in the page can still open another address in the whole tab, which is visible; real isolation of plugins is Tier K4. `window.fdipBlocked` lists what was stopped, and "About" says how much that was. A part or plugin that needs an outside address does not work, on purpose.
- `data/shipped_plugins.json` holds the built-in plugins with their SHA-256 (`tools/make_repo_map.py` writes it). The host and the sandbox refuse to write another text under one of these names, with status 403. `/api/plugins` adds `shipped` and `changed`, and `FDIP.getPlugins()` passes them on. Starting a server with `FDIP_DEV=1` switches both off, for whoever works on a built-in part from the page.
- Since 0.7.31.0 the sandbox runs the code under test in `/stage`, a page for the host name `stage.localhost` only, inside a frame with `sandbox="allow-scripts"`. It has no origin, so no storage and no way to any server (`connect-src 'none'`). The page around it sends the code and gets a verdict; after 8 seconds without one it takes the frame away. This is for testing only; plugins in the app run as before.
- Windows over the page have one set of manners in the host (`WINDOWS`): Back and Esc close the top one, Tab stays inside, focus returns. A plugin that uses `openPluginModal` gets them without doing anything.

`summarizeRun(bp)` has `asked: { gap, overlap, attempts }`, what the run was asked for. `closestPair(bp)` returns `{ gap, ids }`, the two full-size units that stand closest, measured on the layout and below 0 when they overlap, or `null`.

## 33. The menu of a right-click

Added in 0.7.28.0, additive. `core/fdip_menu.js` (`PLAYCED_MENU`) shows it on every screen. `FDIP.addMenu(menu)` adds entries from a plugin and returns an undo; unloading the plugin takes them out.

- A menu is `{ id, where, items({ target, at, event }) }`. `where` is a CSS selector and `at` the element that fits it, starting from the one that was clicked. `items` returns a list of `{ label, run, note?, keys?, off?, on? }`, `{ title }` for a line of text, `"-"` for a division, and anything empty, which is left out. It is asked anew each time.
- The spot nearest to the click speaks first. What lies around it follows below a line. An error in one menu leaves the others.
- An entry is a short way to something that also has a button or a key on the screen. Nothing is only in a menu (Tier F, rule 5).
- The browser's own menu stays in text boxes, on links and on marked text, and wherever nobody has an entry. Shift + right-click always brings it.

## 34. The look of the screens

Added in 0.7.30.0, additive. `faces/face.css` holds the colors of every screen as names in its `:root` block, and the common look of the small screens below it.

- Names: `--bg`, `--card`, `--deep` for grounds; `--ink`, `--soft` for text; `--line`, `--edge`, `--edge-soft` for lines; `--sky` for what can be pressed or is chosen; `--leaf`, `--good` for good; `--warn` for a warning; `--wrong` for bad; `--button`. A name keeps its meaning. A theme is another list of the same names (U.8).
- The main screen takes the names only, because it has rules of its own for its narrow sidebar. Its older names (`--panel`, `--border`, `--text`, `--muted`, `--accent`, `--green`) still work and point to the shared ones.
- Drawings on a canvas carry their colors as numbers, because a canvas cannot read names.

Added in 0.7.34.0, additive:

- A look is a list of the same names: `[data-look="light"]`, `[data-look="contrast"]`, and `[data-safe]` on top for colors that stay apart for every eye. More names: `--pale`, `--paper` for the ground of pictures, `--chosen`, `--info`, `--veil`; `-ground`, `-edge` and `-ink` for good, wrong, warn and info; `--on-sky`, `--on-leaf`, `--on-warn`, `--on-wrong` for text on that color; `--unit`, `--unit-edge`, `--filler`, `--filler-edge`, `--best`, `--keep`, `--mark`, `--grid`, `--formula`, `--rows` for what is drawn. A name keeps its meaning.
- `core/fdip_look.js` (`PLAYCED_LOOK`) puts the choice on the page before anything is drawn and keeps it in `playced_look_v1`: `{ look: "dark" | "light" | "contrast" | "auto", safe, text }`. Other pages of the same address follow at once. The sandbox and the Control Center have another address; the home screen sends them `{ playced: "look", choice }` when they ask with `{ playced: "look?" }` and when it changes.
- `FDIP.color(name, fade?)` gives the number of a name for a canvas, `fade` from 0 to 1. Ask when you draw and do not keep it. A canvas that was given to `watchCanvas` is drawn again when the look changes. This replaces the line above about numbers.
- `FDIP.openLook()` opens the choice.

## 35. Parts of the mini studio

Added in 0.7.33.0, additive. The drawing window is a shell, `plugins/drawing_board.js`. It keeps the drawing, undo, drafts, "Use", "Close" and "Arrange". Everything else is a part. `plugins/studio_tools.js` brings the built-in ones through the same function that is open to every plugin.

- `FDIP.registerStudioPart({ id, apiVersion: 1, name, place, make(s), order?, kinds?, of?, replaces?, icon?, title?, letter?, open? })`. `place` is `tools`, `options` (a setting of the tools in `of`), `side` or `top`. `kinds` lists where it is of use: `border`, `zones`, `unit`. `replaces` names a part it stands in for while it is on. `icon` is the `d` of an SVG path in a box of 24 by 24, `letter` a key that chooses the tool, and `open` unfolds a panel at first.
- `FDIP.getStudioParts()` lists `{ part, shown, stoodInBy }` in order. `FDIP.arrangeStudio({ id, shown })`, `({ id, by: -1 | 1 })` and `("usual")` change that; the choice stays in the browser (`playced_studio_v1`).
- `make(s)` runs once each time the window opens and returns what the part does. All of it is optional.
  - Every part: `mount(box)`, `look(quick)` after each change, `shown()`, `menu(spot)` for the right-click with `menuOrder`, `under(ctx, pen)` for what lies under the drawing, `extent()` for places that "Show all" has to include. A panel: `says()`.
  - A tool: `enter()`, `leave()`, `hint()`, `click(p, reach)`, `cursor(p, reach)`, `key(key, move)`, which returns `true` when it used the key, and `paint(ctx, pen)`. `down(p, event, reach)` may return `{ drag(p, event), drop(p, event), cancel?(), at_once? }` and then holds the pointer; otherwise a drag moves the view. `begins` lists what it is taken for at first: `border`, `zones`, `unit` or `shape` when something is drawn. `dots` and `lengths` show corners and sizes. `stays` keeps it when the kind changes.
- `s` has:
  - to read: `now` (`{ points, closed, fixed, zones }`, never to be changed), `kind`, `layer` (the chosen area or -1), `picked` (the chosen corner or -1), `points()`, `done()`, `shape()`, `zone()`, `round()`, `whole()`, `settings`, `prefs`, `at`, `scale`, `unit`, `per`;
  - to change, each one step back: `set(corners, closed, pick?)`, `change({ points, closed, fixed, zones })`, `setZones(list, at?)`, `changeZone(z)`, `removeArea()`, `moveTo(i, p)`, `removeCorner()`, `act(f)`, `turn(degrees)`, `mirror(k)`, `copy()`, `paste()`. While something is dragged: `preview(drawing)`, then `commit()` or `cancel()`;
  - for the window: `tell(text)`, `look()`, `paint()`, `choose(tool)`, `goTo(kind)`, `pick(i)`, `pickLayer(i)`, `newArea()`, `fit()`, `zoom(f)`, `snap(p, from?)`, `snapStep()`, `say(length)`, `typed(length)`, `X(x)`, `Y(y)`, `board` (contract 24), `kernel`, and `ui` with `button`, `number`, `tick`, `line`, `fill`, `show`, `make`, `titled`.
- `pen` has `path(places, close)`, `text`, `measure(a, b, color)`, `dot(p, size, color)` and `drawZone(area)`, all in the numbers of the drawing.
- A part knows no other part. One that throws is left out until the window opens again; the drawing goes back to its last step and nothing is lost.
- `PLAYCED_BOARD` has the geometry of the brush: `sweep(line, width, tip)`, `combine(sets, rule)`, `withoutHoles(pieces)`, `paintZones(zones, pieces, off)`, `paintShape(corners, pieces, off)` and `reverseZones(zones, lo, hi)`. Corners that a stroke does not touch stay exactly as they were. `combine` throws `JOIN` when it cannot join the lines.

## 36. What is new

Added in 0.7.35.0, additive.

- `data/news.json` holds what a person would notice in a version: `{ version, date, title, text[], picture, more }`, newest first. `picture` is a file in `docs/images` without `.webp`, served at `/news/NAME.webp` and at no other name. `more` is a section of FEATURES.md. One to three short texts.
- A plugin says its own with `meta.news: { text, help?, picture? }`: up to 600 characters, an `https` address, and a picture inside the text as `data:image/png;base64,...` (or webp, jpeg) of less than 400,000 characters. Anything else is left out. It belongs to `meta.version` and is shown once for each version.
- Both are shown with `textContent`. On a main screen that stands alone, the window opens by itself once after an update, never on a first visit and never while a sweep runs. `FDIP.openNews()` opens it again. What was shown is kept in `playced_news_v1`.
- **On the home screen (0.7.37.0)** no window opens. The newest entry lies open beside the doors, also on a first visit, until the person presses "Make it small", reads all, or goes on to a tool. Then `playced_news_v1.seen` holds its version, and the small circle between two doors is the way to it. Where there is no room for the card, only the circle shows.

## 37. Whose work it is

Added in 0.7.37.0, additive.

- `data/citations.json` is the citation page (`/citations`): `version`, `released`, `releases` (how many the changelog has), `by` (who worked on the last one), `doi` once there is one, `helpers` and `works`. A reference is text with two signs: `*slanted*` and `[words](https address)`.
- `helpers[].worked[]` is `{ model, from, to, releases }`: which model worked on which releases. `tools/bump_version.py --by WHO` writes it. WHO is a model of a helper that is listed (`name`, or one of `called`), or "Zeflrur" for work done by hand.
- `works[].list` and `SOURCES.md` name the same works, also when a method was only studied. `check_citations` in `tools/check_docs.py` compares them, and `tools/make_release.py` makes nothing while they differ.
- **Since 0.8.1.0:** `record` is `{ complete, confirmed, missing: [text] }`, and `outside` lists models that helped elsewhere: `{ model, maker, from, to, chats, did, how }`, where `how` is "read from a chat export" or "said by Zeflrur". `tools/find_models.py` writes both. `check_record` keeps `tools/make_release.py` from making anything until `complete` is true and `missing` is empty.
- **The way back.** The Control Center tells a build that is not the current one its own file name (`FDIP_OTHER_BUILD`), and its home screen shows a strip with a link to `/go/current`. So does safe mode. A build that does not know this name gets the page `/older` of the Control Center instead, and a window of its own.

## 38. A report of a problem

Added in 0.7.38.0, additive. `PLAYCED_REPORT` (`core/fdip_report.js`) is on every page.

- `fdipReport()` opens the window. What is written stays while the window is closed, until "Start again" or a new page.
- A step is `{ text, id, changed, wrong, note }`: what was done, the nearest `id` in the page, the settings that changed (`FDIP.getSettings()` before and after), the mistakes that followed, and what the person says. Passwords and chosen files are never noted.
- "Save as one file" writes `{ kind: "fdip.report", schemaVersion: 1, app, version, happened, expected, steps, parts, settings, mistakes, details, pictures }`. `parts` is `{ id, used, leads }` as below, `pictures` are `data:image/png` with their marks.
- **`PLAYCED_REPORT.paths(id)`** returns `{ used, leads }`, lists of `{ name, file }`: the functions whose code names this `id`, or a table at the top of the file that does, and what those call through the name of another file (`PLAYCED_BOARD.x`, `K.x`, `FDIP.x`, `api.x`). An empty name is code that runs when the page starts. It reads the scripts of the page and `loadedPlugins`; `// file: NAME`, which the server writes before each shared file, says where a piece comes from.
- It is a hint of what may be involved. It finds names, not causes.

## 39. A look of your own

Added in 0.7.39.0, additive to section 34.

- A look is `{ kind: "playced.look", schemaVersion: 1, name, from: "dark" | "light" | "contrast", colors: { name: "#rrggbb" or "#rrggbbaa" } }`. The names are those of `faces/face.css`; one that is left out stays as in `from`. Everything else in such a file is dropped when it is read, so a look can change colors and nothing more.
- The choice in `playced_look_v1` becomes `{ look: "own", mine: LOOK, safe, text }`. It travels to the sandbox and the Control Center in the same message as before. `PLAYCED_LOOK.look` still gives `dark`, `light` or `contrast`: the look it came from. Saved looks are a list in `playced_own_looks_v1` (`PLAYCED_LOOK.own`: `list`, `read`, `save`, `drop`).
- `PLAYCED_PALETTE` (`core/fdip_palette.js`): `LAYERS` says what each color is and touches; whoever adds a name to `face.css` adds it there, and a test compares the two. `hardToRead(colors)`, `hardToTell(colors)` and `mend(colors, name)` do the sums of `tests/test_look.py` in the page.

## 40. Balls in three dimensions

Added in 0.8.0.0, additive. `PLAYCED_SPACE(K)` (`core/fdip_space.js`) has no screen; `faces/space.html` (`/space`) is one. No engine code changed.

- **The question** is plain data, described by `SETTINGS` like section 20: `goal` (`manual`, `fill`, `fit`), `targetN`, `r0`, `gap`, `shape` (`box`, `tube`, `ball`), `width`, `depth`, `height`, `R`, `grow` (`height` or `all`, for `fit`), `way`, `attempts`, `seed`, `turn`, `rise`, `length`. `clean(raw)` makes it usable, `lacking(raw)` says what is missing.
- **The container** is one of the engine's own: `hyperbox`, `prism` with axis 2, or `hyperball`. Its middle is at 0, heights are shown from its floor. `size` scales it; for a box or tube that only grows upward it is the height.
- **A way** is `{ id, label, says, chance, places }`. `*places(job)` yields `{ done, balls }` now and then and returns `{ places: [[x, y, z]], words }`, or `{ count }` when `job.quick`. `job` is `{ q, o, d, want, attempt, open?, quick? }`: `o` is where middles may be, `d` the least distance of two. `addWay` adds one. A way only names places: the stage `space_places` hands them to the engine one by one, and what overlaps or sticks out is refused.
- **`prepare(question)`** is a generator, so a page stays awake: it returns `{ q, size, request, words }`, and `request` goes to `runPipeline`. The Blueprint keeps the question in `config.legacy.space` as `{ question, size }`. `fits(blueprint)` gives the `summary` of a run from a file, or `null` when its question, container and balls do not belong together.
- **Looking inside:** `slice(units, container, z)` returns `{ circles, share }`; the circles are primitives of section 4.2 (`{ kind: "circle", at, r, role: "unit", unitId }`). `profile(units, container, steps)` cuts the container into flat layers and gives the exact share of each.
- **Limits that are shown** (`never`): copies of a box fill space, so no box is fuller than the densest packing, π/√18. Tubes side by side fill π/√12 of space at best, so no tube is fuller than their quotient, 81.65%. Both count half the gap around each ball and each wall. A ball has no such simple limit.
- The same question gives the same layout. Chance comes from `makeRng(seed, attempt, 0, "poured")`.

## 41. Different things in one box

Added in 0.8.2.0, additive. `PLAYCED_BOX(K, H)` (`core/fdip_box.js`; `H` is `PLAYCED_SHAPES(K)`) has no screen; `faces/box.html` (`/box`) is one.

- **The question** is plain data, described by two tables like section 20. `SETTINGS`: `goal` (`fit`, `smallest`), `grow` (`both`, `depth`), `width`, `depth`, `around` (`none`, `squares`, `cut`), `square`, `gap`, `edge`, `share` (`even`, `whole`), `under`, `attempts`, `seed`. `ITEM`, one for each kind of thing in `items`: `name`, `shape` (`box`, `circle`, `many`, `drawn`), `w`, `d`, `sides`, `round`, `corners`, `amount` or `fill`, `room`, `turn` (`quarter`, `any`, `no`), `high`. `clean(raw)` makes it usable, `lacking(raw)` says what is missing.
- **What the engine sees:** each thing with its `room` added all around, as a unit of `flat_shapes`; `gap` is the tolerance and `edge` the container's `inset`. So two things lie at least `room + gap + room` apart. For that, `ngon` and `drawn` of section 26 take a `round` of 0 or more, added all around; without it they are what they were.
- **`prepare(question)`** is a generator like in section 40 and returns `{ q, size, request, missing }`. The search only names places; the stage `box_places` hands them over and the engine refuses what overlaps. The Blueprint keeps `{ question, size, places: [{ k, a, x, y }] }` in `config.legacy.box`: `k` is the thing, `a` degrees, `x` and `y` count from the lower left corner. `fits(blueprint)` gives the `summary`, or `null` when question, box and units do not belong together.
- **Squares:** `squares(q, size, units)` finds them again from where the things lie: `{ nx, ny, ox, oy, s, holes: [[[i, j]]], out, all, ok }`. `ok` says that no square serves two things, that at least `gap` of whole squares stays between two holes, and `edge` along the walls.
- **`never(q)`** is a proof, not a guess: each thing with half the gap around it is a piece of its own, and all of them lie in the box less its edge. More area than that cannot fit.
- The same question gives the same layout. Chance comes from `makeRng(seed, 1, 0, "box")`.
- The home flower takes more than six doors since this release: the ring gets wider and the doors a little smaller.

## 42. Playcer, the "+", and pages of your own

Added in 0.8.3.0. It changes how section 31 is used; `#open=NAME`, `/go/NAME` and `PLAYCED_HOME` stay.

- **Sides.** A room in `faces/home.json` may have `modes: [{ id, name, says, path }]` in place of `path`. The room `placer` (Playcer) has `flat`, `box` and `space`. `#open=box` opens the room on that side; `#open=placer` opens it as it was left. Each side is a frame of its own, made when it is first shown. A side out of sight is hidden, not closed, so a sweep goes on.
- **Taking and giving.** A page that is a side of the room with `takes` has, on `window.FDIP`: `takes(thing)`, true when it can use it, without changing anything; `takeThings([thing])`, true when at least one is in place, with one step back for all; `giveThings()`, the unit and the container in hand. Things are those of section 30, and each page checks them again. A question goes to the first side, and so does what the side in sight cannot use.
- **Circles.** `doors` in `faces/home.json` says which rooms have a circle at the start. After that the browser of each person decides, up to eight (`doors` in `playced_home_v1`, `modes` for the side that was open last). Two small circles lie in the gaps: the news and the "+".
- **"+"** lists `adds`, `rooms`, `planned`, `workshop` and pages of your own. An entry of `adds` is `{ id, name, says, do }`, where `do` is `file`, `page` or `report`, or `{ id, name, says, in, press }`: it opens the side `in` and presses the button `press`, a CSS selector. `planned` holds `{ id, name, says }`; it can have a circle and cannot be opened. When it is built it becomes a room with the same `id`. A new tool is one line in this file. `short` is what stands in its circle when `says` is too long for one.
- **Bringing a file.** The home screen looks at the `kind` of a JSON file, or at `config.legacy` of a run, opens the tool that reads it and calls `FDIP.openFile(file)` there. The tool checks the file as if it had been opened in it. For a `.js` file the plugin window opens with the code laid out; nothing is installed.
- **Pages of your own.** `faces/own/NAME.html` is served at `/own/NAME` and has the id `own-NAME`; `NAME` is `[a-z0-9-]`, at most 40 signs. `<title>` and `<meta name="description">` are its name and what it is for. `/*__FDIP_PART__*/` is replaced as in the pages of PlayCED; the parts are `PAGE_PARTS` in `fdip_host.py`. Such a page has the rights of a plugin and the rules of section 32. Safe mode neither lists nor serves it.

## 43. The bar

Added in 0.8.3.0. `PLAYCED_BAR` (`core/fdip_bar.js`) stands at the bottom of the home screen.

- **A part** is `{ id, name, says, make(box) }`. `make` fills its box once and may return a function that is called when the part goes. `PLAYCED_BAR.add(part)` puts it at the end and returns a function that takes it out. A part that throws says so in its place, and the others go on. Its own are `PLAYCED_BAR.parts`: `look`, `text`, `screen`, `clock`, `help`; the home screen adds `opens`.
- Give everything in a part an `id` (`PLAYCED_BAR.button(box, id, text, label, act)` does), so that section 38 can say which code works there. A test holds this for the clock and for a part from `faces/own`.
- `faces/own/NAME.js` runs in the home screen, as text of the page under the name `faces/own/NAME.js`. Safe mode leaves it out.
- **Shown** when the pointer is within 40 pixels of the bottom for a moment, by a press on the line, or by the keyboard; Esc goes back one step. Above a tool only the line itself counts, because the page around it hears nothing from there. Kept open, it takes room (`--low`) and covers nothing.
- What was chosen is `bar: { off: [id], open }` in `playced_home_v1`.

## 44. Formulas as blocks

Added in 0.8.4.0. `PLAYCED_BLOCKS(K)` (`core/fdip_blocks.js`) has no screen; `faces/studio.html` (`/studio`) is one. (Since 0.8.8.0 it is `faces/blocks.html` at `/blocks`.) It is a view of `fdip-expr@1` (section 21), not yet of `fdip.blocks` (section 14), which describes whole rules and stays as it is.

- **The tree** is the engine's: `{ op, args, name?, value? }` without places in a text, and with holes `{ op: "hole", type: "num" | "bool", args: [] }`. `read(text, type)` makes one, `text(tree)` writes it with no more brackets than needed. The engine and JavaScript read that text as the same tree and get the same number, bit for bit; a test holds this on thousands of random trees. `check(tree, type)` cleans one that comes from outside, or gives `null`.
- **`TABLE`** drives the shelf, the kinds, the text and the words: `{ id, group, op, name?, takes, gives, show, say, says }`, or `{ id, group, gives, label, text, says }` for a ready-made one. Only names and functions of `FORMULA_PARAMS` have a block, so what is built always runs in Playcer without being run as code.
- **Changing** never alters a tree in place. A place is a list of argument numbers. `put(tree, path, block)` gives `{ tree, path }`, with what was there in the first empty hole of its kind and `path` at the next hole, or `{ error }`; `take` leaves a hole, `unwrap` keeps what is inside, `move(tree, from, to)` lets two blocks change places. At most 60 deep and 400 blocks.
- **`work(tree, values)`** gives the number of any block, `why` the reason when there is none, `words` a sentence for people and screen readers. `places(r, t, many, values)` says where units stand by two formulas alone.
- What goes to Playcer is a question (section 30) that holds only `mode`, `rExpr` and `tExpr`, so everything else there stays.

## 45. Projects

Added in 0.8.5.0. A project is a question with a name and the tool that answers it. It holds no results: the tool works them out again and checks them.

- **What is given** is `data/projects.json`: `new` for the cards at the top, `examples: [{ id, side, icon, tag, name, says, question }]`. `side` is an id the home screen knows (section 42). An example of the main screen has `example`, its id in `plugins/examples.js`, in place of `question`. `planned: true` marks one that waits for the roadmap. A test opens every example and waits for a checked answer. Whoever builds a new tool adds its examples here.
- **Your own** are `{ kind: "playced.project", schemaVersion: 1, id, name, side, at, question }`, in this browser (`PLAYCED_PROJECTS.save`, `list`, `drop`, `get`) or as a file. `read` lets only these fields through, at most 400,000 signs; the question is checked by the tool.
- **A tool** offers `FDIP.getProject()`, its whole question as plain data, and `FDIP.openProject({ question, example, name, unit, fresh })`, which puts one in place and gives `false` when it cannot. Without a question it starts empty.
- **`PLAYCED_HOME.project(p)`** opens one from any page, `another(things)` goes on in the packing box, and `sides()` says which sides were used. What was open before can be brought back with one press.
- A side with `start: true` in `faces/home.json` is the beginning of its room. Such a room shows the way there in place of tabs. It holds no work, so its page is not kept.
- A room can have more names, `also: [id]`. A project uses `sheet` and `fits`, so the tools behind them can move.
- `LENGTH_UNITS` has `m`. Lengths inside stay in millimetres.

## 46. The calculator

Added in 0.8.6.0. `PLAYCED_CALC(K, B)` (`core/fdip_calc.js`) has no screen; `faces/calculator.html` (`/calculator`) is one. It uses the engine's formulas (`fdip-expr@1`, section 21) and the blocks (section 44), so a line can never run as code.

- **`read(line, { known, degrees })`** gives `{ ok, name, tree, type, names, asks, notes, text }`, or `{ ok: false, at, message }`. It takes `√`, `²`, `³`, `×`, `÷`, `°`, `ln` and products without a sign. `50%` is 50 / 100; after `+` or `-` it is a share of what stands before. `name = ...` gives the line a name. `asks` lists names without a number.
- **`steps(tree, known)`** is `[{ text, value, why, name? }]` in the order of working, and its last value is `value(tree, known)`. A test holds every step against the whole.
- **`numbers(tree)`** and **`withNumber(tree, path, v)`** find and change a number. **`room(tree, path, known)`** says from where to where there is an answer, `{ from, to, fromHolds, toHolds, low, high }`, with `null` for "as far as was tried". It is found by trying 2,000 places each way and halving, so it is a finding and not a proof.
- **`looksLike(v)`** names a fraction, a part of pi or a root only when it agrees in 12 digits and the numbers in it are small. A test holds 4,000 chance numbers against it.
- **`toSheet(lines, known)`** makes a sheet (`core/fdip_sheet.js`) of the tape, every line a step.
- What is kept is `playced_calc_v1`: `{ tape: [{ line, degrees }], line, names, degrees }`. Answers are worked out again.
- The room `calculator` has the sides `calculate`, `sheet` and `fits` in `faces/home.json`.

## 47. Games

Added in 0.8.6.0. `data/games.json` lists the games of the Playground: `{ id, name, says, coins }`, or `{ id, name, says, planned: true, needs }`, where `needs` is found in ROADMAP.md.

- **`PLAYCED_COINS`** (`core/fdip_coins.js`) is the first game without a screen. A coin has the radius 1. `around(points)` is the smallest circle around points, `apart(points, rounds, wall, held)` pushes coins off each other, `presser(points)` gives a function that presses a little with each call, `thrown(n, seed)` lays out a start that is the same for the same number.
- **`worth(points)`** is the score: how many times as wide as a coin the ring is. Coins that overlap count as that much smaller, so an overlap gains nothing. A test holds hundreds of layouts against the best known.
- `stars(ratio, best)`: within 0.1, 2 and 6 percent of the best known in `data/circles_in_circle.json`. The page says "Proven" only where `leastCircle` (section 23) reaches the same size.
- The engine plays by the same rules as everyone: `runPipeline` with the goal "fit", by formula or in rows.
- What is kept is `playced_games_v1`: `{ now, room: { [coins]: { ratio, strokes } } }`. A score below the best known is not read back.

## 48. The Textbook and its figures

Added in 0.8.7.0. `data/textbook.json` holds the chapters, `faces/textbook.html` (`/textbook`, `#chapter=ID`) shows them.

- **A chapter** is `{ id, part, name, says, body, sources }`. A body is a list of: a text, in which `**bold**` and `*slanted*` are the only marks; `{ figure, start }`; `{ steps: [{ do, show }] }`; `{ open, label }`, a project (section 45) or only a side; `{ ask, answer, within, unit, how, why }`; `{ next: [id] }`. Text stays text, so a chapter cannot bring code.
- **`words`** is `[{ word, says, see }]` from A to Z, where `see` is a chapter.
- **Held by tests:** `how` is a formula that gives `answer`, every link and source exists, and every `show` is found and in sight when the walk is done in order. Whoever renames a control changes the walk with it.
- **A figure** (`PLAYCED_FIGURES`, `core/fdip_figures.js`) is `{ id, name, inputs, work(v), says(v, r), draw(p, v, r) }`. `work` gives plain numbers, which a test holds against the engine. `mount(box, id, { color, onChange, scale }, start)` puts one into any page, also into a page of your own (`/*__FDIP_FIGURES__*/`).
- **`PLAYCED_HOME.point({ side, at }, stay)`** opens a tool beside the one that asks and puts a frame around the control `at`, a selector. It gives a sentence when the place is not in sight. `stay` is the id of the tool that keeps its place; `project({ ..., stay })` and `open(id, stay)` know it too. `side: "home"` means the home screen itself.
- **Circles that are new:** the home screen keeps `knew`, the circles it had when you last changed something. One that is not in it is added once.
- What is kept is `playced_textbook_v1`: `{ read: { [chapter]: true }, now }`.

## 49. The Studio and its sides

Added in 0.8.8.0.

- **A room with `branches: true`** in `faces/home.json` opens into circles when its circle is pressed. Its first side is the point in the middle; its other sides, and every entry of `planned` with `in: ROOM`, stand around it. "All tools" and Esc lead back. From an address or a menu the room opens at once.
- An entry of `adds` can have `opens: SIDE`.
- **`PLAYCED_BENCH(own, gone)`** (`core/fdip_bench.js`) keeps the parts of the drawing window and their order for the main screen and for `/shapes`: `register`, `list`, `arrange`. Contract 35 stays as it is.
- **`faces/shapes.html`** stands in for the main screen: it runs the plugins that call `registerStudioPart` or `registerBorderMaker` and gives them `registerBorderMaker`, `registerStudioPart`, `getStudioParts`, `arrangeStudio`, `openPluginModal`, `closePluginModal`, `watchCanvas`, `fitCanvas`, `unitPath`, `getSettings`, `setSettings`, `addMenu`, `color`, `board`, `limits` and `kernel`. A plugin that needs more is left out there, and the page says so. Safe mode has no drawing tools, as on the main screen. A single-file build has no folder for plugins, so there the page carries the two built-in ones.
- **`PLAYCED_BOARD.outlineBy(f, across, most)`** makes an outline from a distance for every direction, `OUTLINES` are the ready-made ones, and `asContainer(points, zones, kept)` turns a border with its areas into settings.
- **`FDIP.addItem(item)`** of the packing box takes one thing with all it can say (`shape`, `corners`, `high`, `amount`, `fill`, `name`). `PLAYCED_HOME.give(side, item)` opens the side and hands it over.
- What is kept: `playced_shapes_v1` holds what waits below, `playced_blocks_v1` the formula of the block page, `playced_studio_v1` only the arrangement.

## 50. Bodies in three dimensions

Added in 0.8.9.0. `PLAYCED_SOLID` (`core/fdip_solid.js`) has no screen and no engine in it; `faces/bodies.html` (`/bodies`) is one. No engine code changed.

- **A body** is `{ kind: "playced.body", schemaVersion: 1, name, parts, wall, open }`, lengths in millimetres, z up, the floor at 0. **A part** is `{ kind, name, op: "add" | "cut" | "only", color, at, turn, melt, many, how: "round" | "row", step }` and the sizes of its kind. `KINDS`: `box`, `cylinder`, `ball`, `ring`, `ramp`, `drawn` and `turned`, the last two with `corners`. `at` is its middle, `turn` degrees around x, then y, then z. At most 60 parts and 400 with their copies. `clean(raw, sound?)` is the only way in; it gives a checked body or `null`.
- **`build(body)`** gives `{ box, f, room, who, empty }`. `f(x, y, z)` is below 0 inside, and **never larger than the true distance to the surface**, however the parts were joined, cut or melted. So a ball whose middle is at least its radius deep lies inside for certain. Whoever adds a kind of part keeps that promise; a test holds it on hundreds of chance bodies. `room` is what is hollow in it, or the body itself when it has no walls.
- **`*surface(body, cells)`** gives `{ points, normals, who, faces, h }`: faces of four corners, closed all around, each knowing its part. `facts` measures them (`volume`, `area`, `center`, `pieces`, `hollows`, `lean`), `footprint` is the outline from above that holds all of it, `stl` a file.
- **`*fill(room, box, { r, gap, many, tries })`** names places for balls. `register(K)` adds the geometry `balls_in_body`, which has one more kind of container, `body` with `params: { body }`. `request(body, ask, places)` goes to `runPipeline`; the engine takes the places one by one and refuses what does not fit. The Blueprint keeps the body in its container and `{ r, gap, many }` in `config.legacy.body`.
- A page of your own gets it with `/*__FDIP_SOLID__*/`, and the others below with `WHEEL`, `AIR`, `SCENE` and `STAGE`.

## 51. Wheels of cylinders

Added in 0.8.9.0. `PLAYCED_WHEEL` (`core/fdip_wheel.js`) works through any cards, not only those of Bodies. It is the small sister of K8.1, inside one browser.

- **A card** is `{ id, name, needs: [id], maybe?: [id], degrees: [...], reads(input), *run(job) }`. `reads` returns the part of the question it depends on, as plain data. `job` is `{ input, degree }` and the results it needs under their ids. `run` yields how much it did since the last time, counted in steps and never in seconds, and returns a result.
- `needs` can also be a function of the input, for cards that a person wires up (since 0.8.11.0). `among` then lists every id it can give, so that `chains` keeps them together.
- **What fires:** a card has a key made of what it reads, its degree and the keys of what it needs. While the key stays the same the result is kept and the card does not fire. `needs` it waits for; `maybe` only when that card is on.
- **`wheel(cards)`:** `ask(input, { cylinders, order, stroke, cards: { [id]: { on, degree, seat } } })`, then `fire()` until it gives `null`. One firing is at least `stroke` steps of one card. A cylinder with nothing to do is passed over. A card that throws fails alone, and whoever needs it says so.
- **The promise:** order, stroke, number of cylinders and wheels, and the speed of the computer change nothing in a result. So a card uses no clock and no chance without a seed. A degree is chosen by a person and written down; nothing lowers it by itself (principle 3 of the pure representation).
- **`engine({ cards, code, onChange })`** spreads the cards over wheels: `chains(cards)` keeps together what needs each other. `how` adds `wheels`, `drive: "side" | "series"`, `counter` and `pace`. With `code`, the text of a worker that ends with `PLAYCED_WHEEL.listen(cards)`, each wheel has a thread; without one it turns in the page in short pieces. `counter` runs every card once more in the opposite order, and `state().check` says whether every `print` agrees.
- `record()` is `{ kind: "playced.engine", schemaVersion: 1, cylinders, order, stroke, wheels, drive, helpers, cards: [{ id, state, degree, ops, print, used }] }`, the last of each since 0.8.11.0. Prints compare results within one version of one browser.
- `PATTERNS` are the ready-made orders, `readOrder("1-3-4-2", 4)` reads one, `by(n, rule)` sorts cylinders by a number.

## 52. The layers of a scene

Added in 0.8.9.0. `PLAYCED_SCENE.CARDS` (`core/fdip_scene.js`): `form`, `facts`, `scenery`, `wind`, `lines`, `falling`, `balls`. The question is `START`: the body, `wind: { speed, to, ground }`, `falling: { speed, bounce, seed }`, `scenery: { kind, feel, seed }`, `balls: { r, gap, many }`, speeds in metres per second.

- **`PLAYCED_AIR`** (`core/fdip_air.js`). `*flow(f, box, cells, floor, exact?, by?)` works out ideal air for the wind along x and along y; `reader(flow, degrees)` mixes the two for any direction, so turning the wind costs nothing. `press` is 1 where the air is stopped and below 0 where it runs past. `*streaks` follows it, `*falling` lets things fall through it.
- **Act cards:** `ACTS.wind` and `ACTS.falling` say the rule, where it is right, what is not in it, and the case it is held against. The page shows them with the fixed label *Analysis model, not engineering certification*. The tests hold the air against the known answer for a ball.
- `notes({ body, facts, state, size, degree })` are the hints nobody asked for: `{ id, text, fix? }`.

## 53. Drawing in three dimensions

Added in 0.8.9.0. `PLAYCED_STAGE.on(canvas)` (`core/fdip_stage.js`) gives `draw(items, view, options)`. Items are `{ faces }`, `{ balls }` or `{ lines }` as plain lists of numbers. It uses the graphics chip (WebGL 2), or draws plainly on a canvas where there is none; `?plain` in the address of Bodies asks for that. `view(cam, w, h)` has `put(place)` and `ray(x, y)`, so a press on the picture finds a place in the room.

## 54. The page Bodies

Added in 0.8.9.0. `/bodies` has `getProject`, `openProject`, `openFile`, `takes`, `takeThings` and `addItem({ corners, high, name })` as in sections 42, 45 and 49, and `FDIP.body` with the modules above. What is kept: `playced_bodies_v1`, checked when it is read. A side in `faces/home.json` with `keeps: true` has "Keep" at its top, which makes a project of it.

## 55. At hand

Added in 0.8.10.0. `PLAYCED_HANDY` (`core/fdip_handy.js`) is the part of the basket that belongs to what is open.

- **A note** is `{ id, text, side, project: { id, name }, at }`, kept in `playced_notes_v1`, at most 300 of 20,000 signs. `read` lets only these fields through. Text is shown as text. `fits(note, open)` says whether it belongs to `{ side, project }`: by the id of the project, so a project keeps its notes under a new name.
- **`PLAYCED_HOME.note({ side, text })`** is for every tool in a pane: it adds the project that is open there. Alone in a window a page uses `PLAYCED_HANDY.save`.
- `panel(host)` makes the elements; `host` says what is open and how to go somewhere. Plugins you added are those that `/api/plugins` does not call `shipped`.

## 56. Hardware lanes

Added in 0.8.11.0. **The rule: hardware decides how fast something is done and never quietly what comes out.** It is the same rule as for a scheduler (K8.1), and it keeps principle 3 of the pure representation: a degree is never picked from machine speed.

- **A card says what can help it:** `lanes`, some of `cores`, `native` and `chip`, and `works: { [name]: *piece(plain, lanes, note) }`. In `run` it calls `yield* job.ask(name, list)` and gets the results in order, whoever did them. A piece yields the same steps everywhere, so `ops` agree too. `note(lane, why?)` records that a lane was used, or why it was not; `used` in the report has it.
- **How it is asked:** `cards: { [id]: { lanes: { cores, native, chip } } }`. Without it `USUAL` holds: helpers and machine code on, the graphics chip off. Only `chip` is part of the key of a card, because only it changes bits. Switching the others makes nothing fire.
- **Helpers:** `helpers` in `how` is the number of threads that do pieces for all wheels, at most 16; `W.helpers(cores)` is the usual number. `crew(ports)` is the end in the wheel, `helper(cards)` the other. Each piece goes over a `MessagePort` between the two, not through the page. A piece that fails, or a helper that dies, costs only time: the wheel does it all itself. What nobody waits for any more is dropped.
- **`away`** is one more state. When `run` yields a promise, the card is away and its cylinder goes on with other cards. A promise may only bring something that does not depend on when it comes.
- **Machine code** has to give the same bits as the plain way, which stays the reference. `PLAYCED_LANES.solve` (`core/fdip_lanes.js`) is `PLAYCED_AIR.solve` on the vector unit. It is built in the page from the formulas in the same file (section 60), so nothing in the source is unreadable. For that the plain way rounds each step to 32 bits and keeps four sums side by side.
- **The graphics chip** (WebGPU) only proposes. `solved(air, q, lanes, note)` takes its answer as the place to begin, and the processor goes on until `tol` holds. `solve` counts along how far off it is, and after a very wrong start that count is wrong too. So since 0.8.11.1 it is worked out afresh from the answer itself, and when it does not hold, all is done again without the chip. No chip, a chip that is lost, or an answer that is no number leads to the processor. A stand-in that only pretends to be a chip is not used, except with `chip: "soft"`, which the tests use.
- **The check:** the counter wheel runs with `PLAIN`, without any lane. A card that used the chip gives `near(a, b)`, how far two results are apart, and `allow`, how far they may be. `state().check` is then `{ same, odd, near: [{ id, off, allow }], follow }`; `follow` are cards that differ only because they need such a one.
- `look()` says what this computer has. Nothing of it leaves the page, and it is no part of a Blueprint or a record.

## 57. Cards of your own

Added in 0.8.11.0. `PLAYCED_SUMS` (`core/fdip_sums.js`) has 16 places for cards, `own1` to `own16`, on any wheel.

- **A card** is `{ name, rule, from, to, take }`, all text. `take` is `sum`, `mean`, `least`, `most`, `count` or `once`. `rule` is a formula of section 21 with `k`, `n` (how many numbers there are) and the names of the cards above it; `from` and `to` may use those names too. So there are no circles.
- **`read(K, cards)`** gives for each `{ tree, ask }`, or `{ lack: { field, message, at? } }`. `ask` is plain data, and the names in it are places, so another name is no new question. `clean(raw)` lets only these fields through, as text. `explain(K, card, why, values)` turns a failure into words. A rule from a stranger is as safe as any formula: it never runs as code.
- **The result** is `{ value, at, n }`. At most 10¹⁰ numbers.
- **Always the same pieces:** 65,536 numbers each, 16 to a group, put together in order, with what rounding loses kept (SOURCES.md). So helpers change nothing.
- **Machine code:** `build(tree, values, take)` writes a WebAssembly module for one rule. What the processor does by itself is written out; `sin`, `hypot` and other powers are called, so they are the very same function. A power of 2, 3 or 4 is a product in both ways, which can differ from the calculator in the last bit. `slow` is the plain way. The tests hold both against each other and against `compileExpr` on thousands of chance formulas.

## 58. The page Engine, and what pages show of the engine

Added in 0.8.11.0. `/engine` has `getProject`, `openProject` and `openFile`, and `FDIP.engine` with the modules above. Its cards are kept in `playced_own_cards_v1`.

`PLAYCED_GAUGE` (`core/fdip_gauge.js`) is what Bodies and Engine share: `start`, `take`, `order` and `panel` for the settings, which belong to a piece of work and are kept with it; `words` and `picture` for what it is doing. `hardware()` is the choice for this computer: `{ helpers, lanes: { [card id]: ... } }` in `playced_engine_v1`, for all pages and no part of a project. `lanes(id)` and `helpers()` read it, `allow` changes it, `listen(then)` hears when another page did.

## 59. Long work asks, and only sure results are written down

Added in 0.8.11.1. It is point 3 of the pure representation: a device that cannot finish a tier says so with an estimate of operations.

- **`cost(reads, degree, got)`** of a card gives the most steps it may take, a step being about 5 billionths of a second. `got` has the results it needs. It is a count and knows nothing of the computer. When it throws, the card begins and fails with its reason; when it gives no number, the card asks.
- **`most`** in `how` is the limit. Without it there is none. Both pages give `W.MUCH`, 3 thousand million, the same on every computer.
- **`asks`** is one more state. The card has not begun, cards that need it wait, all others go on, and the wheel rests. Its row in the report has `cost`, and in `ask` a word that fits this question and no other. `cards: { [id]: { yes: word } }` lets it begin; without the word it stops again. A page keeps such a yes only while it is open.
- **`run` and `works` yield often**, so that a stroke stays short and a helper can drop a piece. When a long card with a yes is no longer wanted, `engine` gives its threads back and starts anew.
- **`sure(id)`** is the result of the question as it stands, or null. `value(id)` is the last one there was, for a picture that should not go dark. What is saved, noted, sent on or explained takes `sure`.
- **`PLAYCED_GAUGE.guard(box, does)`** is the question and the Stop button that pages share.
- A question is plain data with a declared cost, and a result can be checked by whoever gets it. That is what a stronger computer needs to take it over (K6.1, K8.1, K8.2). Nothing is sent anywhere yet.

## 60. Lists of steps, and the machine code made of them

Added in 0.8.12.0. `core/fdip_steps.js` (`PLAYCED_STEPS`). **The rule: whatever a processor does stands in the source as a formula a person can read, and the page shows the way from one to the other.** Before this, the inner loops of the wind were bytes in a text, made elsewhere.

- **`plan(tree)`** turns a formula (section 21) into `{ steps, root, uses, written }`. Every step is one operation on numbers or on earlier steps. **The same step is never listed twice**: what is needed again points to the first one, whatever order `a * b` was written in. `written` counts the steps as written, `steps.length` those that are left.
- `words(plan, name)` says the steps for people, `plain(plan, values)` works them out one by one, and `module(...)` and `run(...)` make WebAssembly of them. All three give the same bits.
- **`loops(text)`** reads the formulas of an inner loop (`LOOPS` in `core/fdip_lanes.js`), `vector(text)` makes machine code for the vector unit of it, and `shader(loop, row, single)` the same for the graphics chip. So `times`, `step` and `turn` stand once for all three.
- Whoever changes a formula changes what runs. No other tool is needed. The tests compare the bytes with the text, and the result with the plain way in every bit.

## 61. What is this?

Added in 0.8.12.0. `core/fdip_help.js` (`PLAYCED_HELP`), in every page of the host. **The rule: an explanation stands once, in `data/textbook.json`, and everything else points to it.**

- A word is `{ word, says, also?, see? }`. `says` is at most 150 signs. `also` lists other names that stand on screens. `see` is the id of the chapter that has the whole story. A name belongs to one word only.
- **A label finds its word by itself:** by what it says, without its unit, its number and what is in brackets. An element can name its word with `data-about`. So a page holds no help text, and a test looks for texts that were copied into one.
- `find(element)` gives the word for a spot, `here()` all words on the page, `open(word)` the card, `read(chapter)` the chapter, beside the tool on the home screen.
- It adds "What is ...?" as the last entry of a right-click (section 33), and the link "What is what?" beside "About", because a menu must not be the only way.

## 62. The plugin API has a number

Added in 0.8.12.0. `core/fdip_api.js` (`PLAYCED_API`). The promise to people is in [PLUGIN_AUTHORING.md](PLUGIN_AUTHORING.md#what-you-can-count-on).

- `FDIP.apiVersion` is `VERSION`, now 1. `OLDEST` is the oldest number whose plugins still run. `meta.api` is the number a plugin was written for; without it, 1.
- **`VERSION` rises only when something is taken away or comes to mean something else.** `tools/generate_api_surface.py` reads the names from the pages themselves, refuses when one is gone, and the tests run it.
- **`problem(meta, api)`** says in one sentence why a plugin cannot start: the wrong number, or a name in `meta.requires` that is not there. A name may have a path, such as `kernel.lengthText`. The app, the sandbox and the Shapes page ask this same function, so plugins no longer check by themselves. A `validate` of their own is still asked.
- **`LEAVING`** lists what goes with the next number, since when that is known, and what to use then. Using such a thing leaves the quiet note `PLUGIN_API_LEAVING`.
- The names that PlayCED's pages use among themselves stand under "Not for plugins". They are in no version.
- **`meta.license` and `meta.credits`** (0.8.13.0) say under which license a plugin stands and whose work it uses. `licenseSays(meta)` is the reminder of the sandbox. The app runs a plugin without them, because on your own computer it may be anything; PlayCED only passes on the AGPL or a license that was approved (L.1). `APPROVED` lists them; `GPL-3.0-or-later` is one since 0.8.14.0.
- The skeleton is `docs/plugin_skeleton_template.txt`. The guide and the sandbox show that file. The text for an AI is in the authoring guide; the sandbox puts the skeleton, the names and the guide into it (`/api/ask_ai`).

## 63. A few circles, close together

Added in 0.8.12.0, additive. Rows and formulas are poor at placing a few circles in a round container: five needed 11% more room than the best known way.

- `closeCircles(n)`, for 2 to 61: `n` places that are at least 1 apart, all within `reach` of the middle. They are thrown in at random and pushed apart while the circle around them shrinks, 40 to 160 times; the best try is kept. Only `+ - * /` and roots are used, and chance that starts the same for the same `n`, so every computer finds the same places. Nothing is looked up in a table.
- It is part of the attempts in rows, for circles in a round container without areas to keep free. `config.legacy.rowsToo.rowsClose: true` says so. A record without it is worked out as before.
- Rows still win when they hold as much. Else the first unit has the tag `close`, `rowsText` says "Close together, found by trying", and `summarizeRun` and `attemptTable` have `close: true`.
- Measured: at most 0.4% above the best known radius for up to 31 circles, 1.2% to 40, 2.7% to 61. It proves nothing; the yardsticks (section 23) say how far it is from the proven limit.

## 64. Saved

Added in 0.8.13.0. `fdip_saved.py` (`SavedFolder`), `core/fdip_saved.js` (`PLAYCED_SAVED`, in every page of the host) and `faces/saved.html`. **The rule: there is one way to save, and one folder.**

- The folder is `saved` in the data folder of the platform (`default_data_dir()`, or `FDIP_DATA_DIR`). A page never sees a path; it gives a name of up to three parts, `Shelf/Folder/file.ext`. A name that leads out of the folder, starts with a dot, or is reserved by a system is refused, and a link is never followed.
- `GET /api/saved` lists the files, the bin and the folder. `GET /api/saved/file?name=` gives the bytes, always as an attachment and never as a page. `GET /api/saved/zip?folder=` packs all or one shelf. `POST /api/saved/put?name=` takes bytes (`application/octet-stream`, at most 64 MB); a name that is taken gets a number, and with `again=1` the old file goes to the bin. `POST /api/saved/do` moves, drops, brings back, empties the bin, or adds a line to a log.
- Texts from 64 KB on are packed with gzip and unpacked when they are read. When less than 100 MB would stay free on the disk, nothing is written and the person is told.
- **A log** is `Shelf/YYYY-MM.ndjson`, one line of JSON for each entry. After 1 MB the part gets a number and is packed, so only the newest part is ever written to. `readLog(shelf)` gives the parts one by one, the newest first.
- **`give(name, data, type)`** is what every "Save" button calls. `way()` is the person's choice: `both`, `here` or `download`. When the folder takes no copy, the file is downloaded all the same, and one line says why.
- A backup is `{ kind: "playced.backup", keep }` with what the browser holds under names that begin with `playced_` or `fdip_`. Bringing one back makes a backup of what is there first.
- **Session switch (decided 2026-12-28):** `noTrace()` / `setNoTrace(on)` stores `"1"` in `sessionStorage` (`playced_notrace_v1`). While on, `log()` returns `Promise.resolve(false)` without touching the server, and `give()` downloads only.

## 65. The audit

Added in 0.8.13.0. `core/fdip_audit.js` (`PLAYCED_AUDIT`, on the main screen `FDIP.audit`) and `plugins/audit.js`. **The rule: a result is not right because it came out. When two ways disagree, the result and the ways are in question alike.**

- **A way** is `{ id, apiVersion: 1, name, says, shares, fits?(layout, record), cost?(layout, choice, record), *look(layout, choice, record) }`. `says` tells how it works and `shares` what it has in common with the engine; both are shown. `fits` gives `""` or the reason why it cannot judge. `look` yields now and then and returns `{ ok: true, false or null, found: [text], numbers: [[name, value]] }`; `null` means that it cannot tell. `FDIP.registerAudit(way)` adds one.
- **The layout** is plain numbers: `{ dim, units: [{ c, r, small, corners?, round? }], border, zones, pair, filler, margin, share }`. `pair` and `filler` are the gaps that have to be there, below 0 when an overlap is allowed.
- **The choice** is `{ on, mine, ways, hair, points }`. `hair` is how far two edges may cross and still count as touching (0.00002, the engine forgives 0.00001 for rounding). As long as a person has not chosen, a third way steps in where one of the first two cannot judge.
- **The verdict:** `holds` when all that can judge found nothing, `fails` when all found something, `open` when they disagree, `none` when nobody can judge.
- Nothing from the record is run as code. The way `again` lets the engine work, and stops where a formula would run as code.
- `line(record)` is what a page shows. One run is audited once, however many places show it. Above 60 million steps it asks first.
- **The log** is the shelf "Audits" (section 64): `{ at, playced, what, run, recipe, state, says, ways, hair, points }`, and `taken` with the reason when a person accepted it as it is.
- `sum(tree, known, value)` is the second way of the Calculator: with whole numbers and fractions, else with 40 digits. A typed 0.1 is one tenth there.
- The audit of an engine of cards is its counter wheel (section 51). `PLAYCED_GAUGE.audit` says so and writes it down.
- A part of the screen may have an `order` (section 19). The audit has 10, so it stands below the others.
- **Additive (2026-12-28):** Each audit way records its origin (`"builtin"` vs `"plugin:<name>"` or `"plugin"`) via `originOf(id)`. Plugin ways register cards under their plugin namespace, carry `from` in `results` and NDJSON log entries, display `(from plugin: <name>)` in `open()`, and append `"Includes a way from a plugin (<names>)."` to `verdict().says`. `run(bp, { reuse: true, layout })` reuses completed job answers and parsed layouts instead of recomputing.

## 66. Where the circles stand

Added in 0.8.15.0. `core/fdip_rings.js` (`PLAYCED_RINGS`, only numbers) and `core/fdip_house.js` (`PLAYCED_HOUSE`, the page "Edit"). **The rule: a circle keeps its size and its element, so whoever looks can follow it.**

- `places({ inner, outer, per, room: { w, h }, small: [{ angle, d }] })` gives `{ doors: [{ x, y, d, ring }], small, box }`. Lengths are in widths of the middle circle; `room` is the window in full-size circles. With `per` 0 every circle is 1 wide: six on the first ring, and outside each one touches two others at the place that asks the least of the window, left and right by turns. One more outside moves nobody. With `per` from 3 to 12 each ring has so many places, and the width is the one that shows them largest in this window.
- The little ones ("+", News, Saved) lie where small fillers would, nearest to their `angle`. Two circles keep 0.08 between them, and never less than 0.03.
- `share(ids, outside, per)` splits the order into the first ring and the rest. `moved(ids, outside, id, p, o)` gives the order after `id` was put down at `p`.
- In `playced_home_v1`: `doors` (the order, up to 18), `outside` (ids that a person put on the outer ring), `house: { per, form, outline, called, calm, back }`. `PLAYCED_HOUSE.read` lets only known values in.
- `form` is `circle`, `hexagon`, `square`, `triangle` or `own` with `outline`, corners inside a circle of radius 1. The shape is drawn inside the circle it stands for.
- A movement takes at most 0.33 seconds. `calm`, or `prefers-reduced-motion`, leaves it out.

## 67. A picture and what was done to it

Added in 0.8.16.0. `core/fdip_picture.js` (`PLAYCED_PICTURE`). **The rule: the picture is never changed. What was done is an edit, a few numbers that can be read and changed.**

- An edit is `{ aspect, x, y, zoom, turn, mirror, flip, light, contrast, color, soft }`. `aspect` 0 takes the one the place asks for. `zoom` 1 is the largest frame that still lies inside the turned picture, so there is no empty corner; below 1 the edge stays empty. `read` puts every number into its limits.
- `frame(w, h, edit, want)` says which part is seen, `render(picture, edit, want, width)` gives a canvas, `open({ picture, edit, want, place, title, choose, use })` shows the tool. Light, contrast and color are worked out point by point here, so every browser shows the same.
- `load(blob)` and `shrink(picture, most)` read and pack one. The home screen keeps the file on the shelf "Pictures" in Saved and the edit in `house.back: { name, edit, strong }`. When the file is gone the screen says so and goes on without it.

## 68. Cards that float

Added in 0.8.16.0. `core/fdip_floats.js` (`PLAYCED_FLOATS`), on the home screen.

- **A kind** is `{ id, name, says, many?, wide?, size?, make(box, card) }`. `make` fills the box once and may return a function that is called when the card goes. `add(kind)` returns a function that takes the kind away. One that throws says so in its place, and the others go on.
- `card` has `id`, `data` (plain, up to 2,000 signs), `keep(change)` and `shown()`. A card that asks for something again and again asks only while `shown()` is true.
- Kept is `cards: [{ id, kind, x, y, w, h, data }]`, at most 12. `x` and `y` are shares of the room that is left, so a card at the edge stays there in every window. A card whose kind is not there waits for it.
- A note is one of section 55, with `side` `"home"`, so it stands once.

## 69. What the computer says about itself

Added in 0.8.16.0. `fdip_computer.py` and `GET /api/computer`: `{ system, cores, busy, load, memory: { total, free }, disk: { total, free }, warmth, battery: { percent, charging }, graphics, playced: { memory, seconds } }`. A value the system does not tell is `null`; nothing is guessed. `busy` is the share since the last look. Linux is read from its plain files, Windows with three calls of its own, macOS tells `load` and `disk`. It asks nothing of the internet and keeps nothing.

## 70. A work

Added in 0.9.0.0. `core/fdip_work.js` (`PLAYCED_WORK`, no screen) and `core/fdip_desk.js` (the page `/reports`). **The rule: a part exists once. Web, report, sheet and presentation are ways to look at the same parts.**

- **A work** is `{ kind: "playced.work", schemaVersion: 1, id, name, as, goal, since, at, by, paper, parts, strings, places, order, steps, way, seen }`. `goal` is the text in the middle, and its id is `goal`. `order` says which parts are in the report, and in which order. `read(raw)` lets only known fields in and gives `null` for anything else. At most 120 parts, 400 strings and 120 steps. Files end in `.playced-work.json` and lie on the shelf "Works".
- **A part** is `{ id, what, name }` and what its kind needs: `text { text, by, rule }`, `sheet { table, shows, says }` (contract 71), `picture { image, edit, made, says }` (contract 67), `shape { thing, made, says }` (contract 30), `run { file, made, says, facts }`, `file { file, says }`, `show`. A run is not copied into the work: its file stays in Saved, and `facts` has the counts, the container, the audit and the fingerprint.
- **A string** is `{ a, b, says }`, one between two parts at most. **A step** is `{ at, title, says }`; `at` names the parts it shows, none means the whole web, and `says` are the notes.
- **Every change gives a new work** and leaves the old one as it was: `add`, `set`, `drop`, `tie`, `untie`, `move`. So going back a step means showing the one before.
- **Numbers:** `numbers(w)` lists what a text may point at, as `{Costs Cost total}` (cached per immutable `w` via `WeakMap`). `seen` holds the value each had when it was put in or accepted. `stale(w)` lists those that are different now, `accept(w, key)` takes the new one. A new name of a sheet or a column goes along into every text.
- **Rules that write:** `WRITERS` has `summary`, `how`, `ties`, `open`, `left` and `sources`. A text with `by: "rule"` is written anew when its parts change, until a person changes a word. No network of neurons, and nothing leaves the computer.
- `checks(w, ctx)` lists what deserves a look (unchanged cap/order for badge counts). `analyze(w, ctx)` (additive, 2026-12-28) organizes all findings without truncation into `trust`, `structure`, and `craft` layers (`LAYER_META`), clusters noisy groups, computes BFS node depths/hubs/cycles/unsupported texts, detects numeric sheet Pearson correlations (`|r| >= 0.75`, `n >= 3`), aggregates `claimAudit` counts across texts, registers unified card `work.analyze`, and emits a plain-text `summary` for Notes. `arrange(w)` places the bubbles, `propose(w)` the steps. Both give the same for the same work.
- **Text stays text.** `html(tree)` is the only place where a tree becomes a page, and it escapes everything. `reportPage`, `webPage` and `slidesPage` give one file with nothing to load.
- **Handing something over:** `FDIP.toReport(part)` in a plugin, or `PLAYCED_HOME.give("reports", { part })`. `{ thing }` and `{ run, name, file }` work too.
- **Kinds and examples** are data: `data/works.json`.

## 71. A sheet

Added in 0.9.0.0. `core/fdip_table.js` (`PLAYCED_TABLE`, no screen). **The rule: a column has one formula, and a row that differs says why.**

- **A table** is `{ columns: [{ id, name, unit, formula, places, total }], rows, chart: { kind, x, y }, sure }`. A row is `{ columnId: value }`. A value is a number, a text, or `{ own, why }` where a calculated cell has a number of its own. At most 40 columns and 2,000 rows.
- **Formulas** are fdip-expr@1 with the names of the columns, small and with `_` for a gap. `before_x` is the row above; `sum_x`, `mean_x`, `min_x`, `max_x` and `count_x` stand for the whole column; `row` and `rows` count. A ring of columns that wait for each other is said, not guessed.
- **An empty cell is empty,** never 0. What needs it stays empty as well, and totals leave it out.
- `work(t)` gives `{ values, totals, wrong }`, `why(t, work, row, column)` the steps to one number, `audit(t)` works all of them out again with the fractions of contract 65. `odd(t)` names a number that is at least 20 times the middle one and 12 times its neighbor; `sure` keeps the ones a person has confirmed.
- `fromText(text)` reads what other programs copy, and CSV. `toCsv(t)` writes it. `rename(t, id, name)` takes the formulas along.
- `chart(t)` gives a tree of plain data. Bars begin at 0, at most three columns share a chart, and nothing has a second axis.

## 72. A card and its list

Added in Unreleased (after 0.9.1.6). `core/fdip_card.js` (`PLAYCED_CARD`, pure, no screen, principles 15 and 39). **The rule: one shape describes every card, one gate checks it, and one execution door runs it.**

- **Card shape (`cardSchemaVersion: 1`):** `{ cardSchemaVersion, id, kind, title, origin?, asks?, does?, gives, needs?, touches, shows?, defaults?, credits?, tree?, check: { input, expected } }`. `KINDS` has 16 entries (`tool`, `setting`, `look`, `sign`, `floating_card`, `audit`, `container`, `unit`, `growth`, `weight_view`, `screen_type`, `art_tool`, `writer`, `project`, `check`, `menu`). `SIDES` is `["Read", "Adjust", "Audit", "Feedback"]`. `ALLOWED_TOUCHES` is `["files", "computer", "internet", "cards", "saved", "clipboard", "audio"]`.
- **Origin namespacing (primary defense) and lookalike check:** `namespaceId(origin, id)` returns `builtin/<id>`, `local/<id>`, or `plugin/<origin>/<id>`. `looksLikeBuiltin(title, builtinNames)` adds a secondary ASCII/digit confusable warning for non-built-in cards.
- **Validation and rights:** `problem(card, opts)` returns `{ ok: true, message: "", principle: null }` or `{ ok: false, message, principle }` with one plain sentence and the principle number. External cards (not `builtin` or `local`) must name `credits`. `touchesDiff(oldCard, newCard)` refuses silent privilege escalation on update unless `allowNewTouches: true` is passed.
- **Checks and open sides:** `verifyCheck(card, runFn)` runs the card's single self-check and compares with `deepEqual`. `openSides(card, meta)` returns frozen read-only descriptors for `Read`, `Adjust`, `Audit`, and `Feedback`.
- **Registry and single execution door:** `registry({ hashFn?, builtinNames? })` strips any self-declared `values` on registration and tracks measured `values` (`runs`, `ops`, `lastAt`, `weight` from `needs`). `run(idOrFqid, input, { ops? })` is the single execution door for registered single-step cards. `rehearse(card, impl, sampleInput)` blocks any card with `touches.length > 0`. `findSimilar(card, stepsMod)` compares step sequences through `PLAYCED_STEPS.plan`. `swapTest(kind, runInput, assertFn)` checks two interchangeable examples per kind (`EXAMPLES` provides 8 built-in cards: 2 each for `check`, `setting`, `audit`, `look`).
- **Hashing and dynamic prompt (U.44):** Uses `window.FDIP.kernel.hashCanonical` (SHA-256) when present (falling back to canonical JSON text, reported via `hashKind`: `"sha256"` or `"canonical"`), never `PLAYCED_WHEEL.print()`. `verifyBuiltins()` reports any built-in descriptor whose digest changed. `buildPrompt(principlesList, wish)` builds an AI helper prompt directly from the live registry instead of stale static text.
- **Thin doors and Home finder:** `shared()` provides the page singleton. `core/fdip_bar.js`, `core/fdip_floats.js`, `core/fdip_menu.js`, and `core/fdip_audit.js` register thin descriptors without adding new `register[A-Z]*` extension doors. `faces/home.html` registers every non-planned room/page/add/workshop item as a `tool` card, exposes `cards()` and `inspect(fqid)` on `window.PLAYCED_HOME`, binds `Ctrl+K` / `Cmd+K` to `#cardFind`, and renders the 4-side inspector via `PLAYCED_LOOK.sheet` with `textContent` only.
- **Monotonic ratchet:** `tools/count_paths.py` checks `tools/path_counts_baseline.json` (18 extension doors, 4 execution paths) so neither count may silently rise (`tests/test_count_paths.py`).

## 73. The Ideas side of the Playground

Added in Unreleased (after 0.9.1.6). `core/fdip_ideas.js` (`PLAYCED_IDEAS`, pure math, no screen, zero dependencies) and `faces/ideas.html` served at `/ideas`. **The rule: experiments stay apart from games, make zero server calls, and cite every theorem in `SOURCES.md` and `data/citations.json`.**

- **Routing:** `faces/home.json` gives `playground` two modes: `games` (`/playground`, default first mode) and `ideas` (`/ideas`, second mode). `fdip_host.py` injects `core/fdip_ideas.js` (`IDEAS_JS`) and `data/circles_in_circle.json` (`@@CIRCLES@@`). `fdip_launcher.py` adds `WAYS["ideas"]` pointing to `/home#open=ideas`.
- **Page rules:** `faces/ideas.html` uses only `faces/face.css` palette tokens, contains zero `/api/` requests, renders dynamic text via `textContent` only, works offline, and fits `390x800` with no horizontal overflow across all four keyboard-accessible tabs (`role="tablist"`).
- **Four showcases:** (1) *Circles & primes*: 3-way unit switch (`circle1`, `radius1`, `container1`), detrending (`raw`, `ma3`, `ma6`, `fit`), Pearson and average-rank Spearman correlations, zero-growth steps (`7, 19`), deterministic mulberry32 `fakePrimesRun` test (40 trials), plain caveat, and open question. (2) *The line & fillers*: OLS cover line in `1/sqrt(n)` (`0.8582 - 0.4581/sqrt(n)`, `R2 = 0.875`) vs forced honeycomb line (`uncentered R2 = 0.493`, `centered R2 = 0.532`), `19/37/61` callouts, and `honeycombFillers(d)` slider (`3` fillers up to `d <= 5 - 2*sqrt(6) ~ 0.1010`, `1` up to `d <= 2/sqrt(3) - 1 ~ 0.1547`, `0` above). (3) *Prime sieve of dimensions*: all 46 primes up to 200 across `square2d` (22/46), `honeycomb2d` (22/46), `cubic3d` (34/46), `fcc3d` (46/46; non-prime gaps `14, 30, 46, 56...`, with HCP non-integer squared-distance note), and `square4d` (46/46). (4) *Stacking 1D to 4D*: exact layer densities (`100%`, `90.69%`, `74.05%`, `55.17%` shallow vs `61.69%` deep `D4`, marking the 2026 preprint unreviewed) plus parallel rods (`90.69%`) vs FCC balls (`74.05%`).

## 74. Art Studio and layered artwork

Added in Unreleased (after 0.9.1.6). `core/fdip_art.js` (`PLAYCED_ART`, pure data/SVG/audits, no screen, zero dependencies) and `faces/art.html` served at `/art`. **The rule: artwork lives as safe, inspectable layers with theme-token colors, per-layer eraser isolation, provenance, and process history.**

- **Document format (`playced.art`, `schemaVersion: 1`):** `{ kind, schemaVersion, id, title, width, height, background, meta: { author, license, placeholder, note, madeWith }, layers, steps }`. Limits: 16 layers, 400 items/layer, 800 points/stroke, 60 recorded steps, 6 MB photo data URLs, 64-2048 px canvas dimensions.
- **Layer kinds & safety:** `paint` (brush/eraser strokes; eraser uses an offscreen canvas on screen and per-layer `<mask>` in `toSvg()` so it never punches through other layers), `shapes` (`circle`, `hexagon`, `rect`, `star`, `polygon`), and `photo` (PNG/JPEG/WebP data URLs only; **SVG data URLs are rejected**). `toSvg()` XML-escapes all titles, descriptions, IDs, and attributes.
- **Theme-token colors & accessibility audit:** Color refs accept `transparent`, `token:<name>` (`sky`, `unit`, `filler`, `mark`, `rows`, `keep`, `ink`, `paper`, `card`, `best`, `leaf`, `warn`), or `#rrggbb`. `auditPalette(doc, colorFn, PLAYCED_PALETTE)` checks contrast >= 3.0 against the ground and CVD pair separation >= 20 delta across three eyes. `auditProvenance(doc)` flags missing author, license, placeholder status, and empty layer notes.
- **In-house placeholder & Report handoff:** `placeholderPiece()` builds `"Honeycomb Emblem"` (640x480, transparent ground, 4 noted layers, 19 core circles + 18 hollow fillers + 3 painted arcs = 43 items, 5 named process stages, `meta.placeholder: true`, `CC0-1.0 (placeholder)`). `storySteps(doc, 5)` samples up to 5 build stages. `describeMakeup(doc, colorFn)` and `makeupNoteText(doc, colorFn)` return structured layer/token/tool/stage-delta recipes for `#seeMakeupBtn` (`#artMakeupSheet`), Basket Notes (`PLAYCED_HANDY`), and downloads. `toProcessWork(doc, { previewDataUrl, colorFn })` produces a valid `playced.work` presentation (`as: "show"`, `way: "slides"`) carrying `image`, `artId`, `artHash`, `by`, and `license` on `p1`, plus an `"Example makeup"` text part (`p3`).
- **Tool cards & Saved:** `TOOL_CARDS` registers 5 built-in `art_tool` cards (`art.brush`, `art.shape`, `art.eraser`, `art.photo`, `art.text`) through `PLAYCED_CARD.shared()`, inspected with 4 open sides in `#inspectArtCards` and passing `swapTest("art_tool", ...)`. `PLAYCED_ART.renderCanvas()` is shared by `/art` and `/showcase`. `core/fdip_saved.js` files `playced.art` under the `Art` shelf. `localStorage["playced_art_v1"]` stores the active document; `localStorage["playced_art_docs_v1"]` caches recent art docs; `localStorage["playced_art_live_v1"]` stores live hashes and thumbnails.

## 75. Studio Project Showcase and honest claims

Added in Unreleased (after 0.9.1.6). `faces/showcase.html` served at `/showcase`, additive provenance fields and `claimAudit()` in `core/fdip_work.js`, and two examples (`art-showcase-ad`, `art-showcase-slides`) in `data/works.json`. **The rule: one job walks through every built tool honestly, never hides placeholder status or staleness, and leaves unbuilt rooms visibly dashed.**

- **Work provenance & checks (`core/fdip_work.js`):** `PARTS.picture` adds optional `by`, `license`, `artId`, and `artHash`. `WRITERS.sources` appends picture credits. `checks(w, ctx)` adds non-blocking `art_stale` (when `ctx.artHashes[p.artId]` differs from `p.artHash`) and `credit` (when a linked `artId` picture lacks `by` or `license`). Standalone `PLAYCED_WORK.claimAudit(text, w)` classifies lines as `number` (known `{token}`), `source` (`https://` or `SOURCES.md`), `opinion` (`[Opinion]`/`Opinion:`), or `unbacked` (`Says who?`), matching `PLAYCED_ART.auditClaims`. Report's `editor()` shows provenance, `"Open in Art Studio"`, `"Save credit to Notes"`, and shape settings makeup.
- **Routing & UI:** `faces/home.json` puts `art` (`/art`) inside `studio.modes` (after `shapes`) and keeps `showcase` (`/showcase`) in `pages` and `paint`/`job` in `adds` without altering `doors` or `planned`. `faces/home.html` routes dropped `playced.art` files to `/art` and lets `ready(p, "kernel")` match `FDIP.ready` for Textbook `"Show me"`. `faces/shapes.html` links via `<button>` controls. `fdip_launcher.py` adds `WAYS["art"]` and `WAYS["showcase"]`. Both `/art` and `/showcase` contain zero `/api/` strings, zero raw hex literals, use `textContent` only, and fit `390x800` without horizontal overflow.
- **Showcase frames & cross-tool learning:** Dual comparison (`Example` placeholder vs `Your saved artwork` with hover/focus preview and `#splitSlider`, never auto-advancing), `#seeMakeupBtn` (`#showcaseMakeupSheet` with Notes/Textbook/download actions), 5-step process strip, tied-artwork honest advertisement card with live `claimAudit` badges, staleness banner (`#staleBanner`, `#updateTiedArt`) tracking `playced_showcase_pin_v1` vs `playced_art_live_v1`, Shapes/Report buttons, and honest dashed frames for planned `Game builder` and `Tools and faces`. `core/fdip_figures.js` adds live collapsible `"See makeup (formulas & layers)"` drawers + `"Save to Notes"` on all 9 figures (including the new 5-stage `emblem` figure); `data/textbook.json` adds walkthrough chapters `art-emblem`, `showcase-path`, and `ideas-lab` plus 10 glossary words linked by `PLAYCED_HELP` (`data-about`). `faces/ideas.html` adds `#seeIdeasMakeupBtn` and a Textbook walkthrough link.

## Integrated deltas

- **D1** (build and brand provenance) is section 10.11. **D2** (polyglot server and quantum bridge) is section 9.4. Both were approved on 2026-12-01. Sections 14 to 18 (block IR, atlas, axiom sweep, lessons, scheduling, streaming, community exchange, compatibility) and `Primitive.tag` were approved on 2026-12-03.

## Change log

| Date | Change |
|---|---|
| 2026-12-01 | Sessions 1-4 compiled. Amendments approved: `UnitMeta.anchor`, `Geometry.snapToContact`, frozen `Progress`/`AttemptSpec`/`Verdict`/`Patch`, `UnitMeta.moved`, `RunResult.blueprint`, batch methods, `ConstraintTerm.range`, `adjustTarget` array form, plugin `meta` fields |
| 2026-12-01 | D1 and D2 approved and integrated. Naming decision: *PlayCED* and *FDIP Engine* are both reserved marks; descriptive attribution (`[Fork Name] — based on FDIP Engine`, `for PlayCED`, `FDIP-compatible`) is permitted. Added `stamp.build`, `config.executor`, `QuboSamples`, bridge `hello` and roles, `BuildIdentity`, `MANIFEST`, codes `RESERVED_TERM`, `UNSUPPORTED_STACK`, `NONREPRODUCIBLE_SOURCE` |
| 2026-12-03 | `Primitive.tag` approved. Added sections 14 to 18: `fdip.blocks` IR with AD and editor, `fdip.atlas@1`, axiom-sweep, `fdip.lesson@1`, `NodeCapabilities`/`ScheduledJob`/`CheckpointBlob`, `fdip-stream@1`, `fdip.post@1`, v1.0.0 compatibility guarantees. Code `CROSSCHECK_MISMATCH` |
| 2026-12-17 | Additive physics provenance card in 9.4 approved: `hello.provenance` for endpoints declaring `domain: 'physics'`, the fixed label, canary cases, and `PROVENANCE_MISSING`. No existing field changed. |
| 2026-12-05 | Amendments A1 to A8 approved: epsilons inside the geometry's predicates (`isSeparated`, `isContained`, `epsilon`), `legacy_circle_snap` stage, `StateView.recent(k)`, lower-attempt-index tie rule, uppercase constant aliases, decided section 13 values, batch signatures, code `PAIR_BUDGET`. The v1.0.0 triage, the opt-in non-loopback exception and `LICENSE`/`TRADEMARK.md` in the signed manifest from 1.0 were also approved |

## Additions since the freeze (additive only)
- `run(request)`: a promise of one record from `runPipeline`. `request.ran` records attempts the caller already stepped.
- `clearLastBlueprint()`; a cancelled run leaves no last Blueprint. When a person stops a sweep, the page records the attempts that were complete as `request.ran`; `config.totalAttempts` still says how many were asked for, so fewer attempts than that means it was stopped (0.7.26.0).
- `unregisterConstraintTerm(id)` removes an energy term, as `unregisterStage` does for a stage (2026-12-24).
- `runPipeline({ background: true })` leaves the last Blueprint alone, for runs beside the one on screen. `config.offsetStart` is the first attempt's offset (2026-12-24).
- `legacy.settlePlugins`: `true` for every installed force, or a list of ids for only those. Runs the gap fill, then the installed settle stages by `(order, id)`, then the gap fill once more. `legacy.fillAfter: 'each'` fills after every settle stage. The Blueprint lists the stages in the order they ran, repeats included, and recompute follows that list (2026-12-24). Each settle stage sees the previous one's changes.
- Stage views have `contains(unit)`.
- A constraint term with `optIn: true` is left out unless a caller names it in `termIds`.
- The Python side of canonical JSON is `tools/canonical.py`. It is pinned to the engine by `tests/fixtures/canonical_vectors.json` (generated by the engine's own `canonicalJson`), so the rule that Python and the engine agree is now tested in both languages.
- **Core UI Unity & Card Architecture Pass (2026-12-28, additive on Contracts 49, 66, 72, 74):**
  - *Contract 49 (`faces/home.json`, `faces/shapes.html`, `faces/art.html`):* `art` moves into `studio.modes` right after `shapes` (`paint`/`job` shortcuts remain in `adds`); Shapes cards gain `"Send outline to Art"` sending corners + `K.hashCanonical(corners)` via `home.give("art", item)` or `playced_art_ref_next_v1`.
  - *Contract 66 (`core/fdip_rings.js`, `core/fdip_house.js`, `core/fdip_bar.js`, `core/fdip_help.js`, `faces/home.html`):* `PLAYCED_RINGS.projectFace(items, { viewMode })` projects higher-dimensional layouts onto the optimal 2D screen face (with `viewMode: "spatial"` pass-through); `PLAYCED_HOUSE.read()` adds `roomView` (`"picker"` default | `"bubbles"`) and `helpAt` (`"edge-top"` default | `"edge-bottom"` | `"corner"` | `"bar"`); `PLAYCED_BAR.LAYERS` defines shared Wide/Slim UI layers (`identity`, `help`, `nav`, `tool`, `adjust`, `system`) with mobile `#barCue` and `#bar-quick`; `PLAYCED_HELP` adds `layerOf()` and `inspectAt()`; `PLAYCED_HOME.point()` accepts `layer:<id>`.
  - *Contract 72 (`core/fdip_card.js`):* optional `extends`/`overrides` (circular chains rejected, principle `39`), `lineage()`, `effectiveCard()`, `auditGraph()`, Two-Tier Card Audit Stack (`attachAuditor()` for pluggable Tier 2 policy auditors tagged `builtin` or `plugin:<name>` + non-bypassable Tier 1 core safety floor in `auditCard()` with Rule 7 `state: "open"` disagreements and Rule 27 reasoned overrides for policy only), `PROMPT_VERSION = 2` / `PROMPT_AUDITED_AT = "2026-12-28"`, `registryHash()`, `auditPromptFreshness()`, and zero-trust `combineHandoffChunks()` for `playced.handoff@1` chunks.
  - *Contract 74 (`core/fdip_art.js`, `faces/art.html`):* adds read-only hash-tracked `ref` layers (`setReference()`, `referenceStale()`, `refDisplayPoints()`), `BRUSH_STYLES` (`solid`, `soft`, `wash`), `band`/`arc` shapes, bold/thin `text` items (`addText()`), non-destructive `room`/`thirds` canvas guides, and `FDIP.takes`/`takeThings`/`addItem`/`getProject`/`openProject`.
- **Audit Hardening Pass (2026-12-29, additive on Contracts 49, 64, 66, 72, 74, 75):**
  - *Updater (`fdip_launcher.py`):* case-insensitive preserved-directory matching, exact+case duplicate zip rejection, `applyEntryMap` supporting `./` archive prefixes, bounded 64 KB chunk reader (`_read_zip_member_bounded()`), and unconditional `realpath`/`commonpath` + symlink checks preventing symlink-parent escapes.
  - *Cards (`core/fdip_card.js`):* dot-preserving `idSlug()`, JSON-matching `canonicalText()` for `undefined`, `register()` refuses overwriting `builtin` cards without `allowBuiltinReplace`, `auditCard()` blocks transitive `overrides.origin: "builtin"` and invalid/undeclared `overrides.touches`, checks `context.prevTouches` against effective touches, evaluates `kind: "audit", role: "card_auditor"` registered cards alongside `attachAuditor()` (which stays compatible while `count_paths` remains `18`/`4`), fails closed on malformed Tier 2 returns, preserves blank lines in `buildPrompt()`, and makes `combineHandoffChunks()` return accurate `digestsVerified`/`unverifiedDigests` while requiring all chunk digests and `sha256Fn` when `requireSha256: true`.
  - *Art & Showcase (`core/fdip_art.js`, `faces/art.html`, `faces/showcase.html`, `faces/shapes.html`):* shared `PLAYCED_ART.renderCanvas()`, 5th `art.text` tool card, unique layer IDs in `addLayer()`/`setReference()`, SVG export fixes (chronological eraser masks, single-point stroke dot `L`, `dominant-baseline="central"`, `<circle>` for 360° arcs), `shapes.html` publishing `playced_shapes_hashes_v1`, `art.html` `checkRefStale()`, quota warnings, keyboard `photo`/`soft` handling, and `openProject({ fresh: true } | { artId, clone })`.
  - *Home & helpers (`faces/home.html`, `core/fdip_help.js`, `core/fdip_house.js`, `core/fdip_projects.js`):* `Escape` exits inspect mode before pane/dialog guard, `#barHelpPin` inside `#barRow` when `helpAt === "bar"`, `inspectAtPoint()` same-origin iframe drill-down, `project()` race fix, `layer:<id>` regex validation, `tool.<modeId>` card registration, `PLAYCED_HELP.find()` Text-node handling, `noTrace()` check before backdrop photo saves, and explicit `> 400 KB` refusal message in `PLAYCED_PROJECTS`.
- **Release `0.9.2.0` (2026-12-29, additive on Contracts 49, 66, 72):**
  - *Module circles (`playced.module`, `core/fdip_house.js`, `faces/home.html`, U.50):* `MODULE_KINDS` (`room`, `mode`, `saved`, `project`, `adjuster`), `slugModId()`, `cleanText()`, `readModule()`, `readModules()`, and `exportModule()` on `PLAYCED_HOUSE`. Stored in `kept.modules` (empty at startup, capped at 12 modules × 12 items, rejecting path traversal and control characters). Each module branches into satellite circles, registers as `local/module.<id>` in `PLAYCED_CARD.shared()`, and exports/imports cleanly as `playced.module` JSON.
  - *Room picker symbols & `"Radial"` rename (`faces/home.html`, `core/fdip_house.js`):* `MODE_ICONS`/`modeIcon()` render inline geometric SVG symbols inside every `.pickCard` matching Report's `#kinds` icons (`core/fdip_desk.js`); `"Circles"` room-view radio/tab/context labels are renamed to `"Radial"` while preserving `#roomView-bubbles` and persisted `"bubbles"` values.
  - *Sidebar `Home` minimize vs `Programs` overlay (`faces/home.html`):* `#homeMin` sits above `#dock` (renamed `"Programs"`) in `#edge`. `Home` hides `#stage`/`#edge`/`#basket` without tearing down live iframes and displays `#minBar` with `Resume`; `Programs` opens `#flower.over` over open panes.
- **Release `0.9.3.0` (2026-12-30, additive on Contract 74 + U.51):**
  - *Art Studio (`core/fdip_art.js`, `faces/art.html`, Contract 74):* expanded `LAYER_KINDS` (`gradient`), `BLEND_MODES`, `TEXTURE_PRESETS`, `PATTERN_GRIDS` (8 built-in 8×8 templates), `WARP_KINDS` (`bulge`, `pinch`, `swirl`), `DEFAULT_TONE`/`DEFAULT_CURVE`/`TONE_PRESETS`, and `TOOL_CARDS` from 5 to **13** (`art.brush`, `art.pattern`, `art.shape`, `art.pen`, `art.lasso`, `art.gradient`, `art.eraser`, `art.photo`, `art.text`, `art.symmetry`, `art.morph`, `art.redeye`, `art.eyedropper`). Added `stamp`, `bezier`, `gradient`, and `clip`/`clipInvert` items, layer `blend`/`tone`/`warps`/`redeyes`, `animation` frames/FPS/onion skinning, pure pixel/graph helpers (`toneLut`, `applyToneToPixels`, `computeHistogram`), `duplicateLayer`/`flipLayer`, and SVG export for `<linearGradient>`, `<radialGradient>`, cubic `<path d="M ... C ..."/>`, `<clipPath>` (`evenodd` when inverted), and deterministic textures. Canvas-first UI places 9 core tools on a left vertical rail, exports/guides/zoom/niche toggles in a slim top dropdown bar, contextual Tool Options (Pin/Float/Close, paired slider+number inputs, 8×8 editor) outside the collapsed right docks (`Layers` open, `Tone & Color` with live `#toneGraphCanvas`, `Animation`, `History`, `Provenance & Audit`).
  - *Prompt & attribution ledger (`tools/log_prompt.py`, `data/prompt_log.json`, U.51):* zero-dependency stdlib CLI (`add`, `list`, `lineage`, `check`, `sync-citations [--write]`) validating unique `PL-NNNN` IDs, ISO dates, valid `built_on` references, and DAG acyclicity; `sync-citations --write` updates a `promptLedger` summary inside `data/citations.json` without modifying `record.complete`.
- **Release `0.9.4.0` (2026-12-30, additive on Contracts 30, 33, 64, 66, 70, 71, 74 + U.53):**
  - *Art Studio (`core/fdip_art.js`, `faces/art.html`, Contract 74):* added `art.select` (14th `art_tool` card), `kind: "fill"` clipped polygons/ellipses/rects (and masked erase inside lasso), `NIB_KINDS` (`round`, `tapered`, `calligraphy`, `flat`) with per-point `[x, y, pressure]`, `taperStart`/`taperEnd` %, `pressureSensitive`, speed fallback, variable-width ribbon polygons on Canvas & SVG, `8×8`/`16×16` pattern grids (`PAT_RE` 64|256), `"text"` in `LAYER_KINDS` with `FONT_STACKS` (7 offline fonts), `TEXT_WEIGHTS` (5), italic, kerning `-4..24 px`, lineHeight, align, rotation, and outline, plus `itemBounds`, `hitTestItem`, `updateItem`, `removeItem`, `transformItem`, `resizeCanvas`, drag-to-reorder left rail, `#railSplitter`, `#dockSplitter`, resizable floating `#toolOptionsPane`, and `#canvasResizeHandle`.
  - *Unified `Save As…` (`core/fdip_saved.js`, Contract 64):* added `SHELVES`, `saveToComputer()`, and `saveAs({ name, shelf, folder, formats: [{ label, ext, type, make }] })`, honoring `noTrace()`.
  - *Project-wide right-click menus (`core/fdip_menu.js`, Contract 33):* added `universalEntries()` fallback (invoked only when no spot rule matches, preserving existing strict menu arrays) plus menus on Art canvas/layers, Shapes cards/bench, Report field/paper/sheet cells, and Home taskbar/tab tags (with ancestor guards).
  - *Cross-studio clipboard & labeled drops (`core/fdip_things.js`, Contract 30):* added `copy(payload, label)`, `copied()`, and `clearCopied()` (`localStorage["playced_clipboard_v1"]`, `MOST = 400000`). Shapes → Art Studio imports as editable vector shape; Art Studio → Shapes imports as labeled background trace overlay (not cut geometry); Studio → Report imports as linked picture or shape part.
  - *Report typography & full cell sheet (`core/fdip_work.js`, `core/fdip_table.js`, `core/fdip_desk.js`, `faces/reports.html`, Contracts 70–71):* added `FONTS`/`SIZES` on `PLAYCED_WORK` and per-text-part `font`/`kerning` (`-2..8 px`); added `FORMATS`, `ALIGNS`, `colLetter`, `sortRows`, `insertRow`, `duplicateRow`, `moveRow`, `fillDown`, and `toTsv` on `PLAYCED_TABLE`; wired `#sheetFormulaBar`, `A`/`B`/`C` headers, sort, format cycle, row ops, `#sheetFilter`, and `Tab`/`Shift+Tab`/`Arrow`/`Enter` navigation.
  - *Dockable taskbar & balanced tab tags (`core/fdip_house.js`, `faces/home.html`, Contract 66):* added `EDGE_SPOTS` / `edgeAt` in `PLAYCED_HOUSE` and 4-edge docking (`edge-left`/`right`/`top`/`bottom` + legacy `right`) on `#edge`. Added `openTabs` split across `#edgeTabsTop` (`Math.ceil(n/2)`) and `#edgeTabsBottom` (`Math.floor(n/2)`) around `#edgeCore`, narrower-than-sidebar tab tags with `×` close, mute badge, and `edgeTab`/`edgeBar` right-click menus (max 2 live `.pane` elements kept in `#stage`).
