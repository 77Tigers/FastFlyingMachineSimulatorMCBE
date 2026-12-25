# Guessing which graphs end light (2026-12-25, started 01:28)

**Goal:** a better guess than the linear prices of `five_directions_20261224/learn.py`, used to choose what to build, to get closer to PL14 at 3.33 bps. Branch `lab-graphs`.

**Status: work in progress.** The guess works and is used in rounds (learn, change graphs on paper, build the best): `hunt.py think`, then `hunt.py build`, and so on. The log of the builds is `out/hunt/log.jsonl`.

## How good the guess is (`compare.py`, one build of 5,000 steps per graph)

| Kept out | | correlation | off by | best 5% found | weight of its best 5% (true best 5%) |
| --- | --- | --- | --- | --- | --- |
| a fifth of all graphs | linear prices | 0.78 | 1.39 | 46% | 18.9 (18.0) |
| | boosted trees | 0.83 | 1.23 | 64% | 18.4 |
| | **network** | **0.89** | 1.01 | 66% | 18.3 |
| a fifth of all sets of timings | linear prices | 0.68 | 1.41 | 43% | 19.6 (18.6) |
| | boosted trees | 0.74 | 1.30 | 47% | 19.4 |
| | **network** | **0.86** | 1.00 | 64% | 18.9 |
| all with 7 or 8 segments | linear prices | 0.79 | 1.53 | 50% | 19.5 (18.7) |
| | boosted trees | 0.82 | 1.39 | 59% | 19.2 |
| | **network** | **0.87** | 1.23 | 64% | 19.1 |

Two builds of the same graph agree with 0.92, so more than about 0.95 is not possible. The prices use the paper weight of the solver (seconds per graph), the network does not (thousands per second).

- **First round: 60 graphs written with it, all built, average load 17.9 (6 segments) and 18.2 (5)**: the middle of what it writes is as light as the best 5% of the old log.
- **It was blind for large graphs** (`known.py`): for the 11 to 13 segment flyers of the bank it said 19.4 to 20.4, and they weigh 13.9 to 15.3 after 5,000 steps. The log had no copies and no chains in front.
  100 graphs with chains in front and as copies (`hunt.py spread`), without looking at the guess, were built to teach it that.
- The graphs of the bank flyers are not in what it learns from (`bank.py` checks which of them it writes by itself).

## Measured

- A build of 5,000 steps takes 0.6 to 2 s, one at a time, while the computer is full.
- The same graph built with another seed (`noise.py`, 126 graphs of the log): the average load moves by 0.9 to 1.0 (standard deviation of the difference). For graphs drawn from the whole log the two builds go together with
  correlation 0.92, for light ones (average under 19) with 0.47. So one build of 5,000 steps can hardly tell two good graphs apart.
- From nothing, `six_segments_three_at_14` comes out at 16.2 to 17.3 on average with 5,000 steps (15 15 15 14 14 14 after polishing): what a short build says is about 2 above what is possible.
- The log: 6,984 built graphs, 4,078 with 5 segments, 2,349 with 6, 435 with 7, 15 with 8, none above. It has no graphs that could not be built.

- After those 100, rounds for 6 to 12 segments: what it writes weighs 16.4 on average with 12 segments (best 16.0), 17.7 with 6, about 18.4 with 8 to 11, after 5,000 steps.
- Longer builds of the first graphs it wrote (40,000 steps, one seed): six segments 15 15 13 16 16 15 (6 too many), five segments 15 14 15 16 17 (6 too many). **Nothing yet that is closer to PL14 than what was known**
  (six segments: 3 too many, nine: 2).

- **A climb in which the guess picks one of 60 changes** (`gclimb.py`), against any change, from the same flyer (`six_with_one_mmmwmw_by_solver`, 8 too many), 5,000 steps per build: 5 too many after 48 builds, 7 after 6.
  The blind one had found nothing lighter after 107 builds.
- **A core written by the guess from nothing**: seven segments, 11 15 16 14 15 15 15 (6 too many) with 40,000 steps, three kinds of moves only (A2 A2 A2 A4 A4 A0 A0). The climb from it: 15 14 16 15 11 14 (six segments, **4 too many**)
  after 20 builds, also seven and nine segments with 4. No flyer of the bank was used. Known best: 3 with six.
- `hunt.py learn` now also learns from the climbs, with what the flyer weighed before and what changed as input.

