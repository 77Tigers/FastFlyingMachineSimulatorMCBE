# Whole flyers with light chains: how light can the back and the front get? (2026-12-27)

Asked by the user: keep the best chains of N2, N3 and N4, and make the back and the front lighter. "If I wanted to make a flyer at this really low push limit, what would I be forced to do?"

## N2 (2.5 bps): a whole flyer at PL6 with a middle as long as one likes
[ladder16_pl6.flyer](ladder16_pl6.flyer) (7 segments per chain), [ladder24_pl6.flyer](ladder24_pl6.flyer) (11 per chain) and [ladder32_pl6.flyer](ladder32_pl6.flyer) (15 per chain, with `climb.py`): **PL6 everywhere, 80 of 80 cases at 2.5 bps.** PL6 is also the record of 2.5 bps, so the long middle costs nothing.

**What one is forced to do.** The pistons that move a segment ride on others, so all segments together carry as many pistons as they get moves. If one segment carries more than it gets, it is too heavy. So near PL6 *every* segment has to give two moves and get two.
- A chain does that by itself in the middle: pushed by the one behind, pulled by the one in front.
- The front end does it if two chains meet: the tip is pushed by both and pulls both.
- The back end is the tip backwards: **a back segment that is pulled by both chains and pushes both.** Nobody is behind it, so there is no loop that has to reach back.
- That is exactly the graph of `bank/pl6/ring8_2p5`, which I first used as "a back" with chains stuck on. It is a back, a front and two chains of 3. It only has to be made longer ([ladder.py](ladder.py)). The words of the segments repeat every 4 segments, half a cycle later.
- The back segment weighs 3 to 4, so the back is even the lightest part.

**The goal is PL5 for the whole flyer (user, 17:50).** Not with this kind of ladder, as the builder makes it: loads go 6, 5, 6, 5 (2 glue, 1 power, 3 pistons, then 2 glue, 2 power, 1 piston), 11 blocks per two segments. No proof.
- [paths.py](paths.py) builds *all* ladders of this kind (all words, chains of 1 + 1, 3 + 3, 4 + 4, 3 + 4, 3 + 5, 5 + 5, 5 + 6 and 7 + 7 segments): none came to PL5; the lightest again had 11 blocks per two segments in the chains.
- The known middle at PL5 (`middle_20261227`) is another kind: there the push is the *first* move, here it is the last. [closed.py](closed.py): from a back that is pulled by both chains one never gets to that kind. Its back needs a loop, and a loop has to reach back.
- [twist.py](twist.py): the PL5 middle with a loop made of the chains themselves (a segment of one chain pushes the last one of the other). It works for all ways tried, but at PL8 (20,000 steps). `pairs.py`: ring8 as a back, then two chains of the PL5 kind: PL8 too.
- [ring4.py](ring4.py): what is forced if every segment gives two, gets two, and all are of the PL5 kind. The last segment of a chain misses its first move and has one move to give. Four chains, whose last segments begin 2 ticks after each other, can pull each other in a ring; two chains meet in a tip, so two tips. By the distances of `options` that ring has to reach only 2 blocks in all, two last segments that push each other 6. **The count is perfect, the flyers are not:** PL9 with 24,000 steps, PL8 and 9 with 250,000 (12, 16, 20 segments), no better than twist.py. So a balanced graph alone is not enough. **The ring is not the heaviest part.** With 8 to 11 segments per chain (200,000 steps, shifts, one build each: `out/ring4_L*.log`) the four last segments weigh 6 to 8, the same as the middles (4 to 8), which are known to be possible at 5; the tips weigh 7 to 8. So the builder does not find the PL5 chains here at all, and these builds do not say how light the ring can be. In the build of 4 and 5 segments per chain most is glue that no piston and no power needs (`parts`: 0 to 3 blocks per segment). Next: lay out the known PL5 chains with their tip first (`out/par_1.flyer`, side by side) and build only the ring.
- [twist_neat.py](twist_neat.py): that, but with the simpler back of twist.py (two chains laid out, their last segments push each other, nothing else). The middle stays at 5 as laid out. The back is at 9 to 20 so far (best whole flyer at PL12 with 20,000 steps), lighter than with ring8 behind the chains (17 and more). The tip is not at 5 there yet (9 to 13), though it is known to be possible: the pieces that the text of `longer.py` leaves out near the tip are made anew badly. All tries: `out/twist_neat.jsonl`.
- The two chains of `middle_20261227` run apart sideways, 1 lane each per 2 segments. So a longer middle always has a wider and heavier back (17 and more). Two chains that run side by side exist (`HOW=same,swap merge.py`, out/par_1.flyer: all at 5 but the first segments), with ring8 behind them the back is still at 17 or more.

