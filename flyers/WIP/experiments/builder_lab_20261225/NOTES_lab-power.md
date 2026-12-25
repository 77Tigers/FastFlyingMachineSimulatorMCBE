# lab-power: power at the wrong time

2026-12-25, from 03:15. Errors are one standard error, weights are per segment, builds of 2500 steps unless it says otherwise. "Three cores" are five_segments, six_segments and mmwmmw_core (all 3.33 bps).

## Where power hurts (upper bounds: a part of the rule left out, those flyers do not fly; three cores, 20 seeds)

| Power does no harm to a piston that | gain |
| --- | --- |
| has to retract | +0.03 +- 0.05 |
| **is a pusher that waits right behind the block that it will push** | **-1.21 +- 0.39** (-0.44, -1.51, -1.67) |
| is a pusher that waits somewhere else | -0.16 +- 0.17 |
| is a puller that waits right in front of its block | -0.08 +- 0.09 |
| is a puller that waits somewhere else | -0.07 +- 0.29 |
| all of them | -1.51 +- 0.13 |

So it is one case. And in 799 of 807 wrong moments counted in such flyers the power is a block of the victim itself, and another *pusher* (of another column) moves the victim at that tick; only 24 of them beside a puller. The
piston would do the work of the other one: two columns with the same power are really one column, in which everyone must be able to take every turn.

## Follows from that

- The price of the rule is that a segment that powers its own pushers must have them in one column. Flyers that keep to that are lighter: the lightest quarter of 48 builds has fewer and larger columns, and fewer power blocks (2.5 against 3.2).
- The builder chose the shares evenly among those that have the first move: a column of all four pushers in 1 of 8 cases.

## Idea 1: shares by their price (in the builder)

A share is as likely as `8^-(blocks that it takes)`: a power block per column, one per piston more if neither the victim nor the bringer can power it, and the glue beyond one block per piston. `likely` in `build/tables.rs`.

| Graph, steps, seeds | weight | time |
| --- | --- | --- |
| five_segments, 2500, 16 | -0.45 +- 0.20 | x0.86 |
| mmwmmw_core, 2500, 24 | -1.08 +- 0.32 | x0.93 |
| seven_segments, 2500, 24 | -1.15 +- 0.20 | x0.92 |
| six_segments, 2500, 24 | -1.35 +- 0.28 | x0.76 |
| wave7, 2500, 16 | -2.35 +- 0.53 | x1.22 |
| ring8, mv4, 16 | the same flyers | x1.0 |
| the first four, 10000, 12 | -0.26 +- 0.10 (0.00, -0.31, -0.25, -0.50) | x0.88 |
| loop_of_3_two_at_15, 4000, 24 | -0.12 +- 0.09 | x0.89 |
| mixed_screw, 4000, 14 | -0.18 +- 0.20 | x0.90 |
| thirteen_segments, 4000, 8 | -0.07 +- 0.19 | x0.95 |

On the way: only "large columns first" (8 per move) gives the same at 3.33 bps but +1.55 +- 0.46 on seven_segments, where a column of three can only be powered by a third segment. 3 instead of 8: -0.80 instead of -1.01 on the four. 64: no
difference on the large ones.

On graphs of the bank that were not looked at before (5000 steps, 4 seeds): the blocks above 14, summed over the segments, and the weight, before and after.

| Graph | above 14 | weight |
| --- | --- | --- |
| climbed_six_all_at_15 | 22.2 -> 17.2 | 17.71 -> 16.88 |
| loop_of_3_two_at_15 | 5.0 -> 3.5 | 13.89 -> 13.73 |
| loop_of_6_backs_at_15 | 15.5 -> 8.5 | 14.34 -> 13.80 |
| loop_of_6_two_at_15 | 12.2 -> 12.0 | 14.41 -> 14.38 |
| nine_segments_two_at_15 | 30.2 -> 15.8 | 17.31 -> 15.58 |
| one_chain_11_segments_333 | 7.5 -> 6.8 | 14.20 -> 14.00 |
| six_segments_333_pl15 | 12.2 -> 9.8 | 16.00 -> 15.58 |

The PL15 flyers of the bank mostly share out their moves like that too: three or four pushers in one column with a redstone block of the victim. The exception is always the first push on its own (by a third segment or the own redstone) and the
others by an own observer.

**What is left of the upper bound** with this (three cores, 24 seeds): waiting pushers -0.39 +- 0.23 (was -1.21), everything about power at a wrong time -0.66 +- 0.33 (was -1.51).

## Gave nothing

- Taking out all pistons of one power block together in a quarter of the "replace" turns: +0.12 +- 0.10 (seven graphs, 20 seeds).

- One column of pistons that different segments bring (two arrows made one dot): +0.02 +- 0.03 (four graphs that have such arrows, 24 seeds).
- A push that is too heavy or blocked does no harm in the simulator (the piston stays in and forgets it at the next tick without power). But the wrong moments are ticks at which the victim does move, and a failed push is not clean by the standard of
  the bank (`bank_add.py`: no extension failures). Dropped.
- Other numbers for the price (seven graphs, 20 seeds): 16 instead of 8: +0.08 +- 0.06, 4: +0.16 +- 0.06.
- Other turns for the squeezer that shares out anew, now that it gets good shares more often: 16 instead of 7: +0.12 +- 0.06, 3: +0.08 +- 0.08.

