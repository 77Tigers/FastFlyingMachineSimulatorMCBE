# The estimate for every timing

Until now the estimate was good at `mmmmww` and its like, and worth nothing at timings with slack. Goal: one estimate for all sorts of timings. What was done and what was not worth it, in the order of the work. `tools/judge_estimate.py` builds random graphs and judges an estimate by them; the other scripts here are experiments (each says on top what it does).

- Set aside before any result was seen (never used for fitting): mmww+v = 2/9, 3/11, 4/14, mmmwmw at 4/12, N3.5 = 7/22.

- **How wrong it was** (`judge.py`, 934 graphs at 12 timings): part of the possible gain when the best of 8 graphs is chosen by it: 90% at 3/10, 4/12 and 5/14, but -25% at 4/13, 6% at 3/13 and 21% at 2/10. With slack it was no help, or worse than nothing.
- **What it missed, most of all: power through glue of another segment.** An observer or lightning rod that faces the glue of another segment now and then gives the piston beside that power for just that moment. The builder can do it since `builder-tricks`, the estimate did not know. With slack, other power comes at wrong times, so there it is needed: for half of the graphs at 3/13 and a fifth at 4/13 it found no timing and guessed 5 to 10 PL too light. Graphs for which it still finds none mostly cannot be built (52 of 67 that failed, 7 of 500 that worked).
- It also did not know that a piston can fire for two moves in one cycle. In short cycles that never comes up (none in the flyers at 2/10 to 5/15), but at 5/18, 7/22 and 7/23 it found no timing for nearly all graphs that work. And with slack it took the first way for each piston and not the lightest one.
- **Pistons share power nearly only if they fire at the same tick or take turns** (83 to 95% of the pairs in the flyers). With slack fewer do: 1.15 pistons per power block at 3/13, 1.5 at 3/10. Without that rule timings with slack looked 1 to 2 PL too light next to the others.
- How good can it get? The same graph with another seed: the link between both is about 0.77, so nothing can know better than about 0.88 (`ceiling.py`, first pairs). The estimate is at 0.65 now.
- Tried without gain on timings that were not fitted: how far neighbours move apart, number of rhythms, number of partners, pistons carried by others, distance to the power, extra ways, weight that moves to partners (`forms.py`), learning trees on all features (`trees.py`).

- **Proof on timings that were never looked at** (2/9, 3/11, 4/14, 7/22; 306 graphs): link between estimate and what was built 0.01 -> **0.49**, part of the possible gain of best-of-8 -13% -> **53%**. At the timings that were fitted 0.54 -> 0.67 and 51% -> 75%. On 1,260 older builds at the usual timings (14 sets, good graphs, long builds) 0.68 -> 0.70, so mmmmww did not get worse. mmmwmw at 4/12 was to be set aside too, but no whole graph was found for it.
- One number instead of two: `expected` is the PL of a usual build with a fraction and also what graphs are chosen by (`burden` is gone). It is off by 1.2 PL (rms) over all timings, the old `expected` by 1.8, and that at every timing by at most about 1 in the middle.
- The numbers (`knobs.py`, 50 sets of numbers tried) are round ones, as the best place is flat.
- On the 507 graphs of yesterday at 4/13 (not fitted): link 0.50 -> 0.60, and the three graphs of lowest `expected` are two of the three best that were built and one that had only got 1,333 steps. Graphs without a timing: 70 -> 10.
- **What each timing promises on paper** (`promise.py`: 75 seconds of designs and changes each, lowest `expected`), next to the best flyer that there is:

| timing | bps | slack | expected | best flyer |
|---|---|---|---|---|
| 2/8 | 2.5 | 0 | 5.9 | 6 |
| 3/12 | 2.5 | 2 | 10.8 | |
| 3/11 | 2.73 | 1 | 11.2 | |
| 4/14 | 2.86 | 2 | 15.2 | |
| 5/17 | 2.94 | 3 | 21.1 | |
| 3/10 | 3.0 | 0 | 11.6 | 10 |
| **4/13** | **3.08** | 1 | **15.3** | 14 |
| 5/16 | 3.13 | 2 | 20.4 | |
| 7/22 | 3.18 | 4 | 32.7 | 21 (pistons that fire twice, which the designs do not know) |
| 4/12 | 3.33 | 0 | 16.6 | 14 |
| 5/15 | 3.33 | 1 | 20.2 | |
| 6/18 | 3.33 | 2 | 25.5 | |
| 5/14 | 3.57 | 0 | 20.8 | 19 |

  So the number of moves decides nearly everything: about 5 PL per move, and a tick more rest gives 0.4 (from 3/10 to 3/11 and to 3/12), 1.3 from 4/12 to 4/13 and then nothing more at 4/14. Above 3 bps 4/13 is the only timing with a chance for PL12. Records are 1.5 to 2.6 below what 75 seconds of designs expect, and 4/13 has had the least search: 1.3.

