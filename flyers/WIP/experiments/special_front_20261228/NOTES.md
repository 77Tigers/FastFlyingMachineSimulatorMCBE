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

## 5. Whole flyers whose back gives few pushes (`few.py`)
Ruben: search for 2-push fronts that have the places for the next segment in them already. A front that pulls its own back segment 2, 3 or 4 times (`fronts.py` with PULLS) is heavy as a piece: 17.0, 19.0, 19.5 after 6 minutes. So `few.py` searches whole flyers at once, with `tools/breed.py` and one rule for the pushes that the back gives; half of the designs are copies half a cycle apart, that can pull each other's back.

**These are the first good flyers here whose back gives only 2 pushes. All numbers are of whole flyers, 6 threads:**

| the back gives | after 10 minutes, two searches | after more |
| --- | --- | --- |
| at most 3 (or 4) to anybody: no rule | 14.75 and 15.0 | |
| at most 2 | 14.88 and 15.67 | 14.75 after 32 minutes |
| 2 to one, 1 to another | 15.0 (39 segments) | |
| 1 to one, 1 to another (8 minutes) | 16.0 (44 segments) | |

So the rule does not make a search faster; two searches per kind are too few to say that it makes it slower.

![the odd back](fronts/odd_back.jpg)
**The lightest one is a new design** ([in the bank](../../../bank/pl15/odd_back_one_push_each_19_segments_333.flyer), 80 of 80): 19 segments, PL15, 4 blocks too many for PL14. Its only back segment moves as `m...m.m.m...`, gives one push each to two segments, and weighs 14. It came from changed copies of the search with at most 2, not from the search that asked for 1 + 1. To go on from its blocks (18 builds, up to 9 times 40,000 steps) did not take off a single block.
`around.py` then went on from its blocks with 773 graphs that differ from its own in the mover of one or two moves of the heaviest segments (4,000 to 15,000 steps): none is lighter, the best are at 14.92 and 15.0. So it is at its end for small changes that start from these blocks; the 4 blocks need a larger change, or the same graphs built from nothing.
Another one in the bank: [17 segments, PL15, 2 pushes to one segment](../../../bank/pl15/back_gives_two_pushes_17_segments_333.flyer). Its back weighs 15: 7 glue, 2 connecting glue, 2 power, 4 pistons. That is section 2 again: with 2 pushes to one segment it needs its own power.

## 6. Is the builder worse at large ones? (`more.py`)
The best graph of each search, built from nothing with more and more steps per segment, 5 builds each; middle one, and in brackets the lightest:

| segments | the best flyer of the search | 12,000 steps | 36,000 | 108,000 |
| --- | --- | --- | --- | --- |
| 19 | 14.75 | 15.5 (14.88) | 15.0 (14.75) | 15.5 (14.9) |
| 24 | 14.75 | 16.5 (15.75) | 15.5 (14.83) | 15.5 (15.5) |
| 39 | 15.0 | 16.5 (16.5) | 16.5 (16.0) | 16.0 (16.0) |
| 44 | 16.0 | 16.67 (16.0) | 16.5 (16.0) | 16.0 (15.83) |

The best flyer of the 39 segments was made by going on from the blocks of others. From nothing even 9 times the steps do not come closer than 16.0 in any of 15 builds: **a flyer that exists is 1 PL lighter than what the builder finds for its graph.** With 19 and 24 segments the lightest builds come within 0.1 of it. With 44 there is no such gap, but there the search itself had only a few minutes, so perhaps nobody has found the light one yet. And the two large ones still gain at 108,000 steps, the small ones do not. So yes, the builder struggles with large ones, by up to 1 PL here. That is not all of it: with that 1 PL the large ones are about as good as the small ones, not better.

