# Records: 3 bps below PL11, 3.33 bps below PL15 (from 2026-12-23)

Ruben's idea: search for the lowest PL plus a score that smooths things out.

## Scores
L_s(t): blocks that segment s moves in its move t = 1..m. P: the target PL.

- **S = yᵀKx** (`score.py`): y_s = Σ_t (2^max(0, L_s(t)−P) − 1) what is too much, x_s = (1/m) Σ_t 2^(L_s(t)−P) how full a segment is,
  K = (1−ρ)(I−ρW)⁻¹ with W the random walk on the carry graph and ρ = ½. S = 0 exactly if PL ≤ P. `grow.py` ranks its flyers with it.
- **Pressure** (`press.py`): the price of segment s is g^(L_s + w_s). w_s rises while the segment is above P and slowly falls back otherwise,
  like the multipliers of a constrained problem.

## Found, 3 bps (record PL11, `pl11/nineteen_segments_3bps`)
- All flyers near PL10 have one segment at 11: the tail, that is only pulled, with [8, 10, 11] in its three moves.
- S found flyers in which two of the three segments beside the tail have room, but S stays at 0.936: that room does not help. 208 tries, no PL10.
- **The tail can be at 10, and at 9**: `832_110` with 2 to 5 blocks of pressure on it. Then others get 11: with fixed arrows 5 to 6 of them in the
  PL11 results, with free arrows 3 at the least so far. So the tail alone is not what stops PL10.
- Did not help: steeper prices, more heat, the tail's work over two tails (PL13), odd start ticks.

## Found, 3.33 bps (record PL15)
- `grow.py`: one segment at 16, mean 11.90 with 20 segments. So the mean leaves much room, the heaviest segment not.

## How the pressure was tried
The builder with one more line in `weights` (`price.rs`): `own[s] += w_s`, read from the environment as `EXTRA=s:w,..`. Not in the repo's builder.

## Which score is best (2026-12-23, night)
`bench.py`: the same graphs of the bank from scratch, the same seeds and steps, only another score. PL compared with E = Σ g^L (g 1.4 to 1.6), with
the standard error over graphs. `bench_1` to `bench_4.jsonl`: every build. The trial builders: `scores.patch` (SCORE=..), on top of 8288971.