- After learning from its own climb: 15 14 16 14 13 12 11 (seven segments, **3 too many**, 150 builds after the start), after a longer build 15 14 15 15 13 14 13 12 (eight, 3 too many).
  **This is the family of `nine_segments_two_at_15`, found again without having seen it** (the same loop of three pushes, the same pulls, the same chain in front), about 350 builds from nothing and 200 of climbing.

- Polished with 100,000 steps: **`best/eight_segments_two_at_15.flyer`: 15 14 15 14 13 14 13 11, 2 too many**, as good as the best known one with nine segments, and one segment smaller. Same family.
- **Do graphs that are light after 5,000 steps stay the lightest?** (`stay.py`, 300 graphs built with 5,000 and 40,000 steps) Mostly: correlation 0.76 within one size, but only about half of the best quarter is the same.
  40,000 steps cost about twice the time of 5,000 (starting the program is most of it), so from here on everything is built with 40,000 and the network guesses those (`FAR=40000`).
- With that, what the guess writes weighs 15.5 to 15.8 on average (6 to 9 segments, all families) and 16.3 (`AWAY=1`: none of the known families).
- `family.py`: the family of a graph is its loop of pushes, with the pushes inside and the pulls that every segment gets. Best of each family found so far: run `family.py 20`. New ones (nothing of them in the bank):
  `A0:2p2l A2:2p2l A4:3p1l` 16 11 12 17 17 (8 too many, but 5 to spare), `A0:1p3l A2:3p1l A4:2p2l` 15 14 15 16 17, `A0:2p2l A2:2p2l A4:2p2l` 16 15 15 17 15, `A0:3p1l A3:4p0l G1:4p0l` 14 16 16 14 15 17.


### The best lead: a loop of pushes that is not too heavy

`loopweight.py`: what the loop of pushes weighs by itself, more than 14 per segment. In all PL15 flyers so far it is 2 (43 to 44 for three, where 42 is needed), and no polishing has changed that. The climb away from the known families found a
loop of **four** that weighs **56 = 4 x 14, nothing too much**, in `best/nine_segments_one_at_17.flyer`: 13 **17** 14 12 | 13 14 14 13 12. Only one segment is above 14 (at 17), and the others have 7 to spare. Another build has a loop of 55
(10 18 13 14).

The loop: A0 (1) pushes A4 (2) 3 times; A4 pushes **two** A2, segment 0 (4 times) and 3 (3 times); these two together push A0, 2 and 1 times. So the A2 of the usual loop is split over two light segments. A0 gets two pulls, from 3 and from the
A4 of the front (5). What is heavy in the 17 is glue: it alone does the reaching (7 blocks, the law of reach). **What is left to do is to move weight from this arm to the others**, not to find weight.

- `best/nine_segments_light_loop.flyer`: the same loop at **53** (11 13 17 12, rest 14 12 13 15 13; 4 too many, all of them together 120, and 126 are allowed).
- Built from nothing (`seeds.py`, 100,000 and 200,000 steps, 80 builds): the loop comes out at 57 to 60, 5 too many at best, but without a 17 (14 16 16 13 15 12 15 14 14). So the light loop is a special layout that only the climb found.
- The solver, with the segments of the loop free, 1 block of room and PL16: no answer in 160 s; one or two segments free: nothing lighter.
- "Split the loop at another place" is the same graph: turned by 4 ticks A0 becomes A2, A2 becomes A4, and who pushes whom stays the same. What does differ is where the front joins.
- Split in another way: `A0 A2 A4 A2` with 18 15 14 13 | 14 14 14 13 (`out/c_twin`), 5 too many.

### Inside the family (`four.py`: 750 builds, 67 ways to share the work; `gclimb.py` with `ONLY=4 SUM=1`)

- The best way by far is the one in `best/`: the arm (A0) pushed 2 + 1 times by the two A2 and pulled by the front A4; the A4 pushed 3 times by the arm and once pulled by the A2 that pushes the arm once. Without the pull on the arm: 18 instead of 17,
  5 too many at best. Pulled by the A4 of the loop: 8. The arm pushed 2 + 2: 15. The A4 pushed 4 times: 14.
