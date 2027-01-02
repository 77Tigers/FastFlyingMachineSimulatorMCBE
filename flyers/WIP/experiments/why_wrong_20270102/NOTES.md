# Why does the estimate get some good graphs wrong?

Follows [estimate_timings](../estimate_timings_20270102/NOTES.md): of six graphs that searches at 4/13 had found, four came out 1.7 to 2.9 PL lighter in long builds than the estimate says, two about 1.5 (0814, a305).

- **Two of the four (7d3b, 73c0) were a mistake in the estimate.** A segment that another one pushes along without a piston weighs on that one too. That was added only after the power blocks had been handed out to "the lightest segment", and until then the pushed one looked as if it weighed 1. So 8 blocks went there, and the one behind it was said to weigh 21. Now every block is put where it is lightest for whoever has to move it (`Train` in `estimate.rs`): 17.4 -> 15.8 (built 15.7) and 18.2 -> 16.9 (built 15.5). It matters for 55 of 866 graphs at 3/11 and 32 of 3,583 at 4/13, for none of 3,000 at 4/12 or 2,500 at 3/10. Ruben's graph of five at 2/8 now gets its PL8 timing at once (built PL8, three times of three), where the first choice was PL9 (built PL9 to PL11).
- **The other two (1233, 625e) have the same back, and there nothing is broken.** Ordinary error, picked out by the search:
  - Blind test (`fair.py`): 24 graphs at 4/13 chosen without looking at their builds. Link 0.69 with the middle of five short builds, **0.84 with one long build**. 1 PL in the estimate is 0.7 PL in long builds. What is left is about 0.7 PL. These two are about 3 times that off: rare, but searches at 4/13 went through thousands of graphs, and a search by building finds just those.
  - The same the other way around (`family.py`): of the graphs that walks on paper chose, the ten that the estimate likes best are not what builds best, and among the lightest third by the estimate it ranks hardly at all (`many.py`: 0.0 at 3/10 and 5/14, 0.16 at 4/12, 0.40 at 4/13, -0.4 at 4/14, -0.5 at 5/16; all graphs together 0.4 to 0.87). Walks collect the graphs for which it is wrong in the good direction. Careful: effort differs between those graphs, so the negative ones may be partly that.
  - For one small change to a good graph it says nearly nothing about what the change does when built (1,007 pairs at 4/13: link 0.02; 358 at 5/16: 0.20). The copies had only short builds, so some of that is luck of the build. The error of a copy is like that of its parent (0.33).
- **Short builds vary a lot at 4/13**: one graph gives 16.0 to 22.5 with 12,000 steps (`peel.py`), and long ones all end near 15.

Not the reason (tested):
- Strain and length matter as much in long builds as in short ones (`effort.py`, `look.py`).
- **The places of the pistons are right** (`match.py`, 2,016 pistons of 74 flyers): pulls 100%, pushes 86%, the others exactly one block further. (My first version of this compared two clocks and said the opposite.)
- One segment that both pushes and pulls another is heavier than said, not lighter (`motifs.py`). Two that move each other are lighter than said in 30 of 39 sets, but a correction for it gains at most 0.01.
- **Glue on the way to far power**: of what the estimate adds only 16% is in the flyers (`glue.py`). Without it the links get better at 2/10 and for long builds at 4/12 (0.70 -> 0.78), and worse at 2/8 and 3/10. No rule for all, so it is not applied.

Also repaired: `graphs.estimate` kept the first program open and used it for every other one too, so comparisons of two versions in one script compared one with itself.

Next: the search should trust the estimate less among graphs that it likes about equally, and choose changed copies by short builds rather than on paper. To be tested with `duel.sh`, several seeds.
