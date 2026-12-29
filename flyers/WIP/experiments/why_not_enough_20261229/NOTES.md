# Why is a graph not enough? Notes of the night of 2026-12-29
Plan: [PLAN.md](PLAN.md). What came out as a story: REPORT.md. Everything that was tried is in here, also what failed.

**Prediction, written down before the first test:** what is missing is not the rough places of the pistons, but who makes which move with which piston, and where that piston sits.

**Graphs.** `tune`: 7 of the bank and 9 random ones of the database; `held`: 10 of the bank and 15 random ones, never tuned on ([compare.py](compare.py), [sample.py](sample.py)). All have 10 segments or more, as only those start from a layout of points.
The test builder is the branch `night-hints` (variables in `build/points.rs`).

## 1. What the first layout knows
A build of a large flyer begins with a formula: every piston is a point, and the formula says how heavy the segments get. `hinted` gives it something of the good flyer: `choice` (which piston makes which moves), `spot` (also
what kind of piston it is: how far its block is, and which segments hold it), `place` (also where it is).

What the formula says (middle of 3 layouts, [scores.py](scores.py)):

| graph | own layout | knows the choice | knows the kind | the good flyer itself |
|---|---|---|---|---|
| ring13, PL18 at 3.08 bps | **38.0** | 22.5 (with rule below) | 22.3 | 24.4 |
| nineteen, PL10 at 3 bps | 20.5 | 20.4 | 20.3 | 20.3 |
| twenty-one, PL14 at 3.33 bps | 24.2 | 23.8 | 23.8 | 23.9 |
| loop of 6 and chains, PL19 at 3.57 bps | 28.3 | 28.2 | 28.2 | 27.7 |
| loop of 9 and chain, PL27 at 3.89 bps | 32.8 | 32.7 | 32.7 | 34.6 |
| loop of 5 and chain, PL30 at 4 bps | 34.0 | 33.3 | 33.3 | 34.9 |
| branched 23, PL6 at 2.5 bps | 16.9 | 16.6 | 16.6 | 15.8 |

- **Ring13 is searched badly**: its own layouts score 38, the good flyer 24. The reason: the kind of every piston is drawn at random out of up to 354, and nearly all of those have to be held by three to five other segments. **In good flyers
  every piston is of the simplest kind**: of the 1844 pistons of 17 flyers of the bank 1839 are held by as few segments as possible (nearly always one). A rule "each block that holds it makes a kind so many times less likely" brings the score to 24.6.
- **For the others the formula cannot tell the good flyer from its own layouts**: it gives them the same score. There the first layout is not searched badly, it is judged blindly.

## 2. Simple kinds only: helps where there are many kinds
`SPOT=x`: a kind is x times less likely per block that has to hold it. 16 graphs, 10 seeds, half of the usual steps: -0.035 +- 0.086 over all, but ring13 -0.9 and the graph at 2.73 bps -1.0. Those have hundreds of kinds per piston, the others two.
**Held-out graphs** (25, 4 seeds): -0.18 +- 0.15; again it is the speeds with many kinds: 2.73 bps -1.50 and -2.63, two loops at 4 bps -1.75, 36 segments at 3.89 bps -0.50; all others together about 0. Built in: the first layout only takes the simplest kinds (`Builder::points`).
Only such kinds in the whole build (`FEW`, 3 of 4 turns): no further gain, 4% less time.

## 3. The hints: even with every piston in its place the builder does not get the flyer back
7 graphs of the bank, 8 seeds, half of the usual steps, level in the middle:

| graph | the good flyer | nothing | choice | and kind | and place | place +-1 | place +-2 | place +-4 | only places |
|---|---|---|---|---|---|---|---|---|---|
| ring13 | 17.00 | 19.75 | 18.71 | 18.00 | 18.00 | 18.00 | 17.77 | 18.00 | 20.25 |
| nineteen, 3 bps | 9.94 | 11.25 | 11.00 | 10.90 | 10.89 | 10.93 | 10.94 | 11.50 | 11.25 |
| twenty-one, 3.33 bps | 13.91 | 15.50 | 15.25 | 15.67 | 15.79 | 15.78 | 15.75 | 16.00 | 16.75 |
| loop of 6 and chains | 18.83 | 20.50 | 20.86 | 20.71 | 20.90 | 20.94 | 20.93 | 21.25 | 21.82 |
| loop of 9 and chain | 26.00 | 29.25 | 29.25 | 29.88 | 28.90 | 28.80 | 29.58 | 29.23 | 29.83 |
| loop of 5 and chain | 29.67 | 31.00 | 31.00 | 30.75 | 31.83 | 31.58 | 32.50 | 31.83 | 31.25 |
| branched 23 | 5.94 | 6.71 | 6.79 | 6.83 | 6.67 | 6.67 | 6.80 | 6.78 | 6.75 |

(`settle` chose the kinds again in this table, see 4.) **So the prediction was wrong**, except for ring13. Knowing who makes which move with which piston, and where that piston sits, is worth nothing on six of seven graphs.

## 4. What is worth something: the bones
`bones`: the good flyer without the glue that only connects. Its pistons, the glue that they stand beside and the power are there. Connected again it is the good flyer or nearly so **at once** (without changes to the loose flyer:
17.0, 9.9, 13.9, 19.5, 28.0, 29.7, 5.9), and it stays there. So finding the connections is not the problem; it is easy when the rest is right.
In between ([trace.py](trace.py), 4 seeds, end level): places + sides (the glue beside pistons), places + power, places + both:

