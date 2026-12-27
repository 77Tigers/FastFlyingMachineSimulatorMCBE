# Whole flyers with light chains: how light can the back and the front get? (2026-12-27)

Asked by the user: keep the best chains of N2, N3 and N4, and make the back and the front lighter. "If I wanted to make a flyer at this really low push limit, what would I be forced to do?"

## N2 (2.5 bps): a whole flyer at PL6 with a middle as long as one likes
[ladder16_pl6.flyer](ladder16_pl6.flyer) (7 segments per chain) and [ladder24_pl6.flyer](ladder24_pl6.flyer) (11 per chain): **PL6 everywhere, 80 of 80 cases at 2.5 bps.** PL6 is also the record of 2.5 bps, so the long middle costs nothing.

**What one is forced to do.** The pistons that move a segment ride on others, so all segments together carry as many pistons as they get moves. If one segment carries more than it gets, it is too heavy. So near PL6 *every* segment has to give two moves and get two.
- A chain does that by itself in the middle: pushed by the one behind, pulled by the one in front.
- The front end does it if two chains meet: the tip is pushed by both and pulls both.
- The back end is the tip backwards: **a back segment that is pulled by both chains and pushes both.** Nobody is behind it, so there is no loop that has to reach back.
- That is exactly the graph of `bank/pl6/ring8_2p5`, which I first used as "a back" with chains stuck on. It is a back, a front and two chains of 3. It only has to be made longer ([ladder.py](ladder.py)). The words of the segments repeat every 4 segments, half a cycle later.
- The back segment weighs 3 to 4, so the back is even the lightest part.

**Is PL5 possible?** Not with this kind of ladder, as the builder makes it: loads go 6, 5, 6, 5 (2 glue, 1 power, 3 pistons, then 2 glue, 2 power, 1 piston), 11 blocks per two segments. No proof.
- [paths.py](paths.py) builds *all* ladders of this kind (all words, chains of 1 + 1, 3 + 3, 4 + 4, 3 + 4, 3 + 5, 5 + 5, 5 + 6 and 7 + 7 segments): none came to PL5; the lightest again had 11 blocks per two segments in the chains.
- The known middle at PL5 (`middle_20261227`) is another kind: there the push is the *first* move, here it is the last. [closed.py](closed.py): from a back that is pulled by both chains one never gets to that kind. Its back needs a loop, and a loop has to reach back.
- [twist.py](twist.py): the PL5 middle with a loop made of the chains themselves (a segment of one chain pushes the last one of the other). It works for all ways tried, but at PL8 (20,000 steps). `pairs.py`: ring8 as a back, then two chains of the PL5 kind: PL8 too.
- The two chains of `middle_20261227` run apart sideways, 1 lane each per 2 segments. So a longer middle always has a wider and heavier back (17 and more). Two chains that run side by side exist (`HOW=same,swap merge.py`, out/par_1.flyer: all at 5 but the first segments), with ring8 behind them the back is still at 17 or more.

## N3 (3 bps) and N4 (3.33 bps): the chain fits on, the back does not get lighter from it
The best chains there only push (8 and 10). The first segment of a chain needs 3 (4) pushes from the back, which gets nothing in return. So the back should end in a segment that carries nothing yet. The record graphs of the bank have such ends, where a chain begins anyway: `grow.py` makes that end longer (only the graph is used, not the blocks), `many.sh` builds from nothing.

| | graph | chain | whole flyer | most builds |
| --- | --- | --- | --- | --- |
| N3 | nineteen_segments_3bps + 6 | 8 8 8 8 8 9 | PL11 | PL11, best with 1 segment at 11 |
| N3 | twenty_one_segments_3bps + 4 or + 6 | 8 to 10 | PL11 | PL11, best with 2 at 11 |
| N4 | twenty_one_segments_333 + 5 | 10 10 10 10 9 | PL15 | PL15, best with 1 segment at 15 |

Records without a chain: PL10 and PL14. `on.sh` and `on2.sh` go on from our own best ones.

**The idea of N2 does not carry over directly.** [ladders.py](ladders.py): the neighbour in front can only pull the *last* move, at every speed (1 of 3, 1 of 4). A back segment that is only pulled then needs 3 (4) helpers in front that start at different times, and these need pushes from other places again. With 2 of 4 a ladder like that of N2 would be perfect at N4, but there is no such timing.

## Open leads
- [balance.py](balance.py), [force.py](force.py): a solver that is asked for graphs in which every segment gives as many moves as it gets and as little as possible has to reach. It finds the smallest N2 ladder (4 segments) by itself, in 6 s. For N3 with 8 and 12 segments 15 to 30 seconds per question were not enough: no answer, not a "no". That would be a way to *derive* graphs instead of searching for them.
- A proof that ladders cannot be PL5 (`chain_floor.py` with the words of ladder.py as a unit): 25 minutes gave nothing, also not the PL6 that exists. Too large for the solver like this.
