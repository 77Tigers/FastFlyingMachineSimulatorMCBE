# What to do next with a flyer or a graph: one score (2026-12-25, evening)

Agreed with the user (discussion from 20:10 on). The question: there are graphs and flyers, more or less finished, and some computer time. What next?

**The score of an option** is the push limit z at which one could not decide between a finished flyer with z and going on with it: what one expects to gain below z is just what the work costs, `E[max(0, z - PL afterwards)] = cost`. ('Pandora's problem', Weitzman 1979: always taking the option with the lowest z
is the best that one can do if the chances are right and the options have nothing to do with each other.) One number for flyers, graphs and lego, for any speed, with no goal in it. Results count as whole push limits. The only setting is the price of time, in PL per hour.

**The chances:** every block that is too heavy goes away with its own chance, `1 - exp(-rate x work)`. So a PL of g is reached with the product over all blocks above g. The rate is not known: it is learned from what has happened, first to this flyer, then to others of its graph, then to all graphs. Work without
success lowers it for the flyer and a little for its relatives. (Checked before: `../joined_engines_20261225/block_chances.py`.)

**Lego:** a gap and a plug have a score only together. A connection costs: a new partner, a fixed price if it has to reach back at all, a little per block. A plug far back is worth much, as it can serve everything ahead of it; one far ahead hardly anything. A plug is worth what the best score gains by having it.

**Success** is a lower PL in the same time against the old ways, over many races at several speeds, on graphs that nothing was chosen with. `record.py` writes down what building and polishing do to many flyers; `race.py` replays races from that.

