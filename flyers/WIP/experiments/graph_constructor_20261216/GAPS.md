# 3.33 bps at the lowest PL, and closing the gaps

**Goal (user, 2026-12-17, 01:50):** until Thursday 12:00:
1. **3.33 bps at the lowest PL possible.** Only the PL counts, with any number of segments and blocks. Now PL15, 13.4 blocks per segment on average at best. PL14 is a
   matter of balance; PL13 needs about 1 block less per segment, so a new trick.
2. **The gap between the estimate and the constructor as small as possible**, carefully (do not overshoot), also and especially for weird timings.
3. No regressions at other speeds and graphs. **Tricks that save PL are the most important** ("SUPER important"), weird and wacky ones too.

Background: [plan of the constructor](../../../../docs/GRAPH_CONSTRUCTOR_PLAN.md), [notes](NOTES.md), [log](CHECKLIST.md).

## Rules

1. One row at a time: the row marked `open` in the table. At most 45 minutes per row; then write down what is known and take the next. Other ideas: one line under Later.
2. **Never wait for a search.** Searches run in the background on at most half of the cores, for as long as they like; meanwhile work on something else. No subagents.
3. A trick or squeezer stays only if a fair comparison says so (also on graphs kept aside); otherwise its code is deleted, and what was learnt is written down.
4. The estimate may never be above a PL that was built for the same graph. It goes up only for a clear geometric reason.
5. The rules of the constructor hold: construct time < estimate time + 1 s, never fails, always valid, same graph gives the same flyer, no special cases.
6. The bench (`tools/graph_bench.mjs`, 23 s for both sets) once per round, only for a change that stays.
7. Commit after every step that works, on the branch `low-pl-333`; pushing the branch is fine. **Do not merge into master** without the user. Bank after the 80 cases: anything
   that is a record, small, unique or cool.

## Plan for the night

1. **Tricks** (main work, first). Each is judged by the weight per segment at 3.33 bps, best with a hand-made or exact test of one segment before it goes into the builder:
   a. a power block that touches another segment while both move (found in round 6), counted properly;
   b. power blocks that change segments, as pistons do, so that one serves several segments;
   c. tiny segments that are pushed along with a bigger one, to save pistons;
   d. pistons that are moved by other pistons;
   e. cycles of double length in which a piston fires twice at uneven times;
   f. whatever the best human flyers do that the builder cannot.
2. **Graph search** (in the background all night). A core cannot be judged alone: what is in front of it makes it lighter. So: build every core of 3-5 segments with 2 helpers in front whose
   weight does not count; rank by the heaviest segment of the core; keep about 20 different ones; add 1-2 segments in front, the old helpers now count, only the new ones are free; keep the best 20;
   repeat up to about 15 segments; then everything counts, and longer builds.
3. **The estimate.** A test set of weird timings (uneven words, odd ticks, mixed patterns, odd cycles). First what is too high: every flyer ever built proves its PL. Then the largest
   gap per kind of timing. Idea: the smallest body that can do the jobs of one segment, all others ignored; done exactly that cannot overshoot.
4. **From 11:15:** regression check at all speeds, 80 cases, bank, notes, website, push the branch.

## Table