**The ends have room to spare (user, 18:05), and the flyers show it.** A middle segment of the PL5 kind is 2 glue + 1 power + 2 pistons. In `out/par_1.flyer` (`parts`) the two last segments need 1 piston and *no* power (loads 4 and 6, of which 1 and 3 glue that nobody needs), the second one of a chain needs 1 glue and 2 pistons, no power (load 3). The back segment of ladder24 weighs 3: 2 glue, 1 piston. So a last segment has 2 blocks left. In the ring of ring4.py each needs 1 piston and probably 1 power more: exactly 5, with nothing left for reaching. The second ones may have up to 2 left.

**Only pulled chains (question of the user).** [pulled.py](pulled.py): each segment begins 2 ticks after the one behind it and is pulled by the next one and by the second one in front. The back needs nobody at all, there is no loop; only the two foremost are pushed (3 moves in all). It flies for 4 to 16 segments at the first try: PL10 with 4, PL11 with 5 and 6, PL12 and 13 with 12 and 16 (40,000 steps, 2 builds each, one builder). Middles weigh 9 to 13. The exact solver (`pulling.sh`): with one repeating segment this chain cannot be PL8 (0 of 144 ways left, no time-outs). Not known: 9, and units of two segments. For the push and pull chain one repeating segment was not enough for PL5 either, two were.

## The front is not solved at PL5 (evening of 2026-12-27)
**A mistake of mine.** I took the tip of `middle_20261227` as done: "middle and front at 5". [alone.py](alone.py) takes the back away and asks which pistons still have power: in all three flyers tested (18, 26 and 14 segments per chain; the one with 22 could not be read as two chains) **10 pistons near the tip have none**. The heavy back reaches along the whole flyer and powers the front. **That was never allowed, also not in the side challenge (user): middle and front have to stand on their own.** So "N2 front at 5" is withdrawn. The middle itself is fine, it stands alone.

- [pieces.py](pieces.py): takes pieces out of flyers, turns, moves and *delays* them, and puts them together (needed to lay out pairs of chains 2 ticks apart). Tested: one piece in all 8 turns and 4 delays, always the same loads and the same count of problems.
- [tips.py](tips.py): two exact chains at random places, the builder makes the tip, three segments per chain and the back (last two push each other). 495 places with the tip from nothing: highest load near the front 8 in 73, 9 or more in the others, never 7. 142 places with the tip as the next segment of the first chain: 8 in 2. The best 40 for 40,000 steps more (`tips_on.py`): 8 in 47 of 80, never 7.
- So the best whole flyer with chains at 5 is at **PL8**, and there **the front weighs as much as the back**: tip 8, back 7 to 8, middle 5.
- [tip_exact.py](tip_exact.py): the exact solver on such a front. At three places, blocks at most 2 away from where they are, the rest of the chains fixed: PL7 is impossible with 2 free segments per chain (2 places), PL6 with 2 and with 3 (one place each). PL7 with 3 free ones: impossible at 11 of 12 places (`out/tip_queue.log`), one ran out of time.
- [single.py](single.py): one exact chain that ends alone. The foremost segment is pushed for both moves by the second one, which has 3 pistons; the foremost has only one and could take the power (idea of the user: ends have room, one redstone block powers 3 or 4 pistons). Builder, 24 tries: 8 at best, at both ends. **Exact solver** ([single_exact.py](single_exact.py)), the rest of the chain fixed: the front cannot be PL7 with 2, 3 or 4 free segments (blocks up to 2 away), nor with 3 free ones up to 3 away, and not PL8 with 3; PL9 is found (control). The back cannot be PL7 with 3 or 4 free ones when it is pushed by the one in front of it.
- So *this* PL5 chain has bad ends: the count of blocks says they have room, the places of the blocks do not allow it. Not covered: blocks further away, more free segments, other PL5 chains, power from another chain beside it.

## A counting law for chains, branches and transitions (thought out, not measured)
Every piston rides on the segment that gives the move. So to be light, a segment should not give more than the m moves it gets. Cut a flyer anywhere between back and front, and let F be the pulls that cross the cut backwards minus the pushes that cross it forwards.

**F = moves that the part behind the cut gets from the part in front, net. Along a stretch where everybody gives exactly m, F does not change.**

| chain | F at N2 | at N3 | at N4 |
| --- | --- | --- | --- |
| only pushed by the one behind | -2 | -3 | -4 |
| last move pulled by the one in front, the rest pushed from behind | 0 | -1 | -2 |
| only pulled, move i by the one i + 1 places in front | +3 | +6 | +10 |

