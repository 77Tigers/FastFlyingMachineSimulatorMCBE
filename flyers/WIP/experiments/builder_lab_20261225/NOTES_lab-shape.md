# lab-shape: the general shape first

Working notes (branch `lab-shape`). Everything lies in the scratchpad folder `shape/` (`base.exe` is the unchanged builder); the scripts are also in `lab_shape/`.

## Measured so far (01:35)

- **Points for small graphs too** (`MANY` 10 -> 1, no minimum of steps for them), 7 graphs under 10 segments: 4000 steps, 12 seeds: -0.40 +- 0.23 per segment, time x0.95; 20,000 steps, 5 seeds: -0.13 +- 0.25, time x0.90.
  Good for wave7 (-1.2, -1.0) and mmwmmw (-1.2, -0.6), nothing for five_segments and ring8, mv4 takes 1.3x as long.
- **The start decides more than half of the end.** `graph-construct study` (LAB only): 12 layouts, each built on 4 times with 800 steps of one builder: 57% of the variance of the final weight is between layouts (0.05 for mv4 and ring8, up to 0.9).
  The formula ranks the layouts of one graph with only +0.33 (Spearman, mean of 12 graphs), and the weight just after connecting with +0.4 to +0.5.
- More hops help a little (400 steps after it, 24 layouts per graph): 0 hops +0.50 +- 0.23, 200 hops -0.30 +- 0.13, against 50.
- **On finished flyers** a greedy tree between the needed blocks predicts a segment much better than the box (error 3.0 and 5.0 blocks, rank 0.79 and 0.71), but it ranks *planned* layouts no better (0.23 and 0.30).
- **What the formula misses is which shares were chosen, not the places**: blocks that a piston pushes in front of the glue (plates) weigh something and were not counted (rank 0.30 -> 0.40 on one set of layouts, 0.35 -> 0.50 on another);
  the number of separate columns of pistons says more than the whole formula (+0.46 on two sets; fewer is lighter); pistons with few ways to be powered are bad (+0.50 for the mean number of ways, partly the same thing).
- In the formula, weight at the end after 400 steps (error over 12 graphs): plates -0.58 +- 0.36; then a price per column of 1.5: -0.18 +- 0.25; or 3 / ways to power it: -0.21 +- 0.24. Only the plates look real so far.

## 02:12: two ideas committed

- **Half of the choices of a share go to those that make the most moves** (`FEWEST` in squeeze.rs). In the study -2.7 +- 1.2 after 400 steps, the largest effect of all. In the builder, large graphs, 4000 steps, 8 seeds: -0.49 +- 0.30, time x0.90.
  For small graphs that start the old way it is mixed (-0.22 +- 0.51, seven_segments +2.4), with points it is good for all but ring8.
- **Points for small graphs too.** Both together, 7 small graphs, 4000 steps, 12 seeds: -1.08 +- 0.48, time x0.89 (wave7 -3.4, mmwmmw -2.1, six_segments -1.0, seven_segments -0.8; ring8 +0.18 +- 0.09); 20,000 steps, 5 seeds: -0.34 +- 0.22, time x0.90.
- The same for all builders, for half of them only, 0.7 and 0.2, or only at the start: all -0.94 to -1.12, no difference.
- Plates in the formula: no difference in the builder on large graphs once the above is in (-0.49 with, -0.50 without).
- **When does a start show what it is worth?** Rank correlation with the end (32 layouts x 12 graphs, 400 steps): score of the layout 0.17, blocks placed 0.25, after the loose round 0.38, connected 0.41. One start costs about a quarter to a half of
  such a short build, so more starts per builder cost about as much as they bring.
- Take care: `lab_shape/study.patch` holds the code of the study (`git apply`), it is not in the branch.

## To go on from here (02:25)

State: the two ideas are commits of their own (`f71da081` columns, `73570755` points for small graphs), both without lab code. Before the merge: `cargo clippy` and `cargo test --release` for tools have **not** been run yet.

1. **Not measured yet:** both commits together on the large graphs as committed (the numbers above are from the lab build with the plates in the formula, and from one without them), on graphs that were never looked at
   (copy `../graph_constructor_20261216/timings/*.txt` to `*.t` and give that folder to `bench.py`), and in tiny builds (1200 steps), where the layout takes the largest part. These runs ended with exit code 255 and no output at 02:10 to 02:20,
   the computer was overloaded; the reason is not known. `mv4_six_segments` takes 1.4x the time with points.
