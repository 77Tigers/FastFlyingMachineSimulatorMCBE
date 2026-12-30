# lab-skip: work that need not be done (2026-12-25)

**Status:** one idea works and has a commit of its own ("cheapest places for a piston first"): same flyers on all 12 graphs, about 4% less work. The rest gave nothing.
Trials are in `skip_trials/`, as patches against `builder-lab` (aaa14aee), each alone: `git checkout aaa14aee -- tools`, then `git apply`. An unchanged exe is a build of aaa14aee.

## Measuring

- `bench.py` twice with the same exe, one after the other, gave times that differ by about 10% per graph while other agents work. `skip_trials/ab.py` runs exes in turns and
  compares processor cycles: the same exe twice gave x1.007 over 5 graphs, single graphs +-2%.
- From 10 segments on `--steps` below half of the usual steps changes nothing (`LEAST` in search.rs), so 4000 and 8000 steps are the same build there.
- What twice the steps bring on the 7 smaller graphs (3 seeds): -0.33, -1.78, -2.78, +0.04, -1.86, +0.11, -1.10, mean about -1.1 per segment. So 10% faster is worth about 0.15, less than the noise of 3 seeds (0.23):
  only changes with the same flyers can be judged by a few runs.

## Where the time of failed tries goes (`probe.patch`, 4000 steps, seed 1, all 12 graphs)

- An insert that fails is cheap: the final "too heavy" ones are 3 to 7% of the time of all inserts, "no place / glue / power / connect" 0 to 16%.
- But 24 to 80% of the time of all changes goes into changes that come to nothing: mostly inserts that worked, before one that failed. With 6 pistons out: the 4th, 5th and 6th insert are where it fails, about a third of all the time.
- Parts of an insert: finding the cheapest place 15 to 51%, placing 16 to 33%, cost maps 14 to 33%, free places 3 to 15%, setup 2 to 11%. Nearly always one placing per insert (1.0 to 1.2).

## Tried

- **Pistons that are still to be put in count where they surely ride** (`sure.patch`; not the same flyers): 3 seeds, 4000 steps: weight -0.005 +- 0.233, time x1.05. No gain seen. A turn counts inserts, so failing earlier gives more
  changes, not less time.
- **Places in the order of what they cost at least, only the very best one looked for at first** (`a3.patch`): same flyers on all 12 graphs, time x0.998 in one run and x0.976 on 6 graphs in another. A third of the places gets prices
  instead of all, but making the order costs as much.
- **The same with a better bound: is a whole set of glue there already, is there power** (`a4.patch`): same flyers on the 6 graphs tried, x1.007, mv4 10% slower. No gain.

## Does the energy half way tell that a change will fail?

41,481 changes of all 12 graphs (6000 steps, seed 3, `sure.patch`): the energy before every insert, compared with the limit and with the flyer before the change.

- Hardly: of the changes with one piston left 76 to 81% work out, whether there is much room or little (59 to 68% with a lot of room, as more was in it). With the 38% of the inserts that go into failing changes there is nothing to
  recognise them by early. 3.9% of the inserts end in a lighter flyer, and going on is mostly worth at least that.
- But once the energy is no lower than before the change, it can hardly become lighter: 0.1% with one piston left, 0.3% with two, 1.1% with three. 10.0% of all inserts are begun there. They only give flyers that weigh the same or more,
  which a search needs too, now and then. Trial `v.patch` (environment variable V: 1 sure riders, 2 stop there, 4 stop there in 3 of 4, 8 do not take out the same pistons of the same flyer again).

## Skips that are nearly always right (`v.patch`, `v2.patch`, `q.py`: 7 graphs below 10 segments, 3000 steps, paired by seed)

| V | what | weight per segment | time |
|---|---|---|---|
| 0, 1.25 times the steps | yardstick, 8 seeds | -0.144 +- 0.115 | x1.14 |
| 1 | pistons still to be put in count where they surely ride, 8 seeds | +0.333 +- 0.192 | x1.00 |
| 2 | stop once the energy is no lower than before the change, 8 seeds | +0.005 +- 0.136 | x1.01 |
| 3 | both, 8 seeds | +0.394 +- 0.203 | x1.05 |
| 8 | never the same pistons of the same flyer twice, 8 seeds | +0.257 +- 0.083 | x1.02 |
| 16 | the segments whose pistons failed most lately go in first, 6 seeds | +0.169 +- 0.188 | x1.02 |
| 32 | the same in half of the changes, 6 seeds | +0.271 +- 0.187 | x1.02 |
| 64 | when a piston fails: once more with that one first, 6 seeds | +0.188 +- 0.163 | x1.04 |

None is lighter. Dropped.

## The commit: cheapest places first

`Builder::cheapest` now first gets a lower bound for every place (what the piston pushes or pulls, and the lightest way to carry it), goes through the places in that order, and stops when the bound is above the last of the best four
places, or above what is allowed. Never wrong: glue and power only add to that sum, the noise only makes a place dearer, and the order does not matter for which four are the best.

`ab.py`, 2 runs per exe in turns, 1500 steps, cycles compared with the unchanged builder; the flyers were the same in every run:

| graph | first time | second time |
|---|---|---|
| five_segments_3p33 | 0.983 | 0.984 |
| loop_of_3_two_at_15 | 0.991 | 0.986 |
| mmwmmw_core_two_chains | 0.941 | 0.948 |
| mv4_six_segments | 0.957 | 0.949 |
| ring8_2p5 | 0.905 | 0.888 |
| seven_segments_30_11 | 0.984 | 0.994 |
| six_segments_333_pl15 | 0.951 | 0.937 |
| wave7_3p75 | 0.983 | 0.974 |
| mean | 0.961 | 0.957 |

The four others, one time with seed 5: loop_of_12 0.924, loop_of_5_and_chain 0.982, mixed_screw 0.981, thirteen_segments 0.953, mean 0.959.

Added to it without any gain: looking for one place first and for four only when needed (`t1.patch` without the order: x1.02 to x1.19 on small graphs; with the order that was `a3`: x0.998), two places first (`a5`: x0.991 where four at once
has x0.961), no prices for glue where the power alone costs too much (x0.955 and x0.957 side by side), a sharper bound (`a4`).

## Counted, not built: fewer or smaller cost maps

- Maps of segments that could only lend power, and that turn out too dear even with one block: 0 to 11% of the time of all maps (8 graphs), so at most about 2% of all work.
- Maps reach 2.9 to 4.7 blocks on average; with the fourth best place known, 2.0 to 3.4 would do. Small maps first and the full ones when needed would be made twice for many pistons: a guess of 2 to 3% at best.

An insert that stops before the boards when even its lightest ride costs too much (`b1.patch`): same flyers, x1.004 over 8 graphs. No gain.

## Next

1. Failing changes are where the work goes, and neither the energy nor the order of the pistons helped. What is left is to need fewer boards per insert: keep the free places and maps of segments that did not change between the inserts of one
   change (that is for `lab-inner`).
2. Better use of what a failed change knows: its first pistons did fit. Not tried: put only the failing piston and one neighbour elsewhere, instead of giving up all of it.
