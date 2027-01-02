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

## What do all tricks together bring on usual graphs?

`gc-whole` is the builder of yesterday. All against it, 2 seeds, new - old:

| builder | steps | 2.5 bps | 3 bps | 3.33 bps | time |
|---|---|---|---|---|---|
| all tricks (12 graphs) | 3000 each | -0.05 +- 0.08 | -0.17 +- 0.07 | -0.33 +- 0.12 | x8.5 to x13 |
| faster, new power through others in one of four turns (24 graphs) | 3000 each | -0.03 +- 0.06 | +0.11 +- 0.05 | +0.10 +- 0.13 | x3.8 to x5.7 |
| the same (16 graphs) | old 9000, new 3000 | +0.21 +- 0.07 | +0.39 +- 0.07 | +0.82 +- 0.17 | x1.4 to x1.7 |

So with the same steps it is a little lighter or the same, and **in the same time the old builder is still better on short builds**. For a search of usual graphs that counts.

## Faster, with the same flyers

Checked on four graphs, block for block the same loads. 2000 steps of `2.5_2`: 6.3 s to 2.8 s, `2.5_0`: 0.92 to 0.49 s, `3.33_0`: 1.40 to 0.86 s, `3.0_1`: 2.48 to 1.41 s.

- Power that is nowhere yet had a board of its own for every kind of it (hundreds, with links). Now only what is there has one.
- Which sides of a block an observer can face was asked for places that cost too much anyway.
- Stand-ins were looked for in the whole flyer and not only near the new piston, and when a block carries a piston was worked out anew every time.

Later that night: power through other segments is tried in every turn again. One turn in four was the only one of these changes that can cost quality, and **long builds are what counts**. Without it the flyers are the same as before all speed-ups, in a quarter less time.

Old for 150000 steps against new (one in four) for 50000: +0.07 +- 0.03 at 2.5, +0.09 +- 0.08 at 3, +0.17 +- 0.11 at 3.33 bps, time x1.3 to x1.5. Three times the steps for the old one, so this says nothing about quality with the same steps.

## Plan (agreed on 2026-12-30)

1. Quality version: all tests, push; old against new with the same long steps.
2. Go on from the record flyers with the new builder.
3. `choose.py`: many graphs, not only those that the estimate likes, each built shortly and long; some made for the tricks.
4. From these: which way to choose graphs is best in the same time: the estimate, very short builds, or both?
5. Teach the estimate and the designs what the tricks do; it stays only if it helps for graphs that it has not seen.
6. Put the best way into `breed.py`, perhaps with now and then a graph that the estimate dislikes.
7. A search with that at 3.33 and 3 bps.

## Segments that take others along, for the estimate and the searches

The builder could do trick 6, but nobody ever asked for it. `graph-construct options` only knew pistons, so no design and no changed copy had a move that only a block makes: every
bump has at least one tick at which no piston can push. And the estimate looked for other words when it did not know how to make those of the graph.

- `Way::bump` (ways.rs): a block of the source right behind the victim. No piston, no power, and at that tick the source carries the weight of the victim as well. Every chain of them has to begin with a piston (`Schedule::starts`), else a ring of segments pushes itself.
- `words` in the input of `estimate`: exactly these words. `prefer` tried them first and could then answer for others (4 of 72 graphs); `tools/graphs.py` always means its own words.
- `options` lists the `bumps`, `Space.child` uses them. All moves of a bump or none.

Bump graphs (`target/bumps`, two builds each of 5 graphs), the heaviest segment:

| graph | estimate before | now | built |
|---|---|---|---|
| a | 9 | 13 | 13, 13 |
| b | 9 | 17 | 14, 18 |
| c | 9 | 15 | 14, 14 |
| d | 10 | 16 | 19, 14 |
| e | 11 | 15 | 15, 16 |

**More graphs are possible.** Of 161 random graphs of 2 to 4 segments without a timing 16 have one now. A ring of three pushes with 3 moves in 10 ticks was said to be impossible for certain; it builds at PL30
and flies. `1>0, 2>0, 2>1, 0<1, 1>2 2` (2 moves in 6) went from PL27 to PL24.

