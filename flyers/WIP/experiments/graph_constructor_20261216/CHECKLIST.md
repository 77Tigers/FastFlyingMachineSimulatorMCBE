# Graph constructor: checklist

Plan: [GRAPH_CONSTRUCTOR_PLAN.md](../../../../docs/GRAPH_CONSTRUCTOR_PLAN.md). Started 2026-12-16 01:49, deadline 24 h later. Branch `graph-constructor`.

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
- 07:00-08:40 Estimate: up to four pistons share a power block. `graph_bench.mjs --rebuild` builds real flyers again from their timing and from their
  words only: 2-segment 2.5 bps flyers PL9-20 -> 8-9, small 3.33 bps rings PL19-57 -> 17-20, 5-segment 3 bps PL18-19 -> 13; 18+ segments come out 3-10 too heavy.
  Builder: places near heavy segments are picked more often, a change stops as soon as it gets too heavy, 8 rounds instead of 4: sum of the
  25 test texts 375.6 -> 371.7. Words at 3.57 bps: PL23 with 6-7 segments (bank PL23).
- 09:00 `--from FLYER --timing WORDS` with other words: segments that still move the same keep their blocks. `word_evolve.mjs` now changes the words of
  the best flyers step by step. 2.5 bps: best [7,6,6,6,6,6,4,4], so one segment away from PL6.