| # | gap | cause | fix | score before | score after | result |
|---|-----|-------|-----|--------------|-------------|--------|
| 0 | none yet: make testing fast | one long comparison per idea (95 s) | separate squeezers, saved flyers, 5 graphs aside | 95 s per test | 5 s (quick), 90 s (full) per mix | kept |
| 1 | hexagon_25: 7, built 10 | the estimate: it pushes and pulls a segment at the same block of glue, also where the push is ahead of the pull | estimate: a pull that cannot line up with any push needs a block of its own | squared gaps 194 (9 proposals), 168 (with the best known), 4186 (750 random graphs), 167 (19 bank graphs) | 116, 91, 2451, 118 | kept |
| 2 | pull_triangle_333: 19, built 24 | the estimate: where two segments move at the same tick and a piston touches both, only one of them carries it (4 pistons per segment, built 6) | estimate: it rides with both, since either may go first | 116, 91, 2451, 118 | 96, 75, 2037, 102 | kept |
| 3 | larger graphs (6-20 segments): 8 times longer builds are still 0.4-0.8 PL lighter | perhaps the search lacks variety | 279 simple squeezers: 20 ways to take pistons out x 14 ways to put them back | - | full builds +0.14 +- 0.11 (10 graphs), -0.15 +- 0.13 (5 graphs kept aside) | dropped, code on branch `dumb-squeezers` |
| 4 | hexagon_skip_333: 24, but a longer build gives 21 | the estimate takes the first way to share out the moves of a segment over its arrows | estimate: the lightest way, segment by segment | gaps 75, 2037; too high 21, 163 (test graphs, random graphs) | gaps 80, 2211; too high 13, 142 | kept: it was not the lightest |
| 5 | larger graphs, as in row 3 | after every round the worse half is dropped by the weight at that moment; perhaps other signs tell better which flyer ends light | 58 stats of half-finished flyers; end rounds cold; start with more flyers | - | cold -0.06 +- 0.06; more flyers -0.09 +- 0.03 (10 graphs), but +0.16 +- 0.10 (11 graphs kept aside) | dropped, code on branch `early-stats` |
| 6 | zigzag, triangle: glue and power | the rules may forbid layouts that fly | a power block may touch the glue of another segment while both move | 303.5 (sum of PL, 20 test graphs, 4 builds each) | 302.75, weight -0.04 +- 0.05, extra weight not even counted | not in; the small ones with 3-4 segments got 0.25-0.5 lighter |
| 7 | 3.33 bps: what a segment of 13.4 consists of, and which block could go | no block: a segment in a chain can weigh 10, but a long search from scratch does not find it | going on with a light flyer and adding one segment at a time, at a low heat | 13.4 per segment (15 segments) | 12.1 to 12.5 (12 to 16 segments) | as a search, not in the builder: see below |
| 8 | unusual cycles (2 moves in 11 ticks, 5 in 16, ...): the estimate is 3 to 4 too low on average, up to 17 | power: the estimate fires pushes with power that cannot do it, and takes power from segments that do not reach | estimate: those pushes need other power, and distance costs glue | squares 8847 (573 random graphs), too high 22; test graphs too high 7 | 8856, 11; 4 | kept: fewer too high, the gap itself is as it was |
| 9 | 3.33 bps: the loop at the back is 7 blocks longer than flat segments | 3 or 4 segments with any of the 105 words cannot do it with less; 5 segments with uneven words: 5, 6: 3, 8: 2 | build those sets | 14.5 per segment (6 segments, usual words), 14.3 (best known) | 15.7 at best (6), 15.1 (8) | not used: shorter, but uneven words need more power and glue per move |
| 10 | 3.33 bps: 3 or 4 blocks too much in the loop, and all random steps stop there | steps of one or two pistons cannot rearrange whole segments | place 1 to 5 segments anew at once, exactly (CP-SAT, `target/layers/lns.py`) | PL16, 12.28 per segment (18 segments) | the same | dropped: 1 or 2 segments are already the best possible; 3 or more are too much for the solver |
| 11 | 3.33 bps: the loop of three weighs 45 at least | of the 6 pulls that it can get, only 2 came from the front | fix which segments are the loop; their moves at k = 0, 2 (and 1) only by the loop, at k = 3 only from the front | loop 45, 14.4 per segment after 1 s (9 segments) | loop 42 to 44, 13.9 | open: grows in the background |
| 12 | unusual cycles: built with the timing of the estimate a graph is heavier than need be | one timing per graph | the builder gets the 6 best timings to choose from | 15 graphs, 6 times as many steps for one timing | the best of 6 timings: lighter in 1, heavier in 3 | dropped: longer builds with one timing do the same |
| 13 | all cycles: glue is 4 too low per segment, most of all where a segment is pulled | a pull counts as 1 block of glue, or none beside pushes | estimate: 1 block more for a pull beside two or more pushes, 1 for each further arrow that pulls, 1 with more than two pulls | squares 71 (test graphs), 2188 (random), 8856 (unusual); too high 4, 43, 11 | 43, 1350, 7505; 5, 50, 13 | kept: of 38 rules tried, the others gain less or raise more graphs above what was built |
| 14 | 3.33 bps: all light flyers have the same loop, 16 + 15 + 14; everything in front is far below 14 | the builder makes the front lighter still, which the PL does not need | price: below a target weight a block costs little, above it 1.5 to 3 times more per block (`target/aim`) | 3 above PL14 after hours (7 segments, sum 94) | 3 above PL14 in 1.5 s from scratch (7 segments, sum 94, 1 in 50), and never less, also after 2,000,000 steps | PL15 is the limit for usual words; the price is not in the builder (too little gain) |
| 15 | unusual cycles: 60 of 628 random graphs get an estimate but no flyer | pistons that fire once in several cycles (30) are not supported; the estimate lets pushers of different segments wait for each other (21); blocks in each other's way, or a third material (9) | several cycles become one long one; pushers that wait for each other must be of one arrow; if a timing cannot be built, the next best one | 60 of 628 fail, 6 of 251 others too | 1 of 879 fails; 16 have no timing, and the estimate says so | kept |
| 16 | unusual cycles: squares 7516, the estimate is 2.7 too low on average | a pusher that its own victim cannot power costs 4 blocks, the estimate says 0.5 (regression over 442 graphs built with the timing of the estimate) | estimate: such a pusher needs glue on both sides of the redstone, and more if its power comes from its own segment; pushers in random order each need the glue of all; an arrow with two distances needs a block more; glue that holds a pusher is part of the bridge | all 1000 graphs: 7800, too high 63 (by 105 together) | 5034, too high 47 (67) | kept; builds are as heavy as before |
| 17 | all speeds: a piston rides only with the two segments of its arrow, a rule that nothing asks for | a third segment can carry it for a part of the cycle ("hops"), which takes load from a heavy segment, and makes timings possible that were not | any segment that moves at the right tick may carry a piston, as long as the one at the start of the arrow is the last to do so before it fires | 4 moves: 22.90 and 23.41 (41 + 41 graphs, 2 seeds); 180 random graphs at 6 cycles: about 90 have a timing | 22.38 and 23.07; 134 have a timing, 133 of them built; 2 and 3 moves as before | kept |
| 18 | unusual cycles: 46 of 140 random graphs have no timing, most of them for lack of power | a piston always fires for exactly 4 ticks: its power has to be gone 2 ticks after it fires. In the simulator it just stays out as long as it has power | let pistons stay out up to 3 ticks longer where the cycle has room for it | 40 graphs each: 1 in 7: 3 have a timing, 2 in 9: 18, 2 in 11: 21, 3 in 11: 18 | 9, 31, 36, 23; of 126 graphs with a timing 125 are built; nothing else changes | kept |
| 19 | unusual cycles: the estimate is 2 to 4 too low | power: 2.2 blocks per segment built, 1.6 estimated; glue: each block of another segment that carries a piston misses 1.2 (regression over 284 graphs) | estimate: two pistons share a power block only if one place is beside both; an observer of a segment that is not at the arrow needs a glue block to face; a carrier needs a block and one to get there | 328 graphs kept aside: too low 1567, too high 42 (squares) | 1167, 72; builds the same (+0.03 PL, 158 graphs) | kept |
| 20 | 3.33 bps: the loop at the back is 3 blocks too heavy for PL14 | the segments of the usual loop move in step, so no other can carry a piston for a while; uneven segments can | the best uneven tails of round 14 again, now with carriers | 38 tails of 7 to 10 segments, 3 seeds: PL16 at best | the same, with and without carriers | no gain: PL15 stays |
| 21 | large graphs at 3.33 bps: 19 segments, estimate 16 and a flyer with PL16 exists, built PL20 to 23 | not enough search: with 16 times the steps PL17. One step takes 0.6 ms with 19 segments, 0.1 ms in a small flyer, though it changes one place | do less work that has nothing to do with that place: cost maps only as far as glue can get, clean up only segments that lost something; the time saved goes into more steps | 9 bank flyers with 7 to 20 segments, 4 seeds: sum of PL 173.0 in 14.9 s | 168.8 in 14.0 s; small graphs 337.5 to 336.5 | kept |
| 22 | bank flyers: the estimate is above the real PL for 18 of the 97 flyers up to PL30 (by 1 to 4), which rule 4 forbids | a segment that is one block longer than flat got a bridge of 3 or more blocks; compact flyers do it with one | estimate: the first block of extra length costs one block | bank: 18 too high, by 33 together; 1312 known graphs: 77 too high (squares 173), too low 5424 | 15, by 25; 61 (146), too low 5936; another timing for 3 of 85 graphs, builds not heavier | kept |
| 23 | large graphs: the search for the timing stops early and takes uneven words (80 segments: estimate 19, the flyer has PL15) | it tries the words of each segment by weight on paper, where many are equal | first only words with all moves in a row, for a quarter of the steps; or those first where the weight is equal | 19; 1312 known graphs: too low 5936, too high 61 | 19; 5984, 60 (first way), 6055, 61 (second); none of 170 graphs gets another timing | dropped |
| 24 | speeds with odd cycles: 40/13 bps is PL39 in the bank, 30/11 bps is not in it | the constructor could not do odd cycles until round 18, and nobody tried since | one word at all start ticks, any arrows; then the search over words from there | 40/13: PL39 (26 segments); 30/11: none | PL18 (13 segments); PL11 (8 segments), PL12 (7) | banked |
| 25 | odd cycles and more than 10 segments: the estimate says 18 to 23 for flyers with PL13 to 18 | the search for the timing never comes back to the words of its first segments; with the flyer's own words the estimate is right (14, 18, 19 for PL13, 18, 18) | when the steps run out: 20 short searches with the words in another order, then change the word of one segment at a time while that makes it lighter | sum of the estimates of 28 such graphs 494; builds of 12 of them 294; 1312 known graphs: 61 too high (squares 146) | 474; 275 (8 lighter, 1 heavier); 56 (114) | kept |