- The arm weighed 16 at least in all those builds, never 15. So who pushes and pulls does not make the arm light; it is about where its reach goes.
- **Two arms** (loop of five, `ONLY=5`: also the A0 twice, each pushes the A4): both arms come out at 16 and nearly everything else at 14 or less: 14 **16** 13 13 **16** 14 12 12 14 13 **16**, 6 too many, but only 153 of 154 in all
  (`best/eleven_segments_loop_of_five.flyer`). Half the jobs save the arm only one block, as its glue is reach.

### Where the reach sits (`reach.py`, after 07:50, with the law and `view.py` of lab-theory)

- In `nine_segments_one_at_17` and `nine_segments_light_loop` the arm does **all 7** of the reach, the others 0. In `eight_segments_two_at_15`: 5, 2 and 0. In `eleven_segments_loop_of_five` both arms 7.
- The arm with 7 weighs 17 = a bar of 8, a block at the back, a plate of 4 or 5 in front, 1 power, 3 pistons that ride. It can hardly be below 15. lab-theory: a segment with 2 or 3 of reach can weigh 14 at best. So the loop of four needs its
  reach shared, like 1 (hub) 3 (arm) 3 (both A2).
- **Moving reach by hand, exactly** (`move_reach.py`: the pushers of the arm go 1, 2 or 3 blocks back, the two A2 and the arm get new blocks): impossible for 2 and 3, also at PL20 and with pistons free to move one block: the lanes are full, the pushers of
  the arm come where those of the two A2 are. For 1 block no layout either. So it needs other lanes, not a small change.
- From nothing (`profiles.py`, `ladder.py`: 150 builds with 20,000 steps, the best third goes on for 60,000, 180,000, 540,000): 7 too many at best, nearly always 6 or 7 of the reach in one segment. One with 4.7 and 3.3: 15 15 13 14 16 15 11 14 14, 5 too many.
- From `eight_segments_two_at_15` by splitting a segment of its loop (`out/c_split`): two A4 with one arm of 6: 13 15 16 13 15 13 13 13 13 14 11 13, 4 too many (`best/twelve_segments_two_hubs.flyer`).
- All families in one climb (`out/c_all`, at most 5 per family, `SUM=1`): **`best/nine_segments_one_at_16.flyer`: 13 14 14 14 16 13 11 14 12, 2 too many and only one segment above 14**, 121 in all of 126.
- `cycles.py`: mmmwmw loops have to reach less (1.4 to 1.7 per segment, mmmmww 2.3), but `kinds.py` says that all loops with mmmwmw or mmwmmw segments weigh 1 to 3 more per segment in the 7,500 builds so far.

### Sharing the reach (branch `lab-reach`, 12:45 to 13:55; `hood.py`, `sharing.py`, `parts.py`, `ask.py`)

- `nine_segments_one_at_16` is a loop of **three**, not of four: reaches -0.6 (hub, 14), 5.7 (16), 2.0 (14). In all flyers with 2 too many it is 0, 5, 2.
- **`ladder.py` with these loops of three** (it had mostly asked loops of four): 2 too many from nothing within 83 builds of 110 s, and shared reaches come by themselves (-0.3, 3.3, 4). They are 15 15 15, against 14 15 15 unshared: sharing makes the arms no lighter
  (both still 11 connecting blocks between them) and the hub, at -0.3, one heavier. In all of them the loop weighs 44 or 45, where 42 is needed.
- By the floors of lab-theory (3 planes: 14, 4: 15) a flat hub at 14 gives 14 + 14 + 15 = 43. So the hub has to reach 1 itself or the arms have to lose power blocks or riders.
- `HUB=6` (the hub moves others 6 times instead of 7): the job goes to an arm, 6 too many at best.
- **`TOTAL=12` (the loop as a whole moves others 12 times, not 13) gives the first loop of three that weighs 42 = 3 x 14: `best/nine_segments_loop_of_three_at_42.flyer`, 12 15 16 14 14 14 14 11 13** (3 too many; loop 12 16 14; 123 in all of 126).
  The arm (A0, 16: 4 needed glue, 9 connecting, no power, 3 riders) reaches all 7; its twin in the front (segment 1, 15) powers all of it. Known loops of three: 43 at least.
