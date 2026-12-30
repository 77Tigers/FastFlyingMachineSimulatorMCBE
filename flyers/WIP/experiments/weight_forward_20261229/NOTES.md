# Weight forward (from 2026-12-29 18:34)

## 1. Easy speed-ups
- Waiting for each other (a third of the time) was tried twice before: `lab-crew` and `LAG` (why_not_enough notes, 4 to 13% faster but +0.14 to +0.19 PL heavier). Not again.
- Another compiler setting, the same flyers ([fast.py](fast.py), 7 graphs, 3 seeds): counts of what it does while it builds (PGO) x0.86 of the time; `target-cpu=native` x0.99; PGO + fat LTO x0.96; PGO + v3 + one codegen unit x0.94. So PGO alone: [scripts/fast_builder.py](../../../../scripts/fast_builder.py), for long searches.

## 2. Tricks: a piston that pushes a piston
- **Nobody in the bank does it**: `piston-contacts` (branch `night-hints`) ran all 326 flyers: what is right in front of a piston when it pushes is glue, sometimes redstone (54 flyers) or glass (6), never a piston; the 696 others in the repo neither. The user has seen it, very seldom.
- Only glue drags others along. So a pushed piston of W has to have glue of W right in front of it, like redstone has: U's piston hits W's other pusher P2, that hits W. What it saves is the glue of W that U's piston would hit (W then has one contact for two pushers).
- It needs a moment at which P2 is in, right behind W, and goes along with W anyway. [contacts.py](contacts.py), 17 good flyers: **most of the heaviest segments do have a glue block that is only hit and does nothing else** (PL14 with 21 segments: 7 of 11, and it is 7 blocks too heavy for PL13!), but a second piston that goes along at that moment is there in only 2 of these 7 (24 segments: 2 of 5; four loops of 4: 0 of 20). In rings of pushes all pushers are still out or on their way then. So: at most 2 of the 7 blocks here.
- How to build it: `pistons_clash` lets a piston hit another one at the tick at which that goes along with the same victim; in `place` a piston may stand where a `plate` block would be, and depends on that one (`remove`, `graft`, `known.rs`, `cheapest`). Half a day done well; not tonight for 2 blocks.
- **Contacts that do nothing else are the thing to look at**: a trick that gets rid of them would be enough for PL13.

## 3. Where the 7 blocks are, and the record taken apart
- [seven.py](seven.py): the database has 222 graphs whose PL14 flyer is exactly 7 blocks too heavy for PL13. **All 222 have the same back**: seven segments of 14, with the same pushes and pulls. (The 24 "different" graphs of last night were one back with other chains.) So this is a wall of one back.
- [cores.py](cores.py), by how many blocks are too many for PL13, not by PL: other backs come as close with far fewer segments. A triangle of pushes with two short tails, **8 segments, PL15, is only 6 too many**; ten more small ones with 6, and one of 19 segments.
- [apart.py](apart.py): in the PL14 flyer one pull at a time goes back to a pusher, 6 builds each. In the back half every pull is worth 0.3 to 0.65 PL (3, 6, 9, 2, 4, 11, 5), in the front chains nothing (7, 17, 15, 1: 0.1 and less). Nearly all are the same move: **a segment is pulled once by the one that it pushes**. That needs no new partner.

## 4. Dumb backs, weight forward
[backs.py](backs.py): 15 backs drawn by hand (rings of 3, 6, 9, triangles that share corners, twins of roots, pinwheels...). [forward.py](forward.py): from any back, only steps that take a move from one of the heaviest segments (or give it another mover) to somebody **further forward or beside it**, or to a new segment in front. The 5 of least `burden` are built (12,000 steps per 10 segments, 1 builder), the 4 lightest go on, also when they are heavier than before. 14 rounds.

First run (level of the lightest single build, so with some luck):

