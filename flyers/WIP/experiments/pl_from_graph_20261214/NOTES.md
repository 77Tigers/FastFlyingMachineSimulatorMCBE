# PL from the carry graph alone (2026-12-14, branches pl-from-graph, graph-timing)

Question (user): given only the graph of pushes and pulls, predict the PL.  The model now lives in `tools/src/construct/`: `ways.rs`, `schedule.rs`
and `estimate.rs` (since 2026-12-20; before that in `viewer/graph/timing.js` and `estimate.js`); on the command line `tools/graph_pl.mjs`.
`cases.mjs`, `check_schedule.mjs` and `check_ticks.mjs` below need the old JavaScript: they run at commit effd3f0.  The first model (averages, fitted
weights) is below under "Old model" and in `old_model.py`.

## New model (2026-12-14 evening, all at 1 rt)
    node D/gather.mjs; node D/gather_ticks.mjs      # facts of the 132 bank flyers -> target/ (8 min; D = this folder)
    node D/check_ticks.mjs                          # does the piston model know every real firing?
    node D/check_schedule.mjs; node D/check_estimate.mjs
    node D/cases.mjs target/pl_cases.json; python D/segment_puzzle.py target/pl_cases.json [--bulk 2] [-v]

1. **How a piston lives.** It rides its carrier X, then possibly the victim Y for its last few moves (while other pistons push
   Y), then fires: frozen 4 rt, a sticky pulls 2 rt after it extends, one power source.  With that, the model explains 9169 of 9475
   real firings (99.7 % without the five mv4 flyers, which it does not cover), and allows the real power source in all but 20
   (a hopping observer).  In cycles with less than 4 spare rt a piston fires once every few cycles.
2. **Schedule** (graph -> when every segment moves): backtracking over words; finds a timing for every bank graph with whole
   arrows, mostly in a few ms.  Rejects push rings of the wrong length, e.g. 3 segments at 2.5 bps, which the old model allowed.
3. **Pistons** = riders per move, read from the schedule (2567 of 2756 segments exact; old rule max(brought, m - 1): 2511).
4. **Glue and redstone, from the shape puzzle** (`segment_puzzle.py`, fewest blocks for one segment when its neighbours pay for
   theirs): pushed p times, pulled q times: glue max(2p - 1, q), redstone p/2 rounded up (p > 1).  A row of pushers with redstone
   between them; four pushers round one block are possible but cost the neighbour more.  A far end costs
   max(n/2 rounded up + 2, extra length) for the n pistons it holds.  Every sticky piston and single pusher needs one power block
   on a segment with the right timing, within one block of it.  The rule for far ends was read off the best bank segments.
   Since 2026-12-16 up to four pistons share such a block (they fit around it, and built flyers do it): pure pulls came out
   1-2 above what the constructor builds.
   Plus the glue that holds a piston beyond one cell of the segment that brought it: a second cell in a row, or a cell of
   its victim beside it (2026-12-15; read from the timing).  On the bank this makes 11 graphs exact instead of 8 and
   brings the mmwmmw rings from 13 to 15 (real 19); it puts opus_cool 1 too high.
   Plus crowding (2026-12-15): a segment meets 3 partners (segments it shares an arrow with) for free; each further one
   needs a tentacle of 2, 3, 4, ... glue, grown by the lightest of it and its partners.  Bank evidence: optimised
   segments with 3 partners have 0-1 extra glue, 4 partners 2-3, 5 partners 4 (mmwmw_two_bodies_pulled_twice); beyond
   that only solver-made flyers (ab_*, pulling3_tenbody, wmwmmm_screw6: 20-100 extra), so the growth past 5 is a guess.
   On the bank no estimate within 0-2 changes, opus_cool is exact again, the big misses shrink by 3-7, and the dense
   5-body 3.33 graph goes from 15 to 19.  Not built: counting partners per slice (contacts at different x sharing a
   side); the bank has no crowded long segments to test it on.
