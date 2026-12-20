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
  least 1/8 of the usual steps. A quarter is a bit better for torus24 and slower for the others. (Half since section 9.)
- **Everybody waited for the unlucky one.** One of eight builders that cannot place its last pistons tried for 2 s, the others for 0.03 s. Now it gives up after 20 failures.
- **Only two of eight builders connected flyers**, and if both failed, a start the old way took 3 to 4 s. Now all eight try, and after a failure there is a new layout, up to 4 times.
- The points move 2.5 times as fast with the same result: a cheap function instead of `exp`, no new memory at every step. Looking for the closest place stops when it cannot get better.
- The offsets that clash took a quarter of the time of a torus24 build, as the tables are too large for the processor's cache. The same lists of atoms come back again and again, so their clashes are kept.
- Plans and tables are kept between the builds of one search (also in the browser).
- Teams of 4 builders on one flyer are better than 8 flyers with a builder each (torus24 after 10 s: weight 33.1 and 35.6), 2 is in between and 8 is the same as 4. The browser had no teams, every worker built its own flyer:
  that cost it about half of its speed on large graphs. (Teams there too since section 9.)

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

## 8. Soulmates: segments that play the same part (user's idea, 2026-12-20)

Soulmates have the same word, maybe later, and the same arrows towards them. They may be turned, mirrored and of the other material. The idea: what works for one works for all of them. How many there are: ../NOTES.md, last section.

**Are they alike in good flyers?** 48 builds each of 6 graphs, without symmetry. Per pair of soulmates: how many pistons are at most 1 block off, with the best turn and shift. Light flyers are more alike than heavy ones in all
6 graphs: correlation with the weight -0.25 to -0.74. The same division of the work (which piston makes which moves): -0.06 to -0.59. (Light flyers are also more compact, which alone makes them look more alike.)

**What was built, and what it is worth.** Single builds without symmetry, 32 to 64 each, the middle weight (and the mean of the lightest quarter):

| graph | before | same division of work | and the same shape |
|---|---|---|---|
| nk_lat_n8 | 78.8 (71.7) | 47.1 (43.7) | 46.7 (43.3) |
| nk_lat_n5 | 44.5 (41.6) | 34.2 (32.4) | 34.0 (32.2) |
| torus24 | 37.9 (35.9) | 37.3 (35.2) | 37.0 (35.1) |
| screw_12 | 24.3 (23.1) | 24.3 (21.6) | 23.1 (22.0) |
| light_screw_19 | 24.7 (23.6) | 26.1 (22.6) | 24.8 (21.6) |
| nineteen_segments | 18.3 (17.7) | 18.0 (17.2) | 17.9 (17.1) |

- **The same division of work: yes** (`mates.rs`). A segment shares out its moves like a soulmate that has done so already. It costs nothing, and the spread gets wider: one choice is good for all or bad for all, and only the good ones
  survive. So **half of the builders** do it (the odd ones). With all of them human12 needs twice as long, as a bad choice for all is hard to leave.
- **The same shape: no.** All soulmates start with one shape, each turned its own way and in its own place; after every step the points go 5% towards the mean of the shapes, with the turn that fits best; half of the changes to the division
  of work are made for all soulmates at once. A bit lighter in single builds (1%), no difference in the race. 30% instead of 5% is worse on two of three graphs. Deleted.
- **Copying the shape of a lighter soulmate in the finished flyer** (a squeezer: take the pistons of a segment out, put them in like those of the soulmate, with the turn that is closest): with random starts it helps a lot
  (light_screw_19 25.5 to 23.2, screw_12 24.2 to 23.1; nothing on nineteen_segments, human12 and the largest). When soulmates start alike the more turns it gets the worse (28.8, 29.2 and 29.7 over 7 graphs). Deleted, and with it
  the plan to keep good shapes from other flyers: that would have used the same squeezer.
- More layouts (8) or hops (100, 200) with soulmates: no better, except light_screw_19 (22.6 instead of 24.8 with 100 hops).

The race, before and after, seconds (steps) to the known PL:

| graphs | seeds | before | after |
|---|---|---|---|
| 10 graphs of up to 6 segments | 16 | 0.172 (7897) | 0.170 (7699) |
| human12, light_screw_19, nineteen_segments, screw_12 | 20 | 0.751 (1741) | 0.672 (1784) |
| torus24 | 32 | 2.44 (1232) | 2.80 (1519) |
| nk_lat_n5, 28 segments | 32 | 2.72 (2686) | 1.87 (1642) |
| nk_lat_n8, 20 segments | 8 | 9.84 (13115), 1 missed in 25 s | 1.20 (371) |
| torus_flip5 | 8 | 17.7 (14665) | 14.0 (11170) |
| torus_more9 | 8 | 10.0 (14192) | 16.6 (19596) |

So it is worth it where the division of work is what makes a flyer heavy (the nk_lat graphs, all segments play the same part), and makes no clear difference elsewhere. The two edited torus graphs differ 2x from run to run with 8 seeds.

