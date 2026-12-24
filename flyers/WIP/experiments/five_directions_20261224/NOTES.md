# Five directions (2026-12-24, 14:13 to midnight)

**Goal (user):** split the time about evenly over the five directions, more for the promising ones. Think a lot per minute. Branch `five-directions`.

1. **Why speed costs push limit.** The lightest segment, pair and three that can do their jobs, for 3 and 3.33 bps. A floor, or what the back of a lighter flyer looks like.
2. **A different back for PL14 at 3.33 bps.** Not the loop of three pushes, which weighs 43.
3. **One piston that moves two segments at once.** Where does it save push limit?
4. **Cut and join at every speed** (3.57 to 4.4 bps), also PL18 at 3.57 bps.
5. **The smallest flyer at each speed**, in blocks.

## Rules

- Rows of the table one at a time, about 45 minutes each; what comes up in between is one line under Later.
- Searches in the background, 10 to 15 minutes each, half of the cores; think in the meantime. No subagents.
- Bank after the 80 cases whatever is a record, smaller or a new graph within PL+2. Never edit the simulators. No merge into master without the user.
- Commit after every row.

## Table

| Direction | Question | Status |
| --- | --- | --- |
| 1 | What does one segment cost at least, by what it has to do? | done: chain 2.5 per move, loop 3m + 4 |
| 5 | The smallest flyer per speed: what is in the bank, then `small.py` for every speed | todo |
| 3 | Which flyers have fewer pistons than 2v / (5 - v), and what does it cost them? | done: it saves blocks, not push limit |
| 4 | Cut and join the best flyers from 3.75 to 4.4 bps | open: PL36 at 4.17, PL44 at 4.29 |
| 2 | Every small back with its price, only the light ones built | todo |
| 1, 4 | Pistons that fire twice per cycle in the builder, for the speeds in between | paused: works, no record, see 5 |
| 2 | **Q1. How light can the very back be, if everything else is free?** Per number of pulls, 0 to 4 | open |
| 2 | Q2. Which rule stops the core of three at 43? One rule off at a time | todo |
| 2 | Q4. Which graphs reach 14 on paper? A true minimum per segment, loops up to 6 | todo |
| 2 | Q3. How far does help from the front travel: only to neighbours? | todo |
| 2 | Q5. Does symmetry cost anything? | todo |

## 1. Why speed costs push limit

`tools/chain_floor.py MOVES CYCLE` asks the solver for the lightest *endless chain*: all segments the same, each a bit later (`--lag`) and further on than the one before, and pushed by
the next one. All segments then weigh the same, so there is nothing to balance. m = moves per cycle of 2m + 4 ticks.

**The front of a flyer costs 2m + 2 * (m / 4, rounded up).** Exact for one layout (sheets right behind each other), found and built up by the solver for m = 3 to 8:

| m | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | --- | --- | --- | --- | --- | --- |
| bps | 3 | 3.33 | 3.57 | 3.75 | 3.89 | 4 |
| lightest chain | 8 | 10 | 14 | 16 | 18 | 20 |
| lowest PL | 10 | 15 | 19 | 22 | 27 | 30 |

Every segment is a flat sheet: one block of glue per piston, and for every four pistons a block of power between them with a block of glue that holds it (for m = 4 a plus). The pistons sit
between two sheets. They ride with the front one until they fire, two moves later the back one is right behind them and takes them along. All m pistons are
powered all the time; which one fires is up to the order of updates, and as the sheet then moves the others have to wait. So per move: 1 piston, 1 glue, 1/4 power, 1/4 glue to hold it = 2.5.

**The loop at the back costs about 3m + 4.** In the chain each segment lies 2 blocks further back than the last one was. A loop has to come out m blocks further
forward after going once around the cycle, with (m + 2) / 2 segments. So each segment has to reach back about 4 blocks, and needs a second sheet there that carries the pistons: half a block per move if a row of glue has a
row of pistons on both sides. 1.5m for its own sheet, 0.5m for the second one, 4 to reach it, m pistons: 3m + 4. That is 16, 19, 22, 25, 28, 31, 34 for m = 4 to 10. The best flyers have
15, 19, 22, 27, 30, 35, 38: up to 3.75 bps they are there, **above that there are 2 to 4 to gain**.

## 3. One piston that moves two segments

**PL >= m * (1 + blocks per piston)**, exactly. Every shot moves some segments, and the pistons and blocks of all of them count in it. Add up over a cycle: every segment is moved m times, so
the shots carry m * (all pistons + all blocks) together. There are as many shots as pistons, and none carries more than PL. Holds for all 245 flyers of the bank that were tried, many are exactly on it.

So a shot that moves two segments is no gain by itself: it carries both. It only helps if the flyer then has fewer blocks *per piston*, and with fewer pistons it has more. All the
smallest flyers do share shots, though: fewer pistons and fewer blocks in all. It belongs to direction 5, not to low PL.

What could help is a piston that fires **twice** per cycle: then there are more shots than pistons. There is only time for that in cycles with two rests of 4 ticks, see 5.

## 4. Longer builds

The builder with many more steps (1,200,000 in place of 100,000, 2 to 4 minutes): **4.17 bps PL36 (was 38), 4.29 bps PL44 (was 45)**, both banked. 3.89 and 4.0 bps stay where they were. Other price growth: no difference.
Polishing the old flyers with the solver (13 min each) makes segments lighter but not the heaviest.

## 5. Pistons that fire twice per cycle

A cycle of a short and a long round, like `mm ww m ww` (2.14 bps) or `mmm ww mm ww` (2.78), has time for two shots per piston. The builder, the import and the export now know roles
with several shots (`physics.rs: Shot`), and so do `exact_layout.py` and `tiny.py`. A cycle of 2m + 4 ticks has time for one only, so nothing changes there.

- It works: random phases with free arrows, 5 segments at 2.14 bps, 30 to 40 s: PL15 before, PL10 with it; the explorer made PL9 with 4 segments.
- **No record.** 2.14 bps PL9 (2.5 bps has PL6), 2.78 bps PL14 (3 bps has PL10). A ring in which each segment is pushed by the one 4 ticks later and pulled once by the one before (`rounds.py`):
  2.14 bps PL11, 2.78 bps PL14, but the same ring at 3 bps PL13. So the round trip is not lighter at the speeds in between. Chains hanging off the ring made it heavier in 30,000 steps.
- Not tried: 3.18 and 3.46 bps. Not known to the estimate of the page. `cargo test` was not run yet after the change. 2.73 bps (`eight_segments_30_11`) is worse in a build of 2000 steps (PL16, was PL13), as there is more to choose from.

## 6. PL14 at 3.33 bps: questions that make the search smaller

The core of three (busy segment, back, pusher of the back) weighs 43 in the PL15 flyers and may weigh 42. On paper it is 46 less the pulls that the front does for it: three pulls at slot 3 give 43, 42 takes a
fourth one, at slot 1, by a puller that reaches 3 blocks back. `core_hunt.py`, 17 graphs with random pulls: 46 at best in short builds (`0_6p_5_7p5p`: 15 15 16), more pulls made it heavier.

A good question is about something that every PL14 flyer has, or makes the problem easier on purpose: a "no" then rules out a whole family. The five are Q1 to Q5 in the table (user, 16:10: start with the very back).

## Later