5. **Result** up to PL26 (best flyer per graph, 40 graphs): real - estimate is 0 for 8, 1 for 10, 2 for 9.  One is 1 too high
   (tm_7pl: shared pull).  Too low by 5-10: mmwmmw flyers (hopping, two glue cells in a row), four_push_ring, exclusive_roles_3p333.
   The rules were adjusted while looking at these flyers, so this is not a test on unseen ones.
6. **Crowding**: with `--bulk` the neighbours must fit, may not cross, and only two materials exist.  A segment pulled by three
   different segments still needs only 3 glue, so heavy crowded flyers (ab_*, pulling3_*) look unoptimised.  Not proven for whole
   graphs: the puzzle looks at one segment at a time.
Not modelled: one pull that moves two segments (counted as two pistons), pistons carried by a third segment, the floor plan of a
whole graph.

## Stable estimates (2026-12-14, user: the same graph must give the same result however it was drawn)
The estimate used to take the first timing found within 120 ms, so drawing order and the PC could change it, and a half-drawn
graph fell back to averages.  Now: segments are numbered by the shape of the graph (colour refinement), the search keeps going
for the lowest PL (branch and bound on the fewest pistons each word allows; a fixed number of steps, "≤" when it stops early),
and missing moves are made by segments not drawn yet.  On 51 bank graphs up to PL26: the same result under 3 random renumberings
for all of them; at the bank cycle all but two are proven best, mostly in ms; half-drawn graphs mostly in ms; 1-2 rt longer
cycles mostly stop early (0.1-1.5 s), with the full search there taking more than 10 s.  39 of the 51 have only one timing at
their cycle.

## Search over graphs (`tools/graph_search.py`)
Words and places first, arrows second: then every possible arrow is known and the rest is one integer program.  Flat segments only.
- 2.5 bps: **PL6 with 5 segments** (one rear, two middle, two front), PL5 impossible.  All five pass the puzzle with `--bulk 2`:
  `{"arrows": ["D<B 1", "A>B 1", "E<C 1", "A>C 1", "C>D 1", "C>E 1", "B>D 1", "B>E 1", "C<A 1", "B<A 1"], "cycle": 8}`
- 3 bps: PL9 impossible; PL10 impossible up to 12 segments and 5 levels, open beyond; **PL11 with 13 segments** (PL12 by
  graph_pl.mjs, which deals out the power blocks one by one):
  `{"arrows": ["F<B 1", "D<B 1", "H<B 1", "F<C 1", "K<C 1", "H<C 1", "M<D 1", "B>D 1", "L<D 1", "G>I 2", "G>J 2", "H>I 1", "H>J 1", "K<E 1", "L<E 1", "A>E 1", "B>F 3", "M<G 1", "A>G 1", "I<G 1", "C>K 3", "E>L 2", "D>L 1", "E<A 1", "G<A 1", "D<A 1", "B>H 2", "J<H 1", "G>M 1", "D>M 2"], "cycle": 10}`
- 3.333 bps: PL12 impossible up to 16 segments and 7 levels (even ticks, at most 2 rests).  It hinges on 9 blocks for a segment
  pushed 4 times: with 8 (seen once, on a segment that brings nothing) it is open.  PL13 impossible up to 16 segments and 5 levels.
"impossible" always means: by these rules, flat, with these words.  None of these graphs has been built as a flyer yet.
A balanced 4+4 graph has a valid timing at 3.333 and at 3.077 bps, but needs pistons held by two glue cells in a row.