| back | start | end | segments |
|---|---|---|---|
| ring of 9 | 18.00 | **14.80** | 11 |
| ring of 6 | 16.50 | 15.50 | **6** |
| two roots with chains | 16.88 | 15.50 | 12 |
| triangle | 17.00 | 15.67 | 10 |
| two triangles that share a corner | 20.00 | 15.80 | 15 |
| three triangles that share a corner | 23.00 | 16.50 | 14 |
| triangle with a triangle on every corner | 21.67 | 16.50 | 15 |
| star of David | 21.50 | 16.50 | 14 |
| two roots with two wings each | 19.50 | 16.50 | 18 |
| two rings of 6 that pull each other | 23.50 | 18.67 | 14 |
| six roots, arms of 3 | 24+ | 19.75 | large, slow |

**So the user's idea works**: from PL17 to PL23 to PL15 to PL17 in 10 minutes, whatever the back. The record is 13.91. They come together: the light ones all have a triangle of pushes at the back, each corner pulled once by a chain in front.

Kinds of steps (2,900 builds): most make it heavier (+0.6 to +0.8, 13 to 17% lighter). By far the best is **sideways: one move of a heavy segment to a pull by one beside it**: +0.20, 33% lighter. New segments in all copies at once: +0.33, 33% lighter.

**But the control is better** (`CONTROL=1`: the same with the random changes of breed.py, same number of builds, both choose by `burden`), from every one of six backs and with 3 seeds:

| back | only forward or beside | any change, 3 seeds |
|---|---|---|
| triangle | 15.50 | 14.75, 15.00, 14.75 |
| ring of 6 | 15.50 | 14.67, 14.67, 14.75 (**7 segments**) |
| ring of 9 | 14.80 | 14.50, 14.50, 14.67 |
| two triangles, one corner | 15.80 | 14.75, 14.67, 14.67 |
| three triangles, one corner | 16.50 | 15.67, 15.00, 14.80 |
| two roots with chains | 15.50 | 14.75, 14.75, 14.75 |

**They all end at the same two shapes.** From any back with a ring: a triangle of pushes, one long chain, and *every segment is pulled once by the segment that it pushes*. From two roots: two such chains, each root pulled by the first two segments of both.

[which.py](which.py), 3,700 of those random changes, seen from the graph before: who makes the move now?

| the new mover is | lighter |
|---|---|
| **further forward, and pulls a segment that it already is a partner of** | **26%** |
| all moves go forward | 18% |
| beside | 11% |
| behind | 6% |
| further forward, a new partner | 7% |
| behind, a new partner | 10% (few) |

So the user's rule is right (forward is 3 times as good as backwards), with one more word: **forward, to a partner that is there already**. My own steps mostly went to lighter segments and to new ones, which are new partners.

**Put into the changes of breed.py? No gain** ([law.py](law.py): partners 3 times and segments behind 0.3 times as often): 40 light parents -0.02 +- 0.10; five backs, 6 rounds, 2 seeds: the same or one better, one worse. `burden` already picks these from what is offered.

## 5. What everything ends at is a tree
- 3 bps ([backs.py](backs.py) `THREE`, any change, 14 rounds): ring of 5 14.50 -> 11.00, ring of 10 13.90 -> 11.50, two rings of 5 15.50 -> 11.50, a root with one chain 13.50 -> 11.00, with two 13.00 -> 11.75. **The ring of 5 and the root end at exactly the same graph.**
- So the whole graph follows from a **tree of pushes**: everybody is pushed by its parent, except for one move, for which one of its children pulls it; the root is pulled by the first few of the tree. What is left to choose: where the tree splits, how long the arms are, and which start times it has.
- Pure chains ([pure.py](pure.py)), longer than 10 segments does not help: 3 bps 11.0 (records 9.94), 3.33 bps triangle 15.7, two roots 14.83 (record 13.91).
- **The two PL10 records at 3 bps are this tree with one split right after the second segment**, so that the pulls on the root and the light ends are shared by two chains: sideways, as the user said.

## 6. Trees, all of them; and how far the estimate can be trusted
[trees.py](trees.py) goes through all trees with 1 or 2 splits, with other choices of who pulls the root; no breeding, 2 to 3 minutes each, 12,000 steps and the best 8 again with 96,000. [base.py](base.py): the graphs of the records built the same way.

| | best of 8 at 96,000 steps | middle |
|---|---|---|
| 3 bps, trees with 1 or 2 splits | 10.86 | 10.9 to 11.5 |
| 3 bps, the two PL10 records' graphs | 10.75 | 10.83 |
| 3.33 bps, two roots 6 ticks apart, 1 split | 14.75 | 14.88 |
| 3.33 bps, one root and one segment with another word, 2 splits | 15.00 | 15.8 |
| 3.33 bps, the two PL14 records' graphs | 14.50 | 14.75 |