### After the merge with lab-round3 (from 07:50; gc-both against it with one change, seven graphs below 10 segments, 2500 steps, 24 seeds)

- Pullers always look for power through glue of others (now in one turn of four): -0.08 +- 0.07, time x1.06; large graphs, 4000 steps, 6 seeds: -0.11 +- 0.09, time x1.04. The time alone would bring as much.
- All pistons of a column put in one after the other: -0.08 +- 0.08; the largest columns first: +0.09 +- 0.09.
- Other numbers in the price: a third segment counts 2 instead of 1: +0.15 +- 0.16, 0.5: 0.00 +- 0.03; more glue counts 2: -0.07 +- 0.14; few ways to be powered count too (1 / ways): +0.05 +- 0.13.
- Pistons choose anew which of the blocks that are there they need, so that others can go: in 18 finished flyers 8 blocks of 2600. The flyers are tight already.

### What light flyers have in common now (40 builds each of six_segments and nine_segments)

The weight goes with the glue (correlation 0.93 and 0.98), with power only +0.33 and +0.52, and how the moves are shared out (own power, third segment, number of columns) no longer says anything (up to 0.25). So with the shares right, power at a wrong time is not
what makes the difference any more.

### Pulls need a third segment

At 3.33 bps a puller of a mmmmww segment V, brought by S, must fire 2 ticks before V moves and must be without power two ticks later. The bringer S moves along with it all the time before that and would fire it too early, and so would V. So only a segment
that makes its first move at that tick can do it (a redstone block of the third phase), or power through glue. Every pull is a place where three segments meet; `spots` shows the same, one kind of piston with one source.

### The law of power at 3.33 bps

A piston stays where it is for 4 ticks and has to make its 4 moves in the other 8, one every other tick: there is only one way in which it can go, and no time to hold it out longer. So for every tick f at which a piston fires, whatever it pushes or pulls and
whoever carries it, there are the same 8 of 25 sources that have power at f (all 15 ways of moving 4 times in 6 turns, still or pulse; counted over the whole cycle):

- a redstone block of a segment that **starts to move at f after a rest**, or
- an observer of a segment that **made its first move after a rest at f - 2**.

Of the other 17, 7 are wrong at only one tick. A segment mmmmww has one start, so it can fire one turn with redstone and the next one with an observer. With the phases 0, 4, 8 every turn has exactly one phase that can fire it.
A pusher waiting with the victim's own power is the only exception, by taking turns in a column. What follows:

- Holding a piston out, another moment of the same source, or another segment of the same phases gives nothing: there is one phase per turn, and the builder has it already (`spots`).
- mmwmmw, mmmwmw and so on have two starts and can fire twice as many turns.
- A pull at move k of mmmmww (brought from 2k ticks later) needs a source that starts 2k - 4 ticks after the victim, or an observer of one that starts 2k - 6 after it. For the usual pull at the fourth move that is the phase of the victim's own pushers. For a
  pull at the second move it is the victim itself: then only two segments have to meet.

### Room for the others of a column (no)

The first piston of a column got a price for a power block that has no room for all others beside it: +0.07 +- 0.10; half of that price: -0.01 +- 0.10; with 10 places tried in place of 4: -0.07 +- 0.10, time x1.18; 10 places alone: 0.00 +- 0.10, time x1.19.

### Longer builds from nothing (gc-both, 40,000 steps, 3 seeds; blocks above 14, mean and least)

loop_of_3_two_at_15 3.0, **2** (as good as the flyer of the bank); six_segments_333_pl15 4.3, 4; nine_segments_two_at_15 4.7, 4; one_chain_11 6.0, 4; loop_of_6_two_at_15 8.0, 6; loop_of_6_backs 9.0, 6; six_segments_three_at_14 9.7, 9; climbed_six 11.0, 8.

**loop_of_3_two_at_15 stops at 2 too many**: 30 builds of 40,000 steps (5 s each): 2 too many in 4, 3 in 8, 4 in 10, more in 8. 8 builds of 160,000 steps: 2 in 2, 3 in 4, 5 in 2. Never 1. More work on this graph alone does not look worth it.

### Pulls at the second move, with the victim's own power (no)

In loop_of_3_two_at_15 one or two pulls at the fourth move became pulls at the second move by the own pusher, so that only two segments meet (11 graphs, 10,000 steps, 4 seeds): 25 blocks above 14 at best, 57 at worst, 15.9 to 18.9 per segment. The same graph
unchanged has 3.5 above 14 on average after 5000 steps (4 seeds, before the merge). So what a pull is good for is the reaching back, not its power.

## State at the end (08:30)

One change is in the builder: a59b45e7, already in lab-round3. Nothing after it helped, and `tools/` here is the same as in lab-round3.

## Next, in this order

1. Power is not what is left to win: glue is. A trick for the core has to shorten the way back of the loop.
2. Graphs with segments that have two starts (mmwmmw, mmmwmw) beside the loop of mmmmww: one power block of them can fire twice as many turns. Only reasoned, not built.
3. "Pullers always look for power through glue of others" if that search ever gets cheaper: -0.09 at the same steps.
