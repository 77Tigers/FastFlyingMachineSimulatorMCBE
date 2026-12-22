# The estimate knows every piston of the builder (2026-12-22)

**Goal (user):** a better estimate, to explore flyers by their graphs. What counts: is the best flyer among the first 20 that the estimate names?

## Results

| from the graph alone | old estimate | new | built from it, 2 to 5 s |
|---|---|---|---|
| fledger, 2.5 bps | 10 | **9** | PL 9 |
| tm_7pl, 2.5 bps | 9 | **8** | PL 8 or 9 (real one 7) |
| mv4, 3 segments, 3.33 bps | no timing | **22** | PL 34 or 35 (best known 33) |
| ring of 3 pushes, 2.5 bps | no timing | **11** | PL 11, banked |
| ring of 4 pushes, 3 bps / 3.33 bps | no timing | 19 / 29 | PL 17 / 22, banked |
| pair that pushes and pulls, 3 bps | no timing | 25 | PL 23, banked (`two_body_3bps` has 33) |

- All 78 bank graphs that had a timing still have one. Of 6 graphs at 4 moves in 13 ticks 5 have one now (it was 2), of 40 at 2 in 7 there are 5.
- 300 random graphs (2 moves in 8 ticks, 3 in 10, 4 in 12), one build each: where the timing changed (35) the flyers are 0.2 PL lighter on average.
- In each group of 100 graphs, and in 38 with a cycle of 11, **the best flyer is among the estimate's first 20**. Not always among its first 10.
- Built minus estimate: 1.5 on average, 0 to 3 for 91 %, below 0 for 4 % (by 3 at most).
- Slower: usual cycles 0.05 to 1 s (was 0.03 to 0.4), the hardest bank graph 8 s (was 2). A graph without a timing takes longest, 2 to 10 s.

## The expected PL

`expected` in the JSON: 0.68 x the heaviest segment + 0.35 x the mean + 0.25 x the mean extra length + 0.87 (`tools/estimate_fit.py`). On cycles that it was not fitted on the
error (rms) goes from 1.5, 1.5, 2.3, 2.3 to 0.8, 1.1, 1.4, 1.5 PL. It hardly ranks better (rank correlation 0.41 -> 0.47), so nothing sorts by it yet, and the page does not show it. More
features did not help on unseen cycles.

Luck of the builder: two builds of one graph differ by 0.3 (2 in 8), 0.5 (3 in 10) and 0.9 PL (4 in 12) per build. At 3 in 10 the graphs themselves only differ by 0.75, so two
builds of the same graphs agree at 0.46 at best (rank correlation). No estimate can do much better there.

## How

- `ways.rs` takes the pistons from `behaviours.rs`, as the builder does. `schedule.rs` tries usual pistons first, then ones with more glue, ones that wait or go along by chance, ones that
  one other segment carries, and at last whether shoving makes it lighter (`Kinds`).
- What a piston can do if anything could carry it: to list all of that takes forever at 14 ticks. Now `behaviours::reachable` only says whether there is a way.
- In short cycles an arrow is several pistons that take turns: each needs its glue.
- Power blocks and tentacles go to the lightest segment, and move on while that helps (`Measure::extras`).

## Open

- Still above the best known PL for 16 of the 78 bank flyers (by 1 or 2), which rule 4 of GAPS.md forbids. Mostly flyers that were optimised for long. Causes: glue for pushers that their
  victim cannot power, and searches that stop early (`six_segments_2bps`: 9, with 16 times the steps 6, real 7).
- Too high for rings that shove (19 for 17, 29 for 22): each piston gets its own glue of the victim, while they share it.
- 7 of 366 timings (all with cycles of 11 or 13) cannot be built: the glue and the power that a piston needs do not fit around it. The page then asks for another timing.

`builds.jsonl`: the 366 builds. Graphs with a timing only.