### What round 1 showed

- The search is not what is missing on small graphs: 12 of 12 seeds end at exactly the same weight for pentagon_3 and diamond_25, 6 of 12 for hexagon_25, and
  builds of 16 times as many steps give 24, 17, 23, 24, 10 instead of 25, 17, 25, 24, 10. So no squeezer can close these gaps.
- Four other ways to choose the pistons to take out (a power block with its pistons, all pistons of a segment, the ones that cost most, the hardest one back
  first) change nothing: between -0.05 and +0.16 +- 0.2 PL in small builds, -0.02 to +0.01 +- 0.02 on saved flyers. Deleted.
- Of the squeezers that were there, `share` is worth 0.49 +- 0.15 PL in full builds, `glue` nothing (0.01 +- 0.05).
- By hand for hexagon_25: every segment has its push ahead of its pull, so it takes a bar and two blocks beside it, at least 5 blocks of glue. Built: 5.7.

### What round 2 showed

- Pistons per segment are now right: at 4 moves 5.57 on average, built 5.60 (it was 5.14), and the same for every share of pulls.
- Where the rest is, at 4 moves: glue 11.5 against 13.0 built, power 2.2 against 3.0.
- First idea, dropped: two pistons share a power block only if both can be beside it when they fire. True, but along x they nearly always can:
  squared gaps 1581 to 1568 at 4 moves. So the extra power blocks have another cause.