**But light flyers get no lighter by it, says the estimate.** The best of 60 copies with a bump had 0.0 to 5.7 more burden than their parent (12 parents of the lightest tenth, three speeds), those without a bump
got lighter than the parent in most cases. The reason is simple: whoever moves the source moves both, so two segments of 7 are as heavy as one of 14. It can only pay for very small segments, at a tick when the source has
less to carry than usual, and that is what the shared redstone block of trick 1 does.

## Long builds do use the tricks

17 of 21 flyers of 150,000 steps have pistons that the builder of yesterday could not place there (`uses.py`), up to 11 in one flyer. They are rarely lighter for it: of the first 20 pairs of old and new half end
at exactly the same level (one at 10.0, 3 bps). So for these graphs the graph seems to be what stops them and no longer the builder.

## Old against new for long builds, stopped half way

150,000 steps each, 24 pairs: 2.5 bps 0.00 (3 pairs), 3 bps -0.06 +- 0.04 (14), 3.33 bps -0.03 +- 0.05 (7). Never clearly worse, rarely better.

## The record flyers stay where they are

`onward.py`, both builders, 30,000 steps, 3 seeds, from the blocks of ten record flyers: nine stay at their level to the block. seven_segments (2.5 bps) goes from 5.80 to 5.75 with both; ring8 from 5.86 to 5.83 with 2,000,000 steps (old builder).

**A kick does not help** (`kicks.py`): 1 to 3 of the heaviest segments count 1 to 3 blocks heavier for a short time, then on without that. 21 flyers of long builds, 4 minutes each: in 6 just going on got lighter, in none the kick.
But going on in short steps, taking everything that is not heavier, made 14 of these 21 lighter although they had 150,000 steps before. `breed.py` does that (`on`).

## Which graphs get light: the estimate or a short build?

`choose.py` built 265 graphs of 36 cases (designs of one size, or changed copies of one graph; 3 speeds), taken at random and not by the estimate, with 400, 1300, 4000 and 24,000 steps. Links with the long build, within a case:

| | estimate (12 ms) | 400 steps (6 s) | 1300 steps (6 s) | 4000 steps (13 s) |
|---|---|---|---|---|
| designs | 0.80 | 0.80 | 0.85 | 0.92 |
| changes | 0.84 | 0.52 | 0.70 | 0.79 |

- **The estimate is about as good as a short build and 500 times cheaper.** Its favourite was the lightest of all in 23 of 36 cases.
- **Best is both**: it chooses one of 1000, a short build tries several of those. By `chosen.py` that gives 0.1 PL in 100 s, 0.35 to 0.6 in 300 s and more after that. (It takes everything as normally distributed, so do not trust the second digit.)
- `breed.py` had this already, but its shortest first build was 12,000 steps.
- **Graphs that it dislikes are not worth a turn of their own.** The lightest graph of a case was in its worse half in 2 to 4 of 36.
- 400 steps cost as much as 1300: the first flyer takes the time.

## Large flyers took 60 times as long

A search with short first builds (`ab1`) tried designs of 60 to 70 segments, and these took minutes for 1333 steps. The new power through blocks of others is a feed for every pair of segments that move right for it, so there are
thousands per piston in a large flyer, and four places went through all of them. 72 segments, 1200 steps: 2 s before the tricks, 136 s with other work beside it (60 s alone), now 16 s; 12,000 steps: 11 s before, now 49 s, so x4.5 as for small ones.

- The plan looked up every link in a list: 25 s, now 0.6 s with a map. The same for the list of what a share wants (`Around::new`).
- `Spot::fed` looks at the lane first.
- `drop_in` made and priced every option for power. Now they come in the order of what they cost at least, and it stops when no other can be cheaper.
- These lists had 16-bit numbers. At 72 segments they were nearly full, and above that they would have gone wrong without a word. Now 32 bits.

The flyers are not the same as before to the block, as `drop_in` draws other random numbers.