Out of bounds: pieces cut from bank flyers (the user's veto). The bank graphs in `record.py` are only a track to race on.
"""

**Later, from the user (20:50):** pieces of any size with the same rules, also a chain at the end or one segment. Power as a third kind of connection beside pushes and pulls (a piston needs power at a tick, a segment can give it): it hardly reaches, so pieces have to know their blocks for that. Steps
with pieces only change what is around the connection: a way to very large graphs.

## First results (21:15 to 21:35)

- **A made-up world** where the chances are as assumed (`out/fake`, 20 graphs, 32 races of 600 s): 0.59 +- 0.15 PL lighter than the factory with `worth` after 75 s, 0.50 +- 0.14 after 150 s, 0.2 after 300 s, equal at 600 s, when all are at the floor. The price of time (1, 5 or 20 PL per hour) hardly matters.
- **Real recordings, first track** (`steps.jsonl`, 16 graphs, builds of 40,000 steps per 10 segments, polishing 4, 12, 36 s): no difference after 200 s, a little behind before (0.2 PL). The track was too easy: only building, never polishing, was as good as anything. Second track: rough builds (2,000 steps), polishing 1, 3, 9, 27 s, 19 graphs (`rough.jsonl`).
- **How much builds differ** (`spread.py`, 50 graphs, 698 builds): sd 0.43 PL within a graph. 1 PL away from a build that was seen comes about a tenth as often as just like it; with that the chance of a new best is right (said 4 and 6 %, came 6 and 3 % after 3 and 6 builds). Before, the score thought that nothing
  lighter than what was seen could come: wrong, as the pulling flyer showed (12, 13, 13, 14 and then 11).
- **Miracles** (`trace.py`, one race step by step): with one chance for every block however deep, a PL12 flyer at 3 bps was worth 8.2, and graphs whose flyers were all stuck only counted as slow. Now every graph has a second unknown beside its rate: **a floor**, a PL that none of its flyers gets below, learned in
  the same way from all its flyers. First track after that, 48 races, against the factory with `worth`: +0.08 +- 0.07 after 25 s, 0.02 +- 0.06, 0.00, -0.02 +- 0.02 after 200 s with 5 PL per hour (before: +0.34, +0.28, +0.22, -0.03). 1 PL per hour is too low a price: it thinks too long about long shots (+0.27 at 100 s).

## Second track: a small win (22:15)

`track2.jsonl`: 19 graphs from 2.5 to 3.75 bps, 220 flyers from rough builds (2,000 steps per 10 segments), each polished for 1, 3, 9 and 27 s. 96 races of 150 s, the chances learned from the other speeds only. Against the factory with `worth`, in PL:

| | 19 s | 38 s | 75 s | 150 s |
| --- | --- | --- | --- | --- |
| only build | +0.71 +- 0.09 | +0.84 | +0.85 | +0.86 +- 0.11 |
| factory, PL then all | -0.04 | -0.03 | -0.02 | -0.03 +- 0.02 |
| score, 5 PL per hour | -0.02 +- 0.06 | -0.03 +- 0.04 | -0.03 +- 0.03 | **-0.16 +- 0.04** |
| score, 20 PL per hour | -0.07 +- 0.06 | -0.06 +- 0.03 | -0.02 +- 0.03 | **-0.16 +- 0.04** |

Nearly all of it at 3.75 bps, where long polishing pays; at the other speeds a draw, never worse at the end. With one to four graphs every sensible way finds the same PL within a minute or two, so choosing better is not what holds things up there; better options are. It should count when there are hundreds of
graphs and most are bad, as with lego: `campaign.py`. 20 PL per hour is a good price of time.

## Hundreds of graphs at once: `campaign.py` (22:25)

All graphs with one connection that `lego.py` makes from some engines, and the engines themselves, against each other and against polishing every flyer so far. For a graph that was never built the estimate counts, with its usual error (508 graphs: 0 PL too low in 18 %, 1 in 35 %, 2 in 22 %, 3 in 10 %, too high in
9 %), and every family learns its own error while it goes on. First run, 704 graphs of two engines, 4 minutes: 40 flyers of 12 graphs, half of them of the engines themselves; best `15 15 15 14 14 13` (6 segments, worth 14.53).

## What counts is below the best flyer (23:20 to 00:30)

- **The first long campaign failed** (3,008 graphs of four engines, 45 minutes): 2,051 of 2,260 steps were 4 s of polishing for the same stuck flyers, 14 graphs were tried. The score took 'certainly PL15 again' for worth 15.02, but another PL15 is worth nothing when there is one. So the score is now **the PL per second that an
  option is expected to gain below the best flyer so far**. No price of time any more. In the races as good as before (-0.15 +- 0.03 after 150 s).
- It then expected 20 PL per hour from building the same engines on and on. Now a build that is not below the lightest of its graph says a little for a floor there, and graphs learn from each other: if M graphs were tried well and none got below the best PL, the chance that the next one can is about 1 in M + 2.
- **After that, 55 minutes: 149 graphs, 15 of them at PL15**, 130 at PL16. No PL14. Best: the engine of eight segments 14.31 (`15 15 14 14 13 13 13 10`), `eight gives eight: 5 for 2>4, 4 ticks` 14.44 (`15 15 14 14 14 14 13 ..`, 16 segments, 64 flyers).

## 2026-12-26, 12:30 to 14:00: the score becomes part of the project

The user: this score is the core of future searches, no throwaway script, and the one main metric. It is now `tools/next_step.py`, the search that uses it `tools/breed.py`, graphs and designs `tools/graphs.py`, the test `tests/test_next_step.py`. `chances.py` here is the old engine, kept for `race.py` and `campaign.py`.

- **The old engine was worse than a constant** at guessing whether a long build gets a PL below the short ones (0.729 bits against 0.617 for always the same chance): it followed blocks one by one. Now a graph has a *level* (PL with a fraction, normal distribution), and that is all.
- **A trap: long builds look worse than they are.** Graphs get a long build because they were lucky with a short one. A curve through all builds said 0.45 PL from 12,000 to 324,000 steps at every speed; four graphs built on purpose (`short_or_long.py`, each 54 builds of 12,000 steps, 18 of 36,000, 2 of 324,000: the same work) went down by 0.25 at 3 bps, 0.8 and 1.0 at 3.33, 1.75 at 3.57.
  Learned in order, every build from those before it, and with a middle of its own for every number of steps that graphs begin with (long first builds are of other graphs), it gives 0.3, 0.6 and 1.1 and the loss goes **from 0.461 to 0.353 bits** (constant 0.598), on graphs that were left out: said 0.21 came 0.16, 0.62 and 0.51, 0.86 and 0.91.
- With the same work one long build is as good as many short ones at 3 bps and better at 3.33 and 3.57 (lightest of 54 short ones 14.80 and 19.75, of two long ones 14.00 and 18.88).
- Going on from a short flyer (`build --from`) is no better than from nothing with the same work: 18 graphs, 10.50 against 10.61, 14.68 against 14.47, 19.59 against 19.26. So the search has no such step.
- Lucky builds are not more frequent than a normal distribution says (2 to 3% beyond two spreads, 0 to 0.25% beyond three).
- **Is the fraction against large flyers?** (the user: two copies of a flyer should count the same.) A little, yes: at the same chance a larger flyer gets the next PL more often (weight of the size +0.41 and +0.32 in the two halves, 2.6 standard errors better). `size_bias.py`: the number at the PL still says more (0.344) than only the PL (0.413), a share of all segments (0.380) or of the heavy ones
  (0.384), or softer fractions (0.348 to 0.363). Weights alone cannot give a finer number than the PL that is the same for two copies and that light segments do not change: 15 14 is worth the same as two of it, 15 15 14 14, and that the same as 15 15 14, so 15 14 and 15 15 14 would be equal.
- **Does it matter where the heavy segments are?** (the user: of course it does.) `where_heavy.py`: separate groups of them, way from the root, partners, room of the neighbours: none helps, their weights have another sign in each half. So these simple descriptions are not it; open.
- **Size is never a penalty** (the user): seconds count as those of 20 segments, no largest design, an effect of the size only ever for large flyers. **No limits without a reason**: steps, splits, pushes per segment, reach of a pull and number of changes had one, now everything can come, just rarely.
- `make_believe.py` plays a search in a made-up world in seconds. What wins there has to win with real builds.

### The score promised too much (2026-12-26, evening)
At 3.57 bps the search built one graph 139 times with 12,000 steps. `replay.py` gives the score the builds of an old search and asks what it would do, and compares what it promised with what came: 107 short repeats, 4.22 PL promised, 0 came.
- Builds go wrong to the heavy side: at N5 they spread 2.3 to 2.7 times as far that way (N4 1.5 to 1.9, N3 1.0). One number for both sides made the luck 0.5 to 0.62, really it is 0.33 to the lighter side. Now there is `wrong`, and chance and gain use both halves (fewer than half of the builds end on the light side). Loss on 972 left-out longer builds 0.790 -> 0.780 bits (constant 0.986), gains are right in every class.
- The test asked for a level <= PL - 1, but 20.00 is PL21 with one segment too many, and that comes very often. It asks for "lighter than the lightest short one" now, and compares the gain too, as that is what the score uses.
- Tried: a fraction without lumps, PL - c / (n + c - 1), as one block is 0.5 near 20.0 and 0.01 near 20.9. c = 1 (as it is), 3, 8, 20: loss 0.780, 0.782, 0.838, 0.875. So the level stays.
- From the first 50 builds the luck is still learned too large (0.42 to 0.59, 0.26 at the end).
- A new graph took 17 to 50 s of thinking in those searches, 2 to 5 s on a quiet computer: too many threads. So the price of children and designs was wrong.

### Going through the plan for a faster builder (2026-12-26, evening)
**One builder per flyer instead of crews of 8** (`crew.py`, `--builders 1`): all steps for one flyer, no waiting, no messages, no merging. 63 builds of 12,000 steps took 108 s instead of 125 s: only 1.16 times as fast, as the 16 threads have 8 cores, and while one waits its neighbour is faster. (The times of the runs with 60,000 steps say nothing, other things ran beside them.) Quality at 60,000 steps: median level +0.19 +- 0.10, bad at N3 and with more than 40 segments, the same at N4 and N5. But the test was not fair: a builder with number 0 to 3 (of 8) begins with symmetric flyers, and with seeds 1 to 4 nearly all lone builders were of that kind. `lone.py` splits them.

**Where the time of one thread goes** (20 to 40 segments): where blocks may go 11 to 21%, what glue there costs 25%, the cheapest place 18 to 24%, putting it there 14 to 17%, weighing 13%, taking out 3%. So even free places would make it only 2.6 times as fast: more than that has to come from fewer steps for the same flyer.
- Weighing after a piston only counts the columns again that changed (`weights_from`); the flyers are the same bit by bit.
- Looking for a place only 1 to 4 new blocks away at first instead of 6: 1.1 to 1.5 times as fast, and heavier flyers. Not worth it.

**Most changes change nothing.** 12 graphs, by how many pistons were taken out and put back, in the last third of a build: with 1 out 94% come to something and 5% have other weights afterwards; with 4 out 53% and 16%. The cheapest place for a piston is where it was.

**A lone builder is worse, also when the test is fair** (`lone.py`, 12 graphs, 20,000 steps): +0.28 +- 0.28 for the symmetric kind, +0.35 +- 0.23 for the other. What it lacks is the choice between starts: at N3 and from 34 segments on some builds go very wrong.

**No gain** (`setting.py`, `melt.py`, same steps): the first piston may not go back to its place (0.00 +- 0.08); melting 2 to 5 segments of a finished flyer (+0.27 to +0.53 against a new build, just going on +0.27); start heat 0.05 to 0.35, more steps for the first or the last rounds (all within 0.05); a longer first layout (+0.18 to +0.37).

### The fate of a flyer is settled early
- `early.py`: the order of the builds of one graph after round 3 of 8 goes with that at the end by 0.56, and that stays so until round 7. Stopping all but the lightest then is about as good as the same steps for whole builds.
- `fate.py`: 192 flyers of 12 graphs, stopped after round 3, each went on 3 times with other luck. 76% of the differences in the end weight are settled then: 32% at N3, 72% at N4, 83% at N5. Which segments get the weight is not (4, 12, 26%): a flyer has a surplus that is passed around (`checks.py`). The weight then explains 62% of what is settled.
- `topology.py`: 19 functions of the flyer at round 3. Best beyond the weight is **lean**: how many blocks a segment is ahead of the one that pushes it, or behind the one that pulls it, in the mean over a cycle and all moves. It needs no start of the clock. With it the prediction on other graphs goes from 0.73 to 0.81, and length says nothing any more. About 2.3 at all speeds, 2.7 for the lightest at N5.
- It is a cause: layouts that begin with it (least squares over all pistons) end lighter with the same steps: -0.24 +- 0.09 and -0.16 +- 0.10 on two lots of graphs that were not used before, -0.92 +- 0.35 with 34 to 77 segments (10 graphs at N3 and N5, 3 builds each; at N3 mixed). Length was only a sign: making the first layout longer did not help.
- `spread.py`: only the pistons of the lightest of 6 flyers stay, as points, and the builder makes all blocks anew: +0.25 +- 0.12 above that flyer, 3 times as far apart +0.27, shuffled places +0.73, from nothing +0.52 +- 0.10. So the arrangement makes much of it, its size nothing.
- `machine.py`: a state machine of one graph of 15 segments (40 flyers, 4 moments, 8 ends each; flyers with the same future are one state): a ladder of chances, no web. `machine.png`.
- `differ.py`: one direction in which flyers of a graph differ goes with the end (18% of the differences, 0.67: short and wide against long and slim), at least five do not (0.01 to 0.11).

### What makes flyers different, not better (2026-12-26, night)
Research, no tuning (the user). In four steps; "weight" is log of the sum of 1.6^load, only to look at.

**1. Against the ideal of the estimate** (`ideal.py`, `folded.py`, 192 flyers): is lean how close a flyer comes to what the estimate assumes? No. The ideal has a lean of 1.6 to 1.8, real ones 2.3, and those further away end lighter. Lean is **how little segments are folded**: it goes by 0.99 with "the pistons at its front are ahead of those at its back" (`straight`). Pistons carried and power are as estimated; what is too much is all glue (1.1 to 1.7 per segment after round 3, about 0 at the end). 0.87 of that glue is explained by reaching sideways and by being longer than needed, and the estimate charges for neither.
- `Estimate::expected` has the mean load in it. See below: that is all right for a prediction that nothing is chosen by.

**2. Choices** (`finished.py`, `choices.py`, 600 finished flyers of 6 graphs, `choices.png`): of 23 functions about 13 say nothing about the end (0.06 or less): left or right handed, who touches strangers, winding, how round or drawn out, crossings, .. All are sliding scales, no two kinds. Some help one graph and hurt another, beyond luck: handed (N3 -0.17 and -0.28, N5 +0.22 and +0.25), strangers that touch (one N5 graph +0.39), pulls apart from pushes (N4 -0.15, N5 +0.24). Shape is chosen after round 3 (0.56 to 0.86 with the end), who touches whom is not (0.15 to 0.2). No two flyers share an arrangement (nearest 1.4 blocks, typical 2.3).

**3. The hidden part** (`hidden.py`, `futures.py`, `lightest_so_far.py`; one N4 graph, 48 flyers, 8 futures at each of 4 moments): settled 25, 41, 49, 66% after rounds 1, 2, 3, 5. Part of what looked hidden is simple: a build hands in the lightest flyer that it saw, not the last one. That one predicts 0.47, 0.66, 0.73 after rounds 2, 3, 5, the flyer of the moment 0.40, 0.58, 0.42. After round 1 neither says anything. None of the 23 functions adds more than the best of 23 would by luck.

**4. Pictures:** `machine_n4.png` (states by their future), `better_and_different.png` (how good against what shape).

**Where exactly does the future change?** (the user; `follow.py`, `follow.png`: 4 builds of that N4 graph, stopped every half round from 1 to 5, 16 futures each.) Mostly nowhere: 30 of 32 half rounds change it by less than 3 errors, real changes are about 0.09 per half round. The largest one (build 23, 3.5 to 4.0, +0.3 heavier) was looked at again in 8 parts with 24 futures each: no single part does it (at most +0.14 +- 0.11), it slides, while 3 to 12 of 80 pistons move per part and the lightest flyer so far stays the same. So a state is no room with a door but a place on a slope. The builds were picked because their futures seemed to change much in `machine_n4.jsonl`; most of that was luck of 8 futures. One graph only.
- `machine_n5.jsonl` is not complete (stopped after about 130 of 1536 builds to make room for this).

**Beginning at different ends of a neutral choice** (`diverse.py`, 12 graphs, 768 builds of 12,000 steps, 4 ways): of 8 first layouts build 1 takes the most compact, build 2 the next, .. (`drawn`), or the same by `handed`. Best of 8 builds against any of the 8 layouts: drawn -0.01 +- 0.07, handed +0.06 +- 0.07, the usual best of 3 by the formula +0.04 +- 0.06. **But this did not test diversity**: the shape at the start says nothing about that at the end (+0.06, +0.04, luck 0.07), and the flyers were not more different.
- `shape_lost.py`, where it gets lost (correlation of the rank with the shape): chosen layout 0.82 / 0.83, after the 50 hops 0.25 / 0.43, after round 1 0.00 / 0.21. So the shape is made after the layout, and in place by round 3 (0.56 to 0.86 with the end).
- By the way: choosing the best of 3 layouts by the formula is no better than taking any (a build -0.04 +- 0.05).
- The mean load in `Estimate::expected` is only for the page ("usual"); `breed.py` uses the loads themselves. The estimate does charge for the length that it thinks is needed, not for what real ones are longer.

**Places or connections?** (`spread.py`, 12 graphs, 4 seeds, 12,000 steps, layouts with lean): pistons of a light flyer stay in their places as points: +0.54 +- 0.11 above that flyer; the same places, but which piston makes which moves and the blocks around it all new: +0.50 +- 0.10; the same connections with the places shuffled: +1.06 +- 0.18; from nothing +0.64 +- 0.15. So connections follow from places, not the other way round. Places alone are hardly better than nothing here (with more steps and without lean it was +0.25 against +0.52).

**Do the neutral choices tell the state?** 600 finished flyers, the end from round 3, left out: weight 0.41, the 14 neutral ones 0.16, both 0.36 (mean of 6 graphs; the 8 most alike instead of a line: 0.38, 0.10, 0.25). One N5 graph is an exception (0.53). So no.

**Does it pay to go on with different flyers?** (`keep_different.py`, 24 up to round 3, 8 of them to the end, drawn from the 600): lightest at the end against any 8: the most different +0.03 +- 0.02, the most alike 0.00 +- 0.02, the lightest -0.07 +- 0.04. Different in these 23 numbers does not help.

**Which squeezer moves most?** (`slide.py`, 48 builds; round 1 is loose and not counted): `replace` 85% of the placements and 87 to 92% of the sliding, `share` 10% and 6 to 12%, `glue` 4% and 1%. Per placement the first two are the same. Sliding per placement falls to a third after round 3 (2.1, 0.64, 0.77 per 1000).

**The mean in `expected`** (508 graphs, speeds left out): error 1.51 PL with it, 1.54 with the mean extra length only, 1.55 with the heaviest partner of the heavy ones instead, 1.59 with the heaviest only. It is a fit and the best of these. Where it goes wrong: a graph gets a lower number by adding light segments that do nothing (17 segments of 14 and 17 of 5 more: 2 PL). Fine to show, not to choose by.

### Discrete choices (2026-12-26, late)
**A loop of 5 that pushes 3 times at 3 bps, built 400 times** (`small.py`, `shapes.py`, `colouring.py`; the user's example):
- 95% end at PL14 or 15 with nearly the same weight, no two flyers are the same. 58 shapes of joints (3 pistons, up to moving, turning, mirroring) came up, 5 of them make 88% of the light ones. The shape of a joint depends on the one before it: 0.06 bits more than luck of 2.85, 0.12 for flyers with 5 times the steps (luck +- 0.01). So there is something like colouring, but weak: all shapes are about equally good.
- **4.5% are stuck** (PL17 to 40). With 5 times the steps the same 6 of 200 seeds are, so no amount of work gets them out. They are known by one number: the largest step round the middle, seen from the front (good 1.36 to 1.68, stuck 1.9 to 3.1, no overlap): the ring is flat or has fallen in on itself. This is a wall, not a slope.

**Loops in large flyers** (`rings.py`): they are not stuck, nearly all go round once. How unusual joints are says nothing beside the weight (`surprise.py`, +0.02).

**Which way round** (`ways_round.py`): two loops of a graph go the same way round or against each other; the mirror image has the same answer. Some pairs are forced, most are free. The answer stays from round 3 to the end about half the way from luck to always. For most pairs it does not matter; for those at a hub it does, and that came again with 200 fresh builds of the two graphs (N4 -0.44 -> -0.26, 3.9 errors; N5 -0.49 -> -0.45, 3.1 errors).

**What it means at N4: the hub is inside the ring of its partners** (`inside.py`, `inside_all.py`): inside after round 3 ends lighter, 200 fresh builds -0.23 (5.1 errors), beside the weight -0.19 (4.5); in the diversity builds -0.29 +- 0.07 over the 3 graphs with a hub. Not at N5: 0.00 +- 0.07 over 4 graphs, where the ring has 5 and the hub is inside in only a quarter.

**It is a cause** (`arms.py`, the 3 graphs at N4 with a hub, 60 seeds each, three times the same build): changes forbidden that bring the hub out against those that bring it in: -0.21 +- 0.04. Against the builder as it is: in -0.01 +- 0.04, out +0.20 +- 0.04. The builder has it inside at the end in 73% by itself, so forcing it gives nothing.
- `order_round.py`: it is not that the partners stand round the hub in the right order, that is something else. `surrounded.py`: a hub is always between its own partners, so that does not tell flyers apart either.
- `left_right.py` (300 flyers per graph): prediction of the end at N4 from the weight 0.43, with the hub 0.48, with all 43 left/right answers 0.43. At N5 0.81, 0.80, 0.81. So the hub is a part of what was hidden at N4, a small one.

**Why rings get stuck** (`stuck.py`): in a ring of pushes the segments reach back exactly as much as forward, the sum is 0. Good rings share that (-2 to +1.7 blocks per segment), in stuck ones one or two segments do nearly all of it (-4 to -10). To get out several segments would have to move at once, and no squeezer does that.
- **Case study** (`case.py`): the ring, one of its moves a pull by a chain of one segment, which any of the 5 can push. Which one pushes it decides where the chain goes: inside the ring in 89 to 98% (of those rings that go round evenly) for two of them, outside in 88 to 92% for two others; the fifth gives rings that are uneven anyway. The side matters little (0.1 to 0.2). Uneven rings are not stuck here: a pull closes the ring more easily.
- **Beginning as points**, as flyers from 10 segments on do, shares the reach evenly from the start. Lone builders, the same steps: ring of 5 stuck 18 -> 0 of 400, PL14 5% -> 19%; 71 other graphs of 3 to 9 segments (`small_start.py`) heaviest of 12 -1.44 +- 0.40, middle -0.14 +- 0.07, lowest PL +6 +- 2%; 3 and 4 segments are a little worse (+0.14, +0.20). **With crews of 8 it is hardly anything** (63 graphs, 40,000 steps, middle -0.02 +- 0.03; from 6 segments on about -0.1, below a little worse): a crew throws stuck flyers away. So the builder was not changed.

### Case studies (2026-12-27, night)
**1. The stuck ring of 5: two habits of the builder, no wall of geometry.** This corrects "Why rings get stuck" above: the uneven reach is there, but it is what comes out, not the cause.
- `symmetric.py`: about half of the stuck flyers have to stay their own mirror image, and a ring that is that is flat. Allowed to be anything they get free in 94 to 100%.
- The others (`escape.py`, 15 flyers, 4 tries, 4,000 steps): 0% get free, whether by the usual steps, by moving groups of segments (`slide` in the test builder) or by building up to 3 of the 5 segments anew. In all of them every segment is moved by 2 pistons in turns and 1 alone, in all good ones by 3 in turns. Builders with an odd number have `alike`: a joint that is made anew copies how the others share out their moves, so one joint at a time always goes back. A builder without that gets **100%** free with the same steps.
- `alike` asked anew every time instead of fixed per builder: ring of 5 stuck 9 -> 0 of 400 (not counting symmetric ones), PL14 21 -> 29. With crews of 8 on 63 small graphs +0.03 +- 0.04, large graphs (15, 4 builds) +0.01 +- 0.11: no difference, as there others share the flyer.
- `turning.py`: stuck rings are no pentagrams. `splits.py`: in a large N4 flyer nearly every joint is shared out in the only usual way (95% the same from round 3 on), so nothing is hidden there.

**2. Stiffness** (the user's: what a move costs after everything had a chance to follow). `wander.py`, 200 flyers of two graphs from round 3 to the end: soft things wander. Hub 0.6 blocks sideways, other segments on loops 0.5 to 1.1, free ends of chains 1.0 to 2.3. Partners on a chain go together (0.54 and 0.60), those on loops less (0.32 and 0.33).
- Moving a whole chain about its joint, with a turn or a mirror, and then a while to repair (`SWING`): 3 to 12% of the tries are taken, 15 pistons at once instead of 1.4. **Flyers do not get lighter**: +0.03 +- 0.05 and +0.05 +- 0.05 (15 graphs, 5 builds, two amounts).
- Why: what is soft is light. At N4 the free ends are at the PL in 0 to 6% of the flyers, segment 8 of the hub's ring in 89%, the hub in 54%.

**3. Shrinking a graph** (`shrink.py`: ends of chains taken off one by one, what they pulled is pushed instead, 50 to 60 builds each): N5 from 24 to 18 segments the spread stays (0.73, 0.65, 0.64, 0.71), so it comes from the part with the loops. Without the chains flyers get heavier (26.8 -> 28.9 with 16 segments; N4 21.7 -> 24.0 with 9). The core of the N4 graph has 9 segments and a spread of 0.69, more than the whole (0.36).

**Dead ends** (`dead_ends.py`): segments that move nobody. In that N4 graph one hangs on segment 8, the heaviest: without it 21.74 -> 21.12, PL16 in 15 of 24 builds instead of 1. But not in general: 69% of our 703 N4 graphs have some, and without all of them 8 other graphs are no lighter (+0.02 +- 0.24, three of four at N4 heavier). They have more power blocks than they need for themselves (3.9 of 2), so they may carry power for others. Where one hangs seems to matter; not tested further.

**The usual PL** (`Estimate::expected`) has no mean load any more: 1.04 times the mean of the two heaviest partners + 0.93. Error 1.55 PL (1.51 with the mean, 1.59 with the heaviest only); light segments elsewhere do not change it.

### The size of a change (2026-12-27; the user's question answered with `anew.py`)
How many neighbouring segments must be made anew at once before a flyer becomes another one and does not fall back? k segments out and in again, then 3,000 to 4,000 placements that only take what is no heavier. Lone builders, `alike` fresh.
Three lightest of 20 builds (core: four of 24) and as many heaviest. *Light at the end* = nearer to the light ones than to the heavy ones.

| graph | k = 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 9 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| core N4, 9 segments, from light | 100% | 95% | 78% | 58% | 22% | 0% | 2% | 0% | 0% |
| the same, from heavy | 15% | 10% | 15% | 13% | 5% | 0% | 0% | 0% | 0% |
| N3, 13 segments, from light | 100% | 97% | 87% | 67% | 80% | 37% | 30% | 10% | 3% |
| the same, from heavy | 37% | 33% | 33% | 13% | 17% | 7% | 10% | 3% | 0% |
| N2, 7 segments, from light | 100% | 93% | 37% | 10% | 0% | 0% | 0% | 0% | |
| the same, from heavy | 27% | 33% | 23% | 7% | 3% | 0% | 0% | 0% | |

- **A light flyer survives until about a third of it is made anew** (half the time: 3 of 9, 4 to 5 of 13, not quite 2 of 7). So a small light part does not make the rest light: about two thirds have to be right together.
- **From a heavy flyer no big change is better than small ones.** 0 to 2 segments do best, from 3 or 4 on it gets worse. With some heat (`HOT=0.15`) the same. So these are no deep valleys that a big move jumps out of, and big moves in the stiff part are not worth building at these sizes.
- Not tested: joints of flyer B copied into flyer A. Here the kept part is B and the rest is new. Few flyers per graph, tries of one flyer are not independent.
- In the core most is lost with segments 0, 2, 7 anew (+2.2 weight), least with the chain 4, 5, 6 (+0.5).
- First runs mixed up k with the seed: odd seeds have the habit `alike`, so odd k looked stuck. `habit.py`, 6,000 placements without heat on finished flyers: N3 weight -0.35 without the habit, -0.31 fresh, -0.17 always (PL -0.27, -0.27, 0.00); the core and N2 no difference beyond the error.

**Swing with one team of 4 instead of two**: +0.03 +- 0.08 (15 graphs, 5 builds). So it is not the second team that hides a gain.

### Why don't big changes help? (2026-12-27, asked by the user; plan written before the data)
The first runs gave a big change a quick, cold repair (4,000 placements; a whole build has 20,000 to 40,000 with heat), so they cannot say that big changes do not help. Theories and what each predicts:
1. **Suitcase**: many small faults that block each other. Heavy flyers are a bit heavier everywhere; which part is made anew does not matter much; slow cooling helps, more steps help slowly; memory fades gradually with heat and with the size of the change.
2. **One bad region**: the excess sits in a few segments; for a heavy flyer one particular part, made anew slowly, brings most of the gain, again when repeated.
3. **Bad frame**: a part made anew slowly inside the old rest gets no lighter than it was; only making nearly everything anew helps, and then the old weight is forgotten.
4. (nothing to explain) **Only the time counts**: a big change is as good as a new build with the same number of steps.
Measured: *memory* = slope of the weight at the end against the weight at the start, over ALL builds of a graph and not only the heaviest and lightest (picking those makes heavy ones look better the second time by luck alone). 1 = falls back, 0 = forgotten. *Gain* = mean change. Always beside a new build with the same number of steps.
**The ring test** (idea from the user's side chat; predictions before the data): one place is loosened (heat), and only what lies at most r joints from it may move, r = 0, 1, 2.. up to all. The same number of placements that count for each; those that would move a nailed piston are given back. (The first `frozen` runs did not give them back: a flaw, they had less real search.)
- Suitcase: the gain grows with r until about the whole flyer may move. Local fault: r = 1 already gives the full gain. This also settles cause or side effect of moved joints, as how many may move is set by hand.
**Turns** (written before the data): the gain grows with r in proportion, which many small faults that have nothing to do with each other would give as well. So: the same number of placements, cut into turns, each with its own heating and cooling at another random place, against turns in which everything may move. As good: faults are local and independent. Worse: the parts have to move together.
**Answer: see [why_big/REPORT.md](why_big/REPORT.md).** With heat and time a big change ends as light as only heating, never lighter; it first makes a debt that takes about a new build to pay. Rebuilt with the rest nailed down nothing gets lighter; the gain grows with the share of the flyer that may move (3 graphs); small parts in turns are worse than everything at once (+0.30 +- 0.09). One bad part: only a weak trace (0.15 against 0.55 luck). This corrects "The size of a change" above, where the repair was short and cold.

**The habit `alike`**: never (58 small graphs, crews of 8, 6 builds) -0.01 +- 0.04, heaviest -0.13 +- 0.07, lowest PL +5 +- 3%; decided fresh each time -0.02 +- 0.05. So it can go altogether. Large graphs (15, crews of 8, 5 builds): level -0.11 +- 0.10. **Removed from the builder** with `mates.rs`.