| graph | good | nothing | place | + sides | + power | + both | bones |
|---|---|---|---|---|---|---|---|
| ring13 | 17.0 | 19.8 | 17.6 | 18.8 | 18.2 | 17.9 | 17.0 |
| nineteen | 9.9 | 11.2 | 10.9 | 11.0 | 11.2 | 10.8 | 9.9 |
| twenty-one | 13.9 | 15.7 | 15.8 | 15.8 | 15.3 | 15.3 | 13.9 |
| loop of 6 | 18.8 | 20.6 | 21.1 | 21.3 | 20.6 | 21.2 | 19.0 |
| loop of 9 | 26.0 | 29.0 | 29.4 | 30.4 | 28.8 | 29.1 | 26.8 |
| loop of 5 | 29.7 | 31.2 | 31.2 | 31.0 | 30.8 | 30.5 | 29.7 |
| branched | 5.9 | 6.8 | 6.6 | 6.7 | 6.0 | 6.0 | 5.9 |

"Both" is nearly the bones, but put in one after the other in random order 5 to 15% of the pistons end up a block or two off, and that alone loses most of it (settled at 24 instead of 15 on twenty-one). A good flyer is a lock where all pins have to be right.

## 5. Break and repair
Pistons that push, pull or are carried by k segments that hang together are taken out; then it goes on as usual from there (half of the usual steps, 6 seeds, 7 graphs). As light as before again: k = 1: 20 of 42, k = 2: 12, k = 4: 3, k = 8: 0
(when the pistons have to make the same moves again: 20, 9, 3, 1). **With 4 of about 18 segments out it is as heavy as a build from nothing, with 8 it is much heavier** (+1.9): filling a hole piston by piston is worse than a first layout of points.

## 6. Loosen it again: no
Take out the connections in the middle of a build, change the loose flyer, connect it again (`CYCLE`): 4 graphs, 4 seeds, no gain in any round. A loose flyer looks 1 to 2 lighter than it can be, and connecting it costs 4 to 8 at once.
Also no gain: four times the steps for the loose flyer (`LOOSE=4`: its level gets 1 to 3 lower, the end is the same).

## 7. A hole that is filled wrongly stays wrong, whatever the steps
Six graphs without ring13, 6 seeds; as light as in the bank again, of 36:

| steps (times the usual) | 1 segment out | 2 | 4 | from nothing |
|---|---|---|---|---|
| 0.5 | 16 | 10 | 3 | 0 |
| 2 | 19 | 9 | 6 | 1 |
| 4 | 16 | 12 | 6 | 2 |

**Eight times the steps mend no more flyers with one segment out.** So it is a wall and not a slope: it depends on how the hole is filled first, and no later change gets out of a wrong one. Which holes work differs from seed to seed (seed = which segment).
By the way three flyers came out lighter than the one that was broken: loop_of_9 at 3.89 bps with **PL26** instead of 27 (4 segments out, banked), and 28.83 and 29.00 instead of 29.67 on loop of 5 (still PL30).

## 8. Nested builds: no
`NEST=n/m`: n of 1000 turns take out everything around one heavy segment, work on that part alone for m placements with its own small heat, and only then look whether the flyer is lighter. 40 to 50% of them are accepted, nearly all as lighter.
- Whole builds, 16 graphs, 6 seeds, 0.5 times the usual steps: 20/200 +0.09 +- 0.05, 50/100 +0.06 +- 0.05, 100/50 +0.10 +- 0.03, 100/200 +0.24 +- 0.06 (two builds found nothing).
- Twice the usual steps, 6 graphs: 20/200 -0.08 +- 0.06, 100/100 +0.07 +- 0.02.
- One segment out of a good flyer: 16, 17 and 17 of 36 as light again, without it 19. So it does not mend holes either. (An older test with the same outcome: `lab-glue`, beam; and [why_big](../next_step_20261225/why_big/REPORT.md).)

## 9. In what are good flyers different from built ones?
17 graphs of the bank, 8 builds each with the usual steps, 28 numbers ([features.py](features.py)), so one or two of them may be luck:

| | bank | built | bank lower / higher in | correlation with the level among the built |
|---|---|---|---|---|
| glue per piston | 1.79 | 1.95 | 16 / 1 | +0.53 +- 0.06 |
| only connecting glue per piston | 0.55 | 0.65 | 14 / 2 | +0.38 +- 0.08 |
| **power blocks that feed one piston only** | 35% | 41% | **16 / 1** | +0.30 +- 0.08 |
| pistons per power block | 1.97 | 1.83 | 3 / 14 | -0.29 +- 0.08 |
| pistons per block that holds them | 1.48 | 1.41 | 2 / 12 | -0.12 +- 0.07 |
| lanes per segment | 7.5 | 8.0 | 11 / 1 | +0.42 +- 0.05 |

No difference: which segment gives the power, which kind of power, how far the pushed block is, how close pistons stand, the box of the flyer, the size of the shares. So good flyers **share** more: power first, then holders. Whether that is a cause is test 10.