2. `COL=1.5` or 2 (a price per column in the formula) on top of the columns commit: after it the number of columns still ranks layouts with +0.30 and the formula with +0.15. In the study it brought nothing on top, in the builder it is not measured.
3. Fewer hops for large graphs: the layout of `loop_of_12_quarter_turns` takes 0.64 s of a builder, the 350 steps after it 0.9 s, and 25 hops in place of 50 should lose little.
4. More turns for the squeezer `share`, now that it makes better choices.
5. A layout that is chosen by the loose round (rank 0.38) and not by the formula, for long builds, where a start costs next to nothing.

The study: `git apply lab_shape/study.patch` on `builder-lab` (knobs `MANY LEAST HOPS PLATE RARE COL GREEDY OTHERS` come from the environment), build, then `study.py EXE OUT.jsonl LAYOUTS REPEATS STEPS SEED` from the root of the repo and
`cmp.py`, `look.py`, `when.py`, `what.py`, `col.py` on what it writes.

## Graphs that were never looked at: the gain does not hold there (02:20)

Both commits against the unchanged builder, the 20 graphs of `../graph_constructor_20261216/timings`, 3000 steps, 2 seeds: **+0.17 +- 0.11 per segment (heavier)**, time x0.96. 10 of 20 the same or within 0.1; worse: triangle_333 +1.5, zigzag_333 +1.1,
records_helpers +0.6, pull_triangle and diagonal_alternating +0.5, square_cross +0.4; lighter: mixed15_free -0.65, human12_free -0.54. As committed on the 5 large graphs, 4000 steps, 4 seeds: -0.29 +- 0.41, time x0.90 (nearly all of it loop_of_5_and_chain_400).
So the -1.08 on the 7 small graphs is about those graphs, and very small ones (3 to 6 segments) get worse. **Do not merge as it is.** Being looked at: which of the two does it (`q2.exe` with `MANY`, `GREEDY`), and whether it is the little heat (0.1 in place
of 0.5) and the single start that come with points.

Nine of those graphs with 3 to 6 segments, 3000 steps, 8 seeds, against the unchanged builder (error over the graphs): columns alone +0.17 +- 0.15, points alone -0.01 +- 0.13, both +0.19 +- 0.09.
Both, with more heat after a layout (0.1 now): **0.5, as without a layout: -0.02 +- 0.08, and -1.07 +- 0.50 on the 7 small graphs** (time x1.17, mv4 x1.69, on a very busy computer); 0.25: +0.11 +- 0.08. These nine were used to choose the heat, so they are no longer unseen.
Running at 02:32: heat 0.5 on the large graphs. If it does no harm there, the exception for layouts in `Builder::heat` can go.

## Second session (03:15 on)

- Merged `builder-lab` (with lab-inner). Heat 0.5 after a layout is in: large graphs, 4000 steps, 8 seeds, -0.41 +- 0.37 (0.1: -0.50 +- 0.39), so no difference there.
- **Trap in bench.py:** `graph-construct timing FLYER` begins with a line `loads [..]`, which `build` does not read ("cannot be built: bad line: loads [..]"), and bench.py takes the loads out of that message as if they were a result. Take that line out.
- **Does the formula know how hard a piston is to power? No, and the place matters little** (60 layouts x 12 graphs, 400 steps, rank correlation with the weight in the end; `lab_shape/pow.py`): blocks to the closest place for power +0.06; the same with only places
  that the neighbours allow +0.21, pistons without any such place +0.20; the score +0.23. But **how many ways to power it a piston has at all, wherever it is: +0.36, number of columns +0.31.** Both only depend on who makes which moves.
  Together with the score +0.39 on graphs that were left out of the fit; the weight after the loose round alone +0.41, all together +0.48.
- **Validation** (18 timings of bank flyers that no choice was made with, `lab_shape/pick.py EXE OUT 20 7`; 4 to 16 segments, 2.5 to 4.3 bps and slower; 4000 steps, 3 seeds; merged builder-lab against this branch): **-0.35 +- 0.36, time x1.03**.
  wave7_3p57 -4.3 (a sibling of wave7_3p75, which I did look at), nk_n7 -3.0, tight12 -1.1, two_loops_of_5 -1.0; mmmmww_mmmww_318 +3.3 +- 2.0, nk_square_n4 +0.6. So it leans the right way and is not proven.
