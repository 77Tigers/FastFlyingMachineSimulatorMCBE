# Two engines in one flyer (the user's idea, 2026-12-25)

An engine that almost works (one segment two blocks too heavy, blocks to spare elsewhere), twice, or two different ones, so that they sort out each other's problems. All at 3.33 bps, mmmmww.

## Merging finished engines: they do not bond (14:10 to 14:25)

`join.py` puts two flyers side by side, as close as the constructor's physics accepts, and ranks the places: does each heavy segment have one of the other engine close to its jobs, that moves at the same ticks and has blocks to spare? Then `explore.py`
lets `graph-construct explore --keep` work on them, and `links.py` counts what goes on between the two halves.

- `nine_segments_one_at_16` twice, 6 places (2 by most lanes that are close, 240 s each; 4 of the best by the ranking, 50 s each): always 4 -> 4 too many. After it 0 or 4 moves go across, in 0 or 1 arrows. Bad places as a control were not run to the end.
- Helpers are 5 to 6 blocks away even in the best places: packed engines have their glue around the busy ones, so nobody else gets near.

## Growing together: they do (`../two_helixes_20261225/twins.py`, `grow.py`)

The graph of the same engine twice, one arrow shared with the twin, built from nothing. 300,000 steps per copy, 6 seeds, blocks above 14 per copy:

| | above 14 | weight per copy | highest |
| --- | --- | --- | --- |
| one copy alone | 3.5 +- 0.6, least 2 | 124.7 | 16 (15.7 on average) |
| the twin makes 1 of the 3 pushes on the heavy one | 3.0 +- 0.3, least 2 | 122.5 | 15 in all six |
| the twin makes 2 of the 3 pushes that the heavy one makes | 3.8 +- 0.3, least 3 | 122.4 | 15.5 |
| the twin makes all 3 of them: the loops become one of six | see `out/`, least 2 twice | 119 and 120 for these two | 15 |

The best: `14 15 14 14 15 15 14 14 14 15 12 13 12 11 13 12 11 12`, four of 18 segments one block too heavy, 14 blocks to spare. The explorer (120 s) got one to 15 15 15 15 14 14 13 13 13 13 13 13 12 12 12 12 11 11: 234 of 252.

`grow.py` climbs through such graphs, see its head.

## Twins solve everything but the loop (`loops.py`, 14:30)

All grown twins stop at four segments at 15, whatever the rest weighs, and these are always in the loop. The loops of three (or the two laps of a loop of six) of six flyers:

| moves that the loop makes for anyone, per lap | flyers | weight per lap |
| --- | --- | --- |
| 13: 3 x 3 in the loop, 3 for the head of the chain, and the hub pulls one of the loop itself | the three best grown twins, one copy alone, `nine_segments_one_at_16` | 44 in all five |
| 12: the same, but all three pulls of the loop come from the front | `nine_segments_loop_of_three_at_42` | 42 |

