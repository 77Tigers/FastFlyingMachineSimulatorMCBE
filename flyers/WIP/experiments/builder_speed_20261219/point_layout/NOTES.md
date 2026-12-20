# Pistons as points: a layout first, then the blocks

The user's idea (2026-12-19): every piston (or segment) is a point in continuous space, forces pull the points to a good layout, and only then
come the blocks. Goal: the same PL much faster, above all for large graphs. The plan that was agreed on has 7 steps; this is what came out of each.

## 1. Can a formula predict the PL from the places of the pistons?

`formula.py FILE.jsonl` (965 flyers of 29 graphs, from very short to usual builds; fitted on all graphs but one, tested on that one).

- Weight of a segment = pistons that it carries + about 1.4 per block of length + width + height of the box around the pistons that touch it.
- **Power blocks must be points too**: without them the error per segment is 4.4 blocks, with them 3.1. A layout does not know which segment powers a piston; "the one that gets least heavy by it" gives 3.4.
- Ranking of the flyers of one graph (1 = perfect): 0.81 with the power known, 0.70 with the power guessed. PL within 2 for 64 to 74% of the lightest flyers.
- A shortest tree instead of the box is hardly better. How crowded it is does not matter, as these flyers are all possible ones.

## What a layout has to give

- **The places of the pistons are nearly everything.** With the pistons, the glue that they touch and the power of a known flyer, all connections can be made anew, one segment after the other, in
  0.5 to 4 ms: 200 of 200 times, with the same PL or 1 more (nineteen_segments_3bps, screw_12, light_screw_19, torus24). Only 30% of the glue is connection.
