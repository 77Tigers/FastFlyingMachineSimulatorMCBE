# Steps: chains whose segments are all alike

A new kind of symmetry in the builder (`Symmetry::steps` in [symmetry.rs](../../../../tools/src/construct/build/symmetry.rs)): the same blocks again, some places further and some ticks later. The builder makes one segment (or a box of 2, 3, ..)
and all others are its images. How far the step goes is searched for as well: at first at random, and one in four changes makes it one longer or shorter in some direction.

**How to use it:** a timing file with `given S` is a piece of an endless flyer: something outside moves segment S. For those every second new build is made of steps; whole flyers never are. `python ladder.py MOVES PULLS SEGMENTS` writes ladders,
then `graph-construct build --timing FILE --patience 20`. It says "DOES NOT FLY", as a piece does not by itself; the only problems should be "segment S is hit 0 times" for the given ones.

## What came out
PL of the chain alone, 9 to 12 segments, best of short builds:

| | usual builder | with steps | known floor of such a chain |
| --- | --- | --- | --- |
| N2, only pushes | 6 | 6 | 6 |
| N3, only pushes | 10 (16 of 16 builds) | **8** | 8 |
| N4, only pushes | 10 (1 of 16, most 12 or 13) | 10 | 10 |
| N2, 1 pull from the next one | 7 | 7 | |
| N3, 1 pull | **9** | 10 | |
| N4, 1 pull | **14** | 15 | |

- The usual builder is 2 too heavy on the N3 chain and does not find the light one however long it takes. With steps 3 of 4 builds of 2.5 s find it (11 segments).
- **With a pull in every segment a ladder that is all alike is heavier** than what the usual builder makes. So good ladders are not made of equal segments, or the step is harder to find there.
- Boxes of 2 or 3 segments were never lighter than boxes of 1 with pushes only. With pulls 2 or 3 were better than 1, but not better than the usual builder. That is what short builds gave, not a proof.
- Whole flyers (N2 ladders of 16 and 24 segments at PL7 with short builds) got 1 to 4 heavier with steps, so they do not get any.

![chains](chains.jpg)

## Mistakes on the way
The first numbers were partly wrong: some flyers had pistons without glue, because at the end of a chain a segment has images of the glue but not of the pistons, and putting the changes of two builders together did not know that. `out/far1.txt` and `out/half*.txt`
are from before that repair: the rows without steps ("box 0") are fine, the others may be too light. [valid.sh](valid.sh) counts the problems of many builds: none after the repair.

## Open
- **Only one direction.** A tiling of all of space needs two or three steps at once. The floors 4, 7, 10 and 13 of `graph-construct tile` are for that, so they are not tested here.
- A light N3 chain only helps a whole flyer if a back fits behind it. That was tried with the chains of the solver before ([neat.py](../whole_20261227/neat.py)): the back was at PL14 or more.