## 10. Power that feeds one piston only made dearer: no
`LONE=x`: the energy is multiplied by 1 + x * (lone power blocks) / (segments), the whole time or fading to nothing over the rounds. 16 graphs, 6 seeds: 0.3 +0.01 +- 0.06, 1 +0.17 +- 0.06, fading 0.3 -0.01 +- 0.05, 1 0.00 +- 0.07, 3 +0.13 +- 0.06. Good flyers share power because they are good, not the other way round.

## 11. Which holes can be filled: the back never, the chains always
[holes.py](holes.py): one segment out (7 to 14 pistons), 0.1 times the usual steps, every segment 4 times. "As light again":
- twenty-one (PL14): 12 of 21 segments always or nearly (4/4 or 3/4), 8 never, 1 once. Never: 0, 3, 4, 5, 6, 7, 9, 12: all in the back. The chains always.
- nineteen (PL10): 8 always or nearly, 6 never.
- loop of 9: the chain 8 to 11 and 13 always, the loop itself 2 of 36.

It hardly depends on luck: the same hole is filled in 8 of 8 builds or in 0 of 8 (earlier run with 8 random holes on 6 graphs). So **the back of a record is one precise piece, the chains in front of it are not**, and "4 segments out" fails when it hits the back.

**With the places of the missing pistons known** (`KNOW=hole`: kind and place are fixed, only the glue beside them, power and connections are free): twenty-one is as light again in 59 of 84 builds (without that knowledge 47), nineteen in 56 of 76 (37). **But two holes cannot be filled at all**, although every
piston has its place and the rest is as it was: 0 and 12 on twenty-one (and 0 on loop of 9), in hundreds of tries.
From reading the code I thought I knew why: for a piston in a certain place the builder always takes the *cheapest* side and the *cheapest* power, a dearer one never, and only equal ones at random. When the right one costs a block more at that moment, it cannot be found.
**That explains it only in part** ([holes_wild.py](holes_wild.py), the 8 holes of twenty-one that are hardly ever filled, 6 builds each, half of the usual steps): with sides and power up to 1 or 3 blocks dearer in 30% of the placements and all places known, 0 and 12 still end in nothing at all (no flyer), and the others are filled 11 and 11 times of 36, without it 9.
Without knowing the places hole 0 was filled once in 6 with `WILD=30/3`, never without. With all places known and up to 3 blocks dearer in *every* placement (0.1 of the steps) hole 0 was filled once in 6, hole 12 never. So for hole 0 a dearer choice can be the key, and why 12 fails is open.

## 12. Sometimes a dearer side or power block: no gain in whole builds
`WILD=p/b`: in p% of the placements every side and power block may look up to b blocks dearer. 16 graphs, 6 seeds: 10/2 -0.06 +- 0.06, 25/1 +0.01 +- 0.08, 50/2 +0.07 +- 0.08.

## 13. Break and mend again and again: no better than going on, and both far worse than one long new build
[mend.py](mend.py): from a build with the usual steps, 45 s each (two at a time), 7 graphs, one seed:

| graph | start | mend (1 to 4 segments out, 0.06 x the steps) | go on (0.24 x) | new builds, every second one twice as long | bank |
|---|---|---|---|---|---|
| nineteen, 3 bps | 10.90 | 10.75 | 10.80 | 10.67 | 9.94 |
| twenty-one, 3.33 | 14.86 | 14.80 | 14.50 | 14.75 | 13.91 |
| loop of 6 | 19.75 | 19.75 | 19.75 | **18.86** | 18.83 |
| loop of 9 | 28.67 | 28.50 | 28.00 | **26.86** | 26.00 |
| branched | 6.50 | 6.00 | 6.00 | 6.00 | 5.94 |
| random 333_15 | 16.50 | 16.00 | 16.00 | **15.50** | |
| random 300_21 | 12.00 | 11.75 | 11.75 | **11.50** | |

The PL26 above was found by mending a *record*. Mending an ordinary flyer is a slow way to get a good one.
So the graph is enough after all, if the build is long enough and starts from nothing? Next: how level depends on the steps, and what heat a long build needs.

## 14. The heat of a long build: no change needed
8 times the usual steps, 12 graphs, the first 19 pairs (stopped to save time): heat 0.05 -0.05 +- 0.12 against 0.1, 0.2 +0.07 +- 0.09, 0.4 +0.11 +- 0.04, 0.2 that falls faster at first +0.09 +- 0.08.

## 15. How the builders work together
A third of the time every builder of a team waits for the slowest one, as a turn of 5 placements takes 2.5 +- 1.3 ms (the size of the boards times the blocks that are looked for explains most of that, correlation 0.8), and a tenth goes to putting the changes together, which all do.
- Longer turns (12 graphs): 10 placements +0.04 +- 0.06 (10 seeds) and -0.03 +- 0.07 (5), 7% faster; 20 +0.18 +- 0.11; 40 +0.42 +- 0.10.
- Shorter: 2 placements -0.19 +- 0.08 with 5 seeds, but -0.03 +- 0.08 with 10 new ones, and 9 to 13% slower. 1: -0.15 +- 0.08, then -0.06 +- 0.06, 20% slower. So 5 stays. (A good example why new seeds are needed.)
- **Nobody waits** (`LAG`): what others did gets known one turn later. Waiting falls from 30% to 9%, the build is 4 to 13% faster, but the flyers are heavier: +0.19 +- 0.09, with turns of 3 +0.14 +- 0.06. Not worth it.