What follows:
- **Ends.** F is 0 behind the back and in front of the front. So behind a chain with F > 0 the last segments together give F moves too few (they have room to spare), and in front of a chain with F < 0 the first ones do. A chain with F = 0 needs nothing at either end in the count (that is the ladder of N2).
- **Transitions.** Going to the front from F to F' somebody has to give F - F' moves too many. Pulled -> one push and one pull -> pushed costs 3 + 2 = 5 extra pistons at N2, 6 + 1 + 2 = 9 at N3 and 10 + 2 + 2 = 14 at N4 (the 1 and 2 in the middle are the chains with one pull). The same number is saved at the two ends. The other way round, pushed at the back and pulled at the front, saves them in the middle and costs them at the ends.
- So a transition is never free, but the cost can be spread out: if five segments in a row each give one move too many, each is one piston heavier. At N2 that means PL6 at least if the chain is packed at 5. At N3 and N4 there is more room for it: the pushed chain is at 8 and 10, the goals are 9 and 13.
- **Branches.** Where chains with F1 and F2 grow out of one with F, nothing is lost if F1 + F2 = F. At N2 all chains with one push and one pull have F = 0, but a segment there has only 2 ins and 2 outs, so it cannot be joined to three neighbours by full links. Two chains can *swap* partners for nothing, a real fork needs one segment that gives 3. At N3 and N4 a segment has 3 and 4 ins and outs, so there the count allows real forks, for example F = -1 into 0 and -1. Whether the timing allows the links is another question (`ladders.py`: the neighbour in front can only pull the last move).

## From pulled to pushed in one flyer, and branches (ideas of the user, evening of 2026-12-27)
**[strands.py](strands.py): it works, without any loop, at any length.** Segment k begins 2 ticks after k - 1. Its move i can be pulled by segment k + i + 1, every move can be pushed by segment k - m. So m strands run beside each other. At the back all moves are pulled, in the middle only the last one, at the front none.

| | pulls per segment from the back | 4,000 to 9,000 steps | 300,000 steps |
| --- | --- | --- | --- |
| N2 | 2,2,1,1,1,1,0,0,0 (9 segments) | PL7 (30,000 steps, 2 builds: 8) | PL7, 2 of 2 ([flyer](strands9_n2_pl7.flyer)); from there 156 short tries, none at 6 |
| N3 | 3,3,3, then 6 to 13 times 1, then 0,0,0 (or 0,0 / 0,0,0,0) | PL12 | PL11 in 6 of 7 builds with 13 to 18 segments ([flyer with 18](strands18_n3_pl11.flyer), 5 segments at 11) |
| N4 | 4,4,4,4,1,1,1,1,1,1,0,0,0,0 | PL20 | PL19 (150,000, one build) |

For comparison, 5,000 steps with the record graphs: N3 PL12 (nineteen and twenty-one segments), N4 PL16 and 17. So at N3 this simple pattern begins as light as the graphs that came out of long searches, at N4 it does not.
- A sudden change (3 pulls, then 1) is better than a slow one (3, 2, 1): one build each.
- The middle is the lightest part (9 and 10 at N3, 4 to 6 at N2), the two transitions are the heavy ones. That is where the counting law says somebody has to give too much.
- **Spreading that out over all segments makes it worse** ([spread.py](spread.py)): nobody gives more than one move too many, but each segment has its own mix of sources: N2 PL9 to 13, N3 16 to 20, N4 26 to 33. So a regular pattern counts for more than an even load of moves. This is also why `force.py` and ring4 failed.
- 80 of 80 cases for the N2 and N3 flyers in this folder.

**Pulled only.** `pulled.py` (all pulled but the two foremost): PL10 with 4 segments ([flyer](pulled4_n2_pl10.flyer)). Exact solver, one shape that repeats: 2 of the 4 ways are impossible at PL8, one more at PL7; the last one (pulled by the ones 2 and 3 places back in time order) is open at PL6 to 8, most of it ran out of time. A run with four times the time was stopped by me after about 20 minutes without an answer.
By hand, for one shape with a puller 1 and 2 places in front: with 2 glue blocks either a piston would stand in the block that it pulls or in front of its own glue, so PL5 is impossible. The second puller stands 2 places in front, and a segment that reaches there needs at least one more glue.

**Branches** ([fork.py](fork.py)): a side chain that grows out of any one segment of these flyers. N2 (8,000 steps, 4 builds per place): PLs 7 7 8 8 without; with a side chain of 3 segments from the right place also 7 7 8 8, from most places 8 8 8 8, near the front 9. N3 (6,000 steps, 3 builds): 12 13 13 without; with one of 2 segments the same from 3 of 11 places, 12 12 12 from the foremost. The segment that branches gives m - 1 moves too many and is mostly not the heaviest. So a branch costs nothing *at these push limits*. Whether that holds for a chain that is packed at 5 or 8 is not known.

## Branches at the lowest push limit (2.5 bps, PL6)
"Branches will obviously work at such high PLs, the question is near the minimum" (user). **They do at PL6: [branched23_n2_pl6.flyer](branched23_n2_pl6.flyer)**, 23 segments, 80 of 80 cases: one back segment, two chains, each forks, two tips. It has as many segments at 6 as any ladder.

