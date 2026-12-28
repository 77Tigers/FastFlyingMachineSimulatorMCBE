# lab-glue: free glue of several segments, and several half-built flyers (review 1.1 and 1.4)

Branch `lab-glue2` (25 December, 13:53 to 15:40). The trial switches are in the commits that start with "WIP" (`LAB=name=value,..`), nothing of that is for merging.

## How it was measured

- *Probe*: one builder starts from a flyer of `gc-crew5.exe` (4000 or 20,000 steps, the 12 known graphs) and tries one squeezer again and again on that same flyer for some CPU seconds; a result may be 3% heavier. "Came": how often there is a result.
  "Won": how much lighter the best result is, in blocks (energy as a power of 1.6), average over the graphs.
- *Alone*: one builder, no team, a fixed CPU time per run, weight per segment; settings are paired by graph and seed.
- *Whole builds*: `bench.py`.

## 1. Glue that is in nobody's way (`loosen`)

Takes 1 to 6 pistons out, lets go of the connecting glue of 2 to 4 segments around the place, puts the pistons back, connects all again (who gets stuck goes first the next time).

- With the estimate of the first round (`ghosts`: the shortest way through everything) it came in only 17%. Not because the glue could not be connected: that worked in 96 to 100% of the cases. The estimate is too heavy: a flyer that only let go of its glue
  counted up to 40% more energy than before, so nearly every piston was "too heavy".
- Now what connected the segments before goes on counting until something better is there (`Builder::old`), and is put back at the end where it still fits. A flyer that only let go weighs the same as before. That gives 52%.
- `replace` comes in 68% and wins 0.141 per second, `loosen` 0.118 to 0.134, depending on how many segments let go (2 to 4, 5 to 7) and on whether the old blocks are put back.
- Alone, with turns taken from `replace` (12 graphs, 4 runs each unless it says otherwise; + is heavier):

| Turns of `loosen` / `replace` | seconds per run | weight per segment |
| --- | --- | --- |
| 24 / 25, estimate not right yet (see above) | 1 | +0.19 +- 0.22 |
| 9 / 40, the same | 1 | +0.13 +- 0.14 |
| 24 / 25 | 2 (2 runs) | +0.90 +- 0.34 |
| 9 / 40 | 1 | +0.01 +- 0.22 |
| 9 / 40, new seeds | 1 | +0.30 +- 0.16 |

  Never lighter, so there were no whole builds with it.
- Why: when a piston cannot go back, it is "too heavy" in 99% of the cases (counted with `misses`), nearly never "no place" or "no room for the glue". A detour around the glue of others would also show up as "too heavy", but then letting go
  should help, and it does not: the pistons are as often too heavy when the glue around them is in nobody's way.
- `untangle`, the same without taking pistons out: 1.0 times what `glue` for one segment wins (0.029 against 0.029), at half as many turns per second.
- Not tried: glue of others that may be pushed aside for a price during the search for a place (as in the routing of circuit boards), and letting go in the *first* tenth of a build, where small graphs start with real glue.

## 2. Several half-built flyers (`beam`)

Takes up to 10 pistons of one segment out and puts them back in a random order, with the 8 lightest half-built flyers kept after every piston, each of which tries 3 places.

| Probe, 3 s per run, from flyers of 20,000 steps | turns per second | came | won | runs with a win |
| --- | --- | --- | --- | --- |
| `replace` | 1545 | 68% | 0.042 | 18 of 36 |
| beam, 8 wide, 3 places | 154 | 38% | 0.061 | 26 of 36 |
| the same, at most 6 pistons | 229 | 51% | 0.065 | 26 of 36 |
| 2 wide, 2 places | 345 | 30% | 0.064 | 23 of 36 |
| 1 wide: no beam, only all pistons of one segment | 648 | 21% | 0.065 | 24 of 36 |

So the width does nothing. What helps in the probe is that all pistons of one segment go out together, and that shows without a beam too.
With glue in nobody's way besides (`be_loose`): 14% instead of 38%, 0.104 instead of 0.222 (from flyers of 4000 steps).

Whole builds against the same executable without switches (it gives the same flyers as `gc-crew5.exe`), 12 known graphs, not corrected for the longer time:

| | steps | seeds | weight per segment | CPU time |
| --- | --- | --- | --- | --- |
| beam 8 wide, 1 turn for 40 of `replace` | 4000 | 1 to 4 (first look) | -0.156 +- 0.177 | x1.055 |
| the same | 4000 | 5 to 12 | +0.142 +- 0.098 | x1.139 |
| the same | 20,000 | 1 to 8 | -0.045 +- 0.096 | x1.100 |
| 1 wide, 4 turns for 33 | 4000 | 5 to 12 | -0.111 +- 0.074 | x1.107 |
| the same | 20,000 | 1 to 8 | -0.053 +- 0.057 | x1.045 |

Twice the time is worth 0.8, so x1.107 is worth 0.12 and x1.045 about 0.05 (that number was measured with short builds, for 20,000 steps it is probably less). At equal time nothing is left of either. The hidden graphs were not tried.
A long change also makes the other builders of a team wait; the builds with the beam took 20 to 80% longer on the clock in the three pairs that were looked at, while other agents were working.

## What follows

- Nothing to merge. `tools` on this branch is that of `builder-lab`; the trial switches are in c4569da8 (`git show c4569da8:tools/src/construct/build/squeeze.rs`).
- A squeezer that wins more in the probe does not have to make builds lighter: the probe asks for the best of a second from one flyer, a build needs many small steps that keep it moving. Whole builds decide.
- The connecting glue may still be a wall in one certain flyer, such as the PL14 core. This says only that these two changes do not make the average build lighter.
