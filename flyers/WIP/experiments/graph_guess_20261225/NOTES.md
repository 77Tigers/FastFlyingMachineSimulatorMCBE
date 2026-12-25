# Guessing which graphs end light (2026-12-25, started 01:28)

**Goal:** a better guess than the linear prices of `five_directions_20261224/learn.py`, used to choose what to build, to get closer to PL14 at 3.33 bps. Branch `lab-graphs`.

**Status: work in progress.** No model yet, no new graphs yet.

## Measured

- A build of 5,000 steps takes 0.6 to 2 s, one at a time, while the computer is full.
- The same graph built with another seed (`noise.py`, 126 graphs of the log): the average load moves by 0.9 to 1.0 (standard deviation of the difference). For graphs drawn from the whole log the two builds go together with
  correlation 0.92, for light ones (average under 19) with 0.47. So one build of 5,000 steps can hardly tell two good graphs apart.
- From nothing, `six_segments_three_at_14` comes out at 16.2 to 17.3 on average with 5,000 steps (15 15 15 14 14 14 after polishing): what a short build says is about 2 above what is possible.
- The log: 6,984 built graphs, 4,078 with 5 segments, 2,349 with 6, 435 with 7, 15 with 8, none above. It has no graphs that could not be built.

## Plan

1. A small network on the graph (torch is there), and boosted trees (lightgbm), that guess the load of every segment. Input per arrow: kinds, moves, when its piston rides with whom, and the exact step along x
   (`options.py` saves these for all pairs of words; the places are on one clock, so steps around a loop add up exactly). Also the tension of a loop: put the segments along x with least squares, what is left over is reach.
2. Compare with the linear prices on the same unseen graphs, with whole families and larger sizes kept out.
3. Let the guess choose what to build, train again, repeat, with 7 to 12 segments too.