## Layouts to explore (2026-12-15)
Small symmetric graphs, PL by the graph editor's estimate (`tools/graph_pl.mjs`); none built except the diamond.  The rings
beat `graph_search.py` because they use longer segments (length 3-5), which that search leaves out.
- 2.5 bps PL8, two segments: `{"arrows":["A>B 2","B<A 2"]}`
- 2.5 bps PL6, diamond (built at PL9, [pl6_25_20261215](../pl6_25_20261215/NOTES.md)): `{"arrows":["D<B 1","A>B 1","E<C 1","A>C 1","C>D 1","C>E 1","B>D 1","B>E 1","C<A 1","B<A 1"]}`
- 2.5 bps PL7, hexagon, all six at 7, each pushed by one neighbour and pulled by the other: `{"arrows":["A>B 1","B<A 1","B>C 1","C<B 1","C>D 1","D<C 1","D>E 1","E<D 1","E>F 1","F<E 1","F>A 1","A<F 1"]}`
- 3 bps PL11, two segments, each pushed once and pulled twice: `{"arrows":["A>B 1","A<B 2","B>A 1","B<A 2"]}`
- 3 bps PL11, square: `{"arrows":["A>B 1","B<A 2","B>C 1","C<B 2","C>D 1","D<C 2","D>A 1","A<D 2"]}`
- 3 bps PL11, square with pulls across the diagonal, all four at 11: `{"arrows":["A>B 1","C<A 2","B>C 1","D<B 2","C>D 1","A<C 2","D>A 1","B<D 2"]}`
- 3 bps PL11, pentagon, pushed twice and pulled once: `{"arrows":["A>B 2","B<A 1","B>C 2","C<B 1","C>D 2","D<C 1","D>E 2","E<D 1","E>A 2","A<E 1"]}`
- 3.333 bps PL13, triangle: `{"arrows":["A>B 2","B<A 2","B>C 2","C<B 2","C>A 2","A<C 2"]}`
- 3.333 bps PL13, hexagon with pushes that skip one, all six at 13: `{"arrows":["A>C 2","B<A 2","B>D 2","C<B 2","C>E 2","D<C 2","D>F 2","E<D 2","E>A 2","F<E 2","F>B 2","A<F 2"]}`

## 3.33 bps graphs checked for realism (2026-12-15)
Ranked by `tools/contact_plans.py --power --load` (carrier cells + riders + contacts + power, every piston powered)
and by the editor (before it counted holding glue).  Every graph below also passes `tools/slot_closure.py`.
- **Record's words + 2 helpers** (5 bodies: mmmmww, mmwwmm, wwmmmm, mmmwmw, mwwmmm): load 16, editor 15.  The record uses
  the first three words with 20 bodies; the helpers give the power that three bodies alone cannot.
  `{"arrows":["A<B 1","A<C 1","A>D 1","B<A 1","B<C 1","B<E 1","B>C 1","C<A 1","C<B 1","C<D 1","C>A 1","C>D 1","D<B 2","D<C 1","D<E 2","D>E 1","E<A 1","E<D 1"]}`
- **Towers and zigzags** (4 bodies: mmmmww, mmmwmw, mwwmmm, wmwmmm): load 17, editor 15.
  `{"arrows":["A<C 1","A<D 1","A>B 1","B<A 1","B<C 1","B>C 2","B>D 1","C<A 1","C<B 1","C<D 1","C>D 1","D<A 1","D>A 1","D>B 2"]}`
- **Pull triangle** (mmwmmw family, like the PL19 rings): each body pulls the next 4 times.  Load 18, editor 15.
  `{"arrows":["A<B 4","B<C 4","C<A 4"]}`

Findings:
- The editor's glue rule misses the carrier cells of hopping pistons.  In mmwmmw rings every piston needs 2
  carrier cells, about 8 per body: the editor says 13 where the real ring is 19.
- No set of 2-4 bodies gets below load 17 that way.
- These graphs are dense: the 5-body one has contacts between 9 of the 10 pairs, which glue can hardly route (the
  two-body flyer needed 14 cells for its pistons and 33 once connected).  With carriers only between ring neighbours
  (`--rank --ring`) the best is the pull triangle (18), then 4-body rings at 19.
- The two-body 3.33 set (mmwmmw + mwmmwm) passes `slot_closure` but has no plan with single-cell carriers.
- The two-body 3 bps twins are built: [bank/pl33/two_body_3bps](../../../bank/pl33/two_body_3bps.flyer)
  ([notes](../twin3_20261215/NOTES.md)).

# Old model
Question (user): given only the graph of pushes and pulls, predict the PL, all segments at once, minimising the
heaviest one, including "should this segment reach back?" and loops.  Tool: `old_model.py`.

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
as `old_model.py` in 208 of 208 cases (104 bank graphs up to PL60, both weights); 124 segments take 50 ms.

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