- 09:25 Lightning rods (user's friend): glue with a rod on it can carry and power. About 0.1 PL lighter per graph, 3.75 bps ring PL25 -> 24 (80/80).
- 10:05 Rods that power glue of another segment when they line up (user): works (80/80) and is used in half of the large flyers, but they get no
  lighter and building takes 25 % longer. Parked on branch `timed-rods`.
- 10:08 Same graph, 8 other node orders (user), 4 graphs: the orders differ by at most 1 PL. Power and riders are the same everywhere, only the glue
  differs (41-46, 75-86, 52-59, 32-34). Laying the glue again with the pistons in place gains nothing, so the pistons stand in better or worse places.
  In the 13-segment flyer the load is also uneven: 147 blocks over 13 segments is 11.3, but PL13.
- 11:35 Estimate: two pistons per power block at best (the lightest builds of 21 of 22 graphs). Every kind of arrow is planned once: 20 segments 2.4 s -> 0.05 s.
  A flyer that is already there (`--from`) gets less heat, so it is not shaken apart. Found why cycles between 3 and 3.33 bps do not help: 4 pistons per segment
  from just above 3 bps on (NOTES).
- 12:30 Steps 2-3 times faster (smaller boards, only what a piston asks for, no look at places that cost more than is left): test sum 369.0 -> 365.8 in the same time.
- 13:10 **2.5 bps at PL6** (banked `ring8_2p5`, 80/80; bank was PL7): eight segments in a ring, every neighbour moves every neighbour.
- 13:30 Up to four builders work on the same large flyer, at different places; their changes are put together every few steps. 20 segments at 3.33 bps:
  PL19.9 -> 18.3 in the same time. `--from` finds out by itself which segment is which. Test sum 363.5.
- 13:20-14:40 Words with all moves back to back are the lightest at every speed from 3 bps on, and in the best flyers a segment is pushed by the one that starts 4 ticks
  later and pulled by the one that starts 4 ticks earlier ("the wave", NOTES). New lightest: 3.57 bps PL21 with 7 segments (bank PL23), 3.75 bps PL24 (bank PL25),
  3.33 bps PL16 with only 6 segments, 3 bps PL11 with 3 of 13 segments at 11. Average weight of a segment = 3.9 m - 1.9.
- The estimate says little about which graph is lighter: over 5000 built graphs the correlation with the built PL is about 0.2.
- 14:40-15:30 Builder: the price of a heavy segment grows faster (1.6 instead of 1.4), and a flyer that is its own image is kept whole. Switched off one by one: without
  symmetry +1.6 PL over the 25 test graphs, without power through glue +1.5, without shared power +12.8; so all of them stay.
  Website: eight workers instead of one, a build takes 1-3 s. Checked in a headless browser with three graphs.
- 15:30 Banked 3.57 bps PL21 (7 segments), 3.75 bps PL24 (4 segments), 3.33 bps PL16 (6 segments), all 80/80.
- 15:40 Fixed: a move that no piston can make was dropped without a word, and the flyer fell apart in the simulator. Now the builder refuses the timing.
- 16:30 All 1400 random graphs that have a timing were built; the gap to the estimate is acknowledged (NOTES).
- 16:30 Engine behind, chain in front (NOTES): why only the loop of segments at the back is heavy.
- 17:10 Tried and dropped: pistons that take turns but are brought by different segments (NOTES). Fixed: the load of such a real flyer was counted too high.
- 17:10 Banked **3.57 bps PL20** (11 segments) and **3.75 bps PL23** (7 segments), both 80/80.
- 17:35 Corrected: at 2.5 and 3 bps the lightest flyers have no loop of pushes but a tail, a segment that is only pulled (NOTES).
- 18:00-20:10 **Larger flyers with longer builds are lighter** (NOTES). 3 bps: 19 segments, all but the tail at 10 or less (PL11, 9.3 on average; the PL11 record has 10.6).
  3.33 bps: 21 segments, PL16 but 12.3 on average and only three segments above 14. Tried to get the last heavy ones down by letting the others be heavier for a while,
  by a steeper price, by changing words: not yet.
- 21:20 For later: a steeper price (`GROWTH` 1.4 to 2.0 instead of 1.6) gives PL11.7 instead of 12.2 on 20 segments at 3 bps, 362.25 instead of 363.5 on the 25 test graphs, and nothing on the record sets. Not in yet.
- 23:30 Closing the gaps ([GAPS.md](GAPS.md)): a quick test for squeezers (5 s instead of 95 s) and two rounds. Both causes were in the estimate, not in the builder: glue for a pull
  that is behind every push, and pistons that ride with two segments at once. Squared gaps of the 22 test graphs 168 to 75, of 713 random graphs 4186 to 2037.
- 00:05 (2026-12-17) 279 dumb squeezers at once, proposed by a Sonnet subagent: no gain (GAPS.md, round 3).
- 00:32 Website work merged into master and live (3f915c2). Improve keeps all pistons now; the estimate shares out the moves better; redstone in front of a pulling piston cannot
  work; no quick way to faster steps (GAPS.md, after round 3).
- 01:20 Stats of half-finished flyers: the weight is already nearly the best sign, and even a perfect choice would give little (GAPS.md, round 5). 3 bps at PL12 with 5 segments (NOTES).
- 01:35 Banked 13 flyers with few segments or close to the next PL, all 80/80 (NOTES, Fewest segments).
- 01:50-07:20 3.33 bps and the gaps at the same time (GAPS.md, rounds 6 to 14). No PL14: the loop at the back stays 3 blocks too heavy, in every way that was tried; why is in the NOTES.
  New tools for that were throwaway (pieces of flyers built alone, staged building, tails of uneven words). The estimate got closer: squares of 750 random graphs 2188 to 1350,
  of 568 graphs with unusual cycles 8856 to 7505.
- 07:20-08:10 Graphs with unusual cycles that could not be built: 60 of 628, now 1 of 879. Short cycles (a piston fires once in several cycles) work now, and if a timing cannot be built the next
  best one is taken, on the website too.
- 08:10 Banked 3.33 bps at PL15 with 12 segments (80/80).
- 08:10-08:40 The estimate for unusual cycles: pushers without power of their own, pushers in random order, several distances of one arrow. Squares of all 1000 graphs 7800 to 5034, too high 63 to 47
  (GAPS.md, round 16). Banked the lightest flyer at 3.33 bps (12.0 blocks per segment, PL16, 19 segments).
- 08:40-09:35 Pistons may be carried by any segment for a part of the cycle: of 180 random graphs 134 have a timing instead of about 90, and flyers with 4 moves per cycle are 0.3 to 0.5 PL lighter
  (GAPS.md, round 17).
- 09:35-09:47 Pistons may stay out longer where the cycle has room: at 2 moves in 9 or 11 ticks 67 of 80 random graphs have a timing instead of 39 (GAPS.md, round 18).
- 09:47-10:07 The estimate where other segments carry pistons or observers give the power: squares of graphs kept aside 1567 to 1167 (GAPS.md, round 19).
- 10:07-10:42 3.33 bps: uneven tails with carriers are no lighter (round 20). Builder 20 to 30% faster on large flyers and more steps for them: 0.5 PL lighter on nine bank graphs (round 21).
- 10:45-11:07 The estimate was above the real PL for 18 bank flyers, now 15: one block of extra length costs one block (GAPS.md, round 22). All bank flyers up to PL30 but one pass the rules of the builder.
- 11:10-11:19 First words with all moves in a row in the search for the timing: no graph gets better from it, dropped (GAPS.md, round 23).
- 11:20-11:43 Odd cycles: 40/13 bps at PL18 with 13 segments (was PL39 with 26), 30/11 bps at PL11 with 8 and PL12 with 7 segments (new speed), and 3.33 bps at PL16 with 5 segments (was 6). All 80/80 and banked
  (GAPS.md, round 24).
- 11:33-11:43 The search for the timing starts again in another order when it runs out of steps: large graphs with odd cycles are built 1.6 PL lighter (GAPS.md, round 25).
