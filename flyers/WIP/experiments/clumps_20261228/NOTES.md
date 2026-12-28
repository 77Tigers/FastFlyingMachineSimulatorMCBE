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

## The smallest back (`small.py`, `grow.py`, `again.py`)
Seen from the side, the tiling is a bundle of ladders: every segment is pushed by the one behind it, pulled by the one in front, and pulled once more by a ladder beside it. **So the smallest back of it is two ladders half a cycle apart: the twins** of [weird_20261228](../weird_20261228/NOTES.md). One ladder is not enough (its
root lacks half of the start times), with three it does not close at these times either.

`grow.py` begins with the two roots and gives one more segment of each ladder its own movers per round; what pulls from further ahead is still moved from outside. The lightest level of all segments that move by themselves, by how many moves *per ladder* come from outside (all runs, 4,000 to 30,000 steps):

| segments per ladder | 0 (a flyer) | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | | 16.0 | 13.7 | 11.7 | 10.5 | 9.0 | **8.0** | 10.5 |
| 3 | 17.5 | 15.0 | 13.5 | **12.75** | 12.5 | 11.75 | 11.75 | 10.5 |
| 4 | 17.5 | 15.0 | 14.7 | 13.9 | 13.75 | 13.5 | 13.8 | 13.0 |
| 5 | 17.5 | 14.8 | **13.8** | 14.9 | 15.5 | 15.75 | 15.9 | 17.7 |

(The known twins, a flyer, are at 14.5 with 14 per ladder and 27 times the steps. So 0 to 1 is where long ordinary fronts are.)
- Small backs at PL13 or less exist: 6 segments with 3 moves per ladder from outside, 4 segments at PL9 with 6.
- **Help from outside is worth about 1 PL per move and ladder**, and the helpers have to be paid for as soon as they move by themselves. That is the counting law: a piston makes one move, so a segment brings 4 on the average; a back is light as long as others bring its share.
- Growing step by step does not end in a light flyer: 17.0 with 7 per ladder. It keeps what is light now, with many partners. The best with 5 per ladder and 2 from outside is quite plain: all pushes, each ladder pulled back once from segment 5 and once from segment 6.
- With more pulls between the ladders (columns 4 to 7) it is good at 2 or 3 segments and bad at 5: few steps for so many partners, or really heavier; not known.
- `again.py`: its second pass (90,000 steps) did not come to its end, so the numbers may go down a bit.

![three backs that cannot fly alone, and the twins](backs/backs.jpg)
The first three (`backs/*.flyer`) are only the back and the segments that pull it; nothing moves those, so they cannot fly.

## A much larger clump (`big.py`)
Asked by the user. Ladders of the tiling side by side, everybody gets movers from the clump, with few partners.

| ladders x segments | in all | arrows of the tiling (of all moves) | from nothing | from the blocks of the tiling |
| --- | --- | --- | --- | --- |
| 4 x 6 | 24 | 58 of 96 | PL22 | PL26 |
| 9 x 7 | 63 | 162 of 252 | **PL23**, flies (80 of 80), [in the bank](../../../bank/pl23/nine_ladders_63_segments_333.flyer) | nothing in 340 s |
| 16 x 8 | 128 | 338 of 512 | nothing found in 172 s | stopped |

![63 segments](backs/63_segments.jpg)
Larger is not lighter: nearly every segment of the 63 is at 20 to 23, not only those at the edge. That flyer has the graph of the tiling, but not its blocks: the builder began with nothing. From the blocks it finds no room for the pistons of the edge. So whether a large clump with a light middle can exist is still open; this builder cannot make it.
(`--builders 7` ends in a panic instead of a message: only 1, 2, 4 and 8 work.)

## A chain that takes only 2 pushes (`front.py`)
The user: the back segments give 3 pushes to every chain, that is a lot; a front that needs only 1 or 2, and pulls the back once, should save at least 2 PL there. Tested with the simplest such front: a plain chain of 4 whose first segment gets its other moves as pulls from the next two. The root is pulled by that first segment and by three that are moved from outside. 14 builds each, 100,000 steps:

| pushes from the root | lightest root | lightest: root, chain |
| --- | --- | --- |
| 4 | 13 | 13, 12 12 13 13 |
| 3 | **12** | 12, 12 12 13 12 |
| 2 | 14 | 14, 15 14 14 14 |

What the root consists of (chain of 6, 60,000 steps; glue for pistons, connecting glue, redstone, pistons): 3 pushes 5, 2, 0, 6; 2 pushes 5, 4, 1, 5. So one push less saves one piston, and costs 2 more connecting glue and a redstone block. Not known: whether a front that is not a plain chain does it better.
With one push the first segment needs a puller of the other half of the start times.

## Open
A front that helps: ladders whose *last* segments push nobody and so can pull more, and reach back to the root. In the PL13 back above 3 moves per ladder have to come from there. And the same at N3, where one ladder has all start times.