## 7. The PL12 front: two ladders that help each other (`bricks.py`, `family.py`, `check.py`)
Back to the front alone: only its own segments count, with a cap on the pushes that all back segments give together. `bricks.py`, 10 minutes each: 2 pushes in total 13.83 (18 segments), 4 (2 back segments with 2 each) 12.75, 6 (3 each) 9.5. The good ones with 4 were all the same: **two ladders half a cycle apart, whose first segments pull each other** (or are pulled by each other's second). A ladder can only make every second start time; here the other one makes the missing pull.
`family.py` then built all 22 graphs of that kind per length, and the best with more tries (80,000 steps):

| segments per ladder | front (all segments) | the two back segments |
| --- | --- | --- |
| 3 | **12 12 12 12 11 11** | **12, 12** |
| 4 | 12 12 12 12 12 12 10 10 | 13, 13 |
| 5 | 13 13 and eight of 12 or less | 12, 12 |

![the PL12 front](fronts/pl12_front.jpg)
**The first one is in the extension bank as [n4_40](../../../extension_bank/n4/n4_40/NOTES.md)**: 80 of 80 samples in all three orders at push limit 12, in the simulator. `check.py` makes such a contract of any piece. Section 1 only had fronts of one back segment, so it said 13.5 for 2 pushes; that was the wrong family, not a limit.

What is still missing for a flyer: each of the two back segments is pulled three times from outside. With 1 push per back segment (2 in total) the lightest front is at **PL13** (13 six times, 12 twice; 4 segments per ladder), and its back segments weigh only 11, also seen in the simulator (`fronts/one_push_pl13.*`).

## 8. The front with 1 push inside flyers that exist (`swap.py`, `swapped.py`)
It can take the place of any two chains that hang on segments half a cycle apart and help nobody else; the four PL14 flyers have 7 to 10 such pairs each. Each swap lets two segments give 1 push instead of 3 or 4. All 54 swaps in six flyers (the four at PL14, `one_block_from_pl14_333`, `odd_back..`), 6 builds each from nothing, 12,000 steps, against the graph of the flyer itself built alike:

| flyer | its own graph, middle | the best swap, middle |
| --- | --- | --- |
| 24 segments | 14.80 | 15.87 |
| one block from PL14 | 14.93 | 15.82 |
| 23 segments | 15.00 | 15.80 |
| 22 segments | 15.00 | 15.82 |
| 21 segments | 15.25 | 15.85 |
| odd back | 15.50 | 15.96 |

**No swap helps: even the best one per flyer is 0.5 to 1.1 PL heavier.** Both parts are heavy: the front is at 16 instead of 13, and the old part gets heavier too, also the two segments that now have less to push (mostly 15 or 16). What I think, not tested: the front wants its two back segments close together, and in these flyers the two chains go their own ways; then glue has to bridge that. In the piece the two back segments stand right beside each other and weigh 11. So it wants a back that is made for it.

## 9. A back for the front (`backfor.py`, `backs_help.py`, `last_pull.py`, `middle.py`, `side.py`, `kinds.py`)
Start: the graphs of the two fronts of section 7 (1 and 2 pushes per back segment) with ladders of up to 11 segments. In steps the flyer makes more of the 4 pulls of each back segment itself; at most 2 pushes per back segment; the back segments count too. Searches of 12 minutes on 5 threads each.

| pulls per back segment from outside | best level | segments |
|---|---|---|
| 3 (section 7) | 12 | 8 |
| 2 | 12.90, PL13, 80/80 in all three orders (extension bank n4_41) | 16 |
| 1 | 13.75, PL14 (not run in the simulator) | 22 |
| 0, a whole flyer | 15.50 after 12 minutes, 14.75 after all searches below | 16, 18 |

So the last pull costs the most, 1.75 with the same search time and 1.0 at the end.

**Who can make the pulls.** By timing the four moves of a back segment can only be made by: segment 1, 4, 7.. of the own ladder; 2, 5, 8.. of the own; 1, 4, 7.. of the other; 3, 6, 9.. of the other or the other back segment itself. So one pull has to reach back over three segments, or the back segments pull each other.

- **Back segments that pull each other:** better with 4 or 5 segments per ladder (16.75 against 17.75, 15.5 against 16.5; 40,000 steps, 4 seeds), no better with 6 or 8. Whole flyers from there come to 14.83 with 12 segments, but the best one has the pull by segment 3 again.
- **Another segment for the last pull:** 40 builds on the best graphs with 1 missing pull, all 15.8 or more; from the blocks of the piece mostly worse than from nothing.
- **A second pair of ladders on the same back segments** (1 push to each): 17.75 as a whole flyer, 15.92 with 1 pull from outside. Few builds.
- **Ladders whose first segments get 2 pushes and 2 pulls**, to pass pulls back step by step: 15.5 with one such segment per ladder, 16.75 or more with two or three (324 builds, 20,000 steps).
- **A dead end H beside segment 3 of each ladder** (`side.py`), pushed by segment 2, that makes the far pull on the other back so that segment 3 does not have to: heavier. 240 builds, 40,000 steps, 8 seeds per graph, the best of four kinds of H and 3 lengths against the same graphs without H: 14.50 against 13.88 with 1 pull from outside, 15.75 against 14.83 as a whole flyer. H is no light helper: it weighs 13 to 16 itself, as it has to reach back just as far. In the older logs whole flyers with such a dead end that pulls a back were not below 15.9 either (14.67 without, but from many more builds).
- **1 push per back segment** is worse than 2 at every step: 14.5 against 12.9, 15.5 against 13.75, 16.5 against 15.75.
- All good ones together, 15 more minutes on 12 threads: **14.67, 22 segments, one back segment with 2 pushes to one chain that splits further on, 3 blocks too many for PL14**; with two back segments 14.75, 18 segments, 4 blocks too many. Both 80/80 and in the bank. The first is a design of the search itself, not made from the front.

**The front does not get us below PL14 this way.** It is light because others pull the back. Those pulls cost as much here as in any other flyer: with 2 pushes per back segment all layouts so far end between 14.67 and 14.85, and the PL14 record (13.9) has a back with 3 pushes.

## 10. The rhythm of the back, on paper (`rhythm.py`, `back_rhythms.py`)
Only timing, no blocks. At 3.33 bps there are three rhythms: `mmmmww`, `mmmwmw`, `mmwmmw`. Depth: push steps from a back.
- In every rhythm one segment can make only one pull on a given other one per cycle, so a back always needs four different pullers.
- With ladder steps of 3 or more pushes the four pulls on a back come at best from these depths: `mmmmww` alone 1 1 2 2, with an equal copy 0 1 1 1 (0 is the other back); `mmmwmw` alone 1 2 3 4, with a copy 0 1 1 2; `mmwmmw` impossible, also with a copy. So with steps of 3 the odd rhythms are further away, not closer.
- Two equal copies, each back pushes two segments, and just those four segments make all pulls of both backs: impossible for `mmmmww` and `mmmwmw`; possible for `mmwmmw` with 1 push to each (4 ways, copies 6 ticks apart).
- In the database, best whole flyers per rhythm of the back: `mmmmww` 13.86, `mmmwmw` 14.67, `mmwmmw` 16.00 (815 builds) and with two or more backs 17.75 (194 builds). Of `mmwmmw` with two backs that push two segments each: no build at all.
- **Built (`four_in_front.py`): bad.** A search only for this `mmwmmw` layout, 10 minutes on 14 threads, 1025 builds of 535 graphs: 16.80, 24 segments, no better in the last 5 minutes. The other layouts of section 9 were at 15.5 after 12 minutes on 5 threads. The two backs weigh 17 and so do three of the four segments right in front, though no pull on the back comes from far. Those four get only 1 push each from a back and need three more pullers themselves, so most likely the trouble only moved one step ahead.

## What this says about the idea
The three pushes are not what makes the back heavy, or not alone. A push that the back does not make has to be made by the front, for about the same price (counting law: a piston makes one move). What can be saved is power and connecting glue, and that depends on which segments stand beside the back.

## Not tried
- `fixed` with a layer around it that is free, or only the ends fixed.
- Two fronts of 13.75 that give each other their 2 pushes. The pushes would then go in a circle; at N4 a loop costs 2 to 3 PL more.
- One seed per graph in `climb.py`; the searches were 5 to 8 minutes. The direction is clear, the numbers may go down by some tenths.
