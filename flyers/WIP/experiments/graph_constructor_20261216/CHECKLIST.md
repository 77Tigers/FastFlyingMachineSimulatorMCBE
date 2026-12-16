# Graph constructor: checklist

Plan: [GRAPH_CONSTRUCTOR_PLAN.md](../../../../GRAPH_CONSTRUCTOR_PLAN.md). Started 2026-12-16 01:49, deadline 24 h later. Branch `graph-constructor`.

- [x] Timing out of `timing.js` as JSON (words, pistons, carriers, power) for a graph; the real flyer's own timing in the same form
- [x] Tables: forbidden x offsets per pair; accept every bank flyer, reject broken copies
- [x] Spots: one piston with glue and power, for every way the timing offers
- [x] Starter: flies on all bank graphs with 2-5 segments (both timings); fix the two-body timing in `timing.js`
- [ ] Starter on the whole bank
- [x] Squeezer: take a piston out, put it back in the best spot, reconnect
- [x] Bench tool: built / estimate / best known per graph, part by part, both scores, time against rule 1
- [ ] Work loop rounds (log each below), proposals mostly N3-5
- [ ] Docs: README, NOTES, INDEX, RESEARCH_LOG

## Log

- 2026-12-16 01:49 GO.
- 02:17 Tables done (`tools/src/construct/physics.rs`, `graph-construct check | fuzz`). 53 non-nk bank flyers up to PL19: 47 accepted with the load equal to the real one (one column load is an upper bound, 19 of 17), 2 rejected (loose glue blocks that ride as passengers), 4 skipped (glass or stone). 35000 random changes: nothing that the tables accept fails in the simulator.
- 02:24 First builder works: five-segment ring graph PL16, 80/80, 1.2 s (bank PL19).
- 02:31 Builds 11 of the 12 bank graphs with both timings; all 22 builds pass 80/80. Two-body 3 bps: PL18 (bank 33), four-push ring PL20 (22), four-segment ring PL11 (15). Constructor score 5477 (all of it n6_screw, nothing found), predictor 520.
- 03:01 Round 1 (bank graphs): all 12 build, constructor score 0, predictor 520, about 1 s each. 2.5 bps four-segment ring PL9 (bank 15), 3 bps five-segment ring PL15 (18), 3.33 bps PL18-19 (22), two-body 3 bps PL17 (33), 3.75 bps ring PL26 (26). What helped most: 10x cheaper steps, starts on threads, 6 candidate places instead of 3, only 2 free cells around the flyer.
- 03:02-04:43 Round 2, proposals. New best flyers: 2.5 bps at PL7 (diamond, banked; bank was PL8), many other PL7 graphs, one with 3 segments.
  Constructor: rows of pushed redstone, pistons push others out when stuck (13 and 20 segments build now), material rule
  ("needs a third material": graphs where an odd loop of segments must all differ), and taking out 1-6 neighbouring pistons at
  once instead of 1-3 anywhere: about 1 PL lighter everywhere. 3 bps pentagon PL13, human 13-segment graph PL13 in 12 s (human PL12).
  New tools: `graph_explore.mjs` (all symmetric graphs), `graph_evolve.mjs` (changes graphs, judged by their builds).
- 05:18 **3 bps at PL11** (banked `free_arrows_3bps`; bank was PL12, human-made). Found by giving the builder only the words of the human
  flyer's 13 segments and letting it choose the arrows (`graph_build.mjs --free`, `graph-construct build --timing FILE`): 1 of 5 runs of
  95 s; the others stop at PL12. With the human's own arrows it stays at PL12, so the arrows were the limit.
  Also: the builder goes on from an existing flyer (`--from FLYER`); graphs of up to 6 segments give PL13 at 3 bps and PL17 at 3.33.
- 05:44 All 33 builds of both graph lists pass the bank's 80 cases. `n3_five_body` is now PL14 (bank 18). Gaps left: zigzag 8, three graphs with 4,
  the rest at most 3. `two_3` and `square_3` have no timing.
- 06:46 The builder shares out the moves of a segment over its arrows itself (only the numbers per arrow are fixed), steps are 1.4x faster (stops trying
  places that cannot win, counts riders beforehand, bit sets for glue), it sometimes lays new glue between the same pistons, and half of the builders
  look for symmetric flyers: segments that are each other's image after a turn or mirror and a shift in time. New record: **3.75 bps at PL25**
  (`bank/pl25/symmetric_ring_3p75`, bank had PL26). `hexagon_skip_333` PL24-25 (was 27). All 34 builds pass the 80 cases.
  Loose arrows (numbers per arrow free as well) would give zigzag PL21 instead of 25, records_helpers 21 instead of 25.
- 06:46 Asked by the user: constructor on the website (Build button in the graph editor, WASM), pushed and merged into master (49a4b64).