So from the rule alone one is at the same PL as the graphs that days of breeding found, a tenth or two behind.

[climb.py](climb.py): changes a graph for the estimate alone, 100,000 graphs in 2 minutes. **It finds holes in the estimate**: at 3 bps 14.46 in place of 15.70, and built it is PL13 in place of PL11; at 3.33 bps 19.67 in place of 20.48, and built 15.83 in place of 15.0. These graphs have many segments that are pulled two or three times by different ones. So the estimate takes too little for a second pull and a fourth partner. `breed.py` asks too few graphs to fall into it, but nobody can search with the estimate alone.

**Crowns** ([crowns.py](crowns.py)): graphs that are exactly the same after a turn, all copies kept equal: 3 chains 16.75, 2 pairs 16.50, 6 chains 16.75 (arms of 5). Pretty, but 2 PL behind: what every corner needs is not the same, because the pulls of the root have to start at different times.

## 7. An estimate that learns from its mistakes
[relearn.py](relearn.py) fits what `burden` leaves out, for each segment: third and fourth partner, second and third pull that it gets, second pull that it makes, many pushes, two pushers, the arrows' strain. Fitted on some logs and tested on others (25,104 graphs, 144 logs, 4 parts): error 0.99 -> 0.91, 0.91 -> 0.85, 1.08 -> 1.03, 0.75 -> 0.73; correlation 0.74 -> 0.79, 0.63 -> 0.68, 0.73 -> 0.76, 0.71 -> 0.73. By far the most is the **second pull** that a segment gets: 1.3 more.

Ten terms are not needed ([fewer.py](fewer.py), [two.py](two.py)): **two** do the same (errors 0.94, 0.86, 1.00, 0.72):
- the strain is added to the segment where it pulls (0.72 times its root), not to the graph as a whole at the end;
- a segment that gets more than one pull weighs 1.25 more.

The rest stays: all segments count, a block more 1.75 times as much (was 3). This is now `Estimate::burden`, one formula for all speeds.

New builds, one step of `breed.py` with the old and with the new number ([paired.py](../tight_backs_20261229/paired.py); new - old in PL, negative is better):

| | changes, light parents | designs | changes, any parents | designs, other seed |
|---|---|---|---|---|
| 3.33 bps | -0.06 +- 0.06 | -0.06 +- 0.07 | -0.57 +- 0.51 | -0.02 +- 0.05 |
| 3 bps | **+0.16 +- 0.04** | -0.17 +- 0.05 | -0.04 +- 0.06 | -0.06 +- 0.04 |
| 2.5 bps | | | +0.04 +- 0.03 | -0.02 +- 0.06 |
| 3.57 bps | | | -0.31 +- 0.13 | -0.18 +- 0.13 |

So a small gain. The one place where it loses is the family of the PL10 records: there the same choice between two nearly equal graphs goes the wrong way 17 times, so it is one mistake and not 17.

The hole is smaller: `climb.py` from the PL10 records for one minute (12,000 steps): the heaviest ends were 13.83 and 14.0 with the old number, 12.5 and 12.75 with the new one; the best at 96,000 steps 10.80 and 10.75. At 3.33 bps the ends are as good as the start with both (14.67 old, 14.80 new).

[loop.py](loop.py): climb, build, learn the number again, climb again; 5 rounds in 8 minutes at 3.33 bps, 120,000 graphs asked. New graphs with 13 segments are as light as the PL14 record's graph in short builds (15.08 and 15.18), but in long ones 15.0 where the record's graph once gave 14.0. No PL13.

**Whole searches** of `breed.py` from nothing, 9 minutes, 4 threads each, at the same time (lightest build): 3.33 bps 15.50 -> 15.00 and 15.00 -> 14.83; 3 bps 10.80 -> 11.50 and 11.00 -> 10.67. Three of four better; two seeds say little. **Applied** because it is better on the logs that were left out, a bit better in new builds and has less of the hole.