## 16. The series from half the usual steps, new seeds: yes
20 graphs with 10 or more segments, seeds 11 to 13 (`large_flyers_20261229/series.py`, `FIRST_SEED=11 LARGE=1`): **-0.24 +- 0.12, 10 lighter, 2 heavier**, the first three seeds said -0.18 +- 0.09. The middle time until it stops is the same (6.4 s and 6.7 s).
Without ring13 (19.00 -> 17.00, there it went on for 162 s instead of 29) it is -0.14. Built into `build/search.rs` and the page.

## 17. Rules that good flyers keep: the cheapest way to share out the moves, always
In 10 flyers of the bank all 208 segments share out their moves in the cheapest way there is (`likely` in `build/tables.rs`: least blocks); the builder draws such a way for 80 to 100% of the segments. Drawing it more strictly (`DEARER` 8 -> 1000): tune -0.06 +- 0.09 (8 seeds, 10 lighter, 5 heavier), held-out -0.01 +- 0.10. Changes repair that by themselves. Not changed.
Pistons of one arrow stand at the same x in 58% of the good flyers' arrows and in 46% of built ones; they have 2.49 and 2.60 power blocks. No rule, a tendency.

## 18. Long builds from nothing: enough on three of six graphs, nearer on the others
12 graphs, new builds (heat 0.1 and 0.05 together, no difference between them: 2 x the steps -0.07 +- 0.06, 8 x -0.03 +- 0.07), as light as the flyer of the bank:

| steps (1 = usual, about 3 s) | 1/2 | 2 | 8 | 32 |
|---|---|---|---|---|
| as light as in the bank (6 graphs without ring13) | 0 of 156 | 2 of 48 | 11 of 48 | 7 of 24 |
| the same PL | 0 | 5 | 15 | 9 |

(First I wrote "about half" here for 32, which was wrong.) Per graph at 32 x: loop of 5 4 of 4, branched 2 of 4, loop of 6 1 of 4, nineteen, twenty-one and loop of 9 0 of 4 (0.7, 0.4 and 0.9 above the bank in the middle).

Nearly every graph gets lighter by 0.3 to 1.4 PL with every 4 times as many steps (chart 2_steps.png); nineteen does not from 8 to 32. Loop of 5 at 4 bps gets lighter than the bank in most builds with 8 x: **PL29 at 4.00 bps** (was 30).
Two old records of the bank had been found by hundreds of short builds; one long one does the same in one to two minutes.

One build each of 53 graphs of the database, the lightest per speed, with 32 times the steps ([long.py](long.py), level before -> now): 4.0 bps 30.0 -> 28.9, 30.5 -> 29.8, 34 -> 33.5, 34.8 -> 32.7; 3.89 bps 28.5 -> 27.0, 28.9 -> 27.9, 29 -> 28.8, 32 -> 27.8; 3.75 bps 23.0 -> 22.8, 23 -> 22.5, 25.5 -> 24.8, 25.5 -> 25.5, 26.5 -> 24.5.
Not at the speeds that were searched for days: eight at 3.57 bps (18.0 to 18.8) -> 18.8 to 19.7, twelve at 3.33 (13.86) -> 14.0 to 14.8, ten at 3 bps (9.9 to 10.0) -> 10.0 to 10.5. Those lows are the best of hundreds of builds, partly with blocks taken over from flyer to flyer.

## 19. One long build or many short ones? The same, from 8 times the usual steps on
[equal.py](equal.py): what the lightest of n short builds is expected to be, all with 32 times the usual steps together (from the 8 to 10 builds that there are, so the column for 64 is a bit too heavy: it cannot be lighter than the best of 10):

| graph | 64 of 1/2 | 16 of 2 | 4 of 8 | 1 of 32 |
|---|---|---|---|---|
| nineteen, 3 bps | 10.86 | 10.75 | **10.13** | 10.62 |
| twenty-one, 3.33 | 15.00 | 14.68 | 14.35 | 14.33 |
| loop of 6 | 19.75 | 18.95 | 18.86 | 18.93 |
| loop of 9 | 28.80 | 27.12 | 26.99 | **26.84** |
| loop of 5 | 31.00 | 29.52 | 29.16 | 29.21 |
| branched | 6.50 | 5.95 | 5.94 | 5.95 |
| random 250_18 | 8.75 | 8.67 | 8.60 | 8.54 |
| random 273_10 | 17.00 | 16.52 | 15.83 | 15.72 |
| random 300_21 | 11.80 | 11.68 | 11.16 | **10.93** |
| random 333_15 | 16.00 | 15.67 | 15.50 | 15.38 |
| random 333_16 | 15.86 | 15.69 | 15.63 | **15.33** |
| random 357_28 | 20.67 | 19.84 | **19.32** | 19.58 |

So builds have to be long enough; whether it is then one of 32 or four of 8 makes no difference. The page is right not to go beyond 16 times (`LARGEST`), though nothing is lost without that limit either.