- That graph shares its reach even from nothing (`out/l8`: 3.7 / 0 / 3.3, also with a hub that reaches 1), but 5 too many at best so far.
- **A second light loop from another run** (13:45, `out/l10`): `best/ten_segments_three_too_many_6_spare.flyer`, 13 14 14 15 16 13 14 14 10 11 (3 too many, but 6 less than allowed in all; one more build: 7 less). Loop 14 16 13 = 43, the same kind of arm (reach 7, no power,
  4 + 9 glue, 3 riders). Too heavy are only the arm and a front segment beside it (3). The solver, 1 lane: all 16 sets with 3 and 4 and up to two others impossible at 14 (1 to 5 s each).
- Both light-loop flyers pass the bank check (`scripts/bank_add.py --dry-run`, 3334 blocks in 10,000 ticks); not banked.
- Loops with `TOTAL=11`: 28 too many and more, after 145 s with two jobs.
- **The solver on it** (`ask.py`, PL14): no answer possible for the arm with one or two others free within 1 lane (also PL15 within 2 lanes, pairs), nor with its pushers 1 or 2 blocks back (`move_reach.py`, S twin hub free, 1 to 2 lanes). For the twin (segment 1)
  alone, and with 0, 3, 4, 5 or 0+3: impossible within 2 lanes. On `nine_segments_one_at_16`: segment 3 at 15 alone impossible, at 14 with one other (1 lane) or two impossible, but for `2,3,4` and a few sets of three or four that ran out of time. Later on the 42: `1,3,5` and `1,5,6` (2 lanes), the whole back with its neighbours `0,1,2,3,4,5` (1 lane, 50 s): impossible at 14; `0,1,2,5` at 15 too.
- **Next:** more runs of `hood.py` with `TOTAL=12` (`HUB=6` or 7) that begin from `out/l3` (two of two runs found such a loop, after about 5 to 9 minutes), as the layouts themselves are dead ends for the solver within 1 lane. Then make the arm share: such an arm has no power, so 3 planes should cost less than the 14 of the floor (not asked yet: `floor.py` without power).

### Why 12 helps, and what it ties together (14:00 to 15:40; `loops.py`, `polish2.py`, `shift_front.py`)

- **What goes away** (`parts.py`): loop of 44: 26 glue, 5 power, 13 pistons. Loop of 42: 26 glue, 4 power, 12 pistons. So one piston (the pull of the arm in slot 4, by the hub before, now by the A4 of the front that also pulls the twin) and one power block (the arm has none).
  The front gives that pull; what it pays can not be seen in its total: 3 to 8 below what is allowed in the flyers with a light loop, 3 to 7 in those with 44.
- **Why the arm then does all 7:** that pull closes a second loop: hub > S' > twin > A4 of the front, pulls the arm, > hub: 4 pushes, 1 pull, 2 laps, so 12 - 1 - 4 = **7 again**. The arm and the hub are in both loops, S only in the first. What S reaches, S', the twin or the A4 has to reach too, so it costs twice.
  Before (pull by the hub: 3 - 1 - 2 = 0) S could reach 5 for nothing. Cheapest ways to 14 on paper: hub 1, arm 5, and 1 by S **and** by one of the front.
- **Best now: `best/ten_segments_only_the_arm_at_16.flyer`: 13 14 14 14 16 13 14 13 12 9, 2 too many, only the arm too heavy, 8 below the total allowed** (`_b`: other front, 12 11 13 13). It came from `explore --same` (140 s) from the one with 6 to spare.
  `best/ten_segments_three_too_many_8_spare.flyer`: 13 13 16 | 15 14 14 13 13 11 10: a second graph with a loop of 42.
- Solver on the first: the arm at 15, alone or with one that it touches, 2 lanes and 2 planes: impossible (4 of 4). Everything beyond S and S' one block back (`shift_front.py`), PL15: impossible with 1 lane; 2 lanes with slides open. On the older 42: impossible even at PL18.
- **Shared by itself, 1 1 5:** 255 builds in the logs have a hub, S and arm that all reach. Best 6 too many (`best/nine_segments_reach_1_1_5.flyer`), then solver (one segment to 14) and `explore --same`: 4 too many (`best/nine_segments_four_too_many_shared.flyer`, 14 14 16 14 15 15 13 11 13). There the arm (reach 5) is 16 as it brings 5 pistons.
- `best/seven_segments_five_at_15.flyer`: 15 15 15 15 15 11 13.
- The three light graphs from nothing (`out/n1`, 20,000 steps): loop 4.2 above 42 with reach 7 in the arm, 5.5 to 6.0 when shared; after 60,000: 3.4 against 4.4 to 5.0. So sharing costs about 1 to 1.5 more in all.
- **All light loops found (42 or less), by `loops.py 42`.** In every one the arm reaches all 7 (0, 0, 7):

