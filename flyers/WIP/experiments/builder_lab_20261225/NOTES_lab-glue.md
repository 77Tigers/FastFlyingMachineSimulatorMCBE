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
- Alone, 2 s per run, half of the turns of `replace` given to it: +0.90 +- 0.34 (24 pairs of runs). Too few runs for the number, but there is no sign of a gain.
- Why: when a piston cannot go back, it is "too heavy" in 99% of the cases (counted with `misses`), nearly never "no place" or "no room for the glue". A detour around the glue of others would also show up as "too heavy", but then letting go
  should help, and it does not: the pistons are as often too heavy when the glue around them is in nobody's way.
- `untangle`, the same without taking pistons out: 1.0 times what `glue` for one segment wins (0.029 against 0.029), at half as many turns per second.