**A mistake in the database that this uncovered.** Three graphs at 2.73 bps got far *heavier* with 32 times the steps (10.5 -> 15.0). Their "builds" were answers of the estimate: 8115 lines of `strain_20261228/out/asked.jsonl` had been added as if they were flyers (all speeds; 6% of the database). They are out of it now, and `builds.py` refuses such lines. The lows at 3.33, 3.57, 3.75, 3.89 and 4 bps are the same as before, at 2.5 and 3 bps too.

## 20. A whole half out: the way of filling was the problem
On twenty-one, half of the usual steps, middle of 6 to 8 builds (good flyer 13.91, from nothing 15.7; [half.py](half.py), [nailed.py](nailed.py)):

| | filled piston by piston | the missing ones first as points around the rest |
|---|---|---|
| the 11 segments in front out | 16.00 | 15.25 |
| the 10 in the back out | 17.5 to 18.3 | 15.88 |
| front out, back nailed down | 16.75 | 17.00 |
| back out, front nailed down | 19.75 | 15.84 |

**Half of a perfect flyer is worth nothing**: with the back given and the front gone it ends no lighter than from nothing (2 x the steps: 14.93, from nothing 14.85; nineteen 10.89 and 10.82). Single chain segments always come back (11), all of them together never did.
Large flyers begin with a layout of points, but a known flyer with a hole was always filled one by one. `AROUND` (branch night-hints): the pistons that are there are points that do not move. 7 graphs, 4 seeds, FROM the bank with 2, 4 and 8 random segments out, level above the good flyer:

| out | one by one | points around it |
|---|---|---|
| 2 | +0.7 | +1.2 |
| 4 | +1.5 | +1.5 |
| 8 | +3.6 | +1.8 |

So from about a third of the pistons on the points are better. **Built in** (`HOLE` in `build/search.rs`). In practice ([cut.py](cut.py), out/cut2.txt): going on from a flyer with another graph of the bank. Where little is missing nothing changes.

## 21. Light flyers of one graph are different flyers
[alike.py](alike.py): which part of the neighbouring pistons stand the same way next to each other (1: the same flyer), 6 builds each:

| graph | 1/2 the steps: level, alike, with the bank | 8 x: level, alike, with the bank |
|---|---|---|
| loop of 5 | 31.0, 0.39, 0.33 | 29.6, 0.38, 0.33 |
| loop of 6 | 20.6, 0.26, 0.29 | 19.2, 0.34, 0.37 |
| branched | 6.75, 0.14, 0.11 | 6.0, 0.17, 0.20 |

Builds that are as light as the bank are hardly more like it, or like each other, than heavy ones. So there is not one good flyer per graph but very many, all different. That explains 18 against 11 to 13: a new build may end in any of them, a repair has to find the one that fits the rest.

## 22. High speeds: rings of pushes that go round twice
[gen.py](gen.py) writes graphs for K moves in 2K + 4 ticks, [gentry.py](gentry.py) compares them with few steps. K = 14, half of the usual steps, two seeds: the ring of 8 once 53.8 and 55.5, **twice round (16 segments) 51.8 and 52.9**, with pulls 52.8 to 57.8, with a chain in front 56.8 to 58.7, twice and a chain 68 and 69.5.
K = 8, 12, 18, 3 seeds: once and twice round about the same (18: once 66.5 to 67.5, twice 66.9 to 73.5), three times always worse, four times about as good as once for K = 8 and 12.

32 times the steps, one build each unless said (two at a time, 2 to 9 minutes), the best PL that there was before -> now:

| speed | graph | level | PL |
|---|---|---|---|
| 4.38 | K = 14 twice round, 16 segments | 49.92, 49.88 | 53 -> **50** |
| 4.44 | K = 16 twice, 18 | 56.90 (once, 9 segments: 58.00, 57.00) | 62 -> **57** |
| 4.50 | K = 18 once, 10 | 61.75, 62.50 (twice, 20 segments, another graph of the same kind: 62.94, 61.88) | 70 -> **62** |
| 4.55 | K = 20 twice, 22 | 70.83, 73.50 (once 72.67) | 76 -> **71** |
| 4.58 | K = 22 twice, 24 | 75.75, 77.75 (once 80.00) | 83 -> **76** |
| 4.62 | K = 24 twice, 26 | 84.88 (once 86.67) | 88 -> **85** |
| 4.64 | the graph of nk_terrace_n26, 28 | 88.92 (once 93.50, twice in another order 93.94) | 94 -> **89** |
| 4.67 | K = 28 twice, 30 | 102.83 (once 105.00) | 100, not better |
| 4.69 | K = 30 twice, 32 | 104.75 (once 106.50) | 107 -> **105** |
| 4.33, 4.37 | the graphs of the bank with a loop and a chain | 49.00, 51.50 | 51 -> 50, 53 -> 52, both under 4.38 bps with PL50 now |

Not better: 4.09 (34.88, bank 34.75), 4.17 (35.80, 35.67), 4.23 (41.75, 40.67), 4.28 (43.50, 43.00), 3.75 (22.75, 21.95), and the graphs of 44 to 76 segments of the bank at 4.41, 4.47, 4.55 and 4.67 bps.