[fork6.py](fork6.py): the PL6 ladder with 7 segments per chain, both chains fork (after segment i and j), the two side chains meet in a tip of their own.
- **Why it is free.** By the counting law a fork needs one segment that gives a move too many, one piston more. In the ladder the segments take turns: 3 pistons (load 6), 1 piston (load 5). *A light one has room for exactly one piston.* And the first segment of a side chain has nobody to pull behind it, so it gives one too few.
- So forks at even places (light segments) should reach PL6, at odd places not. Short builds could not tell (all PL7). After longer ones: forks at 4,7 and 6,7 stopped with one single segment at 7, in both flyers the fork at 7. Forks at 2,6 and 6,6: PL6 in 1 of 16 builds each (60,000 steps), forks at 6; 4,6: 16 of 16 at PL7, best with only the tip at 7, forks at 6.
- **The rule for other speeds:** find a middle in which some segments are lighter than the rest, and fork there. The N3 and N4 chains that are only pushed have all segments alike (8 and 10), so there a fork costs what the side chain needs, unless the work is shared.

## Which pulls are cheap? The number of partners
[mixes.py](mixes.py): every regular pattern in which each move is pulled (move i by segment k + i + 1) or pushed (by k - m). 5,000 steps, 3 or 4 builds each, one for N4; best build:

| | only pushed | only the last move pulled | only the first pulled | everything pulled |
| --- | --- | --- | --- | --- |
| N2, 12 segments | 9 | **8** | 11 | 12 |
| N3, 14 segments | 14 | **13** | 16 | 22 |
| N4, 16 segments | **21** | **21** | 23 | 37 |

**Do not read this as what such chains weigh (the user noticed).** These are whole flyers without a loop, so the PL includes the back (which is always pulled) and the front, and the m strands are only 3 to 6 segments long each, tied together at the back: nearly every segment is close to an end. And the builds are very short. The exact solver has the endless pushed chain at 6, 8 and 10, here its middle segments weigh 6 to 9, 11 to 14 and 15 to 21. With 300,000 steps the N3 flyers of this kind go from 12 or 13 to 11. Only the order within a row says something, how much a pull costs does not follow from it.
- The last move is pulled by the same neighbour that is pushed, so no new partner. Every other pull brings a new one, and was heavier in all these builds.
- **Balance alone is worth little:** N3 with the first two moves pulled is perfectly balanced (F = 0) and gets PL23, the worst of all 8.
- This is why pulling-only is so hard: move i needs a puller that begins 2(i + 1) ticks later, so every segment has m different pullers, and pulls m others.

## Better backs for N3 without a loop
[backs.py](backs.py): in strands.py the first three segments are pulled by three others each. Now each of their 9 moves may also be pushed by segment k + 2 (it begins at the right tick and is there already as a partner). All 512 ways, 3,000 steps: PL12 to 20, all pulled was not among the best 12. With 200,000 to 250,000 steps two backs are better than all pulled: `hhp_ppp_hhp` and `ppp_ppp_hhp` (h pushed, p pulled, per segment). PL11 in nearly all builds, and with [climb.py](climb.py) **only 2 segments are left at 11** (15 and 20 segments). Not PL10 yet: most builds with 18 to 24 segments stop with 3 to 6 at 11, and 16 short tries each with more heat (0.2, `near.sh`) from the best of them did not get below 11 either.

## N3 (3 bps) and N4 (3.33 bps): the chain fits on, the back does not get lighter from it
The best chains there only push (8 and 10). The first segment of a chain needs 3 (4) pushes from the back, which gets nothing in return. So the back should end in a segment that carries nothing yet. The record graphs of the bank have such ends, where a chain begins anyway: `grow.py` makes that end longer (only the graph is used, not the blocks), `many.sh` builds from nothing.

| | graph | chain | whole flyer | most builds |
| --- | --- | --- | --- | --- |
| N3 | nineteen_segments_3bps + 6 | 8 8 8 8 8 9 | PL11 | PL11, best with 1 segment at 11 |
| N3 | twenty_one_segments_3bps + 4 or + 6 | 8 to 10 | PL11 | PL11, best with 2 at 11 |
| N4 | twenty_one_segments_333 + 5 | 10 10 10 10 11 | **PL14** ([flyer](n4_pl14_26_segments.flyer), 80 of 80) | PL15 |

Records without a chain: PL10 and PL14. `on.sh` and `on2.sh` go on from our own best ones. The N4 flyer came from one with a single segment at 15: 16 short tries with a little heat (`kick.py`, 20,000 steps, heat 0.1), one of them got to PL14. It is 8 blocks too heavy for PL13, the PL14 of the bank 11. `climb.py` repeats that.

**The idea of N2 does not carry over directly.** [ladders.py](ladders.py): the neighbour in front can only pull the *last* move, at every speed (1 of 3, 1 of 4). A back segment that is only pulled then needs 3 (4) helpers in front that start at different times, and these need pushes from other places again. With 2 of 4 a ladder like that of N2 would be perfect at N4, but there is no such timing.

