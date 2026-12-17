# PlayCED - An FDIP Engine: Known issues

Open problems only. Each has a number that never gets reused. When one is fixed, delete it here and write
`Fixes KI-n` in the [changelog](CHANGELOG.md). Wishes and new features go in the [roadmap](ROADMAP.md).

## Bugs
- **KI-6** The installed gravity term changes default QUBO energies.
- **KI-7** The sandbox's mock `verify` always passes, and "Disable" in version history does nothing.

- **KI-8** "Series & Blueprints" saves its own file that it also calls a Blueprint, different from the engine's checked one.

## Limits
- **KI-2** For 2 to 9 equal circles, Fit's radius is up to about 14% above the proven optimum.
- **KI-3** The theoretical-minimum ring is a rough estimate at small counts.
- **KI-4** The backup engine (`?engine=v1`) has no Fill, Fit or Blueprint, and clumps after the gap fill, which can leave gaps.

## Cleanup
- **KI-5** The old Python sweep is still in the launcher, though nothing in its page uses it.
