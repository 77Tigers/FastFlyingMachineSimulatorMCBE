# lab-crew: builders that wait for each other (2026-12-25)

## Measuring

- `crew_tools/turns.py STEPS SEEDS OLD NEW ..`: exes in turns (old, new, new, old, or with `--once` each once per seed): processor cycles, clock, weight, paired per graph and seed. Settings go in front of an exe: `START=4,MEET=1@path`.
- The computer is so busy that the clock says little (one build took 0.27 s and later 1.15 s). `crew_tools/span.py` changes crew.rs (never commit that) so that an exe says how long it would take if nothing else ran:
  every message brings along the cycles of its sender, and who waits for it goes on from the larger number. turns.py uses that as "clock".
- `crew_tools/waiting_trial.patch`: the switches of the trials below, against the commit before it.

## Step 1: cheapest places first, on top of lab-inner (commit "cheapest places for a piston first")

12 graphs, 1000 steps, seed 3, old new new old, always the same flyers: with the tree of the sets of glue x0.985 +- 0.007, with plain lists again x0.967 +- 0.010 CPU time. So the tree is out.

## Where they wait (8 builders, share of the clock)

| graph | start | changes | graft | waits after the start | waits for a turn | waits at the end of a round |
| --- | --- | --- | --- | --- | --- | --- |
| five_segments, 4,000 steps | 14% | 29% | 0 | 47% | - | 7% |
| five_segments, 30,000 | 5% | 67% | 0 | 15% | - | 12% |
| six_segments_333, 4,000 | 17% | 31% | 0 | 39% | - | 11% |
| six_segments_333, 30,000 | 5% | 67% | 0 | 10% | - | 18% |
| mv4, 30,000 | 6% | 81% | 0 | 3% | - | 9% |
| thirteen_segments | 6% | 57% | 9% | 1% | 22% | 2% |
| loop_of_12 | 19% | 45% | 9% | 1% | 16% | 1% |
| loop_of_5_and_chain | 15% | 44% | 11% | 1% | 19% | 5% |

- The first start of one builder of eight takes 3 to 10 times as long as that of the others, and all wait for it.
- Rounds and turns have the same number of steps for all, but a step takes up to twice as long in one flyer as in another.
- **The time of a turn can be counted without a clock**: `3 x atoms + lanes of the area x blocks that are asked for`, summed over the inserts, is within 5% of the cycles over a build on all 8 graphs tried (about 0.47 thousand cycles each),
  and single turns differ from it by 20 to 35% where they differ from the number of steps by 35 to 60%.