- The estimate is above the build for 19 of the 213 random graphs at 4 moves (it was 13), by 3 at most, and by 2 above the best known triangle_333 and
  pull_twice_mmwmmw. At least for the random ones it is the glue that holds pistons: a block for each, while some share one. Letting all of them share is
  worse (3118 instead of 1219); at most 6 blocks per segment is nearly as good (1287, 13 too high), but there is no reason for a 6.
- The order in which the ways of a piston are tried does not matter: nearly every move has exactly one way.

### What round 3 showed (many dumb squeezers at once)

The bricks were proposed by a Sonnet subagent that only got a one-page description; about a fifth of its list was there already or known not to help.

- Everything at the same CPU time, going on from saved flyers of 10 larger graphs. Mean of a brick over all its partners: ways to take out -0.011 to +0.015 PL, ways to
  put back -0.010 to +0.018, where the search as it is gains 0.26. The best way to put back is the one that was there.
- The best of 279 looked good (+0.06), but with other random numbers and more time all were within the noise; all 279 together were worse (-0.067 +- 0.030).
- Only all 19 ways to take out together did well in full builds (+0.14 +- 0.11), and the graphs kept aside say the opposite (-0.15 +- 0.13).
- So at the larger graphs the kind of step is not what is missing either. More steps do help: a faster step is worth more than another squeezer.
- `squeeze` counts steps and not time for its small builds. For squeezers that are much slower that is not fair.

### After round 3 (2026-12-17, 00:10-00:32)

- **Reading a flyer back** lost pistons, so Improve partly started again and could make a flyer heavier (`wave11_3p57` 24 to 23, 25 or 28). A flyer is written as it is at the
  tick when the fewest blocks move, so its clock can start later than that of the plan; also rods in a row of redstone were not recognised, and segments with the same word
  were sometimes mixed up. Now all 126 saved flyers are read whole.
- **A redstone block between a sticky piston and the glue that it pulls** cannot work: redstone is not sticky, so the piston pulls that block only and the segment stays.
- triangle_333 and pull_twice_mmwmmw stay 2 too high: the total weight is right, but the estimate spreads it as 15, 19, 18 and the build as 18, 17, 17. Counting the glue of the
  pulls when the lengths are chosen does not help.
- **Faster steps:** a step of 0.1 to 0.5 ms has no slow part that stands out: finding the free places 15-43%, costs 15-32%, placing 23-46% (of which joining and pruning the glue half).
  `lto=fat` with `codegen-units=1` makes large graphs 15-20% faster on the command line, the same flyers, and nothing in the browser; it takes 40 s to compile instead of 10. Not in.
  For long runs: `CARGO_PROFILE_RELEASE_LTO=fat CARGO_PROFILE_RELEASE_CODEGEN_UNITS=1`.

### What round 5 showed (stats of half-finished flyers, 2026-12-17, 00:40-01:20)

