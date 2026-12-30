# lab-when: when to do what

State of 01:35. The code on this branch has switches for experiments (`LAB=name=value,..`, function `knob` in search.rs); they must be out before anything is merged.
Run: `lab_when/lab.py OUT.jsonl STEPS SEED0 SEED1 GRAPH_REGEX name[@factor]:LAB ..`, then `lab_when/show.py OUT.jsonl base 0.8`. "adj" is the difference in weight per segment at the same CPU time
(0.8 lighter per doubling of the time). Six or seven small graphs (3 to 7 segments), weight per segment; all errors are 0.1 to 0.4, so these are first looks.

## Measured

- **Doubling the time makes a flyer 0.8 lighter per segment**, from 4,000 to 30,000 steps; there is no standstill up to there. So a change that saves 20% of the time is worth only 0.25.
- **One can tell very early.** Without dropping any, 5 seeds: the builder that ends lightest was in the better half after the first eighth (60 steps each) in all graphs but ring8 and (once) mv4; rank correlation of the energy then
  with the weight at the end 0.4 to 0.9. The worst of eight ends 5 to 28 blocks per segment above the best.
- Dropping the worse half is worth 1.0 +- 0.17 compared with not dropping. How it is done does not matter: keep 1 or 2 of 8, 16, 32 or 64 rounds, first drop after round 3 (0.2 worse, +-0.17).
- More and shorter starts with halving in every builder (a quarter, half or all of the steps): 0.1 +- 0.35, -0.24 +- 0.38, -0.08 +- 0.25 at the same time. Nothing.
- Teams of 2, 4 or 8 on one small flyer: +0.1 to +0.2 (+-0.3 to 0.5). Nothing.
- Heat x0.5, x2, x4: +0.45, +0.45, +0.39 (+-0.4) in 4,000 steps, nothing in 30,000. Cooling faster (`bend=2`, heat falls with the square): 30,000 steps, 6 seeds, -0.33 +- 0.13; `bend=4` +0.09 +- 0.1. Doubtful.
- Going on from the lightest state in the second half (`back=4`): +0.25 +- 0.17. Worse.
- Dear tricks (`rich`), 4,000 steps, 5 seeds: never -0.1 +- 0.24, always -0.28 +- 0.29 and 1.14x the time. Not clear yet.

## The lead: half of the work changes nothing

20,000 steps, `replace` (takes 1 to 6 pistons out and puts them back): how many of the completed ones give **exactly the same flyer again**, second half of the build: 1 piston 65 to 94%, 2 pistons 20 to 92%, 3: 15 to 88%,
4: 48 to 75% (without mv4), 6: 17 to 50%. The piston goes where it is cheapest, and that is where it was.
Next: do not allow the old place (all, or one of the pistons), or see before the placing that nothing else is cheaper.

## 01:35 to 02:06 (weight per segment at the same CPU time, 6 small graphs)

- Not allowing the old places (`ban`): always +0.60 +- 0.31, half of the time -0.14 +- 0.39, always with a third of the heat -0.19 +- 0.37 (4,000 steps, 5 seeds). In 20,000 steps, half of the time: -0.10 +- 0.18. Nothing.
  The replacements that change nothing are the cheap ones, and a forced move is mostly a heavier one.
- Heat counted in blocks of one segment (0.6 / segments each), falling by the same factor every round: 3 to 0.3 blocks -0.08 +- 0.22 (20,000 steps, 6 seeds; after 3 seeds it looked like -0.55 +- 0.1, so distrust such errors!),
  +0.05 +- 0.31 (4,000). 5 to 0.2 blocks: -0.30 +- 0.20 (3 seeds). `bend=2` with new seeds: -0.12 +- 0.20.
- Which pistons go out (6,000 steps, 5 seeds): half of the time those that touch one segment +0.08 +- 0.25; a fifth of the time from anywhere +0.43 +- 0.32.
- Order of putting back: those that failed most lately first (`deg`) -0.22 +- 0.21; after a failure once more with the one that failed first (`again`) +0.50 +- 0.29.
- Of the changes in mv4 most fail (3 pistons out: 6 of 108 get through late in the build), in the other graphs most get through.