| Round | Score | PL |
|---|---|---|
| 1 (30 graphs, seeds 0-3) | g 1.25-1.4 / 1.6-2 / 2-3 | +0.07 / +0.12 / -0.06, each +- 0.05 to 0.08 |
| 1 | every move counts, q-mean over moves, q = 1 / 3 | -0.06 / 0.00 |
| 1 | neighbours: x_s (0.7 x_s + 0.3 mean of the neighbours' x), x = g^(L/2) | 0.00 |
| 1 | pressure, rises on 4% of the turns for the heaviest, falls on 1.2% | **-0.20 +- 0.06** |
| 2 (25 graphs, seeds 10-15) | the same again | **-0.22 +- 0.07** |
| 2 | pressure 1% / 16% | -0.11 / **-0.33 +- 0.07** |
| 2 | pressure 4% with "every move counts" / with g 2-3 | -0.12 / -0.11 |
| 3 (seeds 20-25) | pressure 16% / 49% / 100% | -0.19 / +0.01 / +0.09 |
| 4 (seeds 30-35) | the formula below: W 13, T 85 / 6, 85 / 25, 85 / 13, 25 / 13, 300 | **-0.25 +- 0.07** / -0.25 / -0.21 / -0.15 / -0.19 |

**In the builder now** (`price.rs`: `press`, `felt`, `notice`): E = Σ_s g^(L_s + W h_s), h_s ← h_s + (1[s is one of the heaviest] − h_s) / T after every
turn, W = 13 blocks, T = 85 turns. No target needed, W and T hardly matter within a factor of two. Worth about as much as the better one of two builds
(-0.29). The explorer's short trials do not use it yet.

## Odd timings of 3.33 bps
`odd.py` (from scratch), then `polish.py` (on from those, same words, free arrows). A pattern of 3, 6 or 9 ticks has to be written several times over.

| Pattern | Best | Before |
|---|---|---|
| mmwmmw, 3 segments | PL17 `three_segments_mmwmmw` | 22 |
| mmwmmw, 6 and 12 segments | PL16 `six_segments_mmwmmw`, `twelve_segments_mmwmmw` | 19 |
| 9rt mmmwww, 6 segments, written twice | PL35 `six_segments_9rt_mmmwww` | none |
| mv4, 3, 4 or 6 segments (6: two flyers of 3) | PL33 | 33 |

- 9rt: mmwmw written 4 times cannot be built with 4 or 6 segments; mmmwww written 4 times takes more than 400 s to plan.
- Bug found and fixed (`export.rs`): a flyer that starts while one stroke moves several segments only knew one of them as moved, so the others hung.
  It showed when segments move at even and at odd ticks, as then something is always on its way.
- Bug found and fixed (`Share::by` in `plan.rs`): with free arrows, two segments that move the same can both shove a third one. The plan took their pistons
  for the same, and put the weight on the first of them. So the PL was counted too low, and the flyer did not fly (5 of 6 small builds of such a
  timing, 4 of 15 runs of the explorer from the shoving ring; after the fix 0 of 6 and 0 of 15).

## Pressure in the explorer: no gain
`bench_explore.py` with `explore.patch`: 25 flyers, 3 seeds, 20 s each, pressure inside the trials of 300 placements. PL compared with none: T 85: +0.01 +- 0.05,
T 20: +0.01 +- 0.07, starting at 0.3 with T 20: +0.10 +- 0.06, starting at 1: +0.45 +- 0.11. So the explorer stays as it is. (These runs still had the
bug above, for all scores alike: 10 of the 375 gave no flyer.)

## From the records with the new score
`polish.py`, 40 minutes, 361 builds from the records and from the flyers below: no PL10 and no PL14.
- 3 bps: `near/three_bps_23_segments` and the banked one with 19 still have one segment at 11. With 13 segments six are at 11 (`near/three_bps_13_segments`).
- 3.33 bps: six of 12 segments at 15 (`near/screw_12_segments`), or ten of 20 (`near/screw_20_segments`). So PL14 is far.

## PL10 at 3 bps: long builds from scratch
`long.py`: the graphs of the nearest flyers, built from scratch with many steps, so that the pressure has time to move work around. Going on from a
flyer hides that: only something lighter than the start comes back. Segments above PL10:

| Steps | Time | Builds | Segments at 11 |
|---|---|---|---|
| 200,000 | 15 s | 4 | 2, 4, 6, 9 |
| 1.2 million | 90 s | 25 | 1 (3 builds), 2 (5), 3 (10), 4 (5), 5 (2) |
| 6 million | 7 min | 9 | **0 (2 builds)**, 1 (3), 2, 3, 4, 4 (the last three with 26 segments) |

**`bank/pl10/nineteen_segments_3bps`** (the graph of the PL11 record) and **`bank/pl10/twenty_one_segments_3bps`**, both 80/80. W and T of the pressure: 13, 400 and 6, 200 and
25, 200 are not better in long builds either (2.6, 2.6 and 3.0 segments at 11 against 2.3).

Then 3 million steps (`long.py`): the graph with 13 segments keeps 4 or 5 of them at 11 in all 7 builds, with a mean of 9.85 to 10.23, so it has no room.
mmwmmw with these two graphs: PL16 in 4 of 12 builds, and in 11 of 12 the mean is exactly 16.00. PL15 needs another graph, not more steps.

## Choosing graphs
- **How long to build** (`halving.py .. check`, 24 random mmwmmw graphs, how heavy = log_1.6 of the mean of 1.6^L): the ranking after 5,000 steps (about a second) has
  correlation 0.95 with that of another build of 320,000 steps; 20,000 and 80,000 steps 0.97, 320,000 steps 0.99. So a second is enough to throw bad graphs out,
  but these graphs went from 18 to 40; the best ones differ by less than one block and need long builds.
- With 3 or 4 segments a few seconds give the final result: 16.67 and 16.75 on average, also after 1.5 million steps.
- `halving.py`: random small graphs, patterns that repeat around a ring, and changes of good graphs; the best third gets four times as many steps, and so on.
  Its first run (40 minutes) kept building the same graph: a ring of six in which everyone is pushed by the one before and pulled by the one after, PL16.
  Its mean was 15.83 once (17, 16, 16, 16, 15, 15), so 16 is not its floor. Since then no graph is built from the start twice.

## mmwmmw: where the weight comes from
L = own blocks (glue + power) + pistons carried. Per stroke a piston has to be moved 4 times, so 4 rides is the least.

| Flyer | Own blocks, mean | Rides per stroke, mean |
|---|---|---|
| `pl15/screw_12_segments_333_pl15` (mmmmww) | 9.67 | 4.00 |
| `pl16/six_segments_mmwmmw` | 11.00 | 5.00 (all 24 strokes) |
| the best with one-sided segments (4 segments, one of them one-sided) | 12.50 | 4.81 |
| the other one-sided graphs that got long builds | 13.50 to 16.75 | 4.57 to 5.25 |

- In the ring two neighbours hold every piston together at one tick, so it counts twice. 4 is possible in mmwmmw: three segments take turns. In the two flyers
  looked at closely these pistons belong to segments that are only pushed or only pulled ("one-sided").
- **One-sided segments: no gain.** `pure.py` + `halving.py`, TARGET=15, 13 minutes: 352 of 1,600 random graphs tried, 227 built. Best 19, 18, 17, 17, and 5.12 million
  steps give the same as 1.28 million. They save at most 0.4 rides and cost 1.5 to 6 own blocks. The other 1,248 graphs had no turn.
- **Helpers: no gain** in short builds (`leaves.py`, 6,000 steps, rings of 3 and 6 with leaves, 108 graphs, 48 built): PL19 or more. The ring of 9 was not tried.
- With 5 rides PL15 needs 10 own blocks per segment on average (the ring has 11).

## mv4: PL31 (was 33)
**`bank/pl31/mv4_twelve_segments`**, 80/80: the same ring with 12 segments, see the table. First came **`bank/pl32/mv4_six_segments`**, 80/80: a ring of six, words by turns 100100100100, 010010010010, 001001001001, each pushed 4 by the next one.
The random update order decides who brings a piston, so opened as a graph it has dots: 0, 1 and 2 bring each other, so do 3, 4 and 5, and 2 also comes from
3 or 4, 5 also from 0 or 1. So it is one flyer, unlike the earlier one of 6.
- Which graphs can be built: a segment that gets all four moves from one segment that pushes it. A pull, or two segments that push it: none of the 8 graphs tried by
  hand could be built. A random search over all graphs built nothing that got as far as a long build, so `one_source.py` makes only graphs of the first kind.
- `one_source.py` (300 graphs, rings of 3 to 12, some with segments pushed from it) + `halving.py`, TARGET=32, 13 minutes: 189 graphs tried, 187 built. The ring of six was
  the only one below 33 (two builds, both 32); the ring of three 33, 33, 32, also after 5.12 million steps; then 35.

Long builds (`long.py`), PL of each build. "Plain" is the graph as written; "opened" is the graph of an opened flyer, with dots:

| Ring | Plain, 1 million steps | Opened, 1.5 million steps |
|---|---|---|
| 6 | 32, 33, 33, 34, 34 | 33, 33, 33 |
| 9 | 33, 34, 35, 35 | 34, 34, 35 |
| 12 | **31, 31**, 32, 32 | 32, 34 |

The two at PL31 have 4 of 12 segments at 31 and a mean of 30.33, and both are one connected flyer. Opened as a graph they show 30 at most, but moves of 31 blocks do
happen in the 80 cases.

Then 1.2 million steps, plain: ring of 12 PL32 twice (mean 30.67 and 31.67), 15 PL35 (one build), 18 PL33 and 34. So 18 is not better than 12, and the rings with an odd
number of threes (9, 15) are the worst, from 8 builds in all.

The phases the other way round (100100100100, 001001001001, 010010010010, each pushed by the next), 1 million steps: ring of 6 PL34, 36, 36, 36, ring of 12 PL35, 36, 36, 37, 38.
The normal ring of 12 next to it: 32, 32, 34, 34. So over all rounds that ring gave PL31 in 2 of 10 builds.
- Phases an odd number of ticks apart (`halving.py` never makes them): six segments, one per phase, all with the same one or two arrows, 145 patterns, 20,000 steps:
  39 built. The lightest with an odd step is PL27. With even steps only, push 2 from 2 later and pull 2 from 4 later (the arrows of the record) is the best, PL19.
  With even steps those six segments are two separate rings of three.

## 9rt mmmwww (record PL35)
- `halving.py` from the record, TARGET=34, 13 minutes: 961 graphs, only 29 could be built; best 38, 38, 38, 38, 37, 35.
- `swap_arrows.py` (output in `swap_arrows_9rt.txt`): the record's graph with other arrows into one segment. 152 of 1,320 can be built, most with an arrow from the segment that
  moves 2 ticks later. With one arrow it is always a push. Seen in one graph only: which arrows work also depends on the other segments, as they carry pistons.
- `patterns.py` makes graphs from those arrows: nine segments, one per phase, all with the same arrows, or random mixes. Planning takes 20 to 40 s with nine segments.
- The same 100,000 steps for each: **ring of nine, each pushed 6 by the one 2 ticks later (`ring9_9rt.t`): PL38, mean 36.4**; the record's graph PL39, mean 38.0; the best random
  mix PL44; push 4 from 2 later and 2 from 4 later PL46; push 2 and 4 PL55.
- Long builds of that ring: 800,000 steps PL35 in 6 of 8 (mean 34.2 to 34.8), PL36 in 2; 4 million steps PL35 twice, one with only two segments at 35 and mean 33.67
  (`near/nine_segments_9rt`). Then 3 million steps, 4 builds: PL35, with 2, 2, 3 and 4 segments at 35
  (mean 33.89 to 34.22). So it equals the record and PL34 looks possible, but 14 long builds did not reach it.
- The explorer from the two nearest ones: PL35, two segments at 35, mean 33.56 at best (`near/nine_segments_9rt_one_pull`: one move of one segment is a pull). It was given 12
  minutes and took 49 and 46: it looks at the clock only after a fixed amount of work (one meeting of its builders), and a plan takes 20 to 40 s here. Fixed since (branch fix-slow-tests): the command now stops 5 s after its time at the latest.
  On this graph one planning call of a changed graph took more than 100 s, so those explorer runs tried only a few changes and say little.
- Planning is many times faster since 2026-12-24 (branch explore-large-graphs), with the same pistons: all arrows of this graph take 47 CPU-seconds, about 6 s; before
  it was not done after 280 s. A change now takes 7 to 12 s, about 40 a minute with 8 builders. 10 minutes from `near/nine_segments_9rt` (seed 1), some 400 changes by that
  rate: PL35, two segments at 35, mean 33.67, found after 11 s and nothing lighter after that.

## Next
- mmwmmw: 10 own blocks per segment in place of 11, or 4 rides without more glue. 3 bps at PL10 with 14 to 18 segments.