336 flyers of 21 graphs (builds of 1/16 of the usual steps), written down after rounds 1, 2 and 4 of 8, each continued 4 times with other random numbers. 58 stats: weight now and
lately, what the loads consist of, double use, crowding, free room, distances, shape.

- **How much is decided early:** after round 1 a bit less than half of the differences in the final weight, after round 4 about 70%. Flyers of one graph differ by 0.2 to 1.5 PL (standard deviation), but for a few that get stuck.
- **The weight now says most of it** (rank correlation 0.5 after round 1, 0.6 and 0.7 later). One stat adds to it beyond luck, in both sets: the weight after a short search that only
  goes down (+0.3). Distance between the blocks with a job and total glue add a little. Crowding, free room, shared power, slime and honey, shape: nothing that holds.
- **But choosing better hardly pays:** even a perfect choice of the better half after a round makes the result only 0.05 to 0.1 lighter (0.3 at most). So dropping by weight is good enough.
- Slime or honey, fixed for a whole run, does not decide the end: flyers with the same pattern differ as much (0.94 times) as any two.
- Symmetric starts sometimes get stuck at twice the weight; they are dropped after the first round.
- One of the 5 graphs kept aside (`human12`) was the same as one of the 10 (`b_human_tm_smol_3bps`), also in round 3. Taken out; the 7 graphs that could not be read before are in. The
  conclusion of round 3 does not change: the other four said nothing better.

### What round 6 showed (are the rules too strict?, 2026-12-17, 01:30-01:45)

- **The rule for glue beside pistons is right.** The cases that "fly although rejected" were a mistake in `fuzz`: it put blocks where a piston already is, and then one of the two is lost.
  It skips those now. Of 101 blocks that this rule rejects all fail; of 7438 changes that the rules accept all fly.
- No banked flyer of the constructor (19 tried) can do without any of its pistons.
- **One rule is too strict:** `mirrored_chains_shared_mwmw` and `opus_cool` have a power block beside glue of another segment while both move. Whoever goes first takes it along, and it ends up in
  the same place. Patch: `target/early/share_rule.patch`; done properly, the power block counts as weight for both segments, and nothing may be right in front of it.

### What round 7 showed (where the weight at 3.33 bps comes from, 2026-12-17, 01:50-04:20)

- **The average load follows from the blocks:** every piston fires once and rides 4 times in 12 ticks, so the average load is 4 + 4 x (glue + power) / pistons. With 4 pistons per segment: 4 + (glue + power).
- **What a body needs** (2918 segments of 484 flyers): glue is about 0.56 + 1.02 x length + 1.26 x pushes + 1.0 x pulls; power 2.3 on average.
- **A segment in a chain can weigh 10:** five blocks of glue in a plus, redstone behind the middle that fires all four pushers, four pistons in front. The builder does make it.
- **Only the loop at the back is heavy.** With words that start at 0, 4 and 8 the moves at k = 0 and 2 can only be pushed, by the segment that starts 4 later and lies 7/3 block behind. So there
  is a loop of pushes, and its segments together are 7 blocks longer than flat ones. Three segments: 45 to 50 together, the rest 10 to 13 each.
- That loop can be as light as 9, 10, 8 if six segments in front take the work over (those then weigh 16 to 18). So it is a matter of sharing out.
- With words that start at all six even ticks flat flyers without a loop exist on paper (26 segments, linear program: PL14), but the distances across are missing in that sum: with those arrows the
  builder gets PL24, with any arrows PL17.
- **The search was the problem:** from scratch, 15 segments get to 13.3 on average, in 100,000 or 1,000,000 steps. A loop of three to which segments are added one by one, 40,000 steps each at a
  heat of 0.01 to 0.1 (instead of 0.5), gets to 12.1 with 12 segments in 13 s.
- The same inside the builder (a start that grows segment by segment, `target/grow_start.patch`): lighter on average for words without arrows from 12 segments on (12.9 instead of 14.7), but not for
  builds of a second and not with given arrows (the heaviest segment is 1 to 2 heavier). Not in.
- Symmetry by four or by two, arrows from a rough model (`graph-sketch`), other prices and heats from scratch: no gain.

### What round 8 showed (unusual cycles, 2026-12-17, 04:20-04:35)

- The number of pistons that ride is exact. What is missing is glue (2 to 4 per segment) and power (0.5 to 1.5).
- Glue in real builds is 3.1 to 3.8 per move, minus 2, whatever the cycle, the partners or the distances of the estimate. The estimate picks the timing with the shortest segments, and there it is most wrong.
- In uneven words nearly every piston has its own power block; the estimate lets two share one. One per piston for observers brings the squares to 7690, but then 21 graphs are too high: not in, because an
  observer can power glue and through it several pistons.
