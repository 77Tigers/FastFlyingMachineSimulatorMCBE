# Eight new tricks for the builder (30 December 2026)

Goal: flyers that could not be built before. Slower is fine, better only after long builds is fine too. A trick stays if everything that it builds
really flies. Measured with `../weight_forward_20261229/versus.py` (same graphs, seeds and steps; new - old in PL with a fraction).

## 1. Power through glue of any segment

Before: an observer or lightning rod of A could power a piston through glue of B only if B brings that piston. Now B may be any segment.

The first try (29 December) left some graphs without a flyer. Three causes, each repaired:

- Most of the new places do not work: the glue of B would drag the observer of A away at some other moment. The builder found them cheap, tried them first
  and failed each time. Now it knows on which sides such an observer can be (`Builder::sides`), which depends on whether one stroke moves both segments.
- "A longer row of redstone blocks before a pusher only if nothing else works" counted such maybe-power as working.
- Moves were shared out so that no piston with power was left for some of them. That failed at once without costing a step, so the builder never stopped.

One flag (`rich`) meant two things: look at power through other glue, and choose pistons that shove. Now it only means shoving (`shoving`).

24 graphs per speed, 3000 steps, 2 seeds: 3.33 bps +0.10 +- 0.11, 3 bps -0.06 +- 0.07, 2.5 bps -0.05 +- 0.06, no failures. Time x1.5, x1.6, x4.7.

## 4 and 7. Not a trick inside a segment

A segment is one connected component of glue. A row slime, redstone block, slime is two segments that move alike, and the back one pushes the front one; the
same for slime behind honey. I first merged such pieces into one segment (`out/bar_of_glue_merged_segments.patch`, taken out again): then the flyer has
another graph than the one that was asked for. Both belong to 6, where blocks of one segment push another one without a piston.

## 8. Power through smooth stone and glazed terracotta

What an observer or lightning rod faces may now also be smooth stone or terracotta, of any segment: nothing sticks to a block of another segment there. With
2 and 3 this is what `tm_7pl_2.5bps` needs: `graph-construct read` now says "whole", so the builder can go on from it. From its graph alone, 6000 steps
come to PL7 in 5 of 16 builds, the builder of before in 0 of 16.

## 2 and 3. A piston stands in for a block

One rule for both (`build/stand.rs`): for as long as a segment carries a piston that is in, that piston is as good as a block of the segment. Right behind another
piston it pushes that along (a piston train), right before a pusher it passes the push on. Neither takes any glue.

## 6 and 7. Segments that push each other

A share can now be made without a piston: a block of the source is right behind the victim whenever that has to move. Such segments may also move alike, so a chain
of loose pieces is possible. A graph for it: `arrow 4 push 0 2` where 4 has the word of 0. The old builder refuses it, the new one built all 10 (5 graphs with one
to four such segments, 2 seeds), all fly, and all read back whole.

## Does everything fly?

`broken.sh`: 285 of 288 with 2, 3, 5 and 8 (3 took too long), 143 of 144 with 6 as well (1 took too long). None that does not fly. All 334 flyers of the bank are still
accepted, except 11 very large ones that take longer than 40 s (one of them compared: as long as before).

## Not from these tricks: `explore --same` gets stuck

From one start (`six_segments_3p33`, 200 steps, 8 builders, seed 1, PL22) `explore --same --lock` finds nothing in 8 s with any segment locked, also in the program of
before today, while `build --from` that flyer comes to PL16 at once. A test had this start by chance and now has another one. See TO_APPLY.

## 1. Redstone blocks that go along with several segments in turn

To the physics such a block is a piston that never fires, so all rules for pistons hold for it (`Piston::shared`, `build/shared.rs`). Which ones there are: with one segment from
some tick on and with another one from a later tick on, for all pairs that a piston connects. The squeezer `power` takes some pistons out, puts one back with power from such a block, and then the others.

- Correct: in the test some 40 changes of three bank flyers get such a block; all fly, the counted loads are right, and all read back whole. `broken.sh`: 144 of 144 good.
- **No gain seen yet.** None of those 144 flyers (1500 steps) kept such a block. In the PL11 flyer of 19 segments the best change is 26% more energy than without (loads up to 14 in place of 11).
  The first version of the squeezer (new power for a piston that stays where it is): 3 bps, 24 graphs, +0.05 +- 0.08, time x1.01.
- Fuzz: 41 flyers with such a block, 150 random changes each: nothing that the rules accept fails in the simulator. One is `shared_redstone_block.flyer`; `four_segments_pushed_by_blocks.flyer` is one for 6.
- It stays in, as it is correct and costs little. Long builds may still use it.
- Not done: such observers; symmetric flyers; pistons that *only* such a block can power. The plan still leaves those out, so without observers and rods some graphs cannot be built
  ("these pistons cannot make all moves", 2 of 8 tried) where they perhaps could. With all blocks no graph of the database fails.

## The page did not start

The block list of the page got smooth stone and terracotta with a name that the palette does not have, and then the whole page stopped. That was in the commit of trick 8, never pushed. Repaired, and `graph.test.js` checks the names now.