## 8. Deeper with the best ones, and an odd one
[deep.py](deep.py): the best graphs of all logs of this session, longer and longer builds: 48 graphs with 48,000 steps (per ten segments), the best 16 with 192,000 (2 builds), the best 6 with 768,000 (4 builds). Levels: 14.5 is PL15 in two segments, 14.0 in one, below that is PL14.

| graph | segments | 4 long builds |
|---|---|---|
| from a ring of 9 | 11 | 14.50, 14.50, 14.67, 14.75 |
| from a ring of 9 | 14 | 14.50, 14.67, 14.67, 14.67 |
| **from the clover (odd one)** | **10** | **14.50 four times, always the same two segments** |
| 20 segments, from a `breed.py` run | 20 | 14.00, 14.50, 14.50, 14.50 |
| graph of the PL14 record | 21 | 14.00, 14.00, 14.67, 14.67 |
| 22 segments, from a `breed.py` run | 22 | 14.50, 14.50, 14.50, 14.67 |

- **A silly ring of 9 became a graph with 11 segments that is as close to PL13 as the PL14 records: 7 blocks too many.** It took no search over days, and it has half the segments. The PL14 record needed days. But it is PL15, 2 blocks from PL14.
- Small graphs are at their floor: the clover ends at the same two heavy segments every time, both in the triangle at the back. A longer build will not help it, another graph must. Large graphs still differ from build to build.

**All graphs one or two changes away** from four of these ([near.py](near.py): 22,000 graphs, the 112 with the least `burden` built with 48,000 steps, the best 28 with 192,000): none below 14.5.

**Why: the triangle** ([triangles.py](triangles.py), all builds at 3.33 bps, here and in the database):

| graph | builds | lightest level |
|---|---|---|
| with a triangle of pushes | 34,083 | 14.50 (already with 8 segments) |
| without | 56,744 | 13.86 |

So **three segments that push each other in a ring never got all three to 14**: one can be, two stay at 15, whatever hangs in front of them. PL14 needs a back without a triangle, that is a root that is only pulled; those graphs need about 20 segments. This also says when to stop: a graph with a triangle is no way to PL14, and longer chains do not change it. It is what the builder found in 34,000 builds, not a proof.

Should `burden` know? A term for segments on a loop of pushes ([loops.py](loops.py)) tells nothing about short builds (all errors the same within 0.01, weights change sign between speeds). The difference is only there in long builds: a triangle is quickly as light as it gets, a pulled root goes on getting lighter. **Not applied**: the lessons are short builds. For later: learn from long builds.

And the graphs next to them with 768,000 steps, 3 builds each: 14.50 for seven of the eight graphs with 10 to 21 segments, again.

**The same at every speed** ([kinds.py](kinds.py), all builds, lightest level per kind of back; a root is a segment that nobody pushes, a loop is segments that push each other in a ring):

| back | 3.33 bps | 3 bps | 2.5 bps |
|---|---|---|---|
| **one root, no loop** | **13.86** | **9.92** | **5.75** |
| two roots, no loop | 14.50 | 10.92 | 6.67 |
| best loop | 14.50 (loop of 3) | 11.50 (loop of 5) | 8.00 (loop of 2) |
| loop with a root | 14.93 | 12.50 | 8.00 |

A second root or a loop costs 0.6 to 2 PL. Not every kind was tried equally often, but the loop of 3 at 3.33 bps had 25,000 builds and the loop of 5 at 3 bps 4,800. The designs of `breed.py` are already trees from one root (and copies of them), so there is nothing to change there; graphs made by hand should start with one root.

**3 bps, the same deepening** (40, 14, 5 graphs; 3 builds of 768,000 steps): 10.50 with 21 segments, 10.67 with 19 and with 18, 10.75, 10.80. PL11; the PL10 records are 9.92 and 10.0. The ones that climb.py found from the records are the best, trees from the rule alone 0.1 to 0.3 behind.

**Last round: only graphs without a triangle.** Around four graphs with one root and no loop (13,600 graphs, 96 built with 96,000 steps, 20 with 384,000, 5 with 1,152,000): all of the longest ones PL15 with two or three segments at 15, 10 or more blocks too many for PL13. **No PL13 today, and no new PL14.**

