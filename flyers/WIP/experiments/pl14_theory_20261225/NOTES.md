# What every flyer at 3.33 bps has to pay (theory for PL14, 2026-12-25)

Branch `lab-theory`. Question: why do segments need so many blocks that only connect, and what must a PL14 flyer look like? Work in progress: results first, then the plan.

## Most important so far (02:00): the core of three CAN be at PL14, the front is in its way

`loop_of_3_two_at_15` has a core (segments 3, 4, 5) of 15 14 15. `core.py` takes away the blocks of all other segments, but keeps every piston that moves the core or is carried by it, at the same x and with the same timing, only
in any lane. Then the core comes down to **13 14 14** in one round of 13 s: one block less than PL14 needs. Two heavy ones alone or in pairs (`near.py`) are possible at PL14 too. So the loop of three itself is not what costs PL15.
What costs it is that the front has to get at the same pistons. `grow.py` puts the front back one segment at a time onto the light core: segment 2 fits with a load of 11, segment 0 came to 16 so far (needs 14), then 1, 6, 7, 9, 10, 8
are left. State files in `out/` (core3.json, core5.json). Only seen by the solver so far: no flyer, not checked with the simulator.

How to go on: `python core.py FLYER 0,2,3,4,5 --near 1 --seconds 92 --time 20 --state out/core5.json` until 0 too many, then `grow.py` with 1, then the chain.

## The budget of the back (`budget.py`, `ride.py`)

All PL15 flyers have a loop of three pushes per lap: a busy one X that also pushes the front (7 blocks + 7 pistons) and two that reach back. PL14 allows 42 per lap, all of them have 43 or more:

- 29 blocks + 14 pistons (`loop_of_6_two_at_15`, `loop_of_3_two_at_15`: 30 + 14) or 30 + 13 (`loop_of_6_backs_at_15`). 29 + 13 would be PL14.
- The 14th piston: the bar with which segment 4 reaches back lies beside two of the lanes from which it is pushed. The piston of slot 2 is then beside the bar in slot 4 as well, and rides with it for nothing. **Rule: the bar may lie beside
  only the lane of the piston of slot 3**, else a rider more; going around costs a block more. That is the 1 too many.
- X can not get lighter: its two bundles of 3 pushes, a pull and its own pistons make 7 at two of its moves.

## Who can push whom (`words.py`, one piston at a time, all 105 words, also odd ticks)

Only three kinds of segment can get all four moves as pushes of one other: mmmmww (from a mmmmww 4 ticks later, or 5 other words), mmmwmw (from mmwmmw) and mmwmmw (from mmwmmw). mmmmww among themselves (`partners.py`): a push always comes
from 4 ticks later; a pull of slot k from 2k ticks later, nothing else. Two segments that are images of each other are 0 or 6 ticks apart (0, 3, 6, 9 with odd ticks), as x has to shift by a whole number. So no mmmmww flyer has segments that are all alike.

## Loops without a front (`rings.py`)

Pushes only: 16.3 to 16.7 per segment for 3, 6, 9 and 12 segments, so the length makes no difference. With slot 4 pulled by the loop itself: heavier (19 to 20 at 10,000 steps).

## The idea

Take a flyer and look at only one segment (or two), with only the pistons that move it or that it carries. Keep everything along x and in time, but let all lanes (y, z) be free. The fewest blocks that still work are a
**lower bound** for that segment with those places along x: a real flyer has more things in the way, never fewer. `view.py FLYER SEGMENTS` asks the solver for it. `--power`: it also has to power the pistons that it powers in the flyer.
Limits of the bound: a box of 5 x 5 lanes, the same places along x and the same pistons as in the flyer; blocks at most 1 plane outside the needed ones (`--margin`).

## Seen so far: `six_segments_three_at_14`

Blocks (glue, redstone, observers, rods), without pistons. "Open" = the solver ran out of its 20 s, so the number is only what it found or proved until then.

| Segment | Real | Alone, no power | Alone, with its own power |
| --- | --- | --- | --- |
| 0 | 8 | 3 | 5 |
| 1 | 10 | 4 to 8 (open) | 4 to 8 (open) |
| 2 | 10 | 8 | 8 or more (the 8 without power is proven) |
| 3 | 9 | 4 | 6 |
| 4 | 9 | 3 | 5 |
| 5 | 12 | 6 | not finished |

First reading (one flyer only, not a rule yet): segment 2 has 2 blocks above its floor, the others 3 or more. What is above the floor comes from the others being in the way, from power, or from slack; `view.py` with two segments at once should say which.

## Proven / failed

- Proven: only the finished numbers of the table, within the limits above. Nothing about PL14 yet.
- Failed: nothing yet. One segment with 9 pistons is slow (no answer in 20 s).

## Next

1. Faster: a better start for the solver, fewer cells, equal pistons sorted.
2. Two segments at once (a segment and its pusher), to see how much of the sideways cost comes from pairs.
3. The same for the backs of `loop_of_3_two_at_15`, `six_segments_333_pl15`, `two_pulled_backs_72`, `nine_segments_two_at_15`.
4. Free places along x, tied together by the reach law: then it is a bound for a graph. Check that it is never above a built flyer (`five_directions_20261224/out/graphs_5000_steps.jsonl`, about 7000).
5. List the graphs that can still be at 14 everywhere, build the lightest few for a short time.