## A better `burden`

`teach.py` (what parts of a segment say more or less than the estimate thinks) on the 265 graphs, together with 2,900 graphs of the database (four speeds, builds of at least 20,000 steps). Links with what was built:

| | new builder 3.33 | 3 | 2.5 | database, lighter half: 3.33 | 3 | 2.5 | 3.57 |
|---|---|---|---|---|---|---|---|
| burden before | 0.83 | 0.92 | 0.70 | 0.44 | 0.37 | 0.55 | 0.34 |
| only without its 1.25 for a second pull | 0.85 | 0.92 | 0.79 | 0.50 | 0.54 | 0.61 | 0.34 |
| **strain 0.63, second pull -1.34, own redstone -1.07** | 0.86 | 0.92 | 0.85 | 0.51 | 0.56 | 0.67 | 0.36 |

With one speed left out of the fit it gains at the other ones as well (0.00 to +0.19). `paired.py`, the best of 300 by each number, 12,000 steps, new - old in PL:

| | changes | designs |
|---|---|---|
| 3.33 bps | -0.13 +- 0.07 | -0.15 +- 0.16 |
| 3 bps | -0.09 +- 0.05 | -0.09 +- 0.06 |
| 2.5 bps | -0.03 +- 0.10 | -0.09 +- 0.05 |

Lighter in all six. Now `Estimate::burden`. Why the second pull changed its sign: the estimate already counts more glue for it, and since tonight it answers for the words of the graph and no others.

## Shorter first builds in `breed.py`

A build of 4,000 steps already told most of what a long one does, so the search may now begin with 1,333 steps instead of 12,000 (`next_step.FEWEST`); the score decides when a graph gets more. Old search with the old burden against new search with the new one, from nothing, 22 minutes, 2 threads, seeds 1 and 2, the level of the best flyer:

| speed | old | new |
|---|---|---|
| 3 bps | 11.50, 11.00 | **10.67, 10.80** |
| 3.33 bps | 14.75, 14.75 | 14.80, 14.75 |

At 3 bps both new ones are better than both old ones, at 3.33 it is a tie. Two seeds are few. The new search does 3 to 15 times as many builds.

## The best graphs of the database, built anew

`anew.py`, the 120 lightest graphs of each speed with 12,000 steps from nothing:

- 3 bps: `2bba9b2fccbe` (15 segments) ended at level 10.00 where the database had 10.5: 11, eleven times 10, 9 9 8. One block too many for a PL10 with 15 segments; the PL10 records have 19 and 21. It was a lucky build: 8 other seeds gave 10.67 to 11.0 (old builder 10.5 to 11.0), and 4 times 30,000 more steps from it changed nothing, with either builder.
- 3.33 bps: the best was 14.50, the database has 13.86. Much shorter builds than those of the database, so this says nothing about the tricks.

## Graphs without a timing

An estimate can say `burden` 17 for a graph for which it finds no timing (`"reason":"power"`), and `burden` 20 is good at 3.33 bps. Such a graph cannot be built. All 4 graphs that failed had no timing, all 707 that were built had one. They came from changing designs for long (`polish.py`), as a later change can take away one tick of a bump, which needs all of its ticks.
`breed.py` now leaves them out.

## Changing a design before it is built: no gain

`polish.py`: with the same 400 graphs asked, either the best of 400 designs, or the best of 100 and then 300 changes of it, keeping what has less burden. 12,000 steps, polished - random: 3.33 bps -0.03 +- 0.16 (11 pairs, and 4 more that failed for the reason above), 3 bps -0.06 +- 0.12 (16 pairs). The lightest flyers are not from the polished ones. Not applied. The run was cut off by a crash of the computer at 07:00 (24 pairs each were planned), so a small gain is not excluded.

## Large flyers: a bad start stays bad (30 December, midday)

`versus.py` at speeds that were not tested yet found a graph with 55 segments (3.57 bps, `out/big_55.t`) where the new builder ended at PL44 and the old one at PL21. Not all seeds: it is a lottery, and **the old builder plays it too**. The level after 300 steps, 24 seeds:

| builder | nothing | 35 or more | middle | worst that is left |
|---|---|---|---|---|
| before the tricks | 7 | 2 | 27.4 | 53 |
| this morning | 0 | 8 | 29.2 | 67.5 |
| far blocks at their real price | 0 | 3 | 24.9 | 55 |
| and 8 tries to connect it | 0 | 0 | 25.0 | 27 |

Such a start is never repaired: with 12,000 steps seed 1 ended at 43 where others ended at 20.5 to 22.

1. **A power block hung 85 blocks away from its segment.** When a planned piston gets its blocks (`drop_in`), a block that is far away was priced as so many times one more block. But the price of a segment grows with every block, so on a light segment 85 blocks looked nearly free. Now every block costs more than the one before (`Price::about`). The old builder has the same mistake; the tricks offer power from many more segments, so they fall for it more often.
2. **While the loose flyer is connected, a piston that is in the way goes out and is put back last, wherever there is room**, once 35 blocks away from the others. Then four segments are long together, and no small change repairs that. With 8 threads there were 8 tries and the lightest counted; with one thread, as in all searches, there was one. Now it is 8 tries for any number of threads.

Ordinary graphs (`versus.py`, 20 graphs, 2 seeds, 6000 steps, new - this morning): 2.5 bps -0.01 +- 0.04, 3 bps -0.07 +- 0.07, 3.33 bps -0.13 +- 0.06, in the same time.

The tricks at speeds that were not tested before (10 graphs, 12,000 steps, tricks - none, before the repair): 2 bps +0.03 +- 0.12, 2.73 bps +0.04 +- 0.30, 4 bps -0.18 +- 0.27, and 3.57 bps +2.46 +- 2.11, all of that from the one flyer with 55 segments. So no gain there either, and 2.3 to 5.8 times the time.

Large graphs of the database with 35 to 45 segments (`large.py`, 12,000 steps, one seed each, 12 pairs, stopped early): much the same with and without the repair, but 16.5 became 14.88 once. Bad starts are mostly a matter of very large graphs and of difficult speeds.

## Going on from a flyer: start colder

A flyer that is there already was changed with a heat of 2 / segments at first. An older test ([why not enough](../why_not_enough_20261229/NOTES.md)) said that 0.03 is better for 10 segments and more, and that small ones may want something else. `heat.py`: light graphs of five speeds, built with 12,000 steps, then on with both heats and the same seeds. 0.03 against 2 / segments:

| segments | 12,000 steps more | 24,000 steps more, other flyers |
|---|---|---|
| 3 to 6 | -0.083 +- 0.083 | -0.246 +- 0.091 |
| 7 to 12 | -0.071 +- 0.065 | -0.040 +- 0.076 |
| 13 to 22 | -0.118 +- 0.095 | -0.171 +- 0.081 |

Lighter in all six (56 flyers lighter, 18 heavier, 46 the same), and no rule by size is needed. 6 / segments^2 was no better (-0.06, -0.12, +0.02). Now `COOL` in `search.rs`.

## Three pistons in a row at 3 bps (Ruben's question, 30 December 13:40)

Slime, piston, piston, piston: the hindmost fires in slot 0, the middle one in slot 1, the foremost in slot 2. The timing fits without any slack: each piston is out for one slot and comes in for one, and has exactly as many slots left as it still has blocks to go (3, 2 and 1, as it was pushed 0, 1 and 2 already). One bar of three glue blocks of the pushing segment, beside the row, brings all of them home, and the pushed segment needs one glue block in front.