| Loop (hub, S, arm) | Front | Front above (+) or below (-) 14 each | Too many | File |
| --- | --- | --- | --- | --- |
| **41** (14 10 17) | 11 11 12 13 13 14 14 | -10 | 3, only the arm | `best/ten_segments_only_the_arm_at_17.flyer` |
| 42 (13 13 16) | 10 11 13 13 14 14 15 | -8 | 3 | `best/ten_segments_three_too_many_8_spare.flyer` |
| 42 (14 11 17) | 11 11 13 13 14 14 14 | -8 | 3, only the arm | `out/q2/179821144995.flyer` |
| 42 (14 12 16) | 11 13 14 14 14 15 | -3 | 3 | `best/nine_segments_loop_of_three_at_42.flyer` |
| 42, others from nothing | | -4 to +2 | 4, 5, 8, 10 | `out/n1`, `out/r2`, `out/r3` |
| 43 (14 13 16) | 9 12 13 13 14 14 14 | -9 | **2, only the arm** | `best/ten_segments_only_the_arm_at_16.flyer` |

- **The 41 was built from nothing** (graph of `.._arm_at_16_b`), then `explore --same`. S at 10 and its twin in the front at 11 have room for 3 planes each on paper (about 13, 14, arm 14). But the joint move of 1, 2 or 3 planes in that layout is impossible also at PL16 (2 lanes, or 1 lane with slides).
  Its arm at 16: alone or with 1 or 5 impossible (1 lane), open with the hub (143 s) and with 2 lanes (142 s).
- Both `only_the_arm` flyers pass the bank check as a dry run; not banked. Climbs with changed fronts from them: 145 s with 3 jobs and about 135 s with 1: nothing lighter.
- **A mistake in `hood.py` until 14:00:** the builder numbers the segments of its flyer anew and the log had the graph in the old numbering. Building was not touched, but which segment to relieve was a random hint.

### The arm (branch `lab-arm`, 15:45 to 18:00; `share.py`, `same.py`, `armbox.py`, `arms.py`, `pair.py`, `screen.py`)

- **Builds of the graph of the 41 that share the reach are not rare**: of some 1,900 builds of 5,000 steps from nothing, about 3 in 10 have an S that reaches 2 or more. `share.py` goes on only with those. No start of our own was needed.
- **Shared half and half as the builder does it, it does not pay.** Loop after polishing: 45 to 46 with 0 / 3.3 / 3.7 (4 too many at best), 44 with 0 / 1 / 6, 41 to 45 with 0 / 0 / 7.
- **Why: what each weighs all alone** (`floors.py`: x and time as in a flyer, one arrangement per line of the table, any lanes, nothing of others, own power not asked; load with the pistons that ride along):

| reach | 0 | 1 | 2 | 3.3 | 3.7 | 5 | 6 | 7 | 8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S | 8 | 8 | 10 | 12 | 12 | 12 (4.7) | 13 (5.7) | 14 (6.7) | |
| arm | 12 (0.3) | 13 | 13 (2.3) | 14 or less | 14 | 13 | 13 | 14 | 15 |
| hub | 9 | 11 | 13 (1.7) | | | | | | |

  The arm is hardly lighter with less to reach, S gets heavier, and one plane by the hub costs 2. So on paper: 0/0/7 31 in all, **0/1/6 30**, 0/2/5 about 32, 0/3.3/3.7 35. The best place is S 1 and the arm 6. The arm at 7 has nothing to spare at 14, at 6 one block.
  **But that is due to where the builder puts the pistons.** If all pistons that S and the arm bring stay in the planes that they have in the new flyer and only move together (`shifted.py`, all proofs):

  | S takes over so many planes | 0 | 1 | 2 | 3 | 4 |
  | --- | --- | --- | --- | --- | --- |
  | S alone | 8 | 10 | 11 | 11 | 12 |
  | arm alone | 13 | 12 | 11 | 11 | 10 |

  So sharing costs only 1 in all, and with 2 or 3 planes **both have 3 blocks to spare** instead of 1. No build has that yet. The pull of the arm costs nothing (`armpull.py`: 13 with and without).
  Other arrangements with the same reach differ by a block: some at 3.3 and 3.7 allow 13 (`out/screen.jsonl`), and those are the ones with an arm that was built at 15.
