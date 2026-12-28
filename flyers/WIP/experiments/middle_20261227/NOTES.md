# How light can the middle and the front be? (side challenge of the user, 2026-12-27)

The back may be anything and weigh anything. What counts is the highest load of the middle (it must repeat, as often as one likes) and of the front, for N2, N3 and N4. A real, whole flyer has to show it.

| | before (one chain, only pushes) | now | proof |
| --- | --- | --- | --- |
| **N2** (2.5 bps) | 6 | **5** | four whole flyers, middles of 14, 18, 22 and 26 segments per chain, 80 of 80 cases each |
| N3 (3 bps) | 8 | 8, 7 is open (not with the pattern of N2, see below) | |
| N4 (3.33 bps) | 10 | 10, 9 is open (not with the pattern of N2, see below) | |

## N2 at PL5
[14](n2_pl5_middle_and_front.flyer), [18](n2_pl5_18_long.flyer), [22](n2_pl5_22_long.flyer), [26](n2_pl5_26_long.flyer) segments per chain: the same middle again and again, the same front, another back. The first two or three segments of each chain count as back.
**Correction (evening):** the front of these flyers gets its power from the heavy back, which reaches along the whole flyer (10 pistons near the tip lose their power without it, `whole_20261227/alone.py`). That is not allowed (user). So the middle at 5 counts, the front at 5 does not.
- **Middle:** a segment is pushed by the one behind it, and its last move is a pull by the one in front. Both use *the same block of glue*: the pusher on one side, the puller on the other. 2 glue, 1 power, 2 pistons = 5. It repeats every two segments (the materials every four). With one segment that repeats 5 is impossible (`out/sweep_n2_pl5.txt`, 19 ways to be moved), and 4 is impossible with this unit of two (300 ways to put the next copy).
- **Front:** a single chain cannot end like that: the last segment has nobody in front that pulls it, so the one behind it brings three pistons and gets 6. **Two chains that meet in one segment** solve it (`tip.py`): each pushes it once and it pulls both. Then everyone brings as many pistons as it gets.
- Found by: `tools/chain_floor.py` (exact, endless middle) -> `merge.py` (second chain turned by half a turn at every place, the builder makes tip and back) -> `longer.py` (more copies).

## N3 at PL7 with the pattern of N2: no
Two segments that repeat, 2 pushes from behind and the last move a pull from the front: 0 of 24 ways at step -3 and -2 (blocks of a segment within 4 x 4 lanes and 4 long, next copy at most 2 lanes aside, straight on or half a turn). Steps -4 and -5 only with 3 lanes: none either.

## N4 at PL9 with the pattern of N2: no
Two segments that repeat, 3 pushes from behind and the last move a pull from the front: 0 of 36 ways (steps -4 and -3, next copy at most 1 lane aside, straight on or half a turn, blocks within 4 x 4 lanes and 3 long; room for a second segment is wider). An earlier run with 2 lanes and step -2 ran out of time. No control with a higher PL for N4 yet.

## Two chains side by side that pull each other (N3): undecided
The second chain begins 2 ticks later; every segment is pushed once by its own chain and pulled once by each: `"0 2 | 2>0:1 3>1:1 0<2:1 1<3:1 0<3:1 1<4:1"`. 25 minutes at PL12 gave no layout and no proof. Too large for the solver like this.

## Two pulls per segment (the second segment in front pulls too): no
N3 PL7: 0 of 180 ways with one repeating segment, 0 of 60 with two. N4 PL9: 0 of 144. Controls: with one pull the solver does find PL8 at N3 (half a turn, 1, 1 aside, step -2), so it can handle pulls. With two pulls it finds nothing at PL12 either (36 ways; the wider run broke off, probably memory, the one with two segments ran out of time without finding any). The builder agrees: 20 copies end at 14 to 16 (N3), 16 copies at 21 to 23 (N4). Its short chains at 10 had help from the back.
So this pattern is heavy, it is not that one block is missing.

## Which way a pull can go
From `graph-construct options`: a push comes from a segment that begins to move 4 ticks later, for every move. The pull of move number i (from 0) comes from one that begins 2(i + 1) ticks later. In a chain where each begins 4 ticks before the one behind it, the next one in front can pull the last move, the second one in front (N3) the first move and (N4) the second move.

Every piston fires once per cycle, so PL >= moves x (1 + blocks per piston). For 7 at N3 there may be 1.33 blocks per piston, for 9 at N4 1.25.

## How much is the builder's fault? (question of the user)
The endless chain of only pushes has a known best: 6, 8, 10. What the builder makes of 16 and 32 copies (`flaw.py`, 120,000 steps, 2 builds, without the first 3 copies and the last): **N2 6 and 6 to 7, N3 10 and 10, N4 12 and 13**. So at N2 it is about right, at N3 2 too many, at N4 2 to 3 too many, and four times the steps hardly help. **Chains from the builder say nothing about what is possible at N3 and N4**; there only the exact solver counts. With 8 copies or fewer the back helps the chain (it reaches forward with power), and then loads *below* the floor come out: also not to be trusted.

That N3 and N4 with pulls gave 11 and 15 in the builder is therefore no evidence against them.

## Tools
- [`tools/chain_floor.py`](../../../../tools/chain_floor.py) `--unit`: any number of segments that repeat, with any arrows. `--out` writes a text that `graph-construct build --timing T --from FILE.txt` goes on from.
- `chain.py` a back and copies of a unit from the builder; `sweep.py` all ways to move one repeating segment; `whole.py` one chain with a known middle; `extend.py` more copies in the text; `order.py`, `front.py` for looking and repairing.