## A sharper test (02:16): use this one from now on

`lab_when/one.py OUT.jsonl 4000 1000 32 2 GRAPH_REGEX base: base@2: name:LAB..`, then `show1.py OUT.jsonl base`. Every setting goes on from the same middling flyers (made with 4,000 steps by `target/base.exe`, the unchanged
builder), 32 times with one builder alone (switch `one=32`). The error is 0.05 to 0.08 where whole builds gave 0.2 to 0.3 in the same time. It says nothing about starts and dropping. The scripts expect to be in `target/`,
with the exe with switches as `target/lab.exe`. mv4 is about 8 times as dear as the others, so it is better run alone.

First results, 1,000 steps (five_segments, mmwmmw_core, mv4 and, not finished, seven_segments); base with twice the steps: -0.53 +- 0.13:

| setting | at the same CPU time | time per step |
| --- | --- | --- |
| dear tricks never (now: one turn in four) | +0.03 +- 0.08 | x0.94 |
| dear tricks in half of the turns | +0.22 +- 0.09, mostly mv4 (+0.41 +- 0.24) | x1.05 |
| what failed lately goes back first (`deg`) | +0.10 +- 0.08 | x1.00 |
| old place not allowed in half of the turns (`ban=0.5`) | +0.30 +- 0.08 | x1.05 |

## Where things stand

- The dear tricks cost 5% of the time with one turn in four, and 14% if always on (1.5x on ring8). So when they get their turn cannot gain or lose much; nothing to win here on these graphs.
- **Half of the completed replacements give the same flyer again, but forbidding the old place makes it worse, in both tests.** So the lead is not about other places. What is left of it is time: such a replacement costs as much as any
  other. See it earlier: (a) after taking out, if the first piston goes back to its old place, and so on up to the last one, nothing was won; is it known before the last one? (b) remember per flyer which sets were tried in vain, cheap
  as a hash (the older notes say only 1 to 13% are exact repeats, so little to win).
- Everything about heat, rounds, dropping, teams and starts is flat within the error. What a flyer weighs is decided by the number of steps, so by the time per step and by the kinds of change.

## Next

1. With the sharp test: how many pistons go out (`many=4`, `many=9`), `heat=0.5`, `heat=2`, `rel=0.5`; the mix of the squeezers.
2. 12 and 13 segments: teams (`size`) and `LEAST`, not looked at at all.
3. Long builds (100,000 and more), dear tricks and larger parts only when nothing got better for long. Up to 30,000 steps nothing stands still.
4. Nothing is ready to commit on its own yet. Before merging: `git diff builder-lab -- tools` must be empty but for finished ideas.

## 02:16 to 02:37, sharp test (same CPU time; five_segments, mmwmmw_core, six_segments and partly seven_segments)

- Heat x0.5 -0.05 +- 0.06, x2 +0.14 +- 0.06. At most 4 pistons out in place of 6: -0.06 +- 0.05. Pistons of one segment out +0.03 +- 0.05.
- Mix: no `glue` +0.07 +- 0.04, 3x as much +0.02 +- 0.04; no `share` +0.17 +- 0.04, 3x as much -0.01 +- 0.04. Changes per turn: 1 +0.08 +- 0.04, 15 -0.01 +- 0.05. So all of it sits at its best place already.
- **Eight builders waste little**: the same 6,000 steps by one builder or by 4 or 8 with dropping: +0.08 +- 0.08, +0.16 +- 0.08; 4 as a team on a small flyer +0.27 +- 0.11.
- Large graphs, whole builds, one seed only: teams of 8 -0.26, teams of 2 +0.21, heat x0.5 -0.42 (no error known; being repeated).
- Long builds do stand still on some graphs: five_segments 15.84 (16,000 steps), 15.87 (20,000), 16.13 (30,000); wave7 24.29 and 24.18. There the better of two shorter builds should win: test dropping later (`cf=4`) in long builds.
