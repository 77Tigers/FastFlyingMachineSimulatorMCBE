# A front that takes only 1 or 2 pushes from the back (2026-12-28)

The user's idea: in the best 3.33 bps flyers every chain gets 3 pushes from the back segment. A front that takes 1 or 2, and gives 1 pull and power back, should save at least 2 PL there. Everything here is N4 (3.33 bps, 12 ticks). All levels are of **pieces**: part of the moves comes from outside, and whoever makes those does not count. So no number here is the PL of a flyer, unless it says so.

"The root" is the back segment. `@8` means: starts 8 ticks after the root.

## Tools here
- `fronts.py`: the search of `tools/breed.py`, for fronts on one root whose other three moves come from outside. `steps.py`: the same for an engine that lacks 2, 1 or 0 moves.
- `contest.py`: builds the best graphs of logs with equal chances. `show.py`, `parts.py`: what came out, and what the segments consist of.
- `bound.py`, `split.py`: only the root and the first segments of the front move from inside, everything else has any help it wants.
- `whole.py`, `table.py`: every way to take pushes away from a segment of a whole flyer.

## 1. Closed fronts: fewer pushes are heavier
Search (5 minutes per kind), then 6 builds of 60,000 steps for the 20 best graphs and for the plain chains:

| pushes from the root | lightest front, root included | root, front |
| --- | --- | --- |
| 3 | **12.0** (plain chain of 3) | 13, 12 11 12 |
| 4 | 13.0 (plain chain) | 14, 13 12 13 13 |
| 2 | 13.5 (the diamond) | 13, 14 14 12 |
| 1 | 15.0 (a loop of 3 pushes, or a chain) | 13, 16 15 15 |

**The diamond** is better than a plain chain with 2 pushes (14.0): segment 1 pushes two segments, @4 and one that moves as `m...m.m.m...`; those two pull it back, and one of them pulls the root. The second one is pushed by both others.

The root itself hardly gets lighter: 13 with 1, 2 or 3 pushes. Each push that the front does without costs about 1.5 PL, as somebody in the front has to make that move.

![the diamond and the chain](fronts/fronts.jpg)
Left the diamond with 2 pushes, right the chain with 3 (`fronts/*.flyer`). The three segments that pull the root from outside are in the files too; nothing moves those, so these pieces cannot fly.

## 2. How the pushes are shared out matters more than how many there are
The root and the segments that it pushes, with any help from outside (6 to 8 builds, 40,000 steps):

| pushes of the root, per segment | load of the root |
| --- | --- |
| 1 | 8 |
| 1 + 1 | 9 |
| 1 + 1 + 1 | 10 |
| 1 + 1 + 1 + 1 | 12 |
| 2 + 1 | 10 |
| 3 + 1 | 12 |
| 2 | 13 |
| 3 | 15 (but 12 to 13 at the back of a real chain) |
| 2 + 2 | 15 |

A root whose pushes go to different segments has no redstone block and no connecting glue: 5 glue and its pistons are all. With 2 pushes to one segment and nobody else near it needs its own power block, and glue to reach that. A second segment beside it brings the power.
That 2 + 1 is lighter than 2 alone says that the cost is the **power, not the push**; the redstone of a front that stands close saves the root 3 to 5 blocks.

But fronts that take their pushes on different segments (`fronts.py` with at most 1, or 2, per segment) are heavy themselves: 15.7 with 2 + 1, 16.0 with 1 + 1, in 5 minutes of search. Their first segments need 2 or 3 pulls each, from both halves of the start times.

## 3. In a whole flyer (`whole.py`, `shared_root.py`)
From nothing, 12,000 steps, always against the graph of the PL14 record built the same way:
- All 101 ways to give one segment of the record 1 or 2 pushes less, and to have a close one pull it instead: none is clearly better. The best four medians are 15.0, the record's own is 15.25 (4 builds each: that is luck as much as anything).
- **The back segments of all four PL14 flyers at 3.33 bps consist of exactly the same: 5 glue, 3 connecting glue, no power, 6 pistons**, 3 pushes to one chain, pulled by four segments. So I gave one of the three pushes to another segment (2 + 1), which after section 2 should save the connecting glue. The root does get lighter in the best of these graphs (14 in two of 8 builds; never below 15 for the record), but the rest gets heavier: the best is at 15.0, 15.5, 15.5, the record at 14.8, 14.9, 15.0. The other 7 graphs are 0.8 to 1.7 heavier (lightest of 8 builds). `burden` put two of them before the record, so it does not see this.

## 4. Towards an engine in steps (`steps.py`, `climb.py`)
Ruben: use the front that needs 2 pushes to build one that needs 1, and that to build one that needs 0. What the lightest front of 4 to 14 segments has, if its first segment gets this from outside (8 minutes of search each):

| from outside | level |
| --- | --- |
| 2 pushes | 13.75 |
| 1 push | 15.0 |
| 1 pull | 16.0 |
| nothing (an engine) | 16.5 |

So every step costs 1 to 1.5 PL, and a pull helps less than a push. The engine of 7 segments is no record: long searches reach 13.9 with 21.

Taking the steps literally (`climb.py`: a light front, and one new segment behind it that makes those 2 pushes and needs 1) is worse than searching for the whole front at once:

| blocks | lightest | came to nothing |
| --- | --- | --- |
| all free, from nothing | 17.5 (17.0 in a longer run) | 35 of 73 |
| the front `fixed`, except its first segment | 20.5 | 56 of 73 |

With the front fixed the front stays light and the new segment gets 21 to 23: there is no room for its pullers, as a light front has no spare places. **A front can only be used as a brick if it was built with the brick behind it in mind**: the pullers have to be part of it from the start.

## What this says about the idea
The three pushes are not what makes the back heavy, or not alone. A push that the back does not make has to be made by the front, for about the same price (counting law: a piston makes one move). What can be saved is power and connecting glue, and that depends on which segments stand beside the back.

## Not tried
- `fixed` with a layer around it that is free, or only the ends fixed.
- Fronts that have the two pullers for the next segment in them already, as places that may not be used up.
- Two fronts of 13.75 that give each other their 2 pushes. The pushes would then go in a circle; at N4 a loop costs 2 to 3 PL more.
- One seed per graph in `climb.py`; the searches were 5 to 8 minutes. The direction is clear, the numbers may go down by some tenths.