## 23. 128 times the usual steps: no further at 3 and 3.33 bps
Two builds each: nineteen 10.50, 10.50 (32 x: 10.67 in the middle; bank 9.94), twenty-one 14.50, 14.00 (14.33; bank 13.91), loop of 9 25.83, 27.67 (26.93; bank 26.00 before this night). So on the first two it is **over after about 32 times**, and what is missing there is not time in one build. The loop of 9 got as light as the mended record (25.88) from nothing.
What the bank has over a new build on these graphs may be the way it was found: from flyer to flyer over changed graphs (`breed.py`). In [cut.py](cut.py) going on from the flyer of a neighbour graph gave 9.92 for nineteen in seconds, but that started from a good flyer. Not tested: from an ordinary flyer over another graph and back.

## 24. A detour over another graph: no
[detour.py](detour.py): 8 ordinary flyers per graph (1 x the steps), then 6 times 0.5 x, always from the lightest: `stay` with their own graph, `detour` in turn with a neighbour graph of the bank and their own. Nineteen: from 10.92 to 10.81 and 10.79; twenty-one: from 15.31 to 14.90 and 14.94. So the way over other graphs is not what the good flyers have over a new build.

## 25. At 3 and 3.33 bps it is always the same few segments
24 more builds with 8 x the steps: nineteen 10.0, 10.0, 10.5 .. 10.86 (none as light as 9.94), twenty-one 14.5 .. 15.0 (13.91). In all builds with 8 x the steps or more (38 per graph), how often a segment is above the limit of the good flyer:
- twenty-one, letters as in 0_twenty_one.jpg ([letters.py](letters.py) translates the numbers of the timing file): A 30, C 29, D 22, E 16, I 10, H 9, F 4, B and K 3, the others 0 to 2. A is only pulled, by B, C, D and E: that is one cluster.
- nineteen (numbers): 6 30, 10 18, 1 and 3 15, 5 9, 8 8, the others 0 to 4. 6 is only pulled, by 1, 5 and 10.

**Said beforehand that they are hard** ([hard.py](hard.py), `extra` lines, 4 x the steps, 14 builds): twenty-one 14.76 +- 0.06 without, A and C one block heavier 14.93 +- 0.08, also D 14.85 +- 0.03, A and C two blocks 15.24 +- 0.09. Nineteen 10.75 +- 0.03, 10.81 +- 0.04, 10.90 +- 0.05. Worse, so the builder does not overlook them.

## 26. What is missing are nine segments
[core.py](core.py): a part of the good flyer is given, the rest is laid out anew as points around it (`AROUND`), 8 x the steps, 8 builds. Twenty-one (good 13.91, from nothing 14.7):

| given | nailed down | builds | middle |
|---|---|---|---|
| A to E | yes | 14.75 .. 18.5 | 15.75 |
| A to E | no | 14.0 .. 15.0 | 14.75 |
| **A to I** | **yes** | **13.89 .. 13.90, 8 of 8 as light as the good flyer** | 13.90 |
| A to I | no | 14.5 .. 14.8 | 14.67 |
| A to I without H | yes | 13.91 .. 15.0 | 14.00 |
| without I | yes | 13.90 .. 17.0 | 16.00 |
| without G | yes | 13.90 .. 16.0 | 13.96 |
| without F | yes | 13.89 .. 14.0, one 20.0 | 13.90 |
| A to G, I, J, K (not H) | yes | 14.0 .. 20.5 | 18.00 |
| all but A to I | yes | 15.0 .. 16.0 | 15.67 |
| all but A to E | yes | 14.0 .. 18.5 | 16.90 |

Nineteen (good 9.94, from nothing 10.7), numbers of the timing file: 1, 3, 5, 6, 10 nailed 9.90 .. 12.0, middle 10.25; with their neighbours 0, 2, 12 nailed 9.91 .. 10.0, 4 of 8 as light, only 8 is ever above the limit; also 8 nailed 9.91 .. 10.0, 6 of 8. The 8 segments given but not nailed 10.5 .. 10.86, middle 10.75. All but those 8 nailed: 10.0 .. 13.0, middle 11.23.

**The back melts.** Given and not nailed, twenty-one, start heat 0.095 (usual) 14.67, 0.03 14.58, 0.005 14.00 (13.88 once in 6). Nineteen 0.005: 9.90 .. 10.75, middle 10.00, 2 of 8 as light. (A first run with other heats was no test: the variable did nothing there.)

**The back alone** ([back.py](back.py)): A to I with J and K, which pull H and I and are moved from outside (`given`); the steps are those of the whole graph. 8 x: 9 flyers from 16 seeds, 14.83 .. 22.0; 32 x: 3 from 6, 14.80, 14.83, 15.0; 0.5 x: 5 from 8, 15.0 .. 24.7. Never all at 14. (With `given` lines half of the new builds make chains of equal segments, which cannot work here: that is why so many found nothing.) Too heavy with 8 x: A, C, D, E, G in 8 of 9, I 7, H 4, B 3, F 1.

## 27. The back has no spare blocks, and that is the reason
[backs.py](backs.py), 16 long builds of twenty-one against the good flyer, blocks of A to I together: needed glue 50 (built 48.9), other glue 15 (17.9), power 18 (18.1), pistons 43 (43.1): **126 = 9 x 14, built 128.0**. The chains: 150 against 155.3. The good back does not share more; the good chains do (2.33 pistons per power block against 2.12).

