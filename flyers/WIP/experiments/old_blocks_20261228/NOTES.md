# Going on from old blocks, and moving a side (28 December 2026)

Two rows of [TO_APPLY](../../../../docs/TO_APPLY.md), and the page that jumped in full screen. All three are in the shared tools now.

## Old blocks when the graph changes a little: in `tools/breed.py`

`breed.py` built every changed graph from nothing (12,000 steps). Now it may also keep the blocks of a flyer that this search has built, change the graph a little and go on from there (step `change`), or just go on (`on`), with 1333 steps or 3, 9.. times as many. The score chooses between all of them ([next_step.py](../../../../tools/next_step.py), class `Onward`).

One changed copy of a light flyer, how far its level is above that of its parent, the middle one of many (`paired.py`):

| | from the old blocks, 1500 steps | from nothing, 12,000 steps |
| --- | --- | --- |
| N3 | +0.05 (1.4 s) | +0.11 (8.3 s) |
| N4 | +0.05 (2.0 s) | +0.70 (11.6 s) |
| N5 | +0.07 | +0.78 |

New builds get below their parent more often at N3 (27% against 8%), so both kinds of steps stay.

Whole searches, the old `breed.py` against the new one, same time, side by side:

| | old | new |
| --- | --- | --- |
| from nothing, 6 minutes (`race.sh`), best of the graphs, two searches each | N4 15.89, 15.83; N3 10.75, 10.75; N5 20.00, 19.75 | N4 15.86, 15.75; N3 10.80, 10.89; N5 20.00, 20.50 |
| from 60 light flyers, 5 minutes (`late.sh`), the lightest **new** graph, two searches each | N4 14.75, 14.80; N3 10.67, 10.67; N5 20.00, 21.00 | N4 **14.00, 13.91**; N3 **10.00, 10.00**; N5 20.00, 19.83 |

So from nothing it is a tie at best (N4 a little better, N3 and N5 a little worse, two searches each say nothing more), and once there is something light it finds many more light graphs. Careful with that: a small change of a light flyer mostly stays light, so many of those are near copies (52 to 89 new graphs in place of 13 to 35). None of these short searches beat the records.

A build takes one thread now and there are as many builds at once as threads: 14 builds with 1 thread are as fast as 7 with 8 and a little lighter (0.18 +- 0.11, `crowd.py`). Builds stop when the time of the search is over.

## Moving everything on one side of a place by one block: the squeezer `shift`

It cuts a flyer at one or a few glue blocks that hold two sides together, moves one side by one block and puts the joint back ([side.rs](../../../../tools/src/construct/build/side.rs)). `shift.py` compares builds with and without it, same steps, in blocks too many (less is better) or PL:

| graphs | difference |
| --- | --- |
| chains of 24, N3 | -5.7 +- 2.9 blocks too many |
| chains of 24, N4 | -10.2 +- 3.8 blocks too many |
| normal graphs N3, N4, N5 (120 pairs) | -0.01 +- 0.06, -0.05 +- 0.12, +0.06 +- 0.12 PL |
| another set of normal graphs | +0.34 +- 0.27 PL |

Good for long chains, nothing for the others.

## Full screen

The bar at the bottom took 48 pixels of the picture as soon as you edited, so all of it moved. Now it lies over the picture. `fullscreen.mjs DIST OUT.png` measures the picture in a real browser: 600 high in both modes, it was 552 while editing.
