# PlayCED - An FDIP Engine: Known issues

Open problems only. Each has a number that never gets reused. When one is fixed, delete it here and write
`Fixes KI-n` in the [changelog](CHANGELOG.md). Wishes and new features go in the [roadmap](ROADMAP.md).

## Bugs
- **KI-1** Stopping a sweep partway leaves the previous run's Blueprint in place. Seen with 55 units on screen and a record of 1889 from the run before.
- **KI-6** The installed gravity term changes default QUBO energies.
- **KI-7** The sandbox's mock `verify` always passes, and "Disable" in version history does nothing.

## Limits
- **KI-2** For 2 to 9 equal circles, Fit's radius is up to about 14% above the proven optimum.
- **KI-3** The theoretical-minimum ring is a rough estimate at small counts.
- **KI-4** The backup engine (`?engine=v1`) has no Fill, Fit or Blueprint, and clumps after the gap fill, which can leave gaps.

## Cleanup
- **KI-5** The old Python sweep is still in the launcher, though nothing in its page uses it.
