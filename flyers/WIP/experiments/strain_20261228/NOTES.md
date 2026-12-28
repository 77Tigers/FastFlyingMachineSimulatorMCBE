# Strain: where does it help? (2026-12-28)

Asked by the user: is the finding of 27 December (links that pull a graph apart predict its PL) applied everywhere it could be? It was not, so here it is tested on all builds that we have and put where it helps.

**What it is.** Every piston wants its two segments at a certain distance. The best places for all of them together leave something over: the strain, squared blocks, per arrow (`strain` in `tools/src/construct/estimate.rs`). Now it uses the exact distances of the pistons that the estimate chose; the first version (`strain.py`) took 2.5 blocks between the middles for all. The new one is better on every set (`old.py`).

## How well does it predict?
Each time tested on speeds or logs that it was not fitted on. Error in PL.

| | without strain | with |
| --- | --- | --- |
| **changes of one graph**, 2,855 children of evolve.py, N3 and N4: correlation with how much heavier the child is than its parent (`child.py`) | 0.40 (level of the estimate) | **0.72** |
| the best fifth of those children is heavier by | 1.10 | **0.40** |
| the same, 4,561 children of breed.py, N3 to N5: correlation | 0.22 | **0.50** |
| graphs of all kinds from 40 logs, 6,517 graphs, a constant for each log (`fit.py`) | 0.97 | 0.92 |
| random graphs at six speeds, one constant (`fit.py`) | 2.28 | 2.35 |
| the usual PL that the page shows, 508 graphs (`page.py`) | 1.55 | 1.58 |

- So the error of 0.84 -> 0.59 of 27 December holds for sets of relatives, not in general.
- **Strain tells changes of a graph apart, not which PL a graph gets.** So `Estimate::expected` (the `?` on the page) stays as it is.

## But does it choose well? A first form did not
A good correlation in old logs is not a good choice. `choose.py` does one step of `breed.py` the old way (4 new graphs, the least level of the estimate) and the new way from the same parent and builds both (12,000 steps, same seed).
First form, half of the heaviest two partners + strain: children N2 -0.57 +- 0.25, N3 -0.19 +- 0.05, N5 -0.61 +- 0.28, but **N4 +0.23 +- 0.10**.
So whole sets were built: 12 random children of each of 110 light graphs, and 12 designs of each of 50 sizes, 1,920 builds (`sets.py`), and every rule may choose from them (`rules.py`). How much lighter than the middle of its set is what it picks:

| rule | N4 | N3 | N5 | designs N4 | designs N3 |
| --- | --- | --- | --- | --- | --- |
| the lightest itself (not known before) | 1.51 | 0.77 | 2.60 | 1.60 | 1.14 |
| level of the estimate (before) | 1.20 | 0.39 | 1.28 | 0.61 | 0.67 |
| first form | 0.89 | 0.49 | 1.26 | 0.94 | 0.74 |
| only strain | -0.18 | 0.36 | 0.40 | | |
| all segments, base 1.6 to 3 | 1.22 to 1.25 | 0.45 to 0.51 | 1.59 to 1.75 | 0.83 to 1.01 | 0.77 to 0.80 |
| the same + half the strain, base 3 | 1.19 | 0.54 | 1.64 | 0.92 | 0.79 |

- **What was really missing is that all heavy segments count, not only the heaviest.** Strain adds little here (0.02 to 0.04, less than the errors of about 0.1). In the logs of `breed.py` and `evolve.py` it does add: the best fifth of the children is 0.30 and 0.80 heavier than the parent with base 3 alone, 0.12 and 0.36 with strain, 0.48 and 1.10 by the level.
- Base 3, as light segments then hardly count and a longer ladder is no disadvantage. 1.6 to 3 are equally good within the errors.

**`Estimate::burden`** = log3 of the sum of 3^load + half the strain. On parents that nothing was chosen with (`SEED=29`), new - old:

| | N2 | N3 | N4 | N5 |
| --- | --- | --- | --- | --- |
| children | -0.50 +- 0.09 | -0.26 +- 0.06 | -0.16 +- 0.09 | -1.15 +- 0.26 |
| designs | -0.06 +- 0.02 | +0.03 +- 0.04 | +0.03 +- 0.12 | -0.41 +- 0.14 |

This is with all graphs that can be asked about in a quarter of the time of the build (about 0.5 s) in place of 4.

## Applied
- `tools/breed.py`: chooses by burden, for a quarter of the build's time (`THINK`).
- `viewer/graph/suggest.js` and the list on the page: between changes with the same PL the burden decides (before: how many are that heavy, then a sum). On 44 flyers, 3 suggestions built for each, 6 got lighter with the old order and 6 with the new one (`page_test.sh`): **no gain**, kept only because one number in one place is simpler.
- `tools/graph_suggest.mjs` was broken: it read `move` lines that `graph-construct` does not print any more. Repaired.
- `whole_20261227/strain.py` now asks the estimate; the formula exists once.

## Tested and left out
- **Which PL a graph gets** (`expected`, the `?`): 1.58 with strain, 1.55 without.
- **Which timing**, when several give the same PL: the one with the least strain (`timing.py`). Of 780 graphs only 40 get another timing at all, 36 of them were always built: +0.05 +- 0.17 PL. The first 72 graphs said the same (5 others, +0.23 +- 1.19).
- **What the score expects of a child** (`score.py`, 2,544 children from 15 logs, every log with the slope of the others): beginning with the burden the first build is known better, off by 0.42 PL in place of 0.51. But after that first build it says nothing more (second build: 0.288 before, 0.287 after, +- 0.002). `next_step.py` chooses between graphs that were built and children that do not exist yet, so there is no moment where it could use it.
