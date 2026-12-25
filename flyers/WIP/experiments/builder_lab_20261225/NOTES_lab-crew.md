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

## Small graphs (each builder has its own flyer): the slowest start

Cycles of one build of five_segments (1,000 steps): seven builders have their five starts after 60 to 110 million cycles, the eighth after 835. Two reasons, two commits:

- **An insert that finds no place looks once more without the limit of 6 blocks**, 5 times as dear. Over a whole build that is 0.1 to 3.5% of the time, but 20% of a short one, nearly all of it in starts. In 59 of 129 cases it was a piston for which
  the first look had found as many places as asked for, and none could be connected; the second look then finds the same ones (11 of 70 worked, by other random numbers). Now it only looks further when there were fewer places than asked for.
- **A start that goes on for long** (up to 20 + 4 pistons times something was in the way). Now it begins anew after twice as many steps as there are pistons, more with every attempt.

4,000 steps, 14 to 28 seeds per graph, "clock" = the slowest chain of builders if nothing else runs:

| graph | first commit: cpu, clock, weight | both: cpu, clock, weight |
| --- | --- | --- |
| five_segments_3p33 | 0.92, 0.77, +0.07 +- 0.12 | 0.89, 0.67, +0.01 +- 0.12 |
| mmwmmw_core_two_chains | 0.92, 0.83, -0.39 +- 0.38 | 0.87, 0.68, -0.05 +- 0.38 |
| ring8_2p5 | 0.95, 0.87, +0.03 +- 0.05 | 0.89, 0.75, +0.02 +- 0.05 |
| seven_segments_30_11 | 0.98, 0.82, +0.01 +- 0.34 | 0.93, 0.75, +0.29 +- 0.24 |
| six_segments_333_pl15 | 0.97, 0.82, +0.23 +- 0.16 | 0.95, 0.76, +0.39 +- 0.19 |
| wave7_3p75 | 0.89, 0.68, -0.20 +- 0.41 | 0.86, 0.63, -0.37 +- 0.36 |
| all | 0.94, 0.79, -0.04 +- 0.11 | **0.90, 0.71, +0.05 +- 0.10** |

With 20,000 steps (3 seeds, 3 graphs): cpu 0.92 to 0.98, clock 0.72 to 0.93, weight -0.20 +- 0.10.

No gain, dropped (`waiting_trial.patch`): no meeting after the start for builders without a team, starts that end after a number of steps in all, rounds that end by counted work in place of steps (cpu x1.08 as the lighter flyers get more steps, clock per cpu the same).

## Large graphs (teams of four)

- Of the cycles of a builder: loop_of_12 graft 10%, weighing its result 2%, turns 65%, layout of points 23%; thirteen_segments graft 10%, weighing 2%. In a graft: prune 25%, remove 20%, join 8%, the rest places and lists.
- 9 of 10 grafts work out, and nearly all of those are accepted: the members of a team hardly get in each other's way.
