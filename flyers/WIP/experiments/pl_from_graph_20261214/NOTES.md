# PL from the carry graph alone (2026-12-14, branch pl-from-graph)

Question (user): given only the graph of pushes and pulls, predict the PL, all segments at once, minimising the
heaviest one, including "should this segment reach back?" and loops.  Tool: `tools/graph_pl.py`.

    node flyers/WIP/experiments/pl_from_graph_20261214/gather.mjs    # 132 flyers -> target/pl_facts.json, 5 min
    python flyers/WIP/experiments/pl_from_graph_20261214/fit.py      # every number below, 3 min

m = moves per cycle, P = cycle in slots of 2 rt, u = m/P.

## Findings
1. **Offset law.**  In co-moving positions (averaged over a cycle), a pushed segment has a contact exactly 1 + 2u
   ahead of a glue cell of the segment that brought the piston, a pulled one 1 + 2u behind it.  3369 of 3460 arrows of the bank
   obey it (within 0.01); length-1 pairs show the bare value: 1.67 (u 1/3), 2.0 (1/2), 2.2 (3/5), 2.33 (2/3).
   Most of the exceptions are pushes that move two segments at once and mw flyers.
2. **Loops.**  Round a loop the offsets must cancel.  (pushes - pulls) * (1 + 2u) is left over and is covered by
   segments longer than 1: that is "reaching back".  Predicted against real mean length: mixed_screw_pl15/16/17
   1.7/1.8/1.8 = real; nk_lat_n4 3.3 = real; small rings need about 1 more than predicted.
   Cells are whole blocks, so a loop only closes if (pushes - pulls) * 2u is whole: 5, 10, .. net pushes at 3 bps,
   3, 6, .. at 3.333, 2, 4, .. at 3.75.  All banked rings agree.
3. **Load of a segment** = pistons + glue and power.
   - pistons = max(pistons it brings, m - 1): right for 94 % of segments at PL <= 30.
   - glue and power = 2m when flat (length 1); + m when long: the pistons that act on it and the ones it carries
     sit at different ends and share no glue.  Extra length costs little (fitted 0.66 per block, 0 in records).
4. **Best case** (weights 2, 1, 0, not fitted): one program picks all lengths so that the heaviest segment is
   lightest.  Over the 40 graphs with two resting slots up to PL50, the best flyer of a graph is 0-3 above it for
   80 %, at or above it for all but one (human_3bps_original: 12 against 13).  Equal to it: 2.5@7, 3.333@15 and @16, 3.0@13,
   N_11@44, N_12@48, 1.67@3.
5. **Typical** (fitted 2.0, 0.97, 0.66): median error 5 % (1 block) for families left out of the fit, 75th percentile
   16 %, worst 54 % (ab_push_pull_7body).  Optimistic: the form of the rules was chosen after looking at all families.
   Against every flyer instead of the best per graph the median is 15 %: one graph (two bodies at 2.5 bps) has flyers from PL11 to PL20.

## In one line per kind of graph (best case)
| graph | PL | 2.5 bps (m 2) | 3.0 (m 3) | 3.333 (m 4) |
|---|---|---|---|---|
| ring of pushes only, all segments long | 4m | 8 | 12 | 16 |
| some loop has pushes left over, some segments long | 4m - 1 | 7 | 11 | 15 |
| pushes = pulls round every loop, all flat, everyone brings m | 3m | 6 | 9 | 12 |

So with words that rest two slots, PL15 at 3.333 is already the best case for graphs with a leftover loop.  Below it
every loop must be balanced; the rear is then pulled for all its moves.  Almost no rigid bank flyer pulls more than
once along one arrow (the exception is ab_push_pull_9body), so a rear needs m different pullers: e.g. 4 + 4 segments, A_i pushes B_i 4 times, each B pulls all four A
once (model: PL12).  Nothing here says its timing or geometry exists.

## Fast solver (graph editor, `viewer/graph/estimate.js`)
For a fixed heaviest load every segment has a maximum length, and all conditions become "x_b - x_a <= w" over whole
numbers, so the answer is a binary search over the possible loads with Bellman-Ford inside: no integer program. Same PL
as `tools/graph_pl.py` in 208 of 208 cases (104 bank graphs up to PL60, both weights); 124 segments take 50 ms.

## Where the best case misses (2026-12-14 22:17, `where_it_misses.py`)
67 flyers up to PL40 with two resting slots, heaviest segment split into parts. Pistons: exact in 62. Power blocks: 1-3 in 65.
So nearly all of the miss is glue cells: segments need more cells to reach all their contacts than 2m (+ m) allows.
Two-neighbour rings and two-body flyers miss by 0-12 for the same graph, so much of that is the design, not the graph.
The clear failure of the model is ab_push_pull_7body (6 neighbours on its heaviest segment: 18 too many glue cells, 3 pistons).
Planned (user asked for ideas 1-4): timing (a slot for every move), glue shape per segment, power sources, shared moves.

## Limits
- Words without two resting slots in a row (mmw, mw, mv4, wmwmmm: 28 flyers) use hopping pistons and cost more; not modelled.
- Crowding is not modelled: ab_push_pull_7body (3.7 neighbours per segment) is PL34 against a best case of 13.  The balanced
  graphs above have 4-5 neighbours per segment, so this is exactly where the model is untested.
- ML: 132 flyers in about 15 families is too little for it, and it would hide the rules.  Earlier regressions on graph
  features had 20-23 % median error (`bps_40_13_20261212/graph_predicts_pl.py`).