[slack.py](slack.py), 130 holes of one segment in 7 flyers, share filled as light again: spare blocks of the segment 0: 43%, 1: 54%, 2: 84%, 3: 89%, 4 and more: 100%. Partners (segments that it moves or is moved by) 1: 100%, 2: 71%, 3: 32%, 4: 0%. Within a graph the correlation with the spare blocks is +0.63, +0.44, +0.87, +0.82, +0.76, and weak on branched (+0.28) and pl11_nineteen (+0.06).

[tight.py](tight.py), is it the cause? The holes with spare blocks of twenty-one, loop of 6 and loop of 9, 4 seeds, 0.1 x the steps: the PL is as before in 122 of 156. With an `extra` line that takes the spare blocks of that segment away: **72 of 156**. (In 72 of the 122 the segment was as light as in the good flyer anyway, so the builder finds no more of those when it has to. The drop is how strictly it is judged, not a worse builder; the report said that wrong at first.)

PL of all builds with 8 x the steps or more, above the bank: nineteen 0: 1, +1: 37. Twenty-one +1: 37, +2: 1. Loop of 6 0: 6, +1: 6. Loop of 9 (27) -1: 1, 0: 4, +1: 6, +2: 3. Loop of 5 (30) -1: 1, 0: 10, +1: 1. Branched 0: 6, +1: 6.

## 28. The same on three more graphs
Predicted before the test: with the segments nailed whose holes were filled in less than half of the tries (27), most builds are as light as the good flyer; with only the others nailed almost none. 8 x the steps, 8 builds ([core.py](core.py), chart 5_given.png):

| graph | hard part nailed | the rest nailed | nothing (section 18) |
|---|---|---|---|
| loop of 9 (26.00) | 9 of 14: 26.00, 8 of 8 | 28.5 .. 30.7 | 26.8 .. 28.8 |
| loop of 6 (18.83) | 10 of 22: 18.83, 7 of 8 (one 18.86) | 19.7 .. 20.8 | 18.75 .. 19.75 |
| loop of 5 (29.67) | 7 of 12: 30.0 .. 33.0, **0 of 8**, always segment 2 | 30.0 .. 33.5 | 29.0 .. 30.0 |
| loop of 5, also segment 2 | 8 of 12: 29.67, 8 of 8 | | |

So right for two, wrong for the third: segment 2 is easy when only it is missing, but it sits between hard ones, and with those nailed there is one way to fit it.

## 29. Going on from a flyer: start colder
[cold.py](cold.py): from ordinary flyers (1 x the steps) of 17 graphs with 10 segments or more; usual start heat 2 / segments, about 0.1.

| | heat 0.03 | colder |
|---|---|---|
| 0.5 x the steps, 4 flyers each | -0.087 +- 0.044, 10 lighter, 6 heavier | 0.005: -0.059 +- 0.032 |
| the same with 4 others | -0.055 +- 0.034, 11 and 5 | 0.01: -0.017 +- 0.031 |
| 2 x the steps, 2 flyers | -0.098 +- 0.057, 12 and 3 | |

Small flyers, 3 to 9 segments, 14 graphs, 4 flyers each ([cold_small.py](cold_small.py)): 0.6 / segments instead of 2 / segments +0.034 +- 0.045, 4 lighter, 3 heavier; mv4_only_pulled, mv4 and pulling_only_3p75 0.1 to 0.4 heavier. Not built in: it needs a rule that depends on the size ([TO_APPLY](../../../../docs/TO_APPLY.md)).

## 30. Few partners are a good sign for a graph
[partners.py](partners.py), no new builds: graphs of the database built from nothing with 8,000 to 20,000 steps, compared within one speed and one number of segments (at least 40 graphs). Correlation of the level with

| speed | graphs | segments with 3 or more partners | with 4 or more | most partners of any segment |
|---|---|---|---|---|
| 2.5 | 657 | +0.32 | +0.40 | +0.28 |
| 3.0 | 2579 | +0.51 | +0.66 | +0.60 |
| 3.33 | 9861 | +0.28 | +0.39 | +0.45 |
| 3.57 | 981 | +0.38 | +0.60 | +0.71 |

3.33 bps, 12 segments, level in the middle by how many have 3 or more partners: 3: 17.0, 5: 17.5, 8: 18.0, 10: 18.8, 12: 19.8. 
**But the estimate knows most of that** ([partners2.py](partners2.py), 3451 graphs with what the estimate expected and what was built; same speed, source and size). Correlation of segments with 4 or more partners with the level, the same at an equal number of arrows, and with the error of the estimate (built - expected): 2.5 bps +0.44, +0.31, +0.02; 3 bps +0.46, +0.23, **+0.28**; 3.33 bps +0.15, +0.11, +0.06; 3.57 bps +0.72, +0.19, +0.24. So only at 3 bps (661 graphs) there may be something to gain in the estimate.

## 31. PL13 at 3.33 bps is 7 blocks away for 24 of 46 graphs
All graphs of the database with a PL14 flyer at 3.33 bps (46 shapes), blocks above 13 of their best flyer: 7: 24 graphs, 8: 6, 9: 1, 10: 5, 11: 7, 12: 2, 15: 1. Nobody has 6. They have 2 to 12 and more spare blocks elsewhere, so the total is not the problem. Many come from each other by small changes; whether all have the same back was not checked.