## Copies of the lightest chain next to each other (idea of the user)
[copies.py](copies.py): 2 to 4 copies of the chain that only pushes, and *nothing else*. The last segment of each copy is only pulled, by segments of all copies, and nobody gives more than one move too many. The front ends carry nothing. No other back is needed, and **every graph tried could be built**. One build each unless it says otherwise:

| | copies x length | steps | PLs |
| --- | --- | --- | --- |
| N3 | 2 x 5 | 2,000 | 13 to 16, with 20,000 steps the best stay at 13 |
| N3 | 2 x 8, 3 x 8, 4 x 8 | 8,000 | 14 to 15, 14 to 16, 15 to 17 |
| N4 | 4 x 6 | 2,000 | 22 to 28 |
| N2 | 2 x 6, 3 x 6 | 8,000 | 8 to 9, 8 to 11 |

So it works at once, but as graphs from chance it is 3 PL (N3) and far more (N4) behind the records, and more copies did not help. Longer builds were only done for 2 x 5. The front parts do get light (7 to 10), the first 4 or 5 of each copy, who pull and are pulled, do not. Here the builder places everything itself.

**Laid out neatly first** ([neat.py](neat.py), N3): two copies of the best chain (straight, 8 per segment, from the exact solver) at 500 random places next to each other, straight or half a turn, and the builder only makes the first 5 segments of each. 459 did not overlap and all of them were built. The front parts stay perfect: 8 8 8 7. The back is at PL14 to 32 after 10,000 steps, 1 of 459 at 14; the best 12 for 40,000 steps more ([neat_on.py](neat_on.py)) 5 at 14 and 7 at 15. So a neat layout gives a perfect middle and front for nothing, but the back got no lighter than with free copies (13). More than two copies laid out like this, and at N2 and N4: not tried.

## Open leads
- [balance.py](balance.py), [force.py](force.py): a solver that is asked for graphs in which every segment gives as many moves as it gets and hardly has to reach. It finds the smallest N2 ladder (4 segments) by itself in 6 s. **At N3 it failed the test:** its best graphs after 75 to 100 s (10 and 11 segments, one move more allowed) can be built, but at PL19 to 21 (20,000 steps). So few blocks of reach in its count say little about the real weight: its distances ignore the lanes, and that somebody with many partners needs glue on many sides.
- A proof that ladders cannot be PL5 (`chain_floor.py` with the words of ladder.py as a unit): 25 minutes gave nothing, also not the PL6 that exists. Too large for the solver like this.

## Tubes of four chains, and switching one after the other (2026-12-27, evening)

**All PLs here are of the whole flyer, unless "endless" is said.**

- **A longer chain at the front does not help at N4.** The graph of the record without the chain, same builder, 12 builds of 240,000 steps each: 6 4 3 3 3 2 3 3 4 3 4 7 segments at 15; with five chain segments more: 6 5 5 5 4 7 4 4 6 3 3 10. All 24 are PL15. So the chain costs a little instead of helping. The PL14 with the chain came from a lucky finish; see `out/plain_finish.log` for the same kind of finish without it.
- **Pulled only, two shapes that take turns, endless:** at PL8 98 of 144 ways are impossible and 46 ran out of time, none found (`pulling3.sh`).
- **Tube** (`tube.py`): four chains that begin 0, 2, 4, 6 ticks after each other. The last move of a segment is pulled by the next one of its own chain, the first by its neighbour chain. Only the front level is pushed. PL10 with 12 and 16 segments, 40,000 steps, as a closed ring at every level or as a double helix. No better in PL than the one pulled chain of 4 segments (PL10), but at three to four times the length.
- **Switching one after the other works** (`switch.py`, idea of the user). A double helix of 6 levels goes from pulled to pushed. Per chain: the level from which its last move is pushed / its first move is pushed. All of these have 16 pushes; 6,000 steps, 12 builds each:

| who switches where | PL10 | PL11 | PL12 | PL13 |
|---|---|---|---|---|
| all at once, 3333/5555 | 0 | 0 | 11 | 1 |
| two and two, 3434/4545 | 0 | 7 | 5 | 0 |
| one after the other, 2345/3456 | 1 | 11 | 0 | 0 |
| the other way round, 5432/6543 | 0 | 2 | 9 | 1 |

So the order counts: the chain that begins to move first should switch first.

**What counts most is how short the pulled part at the back is** (6 or 5 levels, 6,000 or 20,000 steps, best of 6): 2345/3456 PL10, 1234/2345 PL9, 1111/1111 (only the back level pulled) PL8. That fits the counting law: a pulled chain gives +3, and all of that has to be given up again further in front.

**First the first move, then the last.** Above the last move is the first to become a push. The PL5 chain is the other way round: first move pushed, last one pulled. Tubes with all first moves pushed from level 1 (.../1111, 5 levels, 20,000 steps, 6 builds each) are all at PL8, with 1 to 9 segments at 8: 1234/1111 is the closest, one segment at 8. The order of the chains counts for little here (5432/1111: two at 8).