- **The timing matters:** with the timing of the estimate a graph gets 1.2 PL heavier on average than the flyer that the graph was read from (47 graphs with 2 to 4 moves in unusual cycles; from 5 lighter
  to 5 heavier). So the builder may gain from several timings. See Later.
- Single segments alone can be lighter than the estimate says, so the gap comes from doing everything together, and no rule per segment finds it.

### What round 9 showed (loops with less extra length, 2026-12-17, 04:35-04:55)

- All pushes come from the segment that starts 4 ticks later, and lies 7/3 block behind; the pulls at k = 0, 1, 2, 3 from those that start 2, 4, 6, 8 ticks later, 4/3, 5/3, 2 and 7/3 block ahead.
- A complete search over all words of 4 moves in 12 ticks (`target/layers/core.rs`; every move has only about 5 ways): the least extra length of a set of segments that can move each other is 7 for 3 and
  4 segments, 5 for 5, 3 for 6 and 7, 2 for 8.
- Built, those sets are 1.5 blocks per segment heavier than the usual words: each move needs its own power and contact, while a chain segment gets four pushes at one block of redstone.
- Two layers (the back one pulled four times, the front one pushed four times, six phases) are flat on paper, but PL26 built: every segment must reach four others.
- What the loop of three needs at least: 15 + 7 glue, about 4 to hold the pushers at the back, 3 to 5 power, 12 pistons and 4 for the first segment of the chain, minus one for each pull by a
  segment in front: 46 - pulls, so PL14 needs at least four pulls from the front.

### What rounds 10 and 11 showed (2026-12-17, 04:55-05:25)

- A pull at k = 3 is free for the loop: the segment in front that can do it already lies at the right distance (7/3), next to a segment of the loop that moves the same. A pull at k = 1 costs 6 blocks:
  the puller must reach back 3 blocks, and so must the power, which has to move like the segment that is pulled.
- With the loop fixed and fewer ways to choose from, the same builder finds loops of 42 to 44 in a second, where free choice stopped at 45 after hours.
- `extra` (a segment counts heavier than it is) works only if the loop is fixed; otherwise other segments become the loop.

### What round 14 shows (2026-12-17, 05:45 - )

- The 7 to 9 segments at the back of the best flyers sum up to less than 14 per segment; only the loop is too heavy. So PL14 is a matter of balance.
- What the loop needs on paper: 12 to 15 glue, 7 for the way back, 3 to 5 to hold the pushers at both ends of a long segment, 3 power, 12 pistons = 37 to 42. The lightest built: 42.
- The same word at six start phases (0, 2, ..., 10): 7 segments with 4 blocks of extra length, 8 with 3; but built 16.3 per segment instead of 13.5: every segment must reach four others.
- **A piece of a flyer can be built alone**: leave out the moves that the rest would do. The loop of three without its pulls (9 pistons) takes a second, and nine of ten seeds end at the same weight, so
  that is the least there is. Now a question about the loop has an answer in seconds:
  - least sum 38 (10 + 11 + 17); with room for the first chain segment (3 pushers) and nothing above 14 it is 3 too heavy, with the chain at any of the three. So **a loop of three that does
    everything itself cannot do better than PL15**;
  - with a second segment at phase 4 and one at phase 8 that only lend it power and pulls, it fits in 14: those two must do 2 to 4 blocks of work for the loop;
  - pulling a segment at k = 1 and pushing it at k = 2 is bad: the pusher of k = 2 gets its power too early. Pushes come first, pulls last.
- So the search becomes: the loop and the first chain segment, with three helpers in front that have no moves themselves and may weigh 6 to 8; then one more helper gets its moves at a time
  (`target/aim/stages.sh`, `zz-beam`). Nothing above 14 up to 7 complete segments; at the end, without helpers, 3 too heavy (10 segments).
- But helpers that lend power are a cheat: they need only two blocks, and at the end somebody has to push them. With helpers that may only pull, six complete segments of the usual words stay 2 too
  heavy ([14, 13, 16, 12, 12, 14], 4 of 10 seeds after 2,000,000 steps).
- Uneven words at the back: a loop of three that gets one move each from the front needs only 4 blocks of extra length instead of 7 (100000101010, 101010100000, 001010001010), and is as light as the
  usual one before anything is added. But its pullers start at ticks that a usual chain does not have. All tails of 3 to 5 such segments behind a usual chain (`target/aim/tail.rs`), built: at best 3 too
  heavy again, and then the loop is a usual one and the uneven segment only a passenger; without a usual loop 10 to 22 too heavy.