PL14 allows 42. (12 is needed, not enough: the user's double helix has 12 as well, and its ring is at 16.) So: `MOST=12 grow.py`, twins of the engines whose loops make 12.

## Ways to 12 that did not work (14:35 to 14:50, short builds: 80,000 to 150,000 steps, 2 seeds)

- `relieve.py`: the pull that the hub makes on its own loop goes to another segment (13 of 48 ways built): 18 to 48 above 14 in all, where the plain twins get 8 to 10. In the loop of 42 that pull fits by itself.
- `one_hub.py`: a loop of six with one hub, the front drives the second chain (11.5 per lap; 7 of 36 ways built): 27 to 45. The loop comes down to 44 per lap at best, the front has to reach back and goes to 17. Same reason as in
  `../two_helixes_20261225/NOTES.md`.

## The estimate as a filter

With the timing given (`prefer`, `steps 100`) it takes about 1 s per graph of 18 segments, and ranks 101 graphs of twins with 0.84 (mean load or `expected`; 0.78 without the timing). `grow.py` thinks up 10 changes, guesses the price of each with a fit on
all that was built, and builds only the best one.

## The climb over twins with loops that make 12 (`grow.py`, `MOST=12`, 14:25 to 15:30)

233 graphs (217 with 12 moves), 491 builds of 120,000 steps per 9 segments. The best with 12 is at 5.8 above 14 per copy on average, least 4; the best with 13 at 4.0, least 3, though only 16 of those were built. So for graphs grown from nothing in short builds
12 is not lighter: it is a chance for a light loop, that long builds or polishing have to take. The filter had little to choose from: at 10 to 20 changes per build all of them came from the same two engines.

Next: `twins2.py`, the twins of `ten_segments_only_the_arm_at_17` (its loop weighs 41 and it has 11 to spare, from `lab-reach`), longer builds, and `explore --same` on the best, which gave most of the gains of `lab-reach`.

## Twins of the engine whose loop weighs 41 (`twins2.py`, 15:35 to 15:55)

27 twins, 2 seeds of 150,000 steps, the best 6 with 4 seeds of 600,000, six polished for 90 s each. Best: 7 above 14 in 20 segments, 268 of 280 in all, `17 17 15 14 ..`; others 8, `16 16 15 15 15 15 14 ..`. So the front gets light, and the two arms stay at 16 or 17:
a twin does not take the reach away, it has the same.

## Does a loop have to reach back 7? Yes, pulls do not help (`reach_table.py`, `first_pull.py`, 16:00)

`reach_table.py` lists how far each push and pull lets a chain drift, per move. On paper only a pushed *first* move forces 7 per lap (3 x 2.33), and a first move that is pulled, with three pushes, needs 4. **That is wrong**: each way in the table needs its glue somewhere else, and one segment has to
have them all. The estimate gives every one of the 16 mixes of pushes and pulls the same extra length, 14 for six segments, so 7 per lap.

Built (`first_pull.py`): six segments that all play the same part, one every 2 ticks, 40,000 steps, 3 seeds, mean load:

| first to fourth move | built | estimate |
| --- | --- | --- |
| push push push push | **17.5** | 15.7 |
| push push push pull | 17.8 | 17.0 |
| push push pull pull | 20.8 | 17.0 |
| pull push push push | 21.1 | 18.7 |
| pull push push pull | 21.8 | 19.5 |
| all others | 23.3 to 32.1 | 20.5 to 28.5 |

Here the estimate ranks nearly perfectly, but it is 1 to 7 too low where there are many pulls.

## Three arms for two loops (`third_arm.py`, 16:05 to 16:27)

The arm is a bar of 8, more glue at both ends, and the pistons that it carries. With a third arm for the twins each makes 2 pushes in place of 3. 300,000 steps per 18 segments, 6 seeds, blocks above 14 in all:

| | engine with the loop of 41 | engine with the loop of 44 |
| --- | --- | --- |
| twins, joined by the third push | 18.2 +- 1.0, arms 16.5 | **9.0 +- 0.7**, arms 15.7 |
| with a third arm, the best of four ways | 16.0 +- 1.5 (least 9), arms 16.0 | 16.5 +- 0.7, arms 15.8 |
| one copy with a second arm | 9.8 +- 1.0 (least 6), arms 15.8 | 10.7 +- 1.1, arms 15.7 |

An arm hardly gets lighter by carrying less: 0.5 at best. The bar is what it costs. So an arm that makes the whole reach alone stays at 15 or 16 in what the builder makes, and what is left is a reach that is shared.

## Long polishing of twins (16:45 to 17:33): three segments at 15, the closest so far

`explore --same`, 480 s, on three twins of `nine_segments_one_at_16`:

| start | after | loop per lap |
| --- | --- | --- |
| e1: 4 above 14 | **3: `15 15 15`, all others 14 or less, 230 of 252** (`best/twins_18_segments_three_at_15`) | 42 and 44 |
| p5: 5 | 4, 234 of 252 (`best/twins_18_segments_shared_push`) | 43 and 43 |
| e0: 4 | 4, 230 of 252 | 44 and 44 |

So 1.5 per engine; a single engine never got below 2. And a loop that makes 13 moves can weigh 42 per lap, so the table of 14:30 is not a law. With `--keep` in place of `--same` (arrows may change) nothing got better.

The solver (`solve.py`): each segment at 15 alone or with one neighbour, one block of room: all 10 impossible at 14, 7 s each. Larger sets are being asked.

`factory.py` makes many of these flyers and polishes the promising ones longer and longer.

## Three at 15 is where this graph ends (17:40 to 18:40)

- The solver on `twins_18_segments_three_at_15`: each segment at 15 with up to three neighbours, one block of room: 55 of 58 sets impossible at 14, 3 open after 60 s. With one neighbour and two blocks of room: 6 of 10 impossible, 4 open after 100 s.
- Four more polishing runs from it with other seeds, 420 s each: the same.
- `factory.py`, 35 minutes: 22 flyers from nothing, **8 of them with 4 above 14 in 18 segments at once** (600,000 steps). 7 polished for 60 s: one gets to 3 (`15 15 15`, 230 of 252, another layout), the others stay at 4; 180 and 480 s more add nothing.

So the graph gives 3 or 4 again and again, always with about 230 in all. More flyers of it will not reach PL14; other graphs may. `mixes.py` makes them from two different engines.

## Two different engines (`mixes.py`, 18:59 to 19:35)

Two engines exchange the sources of one arrow each, everything from nothing, 200,000 steps per 18 segments, 2 seeds, 165 builds over 15 pairs; blocks above 14 per engine:

| pair | mean | best |
| --- | --- | --- |
| `eight_segments_two_at_15` twice | 3.5 | 2.0 |
| `nine_segments_one_at_16` twice | 4.0 | 2.0 |
| nine with eight | 4.5 | 3.0 |
| eight with the six of `mmmmww_only_from_nothing` | 5.0 | 3.0 |
| the six twice | 5.2 | 4.0 |
| all pairs with an engine of ten segments | 5.9 to 8.5 | 4.0 |

So small engines grow together best, and two different ones are no better than the same one twice so far. The best single exchange: a pull that is one move anyway (`1<3 with 1<3`).

**A mistake in this run and in the climb of 14:25 (the user saw it):** both looked at means over the segments. The estimates were put in order by the mean load (it ranked 101 twins as well as anything else, 0.84, but those all had 18 segments), and the price of the climb had
0.9 of the mean load in it. A mean gets better by long chains far in front that do nothing but be light. The results in the table count only what is above 14. Now everything uses `worth`, see below.

## Lego (the user's idea, 19:15)

A piece is an engine with a gap (a segment lacks N moves) and a plug (a segment that can move something N times). The total may go up as long as it gets even: the best twins have 22 blocks to spare. `lego.py`: rings of 2 and 3 copies, the copies of three also a third of a cycle apart, so that the plug is another
segment than the one that it replaces; engines that fill a gap for nothing in return; with `--more` two gaps and two plugs per engine.

## What is a flyer worth? One score for every speed (19:35 to 20:00, asked for by the user)

`worth` (`graph-construct worth FLYER..`, `tools/src/construct/build/price.rs`): the push limit, with a fraction, at which only about 2 blocks would be too many. No goal, no speed in it. A first version counted the distance to PL14; that was too special.

`closeness.py`: of two flyers of one graph that were polished the same way, how often does the one with the better number also end better? In %, the mean of three ways to say 'better' (PL; PL and then all; blocks above a limit).

| | 11 graphs, 2.5 to 3.9 bps, 208 flyers, 5 s of polishing (`other_speeds_pairs.jsonl`) | 3.33 bps, 371 flyers, 75 to 180 s (`polished_pairs.jsonl`) |
| --- | --- | --- |
| **worth** | 76.3 | 87.3 |
| the builder's score (PL first, then all) | 76.6 | 85.8 |
| sum of 2^load | 75.1 | 84.1 |
| blocks above the next limit | 73.5 | 67.2 |
| PL alone | 71.2 | 69.5 |

So `worth` is as good as the builder's score, a little better near a hard limit, and the PL alone is poor. How many blocks are left (1 to 3) hardly matters. By `worth` the closest whole flyers to PL14 at 3.33 bps are `eight_segments_two_at_15` (14.32) and `nine_segments_written_by_guess` (14.38); the twins with three at 15 are at 14.64.

`screen.py`, `lego.py` (which now also does what `mixes.py` did), `factory.py` and `polish.py` work for any speed and timing: a segment can stand in for another one if it moves at the same ticks.

## Lego, first run (19:34 to 20:02): giving for nothing is best, rings of three are worst

Engines of 9, 8 and 6 segments, the best graph of each family by the estimate, 2 builds of 200,000 steps per 18 segments, what the flyers are worth:

| family | builds | middle | best |
| --- | --- | --- | --- |
| eight_two_at_15 gives eight_two_at_15 | 3 | 14.65 | 14.61 |
| nine_one_at_16 gives eight_two_at_15 | 2 | 14.76 | 14.72 |
| eight_two_at_15 gives mmmmww_only_from_nothing | 2 | 14.79 | 14.73 |
| nine_one_at_16 ring of 2, 0 ticks | 2 | 14.85 | 14.77 |
| nine_one_at_16 gives mmmmww_only_from_nothing | 2 | 14.87 | 14.82 |
| nine_one_at_16 gives nine_one_at_16 | 2 | 15.00 | 14.99 |
| mmmmww_only_from_nothing gives nine_one_at_16 | 2 | 15.11 | 14.82 |
| eight_two_at_15 ring of 2, 0 ticks | 2 | 15.14 | 14.84 |
| mmmmww_only_from_nothing gives mmmmww_only_from_nothing | 2 | 15.15 | 14.94 |
| mmmmww_only_from_nothing gives eight_two_at_15 | 2 | 15.17 | 14.98 |
| mmmmww_only_from_nothing ring of 2, 0 ticks | 2 | 15.39 | 15.39 |
| eight_two_at_15 ring of 3, 0 ticks | 2 | 15.68 | 15.55 |
| eight_two_at_15 gives nine_one_at_16 | 2 | 15.74 | 15.61 |
| nine_one_at_16 ring of 3, 0 ticks | 2 | 15.74 | 15.61 |
| mmmmww_only_from_nothing ring of 3, 0 ticks | 2 | 15.81 | 15.78 |
| nine_one_at_16 ring of 3, 4 ticks | 2 | 15.90 | 15.85 |
| eight_two_at_15 ring of 3, 8 ticks | 2 | 16.13 | 15.96 |
| eight_two_at_15 ring of 3, 4 ticks | 4 | 16.28 | 15.84 |
| mmmmww_only_from_nothing ring of 3, 4 ticks | 2 | 16.32 | 15.88 |
| nine_one_at_16 ring of 3, 8 ticks | 2 | 16.45 | 16.31 |
| mmmmww_only_from_nothing ring of 3, 8 ticks | 2 | 16.68 | 16.66 |

The best graph is `eight gives eight: 5 for 2>4, 4 ticks`: the engine of `eight_segments_two_at_15` twice, one a third of a cycle later. A segment of the second one, that has room, makes the three pushes of segment 2 on 4 in the first one, and gets nothing for it. Both builds are at
`15 15 15` and 14 or less, 218 and 219 of 224, without any polishing. So a complete engine beside one with a gap, as the user drew it. Only one or two graphs per family were built, so the order of the families is a first look. `lego_best/` has the flyers, `factory.py` goes on with three of them.

## The solver on the first lego flyer, and a wrong rule in it (20:10 to 20:30)

`lego_best/eight_gives_six_two_at_15` (14 segments, two at 15). The old way (flows): 24 of 31 questions impossible at 14, the others open; the open ones all free both heavy segments. The new way (`--lazy`, one piece by cuts) then gave a layout with every segment at 14 that does not fly: it took
glue - observer - glue for one piece, but a block that is no glue does not take the glue behind it along. With the right rule: `0,1,3,6` impossible in 165 s, `0,2,3,6` in 74 s (one block of room). So this layout is a dead end too, and the cuts are now much faster than the flows for such proofs. Results of the partial
model `core.py` from before 20:27 had the same wrong rule.

## A score for what to do next (being discussed with the user, 20:35)

The score of a flyer, a graph or a piece of lego is the push limit z at which one could not decide between taking a finished flyer with z and working on: the improvement below z that more work is expected to give is worth just what the work costs, `E[max(0, z - result)] = cost` (the reservation value of 'Pandora's
problem', Weitzman 1979; always taking the lowest one is optimal if the chances are right and the options are independent). One number, in PL, for any speed; it has the chances, the work done so far and the kind of the next step in it. What has to be learned are the chances: how much a flyer improves, from all speeds together.
A plug and a gap have a score only together, as the distance between them costs blocks.

## The factory on lego graphs (20:02 to 20:45): no better than the single engine

`eight_gives_six`: 18 flyers from nothing, worth 14.61 in the middle, best after polishing 14.38. The single engine `eight_segments_two_at_15`: 17 flyers, 14.57 in the middle, best **14.30** (`lego_best/eight_106_of_112`: 15 15 14 14 13 13 12 10). The first lego flyers were lucky. A family needs ten
or more builds before it says anything.
