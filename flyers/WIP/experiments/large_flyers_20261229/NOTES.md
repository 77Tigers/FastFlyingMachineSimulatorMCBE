# Why does the builder struggle with large flyers? (2026-12-29)
Test object: a graph with 39 segments at 3.33 bps for which a flyer of level 15.0 exists (`few3_2/flyers/5_179848588982.flyer` of the special front), while builds from nothing end at 16.0 to 17.5. Steps are 12,000 per 10 segments, one builder, if nothing else is said. Logs in `out/` (not in git).

**1. Where (`where.py`).** 15 builds from nothing (13 more were cut off by a time limit). The heavy segments are not spread: segment 0 is above PL16 in 13, segment 1 in 11, the back in 10; 17 of the 39 never. So it is not bad luck that adds up with the size.

**2. The back first, then the chains (`stages.py`): much worse.** 20.0 against 16.9 (middle of 12 and 14 builds). The cut graph with 14 segments is heavier by itself (17.5 to 18.7), as what stays has to make the moves of what went. That says something about this way of cutting only.

**3. Heat (`heat.py`): not it.** A change may make the whole flyer 10% dearer at the start, whatever its size, so I expected large ones to be shaken too hard. Middle of 12 builds:

| segments | 0.025 | 0.05 | 0.1 (now) | 0.2 | 0.4 |
|---|---|---|---|---|---|
| 19 | 15.67 | 15.67 | 15.67 | 15.8 | 15.8 |
| 22 | 15.67 | 15.67 | 15.5 | 15.67 | 15.8 |
| 28 | 15.5 | 15.75 | 15.5 | | |
| 39 | 16.83 | 16.67 | 16.89 | 16.8 | 17.0 |

**4. More work at the back (`back_only.py`, asked by the user): no difference.** 20,000 more steps on each of the 15 finished builds, 3 times, everywhere or only up to 4 pushes from the back with the rest `fixed`: the middle gain is 0 both times, the best 1.0 and 0.75. (4 of the 15 cannot be gone on from with `fixed`; not looked into.) The builder already chooses its place by the price of the segments, so the back has most of the work. Once built, it is stuck.

**5. Longer chains in front (`longer.py`, asked by the user): they only bring steps.** The PL14 record (21 segments) with chain ends up to 8 longer. Our searches give steps per segment, and most of them go to the back. PL15 or lower:

| | 21 segments | 37 segments |
|---|---|---|
| steps of 21 segments | 3 of 10 | 2 of 10 |
| steps in proportion | 3 of 10 | 7 of 10 |
| both the steps of 37 | **13 of 28** | **12 of 28** |

The lightest are at 14.67 both times. Too short does hurt: with 15 segments 1 of 20. For the 19-segment flyer with the odd back the length does nothing from 13 to 35 segments, with either number of steps. Tested on two graphs.

**6. Is the back crowded? (`crowd.py`, idea of the user.)** Segments might not get out of each other's way. In 63 different builds of the 39 segments, at the tick at which the file begins: of the places right beside the back and the segments that it pushes, blocks of segments that have nothing to do with them take 0% (middle), and 0.9% within two steps; partners (whoever pushes or pulls them) take 13% and 16%. That has no rank correlation with the load of the back (-0.07 and 0.00). The good flyer is not emptier there but denser: partners 16% and 18%. So strangers do not block the back. Not excluded: that its partners are in each other's way.
Further in front (4 or more pushes from the back) the crowd does go with a higher PL (+0.35 within one step, +0.45 within two), but not with the load of those segments themselves (+0.06, +0.18). So flyers whose chains lie close together end heavier; why is open, and it may be a sign of a bad layout and not its cause.
Of the changes that fail, nearly all are too heavy; no room is 0.1 to 0.2 per 100 steps (21 of 22,800 with 19 segments, 71 and 75 of 46,800 with 39).

**7. Growing like a crystal (`crystal.py`, idea of the user): no gain.** The back first, with those that move it there but moved from outside, so that nobody has to do the work of a missing one (as in 2); then more segments at a time become real, everything stays free. The same 46,800 steps, 10 builds each: at once 17.0 (lightest 16.0), 4 segments at a time 17.0 (16.67), 13 at a time 18.67 (16.91).

