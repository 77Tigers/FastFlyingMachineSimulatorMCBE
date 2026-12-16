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
