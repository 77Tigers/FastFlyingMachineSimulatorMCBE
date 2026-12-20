# A faster, smarter builder (2026-12-19, branch builder-speed)

The user's three points: choose squeezers by what they bring; converge much faster (without only making the code faster); a graph of 24 segments that the
builder turns into a knot ([graph](torus24_graph.json), [timing](race/torus24.txt): 4 rings of 6 segments, 3.33 bps, estimate PL24).

**Status:** the search starts tiny, doubles and stops by itself ([below](#time-to-a-known-pl-the-test-for-everything-from-here)), in the builder and on the page. The steps themselves are hardly
cheaper yet. Trials that were not kept are in `trials.patch` (switches by environment variables, against `tools/src/construct`).

## The 24-segment graph today

- Usual build: PL 26, 28, 30, 33 and with other random numbers 26, 28, 30, 31. Mean 29, spread 2.3, so a mean of 4 builds is only good to +-1.2.
- 400,000 steps instead of 29,400 (61 s): PL24 with each of 3 seeds, the same as the estimate. So the graph is fine, the search is too slow.
- A build takes 6.5 to 14 s, depending on what else the computer does; the rule says estimate + 1 s, which is about 3 to 4 s here. The starts alone take 4 s or more: every builder makes 5 starts, they get stuck again and
  again ("no room"), and the result weighs 55 to 68 per segment.
- **The knot is real and can be measured:** how far apart the segments of an arrow lie, in lanes (mean). It is 1.2 to 2.4 in the light flyers in the bank, 3.9 in the PL24 flyer, 5.4 in the PL33 one. Six usual builds, weight and
  distance: 31.1 and 3.63, 31.1 and 3.65, 32.3 and 3.70, 32.3 and 3.71, 34.0 and 4.79, 35.2 and 5.00. All starts are at 4.5 to 6.5, so every build begins as a knot.

## Which squeezer when

Gain per second of each kind of step, usual build (`model.py` reads the rows):

| graph | when | 1-2 pistons out | 3-4 | 5-6 | share | glue |
|---|---|---|---|---|---|---|
| 24 segments | first 3 rounds | 5.2 | 3.8 | 3.0 | 3.6 | 15.6 |
| 24 segments | last 3 rounds | 2.0 | 1.6 | 0.6 | 1.6 | 6.6 |
| records_helpers_333 | first 3 | 31 | 25 | 12 | 18 | 80 |
| records_helpers_333 | last 3 | 3.2 | 2.7 | 0.9 | 0.8 | 10 |
| hexagon_25 | last 3 | 8.0 | 4.8 | 2.1 | 8.5 | 7.7 |
| triangle_333 | last 3 | 3.4 | 2.0 | 0.2 | 1.4 | 0 |
| hexagon_skip_333 | last 3 | 0.16 | 0.07 | 0.10 | 0 | 0 |

- Taking out 5 or 6 pistons is a third of the turns and nearly half of the time, and brings the least per second everywhere.
- Trying the very same thing in the very same surroundings again: 1 to 13% of the turns, and then it hardly ever helps (0 to 4% lighter instead of 4 to 27%).
- hexagon_skip_333 stands still for the last three rounds (3 of 8), at PL24, while PL21 exists. More steps from there are wasted.
- **A model hardly helps.** From 150,000 tries of 8 graphs: how many pistons are taken out and the round say nearly all there is to know about the odds (AUC 0.67 to 0.77). What the taken
  pistons free in blocks or energy adds nothing, with a linear model or with trees, tested on graphs the model had not seen. The half of the time that such a model likes best holds 54 to 66% of the
  gains, where 50% would be luck.
- Tried: each kind of step gets turns by what it brought per unit of work lately (a bandit, `SMART`). Weight with it and without, 6 graphs, 4 or 6 seeds: 33.63 / 33.16, 27.07 / 27.65, 28.37 / 28.28,
  17.25 / 17.19, 21.97 / 22.19, 26.31 / 26.41. So no lighter, and hardly faster (24 segments: 6.3 s instead of about 7 s).

## Convergence

- **After a usual build, single segments are far from done.** In the PL33 flyer one segment at a time got 1500 steps of its own (1 to 2.5 s on one core; `focus`): 19 of 24 get lighter, 2.1 blocks on
  average and 9 at most, and the others together nearly always lighter too. In the PL24 flyer (long build) it is 0.75 on average.
- **Small graphs are nearly instant**, mean PL of 4 builds:

  | steps | triangle_333 (3) | hexagon_25 (6) | hexagon_skip_333 (6) | records_helpers_333 (5) | human12 (13) |
  |---|---|---|---|---|---|
  | 1000 | 19.25, 0.09 s | 10.25, 0.05 s | 29.25, 0.2 s | 29.75, 0.1 s | 20, 0.4 s |
  | 8000 | 17.75, 0.2 s | 10.25, 0.2 s | 26.25, 0.5 s | 27.5, 0.3 s | 15.5, 1.4 s |
  | 64000 | 17.5, 1.1 s | 10, 1.3 s | 24, 2.4 s | 26.25, 1.8 s | 13.25, 4.4 s |

  If a large graph could be done piece by piece, 24 segments would cost a few times that, not 60 s.
- So the steps are spread too thin: a segment is left when it is heavy enough to matter but not done, and then everything around it is built on an unfinished one.
- Where the time goes (24 segments): 33% cost maps, 24% free places, 17% placing; both maps are made anew for the whole surroundings at every single piston, though one place changed.

## The knot

Tried for the starts, 4 seeds each, mean PL and weight (usual: 29.25 and 28.75, 33.9 and 33.2):

| start | PL | weight |
|---|---|---|
| places for all segments first (x from the timing, lanes by springs), pistons drawn there | 30.75, 30.25, 32 | 35.7, 34.5, 36.6 |
| the same with the places of the PL24 flyer | 28.5, 28 | 33.0, 32.6 |
| one segment at a time, tidied up before the next (150 steps each) | 27.75, with other steps 29.75 | 32.2, 33.3 |
| partners never of the same material | 29 | 33.7 |

- None is better by more than the noise. Even the places of the good flyer do not bring it back in the usual time, so knowing where the segments go is not enough: the pieces must be finished as well.
- **Symmetry is never found in larger graphs.** Half of the builders look for a flyer that is its own image, but they guess the image of every segment at random. This graph is the same three columns further, and with
  8 segments per word the guess is never right. Following the arrows from one guess finds it at once (`SYM`). Most of the starts then fail at the first piston, because its image is put at a random distance; more tries help.
  With both, 4 seeds: PL28 four times, weight 33.6. So less luck, but no lighter. (From a layout of points it is far better: point_layout/NOTES.md, section 7.)
- **The page does worse than one long build**: it goes on from its first quick flyer and never starts anew. Its rounds, run natively: PL41 after 7 s, 32 after 13 s, 27 after 83 s and then nothing for two more rounds, with
  about 740,000 steps in all. One build of 400,000 steps: PL24 in 61 s, 3 seeds of 3. (One run of the rounds only.)

## The goal is speed, not PL (user, 2026-12-19): the same PL with 100x less work

- **Stage:** gain per time compared with the average of the whole build (8 graphs, `order.py`): first two rounds glue 5.0, 1-4 pistons out 2.1 to 2.5, 5-6 out 1.5; last two rounds 0.28, 0.17 to 0.26, 0.11. So the ranking hardly
  changes; only the lead of glue does (2x early, next to nothing late).
- **Order:** chance of a gain after a certain squeezer, compared with the usual chance in that round: mostly 0.9 to 1.1 (error 0.05 to 0.1). One piston after one piston 0.71 +- 0.07; one or two pistons after six 1.25 +- 0.09 and 1.14 +- 0.06.
- **Steps per segment are about the same for small and large graphs** at 3.33 bps: 400,000 for 24 segments (17,000 each), 64,000 for hexagon_skip_333 (11,000 each). But a step costs 4 times as much with 24 (1.2 and 0.3 ms of
  one core). So doing a large graph in pieces makes steps cheaper, not fewer; fewer steps need something else, such as ready-made pieces.
- **Do shapes come back?** 1401 segments of 4 or more blocks, from the 128 smallest readable bank flyers; turns, mirrors and shifts count as the same. Glue and power only: 526 kinds, 28% of the segments have a shape that another flyer has
  too, 52% repeat one of their own flyer. With the pistons around them: 1096 kinds, 16% and 14%.
- The graph is 4 rings of 6 behind each other. In the PL24 flyer the first three rings do lie behind each other (2.2 lanes from a segment to the one in front of it), the fourth does not (4.2).

## Time to a known PL: the test for everything from here

`graph-construct race targets.txt FILE..`: how long until a flyer has the PL that a usual build gets (middle of 5; `targets.txt`, 29 graphs; timings of bank flyers in `race/`). The time is until the
first flyer with that PL is there.

- **Most of the old time was waste on small graphs.** Builds anew with 1/64 of the usual steps, then twice as many each time: 13 of the 20 graphs with up to 6 segments have the PL of a usual build after
  0.02 to 0.2 s, while a usual build takes 1 to 1.5 s.
- **A build from scratch is a lottery with the same odds per step at any length** (500 to 8000 steps per builder; pentagon_3, n3_five_body, triangle_333 ..: CPU seconds per hit differ less than 2x). So long builds
  are not better than many short ones on graphs of up to 6 segments, and it hardly matters how the steps are divided.
- **Going on from the lightest flyer every second round:** 1.3x fewer steps than always anew (9 graphs, 8 seeds). Factor 1.5 or 3 between rounds instead of 2: the same within the noise (15%).
- **When to stop:** 3 times the work that the lowest PL took, at least 1/4 of the usual steps. 20 small graphs, 3 seeds: the PL of a usual build or lower in 56 of 60, 0.4 s in all on average. Without the least amount it is 0.16 s and
  51 of 60. With 6 times instead of 3, four_push_ring took 5 s instead of 0.7 for the same PL. Every lighter segment must not count, only the PL: human12 then went on for 45 s at the same PL, now 6 s.
- **Knobs of the search do not matter much** (CPU seconds per hit, 5 graphs, 400 to 500 builds per setting, error 8%): heat 0.25, 0.5, 1; 1 to 4 places per piston; 2, 5 or 12 steps per turn; 2, 5 or 10 starts: all
  within 15%, except heat 0.12 (0.75x).
- **How many pistons to take out matters: 1 to 6 is best.** Only 1 or 2 takes twice the steps to the same PL, up to 3 or up to 9 about 1.4x, though large ones bring less per second in the table above. Gain per second is not the goal: the
  large changes get a flyer out of where it is stuck. So squeezers must be judged by the time to a PL.
- An eighth to a third of the builders that look for a symmetric flyer get stuck 5 to 10 PL too heavy (pentagon_3, triangle_333, pull_twice_mmwmmw). The materials (slime or honey) that a build starts with make no difference there.
- **Cheaper steps that did not work:** other segments may only lend power from 2 blocks away; joining pieces nearby first; looking 1, 2 or 3 blocks far before 6; boards of their own for every segment (1.3x slower). In a graph of 24
  segments, at a start, nearly all time goes to spreading 6 blocks around 20 segments that could lend power, and a third of the pistons finds no place, which costs most (2 ms each).

## After a success, go on next to it? No (user's question, 2026-12-20)

A turn is 5 changes around one place, mostly near a heavy segment, and then comes another place. 48 builds anew each of light_screw_19, torus24 and nineteen_segments; after every turn that made the flyer lighter, the next one was at random
one of three. Gain per second (logarithm of the energy), in the rounds 0, 1, 2 and 4:

| next turn | light_screw_19 | torus24 | nineteen_segments |
|---|---|---|---|
| usual place | 57, 38, 13, 5.1 | 59, 9.8, 4.1, 1.7 | 56, 43, 11, 4.9 |
| the same place | 20, 19, 9.6, 5.2 | 30, 5.5, 2.3, 1.3 | 28, 23, 7.7, 3.9 |
| a piston of a segment next to it | 22, 20, 10, 4.7 | 38, 6.4, 3.1, 1.9 | 31, 21, 7.9, 4.9 |

Early it is about half as good, where most of the gain is made; later there is no clear difference. The neighbours had their turn already in those 5 changes, and a heavy segment somewhere else has more to win.

**Segments that play the same part** ("soulmates": the same word, maybe later, and the same arrows to and from such segments; in brackets also 2 arrows far): torus24 4 groups of 6 (the same), nk_lat_n5 all 28, nk_lat_n8 all 20,
light_screw_19 10 of 19 (7), nineteen_segments 6 of 19 and four pairs (3 and three pairs), screw_12 4 and four pairs (6 pairs), human12 5 pairs (3 pairs).