**8. The back is hard by itself (`seed_only.py`).** Only the segments closest to the back, their movers outside, 14 builds:

| real segments | in the good flyer | 10,000 steps | 40,000 or 47,000 steps |
|---|---|---|---|
| 7 | 15.0 | 16.0 (lightest 15.0) | 15.5 (14.67), 6 of 14 at 15.0 or less |
| 14 | 15.0 | 17.0 (16.0) | 16.75 (15.83), none at 15.0 |

With all the steps of the 39 segments, the 14 alone still do not get as light as they are in the good flyer. So **most of the gap is not about large flyers but about this back**: 14 segments with many partners.

**9. A good seed is not enough (`pick.py`).** The crystal of 7 grew every seed, good or bad. So: the lightest pieces of 7 segments (14.67, 14.8) and a middle one (15.5) go on to 14 segments, 20,000 steps, 14 builds each. Old ones free: lightest 16.0, 15.8 and 16.0, so where they began makes no difference. Old ones `fixed`: 22 at best (from 14.8 and 15.5; from 14.67 nothing was found). So the next 7 do not fit around a back that became light without them.

**10. Is slack shared out badly, or are there too many blocks? (question of the user; from the logs of 1 and 3, 63 builds)** Loads of the 14 segments closest to the back, all added up (only to answer this question, not a score): the good flyer 204, the builds 209 to 231, the middle one 219. At PL15 there is room for 210. So the good flyer has only 6 blocks of slack, and a usual build carries about 15 blocks more than it: sharing alone cannot repair that. The middle build has 13 blocks above 15 and only 4 free places below it.

**11. Below the next push limit nearly everything counts the same (`floor.py`, `floor.patch`, idea of the user and me): looked good on two graphs, does not hold in general (12), so it is not in the builder.** In each of the 8 rounds blocks up to a floor cost only a part of their price; the floor goes down with the PL of the flyer. "2, 0.1": two blocks under the next push limit, a tenth of the price. A price part of 1 gives exactly the builds of the builder as it is.

| | the 14 of the back, seeds 0-27 | the same, seeds 28-97 | PL14 record from nothing, 21 segments, 28 builds |
|---|---|---|---|
| builds that count | PL16 | PL16 | PL15 or lower |
| as it is | 0 of 28 | 1 of 70 | 8 (one at PL14, 13.91) |
| 2, 0.1 | 2 | 6 of 70 | 17 |
| 1, 0.1 | 0 | 2 of 70 | 15 (lightest 14.0) |
| 0, 0.1 | 1 | | |
| 0, 0.3 | 0 | | |
| 0, 0 (really all the same) | 0, middle 18.0 instead of 16.9 | | |

Really the same is much worse: below the floor the builder then does not see which way is lighter. The middle build hardly changes (16.83 both, 15.0 and 14.89), good ones come more often. 2, 0.1 was picked after the first column, so only the other two count as a test; two graphs, chance not excluded. 56 more builds of the 21 segments (seeds 28-83): 14 and 21, so the first 28 were partly luck; PL14 came once in 84 builds as it is. With the floor only where the builder picks its place 17, only in where pieces go and what is accepted 21. On the 14 of the back, 98 builds each: 1 as it is, 8 with all of it, 1 and 1 with the parts.

**12. The goal: the graph alone gives the flyer back (`rebuild.py`; the user: "each graph should be enough to reconstruct the flyer").** The 3 lightest flyers of the bank per speed, 23 in all, from nothing with 8 builders and half of the usual steps, 6 times. **The PL of the bank came back in 33 of 138 builds, for 7 of 23 graphs; with the floor (2, 0.1) in 32, also 7 graphs.** Level with the floor -0.07 +- 0.10, 10 lighter, 8 heavier: no gain.