## 9. Teams in the browser, and quick plans (2026-12-20)

**Builders are a crew** (`build/crew.rs`): every builder runs the same program with its own random numbers, and at some points they tell each other what they have, as bytes. On the computer they are threads, on the page workers with a
line (`MessageChannel`) to each other one. So both do the same now, and the same graph gives the same flyer in both. Messages cost 10 to 20% of the time in Edge. While a builder waits, `gc_go` returns 2 and is called again when
something arrived.

- **The smallest build with a layout: half of the usual steps** (`LEAST`, was an eighth). The mean PL after so many seconds, 6 seeds each:

| graph | an eighth: 1, 2, 3, 5 s | half: 1, 2, 3, 5 s |
|---|---|---|
| torus24 | 36, 28.8, 28.7, 27.8 | 51, 27.2, 25.7, 25.7 |
| light_screw_19 | 18, 17, 16.8, 16.5 | 16.7, 16.3, 16, 16 |
| nineteen_segments | 12.7, 12.3, 12.2, 11.8 | 12.3, 12.2, 12.2, 12 |
| screw_12 | 16.7, 16.3, 16, 16 | 16.3, 16, 16, 15.8 |
| nk_lat_n5 | 34, 26.3, 25.2, 23.8 | 27.8, 25.5, 24.8, 23.8 |
| nk_lat_n8 | 46, 36, 35, 33.8 | 38, 35, 34, 33 |
| torus_flip5 | 41.8, 31.7, 31.2, 29.8 | 49.5, 30.2, 28.3, 28.2 |

  The whole usual steps are better again for the nk graphs and worse for the others. One builder per flyer instead of teams of 4 is worse on torus24 and the nk graphs, also with these steps.
- **A build could lose its lightest flyer** between two rounds, when the worse half goes on with the flyers of the better half. Now it is kept.
- The page compiles the constructor once for all its builders, so it is fast from the start of the next build on.
- **The plan took longer than the build.** nk_lat_n8: 24 s of one core, and on the page every builder made it in full, so there was no flyer for half a minute. `race` never counted that. Nearly all of it went into clashes of places
  where a block does nothing for the piston. Now it first looks whether a block carries or powers it, and only then whether it clashes there: 0.5 s, with the same flyers (nk_lat_n5 1.5 s to 0.07 s, torus24 0.14 s to 0.05 s).

The page in Edge, the mean PL after so many seconds (5 seeds, the last two rows 3; a dash: not every seed has a flyer yet):

| graph | before: 1, 2, 3, 4, 5 s | now: 1, 2, 3, 4, 5 s |
|---|---|---|
| pentagon_3 | 13, 13, 13, 13, 13 | 13, 13, 13, 13, 13 |
| triangle_333 | 18, 17, 17, 17, 17 | 17.2, 17, 17, 17, 17 |
| pull_triangle_333 | 26, 25.2, 25.2, 25, 25 | 25.2, 25, 25, 25, 25 |
| zigzag_333 | 25.2, 24.2, 24, 23.8, 23.8 | 25, 24.6, 24, 24, 24 |
| human12 | 18.2, 13.2, 13, 13, 13 | 14.6, 13.4, 13, 13, 13 |
| nineteen_segments | 16.6, 12, 12, 12, 12 | 15.8, 12.2, 12, 12, 12 |
| light_screw_19 | 26.6, 16.8, 16.8, 16.6, 16.6 | 23.2, 16.4, 16.4, 16.4, 16.4 |
| torus24 | -, -, 28.4, 26.6, 26 | -, -, 27, 26, 26 |
| nk_lat_n5 | -, -, -, -, 33.4 | -, 33.3, 24.4, 24.4, 24.4 |
| nk_lat_n8 | nothing for about 30 s | -, -, 44, 40.7, 35.3 |

## Still open

- **Nearly symmetric graphs.** One arrow of torus24 changed (torus_flip5, torus_more9): no symmetry is left, and PL 28 takes 6 to 18 s instead of 2 to 3. Partial symmetry could help: every arrow has an image or has none. The largest part that
  half a turn maps onto itself is 18 of 19 segments and 63% of the moves in light_screw_19, 16 of 19 and 74% in nineteen_segments, 10 of 13 and 36% in human12.
  **Hardly needed after an edit:** the page goes on from the flyer that was there. From pl23/torus_24_segments_333 both edited graphs get PL 25 to 27 in 0.3 to 3 s (3 seeds each), lighter than the PL 28 that takes so long from scratch
  (3 seeds of torus_flip5, about 12 s: PL 28 to 30 from scratch, 25 from the old flyer). Partial symmetry would only help with a nearly symmetric graph that has no flyer yet.
- torus24: a layout with the real flyer's choice of moves scores 31.6, hops get to 33.4 at best. Better choices would help most there. The user got PL23 after 10 minutes in the browser with the old builder
  (banked: pl23/torus_24_segments_333).
- The formula says which segment is heavy, but not that a place is too full to connect.