## 32. Is the best place for a piston taken? Seldom
The user's idea: repairs that push out what is in the way, which then has to find another place and may push out more. First a check: [eject.py](eject.py), test builder on branch `night-hints` (`build/eject.rs`, `EJECT_SHOW`). It takes pistons out of a finished flyer and puts them back twice: around what is there, and as if only the blocks of its own segments were there. 34 ordinary flyers (17 graphs, 2 seeds) and the 17 of the bank.

| | ordinary | bank |
|---|---|---|
| one piston: a lighter place is taken | 98 of 3688 (3%) | 44 of 1844 (2%) |
| lighter flyer after pushing in and putting back what was there | 9 | 1 |
| 2 to 6 pistons close together: lighter flyer around what is there | 6% | 2% |
| the same with nothing of others in the way | 13% | 7% |
| all pistons that move one segment: around what is there | 9% | 3% |
| the same with nothing of others in the way | 15% | 8% |

So even with all other segments out of the way there is no lighter place in 85 to 93% of the tries: what is in the way is not what holds it, the rest of its own segments is. The last rows are a ceiling for every way to push out, as in truth the others have to go somewhere.

As a squeezer (pushes out again and again, what was pushed in stays, given up when it gets too heavy): 5.1% of its turns make the flyer lighter, `replace` 5.2%, and it takes twice the placements, as it looks at every piston twice. Per second 12.6 against 32 lighter flyers. An ordinary `replace` changes the glue of 2.9 segments.

First version of the check was wrong: it said 37%, but nearly all of those places were taken by a piston of the same kind for the same segments, where changing places gains nothing.

In whole builds (30% of the `replace` turns push out, 16 graphs of the set to tune on, 2 seeds, the usual steps): level +0.028 +- 0.069, 5 graphs lighter, 8 heavier, and 1.22 times as long. Not in the builder. Log lines `eject.exe` in out/compare.jsonl.

What it says about the surprise of section 27 (caring more about a segment does not make it lighter): mostly there is no better place to be had by moving a few pistons, taken or not. A lighter arrangement needs a whole segment and its partners to change together.

## 33. Are the partners boxed in? Partly, but it is not what makes the difference
The user's idea after section 32: the place may be free, but the partners cannot come along as something is in *their* way. [group.py](group.py), test builder `GROUP_SHOW` (branch `night-hints`): works on one part of a finished flyer only: a heavy segment (0 rings), that with its partners (1), with theirs too (2). `stay` goes on from what is there, `anew` takes the part out first; `free`: all others are not in the way. 6000 steps, the lightest of 2 tries, 51 parts of 17 flyers each. Gain: how much energy goes, nothing if it got heavier.

| gain | ordinary, 0 rings | 1 ring | 2 rings | all | bank, 1 ring | 2 rings |
|---|---|---|---|---|---|---|
| stay | 1.1% | 3.5% | 5.0% | 9.1% | 1.6% | 1.4% |
| stay, free | 3.0% | 5.2% | 6.8% | the same thing | 1.8% | 1.7% |
| anew | 1.0% | 1.6% | 1.2% | 0.2% | 0.5% | 0.3% |
| anew, free | 2.5% | 2.4% | 1.3% | 0% | 0.6% | 0.3% |

- In ordinary flyers the others are in the way a little: a third of the gain of a part is lost to it. In flyers of the bank hardly anything.
- It is small: between ordinary flyers and those of the bank there is mostly 15 to 60% energy. The same steps on the whole flyer give more than on any part, even with nothing in its way.
- Taking a group out and building it anew is worse everywhere. With 1 ring it got lighter than before in 49% of the cases (stay: 82%), with 2 rings in 25% (86%), free or not. So for groups the way of rebuilding is too weak, and this does not say whether much lighter shapes exist.
- 1500 steps, heat 0.03, 0.1, 0.3 with 1 ring, stay: 2.8%, 2.5%, 2.0%. Warmer does not help.

Two flaws: `anew` may also move a few pistons outside the group when there is no room, and `free` lets the group stand in others, which is a ceiling and no flyer.

## 34. Random weights per segment: no gain
The user's idea ("quenched noise"): every segment seems some blocks heavier or lighter, less every round and nothing in the last. `NOISE` is one standard deviation in blocks, `NOISE_KEEP` 1: the same all the time, 0: new in each of the 8 rounds. A team has the same noise; flyers are compared by their real weights.

From nothing, 16 graphs to tune on, 3 seeds, the usual steps (level against no noise; all against the same builds, so they are not six independent results):

| blocks | the same all the time | new every round |
|---|---|---|
| 0.5 | +0.170 +- 0.066 | +0.110 +- 0.078 |
| 1 | +0.050 +- 0.071 | +0.110 +- 0.087 |
| 2 | +0.082 +- 0.086 | +0.044 +- 0.078 |

Going on from ordinary flyers ([noise.py](noise.py), 17 graphs, 2 seeds, 1 x the steps): 0.5: +0.023 +- 0.052, 1: +0.031 +- 0.054, 2: +0.157 +- 0.063, 1 and new every round: +0.108 +- 0.076; for comparison heat 0.3: +0.106 +- 0.073. The flyer that came out was more like the one before with noise (0.50 to 0.59, heat 0.3: 0.67) than without (0.48). That is the lightest one of the build, so it may well have wandered further and found nothing better there. An OU process lies between the two kinds, so it was not tried. Not in the builder.
