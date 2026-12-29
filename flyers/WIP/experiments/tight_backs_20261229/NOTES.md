# Tight backs: can a graph tell how hard its back will be? (2026-12-29, evening)
From the report on [why a graph is not enough](../why_not_enough_20261229/REPORT.md): in the PL14 flyer nine segments that depend on each other have no spare blocks. Idea: clusters of tight segments make a graph heavier than the estimate expects. Tight: the estimate leaves it at most 0, 1 or 2 blocks at the limit of the graph.

## 1. On all graphs that were built
[ask.py](ask.py), [clusters.py](clusters.py): 17,476 graphs built from nothing with 5,000 to 30,000 steps, asked again; each compared only with graphs of the same log and speed, errors on logs that were left out (12,111 graphs, 83 logs). "What we have": level of the estimate, heaviest partners, strain, two sums over the segments, size, arrows.

| | error (PL) | correlation beyond what we have |
|---|---|---|
| what we have | 0.881 | |
| + **links**: per two partners 3^(half of their weight), added up | 0.868 | +0.18 |
| + knot (largest eigenvalue of the same) | 0.872 to 0.874 | +0.15 |
| + biggest cluster without spare blocks | 0.878 | +0.09 |
| + arrows inside such clusters | 0.878 | +0.08 |
| + everything | 0.872 | |

So clusters with a hard edge say little. What counts is softer: how heavy partners are together. It is there at 3 and 3.33 bps, but small. Among the graphs that already look light (the best fifth of each log) it is +0.34 at 3 bps and +0.16 at 3.33.

## 2. Does it choose better?
[choose.py](choose.py), the 1,920 builds of the sets of 28 December: the least "links + half the strain" is 0.21 +- 0.05 PL lighter than the least `burden` as it was (sum over segments + half the strain). N3 +0.08, N3 designs +0.06, N4 +0.38, N4 designs +0.10, N5 +0.37. But this is the best of about 25 rules on the same sets, so it needs new builds.

## 3. New builds: no
[paired.py](paired.py): one step of `breed.py` with the old and with the new burden (links + half the strain), same parent, steps, seed and time to choose; 130 light parents and 130 designs per speed, 12,000 steps. New - old in PL, 0 where both choose the same graph (682 of 1040):

| | 2.5 bps | 3 bps | 3.33 bps | 3.57 bps | all |
|---|---|---|---|---|---|
| changes of light graphs | -0.05 +- 0.03 | **+0.07 +- 0.02** | -0.02 +- 0.03 | -0.06 +- 0.04 | -0.015 +- 0.016 |
| designs | +0.01 +- 0.01 | -0.09 +- 0.02 | -0.09 +- 0.04 | +0.02 +- 0.07 | -0.040 +- 0.021 |

The 0.21 of section 2 did not come back: it was mostly luck of the best of many rules. Changes of light graphs are what records come from, and at 3 bps they get heavier. **Not applied**, `Estimate::burden` stays the sum over segments.

What this does not say: whether the back of a *finished* flyer has spare blocks matters (it does, see the report), only that the estimate cannot see it from the graph. Its loads are whole blocks and off by about 1 PL, and "one spare block or none" is finer than that.

The builds are in the database (`out/paired_*.builds.jsonl`).
