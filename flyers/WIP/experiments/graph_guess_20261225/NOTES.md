# Guessing which graphs end light (2026-12-25, started 01:28)

**Goal:** a better guess than the linear prices of `five_directions_20261224/learn.py`, used to choose what to build, to get closer to PL14 at 3.33 bps. Branch `lab-graphs`.

**Status: work in progress.** The guess works and is used in rounds (learn, change graphs on paper, build the best): `hunt.py think`, then `hunt.py build`, and so on. The log of the builds is `out/hunt/log.jsonl`.

## How good the guess is (`compare.py`, one build of 5,000 steps per graph)

| Kept out | | correlation | off by | best 5% found | weight of its best 5% (true best 5%) |
| --- | --- | --- | --- | --- | --- |
| a fifth of all graphs | linear prices | 0.78 | 1.39 | 46% | 18.9 (18.0) |
| | boosted trees | 0.83 | 1.23 | 64% | 18.4 |
| | **network** | **0.89** | 1.01 | 66% | 18.3 |
| a fifth of all sets of timings | linear prices | 0.68 | 1.41 | 43% | 19.6 (18.6) |
| | boosted trees | 0.74 | 1.30 | 47% | 19.4 |
| | **network** | **0.86** | 1.00 | 64% | 18.9 |
| all with 7 or 8 segments | linear prices | 0.79 | 1.53 | 50% | 19.5 (18.7) |
| | boosted trees | 0.82 | 1.39 | 59% | 19.2 |
| | **network** | **0.87** | 1.23 | 64% | 19.1 |

Two builds of the same graph agree with 0.92, so more than about 0.95 is not possible. The prices use the paper weight of the solver (seconds per graph), the network does not (thousands per second).

- **First round: 60 graphs written with it, all built, average load 17.9 (6 segments) and 18.2 (5)**: the middle of what it writes is as light as the best 5% of the old log.
- **It was blind for large graphs** (`known.py`): for the 11 to 13 segment flyers of the bank it said 19.4 to 20.4, and they weigh 13.9 to 15.3 after 5,000 steps. The log had no copies and no chains in front.
  100 graphs with chains in front and as copies (`hunt.py spread`), without looking at the guess, were built to teach it that.
- The graphs of the bank flyers are not in what it learns from (`bank.py` checks which of them it writes by itself).

## Measured

- A build of 5,000 steps takes 0.6 to 2 s, one at a time, while the computer is full.
- The same graph built with another seed (`noise.py`, 126 graphs of the log): the average load moves by 0.9 to 1.0 (standard deviation of the difference). For graphs drawn from the whole log the two builds go together with
  correlation 0.92, for light ones (average under 19) with 0.47. So one build of 5,000 steps can hardly tell two good graphs apart.
- From nothing, `six_segments_three_at_14` comes out at 16.2 to 17.3 on average with 5,000 steps (15 15 15 14 14 14 after polishing): what a short build says is about 2 above what is possible.
- The log: 6,984 built graphs, 4,078 with 5 segments, 2,349 with 6, 435 with 7, 15 with 8, none above. It has no graphs that could not be built.

## Next

Rounds for 6 to 12 segments; the best again with 40,000 steps (`hunt.py again`); climb from the best with the guess choosing the changes and compare with `climb.py`; ask the network what makes graphs light.
