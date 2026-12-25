# What every flyer at 3.33 bps has to pay (theory for PL14, 2026-12-25)

Branch `lab-theory`. Question: why do segments need so many blocks that only connect, and what must a PL14 flyer look like? Work in progress: results first, then the plan.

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
