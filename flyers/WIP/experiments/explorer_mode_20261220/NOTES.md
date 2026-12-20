# Explorer mode (2026-12-20, branch explorer-mode)

Goal of the user: a build that may change the graph too, a little at a time, to find the flyer with the lowest PL that is as fast as the one it starts
from. Anything may change: arrows, when segments move, how many there are, the cycle.

Use: the tick box "Explorer mode" on the page, or `graph-construct explore FLYER SECONDS [SEED] [OUT] [--without honey,rod]`.
Code: `tools/src/construct/build/explore.rs`, `ways.rs` (what pistons can do between segments of which only the moves are known).

## How it works

1. **A graph is only its words** (when each segment moves). The arrows are free: the plan has every way in which any segment can move any other, so the
   squeezers change the arrows on their own. With many segments a segment may only get pistons from the 4 closest ones and those that it has already.
2. **A change** is one of: nothing (only squeezers), another word for a segment, a segment goes, is split in two, is joined to one with the same word,
   only those around one place stay, or the cycle gets longer or shorter by a part in which every segment makes its share of the moves.
3. What is left of the flyer stays where it is, the missing pistons are put in again, then come 300 steps of squeezers with a falling heat.
4. **A pool** has the 6 lightest flyers of every size (cycle and number of segments), each with other words. A flyer with one more segment is heavier at
   first, so sizes are not compared with each other. The next one to change is the lightest of 3 random ones; each time that it was the start makes it
   less worth.
5. Eight builders work in step and tell each other their new flyers. They are sent as layouts: reading them by simulation took 72% of the time.
6. Plans: what pistons can do for two words is worked out once (`Memory`), so the plan for a changed graph takes 1 to 3 ms. That memory is thrown away
   at about 100 MB.

## What it finds (8 threads)

| start | speed | PL at the start | in 10 to 20 s | in 60 s | best known |
|---|---|---|---|---|---|
| hexagon, 6 segments | 2.5 bps | 10 | 7 | 6 | 6 |
| pentagon, 5 segments | 3 bps | 13 | 11 to 13 | 11 to 12 | 11 |
| zigzag, 4 segments | 3.33 bps | 24 | 17 to 19 | 16 to 17 | 15 |
| torus, 24 segments | 3.33 bps | 23 | 18 to 21 | | 15 |

So from a small start it gets to the best known PL or 1 above in a minute. Those records took hours of background search before.

## What made no difference

Each measured against the version without it, on 3 to 5 starts (10 to 60 s, 1 to 3 seeds); all within luck, so the simple version stayed:

- giving up early on changes that look bad; more or fewer steps after a change (600 instead of 300); longer trials when nothing is changed;
- keeping 3 or 15 flyers of a size instead of 6; picking out of 6 instead of 3; other penalties for flyers that were tried often;
- groups of builders that share less often with those far away;
- words with all moves in a row proposed more often (they are the lightest from 3 bps on, but it finds them without help).

The changes themselves (5 starts, 20 s, 2 seeds, mean PL): all of them 11.9; without the one that keeps only a part of the flyer 13.3 (the torus stays at
23 then); without joining 12.3; without another cycle 12.0.

Usual builds give the same flyers as before, byte for byte (20 test graphs), in 5 to 17% less time.

Cycles longer than 16 ticks are left out: a plan takes 2 s there, and they never gave anything.

## Without some blocks (branch allowed-blocks)

A timing may have a line `without honey rod`. Power: those spots are never made. Glue: all segments get the same one. Pistons and sticky pistons: only explorer
mode leaves them out (no pushes or no pulls), since elsewhere the arrows of the graph say which ones there are. If the flyer that explorer mode starts from
has such blocks, any flyer without them is better. Until there is one, three of four changes are a new flyer altogether: a few segments whose words are turns
of one or two random ones (the words of the old flyer may not work with pushes or pulls alone). Once there are flyers that will do, such new ones are too
heavy to be kept (3 of 1000).
2.5 bps from the hexagon in 4 s: PL 7 without slime or honey, 7 without rods, 8 without observers or redstone blocks, 9 without sticky pistons, 10 without
normal pistons.

## Speeds between those in the bank

75 s each from random words, one seed (a temporary switch gave explorer mode another speed to start from):

| moves / cycle | bps | PL | lighter and faster in the bank |
|---|---|---|---|
| 2/11 | 1.82 | 7 | 2.5 bps at PL 6 |
| 3/16 | 1.88 | 16 | same |
| 1/5 | 2.0 | 7 | same |
| 3/14 | 2.14 | 13 | same |
| 2/9 | 2.22 | 8 | same |
| 3/13 | 2.31 | 13 | same |
| 4/15 | 2.67 | 23 | 3 bps at PL 11 |
| 3/11 | 2.73 | 12 | same |
| 2/7 | 2.86 | 16 | same |
| 5/16 | 3.13 | 28 (only 28 s) | 3.33 bps at PL 15 |
| 5/14 | 3.57 | 23 | 3.57 bps at PL 20 |
| 4/11 | 3.64 | nothing found | 3.75 bps at PL 23 |

So none of them is a record. The simple cycles 1/6, 1/4, 3/10 and 1/3 are the light ones; with more moves in a cycle that are not evenly spread, a flyer gets
heavier at once. Nothing above 1.67 bps came below PL 6.

## Records per category

From the lightest bank flyer of every speed, 75 s with the blocks left out, then 150 s more from the best of each category (8 threads, one seed each). In
bold what went into the bank; the others were known.

| bps | only pushes | only pulls | no observers | only observers | all blocks |
|---|---|---|---|---|---|
| 2.5 | 9 | 9 | **7** (was 9) | 9 | 6 |
| 3 | **14** (was 15) | **17** (was 102) | 12 | **14** (new) | 11 |
| 3.33 | 17 | **24** (new) | 15 | **19** (was 43) | 15 |
| 3.57 | 23 | **32** (new) | **22** (was 23) | **25** (new) | 20 |
| 3.75 | 24 | **39** (new) | 23 | **30** (new) | 23 |

- Pulling alone costs the most: 6 to 16 PL above the best flyers from 3 bps on. Pushing alone costs 1 to 3, and no observers 0 to 2.
- With all blocks nothing beat the bank. The lightest flyer at exactly 2 bps went from PL 10 to 7 (banked), but 2.5 bps at PL 6 is better.
- `without redstone` first left redstone blocks between a piston and what it pushes (they keep it from sticking); fixed, with a test.