- Up to 2.73 bps every graph with at most 8 segments comes back (one of them in 4 of 6), 23 segments at 2.5 bps does not (6.80 against 5.94).
- At 3 bps 1 of 3 graphs comes back; from 3.08 bps on only 1 of 14 (`nk_lat_n7`, 36 segments). The gaps there are 1 to 4.
- The floor followed the flyer, in whole blocks and at most 7 times (once per round, none in the first): 3 under the PL that the flyer has then. A floor that starts high and comes down slowly by a plan of its own is not tested.
- Size is not what decides: `wave7_3p75` has 7 segments and is 1.25 away, `ring13_40_13` 13 segments and 3.9, `loop_of_9_and_chain_389` 14 segments and 3.0. These are small and quick to build, so good for finding out what the builder cannot do. `graph-construct read` takes all three as a whole, so the builder can go on from them: they have nothing that it does not know.

**13. Why do small fast flyers not come back? (first look)** `graph-construct parts`, summed over all segments: the flyer of the bank and three builds as the command does them without `--steps` (a series, see 14; 12 had single builds of half the usual steps).

| | glue for pistons and power | connecting glue | power | pistons | PL |
|---|---|---|---|---|---|
| ring13_40_13, bank | 68 | **22** | 33 | 61 | 18 |
| builds | 78, 80, 83 | **52, 43, 62** | 33, 36, 35 | 61, 60, 63 | 19, 20, 21 |
| wave7_3p75, bank | 57 | **26** | 20 | 47 | 23 |
| builds | 57, 61, 61 | **39, 38, 34** | 20, 22, 24 | 47, 47, 48 | 24, 28, 27 |
| loop_of_9_and_chain_389, bank | 138 | **52** | 48 | 104 | 27 |
| builds | 140, 141, 144 | **67, 73, 85** | 54, 57, 51 | 104, 105, 104 | 28, 29, 30 |

- Pistons and power are about the same. The weight is glue that only connects: the pieces of a segment lie too far apart.
- It is luck to a good part: 60 builds of `wave7` give PL23 8 times, 24 26 times, up to 28 5 times. The flyers of the bank are the lightest of very many builds, so a usual build has to be heavier. With 6 builds of half the steps 12 is hard on them. **With 4 times the usual steps `wave7` is at PL23 in 18 of 24 builds and never above 24.** Its PL23 flyers have many different outlines (12 to 14 long, 5 to 10 wide), so there is not one right shape.
- Loops (idea of the user): in 12 the middle gap is 0.9 to 3.9 for the 9 graphs with nothing but push loops at the back, and 0.9 to 2.9 for the 9 graphs with a pulled back from 3 bps on or with 23 segments. At 3.57 bps the loop of 6 is closer (1.4) than the two pulled backs (2.3, 2.9). A loop of 36 is only 0.85 away. So the length of the loop does not explain it.

**14. One long build against the series of short ones (`one_long.py`): better on these four graphs, which I had picked because they came out badly; not in general, see 15.** Without `--steps` the command does what the page does (`Search` in `build/search.rs`): a new build, one that goes on, a new one, ..., every pair twice as long, until 3 times what the lowest PL took. Against single builds of so many times the usual steps, 8 builders, two at a time; middle seconds, middle level, PLs:

| | series | 1x | 2x | 4x |
|---|---|---|---|---|
| wave7 (20 seeds) | 4.1 s, 23.50, PL23 in 4, up to 28 | 2.2 s, 23.25, 2 | **4.2 s, 22.92, 10, none above 24** | 7.4 s, 22.71, 16 |
| loop of 9 (6) | 7.6 s, 28.75 | 3.0 s, 28.33 | **5.5 s, 28.00** | |
| ring13 (6) | 38.8 s, 19.62 | 17.7 s, 19.83 | **25.4 s, 18.75** | |
| PL14 graph, 21 segments (6) | 7.8 s, 15.50 | 3.3 s, 15.00 | **6.0 s, 14.94** | |

On all four the single build of 2x is lighter than the series, in about the same time or less. On three of four so is 1x, in half the time. The searches (`breed.py`) are not touched by this, they give steps. Also with 4x: ring13 at PL18 in 1 of 6, the loop of 9 (5.7x) at PL27 in 1 of 6. Only 6 seeds for three of the graphs. What the series is good for: a first flyer at once, and it stops by itself. Next: a series that keeps that and loses less, over many graphs (`race`). `slow.patch` is the floor that comes down by a plan (`SLOW=HIGH,END,LOW`), see 15.