- Slide (a squeezer that moves a group of pistons and their glue by one block, so that one segment gets shorter and another longer): not lighter on 11 graphs (sum of PL 205.8 without, 208.8, 205.5
  and 207.2 with more and more of it). Dropped.
- A price that is flat up to one below the best PL so far, in the last two of the eight rounds: 168.3 instead of 169.3 (sum of PL over 9 graphs, 6 seeds). Too little to say; in the first rounds no gain.

### What rounds 15 and 16 showed (unusual cycles, 2026-12-17, 05:50-08:35)

- Pushers of different segments cannot wait for each other: only pushers of one arrow may fire in random order. With that in the estimate, nearly every timing it proposes can be built; for the
  rest the next best timing is tried (at most 5). Short cycles (1 move in 5 ticks) are built as one long cycle in which each piston fires once.
- What the estimate missed, found by a regression of "built minus estimate" on counts per graph: pushers that the pushed segment cannot power itself (4 blocks), further distances of one arrow (2), pullers (1).
- Settings were tried on fixed sets of timings per graph (1 to 4 minutes for hundreds of settings) with a price of 20 for each block above a known flyer, and then checked with the full search.
- What is left: power, 1.1 to 1.3 more for each pusher without power of its own and for each further distance; pullers about 1 more. Counting it lowers the squares but puts the estimate above more known flyers.
- The new timings do not make the flyers heavier or lighter (25.0 and 25.1 on average, 70 graphs kept aside).

### What round 17 showed (other segments carry pistons, 2026-12-17, 08:40-09:35)

- The rules of the simulator do not say that a piston rides with the two segments of its arrow only. Letting others carry it for a while needs a block of glue there, but makes 4-move flyers 0.3 to 0.5 PL
  lighter on average. At 2 and 3 moves nothing changes.
- **Most graphs without a timing have one now** (2.5 bps: 11 of 13, 3 bps: 16 of 20, 3.33 bps: 10 of 22). The estimate uses such timings only if there is no other: where there is one, they are seldom
  lighter on paper. The estimate for them is 2 to 4 too low.
- On paper the loop at the back at 3.33 bps needs less extra length: 2 blocks for 3 segments instead of 7, none at all for 6. But each piston then needs glue of two or three segments, and built they are
  no lighter: 3 segments PL17, 5 PL17, 6 flat ones 18.5 blocks each.
- A set of glue for a piston must not contain a smaller set that also works: such sets only made the choice worse.

### What round 18 showed (pistons stay out longer, 2026-12-17, 09:35-09:47)

- A piston that still has power 2 ticks after it fired stays out until that is gone, and a sticky one pulls only then. In a cycle of more than 2 ticks per move plus 4 that gives its power time to leave,
  and at cycles with an odd number of ticks this is often the only timing there is. Example with three segments, one move in 7 ticks: B>A, A<B, A<C.
- The physics of the builder agrees with the simulator: 22 such flyers changed at random 80 times each, nothing was accepted that does not fly.
- It is used only where a timing needs it. Giving the builder these ways always made no difference: -0.14 PL at 2 in 10 and 3 in 12, +0.43 at 2 in 11 (7 to 14 graphs each).
- It cannot help at 3.33 bps (4 moves in 12 ticks): there the cycle has no tick to spare.

### What round 19 showed (the estimate for unusual cycles, 2026-12-17, 09:47-10:07)

- Of the three changes the observer's glue block brings most (squares 1372 to 1167 on the graphs kept aside), then the carriers; where power can be shared brings little, and only with a block of slack
  (segments are seldom as short as they could be): without slack two graphs came out 4 too high.
- Counting the glue block for every observer is better still on paper (1035 instead of 1272 on the first set), but puts three well-known flyers too high: an observer of the segment that brings the
  piston faces the very glue that holds it.
- 3 moves in 11 ticks is still the hardest: 4 of 15 graphs are not built with the first timing (two pushers in random order of which one is also carried by a third segment); then the next best is taken.

### What rounds 20 and 21 showed (3.33 bps tails and large graphs, 2026-12-17, 10:07-10:42)

- Segments of the usual words move in step or at other ticks altogether, so none can carry a piston for the other for a while. Uneven tails can, but the 38 best tails of round 14 are as heavy as before.
- The graphs of my own best flyers were the widest gap left: the estimate is right (PL16 exists), the builder got 20 to 23 in its usual 2 s. More steps help: 40% more make 0.8 PL at 7 to 20 segments.
- Not the heat (a lower one for large flyers is a little worse) and not the team: eight builders on one flyer are as good as two teams of four in the same time. Longer turns save waiting but are worse.
- Tried and dropped: a squeezer that copies the pistons around a light segment to a heavy one that moves alike. The exact places are free for 1 in 10 pistons; with free places for the rest it is no better than
  `replace`. Looking for short glue paths first: no faster.
