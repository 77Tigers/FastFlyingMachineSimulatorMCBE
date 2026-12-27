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
**A mistake of mine.** I took the tip of `middle_20261227` as done: "middle and front at 5". [alone.py](alone.py) takes the back away and asks which pistons still have power: in all three flyers tested (18, 26 and 14 segments per chain; the one with 22 could not be read as two chains) **10 pistons near the tip have none**. The heavy back reaches along the whole flyer and powers the front. For the side challenge that was allowed (the back may be anything), for a whole PL5 flyer it is worthless. The middle itself is fine, it stands alone.

- [pieces.py](pieces.py): takes pieces out of flyers, turns, moves and *delays* them, and puts them together (needed to lay out pairs of chains 2 ticks apart). Tested: one piece in all 8 turns and 4 delays, always the same loads and the same count of problems.
- [tips.py](tips.py): two exact chains at random places, the builder makes the tip, three segments per chain and the back (last two push each other). 495 places with the tip from nothing: highest load near the front 8 in 73, 9 or more in the others, never 7. 142 places with the tip as the next segment of the first chain: 8 in 2. The best 40 for 40,000 steps more (`tips_on.py`): 8 in 47 of 80, never 7.
- So the best whole flyer with chains at 5 is at **PL8**, and there **the front weighs as much as the back**: tip 8, back 7 to 8, middle 5.
- [tip_exact.py](tip_exact.py): the exact solver on such a front. At three places, blocks at most 2 away from where they are, the rest of the chains fixed: PL7 is impossible with 2 free segments per chain (2 places), PL6 with 2 and with 3 (one place each). One more place (`out/tip_queue.log`) cannot be PL7 with 3 free ones, one ran out of time.
- [single.py](single.py): one exact chain that ends alone. The foremost segment is pushed for both moves by the second one, which has 3 pistons; the foremost has only one and could take the power (idea of the user: ends have room, one redstone block powers 3 or 4 pistons). Builder, 24 tries: 8 at best, at both ends. **Exact solver** ([single_exact.py](single_exact.py)), the rest of the chain fixed: the front cannot be PL7 with 2, 3 or 4 free segments (blocks up to 2 away), nor with 3 free ones up to 3 away, and not PL8 with 3; PL9 is found (control). The back cannot be PL7 with 3 or 4 free ones when it is pushed by the one in front of it.
- So *this* PL5 chain has bad ends: the count of blocks says they have room, the places of the blocks do not allow it. Not covered: blocks further away, more free segments, other PL5 chains, power from another chain beside it.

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