- **`best/ten_segments_two_too_many_reach_1_and_6.flyer`: 14 16 14 14 14 14 13 13 13 11, 2 too many, only the arm.** From 6 too many in 105 s of `explore --same`. As good as the best before, but another layout and the arm has one block to spare on paper.
- `best/ten_segments_only_the_arm_at_17_14_spare.flyer`: 14 11 13 14 17 10 11 13 11 12, 3 too many, 14 below the total allowed (11 before), loop 41.
- `explore --same` (150 s) on 20 flyers with 2 to 4 too many: one went from 4 to 3, none below 2; the others only lose blocks where there was room. (75 to 105 s) on builds with 4 to 8 too many: usually 1 to 3 less, now and then 4.
- **The solver on the arm of the 41, alone in the lanes it has: 14 and 15 impossible (proof).** With one lane of room (15 lanes) at 14: 183 parts impossible, 27 split further, 7 left (`split.py .. out/split_arm41_14.log`, the same command goes on). At 15 with one lane: 52 impossible, 24 left.
- **Arm and S of the 41 together at 14** (`pair.py`, power and clashes included, nothing of others): impossible if the arm fits in 1x4, 1x5 or 2x3 lanes (8 to 38 s, blocks at most one plane beyond where they are now); 2x4 and 3x3 open after 92 s. The arm with only few blocks to spare can only be in such small boxes, that is why this is quick.
- **A mistake of mine**: the first version of `screen.py` said "impossible" for arms and hubs that had been built, as it counted the pistons twice. Fixed, the answers thrown away.
- **Looking for that even sharing** (new flyer, the pistons that move the arm 2 or 3 planes back, `pair.py --slide 1p:-2 1l:-2`): arm and S at 14 open after 95 s in boxes 2x3, 2x4 and 3x3 (`--margin 3`; with 1 it says impossible even at 20, only as the blocks may not go far enough). `arms.py`: about 100 arms of 13 or less, S fits beside none of them.
  `shift_front.py` 1 and 2 back, PL19, S, arm and twin free: impossible; PL20 with six segments free: open after 95 s. As its blocks stay near where they are, this may be the same mistake, so also the older "impossible also at PL16".
- **Next:** (1) `pair.py` with `--slide` and `--margin 3` in parts (a lane for each of the three pushers, as `split.py`), arm and S first, then the hub and the twin; what comes out is the start for the builder. (2) In `shift_front.py` let the blocks go as far along x as the shift, then ask again.
  (3) `share.py` with `LOW=.9 HIGH=1.6`, then `same.py`: the flyer with 2 too many came from one with 6, so every root is worth its 100 s.

### Sharing the reach evenly, the loop first (`lab-arm`, 17:54 to 20:15; `places.py`, `lighten.py`, `whole.py`, `front.py`, `lanes.py`, `big.py`)