## 9. What the builder cannot do
Listed from its rules (`import.rs`, `physics.rs`, `behaviours.rs`), after a question of the user, who chose three of them:
1. **A redstone block or observer that goes along with different segments in turn** (pistons can): power at times at which no single segment has it, and two segments share its weight. First.
2. **A piston that pushes a piston**: section 2.
3. **Power through the glue of any segment**: an observer may now only power a piston through glue of the segment that brings that piston.

Which real flyers do such things: of the 334 in the bank the builder can go on from 295 as they are, 35 were too slow to read, and only 4 have pistons that it cannot make: in all 4 *something else powers it*, among them the PL7 at 2.5 bps (`tm_7pl_2.5bps`). So either they get power in a way that the builder does not know, or it does not read that power well (see below). A power block that several segments take in turn is in no whole flyer of the repo. The bank says little about new tricks, though, as most of it was made with this builder.

Dropped by the user: one piston for two segments, one piston at two blocks of a segment, pushers of different segments that take turns by the order of updates, shoves only now and then, extensions that fail on purpose, sideways pistons, flyers that never repeat.
Dropped by counting: **a segment that goes back a block for a moment**. Back and forth takes 4 rt more, and with N moves in 2N + 4 rt (2.5, 3, 3.33 bps) that is all the rest there is: the segment never stands still, so its redstone never has power. Only for slower flyers.

### First look at the three
**Read [NOTES_lab-tricks](../builder_lab_20261225/NOTES_lab-tricks.md) first**: an agent measured most of this on 25 December, but its notes had stayed on its own branch, so the third trick was tried here again for nothing. It also had pistons back to back (a carried piston that pushes the next one along): +0.25 +- 0.13 on 6 graphs, -0.12 +- 0.05 on three small ones at 2.5 and 3 bps.

**Power blocks: 2 or more in most of the heaviest segments.** PL14 with 21 segments: 11 segments at the PL have 24 power blocks together (154 blocks), 8 of them two or more; the PL10 records the same. So there is something to win. But a block that goes along with several segments in turn helps only in the moves in which it is elsewhere, and 8 of the 11 are at the PL in all four moves. So one block less there takes **two or more** blocks that go elsewhere, at different moves. Easier: with segments that are at the PL in only one move (the root has 9, 11, 13, 14).
How to build it: it is a piston that never fires. `behaviours.rs` already says what glue takes a piston along at which tick; the power block needs the same, so that code can do both.

**Power through the glue of any segment: tried, no gain yet** ([patch](power_through_any_glue.patch), two lines, [versus.py](versus.py): 30 graphs per speed, 2 seeds, same steps):

| | new - old | time |
|---|---|---|
| 3.33 bps | +0.23 +- 0.14, and 2 of 30 graphs get no flyer at all | x1.64 |
| 3 bps | 0.00 +- 0.05 | x1.48 |
| 2.5 bps | -0.02 +- 0.03 | x2.30 |

**Not applied.** What flew was right, so the rules know it well enough. Open: why two graphs get nothing (`out/f20.t`: "no place for a piston" 7,300 times where the old builder has 1). My guess, not shown yet: 23 new spots have power only through foreign glue, and three of four turns do not look at that (`Builder::rich`), so a start that chose such a spot can never place it. That could also be why 3.33 bps got heavier. Leaving those spots out in `column.rs` made the builder hang, so that is not the way: the choice of the spots has to know about `rich`. Also open: why the builder still cannot go on from `tm_7pl_2.5bps` (its pistons are known to `behaviours`, so it is the reading of the power that misses something); and to look through the many new places seldom, so that it costs no time.

`moves` and `cycle` of a graph in the estimate were floating-point numbers since the port from JavaScript, for arrows that do not act in every cycle. Three times a third was then 0.999999 and not a whole move, so the graph counted as unfinished and a power block was missing. Now they are whole numbers, counted over so many cycles (`Graph::over`). 300 usual graphs at five speeds: the same answers as before.

## Pictures
![Ring of 9, where it began and where it ended](pics/ring_of_9.png)

![The prettiest: a crown of six equal chains (PL17), a star of David (PL22), a pinwheel of six pulled roots (PL26)](pics/pretty.png)
