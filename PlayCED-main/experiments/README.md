# Experiments

<!-- Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later -->

Work in progress that no PlayCED app uses. Interfaces here can change without notice, and the pieces have no Act cards yet.

| Path | What it does |
|---|---|
| `shielding/exposure.js` | Exact open angle from a point, and exact worst straight-line gap through a layout of discs |
| `shielding/rank_formulas.js` | Compares four spiral formulas by that gap |
| `shielding/qubo_shadow.js` | Picks k discs to block the most angle, as a QUBO, against greedy and exact answers |
| [`systems/`](systems/README.md) | Looks at very different mathematical systems on their own terms, then at what relates them |
| `qubo_ref/qubo_ref.py` | Small offline QUBO solver to check other solvers against. It reads the output of `compileQUBO` unchanged |

**The shielding files are a toy geometric model, not a shielding prediction.** Discs are fully opaque and rays are straight lines.

`exposure.js` counts operations before the slow part of the exact calculation. Above 180 million it warns; above 1.8 billion
it refuses. Both limits can be changed with `warnOperations` and `maxOperations`. The count does not depend on the computer; the time does.