- **The builder cannot keep a layout if it connects while it places**: connections go through places where other pistons must come. Even with the perfect places a start weighed 34 instead of 16.
- **Loose flyers**: only the blocks that pistons need are there, the connections are an estimate ("ghosts", blocks that count and attract but are in nobody's way) until a few rounds are done. What cannot be
  connected then: who got stuck goes first the next time, and after 4 times one of its pistons goes out and is put in again the usual way. Without ghosts the flyer falls apart into clusters that never come together.
- **Places may be 2 blocks off.** From the places of a known flyer, each moved by up to 2 blocks at random, with 800 steps (0.3 to 1 s of one core): nineteen_segments weight 18.4 (known 15.8, usual 22 after 1500 steps),
  light_screw_19 22.1 (known 19.0, usual 32).

## 2. Moving the points

- Smooth: the box with a soft maximum, the PL with a soft maximum, power given out anew every 10 rounds, all points at once down the slope. 300 rounds take 5 to 30 ms.
- **Repulsion must be weak**: real pistons have 2 others within 1.5 blocks and 5 within 2.5. With a strong one the layouts were twice as large as real flyers.
- From random places it then finds the size of the real flyers: nineteen_segments 8 x 5 x 21 (real 6 x 8 x 23), torus24 10 x 14 x 15 (real 10 x 14 x 12).
- **Which piston makes which move matters as much as the places**: with the choice of the real torus flyer the score is 31.6, with random ones 35.
- **Hops** (other moves for some pistons, or a segment somewhere else, then 80 rounds; kept if better) help: light_screw_19 from 26.6 to 24.3 after 100 hops and 23.6 after 400, as good as the real flyer (23.6).
- 50 hops after 3 random layouts pay off best; 100 is the same, 200 and more cost more than they bring. Weaker or stronger repulsion, longer steps, more heat: no better.

## 3. Moving whole clusters in the builder: no

With loose flyers it is easy (nothing has to be cut): a group of pistons and their blocks moves by up to 2 blocks to the best place. From usual starts it changed nothing, and from layouts of
points it was 0.6x as fast (4 graphs; weight 21.9 and 21.7). The points have done that already. Deleted.

## 4. Building from a layout

`tools/src/construct/build/points.rs`: 3 layouts, 50 hops, every piston at most 2 blocks from its point, one loose round, then connect and go on as usual but with little heat (0.1 instead of 0.5).
For flyers with 10 segments or more that are built anew.

Seconds until a flyer with the known PL is there (8 threads, geometric mean; see `race`). The laptop's clock varies by up to 1.7x:

| graph | segments | known PL | before | layouts | and section 5 |
|---|---|---|---|---|---|
| torus24 | 24 | 28 | 67.8 | 12.3 and 22.2 (two runs) | 11.8 |
| light_screw_19_segments_333 | 19 | 19 | 17.2 | 1.5 | 0.41 |
| nineteen_segments_3bps | 19 | 13 | 9.0 | 1.4 | 0.47 |
| screw_12_segments_333_pl15 | 12 | 17 | 8.5 | 2.4 | 1.29 |
| human12 | 12 | 13 | 6.9 | 1.9 | 0.65 |

2 to 4 seeds each. The four graphs of 12 to 19 segments together: 5.6 times as fast with layouts, about 15 times with section 5. torus24: 6 times.
In the browser, after a change of one arrow of torus24: PL 25 after 3.6 s, 24 after 7 s, 23 after 17 s (with layouts alone 5, 13 and 29 s).

- Single builds of 1500 to 2000 steps on one core, mean weight before and after: light_screw_19 30.8 and 24.3, nineteen_segments 21.9 and 18.0, screw_12 26.8 and 23.4, human12 20.3 and 18.6, torus24 (3000 steps) 40.4 and 35.5.
- **Small graphs do not need it**: with 3 to 8 segments the layout takes longer than the whole build (mean 0.22 s instead of 0.11 s over 22 graphs; eight_segments_30_11 0.73 and 0.40 s).
- **The loose round is needed for full flyers**: torus24 got PL30 or less in 22 of 65 builds with one or three such rounds, in 3 of 36 without. The other graphs do not care.
- Very heavy graphs (nk_lat_n8: 20 segments, PL 45 to 67): no layout could be connected. Then it starts the usual way, so there is always a flyer. (With symmetry they can: section 7.)
- A penalty for connections that run through other blocks did not help; nor did places up to 4 blocks from the point.

## 5. Layouts when stuck: no. Where the time of a large build really goes: yes

- **A new build from the layout of the best flyer so far** (its points, then hops and all the rest) instead of from random places: better than anew from a PL17 flyer (weight 21.4 and 24.2 on
  light_screw_19, 33.8 and 35.4 on torus24), but going on from that flyer itself is better still (20.7 and 32.4). In whole searches it made no difference. Not built in.
- **The first builds were far too small.** A layout takes 0.3 s of a core, and then there were only 60 steps per core to use it: PL 42 on torus24, worth nothing. Now a build with a layout gets at
  least 1/8 of the usual steps. A quarter is a bit better for torus24 and slower for the others.
- **Everybody waited for the unlucky one.** One of eight builders that cannot place its last pistons tried for 2 s, the others for 0.03 s. Now it gives up after 20 failures.
- **Only two of eight builders connected flyers**, and if both failed, a start the old way took 3 to 4 s. Now all eight try, and after a failure there is a new layout, up to 4 times.
- The points move 2.5 times as fast with the same result: a cheap function instead of `exp`, no new memory at every step. Looking for the closest place stops when it cannot get better.
- The offsets that clash took a quarter of the time of a torus24 build, as the tables are too large for the processor's cache. The same lists of atoms come back again and again, so their clashes are kept.
- Plans and tables are kept between the builds of one search (also in the browser).
- Teams of 4 builders on one flyer are better than 8 flyers with a builder each (torus24 after 10 s: weight 33.1 and 35.6), 2 is in between and 8 is the same as 4. The browser has no teams, every worker builds its own flyer:
  that costs it about half of its speed on large graphs.

**Better connections of loose flyers: no gain.** On torus24, 20 of 24 segments cannot be connected after the loose round, whatever the others do, and 40 of 96 pistons have to be put in anew. Two things
were built against that: connections like on a circuit board (through those of others at a price that rises), and ghosts that find a real way around the blocks that are there. Then only 18 pistons had to be put in anew,
and on the other graphs 1 or 2 instead of 8, and the connected flyers were lighter (light_screw_19 35.1 instead of 39.2). But after the eight rounds the weight was the same. **What a flyer weighs when it is
connected hardly matters, how many steps come after that does.** Deleted.

## 6. The order of building: no difference (user's question, 2026-12-20)

Is it better to start at the back and work forwards? The order in which the pistons get their blocks: back first, front first, middle first or at random; and the order in which the segments are connected: back first, front first or
heaviest first. 24 to 80 builds each on light_screw_19, nineteen_segments and screw_12: the mean weights differ by 0.4 at most (error 0.3), in no fixed direction, and the time is the same. The thousands of steps after that wash it out.
(One segment at a time, finished before the next one starts, was no better either: ../NOTES.md, "The knot".)

## 7. Symmetry: yes, the largest gain since the layouts

Half of the builders look for a flyer that is its own image after half a turn or a quarter turn and a shift in time. The layout only moves one of two (or four) pistons, the others follow, and all later steps place the images too.

| graph | segments | PL | section 5 | with symmetry |
|---|---|---|---|---|
| torus24 | 24 | 28 | 11.7 s, 21,700 steps | 2.2 to 3.0 s, 1300 to 2100 steps |
| screw_12_segments_333_pl15 | 12 | 17 | 1.2 s, 10,300 steps | 0.41 s, 1400 steps |
| nk_lat_n5 | 28 | 25 | PL 31 to 34 after 5 s | 4.9 s |
| nk_lat_n8 | 20 | 37 | PL 45 to 67 | 5.5 s |

- light_screw_19, nineteen_segments and human12 have no symmetry of the whole graph and take the same time as before. Graphs under 10 segments take exactly the same steps.
- torus24 on 8 threads: PL 25 to 26 after 17 s in 8 of 8 searches. With the old builder the user got PL 23 after 10 minutes.
- **Records on the way** (banked): N_4 with PL 17 instead of 18 in 1.2 s (pl17/nk_turn_n4), N_8 with PL 33 instead of 34 (pl33/nk_turn_n8). nk_lat_n5 gets the PL 23 of the bank in 12 s.
- **Finding the images:** one segment gets any image, and the arrows give those of all others (`Symmetry::follow`). Guessing every image, as small graphs do, never works for 24 segments. The list is made once per graph, 2 to 9 ms.
- **Mirrors hardly ever work for large flyers**, turns do. Symmetries where more than 2 moves come from pistons that are their own image are left out: all of those would have to be in the very middle.
- If no symmetric layout can be connected, all builders go on without.
- **Going on from the best flyer keeps its symmetry** in half of the builders (`Builder::again`): torus24 after 17 s PL 25.4 instead of 25.75 on average, after 8 s 26.9 instead of 27.25 (8 searches).
- Going on from a flyer that was 23 or more lanes wide read it wrongly, as it did not fit the board any more. Fixed.

**How much symmetry do graphs without one have?** The largest part that half a turn can map onto itself, found by a greedy search (so at least this much): light_screw_19 18 of 19 segments and 63% of the moves,
nineteen_segments 16 of 19 and 74%, human12 10 of 13 and 36%, diamond_25 4 of 5 and 60%. And torus24 after a change of one arrow still has nearly all. Partial symmetry is not built; to be discussed with the user.

## Still open

- torus24: a layout with the real flyer's choice of moves scores 31.6, hops get to 33.4 at best. Better choices would help most there. The user got PL23 after 10 minutes in the browser with the old builder
  (banked: pl23/torus_24_segments_333).
- The formula says which segment is heavy, but not that a place is too full to connect.