**15. The same over 48 graphs (`series.py`, `same_steps.py`; the 3 lightest of the bank per speed and 25 test graphs, 3 seeds, difference of the middle levels, lower is lighter).**

| | all | 10 segments or more (20) | fewer (28) |
|---|---|---|---|
| only new builds, each 4 times the last, against the series | -0.05 +- 0.08 | | |
| only new builds, each 2 times the last, against the series | -0.03 +- 0.06 | | |
| one build with the steps that the series counted | +0.12 +- 0.08 | +0.48 +- 0.12 | -0.13 +- 0.08 |
| one build with steps for the seconds of the series | **-0.03 +- 0.06** | +0.07 +- 0.08 | -0.11 +- 0.07 |
| slow floor 0, -6, 0.1 against one build | +0.11 +- 0.05 | +0.17 +- 0.10 | +0.07 +- 0.05 |
| slow floor -2, -10, 0.3 against one build | +0.06 +- 0.06 | +0.15 +- 0.13 | -0.01 +- 0.02 |

- **One build and the series are equally light**; the one build took 399 s for all, the series 659 s (the steps were set by an estimate, so it was not quite equal time). But nobody knows beforehand how long the one build has to be, the series stops by itself. Not a reason to change the page.
- **The slow floor (idea of the user) does not help**, with these two plans.
- **The search counts its work wrongly for 10 segments or more:** a new build from a layout of points always gets at least half of the usual steps (`LEAST` in `build/search.rs`), but `Search` counts what it asked for (from 1/64 on). So the series takes 3.8 times as long per counted step there (1.0 for smaller ones), and `patience` means something else.
- **A series that begins at half of the usual steps, so that nearly nothing is counted wrongly (`SERIES=0.5,2,1`), 20 graphs with 10 segments or more, 3 seeds:** at the end -0.18 +- 0.09, 10 lighter, 2 heavier, in about the same time (179 s against 197 s, middle seconds per graph); after 2 s +0.09 +- 0.07, after 4 s -0.17 +- 0.07. Promising; to be done again with new seeds before it goes into the builder and the page.

**16. What does the best of 8 bring? (`eight.py`, question of the user)** The usual steps S for 11 graphs with 7 to 44 segments, 4 times each. `swap`: 8 builders, after every round the worse half goes on from the better flyers (as it is; from 16 segments on only 2 teams of 4). `apart`: 8 builds with S/8 each, the lightest counts. `one`: a single builder with all of S. Against `swap`: **`apart` +0.54 +- 0.12, 10 heavier, none lighter; `one` -0.02 +- 0.06.** So picking the best of 8 separate ones is much worse than one flyer that gets all the work, and swapping makes 8 builders as good as that one, in about an eighth of the time.

**17. More threads on one flyer, and a ceiling for the price (`kinds_env.py` with `slow.patch`, ideas of the user).** 9 graphs from 7 to 44 segments, 2 or 3 seeds, the usual steps with 8 builders; against the builder as it is (up to 4 on one flyer from 16 segments on):

| | level | lighter, heavier | time |
|---|---|---|---|
| every builder its own flyer | +0.33 +- 0.24 | 2, 6 | 0.9 times |
| all 8 on one flyer from 20 segments on | +0.04 +- 0.12 | 3, 3 | 1.14 times |
| ceiling 1 block under the heaviest: from there on a block costs always the same | +0.50 +- 0.11 | 0, 8 | |
| ceiling 3 blocks under it | +0.81 +- 0.17 | 0, 9 | |

So 4 on one flyer is a good choice, and it is right that the price makes so much of the heavy segments: the less it does, the heavier the flyers.

**What this means.** Neither heat, nor the share of the work, nor the length of the chains, nor strangers in the way explain the gap. The hard part is a back of about 14 segments, and it is as hard without the rest. That makes a small test object, a build of 10 to 20 seconds, for changes of the builder. The 15.0 flyer was not built from nothing, but by going on from the blocks of flyers with other graphs. Not tested yet: more starts, each short, and only the best go on; a change that pushes others out of the way in a chain. Everything here is from one graph with 39 segments.