- **Easy power as a price** (4 blocks x 1 / ways to power it, per piston, which ranks best of all simple numbers: +0.40) and **the best of 8 choices by that number** before the points move: the mean start gets lighter by 0.57 +- 0.38, 0.83 +- 0.35, both 0.92 +- 0.32,
  but the best eighth of the starts only by 0.16 +- 0.08, 0.02 +- 0.12, both 0.22 +- 0.07. The builder keeps the best of eight, so the mean promises too much: judge starts by the best eighth.
- **In the builder easy power gives nothing**: 16 graphs under 10 segments, 4000 steps, 8 seeds: the price +0.02 +- 0.07, with the best of 8 choices +0.04 +- 0.07. Dropped.
- Next: more starts per team in the first round, each with a share of its loose steps, and the lightest after that go on (the weight after the loose round is the best guess of all, +0.41).
- **More starts, the lightest after the loose round go on: no gain.** 16 graphs under 10 segments, 20,000 steps, 6 seeds: a start per 60 steps of the round (5 of them) -0.05 +- 0.07, time x1.24; per 150 steps (2) -0.08 +- 0.12, time x1.07. In longer builds the
  advantage of a better start is gone. Dropped (it is in `lab_shape/study.patch` as the knob `ENOUGH`).
- **Longer builds of the 16 graphs under 10 segments** (20,000 steps, 6 seeds, against merged builder-lab): both commits -0.11 +- 0.14, time x0.94 (wave7 -1.6, mmwmmw -0.7, six_segments -0.4; mv4 +1.0 +- 0.9); points without the columns commit -0.03 +- 0.10, time x0.98.
- **Validation with 8 seeds** (18 new timings, 4000 steps, against merged builder-lab): both commits **-0.52 +- 0.27**, time x1.03; without the columns commit -0.03 +- 0.19, time x1.12. So the choice of shares did it, the points for small graphs alone nothing.

## Third session (07:45 on): on top of lab-round3, which chooses shares by the blocks that they take

- Merged (08:00). My "columns that make the most moves" clashes with its "shares that take fewer blocks", the same finding with a better reason, so theirs stays. `heat` and points for small graphs are still in, to be judged now.
- One exe with switches (`arm.exe`, all off = the very flyers of gc-both): `FEW` my columns on top of theirs, `PTS` points for small graphs, `HEATL` heat 0.5 for large graphs. Running on the 18 timings of `valid` (picked with seed 7), 6 seeds.
- **Idea for large graphs** (running next, `TOUR`): eight builders make a layout each, and six of eight are dropped by the weight before the loose round, which ranks the end with 0.22 only. So every builder first does the loose round alone, with the same steps in all,
  and only then the best two go on in teams (`TOUR=1`); or teams that grow from 1 to 2 to 4 over the rounds (`TOUR=2`). Members of a new team have to forget which segments were the heaviest lately (`heaviest`), or they do not agree any more.
- **The pieces on lab-round3**, 18 timings of `valid`, 4000 steps, 6 seeds, against gc-both, small and large graphs apart (`split.py`):

| | under 10 segments (7) | 10 and more (11) |
|---|---|---|
| columns that make the most moves, on top of their choice of shares | +0.09 +- 0.12 | -0.33 +- 0.41 (one graph, -4.4 +- 2.3; middle -0.04) |
| points for small graphs, heat 0.5 for all | **-0.45 +- 0.18**, PL -0.67 +- 0.32, time x1.05 | -0.05 +- 0.10, **time x1.15** |

  So: columns no (theirs is enough); points for small graphs yes; heat 0.5 for large graphs no, it only costs time. Being tried: heat 2 / segments, the rule that known flyers have already, for all layouts.
- **Starts alone first (large graphs): nothing.** 8 graphs with 10 to 20 segments, 4000 steps (which means half of the usual ones, about 22,000), 6 seeds: alone while loose -0.02 +- 0.07, teams of 1, 2, 4 over the rounds -0.02 +- 0.08, time x1.03. So "the start decides
  half of the end" holds for short builds with one builder (800 steps), not for a whole build with eight. Dropped (`lab_shape/tour.patch`).
- Running: the formula does not know the blocks that a share takes (`likely`: a power block per column, one per piston that only a third segment can power), though it accepts and rejects other shares (`BLK`); and 20 hops in place of 50 (`HOPS`).
