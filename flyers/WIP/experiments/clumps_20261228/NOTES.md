# The tiling with 2 pushes and 2 pulls as a back (28 December 2026)

The user: "take the 2 push 2 pull tiled extensions and try to use them in real flyers." At 3.33 bps that tile is 4 glue and 1 redstone at PL10 ([tilings](../tilings_20261228/NOTES.md)). The first test: cut pieces ("clumps") out of the tiling, give the segments at the
edge other movers from the clump, and see on paper which clumps could be light.

**Tools here:** `clump.py` (chooses places and movers with the least weight on paper), `built.py` (builds its graphs, from nothing and from the blocks of the tiling), `power.py` (who powers whose pistons in a tiling), `control.py` and `edge.py` (does the builder keep a piece as it is), `hole.py` (a cut-off back).
New in the shared tools: `graph-construct tile .. -o X.txt` writes a piece as text, and `build --from X.txt` goes on from it, although a piece cannot fly.

## The tile
Moves 1 and 2: pushes by one neighbour that starts 4 ticks later. Moves 3 and 4: pulls by two others that start 6 and 8 ticks later. So start times of both halves meet in it. Its redstone powers its own two pushers and one puller each of two *other* segments (`power.py`): a segment at the edge loses power too, not only movers.

## Small clumps: no
| places | on paper too many for 13 | built, the lightest level |
| --- | --- | --- |
| 12 | 3 | 20.5 |
| 18 | 7 | 20.9 |
| 24 | 7 | 21.9 |

- Paper is far too kind. What a segment of the clump of 12 has (`parts`): 6 glue for pistons, 5 glue that only connects, 3 redstone, 6 pistons. The record at PL14: 5, 2, 2, 4.5. Every segment has many different partners, on all sides; in the whole tiling they happen to fit, at an edge they do not.
- Starting from the blocks of the tiling was no better than from nothing: everything is an edge.
- N3 and the tile with 1 pull at N4: no clump within the same reach at all, or 12 and more too many.

## A whole back: yes, as long as others stand around it
`hole.py`: cut the tiling off by a plane, so that everything behind it is gone. The segments that lose their pushers by that (9 of 57 places) get two more pulls instead, so they are *only* pulled. Those at the other edges are still moved from outside. Built from the blocks of the tiling, 20,000 steps, plane 1 block behind the first place:

| seed | the 9 at the back | the 9 inside | |
| --- | --- | --- | --- |
| 1 | 12 12 12 12 12 11 11 11 10 | 12 12 12 10 10 9 9 9 8 | PL12 |
| 2 | 14 13 12 12 11 11 11 11 11 | 12 12 12 12 11 11 10 8 6 | PL14 |
| 3 | 12 12 11 11 11 10 10 9 9 | 12 12 11 11 11 10 9 9 8 | PL12 |

For comparison, one ordinary root whose four pullers are moved from outside (`out/root.t`, 60,000 steps, 4 seeds): 15 15 15 16 if it pushes the next one 3 times, 13 13 13 15 if it does so 2 times. So the back of the tiling is about 1 to 4 lighter than that.
**This is not a flyer**: 39 of the 57 segments are moved for free, and some of those are the pullers.

## And without the outside?
The same (6,000 steps, one seed each), with more and more of the 39 moved from inside, those nearest to the middle first:

| moved from outside | 39 | 36 | 33 | 29 | 24 | 0 |
| --- | --- | --- | --- | --- | --- | --- |
| heaviest that is moved from inside | 14 | 16 | 17 | 22 | nothing built | nothing built |

Why: a segment of the repaired clump has 5 partners in the middle (2 to 7), one of the PL14 record has 2 (1 to 4). The burden of its graph is 27.3, that of the record 20.5. Every partner needs pistons, glue that reaches it and power.

## What I did wrong on the way
- The first clumps counted a push as "of the tiling" also when the tile does not have that push (move 3 or 4). `out/first` to `out/fourth` are from before that; do not use them. The tables above are from after it.
- `edge.py` was no use: with few steps the builder does not even keep a piece in which nothing is repaired, as those at its edge have no power.
- One seed per column in the last table: the direction is clear, the numbers are not exact.

## Open
Light backs exist, but this one wants far more neighbours than a flyer can pay for. Next: keep only the 9 at the back and what pulls them, and let the builder choose everything in front freely, with few partners (ordinary chains). So: how small can the group be that is moved from outside and still leaves the back at 12?