- **Asked from nothing it stays open** (`lanes.py`: arm and S, every way to put the arm's three pushers, then the next piston, 12 to 45 s per part): no pair found, no proof. The same method does not find the pair that a real flyer has either, so this says nothing about whether there is one.
- **The builder has the even places already** (`places.py`): 35 of the 893 builds in which S reaches 1.8 to 5 have S pushed 2 planes behind the arm, all pistons of a kind in one plane, and the arm pulled in the plane where it is pushed. Their loops weigh 45 to 47.
- **From five of those the loop alone gets light in small steps** (`lighten.py`: core.py on hub, S and arm, blocks of all others gone, one to three free at a time):

| | hub, S, arm | too many | pistons without power |
| --- | --- | --- | --- |
| power of two or three pistons not asked | **13 14 14** | 0 | 3 |
| all power asked | **14 14 15** | **1** | 0 |
| all power asked, other start | 13 14 15 | 1 | 1 |
| all power asked, other start | 14 15 15 | 2 | 0 |

  So the even reach itself fits in 14 14 14 with one to spare; what costs the last block is power: hub, S and arm of the 14 14 15 have two power blocks each.
  The states: `best/torn_loop_14_14_15.json` (only the arm at 15) and `best/torn_loop_13_14_14.json`, with the flyers that they began with. The start matters much: 17 were tried, this one came within 6 minutes from 15 15 16, and from there 20 more layouts at 14 14 15 but none lighter in 8 minutes. All three free at once, limit 14: open after 95 s.
  `lighten.py` first moved too little (the solver gave the same layout back); since 19:35 it has to move 1 to 4 blocks (`leave`).
- **A trap in core.py:** power that goes through the glue of another segment is unknown to it, and such pistons were then not asked to have power at all. `lighten.py` now asks (what the pistons beside them have) and counts the "dark" ones. The first results (a loop at 13 14 14, and whole flyers with 1 too many) were due to this and do not fly.
- With the twin of S in the front too: 13 14 15 15 without that power, 15 14 15 15 and 1 dark with it.
- **`exact_layout.py --lazy`**: in one piece by cuts, not by flows. In core.py it found in 85 s seven lighter loops where flows found none. On one question of exact_layout.py (arm of the best flyer at 15, near 2, shift 1) flows were better: proof in 44 s, cuts open after 47 s. `--aim 1:15`: limits instead of a goal.
- **`whole.py`** (all rules, whole flyers): 700 s on the three flyers with 2 too many and the 17 with 14 to spare: nothing lighter, over all five flyers 102 of 153 steps to lose a block proven impossible. Only a flyer with 7 too many got to 6. They are dead ends for steps of one to three segments.
- `front.py` adds the next segment to such a loop (the twin at 18 beside 13 14 14, 45 s per try); not done yet for the loop with all power. The builder can not go on from a loop alone: it wants a flyer that flies.
- **Next:** (1) `lighten.py` from the other 18 even builds and from new ones of `share.py` (LOW=1.8), power asked, core of three; 5 minutes each. (2) With the twin in the core from the start, as it can give some of that power. (3) Power through the glue of another segment in core.py (as `relays` in exact_layout.py): real flyers save blocks that way, here it is not allowed, so the last block may be there. (4) Then `front.py` for the rest at 16 to 18, `finish.py`, and the builder.

### Power in core.py, and a mistake in its cuts (branch `lab-power2`, 20:09 to 22:40; `goal.py`, `loop3.py`, `repair.py`)

- **core.py now knows two more ways to power a piston**: through the glue of another segment (`through` and `sources` in view.py, the rules of exact_layout.py), and a lightning rod gives power around itself, not only at what it faces. Check: of the 2,747 pistons of 60 flyers (40 of the bank, 20 of `best/`) 176 had no power that core.py knew; with the first 129, with both **0**. With every single segment free the solver finds a layout as light as the flyer again, on 11 of 12 flyers (not on `human_original_victim_observer`, not looked into).
- **The loops 14 14 15 and 13 14 14 of the section above are torn**: the cuts (`--lazy`) took glue - rod - glue for one piece. Glue in pieces: 1, 2, 2 in both. They do not fly, so "the even reach fits in 14 14 14 but for power" is not shown. Fixed: core.py now uses `apart` of exact_layout.py. `repair.py` puts such states right, with as little more weight as it takes.

- **Again with the right rules** (`lighten.py`, 45 to 60 s of five processes per start): 20 of the 35 even builds, and loops of real flyers. 14 of them came to 45 within a minute (15 15 15, 14 15 16 or 15 14 16, 3 too many) and stayed there; 3 minutes of 5 processes on all of them gave nothing more. The best: **13 15 16** (44, `best/loop_alone_13_15_16_even_reach.json`, from `walk.py`) and **14 16 14** (44, the loop of the real flyer with 2 too many; nothing lighter, though all others are gone). So the loop alone has 2 too many at best, not 1. `best/loop_alone_15_15_15_even_reach.json` is the most even one.
- **What they are made of:** hub 6 glue, 2 redstone, 6 pistons (14); S 10 glue, 1 rod, 3 pistons (14); arm 11 or 12 glue, 1 rod (or a rod and a redstone), 3 pistons. S and arm at 15 15 have 11 glue and one rod each. So at 15 15 15 power is one block each already, and it is glue that has to go. Exception: 13 15 16, where S and arm have two power blocks each.
- **Shapes of the three pushers** (about 260 pushes with three pistons that one segment brings, flyers of `best/` and of the bank at PL15 with 12 ticks): with one power block for all three only T (around one lane, redstone in it, 4 glue in front: 18), B (two side by side and one a knight's move away, one rod and the glue that it faces: 10) and A (2). In the loops the hub is pushed as T, S and the arm as B.
- **Two segments at once** are what is needed when pushers go to other lanes, and the solver does not manage: two such questions, each open after 90 s in five ways (cuts, flows, a tree, with and without a linear program). **With the lanes of the three pushers given most are decided in seconds** (`tees.py`, two free, the third stays):
  - the arm pushed as T with its power in the middle, S and arm both at 14 or both at 15, from 13 15 16 and 14 16 14, every place near: 397 of 405 impossible (proof), 8 open.
  - one block less for S, arm or hub, others at most what they have (or 14), pushers as T, B, J or A, the nearest places first: 14 16 14: 118 of 173 impossible, 55 open after 10 s; five loops at 44 and 45: 133 of 232 impossible, 99 open after 12 s. Nothing found.
  - the nearest 80 of those with 75 s each: 13 15 16: 24 impossible, 3 open; 14 16 14: 6 and 5; 15 15 15: 36 and 6. So two segments at a time hardly get further from there, for pushers within 2 lanes of where they are.
- **Older proofs that asked for power may say "impossible" too often**: core.py (`split.py`, `pair.py`, `lanes.py`, so also "the arm of the 41 at 14 and 15 impossible") and `need_power` in view.py (floors with power) did not know that a rod gives power around itself, and core.py forbade a rod or an observer to face glue of another segment. Fixed in both; those questions have to be asked again.
- **Moving the pushers of the arm towards the hub in the light loops of real flyers** (loads 41 and 42, S only 10 to 13; `slide.py` all at once, `creep.py` one at a time): no layout found. From 14 10 17 with the hub fixed: 1, 2 or 3 planes are impossible (6 to 18 s, blocks at most one lane from where they are); the others open after 50 s, also with 2 to 3 blocks more allowed.
- One segment free, one lane further: about 5 s per question with the computer full, half of that is making the model; core.py makes it twice as fast since 21:12. Pairs in `lighten.py` are a waste (of 45 that had to lose a block 43 stayed open).

- `walk.py`, 330 s, one process each on five loops of real flyers at 41 and 42 (arm at 16 or 17): none got lighter.
- **Next:** (1) ask the arm of the 41 again (`split.py`), as its proof does not count any more; the 41 has 10 14 17, so S has 4 and only the arm is too heavy. (2) `tees.py` with the lanes of two groups given (hub to S and S to arm) and all three free: that is what is left when two at a time are proven impossible. With the lanes given the third segment should not make it much harder. (3) The hub brings 6 pistons and is at 14 with 6 glue: another graph in which it brings only S gives it 3 to spare, which it could use for power of S and the arm. (4) With the twin of S: only torn states so far, so not known.

## What went wrong

- "How long the builder works" is an input of the network, but there are hardly any long builds in the log, so guesses for 40,000 steps (`FAR=40000`) were nonsense. Leave FAR at 5000 until there are some hundred.
- The computer is so full that a build takes 1.5 to 2.7 s. One graph per process, so 40 to 60 builds per command of 100 s.
- `nine_segments_two_at_15` without its front plate (segment 6, that moves nobody): 30,000 steps from the flyer, 2 seeds: 9 and 12 too many. So plates that move nobody may be useful, and the rules of `hunt.py` allow them.

## Next (for whoever goes on)

All in this folder, in the worktree on branch `lab-graphs`. The log of the new builds is `out/hunt/log.jsonl` (not in git, keep it), the last model `out/hunt/model.pkl`.

1. A round: `python -u hunt.py think 95 SEED 6,7,8,9,10,11,12 84` (learns 26 s, then looks at 30,000 graphs), then `python -u hunt.py build 100 5000` until nothing is left. Both stay under 2 minutes. `hunt.py show 2` lists the best.
2. After every two or three rounds `python -u hunt.py again 85 40000 12 SIZES`: do the graphs that are light after 5,000 steps stay the lightest? That is not measured yet.
3. Not written yet: a climb in which the guess chooses one of twenty changes, against `climb.py`, with the same number of builds and the same start. That gives the number of builds saved.
4. `known.py` again: does it now guess the large bank flyers right? `bank.py`: did it write any of them by itself?
5. Ask the network what makes graphs light: change one thing in many graphs and look at the guess.