- **Speed counts too.** The first search with the new estimate (20 minutes from nothing at 4/13) ended at level 17.80, the old one at 16.50. One reason: the new estimate took 24 ms instead of 7, so a search saw far fewer graphs in the same time, and its designs were no lighter on paper than those of the old one. Most of that was work done twice (who takes turns, who rides along, why a segment is long: now only worked out for the answer). Same answers on 800 graphs, 24 -> 8 ms (11 segments) and 57 -> 26 ms (16 segments). `out/speed.py`, `out/same.py`.
- That first comparison was spoiled besides: I ran a list of the whole bank without a box, one estimate in it (`three_segments_490`, 100 moves in 204 ticks) took 42 GB and the laptop had no memory left for the search (one of its 12 threads died). The old estimate does the same with that flyer. Everything that starts more than one estimate goes through the box from now on.
- **Is the formula unfair to large graphs?** It sums over the segments, so twice as many count as 1 PL more. Over all random builds large graphs did end 0.3 to 1.5 PL lighter per doubling than it says, at every timing (`out/size.py`). But on the good graphs of older searches it is fair (-0.05 per doubling), and in the random ones even the plain maximum has the same error (-0.5), so it is small random graphs that build badly and not the sum. Steeper sums (`base.py`, 3 to 50 instead of 2) rank worse on good graphs, 0.70 -> 0.66 and less. Left as it is.
- **The bottom on paper at 4/13** (`climb.py`): from the record and six other good graphs, a minute of small changes each: all end at 14.84 or 14.85, with 10 or 11 segments. The record expects 15.00 and was built at 13.88.
- **What the lightest graphs on paper are worth** (`test.py`, 27 graphs, three builds of 36,000 steps each): they build 0.8 to 1 PL above what the estimate says, every time, and in its order (14.9 -> 15.7, 15.45 -> 16.8, 15.95 -> 18). But three graphs that searches had found by building were 1.5 to 2 PL better than that.
- Part of the reason: **the reward for more than one pull was wrong.** It came from random graphs, where nearly only segments without a push have several pulls. In good flyers segments with two pushes and two pulls weigh as much as it says without the reward (`real.py` counts the blocks). Taken out: links on nine sets of good graphs at 4/13 0.33 -> 0.38, all others the same (72% of the possible gain, as before).
- What did not help: cheaper long segments, heavier pistons, a price for pulling twice (`variants.py`, `long.py`).
- With very long builds (a million steps) the difference is gone: paper graph 14.67, the three others 14.50 each.
- **Walks on paper** (`paper.py`): going from graph to changed graph, also to one that is a little heavier (heat 0.05 PL), finds graphs 3 to 5 PL lighter than the random designs that searches began with, in two minutes. Keeping the best few of every size instead gets stuck 1 PL higher (`elites.py`).
- **The search uses it now** (`tools/breed.py`): a quarter of the time goes into such walks, a new graph is believed to be what its estimate says (corrected by what this search built itself; before, the estimate had no say in that, and unbuilt graphs given to it were never built). From nothing at 4/13: the old search 16.50 after 20 minutes, the new one 16.00 after 40 seconds and after 5 minutes (two runs), and 14.80 after 13 minutes.
- Later: an estimate for very long words takes any amount of memory (`three_segments_490`, cycle 204). Builds of a million steps take 300 to 600 MB each.
- **A builder that stays open** (`graph-construct build --many N`, `Builders` in `tools/graphs.py`, used by `tools/breed.py`). At 4/13 a short step took 15 to 60 seconds in a search, and nearly all of that was planning: each of the 12 programs planned every kind of arrow anew, with many threads each. Now one program has a thread per builder and plans each kind once: 4 to 8 seconds per step, 3 to 6 times as many builds, and less memory (2 to 3.6 GB for all 12 instead of 6).
- Walks first, then builds: the first quarter of a search from nothing goes into walks, so that it does not build what a minute later is 3 PL too heavy.
- From nothing at 4/13, 15 to 20 minutes each: 14.75, 14.90, 15.50, 15.86, 16.67 (versions of today) against 16.50 (the search of yesterday). One run says little, seeds differ by 2 PL.
- Flyers that go up, with pairs over a chunk border, do not get lower on paper at 4/13 (16.65 against 15.4 in the same time) or 4/12.
- Loops of 13 equal segments (`loops.py`, 16,500 kinds at 4/13): best by far is the one where every segment is pushed twice by the one before and pulled twice by the one after, mmmvmww; PL15 on paper, 17.2 expected. In a long chain such a segment only weighs 12: a loop costs 3, as at other speeds.
- **A back that starts two chains one tick apart** (goal 6, `backs.py`, all graphs at 4/13 that were ever built): all 156 graphs with a flyer up to PL15 have that at their first fork, whoever found them, and 698 of 715 up to PL16. Nobody asked for it: the searches end there by themselves.
- **Chains of double pulls**: 108 of the 156 have four segments in a row of which each pulls the one behind it twice, the PL14 flyer too. Longer ones were never built light. Without any the best is PL15 (14.50).
- **Twelve builders in one program ran out of 6 GB** when the graphs of a search differed much. A plan for 15 segments had 1.4 to 2 million possible power places, but few different lists of them, as with the lists of who may carry a piston. Equal lists are stored once now (`Lists` in `plan.rs`): the same flyers in the same time, 0.7 instead of 1.2 GB for one builder.
- **Hunt from the record again** (`out/hunt3`, 16 minutes): nine more graphs of 12 to 19 segments at 13.89, all with the same 8 or 9 segments at 14 and light ones hung in front. Stopped: starting from the record only finds the record.
- **Old and new search side by side** (`duel.sh`, six threads each, 18 minutes from nothing, `course.py`): 3/11 11.83 -> 11.00, 4/13 17.50 -> 14.80, 4/14 15.80 -> 15.50, 5/16 19.67 -> 19.86. A first try was unfair: each planning step of the old program takes all threads that it can get. All runs at 4/13: old 15.83, 16.50, 17.50; new 14.75 to 17.80 with the middle at 15.6.
- **What the estimate still gets wrong**: six graphs of the searches, each built twice with 700,000 steps (`test.py`, `out/long2`). Two that it expects at 17.5 and 17.7 come out at 14.83 and 14.86, as light as two that it expects at 16.3 and 16.5; the two others at 15.50 and 15.67. So it is not luck of a build. `take_apart.py` shows such graphs: the weight is put on segments at the back that are stretched and torn, and on chain segments that are pushed three times and pulled once (said 16.5 to 17.5, built 14).
- It is not that stretching counts twice, in the load and in the strain: every formula without that ranks worse (0.69 -> 0.64 to 0.67 at old timings, `out/double.py`). Half a block less for segments that are pushed nearly always and pulled once helps the good sets a little (0.357 -> 0.377) and costs as much at the others.
- `flyers/data/builds.py` took rows with `expected` for what an estimate said, so it left out all builds of the new search. Repaired, with a test.
- Banked: 3.08 bps PL15 with another back (`thirteen_segments_308`), and two speeds without a flyer before: 2.86 bps PL16 (`thirteen_segments_286`), 3.13 bps PL20 (`sixteen_segments_313`).