Power is the difficulty. A power block beside the row passes all three pistons: none of the ten words of 3 moves gives the first or the second piston power at the right moment only (`sweep3`: 0 ways, the third has many). **Through a stone it works (Ruben's idea):** the stone is on one segment, the observer or lightning rod on another, and they only meet when that piston has to fire. 72, 88 and 90 ways for the three (stone or terracotta, any words), and all three together on the three free sides of the row with the usual words.
Checked by the rules of the builder (`check`, files in `three_in_a_row/`), one piston at a time and all together. The builder's rules want a pushed piston to touch glue of its segment, and the middle one only touches pistons. Two in a row is in some of our flyers already.
It was read wrongly at first: the text format of layouts read stone as a redstone block. Repaired, and an unknown block is an error now.

**It flies (14:20): five segments, 3 bps, PL16, 80 of 80 cases.** Two in the bank (`pl16`):
- `three_pistons_in_a_row_3bps`: with glue of the pushed segment beside the middle piston, so that the builder's rules accept it. A dev build of the builder made the rest of the flyer around the row: 7 of the first 80 starts flew, PL16 to 23. An ordinary ring of five at this speed is PL15 with the same few steps, so the row costs weight here. Six longer builds (60,000 steps, three starts): three ended, at PL19, 19 and 20, the others ran out of time.
- `three_pistons_in_a_row_bare_3bps`: no such glue at all. Made by hand from the first one ([bare3.py](three_in_a_row/bare3.py)). `check` rejects it ("nobody carries it at ticks {0}"), the simulator flies it 80 of 80 times: **a firing piston takes the pistons along that it pushes, and the builder does not know that.**

A trap on the way: without the glue it did not fly at first, but that glue was also right behind a glazed terracotta block, which does not stick to glue and has to be pushed. With stone in its place it flies.

What the dev build had, and the builder does not:
1. `spots` in `column.rs` only offers more than one block between a piston and its glue when nothing shorter always works. The hindmost piston has two pistons there, so it had no spot and the builder could not even read the flyer.
2. `fixed` kept only the pistons of a segment in place, its glue could grow. With the real `fixed` nothing was found.
Still to do for a builder that finds rows by itself: the rule above (in the physics, counted for the pushed segment), and putting in or taking out a whole row at once.

**Is a row of two any use? (Ruben: two from one segment, two from another; 30 December, afternoon)** The builder can already make rows of two, without extra glue. It hardly ever keeps one ([rows_in_flyers.py](three_in_a_row/rows_in_flyers.py), looks at the tick at which the back one fires): 1 of 108 recent builds at 3 bps, 0 of 120 at 3.33, 0 of 41 in the bank at PL10, PL14 and PL16 (without the two of today). None of the three known ones is a record.
It is not for want of power ([two.py](three_in_a_row/two.py), by the rules of `check`, one piston at a time): at 3.33 the back piston has 48 to 195 ways for each of the six pairs of firing slots, **but all of them go through a stone, apart from 3 with an observer**. A plain redstone block never works for the back one. At 3 bps it is the same. The builder has the stone feeds in its own list too (`spots`). So a row costs a stone and a rod or observer, held by two segments, where other pistons may do with one block.
Glue ([two_glue.py](three_in_a_row/two_glue.py)): by the rules one block of the pusher beside the back piston is enough, as that one pushes the front one home. If the back one does not fire in the first slot, it needs one block of the pushed segment as well. In the simulator ([onebar.py](three_in_a_row/onebar.py), bare row of three, higher limit): without the block beside the middle piston it flies 80 of 80, without the one beside the front piston it does not. Why not is open.

**Tested: forcing a row makes flyers heavier.** [forced.py](three_in_a_row/forced.py) with a test build of the builder (`ROW=segment:tick`: that push has to come from the back piston of a row; not in the shared code): good graphs of 22 to 25 segments at 3.33, the same rough start and the same steps with and without the rule, 1 builder. Only flyers that really have a row count ([forced_has.py](three_in_a_row/forced_has.py)); in more than half of the builds the share of moves changed so that the rule had nothing to do.
- Graphs as they are (6,000 steps): heavier 18, same 4, lighter 2.
- One segment with 4 pushes from one other changed to 2 and 2, the other partner at random from those close by (2,000 steps, 14 graphs): the split alone is heavier 14 of 14 times, by 0.5 to 8 PL. With a row on top: heavier 9, same 1, lighter 0. None of 2,123 recent builds at 3.33 has a 2 and 2 split either.

So the search does not miss good rows: they cost weight. Not covered: graphs that are designed around a split, long builds.

Not applied to the builder, so no row in TO_APPLY: the rule that a firing piston takes along the pistons that it pushes. It only matters for rows of three or more, and rows of two are heavier already.

## The choice of the timing (Ruben's graph of five, 2.5 bps, 30 December)

`B>A 2, B>C 1, C>D 2, D<C 1, D>E 2, C<B 1, A<B 1` with 2 moves in 8 rt. The page takes mwmw for all segments: estimate PL9, built PL9. [all.py](timings/all.py) asks for a timing with each of the 2592 sets of words (A is mwmw or mmww, the others anything) and builds all 176 that work (2,500 steps, 1 builder, 2 seeds): five of the 352 flyers are at PL8 and have exactly this graph ([same.mjs](timings/same.mjs) compares what a run shows), such as A mmww, B wwmm, C mwmw, D mwwm, E wmmw with 8 8 7 7 7. Its estimate is 8, the lowest of all, so the estimate would take it if it looked there. It does not because `estimate` goes through five kinds of pistons and stops at the first that works (checked with a test build: this timing comes with the fourth).
Many of the 352 flyers have another graph than the one asked for (only 32 have exactly this one), as one push or pull may move two segments at once.

Tilings, same day: mmwmmw with 4 blocks at PL16 with the new program: none. mv4 with 6 blocks at PL40: no answer in 90 minutes.

**How much does the choice matter? Little, for larger graphs.**
- [others.py](timings/others.py): the chosen timing against others that differ in one to a few segments, 12 test graphs per speed, 4 new builds each. The best other one is heavier: +0.29 +- 0.10 at 2.5, +1.36 +- 0.32 at 3, +2.21 +- 0.25 at 3.33; lighter by more than 0.3 for 1 of 36.
- [deep.py](timings/deep.py): the estimate starts at the fourth or fifth kind of pistons (`DEEP`, a test build). 60 test graphs: nearly always the same timing or none; where it is another one the estimate never says that it is lighter. Small random graphs ([small.py](timings/small.py), 4 to 8 segments): for 7 the fourth kind is lighter by the estimate, built 4 of them are lighter (by 0.5 to 4.2) and 3 heavier (by 0.5 to 2.4).
- [maybes.py](timings/maybes.py): the five graphs where another timing looked lighter, now with 24 seeds each: -0.39 +- 0.52, +0.80 +- 0.13, +0.52 +- 0.10, +0.30 +- 0.13, 0.00 +- 0.12. So those were luck.
- [far.py](timings/far.py): timings that differ nearly everywhere, for the graphs of the PL14 records at 3.33. About 3.5% of 7200 tried ones work; those that were built differ for 11 to 17 of some 22 segments. The burden of the record's own timing is 19.6 to 19.9, of the others 20.7 to 28. Long builds (8000 steps, 6 seeds): own 15.5 to 15.9, others 18.5 to 21.7.
- [odd.py](timings/odd.py) ([output](timings/odd.txt)): 1074 graphs of 3 to 26 segments at all speeds. For 28 the fourth kind of pistons has a lower estimate. Built (1500 steps, 6 seeds) it is no lighter: +0.13 +- 0.45, but of 26 the best of both is 0.43 lighter than the best of the usual one. For two more only the new one could be built at all. So the estimate cannot choose between kinds; building both can.

**Answer: the chosen timing is as good as any for larger graphs. For a few small ones building two is worth it.** The page does that now (`both` in `estimate.rs`, several timings in `maker.js`): the graph of five gets PL8 in 5 seconds. `breed.py` does not: only 3% of graphs have a second one.

The page: an opened flyer had arrows from the segment whose piston fires to all that the stroke moves, also to those that another one shoves along. Now the one that shoves gets the arrow. Of 193 flyers (half of the bank up to 1500 bytes, and new ones) 48 had a segment whose arrows did not add up to its moves, now none.