- The steps are the same as before for the same seed, except that cleaning up draws fewer random numbers.

### What round 22 showed (bank flyers lighter than the estimate, 2026-12-17, 10:45-11:07)

- What the compact flyers do that the estimate does not count: four pushers around one redstone block with the glue in a plus (5 + 1 blocks; the estimate says 7 + 2), three pulls by three segments with 6 or 7 blocks of
  glue (estimate 8 to 10), a puller at the redstone that also fires the pushers.
- Each of those was tried for all segments: the plus, also for flat segments only; one place that separates the pulls and holds a piston; own redstone that serves 3 or 4 pistons. Each takes 0 to 13 of the 33 away
  and raises the squares of the too low ones by 5 to 110%. Not in. The exact way would be to lay out one segment at a time, see the idea in the plan (3).
- nk_stack_spacing3 (80 segments, 19 for 15): the search for the timing stops early there and picks uneven words. With only words in a row, as the flyer has, it finds nothing below 19 in a quarter of the steps
  (round 23), so it is not the choice of words alone.
- The bank against the rules of the builder: all flyers up to PL30 that can be read are accepted with their real load, except nk_lat_n7. The 34 large `nk_` flyers that are rejected were rejected this morning too
  (a power block beside a piston of another arrow that happens to do no harm).
- Time: with one build at a time one of the 12 test graphs takes more than 1 s over the estimate (hexagon_skip_333, 1.5 s; 1.25 s before round 21). The bench runs two at once, and then seven do.

### What round 24 showed (other speeds, 2026-12-17, 11:20-11:40)

- 4 moves in 13 ticks (40/13 = 3.077 bps): with every one of the 14 words of 4 moves, 13 segments that start at the 13 ticks can move each other. All moves in a row is by far the lightest: PL21 after 2 s, PL18
  with 300,000 steps; the others PL26 to 40. Sets of 3 to 9 segments cannot be built: at some tick nobody has power for a piston. Planning takes 7 to 12 s, because each piston has many ways.
- 3 moves in 11 ticks (30/11 = 2.727 bps): the same way PL14 at once, with 11 segments. The search over words from there: PL11 with 8 segments and PL12 with 7; the words are mixed, 9 segments average 10.5. The
  estimate says 13 and 14 for these two, so it is 2 too high there.
- 3.33 bps: PL16 with 5 segments (was 6), from a search that changes words of the best sets of 3 (100000101010, 101010000010, 001010101000, 001010100010 and one more).
- 2 moves in 9, 10 or 11 ticks (2.2, 2 and 1.8 bps), all sets of 2 to 4 segments that could be tried in half a minute: PL9 or 10, so nothing between 1.67 bps at PL3 and 2.5 bps at PL6.

### What round 25 showed (the search for the timing, 2026-12-17, 11:33-11:43)

- The first pass is as before, so no graph loses its answer; only graphs where the steps run out take longer, up to half as long again.
- Restarts bring most; changing one word at a time alone takes 494 to 481. Both together also find the timing of graphs that the first pass leaves at 23 (now 18). First the same word for all segments: no better.
- A big part of the gap at large graphs with unusual cycles is therefore the timing and not the blocks: there the builds got 1.6 PL lighter on average.

## Later

- 40/13 bps at PL17 is close: only one of the 13 segments is at 18, then 17, 16, 15 (average 14). Going on from it for 10 minutes and changing words (12 segments: 19, 18, 17) did not get there. At 30/11 bps mixed
  words took three PL off; here only 60 sets were tried, as planning is slow.
- Odd cycles: the estimate is still above the real PL for the two new 30/11 flyers (13 and 14 for 11 and 12).
- Planning takes 7 to 12 s for 13 segments with free arrows in 13 ticks: every piston has many ways.

- Give the builder several timings of a graph (the best few of the estimate, as different as possible) and let the first rounds choose.
- 3 bps at PL10: two flyers are close (`target/relief/16204_147.flyer`, `target/farm10_3/9576_27.flyer`).
- 3.33 bps at PL14.
- Steeper price `GROWTH` (1.4, 2.0) for large graphs: `target/growth_2.patch`.
- Power blocks that are carried by several segments in turn, as pistons now are: then power can come and go at other times than any segment moves.
- Short cycles: a ring of 5 with 1 move in 5 ticks has estimate 10, built 15. With 8 or more moves per arrow the plan takes 2.7 s.
- Graph editor: better tidy layouts, more inferred info, one graph tab that is used again.
