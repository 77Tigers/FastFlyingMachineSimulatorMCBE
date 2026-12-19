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

| graph | segments | known PL | before | now |
|---|---|---|---|---|
| torus24 | 24 | 28 | 67.8 | 12.3 and 22.2 (two runs) |
| light_screw_19_segments_333 | 19 | 19 | 17.2 | 1.5 |
| nineteen_segments_3bps | 19 | 13 | 9.0 | 1.4 |
| screw_12_segments_333_pl15 | 12 | 17 | 8.5 | 2.4 |
| human12 | 12 | 13 | 6.9 | 1.9 |

2 seeds each; the first four together 5.6 times as fast, torus24 3 to 5.5 times. In the browser, after a change of one arrow of torus24: PL 25 after 5 s, 24 after 13 s, 23 after 29 s.

- Single builds of 1500 to 2000 steps on one core, mean weight before and after: light_screw_19 30.8 and 24.3, nineteen_segments 21.9 and 18.0, screw_12 26.8 and 23.4, human12 20.3 and 18.6, torus24 (3000 steps) 40.4 and 35.5.
- **Small graphs do not need it**: with 3 to 8 segments the layout takes longer than the whole build (mean 0.22 s instead of 0.11 s over 22 graphs; eight_segments_30_11 0.73 and 0.40 s).
- **The loose round is needed for full flyers**: torus24 got PL30 or less in 22 of 65 builds with one or three such rounds, in 3 of 36 without. The other graphs do not care.
- Very heavy graphs (nk_lat_n8: 20 segments, PL 45 to 67): no layout could be connected. Then it starts the usual way, so there is always a flyer.
- A penalty for connections that run through other blocks did not help; nor did places up to 4 blocks from the point.

## Still open

- torus24: a layout with the real flyer's choice of moves scores 31.6, hops get to 33.4 at best. Better choices would help most there. The user got PL23 after 10 minutes in the browser with the old builder
  (banked: pl23/torus_24_segments_333).
- The formula says which segment is heavy, but not that a place is too full to connect.