Finish of the N4 graph without the longer chain: 15 starts with 16 short tries each (20,000 steps, heat 0.1), 240 tries, all PL15. With the chain one try got to PL14, from a start with a single segment at 15; none of the 15 here was compared for being as close. So: in ordinary builds the chain is a burden, in the finish it is not decided. Either way no sign that it helps by anything but luck.

**Longer builds: [tube20_n2_pl7.flyer](tube20_n2_pl7.flyer), 20 segments in four chains, no loop, whole flyer PL7, 80 of 80.** Eight builds of 150,000 steps each with all first moves pushed from level 1:

| who gives up its last pull where | PL7 | PL8 |
|---|---|---|
| one after the other, 1234/1111 | 3 | 5 |
| all at once, 3333/1111 | 1 | 7 |
| all at once and early, 2222/1111 | 0 | 8 |

With 8 builds that points the same way as above but proves nothing by itself. One level more (24 segments, 100,000 steps): 1234/1111 and 2345/1111 PL7 in 2 of 8 each, 1235/1111 in 0. One level less (60,000 steps): never PL7. So it needs some length for the switch, and past that length does not matter much. `climb.py` from the PL7 ones: 9 blocks too many for PL6 became 8 in four rounds.

**N3: one by one does not help on the strands** (`stagger3.sh`, 15 segments, 8,000 steps, 8 builds each). All three at once: 11 12 12 12 12 12 13 13 and 12 12 12 12 12 12 12 13; one by one in four ways: never 11, 12 12 12 12 12 13 13 13 at best. The three strands lie against each other there and pull each other already, so there may be no neighbour left to borrow from. A tube at N3 has not been tried.

**A neat endless double helix, only pulled** (`pair_pull.sh`, `chain_floor.py --pair`): two strands, the second a turned or mirrored image of the first, each segment a quarter or half turn from the one before, first move pulled in the own strand, last by the other strand. For the first of the four ways (pullers one and two places in front, nothing a cycle further) **impossible at PL10**, all 504 ways, within a 5 x 5 box per segment. The second way (all pullers a cycle further) as well. The third did not run at first: segments of the ring that gives the solver its timing touched by chance, so it had another timing than asked. `chain_floor.py` now takes the next seed then. Control: two mirrored pushed chains, known to exist, are found in 6 of 6 places.

The fourth way of the neat pulled double helix is impossible at PL10 too; the third has not been run yet (`out/third.sh`).

## Graph and blocks in turns (2026-12-27, 21:30 to 24:00: N4 at PL13 or N3 at PL9)
**[evolve.py](evolve.py)**: the builder with heat goes on from the blocks of a flyer although the graph has changed in one or a few moves (`gc-lab16 lab`, 2 to 3 seconds for 6,000 steps, alone on the computer). So a changed graph does not cost a whole new build. Steps: `child` (graph changed, `graphs.Space.child`) and `kick` (same graph), both with a bit of heat; a flyer that ends as light as before but different replaces the old one, so it drifts. Chosen by expected gain per second below the best, as in `next_step.py`.
- First few minutes at N4: 26 segments with 8 blocks too many for PL13 -> **24 segments with 7** ([flyer](n4_pl14_24_segments.flyer), 80 of 80). About a third of the changes of the graph cost nothing.
- The first runs (`out/evolve_n?_mixed`) had a bug: steps shared a file name in tens, so graph and flyer can be mixed up in their logs. Do not learn from those logs.
- **All light segments have 2 partners, all heavy ones 3 or 4.** In the 24-segment N4 flyer the 16 others are at 13 or less already; at 14 are the root (pulled by four), the two splits, their neighbours, and one neighbour of the root (`who.py`). Each of them alone cannot get to 13 while the rest stays (exact solver, 6 s each, one block of room).
- **One segment can pull another only once** (all words, N2 to N4: `graphs.Space.by['pull']`), but push it up to m times. So an only-pulled root always has at least m partners. It can only be lighter by giving less.
- **The graph is what stops N3, not the building.** `out/evolve_n3/9.flyer`: 20 segments, 11 10 10 10 10 and the rest at 9 or less, 6 blocks too many for PL9 (best before 7). Its root (pulled by three, at 11) cannot be at 10 with this graph, if it and its six nearest may be anywhere within two blocks and nobody else gets heavier: impossible, 29 s in the exact solver (`one_less.py FLYER 2 400 1 3 2`). At N4 two blocks of room is too much for the solver (no answer in 260 s), one block is impossible for six of the seven heavy ones, no answer for the seventh.
- `next_step.level` sees no difference between 11 10 10 and 11 10 10 10 10: both are one block from PL10. `evolve.py` therefore uses the level that is left when the 11 is gone as a tie-break.
- `graphs.parse` did not know dots (a move that one of several segments makes); such flyers could not be changed. Now it counts as made by the first of them.

### Who is heavy, and why (late evening)
- **Kinds of segments** (`cuts.py`): of 366 light N3 flyers nearly every kind occurs at 9 or less; the only pulled root is at 11 in all of them. In 571 light N4 flyers all segments with four partners are at 14, always; those with three get to 13 in a few, those with two easily. And in the 24-segment flyer it is always the same seven that are at 14 (36 of 39 builds).
- **An only pulled root at N3 cannot weigh 9**, within two blocks of two different flyers, even if its partners may weigh anything (`root_alone.py`, 12 and 14 s; control: 10 is found). In the database no such root was ever below 10 (11 or 12 in most logs). So PL9 at N3 probably has no only pulled root that gives two moves or more. Not shown: one that gives a single move, more than two blocks of room, other partners.
- **At N4 the root can be at 13**, and so can 4, 7 and 8 (one block of room), 2 and 5 (two blocks); for 6 one block is not enough. Each alone, with heavy partners. So no single segment forbids PL13, all together do.
- From such flyers, one light and the partners up to 46, `repair.py` gets back to 7 too many in seconds, never lower.
- **Fans** (`fan.py`): the graphs with the fewest partners that have one root: the root pulled by M segments in a row, one ladder out of the last. The best N3 graph of 16 segments is one. There are 72 at N3 (10 sets of words) and none at N4 (all need a loop of pushes). An 11-segment fan: PL11 with a single segment at 11; the bank's PL10 have 19 and 21. The solver: not PL10 within two blocks, everything free (73 s).
- `row.py`: the same with gaps between the pullers: not better at N3, 17.7 at N4 (the record's graph with the same effort 16 to 17).
- **The estimate cannot be climbed** (`est_climb.py`): thousands of changes find graphs that it likes as much as the record and that are 2 PL heavier when built.
- **Several roots** (user). With two roots nobody else needs more than two partners, at N3 and N4 (`thin.py`, ROOTS=2): two roots with three (four) ladders between them. As a pattern: roots at the corners of a honeycomb (square grid), ladders along the edges. Small ones were heavy (N3 12.5, N4 19.5): the ladders between two roots have to close in space. `near.py` only links segments that lie beside each other in a real flyer: 98% of the thinner graphs that it finds have two roots.
- **Roots cost** (short builds, 10,000 steps or less; best level by number of roots): N3 1 root 10.8 (16 graphs), 2 roots 12.0 (8), 3 roots 12.9 (3), 4 roots 14.0 (1, though its strain is the lowest of all); N4 1 root 14.8 (67), 2 roots 18.9 (31), 3 roots 19.0 (5). Few graphs with several, and most of those at N4 have a lot of strain, so no proof. Tilings with roots at the corners have not been laid out by hand.

### Strain: what the estimate was missing
**Every link wants a distance.** At the moment of a push the middle of the source is 2.8 blocks behind that of the victim (N3: 2.0), at a pull 2.8 ahead (N3: 2.6), give or take 1, whoever they are (`strain.py`, `offsets.py`; 340 links at N4, 318 at N3). All moves of all segments are known from the words, so a graph is a set of wishes x[s] - x[v] = d, and the **strain** is what is left over (sum of squares) at the best places. A few lines of linear algebra, nothing is built.
- What predicts the level of a short build from scratch (`predict.py`, every fifth graph left out in turn): 276 N3 graphs, spread 1.15: estimate alone 0.84 off, strain alone 0.89, both 0.59. 71 N4 graphs, spread 2.11: 1.31, 1.79, 0.99. The number of partners says nothing by itself (correlation 0.03).
- **Now graphs can be climbed** (`est_climb.py` with PULL=0.3): thousands of changes with estimate and strain, then built once. N3: 8 of 28 graphs at 11.0 or less with 10,000 steps, 11 to 19 segments (the best ones of the last days are at 10.7 to 10.9 with six times the steps). N4: 11 of 68 at 15.0 or less, 19 to 24 segments; the record's graph is at 14.8 to 14.9. Without the strain the same climb found graphs that were 2 to 4 PL heavier than estimated.

### Two roots 2 ticks apart (idea of the user, N4)
A ladder at N4 only has every second start time (4 ticks from one to the next, 12 in the cycle), but a root is pulled by four with all start times. With one root somebody has to join the two kinds, and those are the heavy ones. **Two ladders, each with its own root, the second 2 ticks later: each has the start times that the other lacks**, and the two roots pull each other's (`two_roots.py`, all choices of who pulls, sorted by strain and estimate). Strain 65, the lowest of all N4 graphs (record 105). Ladders of 13 and 7, 12 and 8, 8 and 12, 10 and 10 segments; 25 graphs, 10,000 steps, 2 builds each: **best 15.7**, 15.8 for the others; all earlier graphs with two roots 18.9 and more, the graph of the record 14.8. So this repairs nearly all of what a second root costs. Whether the ladders are equally long matters little (15.7 against 15.8 is less than what two seeds differ).
- The climb from the two-root designs (90 s, 56 graphs) gave 15.9, not better than by hand. N3 with two roots 2 ticks apart: 11.0 (offsets 4, 6 and 8: 11.5 and up; random two-root graphs 12.0; one root 10.8).

### New ladders, new cores (23:00 to 24:00)
- `evolve.py` from the knock-out survivors at 14.5 to 14.8 reached **PL14 within a minute** ([22 segments](n4_pl14_22_segments.flyer), 10 blocks too many for PL13, 80 of 80). It has the same core as the record (`out/same_core.py`: the segments with more than two partners and their neighbours, with their words and links); only ladders and blocks are new. So the climb found the core of the record again and again, and other cores beside it.
- Bank: `twenty_four_segments_333` (7 too many for PL13, the lightest so far) and `twenty_two_segments_333`.
- Seven really different cores came to 14.67 to 14.9 in the knock-out; they go on alone in `out/evolve_other`.
- **The core of the record attracts everything around it**: started from seven other cores, the search changed one of them back into it within three minutes and 350 steps, and went on with that. Together with the 36 of 39 builds that end with the same seven at 14, it is probably the best core of its neighbourhood, with a floor of 7 blocks too many. So PL13 needs a core that is further away. `cores.py` names cores, `BANNED=2b8154b3 evolve.py ..` keeps the search away from that one (`out/evolve_ban`).
- With that core banned: **PL14 with another core** (wrong, see the correction at the end) (61ad5dc3, 23 segments, 11 blocks too many for PL13, 80 of 80, bank `twenty_three_segments_forked_ladder_333`, [flyer](n4_pl14_23_segments_forked_ladder.flyer)). It has five segments with four partners, the record four. So the record's core is not the only one for PL14, but this one is not lighter.
- **What the strain says about a single segment** (`strain_each.py`): something, not much (load against own strain 0.41 to 0.54, against partners 0.46 to 0.57). A segment with four partners was at 14 in every PL14 flyer, whatever its strain.
- **Two roots 2 ticks apart in `evolve.py`** (`out/evolve_roots2`, both roots stay): 15.7 -> 14.67 in three minutes, 21 segments, 15 15 15 14 14 14 and the rest at 13 or less, so 9 blocks too many for PL13. The first really different design that comes near the record (7).
- **Two roots, further**: started again from its eight best graphs: **15 15 14 14 14, the rest at 13 or less: 7 blocks too many for PL13, as few as the record**, with 21 segments and only five above 13 (record: seven). PL15 overall, 80 of 80: [flyer](n4_pl15_two_roots_7_too_many.flyer), bank `pl15/two_roots_apart_333`. The heavy ones are the two roots (0, 1), one with three partners that pulls both (4) and two that give to both (6, 9).
- After that it was flat: `evolve.py` 600 steps, all 51 single changes of the core (`out/swaps_roots2`), the best four again with 15,000 and 22,500 steps (`out/knock_roots2`): 15.0 at best, against 14.5.
- Exact solver, each segment alone with partners of any weight: **root 1 cannot weigh 13 within two blocks of here** (25 s; 14 is found within one). Root 0 and segment 4 are at 15 and cannot get to 14 within one block (14 and 10 s), 13 within two not decided. In the record the root can be at 13 within one block. So the graph may be as good, these places are not: other places for the two roots first, not more small steps.
- `evolve.py` has a flaw: what a kind of step gained long ago counts as much as what it gained lately, so after a good start with `kick` it hardly changes graphs any more (580 of 719 steps). Starting again with a clean history helped at once (14.67 -> 14.5 in 20 s).
- The other two-root graphs (ladders of 12 and 8, 8 and 12, 10 and 10) by themselves in `evolve.py`, 4 minutes: 15.5 at best. So 13 and 7 is the one to go on with (its first minutes gave 14.75).

### Correction (28 December): what a core is
`cores.py` counted a fork in a ladder as part of the core, so several things above are wrong. Now it takes off all that only hangs on the graph, end by end, and names the loop that is left.
- **All N4 PL14 flyers, the four in the bank too, have one and the same loop** of nine segments (b5cc0d62). The one that was called "another core" (61ad5dc3) is the record with a fork in its ladder; it is now called `twenty_three_segments_forked_ladder_333`. The names 2b8154b3, 61ad5dc3 and 3bbbd4af above are all this loop, or it with forks.
- So the ban did not hold. Really different loops that came near in those runs (level 14.0 is one block from PL14): 887fdc21, 73d16443 and 1de4d8b0 at 14.0, c6284d95 at 14.75, a19e2239 at 14.86.
- **The two roots 2 ticks apart** (e399c57d, a loop of six segments) are really different from the record, but not new: `ladder_of_20_without_a_loop_333` in the bank has the same loop. The new flyer is the lighter one.
